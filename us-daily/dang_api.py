"""Đăng video công khai ngay bằng YouTube Data API.

Bắt buộc kiểm định local ĐẠT trước. Không lên lịch. Không in token.
"""

from __future__ import annotations

import importlib.util
import json
import sys
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import youtube_api

ROOT = Path(__file__).resolve().parents[1]


def _require_local_pass(folder: Path) -> None:
    path = Path(__file__).resolve().parent / "kiem_dinh.py"
    spec = importlib.util.spec_from_file_location("kiem_dinh_gate", path)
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
    tags = [part.lstrip("#") for part in (item.get("description") or "").split() if part.startswith("#")]
    meta = {
        "snippet": {
            "title": item["title"][:100],
            "description": item["description"],
            "categoryId": item.get("category", "25"),
            "tags": tags[:12],
            "defaultLanguage": "en",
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
    return f"https://youtu.be/{video_id}"


def _live_titles(token: str) -> set[str]:
    channels = youtube_api.get(token, "channels", {"part": "contentDetails", "mine": "true"})
    items = channels.get("items") or []
    if not items:
        return set()
    uploads = ((items[0].get("contentDetails") or {}).get("relatedPlaylists") or {}).get("uploads")
    if not uploads:
        return set()
    found: set[str] = set()
    page = ""
    for _ in range(3):
        params = {"part": "snippet", "playlistId": uploads, "maxResults": "50"}
        if page:
            params["pageToken"] = page
        payload = youtube_api.get(token, "playlistItems", params)
        for row in payload.get("items") or []:
            title = ((row.get("snippet") or {}).get("title") or "").strip()
            if title:
                found.add(title)
        page = payload.get("nextPageToken") or ""
        if not page:
            break
    return found


def upload_day(folder: Path) -> int:
    manifest = folder / "lich.json"
    done = folder / "da-dang.txt"
    if not manifest.exists():
        print(f"Chưa có {manifest}. Chưa đăng.")
        return 1
    if not youtube_api.ready():
        print("Chưa có token YouTube API.")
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
    print("Kiểm định local ĐẠT. Đăng bằng YouTube API, công khai ngay.")
    token = youtube_api.access_token()
    live_titles = _live_titles(token)
    for item in items:
        title = (item.get("title") or "").strip()
        if title and title in live_titles:
            name = Path(item["file"]).name
            with done.open("a", encoding="utf-8") as handle:
                handle.write(name + "\n")
            print(f"Đã có trên kênh, không đăng lại: {title}")
            continue
        link = _upload(token, item)
        name = Path(item["file"]).name
        with done.open("a", encoding="utf-8") as handle:
            handle.write(name + "\n")
        print(f"Xong {name}: {link}")
    return 0


def main() -> int:
    if len(sys.argv) < 2:
        print("usage: python us-daily/dang_api.py output/us-daily/YYYY-MM-DD")
        return 1
    return upload_day(Path(sys.argv[1]))


if __name__ == "__main__":
    raise SystemExit(main())
