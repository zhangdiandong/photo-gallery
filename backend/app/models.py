import json

from .utils import origin_url, thumb_url


def row_to_dto(row):
    storage_name = row["storage_name"]
    meta = None
    try:
        keys = row.keys()
        if "meta_json" in keys and row["meta_json"]:
            meta = json.loads(row["meta_json"])
    except Exception:
        meta = None
    return {
        "id": row["id"],
        "original_name": row["original_name"],
        "mime_type": row["mime_type"],
        "file_size": row["file_size"],
        "width": row["width"],
        "height": row["height"],
        "taken_at": row["taken_at"],
        "uploaded_at": row["uploaded_at"],
        "description": row["description"] or "",
        "favorite": bool(row["favorite"]),
        "media_type": (row["media_type"] if "media_type" in row.keys() and row["media_type"] else "image"),
        "duration": (row["duration"] if "duration" in row.keys() else None),
        "thumb_url": thumb_url(storage_name),
        "origin_url": origin_url(storage_name),
        "meta": meta,
    }