"""Kiểm tra quyền dùng media theo manifest nội bộ do chủ kênh duyệt.

Mọi cờ quyền nằm trong feed của shop đều bị bỏ qua.
"""

from __future__ import annotations

import re
import unicodedata
from datetime import datetime
from pathlib import Path, PurePosixPath, PureWindowsPath

from .config import Blocked, parse_time, read_json, sha256_file

VIDEO_EXT = {".mp4", ".mov", ".mkv"}
VOICE_EXT = {".wav"}


def safe_path(root: Path, relative) -> Path:
    """Trả về đường dẫn nằm trong root. Chặn đường dẫn tuyệt đối, '..' và symlink thoát ra ngoài."""
    if not isinstance(relative, str) or not relative.strip() or "\x00" in relative:
        raise Blocked("đường dẫn trống hoặc sai")
    text = relative.replace("\\", "/")
    win, posix = PureWindowsPath(relative), PurePosixPath(text)
    if win.drive or win.root or posix.is_absolute() or ":" in text or ".." in posix.parts:
        raise Blocked(f"đường dẫn thoát khỏi thư mục đầu vào: {relative}")
    base = Path(root).resolve()
    target = (base / text).resolve()
    if target == base or not target.is_relative_to(base):
        raise Blocked(f"đường dẫn thoát khỏi thư mục đầu vào: {relative}")
    return target


def norm(text) -> str:
    return " ".join(unicodedata.normalize("NFC", str(text or "")).casefold().split())


def _filled(value) -> bool:
    return isinstance(value, str) and bool(value.strip())


class Manifest:
    def __init__(self, root: Path, entries: list, demo: bool = False, error: str = ""):
        self.root = Path(root)
        self.demo = demo
        self.error = error
        self.entries: dict[Path, dict] = {}
        self.conflicts: set[Path] = set()
        for entry in entries:
            if not isinstance(entry, dict):
                continue
            try:
                key = safe_path(self.root, entry.get("path"))
            except Blocked:
                continue
            if key in self.entries:
                self.conflicts.add(key)
            self.entries[key] = entry

    @classmethod
    def load(cls, path: Path, root: Path, demo: bool = False) -> "Manifest":
        try:
            data = read_json(path)
        except FileNotFoundError:
            return cls(root, [], demo, "chưa có manifest.json")
        except (OSError, ValueError) as exc:
            return cls(root, [], demo, f"manifest.json không đọc được: {exc}")
        if not isinstance(data, dict) or not isinstance(data.get("assets"), list):
            return cls(root, [], demo, "manifest.json sai cấu trúc")
        if (data.get("demo") is True) != demo:
            return cls(root, [], demo, "không trộn manifest demo với manifest thật")
        return cls(root, data["assets"], demo)

    def check(self, relative, sku: str, now: datetime, color: str | None = None, kind: str = "video") -> dict:
        """Trả về bản ghi quyền đã kiểm tra, hoặc ném Blocked."""
        target = safe_path(self.root, relative)
        if self.error:
            raise Blocked(self.error)
        if target in self.conflicts:
            raise Blocked("manifest có hai bản ghi cho cùng một file")
        entry = self.entries.get(target)
        if entry is None:
            raise Blocked("chưa có trong manifest được duyệt")
        if entry.get("kind", "video") != kind:
            raise Blocked("sai loại media trong manifest")
        if target.suffix.lower() not in (VIDEO_EXT if kind == "video" else VOICE_EXT):
            raise Blocked("định dạng file không được hỗ trợ")
        if entry.get("sku") != sku:
            raise Blocked(f"sai SKU: manifest ghi {entry.get('sku')}, cần {sku}")
        if kind == "video" and (not _filled(entry.get("color")) or norm(entry["color"]) != norm(color)):
            raise Blocked(f"sai màu: manifest ghi {entry.get('color')}, feed ghi {color}")
        for key, label in (("owner", "chủ sở hữu"), ("approved_by", "người duyệt")):
            if not _filled(entry.get(key)):
                raise Blocked(f"manifest thiếu {label}")
        if entry.get("tiktok_commercial") is not True:
            raise Blocked("chưa có quyền thương mại trên TikTok")
        if entry.get("edit_allowed") is not True:
            raise Blocked("chưa có quyền chỉnh sửa")
        if entry.get("model_scope") not in ("none", "allowed"):
            raise Blocked("phạm vi hình ảnh người mẫu chưa được phép")
        audio = ("allowed",) if kind == "voice" else ("none", "allowed", "denied")
        if entry.get("audio_scope") not in audio:
            raise Blocked("phạm vi âm thanh thiếu hoặc chưa được phép")
        try:
            expires = parse_time(entry.get("expires_at"))
        except ValueError:
            raise Blocked("ngày hết hạn quyền thiếu hoặc sai") from None
        if expires <= now:
            raise Blocked("quyền dùng media đã hết hạn")
        evidence = safe_path(self.root, entry.get("evidence"))
        if not evidence.is_file() or evidence.stat().st_size == 0:
            raise Blocked("thiếu file chứng cứ quyền")
        expected = entry.get("sha256")
        if not isinstance(expected, str) or not re.fullmatch(r"[0-9a-fA-F]{64}", expected):
            raise Blocked("SHA256 trong manifest sai")
        if not target.is_file():
            raise Blocked("không tìm thấy file media")
        if sha256_file(target) != expected.lower():
            raise Blocked("SHA256 không khớp manifest")
        return {**entry, "path": relative, "sha256": expected.lower()}


def usable_clips(record: dict, manifest: Manifest, now: datetime) -> tuple[list[dict], list[str]]:
    clips, problems, seen = [], [], set()
    facts = record.get("facts") if isinstance(record.get("facts"), dict) else {}
    colors = {norm(c) for c in facts.get("colors") or [] if isinstance(c, str)} if isinstance(facts.get("colors"), list) else set()
    for clip in record.get("clips") if isinstance(record.get("clips"), list) else []:
        if not isinstance(clip, dict):
            problems.append("mô tả clip sai cấu trúc")
            continue
        try:
            entry = manifest.check(clip.get("path"), record.get("sku"), now, clip.get("color"))
            if norm(entry["color"]) not in colors:
                raise Blocked(f"màu {entry['color']} không có trong thông tin đã xác minh")
        except Blocked as exc:
            problems.append(f"{clip.get('path')}: {exc}")
            continue
        if entry["sha256"] not in seen:
            seen.add(entry["sha256"])
            entry.pop("focus_x", None)
            if "focus_x" in clip:
                entry["focus_x"] = clip["focus_x"]
            shows = clip.get("shows")
            if isinstance(shows, list) and all(isinstance(x, str) and x.strip() for x in shows):
                entry["shows"] = [x.strip() for x in shows]
            clips.append(entry)
    return clips, problems
