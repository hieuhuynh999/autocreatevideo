"""Ẩn bản Short đăng trùng gần như không có view. Không xóa video đã có view.

    python us-daily/an_trung.py
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import mo_studio

# Chỉ bản retry / đăng lại cùng tin, view rất thấp. Bản nhiều view giữ công khai
# vì view Shorts công khai mới tính vào ngưỡng YPP.
HIDE = (
    ("FINf3HtdMoU", "Huang Nov 30 bản trùng 7 view"),
    ("lFvawS8gGs4", "Huang Nov 29 bản trùng 1 view"),
    ("uxLUNSaf_eE", "Huang Nvidia Nov 25 bản trùng 1 view"),
    ("hT3N49v5LPE", "Ukraine grid Nov 16 bản trùng 4 view"),
)


def hide_one(page, video_id: str) -> None:
    page.goto(f"https://studio.youtube.com/video/{video_id}/edit", wait_until="domcontentloaded", timeout=60_000)
    page.wait_for_timeout(2500)
    page.keyboard.press("Escape")
    page.wait_for_timeout(400)
    opened = False
    for selector in (
        "ytcp-video-metadata-visibility #select-button",
        "ytcp-video-metadata-visibility",
        "#visibility-button",
    ):
        box = page.locator(selector)
        if box.count() == 0:
            continue
        try:
            box.first.click(timeout=6_000)
            opened = True
            break
        except Exception:
            continue
    if not opened:
        raise RuntimeError(f"Không mở được chế độ hiển thị của {video_id}")
    page.wait_for_timeout(800)
    private = page.locator('tp-yt-paper-radio-button[name="PRIVATE"]')
    if private.count() == 0:
        raise RuntimeError(f"Không thấy lựa chọn Riêng tư cho {video_id}")
    private.first.click(timeout=10_000, force=True)
    page.wait_for_timeout(400)
    done = page.get_by_role("button", name="Xong").or_(page.get_by_role("button", name="Done"))
    if done.count():
        done.first.click(timeout=8_000)
        page.wait_for_timeout(400)
    save = page.locator("#save").or_(page.get_by_role("button", name="Lưu")).or_(page.get_by_role("button", name="Save"))
    save.first.click(timeout=10_000)
    page.wait_for_timeout(1500)
    print(f"Đã chuyển {video_id} sang riêng tư.")


def main() -> int:
    playwright, context, page = mo_studio._open_chrome()
    try:
        page.goto(mo_studio.STUDIO, wait_until="domcontentloaded", timeout=60_000)
        mo_studio._wait_for_login(page)
        for video_id, note in HIDE:
            print(note)
            hide_one(page, video_id)
    finally:
        context.close()
        playwright.stop()
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print(f"Lỗi: {exc}", file=sys.stderr)
        raise
