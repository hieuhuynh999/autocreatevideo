"""Chạy tương tác kênh không mở cửa sổ console: đo kênh, trả lời bình luận, cập nhật playlist.

    pythonw.exe us-daily/chay_kenh.py
    pythonw.exe us-daily/chay_kenh.py --mail
"""

from __future__ import annotations

import os
import subprocess
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import nhip

ROOT = Path(__file__).resolve().parents[1]
LOGS = ROOT / "output" / "us-daily" / "nhat-ky"


def _run(python: Path, script: str, extra: list[str], log) -> int:
    env = dict(os.environ, PYTHONUTF8="1", PYTHONUNBUFFERED="1")
    proc = subprocess.run(
        [str(python), "-u", str(ROOT / "us-daily" / script), *extra],
        cwd=ROOT,
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        errors="replace",
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )
    output = proc.stdout or ""
    log.write(output)
    log.write(f"\n{script} exit={proc.returncode}\n")
    if os.environ.get("US_DAILY_HOST") == "cloud" or sys.stdout.isatty() or os.environ.get("GITHUB_ACTIONS"):
        print(output, end="" if output.endswith("\n") else "\n")
        print(f"{script} exit={proc.returncode}")
    return proc.returncode


def _heartbeat(python: Path) -> None:
    if os.environ.get("US_DAILY_HOST") == "cloud" or os.environ.get("GITHUB_ACTIONS"):
        return
    subprocess.run(
        [str(python), "-u", str(ROOT / "us-daily" / "nhip.py"), "ghi"],
        cwd=ROOT,
        env=dict(os.environ, PYTHONUTF8="1"),
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )


def main() -> int:
    if nhip.paused():
        return 0
    LOGS.mkdir(parents=True, exist_ok=True)
    python = Path(sys.executable)
    if python.name.lower() == "pythonw.exe":
        python = python.with_name("python.exe")
    mail = ["--mail"] if "--mail" in sys.argv[1:] else []
    log_path = LOGS / f"kenh-{datetime.now().strftime('%Y-%m-%d_%H%M')}.log"
    code = 0
    host = os.environ.get("US_DAILY_HOST", "nha")
    slot = "tuan" if mail else "kenh"
    if not nhip.claim(slot, host):
        print("Ca này hôm nay đã có máy khác nhận.")
        return 0
    _heartbeat(python)
    with log_path.open("w", encoding="utf-8", errors="replace") as handle:
        code |= _run(python, "phan_tich_kenh.py", mail, handle)
        code |= _run(python, "tuong_tac.py", [], handle)
        code |= _run(python, "playlist.py", [], handle)
        handle.write(f"\nexit={code}\n")
    _heartbeat(python)
    print(f"Nhật ký tương tác: {log_path.name}. exit={code}")
    return code


if __name__ == "__main__":
    sys.exit(main())
