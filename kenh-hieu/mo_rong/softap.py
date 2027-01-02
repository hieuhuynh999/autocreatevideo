"""Mở rộng bài ESP32 tự phát Wi-Fi. Bám ví dụ WiFiAccessPoint và trang Wi-Fi API."""

from mo_rong import S

LESSON = "softap"

SOURCES = [
    ("Espressif, Arduino-ESP32 Wi-Fi API",
     "https://docs.espressif.com/projects/arduino-esp32/en/latest/libraries/wifi.html"),
    ("Espressif, ví dụ WiFiAccessPoint",
     "https://github.com/espressif/arduino-esp32/blob/master/libraries/WiFi/examples/WiFiAccessPoint/WiFiAccessPoint.ino"),
]


def extend(x):
    x.after("Hai cách dùng Wi-Fi trên ESP32")
    x.show(
        "Khi nào chọn tự phát mạng?",
        "Nếu mạch cần gửi số liệu lên một trang web trên Internet, hãy cho ESP32 vào mạng nhà ở chế độ STA. "
        "| Nếu bạn chỉ đứng cạnh mạch và muốn bật tắt bằng điện thoại, chế độ tự phát mạng là đủ. Cách này cũng hợp lúc mới lắp thiết bị: điện thoại vào mạng của mạch để điền tên Wi-Fi nhà. Làm xong bước cài đặt, bạn có thể tắt điểm phát và cho mạch vào mạng nhà như bình thường. Như vậy điện thoại chỉ cần vào mạng riêng trong lúc cài đặt.",
        "compare",
        ("router", "Cần Internet", "Dùng chế độ STA để vào mạng nhà"),
        ("wifi", "Đứng cạnh mạch", "Tự phát mạng, điều khiển tại chỗ"),
    )
    x.demo(
        "Điện thoại nhìn thấy mạng riêng",
        "Sau khi mạng phát ra, điện thoại mở danh sách Wi-Fi sẽ thấy tên bạn đặt, ví dụ yourAP. "
        "| Người dùng chọn mạng đó và nhập mật khẩu. Mật khẩu phải dài hơn 7 ký tự nếu mạng có khóa. "
        "| Khi đã nối vào, điện thoại đang nói chuyện với ESP32. Mạng nhà vẫn có thể còn đó, nhưng máy vừa chọn mạng của mạch. "
        "| Lúc này bạn mở trình duyệt để vào trang điều khiển của chính mạch. Nếu danh sách Wi-Fi chưa thấy tên mạng, hãy chờ vài giây rồi quét lại.",
        S("ap", "Mạng yourAP hiện trên điện thoại", "start", color="teal", ssid="yourAP"),
        S("ap", "Nhập mật khẩu dài hơn 7 ký tự", "start", color="blue", ssid="yourAP"),
        S("link", "Điện thoại đã nối vào mạch", "both", color="green", icon="phone", label="Điện thoại"),
        S("ap", "Mở trình duyệt để điều khiển", "web", color="amber"),
    )

    x.after("Cách hoạt động")
    x.show(
        "Ba chặng, nhìn theo thứ tự",
        "Chặng một: ESP32 bật điểm phát và chờ máy khác nối vào. "
        "| Chặng hai: điện thoại kết nối, rồi trình duyệt gửi yêu cầu tới địa chỉ của mạch. "
        "| Chặng ba: chương trình đọc yêu cầu. Thấy lệnh bật thì đưa chân đèn lên mức cao, thấy lệnh tắt thì kéo xuống mức thấp. "
        "| Đèn đổi trạng thái ngay trên mạch. Không có máy chủ bên ngoài tham gia. Vì thế mất Internet không làm mất trang điều khiển, miễn điện thoại vẫn nối được vào mạch.",
        "flow",
        ("wifi", "Phát mạng", "Chờ điện thoại nối vào"),
        ("phone", "Gửi yêu cầu", "Trình duyệt tới mạch"),
        ("chip", "Đọc lệnh", "Bật hoặc tắt"),
        ("bulb", "Đèn đổi mức", "Không cần máy chủ ngoài"),
    )

    x.after("Bật điểm phát Wi-Fi")
    x.code(
        "Các tham số đứng sau tên mạng",
        "Hàm tạo điểm phát nhận tên mạng và mật khẩu. Hai tham số này là phần bạn hay đổi nhất. "
        "| Tham số tiếp theo là kênh sóng. Nếu bỏ trống, tài liệu ghi kênh mặc định là 1. "
        "| Tham số kế cho biết có giấu tên mạng hay không. Số 0 nghĩa là vẫn hiện tên. "
        "| Tham số sau nữa là số máy được nối cùng lúc. Mặc định là 4. Đừng đặt số này cao hơn nhu cầu thật. Các số này lấy từ chữ ký hàm trên trang Wi-Fi API của Arduino-ESP32.",
        """
WiFi.softAP(
  ssid, password,
  1, 0, 4);""",
        S("ap", "Tên mạng và mật khẩu", "start", ["ssid"], color="teal", ssid="tên và mật khẩu"),
        S("ap", "Kênh mặc định là 1", "limit", ["1, 0, 4"], color="blue", ssid="kênh 1"),
        S("ap", "Số 0: vẫn hiện tên mạng", "start", ["1, 0, 4"], color="green", ssid="hiện tên"),
        S("ap", "Tối đa 4 máy nếu giữ mặc định", "limit", ["4"], color="amber", ssid="tối đa 4"),
        file="WiFiAccessPoint.ino",
        part="Tham số và kiểm tra hàm",
    )
    x.code(
        "Luôn kiểm tra hàm có thành công",
        "Hàm trả về đúng khi điểm phát đã được tạo. Ví dụ mẫu kiểm tra giá trị này trước khi chạy tiếp. "
        "| Nếu hàm trả về sai, ví dụ ghi một dòng lỗi rồi đứng lại. Nhờ vậy bạn không tưởng mạng đã phát trong khi nó chưa lên. "
        "| Muốn mạng mở, bạn chỉ truyền tên mạng và bỏ mật khẩu. "
        "| Mạng mở thì ai ở gần cũng vào được. Chỉ dùng cách này khi bạn chấp nhận điều đó. Với đồ để trong nhà, nên giữ mật khẩu và kiểm tra giá trị hàm trả về.",
        """
if (!WiFi.softAP(ssid, password)) {
  log_e("Soft AP failed");
  while (1);
}

// Mạng mở, không mật khẩu
WiFi.softAP(ssid);""",
        S("ap", "true: điểm phát đã tạo", "start", ["if (!WiFi.softAP"], color="green", ssid="đã tạo"),
        S("ap", "false: dừng lại, không chạy tiếp", "fail", ["while (1)"], color="red", ssid="tạo thất bại"),
        S("ap", "Chỉ truyền tên để mở mạng", "ip", ["WiFi.softAP(ssid);"], color="blue", ssid="mạng mở"),
        S("ap", "Mạng mở thì ai gần cũng vào", "web", ["// Mạng mở"], color="amber", ssid="ai gần cũng vào"),
        file="WiFiAccessPoint.ino",
    )

    x.after("Lấy địa chỉ của mạch")
    x.code(
        "In địa chỉ ra cửa sổ theo dõi",
        "Ví dụ mẫu mở cổng nối tiếp ở tốc độ 115200 trước khi tạo mạng. "
        "| Sau khi điểm phát lên, hàm lấy địa chỉ trả về địa chỉ của chính mạch. "
        "| Chương trình in dòng địa chỉ điểm phát, rồi in con số đó. "
        "| Trong hướng dẫn của ví dụ, địa chỉ dùng để mở trang là 192.168.4.1. Hãy lấy đúng số mà mạch vừa in, đừng đoán. Nếu bạn đổi địa chỉ bằng hàm cấu hình, trang tài liệu yêu cầu mặt nạ mạng nằm trong khoảng từ /24 đến /28.",
        """
Serial.begin(115200);
IPAddress ip = WiFi.softAPIP();
Serial.print("AP IP address: ");
Serial.println(ip);""",
        S("serial", "Mở cổng nối tiếp 115200", ["Serial.begin"], out=["115200"], head="Serial 115200"),
        S("ap", "Lấy địa chỉ của điểm phát", "ip", ["softAPIP"], ssid="lấy địa chỉ"),
        S("serial", "In địa chỉ ra máy tính", ["Serial.println"], out=["AP IP address:", "192.168.4.1"], head="Địa chỉ AP"),
        S("ap", "Dùng đúng số mạch vừa in", "ip", ["Serial.println"], ssid="số vừa in"),
        file="WiFiAccessPoint.ino",
    )
    x.show(
        "Mở đúng đường dẫn trên điện thoại",
        "Ví dụ mẫu bảo bạn nối vào điểm phát có tên yourAP. Tên trong hướng dẫn viết yourAp, còn trong code là yourAP. Hãy nhìn đúng tên bạn đã nạp. "
        "| Sau đó mở trình duyệt và vào địa chỉ 192.168.4.1, thêm đuôi /H để bật đèn. "
        "| Thêm đuôi /L để tắt đèn. "
        "| Nếu trang không mở, kiểm tra điện thoại đã vào đúng mạng của mạch và địa chỉ không bị gõ thiếu số. Tên mạng phân biệt chữ hoa và chữ thường, nên yourAP và yourAp không phải một.",
        "steps",
        ("wifi", "Vào mạng của mạch", "Đúng tên đã nạp"),
        ("bulb", "Mở /H", "192.168.4.1/H để bật"),
        ("bulb", "Mở /L", "192.168.4.1/L để tắt"),
        ("warn", "Trang không mở", "Xem lại mạng và địa chỉ"),
    )

    x.after("Bật tắt đèn từ trang web")
    x.code(
        "Máy chủ chờ điện thoại ở cổng 80",
        "Ví dụ tạo máy chủ ở cổng 80, rồi gọi lệnh bắt đầu lắng nghe sau khi đã có địa chỉ. "
        "| Trong vòng lặp, mạch nhận một máy khách nếu có điện thoại vừa gửi yêu cầu. "
        "| Khi máy khách còn kết nối và còn dữ liệu, chương trình đọc từng ký tự. "
        "| Đọc xong một yêu cầu, mạch trả về trang có hai dòng chữ để bật và tắt đèn. Hai dòng đó là liên kết, người dùng bấm vào thì trình duyệt gửi đúng đường dẫn.",
        """
NetworkServer server(80);
server.begin();
NetworkClient client =
  server.accept();
if (client) {
  // đọc yêu cầu
}""",
        S("link", "Máy chủ ở cổng 80", "wait", ["server.begin"], color="blue", icon="globe", label="Máy chủ cổng 80"),
        S("ap", "Nhận điện thoại vừa gửi yêu cầu", "web", ["server.accept"], color="teal", ssid="nhận yêu cầu"),
        S("serial", "Đọc từng ký tự của yêu cầu", ["if (client)"], out=["New Client."], head="Máy khách mới"),
        S("ap", "Trả về trang bật tắt đèn", "web", ["// đọc yêu cầu"], color="green", ssid="trả trang"),
        file="WiFiAccessPoint.ino",
        part="Máy chủ web và đèn",
    )
    x.code(
        "Hai đường dẫn đổi trạng thái đèn",
        "Trong lúc đọc, nếu dòng hiện tại kết thúc bằng GET /H thì ví dụ đưa chân đèn lên mức cao. "
        "| Nếu dòng kết thúc bằng GET /L thì ví dụ kéo chân đèn xuống mức thấp. "
        "| Trước đó, phần cài đặt đã đặt chân đèn làm ngõ ra. Trên nhiều bo, nếu chưa có sẵn, ví dụ tạm dùng chân 2. "
        "| Hãy xem đúng bo của bạn. Chân đèn có sẵn không giống nhau trên mọi mạch ESP32. Nếu đèn không sáng, hãy đối chiếu chân bạn nối với chân mà chương trình đang ghi.",
        """
if (line.endsWith("GET /H"))
  digitalWrite(LED_BUILTIN, HIGH);
if (line.endsWith("GET /L"))
  digitalWrite(LED_BUILTIN, LOW);""",
        S("ap", "GET /H đưa đèn lên mức cao", "web", ["GET /H"], color="green", ssid="GET /H"),
        S("led", "GET /L kéo đèn xuống mức thấp", "off", ["GET /L"], color="blue", state="GET /L"),
        S("led", "Chân đèn đã là ngõ ra", "setup", ["digitalWrite"], color="teal", state="ngõ ra đèn"),
        S("led", "Xem đúng chân của bo đang dùng", "setup", color="amber", state="LED_BUILTIN"),
        file="WiFiAccessPoint.ino",
    )

    x.after("Đếm thiết bị và tắt điểm phát")
    x.demo(
        "Biết còn bao nhiêu máy đang nối",
        "Hàm đếm máy khách trả về số thiết bị đang nối vào điểm phát. "
        "| Bạn có thể in số này ra cửa sổ theo dõi sau mỗi lần có người vào hoặc ra. "
        "| Nếu số máy đã bằng giới hạn, máy mới sẽ không vào được. Khi đó hãy ngắt bớt máy không dùng, hoặc tăng giới hạn trong lúc tạo mạng. "
        "| Con số trên mô phỏng chỉ để minh họa, không phải số đo từ một mạch thật. Hàm chỉ trả về số máy đang nối, không trả về tên từng máy.",
        S("ap", "Đếm số máy đang nối", "count", color="teal", ssid="đếm máy"),
        S("serial", "In số máy ra máy tính", color="blue", out=["Số máy: 2"], head="Số máy nối"),
        S("ap", "Đủ giới hạn thì máy mới không vào", "limit", color="amber", ssid="đủ giới hạn"),
        S("ap", "Số trên mô phỏng chỉ để minh họa", "count", color="purple", ssid="minh họa"),
    )
    x.code(
        "Tắt điểm phát khi đã dùng xong",
        "Hàm ngắt điểm phát dùng khi bạn không cần mạng riêng nữa. "
        "| Tham số mặc định là sai, nghĩa là chỉ ngắt điểm phát. "
        "| Nếu truyền đúng, tài liệu ghi Wi-Fi sẽ được tắt luôn. "
        "| Một cách dùng thực tế là bật điểm phát lúc cài đặt, rồi tắt đi sau khi mạch đã vào được mạng nhà. Trước khi tắt, hãy chắc điện thoại không còn cần trang cài đặt nữa.",
        """
WiFi.softAPdisconnect();

WiFi.softAPdisconnect(true);""",
        S("ap", "Ngắt điểm phát, Wi-Fi vẫn còn", "stop", ["softAPdisconnect();"], color="amber", ssid="ngắt AP"),
        S("ap", "Mặc định chỉ ngắt điểm phát", "stop", ["softAPdisconnect();"], color="blue", ssid="mặc định"),
        S("ap", "true: tắt luôn phần Wi-Fi", "stop", ["true"], color="red", ssid="tắt Wi-Fi"),
        S("link", "Cài xong thì vào mạng nhà", "out", ["true"], color="green", icon="router", label="Mạng nhà"),
        file="WiFiAccessPoint.ino",
    )

    x.after("Dùng ở đâu trong thực tế?")
    x.show(
        "Ba việc làm được khi đứng cạnh mạch",
        "Việc thứ nhất là cài đặt: điện thoại vào mạng của thiết bị mới để điền thông tin, không cần màn hình gắn trên máy. "
        "| Việc thứ hai là điều khiển tại chỗ, như bật máy bơm ngoài vườn khi quanh đó không có bộ phát Wi-Fi. "
        "| Việc thứ ba là xem thông số. Mạch đọc cảm biến rồi hiện số lên trang web, bạn đứng cạnh và mở trình duyệt. "
        "| Cả ba việc đều giả định bạn ở gần mạch. Ra xa quá thì sóng không tới. Đây là điều khiển tại chỗ, không thay cho việc đưa số liệu lên Internet.",
        "cards",
        ("gear", "Cài đặt thiết bị", "Điền thông tin bằng điện thoại"),
        ("drop", "Điều khiển tại chỗ", "Ví dụ máy bơm ngoài vườn"),
        ("gauge", "Xem thông số", "Mở trang web của mạch"),
        ("warn", "Phải ở gần", "Ra xa thì sóng không tới"),
    )

    x.after("Gợi ý đồ án")
    x.show(
        "Đồ án: bảng đèn cho mô hình nhà",
        "Mỗi phòng trên mô hình có một đèn. Trang web hiện một nút cho từng phòng. "
        "| Khi bạn bấm nút phòng khách, điện thoại gửi một đường dẫn riêng, giống cách ví dụ mẫu dùng /H và /L. "
        "| ESP32 đọc đường dẫn rồi bật hoặc tắt đúng chân của phòng đó. "
        "| Hãy thử một phòng trước. Chạy ổn rồi mới thêm phòng thứ hai. Mỗi đường dẫn nên khác nhau rõ, để chương trình không bật nhầm phòng.",
        "steps",
        ("home", "Mỗi phòng một đèn", "Mỗi đèn một chân"),
        ("phone", "Mỗi nút một đường dẫn", "Giống /H và /L"),
        ("chip", "ESP32 đọc đường dẫn", "Bật đúng chân"),
        ("check", "Làm từng phòng", "Ổn rồi mới thêm"),
    )
    x.show(
        "Đồ án: hẹn giờ tưới trên trình duyệt",
        "Trang web cho bạn nhập số phút muốn tưới. ESP32 nhận số đó và giữ lại. "
        "| Hết thời gian đã hẹn, mạch tắt máy bơm. Máy bơm phải đi qua rơ le hoặc mạch công suất, không nối thẳng vào chân ESP32. "
        "| Bạn vẫn đứng gần mạch vì điện thoại đang dùng mạng do chính mạch phát ra. "
        "| Đây là gợi ý đồ án. Hãy thử với đèn trước, rồi mới gắn máy bơm. Số phút trên trang chỉ là giá trị bạn nhập, không phải số đo độ ẩm.",
        "flow",
        ("phone", "Nhập số phút", "Trên trang của mạch"),
        ("chip", "ESP32 giữ số phút", "Đếm thời gian"),
        ("bolt", "Rơ le", "Đóng ngắt máy bơm"),
        ("drop", "Hết giờ thì tắt", "Thử bằng đèn trước"),
        note="Không nối máy bơm thẳng vào chân ESP32",
    )
    x.show(
        "Đồ án: xem nhiệt độ ngay tại chỗ",
        "Mạch đọc cảm biến nhiệt độ và đổi ra độ C theo công thức của cảm biến đó. "
        "| Trang web hiện số mới mỗi khi điện thoại tải lại hoặc tự hỏi lại. "
        "| Vì điện thoại đang ở trong mạng của ESP32, bạn xem được số đo mà không cần Internet. "
        "| Hãy in số đo ra cửa sổ theo dõi trước, để biết cảm biến đã đọc được, rồi mới đưa số lên trang. Nếu cảm biến chưa nối đúng, trang sẽ hiện một số vô nghĩa dù mạng vẫn chạy.",
        "steps",
        ("thermo", "Đọc cảm biến", "Đổi ra độ C"),
        ("globe", "Hiện trên trang web", "Điện thoại mở trang"),
        ("wifi", "Không cần Internet", "Đang ở mạng của mạch"),
        ("screen", "In thử trước", "Cửa sổ theo dõi"),
    )
    x.show(
        "Sửa lỗi trước khi đổi code",
        "Mạng không hiện ra thì kiểm tra mật khẩu đã dài hơn 7 ký tự và hàm tạo mạng có trả về đúng hay chưa. "
        "| Vào được mạng nhưng trang không mở thì xem điện thoại có đang ở đúng địa chỉ 192.168.4.1 hay không. "
        "| Trang mở mà đèn không đổi thì kiểm tra chân đèn và hai đường dẫn /H, /L. "
        "| Máy thứ năm không vào được thì nhớ giới hạn mặc định là 4 máy. Sửa đúng chỗ lỗi rồi thử lại, đừng đổi nhiều thứ cùng lúc.",
        "steps",
        ("warn", "Mạng không hiện", "Mật khẩu và giá trị trả về"),
        ("phone", "Trang không mở", "Đúng mạng, đúng địa chỉ"),
        ("bulb", "Đèn không đổi", "Chân đèn và /H, /L"),
        ("wifi", "Máy mới không vào", "Mặc định tối đa 4 máy"),
    )
