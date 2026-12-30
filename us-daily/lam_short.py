"""Dựng một Short dọc 1080x1920 mỗi ngày: một tin Mỹ nổi bật.

Không cắt từ video dài. Short có lời riêng, dưới 58 giây. Short tiền theo lịch IRS đã dừng.

Vùng chữ trên điện thoại:
- 230 px trên cùng bị thanh tìm kiếm của YouTube che.
- Từ 1500 px trở xuống là tên kênh, tiêu đề và nút đăng ký.
- Từ 850 px trở xuống, 180 px bên phải là cột nút thích, bình luận, chia sẻ.
Mọi chữ phải nằm trong TOP_ZONE hoặc LOW_ZONE. Mỗi khung chữ được ghi vào
short-*.layout.json để kiem_dinh.py đo lại.

    python us-daily/lam_short.py [--day YYYY-MM-DD] [--only tin|tien]
"""

from __future__ import annotations

import argparse
import asyncio
import hashlib
import html
import importlib.util
import json
import math
import os
import random
import re
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import wave
from datetime import datetime
from io import BytesIO
from pathlib import Path
from zoneinfo import ZoneInfo

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "output" / "us-daily"
NY = ZoneInfo("America/New_York")
W, H, FPS = 1080, 1920, 30
TOP_ZONE = (60, 230, 1020, 850)
LOW_ZONE = (60, 850, 900, 1500)
CAPTION_BOX = (60, 1190, 900, 1480)
CAPTION_MAX, CAPTION_MIN = 84, 56
MAX_SECONDS = 58.0
FADE = 0.18
GAP = 0.12
TAIL = 0.45

WHITE = (255, 255, 255)
YELLOW = (255, 212, 0)
RED = (204, 32, 39)
NAVY = (12, 26, 56)
GOLD = (246, 192, 44)
GREY = (200, 206, 216)
CYAN = (120, 222, 255)
INK = (10, 10, 14)

FONT_DIR = Path(os.environ.get("WINDIR", r"C:\Windows")) / "Fonts"
FACES = {
    "black": ("seguibl.ttf", "ariblk.ttf", "arialbd.ttf", "DejaVuSans-Bold.ttf"),
    "bold": ("segoeuib.ttf", "arialbd.ttf", "DejaVuSans-Bold.ttf"),
    "text": ("segoeui.ttf", "arial.ttf", "DejaVuSans.ttf"),
}
_fonts: dict[tuple[str, int], ImageFont.FreeTypeFont] = {}


def _load(name: str):
    if name in sys.modules:
        return sys.modules[name]
    spec = importlib.util.spec_from_file_location(name, Path(__file__).with_name(f"{name}.py"))
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def font(kind: str, size: int) -> ImageFont.FreeTypeFont:
    key = (kind, size)
    if key not in _fonts:
        for name in FACES[kind]:
            for folder in (FONT_DIR, Path("/usr/share/fonts/truetype/dejavu")):
                if (folder / name).exists():
                    _fonts[key] = ImageFont.truetype(str(folder / name), size)
                    break
            if key in _fonts:
                break
        else:
            _fonts[key] = ImageFont.load_default(size)
    return _fonts[key]


def _ffmpeg() -> str:
    import imageio_ffmpeg

    return imageio_ffmpeg.get_ffmpeg_exe()


def inside_safe(box) -> bool:
    x0, y0, x1, y1 = box
    if x0 < TOP_ZONE[0] or y0 < TOP_ZONE[1] or y1 > LOW_ZONE[3]:
        return False
    if y1 <= TOP_ZONE[3]:
        return x1 <= TOP_ZONE[2]
    return x1 <= LOW_ZONE[2]


class Layout:
    """Ghi lại mọi khung chữ đã vẽ, để đo vùng an toàn và cỡ chữ."""

    def __init__(self) -> None:
        self.items: dict[tuple, dict] = {}
        self.warnings: list[str] = []

    def add(self, kind: str, text: str, size: int, box) -> None:
        box = [int(round(value)) for value in box]
        key = (kind, text, size)
        if key in self.items:
            old = self.items[key]["box"]
            box = [min(old[0], box[0]), min(old[1], box[1]), max(old[2], box[2]), max(old[3], box[3])]
        self.items[key] = {"kind": kind, "text": text, "size": size, "box": box}

    def warn(self, text: str) -> None:
        if text not in self.warnings:
            self.warnings.append(text)

    def dump(self, path: Path, extra: dict) -> None:
        items = list(self.items.values())
        outside = [item for item in items if not inside_safe(item["box"])]
        data = {
            "size": [W, H],
            "top_zone": TOP_ZONE,
            "low_zone": LOW_ZONE,
            "caption_min": CAPTION_MIN,
            "elements": items,
            "outside": outside,
            "warnings": self.warnings,
            **extra,
        }
        path.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")


def _width(text: str, face: ImageFont.FreeTypeFont, stroke: int = 0) -> int:
    box = face.getbbox(text, stroke_width=stroke)
    return box[2] - box[0]


def _wrap(text: str, face: ImageFont.FreeTypeFont, width: int, stroke: int = 0) -> list[str]:
    lines: list[str] = []
    current = ""
    for word in text.split():
        trial = f"{current} {word}".strip()
        if current and _width(trial, face, stroke) > width:
            lines.append(current)
            current = word
        else:
            current = trial
    if current:
        lines.append(current)
    return lines


def fit(text: str, kind: str, largest: int, smallest: int, width: int, max_lines: int, stroke: int = 0, layout: Layout | None = None):
    for size in range(largest, smallest - 1, -2):
        face = font(kind, size)
        lines = _wrap(text, face, width, stroke)
        if len(lines) <= max_lines and all(_width(line, face, stroke) <= width for line in lines):
            return face, lines
    face = font(kind, smallest)
    lines = _wrap(text, face, width, stroke)
    if len(lines) > max_lines:
        kept = lines[:max_lines]
        while kept[-1] and _width(kept[-1] + "…", face, stroke) > width:
            kept[-1] = kept[-1].rsplit(" ", 1)[0] if " " in kept[-1] else kept[-1][:-1]
        kept[-1] += "…"
        lines = kept
        if layout:
            layout.warn(f"chữ bị rút gọn: {text[:60]}")
    return face, lines


def block(draw, lines, face, x, y, layout: Layout, kind: str, fill=WHITE, stroke=0, stroke_fill=INK, align="left", spacing=1.12, right=None):
    size = face.size
    for line in lines:
        width = _width(line, face, stroke)
        # Mép mực của chữ (gồm viền) nằm đúng tại x, không lấn ra lề.
        ink = face.getbbox(line, stroke_width=stroke)[0]
        if align == "center":
            left = x - width / 2 - ink
        elif align == "right":
            left = right - width - ink
        else:
            left = x - ink
        draw.text((left, y), line, font=face, fill=fill, stroke_width=stroke, stroke_fill=stroke_fill)
        box = draw.textbbox((left, y), line, font=face, stroke_width=stroke)
        layout.add(kind, line, size, box)
        y += size * spacing
    return y


def pill(draw, text, face, x, y, fill, color, layout: Layout, kind: str, right: int | None = None, pad=(22, 10)):
    width = _width(text, face)
    height = face.size + pad[1] * 2
    left = right - width - pad[0] * 2 if right is not None else x
    draw.rounded_rectangle((left, y, left + width + pad[0] * 2, y + height), radius=height // 2, fill=fill)
    top = y + pad[1] - face.getbbox(text)[1] + (face.size - (face.getbbox(text)[3] - face.getbbox(text)[1])) / 2
    draw.text((left + pad[0], top), text, font=face, fill=color)
    layout.add(kind, text, face.size, (left, y, left + width + pad[0] * 2, y + height))
    return left


def _ease(value: float) -> float:
    value = min(1.0, max(0.0, value))
    return value * value * (3 - 2 * value)


def _cover(image: Image.Image, width: int, height: int) -> Image.Image:
    scale = max(width / image.width, height / image.height)
    resized = image.resize((max(width, int(image.width * scale + 0.5)), max(height, int(image.height * scale + 0.5))), Image.LANCZOS)
    left = (resized.width - width) // 2
    top = (resized.height - height) // 2
    return resized.crop((left, top, left + width, top + height))


def _gradient(height: int, top_alpha: int, bottom_alpha: int) -> Image.Image:
    column = Image.new("L", (1, height))
    for row in range(height):
        share = row / max(1, height - 1)
        column.putpixel((0, row), int(top_alpha + (bottom_alpha - top_alpha) * share))
    return column.resize((W, height))


# ---------- lời đọc ----------

async def _voices(texts: list[str], folder: Path, stem: str) -> list[list[tuple[float, float, str]]]:
    run = _load("run")
    timed = []
    for index, text in enumerate(texts):
        timed.append(await run._speak_timed(text, folder / f"{stem}-{index:02d}.mp3"))
    return timed


def _to_wav(source: Path) -> Path:
    dest = source.with_suffix(".wav")
    proc = subprocess.run(
        [_ffmpeg(), "-y", "-i", str(source), "-ac", "1", "-ar", "48000", "-c:a", "pcm_s16le", str(dest)],
        capture_output=True,
        text=True,
    )
    if proc.returncode != 0:
        raise RuntimeError(proc.stderr[-400:])
    return dest


def _wav_seconds(path: Path) -> float:
    with wave.open(str(path)) as handle:
        return handle.getnframes() / handle.getframerate()


def speak(texts: list[str], folder: Path, stem: str) -> list[dict]:
    words = asyncio.run(_voices(texts, folder, stem))
    parts = []
    for index, timed in enumerate(words):
        wav = _to_wav(folder / f"{stem}-{index:02d}.mp3")
        parts.append({"wav": wav, "seconds": _wav_seconds(wav), "words": timed})
    return parts


def join_audio(parts: list[dict], dest: Path) -> list[tuple[float, float]]:
    spans = []
    clock = 0.0
    with wave.open(str(dest), "wb") as out:
        out.setnchannels(1)
        out.setsampwidth(2)
        out.setframerate(48000)
        for index, part in enumerate(parts):
            with wave.open(str(part["wav"])) as handle:
                out.writeframes(handle.readframes(handle.getnframes()))
            pause = TAIL if index == len(parts) - 1 else GAP
            out.writeframes(b"\x00\x00" * int(48000 * pause))
            spans.append((clock, clock + part["seconds"] + pause))
            clock += part["seconds"] + pause
    return spans


# ---------- chữ chạy ----------

WEAK = {"the", "a", "an", "of", "to", "and", "in", "on", "for", "with", "at", "by", "as", "your", "his", "her", "its", "their", "is", "are"}

def caption_chunks(parts: list[dict], spans: list[tuple[float, float]]) -> list[dict]:
    chunks: list[dict] = []
    for index, (part, (start, _end)) in enumerate(zip(parts, spans)):
        current: list[tuple[float, float, str]] = []
        for word_start, word_end, token in part["words"]:
            word = (start + word_start, start + word_end, token)
            if current:
                text = " ".join(item[2] for item in current + [word])
                gap = word[0] - current[-1][1]
                pause = gap > 0.35 or re.search(r"[.!?,;:]$", current[-1][2])
                if len(current) >= 4 or len(text) > 24 or pause:
                    carry = []
                    while not pause and len(current) > 1 and current[-1][2].lower() in WEAK:
                        carry.insert(0, current.pop())
                    chunks.append({"words": current, "part": index})
                    current = carry
            current.append(word)
        if current:
            chunks.append({"words": current, "part": index})
    for index, chunk in enumerate(chunks):
        following = chunks[index + 1]["words"][0][0] if index + 1 < len(chunks) else chunk["words"][-1][1] + 0.4
        chunk["start"] = chunk["words"][0][0]
        chunk["end"] = min(following, chunk["words"][-1][1] + 0.6)
    return chunks


def _caption_layout(chunk: dict, layout: Layout) -> dict:
    if "face" in chunk:
        return chunk
    text = " ".join(item[2] for item in chunk["words"])
    width = CAPTION_BOX[2] - CAPTION_BOX[0]
    stroke = 8
    face, lines = None, None
    for size in range(CAPTION_MAX, CAPTION_MIN - 1, -4):
        trial = font("black", size)
        wrapped = _wrap(text, trial, width, stroke)
        if len(wrapped) <= 2 and all(_width(line, trial, stroke) <= width for line in wrapped):
            face, lines = trial, wrapped
            break
    if face is None:
        face = font("black", CAPTION_MIN)
        lines = _wrap(text, face, width, stroke)
        layout.warn(f"chữ chạy quá dài ở cỡ nhỏ nhất: {text}")
    chunk["face"], chunk["lines"], chunk["stroke"] = face, lines, stroke
    return chunk


def draw_caption(draw, chunks: list[dict], second: float, layout: Layout) -> None:
    active = None
    for chunk in chunks:
        if chunk["start"] <= second < chunk["end"]:
            active = chunk
            break
    if active is None:
        return
    chunk = _caption_layout(active, layout)
    face, lines, stroke = chunk["face"], chunk["lines"], chunk["stroke"]
    line_height = int(face.size * 1.12)
    total = line_height * len(lines)
    middle = (CAPTION_BOX[1] + CAPTION_BOX[3]) / 2
    top = middle - total / 2
    centre = (CAPTION_BOX[0] + CAPTION_BOX[2]) / 2
    current = max((index for index, item in enumerate(chunk["words"]) if item[0] <= second), default=-1)
    position = 0
    for row, line in enumerate(lines):
        width = _width(line, face, stroke)
        x = centre - width / 2 - face.getbbox(line, stroke_width=stroke)[0]
        y = top + row * line_height
        tokens = line.split()
        for place, token in enumerate(tokens):
            color = YELLOW if position == current else (CYAN if re.search(r"\d", token) else WHITE)
            position += 1
            prefix = " ".join(tokens[:place]) + (" " if place else "")
            draw.text((x + face.getlength(prefix), y), token, font=face, fill=color, stroke_width=stroke, stroke_fill=INK)
        layout.add("caption", line, face.size, draw.textbbox((x, y), line, font=face, stroke_width=stroke))


def progress(draw, second: float, total: float) -> None:
    left, right, y = LOW_ZONE[0], LOW_ZONE[2], LOW_ZONE[3] - 8
    draw.rounded_rectangle((left, y, right, y + 7), radius=3, fill=(255, 255, 255, 70))
    done = left + (right - left) * min(1.0, second / total)
    draw.rounded_rectangle((left, y, max(left + 7, done), y + 7), radius=3, fill=(255, 255, 255, 230))


# ---------- encode ----------

def encode(frames, audio: Path, dest: Path, seconds: float) -> None:
    command = [
        _ffmpeg(), "-y",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
        "-i", str(audio),
        "-map", "0:v:0", "-map", "1:a:0",
        "-af", "loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000",
        "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", "-profile:v", "high", "-g", "60",
        "-c:a", "aac", "-b:a", "160k", "-ac", "2",
        "-t", f"{seconds:.2f}", "-movflags", "+faststart",
        str(dest),
    ]
    proc = subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    try:
        for image in frames:
            proc.stdin.write(image.tobytes())
        proc.stdin.close()
    except BrokenPipeError:
        pass
    error = proc.stderr.read().decode("utf-8", "replace")
    if proc.wait() != 0 or not dest.exists():
        raise RuntimeError(error[-800:])


def contact_sheet(video: Path, dest: Path, seconds: float, marks: list[float]) -> None:
    """Ảnh soát: khung đỏ là vùng YouTube che, khung xanh là vùng chữ."""
    from io import BytesIO

    thumbs = []
    for stamp in marks:
        proc = subprocess.run(
            [_ffmpeg(), "-ss", f"{min(stamp, seconds - 0.1):.2f}", "-i", str(video), "-frames:v", "1", "-f", "image2pipe", "-vcodec", "png", "-"],
            capture_output=True,
        )
        if not proc.stdout:
            continue
        frame = Image.open(BytesIO(proc.stdout)).convert("RGB")
        over = ImageDraw.Draw(frame, "RGBA")
        over.rectangle((0, 0, W, TOP_ZONE[1]), fill=(255, 0, 0, 70))
        over.rectangle((0, LOW_ZONE[3], W, H), fill=(255, 0, 0, 70))
        over.rectangle((LOW_ZONE[2], TOP_ZONE[3], W, LOW_ZONE[3]), fill=(255, 0, 0, 70))
        over.rectangle(CAPTION_BOX, outline=(0, 255, 120, 255), width=4)
        thumbs.append(frame.resize((360, 640)))
    if not thumbs:
        return
    sheet = Image.new("RGB", (360 * len(thumbs) + 10 * (len(thumbs) - 1), 640), (30, 30, 30))
    for index, thumb in enumerate(thumbs):
        sheet.paste(thumb, (index * 370, 0))
    sheet.save(dest, quality=88)


# ---------- tin ----------

class Photo:
    def __init__(self, path: Path) -> None:
        image = Image.open(path).convert("RGB")
        image = ImageEnhance.Contrast(image).enhance(1.12)
        image = ImageEnhance.Color(image).enhance(1.08)
        ratio = image.width / image.height
        self.full = ratio < 0.8 and image.height >= 900
        if self.full:
            self.region = (0, 0, W, H)
        else:
            self.region = (0, 320, W, 1130)
        width = self.region[2] - self.region[0]
        height = self.region[3] - self.region[1]
        self.big = _cover(image, int(width * 1.12), int(height * 1.12))
        backdrop = _cover(image, W, H).filter(ImageFilter.GaussianBlur(38))
        self.backdrop = ImageEnhance.Brightness(backdrop).enhance(0.36)
        self.low_res = image.width < 640
        self.shade = None
        if self.full:
            shade = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            shade.paste((0, 0, 0, 255), (0, 0, W, 420), _gradient(420, 170, 0))
            shade.paste((0, 0, 0, 255), (0, 980, W, H), _gradient(H - 980, 0, 215))
            self.shade = shade

    def frame(self, share: float, flip: bool) -> Image.Image:
        width = self.region[2] - self.region[0]
        height = self.region[3] - self.region[1]
        zoom = 1.12 - 0.08 * _ease(share)
        window_w, window_h = width * zoom, height * zoom
        room = self.big.width - window_w
        drift = (share - 0.5) * (1 if flip else -1) * 0.8
        left = room / 2 + room / 2 * drift
        top = (self.big.height - window_h) / 2
        piece = self.big.crop((left, top, left + window_w, top + window_h)).resize((width, height), Image.BILINEAR)
        canvas = (self.backdrop.copy() if not self.full else Image.new("RGB", (W, H)))
        canvas.paste(piece, (self.region[0], self.region[1]))
        if self.shade is not None:
            canvas.paste(self.shade, (0, 0), self.shade)
        return canvas


class Card:
    """Khung chữ tự dựng. Không dùng ảnh của tòa soạn."""

    def __init__(self) -> None:
        self.full = True
        self.low_res = False
        canvas = Image.new("RGB", (W, H), NAVY)
        draw = ImageDraw.Draw(canvas)
        draw.rectangle((0, 0, W, 18), fill=RED)
        draw.rectangle((0, H - 18, W, H), fill=RED)
        self.backdrop = canvas

    def frame(self, share: float, flip: bool) -> Image.Image:
        del share, flip
        return self.backdrop.copy()


SCENE_DIR = ROOT / "us-daily" / "static" / "scenes"
SCENE_PICKS = (
    (("chip", "chips", "nvidia", "semiconductor", "semiconductors"), "scene-chips.jpg"),
    (("iran", "hormuz", "kuwait", "tehran"), "scene-iran.jpg"),
    (("china", "chinese", "tariff", "tariffs", "trade"), "scene-trade.jpg"),
    (("trump", "white house", "congress", "senate", "house", "vote", "votes"), "scene-washington.jpg"),
)


def _scene_path(story: dict) -> Path:
    blob = _story_blob(story).lower()
    for words, name in SCENE_PICKS:
        if _mentions(blob, words):
            path = SCENE_DIR / name
            if path.exists():
                return path
    fallback = SCENE_DIR / "scene-washington.jpg"
    if fallback.exists():
        return fallback
    return SCENE_DIR / "capitol.jpg"


PLACES = (
    "cuba", "havana", "venezuela", "caracas", "mexico", "canada", "china", "beijing",
    "taiwan", "iran", "tehran", "israel", "gaza", "ukraine", "russia", "moscow",
    "korea", "pyongyang", "japan", "india", "pakistan", "afghanistan", "iraq",
    "syria", "lebanon", "yemen", "saudi", "turkey", "egypt", "sudan", "haiti",
    "panama", "greenland", "europe", "washington", "california", "texas", "florida",
    "new york", "singapore", "malaysia", "vietnam", "philippines", "australia",
    "united kingdom", "britain", "france", "germany", "poland", "nato",
)
PLACE_ALIAS = {
    "cuban": "cuba", "chinese": "china", "iranian": "iran", "russian": "russia",
    "ukrainian": "ukraine", "taiwanese": "taiwan", "venezuelan": "venezuela",
    "singaporean": "singapore",
}
ACTION_WORDS = (
    "bomb", "bombs", "bombed", "bombing", "strike", "strikes", "struck", "airstrike",
    "attack", "attacks", "attacked", "missile", "missiles", "drone", "raid",
    "explosion", "explode", "exploded", "fire", "fired", "shoot", "shot", "invade",
    "invasion", "troops", "military", "war", "destroy", "destroyed", "hit",
)


def _named_place(text: str) -> str:
    lower = text.lower()
    found = []
    for place in PLACES:
        match = re.search(rf"\b{re.escape(place)}\b", lower)
        if match:
            found.append((match.start(), -len(place), place))
    for alias, place in PLACE_ALIAS.items():
        match = re.search(rf"\b{re.escape(alias)}\b", lower)
        if match:
            found.append((match.start(), -len(alias), place))
    if not found:
        return ""
    found.sort()
    return found[0][2]


CITY_OF = {
    "havana": "cuba", "beijing": "china", "tehran": "iran", "moscow": "russia",
    "caracas": "venezuela", "pyongyang": "korea",
}


def _covers_place(text: str, place: str) -> bool:
    if not place:
        return False
    lower = text.lower()
    if re.search(rf"\b{re.escape(place)}\b", lower):
        return True
    if any(name == place and re.search(rf"\b{re.escape(alias)}\b", lower) for alias, name in PLACE_ALIAS.items()):
        return True
    return any(city_place == place and re.search(rf"\b{re.escape(city)}\b", lower) for city, city_place in CITY_OF.items())


LOCATION_CUES = ("island", "country", "nation", "capital", "coast", "map")


def _beat_kind(beat: str) -> str:
    """Cảnh phải đi với lời: nơi chốn thì bản đồ, hành động thì đúng hành động đó."""
    if beat.lower().startswith("map of ") or _mentions(beat, ACTION_WORDS):
        return "map" if beat.lower().startswith("map of ") else "action"
    place = _named_place(beat)
    if place and (
        _mentions(beat, LOCATION_CUES)
        or _mentions(beat, ("power", "government", "island", "country", "city-state", "charges", "charged"))
        or len(beat.split()) <= 8
    ):
        return "map"
    return "scene"


def _beat_prompt(beat: str, story: dict) -> str:
    topic = beat
    beat = re.sub(r"\b(Mr|Mrs|Ms|Dr)\.\s+[A-Z][a-z]+", "an executive", beat)
    beat = re.sub(r"\bexecutive\s+[A-Z][a-z]+(?:\s+[A-Z][a-z]+)?", "executive", beat)
    clause = beat
    lead_place = _named_place(story.get("title") or "")
    for part in re.split(r"\s+[—–-]\s+|;\s+|,\s+and\s+", beat):
        if lead_place and _covers_place(part, lead_place) and (_mentions(part, ACTION_WORDS) or _named_place(part)):
            clause = part
            break
        if _mentions(part, ACTION_WORDS) or _named_place(part):
            clause = part
    clean = re.sub(r"[^A-Za-z0-9 ,.'-]+", " ", clause)
    clean = " ".join(clean.split())[:220]
    local = _named_place(clause)
    if local:
        place = local
    elif lead_place and _covers_place(beat, lead_place):
        place = lead_place
    else:
        place = lead_place
    kind = _beat_kind(topic)
    if _mentions(topic, ("chip", "chips", "nvidia", "semiconductor", "gpu")) and kind != "map":
        shots = (
            "close-up of a factory robot arm working on a blank unmarked processor chip, assembly line running, chip and machine fill the frame, vertical 9:16, empty of people, no faces, no text, no letters, no logo, no border, no watermark",
            "close-up tray of blank unmarked processor chips coming off a running assembly line, factory machines and robotic arms behind the chips, vertical 9:16, empty of people, no faces, no text, no letters, no logo, no border, no watermark",
            "close-up of a robotic gripper placing a blank unmarked computer chip on a moving factory tray, inspection light, vertical 9:16, empty of people, no faces, no text, no letters, no logo, no border, no watermark",
        )
        pick = int(hashlib.sha1(topic.encode()).hexdigest()[:8], 16) % len(shots)
        return shots[pick]
    if kind == "map" and place:
        return ""
    elif kind == "action":
        where = f" in {place}" if place else ""
        target = ""
        if _mentions(beat, ("shipyard",)):
            target = " Show the naval shipyard under the reported strike, smoke over the docks."
        elif _mentions(beat, ("airstrike", "airstrikes", "strike", "strikes")):
            target = " Show the reported strike and smoke over the named place."
        scene = (
            f"news illustration of exactly this reported event{where}: {clean}.{target} "
            "Show only what this sentence says, no extra targets, no gore, no blood"
        )
    else:
        where = f" Setting: {place}." if place else ""
        scene = f"news illustration of exactly this reported fact: {clean}.{where}"
        if _mentions(beat, ("chip", "chips", "nvidia", "semiconductor")):
            scene += " Close-up of computer chips, circuit boards, and cargo containers. Empty scene."
    return (
        "vertical cinematic editorial illustration filling the frame, documentary lighting, rich depth, "
        f"9:16 composition, {scene}, no people, no faces, no portraits, no text, no words, no letters, "
        "no watermark, no logo, no white border"
    )


def _generate_scene(
    story: dict,
    work: Path,
    stem: str,
    angle: str = "wide cinematic establishing shot",
    scene_text: str | None = None,
) -> Path:
    """Tạo ảnh minh họa 9:16 khớp đúng câu đang nói. Lỗi mạng thì dùng ảnh cảnh cục bộ."""
    dest = work / f"{stem}-scene.jpg"
    if dest.exists() and dest.stat().st_size > 15_000:
        return dest
    if scene_text and _beat_kind(scene_text) == "map":
        place = _named_place(scene_text) or _named_place(story.get("title") or "")
        if place:
            _draw_map(place, dest)
            return dest
    prompt = _beat_prompt(scene_text, story) if scene_text else ""
    if not prompt:
        raw_text = (story.get("title") or "") if "wide" in angle else (story.get("brief") or story.get("title") or "")
        headline = re.sub(r"[^A-Za-z0-9 ,'-]+", " ", raw_text).strip()[:140]
        if headline:
            prompt = (
                f"editorial cinematic illustration, {angle}, representing: {headline}, "
                "news documentary style, dramatic lighting, rich depth, vertical 9:16 composition, "
                "no text, no words, no letters, no watermark, no newsroom logo"
            )
    if prompt:
        seed = int(hashlib.sha1(stem.encode()).hexdigest()[:8], 16) % 1_000_000
        url = (
            "https://image.pollinations.ai/prompt/"
            + urllib.parse.quote(prompt)
            + f"?width=768&height=1344&nologo=true&model=flux&seed={seed}"
        )
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 us-daily/1.0"})
        for attempt in range(5):
            _wait_image_slot()
            try:
                with urllib.request.urlopen(req, timeout=70) as resp:
                    data = resp.read()
                if len(data) > 15_000:
                    img = Image.open(BytesIO(data)).convert("RGB")
                    _mark_image_slot()
                    # Gói miễn phí trả khoảng 580x1015 dù đã xin 768x1344.
                    if img.width >= 512 and img.height >= 900:
                        img = _hide_mark(img)
                        if img.width < 768:
                            img = img.resize((768, int(img.height * 768 / img.width)), Image.Resampling.LANCZOS)
                        img.save(dest, "JPEG", quality=90)
                        return dest
                    print(f"Ảnh cảnh {stem} quá nhỏ: {img.width}x{img.height}")
            except urllib.error.HTTPError as exc:
                print(f"Ảnh cảnh {stem} chưa tạo được: HTTP {exc.code}")
                if exc.code == 402:
                    time.sleep(_retry_after(exc))
                    continue
            except Exception as exc:
                print(f"Ảnh cảnh {stem} chưa tạo được: {exc}")
            time.sleep(2 + attempt)
    if scene_text and _beat_kind(scene_text) == "map":
        place = _named_place(scene_text) or _named_place(story.get("title") or "")
        if place:
            _draw_map(place, dest)
            return dest
    return _scene_path(story)


_IMAGE_GAP = 46.0
_last_image_at = 0.0


def _wait_image_slot() -> None:
    global _last_image_at
    wait = _IMAGE_GAP - (time.time() - _last_image_at)
    if _last_image_at and wait > 0:
        time.sleep(wait)


def _mark_image_slot() -> None:
    global _last_image_at
    _last_image_at = time.time()


def _retry_after(exc: urllib.error.HTTPError) -> float:
    try:
        body = exc.read().decode("utf-8", "replace")
        match = re.search(r"Retry after (\d+)s", body)
        if match:
            return max(4.0, float(match.group(1)) + 2.0)
    except Exception:
        pass
    return 46.0


MAP_SHAPES = {
    "cuba": [(0.06, 0.46), (0.18, 0.36), (0.34, 0.34), (0.50, 0.40), (0.66, 0.46), (0.82, 0.50), (0.94, 0.46), (0.90, 0.56), (0.74, 0.60), (0.56, 0.54), (0.38, 0.50), (0.22, 0.52), (0.10, 0.54)],
    "china": [(0.22, 0.20), (0.40, 0.10), (0.62, 0.14), (0.78, 0.22), (0.86, 0.36), (0.80, 0.48), (0.70, 0.46), (0.74, 0.58), (0.62, 0.72), (0.48, 0.78), (0.36, 0.68), (0.28, 0.52), (0.18, 0.40), (0.16, 0.28)],
    "taiwan": [
        (0.48, 0.06), (0.60, 0.12), (0.64, 0.26), (0.62, 0.42), (0.58, 0.58),
        (0.52, 0.76), (0.44, 0.92), (0.36, 0.78), (0.32, 0.58), (0.34, 0.38),
        (0.40, 0.20),
    ],
    "singapore": [
        (0.02, 0.50), (0.08, 0.36), (0.20, 0.26), (0.36, 0.20), (0.52, 0.18),
        (0.68, 0.22), (0.82, 0.30), (0.94, 0.40), (0.99, 0.50), (0.90, 0.56),
        (0.76, 0.60), (0.64, 0.68), (0.50, 0.74), (0.36, 0.68), (0.22, 0.60),
        (0.10, 0.54),
    ],
}

PENINSULA = [(0.28, 0.02), (0.62, 0.00), (0.70, 0.12), (0.58, 0.20), (0.42, 0.18), (0.30, 0.10)]


def _draw_pen(draw: ImageDraw.ImageDraw, tip: tuple[int, int]) -> None:
    x, y = tip
    draw.polygon([(x, y), (x + 10, y + 6), (x + 36, y + 48), (x + 26, y + 56)], fill=(32, 28, 26))
    draw.polygon([(x + 2, y + 1), (x + 9, y + 5), (x + 16, y + 16), (x + 10, y + 20)], fill=(196, 168, 92))
    draw.polygon([(x + 26, y + 56), (x + 36, y + 48), (x + 46, y + 64), (x + 36, y + 72)], fill=(168, 36, 42))


def _draw_map(place: str, dest: Path) -> None:
    """Vẽ bản đồ bằng bút trên giấy, để hình đất nước đúng và không có chữ giả."""
    canvas = Image.new("RGB", (768, 1344), (238, 228, 206))
    draw = ImageDraw.Draw(canvas)
    grain = random.Random(place)
    for _ in range(2200):
        x, y = grain.randrange(768), grain.randrange(1344)
        shade = grain.randrange(214, 246)
        draw.point((x, y), fill=(shade, shade - 6, shade - 16))
    for y in range(160, 1240, 48):
        draw.line((64, y, 710, y), fill=(216, 198, 168), width=1)
    draw.line((112, 70, 112, 1280), fill=(188, 78, 74), width=3)
    shape = MAP_SHAPES.get(place)
    if not shape:
        shape = [(0.28, 0.30), (0.58, 0.22), (0.76, 0.40), (0.68, 0.68), (0.40, 0.74), (0.22, 0.52)]
    if place == "singapore":
        land = [(int(170 + x * 420), int(590 + y * 260)) for x, y in PENINSULA]
        draw.polygon(land, fill=(232, 220, 196))
        draw.line(land + [land[0]], fill=(120, 104, 82), width=4, joint="curve")
        points = [(int(155 + x * 440), int(655 + y * 105)) for x, y in shape]
    else:
        points = [(int(150 + x * 500), int(360 + y * 560)) for x, y in shape]
    draw.polygon(points, fill=(226, 206, 164))
    ink = points + [points[0]]
    draw.line(ink, fill=(36, 32, 28), width=8, joint="curve")
    draw.line([(x + 2, y + 1) for x, y in ink], fill=(72, 58, 42), width=3, joint="curve")
    if place == "singapore":
        for cx, cy, rx, ry in ((360, 754, 13, 6), (394, 764, 9, 4), (330, 760, 8, 4)):
            draw.ellipse((cx - rx, cy - ry, cx + rx, cy + ry), outline=(36, 32, 28), width=4)
        _draw_pen(draw, (points[9][0] - 4, points[9][1] - 28))
    else:
        _draw_pen(draw, (points[-2][0] - 6, points[-2][1] + 4))
    canvas.save(dest, "JPEG", quality=92)


def _crop_margin(image: Image.Image) -> Image.Image:
    """Cắt viền trắng hoặc viền xám nhạt nếu ảnh minh họa không phủ kín khung."""
    rgb = image.convert("RGB")
    width, height = rgb.size
    pixels = rgb.load()

    def col_stats(x: int) -> tuple[float, float]:
        vals = [sum(pixels[x, y]) / 3 for y in range(0, height, 3)]
        mean = sum(vals) / len(vals)
        std = (sum((value - mean) ** 2 for value in vals) / len(vals)) ** 0.5
        return mean, std

    def row_stats(y: int) -> tuple[float, float]:
        vals = [sum(pixels[x, y]) / 3 for x in range(0, width, 3)]
        mean = sum(vals) / len(vals)
        std = (sum((value - mean) ** 2 for value in vals) / len(vals)) ** 0.5
        return mean, std

    interior = []
    for y in range(height // 4, height * 3 // 4, 6):
        for x in range(width // 4, width * 3 // 4, 6):
            interior.append(sum(pixels[x, y]) / 3)
    interior.sort()
    mid = interior[len(interior) // 2] if interior else 80

    def pale_bar(mean: float, std: float) -> bool:
        del std
        return mean >= 110 and mean >= mid + 50

    top = 0
    while top < height // 6 and pale_bar(*row_stats(top)):
        top += 1
    bottom = height - 1
    while bottom > height * 5 // 6 and pale_bar(*row_stats(bottom)):
        bottom -= 1
    left = 0
    while left < width // 6 and pale_bar(*col_stats(left)):
        left += 1
    right = width - 1
    while right > width * 5 // 6 and pale_bar(*col_stats(right)):
        right -= 1
    if right - left < width * 0.7 or bottom - top < height * 0.7:
        return image
    if (left, top, right, bottom) == (0, 0, width - 1, height - 1):
        return image
    cropped = rgb.crop((left, top, right + 1, bottom + 1))
    return _cover(cropped, width, height)


def _hide_mark(image: Image.Image) -> Image.Image:
    """Cắt viền nhạt và dải logo ở đáy ảnh, rồi phủ lại kín khung."""
    clean = _crop_margin(image).convert("RGB")
    width, height = clean.size
    trimmed = clean.crop((0, 0, width, max(1, height - 56)))
    return _cover(trimmed, width, height)


HOT_WORDS = (
    "trump", "biden", "congress", "senate", "house", "supreme court", "election", "vote",
    "war", "attack", "missile", "drone", "iran", "russia", "china", "israel", "ukraine",
    "economy", "inflation", "jobs", "job", "hiring", "unemployment", "layoff", "layoffs", "strike",
    "storm", "hurricane", "earthquake",
    "shooting", "killed", "dead", "crash", "outbreak", "fed ", "interest rate", "tariff", "tariffs",
    "faa", "f.a.a", "airport", "flight", "ground stop", "airline", "delay", "cancel",
    "evacuate", "bomb", "threat", "spacex", "rocket", "nvidia", "g20", "hormuz",
    "immigrant", "immigration", "deport", "border", "refugee",
    "vote", "votes", "chip", "chips", "ai", "a.i.", "taiwan", "chinese",
    "nvidia", "pentagon", "military", "cuba", "havana", "airstrike", "airstrikes",
)
WIN_WORDS = (
    "trump", "china", "chinese", "chip", "chips", "nvidia", "iran", "taiwan",
    "hormuz", "war", "missile", "senate", "congress", "g20", "tariff", "tariffs",
)
BEATS = (
    ("chip", "chips", "nvidia", "semiconductor", "semiconductors"),
    ("iran", "hormuz", "kuwait", "tehran"),
    ("ukraine", "crimea", "russia"),
    ("taiwan",),
    ("cuba", "havana"),
)
COLD_STARTS = ("why is ", "what is ", "how is ")
UNSAFE = (
    "rape", "raped", "sexual assault", "molest", "child abuse", "abusing her children",
    "abused her children", "child sexual",
)


def _unsafe(item: dict) -> bool:
    text = " ".join(part for part in (item.get("title"), item.get("brief"), item.get("spoken"), item.get("summary")) if part).lower()
    return any(word in text for word in UNSAFE)


def _mentions(text: str, words: tuple[str, ...]) -> bool:
    """Khớp cả từ. Tránh 'rate' dính vào Celebrate, 'house' dính vào White House."""
    lower = text.lower()
    for word in words:
        token = word.strip().lower()
        if not token:
            continue
        if " " in token or "." in token:
            if token in lower:
                return True
        elif re.search(rf"\b{re.escape(token)}\b", lower):
            return True
    return False


def _split_summary(summary: str) -> list[str]:
    clean = " ".join((summary or "").split())
    if not clean:
        return []
    protected = clean
    for abbr in ("U.S.", "U.K.", "U.N.", "A.I.", "D.C.", "N.Y."):
        protected = protected.replace(abbr, abbr.replace(".", "_"))
    protected = re.sub(r"\b(Mr|Mrs|Ms|Dr|Sen|Rep|Gen|Jr|Sr|St)\.", r"\1_", protected)
    sentences = []
    for part in re.split(r"(?<=[.!?])\s+", protected):
        sentence = part
        for abbr in ("U.S.", "U.K.", "U.N.", "A.I.", "D.C.", "N.Y."):
            sentence = sentence.replace(abbr.replace(".", "_"), abbr)
        sentence = re.sub(r"\b(Mr|Mrs|Ms|Dr|Sen|Rep|Gen|Jr|Sr|St)_", r"\1.", sentence).strip()
        if len(sentence.split()) < 5:
            continue
        if sentence[-1] not in ".!?":
            sentence += "."
        sentences.append(sentence)
    return sentences


def _fact_beats(item: dict) -> list[str]:
    """Các câu tóm tắt RSS, mỗi câu thành một nhịp nói và một cảnh."""
    headline = item["title"].strip().lower().rstrip(".")
    beats = []
    for sentence in _split_summary(item.get("summary") or ""):
        if sentence.lower().rstrip(".") == headline:
            continue
        beats.append(sentence)
        if len(beats) == 5:
            break
    return beats


def _article_sentences(url: str, limit: int = 3) -> list[str]:
    """Lấy thêm câu từ đúng trang báo RSS đã chọn. Trang chặn thì bỏ qua."""
    if not url:
        return []
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 us-daily/1.0"})
        page = urllib.request.urlopen(req, timeout=20).read().decode("utf-8", "replace")
    except Exception:
        return []
    page = re.sub(r"(?is)<script[^>]*>.*?</script>", " ", page)
    page = re.sub(r"(?is)<style[^>]*>.*?</style>", " ", page)
    skip = (
        "subscribe", "newsletter", "cookie", "sign up", "all rights reserved", "read more",
        "your gift", "transcripts are", "close menu",
    )
    sentences = []
    for para in re.findall(r"(?is)<p[^>]*>(.*?)</p>", page):
        line = html.unescape(re.sub(r"<[^>]+>", " ", para))
        line = " ".join(line.split())
        if len(line.split()) < 12 or "{" in line or any(word in line.lower() for word in skip):
            continue
        for sentence in _split_summary(line):
            if sentence not in sentences:
                sentences.append(sentence)
            if len(sentences) == limit:
                return sentences
    return sentences


def _clean_fact(sentence: str) -> str:
    text = " ".join(sentence.split())
    text = re.sub(r"^[A-Z][A-Za-z .'-]+,\s*[A-Z]{2}\.\s*\((?:AP|Reuters|AFP)\)\s*[—–-]\s*", "", text)
    text = re.sub(r"^\((?:AP|Reuters|AFP)\)\s*[—–-]\s*", "", text)
    return text.strip()


def _same_story(left: dict, right: dict) -> bool:
    left_blob = f"{left.get('title', '')} {left.get('summary', '')}".lower()
    right_blob = f"{right.get('title', '')} {right.get('summary', '')}".lower()
    place = _named_place(left.get("title") or "") or _named_place(left_blob)
    if not place or place not in right_blob:
        return False
    if _mentions(left.get("title") or "", ACTION_WORDS):
        return _mentions(right_blob, ACTION_WORDS) or _mentions(right.get("title") or "", ACTION_WORDS)
    stop = {"that", "this", "with", "from", "after", "about", "their", "trump", "president", "could", "would"}
    left_words = {word for word in re.findall(r"[a-z]{4,}", (left.get("title") or "").lower()) if word not in stop}
    right_words = {word for word in re.findall(r"[a-z]{4,}", right_blob) if word not in stop}
    if len(left_words & right_words) >= 2:
        return True
    common = {
        "american", "president", "united", "states", "china", "chinese", "nvidia",
        "chips", "after", "about", "their", "trump",
    }
    names = {
        word.lower()
        for word in re.findall(r"[A-Za-z]{7,}", left.get("title") or "")
        if word.lower() not in common
    }
    return any(name in right_blob for name in names)


def _fact_rank(sentence: str, lead: dict) -> int:
    score = 0
    place = _named_place(lead.get("title") or "")
    if _covers_place(sentence, place):
        score += 3
    if _mentions(lead.get("title") or "", ACTION_WORDS) and _mentions(sentence, ACTION_WORDS):
        score += 4
    if _mentions(sentence, ("shipyard", "warehouse", "harbor", "port", "base")):
        score += 2
    return score


def _enrich_beats(item: dict, ready: list[dict]) -> list[str]:
    """Thêm câu từ bài đã dẫn và từ báo được phép khác cùng một tin. Luôn ghi tên báo."""
    beats = list(item.get("fact_beats") or _fact_beats(item))
    seen = {beat.lower().rstrip(".") for beat in beats}
    seen.add(item["title"].strip().lower().rstrip("."))

    def _add(sentence: str, outlet: str, lead_outlet: str) -> None:
        key = sentence.lower().rstrip(".")
        if not sentence or key in seen or len(beats) >= 5:
            return
        words = set(re.findall(r"[a-z0-9]{3,}", key))
        for old in seen:
            old_words = set(re.findall(r"[a-z0-9]{3,}", old))
            if words and old_words and len(words & old_words) / len(words | old_words) > 0.72:
                return
        seen.add(key)
        if outlet and outlet != lead_outlet:
            beats.append(f"{outlet} reported: {sentence}")
        else:
            beats.append(sentence)

    lead_outlet = item.get("outlet") or ""
    extras: list[tuple[int, str, str]] = []
    for sentence in _article_sentences(item.get("link") or "", 4):
        extras.append((_fact_rank(sentence, item), _clean_fact(sentence), lead_outlet))
    for other in ready:
        if other.get("link") == item.get("link") or not _same_story(item, other):
            continue
        other_outlet = other.get("outlet") or "Another newsroom"
        other_title = (other.get("title") or "").strip().rstrip(".")
        for sentence in _split_summary(other.get("summary") or "")[:2]:
            clean = _clean_fact(sentence)
            if other_title and other_title.lower() not in clean.lower():
                clean = f"{other_title}. {clean}"
            extras.append((_fact_rank(clean, item), clean, other_outlet))
        for sentence in _article_sentences(other.get("link") or "", 8):
            extras.append((_fact_rank(sentence, item), _clean_fact(sentence), other_outlet))
    extras.sort(key=lambda row: row[0], reverse=True)
    for score, sentence, outlet in extras:
        need = 6 if _mentions(item.get("title") or "", ACTION_WORDS) else 2
        if score < need:
            continue
        _add(sentence, outlet, lead_outlet)
        if len(beats) >= 5:
            break
    return beats[:5]


def _story_words(item: dict) -> tuple[str, str]:
    headline = item["title"].strip().rstrip(".") + "."
    beats = item.get("fact_beats") or _fact_beats(item)
    if beats:
        brief = " ".join(beats)
    else:
        spoken = item["spoken"]
        if spoken.startswith(headline):
            spoken = spoken[len(headline):]
        spoken = re.sub(r"That is [^.]+\.", "", spoken)
        spoken = re.sub(r"[A-Z][A-Za-z ]+ is also reporting this\.", "", spoken)
        brief = " ".join(spoken.split())
    if len(brief.split()) > 90:
        brief = " ".join(brief.split()[:90]).rstrip(",;") + "."
    return headline, brief


def _story_blob(item: dict) -> str:
    return " ".join(
        part for part in (item.get("title"), item.get("brief"), item.get("headline"), item.get("summary"), item.get("spoken")) if part
    )


def _vote_count(item: dict) -> str:
    match = re.search(r"\b(\d{2,3})\s*(?:[-–]|to)\s*(\d{1,3})\b", _story_blob(item), re.I)
    if not match:
        return ""
    return f"{match.group(1)}-{match.group(2)}"


def _display_title(item: dict) -> str:
    """Giữ nguyên tiêu đề của báo. Không viết lại headline."""
    return item["title"].strip().rstrip(".")


def _same_beat(left: dict, right: dict) -> bool:
    a, b = left["title"].lower(), right["title"].lower()
    return any(_mentions(a, beat) and _mentions(b, beat) for beat in BEATS)


def _story_score(item: dict) -> float:
    """Xếp bài nổi bật trong ngày: hai nguồn, chữ nóng, có số, tiêu đề rõ."""
    title = item["title"].lower()
    blob = _story_blob(item).lower()
    score = 0.0
    if item.get("confirmed"):
        score += 4
    score += sum(2 for word in HOT_WORDS if _mentions(title, (word,)))
    score += sum(3 for word in WIN_WORDS if _mentions(title, (word,)))
    if re.search(r"\d", title) or _vote_count(item):
        score += 1.5
    if _mentions(title, ("why", "how", "what", "faces", "threat", "warn")):
        score += 1
    score += min(2.0, len(title.split()) / 8)
    if title.startswith(COLD_STARTS) and not _mentions(title, HOT_WORDS):
        score -= 4
    if title.startswith("watch:"):
        score -= 12
    if any(phrase in title for phrase in ("year-end", "year end", "here's what", "what to know", "in pictures")):
        score -= 6
    if _mentions(title, ("chip", "chips", "nvidia")) and _mentions(title, ("house", "senate", "congress", "vote", "votes", "china", "trump")):
        score += 4
    if _mentions(blob, ("jobs", "job", "hiring", "unemployment")) and not _mentions(title, WIN_WORDS):
        score -= 2
    if _mentions(blob, ("cuba", "havana")) and _mentions(blob, ("strike", "strikes", "airstrike", "airstrikes", "attack", "military")):
        score += 6
    return score


def _hook_line(stories: list[dict]) -> str:
    lead = stories[0]
    outlet = lead.get("outlet") or "the newsroom"
    return f"According to {outlet}: {_display_title(lead)}."


def _ahead_words(title: str, limit: int = 12) -> str:
    text = title.rstrip(".")
    words = text.split()
    weak = {"the", "a", "an", "of", "to", "in", "on", "for", "after", "and", "as", "with"}
    if len(words) > limit:
        words = words[:limit]
    while len(words) > 3 and words[-1].lower().strip(".'") in weak:
        words.pop()
    return " ".join(words)


def _why_line(story: dict) -> str:
    """Re-hook chỉ dùng tóm tắt RSS của báo. Không thêm nhận định."""
    outlet = story.get("outlet") or "the newsroom"
    brief = " ".join((story.get("brief") or story.get("summary") or "").split())
    if brief:
        return f"According to {outlet}: {brief}"
    return f"According to {outlet}: {_display_title(story)}."


def news_parts(when: datetime, folder: Path, limit: int = 2) -> tuple[list[dict], list[dict]]:
    run = _load("run")
    groups, _errors = run._load_news()
    _text, ready = run.news_script(when, groups, folder)
    pool = list(ready)
    seen_links = {item.get("link") for item in ready}
    for group in groups:
        for story in group:
            if story.link in seen_links:
                continue
            seen_links.add(story.link)
            pool.append({
                "title": story.title,
                "summary": story.summary,
                "link": story.link,
                "outlet": run._family(story.outlet),
            })
    ranked = sorted((item for item in ready if not _unsafe(item)), key=_story_score, reverse=True)
    stories = []
    for item in ranked:
        score = _story_score(item)
        if stories and item["title"].lower().startswith(COLD_STARTS) and not _mentions(item["title"], HOT_WORDS):
            continue
        if stories and _same_beat(stories[0], item):
            continue
        packed = {**item, "fact_beats": _fact_beats(item)}
        packed["fact_beats"] = _enrich_beats(packed, pool)
        headline, brief = _story_words(packed)
        packed = {**packed, "headline": headline, "brief": brief, "score": score}
        stories.append(packed)
        if len(stories) == limit:
            break
    return stories, ready


def _cite_spoken(story: dict) -> str:
    outlet = story.get("outlet") or "the newsroom"
    author = " ".join((story.get("author") or "").split())
    if author and len(author) <= 70:
        return f"That is {outlet}, {author}."
    return f"That is {outlet}."


def _also_spoken(story: dict) -> str:
    others = story.get("others") or []
    if not others:
        return ""
    other = others[0]
    outlet = other.get("outlet") or "Another newsroom"
    title = (other.get("title") or "").strip().rstrip(".")
    if title:
        return f"{outlet} also reported: {title}."
    return f"{outlet} is also reporting this."


def _cite_description(story: dict) -> list[str]:
    author = " ".join((story.get("author") or "").split())
    who = f"{story['outlet']}, {author}" if author else story["outlet"]
    lines = [f"1. {who}: {story['title']}", story["link"]]
    for other in story.get("others") or []:
        title = (other.get("title") or "").strip()
        link = (other.get("link") or "").strip()
        if title and link:
            lines.append(f"Also reported by {other.get('outlet', 'another newsroom')}: {title}")
            lines.append(link)
    return lines


def _news_texts(stories: list[dict], lead: bool = True) -> list[str]:
    """Hook → từng câu tóm tắt của báo → ghi nguồn → đóng vòng. Chỉ dùng chữ của báo."""
    story = stories[0]
    outlet = story.get("outlet") or "the newsroom"
    texts = [_hook_line(stories)]
    beats = story.get("fact_beats")
    if beats is None:
        beats = _fact_beats(story)
        story["fact_beats"] = beats
    if beats:
        first = beats[0]
        if first.lower().startswith("according to "):
            texts.append(first)
        else:
            texts.append(f"According to {outlet}: {first}")
        texts.extend(beats[1:])
    else:
        texts.append(_why_line(story))
    body = " ".join(part for part in (_cite_spoken(story), _also_spoken(story)) if part)
    texts.append(body)
    close = (
        "Subscribe for tomorrow's top U.S. story. Not advice about your vote or your money."
        if lead
        else "Subscribe for more top U.S. stories. Not advice about your vote or your money."
    )
    texts.append(close)
    return texts


def _beat_board(text: str, story: dict, index: int, last: int) -> str:
    if index == 0:
        return _ahead_words(_display_title(story), 12).upper()
    if index == last:
        return ""
    if text.lower().startswith("that is "):
        return (story.get("outlet") or "SOURCE").upper()
    clean = re.sub(r"^According to [^:]+:\s*", "", text)
    clean = re.sub(r"^[A-Za-z0-9 .'-]+ reported:\s*", "", clean).strip()
    scene = _scene_text_for(text, story, index, last)
    clause = scene
    lead_place = _named_place(story.get("title") or "")
    for part in re.split(r"\s+[—–-]\s+|;\s+|,\s+and\s+", scene):
        if lead_place and _covers_place(part, lead_place) and _mentions(part, ACTION_WORDS):
            clause = part
            break
    phrase = (clause or clean or _display_title(story)).strip()
    protected = re.sub(r"\b(Mr|Mrs|Ms|Dr)\.", r"\1<dot>", phrase)
    first = re.split(r"(?<=[.!?])\s+", protected)[0].replace("<dot>", ".")
    if _beat_kind(scene) == "map":
        return _ahead_words(first, 8).rstrip(" ,;:").upper()
    return _fit_board(first)


def _fit_board(text: str) -> str:
    """Giữ cụm chữ đủ dài để đọc, nhưng không để khung chữ bị cắt bằng dấu …."""
    words = text.rstrip(".").split()
    width = TOP_ZONE[2] - TOP_ZONE[0] - 44

    def fits(phrase: str) -> bool:
        layout = Layout()
        fit(phrase.upper(), "black", 92, 56, width, 5, stroke=5, layout=layout)
        return bool(phrase) and not layout.warnings

    comma = text.find(",")
    if comma > 0:
        clause = text[:comma].strip()
        if len(clause.split()) >= 6 and fits(clause):
            return clause.upper()
    full = _ahead_words(" ".join(words), len(words)).rstrip(" ,;:")
    if fits(full):
        return full.upper()
    for limit in range(min(16, len(words)), 3, -1):
        phrase = _ahead_words(" ".join(words[:limit]), limit).rstrip(" ,;:")
        if fits(phrase):
            return phrase.upper()
    return _ahead_words(text, 6).rstrip(" ,;:").upper()


def _scene_text_for(text: str, story: dict, index: int, last: int) -> str:
    if index == 0:
        return story.get("title") or text
    if index >= last - 1:
        return story.get("title") or text
    clean = re.sub(r"^According to [^:]+:\s*", "", text)
    clean = re.sub(r"^[A-Za-z0-9 .'-]+ reported:\s*", "", clean).strip()
    return clean or text


def build_news(when: datetime, folder: Path, stories: list[dict] | None = None, stem: str = "short-tin", lead: bool = True) -> dict:
    work = folder / "anh"
    work.mkdir(parents=True, exist_ok=True)
    if stories is None:
        stories, _ready = news_parts(when, folder, limit=1)
    if len(stories) < 1:
        raise RuntimeError("không có bài tin nào kèm ảnh")
    story = stories[0]
    if story.get("fact_beats") is None:
        story["fact_beats"] = _fact_beats(story)
    while True:
        texts = _news_texts(stories, lead=lead)
        parts = speak(texts, work, stem)
        seconds = sum(part["seconds"] for part in parts) + GAP * (len(parts) - 1) + TAIL
        if seconds <= MAX_SECONDS:
            break
        beats = story.get("fact_beats") or []
        if len(beats) > 1:
            drop = min(range(1, len(beats)), key=lambda index: _fact_rank(beats[index], story))
            story["fact_beats"] = [beat for index, beat in enumerate(beats) if index != drop]
            story["brief"] = " ".join(story["fact_beats"])
            continue
        if beats:
            words = beats[0].split()
            if len(words) > 8:
                story["fact_beats"] = [" ".join(words[: max(8, len(words) - 8)]).rstrip(",;") + "."]
                story["brief"] = story["fact_beats"][0]
                continue
        raise RuntimeError(f"Short tin vẫn dài {seconds:.1f}s sau khi rút gọn")
    audio = work / f"{stem}.wav"
    spans = join_audio(parts, audio)
    seconds = spans[-1][1]
    chunks = caption_chunks(parts, spans)
    last = len(texts) - 1
    boards = [_beat_board(text, story, index, last) for index, text in enumerate(texts)]
    scene_paths = []
    photos = []
    for index, text in enumerate(texts):
        scene_text = _scene_text_for(text, story, index, last)
        path = _generate_scene(story, work, f"{stem}-beat{index}", scene_text=scene_text)
        scene_paths.append(path)
        photos.append(Photo(path))
    layout = Layout()
    day = f"{when.strftime('%b').upper()} {when.day}"
    head = font("bold", 34)

    def frames():
        previous = None
        last_scene = -1
        for number in range(int(math.ceil(seconds * FPS))):
            second = number / FPS
            scene = next(index for index, span in enumerate(spans) if second < span[1] or index == len(spans) - 1)
            start, end = spans[scene]
            share = (second - start) / max(0.01, end - start)
            photo = photos[min(scene, len(photos) - 1)]
            if scene == last:
                canvas = ImageEnhance.Brightness(photo.backdrop).enhance(0.7)
                draw = ImageDraw.Draw(canvas, "RGBA")
                pill(draw, f"U.S. NEWS · {day}", head, TOP_ZONE[0], 240, RED, WHITE, layout, "header")
                face, lines = fit("Today's top U.S. story" if lead else "The next U.S. story", "black", 96, 64, TOP_ZONE[2] - TOP_ZONE[0], 2, layout=layout)
                y = block(draw, lines, face, TOP_ZONE[0], 400, layout, "end-title", stroke=4)
                face, lines = fit("Sources: " + story["outlet"], "bold", 40, 30, TOP_ZONE[2] - TOP_ZONE[0], 2, layout=layout)
                y = block(draw, lines, face, TOP_ZONE[0], y + 30, layout, "end-sources", fill=GREY)
                face, lines = fit("Subscribe for tomorrow's top story", "black", 60, 44, LOW_ZONE[2] - LOW_ZONE[0], 2, layout=layout)
                block(draw, lines, face, LOW_ZONE[0], 900, layout, "end-follow", fill=YELLOW, stroke=4)
            else:
                canvas = photo.frame(share, bool(scene % 2))
                draw = ImageDraw.Draw(canvas, "RGBA")
                pill(draw, f"U.S. NEWS · {day}", head, TOP_ZONE[0], 240, RED, WHITE, layout, "header")
                pill(draw, "TOP STORY" if lead else "NEXT STORY", head, 0, 240, GOLD if scene == 0 else (0, 0, 0, 170), NAVY if scene == 0 else WHITE, layout, "badge", right=TOP_ZONE[2])
                board = boards[scene]
                map_beat = _beat_kind(_scene_text_for(texts[scene], story, scene, last)) == "map"
                face, lines = fit(board, "black", 92, 56, TOP_ZONE[2] - TOP_ZONE[0] - 44, 4 if map_beat else 5, stroke=5, layout=layout)
                plate_h = len(lines) * (face.size + 14) + 34
                draw.rounded_rectangle((TOP_ZONE[0] - 12, 344, TOP_ZONE[2] + 12, min(1100, 344 + plate_h)), radius=22, fill=(10, 16, 30, 168))
                draw.rectangle((TOP_ZONE[0] - 12, 356, TOP_ZONE[0], min(1088, 344 + plate_h - 12)), fill=RED if scene == 0 else GOLD)
                block(draw, lines, face, TOP_ZONE[0] + 16, 360, layout, "hook-board", fill=YELLOW if scene == 0 else WHITE, stroke=5)
                face, lines = fit(f"SOURCE: {story['outlet'].upper()}  ·  ART: CHANNEL", "bold", 34, 26, LOW_ZONE[2] - LOW_ZONE[0], 1, layout=layout)
                block(draw, lines, face, LOW_ZONE[0], 1162 if map_beat else 1138, layout, "credit", fill=GREY, stroke=3)
            draw_caption(draw, chunks, second, layout)
            progress(draw, second, seconds)
            if scene != last_scene:
                last_scene = scene
                fade_from = previous if scene else None
            if fade_from is not None and second - start < FADE:
                canvas = Image.blend(fade_from, canvas, _ease((second - start) / FADE))
            else:
                previous = canvas
            yield canvas

    dest = folder / f"{stem}.mp4"
    encode(frames(), audio, dest, seconds)
    marks = [(start + end) / 2 for start, end in spans]
    contact_sheet(dest, folder / f"xem-{stem}.jpg", seconds, marks)
    layout.dump(
        folder / f"{stem}.layout.json",
        {
            "seconds": seconds,
            "scenes": [
                {
                    "outlet": story["outlet"],
                    "full_screen": photo.full,
                    "low_res": photo.low_res,
                    "headline": story["headline"],
                    "file": path.name,
                    "digest": hashlib.sha1(path.read_bytes()).hexdigest()[:12],
                    "beat": texts[index],
                }
                for index, (photo, path) in enumerate(zip(photos, scene_paths))
            ],
        },
    )
    (folder / f"{stem}.txt").write_text("\n\n".join(_news_texts(stories, lead=lead)) + "\n", encoding="utf-8")
    return {"file": dest, "seconds": seconds, "stories": stories}


# ---------- tiền ----------

def _split_sentences(text: str) -> list[str]:
    pieces = re.split(r"(?<=[.!?])\s+(?=[A-Z])", " ".join(text.split()))
    return [piece.strip() for piece in pieces if piece.strip()]


def money_texts(item: dict) -> list[str]:
    """Proof-first hook → re-hook → số/lý do → chỗ ví dụ không áp dụng → việc tuần này → disclaimer."""
    lines = [line.strip() for line in item["spoken"].splitlines() if line.strip()]
    fact = lines[0].replace("Here is the number you control.", "").replace("Here is the number.", "").strip()
    fails = next((line for line in lines if re.search(r"\b(fails|breaks)\b", line)), "")
    week = next((line for line in lines if line.startswith("This week")), "")
    number = item["number"]
    facts = _split_sentences(fact)
    # Ưu tiên câu hook trong lịch 30 ngày (tò mò / hậu quả). Fallback: proof-first với số.
    hook = (item.get("hook") or "").strip()
    if not hook:
        hook = f"If you keep one money number this week, make it {number}."
    elif not hook.endswith(("?", ".", "!")):
        hook += "?"
    rehook = facts[0] if facts else f"Here is what {number} actually means."
    texts = [hook, rehook]
    if len(facts) > 1:
        texts.append(facts[1])
    generic = ("this video is", "the source for the rule", "this is not personal financial advice")
    extra = [
        line for line in lines[1:]
        if line not in (fails, week) and not line.lower().startswith(generic) and not line.startswith("This week")
    ]
    if extra and sum(len(text.split()) for text in texts) < 45:
        texts.append(_split_sentences(extra[0])[0])
    if fails:
        texts.append(_split_sentences(fails)[0])
    if week:
        texts.append(_split_sentences(week)[0])
    texts.append("This is not personal financial advice.")
    return texts


FIGURE = re.compile(r"(\$?\d[\d,]*(?:\.\d+)?)(\s*(?:dollars|percent|%))?", re.I)


def _figure(sentence: str, main: str) -> str:
    best = ""
    for number, unit in FIGURE.findall(sentence):
        number = number.rstrip(",")
        if not unit and "$" not in number:
            continue
        unit = (unit or "").strip().lower()
        if unit in ("percent", "%"):
            text = f"{number}%"
        elif unit == "dollars" or number.startswith("$"):
            text = number if number.startswith("$") else f"${number}"
        else:
            text = number
        if text.replace(",", "") != main.replace(",", ""):
            return text
        best = best or text
    return best


ICON_RULES = (
    ("shield", ("not personal financial advice",)),
    ("check", ("this week",)),
    ("warn", ("fails", "breaks", "do not")),
    ("house", ("rent", "mortgage", "home", "house", "down payment", "closing", "lease", "loan")),
    ("card", ("card", "apr", "interest")),
    ("receipt", ("grocer", "bill", "receipt", "utilities", "paycheck")),
    ("jar", ("save", "saving", "emergency", "deposit")),
    ("chart", ("grow", "invest", "index", "market", "return", "fund")),
    ("bank", ("irs", "tax", "limit", "401", "ira", "fica", "social security")),
    ("calendar", ("month", "year", "week", "twelve")),
)
ICON_LABEL = {
    "shield": "NOT ADVICE",
    "check": "THIS WEEK",
    "warn": "WHERE IT FAILS",
    "card": "CREDIT CARD",
    "house": "HOUSING",
    "receipt": "BILLS",
    "jar": "SAVINGS",
    "chart": "GROWTH",
    "bank": "THE RULE",
    "calendar": "THE MATH",
    "coins": "THE NUMBER",
}


def _icon_for(sentence: str) -> str:
    lower = sentence.lower()
    for name, words in ICON_RULES:
        if any(word in lower for word in words):
            return name
    return "coins"


def icon(name: str, size: int = 220) -> Image.Image:
    scale = 4
    big = size * scale
    image = Image.new("RGBA", (big, big), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    u = big / 100
    line = int(5 * u)
    if name == "card":
        draw.rounded_rectangle((8 * u, 24 * u, 92 * u, 78 * u), radius=8 * u, fill=(46, 110, 220))
        draw.rectangle((8 * u, 34 * u, 92 * u, 44 * u), fill=INK)
        draw.rounded_rectangle((16 * u, 54 * u, 34 * u, 66 * u), radius=2 * u, fill=GOLD)
        draw.rectangle((44 * u, 60 * u, 82 * u, 64 * u), fill=WHITE)
    elif name == "house":
        draw.polygon([(50 * u, 10 * u), (92 * u, 46 * u), (8 * u, 46 * u)], fill=(232, 72, 60))
        draw.rectangle((18 * u, 44 * u, 82 * u, 88 * u), fill=WHITE)
        draw.rectangle((42 * u, 60 * u, 58 * u, 88 * u), fill=(120, 76, 40))
        draw.rectangle((24 * u, 52 * u, 36 * u, 64 * u), fill=(120, 190, 255))
        draw.rectangle((64 * u, 52 * u, 76 * u, 64 * u), fill=(120, 190, 255))
    elif name == "receipt":
        points = [(20 * u, 8 * u), (80 * u, 8 * u), (80 * u, 92 * u)]
        for step in range(6):
            points.append((80 * u - step * 10 * u - 5 * u, (86 if step % 2 == 0 else 92) * u))
        points.append((20 * u, 92 * u))
        draw.polygon(points, fill=WHITE)
        for row in range(5):
            draw.rectangle((30 * u, (22 + row * 12) * u, (70 if row < 4 else 52) * u, (26 + row * 12) * u), fill=(90, 90, 100))
        draw.rectangle((56 * u, 70 * u, 72 * u, 76 * u), fill=RED)
    elif name == "jar":
        draw.rounded_rectangle((20 * u, 26 * u, 80 * u, 92 * u), radius=14 * u, fill=(170, 220, 255, 200), outline=WHITE, width=line)
        draw.rectangle((28 * u, 14 * u, 72 * u, 26 * u), fill=(200, 200, 210))
        for row, x in ((0, 34), (0, 54), (1, 44), (2, 34), (2, 56)):
            y = 78 - row * 12
            draw.ellipse((x * u, (y - 5) * u, (x + 16) * u, (y + 5) * u), fill=GOLD, outline=(170, 120, 10), width=int(2 * u))
    elif name == "chart":
        draw.line((10 * u, 90 * u, 90 * u, 90 * u), fill=WHITE, width=line)
        for index, height in enumerate((24, 40, 34, 58, 76)):
            x = 16 + index * 15
            draw.rectangle((x * u, (88 - height) * u, (x + 10) * u, 88 * u), fill=(60, 200, 120))
        draw.line([(18 * u, 60 * u), (38 * u, 46 * u), (52 * u, 52 * u), (70 * u, 30 * u), (88 * u, 12 * u)], fill=GOLD, width=line)
        draw.polygon([(88 * u, 8 * u), (90 * u, 22 * u), (77 * u, 14 * u)], fill=GOLD)
    elif name == "bank":
        draw.polygon([(50 * u, 8 * u), (94 * u, 30 * u), (6 * u, 30 * u)], fill=WHITE)
        for x in (16, 36, 56, 76):
            draw.rectangle((x * u, 36 * u, (x + 8) * u, 76 * u), fill=WHITE)
        draw.rectangle((8 * u, 80 * u, 92 * u, 90 * u), fill=WHITE)
        draw.text((38 * u, 14 * u), "$", font=font("black", int(14 * u)), fill=NAVY)
    elif name == "calendar":
        draw.rounded_rectangle((10 * u, 16 * u, 90 * u, 90 * u), radius=8 * u, fill=WHITE)
        draw.rounded_rectangle((10 * u, 16 * u, 90 * u, 36 * u), radius=8 * u, fill=RED)
        draw.rectangle((10 * u, 28 * u, 90 * u, 36 * u), fill=RED)
        for row in range(3):
            for col in range(4):
                draw.rectangle(((18 + col * 18) * u, (44 + row * 14) * u, (28 + col * 18) * u, (52 + row * 14) * u), fill=(150, 150, 160))
        draw.rectangle((54 * u, 72 * u, 64 * u, 80 * u), fill=GOLD)
    elif name == "warn":
        draw.polygon([(50 * u, 8 * u), (94 * u, 88 * u), (6 * u, 88 * u)], fill=GOLD)
        draw.rectangle((45 * u, 34 * u, 55 * u, 64 * u), fill=INK)
        draw.ellipse((44 * u, 70 * u, 56 * u, 82 * u), fill=INK)
    elif name == "check":
        draw.rounded_rectangle((10 * u, 10 * u, 90 * u, 90 * u), radius=14 * u, fill=(40, 180, 100))
        draw.line([(26 * u, 52 * u), (44 * u, 70 * u), (76 * u, 32 * u)], fill=WHITE, width=int(10 * u), joint="curve")
    elif name == "shield":
        draw.polygon([(50 * u, 6 * u), (88 * u, 20 * u), (82 * u, 62 * u), (50 * u, 94 * u), (18 * u, 62 * u), (12 * u, 20 * u)], fill=(90, 140, 230))
        draw.text((36 * u, 26 * u), "i", font=font("black", int(44 * u)), fill=WHITE)
    else:
        for x, y in ((14, 52), (40, 40), (60, 58)):
            draw.ellipse((x * u, y * u, (x + 30) * u, (y + 30) * u), fill=GOLD, outline=(170, 120, 10), width=int(3 * u))
            draw.text(((x + 9) * u, (y + 2) * u), "$", font=font("black", int(22 * u)), fill=(150, 100, 0))
    return image.resize((size, size), Image.LANCZOS)


def _money_background() -> Image.Image:
    top, bottom = (16, 34, 74), (6, 14, 34)
    column = Image.new("RGB", (1, H))
    for row in range(H):
        share = row / (H - 1)
        column.putpixel((0, row), tuple(int(top[i] + (bottom[i] - top[i]) * share) for i in range(3)))
    canvas = column.resize((W, H))
    draw = ImageDraw.Draw(canvas, "RGBA")
    for x in range(0, W, 90):
        draw.line((x, 0, x, H), fill=(255, 255, 255, 10), width=2)
    for y in range(0, H, 90):
        draw.line((0, y, W, y), fill=(255, 255, 255, 10), width=2)
    return canvas


def _count_up(number: str, share: float) -> str:
    if "/" in number or not re.search(r"\d", number):
        return number
    match = re.search(r"\d[\d,]*(?:\.\d+)?", number)
    raw = match.group(0)
    value = float(raw.replace(",", ""))
    decimals = len(raw.split(".")[1]) if "." in raw else 0
    shown = value * _ease(share)
    text = f"{shown:,.{decimals}f}" if "," in raw else f"{shown:.{decimals}f}"
    return number[: match.start()] + text + number[match.end():]


def build_money(when: datetime, folder: Path) -> dict:
    run = _load("run")
    work = folder / "anh"
    work.mkdir(parents=True, exist_ok=True)
    item = run.finance_one(when)
    texts = money_texts(item)
    while True:
        parts = speak(texts, work, "tien")
        seconds = sum(part["seconds"] for part in parts) + GAP * (len(parts) - 1) + TAIL
        if seconds <= MAX_SECONDS or len(texts) <= 3:
            break
        drop = next((index for index, text in enumerate(texts) if re.search(r"\b(fails|breaks)\b", text)), 1)
        texts.pop(drop)
    if seconds > MAX_SECONDS:
        raise RuntimeError(f"bài tiền dài {seconds:.1f}s")
    audio = work / "tien.wav"
    spans = join_audio(parts, audio)
    seconds = spans[-1][1]
    chunks = caption_chunks(parts, spans)
    layout = Layout()
    background = _money_background()
    main = item["number"]
    icons = [_icon_for(text) for text in texts]
    figures = [_figure(text, main) for text in texts]
    art = {name: icon(name) for name in set(icons)}
    day = f"{when.strftime('%b').upper()} {when.day}"
    head = font("bold", 34)
    title = item["title"]
    banner = (item.get("banner") or "").strip() or title.upper()
    source = re.split(r"[.,;]", item["source"])[0].strip()
    number_width = TOP_ZONE[2] - TOP_ZONE[0]
    number_face, _ = fit(main, "black", 200, 90, number_width, 1, stroke=6, layout=layout)
    banner_face, banner_lines = fit(banner, "black", 48, 32, number_width, 2, stroke=3, layout=layout)
    title_face, title_lines = fit(title, "bold", 44, 32, number_width, 2, layout=layout)
    source_face, source_lines = fit(f"Source: {source}", "text", 34, 26, number_width, 1, layout=layout)

    def frames():
        previous = None
        last_scene = -1
        for number in range(int(math.ceil(seconds * FPS))):
            second = number / FPS
            scene = next(index for index, span in enumerate(spans) if second < span[1] or index == len(spans) - 1)
            start, end = spans[scene]
            local = second - start
            canvas = background.copy()
            draw = ImageDraw.Draw(canvas, "RGBA")
            pill(draw, f"MONEY MATH · {day}", head, TOP_ZONE[0], 240, GOLD, NAVY, layout, "header")
            pill(draw, f"{scene + 1}/{len(texts)}", head, 0, 240, (255, 255, 255, 40), WHITE, layout, "counter", right=TOP_ZONE[2])
            shown = _count_up(main, second / 0.9) if second < 0.9 else main
            y = block(draw, [shown], number_face, TOP_ZONE[0], 310, layout, "number", fill=GOLD, stroke=6, stroke_fill=(60, 40, 0))
            y = block(draw, banner_lines, banner_face, TOP_ZONE[0], y + 8, layout, "banner", fill=YELLOW, stroke=3)
            y = block(draw, title_lines, title_face, TOP_ZONE[0], y + 10, layout, "title")
            block(draw, source_lines, source_face, TOP_ZONE[0], y + 8, layout, "source", fill=GREY)
            panel = (LOW_ZONE[0], 880, LOW_ZONE[2], 1160)
            draw.rounded_rectangle(panel, radius=28, fill=(255, 255, 255, 26), outline=(255, 255, 255, 60), width=2)
            pop = 0.7 + 0.3 * _ease(local / 0.25)
            bob = math.sin(second * 2.2) * 6
            glyph = art[icons[scene]]
            size = int(glyph.width * pop)
            glyph_now = glyph.resize((size, size), Image.BILINEAR)
            canvas.paste(glyph_now, (int(panel[0] + 30 + (220 - size) / 2), int(panel[1] + 30 + (220 - size) / 2 + bob)), glyph_now)
            text_left = panel[0] + 280
            text_width = panel[2] - 24 - text_left
            slide = (1 - _ease(local / 0.3)) * 60
            label = ICON_LABEL[icons[scene]]
            label_face, label_lines = fit(label, "bold", 40, 28, text_width, 1, layout=layout)
            block(draw, label_lines, label_face, text_left + slide, panel[1] + 50, layout, "label", fill=GREY)
            if figures[scene]:
                fig_face, fig_lines = fit(figures[scene], "black", 104, 56, text_width, 1, stroke=4, layout=layout)
                block(draw, fig_lines, fig_face, text_left + slide, panel[1] + 110, layout, "figure", fill=YELLOW, stroke=4)
            draw_caption(draw, chunks, second, layout)
            progress(draw, second, seconds)
            if scene != last_scene:
                last_scene = scene
                fade_from = previous if scene else None
            if fade_from is not None and local < FADE:
                canvas = Image.blend(fade_from, canvas, _ease(local / FADE))
            else:
                previous = canvas
            yield canvas

    dest = folder / "short-tien.mp4"
    encode(frames(), audio, dest, seconds)
    marks = [(start + end) / 2 for start, end in spans]
    contact_sheet(dest, folder / "xem-short-tien.jpg", seconds, marks)
    layout.dump(
        folder / "short-tien.layout.json",
        {"seconds": seconds, "scenes": [{"icon": name, "figure": figure, "text": text} for name, figure, text in zip(icons, figures, texts)]},
    )
    (folder / "short-tien.txt").write_text("\n\n".join(texts) + "\n", encoding="utf-8")
    return {"file": dest, "seconds": seconds, "item": item, "texts": texts}


# ---------- tiêu đề và lịch ----------

def write_posts(folder: Path, when: datetime, news: dict | None, money: dict | None, news2: dict | None = None) -> None:
    job = _load("job")
    lich = _load("lich")
    times = lich.public_times(when)
    items = []
    blocks = [
        f"Ngày New York: {when.strftime('%Y-%m-%d')}",
        "Mỗi ngày 2 Short tin Mỹ, mỗi Short một câu chuyện. Chủ nhật thêm video tổng kết tuần dài hơn 9 phút. Đăng công khai ngay.",
        "",
    ]
    if news:
        lead = news["stories"][0]["headline"]
        title = job._title(lead, when, 100)
        lines = [
            lead,
            "",
            "One U.S. story. Sourced from the newsroom named below.",
            "",
            "In this Short:",
        ]
        lines += _cite_description(news["stories"][0])
        lines += [
            "",
            "Headlines and summaries belong to the newsrooms named in the video. On-screen pictures are original channel graphics.",
            "This is not advice about your vote or your money.",
            "",
            job._tags(" ".join(story["title"] for story in news["stories"]), "news") + " #Shorts",
        ]
        description = "\n".join(lines)
        items.append({"file": str(news["file"]), "title": title, "description": description, "publish_at": times["short-tin"].isoformat(), "category": "25"})
        blocks += ["===== SHORT TIN =====", f"File: {news['file']}", f"Giờ công khai: {times['short-tin'].strftime('%Y-%m-%d %H:%M %Z')}", f"Dài {news['seconds']:.1f}s", title, "", description, ""]
    if news2:
        lead = news2["stories"][0]["headline"]
        title = job._title(lead, when, 100)
        lines = [
            lead,
            "",
            "One U.S. story. Sourced from the newsroom named below.",
            "",
            "In this Short:",
            *_cite_description(news2["stories"][0]),
            "",
            "Headlines and summaries belong to the newsrooms named in the video. On-screen pictures are original channel graphics.",
            "This is not advice about your vote or your money.",
            "",
            job._tags(news2["stories"][0]["title"], "news") + " #Shorts",
        ]
        description = "\n".join(lines)
        items.append({"file": str(news2["file"]), "title": title, "description": description, "publish_at": times["short-tin-2"].isoformat(), "category": "25"})
        blocks += ["===== SHORT TIN 2 =====", f"File: {news2['file']}", f"Giờ công khai: {times['short-tin-2'].strftime('%Y-%m-%d %H:%M %Z')}", f"Dài {news2['seconds']:.1f}s", title, "", description, ""]
    if money:
        item = money["item"]
        title = job._title(item["title"], when, 92) + " #Shorts"
        lines = [
            money["texts"][0],
            "",
            f"Source: {item['source']}",
            "",
            "This is not personal financial advice.",
            "",
            job._tags(item["title"] + " " + " ".join(money["texts"]), "finance") + " #Shorts",
        ]
        description = "\n".join(lines)
        items.append({"file": str(money["file"]), "title": title, "description": description, "publish_at": times["short-tien"].isoformat(), "category": "27"})
        blocks += ["===== SHORT TIỀN =====", f"File: {money['file']}", f"Giờ công khai: {times['short-tien'].strftime('%Y-%m-%d %H:%M %Z')}", f"Dài {money['seconds']:.1f}s", title, "", description, ""]
    manifest = folder / "lich.json"
    if manifest.exists():
        rebuilt = {Path(item["file"]).name for item in items}
        kept = [
            item for item in json.loads(manifest.read_text(encoding="utf-8"))
            if Path(item["file"]).name not in rebuilt
            and Path(item["file"]).name not in {"short-tien.mp4", "short-tin-2.mp4"}
            and Path(item["file"]).exists()
        ]
        items = sorted(kept + items, key=lambda item: item["publish_at"])
    manifest.write_text(json.dumps(items, ensure_ascii=False, indent=2), encoding="utf-8")
    (folder / "youtube.txt").write_text("\n".join(blocks), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--day", default=os.environ.get("US_DAILY_DAY", ""))
    parser.add_argument("--only", choices=("tin", "tien"), default="")
    args = parser.parse_args()
    when = datetime.now(NY)
    if args.day:
        when = datetime.strptime(args.day, "%Y-%m-%d").replace(tzinfo=NY, hour=6)
    folder = OUT / when.strftime("%Y-%m-%d")
    folder.mkdir(parents=True, exist_ok=True)
    news = news2 = money = None
    failed = 0
    if args.only in ("", "tin"):
        try:
            ranked, _ready = news_parts(when, folder, limit=2)
            news = build_news(when, folder, stories=ranked[:1], stem="short-tin", lead=True)
            print(f"Short tin: {news['file']} ({news['seconds']:.1f}s)")
            if len(ranked) > 1:
                news2 = build_news(when, folder, stories=ranked[1:2], stem="short-tin-2", lead=False)
                print(f"Short tin 2: {news2['file']} ({news2['seconds']:.1f}s)")
            else:
                for leftover in folder.glob("short-tin-2.*"):
                    leftover.unlink()
            notes = []
            for story in ranked[:2]:
                notes.append({
                    "title": story.get("title"),
                    "summary": story.get("summary"),
                    "link": story.get("link"),
                    "outlet": story.get("outlet"),
                    "author": story.get("author"),
                    "fact_beats": story.get("fact_beats") or [],
                    "day": when.strftime("%Y-%m-%d"),
                })
            (folder / "tin-tuan.json").write_text(json.dumps(notes, ensure_ascii=False, indent=2), encoding="utf-8")
        except Exception as exc:
            failed += 1
            print(f"Chưa dựng được Short tin: {exc}")
    if args.only == "tien":
        try:
            money = build_money(when, folder)
            print(f"Short tiền: {money['file']} ({money['seconds']:.1f}s)")
        except Exception as exc:
            failed += 1
            print(f"Chưa dựng được Short tiền: {exc}")
    write_posts(folder, when, news, money, news2)
    print(folder / "lich.json")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
