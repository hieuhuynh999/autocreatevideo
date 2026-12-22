"""Chạy lịch kênh trên máy chủ cloud. Bỏ qua nếu máy nhà đang online.

    python us-daily/chay_cloud.py dang
    python us-daily/chay_cloud.py kenh
    python us-daily/chay_cloud.py tuan
    python us-daily/chay_cloud.py cong
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import nhip

ROOT = Path(__file__).resolve().parents[1]
PYTHON = sys.executable


def _run(script: str, extra: list[str]) -> int:
    proc = subprocess.run(
        [PYTHON, "-u", str(ROOT / "us-daily" / script), *extra],
        cwd=ROOT,
    )
    return proc.returncode


def _home_online() -> bool:
    try:
        return nhip.online()
    except Exception as exc:
        print(f"Không đọc được nhịp máy nhà ({exc.__class__.__name__}). Cloud sẽ chạy.")
        return False


def main() -> int:
    mode = sys.argv[1] if len(sys.argv) > 1 else "dang"
    force = "--force" in sys.argv[2:]
    home = _home_online()
    if mode == "cong":
        print("Máy nhà online. Cloud bỏ qua." if home else "Máy nhà offline. Cloud được chạy.")
        return 0
    if home and not force:
        print("Máy nhà đang online. Cloud bỏ qua để máy nhà chạy.")
        return 0
    if mode == "dang":
        return _run("job.py", ["--now", "--dang"])
    if mode == "kenh":
        return _run("chay_kenh.py", [])
    if mode == "tuan":
        return _run("chay_tuan.py", [])
    print("usage: python us-daily/chay_cloud.py dang|kenh|tuan|cong")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
