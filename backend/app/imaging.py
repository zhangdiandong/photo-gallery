from datetime import datetime

from PIL import Image, ImageOps

from . import config

_DT_FORMATS = ("%Y:%m:%d %H:%M:%S", "%Y-%m-%d %H:%M:%S", "%Y/%m/%d %H:%M:%S")


def _parse_dt(value):
    if isinstance(value, bytes):
        value = value.decode("utf-8", "ignore")
    text = str(value).strip().strip("\x00").strip()
    for fmt in _DT_FORMATS:
        try:
            return datetime.strptime(text, fmt)
        except ValueError:
            continue
    return None


def _read_taken_at(img):
    try:
        exif = img.getexif()
    except Exception:
        return None
    values = []
    try:
        sub = exif.get_ifd(0x8769)
        values.append(sub.get(36867))
        values.append(sub.get(36868))
    except Exception:
        pass
    try:
        values.append(exif.get(36867))
        values.append(exif.get(36868))
        values.append(exif.get(306))
    except Exception:
        pass
    for value in values:
        if value:
            parsed = _parse_dt(value)
            if parsed:
                return parsed
    return None


def _text(value):
    if value is None:
        return None
    if isinstance(value, bytes):
        value = value.decode("utf-8", "ignore")
    text = str(value).strip().strip("\x00").strip()
    return text or None


def _fmt_exposure(value):
    try:
        f = float(value)
        if f <= 0:
            return None
        if f < 1:
            return f"1/{round(1 / f)} s"
        return f"{f:g} s"
    except Exception:
        return None


def _fmt_fnumber(value):
    try:
        return f"f/{float(value):g}"
    except Exception:
        return None


def _fmt_focal(value):
    try:
        return f"{float(value):g} mm"
    except Exception:
        return None


def _to_int(value):
    try:
        return int(float(value))
    except Exception:
        return None


def _gps_coord(ifd, key, ref_key):
    vals = ifd.get(key)
    if not vals:
        return None
    try:
        deg = float(vals[0])
        minutes = float(vals[1])
        seconds = float(vals[2])
        dec = deg + minutes / 60 + seconds / 3600
        ref = ifd.get(ref_key)
        if isinstance(ref, bytes):
            ref = ref.decode("utf-8", "ignore")
        if ref in ("S", "W"):
            dec = -dec
        return round(dec, 6)
    except Exception:
        return None


def extract_meta(img):
    meta = {}
    try:
        exif = img.getexif()
    except Exception:
        return meta

    def get_ifd(ptr):
        try:
            return exif.get_ifd(ptr)
        except Exception:
            return {}

    sub = get_ifd(0x8769)
    gps_ifd = get_ifd(0x8825)

    make = _text(exif.get(271))
    model = _text(exif.get(272))
    lens = _text(sub.get(42036) or exif.get(42036))
    software = _text(exif.get(305))
    datetime_original = _text(sub.get(36867) or exif.get(36867))
    orientation = _to_int(exif.get(274))
    exposure = _fmt_exposure(sub.get(33434) or exif.get(33434))
    fnumber = _fmt_fnumber(sub.get(33437) or exif.get(33437))
    iso = _to_int(sub.get(34855) or exif.get(34855))
    focal = _fmt_focal(sub.get(37386) or exif.get(37386))

    for key, val in (
        ("make", make),
        ("model", model),
        ("lens", lens),
        ("software", software),
        ("datetime", datetime_original),
        ("exposure", exposure),
        ("f_number", fnumber),
        ("iso", iso),
        ("focal_length", focal),
    ):
        if val not in (None, ""):
            meta[key] = val
    if orientation:
        meta["orientation"] = orientation

    lat = _gps_coord(gps_ifd, 2, 1)
    lon = _gps_coord(gps_ifd, 4, 3)
    if lat is not None and lon is not None:
        meta["gps"] = {"lat": lat, "lon": lon}

    return meta


def probe(path):
    with Image.open(path) as img:
        taken = _read_taken_at(img)
        meta = extract_meta(img)
        oriented = ImageOps.exif_transpose(img)
        width, height = oriented.size
    return {"width": width, "height": height, "taken": taken, "meta": meta}


def make_thumb(path, thumb_path):
    with Image.open(path) as img:
        oriented = ImageOps.exif_transpose(img)
        thumb = oriented.copy()
        thumb.thumbnail((config.THUMB_MAX, config.THUMB_MAX))
        if thumb.mode not in ("RGB", "L"):
            thumb = thumb.convert("RGB")
        thumb.save(thumb_path, "JPEG", quality=config.THUMB_QUALITY)