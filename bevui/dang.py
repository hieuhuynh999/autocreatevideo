"""Đăng gói Bé Vui đã kiểm lên YouTube Studio. Chỉ chạy khi kiểm định và so đối thủ đều đạt.

    python bevui/dang.py --day 2026-12-23
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))

import giao_an
import kenh
import kiem_dinh
import so_sanh
import thu

OUT = ROOT / "output" / "bevui"
CDP = "http://127.0.0.1:9399"


def limited(page) -> bool:
    return page.get_by_text(re.compile(r"giới hạn tải video lên hằng ngày|daily upload limit", re.I)).count() > 0


def close_dialogs(page) -> None:
    for _ in range(3):
        btn = page.get_by_role("button", name=re.compile(r"^đóng$|^close$", re.I))
        if btn.count() and btn.first.is_visible():
            try:
                btn.first.click(timeout=2_000)
                page.wait_for_timeout(400)
                continue
            except Exception:
                pass
        page.keyboard.press("Escape")
        page.wait_for_timeout(300)


def click_upload(page) -> None:
    create = page.get_by_role("button", name=re.compile(r"^tạo$|^create$", re.I))
    if create.count() and create.first.is_visible():
        create.first.click(timeout=10_000)
        page.wait_for_timeout(500)
        item = page.get_by_role("menuitem", name=re.compile(r"tải video lên|upload videos?", re.I))
        if item.count():
            item.first.click(timeout=10_000)
            return
    page.locator("#upload-icon, ytcp-button#upload-icon").first.click(timeout=10_000)


def fill_box(page, box_id: str, text: str) -> None:
    box = page.locator(f"#{box_id} #textbox").first
    box.wait_for(state="visible", timeout=45_000)
    box.click(timeout=10_000, force=True)
    box.fill(text)


def mark_made_for_kids(page) -> None:
    radio = page.locator('tp-yt-paper-radio-button[name="VIDEO_MADE_FOR_KIDS_MFK"]')
    if radio.count():
        radio.first.scroll_into_view_if_needed()
        radio.first.click(timeout=10_000, force=True)
        return
    page.get_by_text(re.compile(r"có, đây là video dành cho trẻ em|yes, it's made for kids", re.I)).first.click(timeout=10_000)


def click_next(page) -> None:
    button = page.locator("#next-button").first
    button.wait_for(state="visible", timeout=30_000)
    for _ in range(60):
        if button.get_attribute("aria-disabled") not in {"true", "True"}:
            button.click(timeout=10_000)
            return
        page.wait_for_timeout(1000)
    raise RuntimeError("Nút Tiếp vẫn bị khóa.")


def publish_public(page) -> None:
    if limited(page):
        raise RuntimeError("YouTube đang giới hạn số video tải lên trong ngày.")
    public = page.locator('tp-yt-paper-radio-button[name="PUBLIC"]')
    public.first.wait_for(state="visible", timeout=60_000)
    public.first.click(timeout=10_000)
    done = page.locator("#done-button").first
    done.wait_for(state="visible", timeout=30_000)
    for _ in range(90):
        if done.get_attribute("aria-disabled") not in {"true", "True"}:
            done.click(timeout=10_000)
            return
        page.wait_for_timeout(1000)
    raise RuntimeError("Nút Đăng vẫn bị khóa.")


def video_link(page) -> str:
    for _ in range(40):
        html = page.content()
        found = re.search(r"https://(?:youtu\.be/|youtube\.com/shorts/|youtube\.com/watch\?v=)([A-Za-z0-9_-]{11})", html)
        if found:
            video_id = found.group(1)
            if "/shorts/" in found.group(0):
                return "https://youtube.com/shorts/" + video_id
            return "https://youtu.be/" + video_id
        page.wait_for_timeout(1000)
    return ""


def upload_one(page, folder: Path, item: dict) -> str:
    video = folder / item["file"]
    close_dialogs(page)
    page.goto(kenh.STUDIO, wait_until="domcontentloaded", timeout=60_000)
    page.wait_for_timeout(1500)
    if "accounts.google.com" in page.url:
        raise RuntimeError("Studio chưa đăng nhập.")
    click_upload(page)
    page.wait_for_timeout(1500)
    if limited(page):
        raise RuntimeError("YouTube đang giới hạn số video tải lên trong ngày.")
    page.locator("input[type=file]").first.set_input_files(str(video))
    page.wait_for_timeout(2000)
    if limited(page):
        raise RuntimeError("YouTube đang giới hạn số video tải lên trong ngày.")
    page.locator("#title-textarea #textbox").first.wait_for(state="visible", timeout=60_000)
    fill_box(page, "title-textarea", item["title"])
    fill_box(page, "description-textarea", item["description"])
    mark_made_for_kids(page)
    for _ in range(3):
        click_next(page)
        page.wait_for_timeout(800)
    publish_public(page)
    page.wait_for_timeout(2500)
    link = video_link(page)
    close_dialogs(page)
    if not link:
        raise RuntimeError(f"Đã bấm đăng nhưng chưa lấy được link {item.get('word')}.")
    return link


def already_posted(folder: Path) -> set[str]:
    path = folder / "da-dang.txt"
    if not path.exists():
        return set()
    posted = set()
    for line in path.read_text(encoding="utf-8").splitlines():
        if "\t" in line:
            posted.add(line.split("\t", 1)[0])
    return posted


def publish(day: str) -> tuple[bool, str]:
    folder = OUT / day
    passed, verdict = kiem_dinh.check(folder)
    if not passed:
        return False, verdict
    rival_ok, rival_report = so_sanh.compare(folder)
    if not rival_ok:
        return False, rival_report
    from playwright.sync_api import sync_playwright

    posted = already_posted(folder)
    lines = [f"Ngày Việt Nam: {day}", verdict, rival_report, ""]
    playwright = sync_playwright().start()
    try:
        browser = playwright.chromium.connect_over_cdp(CDP)
        page = browser.contexts[0].pages[0]
        for name in ("short-1", "short-2"):
            meta = json.loads((folder / f"{name}.json").read_text(encoding="utf-8"))
            word = meta["word"]
            if word in posted:
                lines.append(f"{word}: đã đăng trước đó, không đăng lại.")
                continue
            link = upload_one(page, folder, meta)
            posted.add(word)
            with (folder / "da-dang.txt").open("a", encoding="utf-8") as handle:
                handle.write(f"{word}\t{link}\n")
            lines.append(f"{word}: {link}")
        long_meta = folder / "dai-tuan.json"
        if long_meta.exists() and "dai-tuan" not in posted:
            meta = json.loads(long_meta.read_text(encoding="utf-8"))
            link = upload_one(page, folder, meta)
            with (folder / "da-dang.txt").open("a", encoding="utf-8") as handle:
                handle.write(f"dai-tuan\t{link}\n")
            lines.append(f"Video dài: {link}")
    except Exception as exc:
        lines.append(f"Chưa đăng xong: {exc}")
        return False, "\n".join(lines)
    finally:
        playwright.stop()
    return True, "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--day", default="")
    args = parser.parse_args()
    day = args.day or giao_an.today().isoformat()
    ok, report = publish(day)
    print(report)
    subject = f"[{'OK' if ok else 'LỖI'}] Bé Vui English đăng {day}"
    try:
        print(thu.send_mail(report, subject))
    except Exception as exc:
        print(f"Chưa gửi mail: {exc.__class__.__name__}")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
