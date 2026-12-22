"""Chạy lịch kênh trên máy chủ cloud. Máy nhà không thấy ở lần kiểm tra thì chạy luôn.

    python us-daily/chay_cloud.py dang
    python us-daily/chay_cloud.py kenh
    python us-daily/chay_cloud.py tuan
    python us-daily/chay_cloud.py cong
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import nhip

ROOT = Path(__file__).resolve().parents[1]
PYTHON = sys.executable
SLOTS = {"dang": "dang", "kenh": "kenh", "tuan": "tuan"}


def _run(script: str, extra: list[str]) -> int:
    env = dict(os.environ, PYTHONUTF8="1", US_DAILY_HOST="cloud")
    proc = subprocess.run(
        [PYTHON, "-u", str(ROOT / "us-daily" / script), *extra],
        cwd=ROOT,
        env=env,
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
    slot = SLOTS.get(mode)
    if not slot:
        print("usage: python us-daily/chay_cloud.py dang|kenh|tuan|cong")
        return 1
    owner = ""
    try:
        owner = nhip.claimed_by(slot)
    except Exception as exc:
        print(f"Không đọc được ca làm ({exc.__class__.__name__}).")
    if owner == "nha" and not force:
        print("Máy nhà đã nhận ca này. Cloud bỏ qua.")
        return 0
    if home and not force:
        print("Máy nhà đang online. Cloud bỏ qua để máy nhà chạy.")
        return 0
    if not force and not nhip.claim(slot, "cloud"):
        print("Máy nhà đã nhận ca này. Cloud bỏ qua.")
        return 0
    print("Không thấy máy nhà. Cloud chạy luôn.")
    if mode == "dang":
        return _run("job.py", ["--now", "--dang"])
    if mode == "kenh":
        return _run("chay_kenh.py", [])
    return _run("chay_tuan.py", [])


if __name__ == "__main__":
    raise SystemExit(main())
