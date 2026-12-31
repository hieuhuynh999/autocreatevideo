"""Kế hoạch video song ngữ Bé Vui English: chuyến phiêu lưu nối tiếp của Thỏ thầy.

Nội dung nằm trong bevui/ke_hoach.txt. Mỗi ngày là một chặng
(# kiểu | tên Việt | tên Anh | phần cắt làm Short, mặc định 1) với một kiểu chơi riêng.
Bốn phần (@) và truyện ngắn (* từ | câu Anh | câu Việt) ghép thành video dài của ngày, và Short được cắt từ một phần trong đó.
Dòng > là câu mở, dòng < là câu kết dẫn sang phần hoặc ngày kế tiếp. Mỗi câu tiếng Anh luôn có câu tiếng Việt đi ngay sau.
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


# Lời dẫn cho hai vòng chơi cuối video dài, mỗi kiểu chơi một câu riêng.
ECHO = {
    "box": ("Let's say what we found!", "Mình cùng nhắc lại những gì đã tìm thấy nhé!"),
    "shadow": ("Now say their names with me!", "Giờ bé đọc tên các bạn cùng mình nhé!"),
    "move": ("Say it and do it with me!", "Vừa nói vừa làm cùng mình nào!"),
    "count": ("Count out loud with me!", "Đếm thật to cùng mình nào!"),
    "riddle": ("Say the answers after me!", "Đọc đáp án theo mình nhé!"),
    "ride": ("Call out what we saw!", "Gọi tên những gì mình đã thấy nào!"),
    "match": ("Your turn to say the words!", "Đến lượt bé nói các từ rồi!"),
    "zoom": ("Repeat after me, little explorer!", "Nhắc lại theo mình nhé, nhà thám hiểm nhí!"),
    "hide": ("Call everyone out of hiding!", "Gọi tất cả ra khỏi chỗ trốn nào!"),
    "silly": ("Say these silly words with me!", "Nói những từ ngộ nghĩnh này cùng mình!"),
    "grow": ("These are magic words. Say them!", "Đây là những từ phép thuật. Nói theo nhé!"),
    "opposite": ("Practice the opposites with me!", "Luyện các cặp trái nghĩa cùng mình nào!"),
    "music": ("Say it to the beat!", "Nói theo nhịp nhạc nào!"),
    "story": ("Let's remember the story words!", "Cùng nhớ lại các từ trong truyện nhé!"),
}
MISSING = {
    "box": ("Uh oh! Something went back in the box!", "Ôi! Có thứ chui lại vào hộp rồi!"),
    "shadow": ("Someone slipped away in the dark!", "Có bạn lẻn đi trong bóng tối rồi!"),
    "move": ("Freeze! Who left the playground?", "Đứng yên! Bạn nào rời sân chơi rồi?"),
    "count": ("The wind blew one group away!", "Gió thổi bay mất một nhóm rồi!"),
    "riddle": ("One answer is missing from the farm!", "Nông trại bị thiếu mất một đáp án!"),
    "ride": ("Look again! What did we drive past?", "Nhìn lại xem! Mình vừa đi qua mất cái gì?"),
    "match": ("A wave washed one away!", "Sóng cuốn trôi mất một thứ rồi!"),
    "zoom": ("Use sharp eyes. What disappeared?", "Dùng đôi mắt tinh nhé. Cái gì biến mất rồi?"),
    "hide": ("Someone is hiding again!", "Lại có bạn đi trốn rồi!"),
    "silly": ("A sneaky one ran off!", "Một bạn tinh nghịch chạy mất rồi!"),
    "grow": ("Poof! The magic hid something!", "Phù! Phép thuật giấu mất một thứ rồi!"),
    "opposite": ("The snow covered one up!", "Tuyết phủ mất một thứ rồi!"),
    "music": ("The lights went off. What's gone?", "Đèn vừa tắt. Cái gì biến mất rồi?"),
    "story": ("A page of the story is missing!", "Câu chuyện bị thiếu mất một trang!"),
}
MISSING_ASK = (("What is missing?", "Cái gì biến mất rồi?"), ("Which one is gone?", "Cái nào đi đâu mất rồi?"),
               ("Can you spot the missing one?", "Bé tìm ra cái bị thiếu không?"))
PARTS = 4


def _load() -> tuple[dict, ...]:
    eps: list[dict] = []
    day, part = 0, 0
    for raw in PLAN.read_text(encoding="utf-8").splitlines():
        raw = raw.strip()
        if not raw:
            continue
        tag = raw[0] if raw[:2] in ("# ", "@ ", "> ", "< ", "* ") else ""
        f = [x.strip() for x in (raw[2:] if tag else raw).split("|")]
        if tag == "#":
            style, chapter, chapter_en = f[:3]
            cut = int(f[3]) if len(f) > 3 else 1
            day, part = day + 1, 0
        elif tag == "@":
            part += 1
            slug, key, meaning, scene, cover, playlist, search = f
            eps.append({"slug": slug, "word": key, "meaning": meaning, "topic": f"kieu-{style}", "scene": scene,
                        "style": style, "cover": cover, "playlist": playlist, "search": search,
                        "chapter": day, "chapter_name": chapter, "chapter_en": chapter_en, "cut": cut,
                        "part": part, "items": [], "story": [], "format": "song-ngu"})
        elif tag == "*":
            eps[-part]["story"].append(f)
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


def chapter_parts(chapter: int) -> list[dict]:
    return [ep for ep in EPISODES if ep["chapter"] == chapter]


def cut_part(chapter: int) -> dict | None:
    """Phần của video dài được cắt ra làm Short."""
    parts = chapter_parts(chapter)
    return parts[parts[0]["cut"] - 1] if parts else None


def playlist_for(ep: dict) -> str:
    return f"{ep['playlist']} | Bé Vui English"


def _fill(item):
    return {"en": item["en"], "vi": item["vi"].lower()}


def script(ep: dict) -> list[dict]:
    """Danh sách cảnh của một phần. Mỗi cảnh gồm các cặp (Anh, Việt)."""
    index = (ep["chapter"] - 1) * PARTS + ep["part"] - 1
    scenes = [{"kind": "hook", "pairs": [tuple(ep["hook"])]}]
    for i, item in enumerate(ep["items"]):
        pairs = [(item["en"], item["vi"]), (item["line"], item["line_vi"])]
        if ep["style"] == "riddle":  # đọc câu đố trước, lật đáp án sau
            pairs.reverse()
        scenes.append({"kind": "item", "item": i, "pairs": pairs})
    target = (index * 3 + 1) % 4
    item = ep["items"][target]
    choices = [i for i in range(4) if i != target][index % 2:][:2]
    choices.insert(index % 3, target)
    ask = tuple(s.format(**_fill(item)) for s in STYLES[ep["style"]][1:])
    yes = tuple(s.format(**_fill(item)) for s in ANSWERS[index % len(ANSWERS)])
    scenes.append({"kind": "quiz", "item": target, "choices": choices, "pairs": [ask]})
    scenes.append({"kind": "answer", "item": target, "choices": choices, "pairs": [yes]})
    scenes.append({"kind": "outro", "pairs": [tuple(ep["end"])]})
    return scenes


GAMES = {
    "clue": ("Listen to the clue and find it!", "Nghe gợi ý rồi tìm nhé!"),
    "truth": ("Is Bunny right? Say yes or no!", "Thỏ nói đúng không? Trả lời đúng hay sai nhé!"),
    "name": ("What is this called in English?", "Cái này tiếng Anh gọi là gì?"),
    "story": ("Now sit back for a little story.", "Giờ bé ngồi nghe một câu chuyện nhỏ nhé."),
    "parade": ("Here comes the big word parade!", "Đoàn diễu hành các từ tới đây!"),
}
RIGHT = ("Yes, that's right!", "Đúng rồi, chính xác!")
WRONG = ("Oops, no! It's {en}!", "Ôi, sai rồi! Phải là {vi}!")


def _fmt(pair, item):
    return tuple(s.format(**_fill(item)) for s in pair)


def long_script(chapter: int, extra: int = 0) -> list[dict]:
    """Các đoạn của video dài. `extra` thêm lượt chơi khi video chưa đủ chín phút."""
    parts = chapter_parts(chapter)
    style = parts[0]["style"]
    items = [it for ep in parts for it in ep["items"]]
    index = {it["en"]: i for i, it in enumerate(items)}
    total = len(items)
    # Thứ tự rải đều các từ, khác nhau theo từng chặng và từng trò.
    order = lambda k: [(chapter * 5 + k * 3 + j * 7) % total for j in range(total)]

    def learn(n):
        ep = parts[n]
        scenes = script(ep)[:-1] if n == PARTS - 1 else script(ep)
        return {"ep": ep, "name": f"{ep['word']} - {ep['meaning']}", "scenes": scenes}

    def game(base, en, vi, intro, scenes):
        ep = dict(parts[base], items=items, part=0, meaning=vi)
        return {"ep": ep, "name": f"{en} - {vi}", "scenes": [{"kind": "hook", "pairs": [intro], "intro": True}] + scenes}

    def word(i):
        return (items[i]["en"], items[i]["vi"])

    echo = [{"kind": "echo", "item": i, "pairs": [word(i)]} for i in (0, 2, 3, 4, 5, 7)]
    clue = []
    for r, i in enumerate([i for i in order(1) if i < 12][:5 + extra]):
        choices = [(i + 5) % 12, (i + 9) % 12]
        choices.insert((chapter + r) % 3, i)
        clue += [{"kind": "quiz", "item": i, "choices": choices, "pairs": [(items[i]["line"], items[i]["line_vi"])]},
                 {"kind": "answer", "item": i, "choices": choices, "pairs": [_fmt(ANSWERS[r % 3], items[i])]}]
    miss = []
    for r in range(4 + extra):
        board = [(r * 5 + j * 3 + chapter) % total for j in range(4)]
        gone = board[(chapter + r * 3) % 4]
        miss += [{"kind": "missing", "item": gone, "choices": board, "pairs": [MISSING_ASK[r % 3]]},
                 {"kind": "found", "item": gone, "choices": board, "pairs": [_fmt(ANSWERS[(chapter + r) % 3], items[gone])]}]
    tale = [{"kind": "tale", "item": index[w], "pairs": [(en, vi)]} for w, en, vi in parts[0]["story"]]
    truth = []
    for r, i in enumerate(order(2)[:6 + extra]):
        right = (chapter + r * 2 + r // 2) % 3 == 0
        said = i if right else (i + 6) % total
        truth += [{"kind": "truth", "item": i, "pairs": [(f"Bunny says: {items[said]['en']}. Is that right?", f"Thỏ nói: {items[said]['vi'].lower()}. Đúng không?")]},
                  {"kind": "verdict", "item": i, "right": right, "pairs": [RIGHT if right else _fmt(WRONG, items[i])]}]
    name = [{"kind": "name", "item": i, "pairs": [word(i)]} for i in order(3)[:6 + extra]]
    parade = [{"kind": "parade", "item": i, "pairs": [word(i)]} for i in range(total)]
    parade.append({"kind": "outro", "pairs": [tuple(parts[-1]["end"])]})
    return [
        learn(0), learn(1),
        game(1, "Say it with me", "Bé nói theo", ECHO[style], echo),
        learn(2),
        game(2, "Listen and find", "Nghe và tìm", GAMES["clue"], clue),
        learn(3),
        game(3, "What is missing?", "Cái gì biến mất?", MISSING[style], miss),
        game(0, "Story time", "Giờ kể chuyện", GAMES["story"], tale),
        game(1, "Yes or no?", "Đúng hay sai?", GAMES["truth"], truth),
        game(2, "Name it", "Gọi tên nào", GAMES["name"], name),
        game(3, "Word parade", "Diễu hành các từ", GAMES["parade"], parade),
    ]


def title_for(ep: dict) -> str:
    for tail in (" | Tiếng Anh cho bé song ngữ", " | Tiếng Anh cho bé", ""):
        title = f"{ep['word']} | {ep['meaning']}{tail}"
        if len(title) <= 100:
            return title
    return title[:100]


def long_title(chapter: int) -> str:
    ep = chapter_parts(chapter)[0]
    head = f"{ep['chapter_en']} | {ep['chapter_name']}"
    for tail in (" | Học tiếng Anh cho bé song ngữ", " | Học tiếng Anh cho bé", ""):
        if len(head + tail) <= 100:
            return head + tail
    return head[:100]


def tags_for(ep: dict) -> list[str]:
    tags = [ep["word"], ep["meaning"], ep["search"], "tiếng Anh cho bé", "tiếng Anh song ngữ cho bé"]
    tags += [item["en"] for item in ep["items"][:2]]
    return list(dict.fromkeys(tags))


def long_tags(chapter: int) -> list[str]:
    parts = chapter_parts(chapter)
    ep = parts[0]
    tags = [ep["chapter_en"], ep["chapter_name"], "học tiếng Anh cho bé", "tiếng Anh song ngữ cho bé"]
    return list(dict.fromkeys(tags + [p["search"] for p in parts]))


def _search(ep) -> str:
    text = ep["search"] if "cho bé" in ep["search"] else ep["search"] + " cho bé"
    return text[0].upper() + text[1:]


def _words(eps) -> str:
    return "\n".join(f"{it['en']} — {it['vi']}: {it['line']} {it['line_vi']}" for ep in eps for it in ep["items"])


FOOT = ("Bé Vui English — Thỏ thầy cùng bé 1 đến 6 tuổi khám phá thế giới.\n"
        "Ba mẹ xem cùng bé và nhắc lại theo Thỏ thầy.\n"
        "Video dành cho trẻ em. Nội dung học mà chơi, không có đường link ngoài.\n\n")


def description_for(ep: dict) -> str:
    return (
        f"{ep['word']} — {ep['meaning']}. {_search(ep)}.\n"
        "Học tiếng Anh song ngữ: một câu tiếng Anh, một câu tiếng Việt ngay sau.\n"
        f"Trích từ video dài chặng {ep['chapter']}: {ep['chapter_name']} trên kênh Bé Vui English.\n\n"
        f"{_words([ep])}\n\n{FOOT}"
        "#BeVuiEnglish #HocTiengAnhChoBe #TiengAnhSongNgu #Shorts"
    )


def long_description(chapter: int, marks: list[str]) -> str:
    parts = chapter_parts(chapter)
    ep = parts[0]
    return (
        f"Học tiếng Anh cho bé song ngữ: {ep['chapter_name']} ({ep['chapter_en']}). {_search(ep)}.\n"
        f"Mỗi câu tiếng Anh có câu tiếng Việt ngay sau. Chặng {chapter} trong chuyến phiêu lưu cùng Thỏ thầy, "
        f"{len(parts) * 4} từ mới, truyện ngắn và trò chơi ôn tập.\n\n"
        + "\n".join(marks) + f"\n\n{_words(parts)}\n\n{FOOT}"
        "#BeVuiEnglish #HocTiengAnhChoBe #TiengAnhSongNgu"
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
        if ep["chapter"] != i // PARTS + 1 or ep["part"] != i % PARTS + 1:
            out.append(f"{w}: mỗi chặng phải có đúng {PARTS} phần")
        if ep["part"] == 1:
            once("tên", ep["chapter_en"], w)
            once("tên Việt", ep["chapter_name"], w)
            known = {it["en"] for e in chapter_parts(ep["chapter"]) for it in e["items"]}
            if len(ep["story"]) < 6:
                out.append(f"Chặng {ep['chapter']}: cần truyện ngắn ít nhất sáu câu")
            for w0, en, _vi in ep["story"]:
                once("câu", en, w)
                if w0 not in known:
                    out.append(f"Chặng {ep['chapter']}: truyện dùng từ lạ '{w0}'")
                if any(ord(ch) > 127 for ch in en):
                    out.append(f"Chặng {ep['chapter']}: câu truyện có ký tự lạ")
            if not 1 <= ep["cut"] < PARTS:
                out.append(f"Chặng {ep['chapter']}: Short phải cắt từ phần 1 hoặc 2")
            if i >= PARTS and EPISODES[i - PARTS]["style"] == ep["style"]:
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
    if len(EPISODES) % PARTS:
        out.append("Chặng cuối chưa đủ bốn phần")
    out += [f"Thiếu hình {e}" for e in sorted(all_art()) if not art_path(e).exists()]
    return out


if __name__ == "__main__":
    from datetime import timedelta

    import giao_an

    errors = problems()
    if not errors:
        day, n = giao_an.NEW_START, 1
        while n <= len(EPISODES) // PARTS:
            if day not in giao_an.deferred_days():
                a = cut_part(n)
                print(f"{day:%d/%m} · Chặng {n} {a['chapter_name']} [{STYLES[a['style']][0]}] · Short: {a['meaning']}")
                n += 1
            day += timedelta(days=1)
    print("\n".join(errors) or "Kế hoạch không có trùng lặp.")
    sys.exit(1 if errors else 0)
