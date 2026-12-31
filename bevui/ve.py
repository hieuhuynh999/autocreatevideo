"""Vẽ khung hình Bé Vui: chữ to bay nhảy, hình lớn, vùng an toàn điện thoại."""

from __future__ import annotations

import math
import os
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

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
    "rabbit": "hop",
    "bird": "wave",
    "c": "hold",
    "red": "point",
    "blue": "point",
    "yellow": "point",
    "green": "point",
    "one": "hop",
    "two": "hop",
    "three": "hop",
    "b": "point",
    "circle": "point",
    "square": "point",
    "star": "cheer",
    "mom": "wave",
    "dad": "wave",
    "eyes": "look",
    "hands": "clap",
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
    if pose == "hop":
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
    elif pose == "hold":
        reach = 8 if phase % 6 < 3 else 0
        # Hai tay đưa sang phải để ôm hình đang cầm. Mặt vẫn hiện.
        draw.ellipse(box(18, 42, 108 + reach, 84), fill=WHITE, outline=INK, width=3)
        draw.ellipse(box(6, 68, 98 + reach, 110), fill=WHITE, outline=INK, width=3)
    elif pose == "clap":
        gap = 6 if phase % 4 < 2 else 26
        draw.ellipse(box(-18 - gap, 46, 10 - gap, 84), fill=WHITE, outline=INK, width=3)
        draw.ellipse(box(-10 + gap, 46, 18 + gap, 84), fill=WHITE, outline=INK, width=3)
    elif pose == "cheer":
        lift = (0, -22, -46, -22)[phase % 4]
        draw.ellipse(box(-96, -28 + lift, -42, 28 + lift), fill=WHITE, outline=INK, width=3)
        draw.ellipse(box(42, -28 + lift, 96, 28 + lift), fill=WHITE, outline=INK, width=3)
    elif pose == "eat":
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
    gaze = 5 if pose in {"look", "eat", "hold", "point"} else 0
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
    elif slug == "orange":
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
    elif slug == "rabbit":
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
        draw.arc(box(-150, -70 + wave, -70, 30 + wave), 200, 340, fill=INK, width=5)
        draw.arc(box(-168, -96 + wave, -86, 48 + wave), 200, 340, fill=INK, width=4)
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
    elif slug in {"red", "blue", "yellow", "green"}:
        color = {"red": (220, 48, 58), "blue": (50, 110, 220), "yellow": (250, 210, 40), "green": (50, 170, 80)}[slug]
        shine = {"red": (255, 150, 150), "blue": (160, 200, 255), "yellow": (255, 244, 160), "green": (160, 230, 170)}[slug]
        draw.ellipse(box(-112, -112, 112, 112), fill=color, outline=INK, width=6)
        draw.ellipse(box(-62, -68, -12, -18), fill=shine)
    elif slug in {"one", "two", "three"}:
        count = {"one": 1, "two": 2, "three": 3}[slug]
        label = str(count)
        face = font(int(110 * s))
        box_t = draw.textbbox((0, 0), label, font=face)
        draw.text((cx - (box_t[2] - box_t[0]) // 2, cy - int(168 * s)), label, font=face, fill=INK)
        radius = 78 if count == 1 else 58
        span = 0 if count == 1 else 108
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


def _paste_letter(image: Image.Image, char: str, cx: int, cy: int, size: int, color, angle: float) -> list[int]:
    bubble = max(78, size + 28)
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


def _letter_row(image: Image.Image, word: str, phase: int, beat: int) -> list[list[int]]:
    """Chữ trong bong bóng bay vào, nhảy, rồi chụm lại hóa thành hình."""
    letters = [char for char in word if char != " "]
    count = max(1, len(letters))
    bubble = 108 if count <= 5 else 92
    gap = 10
    total = count * bubble + (count - 1) * gap
    start = max(56, (1080 - total) // 2)
    boxes = []
    morph = beat == 3
    for index, char in enumerate(letters):
        base_x = start + index * (bubble + gap) + bubble // 2
        hop = int(math.sin((phase + index * 1.4) / 1.35) * 42)
        fly = 0
        if beat == 1:
            fly = max(0, 70 - max(0, phase - index) * 12)
        x = base_x
        y = 500 + hop - fly
        size = 72 if count <= 5 else 60
        angle = math.sin((phase + index) / 2.2) * 14
        if morph and phase >= 8:
            pull = min(1.0, (phase - 7) / 8)
            x = int(base_x + (760 - base_x) * pull)
            y = int(y + (790 - y) * pull)
            size = max(28, int(size * (1 - pull * 0.72)))
            angle = angle + pull * 40
        if morph and phase >= 16:
            continue
        color = LETTER_COLORS[index % len(LETTER_COLORS)]
        boxes.append(_paste_letter(image, char, x, y, size, color, angle))
    return boxes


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
    rabbit(draw, 230 + walk, 760, 1.72, pose, phase, talking=True)
    letter_boxes = _letter_row(image, lesson["word"], phase, beat)
    draw = ImageDraw.Draw(image)
    action = pose_for(lesson, beat)
    pop = 1.0
    if beat == 3:
        pop = min(1.22, 0.72 + phase * 0.02)
    icon_x = 760
    icon_y = 800 - abs(int(math.sin(phase / 2) * 28))
    if action == "eat":
        icon_x = 500 + walk
        icon_y = 830
    elif action == "hold":
        icon_x = 548 + walk
        icon_y = 848
    elif beat == 5:
        icon_x = 620 + walk
        icon_y = 820
    scale = 1.35 * max(0.35, pop)
    icon(draw, lesson, icon_x, icon_y + int((1.18 - pop) * 30), phase, scale)
    if action == "eat":
        _eat_hand(draw, 230 + walk, 760, 1.72, phase, icon_x - int(78 * scale))
    elif action == "hold":
        _hold_hands(draw, icon_x, icon_y + int((1.18 - pop) * 30), phase, scale)
    if beat == 3 and phase >= 16:
        _spark(draw, icon_x, icon_y, phase)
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
    icon_x = 1040
    icon_y = 400 - abs(int(math.sin(phase / 2) * 16))
    if pose == "hold":
        icon_x = 430 + walk
        icon_y = 468
    icon(draw, lesson, icon_x, icon_y, phase, 0.82)
    if pose == "hold":
        _hold_hands(draw, icon_x, icon_y, phase, 0.82)
    face = font(96)
    box = draw.textbbox((0, 0), lesson["word"], font=face)
    x = 520
    y = 180
    draw.text((x, y), lesson["word"], font=face, fill=INK)
    boxes.append([x, y, x + box[2] - box[0], y + box[3] - box[1]])
    face2 = font(44)
    draw.text((520, 300), lesson["meaning"], font=face2, fill=(90, 70, 80))
    box2 = draw.textbbox((520, 300), lesson["meaning"], font=face2)
    boxes.append([box2[0], box2[1], box2[2], box2[3]])
    if line.strip().lower() not in {lesson["word"].strip().lower(), lesson["meaning"].strip().lower()}:
        face3 = font(36)
        draw.text((520, 380), line, font=face3, fill=BLUE)
        box3 = draw.textbbox((520, 380), line, font=face3)
        boxes.append([box3[0], box3[1], box3[2], box3[3]])
    return image, boxes
