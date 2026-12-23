"""Giữ danh sách phát Top U.S. stories với Short tin mới và Short tin đang có view cao.

    python us-daily/playlist.py
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import mo_studio
import youtube_api

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "output" / "us-daily"
PLAYLIST = "PLfJlJLcNYmpg"
PLAYLIST_NAME = "Top U.S. stories"
STATE = OUT / "playlist.json"


def _norm_title(title: str) -> str:
    text = re.sub(r"\s*\|\s*.*$", "", title or "")
    text = text.replace("#Shorts", "").strip().lower()
    return re.sub(r"[^a-z0-9]+", " ", text).strip()


def _same_story(left: str, right: str) -> bool:
    if not left or not right:
        return False
    if left == right:
        return True
    shorter, longer = (left, right) if len(left) <= len(right) else (right, left)
    return len(shorter) >= 28 and longer.startswith(shorter)


def _money_title(title: str) -> bool:
    text = (title or "").lower()
    if "%" in text:
        return True
    return bool(re.search(r"\b(dollar|401k?|ira|paycheck|mortgage|percent)\b", text))


def _pick(rows: list[dict], limit: int) -> list[dict]:
    newest = sorted(rows, key=lambda row: str(row.get("upload_date") or row.get("published") or ""), reverse=True)
    hottest = sorted(rows, key=lambda row: -int(row.get("views") or 0))
    picked, seen = [], set()
    for row in [*newest[:2], *hottest]:
        key = _norm_title(row.get("title") or "") or row["id"]
        if any(_same_story(key, old) for old in seen):
            continue
        seen.add(key)
        picked.append(row)
        if len(picked) >= limit:
            break
    return picked


def _wanted_api(limit: int = 8) -> list[dict]:
    token = youtube_api.access_token()
    channels = youtube_api.get(token, "channels", {"part": "contentDetails", "mine": "true"})
    items = channels.get("items") or []
    if not items:
        return []
    uploads = ((items[0].get("contentDetails") or {}).get("relatedPlaylists") or {}).get("uploads")
    if not uploads:
        return []
    ids: list[str] = []
    page = ""
    for _ in range(4):
        params = {"part": "snippet,contentDetails", "playlistId": uploads, "maxResults": "50"}
        if page:
            params["pageToken"] = page
        payload = youtube_api.get(token, "playlistItems", params)
        for row in payload.get("items") or []:
            vid = ((row.get("snippet") or {}).get("resourceId") or {}).get("videoId") or (row.get("contentDetails") or {}).get("videoId")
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
            status = (row.get("status") or {}).get("privacyStatus") or ""
            title = ((row.get("snippet") or {}).get("title") or "")
            seconds = youtube_api.duration_seconds((row.get("contentDetails") or {}).get("duration") or "")
            if status != "public" or seconds <= 0 or seconds > 60 or _money_title(title):
                continue
            rows.append(
                {
                    "id": row.get("id"),
                    "title": title,
                    "views": int((row.get("statistics") or {}).get("viewCount") or 0),
                    "published": ((row.get("snippet") or {}).get("publishedAt") or ""),
                    "kind": "tin",
                }
            )
    return _pick(rows, limit)


def _wanted(limit: int = 8) -> list[dict]:
    if youtube_api.ready():
        rows = _wanted_api(limit)
        if rows:
            return rows
    report_path = OUT / "kenh-tuan.json"
    if not report_path.exists():
        return []
    report = json.loads(report_path.read_text(encoding="utf-8"))
    rows = [row for row in report.get("rows") or [] if row.get("kind") == "tin" and row.get("id")]
    return _pick(rows, limit)


def _current_ids(page) -> set[str]:
    page.goto(f"https://www.youtube.com/playlist?list={PLAYLIST}", wait_until="domcontentloaded")
    mo_studio._wait_for_login(page)
    page.wait_for_timeout(2800)
    page.evaluate("() => window.scrollTo(0, document.body.scrollHeight)")
    page.wait_for_timeout(800)
    hrefs = page.evaluate(
        """() => [...document.querySelectorAll('a[href*="watch?v="], a[href*="/shorts/"]')]
          .map(a => a.href)"""
    )
    ids = set()
    for href in hrefs:
        if "watch?v=" in href:
            ids.add(href.split("watch?v=", 1)[1][:11])
        elif "/shorts/" in href:
            ids.add(href.split("/shorts/", 1)[1][:11])
    return ids


def _save(page, vid: str) -> bool:
    page.goto(f"https://www.youtube.com/watch?v={vid}", wait_until="domcontentloaded")
    mo_studio._wait_for_login(page)
    page.wait_for_selector("ytd-watch-metadata", timeout=20_000)
    page.wait_for_timeout(1200)
    opened = page.evaluate(
        """() => {
          const root = document.querySelector('ytd-watch-metadata') || document;
          const visible = node => node.offsetWidth || node.offsetHeight;
          const direct = [...root.querySelectorAll('button')].find(node => {
            const aria = node.getAttribute('aria-label') || '';
            return visible(node) && (aria === 'Lưu vào danh sách phát' || aria === 'Danh sách phát' || aria === 'Save to playlist');
          });
          if (direct) {
            direct.click();
            return 'direct';
          }
          const more = [...root.querySelectorAll('button')].find(
            node => (node.getAttribute('aria-label') || '') === 'Thao tác khác' && visible(node)
          );
          if (!more) return '';
          more.click();
          return 'more';
        }"""
    )
    if not opened:
        return False
    page.wait_for_timeout(700)
    if opened == "more":
        saved = page.evaluate(
            """() => {
              const item = [...document.querySelectorAll('ytd-menu-service-item-renderer, tp-yt-paper-item')].find(
                node => ((node.innerText || '').trim().split('\\n')[0] === 'Lưu')
              );
              if (!item) return false;
              item.click();
              return true;
            }"""
        )
        if not saved:
            page.keyboard.press("Escape")
            return False
    page.wait_for_timeout(900)
    result = page.evaluate(
        """(name) => {
          const options = [...document.querySelectorAll('ytd-playlist-add-to-option-renderer, tp-yt-paper-checkbox, yt-formatted-string, label, button')];
          const row = options.find(node => (node.innerText || '').includes(name));
          if (!row) return 'missing';
          const box = row.closest('ytd-playlist-add-to-option-renderer') || row;
          const checked = box.querySelector('[aria-checked="true"], tp-yt-paper-checkbox[checked], #checkbox[aria-checked="true"]');
          if (checked) return 'already';
          box.click();
          return 'clicked';
        }""",
        PLAYLIST_NAME,
    )
    page.wait_for_timeout(700)
    page.keyboard.press("Escape")
    return result in {"already", "clicked"}


def _playlist_ids(token: str) -> set[str]:
    ids: set[str] = set()
    page_token = ""
    while True:
        params = {"part": "snippet", "playlistId": PLAYLIST, "maxResults": 50}
        if page_token:
            params["pageToken"] = page_token
        payload = youtube_api.get(token, "playlistItems", params)
        for item in payload.get("items") or []:
            vid = ((item.get("snippet") or {}).get("resourceId") or {}).get("videoId")
            if vid:
                ids.add(vid)
        page_token = payload.get("nextPageToken") or ""
        if not page_token:
            break
    return ids


def _run_api() -> dict:
    wanted = _wanted()
    if not wanted:
        raise RuntimeError("Không chọn được Short tin để đưa vào playlist.")
    token = youtube_api.access_token()
    have = _playlist_ids(token)
    added, failed, skipped = [], [], []
    for row in wanted:
        vid = row.get("id") or ""
        if not vid or vid in have:
            skipped.append(vid)
            continue
        try:
            youtube_api.post(
                token,
                "playlistItems",
                {"part": "snippet"},
                {
                    "snippet": {
                        "playlistId": PLAYLIST,
                        "resourceId": {"kind": "youtube#video", "videoId": vid},
                    }
                },
            )
            added.append(vid)
            have.add(vid)
        except Exception:
            failed.append(vid)
    have = _playlist_ids(token)
    failed = [vid for vid in failed if vid not in have]
    added = [vid for vid in added if vid in have]
    missing = [row.get("id") for row in wanted[:2] if row.get("id") and row.get("id") not in have]
    failed.extend(vid for vid in missing if vid not in failed)
    result = {
        "playlist": PLAYLIST,
        "wanted": [row.get("id") for row in wanted],
        "added": added,
        "skipped": skipped,
        "failed": failed,
        "have": sorted(have),
        "via": "api",
    }
    STATE.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    return result


def run() -> dict:
    OUT.mkdir(parents=True, exist_ok=True)
    if youtube_api.ready():
        return _run_api()
    wanted = _wanted()
    playwright, context, page = mo_studio._open_chrome()
    added, failed, skipped = [], [], []
    try:
        page.goto(mo_studio.HOME, wait_until="domcontentloaded")
        mo_studio._wait_for_login(page)
        have = _current_ids(page)
        for row in wanted:
            vid = row.get("id") or ""
            if not vid or vid in have:
                skipped.append(vid)
                continue
            try:
                if _save(page, vid):
                    added.append(vid)
                    have.add(vid)
                else:
                    failed.append(vid)
            except Exception:
                failed.append(vid)
        for _ in range(3):
            have = _current_ids(page)
            if all(vid in have for vid in added) and not any(vid not in have for vid in failed):
                break
            page.wait_for_timeout(1500)
        failed = [vid for vid in failed if vid not in have]
        added = [vid for vid in added if vid in have]
    finally:
        context.close()
        playwright.stop()
    result = {
        "playlist": PLAYLIST,
        "wanted": [row.get("id") for row in wanted],
        "added": added,
        "skipped": skipped,
        "failed": failed,
        "have": sorted(have),
    }
    STATE.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    return result


def main() -> int:
    try:
        result = run()
    except Exception as exc:
        print(f"Playlist lỗi ({exc.__class__.__name__}): {exc}")
        return 1
    print(
        f"Playlist {PLAYLIST}: thêm {len(result['added'])}, "
        f"đã có {len(result['skipped'])}, lỗi {len(result['failed'])}."
    )
    if result.get("wanted"):
        print("Playlist muốn:", ", ".join(result["wanted"]))
    return 1 if result["failed"] else 0


if __name__ == "__main__":
    sys.exit(main())
