"""Dựng video dài 1280x720 và Short 1080x1920 cho kênh Hiếu IoT.

Một giọng tiếng Việt đọc cả câu, kể cả thuật ngữ tiếng Anh. Short được rút
gọn từ chính bài dài của ngày đó.

    python kenh-hieu/lam_video.py
"""

from __future__ import annotations

import asyncio
import hashlib
import json
import math
import os
import re
import subprocess
import sys
import wave
from datetime import datetime
from multiprocessing import get_context
from pathlib import Path
from zoneinfo import ZoneInfo

from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
import canh
import ky_nang
import noi_dung
import phat_am
from canh import AMBER, BG, INK, MUTED, TEAL, WHITE, font
import lo_trinh
from kenh import playlist_footer, playlists

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "output" / "kenh-hieu"
CACHE = OUT / ".giong"
VN = ZoneInfo("Asia/Ho_Chi_Minh")
VOICE = "vi-VN-NamMinhNeural"
RATE = "+4%"
FPS = 30
GAP = 0.22
SHORT_GAP = 0.12
TAIL = 0.55

CHAPTERS = {"mo-dau": "Mở đầu", "lam-duoc": "Làm được gì", "code": "Cách viết code",
            "ung-dung": "Ứng dụng thực tế", "do-an": "Gợi ý đồ án", "ket": "Tóm tắt"}
SECTION_COLORS = {"mo-dau": TEAL, "lam-duoc": canh.BLUE, "code": AMBER, "ung-dung": canh.GREEN, "do-an": canh.PINK, "ket": TEAL}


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


async def _speak_clip(text: str, voice: str, dest: Path) -> list[tuple[float, float, str]]:
    import edge_tts

    last_error: Exception | None = None
    for attempt in range(7):
        communicate = edge_tts.Communicate(text, voice, rate=RATE, boundary="WordBoundary")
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


async def _speak_timed(text: str, dest: Path) -> list[tuple[float, float, str]]:
    """Đọc trọn câu bằng một giọng Việt duy nhất."""
    spoken, pairs = phat_am.prepare(text)
    if not pairs:
        raise RuntimeError("câu đọc trống")
    CACHE.mkdir(parents=True, exist_ok=True)
    key = hashlib.sha1(f"{VOICE}|{RATE}|{spoken}".encode()).hexdigest()[:20]
    mp3, meta = CACHE / f"{key}.mp3", CACHE / f"{key}.json"
    if mp3.exists() and meta.exists():
        bounds = [tuple(row) for row in json.loads(meta.read_text(encoding="utf-8"))]
    else:
        bounds = await _speak_clip(spoken, VOICE, mp3)
        meta.write_text(json.dumps(bounds, ensure_ascii=False), encoding="utf-8")
    wav = _to_wav(mp3, dest)
    bounds = _trim_silence(wav, bounds)
    return phat_am.align(pairs, bounds, _wav_seconds(wav))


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


def _to_wav(source: Path, dest: Path) -> Path:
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
    async def voices():
        gate = asyncio.Semaphore(3)

        async def one(index, text):
            async with gate:
                return await _speak_timed(text, folder / f"{stem}-{index:02d}.wav")

        return await asyncio.gather(*(one(i, t) for i, t in enumerate(texts)))

    parts = []
    for index, timed in enumerate(asyncio.run(voices())):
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


def caption_chunks(parts: list[dict], spans: list[tuple[float, float]], max_words: int = 9, max_chars: int = 46) -> list[dict]:
    """Chia phụ đề theo vế câu, các đoạn trong một vế dài gần bằng nhau."""
    chunks: list[dict] = []
    for part, (start, _end) in zip(parts, spans):
        clauses, current = [], []
        for a, b, token in part["words"]:
            current.append((start + a, start + b, token))
            if re.search(r"[.!?,;:]$", token) and (len(current) > 2 or token[-1] in ".!?"):
                clauses.append(current)
                current = []
        if current:
            clauses.append(current)
        for clause in clauses:
            chars = len(" ".join(w[2] for w in clause))
            n = max(1, math.ceil(len(clause) / max_words), math.ceil(chars / max_chars))
            size = math.ceil(len(clause) / n)
            for i in range(0, len(clause), size):
                chunks.append({"words": clause[i:i + size]})
    for index, chunk in enumerate(chunks):
        chunk["start"] = chunk["words"][0][0]
        chunk["end"] = chunks[index + 1]["words"][0][0] if index + 1 < len(chunks) else chunk["words"][-1][1] + 0.45
        chunk["text"] = " ".join(item[2] for item in chunk["words"])
    return chunks


def _active_beat(spans, second: float) -> int:
    for index, (start, end) in enumerate(spans):
        if start <= second < end:
            return index
    return len(spans) - 1


LONG = {"size": (1280, 720), "safe": (40, 18, 1240, 712), "stage": (44, 112, 1236, 604), "caption": (70, 614, 1210, 698),
        "cap": (36, 28), "scale": 1.0, "words": (11, 58), "gap": GAP}
SHORT = {"size": (1080, 1920), "safe": (48, 220, 1032, 1512), "stage": (60, 400, 1000, 1236), "caption": (70, 1262, 920, 1480),
         "cap": (60, 48), "scale": 1.25, "words": (6, 34), "gap": SHORT_GAP}


def _caption(c: canh.Canvas, chunks, second, spec, layout):
    chunk = next((ch for ch in chunks if ch["start"] <= second < ch["end"]), None)
    if chunk is None:
        return
    x0, y0, x1, y1 = spec["caption"]
    big, small = spec["cap"]
    size, lines = canh.fit(chunk["text"], "bold", big, x1 - x0 - 20, 2 if spec is SHORT else 1, small)
    face = font("bold", size)
    step = int(size * 1.3)
    top = (y0 + y1) / 2 - step * len(lines) / 2
    now = max((i for i, w in enumerate(chunk["words"]) if w[0] <= second), default=-1)
    index = 0
    space = face.getlength(" ")
    for row, line in enumerate(lines):
        width = face.getlength(line)
        x, y = (x0 + x1 - width) / 2, top + step * (row + 0.5)
        if spec is LONG:
            c.box((x - 22, y - step / 2 - 4, x + width + 22, y + step / 2 + 4), 16, (6, 10, 22))
        if layout is not None:
            layout.add("caption", line, size, c.d.textbbox((x, y), line, font=face, anchor="lm", stroke_width=3))
        for token in line.split():
            c.d.text((x, y), token, font=face, fill=AMBER if index == now else WHITE, anchor="lm", stroke_width=3, stroke_fill=INK)
            x += face.getlength(token) + space
            index += 1


def draw_frame(spec, beat, second, total, chunks, layout=None) -> Image.Image:
    image = canh.background(spec["size"]).copy()
    c = canh.Canvas(image, layout)
    col = SECTION_COLORS.get(beat["section"], TEAL)
    local = max(0.0, second - beat["start"])
    stage = spec["stage"]
    if spec is LONG:
        w = font("bold", 18).getlength(beat["kicker"]) + 26
        c.pill(48 + w / 2, 40, beat["kicker"], 18, col, True)
        c.text((1232, 40), beat["source"], 18, MUTED, "text", "rm")
        c.text((48, 84), beat["title"], 34, WHITE, anchor="lm", width=1180)
        bar = (0, 714, 1280, 720)
    else:
        w = font("bold", 30).getlength(beat["kicker"]) + 42
        c.pill(64 + w / 2, 256, beat["kicker"], 30, col, True)
        c.text((996, 256), "HIẾU IoT", 28, MUTED, anchor="rm")
        c.text((64, 338), beat["title"], 56, WHITE, anchor="lm", width=930, rows=1)
        bar = (64, 1496, 916, 1506)
        c.box(bar, 5, canh.LINE)
    canh.draw_scene(image, stage, beat["scene"], local, beat["dur"], beat["words"], layout, spec["scale"])
    if local < 0.2 and beat["start"] > 0:
        # Chuyển cảnh nhanh: cảnh mới trượt vào.
        k = canh.ease(local / 0.2)
        region = image.crop(stage)
        base = canh.background(spec["size"]).crop(stage)
        moved = base.copy()
        moved.paste(region, (int((1 - k) * 60), 0))
        image.paste(Image.blend(base, moved, 0.35 + 0.65 * k), stage[:2])
    _caption(c, chunks, second, spec, layout)
    x0, y0, x1, y1 = bar
    c.d.rectangle((x0, y0, x0 + (x1 - x0) * min(1.0, second / total), y1), fill=col)
    return image


_JOB: dict = {}


def _segment(args):
    index, first, last = args
    spec, beats, spans, chunks, folder = _JOB["spec"], _JOB["beats"], _JOB["spans"], _JOB["chunks"], _JOB["folder"]
    layout = Layout(spec["size"], spec["safe"], spec["cap"][1])
    dest = folder / f"seg-{index:03d}.mp4"
    w, h = spec["size"]
    proc = subprocess.Popen([_ffmpeg(), "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}",
                             "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "fast", "-crf", "19", "-threads", "2",
                             "-pix_fmt", "yuv420p", "-profile:v", "high", "-g", "60", str(dest)], stdin=subprocess.PIPE)
    for n in range(first, last):
        second = n / FPS
        beat = beats[_active_beat(spans, second)]
        record = layout if (n - first) % 10 == 0 else None
        proc.stdin.write(draw_frame(spec, beat, second, spans[-1][1], chunks, record).tobytes())
    proc.stdin.close()
    if proc.wait() != 0:
        raise RuntimeError("ffmpeg lỗi khi dựng hình")
    return str(dest), list(layout.items.values())


def render(beats, folder: Path, stem: str, spec):
    texts = [b["spoken"] for b in beats]
    parts = speak(texts, folder, stem)
    audio = folder / f"{stem}.wav"
    spans = join_audio(parts, audio, spec["gap"])
    chunks = caption_chunks(parts, spans, *spec["words"])
    seconds = spans[-1][1]
    if spec is LONG:
        import kiem_dinh

        rule = kiem_dinh.RULES["dai-iot"]
        if not rule["min"] <= seconds <= rule["max"]:
            raise RuntimeError(f"Giọng đọc dài {seconds:.0f} giây, cần {rule['min']}–{rule['max']}. Hãy chỉnh kịch bản.")
    timed = [dict(b, start=a, dur=z - a, words=p["words"]) for b, p, (a, z) in zip(beats, parts, spans)]
    total = int(round(seconds * FPS))
    _JOB.update(spec=spec, beats=timed, spans=spans, chunks=chunks, folder=folder)
    jobs = [(i, f, min(total, f + 240)) for i, f in enumerate(range(0, total, 240))]
    with get_context("fork").Pool(min(4, os.cpu_count() or 2)) as pool:
        done = pool.map(_segment, jobs, chunksize=1)
    listing = folder / "segs.txt"
    listing.write_text("".join(f"file '{path}'\n" for path, _ in done))
    dest = folder / f"{stem}.mp4"
    proc = subprocess.run([_ffmpeg(), "-y", "-f", "concat", "-safe", "0", "-i", str(listing), "-i", str(audio),
                           "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy",
                           "-af", "loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000", "-c:a", "aac", "-b:a", "160k", "-ac", "2",
                           "-t", f"{seconds:.2f}", "-movflags", "+faststart", str(dest)], capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError(proc.stderr[-800:])
    for path, _ in done:
        Path(path).unlink()
    listing.unlink()
    for p in parts:
        p["wav"].unlink()
    layout = Layout(spec["size"], spec["safe"], spec["cap"][1])
    layout.stage, layout.caption_band = spec["stage"], spec["caption"]
    for _, items in done:
        for item in items:
            layout.add(item["kind"], item["text"], item["size"], item["box"])
    layout.dump(dest.with_suffix(".layout.json"))
    (folder / f"{stem}.txt").write_text("\n\n".join(texts) + "\n", encoding="utf-8")
    cues = [(a + p["words"][0][0], a + p["words"][-1][1], t) for p, t, (a, _) in zip(parts, texts, spans)]
    (folder / f"{stem}.cues.json").write_text(json.dumps(cues, ensure_ascii=False), encoding="utf-8")
    plan = {"voices": [VOICE], "beats": [{"section": b["section"], "title": b["title"], "spoken": b["spoken"],
                                          "start": round(b["start"], 2), "origin": b.get("origin"), "scene": b["scene"]} for b in timed]}
    (folder / f"{stem}.canh.json").write_text(json.dumps(plan, ensure_ascii=False, indent=1), encoding="utf-8")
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


def draw_thumb(dest: Path, words: str, size: tuple[int, int], icon: str = "wifi") -> None:
    image = canh.background(size).copy()
    c = canh.Canvas(image)
    w, h = size
    tokens = words.strip().upper().split()
    half = math.ceil(len(tokens) / 2)
    rows = [" ".join(tokens[:half]), " ".join(tokens[half:])] if len(tokens) > 1 else tokens
    if w > h:
        bx, by, bh, tx, ty, tw, big = 990, 370, 540, 350, 360, 600, 150
    else:
        bx, by, bh, tx, ty, tw, big = 520, 1150, 760, 540, 520, 900, 190
    c.glow(bx, by, bh * 0.75, TEAL, 1.0)
    for r in (0.42, 0.52):
        c.circle(bx, by, bh * r, None, canh.mix(BG, TEAL, 0.5), 5)
    sprite = canh.board_sprite(bh, canh.BOARD[0], False, canh.BOARD[1]).rotate(-12, expand=True, resample=Image.BICUBIC)
    image.paste(sprite, (int(bx - sprite.width / 2), int(by - sprite.height / 2)), sprite)
    ix, iy, ir = min(w - bh * 0.2, bx + bh * 0.3), by + bh * 0.25, bh * 0.17
    c.circle(ix, iy, ir, (20, 30, 56), AMBER, 8)
    c.icon(icon, ix, iy, ir * 1.3, AMBER)
    fs = min(canh.fit(r, "bold", big, tw)[0] for r in rows)
    for i, r in enumerate(rows):
        y = ty + (i - (len(rows) - 1) / 2) * fs * 1.2
        c.d.text((tx, y), r, font=font("bold", fs), fill=WHITE if i == 0 else AMBER, anchor="mm", stroke_width=8, stroke_fill=INK)
    image.save(dest, quality=90)


def _stamp(beats, lesson, hook):
    out = []
    section, chapter = "", ""
    for index, beat in enumerate(beats):
        # `part` mở một chương con, giữ tới hết phần đó hoặc tới `part` kế tiếp.
        if beat["section"] != section:
            section, chapter = beat["section"], CHAPTERS[beat["section"]]
        chapter = beat.get("part") or chapter
        row = dict(beat, source=lesson["source_label"], lesson=lesson["id"], chapter=chapter)
        if index == 0:
            row["spoken"] = f"{hook} {row['spoken']}".strip()
        out.append(row)
    return out


def plan(lesson):
    pack = noi_dung.packaging(lesson["id"])
    return (_stamp(lesson["long_beats"], lesson, pack["long_hook"]),
            _stamp(noi_dung.short_from_long(lesson), lesson, pack["short_hook"]))


def build(folder: Path, lesson_id: str = "") -> list[dict]:
    folder.mkdir(parents=True, exist_ok=True)
    lesson = noi_dung.next_lesson(lesson_id or os.environ.get("KENH_HIEU_LESSON", ""))
    pack = noi_dung.packaging(lesson["id"])
    canh.use_board(*lesson.get("board", ("ESP32", "esp")))
    long_plan, short_plan = plan(lesson)
    long_path, long_beats, long_spans = render(long_plan, folder, "dai-iot", LONG)
    short_path, _short_beats, short_spans = render(short_plan, folder, "short-iot", SHORT)
    contact_sheet(long_path, folder / "dai-iot.jpg", [(a + z) / 2 for a, z in long_spans[1::max(1, len(long_spans) // 4)][:4]])
    contact_sheet(short_path, folder / "short-iot.jpg", [(a + z) / 2 for a, z in short_spans[1:5]])
    chapters = ky_nang.chapters_from_beats(long_beats, long_spans)
    (folder / "dai-iot.chapters.txt").write_text(chapters["text"] + "\n", encoding="utf-8")
    items = []
    platform = lo_trinh.platform(lesson["id"])
    for kind, path, stem in (("long", long_path, "dai-iot"), ("short", short_path, "short-iot")):
        thumb = folder / f"{stem}-thumb.jpg"
        draw_thumb(thumb, pack[f"{kind}_thumb"], (1280, 720) if kind == "long" else (1080, 1920), lesson["icon"])
        description = lesson[f"{kind}_description"]
        if kind == "long" and chapters["valid"]:
            description += "\n\nChương:\n" + chapters["text"]
        items.append({
            "file": str(path), "title": lesson[f"{kind}_title"],
            "description": description + "\n" + playlist_footer(lesson["id"], kind, platform),
            "playlist": playlists(platform)[kind][0],
            "thumb": pack[f"{kind}_thumb"], "thumb_file": str(thumb), "hook": pack[f"{kind}_hook"],
            "category": "28", "language": "vi", "sources": list(lesson["sources"]),
            "must_cite": list(lesson["must_cite"]), "lesson": lesson["id"],
            "tags": lesson.get("video_tags") or [],
        })
    (folder / "lich.json").write_text(json.dumps(items, ensure_ascii=False, indent=2), encoding="utf-8")
    (folder / "youtube.txt").write_text("\n\n".join(f"{i['title']}\n{i['description']}" for i in items), encoding="utf-8")
    return items


def main() -> int:
    day = os.environ.get("KENH_HIEU_DAY") or datetime.now(VN).strftime("%Y-%m-%d")
    folder = OUT / day
    build(folder)
    print(f"Đã dựng video trong {folder}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
