"""Vẽ khung hình Bé Vui: chữ to bay nhảy, hình lớn, vùng an toàn điện thoại."""

from __future__ import annotations

import math
import os
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFont

FONT_CANDIDATES = (
    Path(os.environ.get("WINDIR", r"C:\Windows")) / "Fonts" / "arialbd.ttf",
    Path("/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf"),
    Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
)
FONT_REG = (
    Path(os.environ.get("WINDIR", r"C:\Windows")) / "Fonts" / "arial.ttf",
    Path("/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf"),
    Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),
)

INK = (42, 36, 48)
WHITE = (255, 255, 255)
PINK = (255, 168, 186)
BLUE = (70, 130, 210)
CREAM = (255, 250, 242)
FRAMES = 30


def font(size: int, bold: bool = True) -> ImageFont.FreeTypeFont:
    for path in FONT_CANDIDATES if bold else FONT_REG:
        if path.exists():
            return ImageFont.truetype(str(path), size)
    return ImageFont.load_default()


def _center(draw: ImageDraw.ImageDraw, text: str, y: int, face, fill, width: int) -> tuple[int, int, int, int]:
    box = draw.textbbox((0, 0), text, font=face)
    tw, th = box[2] - box[0], box[3] - box[1]
    x = (width - tw) // 2
    draw.text((x, y), text, font=face, fill=fill)
    return (x, y, x + tw, y + th)


WORD_ACTION = {
    "hello": "wave",
    "bye": "goodbye",
    "please": "look",
    "thankyou": "cheer",
    "apple": "eat",
    "banana": "eat",
    "orange": "eat",
    "a": "eat",
    "cat": "hold",
    "dog": "hold",
    "rabbit": "hold",
    "bird": "hold",
    "c": "hold",
    "red": "point",
    "blue": "point",
    "yellow": "point",
    "green": "point",
    "pink": "point",
    "black": "point",
    "one": "point",
    "two": "point",
    "three": "point",
    "four": "point",
    "five": "point",
    "b": "point",
    "circle": "point",
    "square": "point",
    "star": "cheer",
    "triangle": "point",
    "rectangle": "point",
    "mom": "wave",
    "dad": "wave",
    "baby": "wave",
    "grandma": "wave",
    "eyes": "look",
    "hands": "clap",
    "nose": "look",
    "ears": "look",
    "fish": "hold",
    "duck": "hold",
    "d": "hold",
    "grapes": "eat",
    "milk": "hold",
    "e": "point",
    "f": "hold",
    "g": "eat",
    "water": "hold",
    "bread": "eat",
    "white": "point",
    "brown": "point",
    "mouth": "look",
    "feet": "hop",
    "grandpa": "wave",
    "brother": "wave",
    "sun": "point",
    "moon": "look",
    "jump": "hop",
    "run": "hop",
    "happy": "cheer",
    "sad": "look",
    "h": "point",
    "i": "eat",
    "rice": "eat",
    "egg": "hold",
    "purple": "point",
    "six": "point",
    "cow": "hold",
    "pig": "hold",
    "sister": "wave",
    "hair": "look",
    "rain": "look",
    "tree": "point",
    "sleep": "look",
    "sit": "look",
    "hat": "point",
    "shoes": "hop",
    "j": "hold",
    "k": "point",
    "juice": "hold",
    "cake": "eat",
    "seven": "point",
    "eight": "point",
    "horse": "hold",
    "sheep": "hold",
    "flower": "point",
    "cloud": "look",
    "walk": "hop",
    "drink": "look",
    "book": "point",
    "cup": "hold",
    "l": "hold",
    "m": "look",
    "lemon": "hold",
    "corn": "eat",
    "nine": "point",
    "ten": "point",
    "goat": "hold",
    "chicken": "hold",
    "leaf": "point",
    "sky": "look",
    "clap": "clap",
    "eat": "eat",
    "pencil": "point",
    "bag": "hold",
    "n": "point",
    "o": "point",
    "lion": "hold",
    "elephant": "hold",
    "nest": "point",
    "spoon": "hold",
    "soup": "hold",
    "mango": "eat",
    "monkey": "hold",
    "frog": "hold",
    "gray": "point",
    "arm": "look",
    "stand": "look",
    "door": "point",
    "p": "point",
    "q": "point",
    "bear": "hold",
    "turtle": "hold",
    "bed": "point",
    "window": "point",
    "noodles": "eat",
    "cheese": "eat",
    "grass": "point",
    "bee": "hold",
    "open": "look",
    "close": "look",
    "car": "point",
    "bus": "point",
    "r": "point",
    "s": "point",
    "ant": "hold",
    "snake": "hold",
    "chair": "point",
    "table": "point",
    "cookie": "eat",
    "rock": "point",
    "hill": "point",
    "wash": "look",
    "tooth": "look",
    "train": "point",
    "bike": "point",
    "plane": "point",
    "t": "point",
    "u": "point",
    "tiger": "hold",
    "owl": "hold",
    "bowl": "hold",
    "fork": "hold",
    "pear": "eat",
    "watermelon": "eat",
    "river": "point",
    "mountain": "point",
    "smile": "cheer",
    "hug": "wave",
    "boat": "point",
    "truck": "point",
}


def pose_for(lesson: dict, beat: int) -> str:
    """Mỗi nhịp một động tác. Hai giây đầu nhân vật đã diễn đúng từ."""
    action = WORD_ACTION.get(lesson.get("slug"), "point")
    return {
        1: action,
        2: action,
        3: "point",
        4: "hop",
        5: action,
        6: "wave",
        7: "cheer",
    }.get(beat, "idle")


def picture_pose(lesson: dict, beat: int) -> str:
    """Bài cầm và bài ăn giữ đúng động tác của từ khi bé nhắc lại, nói theo và nghe khen."""
    pose = pose_for(lesson, beat)
    action = WORD_ACTION.get(lesson.get("slug"))
    if action == "hold" and pose == "hop":
        return "holdhop"
    if action == "hold" and pose in {"wave", "cheer"}:
        return "hold"
    if action == "eat" and pose == "hop":
        return "eathop"
    return pose


def _holding(action: str) -> bool:
    return action in {"hold", "holdhop"}


def _eating(action: str) -> bool:
    return action in {"eat", "eathop"}


def _hold_hands(
    draw: ImageDraw.ImageDraw,
    icon_x: int,
    icon_y: int,
    phase: int,
    scale: float,
) -> None:
    """Hai tay đặt lên hình đang cầm. Không che mặt con vật."""
    bob = int(math.sin(phase / 2.2) * 10 * scale)
    squeeze = 5 if phase % 6 < 3 else 0
    cy = icon_y + bob + int(58 * scale)
    radius = max(22, int(28 * scale))
    left = icon_x - int(62 * scale) + squeeze
    right = icon_x + int(58 * scale) - squeeze
    for hand_x in (left, right):
        draw.ellipse(
            (hand_x - radius, cy - radius, hand_x + radius, cy + radius),
            fill=WHITE,
            outline=INK,
            width=3,
        )


def _eat_hand(
    draw: ImageDraw.ImageDraw,
    cx: int,
    cy: int,
    scale: float,
    phase: int,
    hand_x: int,
) -> None:
    """Vẽ tay ăn lên quả. Mặt Thỏ thầy vẫn nhìn thấy."""
    bite = 10 if phase % 6 < 3 else 0
    mouth_y = cy + int(22 * scale) + bite
    radius = max(22, int(26 * scale))
    shoulder = (cx + int(28 * scale), cy + int(58 * scale))
    draw.line((shoulder, (hand_x, mouth_y)), fill=WHITE, width=max(10, int(16 * scale)))
    draw.ellipse(
        (hand_x - radius, mouth_y - radius, hand_x + radius, mouth_y + radius),
        fill=WHITE,
        outline=INK,
        width=3,
    )


def rabbit(
    draw: ImageDraw.ImageDraw,
    cx: int,
    cy: int,
    scale: float = 1.0,
    pose: str = "idle",
    phase: int = 0,
    talking: bool = False,
) -> None:
    """Thỏ thầy có động tác: đứng, vẫy tay, nhảy, chỉ vào từ, chớp mắt, mở miệng."""
    s = scale
    hop = 0
    if pose in {"hop", "holdhop", "eathop"}:
        hop = -int((0, 22, 44, 56, 36, 10)[phase % 6] * s)
    elif pose == "walk":
        hop = -int(abs(math.sin(phase / 2)) * 14 * s)
    cy = cy + hop

    def box(x0, y0, x1, y1):
        return (cx + int(x0 * s), cy + int(y0 * s), cx + int(x1 * s), cy + int(y1 * s))

    ear_tilt = int(math.sin(phase / 2.4) * 7)
    draw.ellipse(box(-40, -112 + ear_tilt, -8, -28), fill=WHITE, outline=INK, width=3)
    draw.ellipse(box(8, -112 - ear_tilt, 40, -28), fill=WHITE, outline=INK, width=3)
    draw.ellipse(box(-32, -98 + ear_tilt, -16, -42), fill=PINK)
    draw.ellipse(box(16, -98 - ear_tilt, 32, -42), fill=PINK)
    draw.ellipse(box(-28, 96, -6, 118), fill=WHITE, outline=INK, width=3)
    draw.ellipse(box(6, 96, 28, 118), fill=WHITE, outline=INK, width=3)
    draw.rounded_rectangle(box(-40, 46, 40, 108), radius=int(18 * s), fill=BLUE, outline=INK, width=3)
    if pose == "wave":
        lift = (0, -22, -40, -22, 0, -14)[phase % 6]
        draw.ellipse(box(36, 36 + lift, 86, 78 + lift), fill=WHITE, outline=INK, width=3)
        draw.ellipse(box(-78, 58, -36, 96), fill=WHITE, outline=INK, width=3)
    elif pose == "point":
        reach = 10 if phase % 4 < 2 else 0
        draw.ellipse(box(28, 50, 96 + reach, 80), fill=WHITE, outline=INK, width=3)
        draw.ellipse(box(-78, 58, -36, 96), fill=WHITE, outline=INK, width=3)
    elif pose in {"hold", "holdhop"}:
        reach = 8 if phase % 6 < 3 else 0
        # Hai tay đưa sang phải để ôm hình đang cầm. Mặt vẫn hiện.
        draw.ellipse(box(18, 42, 108 + reach, 84), fill=WHITE, outline=INK, width=3)
        draw.ellipse(box(6, 68, 98 + reach, 110), fill=WHITE, outline=INK, width=3)
    elif pose == "clap":
        bounce = 4 if phase % 4 < 2 else 16
        # Tay trái giữ trước ngực. Tay phải đưa sang sát hình, mặt vẫn hiện.
        draw.ellipse(box(-24, 50, 12, 90), fill=WHITE, outline=INK, width=3)
        draw.ellipse(box(38, 46 - bounce, 94, 88 - bounce), fill=WHITE, outline=INK, width=3)
    elif pose == "cheer":
        lift = (0, -22, -46, -22)[phase % 4]
        draw.ellipse(box(-96, -28 + lift, -42, 28 + lift), fill=WHITE, outline=INK, width=3)
        draw.ellipse(box(42, -28 + lift, 96, 28 + lift), fill=WHITE, outline=INK, width=3)
    elif pose in {"eat", "eathop"}:
        bite = 16 if phase % 6 < 3 else 0
        # Tay đưa lên cạnh miệng, không che mắt.
        draw.ellipse(box(48, 18 + bite, 96, 62 + bite), fill=WHITE, outline=INK, width=3)
        draw.ellipse(box(-78, 58, -36, 96), fill=WHITE, outline=INK, width=3)
    elif pose == "goodbye":
        lift = (0, -28, -48, -20, 0, -24)[phase % 6]
        draw.ellipse(box(34, 28 + lift, 92, 74 + lift), fill=WHITE, outline=INK, width=3)
        draw.ellipse(box(-78, 58, -36, 96), fill=WHITE, outline=INK, width=3)
    elif pose == "look":
        tilt = int(math.sin(phase / 3) * 8)
        draw.ellipse(box(-82, 56 + tilt, -38, 96 + tilt), fill=WHITE, outline=INK, width=3)
        draw.ellipse(box(38, 50 - tilt, 86, 90 - tilt), fill=WHITE, outline=INK, width=3)
    else:
        swing = int(math.sin(phase / 2) * 12)
        draw.ellipse(box(-82, 56 + swing, -38, 96 + swing), fill=WHITE, outline=INK, width=3)
        draw.ellipse(box(38, 56 - swing, 82, 96 - swing), fill=WHITE, outline=INK, width=3)
    draw.ellipse(box(-56, -50, 56, 58), fill=WHITE, outline=INK, width=4)
    draw.ellipse(box(-28, 8, -12, 22), fill=(255, 196, 206))
    draw.ellipse(box(12, 8, 28, 22), fill=(255, 196, 206))
    blink = phase % 12 == 0
    gaze = 5 if pose in {"look", "eat", "eathop", "hold", "holdhop", "point"} else 0
    if blink:
        draw.arc(box(-26 + gaze, -10, -6 + gaze, 8), 200, 340, fill=INK, width=3)
        draw.arc(box(6 + gaze, -10, 26 + gaze, 8), 200, 340, fill=INK, width=3)
    else:
        draw.ellipse(box(-24 + gaze, -12, -8 + gaze, 8), fill=INK)
        draw.ellipse(box(8 + gaze, -12, 24 + gaze, 8), fill=INK)
        draw.ellipse(box(-20 + gaze, -10, -14 + gaze, -4), fill=WHITE)
        draw.ellipse(box(12 + gaze, -10, 18 + gaze, -4), fill=WHITE)
    draw.ellipse(box(-8, 12, 8, 26), fill=PINK)
    if talking and phase % 2 == 0:
        draw.ellipse(box(-12, 28, 12, 46), fill=(180, 60, 80), outline=INK, width=2)
    else:
        draw.arc(box(-16, 26, 16, 44), 20, 160, fill=INK, width=3)
    draw.polygon(
        [
            (cx - int(16 * s), cy + int(40 * s)),
            (cx + int(16 * s), cy + int(40 * s)),
            (cx, cy + int(56 * s)),
        ],
        fill=(220, 60, 80),
    )


# Nhịp cổ vũ giơ tay cao. Chữ số đứng cạnh quả để nhóm táo còn ngang tay,
# và chữ bay không phải đẩy quả xuống dưới ngón tay.
_SHORT_CHEER_DIGIT_SIDE = 0
_NUMBER_RIGHT = {
    "one": 78,
    "two": 112,
    "three": 166,
    "four": 157,
    "five": 196,
    "six": 112,
    "seven": 130,
    "eight": 130,
    "nine": 136,
    "ten": 136,
}


def _push_cheer_digit(lesson: dict, beat: int) -> bool:
    global _SHORT_CHEER_DIGIT_SIDE
    if lesson.get("slug") in _NUMBER_RIGHT and pose_for(lesson, beat) == "cheer":
        _SHORT_CHEER_DIGIT_SIDE += 1
        return True
    return False


def _pop_cheer_digit(pushed: bool) -> None:
    global _SHORT_CHEER_DIGIT_SIDE
    if pushed and _SHORT_CHEER_DIGIT_SIDE:
        _SHORT_CHEER_DIGIT_SIDE -= 1


def _draw_number_label(
    draw: ImageDraw.ImageDraw,
    cx: int,
    cy: int,
    scale: float,
    label: str,
    face,
    above: int,
) -> None:
    """Chữ số nằm trên nhóm táo. Khi cổ vũ thì đứng bên phải, ngang thân quả."""
    box_t = draw.textbbox((0, 0), label, font=face)
    width = box_t[2] - box_t[0]
    height = box_t[3] - box_t[1]
    if _SHORT_CHEER_DIGIT_SIDE:
        right = _NUMBER_RIGHT.get(_number_slug_for_label(label), 120)
        x = cx + int((right + 16) * scale)
        y = cy + int(28 * scale) - height // 2
        draw.text((x, y), label, font=face, fill=INK)
        return
    draw.text((cx - width // 2, cy - int(above * scale)), label, font=face, fill=INK)


def _number_slug_for_label(label: str) -> str:
    return {
        "1": "one",
        "2": "two",
        "3": "three",
        "4": "four",
        "5": "five",
        "6": "six",
        "7": "seven",
        "8": "eight",
        "9": "nine",
        "10": "ten",
    }.get(label, "")


def icon(draw: ImageDraw.ImageDraw, lesson: dict, cx: int, cy: int, phase: int = 0, scale: float = 1.0) -> None:
    """Hình lớn đi cùng từ. Con vật chớp mắt, đuôi vẫy. Quả nảy và lắc lá."""
    slug = lesson["slug"]
    s = scale
    bob = int(math.sin(phase / 2.2) * 10 * s)
    cy = cy + bob

    def box(x0, y0, x1, y1):
        return (cx + int(x0 * s), cy + int(y0 * s), cx + int(x1 * s), cy + int(y1 * s))

    if slug in {"apple", "a"}:
        draw.ellipse(box(-92, -78, 92, 96), fill=(228, 42, 54), outline=INK, width=5)
        draw.ellipse(box(-48, -48, -8, -8), fill=(255, 150, 150))
        draw.rectangle(box(-8, -108, 8, -62), fill=(90, 60, 30))
        leaf = int(math.sin(phase / 2) * 6)
        draw.ellipse(box(-4, -100 + leaf, 52, -64 + leaf), fill=(56, 168, 72), outline=INK, width=3)
    elif slug == "banana":
        sway = int(math.sin(phase / 2.4) * 8)
        draw.pieslice(box(-118, -36 + sway, 108, 92 + sway), 200, 20, fill=(255, 214, 48), outline=INK, width=5)
        draw.pieslice(box(-78, -8 + sway, 78, 78 + sway), 205, 15, fill=(255, 236, 140))
        draw.ellipse(box(-112, 18 + sway, -78, 52 + sway), fill=(120, 78, 32), outline=INK, width=3)
        draw.ellipse(box(78, -28 + sway, 108, 4 + sway), fill=(120, 78, 32), outline=INK, width=3)
    elif slug in {"orange", "o"}:
        draw.ellipse(box(-90, -76, 90, 98), fill=(255, 146, 28), outline=INK, width=5)
        draw.ellipse(box(-46, -42, -10, -6), fill=(255, 196, 110))
        draw.rectangle(box(-7, -104, 7, -60), fill=(90, 60, 30))
        leaf = int(math.sin(phase / 2) * 6)
        draw.ellipse(box(-4, -96 + leaf, 50, -62 + leaf), fill=(56, 168, 72), outline=INK, width=3)
    elif slug in {"cat", "c"}:
        tail = int(math.sin(phase / 1.8) * 18)
        draw.arc(box(40, 10, 150, 110 + tail), 200, 40, fill=(232, 150, 48), width=14)
        draw.ellipse(box(-108, 18, 96, 118), fill=(255, 186, 78), outline=INK, width=5)
        draw.ellipse(box(-78, -62, 78, 78), fill=(255, 196, 92), outline=INK, width=5)
        draw.polygon(
            [(cx - int(58 * s), cy - int(28 * s)), (cx - int(92 * s), cy - int(118 * s)), (cx - int(8 * s), cy - int(52 * s))],
            fill=(255, 196, 92),
            outline=INK,
        )
        draw.polygon(
            [(cx + int(58 * s), cy - int(28 * s)), (cx + int(92 * s), cy - int(118 * s)), (cx + int(8 * s), cy - int(52 * s))],
            fill=(255, 196, 92),
            outline=INK,
        )
        draw.polygon(
            [(cx - int(50 * s), cy - int(36 * s)), (cx - int(74 * s), cy - int(96 * s)), (cx - int(18 * s), cy - int(52 * s))],
            fill=PINK,
        )
        draw.polygon(
            [(cx + int(50 * s), cy - int(36 * s)), (cx + int(74 * s), cy - int(96 * s)), (cx + int(18 * s), cy - int(52 * s))],
            fill=PINK,
        )
        blink = phase % 14 < 2
        if blink:
            draw.arc(box(-42, -16, -10, 12), 200, 340, fill=INK, width=4)
            draw.arc(box(10, -16, 42, 12), 200, 340, fill=INK, width=4)
        else:
            draw.ellipse(box(-40, -18, -12, 16), fill=INK)
            draw.ellipse(box(12, -18, 40, 16), fill=INK)
            draw.ellipse(box(-32, -12, -22, -2), fill=WHITE)
            draw.ellipse(box(20, -12, 30, -2), fill=WHITE)
        draw.polygon(
            [(cx - int(12 * s), cy + int(18 * s)), (cx + int(12 * s), cy + int(18 * s)), (cx, cy + int(34 * s))],
            fill=(230, 90, 110),
        )
        draw.arc(box(-28, 28, 0, 52), 20, 160, fill=INK, width=3)
        draw.arc(box(0, 28, 28, 52), 20, 160, fill=INK, width=3)
        for dx in (-1, 1):
            draw.line((cx + int(18 * s * dx), cy + int(22 * s), cx + int(78 * s * dx), cy + int(8 * s)), fill=INK, width=3)
            draw.line((cx + int(18 * s * dx), cy + int(30 * s), cx + int(82 * s * dx), cy + int(34 * s)), fill=INK, width=3)
    elif slug == "dog":
        wag = int(math.sin(phase / 1.7) * 16)
        draw.arc(box(48, 8, 148, 96 + wag), 200, 30, fill=(168, 104, 52), width=14)
        draw.ellipse(box(-78, 18, 86, 118), fill=(206, 146, 78), outline=INK, width=5)
        draw.ellipse(box(-70, -78, 70, 58), fill=(214, 156, 86), outline=INK, width=5)
        flap = int(math.sin(phase / 2) * 8)
        draw.ellipse(box(-118, -48 + flap, -48, 36 + flap), fill=(168, 104, 52), outline=INK, width=4)
        draw.ellipse(box(48, -48 - flap, 118, 36 - flap), fill=(168, 104, 52), outline=INK, width=4)
        draw.ellipse(box(-32, -28, -8, 0), fill=INK)
        draw.ellipse(box(8, -28, 32, 0), fill=INK)
        draw.ellipse(box(-26, -24, -16, -12), fill=WHITE)
        draw.ellipse(box(16, -24, 26, -12), fill=WHITE)
        draw.ellipse(box(-18, 6, 18, 36), fill=(70, 42, 32))
        draw.ellipse(box(-8, 12, 4, 22), fill=(120, 78, 64))
        draw.arc(box(-22, 28, 22, 52), 20, 160, fill=INK, width=3)
    elif slug in {"rabbit", "r"}:
        hop = -int(abs(math.sin(phase / 2.2)) * 16 * s)
        cy = cy + hop
        draw.ellipse(box(-78, 8, 78, 108), fill=(214, 168, 122), outline=INK, width=5)
        draw.ellipse(box(58, 48, 104, 92), fill=(236, 214, 196), outline=INK, width=4)
        draw.ellipse(box(-62, -58, 62, 52), fill=(226, 184, 140), outline=INK, width=5)
        draw.ellipse(box(-48, -128, -16, -36), fill=(226, 184, 140), outline=INK, width=4)
        draw.ellipse(box(16, -128, 48, -36), fill=(226, 184, 140), outline=INK, width=4)
        draw.ellipse(box(-40, -112, -24, -48), fill=PINK)
        draw.ellipse(box(24, -112, 40, -48), fill=PINK)
        blink = phase % 14 < 2
        if blink:
            draw.arc(box(-34, -18, -8, 6), 200, 340, fill=INK, width=4)
            draw.arc(box(8, -18, 34, 6), 200, 340, fill=INK, width=4)
        else:
            draw.ellipse(box(-32, -20, -10, 6), fill=INK)
            draw.ellipse(box(10, -20, 32, 6), fill=INK)
            draw.ellipse(box(-26, -16, -16, -6), fill=WHITE)
            draw.ellipse(box(16, -16, 26, -6), fill=WHITE)
        draw.ellipse(box(-10, 8, 10, 24), fill=(214, 110, 120))
        draw.arc(box(-18, 18, 18, 40), 20, 160, fill=INK, width=3)
    elif slug == "hello":
        wave = int(math.sin(phase / 1.6) * 18)
        draw.rounded_rectangle(box(-70, -10, 78, 108), radius=36, fill=(255, 214, 170), outline=INK, width=5)
        draw.rounded_rectangle(box(-62, -108, -28, -2), radius=16, fill=(255, 214, 170), outline=INK, width=4)
        draw.rounded_rectangle(box(-22, -128, 12, -2), radius=16, fill=(255, 214, 170), outline=INK, width=4)
        draw.rounded_rectangle(box(18, -118 + wave, 52, -2 + wave), radius=16, fill=(255, 214, 170), outline=INK, width=4)
        draw.rounded_rectangle(box(54, -78 + wave, 92, 8 + wave), radius=16, fill=(255, 214, 170), outline=INK, width=4)
        draw.ellipse(box(-78, 18, -28, 78), fill=(255, 214, 170), outline=INK, width=4)
    elif slug == "bye":
        # Bàn tay vẫy ngang, khác bàn tay chào thẳng của Hello.
        wave = int(math.sin(phase / 1.4) * 22)
        skin = (255, 214, 170)
        draw.rounded_rectangle(box(-36, -8, 70, 108), radius=28, fill=skin, outline=INK, width=5)
        draw.rounded_rectangle(box(-108, -28 + wave, -20, 18 + wave), radius=16, fill=skin, outline=INK, width=4)
        draw.rounded_rectangle(box(-28, -118, 8, -4), radius=16, fill=skin, outline=INK, width=4)
        draw.rounded_rectangle(box(12, -108, 46, -4), radius=16, fill=skin, outline=INK, width=4)
        draw.rounded_rectangle(box(48, -78, 84, 8), radius=16, fill=skin, outline=INK, width=4)
        # Nét vẫy nằm bên phải bàn tay, để mép trái là ngón tay sát tay Thỏ thầy.
        draw.arc(box(78, -70 + wave, 150, 30 + wave), 20, 160, fill=INK, width=5)
        draw.arc(box(92, -96 + wave, 168, 48 + wave), 20, 160, fill=INK, width=4)
    elif slug == "please":
        # Hai lòng bàn tay áp vào nhau, ngón tay hướng lên.
        bob = int(math.sin(phase / 2.2) * 8)
        skin = (255, 214, 170)
        for side in (-1, 1):
            ox = side * 34
            draw.ellipse(box(ox - 40, 8 + bob, ox + 40, 112 + bob), fill=skin, outline=INK, width=4)
            for finger, height in ((-24, 78), (-8, 102), (8, 96), (24, 72)):
                draw.rounded_rectangle(
                    box(ox + finger - 9, -height + bob, ox + finger + 9, 24 + bob),
                    radius=int(9 * s),
                    fill=skin,
                    outline=INK,
                    width=3,
                )
            thumb_x = ox - side * 46
            draw.ellipse(box(thumb_x - 16, 28 + bob, thumb_x + 16, 68 + bob), fill=skin, outline=INK, width=3)
    elif slug == "thankyou":
        # Trái tim liền, không để lộ đường ngang giữa hai nửa.
        pulse = 6 if phase % 8 < 4 else 0
        heart = (232, 64, 96)
        draw.polygon(
            [
                (cx - int((100 + pulse) * s), cy + int(4 * s)),
                (cx, cy + int((112 + pulse) * s)),
                (cx + int((100 + pulse) * s), cy + int(4 * s)),
            ],
            fill=heart,
        )
        draw.ellipse(box(-100 - pulse, -86 - pulse, 6, 36), fill=heart)
        draw.ellipse(box(-6, -86 - pulse, 100 + pulse, 36), fill=heart)
        draw.arc(box(-100 - pulse, -86 - pulse, 6, 36), 180, 20, fill=INK, width=5)
        draw.arc(box(-6, -86 - pulse, 100 + pulse, 36), 160, 0, fill=INK, width=5)
        draw.line(
            (cx - int((96 + pulse) * s), cy + int(8 * s), cx, cy + int((108 + pulse) * s)),
            fill=INK,
            width=5,
        )
        draw.line(
            (cx + int((96 + pulse) * s), cy + int(8 * s), cx, cy + int((108 + pulse) * s)),
            fill=INK,
            width=5,
        )
        draw.ellipse(box(-62, -62, -22, -22), fill=(255, 176, 190))
    elif slug in {"red", "blue", "yellow", "green", "pink", "black", "white", "brown", "purple", "gray"}:
        color = {
            "red": (220, 48, 58),
            "blue": (50, 110, 220),
            "yellow": (250, 210, 40),
            "green": (50, 170, 80),
            "pink": (236, 92, 150),
            "black": (36, 36, 42),
            "white": (252, 252, 255),
            "brown": (140, 84, 48),
            "purple": (132, 72, 196),
            "gray": (128, 132, 140),
        }[slug]
        shine = {
            "red": (255, 150, 150),
            "blue": (160, 200, 255),
            "yellow": (255, 244, 160),
            "green": (160, 230, 170),
            "pink": (255, 186, 214),
            "black": (120, 120, 132),
            "white": (214, 220, 230),
            "brown": (210, 160, 110),
            "purple": (206, 176, 255),
            "gray": (206, 210, 216),
        }[slug]
        draw.ellipse(box(-112, -112, 112, 112), fill=color, outline=INK, width=6)
        draw.ellipse(box(-62, -68, -12, -18), fill=shine)
    elif slug in {"one", "two", "three", "four", "five"}:
        count = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5}[slug]
        label = str(count)
        face = font(int(110 * s))
        _draw_number_label(draw, cx, cy, s, label, face, 168)
        radius = 78 if count == 1 else (58 if count <= 3 else 40)
        span = 0 if count == 1 else (108 if count <= 3 else 78)
        start = -((count - 1) * span) // 2
        for index in range(count):
            ax = start + index * span
            draw.ellipse(box(ax - radius, -8, ax + radius, radius * 2 - 8), fill=(228, 42, 54), outline=INK, width=5)
            draw.ellipse(box(ax - radius // 2, 8, ax - radius // 6, 8 + radius // 2), fill=(255, 150, 150))
            draw.rectangle(box(ax - 6, -28, ax + 6, 0), fill=(90, 60, 30))
    elif slug == "b":
        # Quả bóng rổ: đường kẻ cong, không vẽ mặt để khỏi giống quả cam.
        draw.ellipse(box(-104, -104, 104, 104), fill=(232, 112, 36), outline=INK, width=5)
        draw.arc(box(-104, -104, 104, 104), 200, 340, fill=INK, width=5)
        draw.arc(box(-104, -104, 104, 104), 20, 160, fill=INK, width=5)
        draw.arc(box(-70, -104, 70, 104), 70, 290, fill=INK, width=5)
        draw.line((cx, cy - int(104 * s), cx, cy + int(104 * s)), fill=INK, width=5)
        draw.ellipse(box(-58, -62, -18, -22), fill=(255, 186, 120))
    elif slug == "circle":
        draw.ellipse(box(-112, -112, 112, 112), fill=(132, 78, 214), outline=INK, width=6)
        draw.ellipse(box(-62, -68, -16, -22), fill=(206, 176, 255))
    elif slug == "square":
        draw.rounded_rectangle(box(-104, -104, 104, 104), radius=int(10 * s), fill=(36, 156, 92), outline=INK, width=6)
        draw.ellipse(box(-62, -68, -16, -22), fill=(150, 220, 176))
    elif slug == "star":
        spin = phase * 4
        points = []
        for index in range(10):
            angle = math.radians(-90 + spin + index * 36)
            radius = (118 if index % 2 == 0 else 48) * s
            points.append((cx + radius * math.cos(angle), cy + radius * math.sin(angle)))
        draw.polygon(points, fill=(255, 200, 40), outline=INK)
        draw.line(points + [points[0]], fill=INK, width=5)
    elif slug == "mom":
        wave = int(math.sin(phase / 1.6) * 12)
        skin = (255, 214, 186)
        hair = (92, 52, 36)
        draw.ellipse(box(-78, -124, 78, 18), fill=hair, outline=INK, width=4)
        draw.ellipse(box(-92, -36, -46, 78), fill=hair, outline=INK, width=3)
        draw.ellipse(box(46, -36, 92, 78), fill=hair, outline=INK, width=3)
        draw.polygon(
            [
                (cx - int(30 * s), cy + int(22 * s)),
                (cx + int(30 * s), cy + int(22 * s)),
                (cx + int(74 * s), cy + int(122 * s)),
                (cx - int(74 * s), cy + int(122 * s)),
            ],
            fill=(232, 92, 140),
            outline=INK,
        )
        draw.ellipse(box(-104, 28, -46, 74), fill=skin, outline=INK, width=3)
        draw.ellipse(box(42, 10 + wave, 112, 56 + wave), fill=skin, outline=INK, width=3)
        draw.ellipse(box(-56, -96, 56, 28), fill=skin, outline=INK, width=4)
        draw.pieslice(box(-56, -108, 56, -18), 200, 340, fill=hair)
        draw.ellipse(box(-28, -42, -10, -22), fill=INK)
        draw.ellipse(box(10, -42, 28, -22), fill=INK)
        draw.ellipse(box(-24, -38, -16, -30), fill=WHITE)
        draw.ellipse(box(14, -38, 22, -30), fill=WHITE)
        draw.ellipse(box(-36, -16, -20, -2), fill=(255, 168, 176))
        draw.ellipse(box(20, -16, 36, -2), fill=(255, 168, 176))
        draw.arc(box(-18, -8, 18, 16), 20, 160, fill=INK, width=3)
    elif slug == "dad":
        wave = int(math.sin(phase / 1.6) * 12)
        skin = (255, 214, 186)
        hair = (62, 48, 40)
        draw.rounded_rectangle(box(-58, 18, 58, 92), radius=int(16 * s), fill=(46, 122, 196), outline=INK, width=4)
        draw.rectangle(box(-22, 88, -4, 124), fill=(52, 64, 92), outline=INK, width=3)
        draw.rectangle(box(4, 88, 22, 124), fill=(52, 64, 92), outline=INK, width=3)
        draw.ellipse(box(-108, 28, -48, 74), fill=skin, outline=INK, width=3)
        draw.ellipse(box(44, 8 + wave, 114, 54 + wave), fill=skin, outline=INK, width=3)
        draw.ellipse(box(-54, -92, 54, 30), fill=skin, outline=INK, width=4)
        draw.pieslice(box(-56, -108, 56, -28), 190, 350, fill=hair)
        draw.ellipse(box(-26, -40, -8, -20), fill=INK)
        draw.ellipse(box(8, -40, 26, -20), fill=INK)
        draw.ellipse(box(-22, -36, -14, -28), fill=WHITE)
        draw.ellipse(box(12, -36, 20, -28), fill=WHITE)
        draw.arc(box(-16, -6, 16, 18), 20, 160, fill=INK, width=3)
    elif slug == "eyes":
        blink = phase % 14 < 2
        gaze = int(math.sin(phase / 2.4) * 8)
        for dx in (-54, 54):
            draw.ellipse(box(dx - 50, -42, dx + 50, 58), fill=WHITE, outline=INK, width=6)
            if blink:
                draw.arc(box(dx - 36, -8, dx + 36, 28), 200, 340, fill=INK, width=6)
            else:
                draw.ellipse(box(dx - 26 + gaze, -18, dx + 26 + gaze, 36), fill=(70, 130, 210))
                draw.ellipse(box(dx - 12 + gaze, -4, dx + 12 + gaze, 22), fill=INK)
                draw.ellipse(box(dx - 6 + gaze, -2, dx + 4 + gaze, 8), fill=WHITE)
    elif slug == "hands":
        gap = 10 if phase % 6 < 3 else 30
        skin = (255, 214, 170)
        for side in (-1, 1):
            ox = side * (52 + gap)
            draw.rounded_rectangle(box(ox - 36, -8, ox + 36, 78), radius=int(18 * s), fill=skin, outline=INK, width=4)
            for finger, height in ((-28, 78), (-10, 96), (8, 90), (26, 68)):
                draw.rounded_rectangle(
                    box(ox + finger - 8, -height, ox + finger + 10, 4),
                    radius=int(8 * s),
                    fill=skin,
                    outline=INK,
                    width=3,
                )
            thumb_x = ox - side * 42
            draw.ellipse(box(thumb_x - 16, 8, thumb_x + 16, 42), fill=skin, outline=INK, width=3)
    elif slug == "bird":
        flap = int(math.sin(phase / 1.4) * 26)
        body = (64, 148, 230)
        wing = (120, 190, 245)
        belly = (186, 224, 255)
        draw.polygon(
            [
                (cx - int(70 * s), cy + int(8 * s)),
                (cx - int(128 * s), cy - int(18 * s)),
                (cx - int(118 * s), cy + int(16 * s)),
                (cx - int(132 * s), cy + int(42 * s)),
                (cx - int(62 * s), cy + int(36 * s)),
            ],
            fill=(40, 110, 196),
            outline=INK,
        )
        draw.ellipse(box(-78, -28, 62, 78), fill=body, outline=INK, width=5)
        draw.ellipse(box(-48, 8, 36, 68), fill=belly)
        draw.ellipse(box(8, -92, 92, -8), fill=body, outline=INK, width=5)
        draw.polygon(
            [
                (cx + int(78 * s), cy - int(58 * s)),
                (cx + int(128 * s), cy - int(42 * s)),
                (cx + int(78 * s), cy - int(28 * s)),
            ],
            fill=(255, 170, 40),
            outline=INK,
        )
        # Cánh lớn, vỗ lên xuống. Nét cũ quá mảnh, bé không thấy cánh.
        draw.ellipse(box(-36, -18 - flap, 52, 46 - flap // 3), fill=wing, outline=INK, width=5)
        draw.arc(box(-22, -6 - flap, 38, 34 - flap // 3), 200, 20, fill=(70, 140, 210), width=4)
        blink = phase % 14 < 2
        if blink:
            draw.arc(box(36, -62, 68, -40), 200, 340, fill=INK, width=4)
        else:
            draw.ellipse(box(40, -64, 64, -38), fill=INK)
            draw.ellipse(box(46, -60, 56, -50), fill=WHITE)
        draw.line((cx - int(8 * s), cy + int(74 * s), cx - int(8 * s), cy + int(98 * s)), fill=(232, 140, 36), width=max(4, int(5 * s)))
        draw.line((cx + int(18 * s), cy + int(74 * s), cx + int(18 * s), cy + int(98 * s)), fill=(232, 140, 36), width=max(4, int(5 * s)))
        draw.line((cx - int(22 * s), cy + int(98 * s), cx + int(4 * s), cy + int(98 * s)), fill=(232, 140, 36), width=max(4, int(5 * s)))
        draw.line((cx + int(6 * s), cy + int(98 * s), cx + int(32 * s), cy + int(98 * s)), fill=(232, 140, 36), width=max(4, int(5 * s)))
    elif slug in {"fish", "f"}:
        swim = int(math.sin(phase / 1.8) * 10)
        draw.polygon(
            [
                (cx - int(70 * s), cy + int(swim * s)),
                (cx - int(128 * s), cy - int(36 * s) + int(swim * s)),
                (cx - int(128 * s), cy + int(36 * s) + int(swim * s)),
            ],
            fill=(255, 140, 48),
            outline=INK,
        )
        draw.ellipse(box(-78, -48 + swim, 88, 52 + swim), fill=(255, 156, 56), outline=INK, width=5)
        draw.polygon(
            [
                (cx - int(8 * s), cy - int(40 * s) + int(swim * s)),
                (cx + int(18 * s), cy - int(86 * s) + int(swim * s)),
                (cx + int(36 * s), cy - int(28 * s) + int(swim * s)),
            ],
            fill=(255, 196, 96),
            outline=INK,
        )
        draw.ellipse(box(28, -22 + swim, 58, 10 + swim), fill=INK)
        draw.ellipse(box(36, -18 + swim, 48, -6 + swim), fill=WHITE)
        draw.arc(box(48, 4 + swim, 78, 28 + swim), 20, 140, fill=INK, width=3)
    elif slug in {"duck", "d"}:
        bob_d = int(math.sin(phase / 1.7) * 8)
        draw.ellipse(box(-88, -8 + bob_d, 62, 78 + bob_d), fill=(255, 214, 48), outline=INK, width=5)
        draw.ellipse(box(8, -78 + bob_d, 88, 8 + bob_d), fill=(255, 214, 48), outline=INK, width=5)
        draw.polygon(
            [
                (cx + int(78 * s), cy - int(42 * s) + int(bob_d * s)),
                (cx + int(128 * s), cy - int(28 * s) + int(bob_d * s)),
                (cx + int(78 * s), cy - int(14 * s) + int(bob_d * s)),
            ],
            fill=(255, 140, 36),
            outline=INK,
        )
        draw.ellipse(box(-28, 8 + bob_d, 28, 52 + bob_d), fill=(255, 232, 120), outline=INK, width=3)
        blink = phase % 14 < 2
        if blink:
            draw.arc(box(36, -52 + bob_d, 64, -28 + bob_d), 200, 340, fill=INK, width=4)
        else:
            draw.ellipse(box(40, -54 + bob_d, 62, -30 + bob_d), fill=INK)
            draw.ellipse(box(46, -50 + bob_d, 54, -42 + bob_d), fill=WHITE)
        draw.line((cx - int(18 * s), cy + int(74 * s), cx - int(18 * s), cy + int(98 * s)), fill=(255, 140, 36), width=max(4, int(5 * s)))
        draw.line((cx + int(16 * s), cy + int(74 * s), cx + int(16 * s), cy + int(98 * s)), fill=(255, 140, 36), width=max(4, int(5 * s)))
    elif slug in {"grapes", "g"}:
        sway = int(math.sin(phase / 2.2) * 8)
        draw.rectangle(box(-6, -118 + sway, 6, -78 + sway), fill=(90, 60, 30))
        draw.ellipse(box(4, -112 + sway, 48, -78 + sway), fill=(56, 168, 72), outline=INK, width=3)
        berries = ((-36, -58), (0, -62), (36, -56), (-54, -18), (-18, -22), (18, -20), (52, -16), (-36, 22), (0, 26), (36, 22), (-16, 62), (18, 60))
        for bx, by in berries:
            draw.ellipse(box(bx - 28, by - 28 + sway, bx + 28, by + 28 + sway), fill=(132, 62, 176), outline=INK, width=3)
            draw.ellipse(box(bx - 12, by - 14 + sway, bx - 2, by - 4 + sway), fill=(196, 150, 230))
    elif slug == "milk":
        draw.polygon(
            [
                (cx - int(62 * s), cy - int(70 * s)),
                (cx + int(62 * s), cy - int(70 * s)),
                (cx + int(78 * s), cy + int(108 * s)),
                (cx - int(78 * s), cy + int(108 * s)),
            ],
            fill=(248, 250, 255),
            outline=INK,
        )
        draw.rectangle(box(-70, -18, 70, 42), fill=(70, 140, 220))
        draw.ellipse(box(-28, -8, 28, 32), fill=WHITE)
        draw.polygon(
            [
                (cx - int(62 * s), cy - int(70 * s)),
                (cx, cy - int(118 * s)),
                (cx + int(62 * s), cy - int(70 * s)),
            ],
            fill=(230, 236, 248),
            outline=INK,
        )
    elif slug in {"e", "egg"}:
        draw.ellipse(box(-70, -96, 70, 108), fill=(255, 248, 230), outline=INK, width=5)
        draw.ellipse(box(-36, -62, -4, -22), fill=WHITE)
        draw.ellipse(box(-18, 28, 22, 62), fill=(255, 236, 196))
        if slug == "egg":
            draw.arc(box(-28, 8, 36, 52), 200, 20, fill=(232, 196, 120), width=3)
    elif slug == "triangle":
        draw.polygon(
            [
                (cx, cy - int(118 * s)),
                (cx + int(118 * s), cy + int(92 * s)),
                (cx - int(118 * s), cy + int(92 * s)),
            ],
            fill=(236, 112, 48),
            outline=INK,
        )
        draw.polygon(
            [
                (cx - int(18 * s), cy - int(48 * s)),
                (cx + int(16 * s), cy - int(8 * s)),
                (cx - int(36 * s), cy - int(4 * s)),
            ],
            fill=(255, 196, 140),
        )
    elif slug == "rectangle":
        draw.rounded_rectangle(box(-128, -72, 128, 78), radius=int(12 * s), fill=(46, 122, 214), outline=INK, width=6)
        draw.ellipse(box(-88, -48, -36, -8), fill=(160, 200, 255))
    elif slug == "baby":
        wave = int(math.sin(phase / 1.6) * 10)
        skin = (255, 214, 186)
        draw.ellipse(box(-70, 18, 70, 118), fill=(120, 196, 230), outline=INK, width=4)
        draw.ellipse(box(-96, 36, -48, 78), fill=skin, outline=INK, width=3)
        draw.ellipse(box(44, 28 + wave, 98, 70 + wave), fill=skin, outline=INK, width=3)
        draw.ellipse(box(-62, -92, 62, 36), fill=skin, outline=INK, width=4)
        draw.pieslice(box(-40, -108, 40, -48), 200, 340, fill=(92, 58, 40))
        draw.ellipse(box(-28, -42, -10, -22), fill=INK)
        draw.ellipse(box(10, -42, 28, -22), fill=INK)
        draw.ellipse(box(-24, -38, -16, -30), fill=WHITE)
        draw.ellipse(box(14, -38, 22, -30), fill=WHITE)
        draw.ellipse(box(-40, -12, -22, 4), fill=(255, 168, 176))
        draw.ellipse(box(22, -12, 40, 4), fill=(255, 168, 176))
        draw.arc(box(-16, -4, 16, 20), 20, 160, fill=INK, width=3)
    elif slug == "grandma":
        wave = int(math.sin(phase / 1.6) * 10)
        skin = (255, 214, 186)
        hair = (196, 196, 204)
        draw.ellipse(box(-78, -128, 78, 8), fill=hair, outline=INK, width=4)
        draw.ellipse(box(-28, -148, 28, -96), fill=hair, outline=INK, width=4)
        draw.polygon(
            [
                (cx - int(28 * s), cy + int(18 * s)),
                (cx + int(28 * s), cy + int(18 * s)),
                (cx + int(78 * s), cy + int(122 * s)),
                (cx - int(78 * s), cy + int(122 * s)),
            ],
            fill=(146, 78, 176),
            outline=INK,
        )
        draw.ellipse(box(-108, 28, -48, 74), fill=skin, outline=INK, width=3)
        draw.ellipse(box(44, 12 + wave, 112, 56 + wave), fill=skin, outline=INK, width=3)
        draw.ellipse(box(-56, -96, 56, 28), fill=skin, outline=INK, width=4)
        draw.ellipse(box(-34, -48, -8, -22), outline=INK, width=3)
        draw.ellipse(box(8, -48, 34, -22), outline=INK, width=3)
        draw.line((cx - int(8 * s), cy - int(36 * s), cx + int(8 * s), cy - int(36 * s)), fill=INK, width=3)
        draw.ellipse(box(-26, -42, -12, -28), fill=INK)
        draw.ellipse(box(12, -42, 26, -28), fill=INK)
        draw.arc(box(-16, -8, 16, 16), 20, 160, fill=INK, width=3)
    elif slug == "nose":
        wiggle = int(math.sin(phase / 1.8) * 6)
        skin = (255, 206, 176)
        draw.ellipse(box(-78, -78, 78, 96), fill=skin, outline=INK, width=5)
        draw.ellipse(box(-36, -28, -14, -6), fill=INK)
        draw.ellipse(box(14, -28, 36, -6), fill=INK)
        draw.arc(box(-22, 48, 22, 78), 20, 160, fill=INK, width=3)
        draw.ellipse(box(-16 + wiggle, -36, 16 + wiggle, 8), fill=skin, outline=INK, width=4)
        draw.ellipse(box(-34 + wiggle, -8, 34 + wiggle, 52), fill=(255, 186, 160), outline=INK, width=4)
        draw.ellipse(box(-22 + wiggle, 16, -6 + wiggle, 36), fill=(120, 72, 64))
        draw.ellipse(box(6 + wiggle, 16, 22 + wiggle, 36), fill=(120, 72, 64))
    elif slug == "ears":
        wiggle = int(math.sin(phase / 1.6) * 8)
        skin = (255, 206, 176)
        draw.ellipse(box(-78, -70, 78, 96), fill=skin, outline=INK, width=5)
        draw.ellipse(box(-28, -18, -10, 2), fill=INK)
        draw.ellipse(box(10, -18, 28, 2), fill=INK)
        draw.arc(box(-18, 18, 18, 48), 20, 160, fill=INK, width=3)
        for side in (-1, 1):
            ox = side * 92
            draw.ellipse(box(ox - 36, -58 + side * wiggle, ox + 36, 62 + side * wiggle), fill=skin, outline=INK, width=5)
            draw.ellipse(box(ox - 16, -22 + side * wiggle, ox + 16, 32 + side * wiggle), fill=(232, 150, 140))
    elif slug == "water":
        bob = int(math.sin(phase / 2.0) * 6)
        draw.polygon(
            [
                (cx - int(52 * s), cy - int(78 * s) + int(bob * s)),
                (cx + int(52 * s), cy - int(78 * s) + int(bob * s)),
                (cx + int(40 * s), cy + int(96 * s) + int(bob * s)),
                (cx - int(40 * s), cy + int(96 * s) + int(bob * s)),
            ],
            fill=(232, 244, 255),
            outline=INK,
        )
        draw.polygon(
            [
                (cx - int(46 * s), cy - int(8 * s) + int(bob * s)),
                (cx + int(46 * s), cy - int(8 * s) + int(bob * s)),
                (cx + int(38 * s), cy + int(88 * s) + int(bob * s)),
                (cx - int(38 * s), cy + int(88 * s) + int(bob * s)),
            ],
            fill=(70, 160, 230),
        )
        draw.ellipse(box(-18, -36 + bob, 8, -10 + bob), fill=(210, 236, 255))
        draw.ellipse(box(28, -128 + bob, 62, -88 + bob), fill=(90, 176, 236), outline=INK, width=3)
    elif slug == "bread":
        draw.rounded_rectangle(box(-108, -36, 108, 78), radius=int(36 * s), fill=(214, 150, 72), outline=INK, width=5)
        draw.ellipse(box(-108, -78, 108, 18), fill=(232, 176, 92), outline=INK, width=5)
        draw.arc(box(-70, -58, -10, -8), 200, 340, fill=(168, 104, 48), width=4)
        draw.arc(box(-8, -62, 52, -10), 200, 340, fill=(168, 104, 48), width=4)
        draw.ellipse(box(-48, -48, -16, -22), fill=(255, 220, 160))
    elif slug == "mouth":
        open_m = 18 + int(abs(math.sin(phase / 1.8)) * 16)
        skin = (255, 206, 176)
        draw.ellipse(box(-78, -78, 78, 96), fill=skin, outline=INK, width=5)
        draw.ellipse(box(-36, -28, -14, -6), fill=INK)
        draw.ellipse(box(14, -28, 36, -6), fill=INK)
        draw.ellipse(box(-40, 18, 40, 18 + open_m + 28), fill=(120, 48, 58), outline=INK, width=4)
        draw.ellipse(box(-22, 28, 22, 18 + open_m + 16), fill=(232, 110, 120))
    elif slug == "feet":
        step = int(math.sin(phase / 1.7) * 8)
        skin = (255, 206, 176)
        for side, lift in ((-1, step), (1, -step)):
            ox = side * 64
            # Gót và mắt cá ở sau, mũi chân và ngón ở trước để bé không nhầm với bàn tay.
            draw.rounded_rectangle(
                box(ox - 22, -86 + lift, ox + 18, -8 + lift),
                radius=max(8, int(12 * s)),
                fill=skin,
                outline=INK,
                width=4,
            )
            draw.ellipse(box(ox - 52, -18 + lift, ox + 58, 52 + lift), fill=skin, outline=INK, width=5)
            draw.ellipse(box(ox - 48, 8 + lift, ox - 8, 48 + lift), fill=(244, 176, 150))
            for toe, tx in enumerate((18, 34, 48, 58)):
                draw.ellipse(
                    box(ox + tx - 12, 18 + lift + toe * 2, ox + tx + 14, 50 + lift + toe * 2),
                    fill=skin,
                    outline=INK,
                    width=3,
                )
    elif slug == "grandpa":
        wave = int(math.sin(phase / 1.6) * 10)
        skin = (255, 214, 186)
        hair = (188, 188, 196)
        draw.pieslice(box(-62, -118, 62, -28), 190, 350, fill=hair)
        draw.rounded_rectangle(box(-58, 22, 58, 108), radius=int(16 * s), fill=(62, 92, 140), outline=INK, width=4)
        draw.ellipse(box(-108, 32, -48, 78), fill=skin, outline=INK, width=3)
        draw.ellipse(box(44, 12 + wave, 112, 58 + wave), fill=skin, outline=INK, width=3)
        draw.ellipse(box(-54, -92, 54, 32), fill=skin, outline=INK, width=4)
        draw.ellipse(box(-28, -46, -8, -26), fill=INK)
        draw.ellipse(box(8, -46, 28, -26), fill=INK)
        draw.ellipse(box(-40, -58, -2, -16), outline=INK, width=3)
        draw.ellipse(box(2, -58, 40, -16), outline=INK, width=3)
        draw.line((cx - int(2 * s), cy - int(38 * s), cx + int(2 * s), cy - int(38 * s)), fill=INK, width=3)
        draw.arc(box(-16, -4, 16, 20), 20, 160, fill=INK, width=3)
    elif slug == "brother":
        wave = int(math.sin(phase / 1.6) * 10)
        skin = (255, 214, 186)
        hair = (78, 52, 36)
        draw.rounded_rectangle(box(-48, 16, 48, 96), radius=int(14 * s), fill=(46, 158, 110), outline=INK, width=4)
        draw.rectangle(box(-20, 92, -4, 124), fill=(52, 64, 92), outline=INK, width=3)
        draw.rectangle(box(4, 92, 20, 124), fill=(52, 64, 92), outline=INK, width=3)
        draw.ellipse(box(-96, 24, -42, 66), fill=skin, outline=INK, width=3)
        draw.ellipse(box(40, 8 + wave, 100, 50 + wave), fill=skin, outline=INK, width=3)
        draw.ellipse(box(-50, -86, 50, 28), fill=skin, outline=INK, width=4)
        draw.pieslice(box(-52, -104, 52, -24), 190, 350, fill=hair)
        draw.ellipse(box(-24, -36, -8, -18), fill=INK)
        draw.ellipse(box(8, -36, 24, -18), fill=INK)
        draw.arc(box(-14, -4, 14, 16), 20, 160, fill=INK, width=3)
    elif slug in {"sun", "s"}:
        spin = phase * 6
        for index in range(8):
            angle = math.radians(spin + index * 45)
            x1 = cx + int(math.cos(angle) * 78 * s)
            y1 = cy + int(math.sin(angle) * 78 * s)
            x2 = cx + int(math.cos(angle) * 128 * s)
            y2 = cy + int(math.sin(angle) * 128 * s)
            draw.line((x1, y1, x2, y2), fill=(255, 186, 36), width=max(6, int(10 * s)))
        draw.ellipse(box(-72, -72, 72, 72), fill=(255, 206, 48), outline=INK, width=5)
        draw.ellipse(box(-28, -36, -8, -16), fill=INK)
        draw.ellipse(box(8, -36, 28, -16), fill=INK)
        draw.arc(box(-22, -8, 22, 24), 20, 160, fill=INK, width=3)
    elif slug == "moon":
        outer = []
        inner = []
        for step in range(18):
            angle = math.radians(70 + step * (220 / 17))
            outer.append((cx + math.cos(angle) * 96 * s, cy + math.sin(angle) * 96 * s))
        for step in range(18):
            angle = math.radians(290 - step * (220 / 17))
            inner.append((cx + int(28 * s) + math.cos(angle) * 72 * s, cy + math.sin(angle) * 78 * s))
        draw.polygon(outer + inner, fill=(255, 226, 120), outline=INK)
        draw.ellipse(box(-62, -22, -44, -4), fill=INK)
        draw.arc(box(-70, 12, -34, 40), 20, 160, fill=INK, width=3)
        draw.ellipse(box(70, -78, 86, -62), fill=(255, 244, 180))
        draw.ellipse(box(52, 58, 64, 70), fill=(255, 244, 180))
    elif slug == "jump":
        hop = 28 + int(abs(math.sin(phase / 1.6)) * 42)
        skin = (255, 214, 186)
        draw.ellipse(box(-78, 86, 78, 118), fill=(70, 150, 64))
        draw.rounded_rectangle(box(-36, -28 - hop, 36, 42 - hop), radius=int(14 * s), fill=(232, 92, 70), outline=INK, width=4)
        draw.ellipse(box(-86, -78 - hop, -40, -32 - hop), fill=skin, outline=INK, width=3)
        draw.ellipse(box(40, -78 - hop, 86, -32 - hop), fill=skin, outline=INK, width=3)
        draw.ellipse(box(-40, -108 - hop, 40, -26 - hop), fill=skin, outline=INK, width=4)
        draw.ellipse(box(-18, -78 - hop, -6, -64 - hop), fill=INK)
        draw.ellipse(box(6, -78 - hop, 18, -64 - hop), fill=INK)
        draw.arc(box(-12, -58 - hop, 12, -40 - hop), 20, 160, fill=INK, width=3)
        draw.line((cx - int(14 * s), cy + int(40 * s) - int(hop * s), cx - int(36 * s), cy + int(78 * s) - int(hop * s)), fill=INK, width=5)
        draw.line((cx + int(14 * s), cy + int(40 * s) - int(hop * s), cx + int(36 * s), cy + int(78 * s) - int(hop * s)), fill=INK, width=5)
        draw.ellipse(box(-52, 70 - hop, -22, 92 - hop), fill=(70, 48, 40))
        draw.ellipse(box(22, 70 - hop, 52, 92 - hop), fill=(70, 48, 40))
    elif slug == "run":
        stride = int(math.sin(phase / 1.4) * 18)
        skin = (255, 214, 186)
        draw.polygon(
            [
                (cx - int(18 * s), cy - int(8 * s)),
                (cx + int(42 * s), cy - int(28 * s)),
                (cx + int(54 * s), cy + int(36 * s)),
                (cx - int(8 * s), cy + int(52 * s)),
            ],
            fill=(46, 122, 196),
            outline=INK,
        )
        draw.ellipse(box(-78, -8, -28, 36), fill=skin, outline=INK, width=3)
        draw.ellipse(box(48, -58, 98, -16), fill=skin, outline=INK, width=3)
        draw.ellipse(box(-18, -96, 62, -12), fill=skin, outline=INK, width=4)
        draw.ellipse(box(8, -66, 22, -50), fill=INK)
        draw.ellipse(box(32, -66, 46, -50), fill=INK)
        draw.arc(box(16, -46, 42, -26), 20, 160, fill=INK, width=3)
        draw.line((cx + int(4 * s), cy + int(48 * s), cx - int(28 * s) - int(stride * s), cy + int(112 * s)), fill=INK, width=6)
        draw.line((cx + int(28 * s), cy + int(40 * s), cx + int(72 * s) + int(stride * s), cy + int(96 * s)), fill=INK, width=6)
        draw.ellipse(box(-48 - stride, 100, -16 - stride, 118), fill=(70, 48, 40))
        draw.ellipse(box(58 + stride, 86, 92 + stride, 104), fill=(70, 48, 40))
        # Vệt chạy nằm phía sau, bên phải, để tay Thỏ thầy chạm vào bạn nhỏ chứ không chạm vệt.
        draw.line((cx + int(108 * s), cy - int(36 * s), cx + int(158 * s), cy - int(28 * s)), fill=(90, 110, 140), width=4)
        draw.line((cx + int(112 * s), cy - int(8 * s), cx + int(168 * s), cy), fill=(90, 110, 140), width=4)
    elif slug == "happy":
        skin = (255, 214, 120)
        draw.ellipse(box(-96, -96, 96, 96), fill=skin, outline=INK, width=5)
        draw.ellipse(box(-42, -36, -16, -8), fill=INK)
        draw.ellipse(box(16, -36, 42, -8), fill=INK)
        draw.arc(box(-48, -8, 48, 58), 15, 165, fill=INK, width=6)
        draw.ellipse(box(-62, 8, -36, 28), fill=(255, 150, 140))
        draw.ellipse(box(36, 8, 62, 28), fill=(255, 150, 140))
    elif slug == "sad":
        tear = int((phase % 10) * 4)
        skin = (186, 206, 230)
        draw.ellipse(box(-96, -96, 96, 96), fill=skin, outline=INK, width=5)
        draw.ellipse(box(-42, -28, -16, 0), fill=INK)
        draw.ellipse(box(16, -28, 42, 0), fill=INK)
        draw.arc(box(-40, 28, 40, 72), 200, 340, fill=INK, width=6)
        draw.ellipse(box(-28, 8 + tear, -12, 32 + tear), fill=(90, 150, 220))
    elif slug == "six":
        face = font(int(110 * s))
        _draw_number_label(draw, cx, cy, s, "6", face, 176)
        for row, y in enumerate((-6, 62)):
            for col in range(3):
                ax = (col - 1) * 78
                draw.ellipse(box(ax - 34, y, ax + 34, y + 62), fill=(228, 42, 54), outline=INK, width=4)
                draw.ellipse(box(ax - 16, y + 12, ax - 4, y + 28), fill=(255, 150, 150))
                draw.rectangle(box(ax - 5, y - 16, ax + 5, y + 4), fill=(90, 60, 30))
    elif slug in {"h", "hat"}:
        brim = int(math.sin(phase / 1.8) * 4)
        # Vành rộng nằm dưới, thân mũ úp sát vành để bé nhận ra cái mũ.
        draw.ellipse(box(-128, 36 + brim, 128, 92 + brim), fill=(196, 56, 52), outline=INK, width=5)
        draw.rounded_rectangle(box(-70, -78 + brim, 70, 58 + brim), radius=max(18, int(36 * s)), fill=(232, 78, 64), outline=INK, width=5)
        draw.rectangle(box(-70, 22 + brim, 70, 52 + brim), fill=(52, 92, 168))
        draw.ellipse(box(-36, -42 + brim, 4, -8 + brim), fill=(255, 176, 156))
    elif slug == "i":
        lick = int(math.sin(phase / 1.6) * 6)
        # Kem ốc quế: hai viên kem chồng lên nhau, không vẽ mặt trên viên kem.
        draw.polygon(
            [
                (cx - int(40 * s), cy + int(28 * s)),
                (cx + int(40 * s), cy + int(28 * s)),
                (cx, cy + int(124 * s)),
            ],
            fill=(232, 176, 92),
            outline=INK,
        )
        draw.line((cx - int(18 * s), cy + int(48 * s), cx + int(10 * s), cy + int(96 * s)), fill=(196, 132, 58), width=3)
        draw.line((cx + int(16 * s), cy + int(48 * s), cx - int(8 * s), cy + int(96 * s)), fill=(196, 132, 58), width=3)
        draw.ellipse(box(-58, -18 + lick, 58, 52 + lick), fill=(255, 168, 196), outline=INK, width=5)
        draw.ellipse(box(-46, -78 + lick, 46, -2 + lick), fill=(255, 236, 170), outline=INK, width=5)
        draw.ellipse(box(-16, -98 + lick, 16, -66 + lick), fill=(214, 48, 64), outline=INK, width=3)
        draw.ellipse(box(-22, -58 + lick, -4, -40 + lick), fill=WHITE)
    elif slug == "rice":
        steam = int(math.sin(phase / 1.5) * 8)
        draw.ellipse(box(-100, 18, 100, 92), fill=(70, 130, 190), outline=INK, width=5)
        draw.ellipse(box(-88, -42, 88, 52), fill=(252, 250, 242), outline=INK, width=4)
        for gx, gy in ((-48, -8), (-22, -22), (6, -10), (34, -24), (-8, 8), (28, 6), (-40, 16), (48, 12)):
            draw.ellipse(box(gx - 10, gy - 5, gx + 10, gy + 7), fill=(232, 210, 150))
        draw.arc(box(-28, -92 - steam, -4, -48 - steam), 200, 340, fill=(180, 190, 200), width=3)
        draw.arc(box(8, -100 - steam, 34, -52 - steam), 200, 340, fill=(180, 190, 200), width=3)
    elif slug == "cow":
        blink = phase % 12 < 2
        # Thân, bốn chân, đầu gắn vào thân, sừng và mõm hồng để bé nhận ra con bò.
        draw.ellipse(box(-118, -28, 62, 72), fill=WHITE, outline=INK, width=5)
        draw.ellipse(box(-88, -6, -42, 42), fill=(42, 36, 48))
        draw.ellipse(box(-18, 10, 28, 56), fill=(42, 36, 48))
        draw.ellipse(box(28, -86, 132, 18), fill=WHITE, outline=INK, width=5)
        draw.polygon([(cx + int(48 * s), cy - int(72 * s)), (cx + int(36 * s), cy - int(124 * s)), (cx + int(70 * s), cy - int(78 * s))], fill=(236, 214, 170), outline=INK)
        draw.polygon([(cx + int(108 * s), cy - int(72 * s)), (cx + int(128 * s), cy - int(124 * s)), (cx + int(92 * s), cy - int(78 * s))], fill=(236, 214, 170), outline=INK)
        draw.ellipse(box(36, -70, 62, -42), fill=WHITE, outline=INK, width=3)
        draw.ellipse(box(108, -70, 136, -42), fill=WHITE, outline=INK, width=3)
        if blink:
            draw.arc(box(58, -52, 80, -30), 200, 340, fill=INK, width=3)
            draw.arc(box(92, -52, 114, -30), 200, 340, fill=INK, width=3)
        else:
            draw.ellipse(box(62, -54, 80, -34), fill=INK)
            draw.ellipse(box(96, -54, 114, -34), fill=INK)
        draw.ellipse(box(64, -22, 118, 16), fill=(255, 176, 188), outline=INK, width=3)
        draw.ellipse(box(78, -10, 90, 4), fill=INK)
        draw.ellipse(box(98, -10, 110, 4), fill=INK)
        for leg_x in (-96, -58, -8, 28):
            draw.rectangle(box(leg_x, 58, leg_x + 22, 112), fill=WHITE, outline=INK, width=3)
        draw.arc(box(-148, -8, -108, 42), 80, 280, fill=INK, width=4)
    elif slug in {"pig", "p"}:
        wag = int(math.sin(phase / 1.5) * 8)
        draw.ellipse(box(-100, -28, 70, 78), fill=(255, 176, 186), outline=INK, width=5)
        draw.ellipse(box(36, -72, 124, 16), fill=(255, 176, 186), outline=INK, width=5)
        draw.ellipse(box(48, -96, 78, -62), fill=(255, 150, 164), outline=INK, width=3)
        draw.ellipse(box(86, -96, 116, -62), fill=(255, 150, 164), outline=INK, width=3)
        draw.ellipse(box(62, -46, 78, -30), fill=INK)
        draw.ellipse(box(90, -46, 106, -30), fill=INK)
        draw.ellipse(box(68, -18, 112, 12), fill=(255, 140, 156), outline=INK, width=3)
        draw.ellipse(box(78, -8, 88, 2), fill=INK)
        draw.ellipse(box(94, -8, 104, 2), fill=INK)
        draw.arc(box(-128, -8 + wag, -88, 36 + wag), 200, 80, fill=INK, width=4)
        draw.rectangle(box(-62, 70, -40, 104), fill=(255, 176, 186), outline=INK, width=3)
        draw.rectangle(box(8, 70, 30, 104), fill=(255, 176, 186), outline=INK, width=3)
    elif slug == "sister":
        wave = int(math.sin(phase / 1.6) * 10)
        skin = (255, 214, 186)
        hair = (92, 52, 40)
        draw.polygon(
            [(cx - int(58 * s), cy + int(18 * s)), (cx + int(58 * s), cy + int(18 * s)), (cx + int(78 * s), cy + int(108 * s)), (cx - int(78 * s), cy + int(108 * s))],
            fill=(232, 92, 140),
            outline=INK,
        )
        draw.ellipse(box(-108, 24, -48, 68), fill=skin, outline=INK, width=3)
        draw.ellipse(box(42, 8 + wave, 104, 52 + wave), fill=skin, outline=INK, width=3)
        draw.ellipse(box(-70, -28, -36, 48), fill=hair)
        draw.ellipse(box(36, -28, 70, 48), fill=hair)
        draw.ellipse(box(-50, -88, 50, 28), fill=skin, outline=INK, width=4)
        draw.pieslice(box(-54, -104, 54, -20), 190, 350, fill=hair)
        draw.ellipse(box(-24, -36, -8, -18), fill=INK)
        draw.ellipse(box(8, -36, 24, -18), fill=INK)
        draw.arc(box(-14, -4, 14, 16), 20, 160, fill=INK, width=3)
    elif slug == "hair":
        sway = int(math.sin(phase / 1.7) * 6)
        skin = (255, 206, 176)
        hair = (78, 52, 36)
        draw.ellipse(box(-78, -70, 78, 96), fill=skin, outline=INK, width=5)
        draw.pieslice(box(-86, -108, 86, 20), 180, 360, fill=hair)
        draw.pieslice(box(-96, -40 + sway, -40, 70 + sway), 90, 270, fill=hair)
        draw.pieslice(box(40, -40 - sway, 96, 70 - sway), 270, 90, fill=hair)
        draw.ellipse(box(-36, -18, -14, 4), fill=INK)
        draw.ellipse(box(14, -18, 36, 4), fill=INK)
        draw.arc(box(-18, 18, 18, 48), 20, 160, fill=INK, width=3)
    elif slug == "rain":
        fall = (phase * 7) % 28
        draw.ellipse(box(-108, -78, -8, 8), fill=(236, 242, 250), outline=INK, width=4)
        draw.ellipse(box(-48, -108, 62, -8), fill=(246, 250, 255), outline=INK, width=4)
        draw.ellipse(box(8, -72, 112, 12), fill=(226, 236, 248), outline=INK, width=4)
        for drop, dx in enumerate((-70, -28, 16, 58)):
            y = 18 + ((fall + drop * 9) % 36)
            draw.ellipse(box(dx - 8, y, dx + 8, y + 28), fill=(70, 140, 220))
    elif slug == "tree":
        sway = int(math.sin(phase / 2.0) * 6)
        draw.rectangle(box(-16, 18, 16, 118), fill=(140, 92, 48), outline=INK, width=4)
        draw.ellipse(box(-108 + sway, -108, 48 + sway, 48), fill=(56, 158, 72), outline=INK, width=5)
        draw.ellipse(box(-36 + sway, -128, 112 + sway, 28), fill=(72, 176, 84), outline=INK, width=5)
        draw.ellipse(box(-28, -48, 8, -16), fill=(255, 92, 92))
        draw.ellipse(box(36, -28, 68, 4), fill=(255, 92, 92))
    elif slug == "sleep":
        breath = int(math.sin(phase / 2.2) * 4)
        skin = (255, 214, 186)
        draw.rounded_rectangle(box(-118, 28, 118, 78), radius=int(16 * s), fill=(90, 140, 210), outline=INK, width=4)
        draw.ellipse(box(-108, -18 + breath, -36, 52 + breath), fill=skin, outline=INK, width=4)
        draw.arc(box(-92, 2 + breath, -72, 18 + breath), 200, 340, fill=INK, width=3)
        draw.arc(box(-68, 2 + breath, -48, 18 + breath), 200, 340, fill=INK, width=3)
        draw.arc(box(-82, 22 + breath, -58, 40 + breath), 20, 160, fill=INK, width=3)
        draw.ellipse(box(-48, 8 + breath, 78, 58 + breath), fill=(120, 176, 230), outline=INK, width=4)
        draw.text((cx + int(36 * s), cy - int(78 * s) - breath), "Z", font=font(int(42 * s)), fill=BLUE)
        draw.text((cx + int(68 * s), cy - int(112 * s) - breath), "z", font=font(int(28 * s)), fill=BLUE)
    elif slug == "sit":
        skin = (255, 214, 186)
        draw.rectangle(box(-28, 18, 78, 36), fill=(140, 92, 48), outline=INK, width=4)
        draw.rectangle(box(58, -48, 78, 108), fill=(140, 92, 48), outline=INK, width=4)
        draw.rectangle(box(-18, 36, 0, 108), fill=(140, 92, 48), outline=INK, width=3)
        draw.rectangle(box(48, 36, 66, 108), fill=(140, 92, 48), outline=INK, width=3)
        draw.rounded_rectangle(box(-36, -28, 52, 42), radius=int(14 * s), fill=(232, 92, 70), outline=INK, width=4)
        draw.ellipse(box(-40, -108, 40, -26), fill=skin, outline=INK, width=4)
        draw.ellipse(box(-18, -78, -6, -64), fill=INK)
        draw.ellipse(box(6, -78, 18, -64), fill=INK)
        draw.arc(box(-12, -58, 12, -40), 20, 160, fill=INK, width=3)
        draw.line((cx - int(8 * s), cy + int(36 * s), cx - int(48 * s), cy + int(78 * s)), fill=INK, width=5)
        draw.line((cx + int(28 * s), cy + int(36 * s), cx + int(8 * s), cy + int(86 * s)), fill=INK, width=5)
    elif slug == "shoes":
        step = int(math.sin(phase / 1.7) * 8)
        # Hai chiếc giày nhìn nghiêng, mũi hướng về phía trước, khác đôi chân trần.
        for side, lift in ((-1, step), (1, -step)):
            ox = side * 70
            draw.rounded_rectangle(box(ox - 52, -8 + lift, ox + 58, 48 + lift), radius=int(16 * s), fill=(46, 78, 150), outline=INK, width=5)
            draw.rounded_rectangle(box(ox - 48, -62 + lift, ox + 8, 16 + lift), radius=int(12 * s), fill=(70, 110, 190), outline=INK, width=4)
            draw.ellipse(box(ox + 18, 4 + lift, ox + 62, 46 + lift), fill=(36, 58, 120), outline=INK, width=3)
            draw.rectangle(box(ox - 54, 36 + lift, ox + 60, 56 + lift), fill=(40, 48, 72), outline=INK, width=3)
            draw.arc(box(ox - 28, -28 + lift, ox + 6, 8 + lift), 200, 340, fill=WHITE, width=3)
    elif slug in {"j", "juice"}:
        bob = int(math.sin(phase / 1.8) * 5)
        draw.polygon(
            [
                (cx - int(48 * s), cy - int(70 * s) + int(bob * s)),
                (cx + int(48 * s), cy - int(70 * s) + int(bob * s)),
                (cx + int(36 * s), cy + int(96 * s) + int(bob * s)),
                (cx - int(36 * s), cy + int(96 * s) + int(bob * s)),
            ],
            fill=(255, 248, 230),
            outline=INK,
        )
        draw.polygon(
            [
                (cx - int(40 * s), cy - int(8 * s) + int(bob * s)),
                (cx + int(40 * s), cy - int(8 * s) + int(bob * s)),
                (cx + int(32 * s), cy + int(86 * s) + int(bob * s)),
                (cx - int(32 * s), cy + int(86 * s) + int(bob * s)),
            ],
            fill=(255, 146, 42),
        )
        draw.rectangle(box(8, -128 + bob, 22, -40 + bob), fill=(220, 64, 78), outline=INK, width=3)
        draw.ellipse(box(-28, -28 + bob, -8, -8 + bob), fill=(255, 210, 140))
    elif slug == "k":
        sway = int(math.sin(phase / 1.5) * 10)
        draw.polygon(
            [
                (cx + int(sway * s), cy - int(128 * s)),
                (cx + int(108 * s) + int(sway * s), cy - int(18 * s)),
                (cx + int(sway * s), cy + int(52 * s)),
                (cx - int(108 * s) + int(sway * s), cy - int(18 * s)),
            ],
            fill=(70, 140, 230),
            outline=INK,
        )
        draw.line((cx + int(sway * s), cy - int(128 * s), cx + int(sway * s), cy + int(52 * s)), fill=INK, width=4)
        draw.line((cx - int(108 * s) + int(sway * s), cy - int(18 * s), cx + int(108 * s) + int(sway * s), cy - int(18 * s)), fill=INK, width=4)
        draw.line((cx + int(sway * s), cy + int(52 * s), cx - int(22 * s), cy + int(96 * s)), fill=(220, 64, 78), width=5)
        draw.ellipse(box(-42, 86, -8, 118), fill=(255, 196, 64), outline=INK, width=3)
        draw.ellipse(box(-10, 112, 24, 144), fill=(70, 170, 90), outline=INK, width=3)
    elif slug == "cake":
        draw.ellipse(box(-100, 28, 100, 78), fill=(232, 196, 150), outline=INK, width=4)
        draw.rounded_rectangle(box(-88, -28, 88, 52), radius=int(16 * s), fill=(255, 214, 120), outline=INK, width=5)
        draw.ellipse(box(-88, -52, 88, 4), fill=(255, 150, 176), outline=INK, width=4)
        draw.rectangle(box(-6, -108, 6, -48), fill=(255, 244, 180), outline=INK, width=3)
        flame = 6 if phase % 6 < 3 else 0
        draw.ellipse(box(-12, -128 - flame, 12, -100), fill=(255, 140, 48), outline=INK, width=3)
    elif slug in {"seven", "eight"}:
        count = 7 if slug == "seven" else 8
        face = font(int(110 * s))
        label = str(count)
        _draw_number_label(draw, cx, cy, s, label, face, 176)
        rows = (4, 3) if count == 7 else (4, 4)
        for row, amount in enumerate(rows):
            y = -8 + row * 68
            start = -((amount - 1) * 68) // 2
            for col in range(amount):
                ax = start + col * 68
                draw.ellipse(box(ax - 28, y, ax + 28, y + 52), fill=(228, 42, 54), outline=INK, width=4)
                draw.ellipse(box(ax - 12, y + 10, ax - 2, y + 24), fill=(255, 150, 150))
                draw.rectangle(box(ax - 4, y - 14, ax + 4, y + 2), fill=(90, 60, 30))
    elif slug == "horse":
        blink = phase % 12 < 2
        # Bờm dày dọc cổ và tai ngắn để bé nhận ra con ngựa, không nhầm với con lừa.
        draw.ellipse(box(-128, -28, 58, 72), fill=(168, 108, 58), outline=INK, width=5)
        draw.polygon(
            [
                (cx + int(8 * s), cy - int(8 * s)),
                (cx + int(36 * s), cy - int(96 * s)),
                (cx + int(78 * s), cy - int(78 * s)),
                (cx + int(52 * s), cy + int(18 * s)),
            ],
            fill=(168, 108, 58),
            outline=INK,
        )
        draw.ellipse(box(42, -108, 138, -8), fill=(168, 108, 58), outline=INK, width=5)
        draw.polygon([(cx + int(62 * s), cy - int(92 * s)), (cx + int(58 * s), cy - int(128 * s)), (cx + int(82 * s), cy - int(96 * s))], fill=(168, 108, 58), outline=INK)
        draw.polygon([(cx + int(98 * s), cy - int(92 * s)), (cx + int(118 * s), cy - int(124 * s)), (cx + int(86 * s), cy - int(96 * s))], fill=(168, 108, 58), outline=INK)
        draw.polygon(
            [
                (cx + int(18 * s), cy - int(36 * s)),
                (cx + int(28 * s), cy - int(118 * s)),
                (cx + int(52 * s), cy - int(128 * s)),
                (cx + int(46 * s), cy - int(78 * s)),
                (cx + int(78 * s), cy - int(70 * s)),
                (cx + int(40 * s), cy - int(8 * s)),
            ],
            fill=(62, 38, 22),
        )
        if blink:
            draw.arc(box(78, -72, 100, -52), 200, 340, fill=INK, width=3)
        else:
            draw.ellipse(box(82, -74, 100, -54), fill=INK)
        draw.ellipse(box(108, -42, 146, -6), fill=(132, 82, 44), outline=INK, width=3)
        draw.ellipse(box(122, -30, 134, -16), fill=INK)
        for leg_x in (-104, -64, -16, 22):
            draw.rectangle(box(leg_x, 56, leg_x + 22, 118), fill=(168, 108, 58), outline=INK, width=3)
            draw.rectangle(box(leg_x - 2, 108, leg_x + 24, 122), fill=(48, 36, 28), outline=INK, width=2)
        draw.arc(box(-168, -36, -112, 36), 80, 280, fill=(62, 38, 22), width=10)
    elif slug == "sheep":
        blink = phase % 12 < 2
        for puff in ((-70, -20), (-28, -48), (16, -28), (-48, 16), (4, 18), (-8, -8)):
            draw.ellipse(box(puff[0] - 42, puff[1] - 36, puff[0] + 42, puff[1] + 36), fill=(248, 248, 250), outline=INK, width=3)
        draw.ellipse(box(48, -58, 124, 18), fill=(70, 64, 72), outline=INK, width=4)
        draw.ellipse(box(58, -78, 82, -48), fill=(70, 64, 72), outline=INK, width=3)
        draw.ellipse(box(96, -78, 120, -48), fill=(70, 64, 72), outline=INK, width=3)
        if blink:
            draw.arc(box(68, -36, 88, -18), 200, 340, fill=WHITE, width=3)
            draw.arc(box(94, -36, 114, -18), 200, 340, fill=WHITE, width=3)
        else:
            draw.ellipse(box(72, -38, 88, -20), fill=WHITE)
            draw.ellipse(box(98, -38, 114, -20), fill=WHITE)
        draw.ellipse(box(84, -8, 108, 12), fill=(40, 36, 42))
        for leg_x in (-52, -16, 16):
            draw.rectangle(box(leg_x, 48, leg_x + 16, 100), fill=(70, 64, 72), outline=INK, width=3)
    elif slug == "flower":
        sway = int(math.sin(phase / 1.8) * 6)
        draw.rectangle(box(-6, 8 + sway, 6, 118 + sway), fill=(46, 150, 72))
        draw.ellipse(box(-48, 48 + sway, -4, 78 + sway), fill=(56, 168, 72), outline=INK, width=3)
        for px, py in ((0, -78), (52, -40), (40, 18), (-40, 18), (-52, -40)):
            draw.ellipse(box(px - 34, py - 34 + sway, px + 34, py + 34 + sway), fill=(236, 78, 120), outline=INK, width=3)
        draw.ellipse(box(-28, -58 + sway, 28, -2 + sway), fill=(255, 206, 64), outline=INK, width=4)
    elif slug == "cloud":
        drift = int(math.sin(phase / 2.0) * 8)
        draw.ellipse(box(-110, -10 + drift, -10, 78 + drift), fill=WHITE, outline=INK, width=4)
        draw.ellipse(box(-50, -58 + drift, 50, 48 + drift), fill=WHITE, outline=INK, width=4)
        draw.ellipse(box(8, -18 + drift, 112, 78 + drift), fill=WHITE, outline=INK, width=4)
        draw.ellipse(box(-70, 18 + drift, 78, 86 + drift), fill=WHITE)
    elif slug == "walk":
        step = int(math.sin(phase / 1.4) * 14)
        skin = (255, 214, 186)
        # Bạn nhỏ to hơn, chân và giày rõ để bé thấy đang bước.
        draw.ellipse(box(-48, -128, 48, -32), fill=skin, outline=INK, width=5)
        draw.ellipse(box(-22, -96, -6, -78), fill=INK)
        draw.ellipse(box(8, -96, 24, -78), fill=INK)
        draw.arc(box(-16, -70, 18, -48), 20, 160, fill=INK, width=4)
        draw.rounded_rectangle(box(-40, -28, 40, 52), radius=int(16 * s), fill=(70, 140, 210), outline=INK, width=5)
        draw.line((cx - int(36 * s), cy - int(4 * s), cx - int(78 * s), cy + int(28 * s) + int(step * s)), fill=skin, width=12)
        draw.line((cx + int(36 * s), cy - int(4 * s), cx + int(74 * s), cy + int(18 * s) - int(step * s)), fill=skin, width=12)
        draw.line((cx - int(16 * s), cy + int(48 * s), cx - int(36 * s) - int(step * s), cy + int(118 * s)), fill=(46, 78, 150), width=14)
        draw.line((cx + int(16 * s), cy + int(48 * s), cx + int(42 * s) + int(step * s), cy + int(110 * s)), fill=(46, 78, 150), width=14)
        draw.ellipse(box(-58 - step, 108, -18 - step, 132), fill=(36, 58, 120), outline=INK, width=3)
        draw.ellipse(box(28 + step, 100, 72 + step, 124), fill=(36, 58, 120), outline=INK, width=3)
    elif slug == "drink":
        tip = int(math.sin(phase / 1.6) * 4)
        skin = (255, 214, 186)
        # Cốc nghiêng sát miệng để bé thấy bạn nhỏ đang uống.
        draw.rounded_rectangle(box(-52, -8, 16, 96), radius=int(14 * s), fill=(70, 140, 210), outline=INK, width=4)
        draw.ellipse(box(-58, -108, 28, -18), fill=skin, outline=INK, width=4)
        draw.ellipse(box(-36, -78, -18, -58), fill=INK)
        draw.ellipse(box(-8, -78, 10, -58), fill=INK)
        draw.arc(box(-32, -50, 4, -28), 20, 160, fill=INK, width=3)
        draw.polygon(
            [
                (cx + int(8 * s), cy - int(62 * s) + int(tip * s)),
                (cx + int(78 * s), cy - int(92 * s) + int(tip * s)),
                (cx + int(96 * s), cy - int(28 * s) + int(tip * s)),
                (cx + int(28 * s), cy + int(8 * s) + int(tip * s)),
            ],
            fill=(90, 170, 220),
            outline=INK,
        )
        draw.ellipse(box(62, -86 + tip, 108, -42 + tip), fill=(210, 236, 250), outline=INK, width=3)
        draw.arc(box(78, -48 + tip, 124, 8 + tip), 280, 90, fill=INK, width=6)
    elif slug == "book":
        draw.polygon(
            [
                (cx - int(8 * s), cy - int(70 * s)),
                (cx - int(118 * s), cy - int(48 * s)),
                (cx - int(118 * s), cy + int(78 * s)),
                (cx - int(8 * s), cy + int(58 * s)),
            ],
            fill=(255, 248, 230),
            outline=INK,
        )
        draw.polygon(
            [
                (cx + int(8 * s), cy - int(70 * s)),
                (cx + int(118 * s), cy - int(48 * s)),
                (cx + int(118 * s), cy + int(78 * s)),
                (cx + int(8 * s), cy + int(58 * s)),
            ],
            fill=(255, 252, 240),
            outline=INK,
        )
        draw.rectangle(box(-8, -74, 8, 62), fill=(196, 64, 72), outline=INK, width=3)
        for y in (-28, -4, 20):
            draw.line((cx - int(96 * s), cy + int(y * s), cx - int(28 * s), cy + int((y - 8) * s)), fill=(180, 170, 150), width=3)
            draw.line((cx + int(28 * s), cy + int((y - 8) * s), cx + int(96 * s), cy + int(y * s)), fill=(180, 170, 150), width=3)
    elif slug == "cup":
        draw.rounded_rectangle(box(-62, -48, 52, 88), radius=int(16 * s), fill=(90, 160, 220), outline=INK, width=5)
        draw.ellipse(box(-62, -68, 52, -28), fill=(230, 244, 255), outline=INK, width=4)
        draw.arc(box(36, -18, 108, 62), 280, 80, fill=INK, width=8)
        draw.ellipse(box(-36, -8, -8, 22), fill=(180, 220, 250))
    elif slug in {"l", "lemon"}:
        bob = int(math.sin(phase / 1.8) * 5)
        # Hai đầu nhọn để bé nhận ra quả chanh, không nhầm với quả bóng vàng.
        draw.polygon(
            [
                (cx - int(118 * s), cy + int(8 * s) + int(bob * s)),
                (cx - int(62 * s), cy - int(52 * s) + int(bob * s)),
                (cx + int(62 * s), cy - int(52 * s) + int(bob * s)),
                (cx + int(118 * s), cy + int(8 * s) + int(bob * s)),
                (cx + int(62 * s), cy + int(68 * s) + int(bob * s)),
                (cx - int(62 * s), cy + int(68 * s) + int(bob * s)),
            ],
            fill=(255, 220, 48),
            outline=INK,
        )
        draw.ellipse(box(-70, -18 + bob, -28, 22 + bob), fill=(255, 244, 150))
        draw.ellipse(box(28, -86 + bob, 78, -40 + bob), fill=(70, 168, 72), outline=INK, width=3)
        draw.line((cx + int(36 * s), cy - int(48 * s) + int(bob * s), cx + int(52 * s), cy - int(78 * s) + int(bob * s)), fill=(70, 140, 48), width=5)
    elif slug == "m":
        outer = []
        inner = []
        for step in range(18):
            angle = math.radians(70 + step * (220 / 17))
            outer.append((cx + math.cos(angle) * 96 * s, cy + math.sin(angle) * 96 * s))
        for step in range(18):
            angle = math.radians(290 - step * (220 / 17))
            inner.append((cx + int(28 * s) + math.cos(angle) * 72 * s, cy + math.sin(angle) * 78 * s))
        draw.polygon(outer + inner, fill=(255, 226, 120), outline=INK)
        draw.ellipse(box(48, -86, 66, -68), fill=(255, 244, 180))
        draw.ellipse(box(-78, 48, -62, 64), fill=(255, 244, 180))
    elif slug == "corn":
        bob = int(math.sin(phase / 1.7) * 4)
        draw.polygon(
            [
                (cx - int(78 * s), cy + int(28 * s) + int(bob * s)),
                (cx - int(18 * s), cy - int(36 * s) + int(bob * s)),
                (cx + int(8 * s), cy + int(78 * s) + int(bob * s)),
            ],
            fill=(70, 158, 64),
            outline=INK,
        )
        draw.polygon(
            [
                (cx + int(78 * s), cy + int(28 * s) + int(bob * s)),
                (cx + int(18 * s), cy - int(36 * s) + int(bob * s)),
                (cx - int(8 * s), cy + int(78 * s) + int(bob * s)),
            ],
            fill=(86, 176, 72),
            outline=INK,
        )
        draw.rounded_rectangle(box(-36, -108 + bob, 36, 78 + bob), radius=int(28 * s), fill=(255, 206, 48), outline=INK, width=5)
        for row in range(5):
            for col in range(3):
                kx = -20 + col * 20
                ky = -78 + row * 28 + bob
                draw.ellipse(box(kx - 8, ky - 8, kx + 8, ky + 10), fill=(255, 176, 36), outline=INK, width=2)
    elif slug in {"nine", "ten"}:
        count = 9 if slug == "nine" else 10
        face = font(int(100 * s))
        label = str(count)
        _draw_number_label(draw, cx, cy, s, label, face, 176)
        rows = (5, 4) if count == 9 else (5, 5)
        for row, amount in enumerate(rows):
            y = -4 + row * 62
            start = -((amount - 1) * 56) // 2
            for col in range(amount):
                ax = start + col * 56
                draw.ellipse(box(ax - 24, y, ax + 24, y + 46), fill=(228, 42, 54), outline=INK, width=3)
                draw.ellipse(box(ax - 10, y + 8, ax - 2, y + 20), fill=(255, 150, 150))
                draw.rectangle(box(ax - 3, y - 12, ax + 3, y + 2), fill=(90, 60, 30))
    elif slug == "goat":
        blink = phase % 12 < 2
        draw.ellipse(box(-118, -16, 42, 72), fill=(236, 236, 232), outline=INK, width=5)
        draw.ellipse(box(8, -78, 112, 18), fill=(236, 236, 232), outline=INK, width=5)
        draw.polygon([(cx + int(28 * s), cy - int(70 * s)), (cx + int(8 * s), cy - int(128 * s)), (cx + int(48 * s), cy - int(78 * s))], fill=(210, 186, 140), outline=INK)
        draw.polygon([(cx + int(72 * s), cy - int(70 * s)), (cx + int(108 * s), cy - int(124 * s)), (cx + int(58 * s), cy - int(78 * s))], fill=(210, 186, 140), outline=INK)
        draw.ellipse(box(18, -70, 48, -42), fill=(236, 236, 232), outline=INK, width=3)
        if blink:
            draw.arc(box(48, -48, 68, -30), 200, 340, fill=INK, width=3)
        else:
            draw.ellipse(box(50, -50, 68, -32), fill=INK)
        draw.ellipse(box(78, -22, 118, 12), fill=(220, 196, 170), outline=INK, width=3)
        draw.polygon([(cx + int(78 * s), cy + int(8 * s)), (cx + int(96 * s), cy + int(48 * s)), (cx + int(112 * s), cy + int(6 * s))], fill=(220, 210, 196), outline=INK)
        for leg_x in (-96, -58, -12, 22):
            draw.rectangle(box(leg_x, 56, leg_x + 18, 112), fill=(220, 214, 204), outline=INK, width=3)
    elif slug == "chicken":
        blink = phase % 12 < 2
        peck = int(math.sin(phase / 1.5) * 4)
        draw.ellipse(box(-108, -18, 48, 78), fill=(255, 214, 72), outline=INK, width=5)
        draw.ellipse(box(18, -86 + peck, 112, 8 + peck), fill=(255, 220, 90), outline=INK, width=5)
        draw.polygon(
            [
                (cx + int(42 * s), cy - int(86 * s) + int(peck * s)),
                (cx + int(52 * s), cy - int(128 * s) + int(peck * s)),
                (cx + int(68 * s), cy - int(92 * s) + int(peck * s)),
                (cx + int(82 * s), cy - int(132 * s) + int(peck * s)),
                (cx + int(92 * s), cy - int(84 * s) + int(peck * s)),
            ],
            fill=(220, 52, 58),
            outline=INK,
        )
        if blink:
            draw.arc(box(58, -58 + peck, 78, -40 + peck), 200, 340, fill=INK, width=3)
        else:
            draw.ellipse(box(60, -60 + peck, 78, -42 + peck), fill=INK)
        draw.polygon(
            [
                (cx + int(100 * s), cy - int(36 * s) + int(peck * s)),
                (cx + int(142 * s), cy - int(22 * s) + int(peck * s)),
                (cx + int(100 * s), cy - int(8 * s) + int(peck * s)),
            ],
            fill=(232, 120, 36),
            outline=INK,
        )
        draw.ellipse(box(86, -8 + peck, 108, 18 + peck), fill=(220, 52, 58), outline=INK, width=3)
        draw.ellipse(box(-72, 8, -8, 52), fill=(255, 186, 48), outline=INK, width=3)
        draw.line((cx - int(36 * s), cy + int(72 * s), cx - int(36 * s), cy + int(112 * s)), fill=(232, 120, 36), width=6)
        draw.line((cx + int(4 * s), cy + int(72 * s), cx + int(4 * s), cy + int(112 * s)), fill=(232, 120, 36), width=6)
    elif slug == "leaf":
        sway = int(math.sin(phase / 1.8) * 8)
        # Lá bầu dục nghiêng, có cuống, khác cái diều hình thoi của chữ K.
        tilt = math.radians(28)
        points = []
        for step in range(28):
            angle = math.radians(step * (360 / 28))
            px = math.cos(angle) * 52
            py = math.sin(angle) * 96
            rx = px * math.cos(tilt) - py * math.sin(tilt)
            ry = px * math.sin(tilt) + py * math.cos(tilt)
            points.append((cx + int((rx + sway) * s), cy + int(ry * s) - int(8 * s)))
        draw.polygon(points, fill=(62, 168, 74), outline=INK)
        draw.line(
            (cx + int((18 + sway) * s), cy - int(86 * s), cx - int((22 - sway) * s), cy + int(78 * s)),
            fill=(36, 110, 48),
            width=5,
        )
        draw.line(
            (cx - int((22 - sway) * s), cy + int(78 * s), cx - int((36 - sway) * s), cy + int(122 * s)),
            fill=(90, 70, 36),
            width=7,
        )
    elif slug == "sky":
        draw.ellipse(box(-140, -120, 140, 96), fill=(92, 176, 240))
        draw.ellipse(box(36, -96, 124, -8), fill=(255, 206, 64), outline=INK, width=4)
        draw.ellipse(box(-118, -36, -28, 48), fill=WHITE, outline=INK, width=3)
        draw.ellipse(box(-72, -68, 28, 28), fill=WHITE, outline=INK, width=3)
        draw.ellipse(box(-22, -28, 68, 52), fill=WHITE, outline=INK, width=3)
    elif slug == "clap":
        gap = 8 if phase % 6 < 3 else 28
        skin = (255, 214, 170)
        for side in (-1, 1):
            ox = side * (48 + gap)
            draw.rounded_rectangle(box(ox - 40, -18, ox + 40, 86), radius=int(20 * s), fill=skin, outline=INK, width=4)
            for finger, height in ((-30, 86), (-10, 104), (10, 98), (28, 74)):
                draw.rounded_rectangle(
                    box(ox + finger - 9, -height, ox + finger + 11, 2),
                    radius=int(8 * s),
                    fill=skin,
                    outline=INK,
                    width=3,
                )
            thumb_x = ox - side * 46
            draw.ellipse(box(thumb_x - 18, 4, thumb_x + 18, 44), fill=skin, outline=INK, width=3)
    elif slug == "eat":
        bite = int(math.sin(phase / 1.6) * 5)
        skin = (255, 214, 186)
        draw.rounded_rectangle(box(-48, -4, 28, 96), radius=int(14 * s), fill=(70, 140, 210), outline=INK, width=4)
        draw.ellipse(box(-62, -112, 34, -16), fill=skin, outline=INK, width=4)
        draw.ellipse(box(-40, -82, -22, -62), fill=INK)
        draw.ellipse(box(-8, -82, 10, -62), fill=INK)
        draw.ellipse(box(-28, -52, 8, -28), fill=(220, 90, 90), outline=INK, width=3)
        draw.ellipse(box(18, -78 + bite, 92, -8 + bite), fill=(228, 42, 54), outline=INK, width=4)
        draw.ellipse(box(36, -58 + bite, 52, -40 + bite), fill=(255, 150, 150))
        draw.rectangle(box(50, -96 + bite, 60, -74 + bite), fill=(90, 60, 30))
        draw.line((cx + int(8 * s), cy - int(8 * s), cx + int(42 * s), cy - int(36 * s) + int(bite * s)), fill=skin, width=10)
    elif slug == "pencil":
        tilt = int(math.sin(phase / 1.7) * 6)
        draw.polygon(
            [
                (cx - int(18 * s), cy - int(118 * s) + int(tilt * s)),
                (cx + int(18 * s), cy - int(118 * s) + int(tilt * s)),
                (cx + int(18 * s), cy + int(62 * s) + int(tilt * s)),
                (cx - int(18 * s), cy + int(62 * s) + int(tilt * s)),
            ],
            fill=(255, 206, 64),
            outline=INK,
        )
        draw.rectangle(box(-18, -118 + tilt, 18, -78 + tilt), fill=(236, 120, 140), outline=INK, width=3)
        draw.rectangle(box(-18, -78 + tilt, 18, -62 + tilt), fill=(210, 210, 214), outline=INK, width=3)
        draw.polygon(
            [
                (cx - int(18 * s), cy + int(62 * s) + int(tilt * s)),
                (cx + int(18 * s), cy + int(62 * s) + int(tilt * s)),
                (cx + int(tilt * s), cy + int(118 * s)),
            ],
            fill=(232, 196, 140),
            outline=INK,
        )
        draw.polygon(
            [
                (cx - int(8 * s), cy + int(92 * s) + int(tilt * s)),
                (cx + int(8 * s), cy + int(92 * s) + int(tilt * s)),
                (cx + int(tilt * s), cy + int(118 * s)),
            ],
            fill=(42, 36, 48),
        )
    elif slug == "bag":
        bob = int(math.sin(phase / 1.8) * 4)
        draw.arc(box(-48, -128 + bob, 48, -36 + bob), 200, 340, fill=INK, width=8)
        draw.rounded_rectangle(box(-92, -48 + bob, 92, 96 + bob), radius=int(22 * s), fill=(70, 110, 190), outline=INK, width=5)
        draw.rounded_rectangle(box(-70, -8 + bob, 70, 52 + bob), radius=int(12 * s), fill=(96, 146, 220), outline=INK, width=4)
        draw.rectangle(box(-16, 8 + bob, 16, 36 + bob), fill=(255, 206, 64), outline=INK, width=3)
        draw.ellipse(box(-78, -36 + bob, -48, -8 + bob), fill=(48, 78, 150))
        draw.ellipse(box(48, -36 + bob, 78, -8 + bob), fill=(48, 78, 150))
    elif slug in {"n", "nest"}:
        bob = int(math.sin(phase / 1.8) * 4)
        # Tổ chim: vành cành cây ôm hai quả trứng, không vẽ mặt.
        draw.ellipse(box(-118, -8 + bob, 118, 92 + bob), fill=(150, 98, 48), outline=INK, width=5)
        draw.ellipse(box(-86, 8 + bob, 86, 78 + bob), fill=(196, 146, 78))
        for start, box_twig in (
            (190, (-132, -36, -28, 36)),
            (210, (-108, -58, -8, 18)),
            (250, (8, -58, 112, 22)),
            (300, (28, -28, 136, 48)),
        ):
            x0, y0, x1, y1 = box_twig
            draw.arc(box(x0, y0 + bob, x1, y1 + bob), start, start + 150, fill=(110, 70, 36), width=7)
        draw.ellipse(box(-52, -18 + bob, -4, 42 + bob), fill=(255, 246, 220), outline=INK, width=3)
        draw.ellipse(box(8, -28 + bob, 58, 36 + bob), fill=(255, 250, 230), outline=INK, width=3)
    elif slug == "lion":
        wag = int(math.sin(phase / 1.6) * 10)
        draw.ellipse(box(-128, -118, 128, 118), fill=(214, 132, 36), outline=INK, width=5)
        draw.ellipse(box(-78, -62, 78, 86), fill=(244, 186, 78), outline=INK, width=5)
        draw.ellipse(box(-58, -96, -18, -52), fill=(244, 186, 78), outline=INK, width=3)
        draw.ellipse(box(18, -96, 58, -52), fill=(244, 186, 78), outline=INK, width=3)
        blink = phase % 14 < 2
        if blink:
            draw.arc(box(-42, -18, -10, 8), 200, 340, fill=INK, width=4)
            draw.arc(box(10, -18, 42, 8), 200, 340, fill=INK, width=4)
        else:
            draw.ellipse(box(-40, -20, -12, 10), fill=INK)
            draw.ellipse(box(12, -20, 40, 10), fill=INK)
        draw.ellipse(box(-16, 8, 16, 32), fill=(120, 64, 48))
        draw.arc(box(-28, 24, 28, 52), 20, 160, fill=INK, width=3)
        draw.arc(box(70, 20, 140, 90 + wag), 200, 40, fill=(214, 132, 36), width=10)
    elif slug == "elephant":
        swing = int(math.sin(phase / 1.7) * 8)
        draw.ellipse(box(-128, -36, -48, 78), fill=(168, 176, 188), outline=INK, width=5)
        draw.ellipse(box(48, -36, 128, 78), fill=(168, 176, 188), outline=INK, width=5)
        draw.ellipse(box(-78, -78, 78, 78), fill=(186, 194, 204), outline=INK, width=5)
        draw.ellipse(box(-36, -36, -12, -10), fill=INK)
        draw.ellipse(box(12, -36, 36, -10), fill=INK)
        draw.rounded_rectangle(box(-18, 8 + swing, 22, 118 + swing), radius=int(16 * s), fill=(176, 184, 196), outline=INK, width=4)
        draw.ellipse(box(-28, 96 + swing, 32, 128 + swing), fill=(176, 184, 196), outline=INK, width=3)
    elif slug == "spoon":
        tilt = int(math.sin(phase / 1.7) * 6)
        draw.ellipse(box(-48, -118 + tilt, 48, -18 + tilt), fill=(196, 204, 214), outline=INK, width=5)
        draw.ellipse(box(-28, -98 + tilt, 18, -48 + tilt), fill=(230, 236, 242))
        draw.rounded_rectangle(box(-14, -28 + tilt, 14, 118 + tilt), radius=int(10 * s), fill=(176, 184, 196), outline=INK, width=4)
    elif slug == "soup":
        steam = (phase * 5) % 18
        draw.ellipse(box(-108, -8, 108, 96), fill=(232, 92, 64), outline=INK, width=5)
        draw.ellipse(box(-78, 8, 78, 72), fill=(255, 186, 72))
        draw.arc(box(-28, -78 - steam, 8, -18 - steam), 200, 340, fill=(120, 140, 160), width=4)
        draw.arc(box(8, -92 - steam, 44, -28 - steam), 200, 340, fill=(120, 140, 160), width=4)
    elif slug == "mango":
        bob = int(math.sin(phase / 1.8) * 5)
        draw.ellipse(box(-78, -86 + bob, 86, 108 + bob), fill=(255, 176, 36), outline=INK, width=5)
        draw.ellipse(box(-36, -42 + bob, 8, 8 + bob), fill=(255, 220, 120))
        draw.ellipse(box(18, -108 + bob, 72, -58 + bob), fill=(56, 158, 64), outline=INK, width=3)
    elif slug == "monkey":
        wag = int(math.sin(phase / 1.5) * 12)
        draw.ellipse(box(-118, -48, -58, 28), fill=(168, 108, 62), outline=INK, width=4)
        draw.ellipse(box(58, -48, 118, 28), fill=(168, 108, 62), outline=INK, width=4)
        draw.ellipse(box(-78, -72, 78, 88), fill=(196, 132, 78), outline=INK, width=5)
        draw.ellipse(box(-48, -18, 48, 62), fill=(232, 186, 140))
        draw.ellipse(box(-32, -28, -8, -2), fill=INK)
        draw.ellipse(box(8, -28, 32, -2), fill=INK)
        draw.arc(box(-18, 8, 18, 36), 20, 160, fill=INK, width=3)
        draw.arc(box(60, 10, 140, 100 + wag), 200, 30, fill=(168, 108, 62), width=10)
    elif slug == "frog":
        hop = -int(abs(math.sin(phase / 2.0)) * 12 * s)
        cy = cy + hop
        draw.ellipse(box(-108, -8, 108, 96), fill=(72, 168, 64), outline=INK, width=5)
        draw.ellipse(box(-78, -78, -8, -8), fill=(92, 188, 78), outline=INK, width=4)
        draw.ellipse(box(8, -78, 78, -8), fill=(92, 188, 78), outline=INK, width=4)
        draw.ellipse(box(-62, -62, -28, -28), fill=WHITE, outline=INK, width=3)
        draw.ellipse(box(28, -62, 62, -28), fill=WHITE, outline=INK, width=3)
        draw.ellipse(box(-52, -52, -36, -36), fill=INK)
        draw.ellipse(box(38, -52, 54, -36), fill=INK)
        draw.arc(box(-28, 8, 28, 42), 20, 160, fill=INK, width=4)
        draw.ellipse(box(-128, 48, -72, 92), fill=(56, 140, 52), outline=INK, width=3)
        draw.ellipse(box(72, 48, 128, 92), fill=(56, 140, 52), outline=INK, width=3)
    elif slug == "arm":
        wave = int(math.sin(phase / 1.6) * 8)
        skin = (255, 214, 170)
        draw.rounded_rectangle(box(-28, -18, 36, 118), radius=int(22 * s), fill=skin, outline=INK, width=5)
        draw.ellipse(box(-52, -108 + wave, 58, 8 + wave), fill=skin, outline=INK, width=5)
        for finger, x in enumerate((-36, -12, 12, 34)):
            draw.rounded_rectangle(box(x - 10, -148 + wave, x + 12, -78 + wave), radius=int(8 * s), fill=skin, outline=INK, width=3)
        draw.ellipse(box(-78, -78 + wave, -36, -28 + wave), fill=skin, outline=INK, width=3)
    elif slug == "stand":
        skin = (255, 214, 186)
        draw.rounded_rectangle(box(-40, -18, 40, 58), radius=int(16 * s), fill=(46, 140, 110), outline=INK, width=4)
        draw.ellipse(box(-48, -112, 48, -16), fill=skin, outline=INK, width=4)
        draw.ellipse(box(-22, -78, -6, -60), fill=INK)
        draw.ellipse(box(6, -78, 22, -60), fill=INK)
        draw.arc(box(-16, -52, 16, -30), 20, 160, fill=INK, width=3)
        draw.line((cx - int(18 * s), cy + int(52 * s), cx - int(22 * s), cy + int(118 * s)), fill=(46, 78, 150), width=12)
        draw.line((cx + int(18 * s), cy + int(52 * s), cx + int(22 * s), cy + int(118 * s)), fill=(46, 78, 150), width=12)
        draw.ellipse(box(-42, 108, -4, 128), fill=(36, 58, 120), outline=INK, width=3)
        draw.ellipse(box(4, 108, 42, 128), fill=(36, 58, 120), outline=INK, width=3)
        draw.line((cx - int(36 * s), cy - int(4 * s), cx - int(78 * s), cy + int(36 * s)), fill=skin, width=10)
        draw.line((cx + int(36 * s), cy - int(4 * s), cx + int(78 * s), cy + int(36 * s)), fill=skin, width=10)
    elif slug == "door":
        swing = int(math.sin(phase / 2.0) * 4)
        draw.rounded_rectangle(box(-78, -128, 78, 128), radius=int(8 * s), fill=(168, 104, 52), outline=INK, width=6)
        draw.rounded_rectangle(box(-58, -108, 58, 108), radius=int(6 * s), fill=(196, 132, 72), outline=INK, width=3)
        draw.ellipse(box(28 + swing, -8, 52 + swing, 16), fill=(255, 206, 64), outline=INK, width=3)
    elif slug == "q":
        bob = int(math.sin(phase / 1.8) * 4)
        # Vương miện có ba chóp và ngọc, để bé nhận ra queen.
        draw.polygon(
            [
                (cx - int(108 * s), cy + int(48 * s) + int(bob * s)),
                (cx - int(108 * s), cy - int(18 * s) + int(bob * s)),
                (cx - int(62 * s), cy + int(8 * s) + int(bob * s)),
                (cx, cy - int(78 * s) + int(bob * s)),
                (cx + int(62 * s), cy + int(8 * s) + int(bob * s)),
                (cx + int(108 * s), cy - int(18 * s) + int(bob * s)),
                (cx + int(108 * s), cy + int(48 * s) + int(bob * s)),
            ],
            fill=(255, 206, 64),
            outline=INK,
        )
        draw.rectangle(box(-108, 36 + bob, 108, 72 + bob), fill=(232, 168, 36), outline=INK, width=4)
        draw.ellipse(box(-16, -28 + bob, 16, 4 + bob), fill=(220, 48, 72), outline=INK, width=3)
        draw.ellipse(box(-92, -8 + bob, -64, 20 + bob), fill=(70, 130, 220), outline=INK, width=3)
        draw.ellipse(box(64, -8 + bob, 92, 20 + bob), fill=(70, 130, 220), outline=INK, width=3)
    elif slug == "bear":
        blink = phase % 14 < 2
        draw.ellipse(box(-108, -78, -48, -18), fill=(150, 96, 52), outline=INK, width=4)
        draw.ellipse(box(48, -78, 108, -18), fill=(150, 96, 52), outline=INK, width=4)
        draw.ellipse(box(-92, -58, 92, 108), fill=(176, 116, 64), outline=INK, width=5)
        draw.ellipse(box(-48, 8, 48, 78), fill=(214, 168, 112))
        if blink:
            draw.arc(box(-42, -18, -10, 8), 200, 340, fill=INK, width=4)
            draw.arc(box(10, -18, 42, 8), 200, 340, fill=INK, width=4)
        else:
            draw.ellipse(box(-40, -20, -12, 10), fill=INK)
            draw.ellipse(box(12, -20, 40, 10), fill=INK)
        draw.ellipse(box(-18, 16, 18, 44), fill=(70, 42, 32))
        draw.arc(box(-22, 36, 22, 62), 20, 160, fill=INK, width=3)
    elif slug == "turtle":
        step = int(math.sin(phase / 1.8) * 6)
        draw.ellipse(box(-108, -28, 78, 88), fill=(56, 140, 64), outline=INK, width=5)
        draw.arc(box(-78, -8, 48, 68), 200, 340, fill=(36, 100, 48), width=4)
        draw.ellipse(box(48, -18 + step, 118, 48 + step), fill=(120, 176, 72), outline=INK, width=4)
        draw.ellipse(box(86, -4 + step, 102, 12 + step), fill=INK)
        draw.ellipse(box(-128, 28, -78, 62), fill=(120, 176, 72), outline=INK, width=3)
        draw.ellipse(box(-48, 68, 8, 102), fill=(120, 176, 72), outline=INK, width=3)
        draw.ellipse(box(18, 62, 68, 96), fill=(120, 176, 72), outline=INK, width=3)
    elif slug == "bed":
        draw.rounded_rectangle(box(-128, -8, 128, 78), radius=int(16 * s), fill=(90, 140, 210), outline=INK, width=5)
        draw.rounded_rectangle(box(-128, -48, -48, 28), radius=int(14 * s), fill=(255, 248, 230), outline=INK, width=4)
        draw.rectangle(box(-118, 70, -96, 112), fill=(120, 78, 42), outline=INK, width=3)
        draw.rectangle(box(96, 70, 118, 112), fill=(120, 78, 42), outline=INK, width=3)
        draw.ellipse(box(-28, 8, 48, 52), fill=(120, 176, 230))
    elif slug == "window":
        draw.rounded_rectangle(box(-108, -118, 108, 108), radius=int(8 * s), fill=(168, 112, 62), outline=INK, width=6)
        draw.rectangle(box(-86, -96, -8, -8), fill=(150, 210, 245), outline=INK, width=4)
        draw.rectangle(box(8, -96, 86, -8), fill=(150, 210, 245), outline=INK, width=4)
        draw.rectangle(box(-86, 8, -8, 86), fill=(150, 210, 245), outline=INK, width=4)
        draw.rectangle(box(8, 8, 86, 86), fill=(150, 210, 245), outline=INK, width=4)
    elif slug == "noodles":
        steam = (phase * 4) % 16
        draw.ellipse(box(-108, -18, 108, 96), fill=(232, 92, 64), outline=INK, width=5)
        draw.ellipse(box(-82, -2, 82, 78), fill=(255, 236, 196))
        for y, color in ((8, (255, 206, 72)), (24, (255, 184, 48)), (40, (255, 206, 72)), (56, (255, 184, 48))):
            draw.arc(box(-68, y - 16, 68, y + 22), 200, 340, fill=color, width=7)
        draw.arc(box(-48, -28 - steam, -8, 8 - steam), 200, 340, fill=(120, 140, 160), width=4)
        draw.arc(box(8, -42 - steam, 48, -2 - steam), 200, 340, fill=(120, 140, 160), width=4)
    elif slug == "cheese":
        bob = int(math.sin(phase / 1.8) * 4)
        draw.polygon(
            [
                (cx - int(108 * s), cy + int(48 * s) + int(bob * s)),
                (cx - int(78 * s), cy - int(62 * s) + int(bob * s)),
                (cx + int(108 * s), cy - int(18 * s) + int(bob * s)),
                (cx + int(78 * s), cy + int(78 * s) + int(bob * s)),
            ],
            fill=(255, 206, 64),
        )
        draw.line((cx - int(108 * s), cy + int(48 * s) + int(bob * s), cx - int(78 * s), cy - int(62 * s) + int(bob * s)), fill=INK, width=5)
        draw.line((cx - int(78 * s), cy - int(62 * s) + int(bob * s), cx + int(108 * s), cy - int(18 * s) + int(bob * s)), fill=INK, width=5)
        draw.line((cx + int(108 * s), cy - int(18 * s) + int(bob * s), cx + int(78 * s), cy + int(78 * s) + int(bob * s)), fill=INK, width=5)
        draw.line((cx + int(78 * s), cy + int(78 * s) + int(bob * s), cx - int(108 * s), cy + int(48 * s) + int(bob * s)), fill=INK, width=5)
        draw.ellipse(box(-28, -8 + bob, 8, 28 + bob), fill=(232, 168, 36), outline=INK, width=2)
        draw.ellipse(box(28, 8 + bob, 62, 42 + bob), fill=(232, 168, 36), outline=INK, width=2)
        draw.ellipse(box(-8, 28 + bob, 22, 58 + bob), fill=(232, 168, 36), outline=INK, width=2)
    elif slug == "grass":
        sway = int(math.sin(phase / 1.6) * 8)
        for x, h in ((-78, 108), (-38, 128), (4, 116), (46, 132), (82, 100)):
            draw.polygon(
                [
                    (cx + int((x - 16) * s), cy + int(88 * s)),
                    (cx + int((x + sway) * s), cy - int(h * s)),
                    (cx + int((x + 18) * s), cy + int(88 * s)),
                ],
                fill=(56, 158, 64),
                outline=INK,
            )
    elif slug == "bee":
        flap = int(math.sin(phase / 1.3) * 10)
        draw.ellipse(box(-78, -18 - flap, -8, 42 - flap), fill=(230, 240, 255), outline=INK, width=3)
        draw.ellipse(box(8, -18 + flap, 78, 42 + flap), fill=(230, 240, 255), outline=INK, width=3)
        draw.ellipse(box(-70, -28, 70, 62), fill=(255, 206, 48), outline=INK, width=5)
        draw.rectangle(box(-48, 8, 48, 22), fill=(42, 36, 32))
        draw.rectangle(box(-40, 32, 40, 46), fill=(42, 36, 32))
        draw.ellipse(box(-36, -18, -12, 6), fill=INK)
        draw.ellipse(box(12, -18, 36, 6), fill=INK)
        draw.line((cx - int(18 * s), cy - int(28 * s), cx - int(36 * s), cy - int(68 * s)), fill=INK, width=3)
        draw.line((cx + int(18 * s), cy - int(28 * s), cx + int(36 * s), cy - int(68 * s)), fill=INK, width=3)
    elif slug == "open":
        skin = (255, 214, 186)
        draw.rounded_rectangle(box(-28, -128, 78, 108), radius=int(8 * s), fill=(168, 104, 52), outline=INK, width=5)
        draw.polygon(
            [
                (cx - int(18 * s), cy - int(118 * s)),
                (cx - int(108 * s), cy - int(78 * s)),
                (cx - int(108 * s), cy + int(88 * s)),
                (cx - int(18 * s), cy + int(98 * s)),
            ],
            fill=(196, 132, 72),
            outline=INK,
        )
        draw.rounded_rectangle(box(18, -36, 62, 28), radius=int(10 * s), fill=skin, outline=INK, width=3)
    elif slug == "close":
        skin = (255, 214, 186)
        draw.rounded_rectangle(box(-78, -128, 78, 118), radius=int(8 * s), fill=(120, 78, 48), outline=INK, width=6)
        draw.rounded_rectangle(box(-58, -108, 58, 98), radius=int(6 * s), fill=(150, 98, 58), outline=INK, width=3)
        draw.ellipse(box(22, -8, 46, 16), fill=(255, 206, 64), outline=INK, width=3)
        draw.rounded_rectangle(box(48, -28, 108, 36), radius=int(12 * s), fill=skin, outline=INK, width=3)
    elif slug == "car":
        roll = int(math.sin(phase / 1.5) * 4)
        draw.rounded_rectangle(box(-128, -8 + roll, 128, 62 + roll), radius=int(18 * s), fill=(220, 56, 64), outline=INK, width=5)
        draw.polygon(
            [
                (cx - int(62 * s), cy - int(8 * s) + int(roll * s)),
                (cx - int(28 * s), cy - int(68 * s) + int(roll * s)),
                (cx + int(48 * s), cy - int(68 * s) + int(roll * s)),
                (cx + int(78 * s), cy - int(8 * s) + int(roll * s)),
            ],
            fill=(255, 120, 120),
            outline=INK,
        )
        draw.rectangle(box(-18, -58 + roll, 38, -16 + roll), fill=(170, 220, 245), outline=INK, width=3)
        draw.ellipse(box(-92, 42 + roll, -42, 92 + roll), fill=(42, 42, 48), outline=INK, width=4)
        draw.ellipse(box(48, 42 + roll, 98, 92 + roll), fill=(42, 42, 48), outline=INK, width=4)
    elif slug == "bus":
        roll = int(math.sin(phase / 1.5) * 4)
        draw.rounded_rectangle(box(-138, -78 + roll, 138, 62 + roll), radius=int(16 * s), fill=(255, 196, 48), outline=INK, width=5)
        for x in (-108, -48, 12, 72):
            draw.rectangle(box(x, -58 + roll, x + 42, -8 + roll), fill=(170, 220, 245), outline=INK, width=3)
        draw.rectangle(box(-128, 8 + roll, 128, 28 + roll), fill=(232, 150, 36))
        draw.ellipse(box(-98, 42 + roll, -48, 92 + roll), fill=(42, 42, 48), outline=INK, width=4)
        draw.ellipse(box(52, 42 + roll, 102, 92 + roll), fill=(42, 42, 48), outline=INK, width=4)
    elif slug == "ant":
        step = int(math.sin(phase / 1.4) * 5)
        draw.ellipse(box(-28, -18, 28, 36), fill=(92, 52, 36), outline=INK, width=4)
        draw.ellipse(box(-22, -62, 22, -12), fill=(120, 68, 42), outline=INK, width=4)
        draw.ellipse(box(-18, 22, 18, 78), fill=(72, 40, 28), outline=INK, width=4)
        draw.ellipse(box(-10, -48, -2, -40), fill=INK)
        draw.ellipse(box(2, -48, 10, -40), fill=INK)
        draw.line((cx - int(8 * s), cy - int(58 * s), cx - int(28 * s), cy - int(92 * s)), fill=INK, width=3)
        draw.line((cx + int(8 * s), cy - int(58 * s), cx + int(28 * s), cy - int(92 * s)), fill=INK, width=3)
        for y in (-8, 16, 40):
            draw.line((cx - int(24 * s), cy + int(y * s), cx - int(78 * s), cy + int((y + step) * s)), fill=INK, width=4)
            draw.line((cx + int(24 * s), cy + int(y * s), cx + int(78 * s), cy + int((y - step) * s)), fill=INK, width=4)
    elif slug == "snake":
        sway = int(math.sin(phase / 1.6) * 8)
        body = [
            (cx - int(120 * s), cy + int(48 * s)),
            (cx - int(70 * s), cy + int(8 * s) + int(sway * s)),
            (cx - int(16 * s), cy + int(42 * s) - int(sway * s)),
            (cx + int(36 * s), cy + int(4 * s) + int(sway * s)),
            (cx + int(78 * s), cy - int(28 * s)),
        ]
        draw.line(body, fill=(56, 150, 64), width=max(16, int(28 * s)), joint="curve")
        draw.ellipse(box(58, -78, 128, -12), fill=(72, 168, 72), outline=INK, width=4)
        draw.ellipse(box(92, -58, 108, -42), fill=INK)
        draw.line((cx + int(122 * s), cy - int(36 * s), cx + int(148 * s), cy - int(28 * s)), fill=(220, 64, 78), width=3)
    elif slug == "chair":
        draw.rounded_rectangle(box(-78, -8, 78, 28), radius=int(8 * s), fill=(168, 104, 52), outline=INK, width=5)
        draw.rounded_rectangle(box(-78, -118, -42, 20), radius=int(8 * s), fill=(140, 84, 42), outline=INK, width=5)
        draw.rectangle(box(-68, 28, -48, 112), fill=(120, 72, 36), outline=INK, width=3)
        draw.rectangle(box(48, 28, 68, 112), fill=(120, 72, 36), outline=INK, width=3)
    elif slug == "table":
        draw.rounded_rectangle(box(-128, -28, 128, 12), radius=int(8 * s), fill=(176, 116, 62), outline=INK, width=5)
        draw.rectangle(box(-108, 12, -84, 112), fill=(140, 84, 42), outline=INK, width=3)
        draw.rectangle(box(84, 12, 108, 112), fill=(140, 84, 42), outline=INK, width=3)
        draw.rectangle(box(-20, 12, 4, 112), fill=(140, 84, 42), outline=INK, width=3)
    elif slug == "cookie":
        bob = int(math.sin(phase / 1.8) * 4)
        draw.ellipse(box(-96, -96 + bob, 96, 96 + bob), fill=(214, 150, 72), outline=INK, width=5)
        for x, y in ((-42, -28), (8, -48), (36, -8), (-18, 12), (22, 38), (-48, 28)):
            draw.ellipse(box(x - 12, y - 12 + bob, x + 12, y + 12 + bob), fill=(92, 52, 32))
    elif slug == "rock":
        draw.polygon(
            [
                (cx - int(108 * s), cy + int(48 * s)),
                (cx - int(78 * s), cy - int(42 * s)),
                (cx - int(8 * s), cy - int(78 * s)),
                (cx + int(72 * s), cy - int(36 * s)),
                (cx + int(112 * s), cy + int(28 * s)),
                (cx + int(48 * s), cy + int(78 * s)),
                (cx - int(62 * s), cy + int(72 * s)),
            ],
            fill=(150, 154, 162),
            outline=INK,
        )
        draw.ellipse(box(-36, -18, 8, 22), fill=(186, 190, 196))
    elif slug == "hill":
        draw.pieslice(box(-140, -40, 140, 150), 180, 360, fill=(72, 158, 64), outline=INK, width=5)
        draw.ellipse(box(-28, -8, 18, 28), fill=(56, 132, 52))
    elif slug == "wash":
        bubble = (phase * 3) % 12
        skin = (255, 214, 186)
        draw.rounded_rectangle(box(-108, 28, 108, 108), radius=int(16 * s), fill=(90, 170, 220), outline=INK, width=4)
        draw.ellipse(box(-92, 8, 92, 52), fill=(186, 226, 250))
        for side in (-1, 1):
            ox = side * 42
            draw.rounded_rectangle(box(ox - 28, -48, ox + 28, 28), radius=int(14 * s), fill=skin, outline=INK, width=4)
            for finger, height in ((-16, 78), (0, 92), (16, 80)):
                draw.rounded_rectangle(
                    box(ox + finger - 8, -height, ox + finger + 8, -28),
                    radius=int(6 * s),
                    fill=skin,
                    outline=INK,
                    width=3,
                )
        draw.ellipse(box(-62, -108 - bubble, -34, -80 - bubble), fill=(210, 236, 252), outline=INK, width=3)
        draw.ellipse(box(28, -118 - bubble, 62, -84 - bubble), fill=(210, 236, 252), outline=INK, width=3)
    elif slug == "tooth":
        draw.rounded_rectangle(box(-62, -88, 62, 28), radius=int(28 * s), fill=(252, 252, 255), outline=INK, width=5)
        draw.polygon(
            [
                (cx - int(48 * s), cy + int(8 * s)),
                (cx - int(28 * s), cy + int(88 * s)),
                (cx - int(8 * s), cy + int(18 * s)),
            ],
            fill=(252, 252, 255),
            outline=INK,
        )
        draw.polygon(
            [
                (cx + int(8 * s), cy + int(18 * s)),
                (cx + int(28 * s), cy + int(88 * s)),
                (cx + int(48 * s), cy + int(8 * s)),
            ],
            fill=(252, 252, 255),
            outline=INK,
        )
        draw.ellipse(box(-28, -52, -4, -28), fill=(220, 232, 245))
    elif slug == "train":
        roll = int(math.sin(phase / 1.5) * 3)
        draw.rounded_rectangle(box(-40, -78 + roll, 128, 48 + roll), radius=int(12 * s), fill=(56, 110, 196), outline=INK, width=5)
        draw.rectangle(box(18, -58 + roll, 78, -8 + roll), fill=(170, 220, 245), outline=INK, width=3)
        draw.rounded_rectangle(box(-128, -28 + roll, -28, 48 + roll), radius=int(10 * s), fill=(220, 64, 72), outline=INK, width=5)
        draw.rectangle(box(-108, -8 + roll, -58, 22 + roll), fill=(255, 206, 64))
        for x in (-98, -48, 18, 78):
            draw.ellipse(box(x, 36 + roll, x + 36, 72 + roll), fill=(42, 42, 48), outline=INK, width=3)
    elif slug == "bike":
        roll = int(phase * 8) % 20
        draw.ellipse(box(-118, 8, -38, 88), outline=INK, width=6)
        draw.ellipse(box(38, 8, 118, 88), outline=INK, width=6)
        draw.line((cx - int(78 * s), cy + int(48 * s), cx - int(8 * s), cy - int(28 * s)), fill=INK, width=5)
        draw.line((cx - int(8 * s), cy - int(28 * s), cx + int(78 * s), cy + int(48 * s)), fill=INK, width=5)
        draw.line((cx - int(8 * s), cy - int(28 * s), cx + int(18 * s), cy + int(48 * s)), fill=(220, 64, 72), width=5)
        draw.line((cx - int(28 * s), cy - int(48 * s), cx + int(8 * s), cy - int(28 * s)), fill=INK, width=5)
        draw.ellipse(box(-18, 28, 18, 64), outline=INK, width=4)
    elif slug == "plane":
        fly = int(math.sin(phase / 1.6) * 6)
        draw.ellipse(box(-128, -28 + fly, 108, 36 + fly), fill=(236, 242, 250), outline=INK, width=5)
        draw.polygon(
            [
                (cx - int(18 * s), cy - int(8 * s) + int(fly * s)),
                (cx - int(8 * s), cy - int(88 * s) + int(fly * s)),
                (cx + int(48 * s), cy - int(8 * s) + int(fly * s)),
            ],
            fill=(70, 130, 210),
            outline=INK,
        )
        draw.polygon(
            [
                (cx - int(8 * s), cy + int(18 * s) + int(fly * s)),
                (cx + int(28 * s), cy + int(78 * s) + int(fly * s)),
                (cx + int(62 * s), cy + int(18 * s) + int(fly * s)),
            ],
            fill=(70, 130, 210),
            outline=INK,
        )
        draw.polygon(
            [
                (cx - int(118 * s), cy - int(8 * s) + int(fly * s)),
                (cx - int(148 * s), cy - int(62 * s) + int(fly * s)),
                (cx - int(88 * s), cy - int(8 * s) + int(fly * s)),
            ],
            fill=(220, 64, 72),
            outline=INK,
        )
        draw.ellipse(box(48, -16 + fly, 78, 8 + fly), fill=(170, 220, 245), outline=INK, width=3)
    elif slug in {"tiger", "t"}:
        wag = int(math.sin(phase / 1.6) * 8)
        orange = (232, 140, 36)
        draw.ellipse(box(-108, -18, 62, 62), fill=orange, outline=INK, width=5)
        draw.rectangle(box(-78, 42, -52, 108), fill=orange, outline=INK, width=3)
        draw.rectangle(box(-28, 42, -2, 108), fill=orange, outline=INK, width=3)
        draw.rectangle(box(8, 42, 34, 108), fill=orange, outline=INK, width=3)
        draw.ellipse(box(8, -78, 112, 28), fill=(242, 162, 52), outline=INK, width=5)
        draw.ellipse(box(28, -108, 56, -68), fill=(242, 162, 52), outline=INK, width=3)
        draw.ellipse(box(74, -108, 102, -68), fill=(242, 162, 52), outline=INK, width=3)
        draw.ellipse(box(34, -100, 50, -76), fill=(255, 196, 170))
        draw.ellipse(box(80, -100, 96, -76), fill=(255, 196, 170))
        blink = phase % 14 < 2
        if blink:
            draw.arc(box(50, -58, 74, -36), 200, 340, fill=INK, width=4)
            draw.arc(box(84, -58, 108, -36), 200, 340, fill=INK, width=4)
        else:
            draw.ellipse(box(52, -60, 72, -38), fill=INK)
            draw.ellipse(box(86, -60, 106, -38), fill=INK)
        draw.polygon(
            [
                (cx + int(68 * s), cy - int(30 * s)),
                (cx + int(80 * s), cy - int(12 * s)),
                (cx + int(94 * s), cy - int(30 * s)),
            ],
            fill=(220, 72, 78),
            outline=INK,
        )
        for x in (-78, -48, -18, 12):
            draw.line((cx + int(x * s), cy - int(8 * s), cx + int((x + 8) * s), cy + int(36 * s)), fill=INK, width=6)
        draw.line((cx + int(62 * s), cy - int(78 * s), cx + int(70 * s), cy - int(58 * s)), fill=INK, width=4)
        draw.line((cx + int(78 * s), cy - int(82 * s), cx + int(78 * s), cy - int(60 * s)), fill=INK, width=4)
        draw.line((cx + int(94 * s), cy - int(78 * s), cx + int(86 * s), cy - int(58 * s)), fill=INK, width=4)
        tail = [
            (cx - int(100 * s), cy + int(8 * s)),
            (cx - int(138 * s), cy - int(18 * s) + int(wag * s)),
            (cx - int(118 * s), cy - int(62 * s) + int(wag * s)),
        ]
        draw.line(tail, fill=orange, width=max(10, int(14 * s)), joint="curve")
    elif slug in {"umbrella", "u"}:
        sway = int(math.sin(phase / 1.7) * 6)
        draw.pieslice(box(-128, -108 + sway, 128, 36 + sway), 180, 360, fill=(56, 122, 214), outline=INK, width=5)
        draw.pieslice(box(-128, -108 + sway, -20, 36 + sway), 180, 360, fill=(220, 64, 78))
        draw.pieslice(box(20, -108 + sway, 128, 36 + sway), 180, 360, fill=(255, 196, 48))
        draw.arc(box(-128, -108 + sway, 128, 36 + sway), 180, 360, fill=INK, width=5)
        draw.line((cx, cy - int(28 * s) + int(sway * s), cx, cy + int(78 * s)), fill=INK, width=6)
        draw.arc(box(-8, 58, 36, 108), 0, 180, fill=INK, width=6)
    elif slug == "owl":
        blink = phase % 16 < 2
        draw.ellipse(box(-88, -48, 88, 108), fill=(150, 98, 58), outline=INK, width=5)
        draw.ellipse(box(-52, 8, 52, 88), fill=(214, 176, 132))
        draw.polygon(
            [
                (cx - int(78 * s), cy - int(28 * s)),
                (cx - int(58 * s), cy - int(108 * s)),
                (cx - int(28 * s), cy - int(36 * s)),
            ],
            fill=(150, 98, 58),
            outline=INK,
        )
        draw.polygon(
            [
                (cx + int(28 * s), cy - int(36 * s)),
                (cx + int(58 * s), cy - int(108 * s)),
                (cx + int(78 * s), cy - int(28 * s)),
            ],
            fill=(150, 98, 58),
            outline=INK,
        )
        draw.ellipse(box(-62, -58, -6, 2), fill=(255, 236, 180), outline=INK, width=4)
        draw.ellipse(box(6, -58, 62, 2), fill=(255, 236, 180), outline=INK, width=4)
        if blink:
            draw.arc(box(-48, -36, -20, -12), 200, 340, fill=INK, width=4)
            draw.arc(box(20, -36, 48, -12), 200, 340, fill=INK, width=4)
        else:
            draw.ellipse(box(-44, -38, -22, -14), fill=INK)
            draw.ellipse(box(22, -38, 44, -14), fill=INK)
        draw.polygon(
            [
                (cx - int(12 * s), cy - int(8 * s)),
                (cx + int(12 * s), cy - int(8 * s)),
                (cx, cy + int(16 * s)),
            ],
            fill=(232, 146, 36),
            outline=INK,
        )
    elif slug == "bowl":
        steam = (phase * 4) % 14
        draw.ellipse(box(-112, -8, 112, 108), fill=(70, 132, 196), outline=INK, width=5)
        draw.ellipse(box(-118, -42, 118, 28), fill=(236, 242, 248), outline=INK, width=5)
        draw.ellipse(box(-82, -24, 82, 14), fill=(255, 206, 96))
        draw.arc(box(-24, -88 - steam, 8, -38 - steam), 200, 340, fill=(120, 140, 160), width=4)
        draw.arc(box(10, -100 - steam, 42, -44 - steam), 200, 340, fill=(120, 140, 160), width=4)
    elif slug == "fork":
        tilt = int(math.sin(phase / 1.8) * 5)
        for x in (-36, -8, 20):
            draw.rounded_rectangle(box(x, -118 + tilt, x + 16, -18 + tilt), radius=int(6 * s), fill=(196, 204, 214), outline=INK, width=3)
        draw.rounded_rectangle(box(-42, -28 + tilt, 42, 8 + tilt), radius=int(8 * s), fill=(176, 184, 196), outline=INK, width=4)
        draw.rounded_rectangle(box(-14, 0 + tilt, 14, 118 + tilt), radius=int(10 * s), fill=(168, 176, 188), outline=INK, width=4)
    elif slug == "pear":
        bob = int(math.sin(phase / 1.8) * 5)
        draw.ellipse(box(-78, -28 + bob, 78, 112 + bob), fill=(168, 196, 52), outline=INK, width=5)
        draw.ellipse(box(-52, -92 + bob, 52, 8 + bob), fill=(186, 210, 64), outline=INK, width=5)
        draw.ellipse(box(-28, -62 + bob, 4, -28 + bob), fill=(220, 232, 140))
        draw.rectangle(box(-6, -118 + bob, 6, -78 + bob), fill=(110, 72, 36))
        draw.ellipse(box(4, -112 + bob, 42, -82 + bob), fill=(56, 158, 64), outline=INK, width=3)
    elif slug == "watermelon":
        bob = int(math.sin(phase / 1.8) * 4)
        draw.pieslice(box(-128, -48 + bob, 128, 128 + bob), 200, 340, fill=(46, 140, 62), outline=INK, width=5)
        draw.pieslice(box(-108, -28 + bob, 108, 112 + bob), 205, 335, fill=(232, 72, 84))
        for x, y in ((-32, 8), (0, 18), (32, 8), (-14, 28), (16, 30)):
            draw.ellipse(box(x - 6, y - 8 + bob, x + 6, y + 8 + bob), fill=INK)
    elif slug == "river":
        flow = (phase * 6) % 24
        draw.polygon(
            [
                (cx - int(140 * s), cy + int(18 * s)),
                (cx - int(40 * s), cy - int(8 * s)),
                (cx + int(40 * s), cy + int(28 * s)),
                (cx + int(140 * s), cy + int(4 * s)),
                (cx + int(140 * s), cy + int(78 * s)),
                (cx + int(30 * s), cy + int(98 * s)),
                (cx - int(50 * s), cy + int(62 * s)),
                (cx - int(140 * s), cy + int(88 * s)),
            ],
            fill=(56, 140, 214),
            outline=INK,
        )
        draw.arc(box(-90 + flow, 18, -20 + flow, 52), 200, 340, fill=(186, 226, 250), width=4)
        draw.arc(box(10 - flow, 36, 86 - flow, 72), 200, 340, fill=(186, 226, 250), width=4)
        draw.ellipse(box(-128, -28, -48, 28), fill=(72, 158, 64), outline=INK, width=3)
        draw.ellipse(box(56, -18, 132, 36), fill=(72, 158, 64), outline=INK, width=3)
    elif slug == "mountain":
        draw.polygon(
            [
                (cx - int(140 * s), cy + int(88 * s)),
                (cx - int(48 * s), cy - int(78 * s)),
                (cx + int(28 * s), cy + int(88 * s)),
            ],
            fill=(120, 132, 148),
            outline=INK,
        )
        draw.polygon(
            [
                (cx - int(20 * s), cy + int(88 * s)),
                (cx + int(62 * s), cy - int(108 * s)),
                (cx + int(140 * s), cy + int(88 * s)),
            ],
            fill=(96, 112, 132),
            outline=INK,
        )
        draw.polygon(
            [
                (cx + int(36 * s), cy - int(48 * s)),
                (cx + int(62 * s), cy - int(108 * s)),
                (cx + int(90 * s), cy - int(42 * s)),
            ],
            fill=(244, 248, 252),
            outline=INK,
        )
    elif slug == "smile":
        skin = (255, 206, 120)
        draw.ellipse(box(-96, -96, 96, 96), fill=skin, outline=INK, width=5)
        draw.arc(box(-46, -42, -14, -8), 200, 340, fill=INK, width=5)
        draw.arc(box(14, -42, 46, -8), 200, 340, fill=INK, width=5)
        draw.pieslice(box(-52, -8, 52, 62), 10, 170, fill=(180, 60, 80), outline=INK, width=4)
        draw.rectangle(box(-36, 4, 36, 22), fill=WHITE)
        draw.ellipse(box(-68, 8, -40, 30), fill=(255, 150, 140))
        draw.ellipse(box(40, 8, 68, 30), fill=(255, 150, 140))
    elif slug == "hug":
        squeeze = 6 if phase % 8 < 4 else 0
        skin = (255, 214, 186)
        draw.ellipse(box(-118 + squeeze, -78, -38 + squeeze, 8), fill=skin, outline=INK, width=4)
        draw.ellipse(box(38 - squeeze, -78, 118 - squeeze, 8), fill=skin, outline=INK, width=4)
        draw.ellipse(box(-96 + squeeze, -48, -78 + squeeze, -30), fill=INK)
        draw.ellipse(box(-72 + squeeze, -48, -54 + squeeze, -30), fill=INK)
        draw.ellipse(box(54 - squeeze, -48, 72 - squeeze, -30), fill=INK)
        draw.ellipse(box(78 - squeeze, -48, 96 - squeeze, -30), fill=INK)
        draw.arc(box(-92 + squeeze, -28, -58 + squeeze, -4), 20, 160, fill=INK, width=3)
        draw.arc(box(58 - squeeze, -28, 92 - squeeze, -4), 20, 160, fill=INK, width=3)
        draw.rounded_rectangle(box(-108 + squeeze, -4, -28 + squeeze, 108), radius=int(18 * s), fill=(70, 140, 210), outline=INK, width=4)
        draw.rounded_rectangle(box(28 - squeeze, -4, 108 - squeeze, 108), radius=int(18 * s), fill=(220, 96, 110), outline=INK, width=4)
        draw.rounded_rectangle(box(-48 + squeeze, 18, 18, 48), radius=int(12 * s), fill=skin, outline=INK, width=3)
        draw.rounded_rectangle(box(-18, 42, 48 - squeeze, 72), radius=int(12 * s), fill=skin, outline=INK, width=3)
    elif slug == "boat":
        rock = int(math.sin(phase / 1.6) * 5)
        draw.polygon(
            [
                (cx - int(128 * s), cy + int(28 * s) + int(rock * s)),
                (cx + int(128 * s), cy + int(28 * s) + int(rock * s)),
                (cx + int(88 * s), cy + int(88 * s) + int(rock * s)),
                (cx - int(88 * s), cy + int(88 * s) + int(rock * s)),
            ],
            fill=(196, 92, 48),
            outline=INK,
        )
        draw.line((cx, cy - int(108 * s) + int(rock * s), cx, cy + int(28 * s) + int(rock * s)), fill=INK, width=5)
        draw.polygon(
            [
                (cx + int(6 * s), cy - int(100 * s) + int(rock * s)),
                (cx + int(6 * s), cy + int(8 * s) + int(rock * s)),
                (cx + int(92 * s), cy + int(8 * s) + int(rock * s)),
            ],
            fill=(236, 242, 250),
            outline=INK,
        )
        draw.arc(box(-140, 72, 140, 128), 10, 170, fill=(56, 140, 214), width=6)
    elif slug == "truck":
        roll = int(math.sin(phase / 1.5) * 3)
        draw.rounded_rectangle(box(-138, -48 + roll, 28, 58 + roll), radius=int(8 * s), fill=(56, 122, 196), outline=INK, width=5)
        draw.rounded_rectangle(box(18, -18 + roll, 128, 58 + roll), radius=int(10 * s), fill=(232, 146, 36), outline=INK, width=5)
        draw.rectangle(box(42, -2 + roll, 98, 32 + roll), fill=(170, 220, 245), outline=INK, width=3)
        draw.ellipse(box(-108, 42 + roll, -58, 92 + roll), fill=(42, 42, 48), outline=INK, width=4)
        draw.ellipse(box(58, 42 + roll, 108, 92 + roll), fill=(42, 42, 48), outline=INK, width=4)
    else:
        draw.ellipse(box(-90, -90, 90, 90), fill=WHITE, outline=BLUE, width=8)
        draw.text((cx - 22, cy - 36), "♪", font=font(84), fill=BLUE)


def _sky(draw: ImageDraw.ImageDraw, color: tuple[int, int, int], phase: int) -> None:
    top = tuple(min(255, channel + 18) for channel in color)
    draw.rectangle((0, 0, 1080, 1040), fill=top)
    draw.ellipse((790, 250, 1010, 470), fill=(255, 206, 64))
    drift = (phase * 9) % 260
    for x, y, w in ((40 + drift, 300, 180), (400 - drift // 2, 340, 210), (680 + drift // 3, 280, 160)):
        draw.ellipse((x, y, x + w, y + 78), fill=WHITE)
        draw.ellipse((x + 46, y - 28, x + w - 16, y + 54), fill=WHITE)
    draw.rectangle((0, 980, 1080, 1920), fill=(92, 186, 78))
    draw.ellipse((-100, 930, 460, 1120), fill=(74, 168, 64))
    draw.ellipse((340, 920, 1040, 1140), fill=(84, 176, 70))
    draw.ellipse((760, 940, 1220, 1120), fill=(66, 158, 58))


LETTER_COLORS = (
    (220, 64, 78),
    (46, 122, 214),
    (232, 146, 36),
    (36, 158, 92),
    (146, 78, 196),
    (214, 78, 140),
)


def _paste_letter(
    image: Image.Image,
    char: str,
    cx: int,
    cy: int,
    size: int,
    color,
    angle: float,
    bubble: int,
) -> list[int]:
    """Vẽ đúng đường kính bong bóng đã xếp hàng, để chữ không phình ra đè lên nhau."""
    bubble = max(56, bubble)
    layer = Image.new("RGBA", (bubble + 24, bubble + 24), (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)
    draw.ellipse((8, 10, bubble + 8, bubble + 12), fill=(255, 255, 255, 235), outline=color + (255,), width=6)
    face = font(size)
    box = draw.textbbox((0, 0), char, font=face)
    tw, th = box[2] - box[0], box[3] - box[1]
    draw.text(((bubble + 16 - tw) // 2, (bubble + 8 - th) // 2 - 4), char, font=face, fill=color + (255,))
    rotated = layer.rotate(angle, expand=True, resample=Image.BICUBIC)
    x = int(cx - rotated.width / 2)
    y = int(cy - rotated.height / 2)
    image.paste(rotated, (x, y), rotated)
    return [x, y, x + rotated.width, y + rotated.height]


def _fit_letter_bubble(count: int, span: int, prefer: int, floor: int = 72) -> tuple[int, int]:
    """Thu bong bóng cho vừa hàng, nhưng vẫn giữ khe giữa hai chữ."""
    bubble = prefer
    gap = 10 if count <= 6 else 6
    while count * bubble + max(0, count - 1) * gap > span and bubble > floor:
        bubble -= 2
        if bubble < 88:
            gap = max(6, gap - 1)
    return bubble, gap


def _letter_layout(
    word: str,
    phase: int,
    beat: int,
    hopping: bool = False,
    lift: int = 0,
) -> list[dict]:
    """Chỗ đứng của từng chữ. Hàng chữ phải đọc được, không đè lên mặt trời."""
    letters = [char for char in word if char != " "]
    left_limit = 78
    right_limit = 724
    if hopping:
        # Tai phải khi nhảy tới xa nhất ở x=325. Bong bóng xoay còn thò thêm về trái,
        # nên hàng chữ bắt đầu từ 356. Mép phải giữ 760 để chữ không đè mặt trời ở x=790.
        # Từ 5 chữ vừa một hàng. Từ 6 chữ thu bong bóng để vẫn đọc được Circle trên một hàng.
        left_limit = 356
        right_limit = 760
    span = right_limit - left_limit
    # Một chữ cái phải thật to ngay giây đầu, nếu không bé không kịp nhìn chữ A, B, C.
    prefer = 168 if len(letters) == 1 else 108 if len(letters) <= 4 else 96 if len(letters) <= 6 else 80
    # Khi nhảy, từ 6 chữ được thu tới 62 để vẫn nằm một hàng bên phải tai, trước mặt trời.
    floor = 62 if hopping and len(letters) == 6 else 72
    bubble, gap = _fit_letter_bubble(max(1, len(letters)), span, prefer, floor=floor)
    fits = len(letters) * bubble + max(0, len(letters) - 1) * gap <= span
    # Rectangle không vừa ở cỡ 72. Thu nhẹ để giây đầu vẫn đọc được cả từ trên một hàng.
    if not fits and not hopping and len(letters) >= 7:
        bubble, gap = _fit_letter_bubble(len(letters), span, prefer, floor=64)
        fits = len(letters) * bubble + max(0, len(letters) - 1) * gap <= span
    # Từ dài vẫn một hàng khi vừa khung và Thỏ thầy không nhảy. Hàng chữ đứng cao hơn tai.
    one_row = fits and (len(letters) < 7 or not hopping)
    if one_row:
        rows = ((letters, 0, 500),)
    else:
        parts = [part for part in word.split() if part]
        if len(parts) >= 2:
            # Thank you phải tách Thank / you, không tách Than / kyou.
            split = len(parts[0])
        else:
            split = READABLE_SPLITS.get(word, (len(letters) + 1) // 2)
        longest = max(split, len(letters) - split)
        # Hai hàng có thể xuống gần tai. Chữ phải đứng bên phải tai Thỏ thầy.
        if not hopping:
            left_limit = max(left_limit, 336)
            span = right_limit - left_limit
        # Hai hàng phải nằm dưới tên kênh và trên tai Thỏ thầy.
        prefer = 76
        bubble, gap = _fit_letter_bubble(longest, span, prefer, floor=64)
        step = bubble + 60
        second = 534
        first = second - step
        if first < 400:
            first = 400
            second = first + step
        rows = ((letters[:split], 0, first), (letters[split:], split, second))
    spots = []
    morph = beat == 3
    for row_letters, index_base, base_y in rows:
        count = max(1, len(row_letters))
        total = count * bubble + (count - 1) * gap
        start = (1080 - total) // 2
        if start + total > right_limit:
            start = right_limit - total
        start = max(left_limit, start)
        for index, char in enumerate(row_letters):
            letter_index = index_base + index
            base_x = start + index * (bubble + gap) + bubble // 2
            hop = int(math.sin((phase + letter_index * 1.4) / 1.35) * 20)
            fly = 0
            if beat == 1:
                fly = max(0, 20 - max(0, phase - letter_index) * 4)
            x = base_x
            y = base_y + hop - fly - lift
            size = max(48, bubble - 36)
            angle = math.sin((phase + letter_index) / 2.2) * 14
            drawn = bubble
            if morph and phase >= 8:
                pull = min(1.0, (phase - 7) / 8)
                x = int(base_x + (700 - base_x) * pull)
                y = int(y + (790 - y) * pull)
                size = max(28, int(size * (1 - pull * 0.72)))
                drawn = max(56, int(bubble * (1 - pull * 0.45)))
                angle = angle + pull * 40
            if morph and phase >= 16:
                continue
            spots.append(
                {
                    "char": char,
                    "x": x,
                    "y": y,
                    "size": size,
                    "bubble": drawn,
                    "angle": angle,
                    "index": letter_index,
                }
            )
    return spots


def _letter_row(
    image: Image.Image,
    word: str,
    phase: int,
    beat: int,
    hopping: bool = False,
    lift: int = 0,
) -> list[list[int]]:
    """Chữ trong bong bóng bay vào, nhảy, rồi chụm lại hóa thành hình.

    Mặt trời nằm bên phải, từ x=790. Hàng chữ phải kết thúc trước mép đó
    để chữ cái cuối không đè lên mặt trời.
    """
    boxes = []
    for spot in _letter_layout(word, phase, beat, hopping=hopping, lift=lift):
        color = LETTER_COLORS[spot["index"] % len(LETTER_COLORS)]
        boxes.append(
            _paste_letter(
                image,
                spot["char"],
                spot["x"],
                spot["y"],
                spot["size"],
                color,
                spot["angle"],
                spot["bubble"],
            )
        )
    return boxes


def letters_overlap(lesson: dict, beat: int, phase: int, lift: int = 0) -> bool:
    """Chữ bay đè lên nhau thì bé không đọc được từ."""
    if beat == 3 and phase >= 8:
        return False
    hopping = pose_for(lesson, beat) == "hop"
    spots = _letter_layout(lesson["word"], phase, beat, hopping=hopping, lift=lift)
    for index, left in enumerate(spots):
        for right in spots[index + 1 :]:
            dx = left["x"] - right["x"]
            dy = left["y"] - right["y"]
            need = (left["bubble"] + right["bubble"]) / 2 + 6
            if dx * dx + dy * dy < need * need:
                return True
    return False


def _spark(draw: ImageDraw.ImageDraw, cx: int, cy: int, phase: int) -> None:
    for index in range(12):
        angle = phase / 2.4 + index * 0.52
        radius = 120 + (phase % 6) * 10
        x = cx + int(math.cos(angle) * radius)
        y = cy + int(math.sin(angle) * radius * 0.7)
        draw.regular_polygon((x, y, 14), 4, rotation=phase * 10, fill=(255, 214, 70))
        draw.ellipse((x - 6, y - 18, x + 6, y - 6), fill=(255, 120, 150))


def _confetti(draw: ImageDraw.ImageDraw, phase: int) -> None:
    for index in range(14):
        x = 80 + (index * 73 + phase * 11) % 920
        y = 340 + (index * 47 + phase * 16) % 620
        color = LETTER_COLORS[index % len(LETTER_COLORS)]
        draw.ellipse((x, y, x + 16, y + 16), fill=color)


# Chỗ tách hàng khi từ dài không vừa một hàng. Tách giữa âm tiết để bé còn đọc được.
READABLE_SPLITS = {
    "Triangle": 3,
    "Rectangle": 4,
    "Grandma": 5,
    "Grandpa": 5,
    "Brother": 3,
    "Chicken": 5,
    "Elephant": 3,
    "Mountain": 5,
    "Goodbye": 4,
    "Noodles": 4,
    "Watermelon": 5,
}

# Thỏ thầy đứng thấp hơn hàng chữ, để chữ nhảy trong hai giây đầu không đè lên tai.
SHORT_RABBIT_Y = 812
SHORT_RABBIT_SCALE = 1.72


def short_ears(phase: int, hopping: bool = False) -> list[tuple[int, int, int, int]]:
    """Khung hai tai Thỏ thầy trên Short, dùng để chữ không đè lên mặt."""
    walk = int(math.sin(phase / 3) * 28)
    cx = 230 + walk
    scale = SHORT_RABBIT_SCALE
    tilt = int(math.sin(phase / 2.4) * 7)
    lift = _hop_lift(phase, scale) if hopping else 0
    boxes = []
    for x0, y0, x1, y1 in ((-40, -112 + tilt, -8, -28), (8, -112 - tilt, 40, -28)):
        boxes.append(
            (
                cx + int(x0 * scale),
                SHORT_RABBIT_Y + lift + int(y0 * scale),
                cx + int(x1 * scale),
                SHORT_RABBIT_Y + lift + int(y1 * scale),
            )
        )
    return boxes


def short_frame(
    lesson: dict,
    line: str,
    hint: str,
    bounce: int = 0,
    pose: str = "idle",
    phase: int = 0,
    beat: int = 1,
) -> tuple[Image.Image, list[list[int]]]:
    width, height = 1080, 1920
    image = Image.new("RGB", (width, height), lesson["color"])
    draw = ImageDraw.Draw(image)
    _sky(draw, lesson["color"], phase)
    _confetti(draw, phase)
    pose = pose_for(lesson, beat)
    walk = int(math.sin(phase / 3) * 28)
    action = picture_pose(lesson, beat)
    rabbit(draw, 230 + walk, SHORT_RABBIT_Y, SHORT_RABBIT_SCALE, action, phase, talking=True)
    pushed = _push_cheer_digit(lesson, beat)
    try:
        icon_x, draw_y, scale, letter_lift = settle_short_picture(lesson, beat, phase)
        letter_boxes = _letter_row(
            image, lesson["word"], phase, beat, hopping=pose == "hop", lift=letter_lift
        )
        draw = ImageDraw.Draw(image)
        icon(draw, lesson, icon_x, draw_y, phase, scale)
    finally:
        _pop_cheer_digit(pushed)
    if _eating(action):
        eat_y = SHORT_RABBIT_Y + (_hop_lift(phase, SHORT_RABBIT_SCALE) if action == "eathop" else 0)
        _eat_hand(draw, 230 + walk, eat_y, SHORT_RABBIT_SCALE, phase, icon_x - int(78 * scale))
    elif _holding(action):
        _hold_hands(draw, icon_x, draw_y, phase, scale)
    if beat == 3 and phase >= 16:
        _spark(draw, icon_x, draw_y, phase)
    draw.rounded_rectangle((48, 1088, 1032, 1492), radius=42, fill=CREAM)
    draw.rounded_rectangle((300, 248, 780, 332), radius=28, fill=CREAM)
    boxes = []
    boxes.append(list(_center(draw, "Bé Vui English", 268, font(52), BLUE, width)))
    boxes.append(list(_center(draw, lesson["word"], 1110, font(120), INK, width)))
    boxes.extend(letter_boxes)
    boxes.append(list(_center(draw, lesson["meaning"], 1250, font(56), (90, 70, 80), width)))
    if line.strip().lower() != lesson["word"].strip().lower():
        boxes.append(list(_center(draw, line, 1334, font(44), BLUE, width)))
    boxes.append(list(_center(draw, hint, 1410, font(34, bold=False), (110, 90, 96), width)))
    return image, boxes


NUMBER_SLUGS = {
    "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten",
}


def _short_icon_bounds(
    lesson: dict,
    cx: int,
    cy: int,
    phase: int,
    scale: float,
    beat: int | None = None,
) -> tuple[int, int, int, int] | None:
    """Khung hình của từ trên Short dọc, để tay chỉ chạm đúng mép hình."""
    pushed = _push_cheer_digit(lesson, beat) if beat is not None else False
    try:
        return _short_icon_bounds_drawn(lesson, cx, cy, phase, scale)
    finally:
        _pop_cheer_digit(pushed)


def _short_icon_bounds_drawn(
    lesson: dict,
    cx: int,
    cy: int,
    phase: int,
    scale: float,
) -> tuple[int, int, int, int] | None:
    probe = Image.new("RGB", (1080, 1920), lesson["color"])
    icon(ImageDraw.Draw(probe), lesson, cx, cy, phase, scale)
    box = ImageChops.difference(probe, Image.new("RGB", probe.size, lesson["color"])).getbbox()
    return box


def place_short_icon(lesson: dict, beat: int, phase: int) -> tuple[int, int, float]:
    """Vị trí hình của từ trên Short. Hình được chỉ nằm sát tay chỉ."""
    walk = int(math.sin(phase / 3) * 28)
    # Nhịp 4 Thỏ thầy nhảy. Hình của từ đứng sát tay đang nhảy, không đứng chỗ cũ.
    action = picture_pose(lesson, beat)
    pop = 1.0
    if beat == 3:
        pop = min(1.22, 0.72 + phase * 0.02)
    icon_x = 760
    icon_y = 852 - abs(int(math.sin(phase / 2) * 28))
    if action == "hop":
        # Hình đi theo tay khi Thỏ thầy nhảy lên, không nằm lại dưới chân.
        icon_x = 620 + walk
        icon_y = SHORT_RABBIT_Y + _hop_lift(phase, SHORT_RABBIT_SCALE) + int(_hand_mid_y("hop", phase) * SHORT_RABBIT_SCALE)
    elif _eating(action):
        icon_x = 500 + walk
        icon_y = 882
        if action == "eathop":
            # Nhảy nhưng vẫn ăn: quả đi lên cùng tay, không đứng lại dưới chân.
            icon_y += _hop_lift(phase, SHORT_RABBIT_SCALE)
    elif _holding(action):
        icon_x = 548 + walk
        icon_y = 900
        if action == "holdhop":
            # Nhảy nhưng vẫn cầm: hình đi lên cùng tay, không đứng lại dưới chân.
            icon_y += _hop_lift(phase, SHORT_RABBIT_SCALE)
    elif action == "point" and lesson["slug"] in NUMBER_SLUGS:
        half = {
            "one": 110,
            "two": 155,
            "three": 230,
            "four": 215,
            "five": 270,
            "six": 250,
            "seven": 230,
            "eight": 230,
            "nine": 250,
            "ten": 250,
        }[lesson["slug"]]
        icon_x = 400 + walk + half
        icon_y = 852
    elif action == "cheer":
        # Nhịp cổ vũ giơ hai tay lên. Hình đứng ngang bàn tay phải, không nằm dưới ngực.
        icon_x = 640 + walk
        icon_y = SHORT_RABBIT_Y + int(_hand_mid_y("cheer", phase) * SHORT_RABBIT_SCALE)
    elif action in {"wave", "goodbye", "look"}:
        icon_x = 640 + walk
        icon_y = 860
        # Tay chào nhấc lên theo nhịp. Hình đi theo tay, không đứng yên bên dưới.
        if action == "goodbye":
            icon_y += int((0, -28, -48, -20, 0, -24)[phase % 6] * SHORT_RABBIT_SCALE)
        elif action == "wave":
            icon_y += int((0, -22, -40, -22, 0, -14)[phase % 6] * SHORT_RABBIT_SCALE)
    elif beat == 5:
        icon_x = 620 + walk
        icon_y = 872
    scale = 1.35 * max(0.35, pop)
    draw_y = icon_y + int((1.18 - pop) * 30)
    hand = _reach_hand(action, lesson["slug"], phase)
    if hand is not None:
        if action == "point":
            icon_y = 890
            draw_y = icon_y + int((1.18 - pop) * 30)
        if not _holding(action):
            icon_x, draw_y = _snap_short_to_hand(lesson, beat, phase, icon_x, draw_y, scale)
            trial = _short_icon_bounds(lesson, icon_x, draw_y, phase, scale)
            # Hình cao như cánh diều không được chui xuống thẻ chữ.
            if trial and trial[3] > 1074 and lesson["slug"] not in NUMBER_SLUGS:
                draw_y -= trial[3] - 1074
                icon_x, draw_y = _snap_short_to_hand(lesson, beat, phase, icon_x, draw_y, scale)
        else:
            hand_top, hand_bot, hand_mid = _hand_band(action, phase, SHORT_RABBIT_Y, SHORT_RABBIT_SCALE)
            trial = _short_icon_bounds(lesson, icon_x, draw_y, phase, scale)
            if trial and hand_top is not None and (trial[3] < hand_top + 12 or trial[1] > hand_bot - 12):
                draw_y += hand_mid - (trial[1] + trial[3]) // 2
                trial = _short_icon_bounds(lesson, icon_x, draw_y, phase, scale)
                if trial and trial[1] < 608:
                    draw_y += 608 - trial[1]
            hand_right = (230 + walk) + int(hand * SHORT_RABBIT_SCALE)
            left = _short_icon_left(lesson, icon_x, draw_y, phase, scale, hand_top, hand_bot)
            if left is None:
                trial = _short_icon_bounds(lesson, icon_x, draw_y, phase, scale)
                left = trial[0] if trial else None
            if left is not None:
                icon_x += (hand_right + _touch_pad(action)) - left
    return icon_x, draw_y, scale


def _resnap_short_icon(
    lesson: dict,
    beat: int,
    phase: int,
    icon_x: int,
    draw_y: int,
    scale: float,
) -> tuple[int, int]:
    """Kéo hình về sát tay sau khi hạ hình để chữ không đè lên hình."""
    action = picture_pose(lesson, beat)
    hand = _reach_hand(action, lesson["slug"], phase)
    if hand is None:
        trial = _short_icon_bounds(lesson, icon_x, draw_y, phase, scale)
        if trial and trial[3] > 1074:
            draw_y -= trial[3] - 1074
        return icon_x, draw_y
    if not _holding(action):
        return _snap_short_to_hand(lesson, beat, phase, icon_x, draw_y, scale)
    walk = int(math.sin(phase / 3) * 28)
    hand_top, hand_bot, _hand_mid = _hand_band(action, phase, SHORT_RABBIT_Y, SHORT_RABBIT_SCALE)
    hand_right = (230 + walk) + int(hand * SHORT_RABBIT_SCALE)
    left = _short_icon_left(lesson, icon_x, draw_y, phase, scale, hand_top, hand_bot)
    if left is None:
        trial = _short_icon_bounds(lesson, icon_x, draw_y, phase, scale)
        left = trial[0] if trial else None
    if left is not None:
        icon_x += (hand_right + _touch_pad(action)) - left
    trial = _short_icon_bounds(lesson, icon_x, draw_y, phase, scale)
    if trial and trial[3] > 1074:
        draw_y -= trial[3] - 1074
        left = _short_icon_left(lesson, icon_x, draw_y, phase, scale, hand_top, hand_bot)
        if left is None:
            trial = _short_icon_bounds(lesson, icon_x, draw_y, phase, scale)
            left = trial[0] if trial else None
        if left is not None:
            icon_x += (hand_right + _touch_pad(action)) - left
    return icon_x, draw_y


def settle_short_picture(lesson: dict, beat: int, phase: int) -> tuple[int, int, float, int]:
    """Giữ hình cạnh tay, và giữ chữ bay phía trên hình, dưới tên kênh."""
    pushed = _push_cheer_digit(lesson, beat)
    try:
        return _settle_short_picture(lesson, beat, phase)
    finally:
        _pop_cheer_digit(pushed)


def _settle_short_picture(lesson: dict, beat: int, phase: int) -> tuple[int, int, float, int]:
    """Giữ hình cạnh tay, và giữ chữ bay phía trên hình, dưới tên kênh."""
    icon_x, draw_y, scale = place_short_icon(lesson, beat, phase)
    # Nhịp hóa hình: chữ bay vào hình. Không tách chữ khỏi hình lúc đó.
    if beat == 3 and phase >= 8:
        return icon_x, draw_y, scale, 0
    hopping = pose_for(lesson, beat) == "hop"
    probe = Image.new("RGB", (1080, 1920), lesson["color"])
    letters = _letter_row(probe, lesson["word"], phase, beat, hopping=hopping)
    bounds = _short_icon_bounds(lesson, icon_x, draw_y, phase, scale)
    if not letters or not bounds:
        return icon_x, draw_y, scale, 0
    letter_top = min(box[1] for box in letters)
    letter_bot = max(box[3] for box in letters)
    need = letter_bot + 12 - bounds[1]
    action = picture_pose(lesson, beat)
    number_level = lesson["slug"] in NUMBER_SLUGS and action in {"point", "hop", "cheer"}
    if need <= 0:
        if number_level:
            icon_x, draw_y = _snap_short_to_hand(lesson, beat, phase, icon_x, draw_y, scale)
        return icon_x, draw_y, scale, 0
    # Chữ không được chui vào tên kênh. Quả táo giữ ngang ngón tay, chữ nhích lên.
    ceiling = 328 if number_level else 340
    lift = min(need, max(0, letter_top - ceiling))
    remain = need - lift
    if remain and not number_level:
        draw_y += remain
        icon_x, draw_y = _resnap_short_icon(lesson, beat, phase, icon_x, draw_y, scale)
        bounds = _short_icon_bounds(lesson, icon_x, draw_y, phase, scale)
        if bounds and letter_bot - lift + 12 > bounds[1]:
            draw_y += letter_bot - lift + 12 - bounds[1]
            icon_x, draw_y = _resnap_short_icon(lesson, beat, phase, icon_x, draw_y, scale)
    if number_level:
        icon_x, draw_y = _snap_short_to_hand(lesson, beat, phase, icon_x, draw_y, scale)
        bounds = _short_icon_bounds(lesson, icon_x, draw_y, phase, scale)
        letters = _letter_row(
            Image.new("RGB", (1080, 1920), lesson["color"]),
            lesson["word"],
            phase,
            beat,
            hopping=hopping,
            lift=lift,
        )
        if letters and bounds:
            letter_bot = max(box[3] for box in letters)
            letter_top = min(box[1] for box in letters)
            extra = letter_bot + 12 - bounds[1]
            if extra > 0:
                more = min(extra, max(0, letter_top - ceiling))
                lift += more
                extra -= more
            # Tay cổ vũ giơ cao. Nếu chữ đã sát tên kênh thì hạ quả vừa đủ để chữ còn đọc được.
            if extra > 0:
                draw_y += extra
                icon_x, draw_y = _snap_short_to_hand(
                    lesson, beat, phase, icon_x, draw_y, scale, level=False
                )
    return icon_x, draw_y, scale, lift


def _hand_band(action: str, phase: int, cy: int, scale: float) -> tuple[int | None, int | None, int | None]:
    mid = _hand_mid_y(action, phase)
    if mid is None:
        return None, None, None
    lift = _hop_lift(phase, scale) if action in {"hop", "holdhop", "eathop"} else 0
    half = 26 if action == "cheer" else 22
    return (
        cy + lift + int((mid - half) * scale),
        cy + lift + int((mid + half) * scale),
        cy + lift + int(mid * scale),
    )


def _short_icon_left(
    lesson: dict,
    cx: int,
    cy: int,
    phase: int,
    scale: float,
    y0: int | None,
    y1: int | None,
) -> int | None:
    """Mép trái của hình trong tầm tay, để ngón tay phía trên không kéo hình ra xa."""
    if y0 is None or y1 is None:
        return None
    probe = Image.new("RGB", (1080, 1920), lesson["color"])
    icon(ImageDraw.Draw(probe), lesson, cx, cy, phase, scale)
    top, bot = max(0, y0), min(1920, y1)
    if bot <= top:
        return None
    band = ImageChops.difference(probe, Image.new("RGB", probe.size, lesson["color"])).crop((0, top, 1080, bot))
    box = band.getbbox()
    return None if not box else box[0]


def _hand_mid_y(action: str, phase: int) -> int | None:
    """Tâm dọc của bàn tay đang diễn, theo đơn vị trước khi phóng to."""
    if action == "wave":
        return 57 + (0, -22, -40, -22, 0, -14)[phase % 6]
    if action == "goodbye":
        return 51 + (0, -28, -48, -20, 0, -24)[phase % 6]
    if action == "cheer":
        return (0, -22, -46, -22)[phase % 4]
    if action == "look":
        return 70 - int(math.sin(phase / 3) * 8)
    if action == "clap":
        bounce = 4 if phase % 4 < 2 else 16
        return 67 - bounce
    if action == "hop":
        return 76 - int(math.sin(phase / 2) * 12)
    if action == "point":
        return 65
    if action in {"hold", "holdhop"}:
        # Hai tay ôm nằm giữa thân hình đang cầm.
        return 76
    return None


def _hop_lift(phase: int, scale: float) -> int:
    """Thỏ thầy nhảy lên bao nhiêu điểm ảnh."""
    return -int((0, 22, 44, 56, 36, 10)[phase % 6] * scale)


def _touch_pad(action: str) -> int:
    """Hình đang cầm phải chạm tay. Hình được chỉ cách ngón tay một khoảng rất nhỏ."""
    return 0 if _holding(action) else 2


_SHORT_PROBE = (12, 18, 24)
_SHORT_TIP_CACHE: dict[tuple[str, int], tuple[int, int] | None] = {}


def _short_fingertip(pose: str, phase: int) -> tuple[int, int] | None:
    """Mép phải và hàng giữa của ngón tay đang diễn trên Short."""
    key = (pose, phase)
    if key in _SHORT_TIP_CACHE:
        return _SHORT_TIP_CACHE[key]
    hand_top, hand_bot, _hand_mid = _hand_band(pose, phase, SHORT_RABBIT_Y, SHORT_RABBIT_SCALE)
    if hand_top is None or hand_bot is None:
        _SHORT_TIP_CACHE[key] = None
        return None
    walk = int(math.sin(phase / 3) * 28)
    cx = 230 + walk
    rabbit_img = Image.new("RGB", (1080, 1920), _SHORT_PROBE)
    rabbit(ImageDraw.Draw(rabbit_img), cx, SHORT_RABBIT_Y, SHORT_RABBIT_SCALE, pose, phase, talking=True)
    px = rabbit_img.load()
    tip_x = None
    rows: list[tuple[int, int]] = []
    for y in range(max(0, hand_top), min(1920, hand_bot + 1)):
        row_right = None
        for x in range(max(0, cx - 20), min(1080, cx + 360)):
            if px[x, y] != _SHORT_PROBE:
                row_right = x
        if row_right is None:
            continue
        rows.append((row_right, y))
        tip_x = row_right if tip_x is None else max(tip_x, row_right)
    if tip_x is None or not rows:
        _SHORT_TIP_CACHE[key] = None
        return None
    finger_rows = [y for right, y in rows if right >= tip_x - 8]
    tip = (tip_x, finger_rows[len(finger_rows) // 2])
    _SHORT_TIP_CACHE[key] = tip
    return tip


def _short_edge_at_row(
    lesson: dict,
    cx: int,
    cy: int,
    phase: int,
    scale: float,
    y: int,
    beat: int | None = None,
) -> int | None:
    """Mép trái của hình Short đúng hàng ngón tay đang chỉ."""
    pushed = _push_cheer_digit(lesson, beat) if beat is not None else False
    try:
        return _short_edge_at_row_drawn(lesson, cx, cy, phase, scale, y)
    finally:
        _pop_cheer_digit(pushed)


def _short_edge_at_row_drawn(
    lesson: dict,
    cx: int,
    cy: int,
    phase: int,
    scale: float,
    y: int,
) -> int | None:
    if y < 0 or y >= 1920:
        return None
    probe = Image.new("RGB", (1080, 1920), lesson["color"])
    icon(ImageDraw.Draw(probe), lesson, cx, cy, phase, scale)
    px = probe.load()
    background = lesson["color"]
    for x in range(1080):
        if px[x, y] != background:
            return x
    return None


def _short_apple_bounds(
    lesson: dict,
    cx: int,
    cy: int,
    phase: int,
    scale: float,
    beat: int | None = None,
) -> tuple[int, int, int, int] | None:
    """Khung quả táo trên Short, bỏ chữ số phía trên để tay chỉ vào đúng quả."""
    pushed = _push_cheer_digit(lesson, beat) if beat is not None else False
    try:
        return _short_apple_bounds_drawn(lesson, cx, cy, phase, scale)
    finally:
        _pop_cheer_digit(pushed)


def _short_apple_bounds_drawn(
    lesson: dict,
    cx: int,
    cy: int,
    phase: int,
    scale: float,
) -> tuple[int, int, int, int] | None:
    if lesson["slug"] not in NUMBER_SLUGS:
        return _short_icon_bounds_drawn(lesson, cx, cy, phase, scale)
    probe = Image.new("RGB", (1080, 1920), lesson["color"])
    icon(ImageDraw.Draw(probe), lesson, cx, cy, phase, scale)
    top = max(0, cy - int(36 * scale))
    band = ImageChops.difference(probe, Image.new("RGB", probe.size, lesson["color"])).crop((0, top, 1080, 1920))
    box = band.getbbox()
    if not box:
        return None
    return box[0], box[1] + top, box[2], box[3] + top


def _short_apple_row(
    lesson: dict,
    cx: int,
    cy: int,
    phase: int,
    scale: float,
    finger_y: int,
    beat: int | None = None,
) -> tuple[int, int] | None:
    """Hàng quả táo gần ngón tay. Nhóm hai hàng không lấy khe trống giữa hai hàng."""
    pushed = _push_cheer_digit(lesson, beat) if beat is not None else False
    try:
        return _short_apple_row_drawn(lesson, cx, cy, phase, scale, finger_y)
    finally:
        _pop_cheer_digit(pushed)


def _short_apple_row_drawn(
    lesson: dict,
    cx: int,
    cy: int,
    phase: int,
    scale: float,
    finger_y: int,
) -> tuple[int, int] | None:
    apples = _short_apple_bounds_drawn(lesson, cx, cy, phase, scale)
    if not apples:
        return None
    probe = Image.new("RGB", (1080, 1920), lesson["color"])
    icon(ImageDraw.Draw(probe), lesson, cx, cy, phase, scale)
    px = probe.load()
    background = lesson["color"]
    rows = []
    for y in range(apples[1], apples[3] + 1):
        # Chỉ lấy thân quả đỏ. Cuống nâu nối hai hàng sẽ làm ngón tay rơi vào khe trống.
        if any(px[x, y][0] > 180 and px[x, y][1] < 100 and px[x, y][2] < 120 for x in range(apples[0], apples[2] + 1)):
            rows.append(y)
    if not rows:
        return None
    bands = []
    start = prev = rows[0]
    for y in rows[1:]:
        if y > prev + 2:
            bands.append((start, prev))
            start = y
        prev = y
    bands.append((start, prev))
    return min(bands, key=lambda band: abs(((band[0] + band[1]) // 2) - finger_y))


def _level_short_apples(
    lesson: dict,
    action: str,
    phase: int,
    icon_x: int,
    draw_y: int,
    scale: float,
) -> int:
    """Đưa thân quả táo lên ngang ngón tay, không để quả nằm dưới bàn tay."""
    if lesson["slug"] not in NUMBER_SLUGS or action not in {"point", "hop", "cheer"}:
        return draw_y
    tip = _short_fingertip(action, phase)
    if tip is None:
        return draw_y
    band = _short_apple_row(lesson, icon_x, draw_y, phase, scale, tip[1])
    if band is None:
        return draw_y
    draw_y += tip[1] - (band[0] + band[1]) // 2
    apples = _short_apple_bounds(lesson, icon_x, draw_y, phase, scale)
    if apples and apples[3] > 1074:
        draw_y -= apples[3] - 1074
    return draw_y


def _snap_short_to_hand(
    lesson: dict,
    beat: int,
    phase: int,
    icon_x: int,
    draw_y: int,
    scale: float,
    level: bool = True,
) -> tuple[int, int]:
    """Kéo hình Short tới ngón tay đang diễn. Số thì quả nằm ngang ngón tay."""
    action = picture_pose(lesson, beat)
    if _reach_hand(action, lesson["slug"], phase) is None or _holding(action):
        return icon_x, draw_y
    if level:
        draw_y = _level_short_apples(lesson, action, phase, icon_x, draw_y, scale)
    tip = _short_fingertip(action, phase)
    if tip is None:
        return icon_x, draw_y
    want = _touch_pad(action)
    contact_y = tip[1]
    for _ in range(4):
        edge = _short_edge_at_row(lesson, icon_x, draw_y, phase, scale, contact_y)
        if edge is None:
            band = _short_apple_row(lesson, icon_x, draw_y, phase, scale, tip[1])
            if band is None:
                break
            contact_y = (band[0] + band[1]) // 2
            edge = _short_edge_at_row(lesson, icon_x, draw_y, phase, scale, contact_y)
            if edge is None:
                break
        if abs((edge - tip[0]) - want) <= 1:
            break
        icon_x += (tip[0] + want) - edge
    bounds = _short_icon_bounds(lesson, icon_x, draw_y, phase, scale)
    if bounds and bounds[2] > 1048:
        icon_x -= bounds[2] - 1048
        if level:
            draw_y = _level_short_apples(lesson, action, phase, icon_x, draw_y, scale)
    if bounds and bounds[0] < 36:
        icon_x += 36 - bounds[0]
    return icon_x, draw_y


def _reach_hand(action: str, slug: str, phase: int) -> int | None:
    """Mép phải của bàn tay đang diễn, theo đơn vị trước khi phóng to."""
    if action == "point":
        # Nhóm táo của số cũng phải sát tay chỉ, kể cả Six đến Ten.
        return 96 + (10 if phase % 4 < 2 else 0)
    if action == "wave":
        return 86
    if action == "goodbye":
        return 92
    if action == "cheer":
        return 96
    if action == "look":
        return 86
    if action == "clap":
        # Tay phải đưa sang sát hình đôi tay, không che mặt.
        return 94
    if action == "hop":
        # Bạn nhỏ đang nhảy đứng cạnh tay Thỏ thầy, không che mặt.
        return 82
    if action in {"hold", "holdhop"}:
        # Mép tay ôm phải chạm hình đang cầm, không để hình đứng xa.
        return 108 + (8 if phase % 6 < 3 else 0)
    return None


def short_point_gap(lesson: dict, phase: int = 4, beat: int = 1) -> int | None:
    """Khoảng từ bàn tay đang diễn tới mép hình. None nếu bài không cần tay chạm hình."""
    action = picture_pose(lesson, beat)
    hand = _reach_hand(action, lesson["slug"], phase)
    if hand is None:
        return None
    icon_x, draw_y, scale, _letter_lift = settle_short_picture(lesson, beat, phase)
    if not _holding(action):
        tip = _short_fingertip(action, phase)
        if tip is None:
            return None
        edge = _short_edge_at_row(lesson, icon_x, draw_y, phase, scale, tip[1], beat)
        if edge is None:
            band = _short_apple_row(lesson, icon_x, draw_y, phase, scale, tip[1], beat)
            if band is not None:
                edge = _short_edge_at_row(
                    lesson, icon_x, draw_y, phase, scale, (band[0] + band[1]) // 2, beat
                )
        if edge is None:
            bounds = _short_icon_bounds(lesson, icon_x, draw_y, phase, scale, beat)
            if not bounds:
                return None
            if tip[1] < bounds[1]:
                return bounds[1] - tip[1]
            return tip[1] - bounds[3]
        return edge - tip[0]
    walk = int(math.sin(phase / 3) * 28)
    trial = _short_icon_bounds(lesson, icon_x, draw_y, phase, scale)
    if not trial:
        return None
    hand_right = (230 + walk) + int(hand * SHORT_RABBIT_SCALE)
    hand_top, hand_bot, hand_mid = _hand_band(action, phase, SHORT_RABBIT_Y, SHORT_RABBIT_SCALE)
    left = _short_icon_left(lesson, icon_x, draw_y, phase, scale, hand_top, hand_bot)
    if left is None:
        if hand_mid is not None and hand_mid < trial[1]:
            return trial[1] - hand_mid
        if hand_mid is not None and hand_mid > trial[3]:
            return hand_mid - trial[3]
        return trial[0] - hand_right
    return left - hand_right


def _long_icon_left(
    lesson: dict,
    cx: int,
    cy: int,
    phase: int,
    scale: float,
    y0: int | None,
    y1: int | None,
) -> int | None:
    """Mép trái của hình ôn trong tầm tay đang diễn."""
    if y0 is None or y1 is None:
        return None
    probe = Image.new("RGB", (1280, 720), CREAM)
    icon(ImageDraw.Draw(probe), lesson, cx, cy, phase, scale)
    top, bot = max(0, y0), min(720, y1)
    if bot <= top:
        return None
    band = ImageChops.difference(probe, Image.new("RGB", probe.size, CREAM)).crop((0, top, 1280, bot))
    box = band.getbbox()
    return None if not box else box[0]


def _icon_bounds(
    lesson: dict,
    cx: int,
    cy: int,
    phase: int,
    scale: float,
    y0: int = 0,
    y1: int = 720,
) -> tuple[int, int, int, int] | None:
    """Khung bao quanh hình của từ, để chữ ôn không bị hình che."""
    probe = Image.new("RGB", (1280, 720), CREAM)
    icon(ImageDraw.Draw(probe), lesson, cx, cy, phase, scale)
    band = ImageChops.difference(probe, Image.new("RGB", probe.size, CREAM)).crop((0, y0, 1280, y1))
    box = band.getbbox()
    if not box:
        return None
    return (box[0], box[1] + y0, box[2], box[3] + y0)


def _text_hits(bounds: tuple[int, int, int, int] | None, x: int, y: int, w: int, h: int) -> bool:
    if not bounds:
        return False
    pad = 28
    return not (
        bounds[2] + pad < x
        or bounds[0] - pad > x + w
        or bounds[3] + pad < y
        or bounds[1] - pad > y + h
    )


def _long_apple_bounds(
    lesson: dict,
    cx: int,
    cy: int,
    phase: int,
    scale: float,
) -> tuple[int, int, int, int] | None:
    """Khung quả táo của số, bỏ chữ số phía trên để tay chỉ vào đúng quả."""
    if lesson["slug"] not in NUMBER_SLUGS:
        return _icon_bounds(lesson, cx, cy, phase, scale)
    top = max(0, cy - int(36 * scale))
    return _icon_bounds(lesson, cx, cy, phase, scale, top, 720)


def _long_fingertip(pose: str, phase: int) -> tuple[int, int] | None:
    """Mép phải và hàng giữa của ngón tay đang diễn trên video ôn tuần."""
    hand_top, hand_bot, _hand_mid = _hand_band(pose, phase, 390, 1.2)
    if hand_top is None or hand_bot is None:
        return None
    walk = int(math.sin(phase / 3) * 10)
    cx = 230 + walk
    rabbit_img = Image.new("RGB", (1280, 720), CREAM)
    rabbit(ImageDraw.Draw(rabbit_img), cx, 390, 1.2, pose, phase, talking=True)
    px = rabbit_img.load()
    tip_x = None
    rows: list[tuple[int, int]] = []
    for y in range(max(0, hand_top), min(720, hand_bot + 1)):
        row_right = None
        for x in range(max(0, cx - 10), min(1280, cx + 280)):
            if px[x, y] != CREAM:
                row_right = x
        if row_right is None:
            continue
        rows.append((row_right, y))
        tip_x = row_right if tip_x is None else max(tip_x, row_right)
    if tip_x is None or not rows:
        return None
    finger_rows = [y for right, y in rows if right >= tip_x - 6]
    if not finger_rows:
        return None
    return tip_x, finger_rows[len(finger_rows) // 2]


def _icon_left_at_row(
    lesson: dict,
    cx: int,
    cy: int,
    phase: int,
    scale: float,
    y: int,
) -> int | None:
    """Mép trái của hình đúng hàng ngón tay đang chỉ."""
    if y < 0 or y >= 720:
        return None
    probe = Image.new("RGB", (1280, 720), CREAM)
    icon(ImageDraw.Draw(probe), lesson, cx, cy, phase, scale)
    px = probe.load()
    for x in range(1280):
        if px[x, y] != CREAM:
            return x
    return None


def _long_contact_bounds(
    lesson: dict,
    pose: str,
    icon_x: int,
    icon_y: int,
    phase: int,
    scale: float,
) -> tuple[int, int, int, int] | None:
    """Khung hình mà ngón tay phải chạm. Số thì lấy thân quả, không lấy chữ số."""
    if pose == "point" and lesson["slug"] in NUMBER_SLUGS:
        return _long_apple_bounds(lesson, icon_x, icon_y, phase, scale)
    return _icon_bounds(lesson, icon_x, icon_y, phase, scale)


def _long_rabbit_cy(pose: str, phase: int) -> int:
    """Tâm dọc của Thỏ thầy trên khung ôn, đã tính lúc nhảy."""
    hop = _hop_lift(phase, 1.2) if pose == "hop" else 0
    return 390 + hop


def _long_face_hit(
    pose: str,
    phase: int,
    lesson: dict,
    icon_x: int,
    icon_y: int,
    scale: float,
) -> bool:
    """Hình ôn có đè lên mặt hoặc tai Thỏ thầy hay không."""
    walk = int(math.sin(phase / 3) * 10)
    cx = 230 + walk
    cy = _long_rabbit_cy(pose, phase)
    s = 1.2
    probe = Image.new("RGB", (1280, 720), CREAM)
    icon(ImageDraw.Draw(probe), lesson, icon_x, icon_y, phase, scale)
    px = probe.load()
    rx = 56 * s + 6
    ry = 54 * s + 6
    head_cy = cy + 4 * s
    top = max(0, int(head_cy - ry))
    bot = min(719, int(head_cy + ry))
    left = max(0, int(cx - rx))
    right = min(1279, int(cx + rx))
    for y in range(top, bot + 1):
        for x in range(left, right + 1):
            nx = (x - cx) / rx
            ny = (y - head_cy) / ry
            if nx * nx + ny * ny <= 1 and px[x, y] != CREAM:
                return True
    ear_tilt = int(math.sin(phase / 2.4) * 7)
    ears = (
        (
            cx + int(-40 * s) - 6,
            cy + int((-112 + ear_tilt) * s) - 6,
            cx + int(-8 * s) + 6,
            cy + int((-28 + ear_tilt) * s) + 6,
        ),
        (
            cx + int(8 * s) - 6,
            cy + int((-112 - ear_tilt) * s) - 6,
            cx + int(40 * s) + 6,
            cy + int((-28 - ear_tilt) * s) + 6,
        ),
    )
    for x0, y0, x1, y1 in ears:
        for y in range(max(0, y0), min(720, y1 + 1)):
            for x in range(max(0, x0), min(1280, x1 + 1)):
                if px[x, y] != CREAM:
                    return True
    return False


def _snap_long_x(
    lesson: dict,
    pose: str,
    phase: int,
    icon_x: int,
    icon_y: int,
    scale: float,
    tip_x: int,
    contact_y: int,
    want: int,
) -> tuple[int, int | None]:
    """Dời hình ngang để mép đúng hàng ngón tay cách ngón tay đúng khoảng cần."""
    edge = None
    for _ in range(4):
        edge = _icon_left_at_row(lesson, icon_x, icon_y, phase, scale, contact_y)
        if edge is None:
            return icon_x, None
        if abs((edge - tip_x) - want) <= 1:
            break
        icon_x += (tip_x + want) - edge
    bounds = _icon_bounds(lesson, icon_x, icon_y, phase, scale)
    if bounds and bounds[2] > 1208:
        icon_x -= bounds[2] - 1208
    if bounds and bounds[0] < 48:
        icon_x += 48 - bounds[0]
    edge = _icon_left_at_row(lesson, icon_x, icon_y, phase, scale, contact_y)
    gap = None if edge is None else edge - tip_x
    return icon_x, gap


def _long_place_ok(
    lesson: dict,
    pose: str,
    phase: int,
    icon_x: int,
    icon_y: int,
    scale: float,
    gap: int | None,
) -> bool:
    """Hình ôn nằm trong khung, sát ngón tay, và không che mặt Thỏ thầy."""
    if gap is None:
        return False
    low, high = (-64, 8) if pose == "hold" else (-2, 8)
    if gap < low or gap > high:
        return False
    bounds = _icon_bounds(lesson, icon_x, icon_y, phase, scale)
    if not bounds or bounds[1] < 120 or bounds[3] > 668 or bounds[0] < 48 or bounds[2] > 1216:
        return False
    return not _long_face_hit(pose, phase, lesson, icon_x, icon_y, scale)


def _snap_long_to_finger(
    lesson: dict,
    pose: str,
    phase: int,
    icon_x: int,
    icon_y: int,
    scale: float,
) -> tuple[int, int]:
    """Kéo hình ôn tới đúng ngón tay. Hình rộng được nhích dọc để mặt vẫn hiện."""
    if _reach_hand(pose, lesson["slug"], phase) is None:
        return icon_x, icon_y
    tip = _long_fingertip(pose, phase)
    if tip is None:
        return icon_x, icon_y
    tip_x, contact_y = tip
    want = -4 if pose == "hold" else 2
    offsets = [0]
    for step in range(2, 132, 2):
        offsets.extend((-step, step))
    best: tuple[int, int, int] | None = None
    for dy in offsets:
        trial_y = icon_y + dy
        bounds = _long_contact_bounds(lesson, pose, icon_x, trial_y, phase, scale)
        if not bounds or contact_y < bounds[1] or contact_y > bounds[3]:
            continue
        trial_x, gap = _snap_long_x(
            lesson, pose, phase, icon_x, trial_y, scale, tip_x, contact_y, want
        )
        if _long_place_ok(lesson, pose, phase, trial_x, trial_y, scale, gap):
            if lesson["slug"] not in NUMBER_SLUGS or pose not in {"point", "cheer", "hop"}:
                return trial_x, trial_y
            apples = _long_apple_bounds(lesson, trial_x, trial_y, phase, scale)
            if not apples:
                return trial_x, trial_y
            level = abs(((apples[1] + apples[3]) // 2) - contact_y)
            if level <= 6:
                return trial_x, trial_y
            if best is None or level < best[0]:
                best = (level, trial_x, trial_y)
            continue
        if gap is None:
            continue
        if _long_face_hit(pose, phase, lesson, trial_x, trial_y, scale):
            continue
        err = abs(gap - want)
        if lesson["slug"] in NUMBER_SLUGS and pose in {"point", "cheer", "hop"}:
            apples = _long_apple_bounds(lesson, trial_x, trial_y, phase, scale)
            if apples:
                err = abs(((apples[1] + apples[3]) // 2) - contact_y) + err
        if best is None or err < best[0]:
            best = (err, trial_x, trial_y)
    if best is not None:
        return best[1], best[2]
    return icon_x, icon_y


def _long_picture(lesson: dict, pose: str, phase: int) -> tuple[int, int, float]:
    """Chỗ đặt hình ôn tuần, sát tay đang diễn."""
    walk = int(math.sin(phase / 3) * 10)
    icon_x = 1040
    # Hình chào và hình nhắc lại nằm thấp, dưới nghĩa tiếng Việt.
    icon_y = 530 - abs(int(math.sin(phase / 2) * 12))
    icon_scale = 0.82
    if pose == "hold":
        icon_x = 430 + walk
        icon_y = 468
    elif pose == "eat":
        # Quả nằm sát tay ăn, dưới chữ, để bé thấy Thỏ thầy đang ăn.
        icon_x = 410 + walk
        icon_y = 455
    elif pose == "point" and lesson["slug"] in {
        "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten",
    }:
        # Nhóm táo nằm sát tay chỉ. Chữ dời sang phải để chữ số không đè lên từ.
        half = {
            "one": 70,
            "two": 100,
            "three": 145,
            "four": 140,
            "five": 175,
            "six": 165,
            "seven": 155,
            "eight": 155,
            "nine": 165,
            "ten": 165,
        }[lesson["slug"]]
        icon_x = 368 + walk + half
        icon_y = 468
    elif pose == "point":
        # Hình được chỉ nằm sát tay chỉ, dưới chữ, không đứng xa bên phải.
        icon_x = 460 + walk
        icon_y = 455
    elif pose in {"wave", "goodbye", "cheer", "look"}:
        # Hình chào và hình cổ vũ đứng ngang bàn tay đang diễn, không nằm dưới ngực.
        icon_x = 560 + walk
        icon_y = 390 + int(_hand_mid_y(pose, phase) * 1.2)
    elif pose == "hop":
        # Hình đi theo tay khi Thỏ thầy nhảy lên, không nằm lại dưới chân.
        icon_x = 520 + walk
        icon_y = 390 + _hop_lift(phase, 1.2) + int(_hand_mid_y("hop", phase) * 1.2)
    elif pose == "clap":
        icon_x = 500 + walk
        icon_y = 390 + int(_hand_mid_y("clap", phase) * 1.2)
    # Hình ôn nằm sát ngón tay đang diễn, đo đúng hàng ngón tay chạm tới.
    icon_x, icon_y = _snap_long_to_finger(lesson, pose, phase, icon_x, icon_y, icon_scale)
    return icon_x, icon_y, icon_scale


def long_point_gap(lesson: dict, pose: str, phase: int = 0) -> int | None:
    """Khoảng từ ngón tay đang diễn tới mép hình, đo đúng hàng ngón tay chạm tới."""
    if _reach_hand(pose, lesson["slug"], phase) is None:
        return None
    tip = _long_fingertip(pose, phase)
    if tip is None:
        return None
    tip_x, contact_y = tip
    icon_x, icon_y, scale = _long_picture(lesson, pose, phase)
    bounds = _long_contact_bounds(lesson, pose, icon_x, icon_y, phase, scale)
    if bounds and (contact_y < bounds[1] or contact_y > bounds[3]):
        if contact_y < bounds[1]:
            return bounds[1] - contact_y
        return contact_y - bounds[3]
    edge = _icon_left_at_row(lesson, icon_x, icon_y, phase, scale, contact_y)
    if edge is None:
        return 99
    return edge - tip_x


def long_frame(
    lesson: dict,
    line: str,
    pose: str = "idle",
    phase: int = 0,
) -> tuple[Image.Image, list[list[int]]]:
    width, height = 1280, 720
    image = Image.new("RGB", (width, height), lesson["color"])
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle((36, 36, 1244, 684), radius=36, fill=CREAM)
    boxes = []
    boxes.append(list(_center(draw, "Bé Vui English  ·  Ôn cả tuần", 60, font(40), BLUE, width)))
    walk = int(math.sin(phase / 3) * 10)
    rabbit(draw, 230 + walk, 390, 1.2, pose, phase, talking=True)
    icon_x, icon_y, icon_scale = _long_picture(lesson, pose, phase)
    text_x = 520
    near_hand = pose in {"hold", "eat", "point", "wave", "goodbye", "cheer", "look", "hop", "clap"}
    icon(draw, lesson, icon_x, icon_y, phase, icon_scale)
    if pose == "hold":
        _hold_hands(draw, icon_x, icon_y, phase, icon_scale)
    elif pose == "eat":
        _eat_hand(draw, 230 + walk, 390, 1.2, phase, icon_x - int(78 * icon_scale))
    bounds = _icon_bounds(lesson, icon_x, icon_y, phase, icon_scale)
    face = font(96)
    word_box = draw.textbbox((0, 0), lesson["word"], font=face)
    word_w, word_h = word_box[2] - word_box[0], word_box[3] - word_box[1]
    face2 = font(44)
    meaning_box = draw.textbbox((0, 0), lesson["meaning"], font=face2)
    meaning_w, meaning_h = meaning_box[2] - meaning_box[0], meaning_box[3] - meaning_box[1]
    face3 = font(36)
    line_box = draw.textbbox((0, 0), line, font=face3)
    line_w, line_h = line_box[2] - line_box[0], line_box[3] - line_box[1]
    show_line = line.strip().lower() not in {lesson["word"].strip().lower(), lesson["meaning"].strip().lower()}
    if near_hand and bounds:
        clear_x = bounds[2] + 32
        if (
            _text_hits(bounds, 520, 180, word_w, word_h)
            or _text_hits(bounds, 520, 300, meaning_w, meaning_h)
            or (show_line and _text_hits(bounds, 520, 380, line_w, line_h))
        ):
            if clear_x + max(word_w, meaning_w, line_w if show_line else 0) <= 1204:
                text_x = max(520, clear_x)
    x = text_x
    y = 180
    draw.text((x, y), lesson["word"], font=face, fill=INK)
    boxes.append([x, y, x + word_w, y + word_h])
    draw.text((text_x, 300), lesson["meaning"], font=face2, fill=(90, 70, 80))
    boxes.append([text_x, 300, text_x + meaning_w, 300 + meaning_h])
    if show_line:
        line_x = text_x
        line_y = 380
        if bounds and _text_hits(bounds, line_x, line_y, line_w, line_h):
            clear_x = bounds[2] + 32
            if clear_x + line_w <= 1204:
                line_x = clear_x
            elif bounds[3] + 10 + line_h <= 660:
                line_y = bounds[3] + 10
        draw.text((line_x, line_y), line, font=face3, fill=BLUE)
        boxes.append([line_x, line_y, line_x + line_w, line_y + line_h])
    return image, boxes
