"""Các bài tổng quan về những nền tảng ngoài ESP32.

Mỗi bài theo cách dựng đã duyệt. Dữ kiện lấy từ trang nguồn ghi trong bài.
"""

from __future__ import annotations

ST = "https://www.st.com/en/"
CUBE = "https://github.com/STMicroelectronics/STM32CubeF1/tree/master/Projects/STM32F103RB-Nucleo/Examples/"
ARD = "https://docs.arduino.cc/"
PI = "https://www.raspberrypi.com/"
PICO_EX = "https://github.com/raspberrypi/pico-micropython-examples"
ZEPHYR = "https://docs.zephyrproject.org/latest/"


def build(beat, it, scene, st, code, demo, outro, lesson):
    stm32 = lesson(
        "stm32", "Nguồn: STMicroelectronics",
        [("STM32", ST + "microcontrollers-microprocessors/stm32-32-bit-arm-cortex-mcus.html"),
         ("STM32F103C8", ST + "microcontrollers-microprocessors/stm32f103c8.html"),
         ("STM32CubeMX", ST + "development-tools/stm32cubemx.html"),
         ("STM32CubeIDE", ST + "development-tools/stm32cubeide.html"),
         ("Ví dụ GPIO", CUBE + "GPIO/GPIO_IOToggle"),
         ("Ví dụ UART", CUBE + "UART/UART_TwoBoards_ComPolling"),
         ("Arduino Core STM32", "https://github.com/stm32duino/Arduino_Core_STM32")],
        "STM32CubeIDE",
        "STM32 là gì? Cách lập trình và 4 đồ án cho người mới",
        "Tóm tắt nhanh: STM32 mạnh ở đâu, code thế nào",
        "STM32 là họ vi điều khiển 32 bit của STMicroelectronics. Tìm hiểu STM32 làm được gì, cách lập trình với STM32CubeMX và STM32CubeIDE, ứng dụng thực tế và gợi ý đồ án.",
        "#STM32 #ViDieuKhien #IoT",
        {"long_hook": "Bạn chưa biết vì sao đồ án điều khiển động cơ hay chọn STM32?",
         "short_hook": "Nếu đã biết ESP32, bạn có nên tìm hiểu STM32 làm được gì?",
         "long_thumb": "LÊN ĐỜI MẠCH", "short_thumb": "CHIP ĐÁNG HỌC"},
        "gear",
        [
            beat("mo-dau", "Vi điều khiển cho những việc cần chính xác",
                 "Điều khiển động cơ, đọc cảm biến, giao tiếp với máy tính và chạy trong thiết bị công nghiệp. Đó là những việc họ chip này được làm ra để đảm nhận.",
                 scene("hub", it("gear", "Động cơ", "Điều khiển tốc độ"), it("gauge", "Cảm biến", "Đo tín hiệu", "đọc"),
                       it("usb", "Giao tiếp", "USB, CAN, UART", "giao"), it("factory", "Công nghiệp", "Bộ điều khiển", "và"))),
            beat("lam-duoc", "STM32 là gì?",
                 "STM32 là cả một họ vi điều khiển 32 bit của hãng ST, với hơn 5000 mã chip. Có dòng phổ thông, dòng hiệu năng cao, dòng siêu tiết kiệm điện và cả dòng có kết nối không dây. Người mới thường bắt đầu với dòng F1.",
                 scene("cards", it("chip", "Phổ thông", "STM32F1, G0, C0"), it("bolt", "Hiệu năng cao", "STM32F4, H7", "dòng hiệu"),
                       it("battery", "Tiết kiệm điện", "STM32L4, U5", "dòng siêu"), it("bt", "Không dây", "STM32WB, WL", "và")),
                 short="STM32 là họ vi điều khiển 32 bit với hơn 5000 mã chip.", keep=[0, 1, 2], cues=["vi", "hơn"]),
            beat("lam-duoc", "Bên trong một con STM32F103",
                 "Lấy con chip quen thuộc F103 làm ví dụ. Nó chạy tới 72 mê ga héc. Bộ định thời tạo xung để chỉnh tốc độ động cơ. Hai bộ chuyển đổi 12 bit đọc tín hiệu từ cảm biến. Ngoài ra còn có sẵn nhiều cổng giao tiếp như USB và cổng dùng trong ô tô.",
                 demo(st("motor", say="Timer PWM chuyên cho điều khiển động cơ", color="orange"),
                      st("adc", "", "Hai", say="2 bộ ADC 12 bit (số minh họa)", fn="HAL_ADC_GetValue", src="gauge"),
                      st("link", "both", "Ngoài", say="UART, I2C, SPI, USB và CAN", icon="car", label="CAN", color="teal")),
                 short="Dòng F103 mạnh về điều khiển động cơ và đọc cảm biến.", keep=[0, 1], cues=["đọc"]),
            beat("lam-duoc", "Phần cứng làm thay cho bộ xử lý",
                 "Điểm hay của STM32 là nhiều khối phần cứng tự lo việc riêng. Bộ định thời tự phát xung. Bộ truyền dữ liệu trực tiếp tự chuyển số đo vào bộ nhớ. Nhờ vậy, bộ xử lý rảnh tay để lo phần tính toán chính.",
                 demo(st("tasks", say="Các khối làm việc song song", color="teal",
                         rows=[["Timer", "Tự phát xung PWM"], ["DMA", "Chuyển dữ liệu vào RAM"], ["CPU", "Lo tính toán chính"]]))),
            beat("code", "Quy trình lập trình STM32",
                 "Cách làm phổ biến gồm bốn bước. Mở công cụ cấu hình của hãng và chọn đúng con chip. Tiếp theo, bấm chọn chức năng cho từng chân và chỉnh xung nhịp. Công cụ sẽ tự sinh phần code khởi tạo. Cuối cùng, bạn viết thêm phần của mình bằng ngôn ngữ C rồi nạp qua mạch nạp.",
                 scene("steps", it("chip", "Chọn chip hoặc bo mạch", "STM32CubeMX"),
                       it("gear", "Cấu hình chân và xung nhịp", "Pinout, Clock Configuration", "Tiếp"),
                       it("code", "Sinh code khởi tạo", "Generate Code", "Công cụ sẽ"),
                       it("usb", "Viết code C và nạp", "STM32CubeIDE + ST-LINK", "Cuối"))),
            beat("code", "Nháy đèn với thư viện của hãng",
                 "Đây là ví dụ mẫu của hãng, rút gọn lại. Trước tiên phải bật xung nhịp cho cổng A. Sau đó đặt chân số 5 làm ngõ ra. Trong vòng lặp vô hạn, mỗi lượt ta đảo trạng thái chân rồi chờ 100 mi li giây. Đèn vì thế nhấp nháy liên tục.",
                 code("""
__HAL_RCC_GPIOA_CLK_ENABLE();
cfg.Pin = GPIO_PIN_5;
cfg.Mode = GPIO_MODE_OUTPUT_PP;
HAL_GPIO_Init(GPIOA, &cfg);

while (1) {
  HAL_GPIO_TogglePin(GPIOA,
                     GPIO_PIN_5);
  HAL_Delay(100);
}""",
                      st("led", "setup", hl=[0], say="Bật xung nhịp cho cổng A", color="blue", state="CLOCK ON"),
                      st("led", "setup", "Sau", [1, 2, 3], "PA5 là ngõ ra (LED trên Nucleo)", color="blue"),
                      st("led", "blink", "Trong", [5, 6, 7, 8], "Đảo trạng thái mỗi 100 ms (hình chậm lại)", color="green"), file="main.c"),
                 short="Bạn chọn chân bằng giao diện, rồi viết vài dòng C để điều khiển.", keep=[2]),
            beat("code", "Gửi dữ liệu sang máy tính",
                 "Muốn xem mạch đang làm gì, bạn gửi chữ qua cổng nối tiếp. Lệnh gửi cần bốn thứ: cổng nào, dữ liệu gì, dài bao nhiêu và chờ tối đa bao lâu. Phía máy tính sẽ nhận được dòng chữ đó.",
                 code("""
uint8_t msg[] = "Xin chao";

HAL_UART_Transmit(&huart2,
                  msg,
                  sizeof(msg) - 1,
                  1000);""",
                      st("link", "out", hl=[2, 3, 4, 5], say="Cổng, dữ liệu, độ dài, thời gian chờ", icon="screen", label="Máy tính"),
                      st("serial", "", "Phía", [0], "Máy tính nhận dữ liệu", out=["Xin chao"], color="green", head="UART Terminal"), file="main.c")),
            beat("ung-dung", "STM32 dùng ở đâu?",
                 "Theo hãng sản xuất, dòng chip này hợp với bộ điều khiển động cơ và biến tần, bộ điều khiển trong nhà máy, máy in và máy quét, cùng các hệ thống báo động và điều hòa.",
                 scene("cards", it("gear", "Động cơ, biến tần", "Motor drive, inverter"), it("factory", "Nhà máy", "PLC", "bộ điều khiển trong"),
                       it("screen", "Máy in, máy quét", "Thiết bị văn phòng", "máy in"), it("bell", "Báo động, điều hòa", "Alarm, HVAC", "cùng")),
                 short="Nó hợp với bộ điều khiển động cơ, nhà máy và hệ thống báo động.", keep=[0, 1, 3], cues=["nhà", "hệ"]),
            beat("do-an", "Gợi ý đồ án STM32",
                 "Để luyện tay, bạn thử làm xe dò đường có giữ tốc độ, bộ điều tốc động cơ, máy đo và hiển thị điện áp, hoặc một tay cầm chơi game cắm vào máy tính.",
                 scene("cards", it("car", "Xe dò đường", "PWM + encoder"), it("fan", "Điều tốc động cơ", "Timer PWM", "bộ"),
                       it("chart", "Đo điện áp", "ADC + màn hình", "máy"), it("game", "Tay cầm game", "USB", "hoặc")),
                 short="Đồ án nên thử là xe dò đường, điều tốc động cơ và đo điện áp.", keep=[0, 1, 2], cues=["điều", "đo"]),
            beat("do-an", "Ví dụ: giữ tốc độ cho động cơ",
                 "Với bài giữ tốc độ, bộ mã hóa trên trục báo về tốc độ thật. STM32 so với tốc độ mong muốn. Nếu chậm, nó nới rộng xung. Nếu nhanh, nó thu hẹp xung. Vòng điều chỉnh này lặp lại liên tục.",
                 scene("flow", it("gauge", "Encoder", "Đo tốc độ thật"), it("chip", "STM32", "So sánh sai lệch", "STM32"),
                       it("pulse", "Xung PWM", "Nới rộng hoặc thu hẹp", "Nếu"), it("gear", "Động cơ", "Qua mạch công suất", "Vòng"),
                       note="Động cơ cần mạch công suất riêng")),
            beat("do-an", "Chọn STM32 hay ESP32?",
                 "Nếu đồ án cần Wi-Fi ngay, ESP32 thường gọn hơn. Còn khi cần nhiều bộ định thời, điều khiển động cơ hay gỡ lỗi sâu, STM32 là lựa chọn đáng cân nhắc. Bạn cũng có thể lập trình STM32 bằng Arduino nếu muốn bắt đầu nhẹ nhàng.",
                 scene("compare", it("wifi", "ESP32", "Có sẵn Wi-Fi và Bluetooth", color="teal"),
                       it("gear", "STM32F103", "Mạnh về timer, điều khiển động cơ, gỡ lỗi SWD", "Còn", "blue"))),
            beat("ket", "Bắt đầu với STM32",
                 "Tóm lại, STM32 là họ vi điều khiển rất rộng, mạnh về điều khiển. Hãy chọn một bo mạch dòng phổ thông và thử bài nháy đèn đầu tiên. Đăng ký kênh để xem bài tiếp theo.",
                 outro("Họ vi điều khiển 32 bit", "Mạnh về timer và động cơ", "Cấu hình bằng STM32CubeMX", "Viết và nạp bằng STM32CubeIDE")),
        ],
        vendor="STMicroelectronics", board=("STM32", "stm"), video_tags=["STM32", "STM32F103", "STM32CubeIDE", "vi điều khiển", "đồ án"],
    )

    uno = lesson(
        "arduino-uno", "Nguồn: Arduino",
        [("UNO R3", ARD + "hardware/uno-rev3/"),
         ("Upload a sketch", ARD + "software/ide-v2/tutorials/getting-started/ide-v2-uploading-a-sketch"),
         ("Button", ARD + "built-in-examples/digital/Button/"),
         ("AnalogReadSerial", ARD + "built-in-examples/basics/AnalogReadSerial/"),
         ("Fade", ARD + "built-in-examples/basics/Fade/")],
        "ATmega328P",
        "Arduino Uno cho người mới: từ con số 0 đến đồ án đầu tiên",
        "Arduino Uno: bo mạch dễ nhất để bắt đầu học điện tử",
        "Arduino Uno R3 dùng vi điều khiển ATmega328P. Tìm hiểu bo mạch này làm được gì, cách viết và nạp code, cùng các đồ án nhập môn.",
        "#Arduino #ArduinoUno #DienTu",
        {"long_hook": "Nếu chưa từng học điện tử, vì sao bạn nên bắt đầu với Arduino Uno?",
         "short_hook": "Bạn chưa biết gì về mạch, có nên học Arduino Uno không?",
         "long_thumb": "DỄ NHƯ CHƠI", "short_thumb": "NHẬP MÔN NGAY"},
        "chip",
        [
            beat("mo-dau", "Bo mạch nhập môn quen thuộc",
                 "Chỉ cần một sợi cáp USB, vài linh kiện rẻ và mấy dòng lệnh, bạn đã làm được mạch biết phản ứng với thế giới xung quanh.",
                 demo(st("button", "loop", say="Nhấn nút là đèn sáng", color="teal", values=["HIGH", "LOW"]))),
            beat("lam-duoc", "Arduino Uno là gì?",
                 "Arduino Uno là bo mạch vi điều khiển dùng chip 8 bit chạy ở 16 mê ga héc. Theo chính hãng, đây là bo được dùng nhiều nhất và có nhiều tài liệu nhất trong họ Arduino. Trên bản cổ điển, con chip cắm trên đế nên lỡ hỏng vẫn thay được.",
                 scene("hub", it("chip", "ATmega328P", "16 MHz, 8 bit"), it("book", "Nhiều tài liệu", "Dễ tìm hướng dẫn", "Theo"),
                       it("usb", "Cắm USB là chạy", "Cấp nguồn và nạp code", "và"), it("check", "Thay được chip", "Bản UNO R3", "Trên")),
                 short="Arduino Uno dễ học, có rất nhiều tài liệu và thay được chip.", keep=[0, 1, 3], cues=["có", "thay"]),
            beat("lam-duoc", "Những chân cắm trên bo",
                 "Bo có 14 chân số để đọc nút nhấn hoặc bật tắt đèn. Sáu chân tương tự đo điện áp từ 0 đến 5 vôn và đổi thành số từ 0 đến 1023. Trong các chân số, có sáu chân tạo được xung để chỉnh độ sáng.",
                 demo(st("button", "loop", say="14 chân số", color="teal", values=["HIGH", "LOW"]),
                      st("adc", "", "Sáu", say="6 chân tương tự A0 đến A5 (minh họa)", bits="10 bit", top=1023, src="gauge"),
                      st("led", "dim", "Trong", say="6 chân PWM có dấu ~", color="blue", state="analogWrite")),
                 short="Nó đọc nút nhấn, đo điện áp và chỉnh độ sáng đèn.", cues=["đo", "chỉnh"]),
            beat("code", "Nạp chương trình đầu tiên",
                 "Bắt đầu chỉ mất bốn bước. Cài phần mềm Arduino. Cắm cáp USB và chọn đúng bo mạch. Bấm dấu tích để kiểm tra lỗi. Rồi bấm mũi tên để nạp chương trình xuống bo.",
                 scene("steps", it("download", "Cài Arduino IDE", "arduino.cc/en/software"),
                       it("usb", "Cắm cáp và chọn bo", "Tools > Board, Tools > Port", "Cắm"),
                       it("check", "Kiểm tra lỗi", "Nút Verify", "Bấm"),
                       it("play", "Nạp chương trình", "Nút Upload", "Rồi"))),
            beat("code", "Nhấn nút để bật đèn",
                 "Trong ví dụ mẫu, nút nhấn nối chân 2 và đèn nối chân 13. Phần cài đặt khai báo đèn là ngõ ra, nút là ngõ vào. Vòng lặp liên tục đọc trạng thái nút. Nếu nút đang được nhấn thì bật đèn, ngược lại thì tắt.",
                 code("""
void setup() {
  pinMode(13, OUTPUT);
  pinMode(2, INPUT);
}
void loop() {
  if (digitalRead(2) == HIGH) {
    digitalWrite(13, HIGH);
  } else {
    digitalWrite(13, LOW);
  }
}""",
                      st("button", "idle", hl=[1, 2], say="Khai báo ngõ ra và ngõ vào", color="blue", values=["HIGH", "LOW"]),
                      st("button", "press", "Vòng", [5, 6], "Nút nối lên 5V: nhấn là HIGH", color="green", values=["HIGH", "LOW"]),
                      st("button", "idle", "ngược", [7, 8], "Thả nút: đèn tắt", color="blue", values=["HIGH", "LOW"], fn="digitalRead(2)"), file="Button.ino"),
                 short="Code rất dễ hiểu: nếu nút được nhấn thì bật đèn.", keep=[1]),
            beat("code", "Xoay núm để chỉnh độ sáng",
                 "Giờ ghép hai ví dụ lại. Nối một biến trở vào chân A0 và một đèn vào chân 9. Chương trình đọc vị trí núm xoay, chia cho 4 để đưa về thang từ 0 đến 255, rồi đặt độ sáng cho đèn. Xoay núm tới đâu, đèn sáng tới đó.",
                 code("""
void setup() {
  pinMode(9, OUTPUT);
}
void loop() {
  int value = analogRead(A0);
  analogWrite(9, value / 4);
  delay(10);
}""",
                      st("adc", hl=[4], say="Đọc núm xoay: 0 đến 1023", bits="10 bit", top=1023, src="gauge", trace="Điện áp ở chân A0 (minh họa)"),
                      st("led", "dim", "chia", [5], "Đưa về thang 0 đến 255", color="green", state="value / 4"))),
            beat("ung-dung", "Arduino Uno hợp với việc gì?",
                 "Arduino Uno tỏa sáng ở những nơi cần học nhanh và thử nhanh. Đó là lớp học điện tử, mô hình thử nghiệm trước khi làm sản phẩm thật, các dự án tự chế trong nhà và câu lạc bộ sáng tạo.",
                 scene("cards", it("book", "Học điện tử", "Trường học, khóa học"), it("gear", "Làm mẫu thử", "Prototype", "mô"),
                       it("home", "Đồ tự chế", "Dự án DIY", "các"), it("bulb", "Câu lạc bộ", "STEM", "và câu")),
                 short="Nó rất hợp để học, làm mẫu thử và chế đồ trong nhà.", keep=[0, 1, 2], cues=["làm", "chế"]),
            beat("do-an", "Gợi ý đồ án nhập môn",
                 "Bốn đồ án nhập môn dễ thành công là đèn giao thông, cảm biến lùi xe kêu bíp khi gần vật cản, hệ thống tưới cây tự động và khóa cửa bằng thẻ từ.",
                 scene("cards", it("bulb", "Đèn giao thông", "3 đèn LED"), it("speaker", "Cảm biến lùi", "Siêu âm + còi", "cảm"),
                       it("plant", "Tưới cây", "Cảm biến độ ẩm", "hệ"), it("key", "Khóa thẻ từ", "RFID + servo", "và")),
                 short="Hãy thử đèn giao thông, cảm biến lùi xe hoặc tưới cây tự động.", keep=[0, 1, 2], cues=["cảm", "tưới"]),
            beat("do-an", "Ví dụ: tưới cây tự động",
                 "Với chậu cây tự tưới, cảm biến độ ẩm báo đất khô hay ướt. Arduino so con số đó với ngưỡng bạn đặt. Đất khô thì bật rơ le cho máy bơm chạy. Đất đủ ẩm thì tắt.",
                 scene("flow", it("drop", "Độ ẩm đất", "Đọc qua chân A0"), it("chip", "Arduino", "So với ngưỡng", "Arduino"),
                       it("bolt", "Rơ le", "Đóng ngắt nguồn bơm", "Đất"), it("plant", "Cây được tưới", "", "Đất đủ"),
                       note="Mỗi chân chỉ nên tải khoảng 20 mA, hãy dùng rơ le")),
            beat("do-an", "Giới hạn cần biết",
                 "Bo này có bộ nhớ khá nhỏ, chỉ 2 ki lô bai bộ nhớ tạm, và không có sẵn Wi-Fi. Với bài nhập môn thì vậy là đủ. Khi cần kết nối mạng hay xử lý nặng hơn, bạn có thể chuyển sang bo khác.",
                 scene("compare", it("check", "Hợp với", "Học cơ bản, mạch đơn giản, linh kiện 5V", color="green"),
                       it("warn", "Hạn chế", "2KB SRAM, 32KB Flash, không có Wi-Fi sẵn", "Khi", "amber"))),
            beat("ket", "Thử Arduino Uno ngay",
                 "Arduino Uno là điểm khởi đầu dễ chịu để hiểu mạch điện và lập trình. Bạn cứ mở các ví dụ có sẵn trong phần mềm mà thử. Đăng ký kênh để xem bài tiếp theo.",
                 outro("14 chân số, 6 chân tương tự", "Cắm USB là nạp được", "Rất nhiều ví dụ có sẵn", "Hợp cho người mới bắt đầu")),
        ],
        vendor="Arduino", board=("UNO", "uno"), video_tags=["Arduino", "Arduino Uno", "ATmega328P", "điện tử cơ bản", "đồ án"],
    )

    pico = lesson(
        "pico", "Nguồn: Raspberry Pi",
        [("Raspberry Pi Pico", PI + "products/raspberry-pi-pico/"),
         ("MicroPython", PI + "documentation/microcontrollers/micropython.html"),
         ("Ví dụ MicroPython", PICO_EX),
         ("RP2 Quick Reference", "https://docs.micropython.org/en/latest/rp2/quickref.html"),
         ("main.py", "https://docs.micropython.org/en/latest/reference/reset_boot.html")],
        "RP2040",
        "Raspberry Pi Pico: lập trình vi điều khiển bằng Python",
        "Raspberry Pi Pico: kéo thả là lập trình được",
        "Raspberry Pi Pico là bo vi điều khiển dùng chip RP2040. Tìm hiểu Pico làm được gì, cách lập trình bằng MicroPython, ứng dụng và gợi ý đồ án.",
        "#RaspberryPiPico #MicroPython #RP2040",
        {"long_hook": "Bạn có biết chỉ cần vài dòng Python là điều khiển được bo mạch Pico không?",
         "short_hook": "Làm sao bạn điều khiển bo mạch Pico chỉ với vài dòng Python?",
         "long_thumb": "NHỎ GỌN RẺ", "short_thumb": "CODE CỰC NGẮN"},
        "code",
        [
            beat("mo-dau", "Vi điều khiển nói tiếng Python",
                 "Không cần cài bộ biên dịch phức tạp. Bạn gõ lệnh, bấm chạy và thấy đèn trên bo mạch phản hồi ngay.",
                 demo(st("led", "blink", say="Gõ lệnh Python, đèn phản hồi", color="green", half=0.4))),
            beat("lam-duoc", "Raspberry Pi Pico là gì?",
                 "Pico là bo vi điều khiển nhỏ gọn, dùng con chip do chính Raspberry Pi thiết kế. Chip có hai nhân xử lý. Quanh bo có 26 chân đa năng. Khác với máy tính Raspberry Pi, Pico không chạy hệ điều hành mà chạy thẳng chương trình của bạn.",
                 scene("hub", it("chip", "RP2040", "Bo 21 x 51 mm"), it("gear", "Hai nhân", "Arm Cortex-M0+", "Chip"),
                       it("link", "26 chân GPIO", "Trong đó 3 ngõ vào tương tự", "Quanh"), it("bolt", "Chạy thẳng code", "Không cần hệ điều hành", "Khác")),
                 short="Pico là vi điều khiển nhỏ gọn có hai nhân và 26 chân.", keep=[0, 1, 2], cues=["hai", "26"]),
            beat("lam-duoc", "Pico làm được gì?",
                 "Mười sáu kênh tạo xung giúp bạn chỉnh độ sáng hay tốc độ động cơ. Ngay trong chip có sẵn cảm biến nhiệt độ. Điểm độc đáo nhất là tám bộ xử lý vào ra lập trình được. Chúng tự tạo tín hiệu riêng, chạy song song với hai nhân chính.",
                 demo(st("led", "dim", say="16 kênh PWM", color="blue", state="duty_u16()"),
                      st("adc", "", "Ngay", say="Cảm biến nhiệt độ trong chip", bits="Kênh 4", fn="read_u16()", top=65535),
                      st("tasks", "", "Điểm", say="8 máy trạng thái PIO", color="pink",
                         rows=[["Nhân 0", "Chương trình chính"], ["Nhân 1", "Việc thứ hai"], ["PIO", "Tự tạo tín hiệu"]])),
                 short="Nó tạo xung, đo nhiệt độ và có bộ tạo tín hiệu chạy riêng.", cues=["đo", "có"]),
            beat("code", "Cài đặt bằng cách kéo thả",
                 "Cài đặt rất đơn giản. Giữ nút trên bo rồi cắm cáp USB. Bo hiện ra như một ổ đĩa. Kéo thả tệp cài đặt vào ổ đó, bo sẽ tự khởi động lại. Sau cùng, mở trình soạn thảo để gõ lệnh. Nếu lưu tệp với cái tên trên màn hình, bo sẽ tự chạy chương trình mỗi khi có điện.",
                 scene("steps", it("button", "Giữ BOOTSEL và cắm USB", "Thả nút khi thấy ổ đĩa"),
                       it("memory", "Bo hiện như ổ USB", "RPI-RP2", "Bo"),
                       it("download", "Kéo thả tệp MicroPython", "Tệp .uf2 đúng loại bo", "Kéo"),
                       it("code", "Viết code", "Thonny IDE, lưu thành main.py", "Sau"))),
            beat("code", "Nháy đèn bằng bộ hẹn giờ",
                 "Ví dụ chính thức dùng bộ hẹn giờ. Dòng đầu tạo đối tượng cho đèn trên bo. Tiếp theo viết một hàm nhỏ để đảo trạng thái đèn. Cuối cùng bật hẹn giờ, gọi hàm đó hai phẩy năm lần mỗi giây. Trong lúc đèn nháy, chương trình chính vẫn làm được việc khác.",
                 code("""
from machine import Pin, Timer

led = Pin("LED", Pin.OUT)
tim = Timer()

def tick(timer):
    led.toggle()

tim.init(freq=2.5,
         mode=Timer.PERIODIC,
         callback=tick)""",
                      st("led", "setup", hl=[2, 3], say="Tạo đèn và bộ hẹn giờ", color="blue", state="Pin.OUT"),
                      st("led", "on", "Tiếp", [5, 6], "toggle() đảo trạng thái"),
                      st("led", "blink", "Cuối", [8, 9, 10], "Đảo 2,5 lần mỗi giây", color="green", half=0.4), file="main.py"),
                 short="Chỉ vài dòng Python là đèn tự nháy theo hẹn giờ.", keep=[2]),
            beat("code", "Đọc nhiệt độ ngay trong chip",
                 "Muốn đo nhiệt độ, bạn mở kênh đo số 4. Đọc giá trị rồi nhân với hệ số để ra điện áp. Sau đó dùng công thức trong ví dụ của hãng để đổi sang độ C và in ra mỗi hai giây. Đây là nhiệt độ của chip nên thường khác nhiệt độ phòng.",
                 code("""
import machine, time

sensor = machine.ADC(4)
k = 3.3 / 65535

while True:
    v = sensor.read_u16() * k
    t = 27 - (v - 0.706)/0.001721
    print(t)
    time.sleep(2)""",
                      st("adc", hl=[2, 3, 6], say="Đổi giá trị đọc sang điện áp", bits="Kênh 4", fn="read_u16()", top=65535),
                      st("link", "out", "Sau", [7, 8, 9], "In nhiệt độ mỗi 2 giây", icon="screen", label="Máy tính", color="green", tone="green"), file="main.py")),
            beat("ung-dung", "Pico được dùng vào đâu?",
                 "Hãng giới thiệu Pico cho đèn trang trí, thiết bị kết nối, bảng hiệu và cả quy trình sản xuất.",
                 scene("cards", it("bulb", "Đèn trang trí", "Light display"), it("wifi", "Thiết bị IoT", "Bản Pico W", "thiết"),
                       it("screen", "Bảng hiệu", "Signage", "bảng"), it("factory", "Sản xuất", "Quy trình công nghiệp", "và")),
                 short="Pico hợp với đèn trang trí, thiết bị kết nối và bảng hiệu.", keep=[0, 1, 2], cues=["thiết", "bảng"]),
            beat("do-an", "Gợi ý đồ án với Pico",
                 "Bạn có thể thử dải đèn nhiều màu, bàn phím tắt tự chế, máy ghi nhiệt độ, hoặc trạm cảm biến gửi số liệu qua mạng.",
                 scene("cards", it("bulb", "Dải đèn màu", "WS2812 qua PIO"), it("game", "Bàn phím tắt", "USB", "bàn"),
                       it("thermo", "Ghi nhiệt độ", "Lưu vào tệp", "máy"), it("cloud", "Trạm cảm biến", "Pico W", "hoặc")),
                 short="Thử làm dải đèn màu, bàn phím tắt hoặc máy ghi nhiệt độ.", keep=[0, 1, 2], cues=["bàn", "máy"]),
            beat("do-an", "Ví dụ: dải đèn nhiều màu",
                 "Dải đèn nhiều màu đòi hỏi xung có thời gian rất chuẩn. Thay vì bắt nhân chính canh từng xung, bạn giao việc đó cho bộ vào ra lập trình được. Nhân chính chỉ việc tính màu tiếp theo.",
                 scene("flow", it("chip", "Nhân chính", "Tính màu"), it("pulse", "PIO", "Phát xung đúng nhịp", "bạn"),
                       it("bulb", "Dải LED", "WS2812", "Nhân"), note="Có sẵn ví dụ pio_ws2812.py của hãng")),
            beat("do-an", "Pico thường hay Pico có Wi-Fi?",
                 "Bản thường không có kết nối không dây. Nếu cần Wi-Fi và Bluetooth, hãy chọn bản có thêm chữ cái ở cuối tên như trên hình. Nhớ tải đúng tệp cài đặt cho từng bản.",
                 scene("compare", it("chip", "Pico", "Không có kết nối không dây", color="green"),
                       it("wifi", "Pico W", "Wi-Fi 2.4 GHz và Bluetooth 5.2", "Nếu", "blue"))),
            beat("ket", "Thử Pico ngay",
                 "Pico gọn, dễ cài và cho bạn học phần cứng bằng Python. Hãy bắt đầu từ bài nháy đèn rồi thử đo nhiệt độ. Đăng ký kênh để xem bài tiếp theo.",
                 outro("Chip RP2040 hai nhân", "Kéo thả để cài MicroPython", "8 bộ PIO chạy song song", "Pico W có Wi-Fi")),
        ],
        vendor="Raspberry Pi", board=("PICO", "pico"), video_tags=["Raspberry Pi Pico", "RP2040", "MicroPython", "Python", "đồ án"],
    )

    pi5 = lesson(
        "raspberry-pi", "Nguồn: Raspberry Pi",
        [("Raspberry Pi 5", PI + "products/raspberry-pi-5/"),
         ("Getting started", PI + "documentation/computers/getting-started.html"),
         ("GPIO", PI + "documentation/computers/raspberry-pi.html"),
         ("GPIO Zero docs", "https://gpiozero.readthedocs.io/en/stable/recipes.html")],
        "GPIO Zero",
        "Raspberry Pi 5: chiếc máy tính tí hon làm được những gì?",
        "Raspberry Pi 5: máy tính tí hon điều khiển được mạch điện",
        "Raspberry Pi 5 là máy tính một bo mạch chạy Linux. Tìm hiểu nó làm được gì, cách cài đặt và lập trình GPIO bằng Python với GPIO Zero, ứng dụng và gợi ý đồ án.",
        "#RaspberryPi #RaspberryPi5 #Python",
        {"long_hook": "Chiếc máy tính Raspberry Pi 5 nhỏ xíu này giúp bạn làm được những gì?",
         "short_hook": "Bạn có biết chiếc máy tính Raspberry Pi này điều khiển được cả mạch điện?",
         "long_thumb": "CẢ THẾ GIỚI", "short_thumb": "GỌN TRONG TAY"},
        "screen",
        [
            beat("mo-dau", "Máy tính thật trên một bo mạch",
                 "Cắm màn hình để làm việc, gắn camera để quan sát, chạy máy chủ tại nhà, và vẫn bật tắt được từng bóng đèn.",
                 scene("hub", it("screen", "Làm việc", "Hai màn hình 4K"), it("camera", "Camera", "Hai cổng camera", "gắn"),
                       it("server", "Máy chủ", "Chạy tại nhà", "chạy"), it("bulb", "Mạch điện", "Hàng 40 chân", "và"))),
            beat("lam-duoc", "Raspberry Pi 5 là gì?",
                 "Raspberry Pi 5 là một máy tính hoàn chỉnh. Nó có bộ xử lý bốn nhân 2.4 gi ga héc và chạy hệ điều hành Linux. Wi-Fi, Bluetooth và cổng mạng dây đều có sẵn. Điểm khác máy tính thường là hàng 40 chân để nối với linh kiện điện tử.",
                 scene("cards", it("chip", "4 nhân 2.4 GHz", "Arm Cortex-A76"), it("code", "Chạy Linux", "Raspberry Pi OS", "và"),
                       it("wifi", "Đủ kết nối", "Wi-Fi, Bluetooth, LAN", "Wi-Fi"), it("link", "40 chân", "GPIO", "Điểm")),
                 short="Raspberry Pi 5 là máy tính bốn nhân chạy Linux, có sẵn chân cắm mạch điện.", keep=[0, 1, 3], cues=["chạy", "có"]),
            beat("lam-duoc", "Khác gì vi điều khiển?",
                 "Vi điều khiển thường chạy một chương trình và khởi động gần như tức thì. Còn Raspberry Pi chạy nhiều chương trình cùng lúc, mở được trình duyệt, xử lý hình ảnh và lưu nhiều dữ liệu. Đổi lại, nó tốn điện hơn và cần thời gian khởi động.",
                 scene("compare", it("chip", "Vi điều khiển", "Một chương trình, ít điện, bật là chạy", color="amber"),
                       it("screen", "Raspberry Pi", "Đa nhiệm, có màn hình, camera, mạng", "Còn", "green"))),
            beat("code", "Cài hệ điều hành",
                 "Trước khi dùng, bạn cần ghi hệ điều hành vào thẻ nhớ. Mở công cụ ghi thẻ của hãng và chọn đúng đời máy. Chọn hệ điều hành và thẻ nhớ. Điền sẵn tài khoản cùng Wi-Fi. Ghi xong thì lắp thẻ vào máy và cấp nguồn.",
                 scene("steps", it("download", "Mở Raspberry Pi Imager", "Chọn Raspberry Pi 5"),
                       it("memory", "Chọn hệ điều hành và thẻ", "Raspberry Pi OS, thẻ microSD", "Chọn hệ"),
                       it("key", "Đặt tài khoản, Wi-Fi", "Customisation", "Điền"),
                       it("bolt", "Ghi thẻ và khởi động", "Nguồn USB-C 5V 5A", "Ghi"))),
            beat("code", "Nút nhấn điều khiển đèn",
                 "Bạn viết code ngay trên máy bằng Python. Thư viện điều khiển chân đã cài sẵn. Tạo một đèn ở chân 17 và một nút ở chân 2. Rồi dặn rằng khi nhấn thì bật đèn, khi thả thì tắt. Dòng cuối giữ chương trình luôn chạy.",
                 code("""
from gpiozero import LED, Button
from signal import pause

led = LED(17)
button = Button(2)

button.when_pressed = led.on
button.when_released = led.off

pause()""",
                      st("button", "idle", hl=[0, 3, 4], say="Số chân theo GPIO, không theo vị trí", color="blue", fn="button", values=["Nhấn", "Thả"]),
                      st("button", "press", "Rồi", [6], "when_pressed: bật đèn", color="green", fn="button", values=["Nhấn", "Thả"]),
                      st("button", "loop", "khi thả", [7, 9], "pause() giữ chương trình chạy", fn="button", values=["Nhấn", "Thả"]), file="den.py"),
                 short="Với Python, bạn chỉ cần dặn khi nhấn nút thì bật đèn.", keep=[1]),
            beat("code", "Đèn tự sáng khi có người",
                 "Cũng với khuôn mẫu đó, thay nút nhấn bằng cảm biến chuyển động. Khi phát hiện chuyển động thì đèn bật. Khi không còn chuyển động thì đèn tắt. Vậy là xong một chiếc đèn hành lang tự động.",
                 code("""
from gpiozero import (
    MotionSensor, LED)
from signal import pause

pir = MotionSensor(4)
led = LED(16)

pir.when_motion = led.on
pir.when_no_motion = led.off

pause()""",
                      st("button", "motion", hl=[4, 5], say="Cảm biến chuyển động PIR", color="blue", fn="pir", values=["Có", "Không"]),
                      st("button", "motion", "Khi", [7, 8], "Có chuyển động là đèn sáng", color="green", fn="Chuyển động", values=["Có", "Không"]), file="pir.py")),
            beat("ung-dung", "Raspberry Pi trong đời sống",
                 "Người ta dùng Raspberry Pi làm máy tính học lập trình, trung tâm giải trí cho tivi, máy chủ lưu trữ trong nhà, và bộ điều khiển cho các hệ thống tự động.",
                 scene("cards", it("book", "Học lập trình", "Máy tính để bàn"), it("play", "Giải trí", "Phát phim 4K", "trung"),
                       it("server", "Máy chủ tại nhà", "Lưu trữ, web", "máy chủ"), it("gear", "Tự động hóa", "Điều khiển thiết bị", "và")),
                 short="Bạn dùng nó để học lập trình, xem phim hoặc làm máy chủ tại nhà.", keep=[0, 1, 2], cues=["xem", "làm"]),
            beat("do-an", "Gợi ý đồ án Raspberry Pi",
                 "Vài đồ án đáng làm: camera an ninh chụp ảnh khi có người, trung tâm nhà thông minh, rô bốt điều khiển qua mạng, và bảng thông tin treo tường.",
                 scene("cards", it("camera", "Camera an ninh", "Camera + PIR"), it("home", "Nhà thông minh", "Trung tâm điều khiển", "trung"),
                       it("car", "Rô bốt", "Điều khiển qua mạng", "rô"), it("chart", "Bảng thông tin", "Dashboard", "và")),
                 short="Đồ án gợi ý là camera an ninh, nhà thông minh và rô bốt.", keep=[0, 1, 2], cues=["nhà", "rô"]),
            beat("do-an", "Ví dụ: camera an ninh",
                 "Với camera an ninh, cảm biến phát hiện có người đi qua. Chương trình Python ra lệnh cho camera chụp ảnh. Ảnh được lưu lại và bạn có thể gửi thông báo qua mạng.",
                 scene("flow", it("eye", "Cảm biến PIR", "Phát hiện người"), it("code", "Python", "Xử lý sự kiện", "Chương"),
                       it("camera", "Camera", "Chụp ảnh", "chụp"), it("bell", "Thông báo", "Gửi qua mạng", "gửi"))),
            beat("do-an", "Hai điều cần nhớ",
                 "Chân tín hiệu của Raspberry Pi chỉ chịu 3.3 vôn. Đưa thẳng 5 vôn vào có thể làm hỏng máy. Ngoài ra, muốn đọc cảm biến tương tự, bạn cần gắn thêm một chip chuyển đổi bên ngoài.",
                 scene("compare", it("warn", "Chỉ 3.3V", "Không đưa 5V vào chân GPIO", color="red"),
                       it("gauge", "Cần ADC ngoài", "Ví dụ MCP3008 để đọc biến trở", "Ngoài", "amber"))),
            beat("ket", "Khám phá Raspberry Pi",
                 "Khi dự án cần cả sức mạnh máy tính lẫn khả năng điều khiển mạch, Raspberry Pi là lựa chọn rất đáng thử. Đăng ký kênh để xem bài tiếp theo.",
                 outro("Máy tính chạy Linux", "Cài bằng Raspberry Pi Imager", "Điều khiển GPIO bằng Python", "GPIO chỉ chịu 3.3V")),
        ],
        vendor="Raspberry Pi", board=("Pi 5", "pi"), video_tags=["Raspberry Pi", "Raspberry Pi 5", "Python", "GPIO Zero", "IoT"],
    )

    nrf = lesson(
        "nrf52", "Nguồn: Nordic, Zephyr",
        [("nRF52840", "https://www.nordicsemi.com/Products/nRF52840"),
         ("nRF Connect SDK", "https://www.nordicsemi.com/Products/Development-software/nRF-Connect-SDK"),
         ("Zephyr, Blinky", ZEPHYR + "samples/basic/blinky/README.html"),
         ("Zephyr, Beacon", ZEPHYR + "samples/bluetooth/beacon/README.html"),
         ("Zephyr, nRF52840 DK", ZEPHYR + "boards/nordic/nrf52840dk/doc/index.html")],
        "nRF52840",
        "nRF52840: chip Bluetooth tiết kiệm pin cho thiết bị đeo",
        "nRF52: con chip Bluetooth chạy pin bền bỉ",
        "nRF52840 thuộc họ nRF52 của Nordic Semiconductor. Tìm hiểu chip Bluetooth năng lượng thấp này làm được gì, cách lập trình với nRF Connect SDK và Zephyr, ứng dụng và gợi ý đồ án.",
        "#nRF52 #nRF52840 #Bluetooth",
        {"long_hook": "Làm sao chip nRF52 giúp thiết bị Bluetooth của bạn chạy pin lâu mà không cần sạc liên tục?",
         "short_hook": "Bạn chưa biết vì sao thiết bị Bluetooth chạy pin hay dùng chip nRF52?",
         "long_thumb": "ÍT HAO ĐIỆN", "short_thumb": "GỌN NHẸ"},
        "bt",
        [
            beat("mo-dau", "Nhỏ, không dây và ít tốn điện",
                 "Vòng đeo tay, cảm biến cửa hay thẻ định vị đồ vật đều cần gửi dữ liệu không dây mà dùng thật ít năng lượng. Họ chip này sinh ra cho kiểu bài toán đó.",
                 demo(st("beacon", say="Gửi dữ liệu qua Bluetooth năng lượng thấp", color="blue"))),
            beat("lam-duoc", "nRF52 là gì?",
                 "nRF52 là họ chip không dây của hãng Nordic. Ta xem con chip tiên tiến nhất của họ này. Nó có bộ xử lý 32 bit, bộ nhớ chương trình khá rộng, và mạch quản lý nguồn giúp tiêu thụ rất ít năng lượng.",
                 scene("hub", it("chip", "nRF52840", "Nordic Semiconductor"), it("gear", "64 MHz", "Arm Cortex-M4F", "Nó"),
                       it("memory", "1 MB Flash", "256 KB RAM", "bộ nhớ"), it("battery", "Ít tốn điện", "Quản lý nguồn thích ứng", "và")),
                 short="nRF52 là họ chip không dây được thiết kế để tốn rất ít điện.", keep=[0, 3], cues=["tốn"]),
            beat("lam-duoc", "Nhiều kiểu kết nối trong một chip",
                 "Thế mạnh chính là Bluetooth năng lượng thấp để nói chuyện với điện thoại. Chip còn hỗ trợ mạng lưới nhiều thiết bị cho nhà thông minh. Thêm vào đó là giao tiếp chạm gần để ghép đôi nhanh, cùng cổng USB.",
                 demo(st("link", "both", say="Bluetooth Low Energy", icon="phone", label="Điện thoại", tone="blue", color="blue"),
                      st("link", "both", "Chip", say="Thread, Zigbee, Matter, Bluetooth Mesh", icon="home", label="Nhà thông minh", tone="green", color="green"),
                      st("link", "in", "Thêm", say="NFC-A và USB", icon="key", label="Chạm để ghép đôi", tone="purple", color="purple")),
                 short="Nó kết nối điện thoại qua Bluetooth và vào được mạng nhà thông minh.", keep=[0, 1], cues=["vào"]),
            beat("lam-duoc", "Bí quyết để pin bền",
                 "Thiết bị loại này thường ngủ gần như suốt ngày. Thỉnh thoảng nó thức dậy thật nhanh, phát một gói tin ngắn rồi ngủ tiếp. Phần lớn thời gian trôi qua ở trạng thái nghỉ nên pin dùng được lâu.",
                 demo(st("sleep", say="Ngủ lâu, thức ngắn để phát tin", color="purple", wake="bt"))),
            beat("code", "Công cụ lập trình",
                 "Hãng cung cấp bộ công cụ xây trên một hệ điều hành thời gian thực mã nguồn mở. Bạn cài bộ công cụ cùng tiện ích cho trình soạn thảo. Mở một ví dụ có sẵn. Biên dịch cho đúng bo mạch. Cuối cùng nạp xuống bo.",
                 scene("steps", it("download", "Cài nRF Connect SDK", "Dựa trên Zephyr RTOS"),
                       it("code", "Mở ví dụ mẫu", "nRF Connect for VS Code", "Mở"),
                       it("gear", "Biên dịch", "west build -b nrf52840dk/nrf52840", "Biên"),
                       it("usb", "Nạp xuống bo", "west flash", "Cuối"))),
            beat("code", "Nháy đèn theo kiểu hệ điều hành",
                 "Trong ví dụ mẫu, vị trí chân đèn được lấy từ tệp mô tả phần cứng của bo. Nhờ vậy cùng một đoạn code chạy được trên nhiều bo. Ta đặt chân làm ngõ ra. Sau đó vòng lặp đảo trạng thái đèn và cho tác vụ ngủ một giây.",
                 code("""
static const struct gpio_dt_spec
  led = GPIO_DT_SPEC_GET(
          DT_ALIAS(led0), gpios);

gpio_pin_configure_dt(&led,
    GPIO_OUTPUT_ACTIVE);

while (1) {
  gpio_pin_toggle_dt(&led);
  k_msleep(1000);
}""",
                      st("led", "setup", hl=[0, 1, 2], say="Lấy chân led0 từ devicetree", color="blue", state="led0"),
                      st("led", "setup", "Ta", [4, 5], "Đặt làm ngõ ra", color="blue"),
                      st("led", "blink", "Sau", [7, 8, 9], "Đảo trạng thái mỗi giây", color="green", half=1.0), file="main.c"),
                 short="Bạn lập trình bằng C, dựa trên nhiều ví dụ có sẵn của hãng.", keep=[2]),
            beat("code", "Biến bo mạch thành trạm phát tin",
                 "Giờ tới phần không dây. Lệnh đầu bật Bluetooth. Khi Bluetooth sẵn sàng, một hàm khác được gọi để bắt đầu phát quảng bá. Ví dụ mẫu phát đi địa chỉ một trang web. Mở ứng dụng quét trên điện thoại là bạn thấy được nó.",
                 code("""
static void bt_ready(int err) {
  bt_le_adv_start(
      BT_LE_ADV_NCONN_IDENTITY,
      ad, ARRAY_SIZE(ad),
      sd, ARRAY_SIZE(sd));
}

int main(void) {
  bt_enable(bt_ready);
  return 0;
}""",
                      st("beacon", "idle", hl=[8], say="Bật Bluetooth", color="blue"),
                      st("beacon", "", "Khi", [1, 2, 3, 4], "Phát quảng bá, không cần kết nối", color="green", msg="zephyrproject.org"), file="main.c")),
            beat("ung-dung", "Ứng dụng thực tế",
                 "Loại chip này hợp với thiết bị đeo theo dõi vận động, cảm biến và công tắc trong nhà thông minh, chuột và bàn phím không dây, cùng thẻ gắn trên đồ vật để dễ tìm lại.",
                 scene("cards", it("watch", "Thiết bị đeo", "Theo dõi vận động"), it("home", "Nhà thông minh", "Cảm biến, công tắc", "cảm"),
                       it("game", "Phụ kiện không dây", "Chuột, bàn phím", "chuột"), it("eye", "Thẻ tìm đồ", "Beacon", "cùng")),
                 short="Nó hợp với vòng đeo tay, cảm biến trong nhà và phụ kiện không dây.", keep=[0, 1, 2], cues=["cảm", "phụ"]),
            beat("do-an", "Gợi ý đồ án với nRF52",
                 "Bạn thử làm máy đếm bước chân, nhiệt kế gửi số liệu lên điện thoại, hệ thống điểm danh bằng sóng Bluetooth, hoặc bàn phím không dây tự chế.",
                 scene("cards", it("watch", "Đếm bước chân", "Cảm biến gia tốc"), it("thermo", "Nhiệt kế", "Xem trên điện thoại", "nhiệt"),
                       it("check", "Điểm danh", "Beacon BLE", "hệ"), it("code", "Bàn phím", "Không dây", "hoặc")),
                 short="Có thể làm máy đếm bước, nhiệt kế không dây hoặc hệ thống điểm danh.", keep=[0, 1, 2], cues=["nhiệt", "hệ"]),
            beat("do-an", "Ví dụ: điểm danh trong lớp",
                 "Đặt một trạm phát trong phòng học, liên tục phát mã của lớp. Điện thoại sinh viên ở gần thu được mã đó. Ứng dụng gửi mã kèm tài khoản lên máy chủ để ghi nhận có mặt.",
                 scene("flow", it("bt", "Beacon", "Phát mã lớp"), it("phone", "Điện thoại", "Thu mã ở gần", "Điện"),
                       it("server", "Máy chủ", "Ghi nhận có mặt", "Ứng"), note="Nên đổi mã định kỳ để hạn chế điểm danh hộ")),
            beat("do-an", "Lưu ý trước khi chọn",
                 "Chip này không có Wi-Fi. Nếu thiết bị phải tự lên mạng, bạn cần một trạm trung chuyển hoặc chọn loại chip khác. Bù lại, với đồ chạy pin nói chuyện qua điện thoại thì đây là thế mạnh của nó.",
                 scene("compare", it("battery", "nRF52840", "Bluetooth LE, Thread, Zigbee. Hợp đồ chạy pin", color="blue"),
                       it("wifi", "Cần Wi-Fi?", "Dùng trạm trung chuyển hoặc chip có Wi-Fi", "Nếu", "amber"))),
            beat("ket", "Khi nào chọn nRF52?",
                 "Hãy nghĩ tới nRF52 khi bạn cần một thiết bị nhỏ, không dây và chạy pin lâu. Đăng ký kênh để xem bài tiếp theo.",
                 outro("Bluetooth năng lượng thấp", "Hỗ trợ Thread và Zigbee", "Lập trình với nRF Connect SDK", "Hợp thiết bị chạy pin")),
        ],
        vendor="Nordic Semiconductor", board=("nRF52", "nrf"), video_tags=["nRF52", "nRF52840", "Bluetooth LE", "Zephyr", "IoT"],
    )
    return [stm32, pico, uno, pi5, nrf]
