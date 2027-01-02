"""Soát kịch bản một bài trước khi dựng hình.

    python kenh-hieu/soat_bai.py <mã bài> [--giong] [--anh <thư mục>]
"""

from __future__ import annotations

import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import canh
import kiem_dinh
import ky_nang
import lam_video as L
import noi_dung

WORDS_PER_SECOND = 3.37
BANNED = ("trên hình", "mở khóa", "đột phá", "bí mật", "siêu phẩm", "các bạn ơi", "hôm nay chúng ta sẽ", "…", "...")


def check(lesson_id: str, voice: bool = False, shots: str = "") -> list[str]:
    from PIL import Image, ImageChops

    lesson = noi_dung.lesson_by_id(lesson_id)
    canh.use_board(*lesson.get("board", ("ESP32", "esp")))
    long_plan, short_plan = L.plan(lesson)
    a, b = ({"voices": [L.VOICE], "beats": x} for x in (long_plan, short_plan))
    bad = kiem_dinh.scene_problems(a) + kiem_dinh.scene_problems(b, False) + kiem_dinh.summary_problems(a, b)
    rule = kiem_dinh.RULES["dai-iot"]
    words = sum(len(x["spoken"].split()) for x in long_plan)
    print(f"{lesson_id}: {len(long_plan)} nhịp, {words} từ, ước tính {words / WORDS_PER_SECOND:.0f} giây")
    if len(lesson["long_description"]) > 4200 or any(ch in lesson["long_description"] for ch in "<>"):
        bad.append("mô tả quá dài hoặc có ký tự < >")
    spec, frames = L.LONG, []
    for row in long_plan:
        toks = row["spoken"].split()
        bad += [f"«{row['title']}» có cụm cấm «{w}»" for w in BANNED if w in row["spoken"].lower()]
        if len(toks) > 120:
            bad.append(f"«{row['title']}» dài {len(toks)} từ, nên tách cảnh")
        sc = row["scene"]
        if any(len(line) > 40 for line in sc.get("code", [])) or len(sc.get("code", [])) > 14:
            bad.append(f"«{row['title']}» code quá dài (tối đa 14 dòng, 40 ký tự)")
        if sc["kind"] in ("hub", "cards", "flow", "steps") and len(sc["items"]) > 4:
            bad.append(f"«{row['title']}» quá 4 mục")
        timed = [(j * 0.3, j * 0.3 + 0.27, t) for j, t in enumerate(toks)]
        dur = len(toks) * 0.3 + 0.3
        beat = dict(row, start=10.0, dur=dur, words=timed)
        layout = L.Layout(spec["size"], spec["safe"], spec["cap"][1])
        marks = canh.cue_times(kiem_dinh._parts(sc), timed, dur) or [0.0]
        for k, t0 in enumerate(marks):
            t1 = marks[k + 1] if k + 1 < len(marks) else dur
            at = 10 + max(t0, min(t1 - 0.05, t0 + 1.6))
            try:
                im = L.draw_frame(spec, beat, at, 600, [], layout)
            except Exception as exc:  # noqa: BLE001
                bad.append(f"«{row['title']}» lỗi vẽ: {exc!r}")
                break
            if sc.get("steps") or k == len(marks) - 1:
                frames.append(im)
        else:
            mid = 10 + dur * 0.6
            delta = ImageChops.difference(L.draw_frame(spec, beat, mid, 600, []).crop(spec["stage"]),
                                          L.draw_frame(spec, beat, mid + 0.8, 600, []).crop(spec["stage"]))
            if sum(delta.convert("L").histogram()[19:]) < 80:
                print(f"  lưu ý: «{row['title']}» ít chuyển động")
        s = spec["safe"]
        for e in layout.items.values():
            x0, y0, x1, y1 = e["box"]
            if x0 < s[0] or y0 < s[1] or x1 > s[2] or y1 > s[3]:
                bad.append(f"«{row['title']}» chữ ra ngoài: {e['text']}")
    if shots:
        Path(shots).mkdir(parents=True, exist_ok=True)
        for p in range(0, len(frames), 12):
            sheet = Image.new("RGB", (1920, 1080))
            for j, im in enumerate(frames[p:p + 12]):
                sheet.paste(im.resize((480, 270)), ((j % 4) * 480, (j // 4) * 270))
            sheet.save(Path(shots) / f"{lesson_id}-{p // 12}.jpg", quality=85)
    if voice:
        with tempfile.TemporaryDirectory() as d:
            parts = L.speak([x["spoken"] for x in long_plan], Path(d), "x")
            spans = L.join_audio(parts, Path(d) / "a.wav", spec["gap"])
        total = spans[-1][1]
        print(f"  thời lượng thật: {total:.0f} giây")
        if not rule["min"] + 3 <= total <= rule["max"] - 3:
            bad.append(f"dài {total:.0f} giây, cần {rule['min']}–{rule['max']}")
        cues = [(s0 + p["words"][0][0], s0 + p["words"][-1][1], x["spoken"]) for p, x, (s0, _) in zip(parts, long_plan, spans)]
        bad += [f"khoảng lặng {c}" for c in ky_nang.dead_air(cues)]
        chapters = ky_nang.chapters_from_beats(long_plan, spans)
        print(chapters["text"])
        if not chapters["valid"]:
            bad.append("chương không hợp lệ")
    elif not 1780 <= words <= 1980:
        bad.append(f"{words} từ, nên khoảng 1800–1950 từ")
    return bad


if __name__ == "__main__":
    where = sys.argv[sys.argv.index("--anh") + 1] if "--anh" in sys.argv else ""
    problems = check(sys.argv[1], "--giong" in sys.argv, where)
    print("\n".join(problems) or "Kịch bản ổn")
    raise SystemExit(1 if problems else 0)
