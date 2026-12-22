"""Vẽ khung hình Bé Vui: chữ to, Thỏ thầy, vùng an toàn điện thoại."""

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
        hop = -int((0, 16, 32, 40, 28, 8)[phase % 6] * s)
    elif pose == "walk":
        hop = -int(abs(math.sin(phase / 2)) * 10 * s)
    cy = cy + hop

    def box(x0, y0, x1, y1):
        return (cx + int(x0 * s), cy + int(y0 * s), cx + int(x1 * s), cy + int(y1 * s))

    ear_tilt = int(math.sin(phase / 3) * 4)
    draw.ellipse(box(-40, -112 + ear_tilt, -8, -28), fill=WHITE, outline=INK, width=3)
    draw.ellipse(box(8, -112 - ear_tilt, 40, -28), fill=WHITE, outline=INK, width=3)
    draw.ellipse(box(-32, -98 + ear_tilt, -16, -42), fill=PINK)
    draw.ellipse(box(16, -98 - ear_tilt, 32, -42), fill=PINK)
    draw.ellipse(box(-28, 96, -6, 118), fill=WHITE, outline=INK, width=3)
    draw.ellipse(box(6, 96, 28, 118), fill=WHITE, outline=INK, width=3)
    draw.rounded_rectangle(box(-40, 46, 40, 108), radius=int(18 * s), fill=BLUE, outline=INK, width=3)
    if pose == "wave":
        lift = (0, -18, -32, -18, 0, -10)[phase % 6]
        draw.ellipse(box(36, 36 + lift, 82, 76 + lift), fill=WHITE, outline=INK, width=3)
        draw.ellipse(box(-74, 58, -36, 94), fill=WHITE, outline=INK, width=3)
    elif pose == "point":
        reach = 8 if phase % 4 < 2 else 0
        draw.ellipse(box(28, 50, 104 + reach, 78), fill=WHITE, outline=INK, width=3)
        draw.ellipse(box(-74, 58, -36, 94), fill=WHITE, outline=INK, width=3)
    elif pose == "hold":
        draw.ellipse(box(24, 62, 70, 98), fill=WHITE, outline=INK, width=3)
        draw.ellipse(box(-70, 62, -24, 98), fill=WHITE, outline=INK, width=3)
    else:
        swing = int(math.sin(phase / 2) * 8)
        draw.ellipse(box(-78, 56 + swing, -38, 94 + swing), fill=WHITE, outline=INK, width=3)
        draw.ellipse(box(38, 56 - swing, 78, 94 - swing), fill=WHITE, outline=INK, width=3)
    draw.ellipse(box(-56, -50, 56, 58), fill=WHITE, outline=INK, width=4)
    draw.ellipse(box(-28, 8, -12, 22), fill=(255, 196, 206))
    draw.ellipse(box(12, 8, 28, 22), fill=(255, 196, 206))
    blink = phase % 10 == 0
    if blink:
        draw.arc(box(-26, -10, -6, 8), 200, 340, fill=INK, width=3)
        draw.arc(box(6, -10, 26, 8), 200, 340, fill=INK, width=3)
    else:
        draw.ellipse(box(-24, -12, -8, 8), fill=INK)
        draw.ellipse(box(8, -12, 24, 8), fill=INK)
        draw.ellipse(box(-20, -10, -14, -4), fill=WHITE)
        draw.ellipse(box(12, -10, 18, -4), fill=WHITE)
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


def icon(draw: ImageDraw.ImageDraw, lesson: dict, cx: int, cy: int) -> None:
    """Hình đơn giản đi cùng từ, để bé nhận ra ngay cả khi chưa đọc được."""
    slug = lesson["slug"]
    if slug in {"apple", "a"}:
        draw.ellipse((cx - 70, cy - 60, cx + 70, cy + 70), fill=(220, 48, 58), outline=INK, width=4)
        draw.rectangle((cx - 6, cy - 88, cx + 6, cy - 52), fill=(90, 60, 30))
        draw.ellipse((cx + 4, cy - 92, cx + 42, cy - 62), fill=(70, 160, 70))
    elif slug == "banana":
        draw.pieslice((cx - 90, cy - 40, cx + 90, cy + 80), 200, 340, fill=(250, 210, 50), outline=INK, width=4)
    elif slug == "orange":
        draw.ellipse((cx - 68, cy - 58, cx + 68, cy + 72), fill=(255, 150, 40), outline=INK, width=4)
        draw.rectangle((cx - 5, cy - 82, cx + 5, cy - 50), fill=(90, 60, 30))
        draw.ellipse((cx + 2, cy - 88, cx + 40, cy - 58), fill=(70, 160, 70))
    elif slug in {"cat", "c"}:
        draw.ellipse((cx - 78, cy + 8, cx + 70, cy + 78), fill=(240, 180, 90), outline=INK, width=4)
        draw.ellipse((cx - 58, cy - 48, cx + 58, cy + 52), fill=(240, 180, 90), outline=INK, width=4)
        draw.polygon([(cx - 46, cy - 18), (cx - 68, cy - 86), (cx - 10, cy - 40)], fill=(240, 180, 90), outline=INK)
        draw.polygon([(cx + 46, cy - 18), (cx + 68, cy - 86), (cx + 10, cy - 40)], fill=(240, 180, 90), outline=INK)
        draw.ellipse((cx - 28, cy - 8, cx - 12, cy + 10), fill=INK)
        draw.ellipse((cx + 12, cy - 8, cx + 28, cy + 10), fill=INK)
        draw.polygon([(cx - 8, cy + 16), (cx + 8, cy + 16), (cx, cy + 28)], fill=(220, 90, 110))
        draw.arc((cx + 48, cy + 20, cx + 108, cy + 78), 200, 40, fill=INK, width=5)
    elif slug == "dog":
        draw.ellipse((cx - 60, cy - 36, cx + 60, cy + 64), fill=(196, 140, 80), outline=INK, width=4)
        draw.ellipse((cx - 86, cy - 10, cx - 40, cy + 40), fill=(160, 100, 50))
        draw.ellipse((cx + 40, cy - 10, cx + 86, cy + 40), fill=(160, 100, 50))
    elif slug == "rabbit":
        rabbit(draw, cx, cy + 10, 0.72)
    elif slug in {"hello", "bye", "please", "thankyou"}:
        draw.ellipse((cx - 54, cy - 20, cx + 54, cy + 70), fill=(255, 214, 170), outline=INK, width=4)
        draw.rounded_rectangle((cx - 18, cy - 78, cx + 10, cy - 8), radius=12, fill=(255, 214, 170), outline=INK, width=3)
        draw.rounded_rectangle((cx + 8, cy - 70, cx + 34, cy - 6), radius=12, fill=(255, 214, 170), outline=INK, width=3)
    elif slug in {"red", "blue", "yellow", "green"}:
        color = {"red": (220, 48, 58), "blue": (50, 110, 220), "yellow": (250, 210, 40), "green": (50, 170, 80)}[slug]
        draw.rounded_rectangle((cx - 80, cy - 70, cx + 80, cy + 70), radius=28, fill=color, outline=INK, width=4)
    elif slug in {"one", "two", "three"}:
        draw.ellipse((cx - 78, cy - 78, cx + 78, cy + 78), fill=WHITE, outline=BLUE, width=8)
        label = {"one": "1", "two": "2", "three": "3"}[slug]
        box = draw.textbbox((0, 0), label, font=font(92))
        draw.text((cx - (box[2] - box[0]) // 2, cy - 58), label, font=font(92), fill=INK)
    elif slug == "b":
        draw.ellipse((cx - 70, cy - 70, cx + 70, cy + 70), fill=(255, 120, 70), outline=INK, width=4)
    elif slug == "circle":
        draw.ellipse((cx - 74, cy - 74, cx + 74, cy + 74), outline=BLUE, width=14)
    elif slug == "square":
        draw.rectangle((cx - 70, cy - 70, cx + 70, cy + 70), outline=(40, 150, 90), width=14)
    elif slug == "star":
        draw.regular_polygon((cx, cy, 78), 5, rotation=90, fill=(255, 200, 40), outline=INK)
    elif slug == "bird":
        draw.ellipse((cx - 60, cy - 30, cx + 50, cy + 40), fill=(80, 160, 230), outline=INK, width=4)
        draw.polygon([(cx + 40, cy), (cx + 88, cy - 10), (cx + 40, cy + 16)], fill=(255, 170, 40))
    else:
        draw.ellipse((cx - 64, cy - 64, cx + 64, cy + 64), fill=WHITE, outline=BLUE, width=6)
        draw.text((cx - 18, cy - 28), "♪", font=font(64), fill=BLUE)


def _sky(draw: ImageDraw.ImageDraw, color: tuple[int, int, int], phase: int) -> None:
    top = tuple(min(255, channel + 28) for channel in color)
    draw.rectangle((0, 0, 1080, 980), fill=top)
    draw.ellipse((760, 250, 980, 470), fill=(255, 214, 90))
    drift = (phase * 7) % 240
    for x, y, w in ((80 + drift, 300, 160), (420 - drift // 2, 340, 190), (700 + drift // 3, 280, 140)):
        draw.ellipse((x, y, x + w, y + 70), fill=WHITE)
        draw.ellipse((x + 40, y - 24, x + w - 20, y + 50), fill=WHITE)
    draw.rectangle((0, 900, 1080, 1920), fill=(126, 196, 92))
    draw.ellipse((-80, 860, 420, 1040), fill=(108, 180, 78))
    draw.ellipse((360, 850, 980, 1060), fill=(118, 188, 84))
    draw.ellipse((780, 870, 1200, 1040), fill=(100, 172, 72))


LETTER_COLORS = (
    (220, 64, 78),
    (46, 122, 214),
    (232, 146, 36),
    (36, 158, 92),
    (146, 78, 196),
    (214, 78, 140),
)


def _letter_row(draw: ImageDraw.ImageDraw, word: str, phase: int, beat: int) -> list[list[int]]:
    """Chữ bay nhảy trên cảnh. Nhịp 3 thì chữ chụm lại rồi hóa thành hình."""
    face = font(108)
    widths = []
    for char in word:
        box = draw.textbbox((0, 0), char, font=face)
        widths.append(max(18, box[2] - box[0]) + 6)
    total = sum(widths)
    x = max(70, (1080 - total) // 2)
    boxes = []
    morph = beat == 3
    for index, char in enumerate(word):
        if char == " ":
            x += widths[index]
            continue
        hop = int(math.sin((phase + index * 1.7) / 1.5) * 42)
        fly = 0
        if beat == 1:
            fly = max(0, 120 - max(0, phase - index) * 22)
        y = 470 + hop - fly
        size_face = face
        if morph and phase >= 8:
            pull = (phase - 7) / 8
            x_draw = int(x + (800 - x) * pull)
            y = int(y + (680 - y) * pull)
            shrink = max(36, int(108 * (1 - pull * 0.7)))
            size_face = font(shrink)
        else:
            x_draw = x
        if not (morph and phase >= 14):
            color = LETTER_COLORS[index % len(LETTER_COLORS)]
            draw.text((x_draw, y), char, font=size_face, fill=color, stroke_width=5, stroke_fill=WHITE)
            box = draw.textbbox((x_draw, y), char, font=size_face)
            boxes.append([box[0], box[1], box[2], box[3]])
        x += widths[index]
    return boxes


def _spark(draw: ImageDraw.ImageDraw, cx: int, cy: int, phase: int) -> None:
    for index in range(8):
        angle = phase / 3 + index * 0.8
        radius = 70 + (phase % 5) * 8
        x = cx + int(math.cos(angle) * radius)
        y = cy + int(math.sin(angle) * radius * 0.6)
        draw.regular_polygon((x, y, 10), 4, rotation=phase * 8, fill=(255, 214, 70))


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
    poses = {1: "wave", 2: "point", 3: "point", 4: "hop", 5: "hold", 6: "point", 7: "wave"}
    pose = poses.get(beat, pose)
    walk = int(math.sin(phase / 3) * 22)
    rabbit(draw, 250 + walk, 700, 1.35, pose, phase, talking=True)
    boxes = []
    letter_boxes = _letter_row(draw, lesson["word"], phase, beat)
    show_icon = beat != 3 or phase >= 10
    if show_icon:
        pop = 1.0
        if beat == 3:
            pop = min(1.0, 0.35 + (phase - 10) * 0.14)
        icon_x = 800
        icon_y = 700 - abs(int(math.sin(phase / 2) * 26))
        if beat == 5:
            icon_x = 560 + walk
            icon_y = 760
        if pop >= 0.95:
            icon(draw, lesson, icon_x, icon_y)
        else:
            icon(draw, lesson, icon_x, icon_y + int((1 - pop) * 40))
        if beat == 3 and phase >= 10:
            _spark(draw, icon_x, icon_y, phase)
    draw.rounded_rectangle((48, 980, 1032, 1488), radius=42, fill=CREAM)
    draw.rounded_rectangle((300, 248, 780, 332), radius=28, fill=CREAM)
    boxes.append(list(_center(draw, "Bé Vui English", 268, font(52), BLUE, width)))
    boxes.append(list(_center(draw, lesson["word"], 1010, font(132), INK, width)))
    boxes.extend(letter_boxes)
    boxes.append(list(_center(draw, lesson["meaning"], 1168, font(60), (90, 70, 80), width)))
    boxes.append(list(_center(draw, line, 1268, font(48), BLUE, width)))
    boxes.append(list(_center(draw, hint, 1368, font(38, bold=False), (110, 90, 96), width)))
    boxes.append(list(_center(draw, "Học mà chơi", 1432, font(34), (140, 110, 80), width)))
    return image, boxes


def long_frame(lesson: dict, line: str) -> tuple[Image.Image, list[list[int]]]:
    width, height = 1280, 720
    image = Image.new("RGB", (width, height), lesson["color"])
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle((36, 36, 1244, 684), radius=36, fill=CREAM)
    boxes = []
    boxes.append(list(_center(draw, "Bé Vui English  ·  Ôn cả tuần", 60, font(40), BLUE, width)))
    rabbit(draw, 250, 360, 1.15)
    face = font(110)
    box = draw.textbbox((0, 0), lesson["word"], font=face)
    x = 430
    y = 220
    draw.text((x, y), lesson["word"], font=face, fill=INK)
    boxes.append([x, y, x + box[2] - box[0], y + box[3] - box[1]])
    face2 = font(48)
    draw.text((430, 370), lesson["meaning"], font=face2, fill=(90, 70, 80))
    box2 = draw.textbbox((430, 370), lesson["meaning"], font=face2)
    boxes.append([box2[0], box2[1], box2[2], box2[3]])
    face3 = font(40)
    draw.text((430, 460), line, font=face3, fill=BLUE)
    box3 = draw.textbbox((430, 460), line, font=face3)
    boxes.append([box3[0], box3[1], box3[2], box3[3]])
    return image, boxes
