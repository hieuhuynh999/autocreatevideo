"""Vẽ cảnh cho video song ngữ: phông nền theo chủ đề, Thỏ thầy và thẻ chữ Anh - Việt."""

from __future__ import annotations

import math
import random
from functools import lru_cache

from PIL import Image, ImageChops, ImageDraw, ImageFont

import chu_de

INK = (58, 40, 74)
WHITE = (255, 255, 255)
EN_COLOR = (24, 104, 214)
VI_COLOR = (226, 72, 52)

# trên, dưới, đồi xa, đồi gần, màu nhấn, hạt bay, đồ trang trí
SCENES = {
    "jungle": ((64, 196, 214), (196, 240, 170), (92, 176, 96), (52, 138, 78), (240, 128, 40), "leaf", ("🌴", "🌿")),
    "meadow": ((86, 184, 250), (214, 244, 255), (150, 214, 110), (96, 186, 84), (255, 140, 60), "petal", ("🌻", "🌼", "🌳")),
    "space": ((22, 16, 70), (92, 52, 160), (120, 90, 190), (84, 62, 150), (255, 196, 60), "star", ()),
    "candy": ((255, 150, 196), (255, 226, 170), (255, 190, 220), (240, 140, 190), (150, 90, 230), "confetti", ()),
    "magic": ((120, 90, 220), (255, 180, 220), (190, 140, 230), (150, 110, 210), (255, 200, 70), "sparkle", ()),
    "ocean": ((70, 200, 240), (20, 90, 180), (240, 214, 150), (226, 190, 120), (255, 150, 60), "bubble", ("🪸", "🐚")),
    "city": ((90, 170, 245), (220, 238, 255), (150, 170, 200), (110, 120, 140), (240, 90, 70), "cloud", ("🌳",)),
    "kitchen": ((255, 196, 120), (255, 240, 200), (230, 160, 100), (200, 130, 80), (230, 90, 80), "sparkle", ()),
    "snow": ((120, 180, 240), (230, 244, 255), (240, 248, 255), (214, 232, 250), (80, 130, 230), "snow", ("🌲",)),
    "stage": ((90, 30, 110), (200, 70, 140), (150, 80, 60), (120, 60, 50), (255, 210, 80), "note", ()),
    "beach": ((60, 190, 240), (190, 240, 255), (40, 170, 210), (250, 220, 150), (255, 130, 60), "sparkle", ("🌴", "🐚")),
    "farm": ((110, 190, 250), (255, 236, 190), (170, 210, 100), (120, 180, 80), (220, 90, 60), "petal", ("🌻", "🌳")),
    "sky": ((70, 150, 250), (200, 230, 255), (255, 255, 255), (230, 240, 255), (255, 160, 40), "cloud", ()),
    "room": ((150, 220, 230), (230, 250, 245), (200, 180, 230), (170, 150, 215), (240, 100, 130), "heart", ()),
    "night": ((14, 30, 70), (50, 90, 130), (40, 90, 90), (26, 64, 70), (255, 220, 110), "firefly", ("🌲",)),
}


@lru_cache(maxsize=128)
def font(size: int) -> ImageFont.FreeTypeFont:
    face = ImageFont.truetype(str(chu_de.ASSETS / "Baloo2.ttf"), size)
    face.set_variation_by_name("ExtraBold")
    return face


@lru_cache(maxsize=64)
def _art(emoji: str) -> Image.Image:
    image = Image.open(chu_de.art_path(emoji)).convert("RGBA")
    box = image.getbbox()
    return image.crop(box) if box else image


@lru_cache(maxsize=600)
def sprite(emoji: str, size: int, angle: int = 0, mode: str = "") -> Image.Image:
    base = _art(emoji)
    scale = size / max(base.size)
    image = base.resize((max(1, round(base.width * scale)), max(1, round(base.height * scale))), Image.BICUBIC)
    if mode == "shadow":
        dark = Image.new("RGBA", image.size, (40, 30, 70, 255))
        dark.putalpha(image.getchannel("A"))
        image = dark
    elif mode == "dim":
        image = image.copy()
        image.putalpha(image.getchannel("A").point(lambda a: a * 35 // 100))
    if angle:
        image = image.rotate(angle, resample=Image.BICUBIC, expand=True)
    return image


def paste(canvas: Image.Image, image: Image.Image, cx: float, cy: float) -> None:
    canvas.paste(image, (int(cx - image.width / 2), int(cy - image.height / 2)), image)


def put(canvas, emoji, cx, cy, size, angle=0.0, mode=""):
    if size < 8:
        return
    size = int(size) // 6 * 6
    paste(canvas, sprite(emoji, max(12, size), int(round(angle / 2) * 2), mode), cx, cy)


def _mix(a, b, t):
    return tuple(int(x + (y - x) * t) for x, y in zip(a, b))


def _gradient(w, h, top, bottom):
    strip = Image.new("RGB", (1, 256))
    strip.putdata([_mix(top, bottom, i / 255) for i in range(256)])
    return strip.resize((w, h), Image.BILINEAR)


@lru_cache(maxsize=16)
def glow(radius: int, color=(255, 255, 255), strength: int = 150) -> Image.Image:
    size = radius * 2
    mask = Image.radial_gradient("L").resize((size, size))
    mask = mask.point(lambda v: max(0, int(strength * (1 - v / 180))) if v < 180 else 0)
    image = Image.new("RGBA", (size, size), color + (0,))
    image.putalpha(mask)
    return image


@lru_cache(maxsize=8)
def rays(radius: int) -> Image.Image:
    size = radius * 2
    mask = Image.new("L", (size, size), 0)
    d = ImageDraw.Draw(mask)
    for i in range(12):
        d.pieslice((0, 0, size, size), i * 30, i * 30 + 14, fill=70)
    fade = glow(radius, strength=255).getchannel("A")
    image = Image.new("RGBA", (size, size), (255, 255, 240, 0))
    image.putalpha(ImageChops.multiply(mask, fade))
    return image


@lru_cache(maxsize=32)
def ray_frame(radius: int, step: int) -> Image.Image:
    return rays(radius).rotate(step * 2, resample=Image.BILINEAR)


def _cloud(d, x, y, s, fill):
    for dx, dy, r in ((0, 0, 50), (55, -25, 65), (120, 0, 50), (60, 15, 50)):
        d.ellipse((x + (dx - r) * s, y + (dy - r) * s, x + (dx + r) * s, y + (dy + r) * s), fill=fill)


@lru_cache(maxsize=6)
def background(scene: str, w: int, h: int) -> Image.Image:
    top, bottom, far, near, accent, kind, decor = SCENES[scene]
    rng = random.Random(scene)
    k = min(w, h) / 1080
    img = _gradient(w, h, top, bottom)
    layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    ground = int(h * (0.58 if h > w else 0.74))
    if scene in ("space", "night", "magic"):
        for _ in range(140):
            x, y, r = rng.randrange(w), rng.randrange(ground), rng.choice((1, 2, 2, 3, 4)) * k
            d.ellipse((x - r, y - r, x + r, y + r), fill=(255, 255, 255, rng.randrange(90, 230)))
    if scene in ("jungle", "meadow", "beach", "farm", "sky", "city", "snow", "candy"):
        for _ in range(5):
            _cloud(d, rng.randrange(w), rng.randrange(int(h * 0.08), int(ground * 0.8)), rng.uniform(0.7, 1.3) * k, (255, 255, 255, 170))
    if scene == "ocean":
        for i in range(6):
            x = w * (i / 5)
            d.polygon([(x - 40 * k, 0), (x + 60 * k, 0), (x + 260 * k, ground), (x + 60 * k, ground)], fill=(255, 255, 255, 34))
    if scene == "city":
        x = -20
        while x < w:
            bw, bh = rng.randrange(110, 190) * k, rng.randrange(220, 520) * k
            col = rng.choice(((150, 180, 230), (180, 170, 230), (140, 200, 220), (240, 190, 170)))
            d.rounded_rectangle((x, ground - bh, x + bw, ground + 40), radius=int(12 * k), fill=col + (255,))
            yy = ground - bh + 30 * k
            while yy < ground - 30 * k:
                xx = x + 22 * k
                while xx < x + bw - 40 * k:
                    d.rounded_rectangle((xx, yy, xx + 28 * k, yy + 34 * k), radius=int(5 * k), fill=(255, 250, 210, 230))
                    xx += 48 * k
                yy += 60 * k
            x += bw + 10 * k
    if scene in ("kitchen", "room"):
        step = int(120 * k)
        for yy in range(0, ground, step):
            for xx in range(0, w, step):
                if (xx // step + yy // step) % 2:
                    d.rectangle((xx, yy, xx + step, yy + step), fill=(255, 255, 255, 70))
    if scene == "stage":
        for i in range(3):
            x = w * (0.2 + 0.3 * i)
            d.polygon([(x - 30 * k, 0), (x + 30 * k, 0), (w / 2 + 300 * k, ground), (w / 2 - 300 * k, ground)], fill=(255, 240, 200, 40))
        for side in (0, 1):
            for j in range(4):
                x0 = j * 45 * k if side == 0 else w - (j + 1) * 45 * k
                d.rectangle((x0, 0, x0 + 46 * k, ground), fill=(170 + 20 * (j % 2), 30, 60, 255))
    if scene == "snow":
        for i in range(4):
            x = w * (i / 3)
            d.polygon([(x - 300 * k, ground + 50), (x, ground - 420 * k), (x + 300 * k, ground + 50)], fill=(170, 200, 235, 255))
            d.polygon([(x - 100 * k, ground - 263 * k), (x, ground - 420 * k), (x + 100 * k, ground - 263 * k)], fill=(255, 255, 255, 255))
    if scene in ("jungle", "night"):
        for i in range(9):
            x, r = w * i / 8, rng.randrange(140, 220) * k
            y = ground - rng.randrange(80, 260) * k
            d.ellipse((x - r, y - r, x + r, y + r * 2), fill=_mix(far, top, 0.35) + (255,))
    img.paste(layer, (0, 0), layer)
    if scene in ("jungle", "meadow", "beach", "farm"):
        paste(img, glow(int(260 * k), (255, 250, 200), 230), w * 0.86, h * 0.12)
    if scene == "night":
        paste(img, glow(int(240 * k), (255, 250, 210), 160), w * 0.85, h * 0.14)
        put(img, "🌙", w * 0.85, h * 0.14, 150 * k)
    d = ImageDraw.Draw(img)
    flat = scene in ("city", "kitchen", "room", "stage", "beach", "ocean")
    if flat:
        d.rectangle((0, ground, w, h), fill=far)
        d.rectangle((0, ground + int(90 * k), w, h), fill=near)
        if scene == "city":
            for x in range(0, w, int(200 * k)):
                d.rounded_rectangle((x, ground + 40 * k, x + 110 * k, ground + 56 * k), radius=6, fill=(250, 240, 200))
    else:
        d.ellipse((-w * 0.3, ground - 90 * k, w * 0.7, ground + 500 * k), fill=far)
        d.ellipse((w * 0.35, ground - 50 * k, w * 1.4, ground + 500 * k), fill=_mix(far, near, 0.4))
        d.ellipse((-w * 0.4, ground + 20 * k, w * 1.4, ground + 700 * k), fill=near)
        d.rectangle((0, min(h, ground + 300 * k), w, h), fill=near)
    if decor:
        spots = ((0.06, 0), (0.95, 10), (0.18, 640), (0.82, 700)) if h > w else ((0.04, 0), (0.97, 0))
        small = [e for e in decor if e not in ("🌴", "🌲", "🌳")]
        for i, (fx, dy) in enumerate(spots):
            if i >= 2 and not small:
                break
            e = small[i % len(small)] if i >= 2 else decor[i % len(decor)]
            size = (300 if e in ("🌴", "🌲", "🌳") else 130) * k
            put(img, e, w * fx, ground + dy * k - size * 0.35, size)
    return img


def particles(img, scene, t):
    kind = SCENES[scene][5]
    w, h = img.size
    k = min(w, h) / 1080
    rng = random.Random(7)
    d = ImageDraw.Draw(img, "RGBA")
    colors = ((255, 90, 110), (255, 200, 60), (80, 200, 140), (90, 160, 255), (190, 110, 240))
    for i in range(16):
        x0, y0, sp, ph = rng.random() * w, rng.random() * h, rng.uniform(60, 160) * k, rng.random() * 6
        sway = math.sin(t * 1.5 + ph) * 30 * k
        down = (y0 + t * sp) % (h + 100) - 50
        up = h + 50 - down
        pulse = 0.6 + 0.4 * math.sin(t * 3 + ph)
        if kind == "snow":
            r = (6 + i % 4 * 3) * k
            d.ellipse((x0 + sway - r, down - r, x0 + sway + r, down + r), fill=(255, 255, 255, 230))
        elif kind == "bubble":
            r = (10 + i % 4 * 7) * k
            d.ellipse((x0 + sway - r, up - r, x0 + sway + r, up + r), fill=(255, 255, 255, 50), outline=(255, 255, 255, 200), width=max(2, int(3 * k)))
        elif kind in ("star", "firefly"):
            x, y = x0 + sway, y0 * 0.7 + math.cos(t + ph) * 20 * k
            r = 7 * k * pulse
            col = (255, 240, 140) if kind == "firefly" else (255, 255, 255)
            d.ellipse((x - r * 2.4, y - r * 2.4, x + r * 2.4, y + r * 2.4), fill=col + (60,))
            d.ellipse((x - r, y - r, x + r, y + r), fill=col + (255,))
        elif kind == "confetti":
            x, s = x0 + sway, 11 * k
            a = t * 4 + ph
            pts = [(x + math.cos(a + j * 1.57) * s * (1.6 if j % 2 else 0.8), down + math.sin(a + j * 1.57) * s * (1.6 if j % 2 else 0.8)) for j in range(4)]
            d.polygon(pts, fill=colors[i % 5] + (230,))
        elif kind in ("leaf", "petal"):
            if i < 10:
                col = (120, 200, 80, 220) if kind == "leaf" else (255, 170, 200, 230)
                rw = (8 + 8 * abs(math.sin(t * 3 + ph))) * k
                d.ellipse((x0 + sway - rw, down - 9 * k, x0 + sway + rw, down + 9 * k), fill=col)
        elif i < 7:
            if kind == "sparkle":
                put(img, "✨", x0, y0 * 0.75, 70 * k * pulse)
            elif kind == "note":
                put(img, "🎵" if i % 2 else "🎶", x0 + sway, up, 70 * k)
            elif kind == "heart":
                put(img, "❤️", x0 + sway, up, 46 * k, mode="dim")
            elif kind == "cloud" and i < 3:
                put(img, "☁️", (x0 + t * 30 * k) % (w + 300) - 150, h * (0.12 + 0.1 * i), 170 * k)


# ---------- Thỏ thầy ----------

def _limb(d, a, b, width, fill, edge):
    for col, wd in ((edge, width + 12), (fill, width)):
        d.line((a, b), fill=col, width=int(wd))
        for x, y in (a, b):
            d.ellipse((x - wd / 2, y - wd / 2, x + wd / 2, y + wd / 2), fill=col)


@lru_cache(maxsize=96)
def _bunny(pose: str, step: int, mouth: int, blink: bool) -> Image.Image:
    S = 2
    W, H = 420, 520
    img = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    fur, edge, pink, shirt = (255, 252, 250), (120, 96, 130), (255, 160, 180), (60, 150, 240)

    def E(cx, cy, rx, ry, fill, out=edge, wd=6):
        d.ellipse(((cx - rx) * S, (cy - ry) * S, (cx + rx) * S, (cy + ry) * S), fill=fill, outline=out, width=wd * S if out else 0)

    def L(a, b, wd, fill=fur):
        _limb(d, (a[0] * S, a[1] * S), (b[0] * S, b[1] * S), wd * S, fill, edge)

    cx = 210
    sw = math.sin(step / 8 * 2 * math.pi)
    # tai
    for side in (-1, 1):
        tip = (cx + side * (62 + 8 * sw), 52)
        L((cx + side * 40, 190), tip, 62)
        d.line(((cx + side * 42) * S, 170 * S, tip[0] * S, 62 * S), fill=pink, width=28 * S)
        E(tip[0], 62, 14, 14, pink, None)
    # chân
    for side in (-1, 1):
        E(cx + side * 42, 482, 40, 24, fur)
    # tay
    sh_l, sh_r = (cx - 52, 360), (cx + 52, 360)
    if pose == "cheer":
        hands = ((cx - 140, 270 + 18 * sw), (cx + 140, 270 - 18 * sw))
    elif pose == "wave":
        hands = ((cx - 100, 420), (cx + 150 + 18 * sw, 270))
    elif pose == "point":
        hands = ((cx - 100, 420), (cx + 165, 330 + 10 * sw))
    elif pose == "think":
        hands = ((cx - 100, 420), (cx + 70, 330))
    else:
        hands = ((cx - 105, 415 + 8 * sw), (cx + 105, 415 - 8 * sw))
    if pose != "think":
        L(sh_l, hands[0], 40)
        L(sh_r, hands[1], 40)
    else:
        L(sh_l, hands[0], 40)
    # thân
    E(cx, 405, 78, 82, shirt)
    E(cx, 420, 44, 48, (140, 200, 255), None)
    star = [(cx * S + math.cos(-math.pi / 2 + i * math.pi / 5) * (26 if i % 2 == 0 else 12) * S,
             418 * S + math.sin(-math.pi / 2 + i * math.pi / 5) * (26 if i % 2 == 0 else 12) * S) for i in range(10)]
    d.polygon(star, fill=(255, 210, 60))
    # đầu
    E(cx, 245, 122, 104, fur)
    for side in (-1, 1):
        E(cx + side * 78, 278, 24, 15, (255, 190, 200), None)
        ex = cx + side * 46
        if blink or pose == "cheer":
            box = ((ex - 20) * S, 228 * S, (ex + 20) * S, 262 * S)
            d.arc(box, 200 if pose == "cheer" else 20, 340 if pose == "cheer" else 160, fill=INK, width=8 * S)
        else:
            E(ex, 240, 19, 25, INK, None)
            E(ex + 6, 230, 8, 8, WHITE, None)
            E(ex - 6, 250, 4, 4, WHITE, None)
    E(cx, 270, 13, 9, (255, 110, 140), None)
    if mouth or pose == "cheer":
        ry = 12 + 8 * max(mouth, 1)
        E(cx, 300, 22, ry, (170, 50, 80), INK, 4)
        E(cx, 300 + ry * 0.5, 12, ry * 0.35, (255, 130, 150), None)
    else:
        for side in (-1, 1):
            x = cx + side * 13
            d.arc(((x - 14) * S, 274 * S, (x + 14) * S, 300 * S), 10, 170, fill=INK, width=5 * S)
    if pose == "think":
        L(sh_r, hands[1], 40)
    return img.resize((W, H), Image.LANCZOS)


@lru_cache(maxsize=200)
def bunny(pose, step, mouth, blink, height):
    base = _bunny(pose, step, mouth, blink)
    return base.resize((int(base.width * height / base.height), height), Image.BILINEAR)


# ---------- Chữ ----------

def _wrap(text, face, width):
    words, lines, cur = text.split(), [], ""
    for word in words:
        trial = f"{cur} {word}".strip()
        if cur and face.getlength(trial) > width:
            lines.append(cur)
            cur = word
        else:
            cur = trial
    lines.append(cur)
    if len(lines) == 2:  # cân hai dòng
        best = min(range(1, len(words)), key=lambda i: max(face.getlength(" ".join(words[:i])), face.getlength(" ".join(words[i:]))))
        lines = [" ".join(words[:best]), " ".join(words[best:])]
    return lines


@lru_cache(maxsize=128)
def text_block(text, width, max_h, start, color, stroke=0, stroke_fill=WHITE):
    size = start
    while True:
        face = font(size)
        lines = _wrap(text, face, width - 2 * stroke)
        lh = int(size * 1.08)
        if (len(lines) * lh <= max_h and all(face.getlength(l) <= width - 2 * stroke for l in lines)) or size <= 30:
            break
        size -= 4
    pad = stroke + 12
    bw = int(max(face.getlength(l) for l in lines)) + 2 * pad
    bh = len(lines) * lh + 2 * pad + int(size * 0.2)
    img = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    for i, line in enumerate(lines):
        d.text((bw / 2, pad + lh * i + lh / 2 + size * 0.08), line, font=face, fill=color, anchor="mm",
               stroke_width=stroke, stroke_fill=stroke_fill)
    return img


@lru_cache(maxsize=16)
def card(w, h, border):
    S = 2
    img = Image.new("RGBA", ((w + 40) * S, (h + 50) * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    r = 56 * S
    d.rounded_rectangle((20 * S, 32 * S, (w + 20) * S, (h + 32) * S), radius=r, fill=(40, 20, 60, 70))
    d.rounded_rectangle((20 * S, 20 * S, (w + 20) * S, (h + 20) * S), radius=r, fill=(255, 253, 248, 245), outline=border, width=10 * S)
    return img.resize((w + 40, h + 50), Image.LANCZOS)


@lru_cache(maxsize=32)
def pill(text, size, fill, color=WHITE):
    face = font(size)
    w, h = int(face.getlength(text)) + size + 20, int(size * 1.6)
    img = Image.new("RGBA", (w * 2, h * 2), (0, 0, 0, 0))
    ImageDraw.Draw(img).rounded_rectangle((0, 0, w * 2 - 1, h * 2 - 1), radius=h, fill=fill, outline=WHITE, width=8)
    img = img.resize((w, h), Image.LANCZOS)
    ImageDraw.Draw(img).text((w / 2, h / 2 + size * 0.04), text, font=face, fill=color, anchor="mm")
    return img


@lru_cache(maxsize=8)
def disc(r, fill=(255, 255, 255, 200)):
    img = Image.new("RGBA", (r * 4, r * 4), (0, 0, 0, 0))
    ImageDraw.Draw(img).ellipse((0, 0, r * 4 - 1, r * 4 - 1), fill=fill, outline=WHITE, width=16)
    return img.resize((r * 2, r * 2), Image.LANCZOS)


def pop(t, dur=0.45):
    """Phóng to nảy nhẹ từ 0 lên 1."""
    if t <= 0:
        return 0.0
    if t >= dur:
        return 1.0
    x = t / dur - 1
    return 1 + 2.9 * x ** 3 + 1.9 * x ** 2


def scaled(img, s):
    if abs(s - 1) < 0.01:
        return img
    return img.resize((max(1, int(img.width * s)), max(1, int(img.height * s))), Image.BILINEAR)


def burst(img, cx, cy, t, radius):
    if not 0 <= t < 0.8:
        return
    p = t / 0.8
    for i in range(10):
        a = i * math.pi / 5 + 0.3
        r = radius * (0.5 + 0.7 * (1 - (1 - p) ** 2))
        put(img, "⭐" if i % 2 else "✨", cx + math.cos(a) * r, cy + math.sin(a) * r, radius * 0.28 * (1 - p * 0.8))


LAYOUTS = {
    "tall": dict(size=(1080, 1920), stage=(590, 650), art=560, bunny=(165, 930), bunny_h=340,
                 card=(540, 1340, 980, 440), title=(540, 190), dots=(540, 280), en=160, vi=100),
    "wide": dict(size=(1280, 720), stage=(420, 340), art=380, bunny=(115, 590), bunny_h=230,
                 card=(960, 380, 560, 440), title=(960, 80), dots=(400, 60), en=110, vi=66),
}


@lru_cache(maxsize=64)
def captions(en, vi, layout, big):
    """Xếp câu Anh trên câu Việt theo nét chữ thật để hai câu không chạm nhau."""
    L = LAYOUTS[layout]
    _, _, cw, ch = L["card"]
    a = text_block(en, cw - 60, int(ch * 0.5), L["en"] if big else int(L["en"] * 0.7), EN_COLOR)
    b = text_block(vi, cw - 60, int(ch * 0.34), L["vi"] if big else int(L["vi"] * 0.86), VI_COLOR)
    a, b = a.crop(a.getbbox()), b.crop(b.getbbox())
    gap = int(ch * 0.08)
    room = ch - 70 - gap
    if a.height + b.height > room:
        f = room / (a.height + b.height)
        a, b = scaled(a, f), scaled(b, f)
    total = a.height + gap + b.height
    return a, b, -total / 2 + a.height / 2, total / 2 - b.height / 2


def _spots(count):
    if count == 2:
        return [(-0.3, 0), (0.3, 0)], 0.52
    if count == 3:
        return [(0, -0.27), (-0.3, 0.25), (0.3, 0.25)], 0.48
    if count == 4:
        return [(-0.28, -0.26), (0.28, -0.26), (-0.28, 0.26), (0.28, 0.26)], 0.48
    if count > 8:
        rows = (3, count - 6, 3)
    else:
        rows = (count - count // 2, count // 2) if count <= 6 else (3, count - 6, 3) if count == 8 else (3, 2, 2)
    gap = 0.4 if len(rows) == 2 else 0.36 if count <= 8 else 0.32
    return [((c - (n - 1) / 2) * gap, (r - (len(rows) - 1) / 2) * gap) for r, n in enumerate(rows) for c in range(n)], gap * 0.9


def _motion(kind, t):
    """(dx, dy, hệ số cỡ, góc) cho từng động tác."""
    s = math.sin
    return {
        "hop": (0, -abs(s(t * 4)) * 0.18, 0.9, 0),
        "flap": (0, s(t * 3) * 0.08, 0.95 + 0.1 * s(t * 9), s(t * 9) * 10),
        "slow": (s(t * 0.8) * 0.15, 0.12, 0.85, 0),
        "stretch": (0, -0.05 * s(t * 2), 0.9 + 0.12 * s(t * 2), s(t * 2) * 8),
        "fast": (s(t * 5) * 0.22, -abs(s(t * 14)) * 0.04, 0.85, 0),
        "climb": (0, 0.15 - ((t * 0.5) % 1) * 0.3, 0.85, s(t * 8) * 8),
        "shake": (0, 0, 0.95 + 0.06 * abs(s(t * 10)), s(t * 14) * 10),
        "roll": (0, 0, 0.85, -((t * 180) % 360)),
        "high": (0, 0, 1.15 + 0.03 * s(t * 5), 0),
        "low": (0, 0.1, 0.6, s(t * 2) * 4),
    }[kind]


def _item(img, ep, item, cx, cy, size, t, appear, mode=""):
    bob = math.sin(t * 4) * size * 0.03
    wob = math.sin(t * 3) * 5
    s = pop(appear)
    count = item["count"]
    style = ep["style"]
    if count > 1:
        spots, f = _spots(count)
        for i, (dx, dy) in enumerate(spots):
            put(img, item["art"], cx + dx * size, cy + dy * size + math.sin(t * 4 + i) * size * 0.03,
                size * f * pop(appear - i * 0.18), wob, mode)
        return
    prop = item["prop"]
    if prop in chu_de.MOTIONS:
        dx, dy, f, a = _motion(prop, t)
        put(img, item["art"], cx + dx * size, cy + dy * size, size * f * s, a, mode)
        return
    if prop and style == "match":
        gapx = 0.3 + 0.5 * max(0, 1 - appear / 0.8)
        put(img, item["art"], cx - gapx * size, cy + bob, size * 0.58 * s, wob, mode)
        put(img, prop, cx + gapx * size, cy - bob, size * 0.58 * s, -wob, mode)
        if appear > 0.8 and not mode:
            put(img, "❤️", cx, cy - size * 0.36, size * (0.2 + 0.03 * math.sin(t * 8)))
        return
    if prop and style == "silly":
        put(img, item["art"], cx - size * 0.1, cy + bob, size * 0.85 * s, wob * 2, mode)
        put(img, prop, cx + size * 0.36, cy + size * 0.26 - bob * 2, size * 0.5 * pop(appear - 0.3), -wob * 3)
        return
    if style == "music":
        beat = abs(math.sin(t * math.pi * 112 / 60))
        put(img, item["art"], cx, cy - beat * size * 0.08, size * (0.9 + 0.1 * beat) * s, math.sin(t * 5.8) * 12, mode)
        return
    put(img, item["art"], cx, cy + bob, size * s, wob, mode)


@lru_cache(maxsize=8)
def closeup(emoji, r):
    """Một mảng phóng to của hình, nhìn qua ô tròn."""
    base = _art(emoji)
    side = int(min(base.size) * 0.42)
    x, y = (base.width - side) // 2, (base.height - side) // 2
    crop = base.crop((x, y, x + side, y + side)).resize((r * 2, r * 2), Image.BICUBIC)
    out = Image.new("RGBA", (r * 2, r * 2), (255, 255, 255, 255))
    out.alpha_composite(crop)
    mask = Image.new("L", (r * 2, r * 2), 0)
    ImageDraw.Draw(mask).ellipse((0, 0, r * 2 - 1, r * 2 - 1), fill=255)
    out.putalpha(mask)
    ImageDraw.Draw(out).ellipse((0, 0, r * 2 - 1, r * 2 - 1), outline=(90, 70, 160), width=max(8, r // 14))
    return out


@lru_cache(maxsize=4)
def bush(r):
    S = 2
    img = Image.new("RGBA", (r * 5, r * 3), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    for x, y, k, c in ((0.8, 0.95, 0.5, (46, 140, 70)), (1.7, 0.95, 0.5, (46, 140, 70)), (1.25, 0.7, 0.62, (60, 165, 80)),
                       (1.0, 1.05, 0.42, (80, 185, 90)), (1.5, 1.05, 0.42, (80, 185, 90))):
        d.ellipse(((x - k) * r * S, (y - k) * r * S, (x + k) * r * S, (y + k) * r * S), fill=c)
    return img.resize((r * 5 // 2, r * 3 // 2), Image.LANCZOS)


def _hidden(img, ep, it, cx, cy, A, t, reveal):
    style = ep["style"]
    if style == "shadow":
        paste(img, disc(int(A * 0.6)), cx, cy)
        _item(img, ep, it, cx, cy, A * 0.9, t, t, "shadow")
        put(img, "❓", cx + A * 0.45, cy - A * 0.4, A * 0.3, math.sin(t * 8) * 12)
    elif style == "riddle":
        paste(img, disc(int(A * 0.55), (255, 245, 200, 230)), cx, cy)
        put(img, "❓", cx, cy, A * (0.7 + 0.05 * math.sin(t * 5)), math.sin(t * 4) * 10)
    elif style == "zoom":
        paste(img, closeup(it["art"], int(A * 0.5)), cx + math.sin(t * 3) * 12, cy)
    elif style == "hide":
        peek = (0.5 + 0.5 * math.sin(t * 6)) * A * 0.12
        put(img, it["art"], cx, cy - A * 0.05 - peek, A * 0.6)
        paste(img, bush(int(A * 0.55)), cx + math.sin(t * 20) * 6, cy + A * 0.15)
    elif style == "grow":
        put(img, it["prop"], cx, cy, A * (0.6 + 0.2 * t / reveal), math.sin(t * 16) * 8)
        for i in range(6):
            a = t * 5 + i
            put(img, "✨", cx + math.cos(a) * A * 0.5, cy + math.sin(a) * A * 0.5, A * 0.16)
    else:
        put(img, ep["cover"], cx, cy, A * (0.7 + 0.2 * t / reveal), math.sin(t * 30) * 10)


def frame(ep, scene, seg, t, clock, layout="tall", mouth=0):
    """seg: dict(pair, lang, t_pair, t_vi, reveal). t là giây trong cảnh."""
    L = LAYOUTS[layout]
    w, h = L["size"]
    img = background(ep["scene"], w, h).copy()
    particles(img, ep["scene"], clock)
    cx, cy = L["stage"]
    A = L["art"]
    accent = SCENES[ep["scene"]][4]
    kind = scene["kind"]
    items = ep["items"]
    few = items[::max(1, len(items) // 4)][:4]
    paste(img, glow(int(A * 0.75), strength=170), cx, cy)
    pose = "point"

    style = ep["style"]
    if kind == "hook":
        paste(img, ray_frame(int(A * 0.8), int(clock * 8) % 15), cx, cy)
        shake = math.sin(t * 18) * 8 if style in ("box", "shadow") else math.sin(t * 4) * 5
        grow = 0.92 + 0.08 * math.sin(t * 6)
        for i, it in enumerate(few):
            a = clock * 0.8 + i * math.pi / 2
            put(img, it["art"], cx + math.cos(a) * A * 0.62, cy + math.sin(a) * A * 0.5, A * 0.26,
                mode="shadow" if style in chu_de.MYSTERY and not scene.get("intro") else "")
        put(img, ep["cover"], cx, cy, A * 0.85 * grow, shake)
        pose = "wave"
    elif kind == "item":
        it = items[scene["item"]]
        reveal = seg["reveal"]
        if t < reveal:
            _hidden(img, ep, it, cx, cy, A, t, reveal)
            pose = "think"
        else:
            since = t - reveal
            paste(img, ray_frame(int(A * 0.8), int(clock * 8) % 15), cx, cy)
            if style == "ride":
                # Xe chạy vào từ bên phải rồi nhún trên đường.
                enter = max(0, 1 - since / 0.9) ** 2
                put(img, it["art"], cx + enter * w * 0.8 + math.sin(t * 2) * A * 0.06,
                    cy - abs(math.sin(t * 9)) * A * 0.025, A * 0.95, math.sin(t * 9) * 2)
            elif style == "story":
                for j in range(scene["item"]):
                    put(img, items[j]["art"], cx + (j - 1) * A * 0.42, cy - A * 0.5, A * 0.24)
                _item(img, ep, it, cx, cy + A * 0.1, A * 0.85, t, since)
            else:
                _item(img, ep, it, cx, cy, A, t, since + (0.25 if style == "shadow" else 0))
            burst(img, cx, cy, since, A * 0.6)
            if style == "count":
                pos = (cx + A * 0.62, cy - A * 0.52) if layout == "tall" else (115, 230)
                paste(img, pill(str(it["count"]), int(A * 0.16), accent), *pos)
            if style in ("move", "music"):
                pose = "cheer"
    elif kind == "echo":
        it = items[scene["item"]]
        paste(img, ray_frame(int(A * 0.8), int(clock * 8) % 15), cx, cy)
        _item(img, ep, it, cx, cy, A * 0.95, t, t)
        if seg.get("wait") is not None and t >= seg["wait"]:
            # Nhịp chờ bé nhắc lại: ba chấm sáng dần.
            for i in range(3):
                on = t - seg["wait"] >= i * 0.5
                paste(img, disc(18, accent + (255,) if on else (255, 255, 255, 160)), cx + (i - 1) * 60, 640)
            pose = "wave"
    elif kind == "tale":
        # Trang truyện: hình nằm trong khung sách, trôi chậm.
        paste(img, card(440, 440, (150, 100, 60)), cx, cy + 10)
        it = dict(items[scene["item"]], prop="", count=1)
        _item(img, dict(ep, style="story"), it, cx + math.sin(t * 0.8) * 25, cy + 10, 320, t * 0.5, t)
        pose = "wave"
    elif kind in ("truth", "verdict", "name"):
        it = items[scene["item"]]
        calm = dict(it, prop="" if it["prop"] in chu_de.MOTIONS else it["prop"])
        if kind == "verdict":
            paste(img, ray_frame(int(A * 0.8), int(clock * 8) % 15), cx, cy)
            _item(img, ep, calm, cx, cy, A * 0.9, t, 9)
            burst(img, cx, cy, t, A * 0.6)
            mark, color = ("Đúng", (40, 160, 90)) if scene["right"] else ("Sai", (220, 70, 70))
            paste(img, scaled(pill(mark, 48, color), max(0.1, pop(t))), cx, 610)
            pose = "cheer"
        else:
            _item(img, ep, calm, cx, cy, A * 0.9, t, t)
            pose = "think" if kind == "truth" or t < seg["reveal"] else "cheer"
            if kind == "truth" and seg.get("wait") is not None and t >= seg["wait"]:
                left = max(1, 3 - int((t - seg["wait"]) / 0.6))
                paste(img, pill(str(left), 60, (240, 80, 90)), cx, 610)
    elif kind == "parade":
        # Các hình nối đuôi nhau đi qua màn hình.
        i0 = scene["item"]
        for k in (-1, 1):
            j = i0 + k
            if 0 <= j < len(items):
                put(img, items[j]["art"], cx + k * 215, cy + 230 - abs(math.sin(t * 6 + k)) * 20, 110)
        it = dict(items[i0], prop="", count=1)
        slide = max(0, 1 - t / 0.5) ** 2 * 300
        _item(img, dict(ep, style="story"), it, cx + slide, cy - 30 - abs(math.sin(t * 6)) * 25, 300, t, 9)
        pose = "cheer"
    elif kind in ("missing", "found"):
        for i, idx in enumerate(scene["choices"]):
            x, y = 290 + (i % 2) * 250, 235 + (i // 2) * 250
            hit = idx == scene["item"]
            gone = kind == "missing" and hit and t >= seg["reveal"]
            lit = kind == "found" and hit
            s = pop(t - i * 0.1) if kind == "missing" else 1
            if s <= 0.05:
                continue
            paste(img, scaled(disc(112, (255, 240, 150, 255) if lit else (255, 255, 255, 210)), s), x, y)
            if gone:
                put(img, "❓", x, y, 120 * pop(t - seg["reveal"]), math.sin(t * 6) * 10)
            else:
                it = items[idx]
                calm = dict(it, prop="" if it["prop"] in chu_de.MOTIONS else it["prop"])
                k = pop(t) * 1.1 if lit else s
                _item(img, ep, calm, x, y, 150 * k, t + i, 9, "dim" if kind == "found" and not hit else "")
            if lit:
                burst(img, x, y, t, 140)
        if kind == "missing" and seg.get("wait") is not None and t >= seg["wait"]:
            left = max(1, 3 - int((t - seg["wait"]) / 0.8))
            paste(img, scaled(pill(str(left), 60, (240, 80, 90)), 1.15 - 0.4 * ((t - seg["wait"]) % 0.8)), 110, 300)
        pose = "think" if kind == "missing" else "cheer"
    elif kind in ("quiz", "answer"):
        for i, idx in enumerate(scene["choices"]):
            if layout == "tall":
                x, y = ((290, 540), (790, 540), (580, 890))[i]
                r = 165
            else:
                x, y = ((290, 240), (560, 240), (430, 510))[i]
                r = 120
            hit = idx == scene["item"]
            s = pop(t - i * 0.12) if kind == "quiz" else 1
            if s <= 0.05:
                continue
            if kind == "answer" and hit:
                s = 1.2 + 0.05 * math.sin(t * 8)
                paste(img, ray_frame(int(r * 1.8), int(clock * 8) % 15), x, y)
            paste(img, scaled(disc(r, (255, 240, 150, 255) if kind == "answer" and hit else (255, 255, 255, 210)), s), x, y)
            it = items[idx]
            dim = "dim" if kind == "answer" and not hit else ""
            calm = dict(it, prop="" if dim or it["prop"] in chu_de.MOTIONS else it["prop"])
            _item(img, ep, calm, x, y, r * 1.35 * s, t + i, 9, dim)
            if kind == "answer" and hit:
                burst(img, x, y, t, r * 1.3)
        if kind == "quiz" and seg.get("wait") is not None and t >= seg["wait"]:
            left = max(1, 3 - int((t - seg["wait"]) / 0.6))
            frac = ((t - seg["wait"]) % 0.6)
            pos = (880, 960) if layout == "tall" else (600, 620)
            paste(img, scaled(pill(str(left), int(A * 0.17), (240, 80, 90)), 1.15 - 0.5 * frac), *pos)
        pose = "think" if kind == "quiz" else "cheer"
    else:
        paste(img, ray_frame(int(A * 0.8), int(clock * 8) % 15), cx, cy)
        for i, it in enumerate(few):
            x = cx + (i % 2 - 0.5) * A * 0.75
            y = cy + (i // 2 - 0.5) * A * 0.7 - abs(math.sin(t * 5 + i)) * A * 0.06
            put(img, it["art"], x, y, A * 0.55 * pop(t - i * 0.1), math.sin(t * 5 + i) * 8)
        particles(img, "candy", clock * 2)
        pose = "cheer"

    bx, by = L["bunny"]
    hop = abs(math.sin(clock * 6)) * 30 if pose == "cheer" else math.sin(clock * 3) * 6
    blink = (clock % 3.4) > 3.25
    paste(img, bunny(pose, int(clock * 8) % 8, mouth, blink, L["bunny_h"]), bx, by - hop)

    # tiêu đề và tiến độ
    tsize = 50 if layout == "tall" else 34
    label = f"{ep['chapter']}.{ep['part']}" if ep["part"] else str(ep["chapter"])
    head = pill(f"Chặng {label} · {ep['meaning']}", tsize, (110, 70, 200))
    limit = w - 120 if layout == "tall" else 600
    if head.width > limit:
        head = scaled(head, limit / head.width)
    paste(img, head, *L["title"])
    d = ImageDraw.Draw(img, "RGBA")
    done = scene.get("item", -1) if kind == "item" else (-1 if kind == "hook" else 3)
    gap = 56 if layout == "tall" else 40
    for i in range(4 if ep["part"] else 0):
        x = L["dots"][0] + (i - 1.5) * gap
        y = L["dots"][1]
        r = gap * (0.36 if kind == "item" and i == done else 0.26)
        d.ellipse((x - r, y - r, x + r, y + r), fill=(255, 205, 50) if i <= done else (255, 255, 255, 150), outline=WHITE, width=4)

    # thẻ chữ
    x, y, cw, ch = L["card"]
    if seg.get("pair") is not None:
        en, vi = scene["pairs"][seg["pair"]]
        speaking_vi = seg["lang"] == "vi"
        paste(img, card(cw, ch, VI_COLOR if speaking_vi else EN_COLOR), x, y + 5)
        big = kind in ("echo", "name", "parade") or (kind == "item" and seg["pair"] == (1 if style == "riddle" else 0))
        en_img, vi_img, dy_en, dy_vi = captions(en, vi, layout, big)
        paste(img, scaled(en_img, 0.6 + 0.4 * pop(seg["t_pair"], 0.3)), x, y + dy_en)
        if seg["t_vi"] is not None:
            paste(img, scaled(vi_img, 0.6 + 0.4 * pop(seg["t_vi"], 0.3)), x, y + dy_vi)
    elif kind == "missing":
        paste(img, card(cw, ch, accent), x, y + 5)
        a, b, da, db = captions("Remember!", "Nhớ kỹ nhé!", layout, True)
        paste(img, a, x, y + da)
        paste(img, b, x, y + db)
    else:
        paste(img, card(cw, ch, accent), x, y + 5)
        q = text_block("? ? ?", cw - 70, int(ch * 0.6), L["en"], accent)
        paste(img, scaled(q, 1 + 0.06 * math.sin(t * 10)), x, y)
    return img


def thumbnail(eps):
    """Ảnh thu nhỏ riêng cho từng chặng."""
    w, h = 1280, 720
    img = background(eps[0]["scene"], w, h).copy()
    paste(img, ray_frame(560, 3), 820, 440)
    paste(img, glow(420, strength=200), 820, 440)
    picks = [eps[0]["items"][0]["art"], eps[1]["items"][0]["art"], eps[2]["items"][0]["art"]]
    put(img, picks[1], 610, 470, 250, 8)
    put(img, picks[2], 1110, 470, 250, -8)
    put(img, picks[0], 860, 420, 360)
    paste(img, bunny("cheer", 2, 2, False, 500), 240, 460)
    head = text_block(eps[0]["chapter_name"], 1220, 150, 130, (255, 220, 50), 14, (110, 50, 180))
    paste(img, head, 640, 105)
    paste(img, pill(f"Tiếng Anh cho bé · {len(eps) * 4} từ", 50, VI_COLOR), 860, 655)
    return img
