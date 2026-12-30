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
    folder = folder.resolve()
    work = folder / name
    work.mkdir(parents=True, exist_ok=True)
    beats = giao_an.speak_beats(lesson)
    clips = []
    layout = []
    stamp = work / "voice.txt"
    # Giọng đã lưu chỉ dùng lại khi đúng lời của bài đang dựng.
    voice_key = "full-en-action-gon\n" + "\n".join(speech for speech, *_rest in beats)
    if not stamp.exists() or stamp.read_text(encoding="utf-8").strip() != voice_key:
        for old in work.glob("*.mp3"):
            old.unlink()
        stamp.write_text(voice_key + "\n", encoding="utf-8")
    for index, (speech, line, hint, lang) in enumerate(beats, start=1):
        if lang != "en":
            raise RuntimeError("Short Bé Vui chỉ được đọc tiếng Anh.")
        boxes = None
        for frame_i in range(ve.FRAMES):
            image, boxes = ve.short_frame(lesson, line, hint, 0, "idle", frame_i, index)
            image.save(work / f"{index}-{frame_i}.png")
        mp3 = work / f"{index}.mp3"
        mp4 = work / f"{index}.mp4"
        if not mp3.exists() or mp3.stat().st_size < 500:
            raw_voice = work / f"{index}-raw.mp3"
            dung.speak(speech, raw_voice, "en")
            if speech == f"{lesson['word']}. {lesson['word']}. {lesson['word']}.":
                dung.trim_edges(raw_voice, mp3, keep=0.75)
            elif speech.startswith("Say "):
                dung.trim_edges(raw_voice, mp3, keep=1.15)
            else:
                dung.trim_pause(raw_voice, mp3, keep=0.75)
            raw_voice.unlink(missing_ok=True)
        dung.frames_clip(work / f"{index}-%d.png", mp3, mp4, (1080, 1920), fps=15)
        clips.append(mp4)
        layout.append({"beat": index, "boxes": boxes, "line": line})
    raw = work / "raw.mp4"
    mixed = work / "mixed.mp4"
    bed = work / "bed.wav"
    final = folder / f"{name}.mp4"
    dung.concat(clips, raw)
    held = work / "held.mp4"
    dung.hold_to(raw, held, 16.5)
    raw = held
    dung.music(bed, 6.0)
    dung.mix_music(raw, bed, mixed)
    dung.loudnorm(mixed, final)
    meta = {
        "file": final.name,
        "title": giao_an.title_for(lesson),
        "description": giao_an.description_for(lesson),
        "word": lesson["word"],
        "tags": giao_an.tags_for(lesson),
        "category": "Giáo dục",
        "video_language": "Tiếng Anh",
        "title_language": "Tiếng Việt",
        "made_for_kids": True,
        "motion": "chu-bay-va-hoa",
        "voice": "full-en",
        "action": "nhan-vat",
        "beats": [{"speech": speech, "line": line, "hint": hint, "lang": lang} for speech, line, hint, lang in beats],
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
    if giao_an.is_new(when):
        import song_ngu

        if not giao_an.chapters_left(when):
            raise RuntimeError("Hết chủ đề mới. Cần viết thêm chặng trong bevui/ke_hoach.txt.")
        # Dựng video dài trước, rồi cắt Short từ chính video đó.
        metas = song_ngu.build_day(folder, giao_an.chapter_on(when))
    else:
        for index, lesson in enumerate(giao_an.lessons_on(when), start=1):
            metas.append(build_one(folder, lesson, f"short-{index}"))
    (folder / "lich.json").write_text(json.dumps(metas, ensure_ascii=False, indent=2), encoding="utf-8")
    lines = []
    for meta in metas:
        lines += [meta["file"], meta["title"], meta["description"], ""]
    (folder / "youtube.txt").write_text("\n".join(lines), encoding="utf-8")
    print(f"Đã dựng {len(metas)} video trong {folder}")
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
