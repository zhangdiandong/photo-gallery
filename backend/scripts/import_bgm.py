"""合规导入背景音乐到 data/bgm，供相册“制作相册 → 背景音乐”自动识别。

仅用于：你自己已下载/已授权的音频，或 CC0 / 公有领域 / 你有权使用的直链。
本脚本不抓取任何网页、不解析任何素材站接口，只处理你明确提供的本地文件或直链。

用法：
  # 1) 从本地文件夹复制（例如你在授权渠道下载好的 mp3）
  python scripts/import_bgm.py --from-dir "D:\\Music\\light"

  # 2) 从直链清单下载（每行一个 URL，仅限你有权使用/CC0）
  python scripts/import_bgm.py --urls scripts/bgm_urls.example.txt

  # 可选参数
  #   --overwrite        覆盖 data/bgm 下的同名文件
  #   --note "授权来源"  写入 data/bgm/SOURCES.md 的来源说明

管理端服务会自动扫描 data/bgm；导入后刷新页面的“制作相册”弹窗即可看到新曲目。
"""
import argparse
import datetime
import re
import sys
import urllib.request
from pathlib import Path
from urllib.parse import unquote, urlparse

BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))

from app import config  # noqa: E402

AUDIO_EXTS = {".mp3", ".m4a", ".aac", ".wav", ".ogg", ".flac"}
MAX_BYTES = 200 * 1024 * 1024
SOURCES_MD = "SOURCES.md"


def looks_audio(data, name):
    if len(data) < 10240:
        return False
    head = data[:64]
    if head.lstrip()[:1] == b"<":
        return False
    ext = Path(name).suffix.lower()
    if ext == ".wav":
        return head[:4] == b"RIFF"
    if ext == ".ogg":
        return head[:4] == b"OggS"
    if ext == ".flac":
        return head[:4] == b"fLaC"
    if ext in (".m4a", ".aac"):
        return b"ftyp" in data[:32]
    if ext == ".mp3":
        if head[:3] == b"ID3":
            return True
        return len(head) >= 2 and head[0] == 0xFF and (head[1] & 0xE0) == 0xE0
    return True


def safe_name(url_or_path):
    path = unquote(urlparse(url_or_path).path) if "://" in url_or_path else url_or_path
    name = Path(path).name
    name = re.sub(r"[^\w.\-() ]+", "_", name).strip() or "bgm"
    if Path(name).suffix.lower() not in AUDIO_EXTS:
        name += ".mp3"
    return name


def write_sources(records):
    if not records:
        return
    path = config.BGM_DIR / SOURCES_MD
    today = datetime.date.today().isoformat()
    lines = [f"- {today} · `{r['name']}` ← {r['source']}" + (f"（{r['note']}）" if r["note"] else "") for r in records]
    existing = ""
    if path.exists():
        existing = path.read_text(encoding="utf-8").rstrip() + "\n"
    else:
        existing = "# BGM 来源记录\n\n"
    path.write_text(existing + "\n".join(lines) + "\n", encoding="utf-8")


def import_dir(folder, overwrite, note, records, stats):
    folder = Path(folder).expanduser()
    if not folder.is_dir():
        print("目录不存在：", folder)
        return
    files = [p for p in sorted(folder.rglob("*")) if p.is_file() and p.suffix.lower() in AUDIO_EXTS]
    for src in files:
        dst = config.BGM_DIR / src.name
        if dst.exists() and not overwrite:
            print("跳过（已存在）：", dst.name)
            stats["skip"] += 1
            continue
        data = src.read_bytes()
        if not looks_audio(data, src.name):
            print("跳过（不是有效音频）：", src.name)
            stats["fail"] += 1
            continue
        dst.write_bytes(data)
        print("导入：", dst.name)
        records.append({"name": dst.name, "source": "本地文件 " + str(src), "note": note})
        stats["ok"] += 1


def import_urls(urls_file, overwrite, note, records, stats):
    path = Path(urls_file).expanduser()
    if not path.is_file():
        print("直链清单不存在：", path)
        return
    urls = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#"):
            urls.append(line)
    for url in urls:
        scheme = urlparse(url).scheme
        if scheme not in ("http", "https"):
            print("跳过（非 http/https）：", url)
            stats["fail"] += 1
            continue
        name = safe_name(url)
        dst = config.BGM_DIR / name
        if dst.exists() and not overwrite:
            print("跳过（已存在）：", name)
            stats["skip"] += 1
            continue
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 import_bgm", "Accept": "*/*"})
            with urllib.request.urlopen(req, timeout=90) as resp:
                data = resp.read(MAX_BYTES + 1)
        except Exception as exc:
            print("下载失败：", url, exc)
            stats["fail"] += 1
            continue
        if len(data) > MAX_BYTES:
            print("跳过（文件过大）：", name)
            stats["fail"] += 1
            continue
        if not looks_audio(data, name):
            print("跳过（返回内容不是音频，可能是登录/授权页）：", url)
            stats["fail"] += 1
            continue
        dst.write_bytes(data)
        print("下载：", dst.name, f"{len(data) // 1024} KB")
        records.append({"name": dst.name, "source": url, "note": note})
        stats["ok"] += 1


def main():
    parser = argparse.ArgumentParser(description="合规导入背景音乐到 data/bgm")
    parser.add_argument("--from-dir", help="从本地文件夹复制音频")
    parser.add_argument("--urls", help="从直链清单文件下载（每行一个，仅限有权使用/CC0）")
    parser.add_argument("--overwrite", action="store_true", help="覆盖同名文件")
    parser.add_argument("--note", default="", help="来源说明，写入 SOURCES.md")
    args = parser.parse_args()

    if not args.from_dir and not args.urls:
        parser.print_help()
        print("\n请提供 --from-dir 或 --urls 之一。")
        return

    config.BGM_DIR.mkdir(parents=True, exist_ok=True)
    stats = {"ok": 0, "skip": 0, "fail": 0}
    records = []
    if args.from_dir:
        import_dir(args.from_dir, args.overwrite, args.note, records, stats)
    if args.urls:
        import_urls(args.urls, args.overwrite, args.note, records, stats)

    write_sources(records)
    print(f"\n完成：成功 {stats['ok']}，跳过 {stats['skip']}，失败 {stats['fail']}")
    print("目标目录：", config.BGM_DIR)
    print("刷新页面「制作相册」即可选择新导入的背景音乐。")


if __name__ == "__main__":
    main()