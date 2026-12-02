import os
import sqlite3

from . import config

SCHEMA = """
CREATE TABLE IF NOT EXISTS photos (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    storage_name TEXT NOT NULL UNIQUE,
    original_name TEXT NOT NULL,
    mime_type TEXT NOT NULL,
    file_size INTEGER NOT NULL,
    width INTEGER,
    height INTEGER,
    taken_at TEXT NOT NULL,
    uploaded_at TEXT NOT NULL,
    description TEXT DEFAULT '',
    sha256 TEXT NOT NULL UNIQUE,
    favorite INTEGER DEFAULT 0,
    meta_json TEXT,
    media_type TEXT DEFAULT 'image',
    duration REAL
);
CREATE INDEX IF NOT EXISTS idx_taken_at ON photos(taken_at);
CREATE INDEX IF NOT EXISTS idx_favorite ON photos(favorite);

CREATE TABLE IF NOT EXISTS albums (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    description TEXT DEFAULT '',
    cover_photo_id INTEGER,
    bgm TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS album_photos (
    album_id INTEGER NOT NULL,
    photo_id INTEGER NOT NULL,
    added_at TEXT NOT NULL,
    PRIMARY KEY (album_id, photo_id)
);
CREATE INDEX IF NOT EXISTS idx_album_photos_album ON album_photos(album_id);
"""


def get_conn():
    config.ensure_dirs()
    conn = sqlite3.connect(config.DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    return conn


def init_db():
    conn = get_conn()
    try:
        conn.executescript(SCHEMA)
        cols = [r["name"] for r in conn.execute("PRAGMA table_info(photos)").fetchall()]
        if "meta_json" not in cols:
            conn.execute("ALTER TABLE photos ADD COLUMN meta_json TEXT")
        if "media_type" not in cols:
            conn.execute("ALTER TABLE photos ADD COLUMN media_type TEXT DEFAULT 'image'")
        if "duration" not in cols:
            conn.execute("ALTER TABLE photos ADD COLUMN duration REAL")
        album_cols = [r["name"] for r in conn.execute("PRAGMA table_info(albums)").fetchall()]
        if "bgm" not in album_cols:
            conn.execute("ALTER TABLE albums ADD COLUMN bgm TEXT")
        conn.commit()
    finally:
        conn.close()


def migrate_storage_layout():
    """把沿用旧扁平布局(photos/xxx.jpg)的原图迁移到 photos/YYYY/MM/ 分目录。"""
    conn = get_conn()
    try:
        rows = conn.execute("SELECT id, storage_name, taken_at FROM photos").fetchall()
        for row in rows:
            storage_name = row["storage_name"]
            if "/" in storage_name or "\\" in storage_name:
                continue
            taken_at = row["taken_at"] or ""
            if len(taken_at) < 7:
                continue
            year, month = taken_at[0:4], taken_at[5:7]
            src = config.PHOTOS_DIR / storage_name
            if not src.exists():
                continue
            dst_dir = config.PHOTOS_DIR / year / month
            dst_dir.mkdir(parents=True, exist_ok=True)
            try:
                os.replace(str(src), str(dst_dir / storage_name))
            except Exception:
                continue
            stem = storage_name.rsplit(".", 1)[0]
            thumb_src = config.THUMBS_DIR / (stem + ".jpg")
            if thumb_src.exists():
                thumb_dir = config.THUMBS_DIR / year / month
                thumb_dir.mkdir(parents=True, exist_ok=True)
                try:
                    os.replace(str(thumb_src), str(thumb_dir / (stem + ".jpg")))
                except Exception:
                    pass
            conn.execute(
                "UPDATE photos SET storage_name=? WHERE id=?",
                (f"{year}/{month}/{storage_name}", row["id"]),
            )
            conn.commit()
    finally:
        conn.close()