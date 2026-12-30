"""Tách lời đọc thành đoạn tiếng Việt và đoạn tiếng Anh.

Giọng Việt đọc sai từ tiếng Anh và mã chữ. Những đoạn đó được đọc bằng giọng Anh.
Mã ngắn, mã có số, hoặc mã không phải từ tiếng Anh thì đọc từng chữ.
"""

from __future__ import annotations

import re

VI_ASCII = {
    "ba", "bao", "bi", "cao", "cho", "chu", "con", "cung", "danh", "di", "do",
    "dung", "ghi", "hai", "hay", "ho", "in", "khi", "lo", "mili", "ngay", "nhau",
    "qua", "ra", "sai", "sao", "sau", "theo", "thi", "tin", "trang", "trong",
    "trung", "truy", "vi", "xem", "xong", "xung", "la", "va", "cua", "mot",
    "cac", "nay", "de", "tu", "voi", "khong", "duoc", "thi", "se", "da",
    "quanh", "tham", "thay", "an", "toan", "luong", "sang", "suy", "hao",
    "chung", "gian", "giao", "khai",
}
ONES = (
    "zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine",
    "ten", "eleven", "twelve", "thirteen", "fourteen", "fifteen", "sixteen",
    "seventeen", "eighteen", "nineteen",
)
TENS = ("", "", "twenty", "thirty", "forty", "fifty", "sixty", "seventy", "eighty", "ninety")
WORDISH = {
    "wifi", "begin", "status", "connected", "password", "board", "serial",
    "local", "host", "name", "mode", "null", "config", "gateway", "subnet",
    "true", "false", "client", "static", "auto", "reconnect", "disconnect",
    "multi", "scan", "network", "channel", "setup", "loop", "input", "output",
    "high", "low", "falling", "rising", "change", "analog", "read", "write",
    "digital", "resolution", "milli", "volts", "millivolt", "millivolts", "attach", "detach", "fade",
    "frequency", "interrupt", "soft", "access", "point", "address", "station",
    "field", "update", "header", "key", "keys", "write", "data", "internet",
    "arduino", "espressif", "bluetooth", "thingspeak", "mathworks", "wokwi",
    "video", "chip", "logic", "menu", "module", "tab", "web", "linux",
    "windows", "macos", "core", "manager", "examples", "getting", "started",
    "systems", "guest", "pin", "duty", "clock", "callback", "passive",
    "async", "bit", "run", "post", "get", "connected", "pull", "up", "down",
    "event", "remove", "server", "scan", "code", "hostname", "oneshot", "short",
}
ACRONYM = {
    "ssid", "rssi", "gpio", "adc", "pwm", "nvs", "usb", "api", "http", "https",
    "led", "sta", "ip", "ap", "ide", "com", "ram", "iot", "pwm", "ledc",
    "bps", "url", "rgb", "sda", "scl", "gnd", "vin", "ftm",
}


def _viet(token: str) -> bool:
    return bool(re.search(r"[À-ỹĂăÂâÊêÔôƠơƯưĐđ]", token))


def _core(token: str) -> str:
    return token.strip(".,;:!?()[]{}\"'“”")


def language_of(token: str) -> str:
    core = _core(token)
    if not core or not re.search(r"[A-Za-z]", core):
        return "vi"
    if _viet(core):
        return "vi"
    if core.lower() in VI_ASCII:
        return "vi"
    return "en"


def _number(value: int) -> str:
    if value < 20:
        return ONES[value]
    if value < 100:
        ten, one = divmod(value, 10)
        return TENS[ten] if one == 0 else f"{TENS[ten]} {ONES[one]}"
    if value < 1000:
        hundred, rest = divmod(value, 100)
        head = f"{ONES[hundred]} hundred"
        return head if rest == 0 else f"{head} {_number(rest)}"
    thousand, rest = divmod(value, 1000)
    head = f"{_number(thousand)} thousand"
    return head if rest == 0 else f"{head} {_number(rest)}"


def _spell(part: str) -> str:
    bits = []
    for piece in re.findall(r"[A-Za-z]+|\d+", part):
        if piece.isdigit():
            bits.append(_number(int(piece)))
        else:
            bits.extend(letter.upper() for letter in piece)
    return " ".join(bits)


def _camel(part: str) -> list[str]:
    return re.findall(r"[A-Z]+(?=[A-Z][a-z]|\d|$)|[A-Z]?[a-z]+|\d+", part) or [part]


def _say_part(part: str) -> str:
    if not part:
        return ""
    if part.lower() in {"wifi", "wi-fi"}:
        return "wifi"
    if re.fullmatch(r"\d+", part):
        return _number(int(part))
    pieces = _camel(part)
    spoken = []
    for piece in pieces:
        letters = re.sub(r"[^A-Za-z]", "", piece)
        if re.search(r"\d", piece):
            spoken.append(_spell(piece))
        elif piece.lower() in ACRONYM or (
            letters.isupper() and piece.lower() not in WORDISH and (len(letters) <= 5 or not letters.isalpha())
        ):
            spoken.append(_spell(piece))
        elif piece.lower() == "pullup":
            spoken.append("pull up")
        elif piece.lower() == "pulldown":
            spoken.append("pull down")
        else:
            spoken.append(piece.lower() if piece.lower() in WORDISH or piece.isupper() else piece)
    return " ".join(spoken)


NAMED = {
    "softap": "soft A P",
    "softapip": "soft A P I P",
    "softapgetstationnum": "soft A P get station number",
    "softapssid": "soft A P S S I D",
    "softapdisconnect": "soft A P disconnect",
    "softapconfig": "soft A P config",
    "wifioff": "wifi off",
    "ftm": "F T M",
    "attachinterruptarg": "attach interrupt arg",
    "onhigh": "O N H I G H",
    "onhigh_we": "O N H I G H W E",
    "soc": "S O C",
    "macos": "mac O S",
    "esp32-c2": "E S P thirty two C two",
    "esp32-c3": "E S P thirty two C three",
    "esp32-c5": "E S P thirty two C five",
    "esp32-c6": "E S P thirty two C six",
    "esp32-c61": "E S P thirty two C six one",
    "esp32-h2": "E S P thirty two H two",
    "esp32-p4": "E S P thirty two P four",
    "esp32-s2": "E S P thirty two S two",
    "esp32-s3": "E S P thirty two S three",
    "esp32-s31": "E S P thirty two S three one",
    "0x55": "zero x five five",
    "hz": "hertz",
}


def english_speech(token: str) -> str:
    core = _core(token)
    named = NAMED.get(core.lower())
    if named:
        return named
    core = core.replace("Wi-Fi", "wifi").replace("WiFi", "wifi")
    core = core.replace("/", " slash ").replace(".", " dot ").replace("_", " ").replace("-", " ")
    parts = [part for part in re.split(r"\s+", core) if part]
    return " ".join(_say_part(part) for part in parts)


def segments(text: str) -> list[dict]:
    rows: list[dict] = []
    for raw in text.split():
        lang = language_of(raw)
        spoken = raw if lang == "vi" else english_speech(raw)
        if rows and rows[-1]["lang"] == lang:
            rows[-1]["text"] += " " + spoken
            rows[-1]["tokens"].append(raw)
        else:
            rows.append({"lang": lang, "text": spoken, "tokens": [raw]})
    return rows
