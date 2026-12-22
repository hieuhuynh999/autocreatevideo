"""Dựng video dài 1280x720 cho Chủ nhật: các tin Mỹ nổi bật trong ngày/tuần.

Mục tiêu giờ xem để tiến tới 4.000 giờ. Không cắt thành Short.

    python us-daily/lam_dai.py [--day YYYY-MM-DD]
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import os
import sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "output" / "us-daily"
NY = ZoneInfo("America/New_York")


def _load(name: str):
    if name in sys.modules:
        return sys.modules[name]
    spec = importlib.util.spec_from_file_location(name, Path(__file__).with_name(f"{name}.py"))
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def _longer_spoken(item: dict) -> str:
    """Kéo lời mỗi tin để video dài đủ vài phút, vẫn chỉ dùng chữ đã có nguồn."""
    spoken = " ".join((item.get("spoken") or "").split())
    title = (item.get("title") or "").rstrip(".")
    outlet = item.get("outlet") or "the newsroom"
    others = item.get("others") or []
    extra = [
        f"Stay with the facts from {outlet}.",
        f"The headline is the claim: {title}.",
        "The next lines are what that newsroom reported, not a guess from this channel.",
    ]
    if others:
        extra.append(f"{others[0].get('outlet', 'Another newsroom')} also carried a related report: {others[0].get('title', '').rstrip('.')}.")
    elif item.get("confirmed"):
        extra.append("More than one major newsroom is on this story.")
    else:
        extra.append("This video does not invent a second source.")
    extra.append(f"That is {outlet} on {title}.")
    return " ".join(part for part in (spoken, *extra) if part)


def _loudnorm(path: Path) -> None:
    import imageio_ffmpeg
    import subprocess

    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    tmp = path.with_suffix(".norm.mp4")
    proc = subprocess.run(
        [
            ffmpeg, "-y", "-i", str(path),
            "-af", "loudnorm=I=-14:TP=-1.5:LRA=11",
            "-c:v", "copy", "-c:a", "aac", "-b:a", "128k",
            "-movflags", "+faststart", str(tmp),
        ],
        capture_output=True,
        text=True,
    )
    if proc.returncode != 0 or not tmp.exists():
        raise RuntimeError(proc.stderr[-400:] if proc.stderr else "loudnorm failed")
    tmp.replace(path)


def build(when: datetime, folder: Path) -> dict:
    run = _load("run")
    job = _load("job")
    lich = _load("lich")
    groups, _errors = run._load_news()
    _text, ready = run.news_script(when, groups, folder)
    lam_short = _load("lam_short")
    ranked = sorted(ready, key=lam_short._story_score, reverse=True)
    used = [
        item for item in ranked
        if not item["title"].lower().startswith(lam_short.COLD_STARTS)
        or any(word in item["title"].lower() for word in lam_short.HOT_WORDS)
    ][:6]
    if len(used) < 3:
        used = ranked[:6]
    if len(used) < 3:
        raise RuntimeError(f"chỉ có {len(used)} tin có ảnh, cần ít nhất 3 cho video dài")
    for item in used:
        item["spoken"] = _longer_spoken(item)
    video = run._build_news_video(folder, when, used)
    dest = folder / "dai-tuan.mp4"
    if dest.exists():
        dest.unlink()
    video.replace(dest)
    _loudnorm(dest)
    lead = used[0]["title"]
    title = job._title(f"This week in U.S. news: {lead}", when, 100)
    lines = [
        title,
        "",
        "A longer U.S. news briefing. Pictures and headlines belong to the newsrooms named below.",
        "",
    ]
    for index, story in enumerate(used, start=1):
        lines.append(f"{index}. {story['outlet']}: {story['title']}")
        lines.append(story["link"])
    lines += [
        "",
        "This is not advice about your vote or your money.",
        "",
        job._tags(" ".join(story["title"] for story in used), "news"),
    ]
    description = "\n".join(lines)
    times = lich.public_times(when)
    item = {
        "file": str(dest),
        "title": title,
        "description": description,
        "publish_at": times["dai-tuan"].isoformat(),
        "category": "25",
    }
    manifest = folder / "lich.json"
    items = json.loads(manifest.read_text(encoding="utf-8")) if manifest.exists() else []
    items = [row for row in items if Path(row["file"]).name != "dai-tuan.mp4"]
    items.append(item)
    manifest.write_text(json.dumps(items, ensure_ascii=False, indent=2), encoding="utf-8")
    youtube = folder / "youtube.txt"
    block = "\n".join(
        [
            "===== VIDEO DAI TUAN =====",
            f"File: {dest}",
            title,
            "",
            description,
            "",
        ]
    )
    previous = youtube.read_text(encoding="utf-8") if youtube.exists() else ""
    youtube.write_text(previous + ("\n" if previous else "") + block, encoding="utf-8")
    (folder / "dai-tuan.txt").write_text("\n\n".join(story["spoken"] for story in used) + "\n", encoding="utf-8")
    return {"file": dest, "stories": used, "title": title}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--day", default=os.environ.get("US_DAILY_DAY", ""))
    args = parser.parse_args()
    when = datetime.now(NY)
    if args.day:
        when = datetime.strptime(args.day, "%Y-%m-%d").replace(tzinfo=NY, hour=6)
    folder = OUT / when.strftime("%Y-%m-%d")
    folder.mkdir(parents=True, exist_ok=True)
    try:
        result = build(when, folder)
    except Exception as exc:
        print(f"Chưa dựng được video dài: {exc}")
        return 1
    print(f"Video dài: {result['file']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
