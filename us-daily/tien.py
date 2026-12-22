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
# Tuổi 60–63: catch-up 11.250 đô thay cho 8.000, nằm trên trần 24.500. Số $11,250 ở góc suốt video.
# Không cảnh thẻ 1.000 đô, không cảnh chợ, không cảnh nhà.
BAND_BOARD = (
    ("bopen", ("here is the number",)),
    ("bexample", ("one example",)),
    ("breplace", ("replaces the",)),
    ("bextra", ("not an extra", "higher of the two")),
    ("bsource", ("internal revenue service",)),
    ("bfails", ("example fails",)),
    ("bweek", ("this week",)),
    ("badvice", ("not personal financial advice",)),
)
BAND_NAMES = {name for name, _phrases in BAND_BOARD}
# Trần cộng 2026 là 72.000 đô: tiền nhân viên trừ catch-up, cộng tiền chủ. Số $72,000 ở góc suốt video.
# Không cảnh thẻ 1.000 đô, không cảnh chợ, không cảnh nhà.
CAP_BOARD = (
    ("copen", ("here is the number",)),
    ("cexample", ("one example",)),
    ("clarger", ("overall additions", "larger than")),
    ("ccatch", ("not part of", "catch-up contributions")),
    ("csource", ("source for the rule", "annual-additions")),
    ("cfails", ("example fails",)),
    ("cweek", ("this week",)),
    ("cadvice", ("not personal financial advice",)),
)
CAP_NAMES = {name for name, _phrases in CAP_BOARD}
# SIMPLE IRA 2026: trần nhân viên 17.000 đô, không phải trần 401(k) 24.500. Số $17,000 ở góc suốt video.
# Không cảnh thẻ 1.000 đô, không cảnh chợ, không cảnh nhà.
SIMPLE_BOARD = (
    ("sopen", ("here is the number",)),
    ("sexample", ("one example",)),
    ("scap", ("employee cap", "not the 24,500")),
    ("sbase", ("separate irs", "base employee")),
    ("ssource", ("source for the rule",)),
    ("sfails", ("example fails", "wrong ceiling")),
    ("sweek", ("this week", "plan title")),
    ("sadvice", ("not personal financial advice",)),
)
SIMPLE_NAMES = {name for name, _phrases in SIMPLE_BOARD}
# 20% của nhà 300.000 đô là 60.000 đô. Số $60,000 ở góc suốt video.
# Không cảnh thẻ 1.000 đô, không cảnh chợ, không cảnh quỹ hưu.
DOWN_BOARD = (
    ("dopen", ("here is the number",)),
    ("dexample", ("one example",)),
    ("ddown", ("down payment in this example",)),
    ("dinsure", ("mortgage insurance",)),
    ("dclose", ("closing costs",)),
    ("dsource", ("source for the rule",)),
    ("dfails", ("example fails",)),
    ("dweek", ("this week",)),
    ("dadvice", ("not personal financial advice",)),
)
DOWN_NAMES = {name for name, _phrases in DOWN_BOARD}
# 3% của nhà 300.000 đô là 9.000 đô. Số $9,000 ở góc suốt video.
# Không cảnh thẻ 1.000 đô, không cảnh chợ, không cảnh quỹ hưu, không cảnh 20% / $60,000.
THREE_BOARD = (
    ("topen", ("here is the number",)),
    ("texample", ("one example",)),
    ("tdown", ("3 percent down", "at least 3 percent")),
    ("tclose", ("closing costs", "full cash to close")),
    ("tsource", ("source for the rule",)),
    ("tfails", ("example fails",)),
    ("tweek", ("this week",)),
    ("tadvice", ("not personal financial advice",)),
)
THREE_NAMES = {name for name, _phrases in THREE_BOARD}
# FHA 3,5% của nhà 300.000 đô là 10.500 đô. Số $10,500 ở góc suốt video.
# Không cảnh thẻ 1.000 đô, không cảnh chợ, không cảnh 3% / $9,000, không cảnh 20% / $60,000.
FHA_BOARD = (
    ("fopen", ("here is the number",)),
    ("fexample", ("one example",)),
    ("ffha", ("fha loan", "3.5 percent down", "as little as")),
    ("fdown", ("down payment in the example",)),
    ("fsource", ("source for the rule",)),
    ("ffails", ("example fails",)),
    ("fweek", ("this week",)),
    ("fadvice", ("not personal financial advice",)),
)
FHA_NAMES = {name for name, _phrases in FHA_BOARD}
# Chi phí đóng nhà 2–5% của nhà 300.000 đô là 6.000–15.000 đô. Số $6,000–$15,000 ở góc suốt video.
# Không cảnh thẻ 1.000 đô, không cảnh chợ, không cảnh FHA / $10,500, không cảnh 3% / $9,000, không cảnh 20% / $60,000.
CLOSE_BOARD = (
    ("kopen", ("here is the number",)),
    ("kexample", ("one example",)),
    ("krange", ("2 percent is", "6,000 dollars", "closing costs typically")),
    ("kitems", ("lender charges", "third-party", "loan estimate is the list")),
    ("ksource", ("source for the rule",)),
    ("kfails", ("example fails", "transfer tax")),
    ("kweek", ("this week",)),
    ("kadvice", ("not personal financial advice",)),
)
CLOSE_NAMES = {name for name, _phrases in CLOSE_BOARD}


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
    compact = " ".join(sample.replace(",", " ").split())
    # Bài chi phí đóng nhà nói 6,000 và 15,000, phải nhận trước các bài đặt cọc.
    if "closing cost" in sample and (
        "6,000" in sample or "15,000" in sample or "6000" in sample or "15000" in sample
    ) and "300,000" in sample:
        board = CLOSE_BOARD
    # Bài FHA nói 3.5 percent, phải nhận trước bài 3% và bài 20%.
    elif "fha" in sample and (
        "10,500" in sample or "10500" in sample or "3.5 percent" in sample or "three and a half" in sample
    ):
        board = FHA_BOARD
    # Bài 3% có câu "under 20 percent down", nên phải nhận trước bài 20%.
    elif ("three percent" in sample or "3 percent" in sample) and (
        "9,000" in sample or "9000" in sample or "nine thousand" in sample or "300,000" in sample
    ):
        board = THREE_BOARD
    elif "twenty percent" in sample and ("300,000" in sample or "60,000" in sample) and "down payment" in sample:
        board = DOWN_BOARD
    elif "simple ira" in sample:
        board = SIMPLE_BOARD
    elif "annual additions" in sample or ("72,000" in sample and "defined-contribution" in sample):
        board = CAP_BOARD
    elif ("60 61 62" in compact and "catch-up" in compact) or ("11,250" in sample and "replaces" in sample):
        board = BAND_BOARD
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
    return (500 + 380 * unit, 330)


def _simple_tip(name: str) -> tuple[float, float]:
    spots = {
        "sopen": (280, 360),
        "sexample": (300, 380),
        "scap": (260, 360),
        "sbase": (240, 360),
        "ssource": (340, 380),
        "sfails": (260, 360),
        "sweek": (300, 380),
        "sadvice": (360, 320),
    }
    return spots.get(name, (320, 340))


def _close_tip(name: str) -> tuple[float, float]:
    spots = {
        "kopen": (280, 360),
        "kexample": (300, 380),
        "krange": (260, 360),
        "kitems": (260, 360),
        "ksource": (340, 380),
        "kfails": (260, 360),
        "kweek": (300, 380),
        "kadvice": (360, 320),
    }
    return spots.get(name, (320, 340))


def _fha_tip(name: str) -> tuple[float, float]:
    spots = {
        "fopen": (280, 360),
        "fexample": (300, 380),
        "ffha": (260, 360),
        "fdown": (260, 360),
        "fsource": (340, 380),
        "ffails": (260, 360),
        "fweek": (300, 380),
        "fadvice": (360, 320),
    }
    return spots.get(name, (320, 340))


def _three_tip(name: str) -> tuple[float, float]:
    spots = {
        "topen": (280, 360),
        "texample": (300, 380),
        "tdown": (260, 360),
        "tclose": (260, 360),
        "tsource": (340, 380),
        "tfails": (260, 360),
        "tweek": (300, 380),
        "tadvice": (360, 320),
    }
    return spots.get(name, (320, 340))


def _down_tip(name: str) -> tuple[float, float]:
    spots = {
        "dopen": (280, 360),
        "dexample": (300, 380),
        "ddown": (260, 360),
        "dinsure": (280, 340),
        "dclose": (260, 360),
        "dsource": (340, 380),
        "dfails": (260, 360),
        "dweek": (300, 380),
        "dadvice": (360, 320),
    }
    return spots.get(name, (320, 340))


def _house(draw, x: int, y: int, sway: int = 0) -> None:
    draw.polygon([(x + 40 + sway, y + 90), (x + 140 + sway, y), (x + 240 + sway, y + 90)], fill=(214, 120, 110), outline=INK)
    draw.rectangle((x + 60 + sway, y + 90, x + 220 + sway, y + 250), fill=(255, 248, 230), outline=INK, width=4)
    draw.rectangle((x + 120 + sway, y + 160, x + 170 + sway, y + 250), fill=(120, 78, 50), outline=INK, width=3)
    draw.rectangle((x + 80 + sway, y + 120, x + 120 + sway, y + 160), fill=(168, 214, 236), outline=INK, width=3)


def _close_act(draw, fonts, name: str, unit: float, second: float, number: str) -> bool:
    """Cảnh chi phí đóng nhà 2–5% trên nhà 300.000 đô. Trả về False nếu cảnh không thuộc bài này."""
    if name not in CLOSE_NAMES:
        return False
    if name == "kopen":
        _text(draw, (200, 130), "closing costs", fonts["mid"], NAVY)
        _text(draw, (200, 190), number, fonts["mid"], (186, 48, 36))
        _text(draw, (200, 280), "2% to 5% of $300,000", fonts["small"], INK)
        _house(draw, 760, 150, int(6 * math.sin(second * 2)))
        for item in range(3):
            _coin(draw, 220 + item * 70, 380 + int(12 * math.sin(second * 3 + item)), 18)
    elif name == "kexample":
        draw.rounded_rectangle((220, 150, 1040, 460), radius=16, fill=(255, 248, 230), outline=INK, width=5)
        _text(draw, (280, 200), "one household example", fonts["mid"], INK)
        _text(draw, (280, 280), "not your lease", fonts["small"], (120, 50, 40))
        _text(draw, (280, 340), "not your tax bill", fonts["small"], (120, 50, 40))
        draw.line((280, 400, 280 + int(460 * unit), 400), fill=(120, 50, 40), width=8)
    elif name == "krange":
        _house(draw, 220, 160, int(5 * math.sin(second * 2)))
        _text(draw, (230, 100), "$300,000", fonts["small"], NAVY)
        draw.rounded_rectangle((520, 140, 820, 450), radius=12, fill=GOLD, outline=INK, width=5)
        _text(draw, (550, 180), "2%", fonts["mid"], NAVY)
        _text(draw, (550, 270), "$6,000", fonts["mid"], (186, 48, 36))
        _text(draw, (550, 350), "low end", fonts["small"], INK)
        draw.rounded_rectangle((860, 140, 1160, 450), radius=12, fill=(255, 230, 230), outline=INK, width=4)
        _text(draw, (890, 180), "5%", fonts["mid"], NAVY)
        _text(draw, (890, 270), "$15,000", fonts["mid"], (186, 48, 36))
        _text(draw, (890, 350), "high end", fonts["small"], INK)
    elif name == "kitems":
        draw.rounded_rectangle((220, 140, 500, 420), radius=12, fill=GOLD, outline=INK, width=5)
        _text(draw, (250, 180), "lender", fonts["mid"], NAVY)
        _text(draw, (250, 270), "charges", fonts["small"], INK)
        draw.rounded_rectangle((530, 140, 830, 420), radius=12, fill=(220, 232, 246), outline=INK, width=4)
        _text(draw, (555, 180), "third-party", fonts["mid"], NAVY)
        _text(draw, (555, 270), "fees", fonts["small"], INK)
        draw.rounded_rectangle((860, 140, 1160, 420), radius=12, fill=(255, 248, 230), outline=INK, width=4)
        _text(draw, (890, 180), "prepaid", fonts["mid"], NAVY)
        _text(draw, (890, 270), "items", fonts["small"], INK)
        _text(draw, (240, 450), "loan estimate replaces the range", fonts["small"], (186, 48, 36))
    elif name == "ksource":
        draw.rounded_rectangle((280, 120, 1000, 500), radius=12, fill=(255, 252, 242), outline=INK, width=5)
        draw.rectangle((280, 120, 1000, 200), fill=NAVY)
        _text(draw, (360, 145), "CFPB", fonts["small"], (255, 255, 255))
        _text(draw, (360, 240), "closing-cost range", fonts["mid"], INK)
        _text(draw, (360, 320), "typically 2% to 5%", fonts["small"], NAVY)
        draw.rectangle((360, 400, 360 + int(420 * min(1, unit + 0.2)), 440), fill=(214, 206, 190))
    elif name == "kfails":
        draw.rounded_rectangle((220, 150, 640, 450), radius=12, fill=(255, 230, 230), outline=INK, width=4)
        _text(draw, (250, 190), "transfer tax", fonts["small"], (186, 48, 36))
        _text(draw, (250, 270), "another price", fonts["mid"], (186, 48, 36))
        draw.rounded_rectangle((680, 150, 1160, 450), radius=12, fill=(220, 232, 246), outline=INK, width=4)
        _text(draw, (720, 190), "planning range", fonts["small"], NAVY)
        _text(draw, (720, 270), "not your invoice", fonts["mid"], INK)
        _text(draw, (720, 360), "loan estimate wins", fonts["small"], (186, 48, 36))
    elif name == "kweek":
        draw.rounded_rectangle((220, 140, 800, 460), radius=12, fill=(255, 255, 255), outline=INK, width=5)
        _text(draw, (250, 170), "loan estimate", fonts["small"], INK)
        _text(draw, (250, 240), "buyer-paid lines", fonts["mid"], NAVY)
        draw.line((250, 330, 250 + int(400 * unit), 330), fill=(186, 48, 36), width=8)
        _text(draw, (340, 370), "except down payment", fonts["small"], (186, 48, 36))
        draw.rounded_rectangle((840, 180, 1160, 400), radius=12, fill=GOLD, outline=INK, width=4)
        _text(draw, (870, 210), "compare", fonts["small"], INK)
        _text(draw, (860, 270), number, fonts["small"], (186, 48, 36))
    else:
        draw.rounded_rectangle((280, 160, 1020, 440), radius=16, fill=(255, 248, 230), outline=INK, width=5)
        _text(draw, (340, 220), "an example", fonts["mid"], INK)
        _text(draw, (340, 310), "not financial advice", fonts["small"], (120, 50, 40))
    return True


def _fha_act(draw, fonts, name: str, unit: float, second: float, number: str) -> bool:
    """Cảnh FHA 3,5% đặt cọc trên nhà 300.000 đô. Trả về False nếu cảnh không thuộc bài này."""
    if name not in FHA_NAMES:
        return False
    if name == "fopen":
        _text(draw, (200, 130), "FHA 3.5% down", fonts["mid"], NAVY)
        _text(draw, (200, 190), number, fonts["number"], (186, 48, 36))
        _text(draw, (200, 300), "on a $300,000 home", fonts["small"], INK)
        _house(draw, 760, 150, int(6 * math.sin(second * 2)))
        for item in range(3):
            _coin(draw, 220 + item * 70, 380 + int(12 * math.sin(second * 3 + item)), 18)
    elif name == "fexample":
        draw.rounded_rectangle((220, 150, 1040, 460), radius=16, fill=(255, 248, 230), outline=INK, width=5)
        _text(draw, (280, 200), "one household example", fonts["mid"], INK)
        _text(draw, (280, 280), "not your lease", fonts["small"], (120, 50, 40))
        _text(draw, (280, 340), "not your tax bill", fonts["small"], (120, 50, 40))
        draw.line((280, 400, 280 + int(460 * unit), 400), fill=(120, 50, 40), width=8)
    elif name == "ffha":
        _house(draw, 250, 170, int(5 * math.sin(second * 2)))
        _text(draw, (250, 78), "$300,000", fonts["small"], NAVY)
        draw.rounded_rectangle((560, 150, 1140, 470), radius=12, fill=GOLD, outline=INK, width=5)
        _text(draw, (600, 180), "FHA loan", fonts["mid"], NAVY)
        _text(draw, (600, 260), "as little as 3.5%", fonts["small"], INK)
        _text(draw, (600, 320), "FHA mortgage insurance", fonts["small"], (186, 48, 36))
        _text(draw, (600, 380), "charged on FHA loans", fonts["small"], NAVY)
    elif name == "fdown":
        draw.rounded_rectangle((180, 150, 620, 470), radius=12, fill=GOLD, outline=INK, width=5)
        _text(draw, (220, 180), number, fonts["mid"], (186, 48, 36))
        _text(draw, (220, 270), "down payment", fonts["small"], NAVY)
        _text(draw, (220, 330), "in this example", fonts["small"], INK)
        draw.rounded_rectangle((680, 150, 1160, 470), radius=12, fill=(255, 230, 230), outline=INK, width=4)
        _text(draw, (720, 180), "not included", fonts["mid"], (186, 48, 36))
        _text(draw, (720, 270), "upfront MIP", fonts["small"], INK)
        _text(draw, (720, 330), "closing costs", fonts["small"], NAVY)
        _text(draw, (720, 390), "sit outside", fonts["small"], (186, 48, 36))
    elif name == "fsource":
        draw.rounded_rectangle((280, 120, 1000, 500), radius=12, fill=(255, 252, 242), outline=INK, width=5)
        draw.rectangle((280, 120, 1000, 200), fill=NAVY)
        _text(draw, (360, 145), "CFPB", fonts["small"], (255, 255, 255))
        _text(draw, (360, 240), "FHA down payments", fonts["mid"], INK)
        _text(draw, (360, 320), "as little as 3.5%", fonts["small"], NAVY)
        draw.rectangle((360, 400, 360 + int(420 * min(1, unit + 0.2)), 440), fill=(214, 206, 190))
    elif name == "ffails":
        draw.rounded_rectangle((180, 150, 620, 460), radius=12, fill=(255, 230, 230), outline=INK, width=4)
        _text(draw, (220, 190), "may not qualify", fonts["small"], (186, 48, 36))
        _text(draw, (220, 270), "for 3.5% FHA", fonts["mid"], (186, 48, 36))
        draw.rounded_rectangle((680, 150, 1160, 460), radius=12, fill=(220, 232, 246), outline=INK, width=4)
        _text(draw, (720, 190), "another loan", fonts["small"], NAVY)
        _text(draw, (720, 270), "different minimum", fonts["mid"], INK)
        _text(draw, (720, 360), "different cash", fonts["small"], (186, 48, 36))
    elif name == "fweek":
        draw.rounded_rectangle((180, 140, 820, 500), radius=12, fill=(255, 255, 255), outline=INK, width=5)
        _text(draw, (220, 170), "loan estimate", fonts["small"], INK)
        _text(draw, (220, 250), "which down payment?", fonts["mid"], NAVY)
        draw.line((220, 340, 220 + int(420 * unit), 340), fill=(186, 48, 36), width=8)
        _text(draw, (220, 380), "compare only at $300,000", fonts["small"], (186, 48, 36))
        draw.rounded_rectangle((860, 180, 1160, 400), radius=12, fill=GOLD, outline=INK, width=4)
        _text(draw, (890, 210), "compare", fonts["small"], INK)
        _text(draw, (880, 270), number, fonts["mid"], (186, 48, 36))
    else:
        draw.rounded_rectangle((280, 160, 1020, 440), radius=16, fill=(255, 248, 230), outline=INK, width=5)
        _text(draw, (340, 220), "an example", fonts["mid"], INK)
        _text(draw, (340, 310), "not financial advice", fonts["small"], (120, 50, 40))
    return True


def _three_act(draw, fonts, name: str, unit: float, second: float, number: str) -> bool:
    """Cảnh 3% đặt cọc trên nhà 300.000 đô. Trả về False nếu cảnh không thuộc bài này."""
    if name not in THREE_NAMES:
        return False
    if name == "topen":
        _text(draw, (200, 130), "3% down", fonts["mid"], NAVY)
        _text(draw, (200, 190), number, fonts["number"], (186, 48, 36))
        _text(draw, (200, 300), "on a $300,000 home", fonts["small"], INK)
        _house(draw, 760, 150, int(6 * math.sin(second * 2)))
        for item in range(3):
            _coin(draw, 220 + item * 70, 380 + int(12 * math.sin(second * 3 + item)), 18)
    elif name == "texample":
        draw.rounded_rectangle((220, 150, 1040, 460), radius=16, fill=(255, 248, 230), outline=INK, width=5)
        _text(draw, (280, 200), "one household example", fonts["mid"], INK)
        _text(draw, (280, 280), "not your lease", fonts["small"], (120, 50, 40))
        _text(draw, (280, 340), "not your tax bill", fonts["small"], (120, 50, 40))
        draw.line((280, 400, 280 + int(460 * unit), 400), fill=(120, 50, 40), width=8)
    elif name == "tdown":
        _house(draw, 250, 170, int(5 * math.sin(second * 2)))
        _text(draw, (250, 78), "$300,000", fonts["small"], NAVY)
        draw.rounded_rectangle((560, 160, 1100, 460), radius=12, fill=GOLD, outline=INK, width=5)
        _text(draw, (600, 200), "down payment", fonts["small"], NAVY)
        _text(draw, (600, 270), number, fonts["mid"], (186, 48, 36))
        _text(draw, (600, 350), "3% of the price", fonts["small"], INK)
    elif name == "tclose":
        draw.rounded_rectangle((200, 150, 620, 460), radius=12, fill=GOLD, outline=INK, width=5)
        _text(draw, (240, 190), number, fonts["mid"], (186, 48, 36))
        _text(draw, (240, 280), "down payment", fonts["small"], NAVY)
        _text(draw, (240, 340), "not full cash", fonts["small"], INK)
        draw.rounded_rectangle((680, 150, 1140, 460), radius=12, fill=(255, 230, 230), outline=INK, width=4)
        _text(draw, (720, 190), "closing costs", fonts["mid"], (186, 48, 36))
        _text(draw, (720, 280), "2% to 5%", fonts["small"], INK)
        _text(draw, (720, 340), "sit on top", fonts["small"], NAVY)
        _text(draw, (720, 390), "$6,000–$15,000", fonts["small"], (186, 48, 36))
    elif name == "tsource":
        draw.rounded_rectangle((280, 120, 1000, 500), radius=12, fill=(255, 252, 242), outline=INK, width=5)
        draw.rectangle((280, 120, 1000, 200), fill=NAVY)
        _text(draw, (360, 145), "CFPB", fonts["small"], (255, 255, 255))
        _text(draw, (360, 240), "down-payment guide", fonts["mid"], INK)
        _text(draw, (360, 320), "some loans at 3%", fonts["small"], NAVY)
        draw.rectangle((360, 400, 360 + int(420 * min(1, unit + 0.2)), 440), fill=(214, 206, 190))
    elif name == "tfails":
        draw.line((240, 250, 1080, 250), fill=INK, width=6)
        mark = 240 + int(640 * min(1.0, unit))
        draw.line((mark, 210, mark, 320), fill=(186, 48, 36), width=8)
        _text(draw, (mark - 30, 140), "20%", fonts["mid"], (186, 48, 36))
        draw.rounded_rectangle((280, 350, 700, 480), radius=12, fill=(255, 248, 230), outline=INK, width=4)
        _text(draw, (320, 385), "3% is under", fonts["small"], INK)
        draw.rounded_rectangle((740, 350, 1140, 480), radius=12, fill=(220, 232, 246), outline=INK, width=4)
        _text(draw, (770, 385), "mortgage insurance", fonts["small"], NAVY)
    elif name == "tweek":
        draw.rounded_rectangle((180, 140, 820, 500), radius=12, fill=(255, 255, 255), outline=INK, width=5)
        _text(draw, (220, 170), "write 9,000", fonts["small"], INK)
        _text(draw, (220, 250), "+ closing costs", fonts["mid"], NAVY)
        draw.line((220, 340, 220 + int(420 * unit), 340), fill=(186, 48, 36), width=8)
        _text(draw, (220, 380), "$6,000 to $15,000", fonts["small"], (186, 48, 36))
        draw.rounded_rectangle((860, 180, 1160, 400), radius=12, fill=GOLD, outline=INK, width=4)
        _text(draw, (890, 210), "compare", fonts["small"], INK)
        _text(draw, (880, 270), number, fonts["mid"], (186, 48, 36))
    else:
        draw.rounded_rectangle((280, 160, 1020, 440), radius=16, fill=(255, 248, 230), outline=INK, width=5)
        _text(draw, (340, 220), "an example", fonts["mid"], INK)
        _text(draw, (340, 310), "not financial advice", fonts["small"], (120, 50, 40))
    return True


def _down_act(draw, fonts, name: str, unit: float, second: float, number: str) -> bool:
    """Cảnh 20% đặt cọc trên nhà 300.000 đô. Trả về False nếu cảnh không thuộc bài này."""
    if name not in DOWN_NAMES:
        return False
    if name == "dopen":
        _text(draw, (200, 130), "20% down", fonts["mid"], NAVY)
        _text(draw, (200, 190), number, fonts["number"], (186, 48, 36))
        _text(draw, (200, 300), "on a $300,000 home", fonts["small"], INK)
        _house(draw, 760, 150, int(6 * math.sin(second * 2)))
        for item in range(4):
            _coin(draw, 220 + item * 70, 380 + int(12 * math.sin(second * 3 + item)), 18)
    elif name == "dexample":
        draw.rounded_rectangle((220, 150, 1040, 460), radius=16, fill=(255, 248, 230), outline=INK, width=5)
        _text(draw, (280, 200), "one household example", fonts["mid"], INK)
        _text(draw, (280, 280), "not your lease", fonts["small"], (120, 50, 40))
        _text(draw, (280, 340), "not your tax bill", fonts["small"], (120, 50, 40))
        draw.line((280, 400, 280 + int(460 * unit), 400), fill=(120, 50, 40), width=8)
    elif name == "ddown":
        _house(draw, 180, 160, int(5 * math.sin(second * 2)))
        _text(draw, (180, 140), "$300,000", fonts["small"], NAVY)
        draw.rounded_rectangle((560, 160, 1100, 460), radius=12, fill=GOLD, outline=INK, width=5)
        _text(draw, (600, 200), "down payment", fonts["small"], NAVY)
        _text(draw, (600, 270), number, fonts["mid"], (186, 48, 36))
        _text(draw, (600, 350), "20% of the price", fonts["small"], INK)
    elif name == "dinsure":
        draw.line((240, 250, 1080, 250), fill=INK, width=6)
        mark = 240 + int(640 * min(1.0, unit))
        draw.line((mark, 210, mark, 320), fill=(186, 48, 36), width=8)
        _text(draw, (mark - 30, 140), "20%", fonts["mid"], (186, 48, 36))
        draw.rounded_rectangle((280, 350, 700, 480), radius=12, fill=(255, 248, 230), outline=INK, width=4)
        _text(draw, (320, 385), "under this line", fonts["small"], INK)
        draw.rounded_rectangle((740, 350, 1140, 480), radius=12, fill=(220, 232, 246), outline=INK, width=4)
        _text(draw, (770, 385), "mortgage insurance", fonts["small"], NAVY)
    elif name == "dclose":
        draw.rounded_rectangle((200, 150, 620, 460), radius=12, fill=GOLD, outline=INK, width=5)
        _text(draw, (240, 190), number, fonts["mid"], (186, 48, 36))
        _text(draw, (240, 280), "down payment", fonts["small"], NAVY)
        _text(draw, (240, 340), "this video", fonts["small"], INK)
        draw.rounded_rectangle((680, 150, 1140, 460), radius=12, fill=(255, 230, 230), outline=INK, width=4)
        _text(draw, (720, 190), "closing costs", fonts["mid"], (186, 48, 36))
        _text(draw, (720, 280), "extra cash", fonts["small"], INK)
        _text(draw, (720, 340), "not inside", fonts["small"], NAVY)
        _text(draw, (720, 390), number, fonts["small"], (186, 48, 36))
    elif name == "dsource":
        draw.rounded_rectangle((280, 120, 1000, 500), radius=12, fill=(255, 252, 242), outline=INK, width=5)
        draw.rectangle((280, 120, 1000, 200), fill=NAVY)
        _text(draw, (360, 145), "CFPB", fonts["small"], (255, 255, 255))
        _text(draw, (360, 240), "down payments", fonts["mid"], INK)
        _text(draw, (360, 320), "mortgage insurance", fonts["small"], NAVY)
        draw.rectangle((360, 400, 360 + int(420 * min(1, unit + 0.2)), 440), fill=(214, 206, 190))
    elif name == "dfails":
        draw.rounded_rectangle((180, 150, 620, 440), radius=12, fill=(255, 230, 230), outline=INK, width=4)
        _text(draw, (220, 190), "not $300,000", fonts["small"], (186, 48, 36))
        _text(draw, (220, 260), "different cash", fonts["mid"], (186, 48, 36))
        draw.line((220, 340, 220 + int(280 * unit), 340), fill=(186, 48, 36), width=8)
        draw.rounded_rectangle((680, 150, 1140, 440), radius=12, fill=(255, 248, 230), outline=INK, width=4)
        _text(draw, (720, 200), "use the real", fonts["small"], NAVY)
        _text(draw, (720, 260), "home price", fonts["mid"], INK)
    elif name == "dweek":
        draw.rounded_rectangle((180, 140, 820, 500), radius=12, fill=(255, 255, 255), outline=INK, width=5)
        _text(draw, (220, 170), "price you consider", fonts["small"], INK)
        _text(draw, (220, 250), "x 0.20", fonts["mid"], NAVY)
        draw.line((220, 340, 220 + int(420 * unit), 340), fill=(186, 48, 36), width=8)
        _text(draw, (220, 380), "your cash figure", fonts["small"], (186, 48, 36))
        draw.rounded_rectangle((860, 180, 1160, 400), radius=12, fill=GOLD, outline=INK, width=4)
        _text(draw, (890, 210), "compare", fonts["small"], INK)
        _text(draw, (880, 270), number, fonts["mid"], (186, 48, 36))
    else:
        draw.rounded_rectangle((280, 160, 1020, 440), radius=16, fill=(255, 248, 230), outline=INK, width=5)
        _text(draw, (340, 220), "an example", fonts["mid"], INK)
        _text(draw, (340, 310), "not financial advice", fonts["small"], (120, 50, 40))
    return True


def _simple_act(draw, fonts, name: str, unit: float, second: float, number: str) -> bool:
    """Cảnh trần SIMPLE IRA 17.000 đô. Trả về False nếu cảnh không thuộc bài này."""
    if name not in SIMPLE_NAMES:
        return False
    if name == "sopen":
        _text(draw, (220, 140), "SIMPLE IRA", fonts["mid"], NAVY)
        _text(draw, (220, 200), number, fonts["number"], (186, 48, 36))
        _text(draw, (220, 310), "employee limit", fonts["small"], INK)
        for item in range(4):
            _coin(draw, 720 + item * 70, 240 + int(12 * math.sin(second * 3 + item)), 18)
    elif name == "sexample":
        draw.rounded_rectangle((220, 150, 1040, 460), radius=16, fill=(255, 248, 230), outline=INK, width=5)
        _text(draw, (280, 200), "one household example", fonts["mid"], INK)
        _text(draw, (280, 280), "not your statement", fonts["small"], (120, 50, 40))
        _text(draw, (280, 340), "not your tax bill", fonts["small"], (120, 50, 40))
        draw.line((280, 400, 280 + int(460 * unit), 400), fill=(120, 50, 40), width=8)
    elif name == "scap":
        _column(draw, 220, 500, 200, 180, (48, 150, 86), number, fonts["small"])
        _text(draw, (210, 150), "SIMPLE IRA", fonts["small"], NAVY)
        _column(draw, 640, 500, 120, 180, (180, 180, 186), "$24,500", fonts["small"])
        _text(draw, (620, 150), "regular 401(k)", fonts["small"], (120, 50, 40))
        draw.line((640, 250, 820, 360), fill=(186, 48, 36), width=8)
        _text(draw, (620, 200), "not this cap", fonts["small"], (186, 48, 36))
    elif name == "sbase":
        draw.rounded_rectangle((200, 150, 620, 460), radius=12, fill=GOLD, outline=INK, width=5)
        _text(draw, (240, 190), number, fonts["mid"], (186, 48, 36))
        _text(draw, (240, 270), "base limit", fonts["small"], NAVY)
        _text(draw, (240, 330), "this video", fonts["small"], INK)
        draw.rounded_rectangle((700, 150, 1140, 460), radius=12, fill=(255, 230, 230), outline=INK, width=4)
        _text(draw, (740, 190), "age 50", fonts["mid"], (186, 48, 36))
        _text(draw, (740, 270), "catch-up", fonts["small"], INK)
        _text(draw, (740, 330), "separate figure", fonts["small"], NAVY)
    elif name == "ssource":
        draw.rounded_rectangle((280, 120, 1000, 500), radius=12, fill=(255, 252, 242), outline=INK, width=5)
        draw.rectangle((280, 120, 1000, 200), fill=NAVY)
        _text(draw, (360, 145), "IRS", fonts["small"], (255, 255, 255))
        _text(draw, (360, 240), "SIMPLE IRA", fonts["mid"], INK)
        _text(draw, (360, 320), "limit for 2026", fonts["small"], NAVY)
        draw.rectangle((360, 400, 360 + int(420 * min(1, unit + 0.2)), 440), fill=(214, 206, 190))
    elif name == "sfails":
        draw.rounded_rectangle((180, 150, 620, 440), radius=12, fill=(255, 230, 230), outline=INK, width=4)
        _text(draw, (220, 190), "regular 401(k)", fonts["small"], (186, 48, 36))
        _text(draw, (220, 260), "wrong ceiling", fonts["mid"], (186, 48, 36))
        draw.line((220, 340, 220 + int(280 * unit), 340), fill=(186, 48, 36), width=8)
        draw.rounded_rectangle((680, 150, 1140, 440), radius=12, fill=(255, 248, 230), outline=INK, width=4)
        _text(draw, (720, 200), "read the", fonts["small"], NAVY)
        _text(draw, (720, 260), "401(k) limit", fonts["mid"], INK)
    elif name == "sweek":
        draw.rounded_rectangle((180, 140, 820, 500), radius=12, fill=(255, 255, 255), outline=INK, width=5)
        _text(draw, (220, 170), "plan statement", fonts["small"], INK)
        rows = ("plan title", "SIMPLE", "last year deferral")
        for item, label in enumerate(rows):
            y = 230 + item * 70
            if unit > item * 0.25:
                draw.rectangle((230, y, 230 + int(420 * min(1, unit + 0.15)), y + 40), fill=(214, 206, 190))
                _text(draw, (240, y + 4), label, fonts["small"], INK)
        if unit > 0.4:
            draw.ellipse((210, 286, 520, 360), outline=(186, 48, 36), width=5)
        draw.rounded_rectangle((860, 180, 1160, 400), radius=12, fill=GOLD, outline=INK, width=4)
        _text(draw, (890, 210), "write", fonts["small"], INK)
        _text(draw, (880, 270), number, fonts["mid"], (186, 48, 36))
    else:
        draw.rounded_rectangle((280, 160, 1020, 440), radius=16, fill=(255, 248, 230), outline=INK, width=5)
        _text(draw, (340, 220), "an example", fonts["mid"], INK)
        _text(draw, (340, 310), "not financial advice", fonts["small"], (120, 50, 40))
    return True


def _cap_tip(name: str) -> tuple[float, float]:
    spots = {
        "copen": (260, 360),
        "cexample": (300, 380),
        "clarger": (280, 360),
        "ccatch": (240, 340),
        "csource": (340, 380),
        "cfails": (260, 360),
        "cweek": (300, 380),
        "cadvice": (360, 320),
    }
    return spots.get(name, (320, 340))


def _cap_act(draw, fonts, name: str, unit: float, second: float, number: str) -> bool:
    """Cảnh trần cộng 72.000 đô. Trả về False nếu cảnh không thuộc bài này."""
    if name not in CAP_NAMES:
        return False
    if name == "copen":
        _text(draw, (180, 130), "annual additions", fonts["small"], NAVY)
        _text(draw, (180, 180), number, fonts["number"], (186, 48, 36))
        labels = (("employee", (48, 150, 86)), ("employer", (36, 92, 176)))
        for item, (label, fill) in enumerate(labels):
            height = 70 + int(90 * unit) + item * 20
            _column(draw, 220 + item * 280, 520, height, 150, fill, label, fonts["small"])
        _text(draw, (500, 250), "+", fonts["mid"], INK)
        _text(draw, (640, 200), "not catch-up", fonts["small"], (120, 50, 40))
    elif name == "cexample":
        draw.rounded_rectangle((220, 150, 1040, 480), radius=16, fill=(255, 248, 230), outline=INK, width=5)
        _text(draw, (280, 200), "one household example", fonts["mid"], INK)
        _text(draw, (280, 280), "not your plan notice", fonts["small"], (120, 50, 40))
        draw.line((280, 360, 280 + int(460 * unit), 360), fill=(120, 50, 40), width=8)
    elif name == "clarger":
        _column(draw, 220, 500, 120, 160, (48, 150, 86), "$24,500", fonts["small"])
        _text(draw, (210, 140), "employee limit", fonts["small"], NAVY)
        grow = 160 + int(160 * unit)
        _column(draw, 620, 500, grow, 180, (36, 92, 176), number, fonts["small"])
        _text(draw, (620, 130), "employer adds money", fonts["small"], NAVY)
        for item in range(4):
            _coin(draw, 430 + int(140 * unit) + item * 8, 260 + item * 18, 14)
    elif name == "ccatch":
        draw.ellipse((200, 150, 620, 480), outline=NAVY, width=8)
        _text(draw, (280, 250), number, fonts["mid"], (186, 48, 36))
        _text(draw, (300, 330), "the cap", fonts["small"], NAVY)
        draw.rounded_rectangle((720, 180, 1120, 420), radius=12, fill=(255, 230, 230), outline=(186, 48, 36), width=4)
        _text(draw, (780, 220), "catch-up", fonts["mid"], (186, 48, 36))
        _text(draw, (770, 310), "stays outside", fonts["small"], INK)
        draw.line((620, 300, 720, 300), fill=(186, 48, 36), width=6)
    elif name == "csource":
        draw.rounded_rectangle((280, 120, 1000, 500), radius=12, fill=(255, 252, 242), outline=INK, width=5)
        draw.rectangle((280, 120, 1000, 200), fill=NAVY)
        _text(draw, (360, 145), "IRS", fonts["small"], (255, 255, 255))
        _text(draw, (360, 240), "annual additions", fonts["mid"], INK)
        _text(draw, (360, 320), "limit for 2026", fonts["small"], NAVY)
        draw.rectangle((360, 400, 360 + int(420 * min(1, unit + 0.2)), 440), fill=(214, 206, 190))
    elif name == "cfails":
        draw.rounded_rectangle((160, 160, 560, 420), radius=12, fill=(255, 248, 230), outline=INK, width=4)
        _text(draw, (210, 200), "one employer", fonts["small"], INK)
        draw.rounded_rectangle((640, 160, 1120, 420), radius=12, fill=(255, 230, 230), outline=INK, width=4)
        _text(draw, (690, 200), "related employer", fonts["small"], (186, 48, 36))
        _text(draw, (240, 460), "the cap is per employer group", fonts["small"], NAVY)
        _text(draw, (240, 510), "your notice controls", fonts["small"], (120, 50, 40))
    elif name == "cweek":
        draw.rounded_rectangle((180, 140, 760, 520), radius=12, fill=(255, 255, 255), outline=INK, width=5)
        _text(draw, (220, 170), "last statement", fonts["small"], INK)
        rows = ("your deferral", "employer money", "exclude catch-up")
        for item, label in enumerate(rows):
            y = 240 + item * 70
            if unit > item * 0.25:
                draw.rectangle((230, y, 230 + int(360 * min(1, unit + 0.2)), y + 36), fill=(214, 206, 190))
                _text(draw, (240, y + 2), label, fonts["small"], INK)
        draw.rounded_rectangle((820, 180, 1160, 420), radius=12, fill=GOLD, outline=INK, width=4)
        _text(draw, (860, 220), "compare", fonts["small"], INK)
        _text(draw, (850, 280), number, fonts["mid"], (186, 48, 36))
    else:
        draw.rounded_rectangle((280, 160, 1020, 440), radius=16, fill=(255, 248, 230), outline=INK, width=5)
        _text(draw, (340, 220), "an example", fonts["mid"], INK)
        _text(draw, (340, 310), "not financial advice", fonts["small"], (120, 50, 40))
    return True


def _band_tip(name: str) -> tuple[float, float]:
    spots = {
        "bopen": (250, 320),
        "bexample": (280, 360),
        "breplace": (300, 340),
        "bextra": (260, 340),
        "bsource": (340, 360),
        "bfails": (220, 360),
        "bweek": (280, 360),
        "badvice": (360, 300),
    }
    return spots.get(name, (320, 300))


def _band_act(draw, fonts, name: str, unit: float, second: float, number: str) -> bool:
    """Cảnh catch-up tuổi 60–63. Trả về False nếu cảnh không thuộc bài này."""
    if name not in BAND_NAMES:
        return False
    if name == "bopen":
        ages = ("60", "61", "62", "63")
        for item, age in enumerate(ages):
            x = 220 + item * 180
            lift = int(18 * math.sin(second * 3 + item))
            draw.rounded_rectangle((x, 150 + lift, x + 150, 280 + lift), radius=12, fill=GOLD, outline=INK, width=4)
            _text(draw, (x + 36, 180 + lift), age, fonts["mid"], INK)
        _text(draw, (240, 310), number, fonts["mid"], (186, 48, 36))
        _text(draw, (560, 330), "instead of $8,000", fonts["small"], NAVY)
    elif name == "bexample":
        draw.rounded_rectangle((240, 150, 1040, 460), radius=16, fill=(255, 248, 230), outline=INK, width=5)
        _text(draw, (300, 200), "one household example", fonts["mid"], INK)
        _text(draw, (300, 280), "not your statement", fonts["small"], (120, 50, 40))
        draw.line((300, 340, 300 + int(420 * unit), 340), fill=(120, 50, 40), width=8)
    elif name == "breplace":
        draw.rounded_rectangle((220, 150, 560, 360), radius=12, fill=(230, 230, 236), outline=INK, width=4)
        _text(draw, (260, 190), "$8,000", fonts["mid"], (140, 140, 140))
        draw.line((250, 230, 520, 270), fill=(186, 48, 36), width=8)
        _text(draw, (270, 290), "replaced", fonts["small"], (186, 48, 36))
        draw.rounded_rectangle((620, 140, 1080, 380), radius=12, fill=GOLD, outline=INK, width=5)
        _text(draw, (680, 180), number, fonts["mid"], (186, 48, 36))
        _text(draw, (680, 280), "on top of $24,500", fonts["small"], NAVY)
    elif name == "bextra":
        draw.rounded_rectangle((200, 150, 620, 460), radius=12, fill=(255, 230, 230), outline=INK, width=4)
        _text(draw, (240, 190), "$8,000 + $11,250", fonts["small"], (186, 48, 36))
        _text(draw, (280, 280), "not extra", fonts["mid"], (186, 48, 36))
        draw.line((250, 250, 560, 360), fill=(186, 48, 36), width=8)
        draw.rounded_rectangle((680, 150, 1140, 460), radius=12, fill=(255, 248, 230), outline=INK, width=4)
        _text(draw, (730, 190), "the higher one", fonts["small"], NAVY)
        _text(draw, (760, 280), number, fonts["mid"], (186, 48, 36))
    elif name == "bsource":
        draw.rounded_rectangle((300, 120, 980, 500), radius=12, fill=(255, 252, 242), outline=INK, width=5)
        draw.rectangle((300, 120, 980, 190), fill=NAVY)
        _text(draw, (360, 140), "IRS notice", fonts["small"], (255, 255, 255))
        _text(draw, (360, 240), "IR-2025-111", fonts["mid"], INK)
        _text(draw, (360, 330), "SECURE 2.0", fonts["small"], NAVY)
        for row in range(2):
            draw.rectangle((360, 390 + row * 36, 360 + int(400 * min(1, unit + 0.2)), 410 + row * 36), fill=(214, 206, 190))
    elif name == "bfails":
        draw.rounded_rectangle((200, 150, 560, 420), radius=12, fill=(255, 230, 230), outline=INK, width=4)
        _text(draw, (250, 190), "age 59", fonts["mid"], (186, 48, 36))
        draw.rounded_rectangle((620, 150, 980, 420), radius=12, fill=(255, 230, 230), outline=INK, width=4)
        _text(draw, (670, 190), "age 64", fonts["mid"], (186, 48, 36))
        _text(draw, (280, 340), "back to $8,000", fonts["small"], NAVY)
    elif name == "bweek":
        ages = ("60", "61", "62", "63")
        draw.rounded_rectangle((220, 140, 1080, 480), radius=12, fill=(255, 255, 255), outline=INK, width=5)
        _text(draw, (280, 170), "plan notice", fonts["small"], INK)
        for item, age in enumerate(ages):
            x = 280 + item * 180
            ring = 6 + int(4 * abs(math.sin(second * 3 + item)))
            draw.ellipse((x - ring, 250 - ring, x + 120 + ring, 360 + ring), outline=(186, 48, 36), width=5)
            _text(draw, (x + 28, 280), age, fonts["mid"], NAVY)
    else:
        draw.rounded_rectangle((300, 160, 1000, 420), radius=16, fill=(255, 248, 230), outline=INK, width=5)
        _text(draw, (360, 220), "an example", fonts["mid"], INK)
        _text(draw, (360, 300), "not financial advice", fonts["small"], (120, 50, 40))
    return True


def _act(draw, fonts, name: str, unit: float, second: float, index: int, number: str) -> None:
    _room(draw, index)
    unit = max(0.0, min(1.0, unit))
    if _close_act(draw, fonts, name, unit, second, number):
        tip_x, tip_y = _close_tip(name)
        _host(draw, tip_x, tip_y, second)
        return
    if _fha_act(draw, fonts, name, unit, second, number):
        tip_x, tip_y = _fha_tip(name)
        _host(draw, tip_x, tip_y, second)
        return
    if _three_act(draw, fonts, name, unit, second, number):
        tip_x, tip_y = _three_tip(name)
        _host(draw, tip_x, tip_y, second)
        return
    if _down_act(draw, fonts, name, unit, second, number):
        tip_x, tip_y = _down_tip(name)
        _host(draw, tip_x, tip_y, second)
        return
    if _simple_act(draw, fonts, name, unit, second, number):
        tip_x, tip_y = _simple_tip(name)
        _host(draw, tip_x, tip_y, second)
        return
    if _cap_act(draw, fonts, name, unit, second, number):
        tip_x, tip_y = _cap_tip(name)
        _host(draw, tip_x, tip_y, second)
        return
    if _band_act(draw, fonts, name, unit, second, number):
        tip_x, tip_y = _band_tip(name)
        _host(draw, tip_x, tip_y, second)
        return
    if name == "open":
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
