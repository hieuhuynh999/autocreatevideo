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
import ky_nang
from kenh import playlist_footer
import mo_phong
import noi_dung
import phat_am

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "output" / "kenh-hieu"
VN = ZoneInfo("Asia/Ho_Chi_Minh")
VOICE = "vi-VN-NamMinhNeural"
VOICE_EN = "en-US-GuyNeural"
FPS = 30
GAP = 0.18
SHORT_GAP = 0.10
TAIL = 0.55
SWITCH = 0.05

BG = (8, 22, 28)
PANEL = (14, 42, 48)
TEAL = (46, 196, 182)
AMBER = (255, 196, 72)
WHITE = (245, 248, 247)
MUTED = (176, 196, 194)
INK = (6, 12, 14)
CODE_BG = (6, 16, 20)

FONT_DIR = Path("/usr/share/fonts/truetype/noto")
MONO_DIR = Path("/usr/share/fonts/truetype/dejavu")
_fonts: dict[tuple[str, int], ImageFont.FreeTypeFont] = {}


def font(kind: str, size: int) -> ImageFont.FreeTypeFont:
    key = (kind, size)
    if key not in _fonts:
        if kind == "mono":
            path = MONO_DIR / "DejaVuSansMono.ttf"
        else:
            name = "NotoSans-Bold.ttf" if kind == "bold" else "NotoSans-Regular.ttf"
            path = FONT_DIR / name
            if not path.exists():
                path = MONO_DIR / ("DejaVuSans-Bold.ttf" if kind == "bold" else "DejaVuSans.ttf")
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
        self.stage = None
        self.caption_band = None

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
                    "stage": list(self.stage) if self.stage else None,
                    "caption_band": list(self.caption_band) if self.caption_band else None,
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


async def _speak_clip(text: str, voice: str, dest: Path) -> list[tuple[float, float, str]]:
    import edge_tts

    last_error: Exception | None = None
    for attempt in range(7):
        communicate = edge_tts.Communicate(text, voice, rate="-4%", boundary="WordBoundary")
        audio = bytearray()
        words: list[tuple[float, float, str]] = []
        try:
            async for chunk in communicate.stream():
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


def _caption_words(tokens: list[str], bounds: list[tuple[float, float, str]], seconds: float) -> list[tuple[float, float, str]]:
    if not tokens:
        return []
    if len(bounds) == len(tokens):
        return [(start, end, token) for (start, end, _heard), token in zip(bounds, tokens)]
    step = seconds / len(tokens)
    return [(index * step, (index + 1) * step, token) for index, token in enumerate(tokens)]


async def _speak_timed(text: str, dest: Path) -> list[tuple[float, float, str]]:
    """Đọc tiếng Việt bằng NamMinh, từ tiếng Anh và mã chữ bằng giọng Anh."""
    pieces = phat_am.segments(text)
    if not pieces:
        raise RuntimeError("câu đọc trống")
    wavs = []
    words: list[tuple[float, float, str]] = []
    clock = 0.0
    for index, piece in enumerate(pieces):
        voice = VOICE if piece["lang"] == "vi" else VOICE_EN
        mp3 = dest.with_name(f"{dest.stem}-s{index:02d}.mp3")
        bounds = await _speak_clip(piece["text"], voice, mp3)
        wav = _to_wav(mp3)
        bounds = _trim_silence(wav, bounds)
        seconds = _wav_seconds(wav)
        for start, end, token in _caption_words(piece["tokens"], bounds, seconds):
            words.append((clock + start, clock + end, token))
        wavs.append(wav)
        clock += seconds
        if index != len(pieces) - 1:
            clock += SWITCH
    with wave.open(str(dest), "wb") as out:
        out.setnchannels(1)
        out.setsampwidth(2)
        out.setframerate(48000)
        gap = b"\x00\x00" * int(48000 * SWITCH)
        for index, wav in enumerate(wavs):
            with wave.open(str(wav)) as handle:
                out.writeframes(handle.readframes(handle.getnframes()))
            if index != len(wavs) - 1:
                out.writeframes(gap)
    return words


def _trim_silence(path: Path, words: list[tuple[float, float, str]]) -> list[tuple[float, float, str]]:
    """Cắt khoảng lặng đầu và cuối mỗi câu. Mốc từ phải dịch theo phần đã cắt."""
    with wave.open(str(path)) as handle:
        rate = handle.getframerate()
        width = handle.getsampwidth()
        channels = handle.getnchannels()
        frames = handle.readframes(handle.getnframes())
    if width != 2 or channels != 1 or not frames:
        return words
    samples = memoryview(frames).cast("h")
    threshold = 400
    start = 0
    while start < len(samples) and abs(samples[start]) < threshold:
        start += 1
    end = len(samples) - 1
    while end > start and abs(samples[end]) < threshold:
        end -= 1
    pad = int(rate * 0.04)
    start = max(0, start - pad)
    end = min(len(samples) - 1, end + pad)
    if start <= 0 and end >= len(samples) - 1:
        return words
    trimmed = frames[start * width : (end + 1) * width]
    with wave.open(str(path), "wb") as handle:
        handle.setnchannels(1)
        handle.setsampwidth(2)
        handle.setframerate(rate)
        handle.writeframes(trimmed)
    shift = start / rate
    kept = (end + 1 - start) / rate
    adjusted = []
    for word_start, word_end, token in words:
        adjusted.append((max(0.0, word_start - shift), min(kept, max(0.0, word_end - shift)), token))
    return adjusted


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
            timed.append(await _speak_timed(text, folder / f"{stem}-{index:02d}.wav"))
        return timed

    words = asyncio.run(voices())
    parts = []
    for index, timed in enumerate(words):
        wav = folder / f"{stem}-{index:02d}.wav"
        parts.append({"wav": wav, "seconds": _wav_seconds(wav), "words": timed})
    return parts


def join_audio(parts: list[dict], dest: Path, gap: float = GAP) -> list[tuple[float, float]]:
    spans = []
    clock = 0.0
    with wave.open(str(dest), "wb") as out:
        out.setnchannels(1)
        out.setsampwidth(2)
        out.setframerate(48000)
        for index, part in enumerate(parts):
            with wave.open(str(part["wav"])) as handle:
                out.writeframes(handle.readframes(handle.getnframes()))
            pause = TAIL if index == len(parts) - 1 else gap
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
                if len(current) >= 7 or len(text) > 42 or pause:
                    chunks.append({"words": current})
                    current = []
            current.append(word)
        if current:
            chunks.append({"words": current})
    for index, chunk in enumerate(chunks):
        chunk["start"] = chunk["words"][0][0]
        next_start = chunks[index + 1]["words"][0][0] if index + 1 < len(chunks) else chunk["words"][-1][1] + 0.45
        chunk["end"] = next_start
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


LONG_STAGE = (40, 108, 1240, 548)
LONG_CAPTION = (64, 560, 1216, 684)
SHORT_STAGE = (48, 430, 1032, 1188)
SHORT_CAPTION = (64, 1210, 900, 1468)


def _title_band(draw, beat: dict, layout: Layout, box, title_size: int, kicker_size: int) -> None:
    x0, y0, x1, _y1 = box
    draw_text(draw, (x0, y0), beat["kicker"], font("bold", kicker_size), TEAL, layout, "kicker")
    title_face = font("bold", title_size)
    width = x1 - x0
    title_lines = wrap(beat["title"], title_face, width)
    while title_face.size > 28 and (len(title_lines) > 1 or any(title_face.getlength(line) > width for line in title_lines)):
        title_face = font("bold", title_face.size - 2)
        title_lines = wrap(beat["title"], title_face, width)
    draw_text(draw, (x0, y0 + kicker_size + 6), title_lines[0], title_face, WHITE, layout, "title")
    source = beat.get("source") or "Nguồn: tài liệu gốc"
    source_face = font("text", 20 if title_size < 40 else 24)
    source_w = source_face.getlength(source)
    draw_text(draw, (x1 - source_w, y0), source, source_face, MUTED, layout, "source")


def draw_long(beat: dict, second: float, total: float, chunks: list[dict], layout: Layout) -> Image.Image:
    image = Image.new("RGB", (1280, 720), BG)
    draw = ImageDraw.Draw(image)
    draw.rectangle((0, 0, 1280, 8), fill=TEAL)
    _title_band(draw, beat, layout, (48, 22, 1232, 100), 34, 22)
    local = max(0.0, second - float(beat.get("start") or 0.0))
    mo_phong.draw_scene(draw, LONG_STAGE, beat.get("lesson") or "", beat, local)
    draw.rounded_rectangle((40, 552, 1240, 688), radius=16, fill=(6, 14, 16))
    _caption(draw, chunks, second, LONG_CAPTION, layout, 36, 28)
    done = 48 + int(1184 * min(1.0, second / max(total, 0.1)))
    draw.rounded_rectangle((48, 700, 1232, 710), radius=4, fill=(255, 255, 255, 40))
    draw.rounded_rectangle((48, 700, max(60, done), 710), radius=4, fill=TEAL)
    layout.stage = LONG_STAGE
    layout.caption_band = LONG_CAPTION
    return image


def draw_short(beat: dict, second: float, total: float, chunks: list[dict], layout: Layout) -> Image.Image:
    image = Image.new("RGB", (1080, 1920), BG)
    draw = ImageDraw.Draw(image)
    draw.rectangle((0, 0, 1080, 12), fill=TEAL)
    _title_band(draw, beat, layout, (64, 236, 900, 410), 42, 28)
    local = max(0.0, second - float(beat.get("start") or 0.0))
    mo_phong.draw_scene(draw, SHORT_STAGE, beat.get("lesson") or "", beat, local)
    draw.rounded_rectangle((48, 1200, 916, 1484), radius=18, fill=(6, 14, 16))
    _caption(draw, chunks, second, SHORT_CAPTION, layout, 52, 40)
    done = 60 + int(840 * min(1.0, second / max(total, 0.1)))
    draw.rounded_rectangle((60, 1500, 900, 1512), radius=4, fill=(255, 255, 255, 40))
    draw.rounded_rectangle((60, 1500, max(72, done), 1512), radius=4, fill=TEAL)
    layout.stage = SHORT_STAGE
    layout.caption_band = SHORT_CAPTION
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


def render(beats: list[dict], folder: Path, stem: str, size: tuple[int, int], safe, caption_min: int, drawer) -> tuple[Path, list[dict], list[tuple[float, float]]]:
    texts = [beat["spoken"] for beat in beats]
    parts = speak(texts, folder, stem)
    audio = folder / f"{stem}.wav"
    spans = join_audio(parts, audio, SHORT_GAP if size[1] > size[0] else GAP)
    chunks = caption_chunks(parts, spans)
    seconds = spans[-1][1]
    layout = Layout(size, safe, caption_min)
    dest = folder / f"{stem}.mp4"

    timed = []
    for beat, (start, _end) in zip(beats, spans):
        row = dict(beat)
        row["start"] = start
        timed.append(row)

    def frames():
        total_frames = int(round(seconds * FPS))
        for index in range(total_frames):
            second = index / FPS
            beat = timed[_active_beat(spans, second)]
            yield drawer(beat, second, seconds, chunks, layout)

    encode(frames(), audio, dest, size, seconds)
    layout.dump(dest.with_suffix(".layout.json"))
    (folder / f"{stem}.txt").write_text("\n\n".join(texts) + "\n", encoding="utf-8")
    cues = []
    for part, text, (start, _end) in zip(parts, texts, spans):
        words = part["words"]
        if not words:
            continue
        cues.append((start + words[0][0], start + words[-1][1], text))
    (folder / f"{stem}.cues.json").write_text(json.dumps(cues, ensure_ascii=False), encoding="utf-8")
    return dest, timed, spans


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


def draw_thumb(dest: Path, words: str, size: tuple[int, int]) -> None:
    image = Image.new("RGB", size, BG)
    draw = ImageDraw.Draw(image)
    draw.rectangle((0, 0, size[0], 16), fill=TEAL)
    board_x = 48 if size[0] > size[1] else 80
    board_y = 80 if size[0] > size[1] else 280
    mo_phong.draw_board(draw, board_x, board_y, 1.15 if size[0] > size[1] else 1.4, 1.0)
    face = font("bold", 72 if size[0] > size[1] else 84)
    text = words.strip().upper()
    width = face.getlength(text)
    x = (size[0] - width) / 2 if size[1] > size[0] else size[0] * 0.42
    y = size[1] * 0.48 if size[1] > size[0] else size[1] * 0.42
    draw.text((x, y), text, font=face, fill=AMBER, stroke_width=3, stroke_fill=INK)
    image.save(dest, quality=90)


def _stamp(beats: list[dict], source: str, lesson_id: str, hook: str, compact: bool = False, next_title: str = "") -> list[dict]:
    stamped = []
    for index, beat in enumerate(beats):
        row = dict(beat)
        row["source"] = source
        row["lesson"] = lesson_id
        row["scene"] = mo_phong.scene_for(lesson_id, row)
        lead = mo_phong.picture_lead(row["scene"], row, compact=compact)
        spoken = row["spoken"]
        if next_title and index == len(beats) - 1 and row["kicker"] == "NGUỒN":
            row["next_title"] = next_title
            row["kicker"] = "XEM TIẾP"
            row["title"] = "Bài dài trên kênh Hiếu IoT"
            row["code"] = ""
            row["spoken"] = f"Trên hình là bài dài: {next_title}."
        elif index == 0 and not spoken:
            # Nhịp đầu để trống lời thì chỉ đọc hook, để Short đổi cảnh sớm hơn.
            pass
        elif not spoken.startswith("Trên hình"):
            row["spoken"] = f"{lead} {spoken}"
        if index == 0:
            row["spoken"] = f"{hook} {row['spoken']}".strip()
            row["hook"] = hook
        stamped.append(row)
    return stamped


def build(folder: Path, lesson_id: str = "") -> list[dict]:
    folder.mkdir(parents=True, exist_ok=True)
    lesson = noi_dung.next_lesson(lesson_id or os.environ.get("KENH_HIEU_LESSON", ""))
    pack = noi_dung.packaging(lesson["id"])
    long_path, long_beats, long_spans = render(
        _stamp(lesson["long_beats"], lesson["source_label"], lesson["id"], pack["long_hook"]),
        folder,
        "dai-iot",
        (1280, 720),
        (40, 18, 1240, 712),
        28,
        draw_long,
    )
    short_path, _short_beats, _short_spans = render(
        _stamp(lesson["short_beats"], lesson["source_label"], lesson["id"], pack["short_hook"], compact=True, next_title=lesson["long_title"]),
        folder,
        "short-iot",
        (1080, 1920),
        (48, 220, 1032, 1512),
        48,
        draw_short,
    )
    contact_sheet(long_path, folder / "dai-iot.jpg", [1.0, 20.0, 40.0])
    contact_sheet(short_path, folder / "short-iot.jpg", [1.0, 8.0, 16.0])
    draw_thumb(folder / "dai-iot-thumb.jpg", pack["long_thumb"], (1280, 720))
    draw_thumb(folder / "short-iot-thumb.jpg", pack["short_thumb"], (1080, 1920))
    chapters = ky_nang.chapters_from_beats(long_beats, long_spans)
    (folder / "dai-iot.chapters.txt").write_text(chapters["text"] + "\n", encoding="utf-8")
    long_description = lesson["long_description"]
    if chapters["valid"]:
        long_description = long_description + "\n\nChương:\n" + chapters["text"]
    long_description = long_description + "\n" + playlist_footer(lesson["id"], "long")
    short_description = lesson["short_description"] + "\n" + playlist_footer(lesson["id"], "short")
    items = [
        {
            "file": str(long_path),
            "title": lesson["long_title"],
            "description": long_description,
            "thumb": pack["long_thumb"],
            "thumb_file": str(folder / "dai-iot-thumb.jpg"),
            "hook": pack["long_hook"],
            "category": "28",
            "language": "vi",
            "sources": list(lesson["sources"]),
            "must_cite": list(lesson["must_cite"]) + list(lesson.get("long_must_cite") or []),
            "lesson": lesson["id"],
        },
        {
            "file": str(short_path),
            "title": lesson["short_title"],
            "description": short_description,
            "thumb": pack["short_thumb"],
            "thumb_file": str(folder / "short-iot-thumb.jpg"),
            "hook": pack["short_hook"],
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
