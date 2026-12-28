"""Kiểm định video kênh Hiếu Huỳnh Trọng trước khi đăng.

    python kenh-hieu/kiem_dinh.py output/kenh-hieu/YYYY-MM-DD
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import ky_nang
RULES = {
    "dai-iot": {"shape": (1280, 720), "min": 90, "max": 720, "fps": 29},
    "short-iot": {"shape": (1080, 1920), "min": 15, "max": 59, "fps": 29},
}
REQUIRED = {"dai-iot", "short-iot"}
LUFS_RANGE = (-20.0, -9.0)


def _ffmpeg() -> str:
    import imageio_ffmpeg

    return imageio_ffmpeg.get_ffmpeg_exe()


def _probe(path: Path) -> dict:
    proc = subprocess.run([_ffmpeg(), "-i", str(path)], capture_output=True, text=True, errors="replace")
    text = proc.stderr
    info: dict = {"duration": None, "size": None, "audio": "Audio:" in text}
    match = re.search(r"Duration: (\d+):(\d+):(\d+(?:\.\d+)?)", text)
    if match:
        hours, minutes, seconds = match.groups()
        info["duration"] = int(hours) * 3600 + int(minutes) * 60 + float(seconds)
    size = re.search(r"Video:.*?(\d{3,5})x(\d{3,5})", text)
    if size:
        info["size"] = (int(size.group(1)), int(size.group(2)))
    fps = re.search(r"(\d+(?:\.\d+)?) fps", text)
    info["fps"] = float(fps.group(1)) if fps else None
    return info


def _loudness(path: Path) -> float | None:
    proc = subprocess.run(
        [_ffmpeg(), "-i", str(path), "-af", "ebur128", "-vn", "-f", "null", "-"],
        capture_output=True,
        text=True,
        errors="replace",
    )
    found = re.findall(r"I:\s+(-?\d+(?:\.\d+)?) LUFS", proc.stderr)
    return float(found[-1]) if found else None


def _dark_frames(path: Path, duration: float) -> int:
    from PIL import Image, ImageStat

    dark = 0
    for stamp in (0.4, duration / 2, max(0.4, duration - 0.6)):
        proc = subprocess.run(
            [_ffmpeg(), "-ss", f"{stamp:.2f}", "-i", str(path), "-frames:v", "1", "-f", "image2pipe", "-vcodec", "png", "-"],
            capture_output=True,
        )
        if not proc.stdout:
            dark += 1
            continue
        from io import BytesIO

        image = Image.open(BytesIO(proc.stdout)).convert("L")
        if ImageStat.Stat(image).mean[0] < 12:
            dark += 1
    return dark


def _layout_problems(path: Path) -> list[str]:
    file = path.with_suffix(".layout.json")
    if not file.exists():
        return ["thiếu file đo bố cục chữ"]
    layout = json.loads(file.read_text(encoding="utf-8"))
    safe = layout["safe"]
    bad = []
    for item in layout["elements"]:
        x0, y0, x1, y1 = item["box"]
        if x0 < safe[0] or y0 < safe[1] or x1 > safe[2] or y1 > safe[3]:
            bad.append(f"chữ ra ngoài vùng an toàn: «{item['text'][:40]}»")
            if len(bad) >= 3:
                break
    small = [item for item in layout["elements"] if item["kind"] == "caption" and item["size"] < layout["caption_min"]]
    if small:
        bad.append(f"chữ chạy cỡ {min(item['size'] for item in small)}, dưới {layout['caption_min']}")
    if not any(item["kind"] == "caption" for item in layout["elements"]):
        bad.append("không có chữ chạy")
    stage = layout.get("stage")
    band = layout.get("caption_band")
    if not stage or not band:
        bad.append("thiếu vùng hình mô phỏng hoặc vùng chữ")
    else:
        if band[1] < stage[3]:
            bad.append("vùng chữ đè lên vùng hình")
        for item in layout["elements"]:
            if item["kind"] != "caption":
                continue
            x0, y0, x1, y1 = item["box"]
            if y0 < stage[3] or x0 < band[0] - 8 or x1 > band[2] + 8 or y1 > band[3] + 8:
                bad.append(f"chữ chạy đè lên hình: «{item['text'][:40]}»")
                break
    bad.extend(layout.get("warnings") or [])
    spoken = path.with_suffix(".txt")
    if spoken.exists():
        text = spoken.read_text(encoding="utf-8")
        if "…" in text:
            bad.append("lời đọc bị rút gọn bằng dấu ba chấm")
        if "Trên hình" not in text:
            bad.append("lời đọc chưa mô tả hình đang hiện")
    return bad


def _stage_motion(path: Path, duration: float, stage) -> list[str]:
    from io import BytesIO

    from PIL import Image, ImageChops, ImageStat

    if not stage or not duration:
        return ["không đo được chuyển động của hình"]
    shots = []
    for stamp in (duration * 0.25, duration * 0.25 + 0.8, duration * 0.62, duration * 0.62 + 0.8):
        proc = subprocess.run(
            [_ffmpeg(), "-i", str(path), "-ss", f"{stamp:.2f}", "-frames:v", "1", "-f", "image2pipe", "-vcodec", "png", "-"],
            capture_output=True,
        )
        if not proc.stdout:
            return ["không lấy được khung hình để kiểm tra mô phỏng"]
        image = Image.open(BytesIO(proc.stdout)).convert("RGB")
        shots.append(image.crop(tuple(stage)))
    moved = 0
    for left, right in ((shots[0], shots[1]), (shots[2], shots[3])):
        delta = ImageChops.difference(left, right).convert("L")
        changed = sum(1 for value in delta.get_flattened_data() if value > 18)
        if changed > 80:
            moved += 1
    if moved == 0:
        return ["hình mô phỏng đứng yên, chưa có thao tác"]
    spread = ImageStat.Stat(shots[0].convert("L")).stddev[0]
    if spread < 12:
        return ["vùng hình mô phỏng quá trống"]
    return []


def _slot(item: dict) -> str:
    return Path(item["file"]).stem


def check(folder: Path) -> tuple[bool, str]:
    manifest = folder / "lich.json"
    if not manifest.exists():
        return False, "KIỂM ĐỊNH: thiếu lich.json, chưa có gì để đăng."
    items = json.loads(manifest.read_text(encoding="utf-8"))
    lines = ["KIỂM ĐỊNH TRƯỚC KHI ĐĂNG"]
    blocking = 0
    seen = set()
    for item in items:
        slot = _slot(item)
        seen.add(slot)
        rule = RULES[slot]
        path = Path(item["file"])
        title = item.get("title", "")
        description = item.get("description", "")
        bad: list[str] = []
        if not path.exists():
            bad.append("thiếu file")
        else:
            info = _probe(path)
            length = info["duration"] or 0
            if info["size"] != rule["shape"]:
                bad.append(f"khung {info['size']}, cần {rule['shape'][0]}x{rule['shape'][1]}")
            if length < rule["min"] or length > rule["max"]:
                bad.append(f"dài {length:.0f}s, cần {rule['min']}–{rule['max']}s")
            if not info["fps"] or info["fps"] < rule["fps"]:
                bad.append(f"{info['fps']} fps, cần ít nhất {rule['fps']}")
            if not info["audio"]:
                bad.append("không có tiếng")
            else:
                loud = _loudness(path)
                if loud is None or not (LUFS_RANGE[0] <= loud <= LUFS_RANGE[1]):
                    bad.append(f"độ to {loud} LUFS, cần {LUFS_RANGE[0]:.0f} đến {LUFS_RANGE[1]:.0f}")
            if length and _dark_frames(path, length) >= 2:
                bad.append("hình đen ở nhiều đoạn")
            bad.extend(_layout_problems(path))
            layout_file = path.with_suffix(".layout.json")
            stage = None
            if layout_file.exists():
                stage = json.loads(layout_file.read_text(encoding="utf-8")).get("stage")
            if length:
                bad.extend(_stage_motion(path, length, stage))
        if not title or len(title) > 100:
            bad.append(f"tiêu đề {len(title)} ký tự, cần 1–100")
        if "…" in title or "..." in title:
            bad.append("tiêu đề bị rút gọn")
        for cite in item.get("must_cite") or []:
            if cite not in description:
                bad.append(f"mô tả thiếu nguồn {cite}")
        sources = item.get("sources") or []
        if not sources or any(url not in description for url in sources):
            bad.append("mô tả thiếu đường dẫn nguồn gốc")
        if slot == "short-iot" and "#Shorts" not in description:
            bad.append("Short thiếu #Shorts")
        hook = item.get("hook") or ""
        scored = ky_nang.score_hook(hook) if hook else None
        if not scored or scored["band"] == "WEAK":
            bad.append("hook 15 giây đầu còn yếu" if scored else "thiếu hook")
        pair = ky_nang.lint_pair(title, item.get("thumb") or "")
        bad.extend(pair["issues"])
        thumb_file = Path(item.get("thumb_file") or "")
        if not thumb_file.exists():
            bad.append("thiếu ảnh thumbnail")
        cues_file = path.with_suffix(".cues.json")
        if cues_file.exists():
            cuts = ky_nang.dead_air([tuple(row) for row in json.loads(cues_file.read_text(encoding="utf-8"))])
            if cuts:
                bad.append(f"còn {len(cuts)} khoảng lặng hoặc câu đệm")
        else:
            bad.append("thiếu mốc lời đọc để kiểm khoảng lặng")
        if slot == "dai-iot":
            chapter_file = path.with_name("dai-iot.chapters.txt")
            if not chapter_file.exists() or "00:00" not in description and "0:00" not in description:
                bad.append("video dài thiếu chương bắt đầu từ 0:00")
            elif chapter_file.exists():
                lines_ch = [line for line in chapter_file.read_text(encoding="utf-8").splitlines() if line.strip()]
                if len(lines_ch) < 3:
                    bad.append("video dài cần ít nhất 3 chương")
        mark = "ĐẠT" if not bad else "CHƯA ĐẠT"
        lines.append(f"{slot}: {mark}")
        for problem in bad:
            lines.append(f"  - {problem}")
            blocking += 1
    missing = REQUIRED - seen
    for slot in sorted(missing):
        lines.append(f"{slot}: CHƯA ĐẠT")
        lines.append("  - thiếu video")
        blocking += 1
    lines.append("ĐẠT" if blocking == 0 else "CHƯA ĐẠT")
    return blocking == 0, "\n".join(lines)


def main() -> int:
    if len(sys.argv) < 2:
        print("usage: python kenh-hieu/kiem_dinh.py output/kenh-hieu/YYYY-MM-DD")
        return 1
    ok, report = check(Path(sys.argv[1]))
    print(report)
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
