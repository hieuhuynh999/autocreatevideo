"""Ghép ảnh tĩnh và giọng đọc thành video, rồi chuẩn độ to."""

from __future__ import annotations

import asyncio
import subprocess
from pathlib import Path

VOICE = "en-US-JennyNeural"
VOICE_VI = "vi-VN-HoaiMyNeural"
RATE = "-18%"
RATE_VI = "-8%"


def ffmpeg() -> str:
    import imageio_ffmpeg

    return imageio_ffmpeg.get_ffmpeg_exe()


async def _speak(text: str, dest: Path, lang: str = "en") -> None:
    import edge_tts

    voice = VOICE_VI if lang == "vi" else VOICE
    rate = RATE_VI if lang == "vi" else RATE
    last: Exception | None = None
    for attempt in range(6):
        try:
            await edge_tts.Communicate(text, voice, rate=rate).save(str(dest))
            if dest.exists() and dest.stat().st_size > 500:
                return
        except Exception as exc:
            last = exc
            await asyncio.sleep(2 * (attempt + 1))
    raise RuntimeError(f"Không đọc được câu: {text}") from last


def speak(text: str, dest: Path, lang: str = "en") -> None:
    asyncio.run(_speak(text, dest, lang))


def still_clip(image: Path, audio: Path, dest: Path, size: tuple[int, int]) -> None:
    width, height = size
    subprocess.run(
        [
            ffmpeg(), "-y",
            "-loop", "1", "-i", str(image),
            "-i", str(audio),
            "-c:v", "libx264", "-tune", "stillimage", "-pix_fmt", "yuv420p",
            "-vf", f"scale={width}:{height},fps=30",
            "-c:a", "aac", "-b:a", "160k", "-shortest",
            str(dest),
        ],
        check=True,
        capture_output=True,
    )


def frames_clip(pattern: Path, audio: Path, dest: Path, size: tuple[int, int], fps: int = 8) -> None:
    width, height = size
    subprocess.run(
        [
            ffmpeg(), "-y",
            "-stream_loop", "-1", "-framerate", str(fps), "-i", str(pattern),
            "-i", str(audio),
            "-c:v", "libx264", "-pix_fmt", "yuv420p",
            "-vf", f"scale={width}:{height},fps=30",
            "-c:a", "aac", "-b:a", "160k", "-shortest",
            str(dest),
        ],
        check=True,
        capture_output=True,
    )


def duration_of(path: Path) -> float:
    proc = subprocess.run([ffmpeg(), "-i", str(path)], capture_output=True, text=True)
    for line in (proc.stderr or "").splitlines():
        if "Duration:" in line:
            stamp = line.split("Duration:", 1)[1].split(",", 1)[0].strip()
            hours, minutes, seconds = stamp.split(":")
            return int(hours) * 3600 + int(minutes) * 60 + float(seconds)
    return 0.0


def hold_to(src: Path, dest: Path, minimum: float) -> None:
    """Giữ khung cuối thêm một nhịp nếu Short bị ngắn hơn mức kiểm định."""
    current = duration_of(src)
    if current >= minimum:
        if src.resolve() != dest.resolve():
            dest.write_bytes(src.read_bytes())
        return
    extra = minimum - current
    subprocess.run(
        [
            ffmpeg(), "-y", "-i", str(src),
            "-vf", f"tpad=stop_mode=clone:stop_duration={extra:.3f}",
            "-af", f"apad=pad_dur={extra:.3f}",
            "-t", f"{minimum:.3f}",
            "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k",
            str(dest),
        ],
        check=True,
        capture_output=True,
    )


def concat(clips: list[Path], dest: Path) -> None:
    listing = dest.with_suffix(".txt")
    listing.write_text("".join(f"file '{clip.as_posix()}'\n" for clip in clips), encoding="utf-8")
    subprocess.run(
        [ffmpeg(), "-y", "-f", "concat", "-safe", "0", "-i", str(listing), "-c", "copy", str(dest)],
        check=True,
        capture_output=True,
    )
    listing.unlink(missing_ok=True)


def music(dest: Path, seconds: float = 8.0) -> None:
    """Nhạc nền gốc, giai điệu ngũ cung ngắn. Không dùng bài hát của kênh khác."""
    import math
    import struct
    import wave

    rate = 24000
    notes = (523, 587, 659, 784, 659, 587, 523, 392)
    frames = int(rate * seconds)
    dest.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(dest), "w") as handle:
        handle.setnchannels(1)
        handle.setsampwidth(2)
        handle.setframerate(rate)
        samples = bytearray()
        for index in range(frames):
            t = index / rate
            note = notes[int(t * 2) % len(notes)]
            env = 0.35 + 0.65 * abs(math.sin(t * math.pi * 2))
            value = int(4200 * env * math.sin(2 * math.pi * note * t))
            samples += struct.pack("<h", value)
        handle.writeframes(samples)


def mix_music(video: Path, bed: Path, dest: Path) -> None:
    subprocess.run(
        [
            ffmpeg(), "-y",
            "-i", str(video),
            "-stream_loop", "-1", "-i", str(bed),
            "-filter_complex", "[1:a]volume=0.11[m];[0:a][m]amix=inputs=2:duration=first:dropout_transition=0[a]",
            "-map", "0:v", "-map", "[a]",
            "-c:v", "copy", "-c:a", "aac", "-b:a", "160k",
            str(dest),
        ],
        check=True,
        capture_output=True,
    )


def trim_edges(src: Path, dest: Path, keep: float = 0.75) -> None:
    """Cắt khoảng lặng đầu và cuối. Giữ khoảng giữa để bé nhắc lại."""
    subprocess.run(
        [
            ffmpeg(), "-y", "-i", str(src),
            "-af",
            (
                "silenceremove=start_periods=1:start_silence=0.08:start_threshold=-40dB,"
                f"areverse,silenceremove=start_periods=1:start_silence={keep}:start_threshold=-40dB,areverse"
            ),
            str(dest),
        ],
        check=True,
        capture_output=True,
    )


def trim_pause(src: Path, dest: Path, keep: float = 0.45) -> None:
    """Rút khoảng lặng dài giữa câu. Giữ một nhịp cuối để bé nhắc lại."""
    pad = max(0.0, keep - 0.40)
    subprocess.run(
        [
            ffmpeg(), "-y", "-i", str(src),
            "-af",
            (
                "silenceremove=start_periods=1:start_silence=0.08:start_threshold=-40dB,"
                "silenceremove=stop_periods=-1:stop_duration=0.40:stop_threshold=-40dB,"
                f"apad=pad_dur={pad:.2f}"
            ),
            str(dest),
        ],
        check=True,
        capture_output=True,
    )


def loudnorm(src: Path, dest: Path) -> None:
    subprocess.run(
        [
            ffmpeg(), "-y", "-i", str(src),
            "-af", "loudnorm=I=-14:TP=-1.5:LRA=11",
            "-c:v", "copy", "-c:a", "aac", "-b:a", "160k",
            str(dest),
        ],
        check=True,
        capture_output=True,
    )
