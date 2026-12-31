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

from PIL import Image, ImageDraw, ImageFilter, ImageFont

from .config import KIT_ROOT, Blocked, LowDisk, Transient, sha256_file, write_json

W, H, FPS = 720, 1280, 24
# Vùng an toàn cho màn hình TikTok: chừa thanh trên, cột nút bên phải và phần mô tả bên dưới.
TOP_ZONE = (40, 120, 680, 566)
LOW_ZONE = (40, 566, 610, 1040)
LEFT, RIGHT, BOTTOM = 48, 604, 1028
TEXT_WIDTH = RIGHT - LEFT - 8
ACCENT = (255, 206, 84)

FONT_DIRS = (KIT_ROOT / "fonts", Path(os.environ.get("WINDIR", r"C:\Windows")) / "Fonts",
             Path("/usr/share/fonts/truetype/dejavu"))
FACES = {"heavy": ("BeVietnamPro-ExtraBold.ttf", "seguibl.ttf", "arialbd.ttf", "DejaVuSans-Bold.ttf"),
         "bold": ("BeVietnamPro-Bold.ttf", "segoeuib.ttf", "arialbd.ttf", "tahomabd.ttf", "DejaVuSans-Bold.ttf"),
         "regular": ("BeVietnamPro-Medium.ttf", "segoeui.ttf", "arial.ttf", "tahoma.ttf", "DejaVuSans.ttf")}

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
    m = re.search(r"rotat(?:e\s*:|ion of)\s*(-?\d+)", text)
    if m and info["size"] and abs(int(m[1])) % 180 == 90:
        info["size"] = info["size"][::-1]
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
    width = TEXT_WIDTH
    face, lines = fit(text, "heavy", 38, 28, width, 3, custom)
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


BREAKS = {"cùng", "với", "do", "nhưng", "để", "và", "mình", "bạn", "thông", "một"}


def split_caption(text: str, limit: int = 50, keep: str = "") -> list[str]:
    """Chia lời đọc thành các đoạn phụ đề ngắn, ưu tiên ngắt ở dấu câu."""
    glue = "\u00a0"
    if keep:
        text = text.replace(keep, keep.replace(" ", glue))

    def cut(part: str) -> list[str]:
        words = part.split(" ")
        if len(part) <= limit or len(words) < 2:
            return [part]
        best, score = 1, 1e9
        for i in range(1, len(words)):
            left = len(" ".join(words[:i]))
            cost = abs(left - len(part) / 2)
            if words[i - 1].endswith(","):
                cost -= len(part) * 0.3
            elif words[i].lower() in BREAKS and words[i - 1].lower() not in ("cho", "cùng", "với", "của"):
                cost -= len(part) * 0.15
            if cost < score:
                best, score = i, cost
        return cut(" ".join(words[:best])) + cut(" ".join(words[best:]))

    sentences = [x for x in re.split(r"(?<=[.!?]) +", " ".join(text.split(" ")).strip()) if x]
    if len(sentences) > 1 and len(sentences[0]) < 14:
        sentences[:2] = [" ".join(sentences[:2])]
    return [c.replace(glue, " ").rstrip(".,") for x in sentences for c in cut(x)]


def _draw(draw, items, text, face, x, y, fill, center=False, stroke=0):
    x0, _, x1, _ = face.getbbox(text)
    left = x - (x1 - x0) / 2 if center else x
    origin = (round(left - x0), round(y))
    draw.text(origin, text, font=face, fill=fill, stroke_width=stroke, stroke_fill=(0, 0, 0, 200))
    items.append({"text": text, "size": face.size, "box": list(draw.textbbox(origin, text, font=face, stroke_width=stroke))})


@lru_cache(maxsize=1)
def _shade() -> Image.Image:
    mask = Image.new("L", (1, H))
    for y in range(H):
        low = min(1.0, max(0.0, (y - 700) / 420)) ** 1.2 * 220
        mask.putpixel((0, y), int(low))
    shade = Image.new("RGBA", (W, H), (8, 8, 12, 0))
    shade.putalpha(mask.resize((W, H)))
    return shade


def _pill(draw, items, text, face, x, y, bg, fg):
    width, height = _width(text, face) + 32, face.size + 20
    draw.rounded_rectangle((x, y, x + width, y + height), height // 2, fill=bg)
    _, y0, _, y1 = face.getbbox("Ấg")
    _draw(draw, items, text, face, x + 16, y + (height - (y1 - y0)) / 2 - y0, fg)
    return width


def _table(draw, items, rows, bottom, custom):
    head, cell = font("regular", 22, custom), font("bold", 30, custom)
    height = 62 + 50 * len(rows)
    top = bottom - height
    draw.rounded_rectangle((LEFT, top, RIGHT, bottom), 20, fill=(15, 15, 20, 175))
    cols = (LEFT + 90, LEFT + 270, LEFT + 450)
    for x, label in zip(cols, ("Size", "Ngực (cm)", "Dài (cm)")):
        _draw(draw, items, label, head, x, top + 14, (210, 210, 215), center=True)
    draw.line((LEFT + 24, top + 50, RIGHT - 24, top + 50), fill=(255, 255, 255, 70), width=2)
    for i, row in enumerate(rows):
        y = top + 60 + i * 50
        for x, value, color in zip(cols, (row["size"], f"{row['chest_cm']:g}", f"{row['length_cm']:g}"),
                                   (ACCENT, "white", "white")):
            _draw(draw, items, value, cell, x, y, color, center=True)
    return top


def overlay(title: str, text: str, dest: Path, demo: bool, custom: str = "", *, product: str = "",
            rows: list | None = None, cta: bool = False) -> list[dict]:
    """Lớp chữ trong suốt đặt trên video toàn màn hình."""
    image = _shade().copy()
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)
    items: list[dict] = []

    y = BOTTOM
    if cta:
        face = font("bold", 26, custom)
        y -= face.size + 20
        _pill(draw, items, "Xem chi tiết trong giỏ hàng", face, LEFT, y, (254, 44, 85, 255), "white")
        y -= 18
    if rows and all(len(r["size"]) <= 5 for r in rows):
        y = _table(draw, items, rows, y, custom) - 20
    elif text:
        face, lines = caption_layout(text, custom)
        step = round(face.size * 1.32)
        y -= step * len(lines)
        shadow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        sdraw = ImageDraw.Draw(shadow)
        for i, line in enumerate(lines):
            _draw(sdraw, [], line, face, LEFT + 4, y + i * step + 3, (0, 0, 0, 230), stroke=3)
            _draw(draw, items, line, face, LEFT + 4, y + i * step, "white", stroke=1)
        image = Image.alpha_composite(image, shadow.filter(ImageFilter.GaussianBlur(5)))
        y -= 14
    if product and not text:
        try:
            face, lines = fit(product, "bold", 30, 22, TEXT_WIDTH, 1, custom)
            y -= face.size + 12
            _draw(draw, items, lines[0], face, LEFT + 2, y, "white", stroke=1)
            y -= 14
        except Blocked:
            pass
    face, lines = fit(title.upper(), "bold", 20, 18, TEXT_WIDTH - 160, 1, custom)
    y -= face.size + 20
    width = _pill(draw, items, lines[0], face, LEFT, y, (*ACCENT, 255), (25, 20, 10))
    if demo:
        _pill(draw, items, "DEMO", face, LEFT + width + 10, y, (214, 48, 49, 230), "white")
    Image.alpha_composite(image, layer).save(dest, compress_level=1)
    return items


def framing_filter(size, mode: str, focus: float | None) -> str:
    """fill: phủ kín màn hình. fit: giữ trọn khung trên nền mờ. auto: tự chọn."""
    w, h = size or (W, H)
    if mode == "auto":
        mode = "fill" if focus is not None or w / h <= 0.8 else "fit"
    if mode == "fill":
        fx = 0.5 if focus is None else focus
        return (f"[0:v]fps={FPS},scale={W}:{H}:force_original_aspect_ratio=increase:force_divisible_by=2:flags=lanczos,"
                f"crop={W}:{H}:'max(0,min(iw-ow,iw*{fx:.3f}-ow/2))':'(ih-oh)/2',setsar=1[v0]")
    return (f"[0:v]fps={FPS},split[a][b];"
            f"[a]scale=180:320:force_original_aspect_ratio=increase,crop=180:320,boxblur=10:2,"
            f"eq=brightness=-0.12,scale={W}:{H},setsar=1[bg];"
            f"[b]scale={W}:{H}:force_original_aspect_ratio=decrease:force_divisible_by=2,setsar=1[fg];"
            "[bg][fg]overlay=(W-w)/2:(H-h)/2[v0]")


def _cues(scene: dict, custom: str, keep: str = "") -> list[tuple[str, float]]:
    """Danh sách (phụ đề, thời điểm bắt đầu) trong một cảnh."""
    if not scene.get("caption"):
        return [(scene["text"], 0.0)]
    chunks = split_caption(scene["caption"], keep=keep)
    if not all(fits(c, custom) for c in chunks):
        return [(scene["text"], 0.0)]
    total, spoken_for = sum(len(c) for c in chunks), scene["speech_seconds"]
    cues, t = [], 0.0
    for c in chunks:
        cues.append((c, t))
        t += spoken_for * len(c) / total
    return cues


def render(plan: dict, sources: list[Path], dest: Path, settings, voice: Path | None = None) -> dict:
    """Dựng từng cảnh, ghép vào .part.mp4 rồi thay thế nguyên tử."""
    from .script import CLOSING, scene_rows

    check_disk(dest.parent, settings)
    dest.parent.mkdir(parents=True, exist_ok=True)
    timeout = settings["limits"]["ffmpeg_timeout_seconds"]
    custom = settings["video"]["font"]
    mode = settings["video"].get("framing", "auto")
    started = time.monotonic()
    stats: dict = {"peak_memory_mb": None}
    scenes = plan["scenes"]
    total = sum(s["frames"] for s in scenes) / FPS
    if voice is not None:
        length = probe(voice)["duration"]
        if not length or length > total:
            raise Blocked("file giọng đọc hỏng hoặc dài hơn video")
    part = dest.with_name(dest.stem + ".part.mp4")
    layout = []
    try:
        with tempfile.TemporaryDirectory(dir=dest.parent, prefix="scenes-", ignore_cleanup_errors=True) as tmp:
            work = Path(tmp)
            names = []
            for i, (scene, source) in enumerate(zip(scenes, sources)):
                last = i == len(scenes) - 1
                rows = scene_rows(scene)
                cues = [(scene["text"], 0.0)] if rows else _cues(scene, custom, plan["product"]["name"])
                graph = [framing_filter(probe(source)["size"], mode, scene.get("focus_x"))]
                inputs = ["-y", "-threads", "2", "-i", Path(source).resolve()]
                for k, (text, start) in enumerate(cues):
                    png = f"s{i}_{k}.png"
                    is_cta = last and (k == len(cues) - 1 or (bool(scene.get("caption")) and text in CLOSING))
                    show = "" if is_cta and text in CLOSING else text
                    layout += overlay(plan["title"], show, work / png, settings.demo, custom,
                                      product=plan["product"]["name"], rows=rows, cta=is_cta)
                    end = cues[k + 1][1] if k + 1 < len(cues) else 1e6
                    inputs += ["-i", png]
                    graph.append(f"[v{k}][{k + 1}:v]overlay=0:0:enable='gte(t,{start:.3f})*lt(t,{end:.3f})'[v{k + 1}]")
                graph.append(f"[v{len(cues)}]format=yuv420p[out]")
                name = f"s{i}.mp4"
                run([*inputs, "-filter_complex", ";".join(graph), "-map", "[out]", "-an", "-sn", "-dn",
                     "-frames:v", scene["frames"], *ENCODE, name], timeout, work, stats)
                names.append(f"file '{name}'")
            (work / "list.txt").write_text("\n".join(names) + "\n", encoding="utf-8")
            args = ["-y", "-f", "concat", "-safe", "1", "-i", "list.txt"]
            if voice is None:
                args += ["-map", "0:v", "-c:v", "copy", "-an"]
            else:
                audio = "loudnorm=I=-16:TP=-1.5:LRA=11,aresample=48000,apad" if plan.get("tts") else "apad"
                args += ["-i", Path(voice).resolve(), "-map", "0:v", "-map", "1:a", "-c:v", "copy",
                         "-af", audio, "-c:a", "aac", "-b:a", "128k", "-t", f"{total:.3f}"]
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
