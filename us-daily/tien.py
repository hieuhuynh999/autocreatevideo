"""Một video giải thích tiền, nhà hoặc kinh tế mỗi ngày.

Mỗi câu là một cảnh khác: đồ vật đúng câu đó, và đồ vật chuyển động trong câu.
Nhân vật là hình vẽ riêng. Không chép tranh, mặt, hay logo của kênh khác.
Không bịa số thị trường. Không tự đăng.
"""

from __future__ import annotations

import argparse
import asyncio
import importlib.util
import math
import os
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
NY = ZoneInfo("America/New_York")
W, H = 1280, 720
FPS = 24
INK = (28, 28, 32)
SKIN = (244, 206, 170)
NAVY = (24, 58, 122)
GOLD = (242, 184, 32)
# Mỗi mốc chỉ xuất hiện một lần, theo đúng thứ tự lời thoại.
# Câu nằm giữa hai mốc giữ cảnh của mốc trước, nhưng đổi phòng và phía nhân vật.
CARD_BOARD = (
    ("open", ("here is the number",)),
    ("card", ("card balance", "never falls")),
    ("split", ("divide by twelve", "month rate", "1.67%")),
    ("interest", ("first month of interest", "16.67")),
    ("minimum", ("required minimum", "reduces what you owe", "8.33")),
    ("trap", ("still near", "the trap")),
    ("multiply", ("simple yearly", "one thousand times")),
    ("compound", ("compounds every month", "costs more")),
    ("statement", ("own statement", "something else")),
    ("replay", ("second way",)),
    ("month1", ("month one", "nine hundred ninety-two", "sixty-seven cents")),
    ("month2", ("month two", "barely moves", "speed is slow")),
    ("hundred", ("add one hundred", "one hundred eight")),
    ("drop", ("eight hundred",)),
    ("plot", ("whole plot",)),
    ("rates", ("fourteen percent", "different stories")),
    ("formula", ("the formula stays", "in the margin")),
    ("penalty", ("do not skip", "penalty rate")),
    ("extra", ("the extra payment",)),
    ("both", ("every card",)),
    ("week", ("this week",)),
    ("recap", ("the way we just did",)),
    ("cut", ("cut the balance",)),
    ("autopay", ("autopay", "on a calendar")),
    ("advice", ("not personal", "not a promise")),
)
FUND_BOARD = (
    ("open", ("here is the number",)),
    ("pile", ("your own money", "twenty-four thousand")),
    ("ghost", ("labeled hypothetical", "not a forecast", "seven percent")),
    ("city", ("index fund", "wide list")),
    ("onehouse", ("one stock", "one company can cut")),
    ("folder", ("workplace", "does not tell you which")),
    ("boxes", ("separate the two numbers", "how much of it")),
    ("risk", ("a single stock", "bad tuesday")),
    ("fifty", ("fifty dollars", "six thousand")),
    ("week", ("this week",)),
    ("autopay", ("day after payday", "set the transfer")),
    ("advice", ("not personal", "not a projection")),
)
# Bài 100 đô thêm: thẻ khoảng 20% hay quỹ. Không dùng cảnh thẻ 1.000 đô.
EXTRA_BOARD = (
    ("open", ("here is the number",)),
    ("job", ("one job",)),
    ("leak", ("credit card", "more expensive leak")),
    ("paymin", ("made the minimum",)),
    ("fundbox", ("new fund",)),
    ("buffer", ("tiny cash buffer", "flat tire")),
    ("back", ("highest-interest",)),
    ("avalanche", ("avalanche",)),
    ("week", ("this week",)),
    ("circle", ("highest apr",)),
    ("fiftyextra", ("fifty dollars",)),
    ("keepmin", ("do not skip",)),
    ("advice", ("not personal financial advice",)),
)
# Bài chợ 150 đô/tuần: hóa đơn và túi đồ, không cảnh thẻ.
GROCERY_BOARD = (
    ("gopen", ("here is the number",)),
    ("gmonth", ("four-week", "before restaurants")),
    ("gshare", ("of the paycheck",)),
    ("gcity", ("your city",)),
    ("gown", ("own weekly",)),
    ("gplate", ("restaurant meals",)),
    ("greceipts", ("four receipts",)),
    ("gdivide", ("divide by four",)),
    ("gbls", ("labor statistics",)),
    ("gnation", ("national index",)),
    ("gchange", ("actually change",)),
    ("gweek", ("this week",)),
    ("gnote", ("on your phone",)),
    ("gstranger", ("stranger",)),
    ("gadvice", ("not personal financial advice",)),
)
GROCERY_NAMES = {name for name, _phrases in GROCERY_BOARD}

# Trần 401(k) 2026: số $24,500 ở góc. Không cảnh thẻ, không cảnh chợ.
K401_BOARD = (
    ("kopen", ("here is the number",)),
    ("kexample", ("one example",)),
    ("kdefer", ("elects to defer",)),
    ("kexclude", ("employer adds",)),
    ("ksource", ("internal revenue service",)),
    ("kspare", ("cannot spare",)),
    ("kceiling", ("a ceiling",)),
    ("kweek", ("this week",)),
    ("kadvice", ("not personal financial advice",)),
)
K401_NAMES = {name for name, _phrases in K401_BOARD}

# Trần IRA 2026: 7.500 đô, khoảng 625 đô/tháng. Không cảnh thẻ, không cảnh chợ, không cảnh nhà.
IRA_BOARD = (
    ("iopen", ("here is the number",)),
    ("iexample", ("one example",)),
    ("icombined", ("combined cap",)),
    ("irollover", ("rollover",)),
    ("isource", ("internal revenue service",)),
    ("ifails", ("taxable compensation",)),
    ("iweek", ("this week",)),
    ("iadvice", ("not personal financial advice",)),
)
IRA_NAMES = {name for name, _phrases in IRA_BOARD}

# Chênh 17.000 đô giữa trần 401(k) 24.500 và IRA 7.500. Số $17,000 ở góc.
# Không cảnh thẻ 1.000 đô, không cảnh chợ, không cảnh nhà.
GAP_BOARD = (
    ("dopen", ("here is the number",)),
    ("dexample", ("one example",)),
    ("dceil", ("not a suggestion",)),
    ("dgap", ("two legal caps",)),
    ("dsource", ("internal revenue service",)),
    ("dfails", ("no workplace plan",)),
    ("dweek", ("this week",)),
    ("dadvice", ("not personal financial advice",)),
)
GAP_NAMES = {name for name, _phrases in GAP_BOARD}


def _load(name: str):
    spec = importlib.util.spec_from_file_location(name, ROOT / "us-daily" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def _marks(words):
    """Đổi cảnh đúng lúc câu nói chạm cụm từ, không chờ hết một đoạn 6 giây."""
    full = " ".join(token for _start, _end, token in words)
    sample = full.lower()
    if "two legal caps" in sample or "not a suggestion to contribute" in sample:
        board = GAP_BOARD
    elif "combined cap" in sample or "rollover does not" in sample:
        board = IRA_BOARD
    elif "employee limit" in sample or "elects to defer" in sample:
        board = K401_BOARD
    elif "groceries in a week" in sample:
        board = GROCERY_BOARD
    elif "one hundred extra" in sample or "avalanche" in sample:
        board = EXTRA_BOARD
    elif "card balance" in sample or "the trap" in sample:
        board = CARD_BOARD
    elif "twenty-four thousand" in sample or "index fund" in sample:
        board = FUND_BOARD
    else:
        board = (
            ("open", ("here is the number",)),
            ("week", ("this week",)),
            ("advice", ("not personal financial advice",)),
        )
    spans = []
    cursor = 0
    for index, (_start, _end, token) in enumerate(words):
        spans.append((cursor, index))
        cursor += len(token) + 1
    search_from = 0
    found = []
    for name, phrases in board:
        best_at = None
        best_phrase = ""
        for phrase in phrases:
            at = sample.find(phrase, search_from)
            if at >= 0 and (best_at is None or at < best_at):
                best_at = at
                best_phrase = phrase
        if best_at is None:
            continue
        search_from = best_at + len(best_phrase)
        word_index = 0
        for char_at, index in spans:
            if char_at <= best_at:
                word_index = index
            else:
                break
        start, _end, token = words[word_index]
        found.append((start, name, token))
    if not found and words:
        found.append((words[0][0], "open", words[0][2]))
    return found


def _scene_at(marks, second: float) -> int:
    chosen = 0
    for index, (start, _name, _token) in enumerate(marks):
        if start <= second + 0.04:
            chosen = index
        else:
            break
    return chosen


def _live_line(words, second: float) -> str:
    index = 0
    for word_index, (start, _end, _token) in enumerate(words):
        if start <= second + 0.04:
            index = word_index
        else:
            break
    window = words[max(0, index - 6) : index + 5]
    bits: list[str] = []
    prev_end = None
    for start, end, token in window:
        gap = 0.0 if prev_end is None else start - prev_end
        new_sentence = bits and gap > 0.35 and token[:1].isupper() and not token.isupper()
        if new_sentence:
            bits.append(". " + token)
        elif bits:
            bits.append(" " + token)
        else:
            bits.append(token)
        prev_end = end
    return "".join(bits)


def _text(draw, xy, text, font, fill) -> None:
    draw.text(xy, text, font=font, fill=fill, anchor="lt")


def _coin(draw, x, y, radius=22) -> None:
    draw.ellipse((x, y, x + radius * 2, y + radius * 2), fill=GOLD, outline=(120, 78, 0), width=4)
    draw.ellipse((x + 6, y + 6, x + radius * 2 - 6, y + radius * 2 - 6), outline=(160, 110, 20), width=3)


def _hand(draw, x: float, y: float) -> None:
    draw.ellipse((x - 16, y - 16, x + 16, y + 16), fill=SKIN, outline=INK, width=3)


def _arm(draw, start, end) -> None:
    draw.line((*start, *end), fill=NAVY, width=18)
    _hand(draw, end[0], end[1])


def _wallet(draw, x, y, opened: float) -> None:
    opened = max(0.0, min(1.0, opened))
    draw.rounded_rectangle((x, y + 36, x + 210, y + 150), radius=14, fill=(122, 74, 42), outline=INK, width=4)
    flap = y + 48 - int(70 * opened)
    draw.polygon([(x + 8, y + 56), (x + 202, y + 56), (x + 184, flap), (x + 26, flap)], fill=(92, 52, 28), outline=INK)
    if opened > 0.25:
        lift = int(36 * opened)
        draw.rounded_rectangle((x + 46, y + 48 - lift, x + 164, y + 100), radius=6, fill=(78, 150, 96), outline=INK, width=3)


def _hits(box, other) -> bool:
    return box[0] < other[2] and box[2] > other[0] and box[1] < other[3] and box[3] > other[1]


def _marker(draw, start, end) -> None:
    """Cây bút to: thân, vòng vàng, kẹp, và ngòi sắt."""
    x0, y0 = start
    x1, y1 = end
    dx, dy = x1 - x0, y1 - y0
    dist = math.hypot(dx, dy) or 1
    ux, uy = dx / dist, dy / dist
    px, py = -uy * 16, ux * 16
    neck = (x1 - ux * 34, y1 - uy * 34)
    draw.polygon(
        [
            (x0 + px, y0 + py),
            (neck[0] + px * 0.8, neck[1] + py * 0.8),
            (neck[0] - px * 0.8, neck[1] - py * 0.8),
            (x0 - px, y0 - py),
        ],
        fill=(32, 48, 92),
        outline=INK,
    )
    band = (neck[0] - ux * 18, neck[1] - uy * 18)
    draw.line((band[0] + px, band[1] + py, band[0] - px, band[1] - py), fill=GOLD, width=8)
    clip = (x0 + ux * 22 + px * 0.15, y0 + uy * 22 + py * 0.15)
    draw.line((clip[0], clip[1], clip[0] + ux * 48, clip[1] + uy * 48), fill=(226, 226, 232), width=4)
    draw.polygon(
        [(x1, y1), (neck[0] + px * 0.45, neck[1] + py * 0.45), (neck[0] - px * 0.45, neck[1] - py * 0.45)],
        fill=(176, 182, 190),
        outline=INK,
    )
    draw.line((neck[0], neck[1], x1, y1), fill=(40, 40, 44), width=2)
    for finger in range(3):
        along = 18 + finger * 16
        fx, fy = x0 + ux * along, y0 + uy * along
        draw.ellipse((fx - 9, fy - 9, fx + 9, fy + 9), fill=SKIN, outline=INK, width=2)


def _host(draw, tip_x: float, tip_y: float, second: float) -> None:
    """Người nhỏ đứng bên hình, tay trái giữ giấy, tay phải cầm bút chạm nét."""
    step = int(18 * math.sin(second * 8))
    sway = int(8 * math.sin(second * 5))
    sprite = Image.new("RGBA", (280, 300), (0, 0, 0, 0))
    pen = ImageDraw.Draw(sprite)
    x, y = 24, 8
    pen.ellipse((x + 24, y + 246, x + 112, y + 268), fill=(120, 90, 60, 255))
    pen.rounded_rectangle((x + 30 + step, y + 168, x + 58 + step, y + 248), radius=8, fill=(32, 40, 72, 255))
    pen.rounded_rectangle((x + 74 - step, y + 168, x + 102 - step, y + 248), radius=8, fill=(32, 40, 72, 255))
    pen.ellipse((x + 22 + step, y + 232, x + 66 + step, y + 256), fill=(28, 28, 32, 255))
    pen.ellipse((x + 68 - step, y + 232, x + 112 - step, y + 256), fill=(28, 28, 32, 255))
    pen.rounded_rectangle((x + 18, y + 78, x + 116, y + 186), radius=18, fill=(*NAVY, 255), outline=(*INK, 255), width=4)
    pen.polygon([(x + 60, y + 86), (x + 78, y + 86), (x + 69, y + 138)], fill=(196, 42, 48, 255))
    _arm(pen, (x + 28, y + 118), (x - 8, y + 168 - step))
    hand = (x + 176, y + 128 + sway)
    _arm(pen, (x + 108, y + 112), hand)
    pen.ellipse((x + 8, y + 48, x + 28, y + 72), fill=(*SKIN, 255), outline=(*INK, 255), width=3)
    pen.ellipse((x + 106, y + 48, x + 126, y + 72), fill=(*SKIN, 255), outline=(*INK, 255), width=3)
    pen.ellipse((x + 30, y + 6, x + 104, y + 88), fill=(*SKIN, 255), outline=(*INK, 255), width=4)
    pen.pieslice((x + 30, y + 2, x + 104, y + 58), 200, 340, fill=(*INK, 255))
    if (second % 3.4) < 0.12:
        pen.line((x + 46, y + 44, x + 62, y + 44), fill=(*INK, 255), width=3)
        pen.line((x + 72, y + 44, x + 88, y + 44), fill=(*INK, 255), width=3)
    else:
        pen.ellipse((x + 48, y + 38, x + 60, y + 50), fill=(*INK, 255))
        pen.ellipse((x + 74, y + 38, x + 86, y + 50), fill=(*INK, 255))
    pen.arc((x + 52, y + 52, x + 84, y + 74), 15, 165, fill=(150, 70, 60, 255), width=3)
    scale = 0.7
    frame = sprite.resize((int(280 * scale), int(300 * scale)), Image.Resampling.NEAREST)
    width, height = frame.size
    hx, hy = hand[0] * scale, hand[1] * scale
    nib_x = tip_x + 4 * math.sin(second * 16)
    nib_y = tip_y + 3 * math.cos(second * 16)
    letters = (tip_x - 24, tip_y - 78, tip_x + 190, tip_y + 8)
    paste_x = int(max(8, min(900, nib_x - hx - 96)))
    paste_y = int(min(350, max(letters[3] + 6, nib_y - hy + 78)))
    if _hits((paste_x, paste_y, paste_x + width, paste_y + height), letters):
        paste_x = int(max(8, letters[0] - width - 18))
        paste_y = int(min(350, max(paste_y, letters[3] + 10)))
    draw._image.paste(frame, (paste_x, paste_y), frame)
    _marker(draw, (paste_x + hx, paste_y + hy), (nib_x, nib_y))


def _trace(x, y, width, height, unit: float):
    width, height = float(width), float(height)
    dist = max(0.0, min(1.0, unit)) * 2 * (width + height)
    if dist <= width:
        return x + dist, y
    dist -= width
    if dist <= height:
        return x + width, y + dist
    dist -= height
    if dist <= width:
        return x + width - dist, y + height
    return x, y + height - (dist - width)


def _room(draw, index: int) -> None:
    skies = ((176, 214, 242), (255, 220, 186), (214, 228, 196), (186, 198, 232), (255, 236, 214), (230, 214, 228))
    floors = ((214, 186, 146), (168, 188, 150), (196, 176, 150), (150, 170, 190), (210, 170, 140), (180, 160, 170))
    draw.rectangle((0, 0, W, 460), fill=skies[index % 6])
    draw.rectangle((0, 460, W, H), fill=floors[index % 6])
    draw.rounded_rectangle((180, 36, 1220, 530), radius=18, fill=(255, 252, 246), outline=INK, width=5)
    host_right = index % 2 == 1
    if index % 3 == 0:
        left = 40 if host_right else 980
        draw.rectangle((left, 70, left + 240, 280), outline=INK, width=6, fill=(232, 244, 255))
        draw.line((left + 120, 70, left + 120, 280), fill=INK, width=4)
        draw.line((left, 175, left + 240, 175), fill=INK, width=4)
    elif index % 3 == 1:
        sun = 40 if host_right else 1040
        draw.ellipse((sun, 36, sun + 150, 186), fill=(255, 214, 80), outline=INK, width=4)
    else:
        bush = 980 if host_right else 40
        draw.rectangle((bush, 80, bush + 180, 300), fill=(90, 120, 90), outline=INK, width=4)


def _card(draw, x, y, label, font) -> None:
    draw.rounded_rectangle((x, y, x + 340, y + 200), radius=18, fill=(36, 92, 176), outline=INK, width=5)
    draw.rounded_rectangle((x + 24, y + 28, x + 90, y + 72), radius=8, fill=GOLD)
    draw.rectangle((x, y + 100, x + 340, y + 132), fill=INK)
    _text(draw, (x + 24, y + 146), label, font, (255, 255, 255))


def _column(draw, x, base, height, width, fill, label, font) -> None:
    height = max(8, int(height))
    draw.rounded_rectangle((x, base - height, x + width, base), radius=10, fill=fill, outline=INK, width=4)
    _text(draw, (x, base - height - 36), label, font, INK)


def _caption(draw, font, text: str) -> None:
    draw.rounded_rectangle((40, 600, 1240, 700), radius=16, fill=(16, 16, 18))
    lines, current = [], ""
    for word in text.split():
        trial = word if not current else f"{current} {word}"
        if font.getlength(trial) > 1140 and current:
            lines.append(current)
            current = word
        else:
            current = trial
    if current:
        lines.append(current)
    for row, line in enumerate(lines[:2]):
        _text(draw, (64, 612 + row * 40), line, font, (255, 255, 255))


def _pen_tip(name: str, unit: float, second: float):
    unit = max(0.0, min(1.0, unit))
    if name == "open":
        return (500 + 180 * unit, 230)
    if name == "card":
        if unit < 0.4:
            return (230, 250 + 80 * (unit / 0.4))
        return (640, 130 + 170 * ((unit - 0.4) / 0.6))
    if name == "replay":
        return _trace(280 + 220 * unit, 140, 340, 200, unit)
    if name == "split":
        month = int(second * 2) % 12
        column, row = month % 6, month // 6
        return (405 + column * 110, 140 + row * 150)
    if name == "interest":
        return (640, 122 + 220 * unit)
    if name == "minimum":
        slot = min(2, int(unit * 3))
        heights = (80 + 140 * unit, 40 + 180 * unit, 20 + 50 * unit)
        return ((660, 860, 1060)[slot], 506 - heights[slot])
    if name == "trap":
        return (300 + 180 * unit, 175)
    if name == "multiply":
        return (300 + min(2, int(unit * 3)) * 230, 250)
    if name == "compound":
        return (600 + 40 * unit, 280)
    if name == "statement":
        return (450 + 420 * unit, 190)
    if name == "month1":
        return (380 + 160 * min(1, unit * 1.6), 280)
    if name == "month2":
        angle = -1.2 + second * 0.35
        return (400 + 70 * math.cos(angle), 220 + 70 * math.sin(angle))
    if name == "hundred":
        return (286 + 280 * unit, 266)
    if name == "drop":
        return (720, 500 - (300 - 140 * unit))
    if name == "plot":
        ring = 70 + 16 * math.sin(second * 5)
        return (610 + ring * math.cos(second * 4), 270 + ring * math.sin(second * 4))
    if name == "rates":
        return (870, 250 + 10 * math.sin(second * 8))
    if name == "formula":
        return (400 + min(2, int(unit * 3)) * 300, 250)
    if name == "penalty":
        return (520 + 10 * math.sin(second * 18), 250)
    if name == "extra":
        return (640 + 40 * math.sin(second * 3), 250)
    if name == "recap":
        item = int(second) % 3
        return (410 + item * 280, 230 + 12 * math.sin(second * 3))
    if name == "pile":
        item = int(second * 3) % 4
        y = 360 - ((second * 50 + item * 40) % 220)
        return (436 + item * 70, y)
    if name == "ghost":
        return (640, 460 - 240 * unit)
    if name == "city":
        item = min(7, int(unit * 8))
        height = (40 + item * 28) * min(1, unit + 0.2)
        return (370 + item * 80, 460 - height)
    if name == "onehouse":
        return (660 + 8 * math.sin(second * 10), 180)
    if name == "folder":
        return (620, 210 - 70 * (1 - unit))
    if name == "boxes":
        return (880, 260)
    if name == "risk":
        crack = 200 * unit
        return (690 + crack / 5, 180 + crack)
    if name == "fifty":
        return (770, 480 - (70 + 160 * unit))
    if name == "both":
        item = 0 if unit < 0.55 else 1
        return (500 + item * 280, 210)
    if name == "week":
        return (405 + int(unit * 6) * 110, 170)
    if name == "autopay":
        return (540 + 260 * unit, 290)
    if name == "cut":
        return (600, 500 - (300 - 160 * unit))
    if name == "job":
        return (640, 280)
    if name == "leak":
        return (930, 300)
    if name == "paymin":
        return (700 + 160 * unit, 250)
    if name == "fundbox":
        return (820, 240)
    if name == "buffer":
        return (900, 300)
    if name == "back":
        return (700, 300)
    if name == "avalanche":
        return (880, 200)
    if name == "circle":
        return (660, 290)
    if name == "fiftyextra":
        return (620, 260)
    if name == "keepmin":
        return (450, 300)
    if name == "advice":
        return (700, 280)
    spot = _gap_tip(name, unit)
    if spot is not None:
        return spot
    spot = _ira_tip(name, unit)
    if spot is not None:
        return spot
    spot = _k401_tip(name, unit)
    if spot is not None:
        return spot
    spot = _grocery_tip(name, unit)
    if spot is not None:
        return spot
    return (500 + 380 * unit, 330)


def _slip(draw, x, y, font, label: str) -> None:
    draw.rounded_rectangle((x, y, x + 140, y + 200), radius=6, fill=(255, 252, 242), outline=INK, width=4)
    for row in range(4):
        draw.rectangle((x + 16, y + 28 + row * 28, x + 124, y + 40 + row * 28), fill=(214, 206, 190))
    _text(draw, (x + 16, y + 156), label, font, INK)


def _sack(draw, x: float, y: float) -> None:
    draw.polygon(
        [(x, y + 36), (x + 36, y), (x + 150, y), (x + 186, y + 36), (x + 170, y + 210), (x + 16, y + 210)],
        fill=(46, 140, 78),
        outline=INK,
    )
    draw.arc((x + 55, y - 34, x + 130, y + 30), 200, 340, fill=INK, width=6)


def _grocery_tip(name: str, unit: float):
    if name == "gopen":
        return (430, 250)
    if name == "gmonth":
        return (240 + int(unit * 3) * 200, 240)
    if name == "gshare":
        return (280 + 120 * unit, 270)
    if name == "gcity":
        return (420, 280)
    if name == "gown":
        return (620, 240)
    if name == "gplate":
        return (640, 300)
    if name == "greceipts":
        return (260 + int(unit * 3) * 220, 250)
    if name == "gdivide":
        return (860, 280)
    if name == "gbls":
        return (400, 300)
    if name == "gnation":
        return (780, 280)
    if name == "gchange":
        return (520, 300)
    if name == "gweek":
        return (300 + int(unit * 3) * 200, 240)
    if name == "gnote":
        return (640, 280)
    if name == "gstranger":
        return (860, 280)
    if name == "gadvice":
        return (700, 280)
    return None


def _grocery_act(draw, fonts, name: str, unit: float, second: float, number: str) -> None:
    if name == "gopen":
        _sack(draw, 240, 160)
        _text(draw, (500, 180), number, fonts["number"], (186, 48, 36))
        _text(draw, (500, 290), "one grocery week", fonts["small"], INK)
    elif name == "gmonth":
        for item in range(4):
            x = 180 + item * 250
            fill = GOLD if item <= int(unit * 3) else (255, 255, 255)
            draw.rounded_rectangle((x, 170, x + 210, 360), radius=12, fill=fill, outline=INK, width=4)
            _text(draw, (x + 28, 230), f"week {item + 1}", fonts["small"], INK)
        _text(draw, (180, 400), "before restaurants", fonts["small"], NAVY)
    elif name == "gshare":
        draw.rounded_rectangle((200, 230, 1080, 340), radius=14, fill=(226, 226, 230), outline=INK, width=4)
        slice_w = int(180 * unit) + 20
        draw.rounded_rectangle((200, 230, 200 + slice_w, 340), radius=14, fill=(46, 140, 78), outline=INK, width=4)
        _text(draw, (210, 160), "15% of the paycheck", fonts["small"], INK)
        _text(draw, (210, 380), "groceries", fonts["small"], (36, 110, 64))
    elif name == "gcity":
        for item in range(7):
            height = 80 + item * 28
            draw.rectangle((220 + item * 120, 460 - height, 300 + item * 120, 460), fill=(120, 168, 196), outline=INK, width=3)
        _text(draw, (360, 140), "not your city", fonts["mid"], INK)
    elif name == "gown":
        draw.rounded_rectangle((360, 140, 980, 470), radius=12, fill=(255, 248, 220), outline=INK, width=5)
        draw.rectangle((360, 140, 980, 200), fill=(46, 140, 78))
        _text(draw, (400, 240), "your own weekly number", fonts["small"], INK)
        _text(draw, (400, 320), number, fonts["mid"], (186, 48, 36))
    elif name == "gplate":
        draw.ellipse((430, 150, 850, 500), fill=(255, 248, 230), outline=INK, width=6)
        draw.line((500, 210, 780, 440), fill=(186, 48, 36), width=12)
        draw.line((780, 210, 500, 440), fill=(186, 48, 36), width=12)
        _text(draw, (250, 110), "restaurants stay out", fonts["small"], INK)
    elif name == "greceipts":
        for item in range(4):
            _slip(draw, 180 + item * 250, 150, fonts["small"], f"#{item + 1}")
    elif name == "gdivide":
        for item in range(4):
            _slip(draw, 120 + item * 160, 170, fonts["small"], "")
        draw.line((760, 270, 900, 270), fill=INK, width=8)
        draw.polygon([(900, 250), (960, 270), (900, 290)], fill=INK)
        _text(draw, (980, 240), "÷ 4", fonts["mid"], INK)
    elif name == "gbls":
        draw.rounded_rectangle((180, 150, 640, 480), radius=12, fill=(255, 255, 255), outline=INK, width=4)
        _text(draw, (210, 170), "national index", fonts["small"], NAVY)
        points = [(230, 400), (320, 360), (410, 380), (500, 300), (580, 250)]
        draw.line(points[: max(2, int(2 + unit * 3))], fill=(36, 92, 176), width=6)
        _slip(draw, 820, 180, fonts["small"], "yours")
    elif name == "gnation":
        draw.rounded_rectangle((180, 180, 580, 460), radius=14, fill=(226, 236, 246), outline=INK, width=4)
        _text(draw, (230, 280), "the country", fonts["small"], NAVY)
        _slip(draw, 760, 180, fonts["small"], "your bill")
    elif name == "gchange":
        _slip(draw, 280, 160, fonts["small"], "food")
        pen_x = 500 + int(280 * unit)
        draw.line((pen_x, 180, pen_x + 30, 250), fill=(30, 30, 30), width=6)
        draw.polygon([(pen_x + 24, 236), (pen_x + 60, 270), (pen_x + 8, 258)], fill=GOLD)
        _text(draw, (620, 360), "you can change this", fonts["small"], INK)
    elif name == "gweek":
        for item in range(4):
            x = 160 + item * 260
            fill = GOLD if item == int(unit * 3) else (255, 252, 242)
            draw.rounded_rectangle((x, 160, x + 220, 420), radius=10, fill=fill, outline=INK, width=4)
            _text(draw, (x + 24, 250), "receipt", fonts["small"], INK)
        _text(draw, (160, 460), "add the last four", fonts["small"], NAVY)
    elif name == "gnote":
        draw.rounded_rectangle((500, 110, 800, 530), radius=28, fill=(32, 32, 36), outline=INK, width=5)
        draw.rounded_rectangle((524, 160, 776, 470), radius=8, fill=(255, 252, 242))
        _text(draw, (548, 210), "your week", fonts["small"], INK)
        _text(draw, (548, 280), number, fonts["mid"], (186, 48, 36))
    elif name == "gstranger":
        draw.rounded_rectangle((160, 170, 560, 430), radius=12, fill=(255, 230, 230), outline=INK, width=4)
        _text(draw, (220, 250), "a stranger", fonts["small"], (186, 48, 36))
        draw.line((200, 200, 520, 400), fill=(186, 48, 36), width=8)
        draw.rounded_rectangle((700, 170, 1120, 430), radius=12, fill=(220, 242, 220), outline=INK, width=4)
        _text(draw, (780, 250), "your note", fonts["small"], (36, 120, 70))
    else:
        draw.rounded_rectangle((420, 160, 980, 360), radius=16, fill=(255, 248, 230), outline=INK, width=5)
        _text(draw, (470, 210), "an example", fonts["mid"], INK)
        _text(draw, (470, 270), "not a promise", fonts["small"], (120, 50, 40))
        draw.line((470, 320, 470 + int(420 * unit), 320), fill=(120, 50, 40), width=6)


def _k401_tip(name: str, unit: float):
    if name == "kopen":
        return (360 + 80 * unit, 240)
    if name == "kexample":
        return (280 + int(unit * 2) * 280, 220)
    if name == "kdefer":
        return (420 + 360 * unit, 280)
    if name == "kexclude":
        return (360 + int(unit) * 420, 240)
    if name == "ksource":
        return (480 + 360 * unit, 200)
    if name == "kspare":
        return (420, 260)
    if name == "kceiling":
        return (640, 150 + 80 * unit)
    if name == "kweek":
        return (520 + 280 * unit, 240)
    if name == "kadvice":
        return (700, 280)
    return None


def _k401_act(draw, fonts, name: str, unit: float, second: float, number: str) -> None:
    if name == "kopen":
        _text(draw, (180, 150), number, fonts["number"], (186, 48, 36))
        _text(draw, (560, 210), "2026 employee limit", fonts["small"], INK)
        for month in range(12):
            x = 160 + (month % 6) * 110
            y = 340 + (month // 6) * 90
            fill = GOLD if month == int(unit * 11) else (255, 255, 255)
            draw.rounded_rectangle((x, y, x + 90, y + 70), radius=8, fill=fill, outline=INK, width=3)
        _text(draw, (560, 500), "about 2,042 a month", fonts["small"], NAVY)
    elif name == "kexample":
        labels = ("lease", "statement", "tax bill")
        for item, label in enumerate(labels):
            x = 180 + item * 280
            draw.rounded_rectangle((x, 150, x + 230, 420), radius=12, fill=(255, 252, 242), outline=INK, width=4)
            _text(draw, (x + 24, 190), label, fonts["small"], INK)
            if unit > 0.2 + item * 0.2:
                draw.line((x + 30, 240, x + 190, 380), fill=(186, 48, 36), width=8)
                draw.line((x + 190, 240, x + 30, 380), fill=(186, 48, 36), width=8)
        _text(draw, (180, 460), "one household example", fonts["small"], NAVY)
    elif name == "kdefer":
        draw.rounded_rectangle((160, 180, 460, 400), radius=14, fill=(255, 248, 230), outline=INK, width=4)
        _text(draw, (200, 250), "you defer", fonts["small"], INK)
        draw.line((470, 290, 620 + int(40 * unit), 290), fill=NAVY, width=8)
        draw.polygon([(660, 260), (740, 290), (660, 320)], fill=NAVY)
        draw.rounded_rectangle((760, 160, 1100, 420), radius=12, fill=(232, 214, 160), outline=INK, width=4)
        _text(draw, (820, 240), "the plan", fonts["small"], INK)
        _text(draw, (800, 310), number, fonts["small"], (186, 48, 36))
    elif name == "kexclude":
        for item, label in enumerate(("employer $", "age 50+")):
            x = 200 + item * 420
            draw.rounded_rectangle((x, 160, x + 340, 400), radius=14, fill=(255, 236, 232), outline=INK, width=4)
            _text(draw, (x + 40, 220), label, fonts["small"], INK)
            draw.line((x + 40, 280, x + 280, 360), fill=(186, 48, 36), width=8)
        _text(draw, (200, 440), "outside this employee cap", fonts["small"], NAVY)
    elif name == "ksource":
        draw.rounded_rectangle((280, 120, 980, 500), radius=12, fill=(255, 252, 242), outline=INK, width=5)
        _text(draw, (360, 180), "IRS notice", fonts["mid"], NAVY)
        _text(draw, (360, 260), "IR-2025-111", fonts["mid"], INK)
        pen_x = 360 + int(400 * unit)
        draw.line((pen_x, 340, pen_x + 50, 430), fill=(30, 30, 30), width=6)
        draw.polygon([(pen_x + 40, 410), (pen_x + 80, 450), (pen_x + 24, 430)], fill=GOLD)
    elif name == "kspare":
        _column(draw, 280, 480, 90 + 20 * math.sin(second * 2), 160, (180, 180, 190), "paycheck", fonts["small"])
        _column(draw, 620, 480, 280, 180, (186, 48, 36), "2,042", fonts["small"])
        _text(draw, (240, 120), "cannot spare the monthly slice", fonts["small"], INK)
    elif name == "kceiling":
        y = 140
        draw.rectangle((160, y, 1100, y + 28), fill=(24, 58, 122))
        _text(draw, (180, y + 50), "a ceiling, not a bill", fonts["mid"], INK)
        draw.rounded_rectangle((220, 280, 560, 500), radius=12, fill=(255, 252, 242), outline=INK, width=4)
        _text(draw, (280, 340), "bill", fonts["small"], INK)
        draw.line((250, 310, 530, 470), fill=(186, 48, 36), width=8)
        _text(draw, (640, 340), number, fonts["mid"], (186, 48, 36))
    elif name == "kweek":
        draw.rounded_rectangle((160, 140, 700, 500), radius=12, fill=(255, 252, 242), outline=INK, width=5)
        _text(draw, (210, 190), "last year's deferral", fonts["small"], INK)
        _text(draw, (210, 270), number, fonts["mid"], (186, 48, 36))
        pen_x = 220 + int(300 * unit)
        draw.line((pen_x, 360, pen_x + 36, 440), fill=(30, 30, 30), width=6)
        draw.rounded_rectangle((760, 180, 1140, 420), radius=12, fill=(255, 230, 220), outline=INK, width=4)
        _text(draw, (800, 230), "rent late?", fonts["small"], (186, 48, 36))
        _text(draw, (800, 300), "do not raise", fonts["small"], INK)
    else:
        draw.rounded_rectangle((300, 180, 1000, 420), radius=16, fill=(255, 248, 230), outline=INK, width=5)
        _text(draw, (360, 240), "an example", fonts["mid"], INK)
        _text(draw, (360, 320), "not personal advice", fonts["small"], (120, 50, 40))


def _ira_tip(name: str, unit: float):
    if name == "iopen":
        return (420 + 280 * unit, 250)
    if name == "iexample":
        return (280 + int(unit * 2) * 280, 220)
    if name == "icombined":
        return (360 + 420 * unit, 260)
    if name == "irollover":
        return (300 + 500 * unit, 240)
    if name == "isource":
        return (480 + 360 * unit, 200)
    if name == "ifails":
        return (420 + 280 * unit, 260)
    if name == "iweek":
        return (240 + int(unit * 5) * 150, 220)
    if name == "iadvice":
        return (700, 280)
    return None


def _jar(draw, x, y, label, font, fill) -> None:
    draw.rounded_rectangle((x, y + 36, x + 180, y + 230), radius=18, fill=fill, outline=INK, width=4)
    draw.ellipse((x + 28, y, x + 152, y + 48), outline=INK, width=4, fill=(255, 252, 246))
    _text(draw, (x + 18, y + 170), label, font, INK)


def _ira_act(draw, fonts, name: str, unit: float, second: float, number: str) -> None:
    if name == "iopen":
        _jar(draw, 160, 140, "traditional", fonts["small"], (186, 220, 240))
        _jar(draw, 400, 140, "Roth", fonts["small"], (255, 228, 170))
        _text(draw, (680, 160), number, fonts["number"], (186, 48, 36))
        _text(draw, (680, 270), "2026 IRA limit", fonts["small"], INK)
        for month in range(12):
            x = 680 + (month % 6) * 70
            y = 360 + (month // 6) * 70
            fill = GOLD if month == int(second) % 12 else (255, 255, 255)
            draw.rounded_rectangle((x, y, x + 58, y + 52), radius=6, fill=fill, outline=INK, width=3)
        _text(draw, (680, 510), "about 625 a month", fonts["small"], NAVY)
    elif name == "iexample":
        labels = ("lease", "statement", "tax bill")
        for item, label in enumerate(labels):
            x = 180 + item * 280
            draw.rounded_rectangle((x, 150, x + 230, 420), radius=12, fill=(255, 252, 242), outline=INK, width=4)
            _text(draw, (x + 24, 190), label, fonts["small"], INK)
            if unit > 0.2 + item * 0.2:
                draw.line((x + 30, 240, x + 190, 380), fill=(186, 48, 36), width=8)
                draw.line((x + 190, 240, x + 30, 380), fill=(186, 48, 36), width=8)
        _text(draw, (180, 460), "not your papers", fonts["small"], NAVY)
    elif name == "icombined":
        _jar(draw, 140, 150, "traditional", fonts["small"], (186, 220, 240))
        _jar(draw, 360, 150, "Roth", fonts["small"], (255, 228, 170))
        draw.line((540, 280, 680 + int(40 * unit), 280), fill=NAVY, width=8)
        draw.polygon([(720, 250), (800, 280), (720, 310)], fill=NAVY)
        draw.rounded_rectangle((820, 140, 1160, 420), radius=16, fill=(255, 248, 230), outline=INK, width=5)
        _text(draw, (860, 180), "one cap", fonts["small"], INK)
        _text(draw, (860, 250), number, fonts["mid"], (186, 48, 36))
        _text(draw, (180, 460), "age 50 or older is a different limit", fonts["small"], NAVY)
    elif name == "irollover":
        draw.rounded_rectangle((140, 160, 460, 400), radius=14, fill=(230, 236, 246), outline=INK, width=4)
        _text(draw, (190, 220), "rollover", fonts["small"], INK)
        draw.line((480, 280, 640, 180 + int(40 * math.sin(second * 4))), fill=(186, 48, 36), width=8)
        _text(draw, (500, 120), "does not count", fonts["small"], (186, 48, 36))
        draw.rounded_rectangle((760, 150, 1160, 360), radius=14, fill=(255, 248, 230), outline=INK, width=4)
        _text(draw, (820, 190), "IRA cap", fonts["small"], INK)
        _text(draw, (820, 250), number, fonts["mid"], (186, 48, 36))
        draw.rounded_rectangle((760, 390, 1160, 520), radius=12, fill=(232, 232, 238), outline=INK, width=4)
        _text(draw, (800, 430), "401(k): other cap", fonts["small"], NAVY)
    elif name == "isource":
        draw.rounded_rectangle((280, 120, 980, 500), radius=12, fill=(255, 252, 242), outline=INK, width=5)
        _text(draw, (360, 180), "IRS page", fonts["mid"], NAVY)
        _text(draw, (360, 260), "IRA limits, 2026", fonts["mid"], INK)
        pen_x = 360 + int(400 * unit)
        draw.line((pen_x, 340, pen_x + 50, 430), fill=(30, 30, 30), width=6)
        draw.polygon([(pen_x + 40, 410), (pen_x + 80, 450), (pen_x + 24, 430)], fill=GOLD)
    elif name == "ifails":
        _column(draw, 220, 480, 120 + 16 * math.sin(second * 2), 180, (180, 180, 190), "earned", fonts["small"])
        _column(draw, 620, 480, 300, 200, (186, 48, 36), number, fonts["small"])
        _text(draw, (200, 110), "cannot put in more than you earned", fonts["small"], INK)
    elif name == "iweek":
        for item in range(6):
            x = 160 + item * 160
            fill = GOLD if item == int(unit * 5) else (255, 255, 255)
            draw.rounded_rectangle((x, 160, x + 130, 280), radius=8, fill=fill, outline=INK, width=3)
            _text(draw, (x + 28, 200), "pay", fonts["small"], INK)
        _text(draw, (200, 340), "7,500 divided by paychecks left", fonts["small"], INK)
        _text(draw, (200, 410), "compare with 625 a month", fonts["small"], NAVY)
    else:
        draw.rounded_rectangle((300, 180, 1000, 420), radius=16, fill=(255, 248, 230), outline=INK, width=5)
        _text(draw, (360, 240), "an example", fonts["mid"], INK)
        _text(draw, (360, 320), "not personal advice", fonts["small"], (120, 50, 40))


def _gap_tip(name: str, unit: float):
    if name == "dopen":
        return (220 + 520 * unit, 250)
    if name == "dexample":
        return (280 + int(unit * 2) * 280, 220)
    if name == "dceil":
        return (240 + 480 * unit, 180)
    if name == "dgap":
        return (480 + 200 * unit, 280)
    if name == "dsource":
        return (480 + 360 * unit, 200)
    if name == "dfails":
        return (360 + 400 * unit, 240)
    if name == "dweek":
        return (280 + 420 * unit, 260)
    if name == "dadvice":
        return (700, 280)
    return None


def _cross(draw, x0, y0, x1, y1) -> None:
    draw.line((x0, y0, x1, y1), fill=(186, 48, 36), width=8)
    draw.line((x1, y0, x0, y1), fill=(186, 48, 36), width=8)


def _gap_act(draw, fonts, name: str, unit: float, second: float, number: str) -> None:
    if name == "dopen":
        draw.rounded_rectangle((120, 150, 520, 420), radius=16, fill=(232, 214, 160), outline=INK, width=4)
        _text(draw, (160, 190), "401(k)", fonts["small"], INK)
        _text(draw, (160, 260), "$24,500", fonts["mid"], (186, 48, 36))
        draw.rounded_rectangle((560, 190, 900, 380), radius=16, fill=(186, 220, 240), outline=INK, width=4)
        _text(draw, (600, 210), "IRA", fonts["small"], INK)
        _text(draw, (600, 270), "$7,500", fonts["mid"], NAVY)
        _text(draw, (160, 460), "the gap", fonts["small"], INK)
        _text(draw, (360, 450), number, fonts["mid"], (186, 48, 36))
    elif name == "dexample":
        labels = ("lease", "statement", "tax bill")
        for item, label in enumerate(labels):
            x = 180 + item * 280
            draw.rounded_rectangle((x, 150, x + 230, 420), radius=12, fill=(255, 252, 242), outline=INK, width=4)
            _text(draw, (x + 24, 190), label, fonts["small"], INK)
            if unit > 0.2 + item * 0.2:
                _cross(draw, x + 30, 240, x + 190, 380)
        _text(draw, (180, 460), "not your papers", fonts["small"], NAVY)
    elif name == "dceil":
        draw.rectangle((140, 140, 1100, 168), fill=NAVY)
        draw.rectangle((140, 210, 1100, 238), fill=(36, 92, 176))
        _text(draw, (180, 280), "two IRS ceilings", fonts["mid"], INK)
        _text(draw, (180, 360), "not a bill to pay in full", fonts["small"], (186, 48, 36))
        if unit > 0.45:
            _cross(draw, 760, 300, 1080, 460)
            _text(draw, (780, 470), "full amount", fonts["small"], (186, 48, 36))
    elif name == "dgap":
        draw.rounded_rectangle((120, 160, 420, 360), radius=14, fill=(232, 214, 160), outline=INK, width=4)
        _text(draw, (160, 200), "cap", fonts["small"], INK)
        _text(draw, (160, 260), "$24,500", fonts["small"], INK)
        draw.rounded_rectangle((860, 160, 1160, 360), radius=14, fill=(186, 220, 240), outline=INK, width=4)
        _text(draw, (900, 200), "cap", fonts["small"], INK)
        _text(draw, (900, 260), "$7,500", fonts["small"], INK)
        gap = int(80 * unit)
        draw.line((430, 260, 840 - gap, 260), fill=NAVY, width=8)
        _text(draw, (500, 300), number, fonts["mid"], (186, 48, 36))
        draw.rounded_rectangle((160, 420, 560, 540), radius=12, fill=(255, 230, 230), outline=INK, width=4)
        _text(draw, (200, 460), "not a return", fonts["small"], (186, 48, 36))
        _cross(draw, 200, 430, 520, 520)
        draw.rounded_rectangle((640, 420, 1120, 540), radius=12, fill=(255, 230, 230), outline=INK, width=4)
        _text(draw, (680, 460), "not employer $", fonts["small"], (186, 48, 36))
        _cross(draw, 680, 430, 1080, 520)
    elif name == "dsource":
        draw.rounded_rectangle((280, 120, 980, 500), radius=12, fill=(255, 252, 242), outline=INK, width=5)
        _text(draw, (360, 180), "IRS limits", fonts["mid"], NAVY)
        _text(draw, (360, 260), "2026", fonts["mid"], INK)
        pen_x = 360 + int(400 * unit)
        draw.line((pen_x, 340, pen_x + 50, 430), fill=(30, 30, 30), width=6)
        draw.polygon([(pen_x + 40, 410), (pen_x + 80, 450), (pen_x + 24, 430)], fill=GOLD)
    elif name == "dfails":
        draw.rounded_rectangle((120, 140, 520, 400), radius=14, fill=(230, 230, 236), outline=INK, width=4)
        _text(draw, (160, 180), "workplace plan", fonts["small"], INK)
        if unit > 0.25:
            _cross(draw, 160, 240, 460, 360)
            _text(draw, (160, 420), "none", fonts["small"], (186, 48, 36))
        draw.rounded_rectangle((600, 140, 1160, 300), radius=14, fill=(186, 220, 240), outline=INK, width=4)
        _text(draw, (640, 170), "IRA cap stays", fonts["small"], NAVY)
        _text(draw, (640, 220), "$7,500", fonts["mid"], INK)
        draw.rounded_rectangle((600, 340, 1160, 520), radius=14, fill=(255, 230, 230), outline=INK, width=4)
        _text(draw, (640, 370), "$24,500", fonts["small"], (186, 48, 36))
        _text(draw, (640, 430), "not available", fonts["small"], INK)
        if unit > 0.5:
            _cross(draw, 640, 360, 1100, 500)
    elif name == "dweek":
        draw.line((140, 280, 1140, 280), fill=INK, width=6)
        _text(draw, (180, 180), "$24,500", fonts["mid"], INK)
        _text(draw, (720, 180), "$7,500", fonts["mid"], INK)
        cx = 280 if unit < 0.5 else 820
        draw.ellipse((cx, 150, cx + 280, 360), outline=(186, 48, 36), width=8)
        _text(draw, (180, 420), "circle the account you have", fonts["small"], NAVY)
    else:
        draw.rounded_rectangle((300, 180, 1000, 420), radius=16, fill=(255, 248, 230), outline=INK, width=5)
        _text(draw, (360, 240), "an example", fonts["mid"], INK)
        _text(draw, (360, 320), "not personal advice", fonts["small"], (120, 50, 40))


def _act(draw, fonts, name: str, unit: float, second: float, index: int, number: str) -> None:
    _room(draw, index)
    unit = max(0.0, min(1.0, unit))
    if name in GAP_NAMES:
        _gap_act(draw, fonts, name, unit, second, number)
    elif name in IRA_NAMES:
        _ira_act(draw, fonts, name, unit, second, number)
    elif name in K401_NAMES:
        _k401_act(draw, fonts, name, unit, second, number)
    elif name in GROCERY_NAMES:
        _grocery_act(draw, fonts, name, unit, second, number)
    elif name == "open":
        size = 36 + int(56 * unit)
        font = fonts["grow"](size)
        _text(draw, (520, 150), number, font, (186, 48, 36))
        for item in range(4):
            _coin(draw, 430 + int((160 + item * 40) * unit), 360 - int(80 * math.sin(second * 3 + item)), 16)
    elif name == "card":
        _wallet(draw, 230, 250, min(1.0, unit * 1.6))
        _card(draw, 640, 110, "$1,000", fonts["small"])
        draw.ellipse((990, 300, 1130, 440), fill=(186, 48, 36), outline=INK, width=4)
        _text(draw, (1010, 345), "20%", fonts["mid"], (255, 255, 255))
        _text(draw, (250, 210), "$200 a year", fonts["small"], (120, 40, 30))
        for item in range(5):
            fall = (second * 120 + item * 55) % 150
            drift = int(16 * math.sin(second * 3 + item))
            _coin(draw, 300 + drift, 160 + int(fall), 14)
    elif name == "replay":
        slide = int(220 * unit)
        _card(draw, 280 + slide, 140, "$1,000", fonts["small"])
    elif name == "cut":
        _column(draw, 520, 500, 300 - 160 * unit, 160, (48, 150, 86), "extra", fonts["small"])
        _coin(draw, 300 + int(180 * unit), 240, 28)
    elif name == "split":
        for month in range(12):
            column, row = month % 6, month // 6
            drop = int(70 * unit) if month == int(second) % 12 else 0
            x, y = 360 + column * 110, 90 + row * 150 + drop
            fill = GOLD if drop else (255, 255, 255)
            draw.rounded_rectangle((x, y, x + 90, y + 110), radius=8, fill=fill, outline=INK, width=3)
            _text(draw, (x + 28, y + 36), str(month + 1), fonts["small"], INK)
        _text(draw, (470, 400), "1.67% a month", fonts["small"], INK)
    elif name == "interest":
        y = 80 + int(220 * unit)
        _coin(draw, 560, y, 42)
        _text(draw, (680, y + 24), "$16.67", fonts["small"], INK)
        draw.rounded_rectangle((430, 420, 860, 520), radius=8, fill=(255, 252, 240), outline=INK, width=4)
    elif name == "minimum":
        _column(draw, 660, 500, 80 + 140 * unit, 120, (36, 92, 176), "$25", fonts["small"])
        _column(draw, 860, 500, 40 + 180 * unit, 140, (196, 52, 48), "$16.67", fonts["small"])
        _column(draw, 1060, 500, 20 + 50 * unit, 110, (48, 150, 86), "$8.33", fonts["small"])
        _coin(draw, 470 + int(160 * unit), 80 + int(40 * math.sin(second * 4)), 16)
        _coin(draw, 470 + int(400 * unit), 120 + int(30 * math.sin(second * 5)), 12)
    elif name == "trap":
        _column(draw, 520, 500, 280, 160, (196, 52, 48), "$1,000", fonts["small"])
        jaw = int(180 * unit)
        draw.rectangle((300, 160, 300 + jaw, 190), fill=INK)
        draw.rectangle((980 - jaw, 160, 980, 190), fill=INK)
    elif name == "multiply":
        labels = ("$1,000", "x 20%", number)
        for item, label in enumerate(labels):
            arrived = min(1.0, max(0.0, (unit - item * 0.12) / 0.22))
            if arrived <= 0:
                continue
            x = 200 + item * 230 + int((1 - arrived) * 70)
            draw.rounded_rectangle((x, 200, x + 200, 310), radius=12, fill=(255, 248, 230), outline=INK, width=4)
            _text(draw, (x + 16, 230), label, fonts["small"], INK)
    elif name == "compound":
        radius = 20 + int(40 * unit)
        _coin(draw, 560, 240, radius)
        for item in range(int(3 + 5 * unit)):
            _coin(draw, 480 + item * 36, 400 - int(20 * math.sin(second * 2 + item)), 14)
    elif name == "statement":
        draw.rounded_rectangle((400, 80, 980, 500), radius=12, fill=(255, 252, 242), outline=INK, width=5)
        for row in range(5):
            draw.rectangle((450, 140 + row * 60, 900, 162 + row * 60), fill=(220, 214, 200))
        pen_x = 450 + int(420 * unit)
        draw.line((pen_x, 150, pen_x + 40, 230), fill=(30, 30, 30), width=6)
        draw.polygon([(pen_x + 34, 214), (pen_x + 70, 250), (pen_x + 20, 236)], fill=GOLD)
    elif name == "month1":
        height = 300 - 18 * unit
        _column(draw, 620, 500, height, 140, (196, 52, 48), "992" if unit > 0.72 else "1,000", fonts["small"])
        _coin(draw, 360 + int(160 * min(1, unit * 1.6)), 250, 18)
        if unit > 0.28:
            _text(draw, (300, 120), "$25 paid", fonts["small"], NAVY)
            _text(draw, (300, 160), "$16.67 interest", fonts["small"], (186, 48, 36))
            _text(draw, (300, 200), "$8.33 off", fonts["small"], (36, 120, 70))
    elif name == "month2":
        _column(draw, 620, 500, 276 - 6 * unit, 140, (196, 52, 48), "992", fonts["small"])
        angle = -1.2 + second * 0.35
        draw.ellipse((300, 120, 500, 320), fill=(255, 248, 236), outline=INK, width=5)
        draw.line((400, 220, 400 + 70 * math.cos(angle), 220 + 70 * math.sin(angle)), fill=(180, 40, 40), width=6)
        _text(draw, (330, 340), "barely moves", fonts["small"], INK)
    elif name == "hundred":
        _coin(draw, 240 + int(280 * unit), 220, 46)
        _text(draw, (250 + int(280 * unit), 250), "$100", fonts["small"], INK)
        if unit > 0.4:
            _text(draw, (240, 120), "$108 off the balance", fonts["small"], (36, 120, 70))
        _column(draw, 860, 500, 280 - 90 * unit, 120, (48, 150, 86), "800s" if unit > 0.65 else "992", fonts["small"])
    elif name == "drop":
        _column(draw, 720, 500, 300 - 140 * unit, 170, (48, 150, 86), "800s", fonts["small"])
    elif name == "plot":
        _coin(draw, 560, 220, 50)
        ring = 70 + int(16 * math.sin(second * 5))
        draw.ellipse((610 - ring, 270 - ring, 610 + ring, 270 + ring), outline=(186, 48, 36), width=6)
        _text(draw, (560, 400), "the extra $100", fonts["small"], INK)
    elif name == "rates":
        _card(draw, 300, 140, "14%", fonts["small"])
        _card(draw, 700, 140 + int(10 * math.sin(second * 8)), "29%", fonts["small"])
        _column(draw, 360, 520, 80, 80, (48, 150, 86), "", fonts["small"])
        _column(draw, 800, 520, 80 + 140 * unit, 80, (196, 52, 48), "", fonts["small"])
    elif name == "formula":
        for item, label in enumerate(("balance", "x APR", "÷ 12")):
            if unit < item / 3:
                continue
            x = 280 + item * 300
            draw.rounded_rectangle((x, 180, x + 240, 320), radius=14, fill=(255, 248, 230), outline=INK, width=4)
            _text(draw, (x + 24, 220), label, fonts["small"], INK)
    elif name == "penalty":
        shake = int(10 * math.sin(second * 18))
        _card(draw, 340 + shake, 150, "missed", fonts["small"])
        draw.ellipse((760, 160, 980, 380), outline=(186, 48, 36), width=8)
        _text(draw, (800, 240), "!", fonts["number"], (186, 48, 36))
    elif name == "extra":
        _coin(draw, 380, 280, 18)
        _text(draw, (360, 220), "$25", fonts["small"], INK)
        _coin(draw, 560 + int(40 * math.sin(second * 3)), 200, 40)
        _text(draw, (560, 160), "extra", fonts["small"], (186, 48, 36))
    elif name == "recap":
        for item, label in enumerate(("$1,000", "x APR", "÷ 12")):
            x = 300 + item * 280
            y = 160 + int(12 * math.sin(second * 3 + item))
            draw.rounded_rectangle((x, y, x + 220, y + 140), radius=14, fill=(255, 248, 230), outline=INK, width=4)
            _text(draw, (x + 24, y + 48), label, fonts["small"], INK)
    elif name == "pile":
        for item in range(8):
            y = 360 - int((second * 50 + item * 40) % 220)
            _coin(draw, 420 + (item % 4) * 70, y, 16)
        _text(draw, (400, 120), number, fonts["mid"], INK)
    elif name == "ghost":
        height = int(240 * unit)
        draw.rounded_rectangle((520, 460 - height, 760, 460), radius=12, outline=(80, 80, 120), width=4)
        _text(draw, (600, 180), "?", fonts["number"], (80, 80, 120))
        _text(draw, (430, 80), "a guess, not a promise", fonts["small"], INK)
    elif name == "city":
        for item in range(8):
            height = int((40 + item * 28) * min(1, unit + 0.2))
            draw.rectangle((340 + item * 80, 460 - height, 400 + item * 80, 460), fill=(120, 168, 196), outline=INK, width=3)
    elif name == "onehouse":
        sway = int(8 * math.sin(second * 10))
        draw.rectangle((560 + sway, 160, 760 + sway, 460), fill=(214, 120, 110), outline=INK, width=4)
        _text(draw, (580, 100), "one company", fonts["small"], INK)
    elif name == "folder":
        draw.rounded_rectangle((420, 200, 900, 480), radius=12, fill=(255, 236, 170), outline=INK, width=5)
        flap = int(80 * (1 - unit))
        draw.polygon([(420, 200), (620, 200), (560, 200 - flap), (420, 200 - flap)], fill=(232, 190, 90), outline=INK)
    elif name == "boxes":
        draw.rounded_rectangle((340, 160, 620, 420), radius=12, fill=(255, 248, 230), outline=INK, width=4)
        _text(draw, (370, 240), "you put in", fonts["small"], INK)
        grow = int(80 * unit)
        draw.rounded_rectangle((720, 160, 1040, 420), radius=12, outline=(80, 80, 120), width=4)
        _text(draw, (760, 200 + grow), "maybe", fonts["small"], (80, 80, 120))
    elif name == "risk":
        sway = int(6 * math.sin(second * 12))
        draw.rectangle((600 + sway, 140, 780 + sway, 460), fill=(214, 120, 110), outline=INK, width=4)
        crack = int(200 * unit)
        draw.line((690, 180, 690 + crack // 5, 180 + crack), fill=INK, width=4)
    elif name == "fifty":
        _column(draw, 400, 480, 70, 120, (48, 150, 86), "$50", fonts["small"])
        _column(draw, 700, 480, 70 + 160 * unit, 140, GOLD, "$200", fonts["small"])
    elif name == "both":
        for item in range(2):
            x = 400 + item * 280
            draw.rounded_rectangle((x, 160, x + 200, 280), radius=12, fill=(255, 255, 255), outline=INK, width=4)
            if unit > 0.3 + item * 0.3:
                draw.line((x + 30, 210, x + 70, 260), fill=(36, 140, 72), width=8)
                draw.line((x + 70, 260, x + 150, 150), fill=(36, 140, 72), width=8)
    elif name == "week":
        for day in range(7):
            x = 360 + day * 110
            fill = GOLD if day == int(unit * 6) else (255, 255, 255)
            draw.rounded_rectangle((x, 160, x + 90, 280), radius=8, fill=fill, outline=INK, width=3)
        draw.ellipse((360 + int(unit * 6) * 110 - 8, 150, 470 + int(unit * 6) * 110, 300), outline=(186, 48, 36), width=5)
    elif name == "autopay":
        knob = 480 + int(260 * unit)
        draw.rounded_rectangle((460, 240, 860, 340), radius=40, fill=(48, 150, 86) if unit > 0.5 else (180, 180, 180), outline=INK, width=4)
        draw.ellipse((knob, 220, knob + 120, 360), fill=(255, 255, 255), outline=INK, width=4)
    elif name == "job":
        draw.rounded_rectangle((430, 150, 900, 430), radius=18, fill=(255, 248, 230), outline=INK, width=5)
        _text(draw, (500, 180), "one job", fonts["mid"], INK)
        _coin(draw, 560, 260, 36)
        _text(draw, (520, 360), number, fonts["small"], INK)
    elif name == "leak":
        _card(draw, 260, 140, "about 20%", fonts["small"])
        draw.ellipse((780, 170, 1080, 430), outline=(186, 48, 36), width=8)
        _text(draw, (860, 270), "leak", fonts["mid"], (186, 48, 36))
        _text(draw, (280, 380), "savings: a few %", fonts["small"], (36, 120, 70))
    elif name == "paymin":
        _column(draw, 300, 480, 100, 160, (36, 92, 176), "minimum", fonts["small"])
        _coin(draw, 560 + int(200 * unit), 210, 36)
        _text(draw, (540 + int(200 * unit), 160), number, fonts["small"], INK)
        _card(draw, 860, 180, "card", fonts["small"])
    elif name == "fundbox":
        draw.rounded_rectangle((260, 170, 580, 430), radius=14, fill=(230, 230, 236), outline=INK, width=4)
        _text(draw, (310, 260), "new fund", fonts["small"], INK)
        _card(draw, 700, 150, "about 20%", fonts["small"])
        if unit > 0.4:
            _text(draw, (730, 400), "card wins", fonts["small"], (186, 48, 36))
    elif name == "buffer":
        _column(draw, 300, 460, 80, 150, GOLD, "buffer", fonts["small"])
        draw.ellipse((760, 170, 1060, 430), outline=INK, width=12)
        draw.ellipse((860, 250, 960, 350), fill=(255, 252, 246), outline=INK, width=6)
        _text(draw, (820, 440), "flat tire", fonts["small"], INK)
    elif name == "back":
        _column(draw, 280, 460, 90, 130, GOLD, "cash", fonts["small"])
        draw.line((460, 300, 700 + int(60 * unit), 300), fill=(186, 48, 36), width=10)
        draw.polygon([(760, 270), (840, 300), (760, 330)], fill=(186, 48, 36))
        _column(draw, 900, 480, 220, 150, (196, 52, 48), "highest", fonts["small"])
    elif name == "avalanche":
        for item, (height, label, fill) in enumerate(
            ((90, "low", (180, 180, 190)), (160, "mid", (180, 180, 190)), (260, "high", (196, 52, 48)))
        ):
            _column(draw, 340 + item * 240, 480, height, 150, fill, label, fonts["small"])
        _coin(draw, 860, 70 + int(110 * unit), 20)
        _text(draw, (320, 90), "minimums stay paid", fonts["small"], NAVY)
    elif name == "circle":
        for item, label in enumerate(("12% APR", "20% APR", "8% APR")):
            y = 130 + item * 120
            draw.rounded_rectangle((400, y, 920, y + 90), radius=12, fill=(255, 248, 230), outline=INK, width=4)
            _text(draw, (460, y + 24), label, fonts["small"], INK)
        if unit > 0.25:
            draw.ellipse((380, 240, 960, 380), outline=(186, 48, 36), width=8)
    elif name == "fiftyextra":
        _coin(draw, 540, 180, 48)
        _text(draw, (470, 320), "$50 extra", fonts["mid"], INK)
        _text(draw, (400, 400), "still one payment", fonts["small"], NAVY)
    elif name == "keepmin":
        draw.rounded_rectangle((240, 160, 600, 440), radius=14, fill=(220, 242, 220), outline=INK, width=4)
        _text(draw, (280, 210), "pay minimum", fonts["small"], (36, 120, 70))
        draw.line((320, 300, 390, 370), fill=(36, 140, 72), width=10)
        draw.line((390, 370, 520, 250), fill=(36, 140, 72), width=10)
        draw.rounded_rectangle((700, 160, 1100, 440), radius=14, fill=(255, 230, 230), outline=INK, width=4)
        _text(draw, (820, 210), "skip", fonts["mid"], (186, 48, 36))
        draw.line((760, 200, 1040, 400), fill=(186, 48, 36), width=10)
        draw.line((1040, 200, 760, 400), fill=(186, 48, 36), width=10)
    else:
        draw.rounded_rectangle((420, 160, 980, 360), radius=16, fill=(255, 248, 230), outline=INK, width=5)
        _text(draw, (470, 210), "an example", fonts["mid"], INK)
        _text(draw, (470, 270), "not a promise", fonts["small"], (120, 50, 40))
        draw.line((470, 320, 470 + int(420 * unit), 320), fill=(120, 50, 40), width=6)
    tip_x, tip_y = _pen_tip(name, unit, second)
    _host(draw, tip_x, tip_y, second)


def _fonts(draw_mod) -> dict:
    cache: dict[int, object] = {}

    def grow(size: int):
        if size not in cache:
            cache[size] = draw_mod.ImageFont.truetype(draw_mod.FONT_DISPLAY, size)
        return cache[size]

    return {
        "number": grow(84),
        "mid": grow(48),
        "small": grow(32),
        "caption": draw_mod.ImageFont.truetype(draw_mod.FONT_BOLD, 32),
        "grow": grow,
    }


def _frame(words, marks, fonts, number: str, second: float):
    image = Image.new("RGB", (W, H), (255, 255, 255))
    draw = ImageDraw.Draw(image)
    index = _scene_at(marks, second)
    start, name, _token = marks[index]
    end = marks[index + 1][0] if index + 1 < len(marks) else words[-1][1]
    unit = (second - start) / max(0.35, end - start)
    _act(draw, fonts, name, unit, second, index, number)
    _badge(draw, fonts, number)
    _caption(draw, fonts["caption"], _live_line(words, second))
    return image


def _badge(draw, fonts, number: str) -> None:
    """Số của đúng ngày nằm góc phải suốt video."""
    if not number:
        return
    font = fonts["small"]
    width = max(140, min(620, int(font.getlength(number)) + 36))
    x1, y0, y1 = 1240, 48, 112
    x0 = x1 - width
    draw.rounded_rectangle((x0, y0, x1, y1), radius=14, fill=(186, 48, 36), outline=INK, width=3)
    _text(draw, (x0 + 18, y0 + 18), number, font, (255, 255, 255))


def _render(draw_mod, words, audio: Path, dest: Path, number: str) -> None:
    marks = _marks(words)
    log = dest.with_suffix(".canh.txt")
    lines = [f"{start:6.1f}s {name} (từ «{token}»)" for start, name, token in marks]
    log.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"{len(marks)} canh")
    for line in lines:
        print(line)
    fonts = _fonts(draw_mod)
    ffmpeg = draw_mod._ffmpeg_bin()
    duration = draw_mod._duration(audio)
    frames = max(1, int(duration * FPS))
    proc = subprocess.Popen(
        [
            ffmpeg, "-y",
            "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
            "-i", "-",
            "-i", str(audio),
            "-shortest",
            "-c:v", "libx264", "-pix_fmt", "yuv420p", "-preset", "veryfast", "-crf", "20",
            "-c:a", "aac", "-b:a", "128k", "-ar", "24000", "-ac", "1",
            "-movflags", "+faststart",
            str(dest),
        ],
        stdin=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
    )
    assert proc.stdin is not None
    for frame in range(frames):
        image = _frame(words, marks, fonts, number, frame / FPS)
        proc.stdin.write(image.tobytes())
    proc.stdin.close()
    code = proc.wait()
    if code != 0:
        raise RuntimeError(f"ffmpeg {dest.name} {code}")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--day", default=os.environ.get("US_DAILY_DAY", ""))
    parser.add_argument("--index", type=int, default=0)
    args = parser.parse_args()
    when = datetime.now(NY)
    if args.day:
        when = datetime.strptime(args.day, "%Y-%m-%d").replace(tzinfo=NY)
    run = _load("run")
    draw_mod = _load("but_ve")
    folder = run.OUT / when.strftime("%Y-%m-%d")
    folder.mkdir(parents=True, exist_ok=True)
    shot = "Each sentence gets its own moving picture of the thing just said."
    item = run.finance_one(when)
    print(item["title"], item["words"])
    text = run._package("finance", item["spoken"], item["title"], [item["source"]], shot, item["number"])
    (folder / "finance-1.txt").write_text(text, encoding="utf-8")
    audio = folder / "tai-chinh-1.mp3"
    words = asyncio.run(run._speak_timed(item["spoken"], audio))
    dest = folder / "tai-chinh-1.mp4"
    _render(draw_mod, words, audio, dest, item["number"])
    print(dest)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
