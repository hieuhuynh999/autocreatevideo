"""Dựng video dài 1280x720 và Short 1080x1920 cho kênh Hiếu Huỳnh Trọng.

Lấy lại cách làm của pipeline cũ: edge-tts, chữ chạy theo từng từ,
chuẩn độ to EBU R128, kiểm tra vùng an toàn. Nội dung là bài IoT tiếng Việt.

    python kenh-hieu/lam_video.py
"""

from __future__ import annotations

import asyncio
import json
import os
import re
import subprocess
import sys
import wave
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
import noi_dung

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "output" / "kenh-hieu"
VN = ZoneInfo("Asia/Ho_Chi_Minh")
VOICE = "vi-VN-NamMinhNeural"
FPS = 30
GAP = 0.18
TAIL = 0.55

BG = (8, 22, 28)
PANEL = (14, 42, 48)
TEAL = (46, 196, 182)
AMBER = (255, 196, 72)
WHITE = (245, 248, 247)
MUTED = (176, 196, 194)
INK = (6, 12, 14)
CODE_BG = (6, 16, 20)

FONT_DIR = Path("/usr/share/fonts/truetype/dejavu")
_fonts: dict[tuple[str, int], ImageFont.FreeTypeFont] = {}


def font(kind: str, size: int) -> ImageFont.FreeTypeFont:
    key = (kind, size)
    if key not in _fonts:
        name = "DejaVuSans-Bold.ttf" if kind == "bold" else "DejaVuSansMono.ttf" if kind == "mono" else "DejaVuSans.ttf"
        path = FONT_DIR / name
        _fonts[key] = ImageFont.truetype(str(path), size) if path.exists() else ImageFont.load_default(size)
    return _fonts[key]


def _ffmpeg() -> str:
    import imageio_ffmpeg

    return imageio_ffmpeg.get_ffmpeg_exe()


class Layout:
    def __init__(self, shape: tuple[int, int], safe: tuple[int, int, int, int], caption_min: int) -> None:
        self.shape = shape
        self.safe = safe
        self.caption_min = caption_min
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

    def dump(self, path: Path) -> None:
        path.write_text(
            json.dumps(
                {
                    "shape": list(self.shape),
                    "safe": list(self.safe),
                    "caption_min": self.caption_min,
                    "elements": list(self.items.values()),
                    "warnings": self.warnings,
                },
                ensure_ascii=False,
                indent=2,
            ),
            encoding="utf-8",
        )


def _fit_token(word: str, face: ImageFont.FreeTypeFont, width: int) -> list[str]:
    if face.getlength(word) <= width:
        return [word]
    parts: list[str] = []
    current = ""
    for char in word:
        trial = current + char
        if current and face.getlength(trial) > width:
            parts.append(current)
            current = char
        else:
            current = trial
    if current:
        parts.append(current)
    return parts or [word]


def wrap(text: str, face: ImageFont.FreeTypeFont, width: int) -> list[str]:
    words = text.split()
    lines: list[str] = []
    current = ""
    for word in words:
        pieces = _fit_token(word, face, width)
        for piece in pieces:
            trial = piece if not current else current + " " + piece
            if face.getlength(trial) <= width:
                current = trial
            else:
                if current:
                    lines.append(current)
                current = piece
    if current:
        lines.append(current)
    return lines or [text]


def draw_text(draw: ImageDraw.ImageDraw, xy, text: str, face, fill, layout: Layout, kind: str) -> tuple[int, int, int, int]:
    box = draw.textbbox(xy, text, font=face)
    draw.text(xy, text, font=face, fill=fill)
    layout.add(kind, text, face.size, box)
    return box


async def _speak_timed(text: str, dest: Path) -> list[tuple[float, float, str]]:
    import edge_tts

    last_error: Exception | None = None
    for attempt in range(7):
        voice = edge_tts.Communicate(text, VOICE, rate="-4%", boundary="WordBoundary")
        audio = bytearray()
        words: list[tuple[float, float, str]] = []
        try:
            async for chunk in voice.stream():
                if chunk["type"] == "audio":
                    audio.extend(chunk["data"])
                elif chunk["type"] == "WordBoundary":
                    start = chunk["offset"] / 10_000_000
                    end = start + chunk["duration"] / 10_000_000
                    token = str(chunk["text"]).strip()
                    if token:
                        words.append((start, end, token))
        except Exception as exc:
            last_error = exc
            await asyncio.sleep(8 * (attempt + 1))
            continue
        if audio and words:
            dest.write_bytes(bytes(audio))
            return words
        last_error = RuntimeError("no audio")
        await asyncio.sleep(8 * (attempt + 1))
    raise RuntimeError("không nhận được giọng đọc") from last_error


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
    async def voices() -> list[list[tuple[float, float, str]]]:
        timed = []
        for index, text in enumerate(texts):
            timed.append(await _speak_timed(text, folder / f"{stem}-{index:02d}.mp3"))
        return timed

    words = asyncio.run(voices())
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


def caption_chunks(parts: list[dict], spans: list[tuple[float, float]]) -> list[dict]:
    chunks: list[dict] = []
    for part, (start, _end) in zip(parts, spans):
        current: list[tuple[float, float, str]] = []
        for word_start, word_end, token in part["words"]:
            word = (start + word_start, start + word_end, token)
            if current:
                text = " ".join(item[2] for item in current + [word])
                gap = word[0] - current[-1][1]
                pause = gap > 0.35 or re.search(r"[.!?,;:]$", current[-1][2])
                if len(current) >= 5 or len(text) > 28 or pause:
                    chunks.append({"words": current})
                    current = []
            current.append(word)
        if current:
            chunks.append({"words": current})
    for chunk in chunks:
        chunk["start"] = chunk["words"][0][0]
        chunk["end"] = chunk["words"][-1][1] + 0.08
        chunk["text"] = " ".join(item[2] for item in chunk["words"])
    return chunks


def _active_beat(spans: list[tuple[float, float]], second: float) -> int:
    for index, (start, end) in enumerate(spans):
        if start <= second < end:
            return index
    return len(spans) - 1


def _caption(draw, chunks: list[dict], second: float, box, layout: Layout, max_size: int, min_size: int) -> None:
    active = next((chunk for chunk in chunks if chunk["start"] <= second < chunk["end"]), None)
    if active is None:
        return
    width = box[2] - box[0]
    face = font("bold", max_size)
    lines = wrap(active["text"], face, width)
    size = max_size
    while (len(lines) > 2 or any(face.getlength(line) > width for line in lines)) and size > min_size:
        size -= 2
        face = font("bold", size)
        lines = wrap(active["text"], face, width)
    if len(lines) > 2 or any(face.getlength(line) > width for line in lines):
        layout.warn(f"chữ chạy quá dài: {active['text']}")
    line_height = int(face.size * 1.18)
    total = line_height * len(lines)
    top = box[1] + max(0, (box[3] - box[1] - total) / 2)
    current = max((index for index, item in enumerate(active["words"]) if item[0] <= second), default=-1)
    position = 0
    for row, line in enumerate(lines):
        tokens = line.split()
        line_width = face.getlength(line)
        x = box[0] + (width - line_width) / 2
        y = top + row * line_height
        for place, token in enumerate(tokens):
            color = AMBER if position == current else WHITE
            position += 1
            prefix = " ".join(tokens[:place]) + (" " if place else "")
            draw.text((x + face.getlength(prefix), y), token, font=face, fill=color, stroke_width=2, stroke_fill=INK)
        layout.add("caption", line, face.size, draw.textbbox((x, y), line, font=face, stroke_width=2))


def draw_long(beat: dict, second: float, total: float, chunks: list[dict], layout: Layout) -> Image.Image:
    image = Image.new("RGB", (1280, 720), BG)
    draw = ImageDraw.Draw(image)
    draw.rectangle((0, 0, 1280, 10), fill=TEAL)
    draw.rounded_rectangle((48, 36, 1232, 500), radius=28, fill=PANEL)
    draw_text(draw, (80, 60), beat["kicker"], font("bold", 28), TEAL, layout, "kicker")
    title_face = font("bold", 52)
    title_lines = wrap(beat["title"], title_face, 1120)
    while title_face.size > 36 and (len(title_lines) > 2 or any(title_face.getlength(line) > 1120 for line in title_lines)):
        title_face = font("bold", title_face.size - 2)
        title_lines = wrap(beat["title"], title_face, 1120)
    y = 110
    for line in title_lines:
        draw_text(draw, (80, y), line, title_face, WHITE, layout, "title")
        y += int(title_face.size * 1.22)
    y += 18
    for index, line in enumerate(beat["lines"], start=1):
        draw.ellipse((84, y + 8, 112, y + 36), fill=TEAL)
        draw_text(draw, (90, y + 8), str(index), font("bold", 20), INK, layout, "step")
        draw_text(draw, (128, y), line, font("bold", 36), WHITE, layout, "body")
        y += 56
    if beat.get("code"):
        draw.rounded_rectangle((80, 392, 1200, 456), radius=16, fill=CODE_BG)
        code_face = font("mono", 28)
        code_lines = wrap(beat["code"], code_face, 1060)
        draw_text(draw, (104, 408), code_lines[0], code_face, AMBER, layout, "code")
    draw_text(draw, (80, 466), beat.get("source") or "Nguồn: tài liệu gốc", font("text", 22), MUTED, layout, "source")
    _caption(draw, chunks, second, (80, 530, 1200, 680), layout, 40, 28)
    done = 48 + int(1184 * min(1.0, second / max(total, 0.1)))
    draw.rounded_rectangle((48, 692, 1232, 704), radius=4, fill=(255, 255, 255, 40))
    draw.rounded_rectangle((48, 692, max(60, done), 704), radius=4, fill=TEAL)
    return image


def draw_short(beat: dict, second: float, total: float, chunks: list[dict], layout: Layout) -> Image.Image:
    image = Image.new("RGB", (1080, 1920), BG)
    draw = ImageDraw.Draw(image)
    draw.rectangle((0, 0, 1080, 16), fill=TEAL)
    draw.rounded_rectangle((60, 250, 1020, 1120), radius=36, fill=PANEL)
    draw_text(draw, (100, 290), beat["kicker"], font("bold", 36), TEAL, layout, "kicker")
    title_face = font("bold", 64)
    title_lines = wrap(beat["title"], title_face, 860)
    while title_face.size > 40 and (len(title_lines) > 3 or any(title_face.getlength(line) > 860 for line in title_lines)):
        title_face = font("bold", title_face.size - 2)
        title_lines = wrap(beat["title"], title_face, 860)
    y = 360
    for line in title_lines:
        draw_text(draw, (100, y), line, title_face, WHITE, layout, "title")
        y += int(title_face.size * 1.22)
    y += 28
    for index, line in enumerate(beat["lines"], start=1):
        draw.rounded_rectangle((100, y, 980, y + 88), radius=18, fill=CODE_BG)
        draw.ellipse((124, y + 26, 164, y + 66), fill=TEAL)
        draw_text(draw, (136, y + 30), str(index), font("bold", 24), INK, layout, "step")
        body_face = font("bold", 36)
        body_lines = wrap(line, body_face, 760)
        draw_text(draw, (188, y + 22), body_lines[0], body_face, WHITE, layout, "body")
        y += 108
    if beat.get("code"):
        draw.rounded_rectangle((100, 980, 980, 1070), radius=18, fill=CODE_BG)
        code_face = font("mono", 32)
        code_lines = wrap(beat["code"], code_face, 820)
        draw_text(draw, (128, 1004), code_lines[0], code_face, AMBER, layout, "code")
    draw_text(draw, (100, 1088), beat.get("source") or "Nguồn: tài liệu gốc", font("text", 28), MUTED, layout, "source")
    _caption(draw, chunks, second, (60, 1190, 900, 1480), layout, 64, 48)
    done = 60 + int(840 * min(1.0, second / max(total, 0.1)))
    draw.rounded_rectangle((60, 1492, 900, 1504), radius=4, fill=(255, 255, 255, 40))
    draw.rounded_rectangle((60, 1492, max(72, done), 1504), radius=4, fill=TEAL)
    return image


def encode(frames, audio: Path, dest: Path, size: tuple[int, int], seconds: float) -> None:
    command = [
        _ffmpeg(), "-y",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{size[0]}x{size[1]}", "-r", str(FPS), "-i", "-",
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


def render(beats: list[dict], folder: Path, stem: str, size: tuple[int, int], safe, caption_min: int, drawer) -> Path:
    texts = [beat["spoken"] for beat in beats]
    parts = speak(texts, folder, stem)
    audio = folder / f"{stem}.wav"
    spans = join_audio(parts, audio)
    chunks = caption_chunks(parts, spans)
    seconds = spans[-1][1]
    layout = Layout(size, safe, caption_min)
    dest = folder / f"{stem}.mp4"

    def frames():
        total_frames = int(round(seconds * FPS))
        for index in range(total_frames):
            second = index / FPS
            beat = beats[_active_beat(spans, second)]
            yield drawer(beat, second, seconds, chunks, layout)

    encode(frames(), audio, dest, size, seconds)
    layout.dump(dest.with_suffix(".layout.json"))
    (folder / f"{stem}.txt").write_text("\n\n".join(texts) + "\n", encoding="utf-8")
    return dest


def contact_sheet(video: Path, dest: Path, marks: list[float]) -> None:
    thumbs = []
    for stamp in marks:
        proc = subprocess.run(
            [_ffmpeg(), "-ss", f"{stamp:.2f}", "-i", str(video), "-frames:v", "1", "-f", "image2pipe", "-vcodec", "png", "-"],
            capture_output=True,
        )
        if proc.stdout:
            from io import BytesIO

            thumbs.append(Image.open(BytesIO(proc.stdout)).convert("RGB"))
    if not thumbs:
        return
    width = 320
    height = int(thumbs[0].height * width / thumbs[0].width)
    sheet = Image.new("RGB", (width * len(thumbs), height), BG)
    for index, thumb in enumerate(thumbs):
        sheet.paste(thumb.resize((width, height)), (index * width, 0))
    sheet.save(dest, quality=88)


def _stamp(beats: list[dict], source: str) -> list[dict]:
    stamped = []
    for beat in beats:
        row = dict(beat)
        row["source"] = source
        stamped.append(row)
    return stamped


def build(folder: Path, lesson_id: str = "") -> list[dict]:
    folder.mkdir(parents=True, exist_ok=True)
    lesson = noi_dung.next_lesson(lesson_id or os.environ.get("KENH_HIEU_LESSON", ""))
    long_path = render(
        _stamp(lesson["long_beats"], lesson["source_label"]),
        folder,
        "dai-iot",
        (1280, 720),
        (48, 36, 1232, 680),
        28,
        draw_long,
    )
    short_path = render(
        _stamp(lesson["short_beats"], lesson["source_label"]),
        folder,
        "short-iot",
        (1080, 1920),
        (60, 230, 1020, 1500),
        48,
        draw_short,
    )
    contact_sheet(long_path, folder / "dai-iot.jpg", [1.0, 20.0, 40.0])
    contact_sheet(short_path, folder / "short-iot.jpg", [1.0, 8.0, 16.0])
    items = [
        {
            "file": str(long_path),
            "title": lesson["long_title"],
            "description": lesson["long_description"],
            "category": "28",
            "language": "vi",
            "sources": list(lesson["sources"]),
            "must_cite": list(lesson["must_cite"]) + list(lesson.get("long_must_cite") or []),
            "lesson": lesson["id"],
        },
        {
            "file": str(short_path),
            "title": lesson["short_title"],
            "description": lesson["short_description"],
            "category": "28",
            "language": "vi",
            "sources": list(lesson["sources"]),
            "must_cite": list(lesson["must_cite"]),
            "lesson": lesson["id"],
        },
    ]
    (folder / "lich.json").write_text(json.dumps(items, ensure_ascii=False, indent=2), encoding="utf-8")
    (folder / "youtube.txt").write_text(
        "\n\n".join(f"{item['title']}\n{item['description']}" for item in items),
        encoding="utf-8",
    )
    return items


def main() -> int:
    day = os.environ.get("KENH_HIEU_DAY") or datetime.now(VN).strftime("%Y-%m-%d")
    folder = OUT / day
    build(folder)
    print(f"Đã dựng video trong {folder}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
