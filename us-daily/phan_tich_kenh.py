"""Đo kênh AMERICAN DATA DAILY và gửi đánh giá tuần.

    python us-daily/phan_tich_kenh.py
    python us-daily/phan_tich_kenh.py --mail
"""

from __future__ import annotations

import argparse
import json
import re
import statistics
import sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parent))
import youtube_api

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "output" / "us-daily"
NY = ZoneInfo("America/New_York")
CHANNEL = "https://www.youtube.com/@AMERICANDATADAILY/shorts"
YPP_SUBS = 500
YPP_SHORTS = 3_000_000
ADS_SUBS = 1000
ADS_SHORTS = 10_000_000


def _kind(title: str) -> str:
    text = title.lower()
    if "%" in text or re.search(r"\b(dollar|401k?|ira|paycheck|mortgage|percent)\b", text):
        return "tien"
    return "tin"


def _collect_api() -> tuple[list[dict], int | None]:
    token = youtube_api.access_token()
    channels = youtube_api.get(token, "channels", {"part": "statistics,contentDetails", "mine": "true"})
    items = channels.get("items") or []
    if not items:
        return [], None
    stats = items[0].get("statistics") or {}
    subs = int(stats["subscriberCount"]) if stats.get("subscriberCount") is not None else None
    uploads = ((items[0].get("contentDetails") or {}).get("relatedPlaylists") or {}).get("uploads")
    if not uploads:
        return [], subs
    ids: list[str] = []
    page = ""
    for _ in range(4):
        params = {"part": "contentDetails", "playlistId": uploads, "maxResults": "50"}
        if page:
            params["pageToken"] = page
        payload = youtube_api.get(token, "playlistItems", params)
        for row in payload.get("items") or []:
            vid = (row.get("contentDetails") or {}).get("videoId")
            if vid:
                ids.append(vid)
        page = payload.get("nextPageToken") or ""
        if not page:
            break
    rows = []
    for start in range(0, len(ids), 50):
        chunk = ids[start : start + 50]
        details = youtube_api.get(
            token,
            "videos",
            {"part": "snippet,contentDetails,statistics,status", "id": ",".join(chunk)},
        )
        for row in details.get("items") or []:
            if ((row.get("status") or {}).get("privacyStatus") or "") != "public":
                continue
            seconds = youtube_api.duration_seconds((row.get("contentDetails") or {}).get("duration") or "")
            if seconds <= 0 or seconds > 60:
                continue
            title = ((row.get("snippet") or {}).get("title") or "")
            published = ((row.get("snippet") or {}).get("publishedAt") or "")[:10].replace("-", "")
            stats_row = row.get("statistics") or {}
            rows.append(
                {
                    "id": row.get("id"),
                    "title": title,
                    "views": int(stats_row.get("viewCount") or 0),
                    "likes": int(stats_row.get("likeCount") or 0),
                    "comments": int(stats_row.get("commentCount") or 0),
                    "duration": seconds,
                    "upload_date": published,
                    "subs": subs,
                    "kind": _kind(title),
                }
            )
    return rows, subs


def collect() -> dict:
    if youtube_api.ready():
        rows, subs = _collect_api()
        return _report(rows, subs)
    import yt_dlp

    flat_opts = {"quiet": True, "extract_flat": True, "skip_download": True, "playlistend": 120}
    with yt_dlp.YoutubeDL(flat_opts) as ydl:
        playlist = ydl.extract_info(CHANNEL, download=False)
    ids = [entry.get("id") for entry in (playlist.get("entries") or []) if entry and entry.get("id")]
    rows = []
    opts = {"quiet": True, "skip_download": True, "noplaylist": True, "ignoreerrors": True}
    with yt_dlp.YoutubeDL(opts) as ydl:
        for vid in ids:
            info = ydl.extract_info(f"https://www.youtube.com/shorts/{vid}", download=False)
            if not info:
                continue
            title = info.get("title") or ""
            rows.append(
                {
                    "id": vid,
                    "title": title,
                    "views": info.get("view_count") or 0,
                    "likes": info.get("like_count") or 0,
                    "comments": info.get("comment_count") or 0,
                    "duration": info.get("duration"),
                    "upload_date": info.get("upload_date"),
                    "subs": info.get("channel_follower_count"),
                    "kind": _kind(title),
                }
            )
    subs = next((row["subs"] for row in rows if row.get("subs") is not None), None)
    return _report(rows, subs)


def _report(rows: list[dict], subs: int | None) -> dict:
    views = [row["views"] for row in rows]
    tin = [row for row in rows if row["kind"] == "tin"]
    tien = [row for row in rows if row["kind"] == "tien"]
    report = {
        "when": datetime.now(NY).isoformat(),
        "subs": subs,
        "shorts": len(rows),
        "views": sum(views),
        "median": statistics.median(views) if views else 0,
        "likes": sum(row["likes"] for row in rows),
        "comments": sum(row["comments"] for row in rows),
        "tin_views": sum(row["views"] for row in tin),
        "tien_views": sum(row["views"] for row in tien),
        "tin_median": statistics.median([row["views"] for row in tin]) if tin else 0,
        "tien_median": statistics.median([row["views"] for row in tien]) if tien else 0,
        "top": sorted(rows, key=lambda row: -row["views"])[:8],
        "ypp_subs_pct": round(100 * (subs or 0) / YPP_SUBS, 2),
        "ypp_views_pct": round(100 * sum(views) / YPP_SHORTS, 3),
        "ads_subs_pct": round(100 * (subs or 0) / ADS_SUBS, 2),
        "ads_views_pct": round(100 * sum(views) / ADS_SHORTS, 3),
        "rows": rows,
    }
    return report


def render(report: dict) -> str:
    lines = [
        f"Đánh giá kênh AMERICAN DATA DAILY — {report['when'][:10]}",
        f"Subscriber: {report['subs']}",
        f"Short đo được: {report['shorts']}",
        f"Tổng view Shorts: {report['views']}",
        f"Trung vị view: {report['median']}",
        f"Like: {report['likes']}  Comment: {report['comments']}",
        f"Tin: {report['tin_views']} view, trung vị {report['tin_median']}",
        f"Tiền: {report['tien_views']} view, trung vị {report['tien_median']}",
        f"YPP mở rộng subscriber: {report['ypp_subs_pct']}% của 500",
        f"YPP mở rộng Shorts view công khai: {report['ypp_views_pct']}% của 3.000.000",
        f"YPP quảng cáo subscriber: {report.get('ads_subs_pct', 0)}% của 1.000",
        f"YPP quảng cáo Shorts view công khai: {report.get('ads_views_pct', 0)}% của 10.000.000",
        "View công khai chưa phải view Shorts đủ điều kiện trên trang Kiếm tiền.",
        "",
        "Top Short:",
    ]
    for row in report["top"]:
        lines.append(f"- {row['views']}  {row['title']}")
    lines += [
        "",
        "Hướng đang chạy: 2 Short tin/ngày (mỗi Short một câu chuyện) + video tổng kết tuần dài hơn 9 phút vào Chủ nhật.",
        "Tự động: từ 6:00 sáng New York đăng video, từ 8:00 sáng New York trả lời bình luận và cập nhật playlist, Chủ nhật từ 9:00 sáng New York review + mail.",
        "Video cũ giữ lại vì view vẫn tính vào 90 ngày. Chỉ ẩn bản đăng trùng gần như không ai xem.",
        "",
        "Mốc 30 ngày từ 22/12/2026 đến 21/01/2027:",
        f"- Subscriber: {report['subs']} / 40",
        f"- View Shorts: {report['views']} / 32134",
        "- Ít nhất 3 Short mới trên 500 view",
        "- Trung vị Short tin mới từ 120 view",
        "Mốc này chưa phải ngưỡng bật kiếm tiền.",
    ]
    if (report["tin_median"] or 0) < 50:
        lines.append("Cảnh báo: trung vị tin dưới 50. Cần siết chủ đề nóng hơn hoặc tiêu đề.")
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
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        import job

        print(job.send_mail(datetime.now(NY), text, "[TUẦN] Đánh giá kênh AMERICAN DATA DAILY"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
