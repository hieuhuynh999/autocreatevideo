"""Đăng video công khai lên kênh Hiếu Huỳnh Trọng bằng YouTube Data API.

Bắt buộc kiểm định local ĐẠT. Token phải gắn đúng kênh này. Không in token.
"""

from __future__ import annotations

import importlib.util
import json
import sys
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import youtube_api
from kenh import CHANNEL_ID

ROOT = Path(__file__).resolve().parents[1]

# Thẻ chỉ lấy tên hàm và tên chip đã có trong bài. Không thêm chủ đề ngoài bài.
LESSON_TAGS = {
    "thingspeak": ["ESP32", "ThingSpeak", "MathWorks", "WiFi", "Arduino", "IoT"],
    "gpio": ["ESP32", "GPIO", "Arduino", "INPUT_PULLUP", "IoT"],
    "wifi-sta": ["ESP32", "WiFi", "STA", "WL_CONNECTED", "Arduino", "IoT"],
    "wifi-scan": ["ESP32", "WiFi", "scanNetworks", "getNetworkInfo", "RSSI", "IoT"],
    "adc": ["ESP32", "ADC", "analogRead", "analogReadMilliVolts", "Arduino", "IoT"],
    "ledc": ["ESP32", "LEDC", "PWM", "ledcAttach", "Arduino", "IoT"],
    "softap": ["ESP32", "WiFi", "softAP", "Arduino", "IoT"],
    "interrupt": ["ESP32", "GPIO", "attachInterrupt", "FALLING", "Arduino", "IoT"],
    "gioi-thieu": ["ESP32", "Arduino", "WiFi", "Bluetooth", "IoT"],
    "touch": ["ESP32", "touchRead", "cảm ứng", "Arduino", "IoT"],
    "i2c": ["ESP32", "I2C", "Wire", "SDA", "SCL", "Arduino", "IoT"],
}


def video_tags(item: dict) -> list[str]:
    tags: list[str] = []
    for tag in item.get("tags") or LESSON_TAGS.get(item.get("lesson") or "", []):
        if tag not in tags:
            tags.append(tag)
    for part in (item.get("description") or "").split():
        if part.startswith("#") and part != "#include":
            tag = part.lstrip("#").strip(".,")
            if tag and tag not in tags:
                tags.append(tag)
    return tags[:12]


def _require_local_pass(folder: Path) -> None:
    path = Path(__file__).resolve().parent / "kiem_dinh.py"
    spec = importlib.util.spec_from_file_location("kiem_dinh_hieu", path)
    checker = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(checker)
    ok, report = checker.check(folder)
    print(report)
    if not ok:
        raise RuntimeError("Kiểm định local chưa ĐẠT. Không đăng.")


def _upload(token: str, item: dict) -> str:
    video = Path(item["file"])
    size = video.stat().st_size
    meta = {
        "snippet": {
            "title": item["title"][:100],
            "description": item["description"],
            "categoryId": item.get("category", "28"),
            "tags": video_tags(item),
            "defaultLanguage": item.get("language", "vi"),
            "defaultAudioLanguage": item.get("language", "vi"),
        },
        "status": {
            "privacyStatus": "public",
            "selfDeclaredMadeForKids": False,
            "embeddable": True,
        },
    }
    raw = json.dumps(meta).encode()
    request = urllib.request.Request(
        "https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status",
        data=raw,
        method="POST",
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json; charset=UTF-8",
            "X-Upload-Content-Type": "video/mp4",
            "X-Upload-Content-Length": str(size),
        },
    )
    with urllib.request.urlopen(request, timeout=60) as response:
        location = response.headers.get("Location")
    if not location:
        raise RuntimeError("YouTube không trả địa chỉ tải.")
    with video.open("rb") as handle:
        put = urllib.request.Request(
            location,
            data=handle.read(),
            method="PUT",
            headers={"Content-Type": "video/mp4", "Content-Length": str(size)},
        )
        with urllib.request.urlopen(put, timeout=600) as response:
            done = json.loads(response.read().decode())
    video_id = done.get("id", "")
    if not video_id:
        raise RuntimeError("YouTube không trả mã video.")
    channel_id = ((done.get("snippet") or {}).get("channelId")) or ""
    if channel_id and channel_id != CHANNEL_ID:
        raise RuntimeError("YouTube nhận video vào kênh khác. Dừng lại.")
    return f"https://youtu.be/{video_id}"


def upload_day(folder: Path) -> int:
    manifest = folder / "lich.json"
    done = folder / "da-dang.txt"
    if not manifest.exists():
        print(f"Chưa có {manifest}. Chưa đăng.")
        return 1
    if not youtube_api.ready():
        print("Chưa có token YouTube API cho kênh Hiếu Huỳnh Trọng.")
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
    _require_local_pass(folder)
    token = youtube_api.access_token()
    mine = youtube_api.require_hieu_channel(token)
    print(f"Kiểm định local ĐẠT. Đăng công khai lên {mine['title']}.")
    for item in items:
        link = _upload(token, item)
        name = Path(item["file"]).name
        with done.open("a", encoding="utf-8") as handle:
            handle.write(name + "\n")
        print(f"Xong {name}: {link}")
    import noi_dung

    noi_dung.mark_published([item["title"] for item in json.loads(manifest.read_text(encoding="utf-8"))])
    return 0


def main() -> int:
    if len(sys.argv) < 2:
        print("usage: python kenh-hieu/dang_api.py output/kenh-hieu/YYYY-MM-DD")
        return 1
    return upload_day(Path(sys.argv[1]))


if __name__ == "__main__":
    raise SystemExit(main())
