"""Giáo án tiếng Anh cho bé 1–6 tuổi. Mỗi ngày hai bài, Chủ nhật ôn cả tuần.

Từ và câu là từ vựng mẫu giáo thông dụng. Không bịa số liệu.
"""

from __future__ import annotations

from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import chu_de

VN = ZoneInfo("Asia/Ho_Chi_Minh")
START = date(2026, 12, 22)
# Ngày không đăng được. Bài của ngày đó dời sang ngày kế tiếp, các ngày sau lùi theo.
DEFERRED = {date(2026, 12, 28)}
DEFERRED_FILE = Path(__file__).resolve().parents[1] / "output" / "bevui" / "hoan-dang.txt"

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
    ("fish", "con-vat", "Fish", "Con cá", "This is a fish.", (206, 236, 255)),
    ("duck", "con-vat", "Duck", "Con vịt", "This is a duck.", (255, 244, 196)),
    ("grapes", "trai-cay", "Grapes", "Chùm nho", "I see grapes.", (236, 220, 255)),
    ("milk", "do-an", "Milk", "Sữa", "This is milk.", (240, 246, 255)),
    ("pink", "mau-sac", "Pink", "Màu hồng", "Pink. This is pink.", (255, 220, 232)),
    ("black", "mau-sac", "Black", "Màu đen", "Black. This is black.", (230, 230, 234)),
    ("four", "so-dem", "Four", "Số bốn", "Four. I see four.", (226, 242, 214)),
    ("five", "so-dem", "Five", "Số năm", "Five. I see five.", (220, 238, 220)),
    ("d", "chu-cai", "D", "Chữ D", "D. D is for duck.", (255, 244, 196)),
    ("e", "chu-cai", "E", "Chữ E", "E. E is for egg.", (255, 246, 220)),
    ("triangle", "hinh-khoi", "Triangle", "Hình tam giác", "This is a triangle.", (255, 232, 210)),
    ("rectangle", "hinh-khoi", "Rectangle", "Hình chữ nhật", "This is a rectangle.", (214, 232, 255)),
    ("baby", "gia-dinh", "Baby", "Em bé", "This is a baby.", (255, 232, 220)),
    ("grandma", "gia-dinh", "Grandma", "Bà", "This is grandma.", (244, 228, 255)),
    ("nose", "co-the", "Nose", "Mũi", "This is my nose.", (255, 228, 220)),
    ("ears", "co-the", "Ears", "Đôi tai", "These are my ears.", (255, 236, 214)),
    ("f", "chu-cai", "F", "Chữ F", "F. F is for fish.", (206, 236, 255)),
    ("g", "chu-cai", "G", "Chữ G", "G. G is for grapes.", (236, 220, 255)),
    ("water", "do-an", "Water", "Nước", "This is water.", (214, 236, 255)),
    ("bread", "do-an", "Bread", "Bánh mì", "This is bread.", (255, 236, 196)),
    ("white", "mau-sac", "White", "Màu trắng", "White. This is white.", (236, 240, 246)),
    ("brown", "mau-sac", "Brown", "Màu nâu", "Brown. This is brown.", (244, 228, 210)),
    ("mouth", "co-the", "Mouth", "Miệng", "This is my mouth.", (255, 228, 220)),
    ("feet", "co-the", "Feet", "Đôi chân", "These are my feet.", (255, 236, 214)),
    ("grandpa", "gia-dinh", "Grandpa", "Ông", "This is grandpa.", (226, 236, 248)),
    ("brother", "gia-dinh", "Brother", "Anh trai", "This is my brother.", (220, 236, 255)),
    ("sun", "thien-nhien", "Sun", "Mặt trời", "This is the sun.", (255, 244, 196)),
    ("moon", "thien-nhien", "Moon", "Mặt trăng", "This is the moon.", (226, 232, 255)),
    ("jump", "hanh-dong", "Jump", "Nhảy", "Jump! Jump!", (226, 245, 214)),
    ("run", "hanh-dong", "Run", "Chạy", "Run! Run!", (255, 236, 214)),
    ("happy", "cam-xuc", "Happy", "Vui", "I am happy.", (255, 244, 196)),
    ("sad", "cam-xuc", "Sad", "Buồn", "I am sad.", (220, 232, 248)),
    ("h", "chu-cai", "H", "Chữ H", "H. H is for hat.", (255, 232, 210)),
    ("i", "chu-cai", "I", "Chữ I", "I. I is for ice cream.", (255, 236, 220)),
    ("rice", "do-an", "Rice", "Cơm", "This is rice.", (255, 246, 220)),
    ("egg", "do-an", "Egg", "Quả trứng", "This is an egg.", (255, 246, 220)),
    ("purple", "mau-sac", "Purple", "Màu tím", "Purple. This is purple.", (236, 224, 255)),
    ("six", "so-dem", "Six", "Số sáu", "Six. I see six.", (226, 242, 214)),
    ("cow", "con-vat", "Cow", "Con bò", "This is a cow.", (236, 240, 230)),
    ("pig", "con-vat", "Pig", "Con heo", "This is a pig.", (255, 228, 232)),
    ("sister", "gia-dinh", "Sister", "Chị gái", "This is my sister.", (255, 228, 236)),
    ("hair", "co-the", "Hair", "Tóc", "This is my hair.", (255, 236, 214)),
    ("rain", "thien-nhien", "Rain", "Mưa", "This is rain.", (214, 228, 245)),
    ("tree", "thien-nhien", "Tree", "Cái cây", "This is a tree.", (220, 242, 214)),
    ("sleep", "hanh-dong", "Sleep", "Ngủ", "Sleep. Sleep.", (226, 232, 255)),
    ("sit", "hanh-dong", "Sit", "Ngồi", "Sit! Sit!", (255, 236, 214)),
    ("hat", "do-dung", "Hat", "Cái mũ", "This is a hat.", (255, 236, 196)),
    ("shoes", "do-dung", "Shoes", "Đôi giày", "These are my shoes.", (230, 236, 248)),
    ("j", "chu-cai", "J", "Chữ J", "J. J is for juice.", (255, 232, 196)),
    ("k", "chu-cai", "K", "Chữ K", "K. K is for kite.", (220, 236, 255)),
    ("juice", "do-an", "Juice", "Nước ép", "This is juice.", (255, 228, 180)),
    ("cake", "do-an", "Cake", "Bánh ngọt", "This is a cake.", (255, 226, 214)),
    ("seven", "so-dem", "Seven", "Số bảy", "Seven. I see seven.", (226, 242, 214)),
    ("eight", "so-dem", "Eight", "Số tám", "Eight. I see eight.", (220, 238, 220)),
    ("horse", "con-vat", "Horse", "Con ngựa", "This is a horse.", (244, 228, 206)),
    ("sheep", "con-vat", "Sheep", "Con cừu", "This is a sheep.", (236, 240, 246)),
    ("flower", "thien-nhien", "Flower", "Bông hoa", "This is a flower.", (255, 228, 236)),
    ("cloud", "thien-nhien", "Cloud", "Đám mây", "This is a cloud.", (220, 234, 250)),
    ("walk", "hanh-dong", "Walk", "Đi bộ", "Walk. Walk.", (226, 242, 214)),
    ("drink", "hanh-dong", "Drink", "Uống", "Drink. Drink.", (214, 236, 255)),
    ("book", "do-dung", "Book", "Quyển sách", "This is a book.", (255, 236, 210)),
    ("cup", "do-dung", "Cup", "Cái cốc", "This is a cup.", (230, 240, 255)),
    ("l", "chu-cai", "L", "Chữ L", "L. L is for lemon.", (255, 244, 180)),
    ("m", "chu-cai", "M", "Chữ M", "M. M is for moon.", (226, 232, 255)),
    ("lemon", "trai-cay", "Lemon", "Quả chanh", "This is a lemon.", (255, 246, 170)),
    ("corn", "do-an", "Corn", "Bắp ngô", "This is corn.", (255, 236, 170)),
    ("nine", "so-dem", "Nine", "Số chín", "Nine. I see nine.", (226, 242, 214)),
    ("ten", "so-dem", "Ten", "Số mười", "Ten. I see ten.", (220, 238, 220)),
    ("goat", "con-vat", "Goat", "Con dê", "This is a goat.", (236, 240, 230)),
    ("chicken", "con-vat", "Chicken", "Con gà", "This is a chicken.", (255, 236, 196)),
    ("leaf", "thien-nhien", "Leaf", "Chiếc lá", "This is a leaf.", (220, 242, 214)),
    ("sky", "thien-nhien", "Sky", "Bầu trời", "This is the sky.", (198, 226, 255)),
    ("clap", "hanh-dong", "Clap", "Vỗ tay", "Clap. Clap.", (255, 236, 214)),
    ("eat", "hanh-dong", "Eat", "Ăn", "Eat. Eat.", (255, 228, 196)),
    ("pencil", "do-dung", "Pencil", "Bút chì", "This is a pencil.", (255, 236, 180)),
    ("bag", "do-dung", "Bag", "Cái cặp", "This is a bag.", (226, 232, 248)),
    ("n", "chu-cai", "N", "Chữ N", "N. N is for nest.", (255, 236, 210)),
    ("o", "chu-cai", "O", "Chữ O", "O. O is for orange.", (255, 220, 170)),
    ("lion", "con-vat", "Lion", "Con sư tử", "This is a lion.", (255, 228, 180)),
    ("elephant", "con-vat", "Elephant", "Con voi", "This is an elephant.", (226, 232, 240)),
    ("nest", "thien-nhien", "Nest", "Tổ chim", "This is a nest.", (244, 228, 196)),
    ("spoon", "do-dung", "Spoon", "Cái thìa", "This is a spoon.", (230, 236, 248)),
    ("soup", "do-an", "Soup", "Súp", "This is soup.", (255, 232, 196)),
    ("mango", "trai-cay", "Mango", "Quả xoài", "This is a mango.", (255, 236, 160)),
    ("monkey", "con-vat", "Monkey", "Con khỉ", "This is a monkey.", (244, 220, 196)),
    ("frog", "con-vat", "Frog", "Con ếch", "This is a frog.", (214, 242, 210)),
    ("gray", "mau-sac", "Gray", "Màu xám", "Gray. This is gray.", (226, 228, 232)),
    ("arm", "co-the", "Arm", "Cánh tay", "This is my arm.", (255, 236, 214)),
    ("stand", "hanh-dong", "Stand", "Đứng", "Stand! Stand!", (226, 242, 214)),
    ("door", "do-dung", "Door", "Cái cửa", "This is a door.", (244, 228, 206)),
    ("p", "chu-cai", "P", "Chữ P", "P. P is for pig.", (255, 228, 232)),
    ("q", "chu-cai", "Q", "Chữ Q", "Q. Q is for queen.", (255, 236, 210)),
    ("bear", "con-vat", "Bear", "Con gấu", "This is a bear.", (244, 228, 206)),
    ("turtle", "con-vat", "Turtle", "Con rùa", "This is a turtle.", (214, 236, 210)),
    ("bed", "do-dung", "Bed", "Cái giường", "This is a bed.", (226, 232, 255)),
    ("window", "do-dung", "Window", "Cửa sổ", "This is a window.", (220, 236, 250)),
    ("noodles", "do-an", "Noodles", "Mì", "I see noodles.", (255, 236, 190)),
    ("cheese", "do-an", "Cheese", "Phô mai", "This is cheese.", (255, 244, 180)),
    ("grass", "thien-nhien", "Grass", "Cỏ", "This is grass.", (214, 236, 196)),
    ("bee", "con-vat", "Bee", "Con ong", "This is a bee.", (255, 244, 170)),
    ("open", "hanh-dong", "Open", "Mở", "Open! Open!", (226, 242, 230)),
    ("close", "hanh-dong", "Close", "Đóng", "Close! Close!", (255, 232, 214)),
    ("car", "xe-co", "Car", "Xe hơi", "This is a car.", (255, 220, 210)),
    ("bus", "xe-co", "Bus", "Xe buýt", "This is a bus.", (255, 236, 170)),
    ("r", "chu-cai", "R", "Chữ R", "R. R is for rabbit.", (255, 230, 240)),
    ("s", "chu-cai", "S", "Chữ S", "S. S is for sun.", (255, 244, 196)),
    ("ant", "con-vat", "Ant", "Con kiến", "This is an ant.", (244, 228, 206)),
    ("snake", "con-vat", "Snake", "Con rắn", "This is a snake.", (214, 236, 196)),
    ("chair", "do-dung", "Chair", "Cái ghế", "This is a chair.", (244, 228, 206)),
    ("table", "do-dung", "Table", "Cái bàn", "This is a table.", (236, 228, 214)),
    ("cookie", "do-an", "Cookie", "Bánh quy", "This is a cookie.", (255, 232, 196)),
    ("rock", "thien-nhien", "Rock", "Hòn đá", "This is a rock.", (226, 228, 232)),
    ("hill", "thien-nhien", "Hill", "Ngọn đồi", "This is a hill.", (214, 236, 196)),
    ("wash", "hanh-dong", "Wash", "Rửa", "Wash! Wash!", (214, 236, 255)),
    ("tooth", "co-the", "Tooth", "Răng", "This is my tooth.", (240, 246, 255)),
    ("train", "xe-co", "Train", "Tàu hỏa", "This is a train.", (220, 232, 248)),
    ("bike", "xe-co", "Bike", "Xe đạp", "This is a bike.", (226, 242, 214)),
    ("plane", "xe-co", "Plane", "Máy bay", "This is a plane.", (214, 232, 255)),
    ("t", "chu-cai", "T", "Chữ T", "T. T is for tiger.", (255, 220, 170)),
    ("u", "chu-cai", "U", "Chữ U", "U. U is for umbrella.", (214, 232, 255)),
    ("tiger", "con-vat", "Tiger", "Con hổ", "This is a tiger.", (255, 220, 170)),
    ("owl", "con-vat", "Owl", "Con cú", "This is an owl.", (236, 220, 196)),
    ("bowl", "do-dung", "Bowl", "Cái bát", "This is a bowl.", (255, 236, 210)),
    ("fork", "do-dung", "Fork", "Cái nĩa", "This is a fork.", (226, 236, 248)),
    ("pear", "trai-cay", "Pear", "Quả lê", "This is a pear.", (226, 242, 180)),
    ("watermelon", "trai-cay", "Watermelon", "Quả dưa hấu", "This is a watermelon.", (214, 236, 196)),
    ("river", "thien-nhien", "River", "Dòng sông", "This is a river.", (198, 228, 255)),
    ("mountain", "thien-nhien", "Mountain", "Ngọn núi", "This is a mountain.", (214, 228, 236)),
    ("smile", "cam-xuc", "Smile", "Cười", "Smile! Smile!", (255, 236, 170)),
    ("hug", "hanh-dong", "Hug", "Ôm", "Hug! Hug!", (255, 224, 214)),
    ("boat", "xe-co", "Boat", "Thuyền", "This is a boat.", (198, 228, 255)),
    ("truck", "xe-co", "Truck", "Xe tải", "This is a truck.", (255, 228, 196)),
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


def deferred_days() -> set[date]:
    days = set(DEFERRED)
    if DEFERRED_FILE.exists():
        for line in DEFERRED_FILE.read_text(encoding="utf-8").splitlines():
            try:
                days.add(date.fromisoformat(line.strip()))
            except ValueError:
                continue
    return days


def defer(when: date) -> None:
    if when in deferred_days():
        return
    DEFERRED_FILE.parent.mkdir(parents=True, exist_ok=True)
    with DEFERRED_FILE.open("a", encoding="utf-8") as handle:
        handle.write(when.isoformat() + "\n")


def day_index(when: date) -> int:
    skipped = sum(1 for day in deferred_days() if START <= day < when)
    return max(0, (when - START).days - skipped)


# Từ ngày này mỗi Short là một chủ đề song ngữ Anh - Việt, dài khoảng 50 giây.
NEW_START = date(2026, 12, 31)


def is_new(when: date) -> bool:
    return when >= NEW_START


def episode_index(when: date) -> int:
    skipped = sum(1 for day in deferred_days() if NEW_START <= day < when)
    return max(0, (when - NEW_START).days - skipped) * 2


def episodes_left(when: date) -> int:
    return max(0, len(chu_de.EPISODES) - episode_index(max(when, NEW_START)))


def lessons_on(when: date) -> list[dict]:
    if is_new(when):
        index = episode_index(when)
        return [dict(ep) for ep in chu_de.EPISODES[index:index + 2]]  # hết kế hoạch thì dừng, không quay vòng
    index = day_index(when) * 2
    return [_lesson(LESSONS[index % len(LESSONS)]), _lesson(LESSONS[(index + 1) % len(LESSONS)])]


def week_lessons(when: date) -> list[dict]:
    monday = when - timedelta(days=when.weekday())
    rows = []
    seen = set()
    skipped = deferred_days()
    for offset in range(7):
        day = monday + timedelta(days=offset)
        if day in skipped:
            continue
        if is_new(when) and not is_new(day):
            continue
        for lesson in lessons_on(day):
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
    elif slug in {"red", "blue", "yellow", "green", "pink", "black", "white", "brown", "purple", "gray"}:
        show = f"This is {word.lower()}."
    elif slug in {"one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten"}:
        show = f"I see {word.lower()}."
    elif slug in {
        "a", "b", "c", "d", "e", "f", "g", "h", "i", "j", "k", "l", "m", "n", "o", "p", "q", "r", "s", "t", "u",
        "grapes", "milk", "water", "bread", "rice", "juice", "corn", "soup", "noodles", "cheese",
        "nose", "ears", "mouth", "feet", "hair", "shoes", "arm", "tooth",
        "mom", "dad", "grandma", "grandpa", "brother", "sister",
        "sun", "moon", "rain", "cloud", "sky", "grass",
        "jump", "run", "happy", "sad", "sleep", "sit", "walk", "drink", "clap", "eat", "stand", "open", "close", "wash", "smile", "hug",
    }:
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
    title = f"{lesson['word']} | {lesson['meaning']} | {lesson['meaning']} tiếng Anh | Bé Vui English"
    return title[:100]


def tags_for(lesson: dict) -> list[str]:
    """Thẻ ngắn để phụ huynh gõ đúng từ. Không nhồi thẻ."""
    return [lesson["word"], lesson["meaning"], f"{lesson['meaning']} tiếng Anh", "học tiếng Anh cho bé"]


def description_for(lesson: dict) -> str:
    return (
        f"{lesson['word']} — {lesson['meaning']}\n"
        f"{lesson['meaning']} tiếng Anh. Học tiếng Anh cho bé.\n"
        f"Bé nhắc lại: {lesson['sentence']}\n\n"
        f"Bé Vui English — Thỏ thầy dạy bé từ 1 đến 6 tuổi.\n"
        f"Ba mẹ mở video, chỉ vào chữ to trên màn hình, và đọc cùng bé.\n"
        f"Video dành cho trẻ em. Nội dung học mà chơi, không có đường link ngoài.\n\n"
        f"#BeVuiEnglish #HocTiengAnhChoBe #TiengAnhMamNon #Shorts"
    )
