"""Vẽ cảnh mô phỏng cho video Hiếu IoT.

Mỗi nhịp lời khai báo rõ cảnh của nó trong trường `scene`. Bộ vẽ không đoán
cảnh theo từ khóa: hàm nào được nói thì đúng thao tác của hàm đó hiện lên.

Các loại cảnh:
  hub      board ở giữa, các khả năng tỏa ra xung quanh
  cards    lưới thẻ minh họa cho ứng dụng và đồ án
  flow     chuỗi khối nối nhau, dữ liệu chạy qua từng khối
  steps    các bước làm lần lượt
  compare  so sánh hai cách
  demo     một mô phỏng chức năng chiếm cả khung
  code     trình soạn code bên cạnh mô phỏng chạy theo dòng đang sáng
  outro    tóm tắt và lời mời xem tiếp

`at` trong một mục là cụm từ trong lời đọc. Mục đó sáng lên đúng lúc cụm từ
được đọc.
"""

from __future__ import annotations

import inspect
import math
import re
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

BG = (10, 16, 32)
PANEL = (20, 30, 56)
PANEL2 = (28, 41, 74)
DARK = (13, 19, 36)
LINE = (52, 70, 112)
WHITE = (244, 247, 255)
MUTED = (160, 176, 210)
INK = (8, 12, 24)
TEAL = (45, 212, 191)
AMBER = (255, 196, 61)
BLUE = (96, 165, 250)
PINK = (244, 114, 182)
GREEN = (74, 222, 128)
RED = (251, 113, 113)
PURPLE = (167, 139, 250)
ORANGE = (251, 146, 60)
PALETTE = (TEAL, AMBER, BLUE, PINK, GREEN, PURPLE)
COLORS = {"teal": TEAL, "amber": AMBER, "blue": BLUE, "pink": PINK, "green": GREEN, "red": RED, "purple": PURPLE, "orange": ORANGE}

_F = "/usr/share/fonts/truetype/"
_FONTS = {
    "bold": (_F + "macos/Inter-Bold.ttf", _F + "noto/NotoSans-Bold.ttf", _F + "dejavu/DejaVuSans-Bold.ttf"),
    "semi": (_F + "macos/Inter-SemiBold.ttf", _F + "noto/NotoSans-Bold.ttf", _F + "dejavu/DejaVuSans-Bold.ttf"),
    "text": (_F + "macos/Inter-Medium.ttf", _F + "noto/NotoSans-Regular.ttf", _F + "dejavu/DejaVuSans.ttf"),
    "mono": (_F + "jetbrains-mono/JetBrainsMono-Medium.ttf", _F + "dejavu/DejaVuSansMono.ttf"),
    "monob": (_F + "jetbrains-mono/JetBrainsMono-Bold.ttf", _F + "dejavu/DejaVuSansMono-Bold.ttf"),
}


@lru_cache(maxsize=512)
def font(kind: str, size: int):
    size = max(8, int(size))
    for path in _FONTS[kind]:
        if Path(path).exists():
            return ImageFont.truetype(path, size)
    return ImageFont.load_default(size)


def mix(a, b, k: float):
    k = max(0.0, min(1.0, k))
    return tuple(int(a[i] + (b[i] - a[i]) * k) for i in range(3))


def clamp(v: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return max(lo, min(hi, v))


def ease(v: float) -> float:
    return 1 - (1 - clamp(v)) ** 3


def color_of(item: dict, index: int):
    return COLORS.get(item.get("color", ""), PALETTE[index % len(PALETTE)])


@lru_cache(maxsize=4096)
def wrap(text: str, kind: str, size: int, width: int) -> tuple[str, ...]:
    face = font(kind, size)
    lines, current = [], ""
    for word in text.split():
        trial = f"{current} {word}" if current else word
        if current and face.getlength(trial) > width:
            lines.append(current)
            current = word
        else:
            current = trial
    if current:
        lines.append(current)
    return tuple(lines) or ("",)


@lru_cache(maxsize=4096)
def fit(text: str, kind: str, size: int, width: int, rows: int = 1, floor: int = 12):
    size = max(floor, int(size))
    width = max(20, int(width))
    while True:
        lines = wrap(text, kind, size, width)
        face = font(kind, size)
        if (len(lines) <= rows and all(face.getlength(line) <= width for line in lines)) or size <= floor:
            return size, lines
        size -= 1


class Canvas:
    """Khung vẽ có ghi lại vị trí chữ để kiểm định bố cục."""

    def __init__(self, image: Image.Image, layout=None, scale: float = 1.0):
        self.im = image
        self.d = ImageDraw.Draw(image)
        self.layout = layout
        self.s = scale

    def text(self, xy, text, size=24, fill=WHITE, kind="bold", anchor="mm", width=None, rows=1, gap=1.25):
        if not text:
            return 0
        x, y = xy
        size = int(size)
        lines = (text,)
        if width:
            size, lines = fit(text, kind, size, int(width), rows)
        face = font(kind, size)
        step = size * gap
        total = step * len(lines)
        top = y - total / 2 if anchor[1] == "m" else (y - total if anchor[1] in "bd" else y)
        for i, line in enumerate(lines):
            pos = (x, top + step * (i + 0.5))
            self.d.text(pos, line, font=face, fill=fill, anchor=anchor[0] + "m")
            if self.layout is not None:
                self.layout.add("label", line, size, self.d.textbbox(pos, line, font=face, anchor=anchor[0] + "m"))
        return total

    def box(self, b, r=18, fill=PANEL, outline=None, width=2):
        x0, y0, x1, y1 = b
        if x1 - x0 < 3 or y1 - y0 < 3:
            return
        r = max(0, min(r, (x1 - x0) / 2 - 1, (y1 - y0) / 2 - 1))
        self.d.rounded_rectangle(b, radius=r, fill=fill, outline=outline, width=int(width) if outline else 0)

    def circle(self, x, y, r, fill=None, outline=None, width=2):
        if r >= 1:
            self.d.ellipse((x - r, y - r, x + r, y + r), fill=fill, outline=outline, width=int(width) if outline else 0)

    def arc(self, x, y, r, a0, a1, fill, width=4):
        self.d.arc((x - r, y - r, x + r, y + r), a0, a1, fill=fill, width=int(width))

    def line(self, pts, fill=LINE, width=4):
        self.d.line(pts, fill=fill, width=int(width), joint="curve")

    def dashed(self, a, b, fill=LINE, width=4, dash=12, shift=0.0):
        length = math.dist(a, b)
        if length < 1:
            return
        ux, uy = (b[0] - a[0]) / length, (b[1] - a[1]) / length
        pos = (shift % (dash * 2)) - dash * 2
        while pos < length:
            s0, s1 = max(0, pos), min(length, pos + dash)
            if s1 > s0:
                self.d.line((a[0] + ux * s0, a[1] + uy * s0, a[0] + ux * s1, a[1] + uy * s1), fill=fill, width=int(width))
            pos += dash * 2

    def glow(self, x, y, r, color, strength=1.0):
        r = int(r // 8 * 8)
        level = int(round(clamp(strength) * 6))
        if r >= 8 and level > 0:
            self.im.paste(color, (int(x - r), int(y - r)), _glow(r, level))

    def icon(self, name, x, y, size, color=TEAL):
        sprite = icon_sprite(name, max(8, int(size)), tuple(color))
        self.im.paste(sprite, (int(x - sprite.width / 2), int(y - sprite.height / 2)), sprite)

    def pill(self, x, y, text, size=22, color=TEAL, solid=False, width=None, kind="bold"):
        if width:
            size, _ = fit(text, kind, int(size), int(width - size * 1.4))
        w = font(kind, int(size)).getlength(text) + size * 1.4
        h = size * 1.9
        self.box((x - w / 2, y - h / 2, x + w / 2, y + h / 2), h / 2, color if solid else mix(PANEL, color, 0.18), None if solid else color)
        self.text((x, y), text, size, INK if solid else color, kind)
        return w

    def packet(self, a, b, k, color=AMBER, r=8):
        x, y = a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k
        self.circle(x, y, r + 5, mix(BG, color, 0.35))
        self.circle(x, y, r, color)

    def flow(self, a, b, t, color=TEAL, n=2, speed=0.8, width=4):
        self.line((a, b), mix(BG, color, 0.45), width)
        for i in range(n):
            self.packet(a, b, (t * speed + i / n) % 1.0, color, max(5, width * 1.5))

    def waves(self, x, y, r0, r1, t, color=TEAL, start=0, end=360, n=3, width=4):
        for i in range(n):
            k = (t * 0.7 + i / n) % 1.0
            self.arc(x, y, r0 + (r1 - r0) * k, start, end, mix(color, BG, k * 0.9), width)

    def spinner(self, x, y, r, t, color, width=5):
        a = (t * 150) % 360
        self.arc(x, y, r, a, a + 110, color, width)


@lru_cache(maxsize=1)
def _glow_small():
    mask = Image.new("L", (64, 64), 0)
    px = mask.load()
    for j in range(64):
        for i in range(64):
            dist = math.hypot(i - 31.5, j - 31.5) / 32
            if dist < 1:
                px[i, j] = int(255 * (1 - dist) ** 2)
    return mask


@lru_cache(maxsize=96)
def _glow(r: int, level: int):
    k = 0.6 * level / 6
    return _glow_small().point(lambda v: int(v * k)).resize((r * 2, r * 2), Image.BILINEAR)


# ---------------------------------------------------------------- biểu tượng

def _draw_icon(d, name, c):
    """Vẽ trên lưới 400x400."""
    W = 26
    soft = c + (70,)
    c = c + (255,)
    wh = (255, 255, 255, 255)
    dk = (20, 30, 56, 255)

    def L(*p, w=W, f=c):
        d.line(p, fill=f, width=w, joint="curve")
        for q in (p[0], p[-1]):
            d.ellipse((q[0] - w / 2, q[1] - w / 2, q[0] + w / 2, q[1] + w / 2), fill=f)

    def R(b, r=30, f=soft, o=c, w=W):
        d.rounded_rectangle(b, r, fill=f, outline=o, width=w)

    def C(x, y, r, f=soft, o=c, w=W):
        d.ellipse((x - r, y - r, x + r, y + r), fill=f, outline=o, width=w)

    def A(x, y, r, s, e, w=W):
        d.arc((x - r, y - r, x + r, y + r), s, e, fill=c, width=w)

    if name == "wifi":
        for r in (90, 160, 230):
            A(200, 300, r, 225, 315, 32)
        C(200, 300, 26, c, None, 0)
    elif name == "bt":
        L((120, 130), (270, 265), (200, 335), (200, 65), (270, 135), (120, 270))
    elif name == "bulb":
        C(200, 165, 105)
        R((155, 255, 245, 320), 14, c, None, 0)
        L((175, 350), (225, 350))
        L((175, 180), (200, 210), (225, 180), w=18, f=wh)
    elif name == "phone":
        R((115, 45, 285, 355), 34)
        L((180, 315), (220, 315), w=18)
        L((160, 120), (240, 120), w=18)
        L((160, 170), (240, 170), w=18)
    elif name == "home":
        d.polygon([(200, 60), (345, 190), (55, 190)], fill=soft)
        R((100, 185, 300, 345), 12)
        L((50, 195), (200, 65), (350, 195))
        R((170, 250, 230, 345), 10, c, None, 0)
    elif name == "thermo":
        R((165, 45, 235, 270), 35)
        C(200, 290, 62, c)
        L((200, 140), (200, 280), w=30)
        for y in (100, 150, 200):
            L((270, y), (310, y), w=18)
    elif name == "drop":
        d.polygon([(200, 50), (295, 215), (105, 215)], fill=c)
        C(200, 245, 105, c, None, 0)
        d.arc((135, 180, 265, 310), 100, 170, fill=wh, width=20)
    elif name == "plant":
        d.polygon([(120, 250), (280, 250), (255, 355), (145, 355)], fill=c)
        L((200, 250), (200, 150))
        d.pieslice((60, 110, 340, 390), 180, 270, fill=c)
        d.pieslice((60, 70, 340, 350), 270, 360, fill=c)
    elif name == "cloud":
        for x, y, r in ((130, 230, 70), (205, 180, 95), (285, 235, 65)):
            C(x, y, r, c, None, 0)
        d.rectangle((130, 230, 285, 300), fill=c)
        L((205, 270), (205, 180), w=22, f=wh)
        L((170, 215), (205, 180), (240, 215), w=22, f=wh)
    elif name == "chart":
        R((55, 70, 345, 330), 28)
        L((100, 270), (160, 200), (215, 235), (300, 130), f=wh)
    elif name == "screen":
        R((45, 80, 355, 290), 24)
        L((95, 145), (250, 145), f=wh)
        L((95, 200), (300, 200))
        L((95, 245), (200, 245), w=18)
        L((150, 335), (250, 335))
    elif name == "clock":
        C(200, 200, 140)
        L((200, 115), (200, 200), (260, 240), f=wh)
    elif name == "button":
        R((70, 70, 330, 330), 40)
        C(200, 200, 75, c, None, 0)
    elif name == "touch":
        C(200, 160, 120, None, c, 16)
        C(200, 160, 70, soft, c, 18)
        R((170, 150, 230, 360), 30, c, None, 0)
        R((170, 250, 300, 370), 40, c, None, 0)
    elif name == "bolt":
        d.polygon([(230, 40), (95, 225), (190, 225), (165, 360), (305, 170), (210, 170)], fill=c)
    elif name == "pulse":
        L((40, 270), (110, 270), (110, 130), (200, 130), (200, 270), (290, 270), (290, 130), (360, 130))
    elif name == "wave":
        L(*[(40 + i * 8, 200 - 90 * math.sin(i / 40 * 4 * math.pi)) for i in range(41)])
    elif name == "speaker":
        d.polygon([(60, 155), (130, 155), (215, 80), (215, 320), (130, 245), (60, 245)], fill=c)
        A(215, 200, 75, -45, 45)
        A(215, 200, 135, -45, 45)
    elif name == "remote":
        R((135, 110, 265, 360), 36)
        C(200, 175, 28, c, None, 0)
        for x in (175, 225):
            for y in (250, 305):
                C(x, y, 14, c, None, 0)
        A(200, 130, 70, 230, 310, 20)
        A(200, 130, 115, 235, 305, 20)
    elif name == "car":
        R((50, 170, 350, 285), 30)
        d.polygon([(110, 175), (145, 105), (255, 105), (290, 175)], fill=c)
        C(120, 290, 42, c, wh, 10)
        C(280, 290, 42, c, wh, 10)
    elif name == "bell":
        d.pieslice((100, 70, 300, 270), 180, 360, fill=c)
        d.polygon([(100, 168), (300, 168), (330, 290), (70, 290)], fill=c)
        C(200, 320, 30, c, None, 0)
        C(200, 65, 18, c, None, 0)
    elif name == "lock":
        A(200, 165, 75, 180, 360, 30)
        L((140, 165), (140, 190), w=30)
        L((260, 165), (260, 190), w=30)
        R((95, 180, 305, 345), 28, c, None, 0)
        C(200, 260, 24, wh, None, 0)
    elif name == "gear":
        for i in range(8):
            a = i * math.pi / 4
            L((200 + 100 * math.cos(a), 200 + 100 * math.sin(a)), (200 + 145 * math.cos(a), 200 + 145 * math.sin(a)), w=50)
        C(200, 200, 120, c, None, 0)
        C(200, 200, 50, dk, None, 0)
    elif name == "moon":
        C(200, 200, 135, c, None, 0)
        C(265, 145, 115, (0, 0, 0, 0), None, 0)
    elif name == "battery":
        R((50, 120, 320, 280), 26)
        R((325, 165, 355, 235), 8, c, None, 0)
        for x in (90, 160, 230):
            R((x, 160, x + 50, 240), 8, c, None, 0)
    elif name == "watch":
        R((155, 40, 245, 360), 20, c, None, 0)
        R((110, 110, 290, 290), 45, dk)
        L((140, 205), (175, 205), (195, 165), (220, 240), (240, 205), (262, 205), w=16, f=wh)
    elif name == "factory":
        d.polygon([(50, 340), (50, 180), (140, 120), (140, 180), (230, 120), (230, 180), (270, 180), (270, 60), (330, 60), (330, 180), (350, 180), (350, 340)], fill=c)
        for x in (90, 170, 250):
            R((x, 240, x + 50, 290), 6, wh, None, 0)
    elif name == "chip":
        for i in (130, 200, 270):
            L((i, 45), (i, 355), w=22)
            L((45, i), (355, i), w=22)
        R((95, 95, 305, 305), 28, dk)
        R((155, 155, 245, 245), 14, c, None, 0)
    elif name == "code":
        L((140, 120), (60, 200), (140, 280), w=32)
        L((260, 120), (340, 200), (260, 280), w=32)
        L((225, 90), (175, 310), w=28)
    elif name == "download":
        L((200, 60), (200, 240), w=32)
        L((130, 175), (200, 245), (270, 175), w=32)
        L((80, 260), (80, 330), (320, 330), (320, 260), w=30)
    elif name == "usb":
        R((140, 50, 260, 160), 10)
        R((115, 150, 285, 280), 30, c, None, 0)
        L((200, 280), (200, 355), w=34)
        R((165, 85, 190, 115), 4, c, None, 0)
        R((210, 85, 235, 115), 4, c, None, 0)
    elif name == "counter":
        R((40, 110, 360, 290), 30)
        L((105, 170), (125, 155), (125, 245), w=22, f=wh)
        L((175, 160), (225, 160), (225, 200), (175, 200), (175, 245), (225, 245), w=20, f=wh)
        L((270, 160), (315, 160), (315, 245), (270, 245), w=20, f=wh)
        L((280, 202), (315, 202), w=18, f=wh)
    elif name == "conveyor":
        R((40, 250, 360, 320), 35)
        for x in (90, 200, 310):
            C(x, 285, 14, c, None, 0)
        R((80, 150, 170, 240), 10, c, None, 0)
        R((220, 150, 310, 240), 10)
    elif name == "eye":
        A(200, 270, 170, 215, 325)
        A(200, 130, 170, 35, 145)
        C(200, 200, 48, c, None, 0)
    elif name == "fan":
        for i in range(3):
            d.pieslice((60, 60, 340, 340), i * 120, i * 120 + 70, fill=c)
        C(200, 200, 40, wh, None, 0)
    elif name == "memory":
        R((90, 60, 310, 340), 24)
        for y in (120, 180, 240, 300):
            L((60, y), (90, y), w=20)
            L((310, y), (340, y), w=20)
        L((140, 140), (260, 140), w=20, f=wh)
        L((140, 200), (260, 200), w=20, f=wh)
        L((140, 260), (220, 260), w=20, f=wh)
    elif name == "link":
        R((50, 140, 230, 260), 60, None)
        R((170, 140, 350, 260), 60, None)
    elif name == "warn":
        d.polygon([(200, 55), (360, 330), (40, 330)], fill=c)
        L((200, 150), (200, 235), w=30, f=dk)
        C(200, 285, 17, dk, None, 0)
    elif name == "check":
        C(200, 200, 145, c, None, 0)
        L((130, 205), (180, 255), (275, 150), w=34, f=dk)
    elif name == "cross":
        C(200, 200, 145, c, None, 0)
        L((145, 145), (255, 255), w=34, f=dk)
        L((255, 145), (145, 255), w=34, f=dk)
    elif name == "globe":
        C(200, 200, 140)
        d.ellipse((140, 60, 260, 340), outline=c, width=20)
        L((65, 200), (335, 200), w=20)
    elif name == "router":
        R((50, 220, 350, 320), 24)
        L((110, 220), (110, 110))
        L((290, 220), (290, 110))
        for x in (110, 160, 210):
            C(x, 270, 13, c, None, 0)
    elif name == "play":
        C(200, 200, 150, c, None, 0)
        d.polygon([(160, 125), (160, 275), (280, 200)], fill=wh)
    elif name == "gauge":
        A(200, 240, 150, 180, 360, 34)
        L((200, 240), (275, 160), f=wh)
        C(200, 240, 28, c, None, 0)
    elif name == "door":
        R((110, 50, 290, 350), 14)
        C(250, 205, 16, c, None, 0)
        L((70, 350), (330, 350))
    elif name == "music":
        L((150, 290), (150, 100), (300, 70), (300, 260))
        C(115, 295, 45, c, None, 0)
        C(265, 265, 45, c, None, 0)
    elif name == "key":
        C(130, 200, 75)
        L((205, 200), (350, 200), (350, 260))
        L((290, 200), (290, 250))
    elif name == "camera":
        R((140, 80, 260, 140), 14, c, None, 0)
        R((50, 120, 350, 330), 34)
        C(200, 225, 65, dk, wh, 20)
    elif name == "server":
        for y in (70, 165, 260):
            R((70, y, 330, y + 75), 16)
            C(120, y + 37, 13, wh, None, 0)
            L((180, y + 37), (290, y + 37), w=16)
    elif name == "game":
        R((40, 120, 360, 290), 80)
        L((120, 170), (120, 240), w=22, f=wh)
        L((85, 205), (155, 205), w=22, f=wh)
        C(260, 185, 16, wh, None, 0)
        C(295, 225, 16, wh, None, 0)
    elif name == "book":
        R((60, 80, 200, 320), 16)
        R((200, 80, 340, 320), 16)
        L((100, 150), (160, 150), w=18)
        L((240, 150), (300, 150), w=18)
        L((240, 210), (300, 210), w=18)
    else:
        raise KeyError(f"chưa có biểu tượng {name}")


ICONS = set(re.findall(r'name == "(\w+)"', inspect.getsource(_draw_icon)))


@lru_cache(maxsize=256)
def _icon_big(name: str, color: tuple):
    im = Image.new("RGBA", (400, 400), color + (0,))
    _draw_icon(ImageDraw.Draw(im), name, color)
    return im


@lru_cache(maxsize=512)
def icon_sprite(name: str, size: int, color: tuple):
    return _icon_big(name, color).resize((size, size), Image.LANCZOS)


# Kiểu bo mạch của bài đang dựng: (tên trên chip, kiểu hình).
BOARD = ("ESP32", "esp")
_PCB = {"stm": (28, 70, 150), "uno": (0, 122, 134), "pico": (24, 110, 64), "pi": (30, 120, 70), "nrf": (40, 52, 92)}


def use_board(label: str = "ESP32", style: str = "esp") -> None:
    global BOARD
    BOARD = (label, style)


def _other_board(label: str, style: str):
    """Bo mạch minh họa cho các nền tảng khác, cùng khung 200x340."""
    k = 3
    im = Image.new("RGBA", (200 * k, 340 * k), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)

    def S(*v):
        return [x * k for x in v]

    gold, metal, black = (214, 170, 80), (196, 204, 214), (18, 20, 28)
    d.rounded_rectangle(S(14, 4, 186, 326), 12 * k, fill=_PCB[style], outline=(150, 170, 200), width=2 * k)
    if style == "pi":
        d.rectangle(S(22, 40, 46, 290), fill=black)
        for i in range(20):
            for x in (29, 39):
                d.ellipse(S(x - 3, 46 + i * 12, x + 3, 52 + i * 12), fill=gold)
        for x in (26, 104):
            d.rectangle(S(x, 4, x + 70, 34), fill=metal, outline=(235, 240, 246), width=k)
        d.rectangle(S(168, 90, 196, 140), fill=metal)
        d.rectangle(S(168, 160, 196, 210), fill=metal)
        d.rectangle(S(62, 200, 110, 232), fill=black)
        chip = (60, 96, 160, 186)
    else:
        for i in range(16 if style != "uno" else 12):
            y = 36 + i * (18 if style != "uno" else 20)
            for x in (26, 174):
                if style == "uno":
                    d.rectangle(S(x - 7, y - 10, x + 7, y + 10), fill=black)
                    d.rectangle(S(x - 3, y - 3, x + 3, y + 3), fill=(70, 76, 90))
                else:
                    d.ellipse(S(x - 5, y - 5, x + 5, y + 5), fill=gold)
                    d.ellipse(S(x - 2, y - 2, x + 2, y + 2), fill=(30, 30, 30))
        if style == "uno":
            d.rectangle(S(80, 300, 120, 336), fill=metal, outline=(235, 240, 246), width=2 * k)
            d.rectangle(S(140, 290, 176, 334), fill=black)
            for i in range(9):
                d.rectangle(S(66, 70 + i * 14, 134, 76 + i * 14), fill=metal)
            chip = (74, 60, 126, 200)
        else:
            if style == "stm":
                for i in range(4):
                    d.rectangle(S(70 + i * 16, 14, 80 + i * 16, 30), fill=gold)
            if style == "nrf":
                d.line(S(60, 40, 60, 20, 80, 20, 80, 40, 100, 40, 100, 20, 120, 20, 120, 40, 140, 40), fill=gold, width=3 * k)
            if style == "pico":
                d.rounded_rectangle(S(56, 240, 80, 264), 3 * k, fill=(235, 235, 235))
                d.rectangle(S(80, 200, 120, 232), fill=black)
            chip = (56, 80, 144, 168)
            for i in range(7):
                o = 64 + i * 11
                d.rectangle(S(o, 72, o + 5, 176), fill=metal)
                d.rectangle(S(48, o + 24, 152, o + 29), fill=metal)
    x0, y0, x1, y1 = chip
    light = style == "pi"
    d.rounded_rectangle(S(*chip), 5 * k, fill=metal if light else black, outline=(90, 100, 120), width=2 * k)
    size = 20
    room = (y1 - y0 if style == "uno" else x1 - x0) - 12
    while font("bold", size * k).getlength(label) > room * k:
        size -= 1
    ink = (40, 50, 66) if light else (225, 230, 240)
    if style == "uno":
        tag = Image.new("RGBA", (140 * k, 40 * k), (0, 0, 0, 0))
        ImageDraw.Draw(tag).text((70 * k, 20 * k), label, font=font("bold", size * k), fill=ink, anchor="mm")
        tag = tag.rotate(90, expand=True)
        im.paste(tag, (80 * k, 60 * k), tag)
    else:
        d.text(S((x0 + x1) / 2, (y0 + y1) / 2), label, font=font("bold", size * k), fill=ink, anchor="mm")
    if style != "uno":
        d.rounded_rectangle(S(80, 300, 120, 336), 4 * k, fill=(180, 188, 200), outline=(230, 234, 240), width=2 * k)
        d.rectangle(S(88, 326, 112, 334), fill=(40, 44, 54))
    return im


@lru_cache(maxsize=64)
def board_sprite(height: int, label: str = "ESP32", dim: bool = False, style: str = "esp"):
    """Board phát triển vẽ dọc. Kiểu mặc định là ESP32, ăng ten ở trên, cổng USB ở dưới."""
    if style in _PCB:
        im = _other_board(label, style)
        if dim:
            alpha = im.getchannel("A")
            im = Image.blend(im.convert("RGB"), Image.new("RGB", im.size, BG), 0.55).convert("RGBA")
            im.putalpha(alpha)
        return im.resize((int(height * 200 / 340), height), Image.LANCZOS)
    k = 3
    im = Image.new("RGBA", (200 * k, 340 * k), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)

    def S(*v):
        return [x * k for x in v]

    gold = (214, 170, 80)
    d.rounded_rectangle(S(14, 4, 186, 326), 12 * k, fill=(24, 34, 48), outline=(90, 110, 140), width=2 * k)
    for i in range(15):
        y = 40 + i * 18
        for x in (26, 174):
            d.ellipse(S(x - 5, y - 5, x + 5, y + 5), fill=gold)
            d.ellipse(S(x - 2, y - 2, x + 2, y + 2), fill=(30, 30, 30))
    d.rounded_rectangle(S(46, 12, 154, 190), 5 * k, fill=(14, 20, 30), outline=(70, 84, 104), width=2 * k)
    zig, x, up = [(61, 52)], 61, True
    while x < 135:
        yy = 24 if up else 52
        zig += [(x, yy), (x + 13, yy)]
        x += 13
        up = not up
    d.line([(a * k, b * k) for a, b in zig], fill=gold, width=3 * k)
    d.rounded_rectangle(S(54, 66, 146, 180), 6 * k, fill=(196, 204, 214), outline=(235, 240, 246), width=2 * k)
    d.rounded_rectangle(S(60, 72, 140, 174), 4 * k, outline=(160, 170, 182), width=k)
    size = 22
    while font("bold", size * k).getlength(label) > 74 * k:
        size -= 1
    d.text(S(100, 116), label, font=font("bold", size * k), fill=(40, 50, 66), anchor="mm")
    d.line(S(74, 140, 126, 140), fill=(140, 150, 164), width=3 * k)
    d.line(S(84, 152, 116, 152), fill=(140, 150, 164), width=3 * k)
    d.rectangle(S(86, 222, 114, 250), fill=(12, 14, 20), outline=(80, 90, 110), width=k)
    d.rectangle(S(58, 214, 74, 240), fill=(50, 56, 70))
    for x in (56, 126):
        d.rounded_rectangle(S(x, 282, x + 18, 300), 3 * k, fill=(170, 176, 186))
        d.ellipse(S(x + 4, 286, x + 14, 296), fill=(40, 40, 46))
    d.rounded_rectangle(S(80, 300, 120, 336), 4 * k, fill=(180, 188, 200), outline=(230, 234, 240), width=2 * k)
    d.rectangle(S(88, 326, 112, 334), fill=(40, 44, 54))
    if dim:
        alpha = im.getchannel("A")
        im = Image.blend(im.convert("RGB"), Image.new("RGB", im.size, BG), 0.55).convert("RGBA")
        im.putalpha(alpha)
    return im.resize((int(height * 200 / 340), height), Image.LANCZOS)


def board(c: Canvas, x, y, h, t=0.0, led=None, dim=False, label=None):
    h = int(h)
    sprite = board_sprite(h, label or BOARD[0], dim, BOARD[1])
    left, top = int(x - sprite.width / 2), int(y - h / 2)
    c.im.paste(sprite, (left, top), sprite)
    k = h / 340
    if not dim:
        c.circle(left + 132 * k, top + 222 * k, max(2, 4 * k), RED)
        if led is None:
            led = 0.5 + 0.5 * math.sin(t * 5)
        c.circle(left + 132 * k, top + 240 * k, max(2, 5 * k), mix((30, 40, 60), BLUE, led))
    return (left + 14 * k, top, left + 186 * k, top + h)


def led(c: Canvas, x, y, r, level, color=AMBER):
    if level > 0.05:
        c.glow(x, y, r * 3.0, color, level)
        for i in range(7):
            a = math.pi + i * math.pi / 6
            r0, r1 = r * 1.35, r * (1.5 + 0.45 * level)
            c.line(((x + r0 * math.cos(a), y + r0 * math.sin(a)), (x + r1 * math.cos(a), y + r1 * math.sin(a))), mix(BG, color, level), max(3, r / 8))
    body = mix((70, 78, 100), color, level)
    c.line(((x - r * 0.4, y + r), (x - r * 0.4, y + r * 2.0)), (150, 160, 180), max(3, r / 7))
    c.line(((x + r * 0.4, y + r), (x + r * 0.4, y + r * 1.8)), (150, 160, 180), max(3, r / 7))
    c.circle(x, y, r, body)
    c.d.rectangle((x - r, y, x + r, y + r * 0.9), fill=body)
    c.box((x - r * 1.2, y + r * 0.8, x + r * 1.2, y + r * 1.15), 4, mix(body, INK, 0.25))
    c.circle(x - r * 0.35, y - r * 0.3, r * 0.22, mix(body, WHITE, 0.6))


def push(c: Canvas, x, y, r, down, color=RED):
    c.box((x - r * 1.3, y - r * 1.3, x + r * 1.3, y + r * 1.3), r * 0.3, (40, 48, 70), (110, 124, 156), 3)
    if down:
        c.circle(x, y, r * 0.85, mix(color, INK, 0.3), WHITE, 3)
    else:
        c.circle(x, y + r * 0.12, r, mix(color, INK, 0.5))
        c.circle(x, y - r * 0.05, r * 0.92, color)


def phone(c: Canvas, x, y, h, color=BLUE):
    w = h * 0.6
    c.box((x - w / 2, y - h / 2, x + w / 2, y + h / 2), h * 0.09, DARK, color, max(3, int(h / 60)))
    c.box((x - w * 0.15, y - h * 0.46, x + w * 0.15, y - h * 0.43), 4, LINE)
    return (x - w / 2 + h * 0.05, y - h * 0.39, x + w / 2 - h * 0.05, y + h * 0.43)


# ---------------------------------------------------------------- đồng bộ với lời đọc

def norm(word: str) -> str:
    return re.sub(r"[^\w\-]", "", word.lower())


def find_cue(key: str, spoken: list[str], start: int = 0):
    key_words = [norm(w) for w in key.split()]
    for i in range(start, len(spoken) - len(key_words) + 1):
        if spoken[i:i + len(key_words)] == key_words:
            return i
    return None


def cue_times(items: list[dict], words, duration: float) -> list[float]:
    """Thời điểm mỗi mục xuất hiện, bám theo cụm `at` trong lời đọc."""
    n = len(items)
    spoken = [norm(w[2]) for w in words]
    found: list[float | None] = []
    cursor = 0
    for item in items:
        i = find_cue(item["at"], spoken, cursor) if item.get("at") else None
        if i is None:
            found.append(None)
        else:
            found.append(max(0.0, words[i][0] - 0.1))
            cursor = i + 1
    if any(v is None for v in found[1:]):
        # Lời tóm tắt của Short không chứa đủ cụm gốc: chia đều theo nhịp.
        found = [max(0.5, duration * 0.75) * i / n for i in range(n)]
    if found:
        found[0] = 0.0
    return found


def active(times, t):
    idx = 0
    for i, v in enumerate(times):
        if t >= v:
            idx = i
    return idx


def _split(b, frac=0.5, vertical=False, gap=24):
    x0, y0, x1, y1 = b
    if vertical:
        m = y0 + (y1 - y0) * frac
        return (x0, y0, x1, m - gap / 2), (x0, m + gap / 2, x1, y1)
    m = x0 + (x1 - x0) * frac
    return (x0, y0, m - gap / 2, y1), (m + gap / 2, y0, x1, y1)


def _mid(b):
    return (b[0] + b[2]) / 2, (b[1] + b[3]) / 2


def _inset(b, m):
    return (b[0] + m, b[1] + m, b[2] - m, b[3] - m)


def _geom(b):
    return b[0], b[1], b[2], b[3], b[2] - b[0], b[3] - b[1]


def _tall(b):
    return (b[3] - b[1]) > (b[2] - b[0]) * 0.7


# ---------------------------------------------------------------- các cảnh chung

def scene_hub(c: Canvas, b, sc, t, dur, words):
    items = sc["items"]
    times = cue_times(items, words, dur)
    cur = active(times, t)
    x0, y0, x1, y1, W, H = _geom(b)
    cx, cy = _mid(b)
    s, n = c.s, len(items)
    if _tall(b):
        bh = H * 0.42
        cw, ch = W * 0.485, H * 0.22
        L_, R_, T_, B_ = x0 + cw / 2, x1 - cw / 2, y0 + ch / 2 + 4, y1 - ch / 2 - 4
        slots = [(L_, T_), (R_, T_), (L_, B_), (R_, B_)]
        if n == 3:
            slots[2] = (cx, B_)
    else:
        bh = H * 0.78
        cw, ch = W * 0.34, 150
        L_, R_, T_, B_ = x0 + cw / 2 + 6, x1 - cw / 2 - 6, y0 + H * 0.25, y0 + H * 0.75
        slots = [(L_, T_), (R_, T_), (L_, B_), (R_, B_)]
        if n == 3:
            slots = [(L_, T_), (R_, cy), (L_, B_)]
    c.glow(cx, cy, bh * 0.7, TEAL, 0.6)
    c.waves(cx, cy, bh * 0.36, bh * 0.6, t, TEAL, width=3)
    for i, (item, p) in enumerate(zip(items, slots)):
        if i <= cur:
            c.flow((cx, cy), p, t + i * 0.3, color_of(item, i), 2, 0.7, 5)
        else:
            c.dashed((cx, cy), p, LINE, 3, 10, t * 20)
    board(c, cx, cy, bh, t, label=sc.get("chip"))
    for i, (item, (sx, sy)) in enumerate(zip(items, slots)):
        col = color_of(item, i)
        shown, hot = i <= cur, i == cur
        k = ease((t - times[i]) / 0.35) if shown else 1
        box = _inset((sx - cw / 2, sy - ch / 2, sx + cw / 2, sy + ch / 2), (1 - k) * 12)
        c.box(box, 22, mix(PANEL, col, 0.16 if hot else 0.06) if shown else mix(BG, PANEL, 0.8),
              col if hot else (mix(PANEL, col, 0.5) if shown else LINE), 4 if hot else 2)
        c.icon(item["icon"], box[0] + ch * 0.42, sy, ch * 0.5, col if shown else LINE)
        tx = box[0] + ch * 0.78
        tw = box[2] - tx - 14
        note = item.get("note")
        c.text((tx, sy - (ch * 0.14 if note else 0)), item["label"], 30 * s, WHITE if shown else LINE, anchor="lm", width=tw, rows=1 if note else 2)
        if note and shown:
            c.text((tx, sy + ch * 0.17), note, 22 * s, col if hot else MUTED, "semi", "lm", tw)


def scene_cards(c: Canvas, b, sc, t, dur, words):
    items = sc["items"]
    times = cue_times(items, words, dur)
    cur = active(times, t)
    x0, y0, x1, y1, W, H = _geom(_inset(b, 4))
    n, s = len(items), c.s
    cols = (1 if n == 2 else 2) if _tall(b) else n
    rows = math.ceil(n / cols)
    gap = 22
    cw, ch = (W - gap * (cols - 1)) / cols, (H - gap * (rows - 1)) / rows
    for i, item in enumerate(items):
        r, q = divmod(i, cols)
        off = (cols - min(cols, n - r * cols)) * (cw + gap) / 2
        bx, by = x0 + off + q * (cw + gap), y0 + r * (ch + gap)
        col = color_of(item, i)
        shown, hot = i <= cur, i == cur
        lift = (1 - (ease((t - times[i]) / 0.4) if shown else 0)) * 14
        box = (bx, by + lift, bx + cw, by + ch - 14 + lift)
        mx, hh = bx + cw / 2, box[3] - box[1]
        c.box(box, 26, mix(PANEL, col, 0.14 if hot else 0.04) if shown else mix(BG, PANEL, 0.7),
              col if hot else (mix(PANEL, col, 0.45) if shown else LINE), 4 if hot else 2)
        ir = min(cw * 0.27, hh * 0.21)
        iy = box[1] + hh * 0.34
        if hot:
            c.glow(mx, iy, ir * 1.7, col, 0.7)
            c.spinner(mx, iy, ir + 10, t, col)
        c.circle(mx, iy, ir, mix(PANEL, col, 0.22) if shown else PANEL2)
        c.icon(item["icon"], mx, iy + (math.sin(t * 4) * 5 if hot else 0), ir * 1.25, col if shown else LINE)
        c.text((mx, box[1] + hh * 0.71), item["label"], 30 * s, WHITE if shown else LINE, width=cw - 30, rows=2, gap=1.15)
        if item.get("note") and shown:
            c.text((mx, box[1] + hh * 0.89), item["note"], 22 * s, col if hot else MUTED, "semi", width=cw - 30)


def scene_flow(c: Canvas, b, sc, t, dur, words):
    items = sc["items"]
    times = cue_times(items, words, dur)
    cur = active(times, t)
    tall = _tall(b)
    x0, y0, x1, y1, W, H = _geom(b)
    n, s = len(items), c.s
    if sc.get("note"):
        y1 -= 66 * s
        H = y1 - y0
        c.pill((x0 + x1) / 2, y1 + 34 * s, sc["note"], 24 * s, AMBER, width=W - 20)
    if tall:
        step = H / n
        pts = [(x0 + W * 0.16, y0 + step * (i + 0.5)) for i in range(n)]
        r = min(step * 0.36, 90)
    else:
        step = W / n
        pts = [(x0 + step * (i + 0.5), y0 + H * 0.38) for i in range(n)]
        r = min(step * 0.30, H * 0.25)
    for i in range(n - 1):
        col = color_of(items[i], i)
        if i < cur:
            c.flow(pts[i], pts[i + 1], t, col, 2, 1.0, 6)
        else:
            c.dashed(pts[i], pts[i + 1], col if i == cur else LINE, 4, 12, t * 40)
    for i, (item, (px, py)) in enumerate(zip(items, pts)):
        col = color_of(item, i)
        shown, hot = i <= cur, i == cur
        if hot:
            c.glow(px, py, r * 1.7, col, 0.8)
            c.spinner(px, py, r + 11, t, col)
        c.circle(px, py, r, mix(PANEL, col, 0.25 if hot else 0.1) if shown else PANEL, col if shown else LINE, 5 if hot else 3)
        c.icon(item["icon"], px, py, r * 1.15, col if shown else LINE)
        tc, nc = (WHITE, col) if shown else (MUTED, MUTED)
        note = item.get("note")
        if tall:
            tx = px + r + 40
            c.text((tx, py - (22 * s if note else 0)), item["label"], 32 * s, tc, anchor="lm", width=x1 - tx - 10)
            if note:
                c.text((tx, py + 26 * s), note, 24 * s, nc, "semi", "lm", x1 - tx - 10)
        else:
            c.text((px, py + r + 48), item["label"], 28, tc, width=step - 16)
            if note:
                c.text((px, py + r + 72), note, 22, nc, "semi", "ma", step - 20, 2)


def scene_steps(c: Canvas, b, sc, t, dur, words):
    items = sc["items"]
    times = cue_times(items, words, dur)
    cur = active(times, t)
    s, tall, n = c.s, _tall(b), len(items)
    side, main = _split(b, 0.28 if tall else 0.34, tall)
    col = color_of(items[cur], cur)
    c.box(side, 26, mix(PANEL, col, 0.10), mix(PANEL, col, 0.6), 3)
    mx, my = _mid(side)
    sw, sh = side[2] - side[0], side[3] - side[1]
    if tall:
        ix, iy, r = side[0] + sh * 0.55, my, sh * 0.28
        tx = side[0] + sh * 1.1
        c.text((tx, my - 30), f"Bước {cur + 1}/{n}", 26 * s, col, anchor="lm")
        c.text((tx, my + 26), items[cur]["label"], 30 * s, WHITE, anchor="lm", width=side[2] - tx - 20)
    else:
        ix, iy, r = mx, my - 60, min(sw, sh) * 0.22
        c.text((mx, my + r + 10), f"Bước {cur + 1}/{n}", 26, col)
        c.text((mx, my + r + 36), items[cur]["label"], 30, WHITE, anchor="ma", width=sw - 40, rows=2)
    c.circle(ix, iy, r * 1.25, None, LINE, 8)
    frac = (cur + ease((t - times[cur]) / 0.5)) / n
    c.arc(ix, iy, r * 1.25, -90, -90 + 360 * frac, col, 8)
    c.circle(ix + (r * 1.25 - 4) * math.cos(t * 3), iy + (r * 1.25 - 4) * math.sin(t * 3), 9, WHITE)
    c.icon(items[cur]["icon"], ix, iy, r * 1.4, col)
    gap = 14
    rh = min(110 * s, ((main[3] - main[1]) - gap * (n - 1)) / n)
    top = (main[1] + main[3]) / 2 - (rh * n + gap * (n - 1)) / 2
    for i, item in enumerate(items):
        ic = color_of(item, i)
        y = top + i * (rh + gap)
        hot = i == cur
        slide = (1 - ease((t - times[i]) / 0.3)) * 20 if hot else 0
        box = (main[0] + slide, y, main[2], y + rh)
        c.box(box, 18, mix(PANEL, ic, 0.18) if hot else PANEL, ic if hot else LINE, 3 if hot else 2)
        nx = box[0] + rh * 0.5
        if i < cur:
            c.icon("check", nx, y + rh / 2, rh * 0.6, GREEN)
        else:
            c.circle(nx, y + rh / 2, rh * 0.26, ic if hot else PANEL2)
            c.text((nx, y + rh / 2), str(i + 1), rh * 0.3, INK if hot else MUTED)
        tx = box[0] + rh
        tw = box[2] - tx - 16
        note = item.get("note")
        c.text((tx, y + rh * (0.34 if note else 0.5)), item["label"], min(28 * s, rh * 0.32), WHITE if i <= cur else MUTED, anchor="lm", width=tw)
        if note:
            c.text((tx, y + rh * 0.70), note, min(22 * s, rh * 0.25), ic if hot else MUTED, "semi", "lm", tw)


def scene_compare(c: Canvas, b, sc, t, dur, words):
    items = sc["items"]
    times = cue_times(items, words, dur)
    cur = active(times, t)
    tall, s = _tall(b), c.s
    for i, (item, box) in enumerate(zip(items, _split(b, 0.5, tall, 60))):
        col = color_of(item, i)
        hot = i == cur
        c.box(box, 26, mix(PANEL, col, 0.14 if hot else 0.04), col if hot else LINE, 4 if hot else 2)
        mx, my = _mid(box)
        w, h = box[2] - box[0], box[3] - box[1]
        if tall:
            ix, iy, r = box[0] + h * 0.42, my, h * 0.22
            tx = box[0] + h * 0.82
            tw = box[2] - tx - 24
            c.text((tx, my - 14), item["label"], 34 * s, col, anchor="lb", width=tw)
            c.text((tx, my), item.get("note", ""), 26 * s, WHITE, "semi", "la", tw, 3)
        else:
            ix, iy, r = mx, box[1] + h * 0.32, h * 0.16
            c.text((mx, box[1] + h * 0.64), item["label"], 36, col, width=w - 40)
            c.text((mx, box[1] + h * 0.72), item.get("note", ""), 26, WHITE, "semi", "ma", w - 60, 3)
        if hot:
            c.glow(ix, iy, r * 1.9, col, 0.8)
            c.spinner(ix, iy, r * 1.3, t, col)
        c.icon(item["icon"], ix, iy, r * 1.7, col if i <= cur else MUTED)
    mx, my = _mid(b)
    c.circle(mx, my, 38 * s, BG, WHITE, 3)
    c.text((mx, my), "VS", 26 * s, WHITE)


def scene_outro(c: Canvas, b, sc, t, dur, words):
    x0, y0, x1, y1, W, H = _geom(b)
    if sc.get("next"):
        c.box(_inset(b, 8), 32, PANEL, AMBER, 4)
        mx, py = (x0 + x1) / 2, y0 + H * 0.25
        c.waves(mx, py, 80, 150, t, RED, width=5)
        c.icon("play", mx, py, 180, RED)
        c.text((mx, y0 + H * 0.52), "XEM BẢN ĐẦY ĐỦ", 42, AMBER)
        c.text((mx, y0 + H * 0.70), sc["next"], 56, WHITE, width=W - 100, rows=3, gap=1.2)
        c.text((mx, y0 + H * 0.91), "Kênh Hiếu IoT", 36, TEAL)
        return
    left, right = _split(b, 0.56)
    items = sc["items"]
    lh = H / len(items)
    for i, item in enumerate(items):
        on = t >= i * 0.5
        y = y0 + lh * (i + 0.5)
        c.box((x0, y - lh / 2 + 8, left[2], y + lh / 2 - 8), 18, PANEL, mix(PANEL, GREEN, 0.5) if on else LINE)
        c.icon("check", x0 + 50, y, 56, GREEN if on else LINE)
        c.text((x0 + 100, y), item, 30, WHITE if on else MUTED, anchor="lm", width=left[2] - x0 - 120)
    mx, my = _mid(right)
    rw = right[2] - right[0]
    c.glow(mx, my, 220, RED, 0.5)
    c.icon("bell", mx + math.sin(t * 10) * 4, my - 110, 120, AMBER)
    p = 6 * math.sin(t * 5)
    bw = min(rw - 60, 360)
    c.box((mx - bw / 2 - p, my - 10 - p, mx + bw / 2 + p, my + 80 + p), 45, (230, 50, 60))
    c.text((mx, my + 35), "ĐĂNG KÝ", 40, WHITE)
    c.text((mx, my + 130), sc.get("cta", "để xem bài tiếp theo"), 26, MUTED, "semi", width=rw - 30)


# ---------------------------------------------------------------- code

_KW = {"from", "import", "def", "True", "False", "in", "struct", "static", "void", "int", "bool", "if", "else", "while", "for", "return", "const", "char", "true", "false", "volatile", "uint8_t", "uint32_t"}
_TOKEN = re.compile(r'(//.*|"[^"]*"|#\w+|\b0x[0-9a-fA-F]+\b|\b\d+\b|\b(?:' + "|".join(sorted(_KW)) + r')\b|\b[A-Za-z_]\w*(?=\s*\()|\b[A-Z][A-Z0-9_]{2,}\b)')


def _tok_color(tok):
    if tok.startswith("//"):
        return (120, 140, 175)
    if tok.startswith('"'):
        return GREEN
    if tok.startswith("#"):
        return PINK
    if tok[0].isdigit():
        return ORANGE
    if tok in _KW:
        return PURPLE
    return AMBER if tok.isupper() else BLUE


@lru_cache(maxsize=512)
def _pieces(line):
    out, pos = [], 0
    for m in _TOKEN.finditer(line):
        if m.start() > pos:
            out.append((pos, line[pos:m.start()], WHITE))
        out.append((m.start(), m.group(), _tok_color(m.group())))
        pos = m.end()
    if pos < len(line):
        out.append((pos, line[pos:], WHITE))
    return out


def editor(c: Canvas, b, lines, hot, t, name="sketch.ino"):
    x0, y0, x1, y1, W, H = _geom(b)
    c.box(b, 20, DARK, LINE, 2)
    bar = 44 * min(c.s, 1.2)
    c.box((x0 + 2, y0 + 2, x1 - 2, y0 + bar), 18, PANEL2)
    c.d.rectangle((x0 + 2, y0 + bar - 18, x1 - 2, y0 + bar), fill=PANEL2)
    for i, col in enumerate((RED, AMBER, GREEN)):
        c.circle(x0 + 26 + i * 24, y0 + bar / 2, 7, col)
    c.text(((x0 + x1) / 2, y0 + bar / 2), name, 19 * c.s, MUTED, "mono")
    avail = H - bar - 24
    longest = max(len(line) for line in lines) + 3
    size = int(min(30 * c.s, avail / len(lines) / 1.45, (W - 44) / (longest * 0.6)))
    face = font("mono", size)
    cw = face.getlength("M")
    step = min(size * 1.75, avail / len(lines))
    top = y0 + bar + 12 + (avail - step * len(lines)) / 2
    for i, line in enumerate(lines):
        y = top + step * (i + 0.5)
        on = i in hot
        if on:
            c.box((x0 + 8, y - step / 2, x1 - 8, y + step / 2), 8, (48, 58, 96))
            c.box((x0 + 8, y - step / 2, x0 + 15, y + step / 2), 3, mix(AMBER, WHITE, 0.5 + 0.5 * math.sin(t * 6)))
        c.d.text((x0 + 24, y), f"{i + 1:>2}", font=face, fill=AMBER if on else (80, 96, 130), anchor="lm")
        x = x0 + 24 + cw * 3
        for pos, piece, col in _pieces(line):
            c.d.text((x + cw * pos, y), piece, font=face, fill=col if on or not hot else mix(col, DARK, 0.4), anchor="lm")
        if c.layout is not None and line.strip():
            c.layout.add("code", line, size, (x0 + 24, y - size / 2, x + cw * len(line), y + size / 2))


def _current(sc, t, dur, words):
    steps = sc["steps"]
    times = cue_times(steps, words, dur)
    cur = active(times, t)
    end = times[cur + 1] if cur + 1 < len(times) else dur
    return steps[cur], t - times[cur], max(0.5, end - times[cur])


def scene_code(c: Canvas, b, sc, t, dur, words):
    st, lt, span = _current(sc, t, dur, words)
    lines = sc["code"]
    if _tall(b):
        left, right = _split(b, clamp(0.14 + 0.07 * len(lines), 0.26, 0.46), True, 20)
    else:
        left, right = _split(b, sc.get("split", clamp(0.40 + 0.005 * max(map(len, lines)), 0.5, 0.58)), False, 22)
    editor(c, left, lines, st.get("hl", []), t, sc.get("file", "sketch.ino"))
    c.box(right, 20, PANEL, LINE, 2)
    _demo(c, _inset(right, 14), st, lt, span, t)


def scene_demo(c: Canvas, b, sc, t, dur, words):
    st, lt, span = _current(sc, t, dur, words)
    c.box(b, 24, PANEL, LINE, 2)
    inner = _inset(b, 18)
    w, h = inner[2] - inner[0], inner[3] - inner[1]
    if w > h * 1.9:  # Giữ tỉ lệ mô phỏng gọn ở giữa khi khung quá rộng.
        m = (w - h * 1.9) / 2
        inner = (inner[0] + m, inner[1], inner[2] - m, inner[3])
    _demo(c, inner, st, lt, span, t)


def _demo(c, b, st, lt, dur, t):
    x0, y0, x1, y1, W, H = _geom(b)
    u = clamp(min(W / 540, H / 420), 0.75, 1.6)
    if st.get("say"):
        c.pill((x0 + x1) / 2, y1 - 23 * u, st["say"], 23 * u, COLORS.get(st.get("color", ""), AMBER), width=W)
        y1 -= 58 * u
    DEMOS[st["demo"]](c, (x0, y0, x1, y1), st.get("mode", ""), lt, dur, t, u, st)


# ---------------------------------------------------------------- mô phỏng chức năng

def _trace(c, b, fn, head, color=TEAL, label=None, u=1.0, marks=()):
    """Vẽ dạng sóng tới vị trí `head`. Trả về hàm đổi (k, v) sang tọa độ."""
    x0, y0, x1, y1, W, H = _geom(b)
    c.box(b, 12, DARK)
    pad = 14 * u
    top = y0 + (34 * u if label else pad)
    if label:
        c.text((x0 + pad, y0 + 18 * u), label, 17 * u, MUTED, "semi", "lm", W - 2 * pad)
    lo, hi = y1 - pad, top + 4

    def at(k, v):
        return x0 + pad + (W - 2 * pad) * k, lo - (lo - hi) * v

    pts, prev = [], None
    for i in range(161):
        k = i / 160
        if k > head:
            break
        v = fn(k)
        if prev is not None and abs(v - prev) > 0.3:
            pts.append(at(k, prev))
        pts.append(at(k, v))
        prev = v
    if len(pts) > 1:
        c.line(pts, color, 4)
        c.circle(*pts[-1], 7, WHITE)
    for k, v, col in marks:
        if k <= head:
            c.circle(*at(k, v), 10 * u, col, WHITE, 2)
    return at


def _readout(c, x, y, w, h, label, value, col, u):
    c.box((x - w / 2, y - h / 2, x + w / 2, y + h / 2), 14, DARK, col, 3)
    c.text((x, y - h * 0.24), label, min(19 * u, h * 0.24), MUTED, "semi", width=w - 16)
    c.text((x, y + h * 0.15), value, min(34 * u, h * 0.38), col, width=w - 16)


def demo_led(c, b, mode, lt, dur, t, u, st):
    x0, y0, x1, y1, W, H = _geom(b)
    bx, lx, cy = x0 + W * 0.24, x0 + W * 0.74, y0 + H * 0.5
    if mode == "blink":
        half = st.get("half", 0.5)
        on = 1.0 if (lt % (2 * half)) < half else 0.0
        state = "HIGH" if on else "LOW"
    elif mode == "on":
        on, state = 1.0, "HIGH"
    elif mode == "off":
        on, state = 0.0, "LOW"
    elif mode == "setup":
        on, state = 0.0, st.get("state", "OUTPUT")
    elif mode == "dim":
        on = 0.15 + 0.7 * (0.5 - 0.5 * math.cos(lt * 2.2))
        state = f"value = {int(on * 255)}"
    else:
        raise KeyError(mode)
    bb = board(c, bx, cy, min(H * 0.86, W * 0.62), t, led=on)
    r = min(W, H) * (0.085 if mode == "dim" else 0.1)
    ly = y0 + H * (0.30 if mode == "dim" else 0.40)
    wy = ly + r * 2.0
    a, z = (bb[2], wy), (lx - r * 0.4, wy)
    if on > 0.05 or mode == "setup":
        c.flow(a, z, t, AMBER if on else BLUE, 3, 1.2, 5)
    else:
        c.line((a, z), LINE, 5)
    led(c, lx, ly, r, on)
    if mode == "dim":
        _trace(c, (x0 + W * 0.48, y1 - H * 0.2, x1, y1), lambda k: 1.0 if ((k * 4 + lt) % 1) < on else 0.0, 1, TEAL, None, u * 0.6)
        c.text((lx, y1 - H * 0.2 - 20 * u), st.get("state", state), 22 * u, AMBER, "monob", width=W * 0.5)
    else:
        c.pill(lx, y1 - 26 * u, state, 24 * u, AMBER if on else BLUE, kind="monob", width=W * 0.48)


def demo_button(c, b, mode, lt, dur, t, u, st):
    x0, y0, x1, y1, W, H = _geom(b)
    if mode == "idle":
        down = False
    elif mode == "press":
        down = lt > 0.3
    elif mode == "loop":
        down = (lt % 2.4) > 1.0
    elif mode == "motion":
        down = (lt % 3.0) > 1.0
    else:
        raise KeyError(mode)
    rh = 80 * u
    area = H - rh - 10
    cy = y0 + area * 0.45
    px, bx, lx = x0 + W * 0.13, x0 + W * 0.5, x0 + W * 0.86
    r = min(W * 0.07, area * 0.15)
    bh = min(area * 0.95, W * 0.5)
    half = bh * 86 / 340
    if down:
        c.flow((px, cy), (bx - half, cy), t, TEAL, 2, 1.4, 5)
        c.flow((bx + half, cy), (lx, cy), t, AMBER, 2, 1.4, 5)
    else:
        c.line(((px, cy), (lx, cy)), LINE, 5)
    board(c, bx, y0 + area / 2, bh, t, led=1.0 if down else 0.0)
    if mode == "motion":
        c.circle(px, cy, r * 1.3, PANEL2, TEAL if down else LINE, 3)
        c.icon("eye", px, cy, r * 1.8, TEAL if down else MUTED)
        names = ("Có người", "Yên tĩnh")
    else:
        push(c, px, cy, r, down)
        names = ("Nhấn", "Thả")
    led(c, lx, cy - r * 0.5, r, 1.0 if down else 0.0)
    c.text((px, cy + r * 1.3 + 18 * u), names[0] if down else names[1], 22 * u, WHITE, width=W * 0.26)
    w = W * 0.47
    values = st.get("values", ("LOW", "HIGH"))
    _readout(c, x0 + w / 2, y1 - rh / 2, w, rh, st.get("fn", "digitalRead"), values[0] if down else values[1], TEAL if down else BLUE, u)
    _readout(c, x1 - w / 2, y1 - rh / 2, w, rh, "Đèn LED", "SÁNG" if down else "TẮT", AMBER if down else MUTED, u)


def demo_adc(c, b, mode, lt, dur, t, u, st):
    x0, y0, x1, y1, W, H = _geom(b)

    def f(k):
        return 0.5 + 0.38 * math.sin(k * 2 * math.pi)

    head = (lt * 0.25) % 1.0
    _trace(c, (x0, y0, x1, y0 + H * 0.48), f, head, TEAL, st.get("trace", "Điện áp từ cảm biến (minh họa)"), u)
    cy, h = y0 + H * 0.76, min(100 * u, H * 0.4)
    c.icon(st.get("src", "thermo"), x0 + W * 0.09, cy, min(H * 0.4, W * 0.18), ORANGE)
    c.flow((x0 + W * 0.18, cy), (x0 + W * 0.34, cy), t, TEAL, 2, 1.2)
    c.flow((x0 + W * 0.58, cy), (x0 + W * 0.7, cy), t, AMBER, 1, 1.5)
    _readout(c, x0 + W * 0.46, cy, W * 0.25, h, "ADC", st.get("bits", "12 bit"), BLUE, u)
    value = st.get("value") or str(int(f(head) * st.get("top", 4095)))
    _readout(c, x0 + W * 0.845, cy, W * 0.31, h, st.get("fn", "analogRead"), value, AMBER, u)


def demo_sleep(c, b, mode, lt, dur, t, u, st):
    x0, y0, x1, y1, W, H = _geom(b)
    period = 4.0
    awake = (lt % period) / period > 0.7
    cy, bx, rx = y0 + H * 0.36, x0 + W * 0.27, x0 + W * 0.7
    if awake:
        c.glow(bx, cy, H * 0.38, TEAL, 0.8)
    board(c, bx, cy, min(H * 0.68, W * 0.6), t, dim=not awake)
    if awake:
        c.waves(rx, cy - 10 * u, 40 * u, 90 * u, t, TEAL, 200, 340)
        c.icon(st.get("wake", "wifi"), rx, cy - 20 * u, 110 * u, TEAL)
        c.text((rx, cy + 62 * u), "Thức dậy làm việc", 26 * u, TEAL, width=W * 0.55)
    else:
        c.icon("moon", rx, cy - 20 * u, 110 * u, PURPLE)
        for i in range(3):
            k = (lt * 0.6 + i / 3) % 1
            c.d.text((rx + 50 * u + k * 40 * u, cy - 20 * u - k * 50 * u), "z", font=font("bold", int((20 + 14 * k) * u)), fill=mix(PURPLE, PANEL, k), anchor="mm")
        c.text((rx, cy + 62 * u), "Đang ngủ", 26 * u, PURPLE)
    _trace(c, (x0, y0 + H * 0.76, x1, y1), lambda k: 1.0 if (k * 3) % 1 > 0.7 else 0.0, (lt % (period * 3)) / (period * 3), TEAL, None, u * 0.8)


def demo_link(c, b, mode, lt, dur, t, u, st):
    x0, y0, x1, y1, W, H = _geom(b)
    col = COLORS.get(st.get("tone", "teal"))
    area = H - 44 * u
    cy = y0 + area / 2
    bx, dx = x0 + W * 0.2, x0 + W * 0.8
    size = min(area * 0.62, W * 0.28)
    bb = board(c, bx, cy, min(area * 0.95, W * 0.55), t)
    a, z = (bb[2] + 10, cy), (dx - size * 0.62, cy)
    if mode == "out":
        c.flow(a, z, t, col, 3, 0.9, 5)
    elif mode == "in":
        c.flow(z, a, t, col, 3, 0.9, 5)
    elif mode == "both":
        c.flow((a[0], cy - 14), (z[0], cy - 14), t, col, 2, 0.9, 4)
        c.flow((z[0], cy + 14), (a[0], cy + 14), t, AMBER, 2, 0.9, 4)
    elif mode == "wait":
        c.dashed(a, z, AMBER, 5, 12, t * 60)
    elif mode == "cut":
        c.dashed(a, z, LINE, 4, 10, 0)
        c.icon("cross", (a[0] + z[0]) / 2, cy, 56 * u, RED)
    else:
        raise KeyError(mode)
    c.glow(dx, cy, size * 0.85, col, 0.5 + 0.3 * math.sin(t * 4))
    c.circle(dx, cy, size * 0.6, mix(PANEL, col, 0.2), col, 3)
    c.icon(st["icon"], dx, cy, size * 0.75, col)
    c.text((dx, y1 - 18 * u), st.get("label", ""), 24 * u, WHITE, width=W * 0.4)
    c.text((bx, y1 - 18 * u), st.get("name", BOARD[0]), 24 * u, WHITE, width=W * 0.4)


def demo_serial(c, b, mode, lt, dur, t, u, st):
    x0, y0, x1, y1, W, H = _geom(b)
    c.box(b, 14, (8, 12, 22), LINE)
    c.text((x0 + 18, y0 + 26 * u), st.get("head", "Serial Monitor"), 20 * u, TEAL, "monob", "lm")
    c.line(((x0, y0 + 50 * u), (x1, y0 + 50 * u)), LINE, 2)
    lines = st["out"]
    size = int(min(26 * u, (W - 40) / (max(len(s) for s in lines) * 0.6 + 1), (H - 80 * u) / ((len(lines) + 1) * 1.7)))
    shown = min(len(lines), 1 + int(lt / max(0.4, min(1.0, dur / (len(lines) + 1)))))
    y = y0 + 80 * u
    for s in lines[:shown]:
        c.text((x0 + 18, y), s, size, GREEN, "mono", "lm")
        y += size * 1.7
    if int(t * 2.5) % 2 == 0:
        c.d.rectangle((x0 + 18, y - size / 2, x0 + 18 + size * 0.6, y + size / 2), fill=GREEN)


def demo_ap(c, b, mode, lt, dur, t, u, st):
    x0, y0, x1, y1, W, H = _geom(b)
    if mode in ("start", "fail", "ip", "web"):
        bh = min(H * 0.7, W * 0.46)
        bx, cy, px = x0 + W * 0.2, y0 + H * 0.58, x0 + W * 0.74
        ph = min(H * 0.98, W * 0.82)
        live = mode != "fail" and not (mode == "start" and lt < 0.5)
        if live:
            wy = cy - bh * 0.42
            c.waves(bx, wy, 16 * u, max(40, min(90 * u, wy - y0 + 10)), t, TEAL, 215, 325, 3, 5)
        on = mode == "web" and lt > 0.4 and (lt - 0.4) % 4.0 < 2.0
        bb = board(c, bx, cy, bh, t, led=(1.0 if on else 0.0) if mode == "web" else None)
        scr = phone(c, px, y0 + H / 2, ph, RED if mode == "fail" else BLUE)
        sw, sh, top = scr[2] - scr[0], scr[3] - scr[1], scr[1]
        fs = clamp(ph / 13, 14, 32)
        a, z = (scr[0] - ph * 0.05 - 8, cy + bh * 0.25), (bb[2] + 8, cy + bh * 0.25)
        if mode in ("start", "fail"):
            c.text((px, top + sh * 0.08), "Wi-Fi", fs * 1.2, WHITE)
            row = (scr[0], top + sh * 0.22, scr[2], top + sh * 0.42)
            if live:
                c.box(row, 10, mix(DARK, TEAL, 0.3), TEAL)
                c.text(_mid(row), st.get("ssid", "yourAP"), fs, WHITE, width=sw - 10)
                c.icon("check", px, top + sh * 0.64, sw * 0.45, GREEN)
                c.text((px, top + sh * 0.88), "true", fs, GREEN, "monob")
                c.flow(z, a, t, TEAL, 2, 1.0)
            elif mode == "fail":
                c.text(_mid(row), "Không thấy mạng", fs * 0.85, MUTED, width=sw - 8)
                c.icon("cross", px, top + sh * 0.64, sw * 0.45, RED)
                c.text((px, top + sh * 0.88), "false", fs, RED, "monob")
                c.dashed(z, a, RED, 4, 10, t * 30)
            else:
                c.text(_mid(row), "Đang tìm", fs * 0.85, MUTED, width=sw - 8)
        elif mode == "ip":
            addr = st.get("addr", "192.168.4.1")
            c.text((px, top + sh * 0.1), "Trình duyệt", fs * 0.9, MUTED, width=sw)
            n = max(1, int(clamp(lt / 1.2) * len(addr)))
            c.box((scr[0], top + sh * 0.22, scr[2], top + sh * 0.38), 10, PANEL2, AMBER)
            c.text((px, top + sh * 0.30), addr[:n], fs, AMBER, "monob", width=sw - 8)
            c.icon("globe", px, top + sh * 0.66, sw * 0.6, BLUE)
            c.flow(a, z, t, AMBER, 2, 1.0)
        else:
            c.text((px, top + sh * 0.08), "192.168.4.1", fs * 0.85, MUTED, "mono", width=sw)
            for j, (lab, col, hit) in enumerate((("BẬT /H", GREEN, on), ("TẮT /L", RED, not on and lt > 0.4))):
                yy = top + sh * (0.38 + j * 0.34)
                c.box((scr[0] + 4, yy - sh * 0.12, scr[2] - 4, yy + sh * 0.12), 12, col if hit else PANEL2)
                c.text((px, yy), lab, fs, INK if hit else WHITE, width=sw - 16)
            c.flow(a, z, t, GREEN if on else RED, 2, 1.2)
            led(c, (a[0] + z[0]) / 2, cy - bh * 0.18, min(20 * u, (a[0] - z[0]) * 0.16), 1.0 if on else 0.0)
        return
    if mode in ("count", "stop", "limit"):
        area = H - 50 * u
        cx, cy = x0 + W * 0.5, y0 + area / 2
        r = min(40 * u, area * 0.18)
        spots = [(x0 + W * 0.13, y0 + area * 0.24), (x1 - W * 0.13, y0 + area * 0.24), (x0 + W * 0.13, y0 + area * 0.76), (x1 - W * 0.13, y0 + area * 0.76)]
        if mode == "limit":
            n, live = 4, True
        elif mode == "count":
            n, live = min(4, 1 + int(lt / max(0.5, min(1.2, dur / 5)))), True
        else:
            spots = spots[:3]
            live = lt < 0.8
            n = 3 if live else 0
        if live:
            c.waves(cx, cy, 50 * u, area * 0.5, t, TEAL, width=3)
        for i, p in enumerate(spots):
            if i < n:
                c.flow(p, (cx, cy), t + i * 0.2, TEAL, 1, 0.9, 4)
            elif mode == "stop":
                c.dashed(p, (cx, cy), mix(PANEL, RED, 0.5), 3, 8)
        board(c, cx, cy, min(area * 0.85, W * 0.5), t)
        for i, p in enumerate(spots):
            c.circle(*p, r, PANEL2, TEAL if i < n else LINE, 3)
            c.icon("phone", *p, r * 1.4, TEAL if i < n else MUTED)
            if mode == "stop" and not live:
                c.icon("cross", p[0] + r * 0.7, p[1] - r * 0.6, r * 0.75, RED)
        label = "Kênh 1 · tối đa 4 máy" if mode == "limit" else f"Số máy đang nối: {n}" if mode == "count" else ("Đang phát" if live else "Đã ngắt điểm phát")
        c.text((cx, y1 - 20 * u), label, 28 * u, TEAL if live else RED, width=W)
        return
    raise KeyError(mode)


def _edges(k):
    """Tín hiệu nút có kéo lên: bình thường HIGH, nhấn thì LOW."""
    return 0.0 if (0.2 <= k < 0.4 or 0.6 <= k < 0.8) else 1.0


def demo_irq(c, b, mode, lt, dur, t, u, st):
    x0, y0, x1, y1, W, H = _geom(b)
    period = clamp(dur, 3.0, 6.0)
    head = (lt % period) / period
    if mode == "poll":
        box = (x0, y0, x1, y0 + H * 0.62)
        at = _trace(c, box, lambda k: 0.0 if 0.40 <= k < 0.48 else 1.0, head, BLUE, "Vạch đứt: mỗi lần chương trình đọc nút", u)
        for q in (0.1, 0.3, 0.6, 0.9):
            if q <= head:
                xx = at(q, 0)[0]
                c.dashed((xx, box[1] + 34 * u), (xx, box[3] - 6), MUTED, 3, 8)
        missed = head > 0.48
        c.icon("cross" if missed else "eye", x0 + W * 0.14, y0 + H * 0.82, 76 * u, RED if missed else MUTED)
        c.text((x0 + W * 0.25, y0 + H * 0.82), "Bỏ lỡ lần nhấn!" if missed else "Đang bận việc khác", 32 * u, RED if missed else MUTED, anchor="lm", width=W * 0.74)
    elif mode in ("falling", "rising", "change"):
        falls, rises = (0.2, 0.6), (0.4, 0.8)
        hits = {"falling": falls, "rising": rises, "change": tuple(sorted(falls + rises))}[mode]
        col = {"falling": AMBER, "rising": GREEN, "change": PINK}[mode]
        _trace(c, (x0, y0, x1, y0 + H * 0.6), _edges, head, BLUE, "Tín hiệu trên chân (trên: HIGH, dưới: LOW)", u, [(h, 0.5, col) for h in hits])
        w, h = W * 0.48, min(100 * u, H * 0.34)
        _readout(c, x0 + w / 2, y1 - h / 2, w, h, "Chế độ", mode.upper(), col, u)
        _readout(c, x1 - w / 2, y1 - h / 2, w, h, "Số lần ngắt", str(sum(1 for q in hits if q <= head)), WHITE, u)
    elif mode == "pullup":
        down = (lt % 3.0) > 1.5
        cx = x0 + W * 0.2
        c.text((cx, y0 + 14 * u), st.get("v", "3.3V"), 22 * u, RED, "monob")
        c.line(((cx, y0 + 30 * u), (cx, y0 + H * 0.16)), RED, 5)
        zig = [(cx, y0 + H * 0.16)] + [(cx + (14 if i % 2 else -14) * u, y0 + H * (0.18 + i * 0.035)) for i in range(6)] + [(cx, y0 + H * 0.4)]
        c.line(zig, AMBER, 5)
        c.text((cx + 34 * u, y0 + H * 0.28), st.get("r", "Điện trở kéo lên ~45 kΩ"), 24 * u, AMBER, anchor="lm", width=W * 0.7)
        ny = y0 + H * 0.54
        col = TEAL if down else RED
        c.flow((cx, y0 + H * 0.4), (cx, ny), t, col, 1, 1.2, 5)
        c.flow((cx, ny), (x0 + W * 0.56, ny), t, col, 2, 1.0, 5)
        c.circle(cx, ny, 9, col)
        _readout(c, x0 + W * 0.78, ny, W * 0.44, min(90 * u, H * 0.28), "Chân GPIO", "LOW" if down else "HIGH", col, u)
        by = y1 - 36 * u
        c.line(((cx, ny), (cx, by)), col if down else LINE, 5)
        push(c, cx, by, 26 * u, down)
        c.text((cx + 54 * u, by), "Nhấn: nối xuống GND" if down else "Thả: nút hở", 24 * u, WHITE, "semi", "lm", W * 0.65)
    elif mode in ("attach", "isr", "handle", "detach"):
        cyc = 2.6
        ph = lt % cyc
        count = int(lt // cyc) + (1 if ph > 0.5 else 0)
        down, fired, busy = 0.5 < ph < 1.3, 0.5 < ph < 1.6, 1.6 <= ph
        flag = fired
        cut = mode == "detach"
        if mode == "handle":
            down, fired, count, busy = False, False, 1, True
            flag = lt < min(1.5, dur * 0.5)
        elif mode == "isr":
            down, fired, count, busy = 0.3 < lt < 1.5, lt > 0.3, int(lt > 0.3), False
            flag = fired
        elif cut:
            fired, count, busy, flag = False, 0, False, False
        isr = (x0 + W * 0.42, y0, x1, y0 + H * 0.46)
        loop = (x0, y0 + H * 0.6, x1, y1)
        r, px, py = min(30 * u, H * 0.12), x0 + W * 0.11, y0 + H * 0.23
        a, z = (px + r * 1.4, py), (isr[0], py)
        if cut:
            c.dashed(a, z, LINE, 4, 8)
            c.icon("cross", (a[0] + z[0]) / 2, py, 40 * u, RED)
        elif fired:
            c.flow(a, z, t, AMBER, 2, 1.6, 5)
        else:
            c.line((a, z), mix(PANEL, AMBER, 0.5), 5)
        push(c, px, py, r, down)
        c.box(isr, 16, mix(PANEL, AMBER, 0.25) if fired else DARK, LINE if cut else AMBER, 3)
        mx, my = _mid(isr)
        iw, ih = isr[2] - isr[0] - 20, isr[3] - isr[1]
        c.text((mx, isr[1] + ih * 0.22), st.get("isr", "Hàm ngắt isr()"), min(22 * u, ih * 0.2), MUTED if cut else AMBER, width=iw)
        c.text((mx, my + 2), "Đã gỡ ngắt" if cut else f"count = {count}", min(26 * u, ih * 0.22), WHITE, "monob", width=iw)
        if not cut:
            c.text((mx, isr[3] - ih * 0.2), f"pressed = {'true' if flag else 'false'}", min(19 * u, ih * 0.17), GREEN if flag else MUTED, "mono", width=iw)
        c.box(loop, 16, mix(PANEL, TEAL, 0.2) if busy else DARK, TEAL, 3)
        lx, lh = _mid(loop)[0], loop[3] - loop[1]
        c.text((lx, loop[1] + lh * 0.28), st.get("main", "loop()"), min(22 * u, lh * 0.24), TEAL, "monob")
        if mode == "handle":
            msg = "Thấy pressed = true" if flag else "In số lần nhấn rồi xóa cờ"
        elif cut:
            msg = "Không có sự kiện mới"
        elif mode == "isr":
            msg = "Sẽ xử lý ở lượt sau"
        else:
            msg = f"Đã nhấn {count} lần" if busy else "Đang làm việc khác"
        if busy:
            c.flow((mx, isr[3]), (mx, loop[1]), t, TEAL, 1, 1.5)
        c.text((lx, loop[1] + lh * 0.68), msg, min(26 * u, lh * 0.28), WHITE, "semi", width=W - 30)
        c.spinner(loop[0] + 30 * u, loop[1] + lh * 0.28, 11 * u, t * 2, TEAL, 4)
    elif mode == "arg":
        pick = int(lt / 1.6) % 2
        isr = (x0 + W * 0.52, y0 + H * 0.25, x1, y0 + H * 0.75)
        for i, col in enumerate((TEAL, PINK)):
            y = y0 + H * (0.22 + 0.5 * i)
            p, q = (x0 + W * 0.12, y), (isr[0], y0 + H * (0.4 + 0.2 * i))
            if i == pick:
                c.flow(p, q, t, col, 2, 1.2, 5)
            else:
                c.line((p, q), LINE, 4)
            push(c, *p, 26 * u, i == pick, col)
            c.text((p[0], y + 52 * u), f"Nút {i + 1}", 20 * u, col)
        col = (TEAL, PINK)[pick]
        c.box(isr, 16, mix(PANEL, col, 0.2), col, 3)
        mx, my = _mid(isr)
        iw = isr[2] - isr[0] - 16
        c.text((mx, my - 24 * u), "Chung isr(arg)", 24 * u, WHITE, width=iw)
        c.text((mx, my + 22 * u), f"arg = nút {pick + 1}", 22 * u, col, "monob", width=iw)
    else:
        raise KeyError(mode)


def demo_i2c(c, b, mode, lt, dur, t, u, st):
    x0, y0, x1, y1, W, H = _geom(b)
    if mode in ("bus", "addr", "pullup"):
        devs = [("screen", "OLED"), ("thermo", "Cảm biến"), ("clock", "RTC")]
        bh = min(H * 0.66, W * 0.4)
        bx, cy = x0 + bh * 0.3, y0 + H * 0.52
        sda, scl = y0 + H * 0.44, y0 + H * 0.56
        bb = board(c, bx, cy, bh, t)
        start = bb[2] + 70 * u
        span = x1 - start
        xs = [start + span * (i + 0.5) / 3 for i in range(3)]
        pick = int(lt / 1.5) % 3
        r = min(span / 8, H * 0.14)
        y = y1 - r - 4
        c.line(((bb[2], sda), (xs[-1], sda)), TEAL, 5)
        c.line(((bb[2], scl), (xs[-1] + 14, scl)), AMBER, 5)
        c.text((bb[2] + 8, sda - 18 * u), "SDA", 18 * u, TEAL, "monob", "lm")
        c.text((bb[2] + 8, scl + 20 * u), "SCL", 18 * u, AMBER, "monob", "lm")
        for i, (x, (ic, name)) in enumerate(zip(xs, devs)):
            hot = mode != "addr" or i == pick
            col = (BLUE, PINK, GREEN)[i] if hot else LINE
            c.line(((x - 14, sda), (x - 14, y)), TEAL if hot else LINE, 4)
            c.line(((x + 14, scl), (x + 14, y)), AMBER if hot else LINE, 4)
            c.circle(x - 14, sda, 6, TEAL)
            c.circle(x + 14, scl, 6, AMBER)
            c.circle(x, y, r, PANEL2, col, 4)
            c.icon(ic, x, y, r * 1.2, col if hot else MUTED)
            if mode == "bus":
                c.text((x, y0 + H * 0.24), name, 24 * u, col, width=span / 3 - 8)
            elif mode == "addr":
                c.pill(x, y0 + H * 0.14, f"Địa chỉ {i + 1}", 19 * u, col if hot else MUTED, hot, span / 3 - 6)
                c.text((x, y0 + H * 0.32), name, 20 * u, WHITE if hot else MUTED, "semi", width=span / 3 - 8)
        if mode == "addr":
            c.packet((bb[2], sda), (xs[pick] - 14, sda), (lt % 1.5) / 1.5, WHITE, 9)
        elif mode == "bus":
            for j in range(3):
                c.packet((bb[2], sda), (xs[-1], sda), (lt * 0.5 + j / 3) % 1, TEAL, 7)
        else:
            vy = y0 + 14 * u
            c.line(((start, vy), (x1 - 10, vy)), RED, 5)
            c.text((start - 10, vy), "VCC", 18 * u, RED, "monob", "rm")
            for x, yy, col in ((xs[0] + span / 6, sda, TEAL), (xs[1] + span / 6, scl, AMBER)):
                c.line(((x, vy), (x, yy)), col, 4)
                c.box((x - 12 * u, vy + 16 * u, x + 12 * u, vy + 66 * u), 5, (230, 210, 170), RED, 3)
                c.circle(x, yy, 8, col)
                c.packet((x, yy), (x, vy + 70 * u), (lt * 0.8) % 1, RED, 6)
        return
    # Giao dịch giữa ESP32 và thiết bị 0x55 trong ví dụ WireMaster.
    area = H * 0.7
    cy = y0 + area * 0.5
    bh = min(area * 0.95, W * 0.42)
    r = min(W * 0.13, area * 0.3)
    bx, dx = x0 + bh * 0.3, x1 - r - 4
    bb = board(c, bx, cy, bh, t)
    dy = cy - 14 * u
    a, z = (bb[2] + 10, dy), (dx - r - 10, dy)
    mid, gap = (a[0] + z[0]) / 2, z[0] - a[0]
    hot = mode in ("select", "send", "read")
    c.line((a, z), LINE if mode == "end" else mix(PANEL, TEAL, 0.6), 5)
    c.circle(dx, dy, r, PANEL2, AMBER if hot else LINE, 4)
    c.icon("chip", dx, dy, r * 1.2, AMBER if hot else MUTED)
    c.text((dx, dy + r + 18 * u), "0x55", 22 * u, AMBER if hot else MUTED, "monob")
    buf = (x0, y0 + H * 0.75, x1, y1)
    c.box(buf, 14, DARK, LINE)
    bw, bhh = buf[2] - buf[0], buf[3] - buf[1]
    my = _mid(buf)[1]
    k = clamp(lt / max(0.8, min(2.0, dur * 0.7)))
    up = (mid, dy - 36 * u)
    if mode == "begin":
        c.packet(a, z, (lt * 0.7) % 1, GREEN, 8)
        c.text(up, "Bus sẵn sàng", 22 * u, GREEN, width=gap)
        c.text(_mid(buf), st.get("pins", "SDA: GPIO21  SCL: GPIO22"), 22 * u, GREEN, "monob", width=bw - 20)
    elif mode == "select":
        c.dashed(a, z, AMBER, 5, 12, t * 50)
        c.pill(mid, dy - 38 * u, "Chọn 0x55", 20 * u, AMBER, True, gap)
        c.text(_mid(buf), "Chọn thiết bị địa chỉ 0x55", 22 * u, AMBER, width=bw - 20)
    elif mode == "end":
        c.icon("cross", mid, dy, 54 * u, RED)
        c.text(_mid(buf), "Bus đã đóng, tài nguyên được trả", 22 * u, RED, width=bw - 20)
    elif mode == "read":
        for j in range(3):
            c.packet(z, a, (lt * 0.8 + j / 3) % 1, GREEN, 9)
        c.text(up, "Dữ liệu về", 22 * u, GREEN, width=gap)
        c.text(_mid(buf), f"Đã nhận {int(16 * k)}/16 byte", 24 * u, GREEN, "monob", width=bw - 20)
    elif mode in ("write", "send"):
        c.text((buf[0] + 16, my), "Bộ đệm", 22 * u, MUTED, anchor="lm", width=bw * 0.26)
        filled = max(1, int(k * 4 + 0.999)) if mode == "write" else 4 - int(k * 4)
        cell = min(bhh * 0.62, bw * 0.12)
        for i in range(4):
            xx = buf[0] + bw * 0.36 + i * (cell + bw * 0.035)
            c.box((xx, my - cell / 2, xx + cell, my + cell / 2), 8, BLUE if i < filled else PANEL2)
        if mode == "write":
            c.text(up, "Chưa gửi đi", 22 * u, MUTED, width=gap)
        else:
            for j in range(3):
                c.packet(a, z, (lt * 0.9 + j / 3) % 1, BLUE, 9)
            c.text(up, "Gửi tới 0x55", 22 * u, BLUE, width=gap)
    else:
        raise KeyError(mode)


def demo_touch(c, b, mode, lt, dur, t, u, st):
    """Trên ESP32 gốc, giá trị touchRead giảm khi có ngón tay chạm."""
    x0, y0, x1, y1, W, H = _geom(b)
    ph = (lt % 3.2) / 3.2

    def f(k):
        return 0.25 if 0.35 <= k < 0.7 else 0.8

    touched, after = f(ph) < 0.5, ph >= 0.35
    cy, px = y0 + H * 0.24, x0 + W * 0.2
    r = min(H * 0.17, W * 0.14)
    if touched:
        c.waves(px, cy, r, r * 1.4, t, AMBER, width=4)
    c.circle(px, cy, r, AMBER if touched else (190, 130, 60), (255, 220, 150), 4)
    c.circle(px, cy, r * 0.6, None, (150, 100, 40), 3)
    fy = cy + (0 if touched else r * 0.75)
    c.box((px - r * 0.28, fy - r * 0.1, px + r * 0.28, min(fy + r * 1.3, y0 + H * 0.56)), r * 0.28, (240, 190, 160), (180, 120, 100), 2)
    rx, rw, rh = x0 + W * 0.72, W * 0.54, min(H * 0.4, 110 * u)
    if mode == "read":
        _readout(c, rx, cy, rw, rh, "touchRead trên ESP32", "GIẢM" if touched else "BÌNH THƯỜNG", AMBER if touched else TEAL, u)
    elif mode == "irq":
        _readout(c, rx, cy, rw, rh, "Hàm gotTouch1()", "ĐƯỢC GỌI" if touched else "Đang chờ", AMBER if touched else MUTED, u)
    elif mode == "flag":
        _readout(c, rx, cy, rw, rh, "Biến cờ touched", "true" if after else "false", GREEN if after else MUTED, u)
    elif mode == "off":
        _readout(c, rx, cy, rw, rh, "Ngắt cảm ứng", "ĐÃ GỠ", RED, u)
    elif mode == "wake":
        _readout(c, rx, cy, rw, rh, "Trạng thái ESP32", "THỨC DẬY" if after else "NGỦ SÂU", TEAL if after else PURPLE, u)
    elif mode == "lamp":
        led(c, rx, cy - r * 0.1, r * 0.6, 1.0 if after else 0.0)
    else:
        raise KeyError(mode)
    box = (x0, y0 + H * 0.58, x1, y1)
    at = _trace(c, box, f, ph, TEAL, "Giá trị đọc (minh họa)", u)
    if mode in ("irq", "wake", "lamp", "flag"):
        c.dashed(at(0, 0.5), at(1, 0.5), RED, 3, 10)
        c.text((box[2] - 14 * u, box[1] + 18 * u), "Ngưỡng", 17 * u, RED, "semi", "rm")


def demo_motor(c, b, mode, lt, dur, t, u, st):
    """Xung điều rộng lái động cơ: xung rộng hơn thì quay nhanh hơn."""
    x0, y0, x1, y1, W, H = _geom(b)
    duty = 0.25 + 0.6 * (0.5 - 0.5 * math.cos(lt * 1.6))
    angle = (0.55 * lt - 0.3 / 1.6 * math.sin(lt * 1.6)) * 14
    cy = y0 + H * 0.37
    bb = board(c, x0 + W * 0.22, cy, min(H * 0.7, W * 0.55), t)
    r, mx = min(H * 0.3, W * 0.2), x0 + W * 0.74
    c.flow((bb[2] + 8, cy), (mx - r - 8, cy), t, ORANGE, 3, 1.2, 5)
    c.circle(mx, cy, r, PANEL2, ORANGE, 5)
    for i in range(3):
        a = angle + i * 2 * math.pi / 3
        c.line(((mx, cy), (mx + r * 0.8 * math.cos(a), cy + r * 0.8 * math.sin(a))), ORANGE, max(6, r / 6))
    c.circle(mx, cy, r * 0.2, WHITE)
    _trace(c, (x0, y0 + H * 0.78, x1, y1), lambda k: 1.0 if ((k * 6 + lt) % 1) < duty else 0.0, 1, TEAL, None, u * 0.6)


def demo_tasks(c, b, mode, lt, dur, t, u, st):
    """Nhiều khối phần cứng cùng chạy song song."""
    x0, y0, x1, y1, W, H = _geom(b)
    rows = st["rows"]
    step = H / len(rows)
    for i, (name, note) in enumerate(rows):
        col = PALETTE[i % len(PALETTE)]
        y = y0 + step * i + 6
        box = (x0, y, x1, y + step - 12)
        h = box[3] - box[1]
        c.box(box, 16, DARK, col, 2)
        c.text((x0 + 20, y + h * 0.36), name, min(26 * u, h * 0.26), col, anchor="lm", width=W * 0.42)
        c.text((x0 + 20, y + h * 0.70), note, min(20 * u, h * 0.2), MUTED, "semi", "lm", W * 0.42)
        lane = (x0 + W * 0.48, y + h / 2), (x1 - 24, y + h / 2)
        c.flow(*lane, t + i * 0.37, col, 3, 0.5 + 0.25 * i, 5)


def demo_beacon(c, b, mode, lt, dur, t, u, st):
    """Thiết bị phát quảng bá, điện thoại ở gần thu được."""
    x0, y0, x1, y1, W, H = _geom(b)
    bx, px, cy = x0 + W * 0.22, x0 + W * 0.76, y0 + H / 2
    live = mode != "idle"
    if live:
        c.waves(bx, cy, 50 * u, W * 0.4, t, BLUE, -50, 50, 4, 5)
    board(c, bx, cy, min(H * 0.7, W * 0.5), t)
    ph = min(H * 0.95, W * 0.75)
    scr = phone(c, px, cy, ph)
    sw, sh = scr[2] - scr[0], scr[3] - scr[1]
    fs = clamp(ph / 13, 14, 30)
    c.icon("bt", px, scr[1] + sh * 0.18, sw * 0.5, BLUE)
    if live and lt > 0.6:
        row = (scr[0], scr[1] + sh * 0.42, scr[2], scr[1] + sh * 0.78)
        c.box(row, 10, mix(DARK, BLUE, 0.3), BLUE)
        c.text(_mid(row), st.get("msg", "Đã thấy thiết bị"), fs * 0.9, WHITE, width=sw - 12, rows=3)
    else:
        c.text((px, scr[1] + sh * 0.6), "Đang quét" if live else "Chưa phát", fs * 0.9, MUTED, width=sw)


def demo_servo(c, b, mode, lt, dur, t, u, st):
    """Servo quay theo độ rộng xung. `angle` giữ một góc cố định."""
    x0, y0, x1, y1, W, H = _geom(b)
    fixed = st.get("angle")
    deg = float(fixed) if fixed is not None else 90 + 80 * math.sin(lt * 1.4)
    if fixed is not None:
        deg = 90 + (deg - 90) * ease(lt / 0.8)
    r = min(H * 0.40, W * 0.28)
    cx, cy = x0 + W * 0.62, y0 + H * 0.54
    bb = board(c, x0 + W * 0.16, y0 + H * 0.38, min(H * 0.7, W * 0.5), t)
    c.flow((bb[2] + 8, cy), (cx - r, cy), t, ORANGE, 2, 1.2, 5)
    c.arc(cx, cy, r, 180, 360, LINE, 6)
    for q in (0, 90, 180):
        a = math.radians(180 + (180 - q))
        c.text((cx + (r + 22 * u) * math.cos(a), cy + (r + 22 * u) * math.sin(a) - (10 if q != 90 else 0)), f"{q}°", 18 * u, MUTED)
    a = math.radians(360 - deg)
    c.line(((cx, cy), (cx + r * 0.92 * math.cos(a), cy + r * 0.92 * math.sin(a))), ORANGE, max(10, r / 7))
    c.circle(cx, cy, r * 0.16, WHITE)
    c.text((cx, cy + r * 0.16 + 22 * u), f"{int(round(deg))}°", 26 * u, AMBER, "monob")
    duty = 0.08 + 0.16 * deg / 180
    _trace(c, (x0, y0 + H * 0.84, x1, y1), lambda k: 1.0 if ((k * 3 + lt) % 1) < duty else 0.0, 1, TEAL, None, u * 0.5)


def demo_level(c, b, mode, lt, dur, t, u, st):
    """Giá trị đo vượt ngưỡng thì bật một thiết bị."""
    x0, y0, x1, y1, W, H = _geom(b)
    limit = st.get("limit", 0.6)
    below = mode == "below"

    def f(k):
        return 0.5 + 0.4 * math.sin(k * 2 * math.pi - 1.2)

    head = (lt * 0.2 + 0.05) % 1.0
    v = f(head)
    on = v < limit if below else v > limit
    at = _trace(c, (x0, y0, x1, y0 + H * 0.55), f, head, RED if on else TEAL, st.get("trace", "Giá trị đo (minh họa)"), u)
    c.dashed(at(0, limit), at(1, limit), AMBER, 3, 10)
    cy, h = y0 + H * 0.79, min(96 * u, H * 0.36)
    lo, hi = st.get("range", (0, 100))
    val = lo + (hi - lo) * v
    _readout(c, x0 + W * 0.22, cy, W * 0.42, h, st.get("fn", "Giá trị"), f"{val:.0f}{st.get('unit', '')}", RED if on else TEAL, u)
    c.flow((x0 + W * 0.45, cy), (x0 + W * 0.6, cy), t, RED if on else LINE, 1, 1.4, 4)
    col = RED if on else MUTED
    ix = x0 + W * 0.69
    if on:
        c.glow(ix, cy, h * 0.9, RED, 0.6 + 0.3 * math.sin(t * 8))
    c.icon(st.get("icon", "bell"), ix, cy, h, col)
    c.text((x0 + W * 0.89, cy), st.get("names", ("BẬT", "TẮT"))[0 if on else 1], 26 * u, col, width=W * 0.22)


def demo_count(c, b, mode, lt, dur, t, u, st):
    """Bộ đếm tăng dần theo từng sự kiện."""
    x0, y0, x1, y1, W, H = _geom(b)
    every = st.get("every", 1.0)
    n = int(lt / every)
    top = st.get("wrap")
    shown = st.get("start", 0) + (n % top if top else n)
    hit = (lt % every) < 0.35
    cy = y0 + H * 0.32
    col = AMBER if hit else TEAL
    c.circle(x0 + W * 0.2, cy, H * 0.22, mix(PANEL, col, 0.2), col, 4)
    c.icon(st.get("icon", "clock"), x0 + W * 0.2, cy, H * 0.28, col)
    c.flow((x0 + W * 0.2 + H * 0.24, cy), (x0 + W * 0.5, cy), t, col, 2, 1.2, 4)
    _readout(c, x0 + W * 0.75, cy, W * 0.48, H * 0.4, st.get("fn", "count"), str(shown), col, u)
    _trace(c, (x0, y0 + H * 0.68, x1, y1), lambda k: 1.0 if ((k * 5 + lt / every) % 1) < 0.35 else 0.0, 1, TEAL, None, u * 0.7)


def demo_strip(c, b, mode, lt, dur, t, u, st):
    """Dải LED nhiều màu hoặc hàng đèn chạy đuổi."""
    import colorsys
    x0, y0, x1, y1, W, H = _geom(b)
    bb = board(c, x0 + W / 2, y0 + H * 0.3, min(H * 0.56, W * 0.6), t)
    n = st.get("n", 8)
    y = y0 + H * 0.82
    c.flow((x0 + W / 2, bb[3]), (x0 + W / 2, y - 30 * u), t, TEAL, 1, 1.5, 4)
    c.box((x0, y - 34 * u, x1, y + 34 * u), 14, DARK, LINE, 2)
    for i in range(n):
        x = x0 + W * (i + 0.5) / n
        r = min(W / n * 0.32, 20 * u)
        if mode == "chase":
            on = int(lt * 6) % n == i
            col = AMBER if on else LINE
        else:
            col = tuple(int(v * 255) for v in colorsys.hsv_to_rgb((i / n + lt * 0.3) % 1, 0.8, 1))
            on = True
        if on:
            c.glow(x, y, r * 2.2, col, 0.8)
        c.circle(x, y, r, col)


DEMOS = {"servo": demo_servo, "level": demo_level, "count": demo_count, "strip": demo_strip, "motor": demo_motor, "tasks": demo_tasks, "beacon": demo_beacon, "led": demo_led, "button": demo_button, "adc": demo_adc, "sleep": demo_sleep, "link": demo_link,
         "serial": demo_serial, "ap": demo_ap, "irq": demo_irq, "i2c": demo_i2c, "touch": demo_touch}
SCENES = {"hub": scene_hub, "cards": scene_cards, "flow": scene_flow, "steps": scene_steps,
          "compare": scene_compare, "outro": scene_outro, "code": scene_code, "demo": scene_demo}


def draw_scene(image, box, scene, t, dur, words=(), layout=None, scale=1.0):
    SCENES[scene["kind"]](Canvas(image, layout, scale), box, scene, t, dur, list(words))


@lru_cache(maxsize=4)
def background(size):
    w, h = size
    small = Image.new("RGB", (64, 64), BG)
    px = small.load()
    for j in range(64):
        for i in range(64):
            a = clamp(1 - math.hypot(i - 8, j - 6) / 50)
            bb = clamp(1 - math.hypot(i - 60, j - 58) / 50)
            px[i, j] = mix(mix(BG, (16, 60, 84), a * 0.8), (48, 28, 90), bb * 0.7)
    im = small.resize(size, Image.BICUBIC).filter(ImageFilter.GaussianBlur(4))
    d = ImageDraw.Draw(im)
    for x in range(20, w, 40):
        for y in range(20, h, 40):
            d.rectangle((x, y, x + 1, y + 1), fill=(44, 58, 96))
    return im
