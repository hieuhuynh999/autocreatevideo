"""Lời thoại và chữ trên hình cho bài ESP32 gửi dữ liệu lên ThingSpeak.

Mọi dữ kiện lấy từ tài liệu MathWorks ThingSpeak và tài liệu Wi-Fi của Wokwi.
Không bịa số đo, không bịa bước ngoài các trang nguồn.
"""

from __future__ import annotations

SOURCES = (
    "https://www.mathworks.com/help/thingspeak/measure-arduino-wifi-signal-strength-with-esp32.html",
    "https://www.mathworks.com/help/thingspeak/writedata.html",
    "https://www.mathworks.com/help/thingspeak/channel-settings.html",
    "https://docs.wokwi.com/guides/esp32-wifi",
)

LONG_TITLE = "ESP32 gửi dữ liệu lên ThingSpeak từng bước"
SHORT_TITLE = "ESP32 gửi số đo lên ThingSpeak trong 15 giây"

LONG_BEATS = [
    {
        "kicker": "BÀI 1",
        "title": "ESP32 gửi số đo lên ThingSpeak",
        "lines": ["Một yêu cầu HTTP", "Tài liệu MathWorks"],
        "code": "",
        "spoken": "ESP32 gửi được số đo lên ThingSpeak bằng một yêu cầu HTTP. Video này làm lại từng bước, theo tài liệu của MathWorks.",
    },
    {
        "kicker": "KÊNH",
        "title": "Mỗi kênh có tối đa 8 trường",
        "lines": ["Bật Field 1", "Đặt tên RSSI", "Lưu kênh"],
        "code": "",
        "spoken": "Theo tài liệu ThingSpeak của MathWorks, mỗi kênh có tối đa tám trường dữ liệu. Tạo kênh mới, bật Field một, đặt tên RSSI, rồi lưu.",
    },
    {
        "kicker": "KHÓA GHI",
        "title": "Write API Key ở tab API Keys",
        "lines": ["Chỉ dùng khóa ghi của kênh", "Không đưa khóa vào video công khai"],
        "code": "",
        "spoken": "Write API Key nằm ở tab API Keys của kênh. Đây là khóa để ghi dữ liệu. Không đọc khóa đó thành tiếng, và không để khóa thật trên video công khai.",
    },
    {
        "kicker": "GIỚI HẠN",
        "title": "Tài khoản miễn phí: 15 giây",
        "lines": ["Hai lần gửi cách nhau ít nhất 15 giây"],
        "code": "postingInterval = 15 * 1000",
        "spoken": "Nếu bạn dùng tài khoản miễn phí, MathWorks ghi rõ: gửi dữ liệu lên ThingSpeak mỗi mười lăm giây một lần. Ví dụ ESP32 của họ đặt khoảng chờ đúng mười lăm nghìn mili giây.",
    },
    {
        "kicker": "ĐO WI-FI",
        "title": "WiFi.RSSI đọc cường độ mạng",
        "lines": ["Ví dụ chính thức dùng ESP32", "Đo nhiều lần rồi lấy trung bình"],
        "code": "rssi = WiFi.RSSI();",
        "spoken": "Ví dụ chính thức của MathWorks dùng ESP32 để đo cường độ Wi-Fi. Hàm WiFi chấm RSSI trả về cường độ mạng đang kết nối. Mạch đo nhiều lần rồi lấy trung bình.",
    },
    {
        "kicker": "THƯ VIỆN",
        "title": "Nạp WiFi.h rồi điền mạng",
        "lines": ["Tên Wi-Fi", "Mật khẩu", "Write API Key"],
        "code": "#include <WiFi.h>",
        "spoken": "Trong Arduino, nạp thư viện WiFi.h. Điền tên Wi-Fi, mật khẩu, và Write API Key của kênh. Chọn board ESP32 Dev Module và đúng cổng COM.",
    },
    {
        "kicker": "KẾT NỐI",
        "title": "Chờ WiFi.status bằng WL_CONNECTED",
        "lines": ["Gọi WiFi.begin", "In Connected khi đã vào mạng"],
        "code": "WiFi.begin(ssid, password);",
        "spoken": "Khi WiFi.status chưa bằng WL_CONNECTED, gọi WiFi.begin với tên mạng và mật khẩu. Khi đã kết nối, ví dụ của MathWorks in chữ Connected.",
    },
    {
        "kicker": "GỬI POST",
        "title": "POST /update tới api.thingspeak.com",
        "lines": ["Header X-THINGSPEAKAPIKEY", "Nội dung field1"],
        "code": "POST /update  field1=...",
        "spoken": "Để gửi dữ liệu, mở kết nối tới api.thingspeak.com. Gửi POST tới đường dẫn update, kèm header X-THINGSPEAKAPIKEY và nội dung field một.",
    },
    {
        "kicker": "CÁCH GET",
        "title": "GET hoặc POST đều ghi được",
        "lines": ["https://api.thingspeak.com/update", "api_key và field1"],
        "code": "update?api_key=KEY&field1=123",
        "spoken": "Tài liệu Write Data của ThingSpeak cho phép GET hoặc POST tới địa chỉ api.thingspeak.com/update. Tham số api_key là Write API Key. field1 là giá trị cần ghi.",
    },
    {
        "kicker": "KẾT QUẢ",
        "title": "Thành công trả số bản ghi",
        "lines": ["Mã 200 khi máy chủ nhận", "Thất bại thì phản hồi là 0"],
        "code": "OK -> entry ID    lỗi -> 0",
        "spoken": "Nếu ghi thành công, máy chủ trả mã 200 và số thứ tự của bản ghi. Nếu ghi thất bại, phản hồi là 0.",
    },
    {
        "kicker": "WOKWI",
        "title": "Chưa có mạch thì dùng Wokwi",
        "lines": ["Mạng ảo Wokwi-GUEST", "Không cần mật khẩu", "Kênh Wi-Fi số 6"],
        "code": 'WiFi.begin("Wokwi-GUEST", "", 6);',
        "spoken": "Nếu chưa có mạch thật, Wokwi mô phỏng ESP32 và có Wi-Fi ảo. Mạng tên Wokwi-GUEST, không cần mật khẩu. Khi gọi WiFi.begin, tài liệu Wokwi ghi kênh 6 để bỏ bước quét mạng.",
    },
    {
        "kicker": "LỖI HAY GẶP",
        "title": "Sai khóa hoặc gửi quá nhanh",
        "lines": ["Giữ đủ 15 giây", "Đúng Write API Key", "Đã bật Field 1"],
        "code": "",
        "spoken": "Giữ khoảng cách ít nhất mười lăm giây giữa hai lần gửi trên tài khoản miễn phí. Sai Write API Key thì ThingSpeak không nhận số đo. Field một phải được bật trước khi ghi.",
    },
    {
        "kicker": "NGUỒN",
        "title": "Làm theo tài liệu gốc",
        "lines": ["MathWorks ThingSpeak", "Wokwi ESP32 WiFi"],
        "code": "",
        "spoken": "Nguồn của video này là tài liệu ThingSpeak của MathWorks và tài liệu Wi-Fi ESP32 của Wokwi. Đăng ký kênh để xem bài ESP32 tiếp theo.",
    },
]

SHORT_BEATS = [
    {
        "kicker": "ESP32",
        "title": "Gửi số đo lên ThingSpeak",
        "lines": ["Một yêu cầu HTTP"],
        "code": "",
        "spoken": "ESP32 gửi số đo lên ThingSpeak bằng một yêu cầu HTTP.",
    },
    {
        "kicker": "15 GIÂY",
        "title": "Tài khoản miễn phí",
        "lines": ["Cách nhau ít nhất 15 giây"],
        "code": "",
        "spoken": "Tài khoản miễn phí gửi dữ liệu mỗi mười lăm giây một lần.",
    },
    {
        "kicker": "GHI",
        "title": "Ghi tới ThingSpeak",
        "lines": ["api_key và field1"],
        "code": "field1",
        "spoken": "Ghi bằng GET hoặc POST tới api.thingspeak.com/update, kèm api key và field một.",
    },
    {
        "kicker": "KẾT QUẢ",
        "title": "Thành công ra số bản ghi",
        "lines": ["Thất bại thì trả về 0"],
        "code": "",
        "spoken": "Thành công thì máy chủ trả số bản ghi. Thất bại thì phản hồi là không.",
    },
    {
        "kicker": "NGUỒN",
        "title": "MathWorks ThingSpeak",
        "lines": ["Đăng ký để xem bài tiếp"],
        "code": "",
        "spoken": "Nguồn là tài liệu ThingSpeak của MathWorks. Đăng ký kênh để xem bài tiếp.",
    },
]


def long_description() -> str:
    return "\n".join(
        [
            "ESP32 gửi số đo lên ThingSpeak từng bước.",
            "",
            "Nguồn:",
            "MathWorks, Wireless Network Signal Strength with ESP32:",
            SOURCES[0],
            "MathWorks, Write Data:",
            SOURCES[1],
            "MathWorks, Channel Properties:",
            SOURCES[2],
            "Wokwi, ESP32 WiFi Networking:",
            SOURCES[3],
            "",
            "Tài khoản ThingSpeak miễn phí gửi dữ liệu mỗi 15 giây một lần.",
            "Không dán Write API Key thật vào phần bình luận.",
        ]
    )


def short_description() -> str:
    return "\n".join(
        [
            "ESP32 gửi số đo lên ThingSpeak. Tài khoản miễn phí: mỗi 15 giây một lần.",
            "Nguồn: MathWorks ThingSpeak Write Data và ví dụ ESP32.",
            SOURCES[0],
            SOURCES[1],
            "#Shorts #ESP32 #ThingSpeak #IoT",
        ]
    )
