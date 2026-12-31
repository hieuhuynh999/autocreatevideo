"""Kiểm tra kỹ thuật video đã dựng.

Nguồn tham khảo: _probe, _loudness, _dark_frames từ us-daily/kiem_dinh.py.
"""

from __future__ import annotations

import re
from io import BytesIO
from pathlib import Path

from PIL import Image, ImageStat

from .config import Blocked, Transient, sha256_file
from .render import FPS, H, W, inside_safe, probe, run

DISCLAIMER = ("QC tự động chỉ kiểm tra kỹ thuật và hồ sơ quyền. Máy không chứng minh hình đúng mẫu áo; "
              "người duyệt phải xem lại trước khi đăng.")


def frame_at(path: Path, second: float) -> Image.Image | None:
    _, out, _ = run(["-v", "error", "-ss", f"{second:.3f}", "-i", path, "-frames:v", "1",
                     "-f", "image2pipe", "-vcodec", "png", "-"], timeout=60, check=False)
    return Image.open(BytesIO(out)).convert("RGB") if out else None


def is_dark(image: Image.Image) -> bool:
    # Chỉ đo phần giữa khung, nơi ít bị lớp chữ che.
    stat = ImageStat.Stat(image.crop((0, 200, W, 640)).convert("L"))
    return stat.mean[0] < 12 or stat.stddev[0] < 4


def loudness(path: Path) -> float | None:
    _, _, text = run(["-i", path, "-vn", "-af", "ebur128", "-f", "null", "-"], timeout=120)
    found = re.findall(r"I:\s+(-?\d+(?:\.\d+)?) LUFS", text)
    return float(found[-1]) if found else None


def layout_problems(layout: list[dict]) -> list[str]:
    if not layout:
        return ["thiếu số đo bố cục chữ"]
    return [f"chữ tràn vùng an toàn: {item['text']}" for item in layout if not inside_safe(item["box"])]


def check(path: Path, plan: dict, meta: dict, settings, rights_check) -> dict:
    """rights_check() ném Blocked nếu SKU hoặc quyền không còn hợp lệ."""
    video = settings["video"]
    problems: list[str] = []
    try:
        rights_check()
    except Blocked as exc:
        problems.append(str(exc))
    problems += layout_problems(meta.get("layout") or [])
    result = {"passed": False, "problems": problems, "disclaimer": DISCLAIMER}
    if not path.is_file():
        problems.append("không có file video")
        return result
    if sha256_file(path) != meta.get("sha256"):
        problems.append("file video khác bản đã render")
    info = probe(path)
    result["media"] = info
    try:
        code, _, err = run(["-v", "error", "-xerror", "-threads", "2", "-i", path, "-f", "null", "-"],
                           settings["limits"]["ffmpeg_timeout_seconds"], check=False)
        if code or err.strip():
            problems.append("không giải mã trọn vẹn video")
    except Transient as exc:
        problems.append(str(exc))
    if info["size"] != (W, H):
        problems.append(f"sai kích thước: {info['size']}")
    if info["codec"] != "h264" or info["pix_fmt"] != "yuv420p" or info["fps"] != FPS:
        problems.append("sai định dạng mã hóa")
    duration = info["duration"] or 0
    expected = sum(s["frames"] for s in plan["scenes"]) / FPS
    if not video["min_seconds"] - 0.05 <= duration <= video["max_seconds"] + 0.05 or abs(duration - expected) > 0.2:
        problems.append(f"sai thời lượng: {duration:.2f}s")
    if info["audio"] != bool(plan.get("voice") or plan.get("tts")):
        problems.append("âm thanh không khớp kế hoạch")
    elif info["audio"]:
        result["loudness_lufs"] = loudness(path)
        if result["loudness_lufs"] is None or not -35 <= result["loudness_lufs"] <= -8:
            problems.append(f"âm lượng bất thường: {result['loudness_lufs']} LUFS")
    start, preview = 0.0, None
    for i, scene in enumerate(plan["scenes"]):
        length = scene["frames"] / FPS
        for share in (0.2, 0.8):
            image = frame_at(path, start + length * share)
            if image is None or is_dark(image):
                problems.append(f"cảnh {i + 1} tối hoặc trống")
                break
            preview = preview or image
        start += length
    if preview is not None:
        preview.save(path.with_name("preview.jpg"), quality=88)
    result["passed"] = not problems
    return result
