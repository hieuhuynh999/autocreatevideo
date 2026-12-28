"""Đăng gói Bé Vui đã kiểm lên YouTube Studio. Chỉ chạy khi kiểm định và so đối thủ đều đạt.

    python bevui/dang.py --day 2026-12-23
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import datetime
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


LIMIT = re.compile(
    r"giới hạn tải(?: video)? lên hằng ngày|đã đạt giới hạn tải video lên hằng ngày|đã đạt đến giới hạn tải lên|daily upload limit",
    re.I,
)

# Bản chữ chuyển động đã công khai. Không đăng lại các từ này.
PUBLIC_MOTION = {
    "Hello": "https://youtube.com/shorts/J8M8aIxC7vE",
    "Goodbye": "https://youtube.com/shorts/1LVjKSV0Ft8",
    "Apple": "https://youtube.com/shorts/-_Oa81pnYNU",
    "Banana": "https://youtube.com/shorts/ujmqc6e35wg",
    "Orange": "https://youtube.com/shorts/DZ7OD6ztIBQ",
    "Cat": "https://youtube.com/shorts/CLxK9XScWXE",
    "Dog": "https://youtube.com/shorts/C2oqHKwUdXI",
    "Rabbit": "https://youtube.com/shorts/skvtz2v0u3g",
    "Red": "https://youtube.com/shorts/dYxhfo9qx70",
    "Blue": "https://youtube.com/shorts/8ODiaal4NbU",
    "Yellow": "https://youtube.com/shorts/HNIm-PLxZbE",
    "One": "https://youtube.com/shorts/BoG2hMHuECQ",
}

PLAYLIST_FOR = {
    "Hello": "Chào hỏi | Bé Vui English",
    "Goodbye": "Chào hỏi | Bé Vui English",
    "Please": "Chào hỏi | Bé Vui English",
    "Thank you": "Chào hỏi | Bé Vui English",
    "Apple": "Trái cây | Bé Vui English",
    "Banana": "Trái cây | Bé Vui English",
    "Orange": "Trái cây | Bé Vui English",
    "Cat": "Con vật | Bé Vui English",
    "Dog": "Con vật | Bé Vui English",
    "Rabbit": "Con vật | Bé Vui English",
    "Bird": "Con vật | Bé Vui English",
    "Fish": "Con vật | Bé Vui English",
    "Duck": "Con vật | Bé Vui English",
    "Grapes": "Trái cây | Bé Vui English",
    "Milk": "Đồ ăn | Bé Vui English",
    "Red": "Màu sắc | Bé Vui English",
    "Blue": "Màu sắc | Bé Vui English",
    "Yellow": "Màu sắc | Bé Vui English",
    "Green": "Màu sắc | Bé Vui English",
    "Pink": "Màu sắc | Bé Vui English",
    "Black": "Màu sắc | Bé Vui English",
    "One": "Số đếm | Bé Vui English",
    "Two": "Số đếm | Bé Vui English",
    "Three": "Số đếm | Bé Vui English",
    "Four": "Số đếm | Bé Vui English",
    "Five": "Số đếm | Bé Vui English",
    "A": "Chữ cái | Bé Vui English",
    "B": "Chữ cái | Bé Vui English",
    "C": "Chữ cái | Bé Vui English",
    "D": "Chữ cái | Bé Vui English",
    "E": "Chữ cái | Bé Vui English",
    "Circle": "Hình khối | Bé Vui English",
    "Square": "Hình khối | Bé Vui English",
    "Star": "Hình khối | Bé Vui English",
    "Triangle": "Hình khối | Bé Vui English",
    "Rectangle": "Hình khối | Bé Vui English",
    "Mom": "Gia đình | Bé Vui English",
    "Dad": "Gia đình | Bé Vui English",
    "Baby": "Gia đình | Bé Vui English",
    "Grandma": "Gia đình | Bé Vui English",
    "Eyes": "Cơ thể | Bé Vui English",
    "Hands": "Cơ thể | Bé Vui English",
    "Nose": "Cơ thể | Bé Vui English",
    "Ears": "Cơ thể | Bé Vui English",
    "F": "Chữ cái | Bé Vui English",
    "G": "Chữ cái | Bé Vui English",
    "Water": "Đồ ăn | Bé Vui English",
    "Bread": "Đồ ăn | Bé Vui English",
    "White": "Màu sắc | Bé Vui English",
    "Brown": "Màu sắc | Bé Vui English",
    "Mouth": "Cơ thể | Bé Vui English",
    "Feet": "Cơ thể | Bé Vui English",
    "Grandpa": "Gia đình | Bé Vui English",
    "Brother": "Gia đình | Bé Vui English",
    "Sun": "Thiên nhiên | Bé Vui English",
    "Moon": "Thiên nhiên | Bé Vui English",
    "Jump": "Hành động | Bé Vui English",
    "Run": "Hành động | Bé Vui English",
    "Happy": "Cảm xúc | Bé Vui English",
    "Sad": "Cảm xúc | Bé Vui English",
    "H": "Chữ cái | Bé Vui English",
    "I": "Chữ cái | Bé Vui English",
    "Rice": "Đồ ăn | Bé Vui English",
    "Egg": "Đồ ăn | Bé Vui English",
    "Purple": "Màu sắc | Bé Vui English",
    "Six": "Số đếm | Bé Vui English",
    "Cow": "Con vật | Bé Vui English",
    "Pig": "Con vật | Bé Vui English",
    "Sister": "Gia đình | Bé Vui English",
    "Hair": "Cơ thể | Bé Vui English",
    "Rain": "Thiên nhiên | Bé Vui English",
    "Tree": "Thiên nhiên | Bé Vui English",
    "Sleep": "Hành động | Bé Vui English",
    "Sit": "Hành động | Bé Vui English",
    "Hat": "Đồ dùng | Bé Vui English",
    "Shoes": "Đồ dùng | Bé Vui English",
    "J": "Chữ cái | Bé Vui English",
    "K": "Chữ cái | Bé Vui English",
    "Juice": "Đồ ăn | Bé Vui English",
    "Cake": "Đồ ăn | Bé Vui English",
    "Seven": "Số đếm | Bé Vui English",
    "Eight": "Số đếm | Bé Vui English",
    "Horse": "Con vật | Bé Vui English",
    "Sheep": "Con vật | Bé Vui English",
    "Flower": "Thiên nhiên | Bé Vui English",
    "Cloud": "Thiên nhiên | Bé Vui English",
    "Walk": "Hành động | Bé Vui English",
    "Drink": "Hành động | Bé Vui English",
    "Book": "Đồ dùng | Bé Vui English",
    "Cup": "Đồ dùng | Bé Vui English",
    "L": "Chữ cái | Bé Vui English",
    "M": "Chữ cái | Bé Vui English",
    "Lemon": "Trái cây | Bé Vui English",
    "Corn": "Đồ ăn | Bé Vui English",
    "Nine": "Số đếm | Bé Vui English",
    "Ten": "Số đếm | Bé Vui English",
    "Goat": "Con vật | Bé Vui English",
    "Chicken": "Con vật | Bé Vui English",
    "Leaf": "Thiên nhiên | Bé Vui English",
    "Sky": "Thiên nhiên | Bé Vui English",
    "Clap": "Hành động | Bé Vui English",
    "Eat": "Hành động | Bé Vui English",
    "Pencil": "Đồ dùng | Bé Vui English",
    "Bag": "Đồ dùng | Bé Vui English",
    "N": "Chữ cái | Bé Vui English",
    "O": "Chữ cái | Bé Vui English",
    "Lion": "Con vật | Bé Vui English",
    "Elephant": "Con vật | Bé Vui English",
    "Nest": "Thiên nhiên | Bé Vui English",
    "Spoon": "Đồ dùng | Bé Vui English",
    "Soup": "Đồ ăn | Bé Vui English",
    "Mango": "Trái cây | Bé Vui English",
    "Monkey": "Con vật | Bé Vui English",
    "Frog": "Con vật | Bé Vui English",
    "Gray": "Màu sắc | Bé Vui English",
    "Arm": "Cơ thể | Bé Vui English",
    "Stand": "Hành động | Bé Vui English",
    "Door": "Đồ dùng | Bé Vui English",
    "P": "Chữ cái | Bé Vui English",
    "Q": "Chữ cái | Bé Vui English",
    "Bear": "Con vật | Bé Vui English",
    "Turtle": "Con vật | Bé Vui English",
    "Bed": "Đồ dùng | Bé Vui English",
    "Window": "Đồ dùng | Bé Vui English",
    "Noodles": "Đồ ăn | Bé Vui English",
    "Cheese": "Đồ ăn | Bé Vui English",
    "Grass": "Thiên nhiên | Bé Vui English",
    "Bee": "Con vật | Bé Vui English",
    "Open": "Hành động | Bé Vui English",
    "Close": "Hành động | Bé Vui English",
    "Car": "Xe cộ | Bé Vui English",
    "Bus": "Xe cộ | Bé Vui English",
    "R": "Chữ cái | Bé Vui English",
    "S": "Chữ cái | Bé Vui English",
    "Ant": "Con vật | Bé Vui English",
    "Snake": "Con vật | Bé Vui English",
    "Chair": "Đồ dùng | Bé Vui English",
    "Table": "Đồ dùng | Bé Vui English",
    "Cookie": "Đồ ăn | Bé Vui English",
    "Rock": "Thiên nhiên | Bé Vui English",
    "Hill": "Thiên nhiên | Bé Vui English",
    "Wash": "Hành động | Bé Vui English",
    "Tooth": "Cơ thể | Bé Vui English",
    "Train": "Xe cộ | Bé Vui English",
    "Bike": "Xe cộ | Bé Vui English",
    "Plane": "Xe cộ | Bé Vui English",
    "T": "Chữ cái | Bé Vui English",
    "U": "Chữ cái | Bé Vui English",
    "Tiger": "Con vật | Bé Vui English",
    "Owl": "Con vật | Bé Vui English",
    "Bowl": "Đồ dùng | Bé Vui English",
    "Fork": "Đồ dùng | Bé Vui English",
    "Pear": "Trái cây | Bé Vui English",
    "Watermelon": "Trái cây | Bé Vui English",
    "River": "Thiên nhiên | Bé Vui English",
    "Mountain": "Thiên nhiên | Bé Vui English",
    "Smile": "Cảm xúc | Bé Vui English",
    "Hug": "Hành động | Bé Vui English",
    "Boat": "Xe cộ | Bé Vui English",
    "Truck": "Xe cộ | Bé Vui English",
}


def limited(page) -> bool:
    try:
        text = page.inner_text("body")
    except Exception:
        text = ""
    return bool(LIMIT.search(text))


def studio_page(browser):
    for context in browser.contexts:
        for page in context.pages:
            if "studio.youtube.com" in page.url or "youtube.com" in page.url:
                return page
    context = browser.contexts[0]
    return context.pages[0] if context.pages else context.new_page()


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
    close_dialogs(page)
    create = page.get_by_role("button", name=re.compile(r"^tạo$|^create$", re.I))
    if create.count() and create.first.is_visible():
        create.first.click(timeout=10_000)
        item = page.get_by_role("menuitem", name=re.compile(r"tải video lên|upload videos?", re.I))
        try:
            item.first.wait_for(state="visible", timeout=8_000)
            item.first.click(timeout=10_000)
            return
        except Exception:
            page.keyboard.press("Escape")
            page.wait_for_timeout(300)
            close_dialogs(page)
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


def stop_if_limited(page) -> None:
    if not limited(page):
        return
    close_dialogs(page)
    raise RuntimeError("YouTube đang giới hạn số video tải lên trong ngày.")


def click_next(page) -> None:
    button = page.locator("#next-button").first
    for _ in range(45):
        stop_if_limited(page)
        if button.count() and button.is_visible():
            break
        page.wait_for_timeout(1000)
    else:
        stop_if_limited(page)
        raise RuntimeError("Studio chưa mở nút Tiếp.")
    for _ in range(60):
        stop_if_limited(page)
        if button.get_attribute("aria-disabled") not in {"true", "True"}:
            button.click(timeout=10_000)
            return
        page.wait_for_timeout(1000)
    raise RuntimeError("Nút Tiếp vẫn bị khóa.")


def publish_public(page) -> None:
    stop_if_limited(page)
    public = page.locator('tp-yt-paper-radio-button[name="PUBLIC"]')
    public.first.wait_for(state="visible", timeout=60_000)
    public.first.click(timeout=10_000)
    done = page.locator("#done-button").first
    done.wait_for(state="visible", timeout=30_000)
    for _ in range(90):
        stop_if_limited(page)
        if done.get_attribute("aria-disabled") not in {"true", "True"}:
            done.click(timeout=10_000)
            return
        page.wait_for_timeout(1000)
    stop_if_limited(page)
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


def set_thumbnail(page, link: str, image: Path) -> None:
    video_id = video_id_of(link)
    if not video_id:
        raise RuntimeError("Thiếu mã video để gắn ảnh thu nhỏ.")
    page.goto(f"https://studio.youtube.com/video/{video_id}/edit", wait_until="domcontentloaded", timeout=60_000)
    page.wait_for_timeout(2000)
    chooser = page.locator("input[type=file][accept*='image']")
    if chooser.count() == 0:
        raise RuntimeError("Studio không mở ô tải ảnh thu nhỏ.")
    chooser.first.set_input_files(str(image))
    page.wait_for_timeout(1500)
    save = page.get_by_role("button", name=re.compile(r"^Lưu$"))
    if save.count() and save.first.is_enabled():
        save.first.click()
        page.wait_for_timeout(2500)


def video_id_of(link: str) -> str:
    found = re.search(r"([A-Za-z0-9_-]{11})$", link.rstrip("/").split("v=")[-1])
    return found.group(1) if found else ""


def _open_video_edit(page, video_id: str) -> None:
    page.goto(f"https://studio.youtube.com/video/{video_id}/edit", wait_until="domcontentloaded", timeout=60_000)
    page.wait_for_timeout(2000)
    page.keyboard.press("Escape")
    more = page.get_by_text("Hiện thêm", exact=True)
    if more.count() and more.first.is_visible():
        more.first.click()
        page.wait_for_timeout(500)


def _tags_on_page(page) -> list[str]:
    body = page.inner_text("body")
    start = body.find("Thẻ (từ khóa)")
    end = body.find("Ngôn ngữ", start)
    if start < 0 or end < 0:
        return []
    skip = {"Thẻ (từ khóa)", "Tìm hiểu thêm", "Nhập dấu phẩy sau mỗi thẻ"}
    found = []
    for line in body[start:end].splitlines():
        text = line.strip()
        if not text or text in skip or text.endswith("/500") or text.startswith("Thẻ có thể"):
            continue
        found.append(text)
    return found


def _add_missing_tags(page, tags: list[str]) -> None:
    have = set(_tags_on_page(page))
    missing = [word for word in tags if word and word not in have]
    if not missing:
        return
    tag = page.locator('input[aria-label="Thẻ (từ khóa)"]').first
    tag.scroll_into_view_if_needed()
    tag.focus()
    page.wait_for_timeout(200)
    for word in missing:
        page.keyboard.type(word, delay=12)
        page.wait_for_timeout(150)
        page.keyboard.press("Enter")
        page.wait_for_timeout(150)
    page.keyboard.press("Escape")
    page.wait_for_timeout(200)


def _save_edit(page) -> None:
    page.keyboard.press("Escape")
    save = page.get_by_role("button", name=re.compile(r"^Lưu$"))
    if save.count() and save.first.is_enabled():
        save.first.click()
        page.wait_for_timeout(2500)


def package_video(page, link: str, item: dict) -> None:
    """Gắn thẻ, ngôn ngữ và danh mục Giáo dục sau khi đăng. Không đổi chế độ công khai."""
    video_id = video_id_of(link)
    if not video_id:
        raise RuntimeError("Thiếu mã video để gắn thẻ.")
    tags = [word for word in (item.get("tags") or [item.get("word") or "", "tiếng Anh cho bé"]) if word]
    _open_video_edit(page, video_id)
    _add_missing_tags(page, tags)
    page.get_by_text("Ngôn ngữ video", exact=True).first.click()
    page.wait_for_timeout(300)
    if page.get_by_text("Tiếng Anh", exact=True).count() == 0:
        page.get_by_text("Chọn", exact=True).first.click()
        page.wait_for_timeout(300)
    page.get_by_text("Tiếng Anh", exact=True).last.click()
    page.wait_for_timeout(300)
    page.get_by_text("Ngôn ngữ của tiêu đề và nội dung mô tả", exact=True).first.click()
    page.wait_for_timeout(300)
    if page.get_by_text("Tiếng Việt", exact=True).count() == 0:
        page.get_by_text("Chọn", exact=True).last.click()
        page.wait_for_timeout(300)
    page.get_by_text("Tiếng Việt", exact=True).last.click()
    page.wait_for_timeout(300)
    current = page.get_by_text("Mọi người và blog", exact=True)
    if current.count():
        current.first.click()
        page.wait_for_timeout(300)
        page.get_by_text("Giáo dục", exact=True).last.click()
        page.wait_for_timeout(300)
    _save_edit(page)
    for _attempt in range(2):
        _open_video_edit(page, video_id)
        missing = [word for word in tags if word not in _tags_on_page(page)]
        if not missing:
            return
        _add_missing_tags(page, tags)
        _save_edit(page)
    _open_video_edit(page, video_id)
    missing = [word for word in tags if word not in _tags_on_page(page)]
    if missing:
        raise RuntimeError("Thẻ chưa lưu: " + ", ".join(missing))


def _playlist_box(page, title: str):
    dialog = page.locator("ytcp-playlist-dialog").last
    row = dialog.get_by_text(title, exact=True).first
    row.wait_for(state="visible", timeout=10_000)
    box = row.locator("xpath=ancestor::*[.//*[@role='checkbox'] or .//ytcp-checkbox-lit][1]").locator("[role=checkbox]").first
    return row, box


def _playlist_is_checked(page, title: str) -> bool:
    _row, box = _playlist_box(page, title)
    return bool(box.count()) and box.get_attribute("aria-checked") == "true"


LONG_PLAYLIST = "Ôn tuần | Bé Vui English"


def add_to_playlist(page, link: str, word: str, title: str = "") -> str:
    """Gắn video vào playlist. Chỉ báo xong khi mở lại vẫn thấy đã chọn."""
    title = title or PLAYLIST_FOR.get(word, "")
    video_id = video_id_of(link)
    if not title or not video_id:
        return ""
    done = page.get_by_role("button", name=re.compile(r"^Xong$"))
    for _attempt in range(2):
        page.goto(f"https://studio.youtube.com/video/{video_id}/edit", wait_until="domcontentloaded", timeout=60_000)
        page.wait_for_timeout(2000)
        page.locator("ytcp-video-metadata-playlists").first.click(timeout=10_000)
        page.wait_for_timeout(700)
        if _playlist_is_checked(page, title):
            done.last.click()
            return title
        row, box = _playlist_box(page, title)
        row.click()
        page.wait_for_timeout(400)
        if not _playlist_is_checked(page, title) and box.count():
            box.click(force=True)
            page.wait_for_timeout(300)
        if not _playlist_is_checked(page, title):
            page.keyboard.press("Escape")
            page.wait_for_timeout(300)
            continue
        done.last.click()
        page.wait_for_timeout(600)
        save = page.get_by_role("button", name=re.compile(r"^Lưu$"))
        if save.count() and save.first.is_enabled():
            save.first.click()
            page.wait_for_timeout(2500)
        page.goto(f"https://studio.youtube.com/video/{video_id}/edit", wait_until="domcontentloaded", timeout=60_000)
        page.wait_for_timeout(2000)
        page.locator("ytcp-video-metadata-playlists").first.click(timeout=10_000)
        page.wait_for_timeout(700)
        saved = _playlist_is_checked(page, title)
        done.last.click()
        page.wait_for_timeout(400)
        if saved:
            return title
    raise RuntimeError(f"Chưa gắn được playlist {title}.")


def upload_one(page, folder: Path, item: dict) -> str:
    video = folder / item["file"]
    close_dialogs(page)
    page.goto(kenh.STUDIO, wait_until="domcontentloaded", timeout=60_000)
    page.wait_for_timeout(1500)
    if "accounts.google.com" in page.url:
        raise RuntimeError("Studio chưa đăng nhập.")
    click_upload(page)
    page.wait_for_timeout(1500)
    stop_if_limited(page)
    page.locator("input[type=file]").first.set_input_files(str(video))
    title = page.locator("#title-textarea #textbox").first
    for _ in range(60):
        stop_if_limited(page)
        if title.count() and title.is_visible():
            break
        page.wait_for_timeout(1000)
    else:
        stop_if_limited(page)
        raise RuntimeError("Studio chưa mở ô tiêu đề sau khi chọn video.")
    fill_box(page, "title-textarea", item["title"])
    fill_box(page, "description-textarea", item["description"])
    mark_made_for_kids(page)
    stop_if_limited(page)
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


LEDGER = OUT / "da-dang-kenh.txt"


def channel_posted() -> dict[str, str]:
    posted = dict(PUBLIC_MOTION)
    if LEDGER.exists():
        for line in LEDGER.read_text(encoding="utf-8").splitlines():
            if "\t" in line:
                word, link = line.split("\t", 1)
                posted[word] = link
    return posted


def remember(word: str, link: str) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    with LEDGER.open("a", encoding="utf-8") as handle:
        handle.write(f"{word}\t{link}\n")
    PUBLIC_MOTION[word] = link


def already_posted(folder: Path) -> set[str]:
    posted = set(channel_posted())
    path = folder / "da-dang.txt"
    if not path.exists():
        return posted
    for line in path.read_text(encoding="utf-8").splitlines():
        if "\t" not in line:
            continue
        key = line.split("\t", 1)[0]
        posted.add(key)
        if key == "short-1.mp4":
            meta = folder / "short-1.json"
        elif key == "short-2.mp4":
            meta = folder / "short-2.json"
        else:
            meta = None
        if meta and meta.exists():
            word = json.loads(meta.read_text(encoding="utf-8")).get("word")
            if word:
                posted.add(word)
    return posted


def ensure_pack(day: str) -> Path:
    """Dựng lại gói của đúng ngày trước khi đăng. File cũ có thể còn nhịp chậm hoặc động tác cũ."""
    import subprocess

    folder = OUT / day
    subprocess.run([sys.executable, str(ROOT / "bevui" / "lam_short.py"), "--day", day], cwd=ROOT, check=True)
    when = datetime.strptime(day, "%Y-%m-%d").date()
    if when.weekday() == 6:
        subprocess.run([sys.executable, str(ROOT / "bevui" / "lam_dai.py"), "--day", day], cwd=ROOT, check=True)
    return folder


def publish(day: str) -> tuple[bool, str]:
    folder = ensure_pack(day)
    passed, verdict = kiem_dinh.check(folder)
    if not passed:
        return False, verdict
    rival_ok, rival_report = so_sanh.compare(folder)
    if not rival_ok:
        return False, rival_report
    posted = already_posted(folder)
    lines = [f"Ngày Việt Nam: {day}", verdict, rival_report, ""]
    pending = []
    for name in ("short-1", "short-2"):
        meta = json.loads((folder / f"{name}.json").read_text(encoding="utf-8"))
        word = meta["word"]
        if word in posted or name in posted or f"{name}.mp4" in posted:
            link = PUBLIC_MOTION.get(word, "")
            lines.append(f"{word}: đã đăng trước đó, không đăng lại. {link}".strip())
            continue
        pending.append((name, meta))
    long_pending = (folder / "dai-tuan.json").exists() and "dai-tuan" not in posted
    if not pending and not long_pending:
        return True, "\n".join(lines)
    from playwright.sync_api import sync_playwright

    playwright = sync_playwright().start()
    try:
        browser = playwright.chromium.connect_over_cdp(CDP)
        page = studio_page(browser)
        for name, meta in pending:
            word = meta["word"]
            link = upload_one(page, folder, meta)
            posted.add(word)
            with (folder / "da-dang.txt").open("a", encoding="utf-8") as handle:
                handle.write(f"{word}\t{link}\n")
            remember(word, link)
            lines.append(f"{word}: {link}")
            try:
                package_video(page, link, meta)
                lines.append(f"{word}: đã gắn thẻ, tiếng Anh và danh mục Giáo dục")
            except Exception as exc:
                lines.append(f"{word}: chưa gắn thẻ ({exc.__class__.__name__})")
            try:
                playlist = add_to_playlist(page, link, word)
                if playlist:
                    lines.append(f"{word}: đã vào playlist {playlist}")
            except Exception as exc:
                lines.append(f"{word}: chưa gắn playlist ({exc.__class__.__name__})")
        long_meta = folder / "dai-tuan.json"
        if long_meta.exists() and "dai-tuan" not in posted:
            meta = json.loads(long_meta.read_text(encoding="utf-8"))
            link = upload_one(page, folder, meta)
            with (folder / "da-dang.txt").open("a", encoding="utf-8") as handle:
                handle.write(f"dai-tuan\t{link}\n")
            lines.append(f"Video dài: {link}")
            try:
                package_video(page, link, {"word": "Bé Vui English", "tags": ["tiếng Anh cho bé", "Bé Vui English", "học tiếng Anh cho bé", "ôn tiếng Anh cho bé"]})
                lines.append("Video dài: đã gắn thẻ, tiếng Anh và danh mục Giáo dục")
            except Exception as exc:
                lines.append(f"Video dài: chưa gắn thẻ ({exc.__class__.__name__})")
            thumb = folder / "thumbnail-dai.png"
            if thumb.exists():
                try:
                    set_thumbnail(page, link, thumb)
                    lines.append("Video dài: đã gắn ảnh thu nhỏ Ôn cả tuần")
                except Exception as exc:
                    lines.append(f"Video dài: chưa gắn ảnh thu nhỏ ({exc.__class__.__name__})")
            try:
                playlist = add_to_playlist(page, link, "dai-tuan", LONG_PLAYLIST)
                if playlist:
                    lines.append(f"Video dài: đã vào playlist {playlist}")
            except Exception as exc:
                lines.append(f"Video dài: chưa gắn playlist ({exc.__class__.__name__})")
    except Exception as exc:
        lines.append(f"Chưa đăng xong: {exc}")
        return False, "\n".join(lines)
    finally:
        playwright.stop()
    return True, "\n".join(lines)


def next_open_day(day: str) -> str:
    """Nếu từ của ngày này đã công khai, lấy ngày kế tiếp chưa đăng. Không đăng sớm gói Chủ nhật."""
    from datetime import timedelta

    posted = set(channel_posted())
    when = datetime.strptime(day, "%Y-%m-%d").date()
    for _ in range(8):
        words = [lesson["word"] for lesson in giao_an.lessons_on(when)]
        sunday_ok = when.weekday() != 6 or when <= giao_an.today()
        if sunday_ok and any(word not in posted for word in words):
            return when.isoformat()
        when += timedelta(days=1)
    return day


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--day", default="")
    args = parser.parse_args()
    day = args.day or giao_an.today().isoformat()
    words = [lesson["word"] for lesson in giao_an.lessons_on(datetime.strptime(day, "%Y-%m-%d").date())]
    if all(word in channel_posted() for word in words):
        day = next_open_day(day)
    ok, report = publish(day)
    print(report)
    subject = f"[{'OK' if ok else 'LỖI'}] Bé Vui English đăng {day}"
    mailed = False
    for _ in range(2):
        try:
            note = thu.send_mail(report, subject)
        except Exception as exc:
            note = f"Chưa gửi mail: {exc.__class__.__name__}"
        print(note)
        if note.startswith("Đã gửi mail"):
            mailed = True
            break
    if not mailed:
        print("Lượt đăng chưa gửi được mail kết quả.")
        return 1
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
