"""Kiểm định gói Bé Vui trước khi mở Studio.

    python bevui/kiem_dinh.py output/bevui/YYYY-MM-DD
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import chu_de
import dung
import giao_an
import ve

LUFS = (-20.0, -9.0)
WATERMARKS = ("veo", "pippit", "canva")


def probe(path: Path) -> dict:
    proc = subprocess.run([dung.ffmpeg(), "-i", str(path)], capture_output=True, text=True, errors="replace")
    text = proc.stderr
    info = {"duration": None, "size": None, "audio": "Audio:" in text, "fps": None}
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


def loudness(path: Path) -> float | None:
    proc = subprocess.run(
        [dung.ffmpeg(), "-i", str(path), "-af", "ebur128", "-vn", "-f", "null", "-"],
        capture_output=True,
        text=True,
        errors="replace",
    )
    found = re.findall(r"I:\s+(-?\d+(?:\.\d+)?) LUFS", proc.stderr)
    return float(found[-1]) if found else None


def _frames_move(video: Path) -> bool:
    """Hai khung cách nhau phải khác nhau, để loại video đứng hình."""
    shots = []
    for stamp in ("1.0", "2.2"):
        dest = video.with_name(video.stem + f"-{stamp}.check.png")
        subprocess.run(
            [dung.ffmpeg(), "-y", "-ss", stamp, "-i", str(video), "-frames:v", "1", str(dest)],
            capture_output=True,
        )
        if dest.exists():
            shots.append(dest.read_bytes())
            dest.unlink(missing_ok=True)
    return len(shots) == 2 and shots[0] != shots[1]


def _frame_gap(video: Path, source: Path) -> float | None:
    """So khung đầu của video với ảnh đã dựng. Lệch lớn nghĩa là file đăng không còn đúng bài."""
    from PIL import Image, ImageChops, ImageStat

    shot = video.with_name(f".{video.stem}-gate.png")
    subprocess.run(
        [dung.ffmpeg(), "-y", "-ss", "0.05", "-i", str(video), "-frames:v", "1", str(shot)],
        capture_output=True,
    )
    if not shot.exists():
        return None
    try:
        drawn = Image.open(source).convert("RGB")
        frame = Image.open(shot).convert("RGB").resize(drawn.size)
        diff = ImageChops.difference(drawn, frame)
        return sum(ImageStat.Stat(diff).mean) / 3
    finally:
        shot.unlink(missing_ok=True)


NEW_SHORT = (40.0, 75.0)
NEW_LONG = (540.0, 890.0)  # từ chín phút, dưới giới hạn 15 phút của kênh chưa xác minh


def _new_day(folder: Path) -> bool:
    try:
        return giao_an.is_new(datetime.strptime(folder.name, "%Y-%m-%d").date())
    except ValueError:
        return False


def _bilingual_errors(name: str, meta: dict) -> list[str]:
    """Mỗi câu tiếng Anh phải có một câu tiếng Việt đọc ngay sau."""
    beats = meta.get("beats") or []
    if meta.get("format") != "song-ngu" or meta.get("voice") != "en-vi":
        return [f"{name}: chưa phải bản song ngữ Anh - Việt"]
    if len(beats) < 20 or len(beats) % 2:
        return [f"{name}: số câu song ngữ chưa đủ hoặc bị lẻ ({len(beats)})"]
    errors = []
    for en, vi in zip(beats[::2], beats[1::2]):
        if en.get("lang") != "en" or vi.get("lang") != "vi" or not en.get("speech") or not vi.get("speech"):
            errors.append(f"{name}: câu tiếng Anh thiếu câu tiếng Việt ngay sau")
            break
        if any(ord(ch) > 127 for ch in en["speech"]):
            errors.append(f"{name}: câu tiếng Anh lẫn chữ khác: {en['speech']}")
            break
    return errors


def _common_errors(name: str, video: Path, meta: dict, size, span) -> list[str]:
    errors = _bilingual_errors(name, meta)
    info = probe(video)
    if info["size"] != size:
        errors.append(f"{name}: khung hình {info['size']} khác {size[0]}x{size[1]}")
    if not info["duration"] or not span[0] <= info["duration"] <= span[1]:
        errors.append(f"{name}: độ dài {info['duration']} ngoài {span[0]:.0f}–{span[1]:.0f} giây")
    if not info["fps"] or info["fps"] < 29:
        errors.append(f"{name}: dưới 29 fps")
    if not info["audio"]:
        errors.append(f"{name}: không có tiếng")
    level = loudness(video)
    if level is None or not LUFS[0] <= level <= LUFS[1]:
        errors.append(f"{name}: độ to {level} ngoài -20 đến -9 LUFS")
    title = meta.get("title") or ""
    if not title or len(title) > 100:
        errors.append(f"{name}: tiêu đề trống hoặc quá 100 ký tự")
    if "dành cho trẻ em" not in (meta.get("description") or "").lower():
        errors.append(f"{name}: mô tả thiếu câu dành cho trẻ em")
    if any(mark in f"{title} {meta.get('description', '')}".lower() for mark in WATERMARKS):
        errors.append(f"{name}: tiêu đề hoặc mô tả còn tên công cụ làm video")
    if not _frames_move(video):
        errors.append(f"{name}: các khung hình gần như đứng yên")
    return errors


def _new_short_errors(folder: Path, name: str) -> list[str]:
    video, meta_path = folder / f"{name}.mp4", folder / f"{name}.json"
    if not video.exists() or not meta_path.exists():
        return [f"Thiếu {name}.mp4 hoặc {name}.json"]
    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    errors = _common_errors(name, video, meta, (1080, 1920), NEW_SHORT)
    episode = chu_de.by_key(meta.get("word") or "")
    if not episode:
        return errors + [f"{name}: chủ đề không có trong bevui/ke_hoach.txt"]
    expected = [line for scene in chu_de.script(episode) for pair in scene["pairs"] for line in pair]
    if [beat.get("speech") for beat in meta.get("beats") or []] != expected:
        errors.append(f"{name}: lời đọc không khớp kịch bản hiện tại")
    source = folder / name / "first.png"
    gap = _frame_gap(video, source) if source.exists() else None
    if gap is None or gap > 8:
        errors.append(f"{name}: hình trong video không khớp khung hình đã dựng")
    return errors


def _new_long_errors(folder: Path) -> list[str]:
    name = "video-dai"
    video, meta_path = folder / f"{name}.mp4", folder / f"{name}.json"
    if not video.exists() or not meta_path.exists():
        return [f"Thiếu {name}.mp4 hoặc {name}.json"]
    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    errors = _common_errors(name, video, meta, (1280, 720), NEW_LONG)
    if not (folder / "thumbnail-dai.png").exists():
        errors.append(f"{name}: thiếu ảnh thu nhỏ")
    if video.stat().st_size > 47_000_000:
        errors.append(f"{name}: file {video.stat().st_size / 1e6:.1f} MB vượt mức 47 MB để tải lên")
    chapter = meta.get("chapter")
    if not chu_de.chapter_parts(chapter):
        return errors + [f"{name}: chặng không có trong bevui/ke_hoach.txt"]
    beats = meta.get("beats") or []
    expected = [line for sec in chu_de.long_script(chapter, meta.get("extra", 0)) for sc in sec["scenes"] for pair in sc["pairs"] for line in pair]
    if [beat.get("speech") for beat in beats] != expected:
        errors.append(f"{name}: lời đọc không khớp kịch bản hiện tại")
    short_path = folder / "short-1.json"
    if short_path.exists():
        short = json.loads(short_path.read_text(encoding="utf-8"))
        cut = short.get("cut_from") or {}
        start, end = cut.get("start", 0), cut.get("end", 0)
        inside = [beat for beat in beats if start <= beat["at"] < end]
        mine = short.get("beats") or []
        same = len(inside) == len(mine) and all(
            x["speech"] == y["speech"] and abs(x["at"] - start - y["at"]) < 0.05 for x, y in zip(inside, mine))
        length = probe(folder / "short-1.mp4")["duration"] if (folder / "short-1.mp4").exists() else 0
        if (cut.get("file") != video.name or short.get("word") != chu_de.cut_part(chapter)["word"]
                or not inside or not same or abs((length or 0) - (end - start)) > 0.5):
            errors.append("short-1: không phải đoạn cắt từ video dài trong ngày")
    return errors


def _short_errors(folder: Path, name: str) -> list[str]:
    if _new_day(folder):
        return _new_short_errors(folder, name)
    errors = []
    video = folder / f"{name}.mp4"
    meta_path = folder / f"{name}.json"
    if not video.exists():
        return [f"Thiếu {name}.mp4"]
    if not meta_path.exists():
        return [f"Thiếu {name}.json"]
    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    info = probe(video)
    if info["size"] != (1080, 1920):
        errors.append(f"{name}: khung hình {info['size']} khác 1080x1920")
    if not info["duration"] or not 15 <= info["duration"] <= 59:
        errors.append(f"{name}: độ dài {info['duration']} ngoài 15–59 giây")
    if not info["fps"] or info["fps"] < 29:
        errors.append(f"{name}: dưới 29 fps")
    if not info["audio"]:
        errors.append(f"{name}: không có tiếng")
    level = loudness(video)
    if level is None or not LUFS[0] <= level <= LUFS[1]:
        errors.append(f"{name}: độ to {level} ngoài -20 đến -9 LUFS")
    title = meta.get("title") or ""
    if not title or len(title) > 100:
        errors.append(f"{name}: tiêu đề trống hoặc quá 100 ký tự")
    word = meta.get("word") or ""
    if word and word.lower() not in title.lower() and word.lower() not in (meta.get("description") or "").lower():
        errors.append(f"{name}: tiêu đề và mô tả không nêu từ {word}")
    if "dành cho trẻ em" not in (meta.get("description") or "").lower():
        errors.append(f"{name}: mô tả thiếu câu dành cho trẻ em")
    if meta.get("motion") != "chu-bay-va-hoa":
        errors.append(f"{name}: chưa có chữ bay nhảy hoặc hóa thành hình")
    if meta.get("voice") != "full-en":
        errors.append(f"{name}: lời đọc chưa full tiếng Anh")
    if meta.get("action") != "nhan-vat":
        errors.append(f"{name}: nhân vật chưa có động tác theo từng nhịp")
    for beat in meta.get("beats") or []:
        if beat.get("lang") != "en":
            errors.append(f"{name}: còn nhịp đọc không phải tiếng Anh")
            break
        speech = beat.get("speech") or ""
        if any(ord(char) > 127 for char in speech):
            errors.append(f"{name}: lời đọc còn chữ không phải tiếng Anh")
            break
    if not _frames_move(video):
        errors.append(f"{name}: các khung hình gần như đứng yên")
    mixed = folder / name / "mixed.mp4"
    if mixed.exists():
        mixed_duration = probe(mixed)["duration"] or 0
        if info["duration"] and abs(info["duration"] - mixed_duration) > 0.6:
            errors.append(f"{name}: độ dài video {info['duration']} lệch bản đã dựng {mixed_duration}")
    source = folder / name / "1-0.png"
    if source.exists():
        gap = _frame_gap(video, source)
        if gap is None or gap > 6:
            errors.append(f"{name}: hình trong video không khớp khung hình đã dựng")
    blob = f"{title} {meta.get('description', '')}".lower()
    if any(mark in blob for mark in WATERMARKS):
        errors.append(f"{name}: tiêu đề hoặc mô tả còn tên công cụ làm video")
    for beat in meta.get("layout") or []:
        for box in beat.get("boxes") or []:
            x0, y0, x1, y1 = box
            if x0 < 40 or y0 < 230 or x1 > 1040 or y1 > 1500:
                errors.append(f"{name}: chữ ra ngoài vùng an toàn ở nhịp {beat.get('beat')}")
                break
            # Mặt trời trang trí: (790, 250)-(1010, 470). Chữ không được đè lên.
            if x1 > 790 and y0 < 470 and y1 > 250 and x0 < 1010:
                errors.append(f"{name}: chữ đè lên mặt trời ở nhịp {beat.get('beat')}")
                break
    lesson = _lesson_named(meta.get("word") or "")
    if lesson and _letters_cover_ears(lesson):
        errors.append(f"{name}: chữ đè lên tai Thỏ thầy trong hai giây đầu")
    if lesson and _letters_cover_picture(lesson):
        errors.append(f"{name}: chữ bay đè lên hình của từ")
    if lesson and _letters_overlap(lesson):
        errors.append(f"{name}: chữ bay đè lên nhau, bé không đọc được từ")
    if lesson and _letter_too_small(lesson):
        errors.append(f"{name}: chữ cái còn nhỏ, bé khó nhìn trong hai giây đầu")
    if lesson and _hop_word_split(lesson):
        errors.append(f"{name}: từ năm hoặc sáu chữ bị tách hàng khi Thỏ thầy nhảy, bé khó đọc")
    if lesson and _phrase_row_broken(lesson):
        errors.append(f"{name}: cụm từ bị tách giữa chữ, bé không đọc được Thank you")
    if lesson and _long_word_row_broken(lesson):
        errors.append(f"{name}: từ dài bị tách giữa chữ, bé khó đọc")
    if lesson:
        for beat in (1, 4, 7):
            action = ve.picture_pose(lesson, beat)
            gaps = [ve.short_point_gap(lesson, phase, beat) for phase in range(ve.FRAMES)]
            gaps = [gap for gap in gaps if gap is not None]
            if not gaps:
                continue
            # Hình đang cầm phải chạm tay. Hình được chỉ được cách ngón tay tối đa 8 px.
            low, high = (-64, 8) if ve._holding(action) else (-2, 8)
            if min(gaps) < low or max(gaps) > high:
                errors.append(f"{name}: tay đang diễn chưa sát hình, cách {max(gaps)} px")
                break
        if lesson["slug"] in ve.NUMBER_SLUGS:
            for beat in (1, 4, 7):
                action = ve.pose_for(lesson, beat)
                if action not in {"point", "hop", "cheer"}:
                    continue
                for phase in range(ve.FRAMES):
                    tip = ve._short_fingertip(action, phase)
                    icon_x, draw_y, scale, _lift = ve.settle_short_picture(lesson, beat, phase)
                    band = (
                        ve._short_apple_row(lesson, icon_x, draw_y, phase, scale, tip[1], beat)
                        if tip
                        else None
                    )
                    if not tip or not band:
                        errors.append(f"{name}: nhóm táo chưa nằm ngang ngón tay")
                        break
                    mid = (band[0] + band[1]) // 2
                    # Nhịp chỉ phải ngang ngón tay. Nhịp nhảy và cổ vũ được hạ khi chữ bay cần chỗ.
                    limit = 12 if action == "point" else 48
                    if abs(mid - tip[1]) > limit:
                        errors.append(f"{name}: quả táo còn nằm dưới tay chỉ, lệch {abs(mid - tip[1])} px")
                        break
                else:
                    continue
                break
    source = folder / name / "1-0.png"
    if lesson and source.exists() and _frame_stale(lesson, source, "Nhìn này", 1):
        errors.append(f"{name}: khung đã dựng chưa khớp bản vẽ hiện tại")
    hop = folder / name / "4-0.png"
    if lesson and hop.exists() and _frame_stale(lesson, hop, "Nhắc lại ba lần", 4):
        errors.append(f"{name}: nhịp nhảy còn để hình của từ rời khỏi chỗ đang diễn")
    cheer = folder / name / "7-0.png"
    if lesson and cheer.exists() and _frame_stale(lesson, cheer, "Giỏi quá", 7):
        errors.append(f"{name}: nhịp cổ vũ còn để hình của từ nằm dưới tay đang giơ")
    return errors


def _frame_stale(lesson: dict, source: Path, hint: str, beat: int) -> bool:
    """Khung đã lưu phải khớp bản vẽ hiện tại, không giữ nhịp cũ."""
    from PIL import Image, ImageChops, ImageStat

    fresh, _boxes = ve.short_frame(lesson, lesson["word"], hint, phase=0, beat=beat)
    saved = Image.open(source).convert("RGB")
    if saved.size != fresh.size:
        return True
    diff = ImageChops.difference(saved, fresh.convert("RGB"))
    return ImageStat.Stat(diff).mean[0] > 0.8


def _lesson_named(word: str) -> dict | None:
    for item in giao_an.LESSONS:
        if item[2] == word:
            return giao_an._lesson(item)
    return None


def _overlaps(left: list[int] | tuple[int, int, int, int], right: tuple[int, int, int, int]) -> bool:
    return left[0] < right[2] and left[2] > right[0] and left[1] < right[3] and left[3] > right[1]


def _letters_cover_ears(lesson: dict) -> bool:
    """Hai giây đầu: chữ bay không được che tai Thỏ thầy."""
    for beat in (1, 2, 4, 5):
        hopping = ve.pose_for(lesson, beat) == "hop"
        hint = "Nhắc lại ba lần" if beat == 4 else "Nhìn này"
        for phase in range(ve.FRAMES):
            _image, boxes = ve.short_frame(lesson, lesson["word"], hint, phase=phase, beat=beat)
            letters = [box for box in boxes if 330 < box[1] < 1000 and box[2] - box[0] < 280]
            ears = ve.short_ears(phase, hopping=hopping)
            if any(_overlaps(letter, ear) for letter in letters for ear in ears):
                return True
    return False


def _letter_too_small(lesson: dict) -> bool:
    """Một chữ cái phải to hơn chữ trong từ dài, nếu không bé không kịp nhìn."""
    letters = [char for char in lesson.get("word", "") if char != " "]
    if len(letters) != 1:
        return False
    spots = ve._letter_layout(lesson["word"], 0, 1)
    return not spots or spots[0]["bubble"] < 150


def _hop_word_split(lesson: dict) -> bool:
    """Từ năm hoặc sáu chữ khi nhảy phải nằm một hàng, không tách thành hai mảnh."""
    letters = [char for char in lesson.get("word", "") if char != " "]
    if len(letters) not in {5, 6}:
        return False
    floor = 72 if len(letters) == 5 else 62
    for beat in range(1, 8):
        if ve.pose_for(lesson, beat) != "hop":
            continue
        for phase in range(ve.FRAMES):
            spots = ve._letter_layout(lesson["word"], phase, beat, hopping=True)
            if len(spots) < len(letters):
                continue
            ys = [spot["y"] for spot in spots]
            if max(ys) - min(ys) > 56:
                return True
            if min(spot["bubble"] for spot in spots) < floor:
                return True
    return False


def _phrase_row_broken(lesson: dict) -> bool:
    """Cụm hai từ phải đọc được: một hàng, hoặc tách đúng khoảng trắng."""
    word = lesson.get("word") or ""
    parts = [part for part in word.split() if part]
    if len(parts) < 2:
        return False
    first = parts[0]
    for beat in range(1, 8):
        hopping = ve.pose_for(lesson, beat) == "hop"
        for phase in range(ve.FRAMES):
            spots = ve._letter_layout(word, phase, beat, hopping=hopping)
            if len(spots) < len(first) + len(parts[1]):
                continue
            ys = [spot["y"] for spot in spots]
            if max(ys) - min(ys) <= 56:
                continue
            ordered = sorted(spots, key=lambda spot: spot["index"])
            top = "".join(spot["char"] for spot in ordered if spot["y"] < (min(ys) + max(ys)) / 2)
            if top != first:
                return True
    return False


def _long_word_row_broken(lesson: dict) -> bool:
    """Từ dài khi không nhảy phải nằm một hàng nếu vừa khung. Khi tách thì tách đúng chỗ đọc được."""
    word = lesson.get("word") or ""
    letters = [char for char in word if char != " "]
    if len(letters) < 7 or " " in word:
        return False
    split = ve.READABLE_SPLITS.get(word)
    for beat in range(1, 8):
        hopping = ve.pose_for(lesson, beat) == "hop"
        for phase in range(ve.FRAMES):
            spots = ve._letter_layout(word, phase, beat, hopping=hopping)
            if len(spots) < len(letters):
                continue
            ys = [spot["y"] for spot in spots]
            wrapped = max(ys) - min(ys) > 56
            if not hopping and not wrapped:
                continue
            # Từ 7 đến 9 chữ vẫn vừa một hàng ở giây đầu. Tách sớm làm bé đọc thành hai mảnh.
            if not hopping and wrapped and len(letters) <= 9:
                return True
            if wrapped and split:
                ordered = sorted(spots, key=lambda spot: spot["index"])
                top = "".join(spot["char"] for spot in ordered if spot["y"] < (min(ys) + max(ys)) / 2)
                if top != word[:split]:
                    return True
    return False


def _letters_overlap(lesson: dict) -> bool:
    """Chữ bay phải tách nhau để phụ huynh và bé đọc được từ."""
    for beat in (1, 2, 3, 4, 5, 6, 7):
        for phase in range(ve.FRAMES):
            if ve.letters_overlap(lesson, beat, phase):
                return True
    return False


def _letters_cover_picture(lesson: dict) -> bool:
    """Chữ bay không được che hình của từ, trừ lúc chữ hóa thành hình."""
    hints = {
        1: "Nhìn này",
        2: "Nhìn này",
        4: "Nhắc lại ba lần",
        5: "Nhìn này",
        6: "Nhìn này",
        7: "Giỏi quá",
    }
    for beat, hint in hints.items():
        for phase in range(ve.FRAMES):
            _image, boxes = ve.short_frame(lesson, lesson["word"], hint, phase=phase, beat=beat)
            letters = [box for box in boxes if 330 < box[1] < 1000 and box[2] - box[0] < 280]
            if not letters:
                continue
            icon_x, draw_y, scale, _lift = ve.settle_short_picture(lesson, beat, phase)
            icon = ve._short_icon_bounds(lesson, icon_x, draw_y, phase, scale, beat)
            if icon and any(_overlaps(letter, icon) for letter in letters):
                return True
    return False


def _long_errors(folder: Path) -> list[str]:
    if _new_day(folder):
        return _new_long_errors(folder)
    video = folder / "dai-tuan.mp4"
    if not video.exists():
        return []
    errors = []
    meta_path = folder / "dai-tuan.json"
    if not meta_path.exists():
        return ["Thiếu dai-tuan.json"]
    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    info = probe(video)
    if info["size"] != (1280, 720):
        errors.append(f"dai-tuan: khung hình {info['size']} khác 1280x720")
    if not info["duration"] or not 180 <= info["duration"] <= 900:
        errors.append(f"dai-tuan: độ dài {info['duration']} ngoài 180–900 giây")
    if not info["audio"]:
        errors.append("dai-tuan: không có tiếng")
    level = loudness(video)
    if level is None or not LUFS[0] <= level <= LUFS[1]:
        errors.append(f"dai-tuan: độ to {level} ngoài -20 đến -9 LUFS")
    if len(meta.get("title") or "") > 100:
        errors.append("dai-tuan: tiêu đề quá 100 ký tự")
    if "dành cho trẻ em" not in (meta.get("description") or "").lower():
        errors.append("dai-tuan: mô tả thiếu câu dành cho trẻ em")
    if meta.get("motion") != "chu-bay-va-hoa":
        errors.append("dai-tuan: nhân vật và hình của từ chưa chuyển động")
    if not _frames_move(video):
        errors.append("dai-tuan: các khung hình gần như đứng yên")
    work = folder / "dai"
    short_beats = []
    for clip in sorted(work.glob("*.mp4")):
        if clip.name in {"raw.mp4"} or clip.stem.endswith("-hold"):
            continue
        if not (clip.stem.isdigit() or clip.stem in {"intro", "end"}):
            continue
        duration = probe(clip)["duration"] or 0
        if duration < 2.2:
            short_beats.append(f"{clip.name} {duration:.2f}s")
    if short_beats:
        errors.append("dai-tuan: nhịp ôn quá nhanh, bé chưa kịp nhắc lại: " + ", ".join(short_beats[:4]))
    source = folder / "dai" / "intro-0.png"
    if source.exists():
        gap = _frame_gap(video, source)
        if gap is None or gap > 6:
            errors.append("dai-tuan: hình trong video không khớp khung hình đã dựng")
    errors += _long_picture_errors(folder, meta)
    return errors


def _long_frame_stale(lesson: dict, source: Path, line: str, pose: str) -> bool:
    """Khung ôn tuần đã lưu phải khớp bản vẽ hiện tại."""
    from PIL import Image, ImageChops, ImageStat

    fresh, _boxes = ve.long_frame(lesson, line, pose, phase=0)
    saved = Image.open(source).convert("RGB")
    if saved.size != fresh.size:
        return True
    diff = ImageChops.difference(saved, fresh.convert("RGB"))
    return ImageStat.Stat(diff).mean[0] > 0.2


def _long_picture_errors(folder: Path, meta: dict) -> list[str]:
    """Hình ôn tuần phải sát tay đang diễn, và khung đã dựng phải là bản vẽ hiện tại."""
    errors = []
    try:
        when = datetime.strptime(folder.name, "%Y-%m-%d").date()
    except ValueError:
        return ["dai-tuan: thư mục không phải ngày đăng"]
    lessons = giao_an.week_lessons(when)
    if not lessons:
        return ["dai-tuan: tuần này chưa có từ để ôn"]
    first = lessons[0]
    intro = folder / "dai" / "intro-0.png"
    if not intro.exists() or _long_frame_stale(first, intro, f"Look! {first['word']}!", ve.pose_for(first, 1)):
        errors.append("dai-tuan: khung mở đầu chưa hiện Look và hình sát tay đang diễn")
    cheer = folder / "dai" / "3-0.png"
    if not cheer.exists() or _long_frame_stale(first, cheer, "Nhắc lại", "cheer"):
        errors.append("dai-tuan: nhịp nhắc lại còn để hình của từ nằm xa tay đang giơ")
    pointed = folder / "dai" / "2-0.png"
    if not pointed.exists() or _long_frame_stale(first, pointed, first["sentence"], "point"):
        errors.append("dai-tuan: nhịp chỉ còn để hình của từ nằm xa ngón tay")
    loose = []
    for lesson in lessons:
        action = ve.pose_for(lesson, 2)
        for pose in dict.fromkeys((action, "point", "cheer")):
            gaps = [ve.long_point_gap(lesson, pose, phase) for phase in range(15)]
            gaps = [gap for gap in gaps if gap is not None]
            if not gaps:
                continue
            # Hình đang cầm phải chạm tay. Ngón tay chỉ được cách hình tối đa 8 px.
            low, high = (-64, 8) if pose == "hold" else (-2, 8)
            if min(gaps) < low or max(gaps) > high:
                loose.append(f"{lesson['word']} {max(gaps)} px")
    if loose:
        errors.append("dai-tuan: tay đang diễn chưa sát hình: " + ", ".join(loose[:4]))
    hanging = []
    for lesson in lessons:
        if lesson["slug"] not in ve.NUMBER_SLUGS:
            continue
        for phase in range(15):
            tip = ve._long_fingertip("point", phase)
            icon_x, icon_y, scale = ve._long_picture(lesson, "point", phase)
            apples = ve._long_apple_bounds(lesson, icon_x, icon_y, phase, scale)
            if not tip or not apples:
                hanging.append(lesson["word"])
                break
            mid = (apples[1] + apples[3]) // 2
            if abs(mid - tip[1]) > 12:
                hanging.append(f"{lesson['word']} {abs(mid - tip[1])} px")
                break
    if hanging:
        errors.append("dai-tuan: quả táo còn nằm dưới bàn tay: " + ", ".join(hanging[:4]))
    words = meta.get("words") or []
    if words and words[0] != first["word"]:
        errors.append("dai-tuan: từ mở đầu không khớp tuần đang ôn")
    return errors


def check(folder: Path) -> tuple[bool, str]:
    errors = []
    if _new_day(folder):
        errors += [f"Kế hoạch: {item}" for item in chu_de.problems()]
        errors += _new_long_errors(folder) + _new_short_errors(folder, "short-1")
        if errors:
            return False, "CHƯA ĐẠT\n" + "\n".join(f"- {item}" for item in errors)
        return True, "ĐẠT. Video dài và Short cắt từ video dài đủ điều kiện local."
    errors += _short_errors(folder, "short-1")
    errors += _short_errors(folder, "short-2")
    errors += _long_errors(folder)
    if errors:
        return False, "CHƯA ĐẠT\n" + "\n".join(f"- {item}" for item in errors)
    extra = " Có video dài tuần." if (folder / "dai-tuan.mp4").exists() else ""
    return True, f"ĐẠT. Hai Short Bé Vui đủ điều kiện local.{extra}"


def main() -> int:
    if len(sys.argv) < 2:
        print("usage: python bevui/kiem_dinh.py output/bevui/YYYY-MM-DD")
        return 1
    passed, verdict = check(Path(sys.argv[1]))
    print(verdict)
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
