"""Cách đọc thuật ngữ tiếng Anh cho giọng tiếng Việt.

Cả câu, kể cả từ tiếng Anh, do một giọng Việt đọc liền mạch. File này chỉ đổi
cách viết gửi cho bộ đọc để thuật ngữ nghe rõ hơn. Phụ đề giữ nguyên chữ gốc.
"""

from __future__ import annotations

import re

# Từ thông dụng như ESP32, Arduino, Wi-Fi, Bluetooth, IoT, GPIO, LED, USB, I2C
# được giọng Việt đọc rõ sẵn nên giữ nguyên.
SAY = {
    "code": "cốt",
    "setup": "sét ắp",
    "loop": "lúp",
    "ide": "ai đi i",
    "adc": "a đê xê",
    "pwm": "pê đắp liu em",
    "sda": "ét đi ây",
    "scl": "ét xi eo",
    "ap": "ây pi",
    "softap": "soft ây pi",
    "wire": "oai ơ",
    "byte": "bai",
    "falling": "pho linh",
    "rising": "rai dinh",
    "change": "chên",
    "detachinterrupt": "đi tách interrupt",
    "esp-now": "ESP nao",
    "ghz": "gi ga héc",
    "python": "pai thon",
    "nrf52": "N R F 52",
}

_EDGE = re.compile(r"^([^\w]*)(.*?)([^\w]*)$")


def _say(core: str) -> str:
    low = core.lower()
    if low in SAY:
        return SAY[low]
    if not core.isascii():
        return core
    if re.fullmatch(r"\d+(\.\d+){3}", core):
        return " chấm ".join(core.split("."))
    if re.fullmatch(r"\d+\.\d+", core):
        return core.replace(".", " phẩy ")
    if "_" in core:
        return " ".join(_say(p.lower()) for p in core.split("_") if p)
    if re.fullmatch(r"[A-Za-z]+\d+-\w+", core):
        return core.replace("-", " ")
    if re.fullmatch(r"[a-z]+([A-Z][a-z]+)+", core):
        return " ".join(re.findall(r"[A-Z]?[a-z]+", core)).lower()
    return core


def spoken_form(token: str) -> str:
    head, core, tail = _EDGE.match(token).groups()
    return head + _say(core) + tail if core else token


def prepare(text: str) -> tuple[str, list[tuple[str, str]]]:
    """Trả về câu gửi cho bộ đọc và cặp (chữ phụ đề, chữ đọc) của từng từ."""
    pairs = [(token, spoken_form(token)) for token in text.split()]
    return " ".join(say for _, say in pairs), pairs


def _letters(text: str) -> str:
    return "".join(ch for ch in text.lower() if ch.isalnum())


def align(pairs: list[tuple[str, str]], bounds: list[tuple[float, float, str]], seconds: float) -> list[tuple[float, float, str]]:
    """Gắn mốc thời gian của bộ đọc về từng chữ phụ đề.

    Một chữ phụ đề có thể được đọc thành nhiều tiếng, và bộ đọc đôi khi gộp
    hoặc tách từ. Vì vậy mốc được khớp theo vị trí ký tự trong câu.
    """
    if not pairs:
        return []
    marks: list[tuple[int, int, float, float]] = []
    pos = 0
    for start, end, heard in bounds:
        n = len(_letters(heard))
        if n:
            marks.append((pos, pos + n, start, end))
            pos += n
    sizes = [len(_letters(say)) for _, say in pairs]
    total = sum(sizes)
    if not marks or not total:
        step = seconds / len(pairs)
        return [(i * step, (i + 1) * step, tok) for i, (tok, _) in enumerate(pairs)]
    scale = pos / total

    def time_at(x: float, closing: bool) -> float:
        x *= scale
        for a, b, start, end in marks:
            if x < b - 1e-6 or (closing and x <= b + 1e-6):
                return start + (end - start) * max(0.0, (x - a) / (b - a))
        return marks[-1][3]

    out, cursor, last = [], 0, 0.0
    for (token, _), n in zip(pairs, sizes):
        start = time_at(cursor, False) if n else last
        end = time_at(cursor + n, True) if n else last
        out.append((start, max(start, end), token))
        cursor += n
        last = end
    return out
