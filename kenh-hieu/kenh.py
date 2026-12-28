"""Kênh YouTube đang quản lý: Hiếu IoT."""

CHANNEL_ID = "UC0pADHlLG9O7N79EIcpKAkQ"
HANDLE = "@hieuiot"
NAME = "Hiếu IoT"
OLD_NAME = "Hiếu Huỳnh Trọng"
DESCRIPTION = (
    "Hướng dẫn ESP32, Arduino và IoT bằng tiếng Việt. "
    "Mỗi chủ đề có một video dài và một Short: nối mạch, viết code, gửi dữ liệu. "
    "Bắt đầu từ danh sách phát ESP32 từ đầu. "
    "Nguồn kỹ thuật lấy từ tài liệu gốc của nhà sản xuất."
)
PLAYLIST_COURSE = "https://www.youtube.com/playlist?list=PLYf9-YKgvwnE"
PLAYLIST_SHORTS = "https://www.youtube.com/playlist?list=PLHQieBHePYHI"
PLAYLIST_THINGSPEAK = "https://www.youtube.com/playlist?list=PLU_dNH9eH9s4"


def playlist_footer(lesson_id: str, kind: str) -> str:
    lines = ["", "Danh sách phát ESP32 từ đầu:", PLAYLIST_COURSE]
    if kind == "short":
        lines.extend(["Danh sách Short:", PLAYLIST_SHORTS])
    if lesson_id == "thingspeak":
        lines.extend(["Danh sách phát ESP32 và ThingSpeak:", PLAYLIST_THINGSPEAK])
    return "\n".join(lines)


STUDIO = f"https://studio.youtube.com/channel/{CHANNEL_ID}"
PUBLIC = f"https://www.youtube.com/channel/{CHANNEL_ID}"
MAIL_TO = "huynhtronghieuiuh@gmail.com"
RIVALS = (
    {"name": "E-smart smart electricity", "handle": "@dienthongminhesmart", "url": "https://www.youtube.com/@dienthongminhesmart/videos"},
)
