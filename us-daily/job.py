"""Dựng bốn video trong ngày rồi hẹn giờ công khai nếu đã có token YouTube.

Bản tin ngang 8:00, Short tin 12:00, bài tiền 16:00, Short tiền 20:00
giờ America/New_York. Short cắt khoảng 35 giây đầu của video ngang.
Cờ --dang chỉ gọi len_lich.py. Không mở Chrome, không gõ mật khẩu.
Thiếu token thì để file trong artifacts và dừng.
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
        # Bài 50/30/20 nhắc quỹ khẩn cấp và chữ housing trong lát nhu cầu.
        # Hashtag vẫn là ngân sách, không phải nhà hay quỹ.
        paycheck_split = "needs are half" in words and "50, 30, 20" in words
        if paycheck_split:
            picked += ["#Budget", "#USFinance"]
            chosen: list[str] = []
            for tag in picked:
                if tag not in chosen:
                    chosen.append(tag)
            return " ".join(chosen[:8])
        # Trần IRA nhắc 401(k) như một trần khác, và nhắc paycheck khi chia số tiền gửi.
        # Hashtag vẫn là tài chính hộ gia đình, không phải ngân sách hay thẻ.
        if re.search(r"\bira\b", words):
            picked.append("#USFinance")
            chosen = []
            for tag in picked:
                if tag not in chosen:
                    chosen.append(tag)
            return " ".join(chosen[:8])
        # Trần 401(k) nhắc paycheck khi lương không đủ. Đó không phải bài ngân sách.
        if "401(k)" in words or "401k" in words:
            picked.append("#USFinance")
            chosen = []
            for tag in picked:
                if tag not in chosen:
                    chosen.append(tag)
            return " ".join(chosen[:8])
        emergency = "emergency" in words
        card = any(item in words for item in ("credit card", "card balance", " apr", "apr ")) and not emergency
        housing = any(item in words for item in ("mortgage", "down payment", "housing")) and not emergency
        if card and not housing:
            picked.append("#CreditCard")
        if housing and not card:
            picked.append("#Housing")
        if not emergency and any(item in words for item in ("grocery", "supermarket", "receipt")):
            picked.append("#Groceries")
        # Bài tiền gửi 200 đô nhắc paycheck như điều kiện, không phải bài ngân sách.
        contribution = "index fund" in words or "your own money" in words
        if not emergency and not contribution and any(item in words for item in ("paycheck", "budget", "split")):
            picked.append("#Budget")
        if emergency or any(item in words for item in ("emergency", "saving")):
            picked.append("#Savings")
        if not emergency and any(item in words for item in ("index fund", "invest")):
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


PACK = (
    ("vi-du-tin.mp4", "tin", "25"),
    ("short-tin.mp4", "short-tin", "25"),
    ("tai-chinh-1.mp4", "tien", "27"),
    ("short-tien.mp4", "short-tien", "27"),
)
TOKEN_NAMES = ("YOUTUBE_CLIENT_ID", "YOUTUBE_CLIENT_SECRET", "YOUTUBE_REFRESH_TOKEN")
ART = Path("/opt/cursor/artifacts")


def _tokens_ready() -> bool:
    return all(_secret(name) for name in TOKEN_NAMES)


def _stories(folder: Path) -> list[tuple[str, str]]:
    review = folder / "review.md"
    if not review.exists():
        return []
    found = []
    for line in review.read_text(encoding="utf-8").splitlines():
        match = re.match(r"\s+- (.+?): (.+) \((?:hai nguồn|một nguồn)\)\s*$", line)
        if match:
            found.append((match.group(1).strip(), match.group(2).strip()))
    return found


def _section(path: Path, label: str) -> str:
    if not path.exists():
        return ""
    text = path.read_text(encoding="utf-8")
    marker = label + "\n"
    if marker not in text:
        return ""
    return text.split(marker, 1)[1].split("\n\n", 1)[0].strip()


def _source_lines(path: Path) -> list[str]:
    if not path.exists():
        return []
    text = path.read_text(encoding="utf-8")
    if "Sources:\n" not in text:
        return []
    return [line for line in text.split("Sources:\n", 1)[1].split("\n\n", 1)[0].splitlines() if line.strip()]


def _write_schedule(folder: Path, when: datetime) -> None:
    lich = importlib.util.spec_from_file_location("lich", ROOT / "us-daily" / "lich.py")
    module = importlib.util.module_from_spec(lich)
    lich.loader.exec_module(module)
    times = module.public_times(when)
    row = module.row_for(when)
    stories = _stories(folder)
    lead = stories[0][1] if stories else f"U.S. briefing for {when.strftime('%B')} {when.day}"
    news_title = _title(lead, when, 100)
    news_short_title = _title(lead, when, 92) + " #Shorts"
    money_title_raw = _section(folder / "finance-1.txt", "TITLE") or row.get("title") or "One household number"
    money_title = _title(money_title_raw, when, 100)
    money_short_title = _title(money_title_raw, when, 92) + " #Shorts"
    news_sources = _source_lines(folder / "news.txt")
    money_sources = _source_lines(folder / "finance-1.txt")
    money_file = folder / "finance-1.txt"
    money_spoken = ""
    if money_file.exists():
        money_raw = money_file.read_text(encoding="utf-8")
        if "SPOKEN SCRIPT\n" in money_raw:
            money_spoken = money_raw.split("SPOKEN SCRIPT\n", 1)[1].strip()
    news_tags = _tags(" ".join(title for _outlet, title in stories), "news")
    money_tags = _tags(money_title_raw + " " + money_spoken, "finance")
    news_lines = [
        lead,
        "",
        "One U.S. briefing. Each story keeps the picture from that article.",
        "Outlets: PBS NewsHour, New York Times, and NPR.",
        "",
    ]
    for index, (outlet, title) in enumerate(stories, start=1):
        news_lines.append(f"{index}. {outlet}: {title}")
    if news_sources:
        news_lines += ["", "Sources:", *news_sources]
    news_lines += [
        "",
        "Pictures and headlines belong to the newsrooms named in the video.",
        "This is not advice about your vote or your money.",
        "",
        news_tags,
    ]
    money_lines = [
        row.get("hook") or money_title_raw,
        "",
        f"Number on screen: {_section(folder / 'finance-1.txt', 'NUMBER') or row.get('number') or ''}".rstrip(),
        "",
    ]
    if money_sources:
        money_lines += ["Source:", *money_sources, ""]
    money_lines += [
        "This is not personal financial advice.",
        "",
        money_tags,
    ]
    news_description = "\n".join(news_lines).strip() + "\n"
    money_description = "\n".join(money_lines).strip() + "\n"
    titles = {
        "tin": news_title,
        "short-tin": news_short_title,
        "tien": money_title,
        "short-tien": money_short_title,
    }
    descriptions = {
        "tin": news_description,
        "short-tin": news_description.replace(news_tags, news_tags + " #Shorts"),
        "tien": money_description,
        "short-tien": money_description.replace(money_tags, money_tags + " #Shorts"),
    }
    items = []
    blocks = [
        f"Ngày New York: {when.strftime('%Y-%m-%d')}",
        "Bốn video: bản tin 8:00, Short tin 12:00, bài tiền 16:00, Short tiền 20:00 giờ America/New_York.",
        "Kênh: UCE056WfiFMV6k4N5irnIDnA",
        "Không dành cho trẻ em.",
        "",
    ]
    labels = {
        "tin": "BẢN TIN",
        "short-tin": "SHORT TIN",
        "tien": "BÀI TIỀN",
        "short-tien": "SHORT TIỀN",
    }
    for filename, slot, category in PACK:
        description = descriptions[slot]
        if "#Shorts" in titles[slot] and "#Shorts" not in description:
            description = description.rstrip() + "\n#Shorts\n"
        item = {
            "file": str(folder / filename),
            "title": titles[slot][:100],
            "description": description,
            "publish_at": times[slot].isoformat(),
            "category": category,
            "madeForKids": False,
        }
        items.append(item)
        blocks += [
            f"===== {labels[slot]} =====",
            f"File: {filename}",
            f"Giờ công khai: {times[slot].strftime('%Y-%m-%d %H:%M %Z')}",
            "Không dành cho trẻ em.",
            item["title"],
            "",
            description.rstrip(),
            "",
        ]
    (folder / "lich.json").write_text(json.dumps(items, ensure_ascii=False, indent=2), encoding="utf-8")
    (folder / "youtube.txt").write_text("\n".join(blocks).rstrip() + "\n", encoding="utf-8")


def _level(path: Path) -> None:
    """Đưa giọng về khoảng -16,5 LUFS. Video gốc giữ nguyên hình."""
    import imageio_ffmpeg

    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    dest = path.with_suffix(".level.mp4")
    proc = subprocess.run(
        [
            ffmpeg, "-y", "-i", str(path),
            "-af", "loudnorm=I=-16.5:TP=-1.5:LRA=11",
            "-c:v", "copy", "-c:a", "aac", "-b:a", "128k", "-ar", "24000", "-ac", "1",
            "-movflags", "+faststart",
            str(dest),
        ],
        capture_output=True,
        text=True,
    )
    if proc.returncode != 0 or not dest.exists():
        dest.unlink(missing_ok=True)
        print(f"Giữ độ to gốc của {path.name}")
        return
    dest.replace(path)
    print(f"Đã chỉnh độ to {path.name}")


def _artifacts(folder: Path, day: str) -> None:
    ART.mkdir(parents=True, exist_ok=True)
    names = {
        "vi-du-tin.mp4": f"tin-{day}.mp4",
        "short-tin.mp4": f"short-tin-{day}.mp4",
        "tai-chinh-1.mp4": f"tien-{day}.mp4",
        "short-tien.mp4": f"short-tien-{day}.mp4",
        "youtube.txt": f"youtube-{day}.txt",
    }
    for src, dest in names.items():
        shutil.copy2(folder / src, ART / dest)
        print(f"Artifact: {ART / dest}")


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
    news = folder / "vi-du-tin.mp4"
    money = folder / "tai-chinh-1.mp4"
    if not args.titles_only:
        # Giọng đọc hay bị ngắt giữa chừng. Video ngang đã ghép thì không đọc lại.
        news_code = 0 if news.exists() and news.stat().st_size > 1_000_000 else _run("run.py", day)
        money_code = 0 if money.exists() and money.stat().st_size > 500_000 else _run("tien.py", day)
        with log.open("a", encoding="utf-8") as handle:
            handle.write(f"{started} news={news_code} money={money_code} day={day}\n")
        if not news.exists() or not money.exists():
            print(f"Chưa đủ video ngang trong {folder}. Tin {news.exists()}, tiền {money.exists()}.")
            return 1
        _level(news)
        _level(money)
        spec = importlib.util.spec_from_file_location("cat_short", ROOT / "us-daily" / "cat_short.py")
        cutter = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cutter)
        cutter.cut(news, folder / "short-tin.mp4", 35)
        cutter.cut(money, folder / "short-tien.mp4", 35)
        print(f"Short tin: {folder / 'short-tin.mp4'}")
        print(f"Short tiền: {folder / 'short-tien.mp4'}")
    missing = [name for name, _slot, _category in PACK if not (folder / name).exists()]
    if missing:
        print("Thiếu file: " + ", ".join(missing))
        return 1
    stories = _stories(folder)
    outlets = {outlet for outlet, _title in stories}
    needed = {"PBS NewsHour", "New York Times", "NPR"}
    if not needed <= outlets:
        print("Bản tin thiếu báo có ảnh: " + ", ".join(sorted(needed - outlets)))
        return 1
    _write_schedule(folder, when)
    _artifacts(folder, day)
    if not args.dang:
        print("Đã dựng bốn video. Chưa hẹn giờ vì không có cờ --dang.")
        return 0
    if not _tokens_ready():
        print(
            "Thiếu YOUTUBE_CLIENT_ID, YOUTUBE_CLIENT_SECRET hoặc YOUTUBE_REFRESH_TOKEN. "
            "Đã để bốn video và phần chữ trong artifacts. Không hẹn giờ. Không mở Chrome. Không gõ mật khẩu."
        )
        return 0
    code = subprocess.run([PYTHON, "-u", str(ROOT / "us-daily" / "len_lich.py"), str(folder)], cwd=ROOT).returncode
    with log.open("a", encoding="utf-8") as handle:
        handle.write(f"{started} len_lich={code} day={day}\n")
    return code


if __name__ == "__main__":
    sys.exit(main())
