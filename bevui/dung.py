"""Ghép ảnh tĩnh và giọng đọc thành video, rồi chuẩn độ to."""

from __future__ import annotations

import asyncio
import subprocess
from pathlib import Path

VOICE = "en-US-JennyNeural"
RATE = "-18%"


def ffmpeg() -> str:
    import imageio_ffmpeg

    return imageio_ffmpeg.get_ffmpeg_exe()


async def _speak(text: str, dest: Path) -> None:
    import edge_tts

    await edge_tts.Communicate(text, VOICE, rate=RATE).save(str(dest))


def speak(text: str, dest: Path) -> None:
    asyncio.run(_speak(text, dest))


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
