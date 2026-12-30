"""Mô phỏng board ESP32, dây nối và thao tác cho video Hiếu IoT.

Hình nằm trong vùng sân khấu. Nhãn đặt cạnh linh kiện, không đè lên board.
Không bịa số đo: giá trị trên hình chỉ là trạng thái minh họa của bước đang nói.
"""

from __future__ import annotations

import math
from pathlib import Path

from PIL import ImageDraw, ImageFont

INK = (8, 16, 18)
PCB = (18, 92, 62)
PCB_EDGE = (12, 64, 44)
SHIELD = (168, 176, 180)
PIN = (212, 176, 64)
WIRE_RED = (220, 64, 64)
WIRE_BLACK = (36, 40, 44)
WIRE_YELLOW = (232, 188, 48)
WIRE_BLUE = (64, 140, 220)
LED_OFF = (90, 36, 36)
LED_ON = (255, 72, 64)
WHITE = (245, 248, 247)
MUTED = (186, 206, 202)
TEAL = (46, 196, 182)
AMBER = (255, 196, 72)
PANEL = (10, 28, 32)
# Mép phải an toàn của Short dọc, tránh cột nút của YouTube.
SHORT_SAFE_RIGHT = 916


def scene_for(lesson_id: str, beat: dict) -> str:
    key = (beat.get("kicker") or "").upper()
    table = {
        "thingspeak": {
            "BÀI 1": "cloud",
            "KÊNH": "cloud",
            "KHÓA GHI": "cloud",
            "GIỚI HẠN": "serial",
            "ĐO WI-FI": "wifi",
            "THƯ VIỆN": "code",
            "KẾT NỐI": "wifi",
            "GỬI POST": "cloud",
            "CÁCH GET": "cloud",
            "KẾT QUẢ": "serial",
            "WOKWI": "wifi",
            "LỖI HAY GẶP": "cloud",
            "NGUỒN": "board",
        },
        "gpio": {
            "GPIO": "board",
            "HAI CHẾ ĐỘ": "button-led",
            "PINMODE": "code",
            "ĐIỆN TRỞ": "pullup",
            "GHI": "led",
            "ĐỌC": "button",
            "VÍ DỤ": "button-led",
            "GIỚI HẠN": "board",
            "NGUỒN": "board",
            "NÚT": "button",
            "PULLUP": "pullup",
        },
        "wifi-sta": {
            "WI-FI": "wifi-modes",
            "STA": "wifi",
            "THƯ VIỆN": "code",
            "CHỜ": "wifi",
            "IP": "serial",
            "TÊN MÁY": "board",
            "IP TĨNH": "serial",
            "MẤT MẠNG": "wifi-retry",
            "NGẮT": "wifi-off",
            "NHIỀU MẠNG": "scan",
            "BEGIN": "code",
            "NGUỒN": "board",
        },
        "wifi-scan": {
            "QUÉT": "scan",
            "CHỜ": "serial",
            "BẮT ĐẦU": "scan",
            "BẤT ĐỒNG BỘ": "serial",
            "ĐỌC": "serial",
            "DỌN": "serial",
            "VÍ DỤ": "code",
            "THAM SỐ": "code",
            "IN DANH SÁCH": "serial",
            "SỰ KIỆN": "scan",
            "LƯU Ý": "code",
            "NGUỒN": "scan",
        },
        "adc": {
            "ADC": "adc",
            "ONESHOT": "adc",
            "THÔ": "adc",
            "MILLIVOLT": "adc",
            "ĐỘ PHÂN GIẢI": "adc",
            "SUY HAO": "adc",
            "VÍ DỤ": "serial",
            "BIT": "adc",
            "MV": "adc",
            "NGUỒN": "adc",
        },
        "ledc": {
            "LEDC": "ledc",
            "KÊNH": "ledc",
            "GẮN": "ledc",
            "BIT": "ledc",
            "GHI": "ledc",
            "MỜ": "ledc",
            "VÍ DỤ": "ledc",
            "ANALOGWRITE": "ledc",
            "BÁO XONG": "ledc",
            "ÂM THANH": "ledc",
            "ĐỔI VÀ GỠ": "ledc",
            "PWM": "ledc",
            "NGUỒN": "ledc",
        },
        "softap": {
            "AP": "softap",
            "DÙNG": "softap",
            "BẬT": "code",
            "IP": "serial",
            "ĐẾM": "softap",
            "TÊN": "softap",
            "TẮT": "softap",
            "MẬT KHẨU": "softap",
            "IP TĨNH": "serial",
            "VÍ DỤ": "softap",
            "SỰ KIỆN": "softap",
            "NGUỒN": "board",
        },
        "interrupt": {
            "NGẮT": "button",
            "GẮN": "code",
            "CHẾ ĐỘ": "button",
            "THAM SỐ": "code",
            "VÍ DỤ": "button",
            "ĐẾM": "serial",
            "GỠ": "button",
            "KÉO LÊN": "pullup",
            "HÀM NGẮT": "code",
            "FALLING": "button",
            "NGUỒN": "board",
        },
        "gioi-thieu": {
            "ESP32": "board",
            "IOT": "board",
            "TIẾT KIỆM": "board",
            "THỨC": "board",
            "CÔNG SUẤT": "board",
            "DẠNG": "board",
            "CORE": "code",
            "CHIP": "board",
            "MÁY TÍNH": "code",
            "VÍ DỤ": "code",
            "LƯU Ý": "board",
            "NGỦ": "board",
            "NGUỒN": "board",
        },
        "i2c": {
            "I2C": "i2c",
            "ĐỊA CHỈ": "i2c",
            "KÉO LÊN": "i2c",
            "MASTER": "i2c",
            "CHÂN": "i2c",
            "GHI": "i2c",
            "ĐỌC": "i2c",
            "VÍ DỤ": "serial",
            "SLAVE": "code",
            "TIMEOUT": "code",
            "NGUỒN": "i2c",
        },
    }
    return table.get(lesson_id, {}).get(key, "board")


def picture_lead(scene: str, beat: dict | None = None, compact: bool = False) -> str:
    # Bài ADC đổi nhãn cạnh cảm biến theo từng nhịp. Câu dẫn phải gọi đúng nhãn đang hiện.
    if scene == "adc":
        leads = {
            "ADC": "Trên hình, cạnh cảm biến hiện chữ ADC.",
            "ONESHOT": "Trên hình, cạnh cảm biến hiện chữ OneShot.",
            "THÔ": "Trên hình, cạnh cảm biến hiện analogRead và dòng chưa hiệu chuẩn.",
            "MILLIVOLT": "Trên hình, cạnh cảm biến hiện analogReadMilliVolts và dòng millivolt đã hiệu chuẩn.",
            "ĐỘ PHÂN GIẢI": "Trên hình, cạnh cảm biến hiện 12 bit và dòng ESP32-S2 bản v0.0 là 13 bit.",
            "SUY HAO": "Trên hình, cạnh cảm biến hiện bốn mức suy hao và dòng xem bảng từng chip.",
            "MV": "Trên hình, cạnh cảm biến hiện analogReadMilliVolts và dòng millivolt đã hiệu chuẩn.",
            "BIT": "Trên hình, cạnh cảm biến hiện 12 bit và dòng ESP32-S2 bản v0.0 là 13 bit.",
            "NGUỒN": "Trên hình, cạnh cảm biến hiện ADC và dòng nguồn Espressif.",
        }
        kicker = (beat or {}).get("kicker") or ""
        short_leads = {
            "ADC": "Trên hình, cạnh cảm biến hiện chữ ADC.",
            "THÔ": "Trên hình, cạnh cảm biến hiện analogRead.",
            "MV": "Trên hình, cạnh cảm biến hiện analogReadMilliVolts.",
            "BIT": "Trên hình, cạnh cảm biến hiện 12 bit.",
            "NGUỒN": "Trên hình, cạnh cảm biến hiện ADC.",
        }
        if compact and kicker in short_leads:
            return short_leads[kicker]
        if kicker in leads:
            return leads[kicker]
    # Bài LEDC đổi nhãn cạnh đèn theo từng nhịp. Câu dẫn phải gọi đúng nhãn đang hiện.
    if scene == "ledc":
        leads = {
            "LEDC": "Trên hình, cạnh đèn LED hiện chữ LEDC và dòng độ sáng theo PWM.",
            "KÊNH": "Trên hình, cạnh đèn LED hiện ESP32 có 16 kênh và dòng xem bảng từng chip.",
            "GẮN": "Trên hình, cạnh đèn LED hiện ledcAttach và dòng kênh chọn tự động.",
            "BIT": "Trên hình, cạnh đèn LED hiện 1 đến 14 bit và dòng ESP32 tới 20 bit.",
            "GHI": "Trên hình, cạnh đèn LED hiện ledcWrite và dòng sáng hẳn là 2 mũ độ phân giải.",
            "MỜ": "Trên hình, cạnh đèn LED hiện ledcFade và dòng duty đầu tới duty đích.",
            "VÍ DỤ": "Trên hình, cạnh đèn LED hiện 5000 Hz, 12 bit và dòng duty 0 tới 4096.",
            "ANALOGWRITE": "Trên hình, cạnh đèn LED hiện analogWrite và dòng 0 tắt, 255 sáng.",
            "BÁO XONG": "Trên hình, cạnh đèn LED hiện ledcFadeWithInterrupt và dòng gọi hàm khi xong.",
            "ÂM THANH": "Trên hình, cạnh đèn LED hiện ledcWriteTone và dòng xung 50 phần trăm.",
            "ĐỔI VÀ GỠ": "Trên hình, cạnh đèn LED hiện ledcChangeFrequency và ledcDetach.",
            "PWM": "Trên hình, cạnh đèn LED hiện chữ LEDC và dòng độ sáng theo PWM.",
            "NGUỒN": "Trên hình, cạnh đèn LED hiện LEDC và dòng nguồn Espressif.",
        }
        short_leads = {
            "PWM": "Trên hình, cạnh đèn LED hiện chữ LEDC.",
            "GẮN": "Trên hình, cạnh đèn LED hiện ledcAttach.",
            "GHI": "Trên hình, cạnh đèn LED hiện ledcWrite.",
            "MỜ": "Trên hình, cạnh đèn LED hiện ledcFade.",
            "NGUỒN": "Trên hình, cạnh đèn LED hiện LEDC.",
        }
        kicker = (beat or {}).get("kicker") or ""
        if compact and kicker in short_leads:
            return short_leads[kicker]
        if kicker in leads:
            return leads[kicker]
    # Bài Soft AP đổi nhãn cạnh bộ phát theo từng nhịp. Câu dẫn phải gọi đúng nhãn đang hiện.
    if scene == "softap":
        leads = {
            "AP": "Trên hình, cạnh bộ phát hiện Soft AP và dòng ESP32 tự phát mạng.",
            "DÙNG": "Trên hình, cạnh bộ phát hiện HTTP trên ESP32 và dòng máy khác vào mạng.",
            "ĐẾM": "Trên hình, cạnh bộ phát hiện softAPgetStationNum và dòng số máy đang nối.",
            "TÊN": "Trên hình, cạnh bộ phát hiện softAPSSID và dòng tên mạng đang phát.",
            "TẮT": "Trên hình, cạnh bộ phát hiện softAPdisconnect và dòng wifioff mặc định false.",
            "MẬT KHẨU": "Trên hình, cạnh bộ phát hiện mật khẩu và dòng dài hơn 7 ký tự.",
            "VÍ DỤ": "Trên hình, cạnh bộ phát hiện NetworkServer và dòng cổng 80.",
            "SỰ KIỆN": "Trên hình, cạnh bộ phát hiện AP_STACONNECTED và dòng AP_STAIPASSIGNED.",
        }
        short_leads = {
            "AP": "Trên hình, cạnh bộ phát hiện Soft AP.",
            "ĐẾM": "Trên hình, cạnh bộ phát hiện softAPgetStationNum.",
        }
        kicker = (beat or {}).get("kicker") or ""
        if compact and kicker in short_leads:
            return short_leads[kicker]
        if kicker in leads:
            return leads[kicker]
    # Bài ngắt đổi nhãn cạnh nút theo từng nhịp. Câu dẫn phải gọi đúng nhãn đang hiện.
    if (beat or {}).get("lesson") == "interrupt" and scene in {"button", "pullup"}:
        leads = {
            "NGẮT": "Trên hình, cạnh nút hiện ngắt GPIO và dòng ESP32 hỗ trợ ngắt.",
            "CHẾ ĐỘ": "Trên hình, cạnh nút hiện FALLING và dòng RISING và CHANGE.",
            "VÍ DỤ": "Trên hình, cạnh nút hiện chân 23 và 18 và dòng INPUT_PULLUP, FALLING.",
            "GỠ": "Trên hình, cạnh nút hiện detachInterrupt và dòng gỡ sau 10000 ms.",
            "FALLING": "Trên hình, cạnh nút hiện FALLING và dòng tín hiệu xuống.",
            "KÉO LÊN": "Trên hình, cạnh nút hiện điện trở kéo lên và dòng khoảng 45 kΩ.",
        }
        short_leads = {
            "NGẮT": "Trên hình, cạnh nút hiện ngắt GPIO.",
            "FALLING": "Trên hình, cạnh nút hiện FALLING.",
            "GỠ": "Trên hình, cạnh nút hiện detachInterrupt.",
        }
        kicker = (beat or {}).get("kicker") or ""
        if compact and kicker in short_leads:
            return short_leads[kicker]
        if kicker in leads:
            return leads[kicker]
    # Bài giới thiệu đổi nhãn cạnh board theo từng nhịp. Câu dẫn phải gọi đúng nhãn đang hiện.
    if (beat or {}).get("lesson") == "gioi-thieu":
        leads = {
            "ESP32": "Trên hình, cạnh board hiện Wi-Fi và Bluetooth và dòng SoC băng 2.4 GHz.",
            "IOT": "Trên hình, cạnh board hiện di động, thiết bị đeo và dòng ứng dụng IoT.",
            "TIẾT KIỆM": "Trên hình, cạnh board hiện clock gating và dòng nhiều chế độ nguồn.",
            "THỨC": "Trên hình, cạnh board hiện thức theo chu kỳ và dòng khi có điều kiện đã đặt.",
            "CÔNG SUẤT": "Trên hình, cạnh board hiện công suất phát và dòng tầm phủ và điện năng.",
            "DẠNG": "Trên hình, cạnh board hiện dạng chip và dòng hoặc dạng module.",
            "CORE": "Trên hình, dưới board hiện Boards Manager và dòng Espressif và cộng đồng.",
            "CHIP": "Trên hình, cạnh board hiện ổn định đến ESP32-S31 và dòng C2 và C61 cần ESP-IDF.",
            "MÁY TÍNH": "Trên hình, dưới board hiện Windows, Linux, macOS và dòng Arduino IDE.",
            "VÍ DỤ": "Trên hình, dưới board hiện menu Examples và dòng thư mục từng thư viện.",
            "LƯU Ý": "Trên hình, cạnh board hiện chỉ kiểm thử ESP32 và dòng ESP8266 chưa bảo đảm.",
            "NGỦ": "Trên hình, cạnh board hiện thức theo chu kỳ và dòng chỉ thức khi cần.",
            "NGUỒN": "Trên hình, cạnh board hiện Getting Started và dòng nguồn Espressif.",
        }
        short_leads = {
            "ESP32": "Trên hình hiện Wi-Fi và Bluetooth.",
            "IOT": "Trên hình hiện ứng dụng IoT.",
            "NGỦ": "Trên hình hiện thức theo chu kỳ.",
            "CORE": "Trên hình hiện Boards Manager.",
            "NGUỒN": "Trên hình hiện Getting Started.",
        }
        kicker = (beat or {}).get("kicker") or ""
        if compact and kicker in short_leads:
            return short_leads[kicker]
        if kicker in leads:
            return leads[kicker]
    if scene == "i2c" or (beat or {}).get("lesson") == "i2c":
        leads = {
            "I2C": "Trên hình, cạnh thiết bị hiện SDA và SCL và dòng hai dây I2C.",
            "ĐỊA CHỈ": "Trên hình, cạnh thiết bị hiện địa chỉ 7 bit và dòng tối đa 128 thiết bị.",
            "KÉO LÊN": "Trên hình, cạnh thiết bị hiện điện trở kéo lên và dòng xem datasheet.",
            "MASTER": "Trên hình, cạnh thiết bị hiện master tạo clock và dòng slave trả lời đúng địa chỉ.",
            "CHÂN": "Trên hình, cạnh thiết bị hiện GPIO21 SDA và dòng GPIO22 SCL.",
            "GHI": "Trên hình, cạnh thiết bị hiện write vào bộ đệm và dòng endTransmission mới gửi.",
            "ĐỌC": "Trên hình, cạnh thiết bị hiện requestFrom và dòng readBytes.",
            "VÍ DỤ": "Trên hình là cửa sổ Serial của ví dụ địa chỉ 0x55.",
            "SLAVE": "Trên hình là đoạn code slaveWrite.",
            "TIMEOUT": "Trên hình là đoạn code setTimeOut.",
            "NGUỒN": "Trên hình, cạnh thiết bị hiện I2C và dòng nguồn Espressif.",
        }
        short_leads = {
            "I2C": "Trên hình hiện SDA và SCL.",
            "KÉO LÊN": "Trên hình hiện điện trở kéo lên.",
            "CHÂN": "Trên hình hiện chân 21 và 22.",
            "GHI": "Trên hình hiện endTransmission.",
            "NGUỒN": "Trên hình hiện I2C.",
        }
        kicker = (beat or {}).get("kicker") or ""
        if compact and kicker in short_leads:
            return short_leads[kicker]
        if kicker in leads:
            return leads[kicker]
    return {
        "board": "Trên hình là board ESP32.",
        "led": "Trên hình, đèn LED nối với ESP32 đang đổi sáng tối.",
        "button": "Trên hình, nút nhấn nối với ESP32 đang được nhấn rồi thả.",
        "button-led": "Trên hình, nhấn nút thì đèn LED đổi trạng thái.",
        "pullup": "Trên hình là nút nhấn và điện trở kéo lên của ESP32.",
        "wifi": "Trên hình, ESP32 đang nối vào bộ phát Wi-Fi.",
        "wifi-off": "Trên hình, ESP32 đang ngắt kết nối Wi-Fi.",
        "wifi-retry": "Trên hình, ESP32 mất mạng rồi tự nối lại.",
        "wifi-modes": "Trên hình, ESP32 có hai cách làm việc với Wi-Fi.",
        "scan": "Trên hình, ESP32 đang quét Wi-Fi.",
        "serial": "Trên hình là cửa sổ Serial của ESP32.",
        "cloud": "Trên hình, ESP32 gửi dữ liệu lên ThingSpeak.",
        "adc": "Trên hình, cảm biến analog nối vào chân ADC.",
        "pwm": "Trên hình, đèn LED đổi độ sáng theo xung PWM.",
        "ledc": "Trên hình, đèn LED đổi độ sáng theo xung PWM.",
        "softap": "Trên hình, ESP32 tự phát một mạng Wi-Fi.",
        "code": "Trên hình là board ESP32 và đoạn code của bước này.",
    }.get(scene, "Trên hình là board ESP32.")


def _font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    name = "NotoSans-Bold.ttf" if bold else "NotoSans-Regular.ttf"
    path = Path("/usr/share/fonts/truetype/noto") / name
    if not path.exists():
        fallback = "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"
        path = Path("/usr/share/fonts/truetype/dejavu") / fallback
    try:
        return ImageFont.truetype(str(path), size)
    except OSError:
        return ImageFont.load_default(size)


def _label(draw: ImageDraw.ImageDraw, xy, text: str, size: int = 22, fill=WHITE) -> None:
    draw.text(xy, text, font=_font(size, True), fill=fill)


def _wrap(text: str, face, width: int) -> list[str]:
    lines: list[str] = []
    current = ""
    for word in text.split():
        trial = word if not current else current + " " + word
        if current and face.getlength(trial) > width:
            lines.append(current)
            current = word
        else:
            current = trial
    if current:
        lines.append(current)
    return lines or [text]


def _fit(text: str, size: int, width: int, floor: int = 24):
    face = _font(size, True)
    while face.size > floor and any(face.getlength(word) > width for word in text.split()):
        face = _font(face.size - 2, True)
    return face


def _step_label(draw, title: str, note: str, x: int, y: int, stage, box, tall: bool) -> None:
    """Nhãn của nhịp. Short dọc phóng to nhãn vào khoảng trống bên phải board."""
    if not tall:
        face = _font(18, True)
        plate_w = max(face.getlength(title), face.getlength(note))
        draw.rounded_rectangle((x - 8, y - 6, x + plate_w + 10, y + 54), radius=8, fill=PANEL)
        _label(draw, (x, y), title, 18, AMBER)
        _label(draw, (x, y + 28), note, 18, WHITE)
        return
    left = box[2] + 40
    right = min(stage[2] - 24, SHORT_SAFE_RIGHT)
    width = right - left - 40
    top = box[1] + 20
    title_face = _fit(title, 44, width)
    note_face = _fit(note, 32, width)
    rows = [(line, title_face, AMBER) for line in _wrap(title, title_face, width)]
    rows += [(line, note_face, WHITE) for line in _wrap(note, note_face, width)]
    height = sum(int(face.size * 1.35) for _line, face, _color in rows) + 36
    draw.rounded_rectangle((left, top, right, top + height), radius=16, fill=(6, 16, 20), outline=TEAL, width=2)
    cursor = top + 16
    for line, face, color in rows:
        draw.text((left + 20, cursor), line, font=face, fill=color)
        cursor += int(face.size * 1.35)


def _draw_next_lesson(draw, stage, box, title: str, t: float) -> None:
    """Cảnh cuối Short: tên bài dài cùng chủ đề hiện to cạnh board."""
    left = box[2] + 40
    right = min(stage[2] - 24, SHORT_SAFE_RIGHT)
    width = right - left - 48
    top = box[1]
    face = _fit(title, 46, width)
    lines = _wrap(title, face, width)
    step = int(face.size * 1.3)
    bottom = top + 96 + step * len(lines) + 150
    draw.rounded_rectangle((left, top, right, bottom), radius=20, fill=(6, 16, 20), outline=AMBER, width=3)
    kicker = _fit("BÀI", 28, width)
    while kicker.size > 20 and kicker.getlength("BÀI DÀI CÙNG CHỦ ĐỀ") > width:
        kicker = _font(kicker.size - 2, True)
    draw.text((left + 24, top + 24), "BÀI DÀI CÙNG CHỦ ĐỀ", font=kicker, fill=AMBER)
    cursor = top + 84
    for line in lines:
        draw.text((left + 24, cursor), line, font=face, fill=WHITE)
        cursor += step
    pulse = 1.0 + 0.08 * math.sin(t * 4.0)
    cx, cy = left + 70, cursor + 66
    r = int(40 * pulse)
    draw.ellipse((cx - r, cy - r, cx + r, cy + r), fill=TEAL)
    draw.polygon(((cx - 12, cy - 20), (cx - 12, cy + 20), (cx + 22, cy)), fill=INK)
    _label(draw, (cx + 64, cy - 36), "Xem trên kênh", 28, WHITE)
    _label(draw, (cx + 64, cy + 2), "Hiếu IoT", 28, TEAL)


def draw_pwm(draw, box, duty: float, t: float, size: int) -> None:
    """Xung PWM minh họa. Độ rộng xung đi theo độ sáng đèn, không ghi số đo."""
    x0, y0, x1, y1 = box
    draw.rounded_rectangle(box, radius=14, fill=(6, 12, 14), outline=TEAL, width=2)
    _label(draw, (x0 + 18, y0 + 10), "Xung PWM minh họa", size, TEAL)
    high = y0 + size + 30
    low = y1 - 20
    left, right = x0 + 20, x1 - 20
    period = (right - left) / 4
    shift = (t * 60) % period
    points = []
    start = left - period + shift
    while start < right:
        fall = start + period * duty
        for px, py in ((start, high), (fall, high), (fall, low), (start + period, low), (start + period, high)):
            points.append((min(max(px, left), right), py))
        start += period
    draw.line(points, fill=AMBER, width=4)


def draw_board(draw: ImageDraw.ImageDraw, x: int, y: int, scale: float = 1.0, blink: float = 0.0) -> dict:
    w, h = int(168 * scale), int(280 * scale)
    draw.rounded_rectangle((x, y, x + w, y + h), radius=int(16 * scale), fill=PCB, outline=PCB_EDGE, width=3)
    sx, sy = x + int(28 * scale), y + int(36 * scale)
    sw, sh = int(112 * scale), int(92 * scale)
    draw.rounded_rectangle((sx, sy, sx + sw, sy + sh), radius=8, fill=SHIELD)
    _label(draw, (sx + int(18 * scale), sy + int(32 * scale)), "ESP32", max(16, int(22 * scale)), INK)
    led_r = max(5, int(7 * scale))
    lx, ly = x + w - int(22 * scale), y + int(16 * scale)
    on = blink > 0.45
    draw.ellipse((lx - led_r, ly - led_r, lx + led_r, ly + led_r), fill=(255, 72, 64) if on else (70, 28, 28))
    usb_w, usb_h = int(46 * scale), int(18 * scale)
    ux = x + (w - usb_w) // 2
    draw.rounded_rectangle((ux, y + h - usb_h - 6, ux + usb_w, y + h - 4), radius=3, fill=(40, 44, 48))
    pins = {}
    for i in range(8):
        py = y + int(28 * scale) + i * int(28 * scale)
        draw.rectangle((x - int(10 * scale), py, x + int(8 * scale), py + int(12 * scale)), fill=PIN)
        draw.rectangle((x + w - int(8 * scale), py, x + w + int(10 * scale), py + int(12 * scale)), fill=PIN)
        pins[f"L{i}"] = (x - int(10 * scale), py + int(6 * scale))
        pins[f"R{i}"] = (x + w + int(10 * scale), py + int(6 * scale))
    pins["box"] = (x, y, x + w, y + h)
    return pins


def _wire(draw, a, b, color, width=5) -> None:
    mid = ((a[0] + b[0]) // 2, a[1])
    draw.line((a, mid, (mid[0], b[1]), b), fill=color, width=width)


def draw_led(draw, x, y, on: float, scale: float = 1.0) -> tuple[int, int]:
    r = int(22 * scale)
    glow = int(10 + 16 * on)
    if on > 0.15:
        draw.ellipse((x - r - glow, y - r - glow, x + r + glow, y + r + glow), fill=(80, 24, 20))
    color = tuple(int(LED_OFF[i] + (LED_ON[i] - LED_OFF[i]) * on) for i in range(3))
    draw.ellipse((x - r, y - r, x + r, y + r), fill=color, outline=(255, 220, 180), width=2)
    draw.rectangle((x - 4, y + r, x + 4, y + r + int(28 * scale)), fill=(180, 180, 180))
    return (x, y + r + int(28 * scale))


def draw_button(draw, x, y, pressed: bool, scale: float = 1.0) -> tuple[int, int]:
    s = int(54 * scale)
    draw.rounded_rectangle((x, y, x + s, y + s), radius=8, fill=(48, 52, 58), outline=(200, 200, 200), width=2)
    inset = 8 if pressed else 4
    cap = (70, 74, 80) if pressed else (210, 70, 64)
    draw.ellipse((x + inset, y + inset, x + s - inset, y + s - inset), fill=cap)
    return (x + s // 2, y + s)


def draw_router(draw, x, y, scale: float = 1.0) -> tuple[int, int]:
    w, h = int(120 * scale), int(46 * scale)
    draw.rounded_rectangle((x, y, x + w, y + h), radius=8, fill=(32, 48, 72), outline=TEAL, width=2)
    draw.rectangle((x + int(18 * scale), y - int(28 * scale), x + int(24 * scale), y), fill=(180, 190, 200))
    draw.rectangle((x + int(70 * scale), y - int(28 * scale), x + int(76 * scale), y), fill=(180, 190, 200))
    _label(draw, (x + 16, y + 10), "Wi-Fi", max(16, int(20 * scale)), WHITE)
    return (x + w // 2, y)


def draw_waves(draw, cx, cy, t: float, color=TEAL) -> None:
    for i in range(3):
        phase = (t * 1.4 + i * 0.33) % 1.0
        r = int(18 + phase * 54)
        alpha_color = color
        draw.arc((cx - r, cy - r, cx + r, cy + r), 200, 340, fill=alpha_color, width=3)


def draw_serial(draw, box, lines: list[str], t: float, tall: bool = False) -> None:
    x0, y0, x1, y1 = box
    draw.rounded_rectangle(box, radius=12, fill=(6, 12, 14), outline=TEAL, width=2)
    if tall:
        _label(draw, (x0 + 20, y0 + 16), "Serial Monitor", 28, TEAL)
        width = x1 - x0 - 40
        y = y0 + 70
        for line in lines[: min(len(lines), 1 + int(t * 1.6))]:
            face = _fit(line, 32, width)
            for row in _wrap(line, face, width):
                if y + face.size > y1 - 12:
                    return
                draw.text((x0 + 20, y), row, font=face, fill=AMBER)
                y += int(face.size * 1.3)
            y += 8
        return
    _label(draw, (x0 + 16, y0 + 10), "Serial Monitor", 20, TEAL)
    shown = lines[: min(len(lines), 1 + int(t * 1.6))]
    face = _font(20)
    limit = max(18, int((x1 - x0 - 32) / 11))
    y = y0 + 46
    for line in shown:
        if y + 24 > y1 - 10:
            break
        draw.text((x0 + 16, y), line[:limit], font=face, fill=AMBER)
        y += 28


def draw_code(draw, box, code: str) -> None:
    x0, y0, x1, y1 = box
    draw.rounded_rectangle(box, radius=12, fill=(6, 12, 14), outline=AMBER, width=2)
    _label(draw, (x0 + 16, y0 + 10), "Code", 20, AMBER)
    face = _font(20)
    text = code or "setup / loop"
    limit = max(18, int((x1 - x0 - 32) / 11))
    draw.text((x0 + 16, y0 + 48), text[:limit], font=face, fill=WHITE)


def draw_cloud(draw, x, y, t: float) -> tuple[int, int]:
    draw.ellipse((x, y + 18, x + 70, y + 70), fill=(40, 78, 110))
    draw.ellipse((x + 36, y, x + 120, y + 64), fill=(52, 96, 132))
    draw.ellipse((x + 80, y + 20, x + 150, y + 74), fill=(40, 78, 110))
    _label(draw, (x + 28, y + 30), "ThingSpeak", 18, WHITE)
    # điểm trên biểu đồ, không phải số đo thật
    base_y = y + 150
    draw.line((x, base_y, x + 150, base_y), fill=MUTED, width=2)
    pts = []
    for i in range(6):
        px = x + 10 + i * 24
        py = base_y - 16 - int(18 * abs(math.sin(t * 1.3 + i)))
        pts.append((px, py))
    if len(pts) > 1:
        draw.line(pts, fill=AMBER, width=3)
    return (x + 20, y + 40)


def draw_sensor(draw, x, y, t: float) -> tuple[int, int]:
    draw.rounded_rectangle((x, y, x + 70, y + 90), radius=8, fill=(36, 70, 64), outline=TEAL, width=2)
    level = 0.35 + 0.45 * (0.5 + 0.5 * math.sin(t * 2.0))
    top = y + 78 - int(60 * level)
    draw.rectangle((x + 24, top, x + 46, y + 78), fill=AMBER)
    # Nhãn vẽ sau dây nối. Dây đen đi xuống bên trái cảm biến và cắt chữ nếu vẽ nhãn trước.
    return (x + 70, y + 40)


def draw_sensor_label(draw, x, y) -> None:
    face = _font(18, True)
    text = "Cảm biến"
    width = face.getlength(text)
    _label(draw, (x + 35 - width / 2, y + 96), text, 18, WHITE)


def _serial_lines(lesson_id: str, beat: dict) -> list[str]:
    code = beat.get("code") or ""
    kicker = beat.get("kicker")
    if lesson_id == "wifi-scan" and kicker == "ĐỌC":
        lines = ["ssid", "encryptionType", "RSSI", "BSSID", "channel"]
        if code:
            lines.insert(0, code)
        return lines[:6]
    lines = [beat.get("title") or "Serial"]
    if code:
        lines.append(code)
    extra = {
        "wifi-sta": ["WiFi.status()", "WL_CONNECTED", "WiFi.localIP()"],
        "wifi-scan": ["ssid", "RSSI", "channel"],
        "thingspeak": ["field1", "HTTP 200", "entry id"],
        "gpio": ["digitalRead", "HIGH", "LOW"],
        "adc": ["analogRead", "analogReadMilliVolts"],
        "interrupt": ["pressed", "số lần nhấn", "FALLING"],
        "softap": ["softAPIP()"],
        "i2c": ["địa chỉ 0x55", "requestFrom 16", "endTransmission"],
    }
    items = extra.get(lesson_id, [])
    if lesson_id == "wifi-scan" and kicker != "IN DANH SÁCH":
        items = []
    # Nhịp IP tĩnh nói softAPConfig. Không chèn softAPIP vào cửa sổ Serial của nhịp đó.
    if lesson_id == "softap" and kicker != "IP":
        items = []
    if lesson_id == "adc" and kicker == "VÍ DỤ":
        lines = ["Serial 115200", "analogReadResolution(12)", "analogRead(A0)", "analogReadMilliVolts(A0)"]
        return lines
    if lesson_id == "i2c" and kicker == "VÍ DỤ":
        # Chỉ hiện hàm và số trong ví dụ WireMaster. Không bịa byte slave trả về.
        return ["Wire.begin()", "delay 5000", "địa chỉ 0x55", "requestFrom 16"]
    for item in items:
        if item == "softAPIP()" and "softAPIP" in code:
            continue
        if item not in lines:
            lines.append(item)
    return lines[:5]


def _draw_gioi_thieu_label(draw, beat: dict, box, board_y: int, tall: bool, stage, scene: str) -> None:
    # Nhãn theo nhịp, đặt cạnh board để câu dẫn gọi đúng chữ đang hiện.
    labels = {
        "ESP32": ("Wi-Fi và Bluetooth", "SoC băng 2.4 GHz"),
        "IOT": ("di động, thiết bị đeo", "ứng dụng IoT"),
        "TIẾT KIỆM": ("clock gating", "nhiều chế độ nguồn"),
        "THỨC": ("thức theo chu kỳ", "khi có điều kiện đã đặt"),
        "CÔNG SUẤT": ("công suất phát", "tầm phủ và điện năng"),
        "DẠNG": ("dạng chip", "hoặc dạng module"),
        "CORE": ("Boards Manager", "Espressif và cộng đồng"),
        "CHIP": ("ổn định đến ESP32-S31", "C2 và C61 cần ESP-IDF"),
        "MÁY TÍNH": ("Windows, Linux, macOS", "Arduino IDE"),
        "VÍ DỤ": ("menu Examples", "thư mục từng thư viện"),
        "LƯU Ý": ("chỉ kiểm thử ESP32", "ESP8266 chưa bảo đảm"),
        "NGỦ": ("thức theo chu kỳ", "chỉ thức khi cần"),
        "NGUỒN": ("Getting Started", "nguồn Espressif"),
    }
    title, note = labels.get(beat.get("kicker") or "", ("Wi-Fi và Bluetooth", "SoC băng 2.4 GHz"))
    if scene == "code":
        label_x = box[0]
        label_y = box[3] + 16
    else:
        label_x = box[2] + 48
        label_y = board_y + 48
    _step_label(draw, title, note, label_x, label_y, stage, box, tall)


def draw_scene(draw: ImageDraw.ImageDraw, stage, lesson_id: str, beat: dict, t: float) -> str:
    scene = beat.get("scene") or scene_for(lesson_id, beat)
    x0, y0, x1, y1 = stage
    draw.rounded_rectangle(stage, radius=22, fill=PANEL)
    tall = (y1 - y0) > 560
    scale = 1.32 if tall else 1.0
    board_x = x0 + (56 if tall else 48)
    board_y = y0 + (78 if tall else 78)
    blink = 0.5 + 0.5 * math.sin(t * 4.0)
    pins = draw_board(draw, board_x, board_y, scale, blink)
    box = pins["box"]
    press = math.sin(t * 2.2) > 0.15
    gap = 36
    side_x = box[2] + (70 if tall else 90)
    below_y = box[3] + 28
    label = 22 if tall else 20

    if tall and beat.get("next_title"):
        draw_waves(draw, box[0] + int(84 * scale), board_y + 8, t)
        _draw_next_lesson(draw, stage, box, beat["next_title"], t)
        return scene

    def place_button(x, y):
        draw_button(draw, x, y, press, scale)
        size = int(54 * scale)
        _label(draw, (x, y + size + 8), "Nút nhấn", label, WHITE)
        return (x + size // 2, y + size)

    def place_led(x, y, on):
        foot = draw_led(draw, x, y, on, scale)
        _label(draw, (x - 18, foot[1] + 8), "LED", label, WHITE)
        return foot

    if scene in {"led", "pwm", "ledc", "button-led"}:
        on = blink if scene not in {"pwm", "ledc"} else (0.15 + 0.85 * (0.5 + 0.5 * math.sin(t * 1.6)))
        if scene == "ledc" and beat.get("kicker") == "ÂM THANH":
            on = 0.5
        if scene == "button-led":
            on = 1.0 if press else 0.08
            if tall:
                btn = place_button(box[0] - 8, below_y + 16)
                led = place_led(box[2] + 36, below_y + 52, on)
                _wire(draw, (box[0] + 36, box[3]), (btn[0], btn[1] - int(18 * scale)), WIRE_YELLOW)
                _wire(draw, (box[2] - 28, box[3]), led, WIRE_RED)
            else:
                btn = place_button(side_x, board_y + 18)
                led = place_led(side_x + 210, board_y + 86, on)
                _wire(draw, pins["R2"], (btn[0] - 8, btn[1] - int(28 * scale)), WIRE_YELLOW)
                _wire(draw, pins["R4"], led, WIRE_RED)
        else:
            led_x = box[0] + 70 if tall else side_x + 40
            led_y = below_y + 40 if tall else board_y + 90
            if tall and scene == "ledc":
                led_x, led_y = box[2] + 240, board_y + 270
            led = place_led(led_x, led_y, on)
            if tall and scene == "ledc":
                _wire(draw, pins["R5"], (led_x - int(22 * scale), led_y), WIRE_RED)
            else:
                _wire(draw, pins["R3"], led, WIRE_RED)
            _wire(draw, pins["R7" if tall and scene == "ledc" else "R5"], (led[0] + 16, led[1]), WIRE_BLACK)
            if scene == "ledc":
                # Nhãn theo nhịp, không bịa số đo. Chỉ nói hàm và số kênh tài liệu nêu.
                ledc_labels = {
                    "LEDC": ("LEDC", "độ sáng theo PWM"),
                    "KÊNH": ("ESP32: 16 kênh", "xem bảng từng chip"),
                    "GẮN": ("ledcAttach", "kênh chọn tự động"),
                    "BIT": ("1 đến 14 bit", "ESP32 tới 20 bit"),
                    "GHI": ("ledcWrite", "sáng hẳn: 2 mũ độ phân giải"),
                    "MỜ": ("ledcFade", "duty đầu tới duty đích"),
                    "VÍ DỤ": ("5000 Hz, 12 bit", "duty 0 tới 4096"),
                    "ANALOGWRITE": ("analogWrite", "0 tắt, 255 sáng"),
                    "BÁO XONG": ("ledcFadeWithInterrupt", "gọi hàm khi xong"),
                    "ÂM THANH": ("ledcWriteTone", "xung 50 phần trăm"),
                    "ĐỔI VÀ GỠ": ("ledcChangeFrequency", "ledcDetach"),
                    "PWM": ("LEDC", "độ sáng theo PWM"),
                    "NGUỒN": ("LEDC", "nguồn Espressif"),
                }
                title, note = ledc_labels.get(beat.get("kicker") or "", ("LEDC", "độ sáng theo PWM"))
                # Tấm nền che dây đỏ để chữ không bị dây cắt.
                label_x = led[0] + 56
                label_y = led[1] - 18
                _step_label(draw, title, note, label_x, label_y, stage, box, tall)
                if tall:
                    draw_pwm(draw, (x0 + 24, y1 - 235, min(x1 - 24, SHORT_SAFE_RIGHT), y1 - 90), on, t, 26)
                else:
                    draw_pwm(draw, (x1 - 440, board_y + 10, x1 - 40, board_y + 250), on, t, 22)
    elif scene in {"button", "pullup"}:
        btn_x = box[0] + 8 if tall else side_x + 20
        btn_y = below_y + 12 if tall else board_y + 36
        anchor = (box[0] + 40, box[3]) if tall else pins["R2"]
        if tall and scene == "button" and lesson_id == "interrupt":
            btn_x, btn_y = box[2] + 200, board_y + 300
            anchor = pins["R6"]
        btn = place_button(btn_x, btn_y)
        target = (btn_x, btn_y + int(27 * scale)) if anchor == pins["R6"] else (btn[0], btn[1] - int(18 * scale))
        _wire(draw, anchor, target, WIRE_YELLOW)
        if scene == "button" and lesson_id == "interrupt":
            # Nhãn theo nhịp để câu dẫn gọi đúng chữ đang hiện.
            interrupt_labels = {
                "NGẮT": ("ngắt GPIO", "ESP32 hỗ trợ ngắt"),
                "CHẾ ĐỘ": ("FALLING", "RISING và CHANGE"),
                "VÍ DỤ": ("chân 23 và 18", "INPUT_PULLUP, FALLING"),
                "GỠ": ("detachInterrupt", "gỡ sau 10000 ms" if any("10000" in line for line in (beat.get("lines") or [])) else "gỡ theo số chân"),
                "FALLING": ("FALLING", "tín hiệu xuống"),
            }
            title, note = interrupt_labels.get(beat.get("kicker") or "", ("ngắt GPIO", "ESP32 hỗ trợ ngắt"))
            label_x = btn_x + int(54 * scale) + 28
            label_y = btn_y
            _step_label(draw, title, note, label_x, label_y, stage, box, tall)
        if scene == "pullup":
            rx = btn_x + 150
            ry = btn_y + 18
            draw.rectangle((rx, ry, rx + 86, ry + 24), outline=AMBER, width=3)
            _label(draw, (rx, ry + 32), "điện trở kéo lên", 18, AMBER)
            if lesson_id == "interrupt":
                _label(draw, (rx, ry + 56), "khoảng 45 kΩ", 18, WHITE)
            _wire(draw, (btn[0] + int(28 * scale), btn_y + 20), (rx, ry + 12), WIRE_YELLOW)
    elif scene in {"wifi", "wifi-modes", "scan", "softap", "wifi-off", "wifi-retry"}:
        rx = box[0] + 20 if tall else side_x
        ry = below_y + 36 if tall else board_y + 78
        start = (box[2], board_y + 48)
        if tall and scene == "softap":
            rx, ry = box[2] + 180, board_y + 340
            start = pins["R6"]
        router = draw_router(draw, rx, ry, scale)
        if scene != "wifi-off":
            draw_waves(draw, router[0], ry - 8, t)
            draw_waves(draw, box[0] + int(84 * scale), board_y + 8, t + 0.4, AMBER)
            _wire(draw, start, (rx, ry + 10), WIRE_BLUE, 3)
        else:
            _wire(draw, (box[2], board_y + 48), (rx, ry + 10), (90, 96, 100), 3)
        note_y = ry + int(70 * scale)
        if scene == "wifi-modes":
            _label(draw, (rx, note_y), "STA: nối mạng có sẵn", 18, WHITE)
            _label(draw, (rx, note_y + 28), "AP: ESP32 tự phát mạng", 18, WHITE)
        elif scene == "scan":
            fields = ["ssid", "RSSI", "channel"]
            # Chỉ nhịp QUÉT mới hiện trường sau khi quét. Các nhịp khác giữ "đang quét" khớp câu dẫn.
            reveal_fields = beat.get("kicker") == "QUÉT"
            scanning = (not reveal_fields) or t < 15.0
            # Short dọc: đặt chữ bên phải board để không đè thanh code ở đáy vùng hình.
            label_x = box[2] + 36 if tall else rx
            label_y = board_y + 8 if tall else note_y
            _label(draw, (label_x, label_y), "đang quét Wi-Fi" if scanning else "quét xong", 18, AMBER if scanning else TEAL)
            if not scanning:
                shown = min(3, 1 + int(t - 15.0))
                _label(draw, (label_x, label_y + 28), "Trường đọc sau khi quét", 18, WHITE)
                for i, name in enumerate(fields[:shown]):
                    _label(draw, (label_x, label_y + 56 + i * 28), name, 18, AMBER)
        elif scene == "softap":
            # Nhãn theo nhịp. Chỉ nói hàm và số tài liệu Wi-Fi nêu, không bịa số máy đang nối.
            softap_labels = {
                "AP": ("Soft AP", "ESP32 tự phát mạng"),
                "DÙNG": ("HTTP trên ESP32", "máy khác vào mạng"),
                "ĐẾM": ("softAPgetStationNum", "số máy đang nối"),
                "TÊN": ("softAPSSID", "tên mạng đang phát"),
                "TẮT": ("softAPdisconnect", "wifioff mặc định false"),
                "MẬT KHẨU": ("mật khẩu", "dài hơn 7 ký tự"),
                "VÍ DỤ": ("NetworkServer", "cổng 80"),
                "SỰ KIỆN": ("AP_STACONNECTED", "AP_STAIPASSIGNED"),
            }
            title, note = softap_labels.get(beat.get("kicker") or "", ("Soft AP", "ESP32 tự phát mạng"))
            label_x = rx
            label_y = note_y
            _step_label(draw, title, note, label_x, label_y, stage, box, tall)
        elif scene == "wifi-off":
            _label(draw, (rx, note_y), "đã ngắt Wi-Fi", 18, AMBER)
        elif scene == "wifi-retry":
            linked = math.sin(t * 1.2) > 0
            _label(draw, (rx, note_y), "đã nối lại" if linked else "mất mạng", 18, TEAL if linked else AMBER)
        else:
            linked = math.sin(t * 1.5) > -0.2
            _label(draw, (rx, note_y), "WL_CONNECTED" if linked else "đang chờ nối", 18, TEAL if linked else AMBER)
    elif scene == "cloud":
        cx = box[0] if tall else side_x
        cy = below_y if tall else board_y + 8
        cloud = draw_cloud(draw, cx, cy, t)
        travel = (t * 0.45) % 1.0
        start = (box[2], board_y + 60)
        px = int(start[0] + (cloud[0] - start[0]) * travel)
        py = int(start[1] + (cloud[1] - start[1]) * travel)
        draw.ellipse((px - 8, py - 8, px + 8, py + 8), fill=AMBER)
        _label(draw, (cx, cy + 168), "gói dữ liệu", 18, AMBER)
    elif scene == "i2c":
        dx = box[2] + 200 if tall else side_x
        dy = board_y + 300 if tall else board_y + 48
        draw.rounded_rectangle((dx, dy, dx + 150, dy + 78), radius=8, fill=(32, 48, 72), outline=TEAL, width=2)
        _label(draw, (dx + 16, dy + 26), "I2C", 22, WHITE)
        if tall:
            _wire(draw, pins["R5"], (dx, dy + 22), WIRE_YELLOW)
            _wire(draw, pins["R7"], (dx, dy + 56), WIRE_BLUE)
        else:
            _wire(draw, pins["R2"], (dx, dy + 22), WIRE_YELLOW)
            _wire(draw, pins["R4"], (dx, dy + 52), WIRE_BLUE)
        labels = {
            "I2C": ("SDA và SCL", "hai dây I2C"),
            "ĐỊA CHỈ": ("địa chỉ 7 bit", "tối đa 128 thiết bị"),
            "KÉO LÊN": ("điện trở kéo lên", "xem datasheet"),
            "MASTER": ("master tạo clock", "đúng địa chỉ mới trả lời"),
            "CHÂN": ("GPIO21 SDA", "GPIO22 SCL"),
            "GHI": ("write vào bộ đệm", "endTransmission mới gửi"),
            "ĐỌC": ("requestFrom", "readBytes"),
            "NGUỒN": ("I2C", "nguồn Espressif"),
        }
        title, note = labels.get(beat.get("kicker") or "", ("SDA và SCL", "hai dây I2C"))
        label_x = dx + 166
        label_y = dy + 8
        _step_label(draw, title, note, label_x, label_y, stage, box, tall)
    elif scene == "adc":
        sx = box[2] + 200 if tall else side_x
        sy = board_y + 300 if tall else board_y + 36
        sensor = draw_sensor(draw, sx, sy, t)
        if tall:
            _wire(draw, pins["R5"], (sx, sy + 30), WIRE_YELLOW)
            _wire(draw, pins["R7"], (sx, sy + 64), WIRE_BLACK)
        else:
            _wire(draw, pins["R1"], sensor, WIRE_YELLOW)
            _wire(draw, pins["R6"], (sensor[0], sensor[1] + 24), WIRE_BLACK)
        draw_sensor_label(draw, sx, sy)
        # Nhãn theo nhịp, không bịa số đo. Chỉ nói hàm và trạng thái tài liệu nêu.
        adc_labels = {
            "ADC": ("ADC", "đổi điện áp thành số"),
            "ONESHOT": ("OneShot", "một lần chuyển đổi"),
            "THÔ": ("analogRead", "chưa hiệu chuẩn"),
            "MILLIVOLT": ("analogReadMilliVolts", "millivolt đã hiệu chuẩn"),
            "ĐỘ PHÂN GIẢI": ("12 bit", "S2 v0.0: 13 bit"),
            "SUY HAO": ("4 mức suy hao", "xem bảng từng chip"),
            "MV": ("analogReadMilliVolts", "millivolt đã hiệu chuẩn"),
            "BIT": ("12 bit", "S2 v0.0: 13 bit"),
            "NGUỒN": ("ADC", "nguồn Espressif"),
        }
        title, note = adc_labels.get(beat.get("kicker") or "", ("ADC", "cảm biến analog"))
        if tall:
            _step_label(draw, title, note, 0, 0, stage, box, tall)
        else:
            label_x = sx + 92
            label_y = sy + 8
            _label(draw, (label_x, label_y), title, 18, AMBER)
            _label(draw, (label_x, label_y + 28), note, 18, WHITE)
    elif scene == "serial":
        if tall:
            sx0 = box[2] + 28
            sy0 = board_y
            sx1 = min(x1 - 24, SHORT_SAFE_RIGHT)
            sy1 = min(y1 - 70, board_y + int(280 * scale))
        else:
            sx0 = side_x - 10
            sy0 = board_y + 16
            sx1 = x1 - 28
            sy1 = min(y1 - 64, sy0 + 280)
        draw_serial(draw, (sx0, sy0, sx1, sy1), _serial_lines(lesson_id, beat), t, tall)
    elif scene == "code" and tall and lesson_id == "gioi-thieu":
        draw_waves(draw, box[0] + int(84 * scale), board_y + 8, t)
        _draw_gioi_thieu_label(draw, beat, box, board_y, tall, stage, scene)
    elif scene == "code" and tall:
        sx0 = box[2] + 40
        sx1 = min(x1 - 24, SHORT_SAFE_RIGHT)
        width = sx1 - sx0 - 40
        code = beat.get("code") or "setup / loop"
        face = _fit(code, 36, width)
        rows = _wrap(code, face, width)
        step = int(face.size * 1.35)
        sy0 = board_y
        sy1 = sy0 + 80 + step * len(rows) + 60
        draw.rounded_rectangle((sx0, sy0, sx1, sy1), radius=16, fill=(6, 12, 14), outline=AMBER, width=2)
        _label(draw, (sx0 + 20, sy0 + 16), "Code", 28, AMBER)
        for i, row in enumerate(rows):
            draw.text((sx0 + 20, sy0 + 70 + i * step), row, font=face, fill=WHITE)
        if int(t * 2) % 2 == 0:
            cursor_y = sy0 + 76 + step * len(rows)
            draw.rectangle((sx0 + 22, cursor_y, sx0 + 36, cursor_y + 32), fill=AMBER)
        draw_waves(draw, box[0] + int(84 * scale), board_y + 8, t)
    elif scene == "code":
        sx0 = side_x - 10
        sy0 = board_y + 28
        sx1 = x1 - 28
        draw_code(draw, (sx0, sy0, sx1, sy0 + 130), beat.get("code") or "")
        if int(t * 2) % 2 == 0:
            draw.rectangle((sx0 + 18, sy0 + 78, sx0 + 28, sy0 + 104), fill=AMBER)
        draw_waves(draw, box[0] + int(84 * scale), board_y + 8, t)
        if lesson_id == "gioi-thieu":
            _draw_gioi_thieu_label(draw, beat, box, board_y, tall, stage, scene)
    else:
        draw_waves(draw, box[0] + int(84 * scale), board_y + 8, t)
        if lesson_id == "gioi-thieu":
            _draw_gioi_thieu_label(draw, beat, box, board_y, tall, stage, scene)
        else:
            lx = box[0] + 20 if tall else side_x
            ly = below_y if tall else board_y + 48
            _label(draw, (lx, ly), "GPIO", 22, TEAL)
            _label(draw, (lx, ly + 34), "Wi-Fi", 22, TEAL)
            _label(draw, (lx, ly + 68), "Bluetooth", 22, TEAL)

    if beat.get("code") and scene != "code" and tall:
        if scene != "serial":
            code_top = y1 - 70
            code_right = min(x1 - 24, SHORT_SAFE_RIGHT)
            draw.rounded_rectangle((x0 + 24, code_top, code_right, y1 - 14), radius=10, fill=(6, 12, 14))
            room = code_right - x0 - 56
            face = _fit(beat["code"], 30, room)
            while face.size > 20 and face.getlength(beat["code"]) > room:
                face = _font(face.size - 2, True)
            draw.text((x0 + 40, code_top + (56 - face.size) // 2 - 2), beat["code"], font=face, fill=AMBER)
    elif beat.get("code") and scene != "code":
        code_top = y1 - 58
        draw.rounded_rectangle((x0 + 24, code_top, x1 - 24, y1 - 16), radius=10, fill=(6, 12, 14))
        draw.text((x0 + 40, code_top + 12), beat["code"][:64], font=_font(20), fill=AMBER)
    return scene
