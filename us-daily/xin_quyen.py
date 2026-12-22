"""Một lần: cấp quyền YouTube API rồi ghi refresh token vào .env.

Dùng hồ sơ Chrome của kênh. Không in client secret hay token.
Chạy sau khi .env đã có YOUTUBE_CLIENT_ID và YOUTUBE_CLIENT_SECRET:

  python us-daily/xin_quyen.py
"""

from __future__ import annotations

import json
import sys
import threading
import urllib.parse
import urllib.request
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import mo_studio

ROOT = Path(__file__).resolve().parents[1]
ENV = ROOT / ".env"
PORT = 8765
REDIRECT = f"http://127.0.0.1:{PORT}/"
SCOPES = " ".join(
    [
        "https://www.googleapis.com/auth/youtube.upload",
        "https://www.googleapis.com/auth/youtube.force-ssl",
        "https://www.googleapis.com/auth/youtube",
    ]
)


def _read(name: str) -> str:
    if not ENV.exists():
        return ""
    for line in ENV.read_text(encoding="utf-8").splitlines():
        if line.startswith(name + "="):
            return line.split("=", 1)[1].strip().strip('"').strip("'")
    return ""


def _write(name: str, value: str) -> None:
    lines = ENV.read_text(encoding="utf-8").splitlines() if ENV.exists() else []
    prefix = name + "="
    found = False
    updated = []
    for line in lines:
        if line.startswith(prefix):
            updated.append(f"{name}={value}")
            found = True
        else:
            updated.append(line)
    if not found:
        if updated and updated[-1] != "":
            updated.append("")
        updated.append(f"{name}={value}")
    ENV.write_text("\n".join(updated) + "\n", encoding="utf-8")


def _click_if_visible(page, names: list[str]) -> bool:
    for name in names:
        loc = page.get_by_role("button", name=name)
        if loc.count() and loc.first.is_visible():
            loc.first.click(force=True)
            return True
        text = page.get_by_text(name, exact=True)
        if text.count() and text.first.is_visible():
            text.first.click(force=True)
            return True
    return False


def _drive_consent(page) -> None:
    email = _read("YOUTUBE_GOOGLE_EMAIL") or "huynhtronghieuiuh@gmail.com"
    for _ in range(20):
        if "127.0.0.1:8765" in page.url:
            return
        body = ""
        try:
            body = page.inner_text("body")
        except Exception:
            page.wait_for_timeout(800)
            continue
        if email in body:
            account = page.get_by_text(email)
            if account.count() and account.first.is_visible():
                account.first.click(force=True)
                page.wait_for_timeout(1200)
                continue
        if _click_if_visible(page, ["Continue", "Tiếp tục", "Allow", "Cho phép", "Confirm"]):
            page.wait_for_timeout(1200)
            continue
        advanced = page.get_by_text("Advanced")
        if advanced.count() and advanced.first.is_visible():
            advanced.first.click(force=True)
            page.wait_for_timeout(600)
            unsafe = page.get_by_text("Go to AMERICAN DATA DAILY")
            if unsafe.count():
                unsafe.first.click(force=True)
            page.wait_for_timeout(1200)
            continue
        page.wait_for_timeout(1000)


def main() -> int:
    client_id = _read("YOUTUBE_CLIENT_ID")
    client_secret = _read("YOUTUBE_CLIENT_SECRET")
    if not client_id or not client_secret:
        print("Điền YOUTUBE_CLIENT_ID và YOUTUBE_CLIENT_SECRET vào .env rồi chạy lại.")
        return 1

    holder: dict[str, str] = {}

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self) -> None:
            query = urllib.parse.urlparse(self.path).query
            params = urllib.parse.parse_qs(query)
            holder["code"] = params.get("code", [""])[0]
            holder["error"] = params.get("error", [""])[0]
            body = "Đã nhận. Quay lại cửa sổ lệnh.".encode()
            self.send_response(200)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, fmt: str, *args) -> None:
            return

    query = urllib.parse.urlencode(
        {
            "client_id": client_id,
            "redirect_uri": REDIRECT,
            "response_type": "code",
            "scope": SCOPES,
            "access_type": "offline",
            "prompt": "consent",
        }
    )
    server = HTTPServer(("127.0.0.1", PORT), Handler)
    thread = threading.Thread(target=server.handle_request, daemon=True)
    thread.start()

    playwright, context, page = mo_studio._open_chrome()
    try:
        page.goto(
            f"https://accounts.google.com/o/oauth2/v2/auth?{query}",
            wait_until="commit",
            timeout=90_000,
        )
        page.wait_for_timeout(2500)
        _drive_consent(page)
        thread.join(timeout=90)
    finally:
        context.close()
        playwright.stop()
        server.server_close()

    if holder.get("error") or not holder.get("code"):
        print("Google chưa cấp quyền. Không in mã lỗi chi tiết.")
        if holder.get("error"):
            print("error", holder["error"])
        return 1
    body = urllib.parse.urlencode(
        {
            "code": holder["code"],
            "client_id": client_id,
            "client_secret": client_secret,
            "redirect_uri": REDIRECT,
            "grant_type": "authorization_code",
        }
    ).encode()
    request = urllib.request.Request("https://oauth2.googleapis.com/token", data=body, method="POST")
    with urllib.request.urlopen(request, timeout=30) as response:
        payload = json.loads(response.read().decode())
    refresh = payload.get("refresh_token", "")
    if not refresh:
        print("Google không trả refresh token. Chạy lại và bấm Cho phép thêm một lần.")
        return 1
    _write("YOUTUBE_REFRESH_TOKEN", refresh)
    print("Đã ghi YOUTUBE_REFRESH_TOKEN vào .env. Không copy mã này vào chat.")
    print("scope_len", len(payload.get("scope", "")))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
