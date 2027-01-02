"""Phần mở rộng bài Arduino Uno."""

from mo_rong import S

LESSON = "arduino-uno"

DOC = "https://docs.arduino.cc/"
SOURCES = [
    ("Arduino, Built-in Examples", DOC + "built-in-examples/"),
    ("Arduino, Language Reference", DOC + "language-reference/"),
    ("Arduino, Digital Pins", DOC + "learn/microcontrollers/digital-pins/"),
    ("Arduino, Basics of PWM", DOC + "learn/microcontrollers/analog-output/"),
    ("Arduino, Memory Guide", DOC + "learn/programming/memory-guide/"),
    ("Arduino, Servo Motor Basics", DOC + "learn/electronics/servo-motors/"),
]

MON = "Serial Monitor 9600"


def extend(x):
    x.after("Những chân cắm trên bo")
    x.show(
        "Ba loại bộ nhớ trong chip",
        "Vì sao rút cáp ra rồi cắm lại, bo vẫn chạy đúng chương trình cũ? Vì chương trình nằm trong 32 ki lô bai bộ nhớ chương trình, giống cuốn sổ công thức cất trong tủ. "
        "| Khi chạy, các con số đang tính được ghi vào 2 ki lô bai bộ nhớ tạm. Nó như tấm bảng nháp, mất điện là xóa sạch. "
        "| Muốn giữ lại một cài đặt sau khi tắt nguồn, bạn ghi vào 1 ki lô bai bộ nhớ lưu trữ.",
        "hub",
        ("book", "Flash 32KB", "Giữ chương trình"),
        ("memory", "SRAM 2KB", "Biến đang dùng"),
        ("download", "EEPROM 1KB", "Lưu cài đặt"),
    )
    x.show(
        "Chip đo điện áp bằng cách nào?",
        "Bên trong chip có một bộ chuyển đổi dùng chung cho sáu chân tương tự. Nó lần lượt chọn chân cần đo. "
        "| Hãy hình dung dải từ 0 đến 5 vôn là một cầu thang 1024 bậc, mỗi bậc cao khoảng 4,9 mi li vôn. "
        "| Mỗi lần đo mất khoảng 100 mi crô giây. "
        "| Kết quả là số thứ tự của bậc ứng với điện áp. Lát nữa bạn sẽ đổi số này lại thành vôn.",
        "flow",
        ("link", "Chọn chân", "A0 đến A5"),
        ("chart", "1024 bậc", "Khoảng 4,9 mV mỗi bậc"),
        ("clock", "Chuyển đổi", "Khoảng 100 µs"),
        ("counter", "Trả về số", "0 đến 1023"),
        note="Chân tương tự còn trống cũng dùng được như chân số",
    )
    x.demo(
        "Bật tắt thật nhanh để chỉnh độ sáng",
        "Chân số chỉ biết hai mức là 0 vôn và 5 vôn. Để đèn sáng vừa phải, chip bật tắt chân ấy khoảng 490 lần mỗi giây, nhanh đến mức mắt bạn chỉ thấy ánh sáng đều. "
        "| Đặt giá trị 127 thì đèn bật một nửa thời gian, còn 255 thì bật suốt. Bộ định thời trong chip tự giữ nhịp này. "
        "| Cùng cách đó, bạn chỉnh được tốc độ động cơ, nhưng phải qua một linh kiện đóng cắt chịu dòng lớn.",
        S("led", "PWM 490 Hz, riêng chân 5 và 6 là 980 Hz", "dim", color="blue", state="analogWrite(pin, v)"),
        S("tasks", "Timer giữ xung, chương trình chạy tiếp", color="teal",
          rows=[["Timer", "Giữ nhịp xung PWM"], ["CPU", "Chạy lệnh tiếp theo"]]),
        S("motor", "Động cơ cần transistor hoặc mạch công suất", color="orange"),
    )
    x.demo(
        "Giao tiếp và phản ứng tức thì",
        "Bo trò chuyện với máy tính qua chân 0 và chân 1. Dữ liệu đi nối đuôi nhau như đoàn người qua cửa hẹp. "
        "| Với kiểu giao tiếp hai dây trên chân A4 và A5, nhiều cảm biến và màn hình dùng chung một đường. Mỗi thiết bị có địa chỉ riêng, nên chỉ thiết bị được gọi mới trả lời. "
        "| Còn chân 2 và chân 3 nhận được ngắt. Nó giống tiếng chuông cửa: chip tạm dừng việc đang làm để xử lý ngay.",
        S("link", "UART: chân 0 nhận, chân 1 gửi", "both", color="teal", icon="screen", label="Máy tính"),
        S("i2c", "I2C: A4 là SDA, A5 là SCL", "addr", color="purple"),
        S("irq", "Ngắt ngoài trên chân 2 và 3", "attach", color="amber", isr="Hàm xử lý ngắt", main="loop()"),
    )

    x.after("Nạp chương trình đầu tiên")
    x.show(
        "Chuẩn bị gì để thực hành?",
        "Để thực hành, trước hết bạn cần bo cắm thử và một bó dây nối, giúp lắp mạch mà không cần hàn. "
        "| Tiếp theo là đèn LED, mỗi đèn đi kèm một điện trở 220 ôm để hạn dòng. "
        "| Thêm nút nhấn, điện trở và biến trở loại 10 ki lô ôm. "
        "| Code mẫu có sẵn trong mục ví dụ của phần mềm. Các đoạn sắp tới đều được rút gọn từ đó.",
        "cards",
        ("link", "Bo cắm thử", "Kèm dây nối"),
        ("bulb", "Đèn LED", "Điện trở 220 Ω"),
        ("gauge", "Nút và biến trở", "Loại 10 kΩ"),
        ("code", "Ví dụ có sẵn", "File > Examples"),
    )
    x.show(
        "Nối mạch nút nhấn và đèn",
        "Hãy rút cáp USB trước khi cắm dây. Nối chân 13 qua điện trở 220 ôm tới chân dài của đèn LED, rồi nối chân ngắn về chân mát. "
        "| Với nút nhấn, một bên nối lên 5 vôn, bên kia nối vào chân 2. "
        "| Từ chân 2, gắn thêm điện trở 10 ki lô ôm xuống mát để giữ mức thấp khi thả nút. "
        "| Cuối cùng, nhớ rằng mọi chương trình Arduino có hai phần: phần cài đặt chạy một lần, phần lặp chạy mãi.",
        "steps",
        ("bulb", "Nối đèn LED", "13 > 220 Ω > chân dài; chân ngắn > GND"),
        ("button", "Nối nút nhấn", "Giữa 5V và chân 2"),
        ("check", "Thêm điện trở kéo xuống", "10 kΩ từ chân 2 về GND"),
        ("code", "Nhận ra hai phần code", "setup() chạy một lần, loop() lặp mãi"),
    )

    x.after("Nhấn nút để bật đèn")
    x.code(
        "Bớt một điện trở khi nối nút",
        "Có cách gọn hơn cho cùng việc đó. Bạn nối nút giữa chân 2 và chân mát, rồi bật điện trở kéo lên có sẵn trong chip. "
        "| Lúc này mức đọc bị đảo ngược: thả nút là mức cao, nhấn nút là mức thấp. "
        "| Vì vậy điều kiện cũng phải đảo lại. Đọc được mức cao thì tắt đèn, còn mức thấp thì bật đèn. Cách nối này chỉ cần hai sợi dây.",
        """
void setup() {
  pinMode(2, INPUT_PULLUP);
  pinMode(13, OUTPUT);
}
void loop() {
  int v = digitalRead(2);
  if (v == HIGH) {
    digitalWrite(13, LOW);
  } else {
    digitalWrite(13, HIGH);
  }
}""",
        S("irq", "Điện trở kéo lên trong chip", "pullup", [1], color="blue", r="Kéo lên 20–50 kΩ", v="5V"),
        S("button", "Nhấn nút: mức LOW", "press", [5], color="teal", fn="digitalRead(2)", values=["LOW", "HIGH"]),
        S("button", "Đảo điều kiện để bật đèn", "loop", [6, 7, 9], color="green", fn="v", values=["LOW", "HIGH"]),
        file="DigitalInputPullup.ino",
        part="Làm việc với nút nhấn",
    )
    x.code(
        "Đếm số lần nhấn nút",
        "Quay lại cách nối ban đầu để đếm số lần nhấn. Nếu cứ thấy mức cao là cộng, giữ nút một lúc sẽ ra hàng nghìn. "
        "| Mẹo là nhớ trạng thái trước đó. Chỉ khi nút vừa chuyển từ thấp lên cao, ta mới cộng thêm một. "
        "| Tiếp điểm cơ khí hay rung, nên chương trình chờ 50 mi li giây rồi mới ghi nhớ trạng thái mới. "
        "| Cứ sau bốn lần nhấn, phần dư bằng không và đèn sáng lên.",
        """
int n = 0, last = LOW;
void setup() {
  pinMode(13, OUTPUT);
}
void loop() {
  int now = digitalRead(2);
  if (now != last) {
    if (now == HIGH) n++;
    delay(50);
  }
  last = now;
  digitalWrite(13, n % 4 == 0);
}""",
        S("button", "Giữ nút: HIGH liên tục", "press", [5], color="blue", fn="now", values=["HIGH", "LOW"]),
        S("count", "Chỉ đếm lúc LOW lên HIGH", "", [6, 7], color="teal", icon="button", fn="n", start=1, every=1.2),
        S("serial", "Chờ hết rung tiếp điểm", "", [8, 10], color="amber", head="Trạng thái (minh họa)",
          out=["last=0 now=1 -> n=1", "cho 50 ms", "last=1 now=1 -> giu n", "last=1 now=0 -> giu n"]),
        S("led", "n chia hết cho 4: đèn sáng", "on", [5, 12], color="green"),
        file="StateChangeDetection.ino",
    )

    x.after("Xoay núm để chỉnh độ sáng")
    x.code(
        "Đổi số đo thành vôn",
        "Muốn biết điện áp thật ở chân A0, trước tiên hãy mở đường truyền về máy tính với tốc độ 9600 bit mỗi giây. "
        "| Chương trình đọc số đo rồi nhân với 5 chia 1023. Hãy giữ phần thập phân khi viết hai số này để phép tính không mất số lẻ. "
        "| Sau đó mở cửa sổ theo dõi trong phần mềm và chọn cùng tốc độ. Xoay núm, bạn sẽ thấy số vôn thay đổi theo.",
        """
void setup() {
  Serial.begin(9600);
}
void loop() {
  int raw = analogRead(A0);
  float volt = raw * (5.0/1023.0);
  Serial.println(volt);
}""",
        S("link", "Mở kết nối với máy tính", "both", [1], color="blue", icon="screen", label="Máy tính"),
        S("adc", "Nhân số đo với 5/1023 (minh họa)", "", [4, 5], color="amber", bits="10 bit", top=1023,
          fn="raw", src="gauge", trace="Điện áp chân A0 (minh họa)"),
        S("serial", "Tools > Serial Monitor (minh họa)", "", [6], color="green", head=MON,
          out=["1.24", "1.87", "2.50", "3.16", "3.92"]),
        file="ReadAnalogVoltage.ino",
        part="Đo lường và điều khiển",
    )
    x.code(
        "Bật đèn khi vượt ngưỡng",
        "Rất nhiều thiết bị tự động chỉ làm một việc: so số đo với một ngưỡng. Ở đây ngưỡng được đặt là 400. "
        "| Mỗi vòng lặp, chương trình đọc giá trị từ biến trở. "
        "| Hễ giá trị lớn hơn 400 thì đèn bật, còn lại thì đèn tắt. "
        "Thay biến trở bằng cảm biến ánh sáng hay độ ẩm, bạn đã có khung sườn cho đèn ngủ tự động hoặc máy tưới cây.",
        """
const int limit = 400;
void setup() {
  pinMode(13, OUTPUT);
}
void loop() {
  int v = analogRead(A0);
  if (v > limit) {
    digitalWrite(13, HIGH);
  } else {
    digitalWrite(13, LOW);
  }
}""",
        S("led", "Ngưỡng 400, đèn ở chân 13", "setup", [0, 2], color="blue", state="limit=400"),
        S("adc", "Đọc giá trị (minh họa)", "", [5], color="teal", bits="10 bit", top=1023,
          fn="v", src="gauge", trace="Giá trị biến trở (minh họa)"),
        S("level", "Trên 400 thì bật đèn (minh họa)", "", [6, 7, 9], color="amber", limit=400 / 1023,
          range=[0, 1023], fn="v", icon="bulb", names=["SÁNG", "TẮT"], trace="Ngưỡng 400 (minh họa)"),
        file="IfStatementConditional.ino",
    )
    x.code(
        "Xoay núm để quay động cơ",
        "Giờ thay đèn bằng động cơ quay theo góc. Bạn nạp thư viện có sẵn cho loại động cơ này. "
        "| Dây tín hiệu nối chân 9. Hãng khuyên cấp nguồn riêng cho động cơ, nhớ nối chung chân mát với bo. "
        "| Lệnh quy đổi kéo thang đo về khoảng từ 0 đến 180 độ. "
        "| Lệnh cuối gửi góc đó tới động cơ, rồi chờ 15 mi li giây để trục kịp quay tới.",
        """
#include <Servo.h>
Servo s;
void setup() {
  s.attach(9);
}
void loop() {
  int v = analogRead(A0);
  v = map(v, 0, 1023, 0, 180);
  s.write(v);
  delay(15);
}""",
        S("link", "Nạp thư viện Servo", "wait", [0, 1], color="blue", icon="gear", label="Servo"),
        S("link", "Nguồn riêng, nối chung GND", "out", [3], color="orange", icon="gear", label="Servo chân 9", tone="orange"),
        S("adc", "Quy đổi 0–1023 thành 0–180 (minh họa)", "", [6, 7], color="teal", bits="map()", top=180,
          fn="v (độ)", src="gauge", trace="Vị trí núm xoay (minh họa)"),
        S("servo", "Trục quay theo núm xoay", "", [8, 9], color="green"),
        file="Knob.ino",
    )
    x.code(
        "Nháy đèn mà không đứng chờ",
        "Lệnh chờ bắt cả chương trình đứng yên, nên có thể bỏ lỡ một lần nhấn nút. "
        "| Cách khác là xem đồng hồ của bo, vốn đếm số mi li giây từ lúc chạy. Biến lưu thời gian cần kiểu số lớn vì con số tăng rất nhanh. "
        "| Khi đã trôi qua đủ 1000 mi li giây, ta ghi lại mốc mới và đảo trạng thái đèn. "
        "| Nhờ vậy vòng lặp vẫn rảnh để làm việc khác, như vừa nấu cơm vừa thỉnh thoảng liếc đồng hồ.",
        """
unsigned long prev = 0;
int on = LOW;
void setup() {
  pinMode(13, OUTPUT);
}
void loop() {
  unsigned long now = millis();
  if (now - prev >= 1000) {
    prev = now;
    on = !on;
    digitalWrite(13, on);
  }
}""",
        S("irq", "delay() làm lỡ lần nhấn", "poll", [7], color="red"),
        S("serial", "millis() đếm ms từ lúc chạy", "", [0, 6], color="blue", head="now (minh họa)",
          out=["1000", "1250", "1500", "1750", "2000"]),
        S("led", "Đảo đèn mỗi 1000 ms", "blink", [7, 8, 9, 10], color="amber", half=1.0),
        S("tasks", "Vòng lặp không bị chặn", "", [5, 12], color="green",
          rows=[["Đèn LED", "Đảo mỗi giây"], ["Việc khác", "Ví dụ đọc nút"]]),
        file="BlinkWithoutDelay.ino",
    )
    x.show(
        "Bốn lỗi người mới hay gặp",
        "Nếu mạch chạy lạ, hãy soát bốn chỗ này. Không nạp được code thì kiểm tra lại bo và cổng đã chọn, đồng thời rút dây đang cắm ở chân 0 và chân 1. "
        "| Đèn sáng rất mờ thường do quên khai báo ngõ ra. "
        "| Nút tự nhảy lung tung là vì chân vào bị thả nổi, cần thêm điện trở kéo. "
        "| Còn muốn chỉnh độ sáng thì phải cắm đèn vào một trong sáu chân có dấu ngã.",
        "steps",
        ("usb", "Không nạp được", "Chọn đúng bo, cổng; để trống chân 0 và 1", "red"),
        ("bulb", "Đèn sáng mờ", "Thêm pinMode(pin, OUTPUT)", "amber"),
        ("button", "Nút nhảy lung tung", "Thêm trở kéo hoặc dùng INPUT_PULLUP", "orange"),
        ("pulse", "Không chỉnh được độ sáng", "Dùng chân 3, 5, 6, 9, 10 hoặc 11", "purple"),
        part="Sửa lỗi thường gặp",
    )

    x.after("Arduino Uno hợp với việc gì?")
    x.show(
        "Tình huống: ghi số liệu thí nghiệm",
        "Tài liệu của hãng nhắc tới việc thu số liệu cảm biến theo thời gian thực. Thử hình dung một buổi thí nghiệm theo dõi cốc nước nguội dần. "
        "Cảm biến nhiệt độ đặt trong cốc gửi điện áp về chân tương tự. "
        "| Mỗi giây một lần, Arduino đọc và đổi ra độ C theo công thức của cảm biến. "
        "| Kết quả được gửi qua cáp USB sang máy tính. "
        "| Học sinh lưu thành bảng và vẽ đồ thị.",
        "flow",
        ("thermo", "Cảm biến", "Đo nhiệt độ nước"),
        ("chip", "Arduino", "Đọc mỗi giây"),
        ("usb", "Gửi số liệu", "Qua cổng nối tiếp"),
        ("chart", "Máy tính", "Lưu và vẽ đồ thị"),
        note="Tình huống minh họa, dùng cảm biến chịu nước",
    )
    x.demo(
        "Tình huống: thử máy đếm sản phẩm",
        "Một xưởng nhỏ muốn thử ý tưởng đếm hộp trước khi đầu tư máy thật. Họ đặt một cảm biến chắn ngang lối hộp đi qua. "
        "| Mỗi hộp đi qua tạo một lần đổi trạng thái, và chương trình cộng thêm một, đúng như bài đếm nút nhấn. "
        "| Khi đủ số hộp cho một thùng, đèn và còi báo cho người đóng gói. "
        "Chạy thử vài buổi giúp họ phát hiện sớm chỗ đếm sót để sửa thiết kế.",
        S("link", "Cảm biến phát hiện hộp", "in", color="teal", icon="conveyor", label="Lối hộp đi qua"),
        S("count", "Đếm từng hộp (minh họa)", "", color="amber", icon="counter", fn="Số hộp", start=17, every=1.0),
        S("link", "Đủ một thùng thì báo", "out", color="green", icon="bell", label="Đèn và còi", tone="amber"),
    )

    x.after("Gợi ý đồ án nhập môn")
    x.show(
        "Đồ án gợi ý: đèn giao thông",
        "Với đèn giao thông, bạn cần ba đèn đỏ, vàng, xanh, mỗi đèn một điện trở. "
        "| Hãy thử từng đèn riêng lẻ trước. Sau đó viết thứ tự xanh, vàng, đỏ, mỗi màu giữ một khoảng thời gian. "
        "| Khi đã chạy ổn, thay lệnh chờ bằng cách xem đồng hồ để mạch vẫn nhận được nút nhấn. "
        "| Từ đó bạn mở rộng thêm nút cho người đi bộ, hoặc làm cả một ngã tư hai hướng.",
        "steps",
        ("bulb", "Chuẩn bị 3 đèn LED", "Đỏ, vàng, xanh kèm điện trở"),
        ("play", "Chạy theo thứ tự", "Xanh > vàng > đỏ"),
        ("clock", "Bỏ lệnh chờ", "Canh giờ bằng millis()"),
        ("button", "Mở rộng", "Nút đi bộ hoặc ngã tư"),
    )
    x.demo(
        "Đồ án gợi ý: cảm biến lùi xe",
        "Bài cảm biến lùi dùng một cảm biến siêu âm và một còi áp điện. Arduino kích cảm biến phát sóng, rồi đo thời gian tiếng vọng quay về. "
        "| Ví dụ mẫu lấy số mi crô giây chia 29 rồi chia 2 để ra xăng ti mét, vì sóng đi cả hai chiều. "
        "| Bạn in số đo ra máy tính trước, sau đó mới cho còi kêu dồn hơn khi vật lại gần. Muốn nâng cấp, hãy thêm dãy đèn báo khoảng cách.",
        S("link", "Phát xung kích, đo tiếng vọng", "both", color="teal", icon="wave", label="Cảm biến siêu âm"),
        S("serial", "Ví dụ Ping (minh họa)", "", color="blue", head=MON,
          out=["t = 2900 us", "2900 / 29 / 2 = 50 cm", "t = 1160 us", "1160 / 29 / 2 = 20 cm"]),
        S("level", "Gần vật cản thì kêu (minh họa)", "below", color="red", limit=0.4, range=[0, 100],
          unit=" cm", fn="Khoảng cách", icon="speaker", names=["KÊU", "IM"], trace="Khoảng cách (minh họa)"),
    )
    x.show(
        "Đồ án gợi ý: khóa cửa thẻ từ",
        "Khóa thẻ từ gồm đầu đọc thẻ, thẻ và động cơ kéo chốt cửa. Nhiều đầu đọc dùng mức 3,3 vôn, nên hãy xem tài liệu và dùng mạch chuyển mức khi cần. "
        "| Đầu đọc gửi mã thẻ về Arduino. "
        "| Chương trình so mã đó với danh sách cho phép. Lúc mới lắp, hãy in mã ra để thử. "
        "| Mã đúng thì động cơ mở chốt, chờ một lúc rồi khóa lại. Sau này có thể lưu danh sách thẻ vào bộ nhớ lưu trữ.",
        "flow",
        ("key", "Thẻ và đầu đọc", "RFID"),
        ("link", "Gửi mã thẻ", "Về Arduino"),
        ("chip", "So mã", "Danh sách cho phép"),
        ("door", "Mở chốt", "Servo, nguồn riêng"),
        note="Kiểm tra mức điện áp 3,3V hay 5V của đầu đọc",
    )
