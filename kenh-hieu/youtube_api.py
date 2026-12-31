"""YouTube Data API cho kênh Hiếu Huỳnh Trọng. Không in token hay secret."""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

from kenh import CHANNEL_ID

ROOT = Path(__file__).resolve().parents[1]


def secret(name: str) -> str:
    value = os.environ.get(name, "").strip()
    if value:
        return value
    path = ROOT / ".env"
    if not path.exists():
        return ""
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith(name + "="):
            return line.split("=", 1)[1].strip().strip('"').strip("'")
    return ""


def ready() -> bool:
    return bool(secret("YOUTUBE_CLIENT_ID") and secret("YOUTUBE_CLIENT_SECRET") and secret("YOUTUBE_REFRESH_TOKEN"))


def access_token() -> str:
    body = urllib.parse.urlencode(
        {
            "client_id": secret("YOUTUBE_CLIENT_ID"),
            "client_secret": secret("YOUTUBE_CLIENT_SECRET"),
            "refresh_token": secret("YOUTUBE_REFRESH_TOKEN"),
            "grant_type": "refresh_token",
        }
    ).encode()
    request = urllib.request.Request("https://oauth2.googleapis.com/token", data=body, method="POST")
    with urllib.request.urlopen(request, timeout=30) as response:
        payload = json.loads(response.read().decode())
    token = payload.get("access_token", "")
    if not token:
        raise RuntimeError("YouTube không trả access token.")
    return token


def request(token: str, method: str, url: str, payload: dict | None = None, timeout: int = 60) -> dict:
    data = None if payload is None else json.dumps(payload).encode()
    headers = {"Authorization": f"Bearer {token}"}
    if data is not None:
        headers["Content-Type"] = "application/json; charset=UTF-8"
    req = urllib.request.Request(url, data=data, method=method, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as response:
            raw = response.read().decode()
    except urllib.error.HTTPError as exc:
        raise RuntimeError(f"YouTube API {exc.code} khi gọi {urllib.parse.urlparse(url).path}") from None
    return json.loads(raw) if raw else {}


def get(token: str, path: str, params: dict) -> dict:
    url = "https://www.googleapis.com/youtube/v3/" + path + "?" + urllib.parse.urlencode(params)
    return request(token, "GET", url)


def mine_channel(token: str) -> dict:
    payload = get(token, "channels", {"part": "id,snippet", "mine": "true"})
    items = payload.get("items") or []
    if not items:
        raise RuntimeError("Token YouTube không gắn với kênh nào.")
    item = items[0]
    return {"id": item.get("id", ""), "title": (item.get("snippet") or {}).get("title", "")}


def require_hieu_channel(token: str) -> dict:
    mine = mine_channel(token)
    if mine["id"] != CHANNEL_ID:
        raise RuntimeError(
            f"Token đang gắn kênh {mine['id'] or 'không rõ'}, không phải kênh Hiếu Huỳnh Trọng {CHANNEL_ID}. Không đăng."
        )
    return mine
