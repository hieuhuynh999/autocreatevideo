"""Lồng tiếng tùy chọn bằng một giọng cố định của VieNeu-TTS v3 Turbo (Apache 2.0).

Nguồn: https://github.com/pnnbao97/VieNeu-TTS và https://huggingface.co/pnnbao-ump/VieNeu-TTS-v3-Turbo
"""

from __future__ import annotations

import copy
import importlib.util
import math
import os
import re
import subprocess
import sys
import tempfile
import time
import wave
from pathlib import Path

from .config import KIT_ROOT, Blocked, Transient, read_json, write_json
from .render import FPS, run

LEAD, TAIL = 0.25, 0.35
MAX_SPEEDUP = 1.2
DISCLOSURE = "Video có giọng đọc do AI tạo. Khi đăng, hãy bật nhãn nội dung do AI tạo trên TikTok."
LETTERS = {"X": "ích", "S": "ét", "M": "em", "L": "eo"}
NUMBERS = {"2": "hai", "3": "ba", "4": "bốn", "5": "năm"}


class TTSUnavailable(Exception):
    """Chưa cài thư viện, chưa tải mô hình hoặc sai tên giọng. Dừng cả lượt render."""


def config(settings) -> dict:
    return {"enabled": False, "voice": "Adam", "threads": 2, "timeout_seconds": 600, **settings.raw.get("tts", {})}


def installed() -> bool:
    return importlib.util.find_spec("vieneu") is not None


def _size(match) -> str:
    code = match[1].upper()
    m = re.fullmatch(r"([2-5]?)(X*)([SML])", code)
    if not m:
        return match[0]
    return "Size " + " ".join(([NUMBERS[m[1]]] if m[1] else []) + [LETTERS[c] for c in m[2] + m[3]])


def spoken(text: str) -> str:
    text = re.sub(r"[\[\]<>{}$`|\\]", " ", text)  # chặn thẻ cảm xúc và ký hiệu lạ từ feed
    text = re.sub(r"\bSize ([2-5]?X*[SML])\b", _size, text, flags=re.I)
    text = re.sub(r"(\d)\.(\d)", r"\1,\2", text)
    text = re.sub(r"(\d)\s*cm\b", r"\1 xăng ti mét", text)
    return " ".join(text.split())


def _worker(lines: list[str], outputs: list[Path], work: Path, cfg: dict, online: bool = False) -> dict:
    if not installed():
        raise TTSUnavailable("chưa cài VieNeu. Chạy: pip install -r requirements-tts.txt")
    result_path, request = work / "result.json", work / "request.json"
    write_json(request, {"voice": cfg["voice"], "threads": cfg["threads"], "takes": 3, "lines": lines,
                         "outputs": [str(o) for o in outputs], "result": str(result_path)})
    env = {**os.environ, "PYTHONUTF8": "1", "HF_HUB_DISABLE_TELEMETRY": "1"}
    if not online:
        env["HF_HUB_OFFLINE"] = "1"
    try:
        proc = subprocess.run([sys.executable, "-m", "tiktok_affiliate.tts_worker", str(request)], cwd=KIT_ROOT, env=env,
                              shell=False, capture_output=True, timeout=3600 if online else cfg["timeout_seconds"])
    except subprocess.TimeoutExpired:
        raise Transient("tạo giọng đọc quá thời gian") from None
    if proc.returncode or not result_path.exists():
        tail = proc.stderr.decode("utf-8", "replace").strip()[-300:]
        raise TTSUnavailable(f"không chạy được VieNeu. Hãy chạy lệnh tts-setup. Chi tiết: {tail}")
    result = read_json(result_path)
    if result["kind"] == "setup":
        raise TTSUnavailable(result["error"])
    if result["error"]:
        raise Blocked(result["error"])
    return result


def setup(settings) -> Path:
    """Tải mô hình một lần và tạo một câu nghe thử."""
    out = settings.path("database").parent / "tts-sample.wav"
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        _worker(["Xin chào, đây là giọng đọc của kênh thời trang nam."], [out], Path(tmp), config(settings), online=True)
    return out


def _read(path: Path):
    with wave.open(str(path), "rb") as w:
        return w.getframerate(), w.readframes(w.getnframes())


def retime(speech: list[float], lengths: list[float], video: dict) -> tuple[list[int], float]:
    """Chọn độ dài từng cảnh để chứa đủ lời đọc. Trả về (số frame, hệ số tăng tốc)."""
    caps = [int(length * FPS) - 2 for length in lengths]
    floor, ceiling = int(video["min_clip_seconds"] * FPS), int(video["max_seconds"] * FPS)

    def needs(speed):
        return [max(floor, math.ceil((LEAD + s / speed + TAIL) * FPS)) for s in speech]

    speed = 1.0
    while True:
        frames = needs(speed)
        if all(f <= c for f, c in zip(frames, caps)) and sum(frames) <= ceiling:
            break
        speed = round(speed + 0.02, 2)
        if speed > MAX_SPEEDUP:
            raise Blocked("lời đọc dài hơn clip hoặc vượt thời lượng tối đa")
    # Giữ video vừa đủ lời đọc để bớt khoảng trống, nhưng không ngắn hơn mức tối thiểu.
    target = max(sum(frames), math.ceil(video["min_seconds"] * FPS))
    left = target - sum(frames)
    while left > 0:  # bù dần cho cảnh ngắn nhất
        i = min((i for i in range(len(frames)) if frames[i] < caps[i]), key=lambda i: frames[i])
        frames[i] += 1
        left -= 1
    return frames, speed


def narrate(plan: dict, lines: list[str], lengths: list[float], dest: Path, settings) -> dict:
    """Tạo file WAV khớp từng cảnh và trả về bản kế hoạch đã canh lại thời lượng."""
    cfg = config(settings)
    shown_lines = lines
    lines = [spoken(line) for line in lines]
    started = time.monotonic()
    dest.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest.parent, prefix="tts-", ignore_cleanup_errors=True) as tmp:
        work = Path(tmp)
        files = [work / f"{i}.wav" for i in range(len(lines))]
        result = _worker(lines, files, work, cfg)
        clips = [_read(f) for f in files]
        rate = clips[0][0]
        frames, speed = retime([len(pcm) / 2 / rate for _, pcm in clips], lengths, settings["video"])
        if speed > 1:
            for f in files:
                fast = f.with_name("f" + f.name)
                run(["-y", "-i", f, "-af", f"atempo={speed}", "-c:a", "pcm_s16le", fast], timeout=60)
            clips = [_read(f.with_name("f" + f.name)) for f in files]
    track = bytearray()
    for (_, pcm), count in zip(clips, frames):
        size = count * rate // FPS * 2
        lead = b"\0" * (int(LEAD * rate) * 2)
        track += (lead + pcm)[:size].ljust(size, b"\0")
    part = dest.with_name(dest.stem + ".part.wav")
    with wave.open(str(part), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        # Bớt 20 ms im lặng cuối để số đo làm tròn của FFmpeg không vượt độ dài video.
        w.writeframes(bytes(track[:-(rate // 50) * 2]))
    os.replace(part, dest)
    timed = copy.deepcopy(plan)
    for scene, count, line, shown, (_, pcm) in zip(timed["scenes"], frames, lines, shown_lines, clips):
        scene.update(frames=count, speech=line, caption=shown, speech_seconds=round(LEAD + len(pcm) / 2 / rate, 2))
    info = {"engine": "VieNeu-TTS v3 Turbo", "voice": cfg["voice"], "speed": speed, "takes": result["takes"],
            "seconds": round(time.monotonic() - started, 2), "peak_memory_mb": result.get("peak_memory_mb"),
            "ai_generated": True, "disclosure": DISCLOSURE}
    timed["tts"] = info
    return timed
