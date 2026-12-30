"""Đọc và trả lời bình luận chưa phản hồi trên các video Bé Vui English.

    python bevui/binh_luan.py
    python bevui/binh_luan.py --tra-loi output/bevui/tra-loi.json

File trả lời là danh sách [{"comment": "...", "reply": "..."}].
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import dang
import kenh

INBOX = f"{kenh.STUDIO}/comments/inbox"
LOG = dang.OUT / "binh-luan.json"
EMPTY = "Không tìm thấy bình luận nào"


def _open(page) -> None:
    page.goto(INBOX, wait_until="domcontentloaded", timeout=60_000)
    if "accounts.google.com" in page.url:
        raise RuntimeError("Studio chưa đăng nhập.")
    for _ in range(30):
        page.wait_for_timeout(1000)
        body = page.inner_text("body")
        if page.locator("ytcp-comment-thread").count() or EMPTY in body:
            break
    else:
        raise RuntimeError("Không đọc được hộp bình luận trên Studio.")
    if kenh.CHANNEL_ID not in page.url or "Chưa phản hồi" not in body:
        raise RuntimeError("Studio không mở đúng hộp bình luận chưa phản hồi của Bé Vui.")
    page.wait_for_timeout(1500)


def _cards(page) -> list[dict]:
    return page.evaluate(
        """() => [...document.querySelectorAll('ytcp-comment-thread')].map(t => {
          const pick = s => (t.querySelector(s)?.innerText || '').trim();
          const lines = (t.innerText || '').split('\\n').map(s => s.trim()).filter(Boolean);
          return {
            author: pick('#name') || (lines.find(l => l.startsWith('@')) || '').split(' ')[0],
            comment: pick('#content-text'),
            title: pick('#video-title') || lines[lines.length - 1] || '',
          };
        })"""
    )


def _reply(page, comment: str, reply: str) -> None:
    thread = page.locator("ytcp-comment-thread").filter(has=page.locator("#content-text", has_text=comment)).first
    thread.locator("ytcp-button, button").filter(has_text="Phản hồi").first.click(timeout=10_000)
    box = thread.locator("ytcp-commentbox#reply-dialog-id textarea, textarea#textarea").first
    box.wait_for(state="visible", timeout=10_000)
    box.fill(reply)
    page.wait_for_timeout(500)
    thread.locator("ytcp-commentbox#reply-dialog-id").locator("ytcp-button, button").filter(has_text="Phản hồi").last.click(timeout=10_000)
    page.wait_for_timeout(3000)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--tra-loi", default="")
    args = parser.parse_args()
    from playwright.sync_api import sync_playwright

    dang.ensure_chrome()
    failed = 0
    with sync_playwright() as p:
        page = p.chromium.connect_over_cdp(dang.CDP).contexts[0].new_page()
        try:
            _open(page)
            found = _cards(page)
            if any(not c["comment"] for c in found):
                raise RuntimeError("Có bình luận nhưng chưa đọc được nội dung.")
            cards = [c for c in found if c["comment"] and c["author"].lower() != kenh.HANDLE.lower()
                     and "http" not in c["comment"].lower()]
            if not args.tra_loi:
                LOG.write_text(json.dumps(cards, ensure_ascii=False, indent=2), encoding="utf-8")
                print(f"Bình luận chưa trả lời: {len(cards)}")
                for c in cards:
                    print(json.dumps(c, ensure_ascii=False))
                return 0
            waiting = {c["comment"] for c in cards}
            for row in json.loads(Path(args.tra_loi).read_text(encoding="utf-8")):
                if row["comment"] not in waiting:
                    print(f"Bỏ qua (không còn chờ): {row['comment'][:60]}")
                    continue
                try:
                    _reply(page, row["comment"], row["reply"])
                    _open(page)
                    if row["comment"] in {c["comment"] for c in _cards(page)}:
                        raise RuntimeError("chưa thấy phản hồi được lưu")
                    print(f"Đã trả lời: {row['comment'][:60]} => {row['reply']}")
                except Exception as exc:
                    failed += 1
                    print(f"Lỗi trả lời: {row['comment'][:60]} ({exc.__class__.__name__})")
                    _open(page)
        finally:
            page.close()
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
