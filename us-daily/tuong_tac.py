"""Trả lời bình luận chưa phản hồi trên kênh AMERICAN DATA DAILY.

Chỉ trả lời trên video của kênh. Không in mật khẩu. Không bịa dữ kiện.

    python us-daily/tuong_tac.py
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
SHOT = OUT / "studio-comments.jpg"
LOG = OUT / "binh-luan.json"
CHANNEL = "@AMERICANDATADAILY"
CHANNEL_ID = youtube_api.CHANNEL


def _story(title: str) -> str:
    text = re.sub(r"\s*\|\s*[A-Z][a-z]{2}\s+\d+.*$", "", title or "")
    text = text.replace("#Shorts", "").strip(" |")
    return text[:90] or "today's U.S. story"


def _reply_for(comment: str, title: str) -> str:
    story = _story(title)
    lower = comment.lower()
    if any(word in lower for word in ("congrat", "thank", "thanks", "good job", "well done")):
        return f"Thanks for watching. This Short is about {story}."
    if "?" in comment:
        return f"This Short follows the newsrooms named in the description. The story is {story}."
    return f"Thanks for the note. This Short covers {story}."


def _cards(page) -> list[dict]:
    return page.evaluate(
        """() => {
          const threads = [...document.querySelectorAll('ytcp-comment-thread')];
          return threads.map(thread => {
            const text = thread.innerText || '';
            const lines = text.split('\\n').map(s => s.trim()).filter(Boolean);
            const author = (lines.find(line => line.startsWith('@')) || '').split(' ')[0];
            const replyCount = /([0-9]+) phản hồi/.exec(text);
            const title = lines.length ? lines[lines.length - 1] : '';
            const comment = lines.find((line, index) => index > 0 && !line.startsWith('@') && line !== 'Phản hồi' && !line.includes('phản hồi') && line !== title) || '';
            return {author, comment, title, replies: replyCount ? Number(replyCount[1]) : 0, raw: text.slice(0, 400)};
          });
        }"""
    )


def _open_reply(page, comment: str) -> bool:
    return bool(
        page.evaluate(
            """(comment) => {
              const threads = [...document.querySelectorAll('ytcp-comment-thread, ytcp-comment')];
              const thread = threads.find(node => (node.innerText || '').includes(comment));
              if (!thread) return false;
              const btn = [...thread.querySelectorAll('ytcp-button, button')].find(
                node => (node.innerText || '').trim() === 'Phản hồi'
              );
              if (!btn) return false;
              btn.click();
              return true;
            }""",
            comment,
        )
    )


def _submit_reply(page, reply: str) -> bool:
    box = page.locator("ytcp-commentbox#reply-dialog-id textarea, textarea#textarea").last
    box.wait_for(state="visible", timeout=10_000)
    box.click()
    box.fill(reply)
    page.wait_for_timeout(400)
    typed = box.input_value()
    if reply[:16] not in typed:
        box.type(reply, delay=8)
    return bool(
        page.evaluate(
            """() => {
              const box = document.querySelector('ytcp-commentbox#reply-dialog-id');
              if (!box) return false;
              const buttons = [...box.querySelectorAll('ytcp-button, button')];
              const submit = buttons.reverse().find(node => (node.innerText || '').trim() === 'Phản hồi');
              if (!submit) return false;
              submit.click();
              return true;
            }"""
        )
    )


def _seed_recent_shorts(token: str) -> list[str]:
    """Thả 1 bình luận mở thảo luận cho Short mới (trong 48 giờ) chưa có bình luận nào."""
    from datetime import datetime, timedelta, timezone

    seeded: list[str] = []
    channels = youtube_api.get(token, "channels", {"part": "contentDetails", "mine": "true"})
    items = channels.get("items") or []
    if not items:
        return seeded
    uploads = ((items[0].get("contentDetails") or {}).get("relatedPlaylists") or {}).get("uploads")
    if not uploads:
        return seeded
    pl = youtube_api.get(token, "playlistItems", {"part": "snippet,contentDetails", "playlistId": uploads, "maxResults": "6"})
    cutoff = datetime.now(timezone.utc) - timedelta(hours=48)
    ids = []
    for row in pl.get("items") or []:
        sn = row.get("snippet") or {}
        stamp = (sn.get("publishedAt") or "").replace("Z", "+00:00")
        vid = ((sn.get("resourceId") or {}).get("videoId")) or (row.get("contentDetails") or {}).get("videoId")
        if not stamp or not vid:
            continue
        if datetime.fromisoformat(stamp) >= cutoff:
            ids.append(vid)
    if not ids:
        return seeded
    vids = youtube_api.get(token, "videos", {"part": "contentDetails,statistics,status", "id": ",".join(ids[:3])})
    for row in vids.get("items") or []:
        if ((row.get("status") or {}).get("privacyStatus") or "") != "public":
            continue
        secs = youtube_api.duration_seconds((row.get("contentDetails") or {}).get("duration") or "")
        comments = int((row.get("statistics") or {}).get("commentCount") or 0)
        vid = row.get("id") or ""
        if not vid or secs <= 0 or secs > 60 or comments > 0:
            continue
        try:
            youtube_api.post(
                token,
                "commentThreads",
                {"part": "snippet"},
                {
                    "snippet": {
                        "videoId": vid,
                        "topLevelComment": {
                            "snippet": {
                                "textOriginal": "What's your take on this story? Full newsroom source is linked in the description."
                            }
                        },
                    }
                },
            )
            seeded.append(vid)
        except Exception:
            continue
    return seeded


def _run_api() -> dict:
    token = youtube_api.access_token()
    replied, skipped, failed = [], [], []
    page_token = ""
    seen = 0
    while True:
        params = {
            "part": "snippet,replies",
            "allThreadsRelatedToChannelId": CHANNEL_ID,
            "maxResults": 50,
            "textFormat": "plainText",
        }
        if page_token:
            params["pageToken"] = page_token
        payload = youtube_api.get(token, "commentThreads", params)
        for thread in payload.get("items") or []:
            seen += 1
            top = ((thread.get("snippet") or {}).get("topLevelComment") or {}).get("snippet") or {}
            comment = (top.get("textDisplay") or "").strip()
            author_id = ((top.get("authorChannelId") or {}).get("value")) or ""
            video_id = top.get("videoId") or (thread.get("snippet") or {}).get("videoId") or ""
            replies = ((thread.get("replies") or {}).get("comments")) or []
            already = any(
                ((row.get("snippet") or {}).get("authorChannelId") or {}).get("value") == CHANNEL_ID
                for row in replies
            )
            title = ""
            if video_id:
                try:
                    video = youtube_api.get(token, "videos", {"part": "snippet", "id": video_id})
                    items = video.get("items") or []
                    title = ((items[0].get("snippet") or {}).get("title")) if items else ""
                except Exception:
                    title = ""
            if not comment or author_id == CHANNEL_ID or already or (thread.get("snippet") or {}).get("totalReplyCount"):
                skipped.append(comment[:60] or author_id)
                continue
            if "http://" in comment.lower() or "https://" in comment.lower():
                skipped.append(comment[:60])
                continue
            reply = _reply_for(comment, title)
            parent = ((thread.get("snippet") or {}).get("topLevelComment") or {}).get("id") or thread.get("id")
            try:
                youtube_api.post(
                    token,
                    "comments",
                    {"part": "snippet"},
                    {"snippet": {"parentId": parent, "textOriginal": reply}},
                )
                replied.append({"comment": comment, "reply": reply, "title": title})
            except Exception as exc:
                failed.append(f"{comment[:40]} ({exc.__class__.__name__})")
        page_token = payload.get("nextPageToken") or ""
        if not page_token or seen >= 100:
            break
    seeded = _seed_recent_shorts(token)
    result = {"replied": replied, "skipped": skipped, "failed": failed, "seeded": seeded, "seen": seen, "via": "api"}
    LOG.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    return result


def run() -> dict:
    OUT.mkdir(parents=True, exist_ok=True)
    if youtube_api.ready():
        return _run_api()
    playwright, context, page = mo_studio._open_chrome()
    replied, skipped, failed = [], [], []
    try:
        inbox = f"{mo_studio.STUDIO}/comments/inbox"
        page.goto(mo_studio.HOME, wait_until="domcontentloaded")
        mo_studio._wait_for_login(page)
        page.goto(inbox, wait_until="domcontentloaded")
        mo_studio._wait_for_login(page)
        page.wait_for_timeout(4000)
        cards = _cards(page)
        for card in cards:
            author = card.get("author") or ""
            comment = (card.get("comment") or "").strip()
            title = card.get("title") or ""
            if not comment or author.upper() == CHANNEL or card.get("replies"):
                skipped.append(comment[:60] or author)
                continue
            if "http://" in comment.lower() or "https://" in comment.lower():
                skipped.append(comment[:60])
                continue
            reply = _reply_for(comment, title)
            try:
                if not _open_reply(page, comment):
                    failed.append(comment[:60])
                    continue
                page.wait_for_timeout(800)
                if not _submit_reply(page, reply):
                    failed.append(comment[:60])
                    continue
                page.wait_for_timeout(1800)
                replied.append({"comment": comment, "reply": reply, "title": title})
            except Exception as exc:
                failed.append(f"{comment[:40]} ({exc.__class__.__name__})")
            page.goto(inbox, wait_until="domcontentloaded")
            page.wait_for_timeout(2200)
        page.screenshot(path=str(SHOT), full_page=True)
    finally:
        context.close()
        playwright.stop()
    result = {"replied": replied, "skipped": skipped, "failed": failed, "seen": len(replied) + len(skipped) + len(failed)}
    LOG.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    return result


def main() -> int:
    result = run()
    print(f"Đã trả lời {len(result['replied'])} bình luận. Bỏ qua {len(result['skipped'])}. Lỗi {len(result['failed'])}.")
    for row in result["replied"]:
        print("-", row["comment"][:80], "=>", row["reply"])
    return 1 if result["failed"] else 0


if __name__ == "__main__":
    sys.exit(main())
