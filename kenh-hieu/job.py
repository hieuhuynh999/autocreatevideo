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


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dang", action="store_true")
    parser.add_argument("--day", default="")
    args = parser.parse_args()
    day = args.day or datetime.now(VN).strftime("%Y-%m-%d")
    folder = OUT / day
    sys.path.insert(0, str(ROOT / "kenh-hieu"))
    import noi_dung

    try:
        lesson = noi_dung.next_lesson(os.environ.get("KENH_HIEU_LESSON", ""))
    except RuntimeError as exc:
        print(str(exc))
        return 1
    print(f"Bài hôm nay: {lesson['long_title']}")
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
    if not passed:
        print(verdict)
        return 1
    if not args.dang:
        print("Kiểm định local ĐẠT. Chưa đăng YouTube. Thêm --dang để đăng.")
        try:
            import mail

            print(mail.send_mail("Kiểm định video Hiếu IoT ĐẠT", verdict))
        except Exception as exc:
            print(f"Chưa gửi mail: {exc.__class__.__name__}")
        return 0
    spec = importlib.util.spec_from_file_location("dang_api_hieu", ROOT / "kenh-hieu" / "dang_api.py")
    uploader = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(uploader)
    return uploader.upload_day(folder)


if __name__ == "__main__":
    raise SystemExit(main())
