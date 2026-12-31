"""Đo kênh Bé Vui English và viết đánh giá tuần.

    python bevui/phan_tich_kenh.py
    python bevui/phan_tich_kenh.py --mail
"""

from __future__ import annotations

import argparse
import json
import re
import statistics
import sys
import urllib.request
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kenh
import thu

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "output" / "bevui"
VN = ZoneInfo("Asia/Ho_Chi_Minh")
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36"
YPP_SUBS = 1000
YPP_HOURS = 4000
YPP_SHORTS = 10_000_000


def _get(url: str) -> str:
    request = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "en"})
    with urllib.request.urlopen(request, timeout=30) as response:
        return response.read().decode("utf-8", "replace")


def _views(video_id: str) -> int | None:
    try:
        html = _get(f"https://www.youtube.com/watch?v={video_id}")
    except Exception:
        return None
    match = re.search(r'"viewCount":"(\d+)"', html)
    return int(match.group(1)) if match else None


def _channel_head() -> dict:
    head = {"subs": None, "videos": None}
    try:
        html = _get(kenh.CHANNEL_URL)
    except Exception:
        return head
    subs = re.search(r"([\d\.,]+)\s+subscribers", html, re.I)
    videos = re.search(r"([\d\.,]+)\s+videos", html, re.I)
    if subs:
        head["subs"] = int(subs.group(1).replace(",", "").replace(".", ""))
    if videos:
        head["videos"] = int(videos.group(1).replace(",", "").replace(".", ""))
    # Trang kênh đôi khi ghi "1 subscriber".
    if head["subs"] is None:
        one = re.search(r"(\d+)\s+subscriber\b", html, re.I)
        if one:
            head["subs"] = int(one.group(1))
    return head


def _studio_public() -> list[dict]:
    """Đọc Short đang công khai trên Studio. Không lấy video riêng tư."""
    try:
        from playwright.sync_api import sync_playwright
    except Exception:
        return []
    rows = []
    playwright = None
    try:
        playwright = sync_playwright().start()
        browser = playwright.chromium.connect_over_cdp("http://127.0.0.1:9399")
        page = browser.contexts[0].pages[0]
        page.goto(kenh.STUDIO + "/videos/short", wait_until="domcontentloaded", timeout=60_000)
        page.wait_for_timeout(3000)
        for row in page.locator("ytcp-video-row").all():
            text = row.inner_text()
            if "Công khai" not in text:
                continue
            hrefs = row.locator("a").evaluate_all("els => els.map(e => e.href)")
            video_id = ""
            for href in hrefs:
                match = re.search(r"(?:video/|shorts/)([A-Za-z0-9_-]{11})", href)
                if match:
                    video_id = match.group(1)
                    break
            parts = [part.strip() for part in text.splitlines() if part.strip()]
            title = parts[1] if len(parts) > 1 else ""
            views = 0
            for part in reversed(parts):
                if part.isdigit():
                    views = int(part)
                    break
            # Cột lượt xem đứng trước số bình luận. Lấy số ngay trước "Công khai" nếu có.
            if "Công khai" in parts:
                index = parts.index("Công khai")
                for part in parts[index + 1 :]:
                    if part.isdigit():
                        views = int(part)
                        break
            duration = 0
            clock = re.match(r"(\d+):(\d+)", parts[0] if parts else "")
            if clock:
                duration = int(clock.group(1)) * 60 + int(clock.group(2))
            if video_id:
                rows.append(
                    {
                        "id": video_id,
                        "kind": "short",
                        "title": title,
                        "views": views,
                        "duration": duration,
                        "views_live": True,
                    }
                )
    except Exception:
        return []
    finally:
        if playwright:
            playwright.stop()
    return rows


def collect() -> dict:
    head = _channel_head()
    rows = _studio_public()
    if not rows:
        for item in kenh.KNOWN:
            views = _views(item["id"])
            row = dict(item)
            row["views"] = item["views"] if views is None else views
            row["views_live"] = views is not None
            rows.append(row)
    views = [row["views"] for row in rows]
    shorts = [row for row in rows if row["kind"] == "short"]
    longs = [row for row in rows if row["kind"] == "dai"]
    subs = 0 if head["subs"] is None else head["subs"]
    report = {
        "when": datetime.now(VN).isoformat(),
        "subs": subs,
        "videos": head["videos"] or len(rows),
        "views": sum(views),
        "median": statistics.median(views) if views else 0,
        "short_views": sum(row["views"] for row in shorts),
        "long_views": sum(row["views"] for row in longs),
        "short_median": statistics.median([row["views"] for row in shorts]) if shorts else 0,
        "top": sorted(rows, key=lambda row: -row["views"])[:5],
        "rows": rows,
        "ypp_subs_pct": round(100 * subs / YPP_SUBS, 2),
        "live_views": all(row["views_live"] for row in rows),
    }
    return report


def render(report: dict) -> str:
    lines = [
        f"Đánh giá kênh Bé Vui English — {report['when'][:10]}",
        f"Kênh: {kenh.CHANNEL_URL}",
        f"Subscriber: {report['subs']}",
        f"Video công khai: {report['videos']}",
        f"Tổng view đo được: {report['views']}",
        f"Trung vị view: {report['median']}",
        f"Short: {report['short_views']} view, trung vị {report['short_median']}",
        f"Video dài: {report['long_views']} view",
        f"YPP quảng cáo: {report['ypp_subs_pct']}% của 1.000 subscriber.",
        "Cần thêm 4.000 giờ xem video dài trong 12 tháng, hoặc 10 triệu view Shorts trong 90 ngày.",
        "Kênh trẻ em chỉ chạy quảng cáo theo ngữ cảnh, không có bình luận, hội viên hay màn hình kết thúc.",
        "",
        "Top video:",
    ]
    for row in report["top"]:
        lines.append(f"- {row['views']} view · {row['duration']}s · {row['title']}")
    lines += ["", "Việc còn thiếu, làm trước khi đăng bài mới:"]
    for item in kenh.CLEANUP:
        lines.append(f"- {item}")
    lines += ["", "Kênh đối chiếu:"]
    for rival in kenh.RIVALS:
        lines.append(f"- {rival['name']} ({rival['handle']}): {rival['subs']} subscriber. {rival['note']}.")
    lines += [
        "",
        "Lịch phát triển, giờ Việt Nam:",
        "- Mỗi ngày 07:00: dựng 2 Short, mỗi Short một từ. Kiểm định local.",
        "- Mỗi ngày 19:00: đăng gói trong ngày nếu kiểm định và so đối thủ đều đạt. Gửi mail kết quả.",
        "- Mỗi ngày 22:00: đo lại view và subscriber, ghi nhận xét.",
        "- Chủ nhật 07:00: thêm video dài ôn từ trong tuần, để lấy giờ xem.",
        "- Chủ nhật 22:00: gửi mail đánh giá tuần.",
        "",
        "Hướng làm video:",
        "- Một nhân vật: Thỏ thầy, đúng avatar kênh.",
        "- Một video một từ. Chữ tiếng Anh thật to, nghĩa tiếng Việt bên dưới, bé nhắc lại.",
        "- Tiêu đề song ngữ, dưới 100 ký tự. Không watermark Veo, Pippit, Canva.",
        "- Short 20–40 giây. Video dài Chủ nhật từ 3 phút trở lên.",
        "",
        "Doanh thu: kênh chưa đủ điều kiện YPP. Việc trước mắt là dọn video lỗi, đăng đều, rồi mới tính quảng cáo trẻ em. RPM ngách trẻ em thấp, nên sau này mới tính sản phẩm cho phụ huynh.",
    ]
    if report["median"] < 20:
        lines.append("Cảnh báo: trung vị view dưới 20. Video mới phải khác hẳn các clip 9 giây và clip còn watermark.")
    if not report["live_views"]:
        lines.append("Một phần view lấy từ lần đo trước vì trang xem không trả số mới.")
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--mail", action="store_true")
    args = parser.parse_args()
    report = collect()
    text = render(report)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "kenh-tuan.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    (OUT / "kenh-tuan.txt").write_text(text + "\n", encoding="utf-8")
    print(text)
    if args.mail:
        note = thu.send_mail(text, "[TUẦN] Đánh giá kênh Bé Vui English")
        print(note)
        if not note.startswith("Đã gửi mail"):
            return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
