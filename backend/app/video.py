import os
import re
import subprocess

_DURATION_RE = re.compile(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)")
_RES_RE = re.compile(r"Video:.*?(\d{2,5})x(\d{2,5})")
_CREATION_RE = re.compile(r"creation_time\s*:\s*(\S+)")


def _ffmpeg():
    try:
        import imageio_ffmpeg

        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        return "ffmpeg"


def probe_video(path):
    exe = _ffmpeg()
    try:
        proc = subprocess.run(
            [exe, "-hide_banner", "-i", str(path)],
            capture_output=True,
            text=True,
            timeout=60,
        )
    except Exception as exc:
        raise RuntimeError(f"ffmpeg 调用失败: {exc}")
    text = proc.stderr or ""
    m = _DURATION_RE.search(text)
    if not m:
        raise ValueError("无法解析视频（可能不是有效视频文件）")
    duration = int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3))
    rm = _RES_RE.search(text)
    cm = _CREATION_RE.search(text)
    return {
        "duration": round(duration, 2),
        "width": int(rm.group(1)) if rm else None,
        "height": int(rm.group(2)) if rm else None,
        "creation_time": cm.group(1) if cm else None,
    }


def make_thumb(path, thumb_path):
    exe = _ffmpeg()
    thumb_path = str(thumb_path)
    proc = subprocess.run(
        [
            exe,
            "-hide_banner",
            "-y",
            "-i",
            str(path),
            "-frames:v",
            "1",
            "-vf",
            "scale=480:-2",
            "-q:v",
            "3",
            thumb_path,
        ],
        capture_output=True,
        text=True,
        timeout=90,
    )
    if proc.returncode != 0 or not os.path.exists(thumb_path):
        raise RuntimeError("视频抽帧失败: " + (proc.stderr or "")[-300:])