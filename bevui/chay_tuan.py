"""Đánh giá tuần kênh Bé Vui và gửi mail.

    python bevui/chay_tuan.py
    python bevui/chay_tuan.py --huong output/bevui/ke-hoach-tuan.txt
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import chay_kenh


def main() -> int:
    if "--mail" not in sys.argv:
        sys.argv.append("--mail")
    return chay_kenh.main()


if __name__ == "__main__":
    raise SystemExit(main())
