"""Chạy đánh giá kênh hàng tuần, trả lời bình luận, cập nhật playlist, gửi mail.

    pythonw.exe us-daily/chay_tuan.py
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import chay_kenh


def main() -> int:
    if "--mail" not in sys.argv:
        sys.argv.append("--mail")
    if "--mail-ket-qua" in sys.argv:
        sys.argv.remove("--mail-ket-qua")
    return chay_kenh.main()


if __name__ == "__main__":
    sys.exit(main())
