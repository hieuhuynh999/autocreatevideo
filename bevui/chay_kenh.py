"""Đo kênh Bé Vui. Kênh trẻ em không trả lời bình luận.

    python bevui/chay_kenh.py
    python bevui/chay_kenh.py --mail
"""

from __future__ import annotations

import os
import subprocess
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LOGS = ROOT / "output" / "bevui" / "nhat-ky"


def main() -> int:
    LOGS.mkdir(parents=True, exist_ok=True)
    python = Path(sys.executable)
    if python.name.lower() == "pythonw.exe":
        python = python.with_name("python.exe")
    mail = ["--mail"] if "--mail" in sys.argv[1:] else []
    if "--huong" in sys.argv[1:]:
        index = sys.argv.index("--huong")
        mail += ["--huong", str(Path(sys.argv[index + 1]).resolve())]
    env = dict(os.environ, PYTHONUTF8="1", PYTHONUNBUFFERED="1")
    log_path = LOGS / f"kenh-{datetime.now().strftime('%Y-%m-%d_%H%M')}.log"
    with log_path.open("w", encoding="utf-8", errors="replace") as handle:
        proc = subprocess.run(
            [str(python), "-u", str(ROOT / "bevui" / "phan_tich_kenh.py"), *mail],
            cwd=ROOT,
            env=env,
            stdout=handle,
            stderr=subprocess.STDOUT,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        handle.write(f"\nexit={proc.returncode}\n")
    print(log_path.read_text(encoding="utf-8", errors="replace"))
    return proc.returncode


if __name__ == "__main__":
    raise SystemExit(main())
