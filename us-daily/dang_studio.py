"""Đăng video bằng Chrome và YouTube Studio, đúng các bước bấm tay.

Bắt buộc: kiểm định local ĐẠT trước khi mở Studio. Không ĐẠT thì dừng.
Làm xong thì đăng công khai ngay — không lên lịch.

1. Chạy kiem_dinh.py trên thư mục ngày.
2. Mở Chrome với hồ sơ đã lưu.
3. Mở trang chủ YouTube.
4. Nếu chưa đăng nhập, điền email và mật khẩu trong .env. Không in mật khẩu.
5. Mở Studio của kênh.
6. Bấm Tổng quan.
7. Bấm Tải video lên.
8. Chọn file.
9. Điền tiêu đề, mô tả, hashtag.
10. Chọn Không dành cho trẻ em.
11. Bấm Tiếp ba lần.
12. Chọn Công khai và bấm Đăng ngay.
13. Lặp lại từ bước 6 cho video sau.
"""

from __future__ import annotations

import importlib.util
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import dang_nha
import mo_studio


def _require_local_pass(folder: Path) -> None:
    """Chặn mở Studio nếu kiểm định local chưa ĐẠT."""
    path = Path(__file__).resolve().parent / "kiem_dinh.py"
    spec = importlib.util.spec_from_file_location("kiem_dinh_gate", path)
    checker = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(checker)
    ok, report = checker.check(folder)
    print(report)
    if not ok:
        raise RuntimeError("Kiểm định local chưa ĐẠT. Không mở Studio, không đăng.")


ROOT = Path(__file__).resolve().parents[1]


def _daily_limit(page) -> bool:
    return page.get_by_text(re.compile(r"giới hạn tải video lên hằng ngày|daily upload limit", re.I)).count() > 0


def _scroll_upload(page) -> None:
    for box in page.locator("#scrollable-content, ytcp-uploads-dialog #dialog-content, #left-button-section").all():
        try:
            box.evaluate("el => { el.scrollTop = el.scrollHeight; }")
        except Exception:
            pass


def _public_radio(page):
    """Tìm radio Công khai trên bước hiển thị — nhiều biến thể UI Studio."""
    selectors = [
        page.locator('tp-yt-paper-radio-button[name="PUBLIC"]'),
        page.locator("#privacy-radios tp-yt-paper-radio-button").nth(2),
        page.locator("ytcp-video-visibility-select tp-yt-paper-radio-button").nth(2),
        page.locator("#second-container-radio-button"),
        page.get_by_role("radio", name=re.compile(r"công khai|public", re.I)),
        page.get_by_text(re.compile(r"^công khai$|^public$", re.I)),
    ]
    for candidate in selectors:
        if candidate.count():
            return candidate.first
    return None


def _goto_visibility(page) -> None:
    """Đảm bảo đang ở bước Chế độ hiển thị trước khi chọn Công khai."""
    tab = page.get_by_role(
        "button", name=re.compile(r"chế độ hiển thị|visibility", re.I)
    ).or_(page.locator("#step-badge-3, [test-id='REVIEW'], [id*='visibility']"))
    if tab.count():
        try:
            tab.first.click(timeout=5_000)
            page.wait_for_timeout(600)
        except Exception:
            pass
    _scroll_upload(page)
    page.get_by_text(re.compile(r"lưu hoặc xuất bản|save or publish|chế độ hiển thị|visibility", re.I)).first.wait_for(
        state="visible", timeout=60_000
    )


def _publish_now(page) -> None:
    """Chọn Công khai và đăng ngay. Không mở lịch / không đặt giờ."""
    _goto_visibility(page)
    try:
        page.get_by_text(re.compile(r"đã kiểm tra xong|checks complete|no issues found", re.I)).first.wait_for(
            state="visible", timeout=45_000
        )
    except Exception:
        print("Chưa thấy dòng kiểm tra xong; vẫn chọn Công khai.")
    if _daily_limit(page):
        raise RuntimeError(
            "YouTube chặn: đã đạt giới hạn tải video lên hằng ngày. "
            "Cần bấm Xác minh số điện thoại trong Studio, hoặc đợi 24 giờ. Không thử lại để tránh đốt hạn mức."
        )
    target = None
    for _ in range(20):
        _scroll_upload(page)
        target = _public_radio(page)
        if target is not None:
            break
        # Có thể còn kẹt ở bước Kiểm tra — bấm Tiếp thêm nếu còn.
        nxt = page.locator("#next-button").first
        if nxt.count():
            disabled = nxt.get_attribute("aria-disabled")
            if disabled not in {"true", "True"}:
                try:
                    nxt.click(timeout=3_000)
                    page.wait_for_timeout(700)
                    _goto_visibility(page)
                except Exception:
                    pass
        page.wait_for_timeout(500)
    if target is None:
        raise RuntimeError("Không thấy lựa chọn Công khai trên bước hiển thị.")
    try:
        target.click(timeout=10_000)
    except Exception:
        page.keyboard.press("Escape")
        page.wait_for_timeout(300)
        target.click(timeout=10_000, force=True)
    page.wait_for_timeout(500)
    # Chắc chắn không kẹt ở Lên lịch: nếu datepicker mở thì Escape.
    if page.locator("#datepicker-trigger").count():
        page.keyboard.press("Escape")
        page.wait_for_timeout(300)
    print("Đã chọn Công khai — xuất bản ngay, không lên lịch.")


def _click_publish(page) -> None:
    """Bấm Đăng / Xuất bản (nút #done-button sau khi chọn Công khai)."""
    done = page.locator("#done-button").first
    done.wait_for(state="visible", timeout=30_000)
    for _ in range(60):
        if _daily_limit(page):
            raise RuntimeError(
                "YouTube chặn: đã đạt giới hạn tải video lên hằng ngày. "
                "Cần bấm Xác minh số điện thoại trong Studio, hoặc đợi 24 giờ. Không thử lại để tránh đốt hạn mức."
            )
        disabled = done.get_attribute("aria-disabled")
        label = (done.inner_text() or "").strip().lower()
        if disabled not in {"true", "True"}:
            try:
                done.click(timeout=10_000)
                print(f"Đã bấm xuất bản/đăng ({label or 'done'}).")
                return
            except Exception:
                page.keyboard.press("Escape")
                page.wait_for_timeout(400)
                done.click(timeout=10_000, force=True)
                print(f"Đã bấm xuất bản/đăng force ({label or 'done'}).")
                return
        page.wait_for_timeout(1000)
    raise RuntimeError("Nút Đăng/Xuất bản vẫn bị khóa.")


def _one(page, item: dict) -> None:
    video = Path(item["file"])
    if not video.exists():
        raise RuntimeError(f"Không thấy {video}")
    # Hộp xác nhận video trước có thể còn mở → đóng sạch rồi mới Tải lên.
    _close_published(page)
    page.keyboard.press("Escape")
    page.wait_for_timeout(400)
    last_err: Exception | None = None
    for attempt in range(1, 4):
        try:
            try:
                mo_studio._click_upload(page)
            except Exception:
                page.keyboard.press("Escape")
                page.wait_for_timeout(600)
                mo_studio._click_overview(page)
                page.wait_for_timeout(500)
                mo_studio._click_upload(page)
            page.wait_for_timeout(1000)
            if not mo_studio._upload_is_open(page):
                raise RuntimeError("Chưa thấy màn hình tải video lên.")
            page.locator("input[type=file]").first.set_input_files(str(video))
            print(f"Đã chọn file {video.name}.")
            page.locator("#title-textarea #textbox").first.wait_for(state="visible", timeout=45_000)
            last_err = None
            break
        except Exception as exc:
            last_err = exc
            print(f"Mở form tải lần {attempt} lỗi: {str(exc).splitlines()[0][:120]}")
            page.keyboard.press("Escape")
            page.wait_for_timeout(700)
            try:
                mo_studio._click_overview(page)
            except Exception:
                pass
            page.wait_for_timeout(800)
    if last_err is not None:
        raise last_err
    if _daily_limit(page):
        raise RuntimeError(
            "YouTube chặn: đã đạt giới hạn tải video lên hằng ngày. "
            "Cần bấm Xác minh số điện thoại trong Studio, hoặc đợi 24 giờ. Không thử lại để tránh đốt hạn mức."
        )
    dang_nha._fill_box(page, "title-textarea", item["title"])
    dang_nha._fill_box(page, "description-textarea", item["description"])
    dang_nha._mark_not_for_kids(page)
    print("Đã điền tiêu đề, mô tả và hashtag.")
    for step in range(3):
        dang_nha._click_when_enabled(page, "#next-button")
        page.wait_for_timeout(800)
        print(f"Đã bấm Tiếp, bước {step + 1}.")
        if _daily_limit(page):
            raise RuntimeError(
                "YouTube chặn: đã đạt giới hạn tải video lên hằng ngày. "
                "Cần bấm Xác minh số điện thoại trong Studio, hoặc đợi 24 giờ. Không thử lại để tránh đốt hạn mức."
            )
    _publish_now(page)
    _click_publish(page)
    page.get_by_text(re.compile(r"đã đăng video|video published|đã đăng|đã xử lý", re.I)).first.wait_for(
        state="attached", timeout=120_000
    )
    _close_published(page)


def _close_published(page) -> None:
    """Đóng hộp «Đã đăng video» để bước tải video kế tiếp không bị đè."""
    dialog = page.locator(
        "ytcp-video-share-dialog, ytcp-uploads-still-processing-dialog, "
        "ytcp-dialog[dialog-title*='Đã đăng'], tp-yt-paper-dialog:visible"
    )
    candidates = [
        page.locator("ytcp-video-share-dialog #close-button, ytcp-video-share-dialog ytcp-button#close-button"),
        page.locator("ytcp-video-share-dialog").get_by_role("button", name=re.compile(r"đóng|close", re.I)),
        page.get_by_role("button", name=re.compile(r"^đóng$|^close$", re.I)),
        page.locator("#close-button, ytcp-button#close-button"),
        page.get_by_text(re.compile(r"^đóng$|^close$", re.I)),
    ]
    for _ in range(3):
        for candidate in candidates:
            if candidate.count() == 0:
                continue
            try:
                candidate.first.click(timeout=4_000, force=True)
                page.wait_for_timeout(700)
                if dialog.count() == 0 or not dialog.first.is_visible():
                    print("Đã đóng hộp xác nhận đăng.")
                    return
            except Exception:
                continue
        page.keyboard.press("Escape")
        page.wait_for_timeout(500)
    print("Đã thử Escape để đóng hộp xác nhận đăng.")
    # Quay lại Tổng quan để lần tải sau sạch form.
    try:
        mo_studio._click_overview(page)
        page.wait_for_timeout(800)
    except Exception:
        pass


def _goto(page, url: str, tries: int = 5) -> None:
    for attempt in range(1, tries + 1):
        try:
            page.goto(url, wait_until="domcontentloaded", timeout=60_000)
            if "chrome-error://" not in page.url:
                return
        except Exception as exc:
            if attempt == tries:
                raise
            print(f"Chưa mở được {url} (lần {attempt}): {str(exc).splitlines()[0][:120]}")
        page.wait_for_timeout(30_000 * attempt)
    raise RuntimeError(f"Không mở được {url} sau {tries} lần.")


def upload_day(folder: Path) -> int:
    manifest = folder / "lich.json"
    done = folder / "da-dang.txt"
    if not manifest.exists():
        print(f"Chưa có {manifest}. Chưa mở Studio.")
        return 1
    finished = set(done.read_text(encoding="utf-8").splitlines()) if done.exists() else set()
    items = [
        item
        for item in json.loads(manifest.read_text(encoding="utf-8"))
        if Path(item["file"]).exists() and Path(item["file"]).name not in finished
    ]
    if not items and finished:
        print("Ngày này đã đăng đủ. Không đăng lại.")
        return 0
    if not items:
        print("Chưa có file video để đăng.")
        return 1
    # Cổng chặn: luôn kiểm local trước, kể cả khi gọi dang_studio.py trực tiếp.
    _require_local_pass(folder)
    print("Kiểm định local ĐẠT. Mới mở Studio.")
    playwright, context, page = mo_studio._open_chrome()
    shot = folder / "studio-dang.jpg"
    try:
        _goto(page, mo_studio.HOME)
        mo_studio._wait_for_login(page)
        print("Đã mở trang chủ YouTube.")
        _goto(page, mo_studio.STUDIO)
        mo_studio._wait_for_login(page)
        page.wait_for_url(re.compile(rf"studio\.youtube\.com/channel/{mo_studio.CHANNEL_ID}"), timeout=60_000)
        print("Đã vào kênh trong YouTube Studio.")
        mo_studio._click_overview(page)
        print("Đã bấm Tổng quan.")
        for item in items:
            _one(page, item)
            name = Path(item["file"]).name
            with done.open("a", encoding="utf-8") as handle:
                handle.write(name + "\n")
            print(f"Xong {name}.")
        page.screenshot(path=str(shot), full_page=True)
        print(shot)
    except Exception:
        try:
            page.screenshot(path=str(shot), full_page=True)
            print(f"Đã chụp màn hình lỗi: {shot}")
        except Exception:
            pass
        raise
    finally:
        context.close()
        playwright.stop()
    return 0


def main() -> int:
    if len(sys.argv) < 2:
        print("usage: python us-daily/dang_studio.py output/us-daily/YYYY-MM-DD")
        return 1
    return upload_day(Path(sys.argv[1]))


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print(f"Lỗi: {exc}", file=sys.stderr)
        raise
