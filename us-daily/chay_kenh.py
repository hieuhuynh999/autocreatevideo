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
        stdout=log,
        stderr=subprocess.STDOUT,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )
    log.write(f"\n{script} exit={proc.returncode}\n")
    return proc.returncode


def main() -> int:
    LOGS.mkdir(parents=True, exist_ok=True)
    python = Path(sys.executable)
    if python.name.lower() == "pythonw.exe":
        python = python.with_name("python.exe")
    mail = ["--mail"] if "--mail" in sys.argv[1:] else []
    report = "--mail-ket-qua" in sys.argv[1:]
    log_path = LOGS / f"kenh-{datetime.now().strftime('%Y-%m-%d_%H%M')}.log"
    code = 0
    host = os.environ.get("US_DAILY_HOST", "nha")
    slot = "tuan" if mail else "kenh"
    if not nhip.claim(slot, host):
        print("Ca này hôm nay đã có máy khác nhận.")
        return 0
    subprocess.run(
        [str(python), "-u", str(ROOT / "us-daily" / "nhip.py"), "ghi"],
        cwd=ROOT,
        env=dict(os.environ, PYTHONUTF8="1"),
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )
    with log_path.open("w", encoding="utf-8", errors="replace") as handle:
        code |= _run(python, "phan_tich_kenh.py", mail, handle)
        code |= _run(python, "tuong_tac.py", [], handle)
        code |= _run(python, "playlist.py", [], handle)
        handle.write(f"\nexit={code}\n")
    subprocess.run(
        [str(python), "-u", str(ROOT / "us-daily" / "nhip.py"), "ghi"],
        cwd=ROOT,
        env=dict(os.environ, PYTHONUTF8="1"),
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )
    if report:
        _mail_result(slot, code, log_path)
    return code


def _mail_result(slot: str, code: int, log_path: Path) -> None:
    """Gửi mail kết quả ca kênh: số liệu kênh, bình luận đã trả lời, playlist."""
    import job

    label = "Ca tuần" if slot == "tuan" else "Ca kênh"
    status = "XONG" if code == 0 else "CÓ LỖI"
    log = log_path.read_text(encoding="utf-8", errors="replace") if log_path.exists() else ""
    body = "\n".join([
        f"{label} AMERICAN DATA DAILY: {status} (mã {code}).",
        "",
        log[-6000:],
        "",
        "Studio: https://studio.youtube.com/channel/UCE056WfiFMV6k4N5irnIDnA/comments",
    ])
    try:
        print(job.send_mail(datetime.now(), body, f"[{status}] {label} {datetime.now().strftime('%Y-%m-%d')}"))
    except Exception as exc:
        print(f"Chua gui mail: {exc.__class__.__name__}")


if __name__ == "__main__":
    sys.exit(main())
