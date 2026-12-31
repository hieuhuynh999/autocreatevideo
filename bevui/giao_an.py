"""Giáo án tiếng Anh cho bé 1–6 tuổi. Mỗi ngày hai bài, Chủ nhật ôn cả tuần.

Từ và câu là từ vựng mẫu giáo thông dụng. Không bịa số liệu.
"""

from __future__ import annotations

from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

VN = ZoneInfo("Asia/Ho_Chi_Minh")
START = date(2026, 12, 22)

# slug, chủ đề, từ tiếng Anh, nghĩa tiếng Việt, câu bé nhắc lại, màu nền
LESSONS = (
    ("hello", "chao-hoi", "Hello", "Xin chào", "Hello! Hello!", (255, 236, 170)),
    ("bye", "chao-hoi", "Goodbye", "Tạm biệt", "Goodbye! Bye-bye!", (186, 225, 255)),
    ("apple", "trai-cay", "Apple", "Quả táo", "This is an apple.", (255, 214, 214)),
    ("banana", "trai-cay", "Banana", "Quả chuối", "This is a banana.", (255, 244, 170)),
    ("orange", "trai-cay", "Orange", "Quả cam", "This is an orange.", (255, 220, 170)),
    ("cat", "con-vat", "Cat", "Con mèo", "This is a cat.", (255, 228, 196)),
    ("dog", "con-vat", "Dog", "Con chó", "This is a dog.", (214, 234, 255)),
    ("rabbit", "con-vat", "Rabbit", "Con thỏ", "This is a rabbit.", (255, 230, 240)),
    ("red", "mau-sac", "Red", "Màu đỏ", "Red. This is red.", (255, 205, 205)),
    ("blue", "mau-sac", "Blue", "Màu xanh dương", "Blue. This is blue.", (198, 224, 255)),
    ("yellow", "mau-sac", "Yellow", "Màu vàng", "Yellow. This is yellow.", (255, 244, 180)),
    ("one", "so-dem", "One", "Số một", "One. I see one.", (232, 245, 210)),
    ("two", "so-dem", "Two", "Số hai", "Two. I see two.", (220, 240, 220)),
    ("three", "so-dem", "Three", "Số ba", "Three. I see three.", (210, 236, 230)),
    ("a", "chu-cai", "A", "Chữ A", "A. A is for apple.", (255, 226, 226)),
    ("b", "chu-cai", "B", "Chữ B", "B. B is for ball.", (226, 236, 255)),
    ("c", "chu-cai", "C", "Chữ C", "C. C is for cat.", (255, 236, 210)),
    ("circle", "hinh-khoi", "Circle", "Hình tròn", "This is a circle.", (255, 228, 240)),
    ("square", "hinh-khoi", "Square", "Hình vuông", "This is a square.", (220, 245, 230)),
    ("star", "hinh-khoi", "Star", "Ngôi sao", "This is a star.", (255, 246, 200)),
    ("mom", "gia-dinh", "Mom", "Mẹ", "This is mom.", (255, 224, 230)),
    ("dad", "gia-dinh", "Dad", "Bố", "This is dad.", (220, 232, 255)),
    ("eyes", "co-the", "Eyes", "Đôi mắt", "These are my eyes.", (230, 240, 255)),
    ("hands", "co-the", "Hands", "Đôi tay", "These are my hands.", (255, 236, 220)),
    ("please", "chao-hoi", "Please", "Làm ơn", "Please. Thank you.", (236, 230, 255)),
    ("thankyou", "chao-hoi", "Thank you", "Cảm ơn", "Thank you!", (230, 255, 236)),
    ("green", "mau-sac", "Green", "Màu xanh lá", "Green. This is green.", (214, 245, 214)),
    ("bird", "con-vat", "Bird", "Con chim", "This is a bird.", (220, 240, 255)),
)


def _lesson(row: tuple) -> dict:
    slug, topic, word, meaning, sentence, color = row
    return {
        "slug": slug,
        "topic": topic,
        "word": word,
        "meaning": meaning,
        "sentence": sentence,
        "color": color,
    }


def day_index(when: date) -> int:
    return max(0, (when - START).days)


def lessons_on(when: date) -> list[dict]:
    index = day_index(when) * 2
    return [_lesson(LESSONS[index % len(LESSONS)]), _lesson(LESSONS[(index + 1) % len(LESSONS)])]


def week_lessons(when: date) -> list[dict]:
    monday = when - timedelta(days=when.weekday())
    rows = []
    seen = set()
    for offset in range(7):
        for lesson in lessons_on(monday + timedelta(days=offset)):
            if lesson["slug"] not in seen:
                seen.add(lesson["slug"])
                rows.append(lesson)
    return rows


def today() -> date:
    return datetime.now(VN).date()


def speak_beats(lesson: dict) -> tuple[tuple[str, str, str, str], ...]:
    """Mỗi nhịp: lời đọc tiếng Anh, chữ trên màn hình, nghĩa tiếng Việt, ngôn ngữ đọc.

    Giọng nói full tiếng Anh. Nghĩa tiếng Việt chỉ hiện trên hình, không đọc.
    """
    word = lesson["word"]
    slug = lesson["slug"]
    meaning = lesson["meaning"]
    if slug in {"hello", "bye", "please", "thankyou"}:
        show = f"{word}!"
    elif slug in {"red", "blue", "yellow", "green"}:
        show = f"This is {word.lower()}."
    elif slug in {"one", "two", "three"}:
        show = f"I see {word.lower()}."
    elif slug in {"a", "b", "c"}:
        show = lesson["sentence"]
    else:
        article = "an" if word[:1].lower() in "aeiou" else "a"
        show = f"This is {article} {word.lower()}."
    return (
        (f"Look! {word}!", word, "Nhìn này", "en"),
        (show, word, meaning, "en"),
        (f"{word}.", word, meaning, "en"),
        (f"{word}. {word}. {word}.", word, "Nhắc lại ba lần", "en"),
        (lesson["sentence"], lesson["sentence"], "Câu của bé", "en"),
        (f"Say {word}!", word, "Bé nói theo nhé", "en"),
        ("Great job!", word, "Giỏi quá", "en"),
    )


def title_for(lesson: dict) -> str:
    title = f"{lesson['word']} | {lesson['meaning']} | Bé học tiếng Anh | Bé Vui English"
    return title[:100]


def tags_for(lesson: dict) -> list[str]:
    """Thẻ ngắn để phụ huynh gõ đúng từ. Không nhồi thẻ."""
    return [lesson["word"], lesson["meaning"], "tiếng Anh cho bé"]


def description_for(lesson: dict) -> str:
    return (
        f"{lesson['word']} — {lesson['meaning']}\n"
        f"Bé nhắc lại: {lesson['sentence']}\n\n"
        f"Bé Vui English — Thỏ thầy dạy bé từ 1 đến 6 tuổi.\n"
        f"Ba mẹ mở video, chỉ vào chữ to trên màn hình, và đọc cùng bé.\n"
        f"Video dành cho trẻ em. Nội dung học mà chơi, không có đường link ngoài.\n\n"
        f"#BeVuiEnglish #HocTiengAnhChoBe #TiengAnhMamNon #Shorts"
    )
