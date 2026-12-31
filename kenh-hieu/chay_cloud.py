"""Chạy lịch kênh Hiếu Huỳnh Trọng trên máy chủ cloud.

    python kenh-hieu/chay_cloud.py dang
    python kenh-hieu/chay_cloud.py thu
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PYTHON = sys.executable


def main() -> int:
    mode = sys.argv[1] if len(sys.argv) > 1 else "thu"
    if mode == "thu":
        print("Cloud dựng video thử cho kênh Hiếu Huỳnh Trọng, không đăng.")
        return subprocess.run([PYTHON, "-u", str(ROOT / "kenh-hieu" / "job.py")], cwd=ROOT).returncode
    if mode == "dang":
        print("Cloud dựng, kiểm định, rồi đăng lên kênh Hiếu Huỳnh Trọng.")
        return subprocess.run([PYTHON, "-u", str(ROOT / "kenh-hieu" / "job.py"), "--dang"], cwd=ROOT).returncode
    print("usage: python kenh-hieu/chay_cloud.py dang|thu")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
