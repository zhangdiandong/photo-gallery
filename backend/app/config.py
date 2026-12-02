import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[2]
DATA_DIR = Path(os.environ.get("GALLERY_DATA_DIR", str(BASE_DIR / "data")))
PHOTOS_DIR = DATA_DIR / "photos"
THUMBS_DIR = DATA_DIR / "thumbs"
TMP_DIR = DATA_DIR / ".tmp"
DB_PATH = DATA_DIR / "gallery.db"

THUMB_MAX = 480
THUMB_QUALITY = 82
MAX_DESCRIPTION = 2000

IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".webp", ".gif", ".bmp"}


def ensure_dirs():
    PHOTOS_DIR.mkdir(parents=True, exist_ok=True)
    THUMBS_DIR.mkdir(parents=True, exist_ok=True)
    TMP_DIR.mkdir(parents=True, exist_ok=True)


ensure_dirs()