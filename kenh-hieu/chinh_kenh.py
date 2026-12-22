"""Đổi tên, mô tả và ảnh bìa kênh Hiếu IoT bằng YouTube API.

Ảnh đại diện YouTube Data API không nhận. File avatar nằm sẵn để gắn trên Studio.
Không in token.

    python kenh-hieu/chinh_kenh.py
"""

from __future__ import annotations

import json
import urllib.request
from pathlib import Path

import youtube_api
from kenh import DESCRIPTION, NAME

ROOT = Path(__file__).resolve().parents[1]
BANNER = Path(__file__).resolve().parent / "static" / "banner.jpg"
AVATAR = Path(__file__).resolve().parent / "static" / "avatar.jpg"


def _upload_banner(token: str) -> str:
    size = BANNER.stat().st_size
    request = urllib.request.Request(
        "https://www.googleapis.com/upload/youtube/v3/channelBanners/insert?uploadType=resumable",
        data=b"",
        method="POST",
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json; charset=UTF-8",
            "X-Upload-Content-Type": "image/jpeg",
            "X-Upload-Content-Length": str(size),
        },
    )
    with urllib.request.urlopen(request, timeout=60) as response:
        location = response.headers.get("Location")
    if not location:
        raise RuntimeError("YouTube không trả địa chỉ tải ảnh bìa.")
    with BANNER.open("rb") as handle:
        put = urllib.request.Request(
            location,
            data=handle.read(),
            method="PUT",
            headers={"Content-Type": "image/jpeg", "Content-Length": str(size)},
        )
        with urllib.request.urlopen(put, timeout=120) as response:
            done = json.loads(response.read().decode())
    url = done.get("url", "")
    if not url:
        raise RuntimeError("YouTube không trả URL ảnh bìa.")
    return url


def apply() -> int:
    if not AVATAR.exists() or not BANNER.exists():
        print("Thiếu avatar.jpg hoặc banner.jpg.")
        return 1
    if not youtube_api.ready():
        print("Chưa có token YouTube API của kênh này. Chưa đổi tên, ảnh bìa, ảnh đại diện trên YouTube.")
        print(f"Avatar sẵn: {AVATAR}")
        print(f"Banner sẵn: {BANNER}")
        return 1
    token = youtube_api.access_token()
    mine = youtube_api.require_hieu_channel(token)
    current = youtube_api.get(token, "channels", {"part": "brandingSettings", "mine": "true"})
    item = (current.get("items") or [{}])[0]
    branding = item.get("brandingSettings") or {}
    channel = branding.get("channel") or {}
    channel["title"] = NAME
    channel["description"] = DESCRIPTION
    branding["channel"] = channel
    banner_url = _upload_banner(token)
    branding.setdefault("image", {})["bannerExternalUrl"] = banner_url
    youtube_api.request(
        token,
        "PUT",
        "https://www.googleapis.com/youtube/v3/channels?part=brandingSettings",
        {"id": mine["id"], "brandingSettings": branding},
    )
    print(f"Đã đổi tên kênh thành {NAME} và gắn ảnh bìa.")
    print("Ảnh đại diện cần gắn trên YouTube Studio vì API không nhận file avatar.")
    return 0


def main() -> int:
    return apply()


if __name__ == "__main__":
    raise SystemExit(main())
