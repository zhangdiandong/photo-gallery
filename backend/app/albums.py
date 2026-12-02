
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from . import config
from .db import get_conn
from .models import row_to_dto
from .utils import now_iso, thumb_url

router = APIRouter()

BGM_TITLES = {
    "bgm_01_morning.wav": "晨光",
    "bgm_02_breeze.wav": "微风",
    "bgm_03_journey.wav": "旅程",
    "bgm_04_starry.wav": "星夜",
}


def _now():
    return now_iso()


def _thumb_url(storage_name):
    return thumb_url(storage_name)


class AlbumCreate(BaseModel):
    name: str
    description: str | None = ""
    bgm: str | None = None


class AlbumUpdate(BaseModel):
    name: str | None = None
    description: str | None = None
    bgm: str | None = None
    cover_photo_id: int | None = None


class AlbumPhotos(BaseModel):
    ids: list[int]


def _album_dto(conn, row):
    count = conn.execute(
        "SELECT COUNT(*) AS c FROM album_photos WHERE album_id=?", (row["id"],)
    ).fetchone()["c"]
    cover_url = None
    if row["cover_photo_id"]:
        pr = conn.execute(
            "SELECT storage_name FROM photos WHERE id=?", (row["cover_photo_id"],)
        ).fetchone()
        if pr:
            cover_url = _thumb_url(pr["storage_name"])
    if not cover_url:
        pr = conn.execute(
            "SELECT p.storage_name FROM album_photos ap JOIN photos p ON p.id=ap.photo_id "
            "WHERE ap.album_id=? ORDER BY ap.added_at, ap.photo_id LIMIT 1",
            (row["id"],),
        ).fetchone()
        if pr:
            cover_url = _thumb_url(pr["storage_name"])
    bgm = row["bgm"] if "bgm" in row.keys() else None
    return {
        "id": row["id"],
        "name": row["name"],
        "description": row["description"] or "",
        "cover_photo_id": row["cover_photo_id"],
        "cover_url": cover_url,
        "bgm": bgm,
        "bgm_url": f"/media/bgm/{bgm}?v=2" if bgm else None,
        "count": count,
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
    }


@router.get("/bgm")
def list_bgm():
    items = []
    if config.BGM_DIR.exists():
        for p in sorted(config.BGM_DIR.iterdir()):
            if p.is_file() and p.suffix.lower() in config.AUDIO_EXTS:
                items.append(
                    {
                        "name": p.name,
                        "title": BGM_TITLES.get(p.name, p.stem),
                        "url": f"/media/bgm/{p.name}?v=2",
                    }
                )
    return {"items": items}


@router.get("/albums")
def list_albums():
    conn = get_conn()
    try:
        rows = conn.execute("SELECT * FROM albums ORDER BY updated_at DESC, id DESC").fetchall()
        items = [_album_dto(conn, r) for r in rows]
    finally:
        conn.close()
    return {"items": items}


@router.post("/albums")
def create_album(payload: AlbumCreate):
    name = (payload.name or "").strip()
    if not name:
        raise HTTPException(status_code=400, detail="相册名称不能为空")
    now = _now()
    conn = get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO albums (name, description, cover_photo_id, bgm, created_at, updated_at) VALUES (?, ?, NULL, ?, ?, ?)",
            (name, payload.description or "", payload.bgm or None, now, now),
        )
        conn.commit()
        row = conn.execute("SELECT * FROM albums WHERE id=?", (cur.lastrowid,)).fetchone()
        dto = _album_dto(conn, row)
    finally:
        conn.close()
    return dto


@router.get("/albums/{album_id}")
def get_album(album_id: int):
    conn = get_conn()
    try:
        row = conn.execute("SELECT * FROM albums WHERE id=?", (album_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="相册不存在")
        dto = _album_dto(conn, row)
    finally:
        conn.close()
    return dto


@router.patch("/albums/{album_id}")
def update_album(album_id: int, payload: AlbumUpdate):
    conn = get_conn()
    try:
        row = conn.execute("SELECT * FROM albums WHERE id=?", (album_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="相册不存在")
        fields = []
        params = []
        fields_set = payload.model_fields_set
        if payload.name is not None:
            name = payload.name.strip()
            if not name:
                raise HTTPException(status_code=400, detail="相册名称不能为空")
            fields.append("name=?")
            params.append(name)
        if "description" in fields_set:
            fields.append("description=?")
            params.append(payload.description or "")
        if "bgm" in fields_set:
            fields.append("bgm=?")
            params.append(payload.bgm or None)
        if "cover_photo_id" in fields_set:
            fields.append("cover_photo_id=?")
            params.append(payload.cover_photo_id)
        fields.append("updated_at=?")
        params.append(_now())
        params.append(album_id)
        conn.execute(f"UPDATE albums SET {', '.join(fields)} WHERE id=?", params)
        conn.commit()
        row = conn.execute("SELECT * FROM albums WHERE id=?", (album_id,)).fetchone()
        dto = _album_dto(conn, row)
    finally:
        conn.close()
    return dto


@router.delete("/albums/{album_id}")
def delete_album(album_id: int):
    conn = get_conn()
    try:
        row = conn.execute("SELECT id FROM albums WHERE id=?", (album_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="相册不存在")
        conn.execute("DELETE FROM album_photos WHERE album_id=?", (album_id,))
        conn.execute("DELETE FROM albums WHERE id=?", (album_id,))
        conn.commit()
    finally:
        conn.close()
    return {"ok": True}


@router.get("/albums/{album_id}/photos")
def album_photos(album_id: int):
    conn = get_conn()
    try:
        row = conn.execute("SELECT id FROM albums WHERE id=?", (album_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="相册不存在")
        rows = conn.execute(
            "SELECT p.* FROM album_photos ap JOIN photos p ON p.id=ap.photo_id "
            "WHERE ap.album_id=? ORDER BY p.taken_at DESC, p.id DESC",
            (album_id,),
        ).fetchall()
        items = [row_to_dto(r) for r in rows]
    finally:
        conn.close()
    return {"items": items}


@router.post("/albums/{album_id}/photos")
def add_album_photos(album_id: int, payload: AlbumPhotos):
    if not payload.ids:
        return {"ok": True, "count": 0}
    conn = get_conn()
    try:
        row = conn.execute("SELECT id FROM albums WHERE id=?", (album_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="相册不存在")
        now = _now()
        added = 0
        for pid in payload.ids:
            exists = conn.execute("SELECT 1 FROM photos WHERE id=?", (pid,)).fetchone()
            if not exists:
                continue
            cur = conn.execute(
                "INSERT OR IGNORE INTO album_photos (album_id, photo_id, added_at) VALUES (?, ?, ?)",
                (album_id, pid, now),
            )
            added += cur.rowcount
        conn.execute("UPDATE albums SET updated_at=? WHERE id=?", (now, album_id))
        conn.commit()
    finally:
        conn.close()
    return {"ok": True, "count": added}


@router.post("/albums/{album_id}/remove-photos")
def remove_album_photos(album_id: int, payload: AlbumPhotos):
    if not payload.ids:
        return {"ok": True, "count": 0}
    placeholders = ",".join("?" * len(payload.ids))
    conn = get_conn()
    try:
        cur = conn.execute(
            f"DELETE FROM album_photos WHERE album_id=? AND photo_id IN ({placeholders})",
            [album_id, *payload.ids],
        )
        conn.execute("UPDATE albums SET updated_at=? WHERE id=?", (_now(), album_id))
        conn.commit()
        count = cur.rowcount
    finally:
        conn.close()
    return {"ok": True, "count": count}