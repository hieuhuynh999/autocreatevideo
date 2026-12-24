"""Review kênh Hiếu IoT, so với đối thủ cùng ngách, rồi gửi mail.

    python kenh-hieu/review.py
    python kenh-hieu/review.py --mail
"""

from __future__ import annotations

import sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import doi_thu
import mail
from kenh import NAME, PUBLIC

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "output" / "kenh-hieu"
VN = ZoneInfo("Asia/Ho_Chi_Minh")
YPP_SUBS = 1000
YPP_HOURS = 4000


def build() -> str:
    report = doi_thu.compare()
    ours = report["ours"]
    videos = ours.get("videos") or []
    views = [row["views"] for row in videos if isinstance(row.get("views"), int)]
    lines = [
        f"Review kênh {NAME} — {datetime.now(VN).strftime('%Y-%m-%d')}",
        f"Link: {PUBLIC}",
        f"Subscriber: {ours.get('subs')}",
        f"Video đo được: {len(videos)}",
        f"Tổng view mẫu: {sum(views) if views else 0}",
        f"YPP quảng cáo: {ours.get('subs') or 0}/{YPP_SUBS} subscriber. Giờ xem lấy trên YouTube Studio, chưa đo công khai được.",
        "",
        "Video trên kênh:",
    ]
    for video in videos:
        lines.append(f"- {video.get('views')} view · {video.get('title')}")
    lines += [
        "",
        doi_thu.render(report),
        "",
        "Hướng đang chạy: video hướng dẫn ESP32, Arduino, IoT bằng tiếng Việt.",
        "Mỗi video có hình mô phỏng board và thao tác. Lời đọc mô tả đúng cảnh đang hiện. Chữ chạy nằm ngoài vùng hình.",
        "Đối thủ cùng ngách đang có nhiều view hơn vì họ quay mạch thật, sơ đồ chân, code và thao tác trên LED hoặc nút.",
        "Mỗi video mở bằng hook đã chấm, tiêu đề đi cùng chữ thumbnail, và video dài có chương khi đủ điều kiện.",
    ]
    return "\n".join(lines)


def main() -> int:
    from datetime import datetime
    from zoneinfo import ZoneInfo

    stamp = Path(__file__).resolve().parent / "ngay-review.txt"
    today = datetime.now(ZoneInfo("Asia/Ho_Chi_Minh")).strftime("%Y-%m-%d")
    if "--mail" in sys.argv and "--lai" not in sys.argv and stamp.exists() and stamp.read_text(encoding="utf-8").strip() == today:
        print(f"Review ngày {today} đã gửi. Không gửi lại.")
        return 0
    text = build()
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / "review.txt"
    path.write_text(text + "\n", encoding="utf-8")
    print(text)
    if "--mail" in sys.argv:
        print(mail.send_mail(f"[REVIEW] Kênh {NAME}", text))
        stamp.write_text(today + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
