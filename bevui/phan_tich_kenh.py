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
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parent))
import chu_de
import giao_an
import kenh
import thu

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "output" / "bevui"
VN = ZoneInfo("Asia/Ho_Chi_Minh")
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36"
YPP_SUBS = 1000
# YouTube nâng ngưỡng cho kênh đăng ký mới từ 01/02/2027.
YPP_RAISED = datetime.now(VN).date().isoformat() >= "2027-02-01"
YPP_HOURS = 8000 if YPP_RAISED else 4000
YPP_SHORTS = 20_000_000 if YPP_RAISED else 10_000_000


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


TOPIC_NAMES = {
    "chao-hoi": "Chào hỏi", "trai-cay": "Trái cây", "con-vat": "Con vật", "mau-sac": "Màu sắc",
    "so-dem": "Số đếm", "chu-cai": "Chữ cái", "hinh-khoi": "Hình khối", "gia-dinh": "Gia đình",
    "co-the": "Cơ thể", "do-an": "Đồ ăn", "thien-nhien": "Thiên nhiên", "hanh-dong": "Hành động",
    "cam-xuc": "Cảm xúc", "do-dung": "Đồ dùng", "xe-co": "Xe cộ",
}
TOPIC_NAMES.update(chu_de.TOPIC_NAMES)
PLAN = OUT / "huong-tuan.json"
HISTORY = OUT / "lich-su-tuan"


def _number(text: str) -> int | None:
    digits = re.sub(r"[^\d]", "", text or "")
    return int(digits) if digits else None


def _percent(text: str, label: str) -> float | None:
    match = re.search(re.escape(label) + r"\s*\n\s*([\d.,]+)%", text)
    return float(match.group(1).replace(",", ".")) if match else None


def _studio_rows(page, kind: str) -> list[dict]:
    path = "short" if kind == "short" else "upload"
    page.goto(f"{kenh.STUDIO}/videos/{path}", wait_until="domcontentloaded", timeout=60_000)
    page.locator("ytcp-video-row").first.wait_for(state="visible", timeout=45_000)
    page.wait_for_timeout(2000)
    rows = []
    seen = set()
    for _ in range(20):
        for row in page.locator("ytcp-video-row").all():
            parts = [part.strip() for part in row.inner_text().splitlines() if part.strip()]
            if "Công khai" not in parts or len(parts) < 2:
                continue
            video_id = ""
            for href in row.locator("a").evaluate_all("els => els.map(e => e.href)"):
                match = re.search(r"(?:video/|shorts/)([A-Za-z0-9_-]{11})", href)
                if match:
                    video_id = match.group(1)
                    break
            if not video_id or video_id in seen:
                continue
            seen.add(video_id)
            after = parts[parts.index("Công khai") + 1 :]
            views = next((_number(part) for part in after if re.fullmatch(r"[\d.,]+", part)), 0)
            posted = after[0] if after else ""
            duration = 0
            clock = re.match(r"(\d+):(\d+)", parts[0])
            if clock:
                duration = int(clock.group(1)) * 60 + int(clock.group(2))
            rows.append({"id": video_id, "kind": kind, "title": parts[1], "views": views,
                         "duration": duration, "posted": posted, "views_live": True})
        nxt = page.locator("#navigate-after").first
        if not nxt.count() or nxt.get_attribute("aria-disabled") == "true" or not nxt.is_enabled():
            break
        nxt.click()
        page.wait_for_timeout(2500)
    return rows


def _studio_insights(page) -> dict:
    """Số liệu Studio dùng để quyết định tuần sau. Mục nào Studio chưa có thì để trống."""
    info: dict = {}
    page.goto(kenh.STUDIO + "/analytics/hub_overview", wait_until="domcontentloaded", timeout=60_000)
    page.wait_for_timeout(6000)
    text = page.inner_text("body")
    match = re.search(r"Số lượt xem trong 48 giờ\s*\n\s*([\d.,]+)", text)
    info["views_48h"] = _number(match.group(1)) if match else None
    match = re.search(r"Tổng số người đăng ký\s*\n\s*([\d.,]+)", text)
    info["subs"] = _number(match.group(1)) if match else None
    match = re.search(r"Thời gian xem \(giờ\)\s*\n\s*([\d.,]+)", text)
    info["watch_hours_28d"] = float(match.group(1).replace(",", ".")) if match else None
    page.goto(kenh.STUDIO + "/analytics/hub_content", wait_until="domcontentloaded", timeout=60_000)
    page.wait_for_timeout(6000)
    text = page.inner_text("body")
    match = re.search(r"([\d.,]+)%\s*\n\s*Ở lại xem", text)
    info["stayed_pct"] = float(match.group(1).replace(",", ".")) if match else None
    info["search_pct"] = _percent(text, "YouTube Tìm kiếm")
    info["feed_pct"] = _percent(text, "Trang video ngắn")
    page.goto(kenh.STUDIO + "/monetization", wait_until="domcontentloaded", timeout=60_000)
    page.wait_for_timeout(5000)
    text = page.inner_text("body")
    match = re.search(r"([\d.,]+)\s*giờ xem đủ điều kiện", text)
    info["ypp_hours"] = _number(match.group(1)) if match else None
    match = re.search(r"([\d.,]+)\s*lượt xem video Shorts đủ điều kiện", text)
    info["ypp_shorts"] = _number(match.group(1)) if match else None
    return info


def _studio() -> tuple[list[dict], dict]:
    """Đọc video đang công khai và số liệu Studio. Không lấy video riêng tư."""
    try:
        from playwright.sync_api import sync_playwright
    except Exception:
        return [], {}
    rows: list[dict] = []
    info: dict = {}
    playwright = None
    page = None
    try:
        playwright = sync_playwright().start()
        browser = playwright.chromium.connect_over_cdp("http://127.0.0.1:9399")
        page = browser.contexts[0].new_page()
        rows = _studio_rows(page, "short")
        try:
            rows += _studio_rows(page, "dai")
        except Exception:
            pass
        try:
            info = _studio_insights(page)
        except Exception:
            info = {}
    except Exception:
        pass
    finally:
        if page:
            page.close()
        if playwright:
            playwright.stop()
    return rows, info


def _lesson_of(title: str) -> dict | None:
    word = title.split("|", 1)[0].strip()
    episode = chu_de.by_key(word)
    if episode:
        return episode
    for row in giao_an.LESSONS:
        if row[2] == word:
            return giao_an._lesson(row)
    return None


def _previous(now: datetime) -> dict | None:
    """Lần đo gần nhất cách đây ít nhất 5 ngày, để so tuần với tuần."""
    if not HISTORY.exists():
        return None
    cutoff = (now - timedelta(days=5)).date().isoformat()
    files = sorted(path for path in HISTORY.glob("*.json") if path.stem <= cutoff)
    return json.loads(files[-1].read_text(encoding="utf-8")) if files else None


def collect() -> dict:
    now = datetime.now(VN)
    head = _channel_head()
    rows, info = _studio()
    studio_ok = bool(rows)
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
    subs = info.get("subs") or head["subs"] or 0
    topics: dict[str, list[int]] = {}
    for row in shorts:
        lesson = _lesson_of(row["title"])
        if lesson:
            row["word"] = lesson["word"]
            row["topic"] = lesson["topic"]
            topics.setdefault(lesson["topic"], []).append(row["views"])
    for row in longs:
        key = row["title"].split("|", 1)[0].strip()
        ep = next((e for e in chu_de.EPISODES if e["chapter_en"] == key), None)
        if ep:
            row["word"], row["topic"] = key, ep["topic"]
    ranked = sorted(shorts, key=lambda row: -row["views"])
    report = {
        "when": now.isoformat(),
        "subs": subs,
        "videos": len(rows) if studio_ok else (head["videos"] or len(rows)),
        "views": sum(views),
        "median": statistics.median(views) if views else 0,
        "short_views": sum(row["views"] for row in shorts),
        "long_views": sum(row["views"] for row in longs),
        "short_median": statistics.median([row["views"] for row in shorts]) if shorts else 0,
        "top": ranked[:5],
        "bottom": ranked[-3:][::-1] if len(ranked) > 5 else [],
        "topics": sorted(
            ({"topic": key, "name": TOPIC_NAMES.get(key, key), "count": len(vals), "avg": round(sum(vals) / len(vals), 1)}
             for key, vals in topics.items()),
            key=lambda item: -item["avg"],
        ),
        "studio": info,
        "studio_ok": studio_ok,
        "rows": rows,
        "ypp_subs_pct": round(100 * subs / YPP_SUBS, 2),
        "live_views": all(row["views_live"] for row in rows),
    }
    before = _previous(now)
    if before:
        old = {row["id"]: row["views"] for row in before.get("rows", [])}
        report["week"] = {
            "since": before["when"][:10],
            "subs": subs - before.get("subs", 0),
            "views": report["views"] - before.get("views", 0),
            "new_videos": sum(1 for row in rows if row["id"] not in old),
        }
    report["plan"] = next_week_plan(report, now)
    return report


def next_week_plan(report: dict, now: datetime) -> dict:
    """Chốt hướng tuần sau từ số liệu thật của tuần này."""
    info = report["studio"]
    today = now.date()
    monday = today + timedelta(days=7 - today.weekday())
    upcoming = []
    for offset in range(7):
        day = monday + timedelta(days=offset)
        upcoming.append({"day": day.isoformat(), "words": [f"Video dài {lesson['chapter_en']}, Short {lesson['word']}" if "chapter_en" in lesson else lesson["word"] for lesson in giao_an.lessons_on(day)]})
    actions = []
    fresh = [row["views"] for row in report["rows"] if row.get("topic") in chu_de.TOPIC_NAMES]
    older = [row["views"] for row in report["rows"] if row.get("topic") and row["topic"] not in chu_de.TOPIC_NAMES]
    if fresh and older:
        actions.append(f"So định dạng: Short song ngữ theo chủ đề trung bình {sum(fresh) / len(fresh):.1f} view ({len(fresh)} video), Short một từ kiểu cũ {sum(older) / len(older):.1f} view ({len(older)} video).")
    left = giao_an.chapters_left(today + timedelta(days=1))
    if left < 14:
        actions.append(f"Viết thêm chặng mới trong bevui/ke_hoach.txt: chỉ còn {left} ngày chưa dùng.")
    daily = [row for row in report["rows"] if row["kind"] == "dai" and row.get("topic") in chu_de.TOPIC_NAMES]
    if daily:
        top = max(daily, key=lambda row: row["views"])
        actions.append(f"Video dài hằng ngày: {len(daily)} video, tổng {sum(row['views'] for row in daily)} view, tốt nhất là {top['word']} ({top['views']} view).")
    # Mỗi kiểu chơi thường chỉ có một Short, nên so trực tiếp giữa các kiểu mới.
    topics = ([item for item in report["topics"] if item["topic"] in chu_de.TOPIC_NAMES]
              or [item for item in report["topics"] if item["count"] >= 2] or report["topics"])
    if topics:
        best = topics[0]
        actions.append(f"Làm thêm video theo kiểu chủ đề {best['name']}: trung bình {best['avg']} view mỗi Short trên {best['count']} video, tốt nhất trong các chủ đề đã có đủ mẫu.")
        if len(topics) > 1 and topics[-1]["avg"] < best["avg"] / 2:
            weak = topics[-1]
            actions.append(f"Sửa cách thể hiện chủ đề {weak['name']}: chỉ {weak['avg']} view mỗi Short.")
    stayed = info.get("stayed_pct")
    if stayed is not None and stayed < 60:
        actions.append(f"Sửa 2 giây đầu của Short: chỉ {stayed}% người xem ở lại. Mục tiêu tuần sau là trên {min(70, round(stayed + 8))}%.")
    search = info.get("search_pct")
    if search is not None and search >= 50:
        actions.append(f"Giữ tiêu đề theo câu phụ huynh tìm kiếm: {search}% lượt xem Short đến từ YouTube Tìm kiếm.")
    elif search is not None:
        actions.append("Ưu tiên hook và nhịp chuyển động: phần lớn lượt xem Short không đến từ tìm kiếm.")
    if report["bottom"]:
        names = ", ".join(f"{row.get('word', row['title'])} ({row['views']})" for row in report["bottom"])
        actions.append(f"Xem lại các Short yếu nhất để sửa hoặc thay: {names}.")
    longs = [row for row in report["rows"] if row["kind"] == "dai"]
    if not longs:
        actions.append("Đăng video dài mỗi ngày: kênh chưa có video dài công khai để tích giờ xem.")
    else:
        actions.append(f"Tăng giờ xem bằng video dài: video dài hiện có {report['long_views']} view. Giữ mỗi ngày một video dài từ 9 phút trở lên và làm ảnh thu nhỏ rõ hơn.")
    target_views = max(100, round(report["short_median"] * 14 * 1.3))
    target_subs = max(3, round(report.get("week", {}).get("subs", 0) * 1.5))
    return {
        "from": monday.isoformat(),
        "to": (monday + timedelta(days=6)).isoformat(),
        "target_views": target_views,
        "target_subs": target_subs,
        "focus_topic": topics[0]["name"] if topics else "",
        "actions": actions,
        "upcoming": upcoming,
    }


def render(report: dict, extra: str = "") -> str:
    info = report.get("studio") or {}
    plan = report["plan"]

    def show(value, suffix=""):
        return "chưa có số" if value is None else f"{value}{suffix}"

    lines = [
        f"Đánh giá kênh Bé Vui English — {report['when'][:10]}",
        f"Kênh: {kenh.CHANNEL_URL}",
        f"Subscriber: {report['subs']}",
        f"Video công khai: {report['videos']}",
        f"Tổng view đo được: {report['views']}",
        f"Short: {report['short_views']} view, trung vị {report['short_median']}",
        f"Video dài: {report['long_views']} view",
        f"Lượt xem 48 giờ: {show(info.get('views_48h'))}",
        f"Giờ xem 28 ngày: {show(info.get('watch_hours_28d'))}",
        f"Short được ở lại xem: {show(info.get('stayed_pct'), '%')}",
        f"Nguồn xem Short: tìm kiếm {show(info.get('search_pct'), '%')}, trang Shorts {show(info.get('feed_pct'), '%')}",
    ]
    week = report.get("week")
    if week:
        lines.append(f"So với {week['since']}: {week['subs']:+d} subscriber, {week['views']:+d} view, {week['new_videos']} video mới.")
    lines += [
        "",
        "Tiến độ doanh thu:",
        f"- Subscriber: {report['subs']}/{YPP_SUBS} ({report['ypp_subs_pct']}%), còn {max(0, YPP_SUBS - report['subs'])}.",
        f"- Giờ xem đủ điều kiện: {show(info.get('ypp_hours'))}/{YPP_HOURS}.",
        f"- View Shorts đủ điều kiện: {show(info.get('ypp_shorts'))}/{YPP_SHORTS:,}.",
        "- Kênh trẻ em chỉ chạy quảng cáo theo ngữ cảnh, không có bình luận, hội viên hay màn hình kết thúc.",
        *([] if YPP_RAISED else ["- Từ 01/02/2027, kênh đăng ký mới cần 8.000 giờ xem hoặc 20 triệu view Shorts."]),
        "",
        "Top Short:",
    ]
    for row in report["top"]:
        lines.append(f"- {row['views']} view · {row['title']}")
    if report["topics"]:
        lines += ["", "Theo chủ đề:"]
        for item in report["topics"]:
            lines.append(f"- {item['name']}: {item['count']} Short, trung bình {item['avg']} view")
    lines += ["", f"Hướng tuần sau ({plan['from']} đến {plan['to']}):",
              f"- Mục tiêu: thêm {plan['target_views']} view và {plan['target_subs']} subscriber."]
    lines += [f"- {item}" for item in plan["actions"]]
    if extra.strip():
        lines += ["", "Kế hoạch chốt cho tuần sau:", extra.strip()]
    lines += ["", "Bài dự kiến tuần sau:"]
    for item in plan["upcoming"]:
        lines.append(f"- {item['day']}: {', '.join(item['words']) or 'chưa có chặng, cần viết thêm'}")
    lines += ["", "Quy tắc đang giữ:"]
    lines += [f"- {item}" for item in kenh.CLEANUP]
    lines += ["", "Kênh đối chiếu:"]
    for rival in kenh.RIVALS:
        lines.append(f"- {rival['name']} ({rival['handle']}): {rival['subs']} subscriber. {rival['note']}.")
    lines += [
        "",
        "Lịch phát triển, giờ Việt Nam:",
        "- Mỗi ngày 07:00: dựng một video dài song ngữ Anh - Việt từ 9 phút trở lên và cắt một Short khoảng 50 giây từ video đó. Kiểm định local, rồi đăng ngay nếu đạt. Gửi mail kết quả.",
        "- Mỗi ngày 08:00: trả lời bình luận mới trên từng video nếu có.",
        "- Chủ nhật 19:00: gửi mail đánh giá tuần và chốt hướng tuần mới để tiến tới doanh thu.",
    ]
    if not report.get("studio_ok"):
        lines.append("Cảnh báo: không đọc được Studio. Số liệu chỉ lấy từ vài video công khai đã biết.")
    if not report["live_views"]:
        lines.append("Một phần view lấy từ lần đo trước vì trang xem không trả số mới.")
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--mail", action="store_true")
    parser.add_argument("--huong", default="", help="File kế hoạch tuần sau đã chốt, gửi kèm mail.")
    args = parser.parse_args()
    extra = Path(args.huong).read_text(encoding="utf-8") if args.huong else ""
    report = collect()
    text = render(report, extra)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "kenh-tuan.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    (OUT / "kenh-tuan.txt").write_text(text + "\n", encoding="utf-8")
    if report["studio_ok"]:
        HISTORY.mkdir(parents=True, exist_ok=True)
        (HISTORY / f"{report['when'][:10]}.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(text)
    if args.mail:
        if not report["studio_ok"]:
            print("Chưa gửi mail tuần: không đọc được số liệu Studio.")
            return 1
        plan = dict(report["plan"], decided=extra.strip(), written=report["when"])
        PLAN.write_text(json.dumps(plan, ensure_ascii=False, indent=2), encoding="utf-8")
        note = thu.send_mail(text, f"[TUẦN] Đánh giá kênh Bé Vui English {report['when'][:10]}")
        print(note)
        if not note.startswith("Đã gửi mail"):
            return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
