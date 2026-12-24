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


def build(day: str) -> Path:
    when = datetime.strptime(day, "%Y-%m-%d").date()
    folder = OUT / day
    folder.mkdir(parents=True, exist_ok=True)
    work = folder / "dai"
    work.mkdir(parents=True, exist_ok=True)
    lessons = giao_an.week_lessons(when)
    clips = []
    layout = []
    intro_lesson = lessons[0]
    image, boxes = ve.long_frame(intro_lesson, "Ôn lại cùng Thỏ thầy", "wave")
    # Khung mở đầu dùng bài đầu tuần, lời chào riêng.
    png = work / "intro.png"
    mp3 = work / "intro.mp3"
    mp4 = work / "intro.mp4"
    image.save(png)
    dung.speak("Hello! Let's learn English with Bunny Teacher.", mp3)
    dung.still_clip(png, mp3, mp4, (1280, 720))
    clips.append(mp4)
    layout.append({"beat": "intro", "boxes": boxes})
    step = 1
    for lesson in lessons:
        for speech, line in (
            (f"{lesson['word']}.", lesson["word"]),
            (lesson["sentence"], lesson["sentence"]),
            (f"Say {lesson['word']}!", "Nhắc lại"),
        ):
            image, boxes = ve.long_frame(lesson, line, ve.pose_for(lesson, 2))
            png = work / f"{step}.png"
            mp3 = work / f"{step}.mp3"
            mp4 = work / f"{step}.mp4"
            image.save(png)
            dung.speak(speech, mp3)
            dung.still_clip(png, mp3, mp4, (1280, 720))
            clips.append(mp4)
            layout.append({"beat": step, "word": lesson["word"], "boxes": boxes})
            step += 1
    image, boxes = ve.long_frame(lessons[-1], "Goodbye!", "goodbye")
    png = work / "end.png"
    mp3 = work / "end.mp3"
    mp4 = work / "end.mp4"
    image.save(png)
    dung.speak("Goodbye! See you tomorrow.", mp3)
    dung.still_clip(png, mp3, mp4, (1280, 720))
    clips.append(mp4)
    raw = work / "raw.mp4"
    final = folder / "dai-tuan.mp4"
    dung.concat(clips, raw)
    # Trẻ cần nghe lại. Lặp phần ôn cho đến khi video dài từ 3 phút, tối đa 3 vòng.
    rounds = 1
    while (kiem_dinh.probe(raw)["duration"] or 0) < 190 and rounds < 3:
        clips.extend(clips[1:-1])
        dung.concat(clips, raw)
        rounds += 1
    dung.loudnorm(raw, final)
    words = ", ".join(lesson["word"] for lesson in lessons)
    title = f"Bé ôn tiếng Anh cả tuần với Thỏ thầy | Bé Vui English"[:100]
    description = (
        f"English words: {words}.\n"
        "Bé ôn lại các từ tiếng Anh đã học trong tuần.\n\n"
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
        "layout": layout,
    }
    (folder / "dai-tuan.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    with (folder / "youtube.txt").open("a", encoding="utf-8") as handle:
        handle.write(f"\n{final.name}\n{title}\n{description}\n")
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
