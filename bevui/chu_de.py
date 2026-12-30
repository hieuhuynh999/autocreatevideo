"""Kế hoạch Short song ngữ Bé Vui English: chuyến phiêu lưu nối tiếp của Thỏ thầy.

Nội dung nằm trong bevui/ke_hoach.txt. Mỗi ngày là một chặng (#) với một kiểu chơi
riêng, gồm hai video (@) là phần 1 và phần 2. Dòng > là câu mở, dòng < là câu kết
dẫn sang video kế tiếp. Mỗi câu tiếng Anh luôn có câu tiếng Việt đi ngay sau.
Hình lấy từ bộ Noto Emoji 3D (giấy phép OFL), lưu trong bevui/assets/hinh.

    python bevui/chu_de.py    # in kế hoạch và kiểm tra trùng lặp
"""

from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ASSETS = HERE / "assets"
ART = ASSETS / "hinh"
PLAN = HERE / "ke_hoach.txt"


def art_name(emoji: str) -> str:
    return "_".join(f"{ord(ch):x}" for ch in emoji if ord(ch) != 0xFE0F)


def art_path(emoji: str) -> Path:
    return ART / f"{art_name(emoji)}.webp"


# Kiểu chơi: (tên tiếng Việt, câu đố cuối video bằng tiếng Anh, tiếng Việt).
STYLES = {
    "box": ("Mở hộp bí ẩn", "What came out? Find: {en}!", "Cái gì đã chui ra? Tìm {vi} nhé!"),
    "shadow": ("Đoán bóng", "Who was hiding? {en}!", "Ai đã trốn lúc nãy? {vi}!"),
    "move": ("Vận động theo", "Do it again: {en}!", "Làm lại lần nữa: {vi}!"),
    "count": ("Vừa chơi vừa đếm", "Count again and find: {en}!", "Đếm lại và tìm: {vi}!"),
    "riddle": ("Giải câu đố", "Do you remember? {en}!", "Bé còn nhớ không? {vi}!"),
    "ride": ("Chuyến xe khám phá", "Quick, find: {en}!", "Nhanh lên, tìm {vi} nào!"),
    "match": ("Ghép đôi", "Find the pair for: {en}!", "Tìm cặp của {vi} nhé!"),
    "zoom": ("Soi kính lúp", "Look closely for: {en}!", "Nhìn thật kỹ, tìm {vi}!"),
    "hide": ("Trốn tìm", "Seek once more: {en}!", "Tìm thêm lần nữa: {vi}!"),
    "silly": ("Chuyện ngược đời", "Point to: {en}!", "Chỉ vào {vi} nào!"),
    "grow": ("Biến hóa kỳ diệu", "What did it become? {en}!", "Nó đã biến thành gì? {vi}!"),
    "opposite": ("Cặp trái nghĩa", "Which one is {en}?", "Cái nào là {vi}?"),
    "music": ("Nhún nhảy theo nhạc", "Dance over to: {en}!", "Nhảy tới chỗ {vi} nào!"),
    "story": ("Kể chuyện", "What was in the story? {en}!", "Trong truyện có gì? {vi}!"),
}
ANSWERS = (("Yes! {en}!", "Đúng rồi! {vi}!"), ("There it is! {en}!", "Đây rồi! {vi}!"), ("You got it! {en}!", "Bé giỏi quá! {vi}!"))
TOPIC_NAMES = {f"kieu-{k}": v[0] for k, v in STYLES.items()}
MYSTERY = ("box", "shadow", "riddle", "zoom", "hide")
MOTIONS = ("hop", "flap", "slow", "stretch", "shake", "fast", "climb", "roll", "low", "high")
# Từ đã dạy trong các Short một từ đã đăng trước 31/12/2026.
TAUGHT = {"hello", "goodbye", "apple", "banana", "orange", "cat", "dog", "rabbit", "red", "blue", "yellow",
          "one", "two", "three", "a", "b"}


def _load() -> tuple[dict, ...]:
    eps: list[dict] = []
    day, part = 0, 0
    for raw in PLAN.read_text(encoding="utf-8").splitlines():
        raw = raw.strip()
        if not raw:
            continue
        tag = raw[0] if raw[:2] in ("# ", "@ ", "> ", "< ") else ""
        f = [x.strip() for x in (raw[2:] if tag else raw).split("|")]
        if tag == "#":
            style, chapter = f
            day, part = day + 1, 0
        elif tag == "@":
            part += 1
            slug, key, meaning, scene, cover, playlist, search = f
            eps.append({"slug": slug, "word": key, "meaning": meaning, "topic": f"kieu-{style}", "scene": scene,
                        "style": style, "cover": cover, "playlist": playlist, "search": search,
                        "chapter": day, "chapter_name": chapter, "part": part, "items": [], "format": "song-ngu"})
        elif tag in (">", "<"):
            eps[-1]["hook" if tag == ">" else "end"] = f
        else:
            art, en, vi, line, line_vi = f[:5]
            extra = f[5] if len(f) > 5 else ""
            eps[-1]["items"].append({"art": art, "en": en, "vi": vi, "line": line, "line_vi": line_vi,
                                     "prop": "" if extra.isdigit() else extra,
                                     "count": int(extra) if extra.isdigit() else 1})
    return tuple(eps)


EPISODES = _load()
DECOR = ("✨", "⭐", "❓", "☁️", "🌴", "🌲", "🌳", "🐚", "🪸", "🌼", "🌻", "🌙", "🎵", "🎶", "❤️", "🌿")


def by_key(key: str) -> dict | None:
    return next((ep for ep in EPISODES if ep["word"] == key), None)


def playlist_for(ep: dict) -> str:
    return f"{ep['playlist']} | Bé Vui English"


def script(ep: dict, quiz: bool = True) -> list[dict]:
    """Danh sách cảnh. Mỗi cảnh gồm các cặp (Anh, Việt)."""
    index = (ep["chapter"] - 1) * 2 + ep["part"] - 1
    scenes = [{"kind": "hook", "pairs": [tuple(ep["hook"])]}]
    for i, item in enumerate(ep["items"]):
        pairs = [(item["en"], item["vi"]), (item["line"], item["line_vi"])]
        if ep["style"] == "riddle":  # đọc câu đố trước, lật đáp án sau
            pairs.reverse()
        scenes.append({"kind": "item", "item": i, "pairs": pairs})
    if quiz:
        target = (index * 3 + 1) % 4
        item = ep["items"][target]
        choices = [i for i in range(4) if i != target][index % 2:][:2]
        choices.insert(index % 3, target)
        fill = {"en": item["en"], "vi": item["vi"].lower()}
        ask = tuple(s.format(**fill) for s in STYLES[ep["style"]][1:])
        yes = tuple(s.format(**fill) for s in ANSWERS[index % len(ANSWERS)])
        scenes.append({"kind": "quiz", "item": target, "choices": choices, "pairs": [ask]})
        scenes.append({"kind": "answer", "item": target, "choices": choices, "pairs": [yes]})
    scenes.append({"kind": "outro", "pairs": [tuple(ep["end"])]})
    return scenes


def title_for(ep: dict) -> str:
    for tail in (" | Tiếng Anh cho bé song ngữ", " | Tiếng Anh cho bé", ""):
        title = f"{ep['word']} | {ep['meaning']}{tail}"
        if len(title) <= 100:
            return title
    return title[:100]


def tags_for(ep: dict) -> list[str]:
    tags = [ep["word"], ep["meaning"], ep["search"], "tiếng Anh cho bé", "tiếng Anh song ngữ cho bé"]
    tags += [item["en"] for item in ep["items"][:2]]
    return list(dict.fromkeys(tags))


def description_for(ep: dict) -> str:
    lines = "\n".join(f"{it['en']} — {it['vi']}: {it['line']} {it['line_vi']}" for it in ep["items"])
    return (
        f"{ep['word']} — {ep['meaning']}. {ep['search'].capitalize()} cho bé.\n"
        "Học tiếng Anh song ngữ: một câu tiếng Anh, một câu tiếng Việt ngay sau.\n"
        f"Chuyến phiêu lưu cùng Thỏ thầy, chặng {ep['chapter']}: {ep['chapter_name']} (phần {ep['part']}/2).\n\n"
        f"{lines}\n\n"
        "Bé Vui English — Thỏ thầy cùng bé 1 đến 6 tuổi khám phá thế giới.\n"
        "Ba mẹ xem cùng bé và nhắc lại theo Thỏ thầy.\n"
        "Video dành cho trẻ em. Nội dung học mà chơi, không có đường link ngoài.\n\n"
        "#BeVuiEnglish #HocTiengAnhChoBe #TiengAnhSongNgu #Shorts"
    )


def all_art() -> set[str]:
    found = set(DECOR)
    for ep in EPISODES:
        found.add(ep["cover"])
        for it in ep["items"]:
            found.add(it["art"])
            if it["prop"] and it["prop"] not in MOTIONS:
                found.add(it["prop"])
    return found


def problems() -> list[str]:
    """Lỗi kế hoạch: trùng lặp, chặng thiếu phần, hai ngày liền cùng kiểu chơi."""
    out, seen = [], {}

    def once(kind, value, where):
        key = (kind, value.lower())
        if key in seen:
            out.append(f"Trùng {kind} '{value}': {seen[key]} và {where}")
        seen[key] = where

    for i, ep in enumerate(EPISODES):
        w = ep["word"]
        if ep["style"] not in STYLES:
            out.append(f"{w}: kiểu chơi lạ {ep['style']}")
        if ep["chapter"] != i // 2 + 1 or ep["part"] != i % 2 + 1:
            out.append(f"{w}: mỗi chặng phải có đúng hai phần")
        if ep["part"] == 1 and i >= 2 and EPISODES[i - 2]["style"] == ep["style"]:
            out.append(f"Chặng {ep['chapter']} lặp kiểu chơi của ngày trước")
        if len(ep["items"]) != 4 or len(ep.get("hook", [])) != 2 or len(ep.get("end", [])) != 2:
            out.append(f"{w}: cần bốn từ, câu mở và câu kết")
            continue
        for kind, value in (("mã", ep["slug"]), ("tên", w), ("tên Việt", ep["meaning"]),
                            ("câu", ep["hook"][0]), ("câu", ep["end"][0])):
            once(kind, value, w)
        for it in ep["items"]:
            once("từ", it["en"], w)
            once("nghĩa", it["vi"], w)
            once("hình", art_name(it["art"]), w)
            once("câu", it["line"], w)
            if it["en"].lower() in TAUGHT:
                out.append(f"{w}: từ '{it['en']}' đã dạy ở Short cũ")
            if any(ord(c) > 127 for c in it["en"] + it["line"] + ep["hook"][0] + ep["end"][0]):
                out.append(f"{w}: câu tiếng Anh có ký tự lạ")
    if len(EPISODES) % 2:
        out.append("Chặng cuối thiếu phần 2")
    out += [f"Thiếu hình {e}" for e in sorted(all_art()) if not art_path(e).exists()]
    return out


if __name__ == "__main__":
    from datetime import timedelta

    import giao_an

    day, n = giao_an.NEW_START, 0
    while n < len(EPISODES):
        if day not in giao_an.deferred_days():
            a, b = EPISODES[n], EPISODES[n + 1]
            print(f"{day:%d/%m} · Chặng {a['chapter']} {a['chapter_name']} [{STYLES[a['style']][0]}]: {a['meaning']} → {b['meaning']}")
            n += 2
        day += timedelta(days=1)
    errors = problems()
    print("\n".join(errors) or "Kế hoạch không có trùng lặp.")
    sys.exit(1 if errors else 0)
