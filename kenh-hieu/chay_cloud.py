"""Chạy lịch kênh Hiếu IoT trên máy chủ cloud.

    python kenh-hieu/chay_cloud.py dang
    python kenh-hieu/chay_cloud.py thu
    python kenh-hieu/chay_cloud.py review
    python kenh-hieu/chay_cloud.py kenh
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PYTHON = sys.executable


def _run(script: str, extra: list[str] | None = None) -> int:
    return subprocess.run([PYTHON, "-u", str(ROOT / "kenh-hieu" / script), *(extra or [])], cwd=ROOT).returncode


def main() -> int:
    mode = sys.argv[1] if len(sys.argv) > 1 else "thu"
    if mode == "thu":
        print("Cloud dựng video thử cho kênh Hiếu IoT, không đăng.")
        return _run("job.py")
    if mode == "dang":
        print("Cloud dựng, kiểm định, rồi đăng lên kênh Hiếu IoT.")
        return _run("job.py", ["--dang"])
    if mode == "review":
        print("Cloud review kênh Hiếu IoT và so với đối thủ cùng ngách.")
        return _run("review.py", ["--mail"])
    if mode == "kenh":
        print("Cloud chỉnh tên, mô tả và ảnh bìa kênh Hiếu IoT.")
        return _run("chinh_kenh.py")
    print("usage: python kenh-hieu/chay_cloud.py dang|thu|review|kenh")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
