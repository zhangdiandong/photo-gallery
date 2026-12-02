import csv
import hashlib
import json
import mimetypes
import os
import tempfile
import time
import uuid
import zipfile
from datetime import datetime
from pathlib import Path

from fastapi import APIRouter, File, HTTPException, Query, UploadFile
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel
from starlette.background import BackgroundTask

from . import config, imaging, video
from .db import get_conn
from .models import row_to_dto
from .utils import now_iso

router = APIRouter()


class PhotoUpdate(BaseModel):
    description: str | None = None
    favorite: bool | None = None


class BatchFavoriteReq(BaseModel):
    ids: list[int]
    favorite: bool


class BatchDeleteReq(BaseModel):
    ids: list[int]


class ImportDirReq(BaseModel):
    path: str


def _now_iso():
    return now_iso()


def _safe_remove(path):
    try:
        os.unlink(path)
    except Exception:
        pass


def _remove_files_later(paths):
    """响应返回后再删文件；Windows 下视频可能仍被占用，做多次重试。"""
    for raw in paths:
        p = Path(raw)
        for _ in range(12):
            try:
                p.unlink(missing_ok=True)
                break
            except OSError:
                time.sleep(0.5)


def _ingest(conn, content, original_name, content_type, fallback_mtime=None):
    if not content:
        return {"original_name": original_name, "status": "failed", "error": "empty"}
    sha = hashlib.sha256(content).hexdigest()
    existing = conn.execute("SELECT id FROM photos WHERE sha256=?", (sha,)).fetchone()
    if existing:
        return {"original_name": original_name, "status": "duplicate", "id": existing["id"]}

    ext = Path(original_name).suffix.lower() or ".jpg"
    is_video = ext in config.VIDEO_EXTS
    token = uuid.uuid4().hex

    fd, tmp_path = tempfile.mkstemp(suffix=ext, dir=str(config.TMP_DIR))
    os.close(fd)
    with open(tmp_path, "wb") as fh:
        fh.write(content)

    media_type = "video" if is_video else "image"
    duration = None

    if is_video:
        try:
            vinfo = video.probe_video(tmp_path)
        except Exception as exc:
            os.unlink(tmp_path)
            return {"original_name": original_name, "status": "failed", "error": str(exc)}
        taken_dt = None
        creation = vinfo.get("creation_time")
        if creation:
            try:
                taken_dt = datetime.fromisoformat(creation.replace("Z", "+00:00")).replace(tzinfo=None, microsecond=0)
            except Exception:
                taken_dt = None
        if taken_dt is None:
            taken_dt = datetime.fromtimestamp(fallback_mtime).replace(microsecond=0) if fallback_mtime else datetime.now().replace(microsecond=0)
        duration = vinfo.get("duration")
        info = {"width": vinfo.get("width"), "height": vinfo.get("height"), "meta": {"duration": duration}}
        make_thumb = lambda: video.make_thumb(final_path, thumb_path)
    else:
        try:
            info = imaging.probe(tmp_path)
        except Exception as exc:
            os.unlink(tmp_path)
            return {"original_name": original_name, "status": "failed", "error": str(exc)}
        taken = info["taken"]
        if taken:
            taken_dt = taken.replace(microsecond=0)
        elif fallback_mtime:
            taken_dt = datetime.fromtimestamp(fallback_mtime).replace(microsecond=0)
        else:
            taken_dt = datetime.now().replace(microsecond=0)
        make_thumb = lambda: imaging.make_thumb(final_path, thumb_path)

    iso = taken_dt.isoformat()
    year, month = iso[0:4], iso[5:7]
    rel = f"{year}/{month}"

    (config.PHOTOS_DIR / year / month).mkdir(parents=True, exist_ok=True)
    (config.THUMBS_DIR / year / month).mkdir(parents=True, exist_ok=True)

    storage_name = f"{rel}/{token}{ext}"
    final_path = config.PHOTOS_DIR / storage_name
    thumb_rel = f"{rel}/{token}.jpg"
    thumb_path = config.THUMBS_DIR / thumb_rel
    try:
        os.replace(tmp_path, final_path)
        make_thumb()
    except Exception as exc:
        final_path.unlink(missing_ok=True)
        thumb_path.unlink(missing_ok=True)
        if os.path.exists(tmp_path):
            os.unlink(tmp_path)
        return {"original_name": original_name, "status": "failed", "error": str(exc)}

    meta = info["meta"]
    meta_json = json.dumps(meta, ensure_ascii=False) if meta else None
    mime = content_type or mimetypes.guess_type(storage_name)[0] or ("video/mp4" if is_video else "image/jpeg")
    cur = conn.execute(
        "INSERT INTO photos (storage_name, original_name, mime_type, file_size, width, height, taken_at, uploaded_at, description, sha256, favorite, meta_json, media_type, duration) "
        "VALUES (?, ?, ?, ?, ?, ?, ?, ?, '', ?, 0, ?, ?, ?)",
        (storage_name, original_name, mime, len(content), info["width"], info["height"], iso, _now_iso(), sha, meta_json, media_type, duration),
    )
    conn.commit()
    return {"original_name": original_name, "status": "ok", "id": cur.lastrowid}


def _summarize(results):
    summary = {"ok": 0, "duplicate": 0, "failed": 0}
    for r in results:
        summary[r["status"]] = summary.get(r["status"], 0) + 1
    return summary


@router.post("/photos/upload")
async def upload_photos(files: list[UploadFile] = File(...)):
    results = []
    conn = get_conn()
    try:
        for f in files:
            content = await f.read()
            results.append(_ingest(conn, content, f.filename or "unnamed", f.content_type))
    finally:
        conn.close()
    return {"results": results, "summary": _summarize(results)}


@router.post("/photos/import-dir")
def import_dir(req: ImportDirReq):
    folder = Path(req.path).expanduser()
    if not folder.exists() or not folder.is_dir():
        raise HTTPException(status_code=400, detail="文件夹不存在或不是目录")
    files = sorted(
        [p for p in folder.rglob("*") if p.is_file() and p.suffix.lower() in config.MEDIA_EXTS]
    )
    if not files:
        raise HTTPException(status_code=400, detail="该目录下没有可导入的图片")
    results = []
    conn = get_conn()
    try:
        for p in files:
            try:
                content = p.read_bytes()
                mtime = p.stat().st_mtime
            except Exception as exc:
                results.append({"original_name": p.name, "status": "failed", "error": str(exc)})
                continue
            results.append(
                _ingest(conn, content, p.name, mimetypes.guess_type(p.name)[0], mtime)
            )
    finally:
        conn.close()
    return {"results": results, "summary": _summarize(results)}


@router.get("/photos/timeline")
def photo_timeline():
    conn = get_conn()
    try:
        rows = conn.execute(
            "SELECT substr(taken_at,1,4) AS y, substr(taken_at,6,2) AS m, COUNT(*) AS c "
            "FROM photos GROUP BY y, m ORDER BY y DESC, m DESC"
        ).fetchall()
    finally:
        conn.close()
    grouped = {}
    for row in rows:
        year = int(row["y"])
        grouped.setdefault(year, []).append({"month": int(row["m"]), "count": row["c"]})
    return {"groups": [{"year": y, "months": grouped[y]} for y in sorted(grouped, reverse=True)]}


@router.get("/photos/export")
def export_photos(ids: str | None = Query(default=None)):
    conn = get_conn()
    try:
        if ids:
            id_list = [int(x) for x in ids.split(",") if x.strip().isdigit()]
            if not id_list:
                raise HTTPException(status_code=400, detail="无效的照片 id")
            placeholders = ",".join("?" * len(id_list))
            rows = conn.execute(
                f"SELECT * FROM photos WHERE id IN ({placeholders}) ORDER BY taken_at", id_list
            ).fetchall()
        else:
            rows = conn.execute("SELECT * FROM photos ORDER BY taken_at").fetchall()
    finally:
        conn.close()
    if not rows:
        raise HTTPException(status_code=404, detail="没有可导出的照片")

    fd, tmp_path = tempfile.mkstemp(suffix=".zip")
    os.close(fd)
    manifest = []
    with zipfile.ZipFile(tmp_path, "w", zipfile.ZIP_DEFLATED) as zf:
        for row in rows:
            src = config.PHOTOS_DIR / row["storage_name"]
            arcname = f"photos/{row['id']}_{row['original_name']}"
            if src.exists():
                zf.write(src, arcname)
            meta = {}
            try:
                if row["meta_json"]:
                    meta = json.loads(row["meta_json"])
            except Exception:
                meta = {}
            manifest.append(
                {
                    "id": row["id"],
                    "original_name": row["original_name"],
                    "taken_at": row["taken_at"],
                    "description": row["description"] or "",
                    "favorite": "1" if row["favorite"] else "0",
                    "width": row["width"],
                    "height": row["height"],
                    "file_size": row["file_size"],
                    "camera": f"{meta.get('make', '')} {meta.get('model', '')}".strip(),
                }
            )
        import io

        buf = io.StringIO()
        writer = csv.DictWriter(
            buf,
            fieldnames=["id", "original_name", "taken_at", "description", "favorite", "width", "height", "file_size", "camera"],
        )
        writer.writeheader()
        writer.writerows(manifest)
        zf.writestr("photos.csv", "\ufeff" + buf.getvalue())

    name = "photos_export.zip" if not ids else f"photos_export_{len(rows)}.zip"
    return FileResponse(tmp_path, media_type="application/zip", filename=name, background=BackgroundTask(_safe_remove, tmp_path))


@router.get("/backup")
def backup_all():
    conn = get_conn()
    try:
        conn.execute("PRAGMA wal_checkpoint(TRUNCATE)")
    finally:
        conn.close()

    fd, tmp_path = tempfile.mkstemp(suffix=".zip")
    os.close(fd)
    with zipfile.ZipFile(tmp_path, "w", zipfile.ZIP_DEFLATED) as zf:
        for root, _dirs, files in os.walk(config.DATA_DIR):
            for fn in files:
                if fn.endswith("-wal") or fn.endswith("-shm"):
                    continue
                full = Path(root) / fn
                rel = os.path.relpath(full, config.DATA_DIR)
                if rel.startswith(".tmp"):
                    continue
                zf.write(full, rel)
    return FileResponse(
        tmp_path,
        media_type="application/zip",
        filename="gallery_backup.zip",
        background=BackgroundTask(_safe_remove, tmp_path),
    )


@router.get("/photos")
def list_photos(
    page: int = 1,
    page_size: int = 60,
    order: str = "desc",
    year: int | None = None,
    month: int | None = None,
    q: str | None = None,
    favorite: bool | None = None,
):
    order_sql = "ASC" if order.lower() == "asc" else "DESC"
    where = []
    params = []
    if year:
        where.append("substr(taken_at,1,4)=?")
        params.append(f"{year:04d}")
    if month:
        where.append("substr(taken_at,6,2)=?")
        params.append(f"{month:02d}")
    if q:
        where.append("description LIKE ?")
        params.append(f"%{q}%")
    if favorite:
        where.append("favorite=1")
    where_sql = (" WHERE " + " AND ".join(where)) if where else ""
    page = max(1, page)
    page_size = max(1, min(page_size, 500))
    conn = get_conn()
    try:
        total = conn.execute(f"SELECT COUNT(*) AS c FROM photos{where_sql}", params).fetchone()["c"]
        rows = conn.execute(
            f"SELECT * FROM photos{where_sql} ORDER BY taken_at {order_sql}, id {order_sql} LIMIT ? OFFSET ?",
            params + [page_size, (page - 1) * page_size],
        ).fetchall()
    finally:
        conn.close()
    return {
        "total": total,
        "page": page,
        "page_size": page_size,
        "items": [row_to_dto(r) for r in rows],
    }


@router.post("/photos/batch-favorite")
def batch_favorite(req: BatchFavoriteReq):
    if not req.ids:
        return {"ok": True, "count": 0}
    placeholders = ",".join("?" * len(req.ids))
    conn = get_conn()
    try:
        conn.execute(
            f"UPDATE photos SET favorite=? WHERE id IN ({placeholders})",
            [1 if req.favorite else 0, *req.ids],
        )
        conn.commit()
        count = conn.execute(f"SELECT COUNT(*) AS c FROM photos WHERE id IN ({placeholders})", req.ids).fetchone()["c"]
    finally:
        conn.close()
    return {"ok": True, "count": count}


@router.post("/photos/batch-delete")
def batch_delete(req: BatchDeleteReq):
    if not req.ids:
        return {"ok": True, "count": 0}
    placeholders = ",".join("?" * len(req.ids))
    conn = get_conn()
    try:
        rows = conn.execute(
            f"SELECT id, storage_name FROM photos WHERE id IN ({placeholders})", req.ids
        ).fetchall()
        conn.execute(f"DELETE FROM photos WHERE id IN ({placeholders})", req.ids)
        conn.commit()
    finally:
        conn.close()
    paths = []
    for row in rows:
        storage_name = row["storage_name"]
        stem = storage_name.rsplit(".", 1)[0]
        paths.append(str(config.PHOTOS_DIR / storage_name))
        paths.append(str(config.THUMBS_DIR / (stem + ".jpg")))
    return JSONResponse({"ok": True, "count": len(rows)}, background=BackgroundTask(_remove_files_later, paths))


@router.get("/photos/same-day")
def same_day(photo_id: int):
    conn = get_conn()
    try:
        row = conn.execute("SELECT taken_at FROM photos WHERE id=?", (photo_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="photo not found")
        date = row["taken_at"][:10]
        rows = conn.execute(
            "SELECT * FROM photos WHERE substr(taken_at,1,10)=? ORDER BY taken_at ASC, id ASC",
            (date,),
        ).fetchall()
    finally:
        conn.close()
    return {"date": date, "items": [row_to_dto(r) for r in rows]}


@router.get("/photos/{photo_id}")
def get_photo(photo_id: int):
    conn = get_conn()
    try:
        row = conn.execute("SELECT * FROM photos WHERE id=?", (photo_id,)).fetchone()
    finally:
        conn.close()
    if not row:
        raise HTTPException(status_code=404, detail="photo not found")
    return row_to_dto(row)


@router.patch("/photos/{photo_id}")
def update_photo(photo_id: int, payload: PhotoUpdate):
    conn = get_conn()
    try:
        row = conn.execute("SELECT * FROM photos WHERE id=?", (photo_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="photo not found")
        fields = []
        params = []
        if payload.description is not None:
            if len(payload.description) > config.MAX_DESCRIPTION:
                raise HTTPException(status_code=400, detail="description too long")
            fields.append("description=?")
            params.append(payload.description)
        if payload.favorite is not None:
            fields.append("favorite=?")
            params.append(1 if payload.favorite else 0)
        if fields:
            params.append(photo_id)
            conn.execute(f"UPDATE photos SET {', '.join(fields)} WHERE id=?", params)
            conn.commit()
        row = conn.execute("SELECT * FROM photos WHERE id=?", (photo_id,)).fetchone()
    finally:
        conn.close()
    return row_to_dto(row)


@router.delete("/photos/{photo_id}")
def delete_photo(photo_id: int):
    conn = get_conn()
    try:
        row = conn.execute("SELECT * FROM photos WHERE id=?", (photo_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="photo not found")
        storage_name = row["storage_name"]
        stem = storage_name.rsplit(".", 1)[0]
        conn.execute("DELETE FROM photos WHERE id=?", (photo_id,))
        conn.commit()
    finally:
        conn.close()
    paths = [
        str(config.PHOTOS_DIR / storage_name),
        str(config.THUMBS_DIR / (stem + ".jpg")),
    ]
    return JSONResponse({"ok": True}, background=BackgroundTask(_remove_files_later, paths))