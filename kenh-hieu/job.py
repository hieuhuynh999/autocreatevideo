"""Dựng video IoT, kiểm định local, rồi mới đăng lên kênh Hiếu Huỳnh Trọng.

    python kenh-hieu/job.py
    python kenh-hieu/job.py --dang
"""

from __future__ import annotations

import argparse
import importlib.util
import os
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "output" / "kenh-hieu"
VN = ZoneInfo("Asia/Ho_Chi_Minh")
PYTHON = sys.executable


def _run(script: str, day: str) -> int:
    env = dict(os.environ, PYTHONUTF8="1", KENH_HIEU_DAY=day)
    proc = subprocess.run([PYTHON, "-u", str(ROOT / "kenh-hieu" / script)], cwd=ROOT, env=env)
    return proc.returncode


PUBLISHED_DAY = ROOT / "kenh-hieu" / "ngay-dang.txt"


def _published_day() -> str:
    if not PUBLISHED_DAY.exists():
        return ""
    return PUBLISHED_DAY.read_text(encoding="utf-8").strip()


def _mail(subject: str, body: str, attach: Path | None = None) -> None:
    sys.path.insert(0, str(ROOT / "kenh-hieu"))
    try:
        import mail

        print(mail.send_mail(subject, body, attach))
    except Exception as exc:
        print(f"Chưa gửi mail: {exc.__class__.__name__}")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dang", action="store_true")
    parser.add_argument("--day", default="")
    parser.add_argument("--lai", action="store_true", help="đăng lại dù hôm nay đã đăng")
    args = parser.parse_args()
    day = args.day or datetime.now(VN).strftime("%Y-%m-%d")
    folder = OUT / day
    # Lượt cron dự phòng không đăng lại khi hôm nay đã đăng xong.
    if args.dang and _published_day() == day and "--lai" not in sys.argv:
        print(f"Ngày {day} đã đăng lên kênh Hiếu IoT. Không đăng lại.")
        return 0
    sys.path.insert(0, str(ROOT / "kenh-hieu"))
    import noi_dung

    try:
        lesson = noi_dung.next_lesson(os.environ.get("KENH_HIEU_LESSON", ""))
    except RuntimeError as exc:
        print(str(exc))
        _mail("Hiếu IoT: không chọn được bài hôm nay", str(exc))
        return 1
    print(f"Bài hôm nay: {lesson['long_title']}")
    plan = ROOT / "kenh-hieu" / "ke-hoach-tuan.md"
    if plan.exists():
        weeks = plan.read_text(encoding="utf-8").split("\n## ")
        if len(weeks) > 1:
            print(f"Kế hoạch tuần: {weeks[1].strip()}")
    os.environ["KENH_HIEU_LESSON"] = lesson["id"]
    folder.mkdir(parents=True, exist_ok=True)
    spec = importlib.util.spec_from_file_location("kiem_dinh_hieu", ROOT / "kenh-hieu" / "kiem_dinh.py")
    checker = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(checker)
    passed = False
    verdict = ""
    for attempt in range(3):
        if attempt:
            print(f"Kiểm định chưa đạt (lần {attempt}). Dựng lại...")
            time.sleep(10 * attempt)
        code = _run("lam_video.py", day)
        if code != 0:
            verdict = "Không dựng được video."
            continue
        try:
            passed, verdict = checker.check(folder)
        except Exception as exc:
            passed, verdict = False, f"KIỂM ĐỊNH bị lỗi: {exc.__class__.__name__}. Không đăng."
        print(verdict)
        if passed:
            break
    titles = f"Video dài: {lesson['long_title']}\nShort: {lesson['short_title']}"
    if not passed:
        print(verdict)
        _mail(
            "Hiếu IoT: kiểm định CHƯA ĐẠT, chưa đăng",
            f"{titles}\n\nĐã dựng lại 3 lần vẫn chưa đạt. Không đăng video.\n\n{verdict}",
            folder / "dai-iot.jpg",
        )
        return 1
    if not args.dang:
        print("Kiểm định local ĐẠT. Chưa đăng YouTube. Thêm --dang để đăng.")
        _mail("Kiểm định video Hiếu IoT ĐẠT", f"{titles}\n\nChạy thử, chưa đăng YouTube.\n\n{verdict}", folder / "dai-iot.jpg")
        return 0
    spec = importlib.util.spec_from_file_location("dang_api_hieu", ROOT / "kenh-hieu" / "dang_api.py")
    uploader = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(uploader)
    try:
        code = uploader.upload_day(folder)
    except Exception as exc:
        reason = str(exc).splitlines()[0][:300] if str(exc) else exc.__class__.__name__
        print(f"Đăng YouTube lỗi: {reason}")
        _mail(
            "Hiếu IoT: đăng YouTube THẤT BẠI",
            f"{titles}\n\nKiểm định local ĐẠT, nhưng đăng YouTube lỗi: {reason}\n\n{verdict}",
        )
        return 1
    if code == 0:
        PUBLISHED_DAY.write_text(day + "\n", encoding="utf-8")
        _mail("Hiếu IoT: đã đăng video hôm nay", f"{titles}\n\nĐã đăng công khai lên kênh Hiếu Huỳnh Trọng.\n\n{verdict}", folder / "dai-iot.jpg")
    else:
        _mail("Hiếu IoT: đăng YouTube chưa xong", f"{titles}\n\nTrình đăng trả mã {code}. Kiểm tra log GitHub Actions.\n\n{verdict}")
    return code


if __name__ == "__main__":
    raise SystemExit(main())
