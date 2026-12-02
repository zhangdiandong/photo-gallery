import io
import wave
from pathlib import Path

from PIL import Image


def make_jpeg(color, dt, model=None):
    img = Image.new("RGB", (240, 180), color)
    exif = Image.Exif()
    exif[36867] = dt
    if model:
        exif[272] = model
    buf = io.BytesIO()
    img.save(buf, "JPEG", exif=exif)
    return buf.getvalue()


def upload(client, items):
    files = [("files", (name, data, "image/jpeg")) for name, data in items]
    return client.post("/api/photos/upload", files=files)


def ok_ids(response):
    return [x["id"] for x in response.json()["results"] if x["status"] == "ok"]


def test_upload_timeline_meta_and_duplicate(client):
    a = make_jpeg((10, 120, 200), "2024:05:18 09:30:00", "TestCam")
    b = make_jpeg((200, 80, 40), "2024:05:20 14:00:00")
    r = upload(client, [("a.jpg", a), ("b.jpg", b)])
    assert r.status_code == 200
    assert r.json()["summary"]["ok"] == 2

    dup = upload(client, [("a_copy.jpg", a)])
    assert dup.json()["summary"]["duplicate"] == 1

    data = client.get("/api/photos?order=desc&page_size=10").json()
    names = [it["original_name"] for it in data["items"]]
    assert names.index("b.jpg") < names.index("a.jpg")

    item = next(it for it in data["items"] if it["original_name"] == "a.jpg")
    assert item["meta"]["model"] == "TestCam"
    assert item["thumb_url"].startswith("/media/thumb/")
    assert item["origin_url"].startswith("/media/origin/")

    groups = client.get("/api/photos/timeline").json()["groups"]
    assert any(g["year"] == 2024 for g in groups)


def test_description_favorite_filter(client):
    a = make_jpeg((1, 2, 3), "2023:01:02 03:04:05")
    pid = ok_ids(upload(client, [("d.jpg", a)]))[0]

    r = client.patch(f"/api/photos/{pid}", json={"description": "海边", "favorite": True}).json()
    assert r["description"] == "海边"
    assert r["favorite"] is True

    fav = client.get("/api/photos?favorite=true&page_size=50").json()
    assert pid in [it["id"] for it in fav["items"]]

    miss = client.get("/api/photos/999999")
    assert miss.status_code == 404


def test_same_day_route_not_swallowed_by_id(client):
    d1 = make_jpeg((9, 9, 9), "2022:03:15 10:00:00")
    d2 = make_jpeg((8, 8, 8), "2022:03:15 18:00:00")
    d3 = make_jpeg((7, 7, 7), "2022:03:16 09:00:00")
    ids = ok_ids(upload(client, [("s1.jpg", d1), ("s2.jpg", d2), ("s3.jpg", d3)]))

    r = client.get(f"/api/photos/same-day?photo_id={ids[0]}")
    assert r.status_code == 200
    body = r.json()
    assert body["date"] == "2022-03-15"
    assert len(body["items"]) == 2


def test_album_lifecycle_and_bgm(client):
    a = make_jpeg((20, 20, 20), "2021:07:01 08:00:00")
    b = make_jpeg((30, 30, 30), "2021:07:02 08:00:00")
    ids = ok_ids(upload(client, [("al1.jpg", a), ("al2.jpg", b)]))

    album = client.post("/api/albums", json={"name": "测试相册", "bgm": "bgm_x.mp3"}).json()
    assert album["bgm"] == "bgm_x.mp3"
    assert album["bgm_url"].endswith("bgm_x.mp3?v=2")

    added = client.post(f"/api/albums/{album['id']}/photos", json={"ids": ids}).json()
    assert added["count"] == 2

    item = next(x for x in client.get("/api/albums").json()["items"] if x["id"] == album["id"])
    assert item["count"] == 2
    assert item["cover_url"]

    assert len(client.get(f"/api/albums/{album['id']}/photos").json()["items"]) == 2

    updated = client.patch(f"/api/albums/{album['id']}", json={"bgm": None}).json()
    assert updated["bgm"] is None

    removed = client.post(f"/api/albums/{album['id']}/remove-photos", json={"ids": [ids[0]]}).json()
    assert removed["count"] == 1
    assert client.delete(f"/api/albums/{album['id']}").json()["ok"] is True


def test_export_and_backup(client):
    a = make_jpeg((50, 60, 70), "2020:02:02 02:02:02")
    pid = ok_ids(upload(client, [("e.jpg", a)]))[0]

    export = client.get(f"/api/photos/export?ids={pid}")
    assert export.status_code == 200
    assert export.content[:2] == b"PK"

    backup = client.get("/api/backup")
    assert backup.status_code == 200
    assert backup.content[:2] == b"PK"


def test_bgm_list(client, data_dir):
    bgm_dir = Path(data_dir) / "bgm"
    bgm_dir.mkdir(parents=True, exist_ok=True)
    with wave.open(str(bgm_dir / "test_bgm.wav"), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(8000)
        wf.writeframes(b"\x00\x00" * 800)

    items = client.get("/api/bgm").json()["items"]
    assert any(it["name"] == "test_bgm.wav" for it in items)

def _make_video_bytes():
    import os
    import subprocess
    import tempfile

    try:
        import imageio_ffmpeg

        exe = imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        return None
    tmp = tempfile.mktemp(suffix=".mp4")
    try:
        subprocess.run(
            [exe, "-hide_banner", "-y", "-f", "lavfi", "-i", "color=c=blue:s=160x120:d=1", "-pix_fmt", "yuv420p", tmp],
            capture_output=True,
            timeout=60,
        )
        if os.path.exists(tmp) and os.path.getsize(tmp) > 0:
            with open(tmp, "rb") as f:
                return f.read()
        return None
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)


def test_invalid_video_failed(client):
    r = client.post("/api/photos/upload", files=[("files", ("bad.mp4", b"not a real video", "video/mp4"))])
    assert r.json()["summary"]["failed"] == 1


def test_video_upload_and_meta(client):
    import pytest

    data = _make_video_bytes()
    if not data:
        pytest.skip("ffmpeg unavailable")
    res = client.post("/api/photos/upload", files=[("files", ("clip.mp4", data, "video/mp4"))]).json()
    assert res["summary"]["ok"] == 1
    pid = [x["id"] for x in res["results"] if x["status"] == "ok"][0]
    dto = client.get(f"/api/photos/{pid}").json()
    assert dto["media_type"] == "video"
    assert dto["duration"] and dto["duration"] > 0
    assert dto["origin_url"].endswith(".mp4")
    assert dto["thumb_url"].endswith(".jpg")

def test_delete_photo_removes_file(client):
    from app import config as cfg

    a = make_jpeg((88, 88, 88), "2019:09:09 09:09:09")
    pid = ok_ids(upload(client, [("del.jpg", a)]))[0]
    dto = client.get(f"/api/photos/{pid}").json()
    rel = dto["origin_url"].removeprefix("/media/origin/")
    local = cfg.PHOTOS_DIR / rel
    assert local.exists()

    r = client.delete(f"/api/photos/{pid}")
    assert r.status_code == 200
    assert r.json()["ok"] is True
    assert client.get(f"/api/photos/{pid}").status_code == 404
    assert not local.exists()


def test_remove_files_later_retries(monkeypatch, tmp_path):
    from app import photos as photos_mod

    target = tmp_path / "locked.bin"
    target.write_bytes(b"x")
    calls = {"n": 0}
    real = target.unlink

    def flaky(self, *args, **kwargs):
        calls["n"] += 1
        if calls["n"] < 3:
            raise OSError("locked")
        return real()

    monkeypatch.setattr(Path, "unlink", flaky)
    monkeypatch.setattr(photos_mod.time, "sleep", lambda *_: None)
    photos_mod._remove_files_later([str(target)])
    assert calls["n"] >= 3
    assert not target.exists()