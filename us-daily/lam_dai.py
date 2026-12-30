"""Dựng video tổng kết tuần 1280x720 vào Chủ nhật: các tin Mỹ đã đưa trong 7 ngày.

Video phải dài hơn 9 phút để kéo giờ xem. Không cắt thành Short.
Mỗi ngày vẫn chỉ đăng Short. Chủ nhật mới thêm bản tổng kết này.

    python us-daily/lam_dai.py [--day YYYY-MM-DD]
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import os
import sys
import hashlib
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta
from io import BytesIO
from pathlib import Path
from zoneinfo import ZoneInfo

from PIL import Image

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


def _article_excerpt(url: str, limit: int = 70) -> str:
    """Lấy thêm câu từ đúng trang báo RSS đã chọn. Không bịa."""
    if not url:
        return ""
    import re
    import urllib.request

    try:
        req = urllib.request.Request(
            url,
            headers={
                "User-Agent": "Mozilla/5.0 us-daily/1.0"
            },
        )
        html = urllib.request.urlopen(req, timeout=20).read().decode("utf-8", "replace")
    except Exception:
        return ""
    text = re.sub(r"(?is)<script[^>]*>.*?</script>", " ", html)
    text = re.sub(r"(?is)<style[^>]*>.*?</style>", " ", text)
    paras = re.findall(r"(?is)<p[^>]*>(.*?)</p>", text)
    clean = []
    for para in paras:
        line = re.sub(r"<[^>]+>", " ", para)
        line = re.sub(r"\s+", " ", line).strip()
        if len(line.split()) < 12:
            continue
        if any(skip in line.lower() for skip in ("subscribe", "newsletter", "cookie", "sign up", "all rights reserved", "read more")):
            continue
        clean.append(line)
        if sum(len(item.split()) for item in clean) >= limit:
            break
    words = " ".join(clean).split()
    if len(words) < 20:
        return ""
    excerpt = " ".join(words[:limit]).rstrip(",;:")
    if excerpt[-1:] not in ".!?":
        excerpt += "."
    return excerpt


def _longer_spoken(item: dict) -> str:
    """Kéo lời mỗi tin bằng đúng chữ báo đã đăng. Không thêm dữ kiện mới."""
    spoken = " ".join((item.get("spoken") or "").split())
    title = (item.get("title") or "").rstrip(".")
    outlet = item.get("outlet") or "the newsroom"
    excerpt = _article_excerpt(item.get("link") or "", 90)
    others = item.get("others") or []
    if not excerpt:
        for other in others:
            excerpt = _article_excerpt(other.get("link") or "", 90)
            if excerpt:
                excerpt = f"{other.get('outlet', 'Another newsroom')} reported: {excerpt}"
                break
    parts = [spoken]
    if excerpt and excerpt.lower() not in spoken.lower():
        parts.append(excerpt)
    elif item.get("summary"):
        extra = " ".join((item.get("summary") or "").split())
        spoken_now = " ".join(parts).lower()
        head = " ".join(extra.split()[:10]).lower()
        if extra and head not in spoken_now and extra.lower() not in spoken_now and len(extra.split()) >= 12:
            parts.append(extra if extra[-1:] in ".!?" else extra + ".")
    if others:
        parts.append(
            f"{others[0].get('outlet', 'Another newsroom')} also reported: {others[0].get('title', '').rstrip('.')}."
        )
    credit = f"That is {outlet}."
    if credit.lower() not in " ".join(parts).lower():
        parts.append(credit)
    return " ".join(part for part in parts if part)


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


MIN_SECONDS = 541.0
MAX_SECONDS = 890.0


def _week_window(when: datetime) -> tuple[datetime, datetime]:
    end = when.astimezone(NY).replace(hour=0, minute=0, second=0, microsecond=0)
    start = end - timedelta(days=6)
    return start, end


def _story_key(title: str) -> str:
    return " ".join(title.lower().split()).rstrip(".")


def _saved_week(start: datetime, end: datetime) -> list[dict]:
    rows = []
    day = start
    while day <= end:
        path = OUT / day.strftime("%Y-%m-%d") / "tin-tuan.json"
        if path.exists():
            try:
                saved = json.loads(path.read_text(encoding="utf-8"))
            except json.JSONDecodeError:
                saved = []
            for item in saved:
                if item.get("title") and item.get("link"):
                    item = dict(item)
                    item["day"] = item.get("day") or day.strftime("%Y-%m-%d")
                    rows.append(item)
        day += timedelta(days=1)
    return rows


def _feed_week(run, start: datetime, end: datetime) -> list[dict]:
    groups, _errors = run._load_news()
    rows = []
    for group in groups:
        for story in group:
            if story.day and not (start.strftime("%Y-%m-%d") <= story.day <= end.strftime("%Y-%m-%d")):
                continue
            rows.append(
                {
                    "title": story.title,
                    "summary": story.summary,
                    "link": story.link,
                    "outlet": run._family(story.outlet),
                    "author": story.author,
                    "day": story.day,
                    "others": [],
                }
            )
    return rows


def _week_stories(when: datetime, folder: Path) -> list[dict]:
    run = _load("run")
    short = _load("lam_short")
    start, end = _week_window(when)
    pool = _saved_week(start, end) + _feed_week(run, start, end)
    chosen = []
    seen = set()
    for item in pool:
        key = _story_key(item.get("title") or "")
        if not key or key in seen or short._unsafe(item):
            continue
        seen.add(key)
        packed = dict(item)
        packed["fact_beats"] = packed.get("fact_beats") or short._fact_beats(packed)
        chosen.append(packed)
    chosen.sort(key=short._story_score, reverse=True)
    hot = [
        item for item in chosen
        if not item["title"].lower().startswith(short.COLD_STARTS)
        or short._mentions(item["title"], short.HOT_WORDS)
    ]
    return hot or chosen


def _story_spoken(item: dict) -> str:
    outlet = item.get("outlet") or "the newsroom"
    title = (item.get("title") or "").strip().rstrip(".")
    parts = [f"According to {outlet}: {title}."]
    for beat in item.get("fact_beats") or []:
        sentence = " ".join(beat.split())
        if not sentence:
            continue
        if sentence[-1:] not in ".!?":
            sentence += "."
        if sentence.lower().startswith("according to ") or " reported:" in sentence.lower():
            parts.append(sentence)
        else:
            parts.append(f"According to {outlet}: {sentence}")
    author = " ".join((item.get("author") or "").split())
    if author and len(author) <= 70:
        parts.append(f"That is {outlet}, {author}.")
    else:
        parts.append(f"That is {outlet}.")
    return " ".join(parts)


def _landscape_map(short, place: str, dest: Path) -> None:
    canvas = Image.new("RGB", (1280, 720), (238, 228, 206))
    from PIL import ImageDraw

    draw = ImageDraw.Draw(canvas)
    for y in range(90, 660, 36):
        draw.line((70, y, 1210, y), fill=(216, 198, 168), width=1)
    draw.line((120, 40, 120, 690), fill=(188, 78, 74), width=3)
    shape = short.MAP_SHAPES.get(place) or [(0.28, 0.30), (0.58, 0.22), (0.76, 0.40), (0.68, 0.68), (0.40, 0.74), (0.22, 0.52)]
    if place == "singapore":
        land = [(int(430 + x * 280), int(150 + y * 160)) for x, y in short.PENINSULA]
        draw.polygon(land, fill=(232, 220, 196))
        draw.line(land + [land[0]], fill=(120, 104, 82), width=4)
        points = [(int(390 + x * 420), int(250 + y * 220)) for x, y in shape]
    else:
        points = [(int(340 + x * 560), int(140 + y * 420)) for x, y in shape]
    draw.polygon(points, fill=(226, 206, 164))
    ink = points + [points[0]]
    draw.line(ink, fill=(36, 32, 28), width=7)
    short._draw_pen(draw, (points[min(2, len(points) - 1)][0], points[min(2, len(points) - 1)][1] - 8))
    canvas.save(dest, "JPEG", quality=90)


def _weekly_scene(short, story: dict, work: Path, stem: str) -> Path:
    dest = work / f"{stem}-wide.jpg"
    if dest.exists() and dest.stat().st_size > 12_000:
        return dest
    title = story.get("title") or ""
    prompt = ""
    if short._mentions(title, short.ACTION_WORDS):
        place = short._named_place(title)
        where = f" in {place}" if place else ""
        target = "naval shipyard docks" if short._mentions(f"{title} {story.get('summary') or ''}", ("shipyard",)) else "the struck buildings and street"
        prompt = (
            f"horizontal 16:9 news photograph of the reported strike{where}, smoke and fire rising from {target}, "
            "damaged walls, no sky-only shot, no gore, no faces, no text, no letters, no watermark, full frame"
        )
    elif short._beat_kind(title) == "map":
        place = short._named_place(title)
        if place:
            _landscape_map(short, place, dest)
            return dest
    elif not short._mentions(title, short.ACTION_WORDS):
        prompt = short._beat_prompt(title, story).replace("vertical 9:16", "horizontal 16:9").replace("9:16", "16:9")
    if not prompt:
        prompt = (
            f"horizontal 16:9 news illustration of: {title}, no people, no faces, no text, no letters, no watermark"
        )
    seed = int(hashlib.sha1(stem.encode()).hexdigest()[:8], 16) % 1_000_000
    url = (
        "https://image.pollinations.ai/prompt/"
        + urllib.parse.quote(prompt)
        + f"?width=1280&height=720&nologo=true&model=flux&seed={seed}"
    )
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 us-daily/1.0"})
    for attempt in range(5):
        short._wait_image_slot()
        try:
            with urllib.request.urlopen(req, timeout=70) as resp:
                data = resp.read()
            if len(data) > 12_000:
                image = Image.open(BytesIO(data)).convert("RGB")
                short._mark_image_slot()
                if image.width >= 640 and image.height >= 360:
                    image = short._hide_mark(image)
                    image = short._cover(image, 1280, 720)
                    image.save(dest, "JPEG", quality=90)
                    return dest
        except urllib.error.HTTPError as exc:
            print(f"Ảnh tuần {stem} chưa tạo được: HTTP {exc.code}")
            if exc.code == 402:
                time.sleep(short._retry_after(exc))
                continue
        except Exception as exc:
            print(f"Ảnh tuần {stem} chưa tạo được: {exc}")
        time.sleep(2 + attempt)
    fallback = short._scene_path(story)
    return fallback


def _seconds(path: Path) -> float:
    import imageio_ffmpeg
    import re
    import subprocess

    proc = subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-i", str(path)], capture_output=True, text=True, errors="replace")
    match = re.search(r"Duration: (\d+):(\d+):(\d+(?:\.\d+)?)", proc.stderr)
    if not match:
        return 0.0
    hours, minutes, seconds = match.groups()
    return int(hours) * 3600 + int(minutes) * 60 + float(seconds)


def build(when: datetime, folder: Path) -> dict:
    run = _load("run")
    job = _load("job")
    lich = _load("lich")
    short = _load("lam_short")
    start, end = _week_window(when)
    ranked = _week_stories(when, folder)
    if len(ranked) < 3:
        raise RuntimeError(f"chỉ có {len(ranked)} tin trong tuần, cần ít nhất 3 cho video tổng kết")
    used = []
    topic_count: dict[str, int] = {}
    for item in ranked:
        title = item["title"].lower()
        if title.startswith(("live updates", "morning news brief", "watch:")) or " and, " in title:
            continue
        topic = ""
        if "cuba" in title:
            topic = "cuba"
        elif "taiwan" in title:
            topic = "taiwan"
        elif any(word in title for word in ("nvidia", "megaspeed", "chip")):
            topic = "chips"
        if topic and topic_count.get(topic, 0) >= 4:
            continue
        words_now = set(re.findall(r"[a-z]{4,}", title))
        close = False
        for old in used:
            old_words = set(re.findall(r"[a-z]{4,}", old["title"].lower()))
            if words_now and old_words and len(words_now & old_words) / len(words_now | old_words) >= 0.42:
                close = True
                break
        if close:
            continue
        item["spoken"] = _story_spoken(item)
        used.append(item)
        if topic:
            topic_count[topic] = topic_count.get(topic, 0) + 1
        words = sum(len(story["spoken"].split()) for story in used)
        if words >= 1500 and len(used) >= 8:
            break
    if len(used) < 3:
        raise RuntimeError("không đủ tin có nguồn để tổng kết tuần")
    work = folder / "anh-tuan"
    work.mkdir(parents=True, exist_ok=True)
    (folder / "anh").mkdir(parents=True, exist_ok=True)
    for index, item in enumerate(used):
        item["scene"] = str(_weekly_scene(short, item, work, f"tuan-{index:02d}"))
    lead = used[0]["title"].rstrip(".")
    intro = (
        f"This is the U.S. news week from {start.strftime('%B')} {start.day} "
        f"to {end.strftime('%B')} {end.day}. The lead story: {lead}."
    )
    close = "That is this week's U.S. news. Subscribe for tomorrow's top story. Not advice about your vote or your money."
    video = run._build_news_video(folder, when, used, intro=intro, close=close)
    dest = folder / "dai-tuan.mp4"
    if dest.exists():
        dest.unlink()
    video.replace(dest)
    _loudnorm(dest)
    length = _seconds(dest)
    if length <= 540:
        raise RuntimeError(f"video tổng kết tuần dài {length:.0f}s, cần hơn 9 phút")
    if length > 900:
        raise RuntimeError(f"video tổng kết tuần dài {length:.0f}s, quá 15 phút")
    title = job._title(f"This Week in U.S. News: {lead}", when, 100)
    lines = [
        title,
        "",
        f"U.S. news from {start.strftime('%B')} {start.day} to {end.strftime('%B')} {end.day}. Headlines and summaries belong to the newsrooms named below. On-screen pictures are original channel graphics.",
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
