import json


def row_to_dto(row):
    storage_name = row["storage_name"]
    stem = storage_name.rsplit(".", 1)[0]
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
        "thumb_url": f"/media/thumb/{stem}.jpg",
        "origin_url": f"/media/origin/{storage_name}",
        "meta": meta,
    }