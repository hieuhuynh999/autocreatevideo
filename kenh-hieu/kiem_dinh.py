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
import canh
import ky_nang
import lo_trinh
import noi_dung
RULES = {
    "dai-iot": {"shape": (1280, 720), "min": 510, "max": 600, "fps": 29},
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
        if "trên hình" in text.lower():
            bad.append("lời đọc còn lặp kiểu «Trên hình»")
    return bad


def _parts(scene: dict) -> list[dict]:
    if scene.get("kind") == "outro":
        return []
    return scene.get("steps") or scene.get("items") or []


def _load_plan(path: Path):
    file = path.with_suffix(".canh.json")
    return json.loads(file.read_text(encoding="utf-8")) if file.exists() else None


def scene_problems(plan, is_long: bool = True) -> list[str]:
    """Một giọng Việt, đủ bốn phần, và mỗi hàm có mô phỏng riêng khớp lời."""
    if not plan:
        return ["thiếu kịch bản cảnh"]
    bad = []
    voices = plan.get("voices") or []
    if len(voices) != 1 or not voices[0].startswith("vi-VN"):
        bad.append("phải dùng đúng một giọng đọc tiếng Việt")
    beats = plan.get("beats") or []
    missing = [noi_dung.SECTIONS[s] for s in noi_dung.CORE_SECTIONS if not any(b.get("section") == s for b in beats)]
    if missing:
        bad.append("thiếu phần: " + ", ".join(missing))
    if is_long and not any((b.get("scene") or {}).get("kind") == "code" for b in beats):
        bad.append("thiếu cảnh hướng dẫn code")
    seen = {}
    for b in beats:
        scene, title = b.get("scene") or {}, b.get("title", "")
        if scene.get("kind") not in canh.SCENES:
            bad.append(f"cảnh «{title}» chưa khai báo hình")
            continue
        parts = _parts(scene)
        if any(p.get("icon") and p["icon"] not in canh.ICONS for p in parts):
            bad.append(f"cảnh «{title}» dùng biểu tượng không có")
        if any(p["demo"] not in canh.DEMOS for p in scene.get("steps") or []):
            bad.append(f"cảnh «{title}» dùng mô phỏng không có")
        spoken, cursor = [canh.norm(w) for w in b.get("spoken", "").split()], 0
        for p in ([] if not is_long and b is beats[0] else parts[1:]):
            i = canh.find_cue(p["at"], spoken, cursor) if p.get("at") else None
            if i is None:
                bad.append(f"cảnh «{title}» có bước không khớp lời đọc")
                break
            cursor = i + 1
        if is_long and scene["kind"] == "code":
            for step in scene["steps"]:
                if any(i >= len(scene["code"]) for i in step.get("hl", [])):
                    bad.append(f"cảnh «{title}» trỏ sai dòng code")
                sig = json.dumps({k: v for k, v in step.items() if k not in ("at", "hl", "say", "color")}, sort_keys=True)
                if seen.get(sig, title) != title:
                    bad.append(f"cảnh «{title}» lặp lại mô phỏng của «{seen[sig]}»")
                seen[sig] = title
    return bad


def summary_problems(long_plan, short_plan) -> list[str]:
    """Short phải là bản rút gọn của bài dài, đúng thứ tự và đúng cảnh."""
    if not long_plan or not short_plan:
        return []
    source = long_plan["beats"]
    last = -1
    for b in short_plan["beats"]:
        i = b.get("origin")
        if i is None:
            if b["scene"].get("kind") != "outro":
                return ["Short có cảnh không lấy từ bài dài"]
            continue
        if not (last < i < len(source)) or source[i]["title"] != b["title"] or source[i]["scene"]["kind"] != b["scene"]["kind"]:
            return ["Short không bám theo bài dài"]
        last = i
    return []


def topic_problems(item: dict) -> list[str]:
    """Mỗi ngày một chủ đề mới theo lộ trình."""
    plan = lo_trinh.load()
    lesson_id = item.get("lesson")
    if item.get("title") in noi_dung.published_titles() or any(r["id"] == lesson_id for r in plan["da_lam"]):
        return ["chủ đề này đã đăng rồi"]
    if not any(r["id"] == lesson_id for r in plan["sap_toi"]):
        return ["chủ đề chưa có trong lo-trinh.json"]
    return lo_trinh.problems(plan)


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
        changed = sum(delta.histogram()[19:])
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
            bad.extend(scene_problems(_load_plan(path), slot == "dai-iot"))
            if slot == "short-iot":
                bad.extend(summary_problems(_load_plan(path.with_name("dai-iot.mp4")), _load_plan(path)))
            layout_file = path.with_suffix(".layout.json")
            stage = None
            if layout_file.exists():
                stage = json.loads(layout_file.read_text(encoding="utf-8")).get("stage")
            if length:
                bad.extend(_stage_motion(path, length, stage))
        if slot == "dai-iot":
            bad.extend(topic_problems(item))
        if not title or len(title) > 100:
            bad.append(f"tiêu đề {len(title)} ký tự, cần 1–100")
        if "<" in description or ">" in description or len(description) > 5000:
            bad.append("mô tả có ký tự < > hoặc dài quá 5000 ký tự")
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
