"""Kho bài vi điều khiển và IoT tiếng Việt cho kênh Hiếu IoT.

Mỗi bài dài đi qua bốn phần: làm được gì, code thế nào, ứng dụng thực tế và
gợi ý đồ án. Mỗi nhịp lời khai báo cảnh riêng (xem canh.py).

Short không có kịch bản riêng. Nhịp nào của bài dài có `short` thì được rút
gọn thành một nhịp của Short, dùng lại đúng cảnh đó.

Dữ kiện kỹ thuật lấy từ trang nguồn ghi trong bài. Không bịa số đo.
Bài đã đăng nằm trong da-dang.json để lịch ngày sau không đăng lại.
Thứ tự đăng theo lộ trình xoay vòng nền tảng trong lo-trinh.json.
"""

from __future__ import annotations

import copy
import json
from pathlib import Path

import bai_nen_tang
import lo_trinh
import mo_rong

PUBLISHED = Path(__file__).resolve().parent / "da-dang.json"

DOCS = "https://docs.espressif.com/projects/arduino-esp32/en/latest/"


def doc(page: str) -> str:
    return f"{DOCS}{page}.html"


SECTIONS = {
    "mo-dau": "MỞ ĐẦU",
    "lam-duoc": "LÀM ĐƯỢC GÌ",
    "code": "CODE THẾ NÀO",
    "ung-dung": "ỨNG DỤNG THỰC TẾ",
    "do-an": "GỢI Ý ĐỒ ÁN",
    "ket": "TÓM TẮT",
}
CORE_SECTIONS = ("lam-duoc", "code", "ung-dung", "do-an")


def beat(section, title, spoken, scene, short="", keep=None, cues=None):
    """`keep` chọn bớt các bước của cảnh khi đưa sang Short.

    `cues` là các cụm từ trong lời Short để bật bước thứ hai trở đi.
    """
    return {"section": section, "kicker": SECTIONS[section], "title": title, "spoken": spoken,
            "scene": scene, "short": short, "keep": keep, "cues": cues}


def it(icon, label, note="", at="", color=""):
    return {"icon": icon, "label": label, "note": note, "at": at, "color": color}


def scene(kind, *items, **extra):
    return {"kind": kind, "items": list(items), **extra}


def st(demo, mode="", at="", hl=(), say="", **extra):
    return {"demo": demo, "mode": mode, "at": at, "hl": list(hl), "say": say, **extra}


def code(src, *steps, file="sketch.ino"):
    return {"kind": "code", "code": src.strip("\n").split("\n"), "steps": list(steps), "file": file}


def demo(*steps):
    return {"kind": "demo", "steps": list(steps)}


def outro(*items):
    return {"kind": "outro", "items": list(items)}


def lesson(id, label, sources, cite, long_title, short_title, summary, tags, pack, icon, beats,
           vendor="Espressif", board=("ESP32", "esp"), video_tags=()):
    links = "\n".join(f"{name if name.startswith('Zephyr, ') else vendor + ', ' + name}:\n{url}" for name, url in sources)
    note = "Hình trong video là mô phỏng minh họa. Các đồ án là gợi ý để bạn tự triển khai."
    return {
        "id": id,
        "source_label": label,
        "sources": tuple(url for _, url in sources),
        "must_cite": (vendor, cite),
        "board": board,
        "video_tags": list(video_tags),
        "long_title": long_title,
        "short_title": short_title,
        "long_beats": beats,
        "pack": pack,
        "icon": icon,
        "long_description": f"{summary}\n\nTrong video: làm được gì, cách viết code, ứng dụng thực tế và gợi ý đồ án.\n{note}\n\nNguồn:\n{links}",
        "short_description": f"Tóm tắt bài: {long_title}\n{summary}\n\nNguồn:\n{links}\n\n#Shorts {tags}",
    }


GIOI_THIEU = lesson(
    "gioi-thieu", "Nguồn: Espressif",
    [("Arduino-ESP32 Getting Started", doc("getting_started")), ("Arduino-ESP32 Installing", doc("installing")),
     ("Arduino-ESP32 Libraries", doc("libraries/index")), ("GPIO", doc("libraries/gpio")), ("ADC", doc("libraries/adc")),
     ("LEDC", doc("libraries/ledc")), ("Wi-Fi", doc("libraries/wifi")), ("ESP-NOW", doc("libraries/espnow")),
     ("ESP RainMaker", doc("libraries/rainmaker")), ("RMT", doc("libraries/rmt")), ("Touch", doc("libraries/touch")),
     ("Deep Sleep", doc("libraries/deepsleep")), ("ESP32", "https://www.espressif.com/en/products/socs/esp32")],
    "Arduino",
    "ESP32 là gì? Làm được gì, code ra sao và 4 đồ án hay",
    "Tóm tắt nhanh: ESP32 làm được gì và code ra sao",
    "ESP32 là vi điều khiển có sẵn Wi-Fi và Bluetooth. Tìm hiểu ESP32 làm được gì, cách lập trình bằng Arduino, ứng dụng trong đời sống và các đồ án nên thử.",
    "#ESP32 #Arduino #IoT",
    {"long_hook": "Bạn có biết bo mạch ESP32 nhỏ xíu này làm được những gì không?",
     "short_hook": "Bạn mới cầm ESP32 và chưa biết nó làm được gì?",
     "long_thumb": "NHỎ MÀ MẠNH", "short_thumb": "BẮT ĐẦU NGAY"},
    "wifi",
    [
        beat("mo-dau", "Bo mạch nhỏ, làm được nhiều việc",
             "Bật đèn bằng điện thoại, đo nhiệt độ phòng, gửi dữ liệu lên mạng, hay điều khiển cả một chiếc xe. Xem hết video, bạn sẽ biết cách bắt đầu.",
             scene("hub", it("bulb", "Bật đèn", "Qua điện thoại"), it("thermo", "Đo nhiệt độ", "Đọc cảm biến", "đo"),
                   it("cloud", "Gửi dữ liệu", "Lên Internet", "gửi"), it("car", "Điều khiển xe", "Không dây", "hay"))),
        beat("lam-duoc", "ESP32 là gì?",
             "ESP32 là một vi điều khiển do hãng Espressif thiết kế. Điểm ăn tiền là Wi-Fi và Bluetooth đã nằm sẵn trong chip. Nhờ vậy, mạch của bạn nối được với mạng và điện thoại mà không cần gắn thêm mô đun thu phát.",
             scene("hub", it("chip", "Vi điều khiển", "Chạy chương trình của bạn"), it("wifi", "Wi-Fi", "Băng tần 2.4 GHz", "Wi-Fi"),
                   it("bt", "Bluetooth", "Kết nối điện thoại", "Bluetooth", "blue"), it("phone", "Không cần thêm", "mô đun thu phát rời", "Nhờ")),
             short="ESP32 là vi điều khiển có sẵn Wi-Fi và Bluetooth, nên nối mạng được ngay.", keep=[0, 1, 2], cues=["Wi-Fi", "Bluetooth"]),
        beat("lam-duoc", "Đọc cảm biến và điều khiển thiết bị",
             "Với chân GPIO, ESP32 đọc được nút nhấn và bật tắt đèn. Khi bạn nhấn, chip nhận tín hiệu rồi cho đèn sáng. Bộ chuyển đổi tương tự sang số biến điện áp từ cảm biến thành con số để chương trình xử lý. Xung điều rộng bật tắt thật nhanh, xung càng rộng thì đèn càng sáng. Còn cảm ứng điện dung nhận ra ngón tay chạm vào.",
             demo(st("button", "loop", say="GPIO: đọc nút nhấn, bật tắt đèn", color="teal"),
                  st("adc", "", "Bộ", say="ADC: đổi điện áp thành số (minh họa)", color="amber"),
                  st("led", "dim", "Xung", say="PWM: xung càng rộng, đèn càng sáng", color="blue", state="Xung PWM"),
                  st("touch", "lamp", "Còn", say="Touch: nhận ra ngón tay chạm", color="pink")),
             short="Nó đọc được nút nhấn, đo tín hiệu cảm biến và chỉnh độ sáng đèn.", keep=[0, 1, 2], cues=["đo", "chỉnh"]),
        beat("lam-duoc", "Biết ngủ để tiết kiệm pin",
             "ESP32 còn biết ngủ. Với thiết bị chạy pin, chip có thể ngủ phần lớn thời gian, chỉ thức dậy theo chu kỳ hoặc khi có sự kiện, làm xong việc rồi ngủ tiếp. Cách này giúp giảm năng lượng tiêu thụ.",
             demo(st("sleep", say="Ngủ nhiều, thức ít để tiết kiệm pin", color="purple"))),
        beat("code", "Cài ESP32 vào Arduino",
             "Cách dễ để lập trình là dùng phần mềm Arduino. Mở phần cài đặt và dán đường dẫn gói ESP32. Tiếp theo, vào trình quản lý bo mạch và cài gói đó. Rồi chọn đúng loại bo mạch bạn đang dùng. Cuối cùng, cắm cáp USB và bấm nút nạp chương trình. Đường dẫn cài đặt nằm trong phần mô tả.",
             scene("steps", it("download", "Cài Arduino IDE", "Windows, Linux, macOS"),
                   it("link", "Dán đường dẫn gói", "Preferences > Additional Board Manager URLs", "Mở"),
                   it("chip", "Cài gói esp32", "Tools > Board > Boards Manager", "Tiếp"),
                   it("check", "Chọn bo mạch", "Tools > Board", "Rồi"),
                   it("usb", "Nạp chương trình", "Chọn cổng trong Tools > Port, bấm Upload", "Cuối"))),
        beat("code", "Chương trình đầu tiên: nháy đèn LED",
             "Một chương trình Arduino có hai phần. Phần cài đặt chỉ chạy một lần, ở đây ta đặt chân số 2, nơi nhiều bo gắn sẵn đèn, làm ngõ ra. Phần lặp chạy mãi. Ghi mức cao thì đèn sáng. Chờ nửa giây rồi ghi mức thấp thì đèn tắt. Cứ thế, đèn nhấp nháy liên tục.",
             code("""
void setup() {
  pinMode(2, OUTPUT);
}
void loop() {
  digitalWrite(2, HIGH);
  delay(500);
  digitalWrite(2, LOW);
  delay(500);
}""",
                  st("led", "setup", hl=[0, 1], say="setup() chạy một lần", color="blue"),
                  st("led", "on", "Ghi", [4, 5], "HIGH: đèn sáng"),
                  st("led", "off", "ghi mức thấp", [6, 7], "LOW: đèn tắt", color="blue"),
                  st("led", "blink", "Cứ", [3, 4, 5, 6, 7], "loop() lặp mãi", color="green")),
             short="Với Arduino, bạn cài đặt một lần, rồi cho đèn LED nháy liên tục.", keep=[0, 3], cues=["rồi"]),
        beat("code", "Thêm vài dòng là nối được Wi-Fi",
             "Muốn đưa mạch lên mạng, bạn nạp thư viện Wi-Fi. Sau đó gọi lệnh kết nối kèm tên mạng và mật khẩu của nhà bạn. Chương trình chờ tới khi kết nối thành công, rồi in ra địa chỉ mà mạng cấp cho mạch.",
             code("""
#include <WiFi.h>
void setup() {
  Serial.begin(115200);
  WiFi.begin("TenWiFi", "MatKhau");
  while (WiFi.status()
         != WL_CONNECTED) {
    delay(500);
  }
  Serial.println(WiFi.localIP());
}
void loop() {}""",
                  st("link", "wait", hl=[0], say="Nạp thư viện Wi-Fi", icon="router", label="Bộ phát Wi-Fi"),
                  st("link", "out", "Sau", [3], "Gửi tên mạng và mật khẩu", icon="router", label="Bộ phát Wi-Fi", tone="amber"),
                  st("link", "both", "Chương", [4, 5, 6, 7], "Chờ kết nối thành công", icon="router", label="Bộ phát Wi-Fi"),
                  st("link", "in", "rồi", [8], "Nhận địa chỉ IP từ mạng", icon="router", label="Bộ phát Wi-Fi", tone="green", color="green"))),
        beat("ung-dung", "ESP32 trong đời sống",
             "Trong đời sống, ESP32 hợp với nhiều thiết bị. Đó là công tắc và bóng đèn thông minh điều khiển qua điện thoại. Đó là cảm biến theo dõi nhiệt độ từ xa. Đó là thiết bị đeo và đồ điện tử di động. Hãng sản xuất cũng cho biết chip hoạt động ổn định trong môi trường công nghiệp.",
             scene("cards", it("home", "Nhà thông minh", "Công tắc, đèn"), it("thermo", "Giám sát từ xa", "Cảm biến nhiệt độ", "cảm"),
                   it("watch", "Thiết bị đeo", "Đồ điện tử di động", "thiết bị đeo"), it("factory", "Công nghiệp", "Từ -40°C đến 125°C", "Hãng")),
             short="Nó hợp với nhà thông minh, cảm biến từ xa và thiết bị đeo.", keep=[0, 1, 2], cues=["cảm", "thiết"]),
        beat("do-an", "Đồ án ESP32 đáng thử",
             "Nếu đang tìm đề tài, bạn thử bốn hướng này. Một là nhà thông minh, bật tắt đèn và quạt qua điện thoại. Hai là trạm đo nhiệt độ gửi số liệu lên mạng. Ba là xe điều khiển từ xa bằng hai bo mạch nói chuyện trực tiếp với nhau. Bốn là bộ điều khiển hồng ngoại cho tivi.",
             scene("cards", it("fan", "Nhà thông minh", "ESP RainMaker"), it("chart", "Trạm đo nhiệt độ", "ADC + Wi-Fi", "Hai"),
                   it("car", "Xe điều khiển", "ESP-NOW", "Ba"), it("remote", "Điều khiển tivi", "Hồng ngoại, RMT", "Bốn")),
             short="Để làm đồ án, hãy thử nhà thông minh, trạm đo nhiệt độ hoặc xe điều khiển.", keep=[0, 1, 2], cues=["trạm", "xe"]),
        beat("do-an", "Ví dụ: trạm đo nhiệt độ",
             "Lấy trạm đo nhiệt độ làm ví dụ. Cảm biến đưa ra điện áp thay đổi theo nhiệt độ. ESP32 đổi điện áp đó thành con số. Rồi qua Wi-Fi, con số được gửi lên mạng để bạn xem biểu đồ ở bất cứ đâu.",
             scene("flow", it("thermo", "Cảm biến", "Điện áp theo nhiệt độ"), it("chip", "ESP32", "Đổi thành số", "ESP32"),
                   it("cloud", "Internet", "Gửi qua Wi-Fi", "Rồi"), it("chart", "Biểu đồ", "Xem từ xa", "xem"),
                   note="Ý tưởng đồ án để bạn tự triển khai")),
        beat("do-an", "Lưu ý khi chọn mua",
             "Một lưu ý nhỏ trước khi mua. Họ ESP32 có nhiều dòng chip, và không phải dòng nào cũng có đủ mọi tính năng. Chẳng hạn, cảm ứng chạm không có trên một số dòng. Hãy xem bảng tính năng của đúng con chip bạn định dùng.",
             scene("compare", it("chip", "ESP32", "Có Wi-Fi, Bluetooth và cảm ứng chạm", color="green"),
                   it("chip", "ESP32-C3", "Có Wi-Fi và Bluetooth năng lượng thấp, không có cảm ứng chạm", "Chẳng", "amber"))),
        beat("ket", "Bắt đầu với ESP32 ngay",
             "Tóm lại, ESP32 gom vi điều khiển, Wi-Fi và Bluetooth vào một chip, và bạn lập trình được ngay bằng Arduino. Hãy bắt đầu từ bài nháy đèn. Đăng ký kênh để cùng làm những bài tiếp theo.",
             outro("Có sẵn Wi-Fi và Bluetooth", "Đọc cảm biến, điều khiển thiết bị", "Lập trình bằng Arduino", "Nhiều đồ án để thử")),
    ],
)

SOFTAP = lesson(
    "softap", "Nguồn: Espressif Wi-Fi",
    [("Arduino-ESP32 Wi-Fi API", doc("libraries/wifi"))],
    "softAP",
    "ESP32 tự phát Wi-Fi: điều khiển đèn không cần Internet",
    "ESP32 tự phát Wi-Fi để điều khiển bằng điện thoại",
    "Dùng WiFi.softAP để ESP32 tự phát mạng Wi-Fi và mở trang web bật tắt đèn ngay trên điện thoại, không cần bộ phát mạng.",
    "#ESP32 #WiFi #IoT",
    {"long_hook": "Nếu chỗ bạn không có Wi-Fi, làm sao điều khiển ESP32 bằng điện thoại?",
     "short_hook": "Bạn không có mạng, làm sao điều khiển ESP32 bằng điện thoại?",
     "long_thumb": "MẠNG RIÊNG ĐÂY", "short_thumb": "KHỎI INTERNET"},
    "phone",
    [
        beat("mo-dau", "Không có mạng vẫn điều khiển được",
             "Câu trả lời là để chính ESP32 phát ra một mạng Wi-Fi riêng. Điện thoại nối thẳng vào đó và bật tắt đèn.",
             demo(st("ap", "web", say="Điện thoại nối thẳng vào ESP32"))),
        beat("lam-duoc", "Hai cách dùng Wi-Fi trên ESP32",
             "Bình thường, ESP32 vào mạng của nhà bạn như một chiếc điện thoại. Đó là cách dùng khi cần ra Internet. Ngược lại, ở chế độ điểm phát, ESP32 tự tạo mạng và các thiết bị khác nối vào nó. Mạch còn chạy được một trang web ngay bên trong.",
             scene("compare", it("router", "Chế độ STA", "ESP32 vào mạng có sẵn để ra Internet", color="blue"),
                   it("wifi", "Chế độ Soft AP", "ESP32 tự phát mạng, thiết bị khác nối vào", "Ngược", "teal")),
             short="Thay vì vào mạng có sẵn, ESP32 tự tạo mạng Wi-Fi cho điện thoại nối vào.", cues=["ESP32"]),
        beat("lam-duoc", "Cách hoạt động",
             "Mọi thứ diễn ra qua ba chặng. ESP32 phát mạng. Điện thoại kết nối vào mạng đó rồi mở trình duyệt. Mỗi lần bạn bấm nút trên trang web, lệnh đi thẳng tới mạch và đèn đổi trạng thái.",
             scene("flow", it("wifi", "ESP32 phát mạng", "Tên mạng và mật khẩu riêng"), it("phone", "Điện thoại nối vào", "Mở trang web của mạch", "Điện"),
                   it("bulb", "Đèn phản hồi", "Lệnh đi thẳng tới mạch", "Mỗi"))),
        beat("code", "Bật điểm phát Wi-Fi",
             "Ta đi theo ví dụ mẫu của hãng. Sau khi nạp thư viện, gọi hàm tạo điểm phát với tên mạng và mật khẩu. Hàm trả về đúng nghĩa là mạng đã phát. Mặc định, mạng dùng kênh số 1 và nhận tối đa 4 thiết bị cùng lúc.",
             code("""
#include <WiFi.h>

const char* ssid = "yourAP";
const char* pass = "yourPassword";

void setup() {
  bool ok = WiFi.softAP(ssid, pass);
}""",
                  st("ap", "start", hl=[6], say="true: đã phát mạng yourAP", color="green"),
                  st("ap", "limit", "Mặc", [6], "Có thể đổi bằng tham số channel và max_connection"), file="WiFiAccessPoint.ino"),
             short="Chỉ cần một lệnh kèm tên mạng và mật khẩu là mạng đã phát.", keep=[0]),
        beat("code", "Lỗi mật khẩu quá ngắn",
             "Nếu mạng không hiện ra, hãy kiểm tra mật khẩu trước. Mật khẩu hợp lệ phải dài hơn 7 ký tự. Sai điều kiện này thì hàm trả về sai và mạng không được tạo. Muốn mạng mở thì bạn bỏ hẳn tham số mật khẩu.",
             code("""
// Mật khẩu phải hơn 7 ký tự
if (!WiFi.softAP(ssid, "1234")) {
  log_e("Soft AP failed");
}

// Mạng mở, không mật khẩu
WiFi.softAP(ssid);""",
                  st("ap", "fail", hl=[1, 2], say="Mật khẩu cần ít nhất 8 ký tự", color="red"),
                  st("ap", "start", "Muốn", [6], "Bỏ mật khẩu để tạo mạng mở", color="green", ssid="Mạng mở"))),
        beat("code", "Lấy địa chỉ của mạch",
             "Mạng phát rồi thì cần biết địa chỉ để truy cập. Hàm lấy địa chỉ điểm phát cho bạn con số đó. Trong ví dụ mẫu, địa chỉ là 192.168.4.1. Bạn gõ địa chỉ này vào trình duyệt của điện thoại.",
             code("""
IPAddress myIP = WiFi.softAPIP();

Serial.print("AP IP address: ");
Serial.println(myIP);""",
                  st("serial", hl=[0, 2, 3], say="In địa chỉ ra máy tính", out=["AP IP address: 192.168.4.1"]),
                  st("ap", "ip", "Bạn", [0], "Gõ địa chỉ vào trình duyệt"))),
        beat("code", "Bật tắt đèn từ trang web",
             "Tiếp theo, mở một máy chủ web ở cổng 80. Khi điện thoại gửi yêu cầu bật, mạch đưa chân đèn lên mức cao. Khi nhận yêu cầu tắt, mạch kéo chân đèn xuống mức thấp. Vậy là bạn đã có một công tắc không dây.",
             code("""
NetworkServer server(80);
server.begin();

if (currentLine.endsWith("GET /H"))
  digitalWrite(LED_BUILTIN, HIGH);
if (currentLine.endsWith("GET /L"))
  digitalWrite(LED_BUILTIN, LOW);""",
                  st("link", "wait", hl=[0, 1], say="Máy chủ web chờ yêu cầu ở cổng 80", color="blue", icon="globe", label="Cổng 80", tone="blue"),
                  st("ap", "web", "Khi", [3, 4, 5, 6], "/H bật đèn, /L tắt đèn", color="green")),
             short="Thêm một trang web nhỏ trên mạch, bạn bấm là đèn bật hoặc tắt.", keep=[1]),
        beat("code", "Đếm thiết bị và tắt điểm phát",
             "Còn hai hàm hữu ích nữa. Hàm thứ nhất cho biết đang có bao nhiêu thiết bị nối vào. Hàm thứ hai ngắt điểm phát khi bạn không cần nữa, chẳng hạn sau khi người dùng cài đặt xong.",
             code("""
int n = WiFi.softAPgetStationNum();
Serial.println(n);

WiFi.softAPdisconnect();""",
                  st("ap", "count", hl=[0, 1], say="Đếm số thiết bị đang nối", color="teal"),
                  st("ap", "stop", "Hàm thứ hai", [3], "Ngắt điểm phát", color="red"))),
        beat("ung-dung", "Dùng ở đâu trong thực tế?",
             "Cách này rất hợp ở những nơi thiếu mạng. Bạn có thể dùng nó để cài đặt thiết bị mới bằng điện thoại, điều khiển máy móc ngoài vườn hay công trường, hoặc xem thông số của một thiết bị đặt gần mà không phụ thuộc Internet.",
             scene("cards", it("gear", "Cài đặt thiết bị", "Qua trình duyệt"), it("plant", "Ngoài vườn", "Nơi thiếu sóng mạng", "điều"),
                   it("gauge", "Xem thông số", "Tại chỗ, không cần Internet", "hoặc")),
             short="Rất tiện để cài đặt thiết bị hoặc điều khiển ở nơi không có mạng.", keep=[0, 1], cues=["điều"]),
        beat("do-an", "Gợi ý đồ án",
             "Với đồ án, hãy thử xe điều khiển bằng điện thoại, bảng điều khiển đèn cho mô hình nhà, bộ hẹn giờ tưới cây chỉnh qua trình duyệt, hoặc màn hình xem nhiệt độ tại chỗ.",
             scene("cards", it("car", "Xe điều khiển", "Lái bằng điện thoại"), it("home", "Mô hình nhà", "Bật tắt từng phòng", "bảng"),
                   it("drop", "Hẹn giờ tưới cây", "Chỉnh trên web", "bộ"), it("thermo", "Xem nhiệt độ", "Ngay tại chỗ", "hoặc")),
             short="Đồ án gợi ý là xe điều khiển, mô hình nhà và hẹn giờ tưới cây.", keep=[0, 1, 2], cues=["mô", "hẹn"]),
        beat("do-an", "Ví dụ: xe điều khiển bằng điện thoại",
             "Riêng chiếc xe, bạn chỉ cần mở rộng ví dụ bật đèn. Thay hai lệnh bật tắt bằng bốn lệnh tiến, lùi, trái, phải. ESP32 nhận lệnh rồi điều khiển mạch công suất để quay động cơ.",
             scene("flow", it("phone", "Điện thoại", "Tiến, lùi, trái, phải"), it("chip", "ESP32", "Nhận lệnh qua Wi-Fi", "ESP32"),
                   it("bolt", "Mạch công suất", "Cấp dòng cho động cơ", "mạch"), it("car", "Xe chạy", "", "quay"),
                   note="Không nối động cơ thẳng vào chân ESP32")),
        beat("ket", "Tự phát Wi-Fi với ESP32",
             "Vậy là bạn đã biết biến ESP32 thành điểm phát Wi-Fi và điều khiển nó qua trình duyệt. Nhớ rằng khi cần ra Internet thì hãy dùng chế độ kết nối vào mạng có sẵn. Đăng ký kênh để xem bài tiếp theo.",
             outro("softAP tạo mạng Wi-Fi riêng", "Mật khẩu dài hơn 7 ký tự", "softAPIP cho địa chỉ truy cập", "Trang web điều khiển ngay trên mạch")),
    ],
)

INTERRUPT = lesson(
    "interrupt", "Nguồn: Espressif GPIO",
    [("Arduino-ESP32 GPIO", doc("libraries/gpio"))],
    "attachInterrupt",
    "Ngắt GPIO trên ESP32: phản ứng ngay khi nhấn nút",
    "Ngắt GPIO giúp ESP32 phản ứng ngay khi nhấn nút",
    "Dùng attachInterrupt và chế độ FALLING để ESP32 phản ứng ngay khi nút được nhấn, kể cả lúc chương trình đang bận.",
    "#ESP32 #GPIO #Arduino",
    {"long_hook": "Vì sao bạn nhấn nút mà ESP32 có lúc lại không nhận?",
     "short_hook": "Vì sao bạn nhấn nút mà ESP32 không nhận?",
     "long_thumb": "NHƯ CHUÔNG CỬA", "short_thumb": "NHƯ CHUÔNG CỬA"},
    "bolt",
    [
        beat("mo-dau", "Vì sao mạch bỏ lỡ lần nhấn?",
             "Nếu chương trình chỉ thỉnh thoảng mới đọc nút, một lần nhấn nhanh rơi vào giữa hai lần đọc sẽ bị bỏ qua. Ngắt sinh ra để xử lý chuyện này.",
             demo(st("irq", "poll", say="Đọc nút theo lượt dễ bỏ sót", color="red"))),
        beat("lam-duoc", "Ngắt hoạt động như chuông cửa",
             "Hãy hình dung bạn đang nấu ăn. Thay vì cứ vài phút lại ra cửa xem có ai không, bạn lắp chuông. Khi chuông reo, bạn tạm dừng, ra mở cửa rồi quay lại nấu tiếp. Trên ESP32, tín hiệu ở chân đổi mức thì một hàm riêng được gọi ngay.",
             scene("flow", it("gear", "Đang chạy", "Chương trình chính"), it("bell", "Có sự kiện", "Chân GPIO đổi mức", "Khi"),
                   it("bolt", "Gọi hàm ngắt", "Ghi nhận ngay", "tạm"), it("check", "Chạy tiếp", "Quay lại việc cũ", "quay")),
             short="Ngắt giống chuông cửa. Có sự kiện là ESP32 gọi ngay một hàm riêng.", keep=[1, 2], cues=["gọi"]),
        beat("code", "Chuẩn bị chân cho nút nhấn",
             "Trước hết, đặt chân số 18 làm ngõ vào có kéo lên. Bên trong chip có sẵn điện trở khoảng 45 ki lô ôm giữ chân ở mức cao. Khi bạn nhấn nút nối xuống đất, chân rơi xuống mức thấp.",
             code("""
#define BUTTON 18

void setup() {
  pinMode(BUTTON, INPUT_PULLUP);
}""",
                  st("irq", "pullup", hl=[3], say="Thả: HIGH. Nhấn: LOW"))),
        beat("code", "Gắn ngắt vào chân",
             "Giờ ta gắn ngắt. Lệnh này cần ba thứ: số chân, tên hàm sẽ chạy, và thời điểm kích hoạt. Ở đây ta chọn lúc tín hiệu đi xuống, tức là đúng khoảnh khắc nhấn nút. Từ giờ, mỗi lần nhấn đều được ghi nhận dù chương trình chính đang bận.",
             code("""
attachInterrupt(
    BUTTON,    // chân
    isr,       // hàm xử lý
    FALLING);  // thời điểm""",
                  st("irq", "attach", hl=[0, 1, 2, 3], say="Chân, hàm xử lý, thời điểm", color="teal"),
                  st("irq", "falling", "Ở", [3], "Bắt lúc tín hiệu đi xuống"),
                  st("irq", "attach", "Từ", [0, 1, 2, 3], "Ghi nhận cả khi đang bận", color="green")),
             short="Một lệnh gắn ngắt cho biết chân nào, hàm nào và bắt lúc nào.", keep=[0]),
        beat("code", "Chọn thời điểm kích hoạt",
             "Có ba lựa chọn hay dùng. Cạnh xuống bắt lúc tín hiệu từ cao xuống thấp. Cạnh lên bắt lúc từ thấp lên cao. Còn chế độ thay đổi thì bắt cả hai, nên mỗi lần nhấn và thả được đếm thành hai.",
             demo(st("irq", "falling", say="FALLING: từ cao xuống thấp"),
                  st("irq", "rising", "Cạnh lên", say="RISING: từ thấp lên cao", color="green"),
                  st("irq", "change", "Còn", say="CHANGE: cả hai chiều", color="pink"))),
        beat("code", "Hàm ngắt chỉ ghi nhận thật nhanh",
             "Hàm ngắt nên thật ngắn. Trong ví dụ của hãng, nó chỉ tăng biến đếm và bật một cờ báo. Việc in ra màn hình được để lại cho vòng lặp chính. Khi thấy cờ bật, vòng lặp in số lần nhấn rồi xóa cờ.",
             code("""
void ARDUINO_ISR_ATTR isr() {
  count++;
  pressed = true;
}
void loop() {
  if (pressed) {
    Serial.println(count);
    pressed = false;
  }
}""",
                  st("irq", "isr", hl=[0, 1, 2], say="Trong ngắt: đếm và bật cờ"),
                  st("irq", "handle", "Việc", [5, 6, 7], "Trong loop: in và xóa cờ", color="teal")),
             short="Hàm ngắt chỉ ghi nhận nhanh, phần việc còn lại để vòng lặp chính lo.", cues=["phần"]),
        beat("code", "Nhiều nút dùng chung một hàm",
             "Nếu có nhiều nút, bạn không cần viết mỗi nút một hàm. Phiên bản có tham số cho phép gửi kèm thông tin của từng nút vào chung một hàm xử lý. Nhìn tham số là biết nút nào vừa được nhấn.",
             code("""
void isr(void* arg);

attachInterruptArg(23, isr,
                   &nut1, FALLING);
attachInterruptArg(18, isr,
                   &nut2, FALLING);""",
                  st("irq", "arg", hl=[0, 2, 3, 4, 5], say="Tham số cho biết nút nào"))),
        beat("code", "Gỡ ngắt khi không cần",
             "Khi không muốn nhận sự kiện nữa, gọi lệnh gỡ ngắt kèm số chân. Ví dụ mẫu gỡ ngắt sau 10 giây. Từ lúc đó, nhấn nút cũng không gọi hàm ngắt nữa.",
             code("""
if (millis() > 10000) {
  detachInterrupt(BUTTON);
}""",
                  st("irq", "detach", hl=[1], say="Nhấn nút không còn gọi hàm ngắt", color="red"))),
        beat("ung-dung", "Ngắt trong thực tế",
             "Ngắt hợp với mọi việc cần phản ứng kịp thời: nút dừng trên máy, cảm biến báo mở cửa, đếm sản phẩm chạy qua băng chuyền, hay đếm xung từ cảm biến lưu lượng nước.",
             scene("cards", it("button", "Nút dừng máy", "Phản ứng kịp thời", color="red"), it("door", "Báo mở cửa", "Cảm biến cửa", "cảm"),
                   it("conveyor", "Đếm sản phẩm", "Trên băng chuyền", "đếm"), it("drop", "Đo lưu lượng", "Đếm xung nước", "hay")),
             short="Ngắt rất hợp cho nút dừng, báo mở cửa và đếm sản phẩm.", keep=[0, 1, 2], cues=["báo", "đếm"]),
        beat("do-an", "Gợi ý đồ án dùng ngắt",
             "Bốn đồ án bạn có thể làm là máy đếm người ra vào, đồng hồ đo tốc độ vòng quay, hệ thống báo động cửa, và đồng hồ bấm giờ thi đấu.",
             scene("cards", it("counter", "Đếm người", "Cảm biến ở lối vào"), it("gauge", "Đo vòng quay", "Đếm xung mỗi vòng", "đồng"),
                   it("lock", "Báo động cửa", "Hú còi khi cửa mở", "hệ"), it("clock", "Bấm giờ thi đấu", "Nút bấm giành quyền", "và")),
             short="Bạn có thể làm máy đếm người, đo vòng quay hoặc báo động cửa.", keep=[0, 1, 2], cues=["đo", "báo"]),
        beat("do-an", "Lưu ý: nút cơ bị dội",
             "Khi làm với nút cơ, một lần nhấn có thể tạo ra vài xung nhỏ do tiếp điểm rung. Cách xử lý quen thuộc là bỏ qua những lần kích hoạt đến quá sát nhau.",
             scene("flow", it("button", "Một lần nhấn", ""), it("pulse", "Nhiều xung nhỏ", "Do tiếp điểm rung", "vài", "red"),
                   it("clock", "Chống dội", "Bỏ qua xung quá sát", "Cách", "green"))),
        beat("ket", "Dùng ngắt đúng cách",
             "Ghi nhớ ba điều: gắn ngắt đúng chân và đúng cạnh, giữ hàm ngắt thật ngắn, và để việc nặng cho vòng lặp chính. Đăng ký kênh để xem bài tiếp theo.",
             outro("attachInterrupt gắn ngắt vào chân", "Chọn đúng cạnh kích hoạt", "Hàm ngắt thật ngắn", "Việc nặng để trong loop()")),
    ],
)

I2C = lesson(
    "i2c", "Nguồn: Espressif I2C",
    [("Arduino-ESP32 I2C", doc("libraries/i2c"))],
    "Wire",
    "I2C trên ESP32: 2 dây nối nhiều cảm biến và màn hình",
    "I2C: chỉ 2 dây để ESP32 nối nhiều thiết bị",
    "Tìm hiểu giao tiếp I2C trên ESP32 và cách gửi, đọc dữ liệu bằng thư viện Wire.",
    "#ESP32 #I2C #Arduino",
    {"long_hook": "Làm sao bạn nối nhiều cảm biến vào ESP32 mà không hết chân?",
     "short_hook": "Làm sao bạn nối nhiều thiết bị vào ESP32 chỉ với 2 dây?",
     "long_thumb": "GỌN GÀNG HƠN", "short_thumb": "ĐỠ RỐI MẠCH"},
    "link",
    [
        beat("mo-dau", "Hai dây cho cả loạt thiết bị",
             "Bí quyết là giao tiếp I2C. Màn hình, cảm biến và đồng hồ cùng dùng chung hai sợi dây.",
             scene("hub", it("screen", "Màn hình", "OLED"), it("thermo", "Cảm biến", "Nhiệt độ, độ ẩm", "cảm"),
                   it("clock", "Đồng hồ", "RTC", "đồng"), it("link", "Chỉ 2 dây", "Dùng chung", "hai"))),
        beat("lam-duoc", "I2C là gì?",
             "I2C là kiểu giao tiếp nối tiếp cho khoảng cách ngắn. Một dây mang dữ liệu, dây còn lại mang xung nhịp. Nó thường dùng để nối cảm biến, bộ nhớ, đồng hồ thời gian thực và màn hình nhỏ.",
             demo(st("i2c", "bus", say="SDA: dữ liệu. SCL: xung nhịp", color="teal")),
             short="I2C dùng một dây dữ liệu và một dây xung nhịp cho nhiều thiết bị."),
        beat("lam-duoc", "Mỗi thiết bị một địa chỉ",
             "Dùng chung dây thì làm sao gọi đúng người? Mỗi thiết bị có một địa chỉ 7 bit riêng. ESP32 đóng vai chủ, tạo xung nhịp và mở lời. Chỉ thiết bị trùng địa chỉ mới trả lời.",
             demo(st("i2c", "addr", say="Địa chỉ 7 bit, mỗi thiết bị một địa chỉ riêng")),
             short="Mỗi thiết bị có địa chỉ riêng, nên gọi ai thì người đó trả lời."),
        beat("lam-duoc", "Đừng quên điện trở kéo lên",
             "Cả hai dây đều cần điện trở kéo lên nguồn. Giá trị điện trở và điện áp hoạt động thì bạn tra trong tài liệu của thiết bị đang dùng.",
             demo(st("i2c", "pullup", say="Tra giá trị trong tài liệu thiết bị"))),
        beat("code", "Mở kết nối I2C",
             "Trong code, bạn nạp thư viện Wire rồi gọi lệnh khởi động. Trên bo ESP32 thông dụng, dây dữ liệu mặc định ở chân 21 và dây xung nhịp ở chân 22. Muốn đổi chân, hãy khai báo chân mới trước khi khởi động.",
             code("""
#include "Wire.h"

void setup() {
  // Wire.setPins(sda, scl);
  Wire.begin();
}""",
                  st("i2c", "begin", hl=[0, 4], say="Mặc định trên Generic ESP32", color="green"),
                  st("i2c", "begin", "Muốn", [3], "setPins phải gọi trước begin", pins="Đổi chân trước begin()"))),
        beat("code", "Gửi dữ liệu qua ba bước",
             "Gửi dữ liệu gồm ba bước. Bước một, chọn địa chỉ thiết bị nhận. Bước hai, ghi dữ liệu. Lúc này dữ liệu mới nằm trong bộ đệm. Bước ba, kết thúc lượt truyền thì dữ liệu mới thật sự được gửi đi.",
             code("""
Wire.beginTransmission(0x55);

Wire.write(x);

Wire.endTransmission();""",
                  st("i2c", "select", hl=[0], say="1. Chọn thiết bị"),
                  st("i2c", "write", "Bước hai", [2], "2. Ghi vào bộ đệm", color="blue"),
                  st("i2c", "send", "Bước ba", [4], "3. Gửi đi thật sự", color="green")),
             short="Để gửi, bạn chọn địa chỉ, ghi vào bộ đệm, rồi mới truyền đi.", cues=["ghi", "rồi"]),
        beat("code", "Đọc dữ liệu về",
             "Để đọc, bạn yêu cầu thiết bị gửi về một số byte, ở đây là 16. Hàm trả về số byte nhận được. Nếu có dữ liệu, ta chép chúng vào mảng để xử lý.",
             code("""
uint8_t n =
    Wire.requestFrom(0x55, 16);

if (n) {
  uint8_t buf[n];
  Wire.readBytes(buf, n);
}""",
                  st("i2c", "read", hl=[0, 1], say="Yêu cầu 16 byte", color="green"),
                  st("i2c", "read", "Nếu", [3, 4, 5], "Chép dữ liệu vào mảng", color="teal"))),
        beat("code", "Chỉnh tốc độ và đóng kết nối",
             "Bạn cũng chỉnh được tần số xung nhịp của đường truyền, và đổi thời gian chờ, mặc định là 50 mi li giây. Khi dùng xong, lệnh kết thúc sẽ đóng đường truyền và giải phóng tài nguyên.",
             code("""
Wire.setClock(freq);

Wire.setTimeOut(50);

Wire.end();""",
                  st("i2c", "begin", hl=[0], say="Đặt tần số xung nhịp", pins="Tần số bus: freq", color="blue"),
                  st("i2c", "begin", "và đổi", [2], "Thời gian chờ mặc định 50 ms", pins="Timeout = 50 ms"),
                  st("i2c", "end", "Khi", [4], "Muốn dùng lại phải gọi begin()", color="red"))),
        beat("ung-dung", "I2C có mặt ở đâu?",
             "Nhờ gọn dây, I2C xuất hiện trong rất nhiều mạch điện tử: cảm biến đo môi trường, đồng hồ giữ giờ, bộ nhớ lưu cấu hình và màn hình hiển thị nhỏ.",
             scene("cards", it("thermo", "Cảm biến", "Đo môi trường"), it("clock", "Đồng hồ RTC", "Giữ giờ", "đồng"),
                   it("memory", "Bộ nhớ EEPROM", "Lưu cấu hình", "bộ"), it("screen", "Màn hình OLED", "Hiển thị thông số", "và")),
             short="Nó có trong cảm biến, đồng hồ và màn hình nhỏ.", keep=[0, 1, 3], cues=["đồng", "màn"]),
        beat("do-an", "Gợi ý đồ án với I2C",
             "Bạn thử làm trạm thời tiết mini có màn hình, đồng hồ báo thức để bàn, máy ghi dữ liệu nhiệt độ, hoặc xe tự cân bằng dùng cảm biến góc nghiêng.",
             scene("cards", it("cloud", "Trạm thời tiết", "Cảm biến + OLED"), it("bell", "Đồng hồ báo thức", "RTC + OLED", "đồng"),
                   it("chart", "Máy ghi dữ liệu", "Cảm biến + bộ nhớ", "máy"), it("car", "Xe tự cân bằng", "Cảm biến góc nghiêng", "hoặc")),
             short="Hãy thử làm trạm thời tiết, đồng hồ báo thức hoặc máy ghi dữ liệu.", keep=[0, 1, 2], cues=["đồng", "máy"]),
        beat("do-an", "Ví dụ: đồng hồ để bàn",
             "Với chiếc đồng hồ để bàn, ESP32 hỏi giờ từ mô đun đồng hồ, rồi gửi giờ đó sang màn hình. Cả hai cùng nằm trên một cặp dây, chừa lại nhiều chân cho nút bấm và còi.",
             scene("flow", it("clock", "Mô đun RTC", "Cung cấp giờ"), it("chip", "ESP32", "Đọc rồi định dạng", "ESP32"),
                   it("screen", "Màn hình OLED", "Hiển thị giờ", "rồi"), note="Thường dùng thư viện có sẵn cho từng mô đun")),
        beat("ket", "Nắm chắc I2C",
             "Tóm lại, I2C cho nhiều thiết bị dùng chung hai dây nhờ địa chỉ riêng. Nhớ rằng lệnh ghi chỉ nạp bộ đệm, phải kết thúc lượt truyền thì dữ liệu mới đi. Đăng ký kênh để xem bài tiếp theo.",
             outro("Hai dây SDA và SCL", "Mỗi thiết bị một địa chỉ", "Cần điện trở kéo lên", "endTransmission mới gửi đi")),
    ],
)

TOUCH = lesson(
    "touch", "Nguồn: Espressif Touch",
    [("Arduino-ESP32 Touch", doc("libraries/touch")), ("Arduino-ESP32 Libraries", doc("libraries/index"))],
    "touchRead",
    "Cảm ứng chạm trên ESP32: làm nút bấm không cần nút",
    "Biến chân ESP32 thành nút cảm ứng chạm",
    "Dùng touchRead và ngắt cảm ứng có sẵn trên ESP32 để thay nút bấm cơ bằng miếng cảm ứng.",
    "#ESP32 #Arduino #IoT",
    {"long_hook": "Bạn có biết ESP32 nhận ra ngón tay chạm mà không cần mua nút bấm?",
     "short_hook": "Bạn có biết ESP32 cảm nhận được ngón tay mà không cần nút?",
     "long_thumb": "KHỎI MUA PHÍM", "short_thumb": "KHỎI MUA PHÍM"},
    "touch",
    [
        beat("mo-dau", "Chạm nhẹ là đèn sáng",
             "Chỉ cần một miếng dẫn điện nối vào chân cảm ứng, bạn đã có đầu vào cho công tắc chạm.",
             demo(st("touch", "lamp", say="Công tắc cảm ứng"))),
        beat("lam-duoc", "Cảm ứng điện dung hoạt động ra sao?",
             "Bên trong ESP32 có mạch liên tục nạp và xả điện trên chân cảm ứng, rồi đếm số chu kỳ trong một khoảng thời gian. Khi ngón tay chạm vào, điện dung tăng lên và con số đếm được thay đổi. Nhìn vào thay đổi đó là biết có người chạm.",
             scene("flow", it("wave", "Nạp và xả", "Liên tục trên chân"), it("counter", "Đếm chu kỳ", "Trong thời gian cố định", "rồi"),
                   it("touch", "Ngón tay chạm", "Điện dung tăng", "Khi"), it("check", "Nhận ra chạm", "Số đếm thay đổi", "Nhìn")),
             short="ESP32 đếm chu kỳ nạp xả trên chân. Ngón tay chạm vào làm con số đó đổi.", keep=[1, 2, 3], cues=["Ngón", "làm"]),
        beat("code", "Đọc giá trị cảm ứng",
             "Để đọc, gọi hàm đọc cảm ứng với tên chân. Ví dụ mẫu dùng chân T2, tức chân số 2 trên ESP32. Hãy in giá trị ra mỗi giây và quan sát. Trên ESP32 đời đầu, giá trị sẽ giảm khi bạn chạm.",
             code("""
void setup() {
  Serial.begin(115200);
}
void loop() {
  Serial.println(touchRead(T2));
  delay(1000);
}""",
                  st("touch", "read", hl=[4], say="T2 là GPIO 2 trên ESP32", color="teal")),
             short="Một lệnh đọc cho bạn giá trị cảm ứng. Trên ESP32, chạm vào thì số giảm."),
        beat("code", "Tự báo khi có người chạm",
             "Thay vì đọc liên tục, bạn gắn một hàm ngắt cho chân cảm ứng. Khi giá trị vượt ngưỡng, hàm này tự chạy và bật cờ báo. Đặt ngưỡng bằng 0 thì thư viện dùng mức mặc định. Vòng lặp chính thấy cờ là xử lý.",
             code("""
void gotTouch1() {
  touched = true;
}
// trong setup()
touchAttachInterrupt(T2,
                     gotTouch1, 0);
// trong loop()
if (touched) {
  touched = false;
  Serial.println("Touched");
}""",
                  st("link", "in", hl=[4, 5], say="Gắn hàm xử lý cho T2", icon="touch", label="Chân T2"),
                  st("touch", "flag", "Khi", [0, 1], "Vượt ngưỡng thì hàm tự chạy"),
                  st("touch", "irq", "Đặt", [5], "Ngưỡng 0: dùng mức mặc định", color="blue"),
                  st("serial", at="Vòng", hl=[7, 8, 9], say="loop() xử lý khi thấy cờ", out=["Touched"], color="green")),
             short="Gắn thêm ngắt, mạch sẽ tự báo mỗi khi có người chạm.", keep=[2]),
        beat("code", "Chạm để đánh thức và gỡ ngắt",
             "Chân cảm ứng còn đánh thức được ESP32 khỏi giấc ngủ sâu, rất hợp cho đồ chạy pin. Còn khi muốn tắt tính năng tự báo, bạn chỉ cần gỡ ngắt khỏi chân đó.",
             code("""
touchSleepWakeUpEnable(T2, nguong);
esp_deep_sleep_start();

touchDetachInterrupt(T2);""",
                  st("touch", "wake", hl=[0, 1], say="Chạm để đánh thức ESP32", color="purple"),
                  st("touch", "off", "Còn khi", [3], "Gỡ ngắt cảm ứng", color="red"))),
        beat("code", "Chú ý dòng chip",
             "Không phải chip nào trong họ ESP32 cũng có cảm ứng. Chiều thay đổi cũng khác nhau. ESP32 đời đầu báo chạm khi giá trị tụt dưới ngưỡng, còn hai dòng S2 và S3 báo khi giá trị vượt lên trên ngưỡng.",
             scene("compare", it("chip", "ESP32", "Báo chạm khi giá trị giảm dưới ngưỡng", color="teal"),
                   it("chip", "ESP32-S2 / S3", "Báo chạm khi giá trị tăng trên ngưỡng", "còn", "purple"))),
        beat("ung-dung", "Ứng dụng của nút cảm ứng",
             "Miếng cảm ứng thay được nút bấm cơ. Bạn có thể dùng nó cho công tắc đèn, bảng điều khiển đồ gia dụng, hoặc để đánh thức thiết bị chạy pin đang ngủ.",
             scene("cards", it("bulb", "Công tắc đèn", "Thay nút cơ"), it("home", "Đồ gia dụng", "Bảng điều khiển chạm", "bảng"),
                   it("battery", "Thiết bị chạy pin", "Chạm để đánh thức", "hoặc")),
             short="Nó thay được nút cơ trên công tắc đèn và đồ gia dụng.", keep=[0, 1], cues=["đồ"]),
        beat("do-an", "Gợi ý đồ án cảm ứng",
             "Bốn ý tưởng đồ án: đèn ngủ chạm để bật, đàn điện tử mini với mỗi phím là một chân cảm ứng, khóa cửa nhập mã bằng phím chạm, và chuông cửa cảm ứng.",
             scene("cards", it("moon", "Đèn ngủ", "Chạm để bật tắt"), it("music", "Đàn điện tử", "Mỗi phím một nốt", "đàn"),
                   it("lock", "Khóa mã số", "Nhập mã bằng chạm", "khóa"), it("bell", "Chuông cửa", "Không cần nút cơ", "và")),
             short="Thử làm đèn ngủ cảm ứng, đàn điện tử hoặc khóa mã số.", keep=[0, 1, 2], cues=["đàn", "khóa"]),
        beat("do-an", "Ví dụ: đàn điện tử mini",
             "Với cây đàn mini, mỗi phím chạm ứng với một nốt. ESP32 nhận ra phím nào được chạm rồi phát đúng tần số của nốt đó ra loa.",
             scene("flow", it("touch", "Phím chạm", "Mỗi phím một chân"), it("chip", "ESP32", "Chọn tần số nốt nhạc", "ESP32"),
                   it("speaker", "Loa", "Phát nốt nhạc", "phát"))),
        beat("ket", "Làm nút chạm với ESP32",
             "Vậy là bạn đã có nút cảm ứng mà chẳng cần thêm linh kiện phức tạp. Hãy đo thử giá trị thực tế trên mạch của mình trước khi chọn ngưỡng. Đăng ký kênh để xem bài tiếp theo.",
             outro("touchRead đọc giá trị", "Gắn ngắt để tự báo", "Chạm để đánh thức chip", "Kiểm tra dòng chip hỗ trợ")),
    ],
)

GIOI_THIEU["long_description"] += (
    "\n\nĐường dẫn gói ESP32 cho Arduino IDE:\nhttps://espressif.github.io/arduino-esp32/package_esp32_index.json"
    "\n\nCode nháy đèn (đổi chân 2 cho đúng bo của bạn):\n" + "\n".join(GIOI_THIEU["long_beats"][5]["scene"]["code"])
    + "\n\nCode kết nối Wi-Fi (thay TenWiFi và MatKhau):\n"
    + "\n".join(GIOI_THIEU["long_beats"][6]["scene"]["code"]).replace("<WiFi.h>", '"WiFi.h"')
)

LESSONS = [GIOI_THIEU, SOFTAP, INTERRUPT, I2C, TOUCH,
           *bai_nen_tang.build(beat, it, scene, st, code, demo, outro, lesson)]
mo_rong.apply(LESSONS, {"beat": beat, "it": it, "scene": scene, "st": st, "code": code, "demo": demo})
PACKAGING = {item["id"]: item["pack"] for item in LESSONS}


def short_from_long(item: dict) -> list[dict]:
    """Rút Short từ bài dài: cùng thứ tự, cùng cảnh, lời gọn hơn."""
    beats = item["long_beats"]
    out = [dict(beats[0], spoken="", origin=0, scene=copy.deepcopy(beats[0]["scene"]))]
    # Cảnh mở đầu của Short chỉ đọc hook nên các mục hiện lần lượt.
    for part in out[0]["scene"].get("steps") or out[0]["scene"].get("items") or []:
        part["at"] = ""
    for index, row in enumerate(beats):
        if not row.get("short"):
            continue
        sc = copy.deepcopy(row["scene"])
        if row.get("keep"):
            key = "steps" if "steps" in sc else "items"
            sc[key] = [sc[key][i] for i in row["keep"]]
        parts = (sc.get("steps") or sc.get("items") or [])[1:]
        for part in parts:
            part["at"] = ""
        for part, cue in zip(parts, row.get("cues") or []):
            part["at"] = cue
        if sc["kind"] == "code":
            # Short chỉ giữ những dòng code được nhắc tới để chữ đủ lớn.
            used = sorted({i for step in sc["steps"] for i in step["hl"]})
            if used:
                sc["code"] = [sc["code"][i] for i in used]
                pad = min(len(line) - len(line.lstrip()) for line in sc["code"])
                sc["code"] = [line[pad:] for line in sc["code"]]
                for step in sc["steps"]:
                    step["hl"] = [used.index(i) for i in step["hl"]]
        out.append(dict(row, spoken=row["short"], scene=sc, origin=index))
    out.append(beat("ket", "Xem trọn bài trên kênh", "Xem bản đầy đủ có code chi tiết trên kênh Hiếu IoT nhé.",
                    {"kind": "outro", "next": item["long_title"]}))
    out[-1]["kicker"] = "XEM TIẾP"
    out[-1]["origin"] = None
    return out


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
    for item in LESSONS:
        if item["long_title"] in titles:
            lo_trinh.record(item["id"])


def next_lesson(lesson_id: str = "") -> dict:
    if lesson_id:
        for item in LESSONS:
            if item["id"] == lesson_id:
                return item
        raise RuntimeError(f"Không có bài {lesson_id}.")
    done = published_titles()
    bad = lo_trinh.problems()
    if bad:
        raise RuntimeError("Lộ trình chưa hợp lệ: " + "; ".join(bad))
    ready = {item["id"]: item for item in LESSONS}
    for row in lo_trinh.upcoming():
        item = ready.get(row["id"])
        if item is None:
            # Không nhảy cóc sang bài khác để giữ đúng thứ tự xoay vòng.
            raise RuntimeError(f"Cần soạn bài kế tiếp trong lộ trình: {row['id']} ({row['ten']}).")
        if item["long_title"] not in done and item["short_title"] not in done:
            return item
    raise RuntimeError("Hết bài chưa đăng trong lộ trình.")


def lesson_by_id(lesson_id: str) -> dict:
    return next_lesson(lesson_id)
