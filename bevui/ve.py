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


def rabbit(draw: ImageDraw.ImageDraw, cx: int, cy: int, scale: float = 1.0) -> None:
    """Thỏ thầy: tai dính vào đầu, áo xanh nằm dưới cằm, nơ đỏ ở cổ."""
    s = scale

    def box(x0, y0, x1, y1):
        return (cx + int(x0 * s), cy + int(y0 * s), cx + int(x1 * s), cy + int(y1 * s))

    draw.ellipse(box(-38, -108, -8, -28), fill=WHITE, outline=INK, width=3)
    draw.ellipse(box(8, -108, 38, -28), fill=WHITE, outline=INK, width=3)
    draw.ellipse(box(-30, -96, -16, -42), fill=PINK)
    draw.ellipse(box(16, -96, 30, -42), fill=PINK)
    draw.rounded_rectangle(box(-36, 48, 36, 108), radius=int(18 * s), fill=BLUE, outline=INK, width=3)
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


def short_frame(lesson: dict, line: str, hint: str) -> tuple[Image.Image, list[list[int]]]:
    width, height = 1080, 1920
    image = Image.new("RGB", (width, height), lesson["color"])
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle((48, 250, 1032, 1460), radius=48, fill=CREAM)
    boxes = []
    boxes.append(list(_center(draw, "Bé Vui English", 280, font(54), BLUE, width)))
    rabbit(draw, 540, 560, 1.35)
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
