"""Gọi YouTube Data API bằng refresh token. Không in token hay secret."""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CHANNEL = "UCE056WfiFMV6k4N5irnIDnA"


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


def duration_seconds(iso: str) -> int:
    text = (iso or "").strip().upper()
    if not text.startswith("PT"):
        return 0
    hours = minutes = seconds = 0
    number = ""
    for char in text[2:]:
        if char.isdigit():
            number += char
            continue
        if not number:
            return 0
        value = int(number)
        number = ""
        if char == "H":
            hours = value
        elif char == "M":
            minutes = value
        elif char == "S":
            seconds = value
        else:
            return 0
    return hours * 3600 + minutes * 60 + seconds


def get(token: str, path: str, params: dict) -> dict:
    url = "https://www.googleapis.com/youtube/v3/" + path + "?" + urllib.parse.urlencode(params)
    return request(token, "GET", url)


def post(token: str, path: str, params: dict, payload: dict) -> dict:
    url = "https://www.googleapis.com/youtube/v3/" + path + "?" + urllib.parse.urlencode(params)
    return request(token, "POST", url, payload)
