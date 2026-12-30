"""Dựng video dài Chủ nhật: ôn các từ đã học trong tuần. Không đăng YouTube.

    python bevui/lam_dai.py
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))

import dung
import giao_an
import kiem_dinh
import ve

OUT = ROOT / "output" / "bevui"
LONG_FRAMES = 15
PACE = "on-nhip-nhac-lai"


def beat_hold(speech: str) -> float:
    """Giữ khung sau câu đọc để bé kịp nhìn và nhắc lại."""
    if speech.startswith("Say "):
        return 3.2
    if speech.startswith("Look!") or speech.startswith("Goodbye"):
        return 2.6
    if " " in speech.strip().rstrip(".!?"):
        return 2.8
    return 2.4


def render_clip(work: Path, name: str, lesson: dict, line: str, pose: str, speech: str) -> list[list[int]]:
    boxes: list[list[int]] = []
    for frame_i in range(LONG_FRAMES):
        image, boxes = ve.long_frame(lesson, line, pose, frame_i)
        image.save(work / f"{name}-{frame_i}.png")
    mp3 = work / f"{name}.mp3"
    mp4 = work / f"{name}.mp4"
    if not mp3.exists() or mp3.stat().st_size < 500:
        raw_voice = work / f"{name}-raw.mp3"
        dung.speak(speech, raw_voice)
        keep = 1.05 if speech.startswith("Say ") else 0.45
        dung.trim_pause(raw_voice, mp3, keep=keep)
        raw_voice.unlink(missing_ok=True)
    dung.frames_clip(work / f"{name}-%d.png", mp3, mp4, (1280, 720), fps=10)
    held = work / f"{name}-hold.mp4"
    dung.hold_to(mp4, held, beat_hold(speech))
    held.replace(mp4)
    return boxes


def write_thumbnail(path: Path, words: list[str]) -> None:
    """Ảnh thu nhỏ video dài: chữ Ôn cả tuần, Thỏ thầy và ba từ của tuần."""
    from PIL import Image, ImageDraw

    width, height = 1280, 720
    image = Image.new("RGB", (width, height), (255, 236, 170))
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle((28, 28, width - 28, height - 28), radius=36, fill=(255, 250, 242))
    ve._center(draw, "Bé Vui English", 48, ve.font(40), ve.BLUE, width)
    ve._center(draw, "Ôn cả tuần", 100, ve.font(88), ve.INK, width)
    ve.rabbit(draw, 230, 455, 1.55, "wave", 10)
    shown = []
    for word in (words[0], words[len(words) // 2], words[-1]):
        if word not in shown:
            shown.append(word)
    x = 455
    for word in shown:
        face = ve.font(52)
        box = draw.textbbox((0, 0), word, font=face)
        text_w = box[2] - box[0]
        draw.rounded_rectangle((x, 330, x + text_w + 44, 424), radius=24, fill=(255, 228, 196))
        draw.text((x + 22, 346), word, font=face, fill=ve.INK)
        x += text_w + 62
    ve._center(
        draw,
        f"{len(words)} từ để bé nhắc lại cùng Thỏ thầy",
        640,
        ve.font(28, bold=False),
        (90, 80, 96),
        width,
    )
    image.save(path)


def build(day: str) -> Path:
    when = datetime.strptime(day, "%Y-%m-%d").date()
    folder = OUT / day
    folder.mkdir(parents=True, exist_ok=True)
    work = folder / "dai"
    work.mkdir(parents=True, exist_ok=True)
    lessons = giao_an.week_lessons(when)
    if giao_an.is_new(when):
        import song_ngu

        meta = song_ngu.build_long(folder, lessons)
        lines = []
        for name in ("short-1", "short-2"):
            if (folder / f"{name}.json").exists():
                short = json.loads((folder / f"{name}.json").read_text(encoding="utf-8"))
                lines += [short["file"], short["title"], short["description"], ""]
        lines += [meta["file"], meta["title"], meta["description"], ""]
        (folder / "youtube.txt").write_text("\n".join(lines), encoding="utf-8")
        print(f"Đã dựng video dài {folder / meta['file']}")
        return folder
    stamp = work / "pace.txt"
    pace_key = PACE + "\n" + "\n".join(f"{lesson['word']}|{lesson['sentence']}" for lesson in lessons)
    if not stamp.exists() or stamp.read_text(encoding="utf-8").strip() != pace_key:
        for old in [*work.glob("*.mp3"), *work.glob("*.mp4")]:
            old.unlink()
        stamp.write_text(pace_key + "\n", encoding="utf-8")
    clips = []
    layout = []
    intro_lesson = lessons[0]
    first = intro_lesson["word"]
    look = f"Look! {first}!"
    boxes = render_clip(work, "intro", intro_lesson, look, ve.pose_for(intro_lesson, 1), look)
    clips.append(work / "intro.mp4")
    layout.append({"beat": "intro", "boxes": boxes})
    step = 1
    for lesson in lessons:
        action = ve.pose_for(lesson, 2)
        for speech, line, pose in (
            (f"{lesson['word']}.", lesson["word"], action),
            (lesson["sentence"], lesson["sentence"], "point"),
            (f"Say {lesson['word']}!", "Nhắc lại", "cheer"),
        ):
            boxes = render_clip(work, str(step), lesson, line, pose, speech)
            clips.append(work / f"{step}.mp4")
            layout.append({"beat": step, "word": lesson["word"], "boxes": boxes})
            step += 1
    boxes = render_clip(work, "end", lessons[-1], "Goodbye!", "goodbye", "Goodbye! See you tomorrow.")
    clips.append(work / "end.mp4")
    layout.append({"beat": "end", "boxes": boxes})
    raw = work / "raw.mp4"
    final = folder / "dai-tuan.mp4"
    dung.concat(clips, raw)
    # Trẻ cần nghe lại. Lặp phần ôn đến khoảng 5 phút, tối đa 3 vòng.
    rounds = 1
    while (kiem_dinh.probe(raw)["duration"] or 0) < 300 and rounds < 3:
        clips.extend(clips[1:-1])
        dung.concat(clips, raw)
        rounds += 1
    dung.loudnorm(raw, final)
    word_list = [lesson["word"] for lesson in lessons]
    words = ", ".join(word_list)
    title = f"Học tiếng Anh cho bé: ôn {word_list[0]} đến {word_list[-1]} | Bé Vui English"[:100]
    write_thumbnail(folder / "thumbnail-dai.png", word_list)
    description = (
        f"Học tiếng Anh cho bé. Bé ôn {len(word_list)} từ trong tuần: {words}.\n"
        f"English words: {words}.\n\n"
        "Bé Vui English — video dài Chủ nhật để bé ôn từ với Thỏ thầy.\n"
        "Ba mẹ xem cùng bé. Video dành cho trẻ em.\n\n"
        "#BeVuiEnglish #HocTiengAnhChoBe #TiengAnhMamNon"
    )
    meta = {
        "file": final.name,
        "title": title,
        "description": description,
        "words": [lesson["word"] for lesson in lessons],
        "made_for_kids": True,
        "motion": "chu-bay-va-hoa",
        "layout": layout,
    }
    (folder / "dai-tuan.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    lines = []
    for name in ("short-1", "short-2"):
        meta_path = folder / f"{name}.json"
        if meta_path.exists():
            short = json.loads(meta_path.read_text(encoding="utf-8"))
            lines += [short["file"], short["title"], short["description"], ""]
    lines += [final.name, title, description, ""]
    (folder / "youtube.txt").write_text("\n".join(lines), encoding="utf-8")
    print(f"Đã dựng video dài {final}")
    return folder


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--day", default="")
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    day = args.day or giao_an.today().isoformat()
    when = datetime.strptime(day, "%Y-%m-%d").date()
    if when.weekday() != 6 and not args.force:
        print("Video dài chỉ dựng vào Chủ nhật. Thêm --force nếu cần dựng thử.")
        return 0
    build(day)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
