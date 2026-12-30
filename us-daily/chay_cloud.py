"""Chạy lịch kênh trên máy chủ cloud. Cloud là máy chính.

Đăng trong buổi sáng New York. GitHub Actions hay trễ, nên lịch chạy nhiều lần
và job tự bỏ qua nếu chưa tới giờ hoặc đã đăng xong.

    python us-daily/chay_cloud.py dang
    python us-daily/chay_cloud.py kenh
    python us-daily/chay_cloud.py tuan
    python us-daily/chay_cloud.py lich
    python us-daily/chay_cloud.py cong
    python us-daily/chay_cloud.py thu
"""

from __future__ import annotations

import os
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parent))
import nhip

ROOT = Path(__file__).resolve().parents[1]
PYTHON = sys.executable
SLOTS = {"dang": "dang", "kenh": "kenh", "tuan": "tuan"}
NY = ZoneInfo("America/New_York")
DANG_HOUR = 6
DANG_LAST_HOUR = 11
KENH_HOUR = 8
KENH_LAST_HOUR = 17
TUAN_HOUR = 9
TUAN_LAST_HOUR = 17


def _run(script: str, extra: list[str]) -> int:
    env = dict(os.environ, PYTHONUTF8="1", US_DAILY_HOST="cloud")
    proc = subprocess.run(
        [PYTHON, "-u", str(ROOT / "us-daily" / script), *extra],
        cwd=ROOT,
        env=env,
    )
    return proc.returncode


def _now_ny() -> datetime:
    return datetime.now(NY)


def _today_uploads() -> list[dict]:
    sys.path.insert(0, str(ROOT / "us-daily"))
    import youtube_api

    token = youtube_api.access_token()
    channels = youtube_api.get(token, "channels", {"part": "contentDetails", "mine": "true"})
    items = channels.get("items") or []
    if not items:
        return []
    uploads = ((items[0].get("contentDetails") or {}).get("relatedPlaylists") or {}).get("uploads")
    if not uploads:
        return []
    payload = youtube_api.get(
        token,
        "playlistItems",
        {"part": "snippet,contentDetails", "playlistId": uploads, "maxResults": "15"},
    )
    today = _now_ny().date()
    ids = []
    stamps = {}
    for row in payload.get("items") or []:
        snippet = row.get("snippet") or {}
        stamp = (snippet.get("publishedAt") or "").replace("Z", "+00:00")
        vid = ((snippet.get("resourceId") or {}).get("videoId")) or (row.get("contentDetails") or {}).get("videoId")
        if not stamp or not vid:
            continue
        when = datetime.fromisoformat(stamp).astimezone(NY)
        if when.date() == today:
            ids.append(vid)
            stamps[vid] = when
    if not ids:
        return []
    details = youtube_api.get(token, "videos", {"part": "contentDetails,snippet", "id": ",".join(ids)})
    rows = []
    for row in details.get("items") or []:
        vid = row.get("id") or ""
        rows.append(
            {
                "id": vid,
                "title": ((row.get("snippet") or {}).get("title") or ""),
                "seconds": youtube_api.duration_seconds((row.get("contentDetails") or {}).get("duration") or ""),
                "when": stamps.get(vid),
            }
        )
    return rows


def _pack_ready(rows: list[dict], when: datetime) -> bool:
    shorts = [row for row in rows if 0 < int(row.get("seconds") or 0) <= 60]
    longs = [row for row in rows if int(row.get("seconds") or 0) > 60]
    if len(shorts) < 2:
        return False
    if when.weekday() == 6 and not longs:
        return False
    return True


def _dry_run() -> int:
    sys.path.insert(0, str(ROOT / "us-daily"))
    import youtube_api

    if not youtube_api.ready():
        print("YouTube API chưa sẵn sàng trên cloud.")
        return 1
    try:
        youtube_api.access_token()
        print("YouTube token OK.")
    except Exception as exc:
        print(f"YouTube token lỗi ({exc.__class__.__name__}).")
        return 1
    try:
        nhip.read()
        print("Đọc nhánh trạng thái OK.")
    except Exception as exc:
        print(f"Đọc nhánh trạng thái lỗi ({exc.__class__.__name__}).")
        return 1
    print("Cloud dựng video thử, không đăng.")
    return _run("job.py", ["--now"])


def _claim(slot: str, force: bool) -> bool:
    owner = ""
    try:
        owner = nhip.claimed_by(slot)
    except Exception as exc:
        print(f"Không đọc được ca làm ({exc.__class__.__name__}).")
    if owner == "nha" and not force:
        print("Máy nhà đã nhận ca này. Cloud bỏ qua.")
        return False
    try:
        claimed = True if force else nhip.claim(slot, "cloud")
    except Exception as exc:
        print(f"Không giữ được ca làm ({exc.__class__.__name__}).")
        raise
    if not claimed:
        print("Ca này đã có máy khác nhận. Cloud bỏ qua.")
        return False
    return True


def _run_slot(mode: str, force: bool) -> int:
    slot = SLOTS[mode]
    if not force and nhip.slot_done(slot):
        print(f"Ca {slot} hôm nay đã xong. Cloud bỏ qua.")
        return 0
    try:
        if not _claim(slot, force):
            return 0
    except Exception:
        return 1
    print("Cloud chạy ca kênh.")
    if mode == "dang":
        code = _run("job.py", ["--now", "--dang"])
    elif mode == "kenh":
        code = _run("chay_kenh.py", [])
    else:
        code = _run("chay_tuan.py", [])
    if code == 0:
        nhip.mark_done(slot, "cloud")
    return code


def _schedule() -> int:
    now = _now_ny()
    print(f"Giờ New York: {now.strftime('%Y-%m-%d %H:%M')}.")
    uploads = []
    try:
        uploads = _today_uploads()
        shorts = sum(1 for row in uploads if 0 < int(row.get("seconds") or 0) <= 60)
        longs = sum(1 for row in uploads if int(row.get("seconds") or 0) > 60)
        print(f"Video đã đăng trong ngày New York: {len(uploads)} (Short {shorts}, dài {longs}).")
    except Exception as exc:
        print(f"Không đếm được video hôm nay ({exc.__class__.__name__}).")
    if _pack_ready(uploads, now) and not nhip.slot_done("dang"):
        nhip.mark_done("dang", "cloud")
    if now.hour < DANG_HOUR:
        print("Chưa tới 6:00 sáng New York. Chưa đăng.")
        return 0
    if not nhip.slot_done("dang"):
        if now.hour >= DANG_LAST_HOUR:
            print("Đã qua khung sáng New York. Vẫn đăng bù một lần trong ngày.")
        return _run_slot("dang", False)
    if now.hour < KENH_HOUR:
        print("Đã đăng. Chưa tới 8:00 sáng New York để tương tác.")
        return 0
    if now.hour >= KENH_LAST_HOUR:
        print("Đã qua chiều New York. Không chạy tương tác ban đêm.")
        return 0
    if not nhip.slot_done("kenh"):
        code = _run_slot("kenh", False)
        if code:
            return code
    if now.weekday() == 6 and TUAN_HOUR <= now.hour < TUAN_LAST_HOUR and not nhip.slot_done("tuan"):
        return _run_slot("tuan", False)
    print("Các ca trong ngày New York đã xong hoặc chưa tới giờ.")
    return 0


def main() -> int:
    mode = sys.argv[1] if len(sys.argv) > 1 else "lich"
    force = "--force" in sys.argv[2:]
    if mode == "cong":
        print("Cloud là máy chính. Cloud sẽ chạy lịch kênh.")
        try:
            nhip.read()
            print("Đọc nhánh trạng thái OK.")
        except Exception as exc:
            print(f"Kiểm tra trạng thái lỗi ({exc.__class__.__name__}).")
            return 1
        print(f"Giờ New York: {_now_ny().strftime('%Y-%m-%d %H:%M')}.")
        return 0
    if mode == "thu":
        return _dry_run()
    if nhip.paused():
        return 0
    if mode == "lich":
        return _schedule()
    if mode not in SLOTS:
        print("usage: python us-daily/chay_cloud.py dang|kenh|tuan|lich|cong|thu")
        return 1
    return _run_slot(mode, force)


if __name__ == "__main__":
    raise SystemExit(main())
