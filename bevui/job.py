"""Dựng gói Bé Vui trong ngày, kiểm định local, gửi mail kết quả.

Mặc định không mở YouTube Studio và không đăng.
Từ 31/12/2026 mỗi ngày có một video dài và một Short cắt từ video đó.

    python bevui/job.py --now
    python bevui/job.py --now --day 2026-12-22
"""

from __future__ import annotations

import argparse
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import giao_an
import kiem_dinh
import thu

OUT = ROOT / "output" / "bevui"
VN = ZoneInfo("Asia/Ho_Chi_Minh")
PYTHON = sys.executable


def _run(script: str, day: str, extra: list[str] | None = None) -> int:
    proc = subprocess.run(
        [PYTHON, "-u", str(ROOT / "bevui" / script), "--day", day, *(extra or [])],
        cwd=ROOT,
    )
    return proc.returncode


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--now", action="store_true")
    parser.add_argument("--day", default="")
    parser.add_argument("--dang", action="store_true")
    args = parser.parse_args()
    day = args.day or giao_an.today().isoformat()
    when = datetime.strptime(day, "%Y-%m-%d")
    folder = OUT / day
    folder.mkdir(parents=True, exist_ok=True)
    code = _run("lam_short.py", day)
    if when.weekday() == 6 and not giao_an.is_new(when.date()):
        code = _run("lam_dai.py", day) or code
    if code != 0:
        verdict = "Dựng video không xong. Chưa kiểm định."
        print(verdict)
        print(thu.send_mail(verdict, f"[LỖI] Bé Vui English {day}"))
        return 1
    passed, verdict = kiem_dinh.check(folder)
    print(verdict)
    body = [
        f"Ngày Việt Nam: {day}",
        verdict,
        "",
        "Gói nằm trong máy. Chưa đăng YouTube.",
        f"Studio: kênh Bé Vui English",
    ]
    youtube = folder / "youtube.txt"
    if youtube.exists():
        body += ["", youtube.read_text(encoding="utf-8")]
    if args.dang:
        body.append("Có cờ --dang nhưng job dựng không mở Studio. Đăng bằng bevui/dang.py ngay khi kiểm định và so đối thủ đều đạt.")
        print(body[-1])
    subject = f"[{'OK' if passed else 'LỖI'}] Bé Vui English {day}"
    mailed = False
    for _ in range(2):
        try:
            note = thu.send_mail("\n".join(body), subject)
        except Exception as exc:
            note = f"Chưa gửi mail: {exc.__class__.__name__}"
        print(note)
        if note.startswith("Đã gửi mail"):
            mailed = True
            break
    if not mailed:
        return 1
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
