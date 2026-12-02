from datetime import datetime


def now_iso() -> str:
    return datetime.now().replace(microsecond=0).isoformat()


def thumb_url(storage_name: str) -> str:
    stem = storage_name.rsplit(".", 1)[0]
    return f"/media/thumb/{stem}.jpg"


def origin_url(storage_name: str) -> str:
    return f"/media/origin/{storage_name}"