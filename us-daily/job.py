"""Dựng bốn video trong ngày rồi hẹn giờ công khai nếu đã có token.

Bản tin ngang 8:00, Short tin 12:00, bài tiền 16:00, Short tiền 20:00
giờ America/New_York. Cờ --dang gọi len_lich.py. Không mở Chrome,
không gõ mật khẩu Google, không in token.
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
        if any(item in words for item in ("credit card", "card balance", "apr")):
            picked.append("#CreditCard")
        if "grocery" in words:
            picked.append("#Groceries")
        if any(item in words for item in ("paycheck", "budget", "split")):
            picked.append("#Budget")
        if any(item in words for item in ("emergency", "saving")):
            picked.append("#Savings")
        if "invest" in words or "index fund" in words:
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


def _ffmpeg() -> str:
    import imageio_ffmpeg

    return imageio_ffmpeg.get_ffmpeg_exe()


def _loudness(path: Path) -> float | None:
    proc = subprocess.run(
        [_ffmpeg(), "-i", str(path), "-af", "ebur128", "-vn", "-f", "null", "-"],
        capture_output=True,
        text=True,
        errors="replace",
    )
    found = re.findall(r"I:\s+(-?\d+(?:\.\d+)?) LUFS", proc.stderr)
    return float(found[-1]) if found else None


def _tune_loudness(path: Path) -> None:
    """Đưa tiếng vào khoảng -20 đến -9 LUFS. Không in gì ngoài tên file và độ lệch."""
    if not path.exists():
        return
    loud = _loudness(path)
    print(f"{path.name}: {loud} LUFS")
    if loud is None or -20.0 <= loud <= -9.0:
        return
    gain = max(-12.0, min(12.0, -16.0 - loud))
    dest = path.with_name(path.stem + "-loud.mp4")
    proc = subprocess.run(
        [
            _ffmpeg(), "-y", "-i", str(path),
            "-af", f"volume={gain:.2f}dB",
            "-c:v", "copy",
            "-c:a", "aac", "-b:a", "160k", "-ar", "44100", "-ac", "2",
            "-movflags", "+faststart",
            str(dest),
        ],
        capture_output=True,
        text=True,
    )
    if proc.returncode == 0 and dest.exists():
        dest.replace(path)
        print(f"Đã chỉnh {path.name} {gain:+.1f} dB")
    else:
        dest.unlink(missing_ok=True)


def _load(name: str):
    spec = importlib.util.spec_from_file_location(name, ROOT / "us-daily" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def _write_pack(folder: Path, when: datetime) -> None:
    lich = _load("lich")
    run = _load("run")
    times = lich.public_times(when)
    stories = []
    tin_path = folder / "tin.json"
    if tin_path.exists():
        stories = json.loads(tin_path.read_text(encoding="utf-8"))
    money = run.finance_one(when)
    lead = stories[0]["title"] if stories else "U.S. briefing"
    news_title = _title(lead, when, 100)
    news_short_title = _title(lead, when, 88) + " #Shorts"
    money_title = _title(money["title"], when, 100)
    money_short_title = _title(money["title"], when, 88) + " #Shorts"
    news_tags = _tags(" ".join(item["title"] for item in stories), "news")
    money_tags = _tags(f"{money.get('hook', '')} {money['title']} {money['spoken']}", "finance")
    news_lines = [
        lead,
        "",
        "One U.S. briefing made from articles that had a picture in the PBS NewsHour, New York Times, and NPR feeds.",
        "",
    ]
    for index, story in enumerate(stories, start=1):
        news_lines.append(f"{index}. {story['outlet']}: {story['title']}")
        news_lines.append(story["link"])
        for other in story.get("others") or []:
            news_lines.append(f"Also: {other['outlet']}: {other['title']}")
            news_lines.append(other["link"])
    news_lines += [
        "",
        "Pictures and headlines belong to the newsrooms named in the video.",
        "Not advice about your vote or your money.",
        "",
        news_tags,
    ]
    news_description = "\n".join(news_lines)
    short_news_description = news_description + "\n\n#Shorts\nThe opening of the briefing, about the first 35 seconds."
    money_lines = [
        money["title"],
        "",
        money.get("hook") or money["spoken"].split("\n", 1)[0],
        "",
        f"Source: {money['source']}",
        "",
        "This is not personal financial advice.",
        "",
        money_tags,
    ]
    money_description = "\n".join(money_lines)
    short_money_description = money_description + "\n\n#Shorts\nThe opening of the money video, about the first 35 seconds."
    files = {
        "tin": folder / "vi-du-tin.mp4",
        "short-tin": folder / "short-tin.mp4",
        "tien": folder / "tai-chinh-1.mp4",
        "short-tien": folder / "short-tien.mp4",
    }
    meta = {
        "tin": (news_title, news_description, "25"),
        "short-tin": (news_short_title, short_news_description, "25"),
        "tien": (money_title, money_description, "27"),
        "short-tien": (money_short_title, short_money_description, "27"),
    }
    items = []
    for key in ("tin", "short-tin", "tien", "short-tien"):
        title, description, category = meta[key]
        items.append(
            {
                "file": str(files[key]),
                "title": title,
                "description": description,
                "publish_at": times[key].isoformat(),
                "category": category,
                "madeForKids": False,
            }
        )
    (folder / "lich.json").write_text(json.dumps(items, ensure_ascii=False, indent=2), encoding="utf-8")
    labels = {
        "tin": "BẢN TIN",
        "short-tin": "SHORT TIN",
        "tien": "BÀI TIỀN",
        "short-tien": "SHORT TIỀN",
    }
    blocks = [
        f"Ngày New York: {when.strftime('%Y-%m-%d')}",
        "Bốn video. Giờ công khai America/New_York: bản tin 8:00, Short tin 12:00, bài tiền 16:00, Short tiền 20:00.",
        "Thứ tự: bản tin, Short tin, bài tiền, Short tiền.",
        "Kênh: UCE056WfiFMV6k4N5irnIDnA",
        "Không dành cho trẻ em.",
        f"Bài tiền: {money['title']} ({money.get('number', '')}).",
        "",
    ]
    for item in items:
        key = next(name for name, path in files.items() if str(path) == item["file"])
        blocks += [
            f"===== {labels[key]} =====",
            f"File: {Path(item['file']).name}",
            f"Giờ công khai: {times[key].strftime('%Y-%m-%d %H:%M %Z')}",
            "Không dành cho trẻ em.",
            item["title"],
            "",
            item["description"],
            "",
        ]
    (folder / "youtube.txt").write_text("\n".join(blocks), encoding="utf-8")


def _artifacts(folder: Path, day: str) -> Path:
    dest_root = Path("/opt/cursor/artifacts")
    dest_root.mkdir(parents=True, exist_ok=True)
    mapping = {
        "vi-du-tin.mp4": f"tin-{day}.mp4",
        "short-tin.mp4": f"short-tin-{day}.mp4",
        "tai-chinh-1.mp4": f"tien-{day}.mp4",
        "short-tien.mp4": f"short-tien-{day}.mp4",
    }
    for source_name, dest_name in mapping.items():
        source = folder / source_name
        if source.exists():
            shutil.copy2(source, dest_root / dest_name)
            print(f"Artifact {dest_name}")
    text = folder / "youtube.txt"
    if text.exists():
        shutil.copy2(text, dest_root / f"youtube-{day}.txt")
        print(f"Artifact youtube-{day}.txt")
    return dest_root


def _run(script: str, day: str) -> int:
    env = dict(**{key: value for key, value in __import__("os").environ.items()})
    env["PYTHONUTF8"] = "1"
    env["US_DAILY_DAY"] = day
    proc = subprocess.run([PYTHON, "-u", str(ROOT / "us-daily" / script)], cwd=ROOT, env=env)
    return proc.returncode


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
    names = ("YOUTUBE_CLIENT_ID", "YOUTUBE_CLIENT_SECRET", "YOUTUBE_REFRESH_TOKEN")
    missing = [name for name in names if not _secret(name)]
    horizontal = ("vi-du-tin.mp4", "tai-chinh-1.mp4")
    pack = ("vi-du-tin.mp4", "short-tin.mp4", "tai-chinh-1.mp4", "short-tien.mp4")
    passed = False
    verdict = "Chưa dựng video."
    for attempt in range(2):
        if attempt:
            print(f"Dựng lại lần {attempt + 1} vì kiểm định chưa đạt.")
            time.sleep(15)
        have_horizontal = all((folder / name).exists() and (folder / name).stat().st_size > 400_000 for name in horizontal)
        if have_horizontal and attempt == 0:
            print("Đã có bản tin và bài tiền. Không đọc lại giọng.")
            news_code = money_code = 0
        else:
            news_code = _run("run.py", day)
            money_code = _run("tien.py", day)
        with log.open("a", encoding="utf-8") as handle:
            handle.write(f"{started} news={news_code} money={money_code} try={attempt + 1} day={day}\n")
        if any(not (folder / name).exists() for name in horizontal):
            verdict = "Chưa có đủ bản tin ngang và bài tiền."
            print(verdict)
            continue
        for name in horizontal:
            _tune_loudness(folder / name)
        cutter = _load("cat_short")
        cutter.cut(folder / "vi-du-tin.mp4", folder / "short-tin.mp4", 35)
        cutter.cut(folder / "tai-chinh-1.mp4", folder / "short-tien.mp4", 35)
        for name in ("short-tin.mp4", "short-tien.mp4"):
            _tune_loudness(folder / name)
        _write_pack(folder, when)
        checker = _load("kiem_dinh")
        try:
            passed, verdict = checker.check(folder)
        except Exception as exc:
            passed, verdict = False, f"KIỂM ĐỊNH bị lỗi: {exc.__class__.__name__}."
        print(verdict)
        if passed and all((folder / name).exists() for name in pack):
            break
    _artifacts(folder, day)
    print(f"Giờ New York lúc xong phần dựng: {datetime.now(NY).strftime('%Y-%m-%d %H:%M %Z')}")
    if not args.dang:
        print("Chưa hẹn giờ. Không mở Chrome.")
        return 0 if passed else 1
    if missing:
        print(
            "Thiếu "
            + ", ".join(missing)
            + ". Đã để bốn video và phần chữ trong artifacts. Không gõ mật khẩu. Không hẹn giờ kênh UCE056WfiFMV6k4N5irnIDnA."
        )
        return 0 if all((folder / name).exists() for name in pack) else 1
    schedule = _load("len_lich")
    code = schedule.schedule(folder)
    print(f"Kênh UCE056WfiFMV6k4N5irnIDnA, không dành cho trẻ em. Mã hẹn giờ: {code}")
    return code if passed else 1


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
