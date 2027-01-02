"""Mở rộng bài nRF52840. Số liệu lấy từ trang sản phẩm Nordic và tài liệu Zephyr."""

from mo_rong import S

LESSON = "nrf52"

SOURCES = [
    ("Nordic, nRF52840", "https://www.nordicsemi.com/Products/nRF52840"),
    ("Nordic, nRF Connect SDK", "https://www.nordicsemi.com/Products/Development-software/nRF-Connect-SDK"),
    ("Zephyr, Blinky", "https://docs.zephyrproject.org/latest/samples/basic/blinky/README.html"),
    ("Zephyr, Button", "https://docs.zephyrproject.org/latest/samples/basic/button/README.html"),
    ("Zephyr, Beacon", "https://docs.zephyrproject.org/latest/samples/bluetooth/beacon/README.html"),
    ("Zephyr, nRF52840 DK", "https://docs.zephyrproject.org/latest/boards/nordic/nrf52840dk/doc/index.html"),
]


def extend(x):
    x.after("nRF52 là gì?")
    x.show(
        "Bộ não và bộ nhớ của chip",
        "Theo trang sản phẩm của Nordic, nRF52840 là thành viên tiên tiến nhất của họ nRF52. "
        "Bên trong là bộ xử lý Arm Cortex M4 có đơn vị dấu phẩy động, chạy ở 64 mê ga héc. "
        "| Bộ nhớ chương trình rộng 1 mê ga bai, đủ chỗ cho ngăn xếp không dây và ứng dụng. "
        "| Bộ nhớ tạm là 256 ki lô bai, dùng khi chương trình đang chạy. "
        "| Hai con số này là lý do chip kham được nhiều giao thức cùng lúc. Khi viết ứng dụng, bạn vẫn nên xem bộ nhớ còn lại sau khi bật ngăn xếp không dây.",
        "hub",
        ("chip", "Cortex-M4F", "64 MHz"),
        ("book", "Flash 1 MB", "Chương trình và ngăn xếp"),
        ("memory", "RAM 256 KB", "Biến đang dùng"),
        ("gear", "Đa giao thức", "Chạy song song"),
    )
    x.show(
        "Những khối ngoại vi hay dùng",
        "Ngoài phần không dây, chip còn có bộ chuyển đổi tương tự 12 bit để đọc cảm biến. "
        "| Có khối tạo xung để chỉnh độ sáng đèn hoặc điều khiển thiết bị. "
        "| Cổng USB tốc độ đầy đủ vừa truyền dữ liệu, vừa cấp nguồn. "
        "| Thẻ NFC loại A giúp ghép đôi bằng cách chạm gần, không cần gõ mật khẩu dài. Đây là các khối có trên trang thông số, chưa phải toàn bộ danh sách ngoại vi.",
        "cards",
        ("gauge", "ADC 12 bit", "Đọc cảm biến"),
        ("pulse", "PWM", "Chỉnh độ sáng"),
        ("usb", "USB", "Dữ liệu và nguồn"),
        ("key", "NFC-A", "Chạm để ghép đôi"),
    )
    x.show(
        "Nguồn nuôi và số chân",
        "Chip nhận nguồn từ 1,7 đến 5,5 vôn, nên dùng được với pin hoặc nguồn USB. Bản đóng gói lớn có 48 chân vào ra. Dải nhiệt độ làm việc theo trang sản phẩm là từ âm 40 đến 85 độ C. "
        "| Chip không có Wi-Fi. Việc lên mạng cần một thiết bị trung chuyển hoặc một chip khác.",
        "compare",
        ("battery", "Nguồn 1,7–5,5 V", "48 chân vào ra, làm việc từ -40 đến 85 °C"),
        ("wifi", "Không có Wi-Fi", "Cần trạm trung chuyển nếu phải tự lên mạng"),
    )

    x.after("Nhiều kiểu kết nối trong một chip")
    x.show(
        "Mỗi kiểu kết nối làm một việc",
        "Bluetooth năng lượng thấp là cách nói chuyện với điện thoại. Tốc độ có mức 1 mê ga bit, 2 mê ga bit và chế độ tầm xa. "
        "| Bluetooth Mesh dùng khi nhiều thiết bị trong nhà cần chuyển tin cho nhau. "
        "| Thread và Zigbee cũng chạy trên cùng băng 2,4 ghi ga héc, hợp mạng nhà thông minh. "
        "| Chip còn hỗ trợ Matter, ANT và ngăn xếp riêng ở băng 2,4 ghi ga héc. Bảng so sánh của Nordic đánh dấu nRF52840 có Thread, Zigbee, Bluetooth Mesh và Matter.",
        "cards",
        ("phone", "Bluetooth LE", "1 Mbps, 2 Mbps, tầm xa"),
        ("home", "Bluetooth Mesh", "Nhiều thiết bị chuyển tin"),
        ("link", "Thread và Zigbee", "Mạng nhà thông minh"),
        ("gear", "Matter và ANT", "Cùng băng 2,4 GHz"),
    )
    x.demo(
        "Phát tin khác với giữ kết nối",
        "Khi chỉ cần báo có mặt, chip phát một gói tin ngắn rồi thôi. Điện thoại đi ngang sẽ nghe thấy, không cần ghép đôi. "
        "| Khi cần trao đổi hai chiều, điện thoại mở một kết nối và hai bên gửi nhận dữ liệu. Cách này tốn điện hơn vì hai máy phải thức cùng lúc. "
        "| Vì thế thiết bị chạy pin thường phát tin ngắn trước, rồi mới kết nối khi người dùng thật sự mở ứng dụng. Bạn chọn kiểu nào tùy việc cần báo có mặt hay cần trao đổi dữ liệu.",
        S("beacon", "Phát tin ngắn, không cần kết nối", color="blue", msg="beacon"),
        S("link", "Kết nối hai chiều với điện thoại", "both", color="green", icon="phone", label="Điện thoại"),
        S("sleep", "Chỉ kết nối khi người dùng mở ứng dụng", color="purple", wake="bt"),
    )

    x.after("Bí quyết để pin bền")
    x.demo(
        "Một vòng thức và ngủ",
        "Hãy hình dung một cảm biến cửa. Phần lớn thời gian chip nằm im, giống người ngủ để dành sức. "
        "| Khi cửa mở, nó thức dậy, đọc trạng thái rồi gửi một gói tin ngắn. "
        "| Gửi xong, nó ngủ tiếp. Nordic gọi cách này là quản lý nguồn thích ứng: phần nào không dùng thì được tắt bớt. "
        "| Pin bền hay không còn tùy pin, khoảng cách và tần suất gửi. Video này không đưa số giờ chạy vì trang sản phẩm không nêu một con số chung. Muốn biết pin dùng được bao lâu, bạn phải đo trên đúng mạch và đúng chu kỳ gửi của mình.",
        S("sleep", "Ngủ khi cửa đứng yên", color="purple", wake="bt"),
        S("button", "Cửa mở thì thức dậy", "press", color="amber"),
        S("beacon", "Gửi một gói tin rồi ngủ lại", color="blue", msg="cua mo"),
        S("sleep", "Không nêu số giờ pin chung", color="teal", wake="bt"),
    )

    x.after("Công cụ lập trình")
    x.show(
        "Bo nRF52840 DK có sẵn gì?",
        "Để thực hành, hãng có bo phát triển nRF52840 DK, mã PCA10056. "
        "| Bo có bốn đèn LED gắn với các chân 13, 14, 15 và 16 của cổng 0. "
        "| Bốn nút nhấn nằm ở chân 11, 12, 24 và 25. "
        "| Tài liệu Zephyr ghi bo này có 1 mê bi bai bộ nhớ chương trình và 256 ki bi bai bộ nhớ tạm, khớp với thông số của chip. Bo còn đưa các chân tương tự ra hàng chân kiểu Arduino Uno.",
        "cards",
        ("chip", "nRF52840 DK", "PCA10056"),
        ("bulb", "4 đèn LED", "P0.13 đến P0.16"),
        ("button", "4 nút nhấn", "P0.11, 12, 24, 25"),
        ("memory", "1 MiB và 256 KiB", "Flash và RAM trên bo"),
    )
    x.show(
        "Biên dịch đúng tên bo",
        "Lệnh biên dịch phải ghi đúng tên bo. Với bo này, Zephyr dùng nrf52840dk/nrf52840. "
        "| Ví dụ nháy đèn nằm trong samples/basic/blinky. "
        "| Sau khi biên dịch, lệnh west flash nạp chương trình xuống bo. "
        "| Muốn xem chữ in ra, mở cổng nối tiếp ở tốc độ 115200. Tài liệu bo dùng đúng tốc độ này khi chạy ví dụ chào hỏi. Nếu chọn nhầm tên bo, ví dụ nháy đèn có thể dừng ngay từ bước biên dịch.",
        "steps",
        ("code", "Chọn đúng bo", "nrf52840dk/nrf52840"),
        ("book", "Mở ví dụ", "samples/basic/blinky"),
        ("download", "Nạp chương trình", "west flash"),
        ("screen", "Xem chữ in ra", "Cổng nối tiếp 115200"),
    )

    x.after("Nháy đèn theo kiểu hệ điều hành")
    x.code(
        "Vì sao lấy chân từ mô tả phần cứng?",
        "Ví dụ mẫu không ghi cứng số chân 13 trong file chính. Nó hỏi bí danh led0 trong tệp mô tả phần cứng của bo. "
        "| Trên nRF52840 DK, đèn thứ nhất chính là chân 13, nhưng bo khác có thể gắn đèn ở chân khác. "
        "| Nhờ hỏi bí danh, cùng một file chạy được trên nhiều bo, miễn bo đó có khai báo led0. "
        "| Nếu bo chưa khai báo, lúc biên dịch sẽ báo lỗi ngay tại dòng lấy chân. Đó là tín hiệu phải chọn đúng bo, chứ không phải chip hỏng. Ví dụ mẫu còn in trạng thái đèn ra cổng nối tiếp sau mỗi lần đảo.",
        """
static const struct gpio_dt_spec
  led = GPIO_DT_SPEC_GET(
          DT_ALIAS(led0), gpios);

if (!gpio_is_ready_dt(&led))
  return 0;

gpio_pin_configure_dt(&led,
    GPIO_OUTPUT_ACTIVE);""",
        S("led", "Hỏi bí danh led0", "setup", ["DT_ALIAS"], color="blue", state="alias led0"),
        S("led", "Bo khác có thể dùng chân khác", "setup", ["gpios"], color="teal", state="chân khác"),
        S("led", "Cùng file, nhiều bo", "blink", ["gpio_pin_configure"], color="green", half=0.8, state="nhiều bo"),
        S("led", "Thiếu led0 thì dừng lúc biên dịch", "off", ["gpio_is_ready"], color="amber", state="thiếu led0"),
        file="main.c",
        part="Nháy đèn và đọc nút",
    )
    x.demo(
        "Nút nhấn trên bo phát triển",
        "Ví dụ nút của Zephyr in một dòng chữ mỗi khi nút được nhấn. Bo phải có nút khai báo sẵn trong phần cứng. "
        "| Nếu bo có bí danh led0, đèn sẽ sáng khi đang giữ nút và tắt khi thả nút. "
        "| Trên nRF52840 DK, nút thứ nhất là chân 11. Bạn chưa cần nhớ số chân nếu chỉ chạy ví dụ mẫu. "
        "| Hãy nạp ví dụ này sau bài nháy đèn, để thấy chip vừa đọc nút vừa điều khiển đèn. Tài liệu Zephyr cũng dùng ví dụ này để kiểm tra nút và đèn trên bo.",
        S("button", "Nhấn nút thì in một dòng", "press", color="amber"),
        S("led", "Giữ nút thì đèn sáng", "on", color="green", state="nút giữ"),
        S("button", "Nút 1 trên DK là chân 11", "loop", color="blue"),
        S("link", "Đọc nút rồi điều khiển đèn", "both", color="teal", icon="bulb", label="LED nút"),
    )

    x.after("Biến bo mạch thành trạm phát tin")
    x.demo(
        "Quét beacon bằng điện thoại",
        "Ví dụ Beacon của Zephyr đóng vai trò chỉ phát, không nhận kết nối. Nội dung phát là địa chỉ trang web của dự án Zephyr, theo kiểu Eddystone. "
        "| Sau khi nạp, mở ứng dụng quét tương thích Eddystone, chẳng hạn nRF Connect, để thấy gói tin. "
        "| Điện thoại chỉ đọc được khi Bluetooth đang bật và máy ở đủ gần. "
        "| Nếu bo còn phải nói chuyện bằng Thread hoặc Zigbee, tài liệu có thêm cấu hình để hai phần sóng dùng chung băng tần. Bài này chỉ chạy phần phát tin. Nếu điện thoại không hiện địa chỉ trang web, hãy kiểm tra ứng dụng có đọc được kiểu Eddystone hay không.",
        S("beacon", "Chỉ phát, không nhận kết nối", color="blue", msg="Eddystone URL"),
        S("link", "Quét bằng nRF Connect", "in", color="green", icon="phone", label="nRF Connect"),
        S("link", "Cần Bluetooth và khoảng cách gần", "both", color="teal", icon="phone", label="Bluetooth bật"),
        S("beacon", "Bài này chỉ chạy phần phát tin", "idle", color="purple", msg="chỉ phát tin"),
    )
    x.show(
        "Bốn lỗi hay gặp lúc mới chạy",
        "Biên dịch báo thiếu led0 thì kiểm tra tên bo trong lệnh west build. "
        "| Nạp xong mà đèn không nháy thì xem bo đã có nguồn và đúng cáp chưa. "
        "| Điện thoại không thấy beacon thì bật Bluetooth, đưa máy lại gần và mở đúng ứng dụng quét. "
        "| Cổng nối tiếp không hiện chữ thì chọn tốc độ 115200 và đúng cổng của bo. Sửa từng lỗi một, rồi nạp lại và xem đèn hoặc điện thoại phản hồi.",
        "steps",
        ("warn", "Thiếu led0", "Chọn đúng tên bo"),
        ("bulb", "Đèn không nháy", "Kiểm tra nguồn và cáp"),
        ("phone", "Không thấy beacon", "Bật Bluetooth, lại gần"),
        ("screen", "Không thấy chữ", "Cổng 115200"),
    )

    x.after("Ứng dụng thực tế")
    x.show(
        "Vì sao đồ chạy pin chọn chip này?",
        "Vòng đeo tay cần gửi số bước sang điện thoại theo từng đợt, rồi nghỉ. Bluetooth năng lượng thấp hợp với nhịp đó. "
        "| Cảm biến cửa chỉ cần báo khi trạng thái đổi, nên phần lớn thời gian có thể ngủ. "
        "| Chuột và bàn phím không dây cần phản hồi nhanh nhưng vẫn phải tiết kiệm pin khi không ai dùng. "
        "| Thẻ tìm đồ chỉ phát mã của chính nó, để điện thoại biết món đồ đang ở gần. Cả bốn việc đều cần ít điện lúc nghỉ và một đường không dây ngắn.",
        "cards",
        ("watch", "Vòng đeo tay", "Gửi số liệu theo đợt"),
        ("door", "Cảm biến cửa", "Chỉ báo khi có thay đổi"),
        ("game", "Chuột, bàn phím", "Nghỉ khi không dùng"),
        ("eye", "Thẻ tìm đồ", "Phát mã của chính nó"),
    )

    x.after("Gợi ý đồ án với nRF52")
    x.show(
        "Đồ án: máy đếm bước chân",
        "Máy đếm bước cần một cảm biến gia tốc gắn thêm, vì trang sản phẩm của chip không nói chip có sẵn cảm biến này. "
        "| Chip đọc số liệu cảm biến, ước lượng bước rồi giữ tổng trong bộ nhớ tạm. "
        "| Theo từng đợt, nó gửi tổng số sang điện thoại qua Bluetooth. "
        "| Đây là gợi ý để bạn tự làm. Hãy đo lại trên người thật, đừng lấy một con số mẫu làm kết quả. Cảm biến gắn thêm cần nguồn và cách nối đúng theo tài liệu của chính nó.",
        "flow",
        ("gauge", "Cảm biến gia tốc", "Linh kiện gắn thêm"),
        ("chip", "nRF52840", "Đếm và giữ tổng"),
        ("phone", "Điện thoại", "Nhận số theo đợt"),
        ("check", "Tự kiểm tra", "Đối chiếu khi đi thật"),
        note="Cảm biến gia tốc không nằm sẵn trong chip",
    )
    x.show(
        "Đồ án: nhiệt kế gửi lên điện thoại",
        "Nhiệt kế không dây có thể dùng cảm biến nhiệt độ gắn ngoài, nối vào chân tương tự hoặc đường hai dây. "
        "| Chip đọc số đo, đổi sang độ C theo công thức của đúng cảm biến bạn dùng. "
        "| Điện thoại kết nối và nhận số mới theo chu kỳ bạn đặt. Giữa hai lần gửi, chip có thể ngủ. "
        "| Hãy ghi rõ đây là số đo của cảm biến ngoài, không phải nhiệt độ bên trong chip. Nếu số đo nhảy, hãy đọc nhiều lần rồi mới gửi, và ghi rõ đó là cách bạn tự chọn.",
        "steps",
        ("thermo", "Chọn cảm biến ngoài", "Đọc datasheet của cảm biến"),
        ("chip", "Đổi số đo", "Theo công thức cảm biến"),
        ("phone", "Gửi lên điện thoại", "Theo chu kỳ đã đặt"),
        ("moon", "Ngủ giữa hai lần gửi", "Để dành pin"),
    )
    x.show(
        "Đồ án: bàn phím không dây tự chế",
        "Bàn phím tự chế cần các nút nối vào chân vào ra. Mỗi lần nhấn, chương trình biết phím nào vừa đổi trạng thái. "
        "| Chip gửi mã phím sang máy tính hoặc điện thoại qua Bluetooth. "
        "| Khi không ai gõ, chương trình nên cho chip nghỉ để đỡ hao pin. "
        "| Hãy bắt đầu với vài phím trước, chạy ổn rồi mới tăng số phím. Mỗi phím nên có cách chống rung riêng nếu bạn thấy một lần nhấn bị nhận thành nhiều lần.",
        "flow",
        ("button", "Các nút", "Nối vào chân vào ra"),
        ("chip", "nRF52840", "Nhận ra phím vừa nhấn"),
        ("bt", "Bluetooth", "Gửi mã phím"),
        ("screen", "Máy nhận", "Máy tính hoặc điện thoại"),
        note="Gợi ý đồ án, chưa phải sản phẩm hoàn chỉnh",
    )
