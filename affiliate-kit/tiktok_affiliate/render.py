"""Dựng video dọc từng cảnh một bằng FFmpeg và Pillow.

Nguồn tham khảo: _ffmpeg và _duration từ us-daily/cat_short.py;
cách tìm font, _wrap, fit và inside_safe từ us-daily/lam_short.py.
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import tempfile
import time
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from .config import Blocked, LowDisk, Transient, sha256_file, write_json

W, H, FPS = 720, 1280, 24
# Vùng an toàn thu nhỏ 2/3 từ bố cục 1080x1920 của lam_short.py.
TOP_ZONE = (40, 150, 680, 566)
LOW_ZONE = (40, 566, 600, 1000)
VIDEO_BOX = (0, 240, 720, 800)  # vùng đặt clip
TEXT_BOX = (56, 820, 584, 990)
BG = (24, 28, 36)
ACCENT = (242, 193, 78)

FONT_DIRS = (Path(os.environ.get("WINDIR", r"C:\Windows")) / "Fonts", Path("/usr/share/fonts/truetype/dejavu"))
FACES = {"bold": ("segoeuib.ttf", "arialbd.ttf", "tahomabd.ttf", "DejaVuSans-Bold.ttf"),
         "regular": ("segoeui.ttf", "arial.ttf", "tahoma.ttf", "DejaVuSans.ttf")}

ENCODE = ["-c:v", "libx264", "-preset", "veryfast", "-crf", "23", "-pix_fmt", "yuv420p", "-threads", "2", "-r", str(FPS)]


def ffmpeg() -> str:
    import imageio_ffmpeg

    return imageio_ffmpeg.get_ffmpeg_exe()


def _peak_mb(proc: subprocess.Popen) -> float | None:
    try:
        if os.name == "nt":
            import ctypes
            from ctypes import wintypes

            class Counters(ctypes.Structure):
                _fields_ = [("cb", wintypes.DWORD), ("faults", wintypes.DWORD)] + [
                    (n, ctypes.c_size_t) for n in ("peak", "ws", "a", "b", "c", "d", "e", "f")]

            counters = Counters()
            counters.cb = ctypes.sizeof(counters)
            ok = ctypes.windll.psapi.GetProcessMemoryInfo(
                wintypes.HANDLE(int(proc._handle)), ctypes.byref(counters), counters.cb)
            return round(counters.peak / 2**20, 1) if ok else None
        import resource

        return round(resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss / 1024, 1)
    except Exception:
        return None


def _communicate_sampled(proc, timeout):
    """Đo RAM riêng của tiến trình này trên Linux."""
    deadline, peak = time.monotonic() + timeout, 0.0
    while True:
        try:
            with open(f"/proc/{proc.pid}/status") as status:
                m = re.search(r"VmHWM:\s+(\d+)", status.read())
            if m:
                peak = max(peak, round(int(m[1]) / 1024, 1))
        except OSError:
            pass
        left = deadline - time.monotonic()
        try:
            out, err = proc.communicate(timeout=max(0.01, min(0.1, left)))
            return out, err, peak
        except subprocess.TimeoutExpired:
            if left <= 0.1:
                raise


def run(args: list, timeout: float = 300, cwd: Path | None = None, stats: dict | None = None, check: bool = True):
    """Chạy một tiến trình FFmpeg, không qua shell."""
    argv = [ffmpeg(), "-hide_banner", "-nostdin", "-filter_threads", "1", "-filter_complex_threads", "1", *map(str, args)]
    proc = subprocess.Popen(argv, shell=False, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    try:
        if stats is not None and os.path.isdir("/proc/self"):
            out, err, peak = _communicate_sampled(proc, timeout)
            if peak:
                stats["peak_memory_mb"] = max(peak, stats.get("peak_memory_mb") or 0)
            stats = None
        else:
            out, err = proc.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        proc.kill()
        proc.communicate()
        raise Transient(f"FFmpeg quá {timeout} giây") from None
    except BaseException:
        proc.kill()
        proc.wait()
        raise
    if stats is not None:
        peak = _peak_mb(proc)
        if peak is not None:
            stats["peak_memory_mb"] = max(peak, stats.get("peak_memory_mb") or 0)
    text = err.decode("utf-8", "replace")
    if check and proc.returncode != 0:
        if "No space left" in text:
            raise LowDisk("ổ đĩa hết chỗ khi render")
        raise Transient("FFmpeg lỗi: " + text.strip()[-400:])
    return proc.returncode, out, text


def probe(path: Path) -> dict:
    """Đọc thông tin video từ stderr của ffmpeg, không cần ffprobe."""
    _, _, text = run(["-i", Path(path).resolve()], timeout=60, check=False)
    info = {"duration": None, "size": None, "fps": None, "codec": None, "pix_fmt": None, "audio": "Audio:" in text}
    m = re.search(r"Duration: (\d+):(\d+):(\d+(?:\.\d+)?)", text)
    if m:
        info["duration"] = int(m[1]) * 3600 + int(m[2]) * 60 + float(m[3])
    line = next((ln for ln in text.splitlines() if "Video:" in ln), "")
    m = re.search(r"Video: (\w+)", line)
    info["codec"] = m[1] if m else None
    m = re.search(r", (\d{2,5})x(\d{2,5})", line)
    info["size"] = (int(m[1]), int(m[2])) if m else None
    m = re.search(r"([\d.]+) fps", line)
    info["fps"] = float(m[1]) if m else None
    m = re.search(r", (yuv\w+|rgb\w*|gbr\w*|nv12|gray\w*)", line)
    info["pix_fmt"] = m[1] if m else None
    return info


def free_gb(folder: Path) -> float:
    folder = Path(folder)
    while not folder.exists():
        folder = folder.parent
    return shutil.disk_usage(folder).free / 2**30


def check_disk(folder: Path, settings) -> None:
    need, have = settings["limits"]["min_free_disk_gb"], free_gb(folder)
    if have < need:
        raise LowDisk(f"ổ đĩa còn {have:.1f} GB, cần ít nhất {need} GB")


def supports_vietnamese(path: str) -> bool:
    try:
        face = ImageFont.truetype(path, 32)
    except OSError:
        return False
    missing = bytes(face.getmask("\U0010fffd"))
    return all(bytes(face.getmask(ch)) not in (b"", missing) for ch in "ăđơưệữợỹ")


@lru_cache(maxsize=None)
def font_path(kind: str, custom: str = "") -> str:
    candidates = [custom] if custom else [str(d / n) for d in FONT_DIRS for n in FACES[kind]]
    for candidate in candidates:
        if Path(candidate).is_file() and supports_vietnamese(candidate):
            return candidate
    raise Blocked("không tìm thấy font hỗ trợ tiếng Việt; đặt video.font trong settings.toml")


@lru_cache(maxsize=128)
def font(kind: str, size: int, custom: str = ""):
    return ImageFont.truetype(font_path(kind, custom), size)


def inside_safe(box) -> bool:
    x0, y0, x1, y1 = box
    if x0 < TOP_ZONE[0] or y0 < TOP_ZONE[1] or y1 > LOW_ZONE[3]:
        return False
    return x1 <= (TOP_ZONE[2] if y1 <= TOP_ZONE[3] else LOW_ZONE[2])


def _width(text, face) -> int:
    x0, _, x1, _ = face.getbbox(text)
    return x1 - x0


def wrap(text: str, face, width: int) -> list[str]:
    if "\n" in text:
        return [line for part in text.split("\n") for line in wrap(part, face, width)]
    lines, current = [], ""
    for word in text.split():
        trial = f"{current} {word}".strip()
        if current and _width(trial, face) > width:
            lines.append(current)
            current = word
        else:
            current = trial
    return lines + [current] if current else lines


def fit(text: str, kind: str, largest: int, smallest: int, width: int, max_lines: int, custom: str = ""):
    """Không cắt bớt chữ: câu quá dài bị từ chối."""
    for size in range(largest, smallest - 1, -2):
        face = font(kind, size, custom)
        lines = wrap(text, face, width)
        if lines and len(lines) <= max_lines and all(_width(ln, face) <= width for ln in lines):
            return face, lines
    raise Blocked(f"chữ quá dài so với khung: {text[:60]}")


def caption_layout(text: str, custom: str = ""):
    width = TEXT_BOX[2] - TEXT_BOX[0]
    face, lines = fit(text, "bold", 40, 28, width, 3, custom)
    # Thu hẹp dần để các dòng cân đối, tránh một từ lẻ ở dòng cuối.
    while len(lines) > 1 and "\n" not in text and width > 200:
        width -= 12
        trial = wrap(text, face, width)
        if len(trial) != len(lines) or any(_width(ln, face) > width for ln in trial):
            break
        lines = trial
    return face, lines


def fits(text: str, custom: str = "") -> bool:
    try:
        caption_layout(text, custom)
        return True
    except Blocked:
        return False


def _draw(draw, items, text, face, x, y, fill, center=False):
    x0, _, x1, _ = face.getbbox(text)
    left = x - (x1 - x0) / 2 if center else x
    origin = (round(left - x0), round(y))
    draw.text(origin, text, font=face, fill=fill)
    items.append({"text": text, "size": face.size, "box": list(draw.textbbox(origin, text, font=face))})


def overlay(title: str, text: str, dest: Path, demo: bool, custom: str = "") -> list[dict]:
    image = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    items: list[dict] = []
    draw.rectangle((40, 168, 48, 212), fill=ACCENT)
    face, lines = fit(title, "bold", 36, 28, 400, 1, custom)
    _draw(draw, items, lines[0], face, 64, 168, ACCENT)
    if demo:
        face = font("bold", 30, custom)
        draw.rounded_rectangle((540, 164, 676, 216), 8, fill=(200, 40, 40))
        _draw(draw, items, "DEMO", face, 608, 172, "white", center=True)
        mark = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        _draw(ImageDraw.Draw(mark), items, "DEMO", font("bold", 120, custom), W / 2, 400, (255, 255, 255, 110), center=True)
        image = Image.alpha_composite(image, mark)
        draw = ImageDraw.Draw(image)
    face, lines = caption_layout(text, custom)
    step = round(face.size * 1.35)
    top = TEXT_BOX[1] + (TEXT_BOX[3] - TEXT_BOX[1] - step * len(lines)) / 2
    for i, line in enumerate(lines):
        _draw(draw, items, line, face, (TEXT_BOX[0] + TEXT_BOX[2]) / 2, top + i * step, "white", center=True)
    image.save(dest)
    return items


def render(plan: dict, sources: list[Path], dest: Path, settings, voice: Path | None = None) -> dict:
    """Dựng từng cảnh, ghép vào .part.mp4 rồi thay thế nguyên tử."""
    check_disk(dest.parent, settings)
    dest.parent.mkdir(parents=True, exist_ok=True)
    timeout = settings["limits"]["ffmpeg_timeout_seconds"]
    custom = settings["video"]["font"]
    started = time.monotonic()
    stats: dict = {"peak_memory_mb": None}
    total = sum(s["frames"] for s in plan["scenes"]) / FPS
    if voice is not None:
        length = probe(voice)["duration"]
        if not length or length > total:
            raise Blocked("file giọng đọc hỏng hoặc dài hơn video")
    x0, y0, x1, y1 = VIDEO_BOX
    bw, bh = x1 - x0, y1 - y0
    color = "0x%02x%02x%02x" % BG
    graph = (
        f"[0:v]fps={FPS},scale={bw}:{bh}:force_original_aspect_ratio=decrease:force_divisible_by=2,setsar=1,"
        f"pad={W}:{H}:{x0}+({bw}-iw)/2:{y0}+({bh}-ih)/2:color={color}[v];"
        "[v][1:v]overlay=0:0,format=yuv420p[out]"
    )
    part = dest.with_name(dest.stem + ".part.mp4")
    layout = []
    try:
        with tempfile.TemporaryDirectory(dir=dest.parent, prefix="scenes-", ignore_cleanup_errors=True) as tmp:
            work = Path(tmp)
            names = []
            for i, (scene, source) in enumerate(zip(plan["scenes"], sources)):
                png, name = f"s{i}.png", f"s{i}.mp4"
                layout += overlay(plan["title"], scene["text"], work / png, settings.demo, custom)
                run(["-y", "-threads", "2", "-i", Path(source).resolve(), "-i", png, "-filter_complex", graph,
                     "-map", "[out]", "-an", "-sn", "-dn", "-frames:v", scene["frames"], *ENCODE, name],
                    timeout, work, stats)
                names.append(f"file '{name}'")
            (work / "list.txt").write_text("\n".join(names) + "\n", encoding="utf-8")
            args = ["-y", "-f", "concat", "-safe", "1", "-i", "list.txt"]
            if voice is None:
                args += ["-map", "0:v", "-c:v", "copy", "-an"]
            else:
                args += ["-i", Path(voice).resolve(), "-map", "0:v", "-map", "1:a", "-c:v", "copy",
                         "-af", "loudnorm=I=-16:TP=-1.5:LRA=11,aresample=48000,apad" if plan.get("tts") else "apad", "-c:a", "aac", "-b:a", "128k", "-t", f"{total:.3f}"]
            run([*args, "-map_metadata", "-1", "-movflags", "+faststart", part.resolve()], timeout, work, stats)
        stats.update(render_seconds=round(time.monotonic() - started, 2), bytes=part.stat().st_size,
                     sha256=sha256_file(part), clip_set=plan["clip_set"], layout=layout)
        if plan.get("tts"):
            stats["timed_plan"] = plan
        # Ghi thông tin trước khi đổi tên để khôi phục được sau crash.
        write_json(dest.with_suffix(".json"), stats)
        os.replace(part, dest)
    except OSError as exc:
        raise Transient(f"lỗi ghi file: {exc}") from exc
    finally:
        part.unlink(missing_ok=True)
    return stats
