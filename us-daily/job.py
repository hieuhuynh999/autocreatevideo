"""Dựng bốn video trong ngày rồi hẹn giờ công khai.

Bản tin 8:00, Short tin 12:00, bài tiền 16:00, Short tiền 20:00 giờ miền Đông.
Cờ --dang gọi len_lich.py bằng token. Không mở Chrome, không gõ mật khẩu.
Thiếu YOUTUBE_CLIENT_ID, YOUTUBE_CLIENT_SECRET hoặc YOUTUBE_REFRESH_TOKEN
thì để bốn file và phần chữ trong artifacts rồi dừng.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import os
import re
import shutil
import smtplib
import ssl
import subprocess
import sys
import time
from email.message import EmailMessage
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "output" / "us-daily"
NY = ZoneInfo("America/New_York")
VN = ZoneInfo("Asia/Ho_Chi_Minh")
PYTHON = sys.executable
MAIL_TO = "huynhtronghieuiuh@gmail.com"


def _wait_for_new_york_morning() -> None:
    now = datetime.now(NY)
    target = now.replace(hour=4, minute=0, second=0, microsecond=0)
    if now >= target:
        return
    delay = (target - now).total_seconds()
    if delay > 2 * 60 * 60:
        return
    print(f"Cho den 4:00 sang New York, con {int(delay)} giay.")
    time.sleep(delay)


def _title(sentence: str, when: datetime, total: int = 100) -> str:
    stamp = when.strftime("%b ") + str(when.day)
    suffix = f" | {stamp}"
    sentence = sentence.rstrip(".")
    limit = total - len(suffix)
    if len(sentence) > limit:
        cut = sentence[:limit].rsplit(" ", 1)[0].rstrip(" ,:;-")
        weak = {"a", "an", "the", "of", "to", "in", "on", "for", "and", "or", "as", "at", "by", "with", "under", "over", "after", "from", "into", "its", "their", "his", "her"}
        words = cut.split()
        while len(words) > 3 and words[-1].lower() in weak:
            words.pop()
        cut = " ".join(words).rstrip(" ,:;-")
        sentence = cut or sentence[:limit]
    return sentence + suffix


def _tags(text: str, kind: str) -> str:
    words = text.lower()
    if kind == "finance":
        picked = ["#PersonalFinance", "#MoneyTips"]
        if any(item in words for item in ("card", "debt", "apr", "percent")):
            picked.append("#CreditCard")
        if "grocery" in words:
            picked.append("#Groceries")
        if any(item in words for item in ("paycheck", "budget", "split")):
            picked.append("#Budget")
        if any(item in words for item in ("emergency", "saving")):
            picked.append("#Savings")
        if any(item in words for item in ("fund", "invest")):
            picked.append("#Investing")
        picked.append("#USFinance")
    else:
        picked = ["#USNews", "#NewsBriefing"]
        if any(item in words for item in ("congress", "chamber")):
            picked.append("#Congress")
        if "midterm" in words:
            picked.append("#Midterms")
        if "trump" in words:
            picked.append("#Trump")
        if "iran" in words:
            picked.append("#Iran")
        if "hong kong" in words:
            picked.append("#HongKong")
        if any(item in words for item in ("vatican", "pope", "dylan")):
            picked.append("#Vatican")
    chosen: list[str] = []
    for tag in picked:
        if tag not in chosen:
            chosen.append(tag)
    return " ".join(chosen[:8])


def _secret(name: str) -> str:
    value = os.environ.get(name, "").strip()
    if value:
        return value
    path = ROOT / ".env"
    if not path.exists():
        return ""
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith(name + "="):
            return line.split("=", 1)[1].strip().strip('"').strip("'")
    return ""


def send_mail(when: datetime, body: str, subject: str = "", attach: Path | None = None) -> str:
    password = _secret("MAIL_APP_PASSWORD").replace(" ", "")
    sender = _secret("MAIL_FROM") or MAIL_TO
    if not password:
        return "Chua gui mail: file .env chua co MAIL_APP_PASSWORD."
    message = EmailMessage()
    message["Subject"] = subject or f"Đăng bài {when.strftime('%Y-%m-%d')}: title, description, hashtag"
    message["From"] = sender
    message["To"] = MAIL_TO
    message.set_content(body)
    if attach is not None and attach.exists():
        message.add_attachment(attach.read_bytes(), maintype="image", subtype="jpeg", filename=attach.name)
    context = ssl.create_default_context()
    last = None
    for attempt in range(4):
        try:
            if attempt % 2 == 0:
                smtp = smtplib.SMTP_SSL("smtp.gmail.com", 465, context=context, timeout=60)
            else:
                smtp = smtplib.SMTP("smtp.gmail.com", 587, timeout=60)
                smtp.starttls(context=context)
            with smtp:
                smtp.login(sender, password)
                smtp.send_message(message)
            return f"Da gui mail toi {MAIL_TO}"
        except (smtplib.SMTPException, OSError) as exc:
            last = exc
            time.sleep(20 * (attempt + 1))
    raise last


def _report(folder: Path, when: datetime, ok: bool, detail: str) -> None:
    day = when.strftime("%Y-%m-%d")
    done = folder / "da-dang.txt"
    posted = done.read_text(encoding="utf-8").splitlines() if done.exists() else []
    lines = [
        f"Ngày New York: {day}",
        f"Kết quả: {'ĐĂNG THÀNH CÔNG' if ok else 'ĐĂNG KHÔNG ĐƯỢC'}",
        "",
        "Video đã hẹn giờ trên kênh AMERICAN DATA DAILY:",
        *([f"- {name}" for name in posted] or ["- chưa có video nào"]),
        "",
        detail,
        "",
        "Studio: https://studio.youtube.com/channel/UCE056WfiFMV6k4N5irnIDnA/videos",
    ]
    youtube = folder / "youtube.txt"
    if youtube.exists():
        lines += ["", "----- Tiêu đề, mô tả, hashtag -----", youtube.read_text(encoding="utf-8")]
    subject = f"[{'OK' if ok else 'LỖI'}] Đăng YouTube ngày {day}"
    shot = None if ok else folder / "studio-dang.jpg"
    try:
        print(send_mail(when, "\n".join(lines), subject, shot))
    except Exception as exc:
        print(f"Chua gui mail: {exc.__class__.__name__}")


def _run(script: str, day: str) -> int:
    env = dict(**{key: value for key, value in __import__("os").environ.items()})
    env["PYTHONUTF8"] = "1"
    env["US_DAILY_DAY"] = day
    proc = subprocess.run([PYTHON, "-u", str(ROOT / "us-daily" / script)], cwd=ROOT, env=env)
    return proc.returncode


VIDEOS = (
    ("tin", "vi-du-tin.mp4", "25"),
    ("short-tin", "short-tin.mp4", "25"),
    ("tien", "tai-chinh-1.mp4", "27"),
    ("short-tien", "short-tien.mp4", "27"),
)
ARTIFACTS = Path("/opt/cursor/artifacts")
TOKEN_NAMES = ("YOUTUBE_CLIENT_ID", "YOUTUBE_CLIENT_SECRET", "YOUTUBE_REFRESH_TOKEN")


def _module(name: str):
    spec = importlib.util.spec_from_file_location(name, ROOT / "us-daily" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def _tokens_ready() -> bool:
    return all(_secret(name) for name in TOKEN_NAMES)


def _stories(folder: Path) -> list[dict]:
    path = folder / "tin.json"
    if not path.exists():
        return []
    return json.loads(path.read_text(encoding="utf-8"))


def _news_description(stories: list[dict]) -> str:
    lines = [
        "Today's U.S. briefing from PBS NewsHour, the New York Times, and NPR.",
        "",
        "In this video:",
    ]
    for index, story in enumerate(stories, start=1):
        lines.append(f"{index}. {story['outlet']}: {story['title']}")
        lines.append(story["link"])
    lines += [
        "",
        "Pictures and headlines belong to the newsrooms named in the video.",
        "The words are the headline and the feed summary. This is not advice about your vote or your money.",
        "",
        _tags(" ".join(story["title"] for story in stories), "news"),
    ]
    return "\n".join(lines)


def _money_description(item: dict) -> str:
    lines = [
        item["title"],
        "",
        f"Source: {item['source']}",
        "",
        "This is one household example. This is not personal financial advice.",
        "",
        _tags(item["title"] + " " + item["spoken"], "finance"),
    ]
    return "\n".join(lines)


def _write_pack(folder: Path, when: datetime, stories: list[dict], money: dict) -> None:
    lich = _module("lich")
    times = lich.public_times(when)
    lead = stories[0]["title"] if stories else "U.S. briefing"
    news_title = _title(lead, when, 100)
    news_short = _title(lead, when, 90) + " #Shorts"
    money_title = _title(money["title"], when, 100)
    money_short = _title(money["title"], when, 90) + " #Shorts"
    news_body = _news_description(stories)
    money_body = _money_description(money)
    short_news = news_body + "\n\n#Shorts"
    short_money = money_body + "\n\n#Shorts"
    files = {
        "tin": (folder / "vi-du-tin.mp4", news_title, news_body),
        "short-tin": (folder / "short-tin.mp4", news_short, short_news),
        "tien": (folder / "tai-chinh-1.mp4", money_title, money_body),
        "short-tien": (folder / "short-tien.mp4", money_short, short_money),
    }
    items = []
    blocks = [
        f"Ngày New York: {when.strftime('%Y-%m-%d')}",
        "Kênh UCE056WfiFMV6k4N5irnIDnA. Đánh dấu không dành cho trẻ em (madeForKids: false).",
        "Thứ tự: bản tin 8:00, Short tin 12:00, bài tiền 16:00, Short tiền 20:00 giờ America/New_York.",
        "",
    ]
    labels = {
        "tin": "BẢN TIN",
        "short-tin": "SHORT TIN",
        "tien": "BÀI TIỀN",
        "short-tien": "SHORT TIỀN",
    }
    for name, _filename, category in VIDEOS:
        path, title, description = files[name]
        stamp = times[name]
        items.append(
            {
                "file": str(path),
                "title": title,
                "description": description,
                "publish_at": stamp.isoformat(),
                "category": category,
                "madeForKids": False,
            }
        )
        blocks += [
            f"===== {labels[name]} =====",
            f"File: {path.name}",
            f"Giờ công khai: {stamp.strftime('%Y-%m-%d %H:%M %Z')}",
            "Không dành cho trẻ em.",
            title,
            "",
            description,
            "",
        ]
    (folder / "lich.json").write_text(json.dumps(items, ensure_ascii=False, indent=2), encoding="utf-8")
    (folder / "youtube.txt").write_text("\n".join(blocks), encoding="utf-8")


def _copy_artifacts(folder: Path, day: str) -> None:
    ARTIFACTS.mkdir(parents=True, exist_ok=True)
    mapping = {
        "vi-du-tin.mp4": f"tin-{day}.mp4",
        "short-tin.mp4": f"short-tin-{day}.mp4",
        "tai-chinh-1.mp4": f"tien-{day}.mp4",
        "short-tien.mp4": f"short-tien-{day}.mp4",
    }
    for source, dest in mapping.items():
        src = folder / source
        if src.exists():
            shutil.copy2(src, ARTIFACTS / dest)
            print(f"Artifact {dest}")
    text = folder / "youtube.txt"
    if text.exists():
        shutil.copy2(text, ARTIFACTS / f"youtube-{day}.txt")
        print(f"Artifact youtube-{day}.txt")


def _probe(path: Path) -> dict:
    import imageio_ffmpeg

    proc = subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-i", str(path)], capture_output=True, text=True, errors="replace")
    text = proc.stderr
    info = {"audio": "Audio:" in text, "size": None, "duration": None, "fps": None}
    match = re.search(r"Duration: (\d+):(\d+):(\d+(?:\.\d+)?)", text)
    if match:
        hours, minutes, seconds = match.groups()
        info["duration"] = int(hours) * 3600 + int(minutes) * 60 + float(seconds)
    size = re.search(r"Video:.*?(\d{3,5})x(\d{3,5})", text)
    if size:
        info["size"] = (int(size.group(1)), int(size.group(2)))
    fps = re.search(r"(\d+(?:\.\d+)?) fps", text)
    if fps:
        info["fps"] = float(fps.group(1))
    return info


def _sanity(folder: Path) -> tuple[bool, str]:
    expect = {
        "vi-du-tin.mp4": ((1280, 720), 30, 20),
        "tai-chinh-1.mp4": ((1280, 720), 20, 20),
        "short-tin.mp4": ((1080, 1920), 30, 29),
        "short-tien.mp4": ((1080, 1920), 30, 29),
    }
    lines = ["KIỂM TRA BỐN VIDEO"]
    bad = 0
    for name, (shape, minimum, min_fps) in expect.items():
        path = folder / name
        if not path.exists():
            lines.append(f"- {name} thiếu file")
            bad += 1
            continue
        info = _probe(path)
        problems = []
        if info["size"] != shape:
            problems.append(f"khung {info['size']}, cần {shape[0]}x{shape[1]}")
        duration = info["duration"] or 0
        if duration < minimum:
            problems.append(f"dài {duration:.1f}s, dưới {minimum}s")
        if name.startswith("short") and not (30 <= duration <= 40):
            problems.append(f"Short dài {duration:.1f}s, cần khoảng 35s")
        if not info["fps"] or info["fps"] < min_fps:
            problems.append(f"{info['fps']} fps, cần ít nhất {min_fps}")
        if not info["audio"]:
            problems.append("không có tiếng")
        if problems:
            bad += 1
            lines.append(f"- {name} CHẶN: {'; '.join(problems)}")
        else:
            lines.append(f"- {name} ĐẠT {info['size'][0]}x{info['size'][1]}, {duration:.1f}s, {info['fps']:.0f} fps")
    stories = _stories(folder)
    outlets = {item.get("outlet", "") for item in stories}
    if not {"PBS NewsHour", "New York Times", "NPR"} <= outlets:
        bad += 1
        lines.append(f"- bản tin thiếu một trong ba báo: {', '.join(sorted(outlets)) or 'không có bài'}")
    else:
        lines.append(f"- bản tin {len(stories)} bài có ảnh từ PBS NewsHour, New York Times và NPR")
    money = folder / "finance-1.txt"
    if money.exists():
        script = money.read_text(encoding="utf-8").lower()
        if "not personal financial advice" not in script:
            bad += 1
            lines.append("- bài tiền thiếu câu not personal financial advice")
    lines.append("ĐẠT" if bad == 0 else f"CHẶN {bad} mục")
    report = "\n".join(lines)
    (folder / "kiem-dinh.txt").write_text(report + "\n", encoding="utf-8")
    print(report)
    return bad == 0, report


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--titles-only", action="store_true")
    parser.add_argument("--now", action="store_true")
    parser.add_argument("--day", default="")
    parser.add_argument("--dang", action="store_true")
    args = parser.parse_args()
    if not args.now and not args.titles_only:
        _wait_for_new_york_morning()
    when = datetime.now(NY)
    if args.day:
        when = datetime.strptime(args.day, "%Y-%m-%d").replace(tzinfo=NY)
    day = when.strftime("%Y-%m-%d")
    folder = OUT / day
    folder.mkdir(parents=True, exist_ok=True)
    log = OUT / "lich.log"
    started = datetime.now(VN).strftime("%Y-%m-%d %H:%M")
    if not args.titles_only:
        news_code = money_code = 1
        for attempt in range(3):
            if attempt:
                print(f"Dựng lại lần {attempt + 1}...")
                time.sleep(15 * attempt)
            if not (folder / "vi-du-tin.mp4").exists():
                news_code = _run("run.py", day)
            else:
                news_code = 0
            if not (folder / "tai-chinh-1.mp4").exists():
                money_code = _run("tien.py", day)
            else:
                money_code = 0
            with log.open("a", encoding="utf-8") as handle:
                handle.write(f"{started} tin={news_code} tien={money_code} try={attempt + 1} day={day}\n")
            if (folder / "vi-du-tin.mp4").exists() and (folder / "tai-chinh-1.mp4").exists():
                break
        if not (folder / "vi-du-tin.mp4").exists() or not (folder / "tai-chinh-1.mp4").exists():
            print("Chưa dựng đủ bản tin và bài tiền.")
            return 1
        cutter = _module("cat_short")
        cutter.cut(folder / "vi-du-tin.mp4", folder / "short-tin.mp4", 35)
        cutter.cut(folder / "tai-chinh-1.mp4", folder / "short-tien.mp4", 35)
    run = _module("run")
    money = run.finance_one(when)
    _write_pack(folder, when, _stories(folder), money)
    passed, verdict = _sanity(folder)
    _copy_artifacts(folder, day)
    if not passed:
        print("Bốn file đã nằm trong artifacts, nhưng kiểm tra chưa đạt. Không hẹn giờ.")
        return 1
    if not args.dang:
        print("Chưa hẹn giờ. Thêm --dang để hẹn bằng token. Không mở Chrome.")
        return 0
    if not _tokens_ready():
        missing = [name for name in TOKEN_NAMES if not _secret(name)]
        note = (
            "Chưa hẹn giờ vì thiếu "
            + ", ".join(missing)
            + ". Đã để bốn video và phần chữ trong artifacts. Không gõ mật khẩu Google. Không in token."
        )
        print(note)
        text = folder / "youtube.txt"
        if text.exists():
            with text.open("a", encoding="utf-8") as handle:
                handle.write("\n" + note + "\n")
            shutil.copy2(text, ARTIFACTS / f"youtube-{day}.txt")
        return 0
    code = _module("len_lich").schedule(folder)
    print(f"Kênh UCE056WfiFMV6k4N5irnIDnA, madeForKids false, mã hẹn {code}.")
    return code


def _clean_posted(folder: Path) -> None:
    """Xóa video đã qua kiểm định và đã đăng. Video chưa đăng được thì giữ lại."""
    done = folder / "da-dang.txt"
    posted = set(done.read_text(encoding="utf-8").splitlines()) if done.exists() else set()
    removed = []
    for name in sorted(posted):
        path = folder / name
        if path.exists():
            path.unlink()
            removed.append(name)
    if {"short-tin.mp4", "short-tien.mp4"} <= posted:
        for leftover in [*folder.glob("*.mp4"), *folder.glob("*.mp3"), *folder.glob("*.wav"), *folder.glob("*.jpg")]:
            leftover.unlink()
            removed.append(leftover.name)
        if (folder / "anh").exists():
            shutil.rmtree(folder / "anh", ignore_errors=True)
            removed.append("anh")
    if removed:
        print(f"Đã xóa {len(removed)} file đã đăng trong {folder.name}.")


if __name__ == "__main__":
    sys.exit(main())
