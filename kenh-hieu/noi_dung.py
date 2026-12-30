"""Kho bài ESP32/Arduino/IoT tiếng Việt cho kênh Hiếu IoT.

Mỗi dữ kiện lấy từ trang nguồn ghi trong bài. Không bịa số đo.
Bài đã đăng nằm trong da-dang.json để lịch ngày sau không đăng lại.
"""

from __future__ import annotations

import json
from pathlib import Path

PUBLISHED = Path(__file__).resolve().parent / "da-dang.json"

THINGSPEAK = (
    "https://www.mathworks.com/help/thingspeak/measure-arduino-wifi-signal-strength-with-esp32.html",
    "https://www.mathworks.com/help/thingspeak/writedata.html",
    "https://www.mathworks.com/help/thingspeak/channel-settings.html",
    "https://docs.wokwi.com/guides/esp32-wifi",
)
GPIO = "https://docs.espressif.com/projects/arduino-esp32/en/latest/libraries/gpio.html"
WIFI = "https://docs.espressif.com/projects/arduino-esp32/en/latest/libraries/wifi.html"
ADC = "https://docs.espressif.com/projects/arduino-esp32/en/latest/libraries/adc.html"
LEDC = "https://docs.espressif.com/projects/arduino-esp32/en/latest/libraries/ledc.html"
START = "https://docs.espressif.com/projects/arduino-esp32/en/latest/getting_started.html"
I2C = "https://docs.espressif.com/projects/arduino-esp32/en/latest/libraries/i2c.html"


def _beat(kicker, title, lines, spoken, code=""):
    return {"kicker": kicker, "title": title, "lines": lines, "code": code, "spoken": spoken}


LESSONS = [
    {
        "id": "thingspeak",
        "source_label": "Nguồn: MathWorks ThingSpeak",
        "sources": THINGSPEAK,
        "must_cite": ("MathWorks", "ThingSpeak"),
        "long_must_cite": ("Wokwi",),
        "long_title": "ESP32 gửi dữ liệu lên ThingSpeak từng bước",
        "short_title": "ESP32 gửi số đo lên ThingSpeak trong 15 giây",
        "long_beats": [
            _beat("BÀI 1", "ESP32 gửi số đo lên ThingSpeak", ["Một yêu cầu HTTP", "Tài liệu MathWorks"], "ESP32 gửi được số đo lên ThingSpeak bằng một yêu cầu HTTP. Video này làm lại từng bước, theo tài liệu của MathWorks."),
            _beat("KÊNH", "Mỗi kênh có tối đa 8 trường", ["Bật Field 1", "Đặt tên RSSI", "Lưu kênh"], "Theo tài liệu ThingSpeak của MathWorks, mỗi kênh có tối đa tám trường dữ liệu. Tạo kênh mới, bật Field một, đặt tên RSSI, rồi lưu."),
            _beat("KHÓA GHI", "Write API Key ở tab API Keys", ["Chỉ dùng khóa ghi của kênh", "Không đưa khóa vào video công khai"], "Write API Key nằm ở tab API Keys của kênh. Đây là khóa để ghi dữ liệu. Không đọc khóa đó thành tiếng, và không để khóa thật trên video công khai."),
            _beat("GIỚI HẠN", "Tài khoản miễn phí: 15 giây", ["Hai lần gửi cách nhau ít nhất 15 giây"], "Nếu bạn dùng tài khoản miễn phí, MathWorks ghi rõ: gửi dữ liệu lên ThingSpeak mỗi mười lăm giây một lần. Ví dụ ESP32 của họ đặt khoảng chờ đúng mười lăm nghìn mili giây.", "postingInterval = 15 * 1000"),
            _beat("ĐO WI-FI", "WiFi.RSSI đọc cường độ mạng", ["Ví dụ chính thức dùng ESP32", "Đo nhiều lần rồi lấy trung bình"], "Ví dụ chính thức của MathWorks dùng ESP32 để đo cường độ Wi-Fi. Hàm WiFi chấm RSSI trả về cường độ mạng đang kết nối. Mạch đo nhiều lần rồi lấy trung bình.", "rssi = WiFi.RSSI();"),
            _beat("THƯ VIỆN", "Nạp WiFi.h rồi điền mạng", ["Tên Wi-Fi", "Mật khẩu", "Write API Key"], "Trong Arduino, nạp thư viện WiFi.h. Điền tên Wi-Fi, mật khẩu, và Write API Key của kênh. Chọn board ESP32 Dev Module và đúng cổng COM.", "#include <WiFi.h>"),
            _beat("KẾT NỐI", "Chờ WiFi.status bằng WL_CONNECTED", ["Gọi WiFi.begin", "In Connected khi đã vào mạng"], "Khi WiFi.status chưa bằng WL_CONNECTED, gọi WiFi.begin với tên mạng và mật khẩu. Khi đã kết nối, ví dụ của MathWorks in chữ Connected.", "WiFi.begin(ssid, password);"),
            _beat("GỬI POST", "POST /update tới api.thingspeak.com", ["Header X-THINGSPEAKAPIKEY", "Nội dung field1"], "Để gửi dữ liệu, mở kết nối tới api.thingspeak.com. Gửi POST tới đường dẫn update, kèm header X-THINGSPEAKAPIKEY và nội dung field một.", "POST /update  field1=..."),
            _beat("CÁCH GET", "GET hoặc POST đều ghi được", ["https://api.thingspeak.com/update", "api_key và field1"], "Tài liệu Write Data của ThingSpeak cho phép GET hoặc POST tới địa chỉ api.thingspeak.com/update. Tham số api_key là Write API Key. field1 là giá trị cần ghi.", "update?api_key=KEY&field1=123"),
            _beat("KẾT QUẢ", "Thành công trả số bản ghi", ["Mã 200 khi máy chủ nhận", "Thất bại thì phản hồi là 0"], "Nếu ghi thành công, máy chủ trả mã 200 và số thứ tự của bản ghi. Nếu ghi thất bại, phản hồi là 0.", "OK -> entry ID    lỗi -> 0"),
            _beat("WOKWI", "Chưa có mạch thì dùng Wokwi", ["Mạng ảo Wokwi-GUEST", "Không cần mật khẩu", "Kênh Wi-Fi số 6"], "Nếu chưa có mạch thật, Wokwi mô phỏng ESP32 và có Wi-Fi ảo. Mạng tên Wokwi-GUEST, không cần mật khẩu. Khi gọi WiFi.begin, tài liệu Wokwi ghi kênh 6 để bỏ bước quét mạng.", 'WiFi.begin("Wokwi-GUEST", "", 6);'),
            _beat("LỖI HAY GẶP", "Sai khóa hoặc gửi quá nhanh", ["Giữ đủ 15 giây", "Đúng Write API Key", "Đã bật Field 1"], "Giữ khoảng cách ít nhất mười lăm giây giữa hai lần gửi trên tài khoản miễn phí. Sai Write API Key thì ThingSpeak không nhận số đo. Field một phải được bật trước khi ghi."),
            _beat("NGUỒN", "Làm theo tài liệu gốc", ["MathWorks ThingSpeak", "Wokwi ESP32 WiFi"], "Nguồn của video này là tài liệu ThingSpeak của MathWorks và tài liệu Wi-Fi ESP32 của Wokwi. Đăng ký kênh để xem bài ESP32 tiếp theo."),
        ],
        "short_beats": [
            _beat("ESP32", "Gửi số đo lên ThingSpeak", ["Một yêu cầu HTTP"], "ESP32 gửi số đo lên ThingSpeak bằng một yêu cầu HTTP."),
            _beat("15 GIÂY", "Tài khoản miễn phí", ["Cách nhau ít nhất 15 giây"], "Tài khoản miễn phí gửi dữ liệu mỗi mười lăm giây một lần."),
            _beat("GHI", "Ghi tới ThingSpeak", ["api_key và field1"], "Ghi bằng GET hoặc POST tới api.thingspeak.com/update, kèm api key và field một.", "field1"),
            _beat("KẾT QUẢ", "Thành công ra số bản ghi", ["Thất bại thì trả về 0"], "Thành công thì máy chủ trả số bản ghi. Thất bại thì phản hồi là không."),
            _beat("NGUỒN", "MathWorks ThingSpeak", ["Đăng ký để xem bài tiếp"], "Nguồn là tài liệu ThingSpeak của MathWorks. Đăng ký kênh để xem bài tiếp."),
        ],
        "long_description": "\n".join([
            "ESP32 gửi số đo lên ThingSpeak từng bước.",
            "",
            "Nguồn:",
            "MathWorks, Wireless Network Signal Strength with ESP32:",
            THINGSPEAK[0],
            "MathWorks, Write Data:",
            THINGSPEAK[1],
            "MathWorks, Channel Properties:",
            THINGSPEAK[2],
            "Wokwi, ESP32 WiFi Networking:",
            THINGSPEAK[3],
            "",
            "Tài khoản ThingSpeak miễn phí gửi dữ liệu mỗi 15 giây một lần.",
            "Không dán Write API Key thật vào phần bình luận.",
        ]),
        "short_description": "\n".join([
            "ESP32 gửi số đo lên ThingSpeak. Tài khoản miễn phí: mỗi 15 giây một lần.",
            "Nguồn: MathWorks ThingSpeak Write Data và ví dụ ESP32.",
            THINGSPEAK[0],
            THINGSPEAK[1],
            "#Shorts #ESP32 #ThingSpeak #IoT",
        ]),
    },
    {
        "id": "gpio",
        "source_label": "Nguồn: Espressif GPIO",
        "sources": (GPIO,),
        "must_cite": ("Espressif", "GPIO"),
        "long_must_cite": ("pinMode",),
        "long_title": "ESP32 bật tắt LED và đọc nút nhấn",
        "short_title": "ESP32 đọc nút nhấn bằng INPUT_PULLUP",
        "long_beats": [
            _beat("GPIO", "Chân GPIO đọc và ghi mức số", ["HIGH hoặc LOW", "Dùng cho LED và nút"], "Theo tài liệu GPIO của Espressif cho Arduino ESP32, GPIO dùng để ghi hoặc đọc trạng thái số của một chân. Ví dụ thường gặp là nhấp nháy LED hoặc đọc một nút nhấn."),
            _beat("HAI CHẾ ĐỘ", "Input nhận tín hiệu, Output xuất tín hiệu", ["Nút dùng chế độ Input", "LED dùng chế độ Output"], "Tài liệu chia hai chế độ. Input nhận trạng thái số từ thiết bị như nút hoặc công tắc. Output đổi trạng thái số để điều khiển thiết bị, ví dụ một đèn LED."),
            _beat("PINMODE", "pinMode chọn chế độ cho từng chân", ["INPUT", "OUTPUT", "INPUT_PULLUP"], "Hàm pinMode đặt chế độ cho một chân. INPUT là ngõ vào không kéo lên hay kéo xuống. OUTPUT là ngõ ra. INPUT_PULLUP bật điện trở kéo lên bên trong. INPUT_PULLDOWN bật điện trở kéo xuống bên trong.", "pinMode(pin, mode);"),
            _beat("ĐIỆN TRỞ", "Kéo lên hoặc kéo xuống khoảng 45 kOhm", ["Không khai báo thì chân thả nổi"], "Espressif ghi họ ESP32 hỗ trợ điện trở kéo lên và kéo xuống bên trong khoảng bốn mươi lăm kilo ohm. Nếu không chọn chế độ kéo, chân ở trạng thái trở kháng cao."),
            _beat("GHI", "digitalWrite chỉ dùng khi chân là OUTPUT", ["Giá trị HIGH hoặc LOW"], "digitalWrite đặt chân OUTPUT thành HIGH hoặc LOW. Tài liệu nói hàm này chỉ dùng khi pinMode đã cấu hình chân đó là OUTPUT.", "digitalWrite(pin, HIGH);"),
            _beat("ĐỌC", "digitalRead trả HIGH hoặc LOW", ["Chỉ đọc chân đã đặt INPUT"], "digitalRead đọc chân đã cấu hình INPUT. Hàm trả về mức logic HIGH hoặc LOW của chân đó.", "digitalRead(pin);"),
            _beat("VÍ DỤ", "LED chân 12, nút chân 2", ["Nút dùng INPUT_PULLUP", "Nhấn thì đảo trạng thái LED"], "Ví dụ chính thức đặt LED ở chân mười hai và nút ở chân hai. setup gọi pinMode LED là OUTPUT và nút là INPUT_PULLUP. Trong loop, nếu digitalRead nút bằng không thì đảo trạng thái LED rồi digitalWrite.", "if (!digitalRead(BUTTON))"),
            _beat("GIỚI HẠN", "Không phải chân nào cũng dùng được", ["Một số GPIO bị hạn chế", "Xem sơ đồ chân của board"], "Tài liệu lưu ý một số GPIO có hạn chế riêng, và không phải mọi GPIO đều đưa ra trên board. Cần xem sơ đồ chân của đúng board đang dùng."),
            _beat("NGUỒN", "Làm theo tài liệu Espressif", ["GPIO API của Arduino ESP32"], "Nguồn của video này là trang GPIO trong tài liệu Arduino ESP32 của Espressif. Đăng ký kênh để xem bài ESP32 tiếp theo."),
        ],
        "short_beats": [
            _beat("NÚT", "Đọc nút bằng GPIO", ["Chế độ Input"], "ESP32 đọc nút nhấn bằng chân GPIO ở chế độ Input."),
            _beat("PULLUP", "Dùng INPUT_PULLUP", ["Điện trở kéo lên bên trong"], "Tài liệu Espressif có chế độ INPUT_PULLUP, bật điện trở kéo lên bên trong."),
            _beat("ĐỌC", "digitalRead trả HIGH hoặc LOW", ["Chân phải được đặt Input"], "digitalRead trả về HIGH hoặc LOW khi chân đã được đặt Input."),
            _beat("VÍ DỤ", "Nút chân 2 trong ví dụ gốc", ["Nhấn thì mức đọc bằng không"], "Ví dụ của Espressif đặt nút ở chân hai. Khi digitalRead bằng không thì đảo trạng thái LED."),
            _beat("NGUỒN", "Espressif GPIO", ["Đăng ký để xem bài tiếp"], "Nguồn là tài liệu GPIO của Espressif. Đăng ký kênh để xem bài tiếp."),
        ],
        "long_description": "\n".join([
            "ESP32 bật tắt LED và đọc nút nhấn bằng GPIO.",
            "",
            "Nguồn:",
            "Espressif, Arduino-ESP32 GPIO:",
            GPIO,
            "",
            "pinMode chọn INPUT, OUTPUT, INPUT_PULLUP hoặc INPUT_PULLDOWN.",
            "digitalWrite chỉ dùng khi chân đã là OUTPUT.",
        ]),
        "short_description": "\n".join([
            "ESP32 đọc nút nhấn bằng INPUT_PULLUP và digitalRead.",
            "Nguồn: Espressif Arduino-ESP32 GPIO.",
            GPIO,
            "#Shorts #ESP32 #GPIO #IoT",
        ]),
    },
    {
        "id": "wifi-sta",
        "source_label": "Nguồn: Espressif Wi-Fi",
        "sources": (WIFI,),
        "must_cite": ("Espressif", "WiFi"),
        "long_must_cite": ("WL_CONNECTED",),
        "long_title": "ESP32 kết nối Wi-Fi ở chế độ STA",
        "short_title": "ESP32 chờ WL_CONNECTED rồi in địa chỉ IP",
        "long_beats": [
            _beat("WI-FI", "ESP32 có chế độ STA và AP", ["STA nối vào mạng có sẵn", "AP tự phát mạng"], "Tài liệu Wi-Fi của Espressif cho Arduino ESP32 mô tả hai cách làm việc. STA, còn gọi là chế độ máy khách, nối ESP32 vào một điểm truy cập. AP, còn gọi là Soft AP, để thiết bị khác nối vào ESP32."),
            _beat("STA", "STA dùng khi cần vào Internet", ["Mạng do điểm truy cập phát"], "Chế độ STA dùng khi dự án cần nối ESP32 vào một mạng Wi-Fi do điểm truy cập cung cấp. Tài liệu nói đây là chế độ dùng khi muốn kết nối dự án tới Internet."),
            _beat("THƯ VIỆN", "Gọi WiFi.begin với tên mạng và mật khẩu", ["ssid", "password"], "Cách dùng cơ bản trong tài liệu là gọi WiFi.begin với ssid và password của mạng muốn nối.", "WiFi.begin(ssid, password);"),
            _beat("CHỜ", "Lặp đến khi trạng thái là WL_CONNECTED", ["WiFi.status", "delay 500"], "Để biết đã nối thành công, tài liệu chờ trong khi WiFi.status khác WL_CONNECTED. Mỗi vòng chờ năm trăm mili giây rồi in một dấu chấm.", "while (WiFi.status() != WL_CONNECTED)"),
            _beat("IP", "Nối xong thì in WiFi.localIP", ["Địa chỉ do mạng cấp"], "Sau khi nối thành công, tài liệu in địa chỉ IP bằng WiFi.localIP.", "WiFi.localIP();"),
            _beat("TÊN MÁY", "setHostname phải gọi trước khi bật Wi-Fi", ["Trước begin, softAP, mode hoặc run"], "setHostname phải được gọi trước khi Wi-Fi khởi động bằng WiFi.begin, WiFi.softAP, WiFi.mode hoặc WiFi.run. Muốn đổi tên thì đưa Wi-Fi về WIFI_MODE_NULL rồi đặt lại từ đầu."),
            _beat("IP TĨNH", "WiFi.config đặt IP cố định", ["Địa chỉ IP", "Gateway", "Subnet"], "Muốn ESP32 luôn có cùng một địa chỉ, gọi WiFi.config với địa chỉ IP, gateway và subnet, rồi mới gọi WiFi.begin. Hàm trả về true nếu cấu hình thành công. Tài liệu chỉ tới ví dụ WiFiClientStaticIP.", "WiFi.config(ip, gateway, subnet);"),
            _beat("MẤT MẠNG", "setAutoReconnect tự nối lại", ["isConnected kiểm tra kết nối"], "Khi mất kết nối, setAutoReconnect với giá trị true bật chế độ tự nối lại. Hàm isConnected cho biết ESP32 còn đang nối mạng hay không.", "WiFi.setAutoReconnect(true);"),
            _beat("NGẮT", "WiFi.disconnect chủ động ngắt mạng", ["wifioff tắt sóng", "eraseap xóa cấu hình đã lưu"], "Muốn chủ động ngắt, gọi WiFi.disconnect. Tham số wifioff bằng true thì tắt luôn sóng Wi-Fi. Tham số eraseap bằng true thì xóa cấu hình điểm truy cập đã lưu trong bộ nhớ NVS.", "WiFi.disconnect(true);"),
            _beat("NHIỀU MẠNG", "WiFiMulti thử nhiều mạng", ["addAP thêm từng mạng", "run tự chọn mạng để nối"], "Nếu có nhiều mạng, thư viện WiFiMulti cho thêm từng mạng bằng addAP, rồi gọi run để thư viện tự lo việc kết nối. Thời gian chờ mặc định của run là năm nghìn mili giây.", "wifiMulti.addAP(ssid, password);"),
            _beat("NGUỒN", "Làm theo tài liệu Espressif", ["Wi-Fi API của Arduino ESP32"], "Nguồn của video này là trang Wi-Fi API trong tài liệu Arduino ESP32 của Espressif. Đăng ký kênh để xem bài ESP32 tiếp theo."),
        ],
        "short_beats": [
            _beat("STA", "Nối ESP32 vào Wi-Fi có sẵn", ["Chế độ máy khách"], "Chế độ STA nối ESP32 vào mạng Wi-Fi do điểm truy cập phát."),
            _beat("BEGIN", "WiFi.begin với ssid và password", ["Đúng tên mạng"], "Gọi WiFi.begin với tên mạng và mật khẩu.", "WiFi.begin(ssid, password);"),
            _beat("CHỜ", "Chờ WiFi.status bằng WL_CONNECTED", ["Chưa nối thì tiếp tục chờ"], "Chờ đến khi WiFi.status bằng WL_CONNECTED."),
            _beat("IP", "In địa chỉ bằng WiFi.localIP", ["Sau khi đã nối"], "Khi đã nối, in địa chỉ IP bằng WiFi.localIP."),
            _beat("NGUỒN", "Espressif Wi-Fi API", ["Đăng ký để xem bài tiếp"], "Nguồn là tài liệu Wi-Fi của Espressif. Đăng ký kênh để xem bài tiếp."),
        ],
        "long_description": "\n".join([
            "ESP32 kết nối Wi-Fi ở chế độ STA bằng WiFi.begin, chờ WiFi.status bằng WL_CONNECTED rồi in địa chỉ IP bằng WiFi.localIP.",
            "Thêm: WiFi.config đặt IP tĩnh, setAutoReconnect, WiFi.disconnect và WiFiMulti.",
            "",
            "Nguồn:",
            "Espressif, Arduino-ESP32 Wi-Fi API:",
            WIFI,
        ]),
        "short_description": "\n".join([
            "ESP32 chờ WL_CONNECTED rồi in địa chỉ IP bằng WiFi.localIP.",
            "Nguồn: Espressif Arduino-ESP32 Wi-Fi API.",
            WIFI,
            "#Shorts #ESP32 #WiFi #IoT",
        ]),
    },
    {
        "id": "wifi-scan",
        "source_label": "Nguồn: Espressif Wi-Fi",
        "sources": (WIFI,),
        "must_cite": ("Espressif", "scanNetworks"),
        "long_must_cite": ("getNetworkInfo",),
        "long_title": "ESP32 quét mạng Wi-Fi xung quanh",
        "short_title": "ESP32 lấy tên mạng và RSSI sau khi quét",
        "long_beats": [
            _beat("QUÉT", "ESP32 quét được mạng Wi-Fi gần đó", ["scanNetworks", "ssid", "RSSI", "channel"], "ESP32 gọi scanNetworks để quét các điểm truy cập gần đó. Trên hình đã hiện ssid, RSSI và channel sau khi quét xong. Tài liệu Wi-Fi của Espressif ghi API này hỗ trợ quét, ngoài chế độ STA và AP.", "WiFi.scanNetworks();"),
            _beat("BẮT ĐẦU", "scanNetworks bắt đầu lần quét", ["Có chế độ đồng bộ và bất đồng bộ"], "Hàm scanNetworks bắt đầu quét mạng Wi-Fi đang có. Tham số async chọn quét bất đồng bộ. show_hidden chọn có hiện mạng ẩn hay không.", "WiFi.scanNetworks();"),
            _beat("BẤT ĐỒNG BỘ", "scanComplete đọc trạng thái khi quét async", ["Gọi sau khi đã bắt đầu"], "Khi quét ở chế độ bất đồng bộ, scanComplete được gọi để lấy trạng thái của lần quét.", "WiFi.scanComplete();"),
            _beat("ĐỌC", "getNetworkInfo lấy thông tin từng mạng", ["ssid", "kiểu mã hóa", "RSSI", "BSSID", "kênh"], "getNetworkInfo nạp thông tin của một mạng đã quét vào các biến: ssid, encryptionType, RSSI, BSSID và channel.", "WiFi.getNetworkInfo(...)"),
            _beat("DỌN", "scanDelete xóa kết quả lần quét trước", ["Giải phóng bộ nhớ"], "scanDelete xóa kết quả lần quét trước khỏi RAM.", "WiFi.scanDelete();"),
            _beat("VÍ DỤ", "Xem WiFiScan trong bộ ví dụ", ["WiFiScan.ino", "WiFiScanAsync.ino"], "Tài liệu chỉ tới hai ví dụ WiFiScan và WiFiScanAsync để xem cách dùng phần quét mạng.", "WiFiScan.ino  WiFiScanAsync.ino"),
            _beat("THAM SỐ", "scanNetworks còn chỉnh được cách quét", ["passive: quét thụ động", "max_ms_per_chan: 300 ms", "channel: 0 là mọi kênh"], "Ngoài async và show_hidden, scanNetworks còn có tham số passive để quét thụ động, max_ms_per_chan mặc định ba trăm mili giây cho mỗi kênh, và channel mặc định bằng 0 để quét mọi kênh.", "WiFi.scanNetworks(false, false, false, 300, 0);"),
            _beat("IN DANH SÁCH", "Lặp qua từng mạng đã quét", ["getNetworkInfo theo số thứ tự", "In ssid, RSSI, channel"], "Để in danh sách, chạy vòng lặp qua từng mạng đã quét. Mỗi vòng gọi getNetworkInfo với số thứ tự của mạng, rồi in ssid, RSSI và channel ra Serial. In xong thì gọi scanDelete để dọn bộ nhớ.", "WiFi.getNetworkInfo(i, ssid, enc, rssi, bssid, ch);"),
            _beat("SỰ KIỆN", "Quét xong phát ARDUINO_EVENT_WIFI_SCAN_DONE", ["Bắt bằng WiFi.onEvent"], "Khi quét xong, Wi-Fi API phát sự kiện ARDUINO_EVENT_WIFI_SCAN_DONE. Có thể bắt sự kiện này bằng WiFi.onEvent thay vì hỏi trạng thái liên tục.", "WiFi.onEvent(onWiFiEvent);"),
            _beat("LƯU Ý", "Không gọi onEvent trong callback", ["onEvent và removeEvent", "không an toàn luồng"], "Tài liệu cảnh báo WiFi.onEvent và WiFi.removeEvent không an toàn luồng. Không bao giờ gọi hai hàm này từ bên trong một hàm callback.", "WiFi.removeEvent(...);"),
            _beat("NGUỒN", "Làm theo tài liệu Espressif", ["Wi-Fi API của Arduino ESP32"], "Nguồn của video này là trang Wi-Fi API trong tài liệu Arduino ESP32 của Espressif. Short cùng bài: ESP32 lấy tên mạng và RSSI sau khi quét. Đăng ký kênh để xem bài ESP32 tiếp theo."),
        ],
        "short_beats": [
            _beat("QUÉT", "ESP32 quét mạng Wi-Fi", ["scanNetworks", "ssid", "RSSI"], "ESP32 gọi scanNetworks. Trên hình đã hiện ssid và RSSI sau khi quét xong.", "WiFi.scanNetworks();"),
            _beat("CHỜ", "Quét async thì gọi scanComplete", ["Đọc trạng thái lần quét"], "Nếu quét bất đồng bộ, gọi scanComplete để biết trạng thái.", "WiFi.scanComplete();"),
            _beat("ĐỌC", "getNetworkInfo lấy ssid và RSSI", ["Kèm kênh và kiểu mã hóa"], "getNetworkInfo lấy ssid, kiểu mã hóa, RSSI, BSSID và kênh của mạng đã quét.", "WiFi.getNetworkInfo(...);"),
            _beat("DỌN", "scanDelete xóa kết quả cũ", ["Xóa khỏi RAM"], "scanDelete xóa kết quả lần quét trước khỏi RAM.", "WiFi.scanDelete();"),
            _beat("NGUỒN", "Espressif Wi-Fi API", ["Bài dài: ESP32 quét mạng Wi-Fi xung quanh"], "Bài dài: ESP32 quét mạng Wi-Fi xung quanh."),
        ],
        "long_description": "\n".join([
            "ESP32 quét mạng Wi-Fi bằng scanNetworks rồi đọc tên mạng, RSSI và kênh bằng getNetworkInfo.",
            "Thêm: scanComplete khi quét bất đồng bộ, scanDelete và sự kiện ARDUINO_EVENT_WIFI_SCAN_DONE.",
            "",
            "Nguồn:",
            "Espressif, Arduino-ESP32 Wi-Fi API:",
            WIFI,
        ]),
        "short_description": "\n".join([
            "ESP32 quét bằng scanNetworks rồi lấy tên mạng và RSSI bằng getNetworkInfo.",
            "Nguồn: Espressif Arduino-ESP32 Wi-Fi API.",
            WIFI,
            "#Shorts #ESP32 #WiFi #IoT",
        ]),
    },
    {
        "id": "adc",
        "source_label": "Nguồn: Espressif ADC",
        "sources": (ADC,),
        "must_cite": ("Espressif", "analogRead"),
        "long_must_cite": ("analogReadMilliVolts",),
        "long_title": "ESP32 đọc cảm biến analog bằng ADC",
        "short_title": "ESP32 đổi số analogRead sang millivolt",
        "long_beats": [
            _beat("ADC", "ADC đổi điện áp thành số", ["Dùng cho cảm biến analog"], "Tài liệu ADC của Espressif nói bộ chuyển đổi này đổi tín hiệu analog, chẳng hạn điện áp, thành dạng số để vi điều khiển đọc và xử lý. Nhiều cảm biến nhiệt độ, áp suất, lực đưa ra điện áp analog."),
            _beat("ONESHOT", "analogRead đọc một lần", ["Tương thích hàm Arduino"], "Chế độ OneShot tương thích với analogRead của Arduino. Gọi analogRead hoặc analogReadMilliVolts sẽ trả về kết quả của một lần chuyển đổi trên chân đã chọn."),
            _beat("THÔ", "analogRead trả giá trị thô", ["Chưa hiệu chuẩn"], "analogRead trả giá trị analog thô, chưa hiệu chuẩn, của chân hoặc kênh ADC.", "analogRead(pin);"),
            _beat("MILLIVOLT", "analogReadMilliVolts trả millivolt đã hiệu chuẩn", ["Đơn vị millivolt"], "analogReadMilliVolts đọc rồi đổi sang kết quả đã hiệu chuẩn, đơn vị millivolt. Trong tài liệu tên hàm viết là analogReadMilliVolts.", "analogReadMilliVolts(pin);"),
            _beat("ĐỘ PHÂN GIẢI", "Mặc định 12 bit, ESP32-S2 bản v0.0 là 13 bit", ["analogReadResolution đổi độ phân giải"], "Độ phân giải mặc định của analogRead là 12 bit, dải từ 0 đến 4095. Riêng ESP32-S2 bản chip v0.0 thì mặc định 13 bit, dải từ 0 đến 8191, do lỗi ADC-112. Bản sau dùng lại 12 bit. analogReadResolution đặt lại độ phân giải này.", "analogReadResolution(12);"),
            _beat("SUY HAO", "Mức suy hao đổi dải điện áp đo được", ["Xem bảng theo từng chip"], "Điện áp vào có thể bị suy hao trước khi vào ADC. Tài liệu có bốn mức suy hao. Suy hao càng cao thì điện áp đo được càng cao. Dải đo cụ thể khác nhau theo từng chip, phải xem bảng trong trang ADC."),
            _beat("VÍ DỤ", "Đọc chân A0 rồi in ra Serial", ["Serial 115200", "analogReadResolution 12"], "Cửa sổ Serial hiện A0, analogRead và analogReadMilliVolts. Ví dụ trong tài liệu mở Serial ở 115200, đặt độ phân giải 12 bit, đọc analogRead và analogReadMilliVolts trên chân A0, rồi in hai giá trị đó. Số GPIO của A0 khác nhau theo từng chip.", "analogReadMilliVolts(A0);"),
            _beat("NGUỒN", "Làm theo tài liệu Espressif", ["ADC API của Arduino ESP32"], "Nguồn của video này là trang ADC trong tài liệu Arduino ESP32 của Espressif. Short cùng bài: ESP32 đổi số analogRead sang millivolt. Đăng ký kênh để xem bài ESP32 tiếp theo."),
        ],
        "short_beats": [
            _beat("ADC", "Đọc điện áp analog trên ESP32", ["Đổi thành số"], "Trên hình, ADC đổi điện áp analog thành số."),
            _beat("THÔ", "analogRead trả số chưa hiệu chuẩn", ["Một lần chuyển đổi"], "Trên hình, analogRead trả số chưa hiệu chuẩn."),
            _beat("MV", "analogReadMilliVolts trả millivolt", ["Kết quả đã hiệu chuẩn"], "Trên hình, analogReadMilliVolts trả millivolt đã hiệu chuẩn."),
            _beat("BIT", "Mặc định 12 bit", ["ESP32-S2 bản v0.0 là 13 bit"], "Trên hình, mặc định 12 bit. Riêng ESP32-S2 bản v0.0 là 13 bit."),
            _beat("NGUỒN", "Espressif ADC", ["Bài dài: ESP32 đọc cảm biến analog bằng ADC"], "Bài dài: ESP32 đọc cảm biến analog bằng ADC."),
        ],
        "long_description": "\n".join([
            "ESP32 đọc cảm biến analog bằng ADC: analogRead trả số chưa hiệu chuẩn, analogReadMilliVolts đổi sang millivolt.",
            "Bài này đi theo tài liệu ADC của Espressif cho Arduino ESP32, gồm độ phân giải mặc định và ví dụ đọc chân A0.",
            "",
            "Nguồn:",
            "Espressif, Arduino-ESP32 ADC:",
            ADC,
        ]),
        "short_description": "\n".join([
            "ESP32 đổi số analogRead sang millivolt bằng analogReadMilliVolts.",
            "analogRead trả số chưa hiệu chuẩn. analogReadMilliVolts trả millivolt đã hiệu chuẩn.",
            "Nguồn: Espressif Arduino-ESP32 ADC.",
            ADC,
            "#Shorts #ESP32 #ADC #IoT",
        ]),
    },
    {
        "id": "ledc",
        "source_label": "Nguồn: Espressif LEDC",
        "sources": (LEDC,),
        "must_cite": ("Espressif", "ledcAttach"),
        "long_must_cite": ("ledcFade",),
        "long_title": "ESP32 làm mờ LED bằng PWM",
        "short_title": "ESP32 gắn chân LED vào ledcAttach",
        "long_beats": [
            _beat("LEDC", "LEDC chỉnh độ sáng LED bằng PWM", ["Cũng tạo được xung PWM cho việc khác"], "Tài liệu LEDC của Espressif nói ngoại vi này chủ yếu để chỉnh cường độ LED, và cũng dùng được để tạo tín hiệu PWM cho mục đích khác."),
            _beat("KÊNH", "Số kênh LEDC khác nhau theo từng chip", ["ESP32 có 16 kênh", "Xem bảng trong tài liệu"], "Tài liệu có bảng số kênh theo từng chip. ESP32 và ESP32-S31 có 16 kênh. ESP32-S2, ESP32-S3 và ESP32-P4 có 8 kênh. ESP32-C3, ESP32-C5, ESP32-C6 và ESP32-H2 có 6 kênh."),
            _beat("GẮN", "ledcAttach chọn tần số và độ phân giải", ["Kênh được chọn tự động"], "ledcAttach gắn một chân với tần số và độ phân giải. Kênh LEDC được chọn tự động. Hàm trả về true nếu cấu hình thành công. Hai chân cùng tần số và cùng độ phân giải thì dùng chung một timer.", "ledcAttach(pin, freq, resolution);"),
            _beat("BIT", "Độ phân giải 1 đến 14 bit", ["ESP32 lên tới 20 bit"], "Độ phân giải từ 1 đến 14 bit. Riêng ESP32 thì từ 1 đến 20 bit."),
            _beat("GHI", "ledcWrite đặt duty cho chân", ["Sáng hẳn là 2 mũ độ phân giải"], "ledcWrite đặt duty cho chân LEDC. Dải hợp lệ từ 0 đến 2 mũ độ phân giải, và mức đó là sáng hẳn. Hàm trả về true nếu đặt duty thành công. ledcRead đọc duty đang cấu hình của chân đó.", "ledcWrite(pin, duty);"),
            _beat("MỜ", "ledcFade chạy từ duty đầu tới duty đích", ["Có thời gian tối đa"], "ledcFade bắt đầu làm mờ từ duty đầu tới duty đích, trong thời gian tối đa tính bằng mili giây. Duty đầu và duty đích cũng nằm trong dải từ 0 đến 2 mũ độ phân giải.", "ledcFade(pin, start, target, ms);"),
            _beat("VÍ DỤ", "Ví dụ gốc: 5000 Hz, 12 bit, chân 4", ["Duty từ 0 tới 4096", "Thời gian 3000 ms"], "Ví dụ fade trong tài liệu dùng độ phân giải 12 bit, tần số 5000 Hz, chân LED số 4. Fade bật đi từ duty 0 tới 4096 trong 3000 mili giây. Ở bản 4.0, 4096 là mức sáng hẳn của độ phân giải 12 bit.", "ledcFade(LED_PIN, 0, 4096, 3000);"),
            _beat("ANALOGWRITE", "analogWrite mặc định từ 0 đến 255", ["0 là tắt hẳn", "255 là sáng hẳn"], "analogWrite ghi giá trị analog tương thích Arduino. Độ phân giải mặc định là 8 bit, nên dải từ 0, luôn tắt, đến 255, luôn bật. analogWrite vẫn dùng dải này, khác với ledcWrite.", "analogWrite(pin, value);"),
            _beat("BÁO XONG", "ledcFadeWithInterrupt gọi hàm khi xong", ["Ví dụ dùng cờ fade_ended"], "ledcFadeWithInterrupt làm mờ giống ledcFade, nhưng gọi thêm một hàm của bạn khi ngắt kích hoạt. Ví dụ fade trong tài liệu bật cờ fade_ended trong hàm đó, rồi loop đọc cờ để đổi chiều làm mờ.", "ledcFadeWithInterrupt(pin, 0, 4096, 3000, isr);"),
            _beat("ÂM THANH", "ledcWriteTone phát xung 50 phần trăm", ["Tần số 0 thì duty về 0", "ledcWriteNote phát theo nốt"], "ledcWriteTone đặt chân LEDC phát xung PWM năm mươi phần trăm ở tần số đã chọn. Tần số bằng 0 thì duty về 0. ledcWriteNote phát theo nốt nhạc và quãng tám.", "ledcWriteTone(pin, freq);"),
            _beat("ĐỔI VÀ GỠ", "Đổi tần số hoặc gỡ chân khỏi LEDC", ["ledcChangeFrequency", "ledcDetach"], "ledcChangeFrequency đổi tần số và độ phân giải của timer mà chân đang dùng. Mọi kênh dùng chung timer đó cũng nhận tần số và độ phân giải mới. ledcDetach gỡ chân khỏi LEDC và trả về true nếu gỡ thành công.", "ledcDetach(pin);"),
            _beat("NGUỒN", "Làm theo tài liệu Espressif", ["LEDC API của Arduino ESP32"], "Nguồn của video này là trang LEDC trong tài liệu Arduino ESP32 của Espressif. Short cùng bài: ESP32 gắn chân LED vào ledcAttach. Đăng ký kênh để xem bài ESP32 tiếp theo."),
        ],
        "short_beats": [
            _beat("PWM", "Làm mờ LED bằng LEDC", ["Xung PWM"], ""),
            _beat("GẮN", "ledcAttach chọn tần số và độ phân giải", ["Kênh chọn tự động"], "Trên hình, ledcAttach gắn chân với tần số và độ phân giải.", "ledcAttach(pin, freq, resolution);"),
            _beat("GHI", "ledcWrite đặt duty", ["Sáng hẳn là 2 mũ độ phân giải"], "Trên hình, ledcWrite đặt duty. Sáng hẳn là 2 mũ độ phân giải.", "ledcWrite(pin, duty);"),
            _beat("MỜ", "ledcFade chạy trong một khoảng thời gian", ["Từ duty đầu tới duty đích"], "Trên hình, ledcFade chạy từ duty đầu tới duty đích.", "ledcFade(pin, start, target, ms);"),
            _beat("NGUỒN", "Espressif LEDC", ["Bài dài: ESP32 làm mờ LED bằng PWM"], "Nguồn Espressif. Bài dài: ESP32 làm mờ LED bằng PWM."),
        ],
        "long_description": "\n".join([
            "ESP32 làm mờ LED bằng ledcAttach, ledcWrite và ledcFade.",
            "",
            "Nguồn:",
            "Espressif, Arduino-ESP32 LEDC:",
            LEDC,
        ]),
        "short_description": "\n".join([
            "ESP32 gắn chân LED vào ledcAttach rồi chỉnh duty.",
            "Nguồn: Espressif Arduino-ESP32 LEDC.",
            LEDC,
            "#Shorts #ESP32 #PWM #IoT",
        ]),
    },
    {
        "id": "softap",
        "source_label": "Nguồn: Espressif Wi-Fi",
        "sources": (WIFI,),
        "must_cite": ("Espressif", "softAP"),
        "long_must_cite": ("softAPIP",),
        "long_title": "ESP32 tự phát Wi-Fi bằng Soft AP",
        "short_title": "ESP32 phát Wi-Fi riêng bằng softAP",
        "long_beats": [
            _beat("AP", "Soft AP để thiết bị khác nối vào ESP32", ["ESP32 tự phát một mạng"], "Tài liệu Wi-Fi của Espressif nói ở chế độ AP, ESP32 làm điểm truy cập và nhận kết nối từ các máy khác bằng cách phát một mạng Wi-Fi."),
            _beat("DÙNG", "Có thể chạy máy chủ HTTP trên ESP32", ["Máy khác vào mạng của ESP32"], "Tài liệu nêu chế độ này dùng được để phục vụ máy chủ HTTP hoặc HTTPS ngay trên ESP32."),
            _beat("BẬT", "softAP nhận tên mạng và mật khẩu", ["Kênh mặc định là 1", "Tối đa kết nối mặc định là 4"], "softAP cấu hình điểm truy cập và trả về true nếu thành công. Tham số gồm ssid, mật khẩu, kênh mặc định 1, ẩn tên mạng mặc định 0, số kết nối tối đa mặc định 4. ftm_responder mặc định false, chỉ dùng cho ESP32-S2 và ESP32-C3.", 'WiFi.softAP(ssid, password);'),
            _beat("IP", "softAPIP trả địa chỉ của điểm truy cập", ["Địa chỉ IP nội bộ"], "softAPIP trả địa chỉ IP của Soft AP.", "WiFi.softAPIP();"),
            _beat("ĐẾM", "softAPgetStationNum đếm máy đang nối", ["Số máy đang kết nối"], "softAPgetStationNum trả về số máy đang nối vào Soft AP.", "WiFi.softAPgetStationNum();"),
            _beat("TÊN", "softAPSSID đọc lại tên mạng đang phát", ["SSID của AP"], "softAPSSID trả về SSID của điểm truy cập.", "WiFi.softAPSSID();"),
            _beat("TẮT", "softAPdisconnect ngắt chế độ AP", ["Có thể tắt luôn Wi-Fi"], "softAPdisconnect ngắt Soft AP. Tham số wifioff mặc định là false.", "WiFi.softAPdisconnect();"),
            _beat("MẬT KHẨU", "Mật khẩu phải dài hơn 7 ký tự", ["Bỏ mật khẩu thì mạng mở"], "Ví dụ WiFiAccessPoint trong tài liệu ghi chú: mật khẩu hợp lệ phải dài hơn bảy ký tự. Muốn mạng mở thì bỏ tham số mật khẩu.", 'WiFi.softAP("yourAP", "yourPassword");'),
            _beat("IP TĨNH", "softAPConfig đặt IP cố định cho AP", ["Mặt nạ từ /24 đến /28", "Sai mặt nạ thì trả false"], "softAPConfig đặt địa chỉ IP cố định cho điểm truy cập, cùng với gateway và subnet. Hàm trả về true nếu cấu hình thành công. Mặt nạ subnet của Soft AP phải liên tục và nằm từ hai mươi tư đến hai mươi tám. Mặt nạ không hợp lệ thì hàm trả về false, không đổi IP đang có và không đổi trạng thái máy chủ DHCP.", "WiFi.softAPConfig(ip, gateway, subnet);"),
            _beat("VÍ DỤ", "Phát Wi-Fi rồi mở web cổng 80", ["softAP trả false là lỗi", "NetworkServer ở cổng 80"], "Ví dụ WiFiAccessPoint nạp WiFi.h, WiFiAP.h và NetworkClient.h, rồi gọi softAP. Nếu hàm trả về false thì ghi lỗi tạo Soft AP thất bại. Nếu thành công, ví dụ in địa chỉ từ softAPIP, rồi mở NetworkServer ở cổng 80.", "NetworkServer server(80);"),
            _beat("SỰ KIỆN", "Biết khi có máy nối vào", ["AP_STACONNECTED", "AP_STAIPASSIGNED"], "Khi có máy nối vào, Wi-Fi API phát sự kiện ARDUINO_EVENT_WIFI_AP_STACONNECTED. Khi ESP32 cấp địa chỉ IP cho máy đó, sự kiện là ARDUINO_EVENT_WIFI_AP_STAIPASSIGNED.", "WiFi.onEvent(onWiFiEvent);"),
            _beat("NGUỒN", "Làm theo tài liệu Espressif", ["Wi-Fi API của Arduino ESP32"], "Nguồn của video này là trang Wi-Fi API trong tài liệu Arduino ESP32 của Espressif. Short cùng bài: ESP32 phát Wi-Fi riêng bằng softAP. Đăng ký kênh để xem bài ESP32 tiếp theo."),
        ],
        "short_beats": [
            _beat("AP", "ESP32 tự phát một mạng Wi-Fi", ["Chế độ Soft AP"], "Trên hình, Soft AP để ESP32 tự phát một mạng Wi-Fi."),
            _beat("BẬT", "Gọi softAP với tên mạng và mật khẩu", ["Kênh mặc định là 1"], "Trên hình là code gọi softAP với tên mạng và mật khẩu. Kênh mặc định là 1.", "WiFi.softAP(ssid, password);"),
            _beat("IP", "softAPIP trả địa chỉ của AP", ["Địa chỉ nội bộ"], "Trên hình, Serial in softAPIP, địa chỉ IP của điểm truy cập.", "WiFi.softAPIP();"),
            _beat("ĐẾM", "softAPgetStationNum đếm máy đang nối", ["Số kết nối hiện tại"], "Trên hình, softAPgetStationNum đếm số máy đang nối vào ESP32."),
            _beat("NGUỒN", "Espressif Wi-Fi API", ["Bài dài: ESP32 tự phát Wi-Fi bằng Soft AP"], "Nguồn Espressif. Bài dài: ESP32 tự phát Wi-Fi bằng Soft AP."),
        ],
        "long_description": "\n".join([
            "ESP32 tự phát Wi-Fi bằng softAP, đọc địa chỉ IP bằng softAPIP và đếm máy đang nối bằng softAPgetStationNum.",
            "Thêm: softAPConfig đặt IP tĩnh với mặt nạ từ /24 đến /28, softAPdisconnect, và ví dụ WiFiAccessPoint dùng NetworkServer ở cổng 80.",
            "",
            "Nguồn:",
            "Espressif, Arduino-ESP32 Wi-Fi API:",
            WIFI,
        ]),
        "short_description": "\n".join([
            "ESP32 phát Wi-Fi riêng bằng softAP.",
            "Nguồn: Espressif Arduino-ESP32 Wi-Fi API.",
            WIFI,
            "#Shorts #ESP32 #WiFi #IoT",
        ]),
    },
    {
        "id": "interrupt",
        "source_label": "Nguồn: Espressif GPIO",
        "sources": (GPIO,),
        "must_cite": ("Espressif", "attachInterrupt"),
        "long_must_cite": ("FALLING",),
        "long_title": "ESP32 bắt sự kiện nút bằng ngắt GPIO",
        "short_title": "ESP32 gắn ngắt FALLING cho nút nhấn",
        "long_beats": [
            _beat("NGẮT", "GPIO của ESP32 hỗ trợ ngắt", ["attachInterrupt gắn hàm vào chân"], "Tài liệu GPIO của Espressif ghi ngoại vi GPIO trên ESP32 hỗ trợ ngắt."),
            _beat("GẮN", "attachInterrupt gắn hàm xử lý vào chân", ["pin", "handler", "mode"], "attachInterrupt gắn ngắt vào một chân. Cần số chân, hàm xử lý, và chế độ ngắt.", "attachInterrupt(pin, handler, mode);"),
            _beat("CHẾ ĐỘ", "Có RISING, FALLING và CHANGE", ["Còn DISABLED, ONLOW, ONHIGH"], "Các chế độ tài liệu liệt kê gồm DISABLED, RISING, FALLING, CHANGE, ONLOW, ONHIGH, ONLOW_WE và ONHIGH_WE."),
            _beat("THAM SỐ", "attachInterruptArg truyền thêm con trỏ", ["Dùng khi hàm cần dữ liệu"], "attachInterruptArg gắn ngắt và truyền thêm một con trỏ đối số vào hàm xử lý.", "attachInterruptArg(pin, isr, &button, FALLING);"),
            _beat("VÍ DỤ", "Hai nút chân 23 và chân 18", ["INPUT_PULLUP", "Ngắt FALLING"], "Ví dụ ngắt trong tài liệu đặt nút một ở chân 23 và nút hai ở chân 18. Cả hai dùng INPUT_PULLUP. Nút một gắn bằng attachInterruptArg với chế độ FALLING. Nút hai gắn bằng attachInterrupt cũng với FALLING."),
            _beat("ĐẾM", "Hàm ngắt tăng số lần nhấn", ["loop chỉ in khi cờ pressed bật"], "Khi nút được nhấn, hàm ngắt tăng biến đếm và bật cờ pressed. Trong loop, nếu cờ bật thì in số lần nhấn rồi tắt cờ."),
            _beat("GỠ", "detachInterrupt gỡ ngắt khỏi chân", ["Ví dụ gỡ sau 10000 ms"], "detachInterrupt gỡ ngắt của một chân. Trong ví dụ, sau 10000 mili giây chương trình gỡ ngắt của nút một.", "detachInterrupt(pin);"),
            _beat("KÉO LÊN", "INPUT_PULLUP dùng điện trở trong chip", ["Khoảng 45 kΩ", "Không kéo thì chân thả nổi"], "Nút trong ví dụ dùng INPUT_PULLUP. Tài liệu GPIO ghi ESP32 có điện trở kéo lên và kéo xuống bên trong, khoảng bốn mươi lăm kilo ohm. Nếu không đặt kéo lên hay kéo xuống, chân ở trạng thái trở kháng cao.", "pinMode(23, INPUT_PULLUP);"),
            _beat("HÀM NGẮT", "Hàm ngắt khai báo ARDUINO_ISR_ATTR", ["Chỉ tăng biến đếm và bật cờ", "Việc in Serial để trong loop"], "Hàm ngắt trong ví dụ được khai báo với ARDUINO_ISR_ATTR. Hàm chỉ tăng biến đếm và bật cờ pressed. Việc in ra Serial được để trong loop, không làm trong hàm ngắt.", "void ARDUINO_ISR_ATTR isr()"),
            _beat("NGUỒN", "Làm theo tài liệu Espressif", ["GPIO API của Arduino ESP32"], "Nguồn của video này là trang GPIO trong tài liệu Arduino ESP32 của Espressif. Short cùng bài: ESP32 gắn ngắt FALLING cho nút nhấn. Đăng ký kênh để xem bài ESP32 tiếp theo."),
        ],
        "short_beats": [
            _beat("NGẮT", "ESP32 bắt sự kiện nút bằng ngắt", ["GPIO hỗ trợ ngắt"], "Trên hình, ngắt GPIO bắt sự kiện khi nhấn nút."),
            _beat("GẮN", "attachInterrupt cần chân, hàm và chế độ", ["Ví dụ dùng FALLING"], "Trên hình là code attachInterrupt, gắn hàm xử lý vào chân kèm chế độ ngắt.", "attachInterrupt(pin, handler, mode);"),
            _beat("FALLING", "FALLING bắt lúc tín hiệu xuống", ["Ví dụ nút dùng chế độ này"], "Trên hình, FALLING là chế độ ngắt nút trong ví dụ của Espressif."),
            _beat("GỠ", "detachInterrupt gỡ ngắt", ["Gỡ theo số chân"], "Trên hình, detachInterrupt gỡ ngắt khỏi chân đã chọn."),
            _beat("NGUỒN", "Espressif GPIO", ["Bài dài: ESP32 bắt sự kiện nút bằng ngắt GPIO"], "Nguồn Espressif. Bài dài: ESP32 bắt sự kiện nút bằng ngắt GPIO."),
        ],
        "long_description": "\n".join([
            "ESP32 bắt sự kiện nút bằng attachInterrupt và chế độ FALLING.",
            "",
            "Nguồn:",
            "Espressif, Arduino-ESP32 GPIO:",
            GPIO,
        ]),
        "short_description": "\n".join([
            "ESP32 gắn ngắt FALLING cho nút nhấn bằng attachInterrupt.",
            "Nguồn: Espressif Arduino-ESP32 GPIO.",
            GPIO,
            "#Shorts #ESP32 #GPIO #IoT",
        ]),
    },
    {
        "id": "gioi-thieu",
        "source_label": "Nguồn: Espressif Arduino-ESP32",
        "sources": (START,),
        "must_cite": ("Espressif", "ESP32"),
        "long_must_cite": ("Arduino",),
        "long_title": "ESP32 là gì và Arduino ESP32 dùng để làm gì",
        "short_title": "ESP32 có Wi-Fi 2.4 GHz và Bluetooth",
        "long_beats": [
            _beat("ESP32", "ESP32 là chip Wi-Fi và Bluetooth", ["Một chip, băng 2.4 GHz"], "Tài liệu bắt đầu của Espressif ghi ESP32 là một SoC Wi-Fi và Bluetooth băng 2.4 GHz, do Espressif Systems thiết kế."),
            _beat("IOT", "Chip này làm cho thiết bị IoT", ["Di động", "Thiết bị đeo", "IoT"], "Tài liệu nói ESP32 được thiết kế cho điện tử di động, thiết bị đeo và ứng dụng Internet of Things."),
            _beat("TIẾT KIỆM", "Có nhiều chế độ nguồn", ["Clock gating", "Power scaling"], "Chip có các đặc điểm tiết kiệm năng lượng như clock gating, nhiều chế độ nguồn, và điều chỉnh công suất động."),
            _beat("THỨC", "Có thể ngủ rồi thức khi có điều kiện", ["Giảm thời gian chạy"], "Trong ví dụ nút cảm biến IoT công suất thấp, ESP32 thức theo chu kỳ và chỉ thức khi phát hiện điều kiện đã đặt. Chu kỳ làm việc thấp giúp giảm năng lượng tiêu thụ."),
            _beat("CÔNG SUẤT", "Công suất phát điều chỉnh được", ["Đổi giữa tầm phủ và điện năng"], "Công suất bộ khuếch đại phát điều chỉnh được, để cân giữa tầm liên lạc, tốc độ dữ liệu và mức tiêu thụ."),
            _beat("DẠNG", "Có dạng chip hoặc module", ["Hai cách đóng gói"], "Tài liệu ghi dòng ESP32 có dạng chip hoặc module."),
            _beat("CORE", "Arduino ESP32 do Espressif hỗ trợ", ["Cài bằng Boards Manager"], "Dự án Arduino ESP32 được Espressif Systems và cộng đồng hỗ trợ. Tài liệu khuyên cài bằng Boards Manager.", "Boards Manager"),
            _beat("CHIP", "Nhiều dòng chip được hỗ trợ ổn định", ["ESP32 đến ESP32-S31", "C2 và C61 cần ESP-IDF"], "Bảng hỗ trợ ổn định gồm ESP32, ESP32-C3, ESP32-C5, ESP32-C6, ESP32-H2, ESP32-P4, ESP32-S2, ESP32-S3 và ESP32-S31. ESP32-C2 và ESP32-C61 cũng được hỗ trợ, nhưng cần dùng Arduino như một thành phần ESP-IDF hoặc dựng lại thư viện tĩnh."),
            _beat("MÁY TÍNH", "Chạy trên Windows, Linux và macOS", ["IDE hỗ trợ: Arduino IDE"], "Tài liệu ghi Arduino ESP32 hỗ trợ ba hệ điều hành Windows, Linux và macOS. IDE được liệt kê trong tài liệu là Arduino IDE.", "Windows  Linux  macOS"),
            _beat("VÍ DỤ", "Cài xong có sẵn ví dụ cho ESP32", ["Menu Examples", "Thư mục từng thư viện"], "Sau khi cài, các ví dụ dành riêng cho ESP32 nằm trong menu Examples, hoặc trong thư mục của từng thư viện.", "Examples"),
            _beat("LƯU Ý", "Chỉ kiểm thử trên chip ESP32", ["Không bảo đảm chạy với ESP8266"], "Core này và các thư viện chỉ được kiểm thử trên các chip ESP32 trong danh sách. Tài liệu ghi không bảo đảm tương thích với ESP8266 hay các nền tảng không phải ESP32."),
            _beat("NGUỒN", "Làm theo tài liệu Espressif", ["Getting Started Arduino ESP32"], "Nguồn của video này là trang Getting Started của tài liệu Arduino ESP32 do Espressif công bố. Short cùng bài: ESP32 có Wi-Fi 2.4 GHz và Bluetooth. Đăng ký kênh để xem bài ESP32 tiếp theo."),
        ],
        "short_beats": [
            _beat("ESP32", "Một chip có Wi-Fi và Bluetooth", ["Băng 2.4 GHz"], "Trên hình, ESP32 có Wi-Fi và Bluetooth băng 2.4 GHz."),
            _beat("IOT", "Thiết kế cho thiết bị IoT", ["Cả thiết bị đeo"], "Trên hình, ứng dụng IoT gồm thiết bị di động và thiết bị đeo."),
            _beat("NGỦ", "Thức theo chu kỳ khi có điều kiện", ["Chỉ thức khi cần"], "Trên hình, chip thức theo chu kỳ và chỉ thức khi có điều kiện đã đặt."),
            _beat("CORE", "Lập trình bằng Arduino ESP32", ["Cài bằng Boards Manager"], "Trên hình, Boards Manager cài Arduino ESP32 để lập trình.", "Boards Manager"),
            _beat("NGUỒN", "Espressif Getting Started", ["Bài dài: ESP32 là gì và Arduino ESP32 dùng để làm gì"], "Nguồn Espressif. Bài dài: ESP32 là gì và Arduino ESP32 dùng để làm gì."),
        ],
        "long_description": "\n".join([
            "ESP32 là chip Wi-Fi và Bluetooth 2.4 GHz dùng cho IoT. Bài này đi theo tài liệu Arduino ESP32.",
            "",
            "Nguồn:",
            "Espressif, Arduino-ESP32 Getting Started:",
            START,
        ]),
        "short_description": "\n".join([
            "ESP32 có Wi-Fi 2.4 GHz và Bluetooth.",
            "Nguồn: Espressif Arduino-ESP32 Getting Started.",
            START,
            "#Shorts #ESP32 #IoT",
        ]),
    },
    {
        "id": "i2c",
        "source_label": "Nguồn: Espressif I2C",
        "sources": (I2C,),
        "must_cite": ("Espressif", "endTransmission"),
        "long_must_cite": ("Wire",),
        "long_title": "ESP32 đọc thiết bị trên bus I2C",
        "short_title": "ESP32 nối SDA và SCL cho bus I2C",
        "long_beats": [
            _beat("I2C", "I2C nối thiết bị bằng hai dây", ["SDA là dây dữ liệu", "SCL là dây clock"], "Tài liệu I2C của Espressif ghi I2C, còn gọi là TWI, là cách giao tiếp nối tiếp dùng trong khoảng cách ngắn. Hai dây đó là SDA, dây dữ liệu, và SCL, dây clock."),
            _beat("ĐỊA CHỈ", "Mỗi thiết bị có địa chỉ 7 bit", ["Tối đa 128 thiết bị trên bus"], "Nhiều thiết bị có thể nằm trên cùng hai dây. Mỗi thiết bị có một địa chỉ bảy bit riêng, tối đa một trăm hai mươi tám thiết bị."),
            _beat("KÉO LÊN", "SDA và SCL cần điện trở kéo lên", ["Giá trị xem datasheet của thiết bị"], "Tài liệu ghi dây SDA và SCL cần điện trở kéo lên. Giá trị điện trở và điện áp làm việc phải xem datasheet của thiết bị."),
            _beat("MASTER", "Master tạo clock và mở giao tiếp", ["Slave trả lời khi đúng địa chỉ"], "Ở chế độ master, ESP32 tạo tín hiệu clock và mở giao tiếp với thiết bị slave. Slave dùng clock của master và trả lời khi địa chỉ đích trùng địa chỉ của nó."),
            _beat("CHÂN", "Generic ESP32 mặc định GPIO21 và GPIO22", ["setPins gọi trước begin"], "Trên board Generic ESP32, chân mặc định là GPIO hai mươi mốt cho SDA và GPIO hai mươi hai cho SCL. setPins đổi chân và phải gọi trước begin.", "Wire.setPins(21, 22);"),
            _beat("GHI", "write chỉ đưa dữ liệu vào bộ đệm", ["endTransmission mới gửi tới slave"], "write không ghi thẳng tới thiết bị. Hàm này đưa dữ liệu vào bộ đệm. endTransmission mới gửi các byte trong bộ đệm tới slave.", "Wire.endTransmission(true);"),
            _beat("ĐỌC", "requestFrom hỏi số byte cần đọc", ["readBytes lấy dữ liệu đã nhận"], "requestFrom hỏi thiết bị theo địa chỉ và số byte. Hàm trả về số byte đã đọc. readBytes lấy các byte đó.", "Wire.requestFrom(0x55, 16);"),
            _beat("VÍ DỤ", "Ví dụ master dùng địa chỉ 0x55", ["Chờ 5000 ms", "Đọc 16 byte"], "Ví dụ WireMaster mở Wire bằng begin, chờ năm nghìn mili giây, gửi tới địa chỉ 0x55, rồi gọi requestFrom để đọc mười sáu byte."),
            _beat("SLAVE", "slaveWrite chỉ bắt buộc trên ESP32", ["Không gọi trong onRequest"], "slaveWrite chỉ bắt buộc trên ESP32. ESP32-S2 và ESP32-C3 không cần hàm này. Không gọi slaveWrite bên trong onRequest. Trong callback đó dùng Wire.write.", "Wire.slaveWrite(message, size);"),
            _beat("TIMEOUT", "Timeout mặc định là 50 ms", ["setTimeOut đổi thời gian chờ"], "setTimeOut đặt thời gian chờ của bus, đơn vị mili giây. Giá trị mặc định là năm mươi mili giây.", "Wire.setTimeOut(50);"),
            _beat("NGUỒN", "Làm theo tài liệu Espressif", ["I2C API của Arduino ESP32"], "Nguồn của video này là trang I2C trong tài liệu Arduino ESP32 của Espressif. Short cùng bài: ESP32 nối SDA và SCL cho bus I2C. Đăng ký kênh để xem bài ESP32 tiếp theo."),
        ],
        "short_beats": [
            _beat("I2C", "I2C dùng hai dây SDA và SCL", ["Khoảng cách ngắn"], "Trên hình, SDA và SCL là hai dây I2C nối thiết bị."),
            _beat("KÉO LÊN", "SDA và SCL cần điện trở kéo lên", ["Xem datasheet"], "Trên hình, điện trở kéo lên cần cho SDA và SCL. Giá trị xem datasheet."),
            _beat("CHÂN", "Generic ESP32 dùng chân 21 và 22", ["SDA rồi SCL"], "Trên hình, SDA ở GPIO21 và SCL ở GPIO22, mặc định của Generic ESP32."),
            _beat("GHI", "endTransmission mới gửi byte", ["write chỉ vào bộ đệm"], "Trên hình, write chỉ đưa byte vào bộ đệm. endTransmission mới gửi tới thiết bị."),
            _beat("NGUỒN", "Espressif I2C", ["Bài dài: ESP32 đọc thiết bị trên bus I2C"], "Nguồn Espressif. Bài dài: ESP32 đọc thiết bị trên bus I2C."),
        ],
        "long_description": "\n".join([
            "ESP32 đọc thiết bị trên bus I2C bằng Wire. write đưa dữ liệu vào bộ đệm, endTransmission mới gửi tới slave.",
            "Trên Generic ESP32, SDA mặc định là GPIO21 và SCL mặc định là GPIO22. SDA và SCL cần điện trở kéo lên.",
            "",
            "Nguồn:",
            "Espressif, Arduino-ESP32 I2C:",
            I2C,
        ]),
        "short_description": "\n".join([
            "ESP32 nối SDA và SCL cho bus I2C. write vào bộ đệm, endTransmission mới gửi.",
            "Nguồn: Espressif Arduino-ESP32 I2C.",
            I2C,
            "#Shorts #ESP32 #I2C #IoT",
        ]),
    },
]


# Hook, chữ thumbnail. Hook đã được chấm bằng ky_nang.score_hook.
# Thumbnail tối đa 3 chữ và không lặp chữ của tiêu đề.
PACKAGING = {
    "thingspeak": {
        "long_hook": "Vì sao ESP32 gửi số đo lên ThingSpeak mà máy chủ vẫn trả về 0?",
        "short_hook": "Nếu bạn gửi số đo ThingSpeak thất bại, máy chủ trả về 0. Vì sao?",
        "long_thumb": "MÃ 0",
        "short_thumb": "TRẢ VỀ 0",
    },
    "gpio": {
        "long_hook": "Bạn đọc nút ESP32 sai khi chưa đặt INPUT_PULLUP. Vì sao?",
        "short_hook": "Vì sao digitalRead nút ESP32 chưa trả đúng HIGH hoặc LOW?",
        "long_thumb": "MỨC SAI",
        "short_thumb": "MỨC 0",
    },
    "wifi-sta": {
        "long_hook": "Bạn gọi WiFi.begin rồi mà ESP32 vẫn chưa in địa chỉ IP. Vì sao?",
        "short_hook": "Vì sao ESP32 chưa in địa chỉ IP khi WiFi.status chưa là WL_CONNECTED?",
        "long_thumb": "CHỜ IP",
        "short_thumb": "ĐÃ NỐI",
    },
    "wifi-scan": {
        "long_hook": "Bạn quét Wi-Fi xong mà ESP32 vẫn chưa in ssid. Bỏ getNetworkInfo thì chưa đọc được tên mạng. Vì sao?",
        "short_hook": "Bạn quét Wi-Fi trên ESP32 rồi mà chưa lấy được ssid. Bỏ bước đọc thì chưa có tên mạng. Vì sao?",
        "long_thumb": "CHƯA ĐỌC",
        "short_thumb": "CÒN THIẾU",
    },
    "adc": {
        "long_hook": "Bạn gọi analogRead trên ESP32 mà chưa đổi sang millivolt. Bỏ analogReadMilliVolts thì chưa có millivolt. Vì sao?",
        "short_hook": "Bạn đọc ADC ESP32. Vì sao chưa ra millivolt nếu thiếu một hàm?",
        "long_thumb": "CHƯA ĐỔI",
        "short_thumb": "CÒN THÔ",
    },
    "ledc": {
        "long_hook": "Bạn chỉnh độ sáng LED trên ESP32. Vì sao chưa mờ dần nếu chưa gọi ledcFade?",
        "short_hook": "Vì sao LED ESP32 của bạn chưa mờ nếu chưa gọi ledcAttach?",
        "long_thumb": "ĐỘ SÁNG",
        "short_thumb": "TẦN SỐ",
    },
    "softap": {
        "long_hook": "Bạn phát Wi-Fi từ ESP32. Vì sao máy khác chưa vào được mạng khi chưa gọi softAP?",
        "short_hook": "Vì sao Wi-Fi ESP32 của bạn chưa phát nếu chưa gọi softAP?",
        "long_thumb": "CHƯA VÀO",
        "short_thumb": "CHƯA NỐI",
    },
    "interrupt": {
        "long_hook": "Bạn gắn nút vào ESP32. Lần nhấn bị mất nếu chưa gọi attachInterrupt. Vì sao?",
        "short_hook": "Vì sao GPIO ESP32 của bạn dễ mất lần nhấn nếu chưa gắn ngắt?",
        "long_thumb": "BỎ LỠ",
        "short_thumb": "BẮT XUỐNG",
    },
    "gioi-thieu": {
        "long_hook": "Bạn cầm board ESP32. Vì sao chưa lập trình được nếu chưa cài Arduino ESP32 bằng Boards Manager?",
        "short_hook": "Bạn làm IoT. Vì sao ESP32 chưa nối mạng nếu chưa dùng Wi-Fi?",
        "long_thumb": "CÀI CORE",
        "short_thumb": "SÓNG SẴN",
    },
    "i2c": {
        "long_hook": "Bạn nối thiết bị I2C vào ESP32. Vì sao byte chưa tới thiết bị nếu chưa gọi endTransmission?",
        "short_hook": "Bạn nối I2C ESP32. Vì sao chưa chạy nếu thiếu điện trở kéo lên?",
        "long_thumb": "CÒN ĐỆM",
        "short_thumb": "CẦN KÉO",
    },
}


def packaging(lesson_id: str) -> dict:
    if lesson_id not in PACKAGING:
        raise RuntimeError(f"Chưa có hook cho bài {lesson_id}.")
    return PACKAGING[lesson_id]


def published_titles() -> set[str]:
    if not PUBLISHED.exists():
        return set()
    data = json.loads(PUBLISHED.read_text(encoding="utf-8"))
    return set(data.get("titles") or [])


def mark_published(titles: list[str]) -> None:
    current = published_titles()
    current.update(titles)
    PUBLISHED.write_text(json.dumps({"titles": sorted(current)}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def next_lesson(lesson_id: str = "") -> dict:
    if lesson_id:
        for lesson in LESSONS:
            if lesson["id"] == lesson_id:
                return lesson
        raise RuntimeError(f"Không có bài {lesson_id}.")
    done = published_titles()
    for lesson in LESSONS:
        if lesson["long_title"] not in done and lesson["short_title"] not in done:
            return lesson
    raise RuntimeError("Hết bài chưa đăng trong kho.")


def lesson_by_id(lesson_id: str) -> dict:
    return next_lesson(lesson_id)
