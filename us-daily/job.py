"""Dựng bốn video trong ngày rồi hẹn giờ công khai.

Bản tin ngang 8:00, Short tin 12:00, bài tiền 16:00, Short tiền 20:00 giờ miền Đông.
Cờ --dang gọi len_lich.py bằng token. Không mở Chrome, không gõ mật khẩu.
Thiếu token thì chép bốn file và phần chữ vào artifacts rồi dừng.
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
ARTIFACTS = Path("/opt/cursor/artifacts")
NY = ZoneInfo("America/New_York")
VN = ZoneInfo("Asia/Ho_Chi_Minh")
PYTHON = sys.executable
MAIL_TO = "huynhtronghieuiuh@gmail.com"
CHANNEL = "UCE056WfiFMV6k4N5irnIDnA"
YOUTUBE_KEYS = ("YOUTUBE_CLIENT_ID", "YOUTUBE_CLIENT_SECRET", "YOUTUBE_REFRESH_TOKEN")
PACK = (
    ("vi-du-tin.mp4", "tin", "25"),
    ("short-tin.mp4", "short-tin", "25"),
    ("tai-chinh-1.mp4", "tien", "27"),
    ("short-tien.mp4", "short-tien", "27"),
)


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
        if any(item in words for item in ("credit card", "card balance", "apr")):
            picked.append("#CreditCard")
        if "grocery" in words:
            picked.append("#Groceries")
        if any(item in words for item in ("paycheck", "budget", "split")):
            picked.append("#Budget")
        if any(item in words for item in ("emergency", "saving")):
            picked.append("#Savings")
        if "invest" in words and "emergency fund" not in words:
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


def _youtube_ready() -> bool:
    return all(_secret(name) for name in YOUTUBE_KEYS)


def _section(text: str, label: str) -> str:
    match = re.search(rf"{label}\n(.*?)(?:\n[A-Z][A-Z ]+\n|\Z)", text, re.S)
    return match.group(1).strip() if match else ""


def _stories(folder: Path) -> list[dict]:
    text = (folder / "news.txt").read_text(encoding="utf-8") if (folder / "news.txt").exists() else ""
    description = _section(text, "DESCRIPTION")
    stories = []
    lines = description.splitlines()
    for index, line in enumerate(lines):
        match = re.match(r"\d+\. ([^:]+): (.+)", line.strip())
        if not match:
            continue
        link = lines[index + 1].strip() if index + 1 < len(lines) else ""
        stories.append({"outlet": match.group(1).strip(), "title": match.group(2).strip(), "link": link})
    return stories


def _finance(folder: Path) -> dict:
    text = (folder / "finance-1.txt").read_text(encoding="utf-8") if (folder / "finance-1.txt").exists() else ""
    title = ""
    for line in text.splitlines():
        if line.startswith("TITLE"):
            continue
        if line.strip():
            title = line.strip()
            break
    return {"title": title, "source": _section(text, "Sources:"), "spoken": _section(text, "SPOKEN SCRIPT")}


def _write_schedule(folder: Path, when: datetime) -> None:
    spec = importlib.util.spec_from_file_location("lich", ROOT / "us-daily" / "lich.py")
    lich = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(lich)
    times = lich.public_times(when)
    row = lich.row_for(when)
    stories = _stories(folder)
    finance = _finance(folder)
    money_title = finance["title"] or row.get("title") or row.get("key", "money")
    lead = stories[0]["title"] if stories else "U.S. briefing"
    news_lines = [lead, "", "Stories with the picture from the article:"]
    for index, story in enumerate(stories, start=1):
        news_lines.append(f"{index}. {story['outlet']}: {story['title']}")
        if story["link"]:
            news_lines.append(story["link"])
    news_lines += [
        "",
        "Pictures and headlines belong to PBS NewsHour, the New York Times, and NPR.",
        "This is not advice about your vote or your money.",
        "",
        _tags(" ".join(story["title"] for story in stories), "news"),
    ]
    news_description = "\n".join(news_lines)
    money_lines = [
        money_title,
        "",
        f"Source: {row.get('source') or finance['source']}",
        "",
        "This is not personal financial advice.",
        "",
        _tags(money_title + " " + finance["spoken"], "finance"),
    ]
    money_description = "\n".join(money_lines)
    files = {
        "tin": folder / "vi-du-tin.mp4",
        "short-tin": folder / "short-tin.mp4",
        "tien": folder / "tai-chinh-1.mp4",
        "short-tien": folder / "short-tien.mp4",
    }
    labels = {
        "tin": "BẢN TIN",
        "short-tin": "SHORT TIN",
        "tien": "BÀI TIỀN",
        "short-tien": "SHORT TIỀN",
    }
    items = []
    blocks = [
        f"Ngày New York: {when.strftime('%Y-%m-%d')}",
        "Bốn video: bản tin 8:00, Short tin 12:00, bài tiền 16:00, Short tiền 20:00 giờ miền Đông.",
        f"Kênh: {CHANNEL}",
        "Không dành cho trẻ em.",
        "",
    ]
    for name, slot, category in PACK:
        short = slot.startswith("short")
        base = _title(lead if slot.endswith("tin") or slot == "tin" else money_title, when, 70 if short else 100)
        if slot == "tin":
            base = _title(lead, when, 100)
        elif slot == "tien":
            base = _title(money_title, when, 100)
        elif slot == "short-tin":
            base = _title(lead, when, 70) + " #Shorts"
        else:
            base = _title(money_title, when, 92) + " #Shorts"
        description = news_description if "tin" in slot else money_description
        if short and "#Shorts" not in description:
            description += "\n#Shorts"
        publish = times[slot]
        items.append(
            {
                "file": str(files[slot]),
                "title": base,
                "description": description,
                "publish_at": publish.isoformat(),
                "category": category,
                "madeForKids": False,
            }
        )
        blocks += [
            f"===== {labels[slot]} =====",
            f"File: {files[slot]}",
            f"Giờ công khai: {publish.strftime('%Y-%m-%d %H:%M %Z')}",
            "Không dành cho trẻ em.",
            base,
            "",
            description,
            "",
        ]
    (folder / "lich.json").write_text(json.dumps(items, ensure_ascii=False, indent=2), encoding="utf-8")
    (folder / "youtube.txt").write_text("\n".join(blocks), encoding="utf-8")
    (folder / "short-tin.txt").write_text(_section((folder / "news.txt").read_text(encoding="utf-8"), "SPOKEN SCRIPT") + "\n", encoding="utf-8")
    (folder / "short-tien.txt").write_text(finance["spoken"] + "\n", encoding="utf-8")


def _loudness(path: Path) -> float | None:
    spec = importlib.util.spec_from_file_location("kiem_dinh", ROOT / "us-daily" / "kiem_dinh.py")
    checker = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(checker)
    return checker._loudness(path)


def _normalize(path: Path) -> None:
    import imageio_ffmpeg

    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    dest = path.with_suffix(".norm.mp4")
    proc = subprocess.run(
        [
            ffmpeg, "-y", "-i", str(path),
            "-af", "loudnorm=I=-16:TP=-1.5:LRA=11",
            "-c:v", "copy", "-c:a", "aac", "-b:a", "160k",
            "-movflags", "+faststart",
            str(dest),
        ],
        capture_output=True,
        text=True,
    )
    if proc.returncode == 0 and dest.exists():
        dest.replace(path)
    else:
        dest.unlink(missing_ok=True)


def _build(folder: Path, day: str) -> bool:
    for name, script in (("vi-du-tin.mp4", "run.py"), ("tai-chinh-1.mp4", "tien.py")):
        for attempt in range(3):
            if (folder / name).exists() and (folder / name).stat().st_size > 100_000:
                break
            if attempt:
                print(f"Dựng lại {script} (lần {attempt + 1}).")
                time.sleep(15 * attempt)
            _run(script, day)
        if not (folder / name).exists():
            print(f"Chưa có {name}")
            return False
        loud = _loudness(folder / name)
        if loud is None or not (-20.0 <= loud <= -9.0):
            print(f"Chỉnh độ to {name}.")
            _normalize(folder / name)
    spec = importlib.util.spec_from_file_location("cat_short", ROOT / "us-daily" / "cat_short.py")
    cutter = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(cutter)
    cutter.cut(folder / "vi-du-tin.mp4", folder / "short-tin.mp4", 35)
    cutter.cut(folder / "tai-chinh-1.mp4", folder / "short-tien.mp4", 35)
    return (folder / "short-tin.mp4").exists() and (folder / "short-tien.mp4").exists()


def _stash(folder: Path, day: str) -> None:
    ARTIFACTS.mkdir(parents=True, exist_ok=True)
    names = {
        "vi-du-tin.mp4": f"tin-{day}.mp4",
        "short-tin.mp4": f"short-tin-{day}.mp4",
        "tai-chinh-1.mp4": f"tien-{day}.mp4",
        "short-tien.mp4": f"short-tien-{day}.mp4",
    }
    for src, dest in names.items():
        shutil.copy2(folder / src, ARTIFACTS / dest)
    shutil.copy2(folder / "youtube.txt", ARTIFACTS / f"youtube-{day}.txt")
    print(f"Đã để bốn video và youtube-{day}.txt trong {ARTIFACTS}")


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
    done = folder / "da-dang.txt"
    posted_before = set(done.read_text(encoding="utf-8").splitlines()) if done.exists() else set()
    if {"vi-du-tin.mp4", "short-tin.mp4", "tai-chinh-1.mp4", "short-tien.mp4"} <= posted_before:
        print(f"Ngày {day} đã đăng đủ 4 video. Không dựng lại.")
        return 0
    if not _build(folder, day):
        print(f"Chưa dựng đủ bốn video trong {folder}")
        return 1
    _write_schedule(folder, when)
    with log.open("a", encoding="utf-8") as handle:
        handle.write(f"{started} bon-video=0 day={day}\n")
    spec = importlib.util.spec_from_file_location("kiem_dinh", ROOT / "us-daily" / "kiem_dinh.py")
    checker = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(checker)
    try:
        passed, verdict = checker.check(folder)
    except Exception as exc:
        passed, verdict = False, f"KIỂM ĐỊNH bị lỗi: {exc.__class__.__name__}."
    print(verdict)
    if not args.dang:
        print("Đã dựng bốn video. Thêm --dang để hẹn giờ bằng token, không mở Chrome.")
        return 0 if passed else 1
    if not _youtube_ready():
        _stash(folder, day)
        print(
            "Thiếu token. Chưa hẹn giờ vì máy chưa có YOUTUBE_CLIENT_ID, "
            "YOUTUBE_CLIENT_SECRET hoặc YOUTUBE_REFRESH_TOKEN. Không gõ mật khẩu."
        )
        print(f"Kênh {CHANNEL} chưa được hẹn 8:00, 12:00, 16:00, 20:00 giờ miền Đông.")
        return 0 if passed else 1
    if not passed:
        print("Kiểm định chưa đạt. Không hẹn giờ.")
        return 1
    spec = importlib.util.spec_from_file_location("len_lich", ROOT / "us-daily" / "len_lich.py")
    uploader = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(uploader)
    code = uploader.schedule(folder)
    if code != 0:
        _stash(folder, day)
        print("Hẹn giờ không xong. Bốn file nằm trong artifacts.")
        return code
    (folder / "da-dang.txt").write_text(
        "vi-du-tin.mp4\nshort-tin.mp4\ntai-chinh-1.mp4\nshort-tien.mp4\n",
        encoding="utf-8",
    )
    _report(folder, when, True, "Đủ bốn video: 8:00, 12:00, 16:00 và 20:00 giờ miền Đông. Không dành cho trẻ em.")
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
    if {"vi-du-tin.mp4", "short-tin.mp4", "tai-chinh-1.mp4", "short-tien.mp4"} <= posted:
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
