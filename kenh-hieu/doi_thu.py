"""Đo kênh đối thủ cùng ngách ESP32/IoT tiếng Việt.

    python kenh-hieu/doi_thu.py
"""

from __future__ import annotations

import json
import statistics
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import ky_nang
from kenh import PUBLIC, RIVALS

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "output" / "kenh-hieu"
VN = ZoneInfo("Asia/Ho_Chi_Minh")


def _channel(url: str, limit: int = 12) -> dict:
    import yt_dlp

    opts = {"quiet": True, "extract_flat": True, "skip_download": True, "playlistend": limit}
    with yt_dlp.YoutubeDL(opts) as ydl:
        info = ydl.extract_info(url, download=False)
    entries = []
    for entry in info.get("entries") or []:
        if not entry:
            continue
        if entry.get("_type") == "playlist" and entry.get("entries"):
            entries.extend(entry.get("entries") or [])
        else:
            entries.append(entry)
    videos = []
    for entry in entries[:limit]:
        videos.append(
            {
                "id": entry.get("id"),
                "title": entry.get("title") or "",
                "views": entry.get("view_count"),
                "duration": entry.get("duration"),
            }
        )
    views = [row["views"] for row in videos if isinstance(row.get("views"), int)]
    return {
        "name": info.get("channel") or info.get("uploader") or info.get("title"),
        "subs": info.get("channel_follower_count"),
        "videos": videos,
        "median_views": statistics.median(views) if views else None,
        "sample": len(views),
    }


def compare() -> dict:
    ours = _channel(PUBLIC + "/videos", 8)
    rivals = []
    for rival in RIVALS:
        row = _channel(rival["url"], 12)
        row["handle"] = rival["handle"]
        rivals.append(row)
    collected = []
    for video in ours.get("videos") or []:
        collected.append({
            "channel": ours.get("name") or "Hiếu IoT",
            "title": video.get("title") or "",
            "views": video.get("views") or 0,
        })
    for rival in rivals:
        for video in rival.get("videos") or []:
            collected.append({
                "channel": rival.get("name") or rival.get("handle") or "đối thủ",
                "title": video.get("title") or "",
                "views": video.get("views") or 0,
            })
    report = {
        "when": datetime.now(VN).isoformat(),
        "ours": ours,
        "rivals": rivals,
        "outliers": ky_nang.rank_outliers(collected),
    }
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "doi-thu.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    return report


def render(report: dict) -> str:
    ours = report["ours"]
    lines = [
        f"So sánh đối thủ cùng ngách — {report['when'][:10]}",
        f"Kênh mình: {ours.get('name')} · subscriber {ours.get('subs')} · trung vị view mẫu {ours.get('median_views')}",
    ]
    for rival in report["rivals"]:
        lines.append(
            f"Đối thủ: {rival.get('name')} {rival.get('handle')} · subscriber {rival.get('subs')} · trung vị view {rival.get('median_views')} trên {rival.get('sample')} video"
        )
        for video in rival.get("videos") or []:
            if video.get("views") is None:
                continue
            lines.append(f"  - {video['views']} view · {video['title']}")
    outliers = (report.get("outliers") or {}).get("outliers") or []
    lines.append("Video vượt trung vị của chính kênh đó:")
    if not outliers:
        lines.append("- Chưa có video nào đạt từ 1,5 lần trung vị, hoặc mẫu chưa đủ 4 video.")
    for row in outliers[:8]:
        lines.append(
            f"- {row['multiple']}x · {row['views']} view · {row['channel']} · {row['title']} · công thức tiêu đề: {row['formula']}"
        )
    lines.append("Nhãn công thức chỉ nói về chữ trên tiêu đề, không nói vì sao video có view.")
    return "\n".join(lines)


def main() -> int:
    report = compare()
    text = render(report)
    (OUT / "doi-thu.txt").write_text(text + "\n", encoding="utf-8")
    print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
