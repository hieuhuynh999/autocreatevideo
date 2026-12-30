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


PLAYLIST_OTHER = "https://www.youtube.com/playlist?list=PLIFamcX1poxo"
PLAYLIST_OTHER_SHORTS = "https://www.youtube.com/playlist?list=PLRDleBWPgHGA"


def playlists(platform: str = "ESP32") -> dict:
    """(tên, link) danh sách phát cho bài dài và Short theo nền tảng."""
    if platform == "ESP32":
        return {"long": ("ESP32 từ đầu", PLAYLIST_COURSE), "short": ("Short ESP32", PLAYLIST_SHORTS)}
    return {"long": ("Khám phá vi điều khiển và IoT", PLAYLIST_OTHER),
            "short": ("Short vi điều khiển và IoT", PLAYLIST_OTHER_SHORTS)}


def playlist_footer(lesson_id: str, kind: str, platform: str = "ESP32") -> str:
    lists = playlists(platform)
    lines = ["", f"Danh sách phát {lists['long'][0]}:", lists["long"][1]]
    if kind == "short":
        lines.extend(["Danh sách Short:", lists["short"][1]])
    if lesson_id == "thingspeak":
        lines.extend(["Danh sách phát ESP32 và ThingSpeak:", PLAYLIST_THINGSPEAK])
    return "\n".join(lines)


STUDIO = f"https://studio.youtube.com/channel/{CHANNEL_ID}"
PUBLIC = f"https://www.youtube.com/channel/{CHANNEL_ID}"
MAIL_TO = "huynhtronghieuiuh@gmail.com"
RIVALS = (
    {"name": "E-smart smart electricity", "handle": "@dienthongminhesmart", "url": "https://www.youtube.com/@dienthongminhesmart/videos"},
)
