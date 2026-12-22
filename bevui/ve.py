"""Vẽ khung hình Bé Vui: chữ to, Thỏ thầy, vùng an toàn điện thoại."""

from __future__ import annotations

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


def rabbit(draw: ImageDraw.ImageDraw, cx: int, cy: int, scale: float = 1.0, pose: str = "idle", phase: int = 0) -> None:
    """Thỏ thầy có động tác: đứng, vẫy tay, nhảy, chỉ vào từ."""
    s = scale
    hop = 0
    if pose == "hop":
        hop = -int((0, 18, 34, 18, 0, 0)[phase % 6] * s)
    cy = cy + hop

    def box(x0, y0, x1, y1):
        return (cx + int(x0 * s), cy + int(y0 * s), cx + int(x1 * s), cy + int(y1 * s))

    draw.ellipse(box(-38, -108, -8, -28), fill=WHITE, outline=INK, width=3)
    draw.ellipse(box(8, -108, 38, -28), fill=WHITE, outline=INK, width=3)
    draw.ellipse(box(-30, -96, -16, -42), fill=PINK)
    draw.ellipse(box(16, -96, 30, -42), fill=PINK)
    draw.rounded_rectangle(box(-36, 48, 36, 108), radius=int(18 * s), fill=BLUE, outline=INK, width=3)
    # Tay
    if pose == "wave":
        lift = (0, -16, -28, -16)[phase % 4]
        draw.ellipse(box(34, 40 + lift, 78, 78 + lift), fill=WHITE, outline=INK, width=3)
        draw.ellipse(box(-70, 58, -34, 92), fill=WHITE, outline=INK, width=3)
    elif pose == "point":
        draw.ellipse(box(30, 52, 96, 78), fill=WHITE, outline=INK, width=3)
        draw.ellipse(box(-70, 58, -34, 92), fill=WHITE, outline=INK, width=3)
    else:
        swing = (0, 6, 0, -6)[phase % 4]
        draw.ellipse(box(-74, 56 + swing, -36, 92 + swing), fill=WHITE, outline=INK, width=3)
        draw.ellipse(box(36, 56 - swing, 74, 92 - swing), fill=WHITE, outline=INK, width=3)
    draw.ellipse(box(-52, -48, 52, 56), fill=WHITE, outline=INK, width=4)
    draw.ellipse(box(-22, -8, -8, 8), fill=INK)
    draw.ellipse(box(8, -8, 22, 8), fill=INK)
    draw.ellipse(box(-7, 12, 7, 24), fill=PINK)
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
        draw.ellipse((cx - 68, cy - 68, cx + 68, cy + 68), fill=(255, 150, 40), outline=INK, width=4)
    elif slug in {"cat", "c"}:
        draw.ellipse((cx - 64, cy - 40, cx + 64, cy + 64), fill=(240, 180, 90), outline=INK, width=4)
        draw.polygon([(cx - 50, cy - 20), (cx - 70, cy - 78), (cx - 16, cy - 36)], fill=(240, 180, 90), outline=INK)
        draw.polygon([(cx + 50, cy - 20), (cx + 70, cy - 78), (cx + 16, cy - 36)], fill=(240, 180, 90), outline=INK)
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


def short_frame(lesson: dict, line: str, hint: str, bounce: int = 0, pose: str = "idle", phase: int = 0) -> tuple[Image.Image, list[list[int]]]:
    width, height = 1080, 1920
    image = Image.new("RGB", (width, height), lesson["color"])
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle((48, 250, 1032, 1460), radius=48, fill=CREAM)
    boxes = []
    boxes.append(list(_center(draw, "Bé Vui English", 280, font(54), BLUE, width)))
    rabbit(draw, 360, 560 + bounce, 1.15, pose, phase)
    icon(draw, lesson, 760, 545 - abs(bounce))
    boxes.append(list(_center(draw, lesson["word"], 760, font(140), INK, width)))
    boxes.append(list(_center(draw, lesson["meaning"], 940, font(64), (90, 70, 80), width)))
    boxes.append(list(_center(draw, line, 1120, font(52), BLUE, width)))
    boxes.append(list(_center(draw, hint, 1280, font(40, bold=False), (110, 90, 96), width)))
    boxes.append(list(_center(draw, "Học mà chơi", 1380, font(36), (140, 110, 80), width)))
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
