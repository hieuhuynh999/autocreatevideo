"""Dựng hai Short dọc mỗi ngày cho Bé Vui English. Không đăng YouTube.

    python bevui/lam_short.py
    python bevui/lam_short.py --day 2026-12-22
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
import ve

OUT = ROOT / "output" / "bevui"


def build_one(folder: Path, lesson: dict, name: str) -> dict:
    work = folder / name
    work.mkdir(parents=True, exist_ok=True)
    beats = (
        (f"Look! {lesson['word']}!", lesson["word"], "Nhìn này"),
        (f"{lesson['word']}. {lesson['meaning']}.", lesson["word"], lesson["meaning"]),
        (f"{lesson['word']}. {lesson['word']}. {lesson['word']}.", lesson["word"], "Nhắc lại ba lần"),
        (lesson["sentence"], lesson["sentence"], "Câu của bé"),
        (f"Say {lesson['word']}!", lesson["word"], "Bé nói theo nhé"),
    )
    clips = []
    layout = []
    for index, (speech, line, hint) in enumerate(beats, start=1):
        boxes = None
        poses = ("wave", "point", "hop", "point", "wave")
        pose = poses[(index - 1) % len(poses)]
        for frame_i in range(12):
            bounce = (0, -8, -16, -8, 0, 6, 0, -8, -16, -8, 0, 6)[frame_i]
            image, boxes = ve.short_frame(lesson, line, hint, bounce, pose, frame_i)
            image.save(work / f"{index}-{frame_i}.png")
        mp3 = work / f"{index}.mp3"
        mp4 = work / f"{index}.mp4"
        dung.speak(speech, mp3)
        dung.frames_clip(work / f"{index}-%d.png", mp3, mp4, (1080, 1920))
        clips.append(mp4)
        layout.append({"beat": index, "boxes": boxes, "line": line})
    raw = work / "raw.mp4"
    final = folder / f"{name}.mp4"
    dung.concat(clips, raw)
    dung.loudnorm(raw, final)
    meta = {
        "file": final.name,
        "title": giao_an.title_for(lesson),
        "description": giao_an.description_for(lesson),
        "word": lesson["word"],
        "made_for_kids": True,
        "layout": layout,
        "top_zone": [60, 230, 1020, 850],
        "low_zone": [60, 850, 900, 1500],
    }
    (folder / f"{name}.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    return meta


def build(day: str) -> Path:
    when = datetime.strptime(day, "%Y-%m-%d").date()
    folder = OUT / day
    folder.mkdir(parents=True, exist_ok=True)
    metas = []
    for index, lesson in enumerate(giao_an.lessons_on(when), start=1):
        metas.append(build_one(folder, lesson, f"short-{index}"))
    (folder / "lich.json").write_text(json.dumps(metas, ensure_ascii=False, indent=2), encoding="utf-8")
    lines = []
    for meta in metas:
        lines += [meta["file"], meta["title"], meta["description"], ""]
    (folder / "youtube.txt").write_text("\n".join(lines), encoding="utf-8")
    print(f"Đã dựng {len(metas)} Short trong {folder}")
    return folder


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--day", default="")
    args = parser.parse_args()
    day = args.day or giao_an.today().isoformat()
    build(day)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
