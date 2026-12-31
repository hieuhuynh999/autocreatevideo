"""Đọc settings.toml và các tiện ích dùng chung."""

from __future__ import annotations

import hashlib
import json
import logging
import os
import re
import tomllib
from dataclasses import dataclass
from datetime import datetime
from logging.handlers import RotatingFileHandler
from pathlib import Path
from zoneinfo import ZoneInfo

KIT_ROOT = Path(__file__).resolve().parents[1]
TASKS = ("revenue", "sync-products", "sync-videos", "select", "script", "render", "qc", "post", "live-plan", "report")


class Blocked(Exception):
    """Lỗi quyền, SKU hoặc dữ liệu. Không thử lại."""


class Transient(Exception):
    """Lỗi tạm thời, được thử lại trong hạn mức."""


class LowDisk(Exception):
    """Ổ đĩa gần đầy. Dừng render và không tính vào số lần thử."""


@dataclass
class Settings:
    raw: dict
    home: Path
    demo: bool = False

    def __getitem__(self, key):
        return self.raw[key]

    @property
    def tz(self) -> ZoneInfo:
        return ZoneInfo(self.raw["channel"]["timezone"])

    @property
    def channel(self) -> str:
        return "demo" if self.demo else self.raw["channel"]["name"]

    def path(self, key: str) -> Path:
        return self.home / self.raw["paths"][key]

    @property
    def schedule(self) -> list[dict]:
        return sorted(self.raw["schedule"], key=lambda item: item["time"])

    @property
    def slots(self) -> list[dict]:
        posts = [item for item in self.schedule if item["task"] == "post"]
        limit = int(self.raw["limits"]["max_videos_per_day"])
        if limit <= 0:
            return []
        # Khi giảm số video, ưu tiên các khung muộn hơn (khung tối).
        return posts[-limit:]


def load_settings(path: Path | None = None, home: Path | None = None, demo: bool = False) -> Settings:
    if path is None:
        local = KIT_ROOT / "settings.local.toml"
        path = local if local.exists() else KIT_ROOT / "settings.toml"
    with open(path, "rb") as handle:
        raw = tomllib.load(handle)
    video = raw["video"]
    if not 0 < video["min_seconds"] <= video["target_seconds"] <= video["max_seconds"]:
        raise ValueError("video: cần min_seconds <= target_seconds <= max_seconds")
    if not 2 <= video["min_clips"] <= video["max_clips"] <= 4:
        raise ValueError("video: số clip phải trong khoảng 2–4")
    seen, slots = set(), set()
    for item in raw["schedule"]:
        if not re.fullmatch(r"([01]\d|2[0-3]):[0-5]\d", item["time"]) or item["task"] not in TASKS:
            raise ValueError(f"schedule không hợp lệ: {item}")
        key = (item["task"], item.get("slot"))
        if key in seen:
            raise ValueError(f"schedule trùng việc: {item}")
        seen.add(key)
        if item["task"] == "post":
            if not isinstance(item.get("slot"), int) or item["slot"] in slots:
                raise ValueError(f"schedule thiếu slot hợp lệ: {item}")
            slots.add(item["slot"])
    if not 0 <= raw["limits"]["max_retries"] <= 2:
        raise ValueError("limits.max_retries phải từ 0 đến 2")
    if video.get("framing", "auto") not in ("auto", "fill", "fit"):
        raise ValueError("video.framing phải là auto, fill hoặc fit")
    tts = raw.get("tts", {})
    if not isinstance(tts.get("enabled", False), bool) or not isinstance(tts.get("voice", "Adam"), str):
        raise ValueError("tts: enabled phải là true/false và voice là một tên giọng")
    if not demo and raw["channel"]["name"] == "demo":
        raise ValueError("tên kênh 'demo' dành riêng cho bản demo")
    return Settings(raw, Path(home or KIT_ROOT).resolve(), demo)


def parse_time(value) -> datetime:
    if not isinstance(value, str):
        raise ValueError("thiếu thời điểm")
    moment = datetime.fromisoformat(value)
    if moment.tzinfo is None:
        raise ValueError(f"thời điểm thiếu múi giờ: {value}")
    return moment


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def digest(value) -> str:
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True).encode()).hexdigest()


def _no_constant(name):
    raise ValueError(f"JSON chứa giá trị không hợp lệ: {name}")


def read_json(path: Path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"), parse_constant=_no_constant)


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    part = path.with_name(path.name + ".part")
    part.write_text(text, encoding="utf-8")
    os.replace(part, path)


def write_json(path: Path, value) -> None:
    write_text(path, json.dumps(value, ensure_ascii=False, indent=2) + "\n")


_SECRET = re.compile(r"(?i)(token|secret|password|cookie|api[_-]?key)(\"?\s*[:=]\s*\"?)[^\s\",]+")


class _Redact(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        record.msg = _SECRET.sub(r"\1\2***", record.getMessage())
        record.args = ()
        return True


def setup_logging(folder: Path) -> logging.Logger:
    logger = logging.getLogger("tiktok_affiliate")
    logger.setLevel(logging.INFO)
    for handler in list(logger.handlers):
        logger.removeHandler(handler)
        handler.close()
    folder.mkdir(parents=True, exist_ok=True)
    handler = RotatingFileHandler(folder / "run.log", maxBytes=1_000_000, backupCount=5, encoding="utf-8")
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
    handler.addFilter(_Redact())
    logger.addHandler(handler)
    return logger
