"""Phần mở rộng cho bài tổng quan Raspberry Pi 5."""

from mo_rong import S

LESSON = "raspberry-pi"

GZ = "https://gpiozero.readthedocs.io/en/stable/"
PI = "https://www.raspberrypi.com/documentation/"

SOURCES = [
    ("Raspberry Pi, RP1 I/O controller", PI + "computers/io-controllers.html"),
    ("GPIO Zero, Input devices", GZ + "api_input.html"),
    ("GPIO Zero, Advanced recipes", GZ + "recipes_advanced.html"),
    ("GPIO Zero, FAQ", GZ + "faq.html"),
    ("Raspberry Pi, Remote access", PI + "computers/remote-access.html"),
    ("Raspberry Pi, Camera software", PI + "accessories/camera-software.html"),
]


def extend(x):
    # ------------------------------------------------------------ làm được gì
    x.after("Raspberry Pi 5 là gì?")
    x.show(
        "Hai con chip chia nhau công việc",
        "Trên bo mạch, hai con chip chia nhau việc. Chip chính lo tính toán, vẽ đồ họa và giải mã video. "
        "| Hai chip nối với nhau bằng đường truyền tốc độ cao. "
        "| Chip thứ hai do chính hãng thiết kế, đóng vai người quản kho, trông coi cổng USB, cổng mạng dây, camera và các chân tín hiệu. "
        "| Vì thế lệnh bật đèn bạn viết phải đi qua người quản kho này rồi mới tới bóng đèn.",
        "flow",
        ("chip", "BCM2712", "Tính toán, đồ họa"),
        ("link", "PCIe 2.0 x4", "Cầu nối tốc độ cao"),
        ("gear", "RP1", "Quản lý vào ra"),
        ("bulb", "Thiết bị ngoài", "GPIO, USB, LAN, camera"),
        note="RP1: chip điều khiển vào ra do Raspberry Pi thiết kế",
    )
    x.show(
        "Bên trong hàng 40 chân",
        "Hàng 40 chân ấy chia thành bốn nhóm. Có 26 chân tín hiệu để bạn tùy ý dùng, đánh số từ 2 đến 27. "
        "| Bốn chân cấp nguồn cho linh kiện nhỏ, gồm hai chân 3.3 vôn và hai chân 5 vôn. "
        "| Tám chân nối đất giúp dòng điện có đường quay về. "
        "| Hai chân còn lại được dành riêng để nhận diện các bo mạch mở rộng cắm chồng lên trên.",
        "cards",
        ("code", "26 chân GPIO", "GPIO2 đến GPIO27"),
        ("bolt", "4 chân nguồn", "2 × 3.3V, 2 × 5V"),
        ("link", "8 chân GND", "Mức 0V"),
        ("key", "2 chân ID", "Dành cho bo HAT"),
    )
    x.demo(
        "Các chân biết nói chuyện với thiết bị",
        "Một số chân còn nói được ngôn ngữ riêng của thiết bị. Kiểu thứ nhất chỉ cần hai dây, một dây dữ liệu và một dây giữ nhịp, hợp với cảm biến hay đồng hồ thời gian thực. "
        "| Kiểu thứ hai thường dùng bốn dây, gửi và nhận trên hai dây riêng, hợp với màn hình nhỏ cần tốc độ cao. "
        "| Kiểu thứ ba là cổng nối tiếp để trao đổi với vi điều khiển khác.",
        S("i2c", "I2C: GPIO2 (SDA), GPIO3 (SCL)", "bus", color="teal"),
        S("link", "SPI: CLK, MOSI, MISO, CS", "both", icon="screen", label="Màn hình SPI", color="blue"),
        S("link", "UART: GPIO14 gửi, GPIO15 nhận", "both", icon="chip", label="Vi điều khiển", tone="orange", color="orange"),
    )
    x.after("Khác gì vi điều khiển?")
    x.demo(
        "Máy tự giữ mát và tự hẹn giờ dậy",
        "Chạy mạnh thì máy nóng lên. Từ 80 độ, bộ xử lý tự chậm dần để bớt nóng. "
        "| Nếu gắn quạt chính hãng, máy tự bật quạt ở mức 50 độ rồi tăng dần tới hết tốc lực ở 75 độ. "
        "| Máy còn có đồng hồ riêng. Sau khi chỉnh cấu hình, bạn hẹn giờ rồi cho máy nghỉ ở mức khoảng 3 mi li am pe. Đến giờ, máy tự bật lại.",
        S("level", "Giảm tốc từ 80°C, giới hạn 85°C", limit=0.75, range=(50, 90), unit="°C",
          fn="Nhiệt độ chip", icon="thermo", names=("GIẢM", "ỔN"), trace="Nhiệt độ chip (minh họa)", color="red"),
        S("motor", "Quạt: 30% ở 50°C, 100% ở 75°C", color="blue"),
        S("sleep", "RTC hẹn giờ bật lại, nghỉ khoảng 3 mA", wake="clock", color="purple"),
    )

    # ------------------------------------------------------------ code
    x.after("Cài hệ điều hành")
    x.show(
        "Chuẩn bị trước khi cắm dây",
        "Giờ bạn chuẩn bị một bảng cắm mạch, vài sợi dây, đèn LED, điện trở và nút nhấn. "
        "| Mở cửa sổ dòng lệnh và gõ lệnh xem sơ đồ chân. "
        "| Lưu ý số ghi trong code khác với thứ tự chân trên bo. Chân tín hiệu 17 nằm ở vị trí thứ 11. "
        "| Cuối cùng, tắt máy và rút nguồn rồi mới cắm dây. Cắm lệch một chân có thể làm hỏng máy.",
        "steps",
        ("bulb", "Gom linh kiện", "Breadboard, dây, LED, điện trở, nút"),
        ("screen", "Xem sơ đồ chân", "Gõ lệnh pinout trong Terminal"),
        ("eye", "Đối chiếu số chân", "GPIO17 = chân vật lý số 11"),
        ("warn", "Rút nguồn rồi cắm dây", "Kiểm tra lại trước khi cấp điện"),
    )
    x.demo(
        "Nối dây cho đèn và nút nhấn",
        "Với đèn LED, nối chân 17 qua một điện trở hạn dòng tới chân dài của đèn. Chân ngắn của đèn đi về chân nối đất. "
        "| Nút nhấn còn gọn hơn. Một bên nối vào chân 2, bên kia nối đất. Chân 2 có sẵn điện trở kéo lên 3.3 vôn, nên lúc thả nút thì ở mức cao. "
        "| Khi bạn nhấn, chân bị kéo xuống mức thấp và thư viện hiểu là nút đang được nhấn.",
        S("led", "GPIO17 → điện trở → LED → GND", "setup", state="GPIO17", color="amber"),
        S("irq", "GPIO2 có sẵn trở kéo lên, nối nút về GND", "pullup", r="Trở kéo lên 1.8 kΩ", v="3.3V", color="teal"),
        S("button", "Nhấn: chân xuống LOW", "press", fn="is_pressed", values=["True", "False"], color="green"),
    )
    x.after("Nút nhấn điều khiển đèn")
    x.show(
        "Hỏi liên tục hay chờ được báo?",
        "Có hai cách chính để biết nút được nhấn. Cách thứ nhất là hỏi đi hỏi lại trong vòng lặp, giống như cứ vài phút lại ra cửa ngó xem có khách không. Mải việc khác quá lâu thì khách đã đi mất. "
        "| Cách vừa dùng giống như lắp chuông cửa. Bạn dặn trước việc cần làm, và mỗi lần nhấn, việc đó tự chạy ở một luồng riêng, trong khi chương trình chính vẫn làm việc khác.",
        "compare",
        ("eye", "Hỏi liên tục", "while True + is_pressed: dễ hiểu, nhưng có thể lỡ lần nhấn", "amber"),
        ("bell", "Chờ sự kiện", "when_pressed: hàm được gọi trong luồng riêng mỗi lần nhấn", "green"),
    )
    x.after("Đèn tự sáng khi có người")
    x.code(
        "Chỉnh độ sáng của đèn",
        "Đèn cũng sáng mờ được. Ta khai báo cùng chân 17 bằng kiểu đèn chỉnh được độ sáng. "
        "| Đặt giá trị 0.5 thì đèn sáng một nửa. Thật ra chân vẫn bật tắt 100 lần mỗi giây, nhanh tới mức mắt chỉ thấy ánh sáng dịu đi. "
        "| Một lệnh khác làm đèn sáng dần rồi tối dần liên tục. Việc này chạy ngầm, nên cần dòng cuối để giữ chương trình.",
        """
from gpiozero import PWMLED
from time import sleep
from signal import pause

led = PWMLED(17)

led.value = 0.5
sleep(2)

led.pulse()
pause()""",
        S("led", "PWMLED nhận giá trị từ 0 đến 1", "setup", ["PWMLED(17)"], state="PWM 100 Hz", color="blue"),
        S("led", "value = 0.5: sáng một nửa", "on", ["0.5"], color="amber"),
        S("led", "pulse(): sáng dần, tối dần (minh họa)", "dim", ["pulse", "pause()"], state="0 → 1 → 0", color="teal"),
        file="do_sang.py", part="Đèn và cảm biến",
    )
    x.code(
        "Đo khoảng cách bằng sóng siêu âm",
        "Cảm biến siêu âm phát sóng rồi đo thời gian sóng dội về. Chân nhận tiếng vọng đứng trước, chân phát đứng sau. "
        "| Loại phổ biến trả tín hiệu 5 vôn, nên phải qua hai điện trở chia áp trước khi vào máy. "
        "| Ta đặt ngưỡng 0.3 mét. Vật lại gần hơn mức đó thì đèn bật, đi xa thì tắt, giống ý tưởng cảm biến lùi xe. Thư viện còn lọc qua 9 lần đo để số bớt nhảy.",
        """
from gpiozero import (
    DistanceSensor, LED)
from signal import pause

s = DistanceSensor(
    echo=23, trigger=24,
    threshold_distance=0.3)
led = LED(16)

s.when_in_range = led.on
s.when_out_of_range = led.off
pause()""",
        S("link", "TRIG: GPIO24, ECHO: GPIO23", "both", ["echo=23"], icon="wave", label="HC-SR04", color="blue"),
        S("serial", "ECHO 5V phải qua cầu chia áp", hl=["echo=23"], head="Cầu chia áp", color="red",
          out=["ECHO - 330Ω - GPIO23", "GPIO23 - 470Ω - GND", "5V còn khoảng 3V"]),
        S("level", "Gần hơn 30 cm thì bật đèn", "below", ["0.3", "when_in", "when_out"], limit=0.3, range=(0, 100),
          unit=" cm", fn="Khoảng cách", icon="bulb", trace="Khoảng cách (minh họa)", color="green"),
        file="khoang_cach.py",
    )
    x.code(
        "Đọc núm xoay qua chip chuyển đổi",
        "Chân của máy chỉ hiểu bật hoặc tắt. Để đọc núm xoay, ta thêm chip chuyển đổi 10 bit, cấp nguồn 3.3 vôn và nối bốn dây giao tiếp. "
        "| Mỗi giây, chương trình in ra số thô từ 0 đến 1023. "
        "| Thư viện cũng đổi sẵn số đó về khoảng từ 0 đến 1. Nối thẳng giá trị này vào đèn là bạn có núm vặn chỉnh độ sáng mà chẳng cần vòng lặp.",
        """
from gpiozero import (
    MCP3008, PWMLED)
from time import sleep
from signal import pause

pot = MCP3008(channel=0)
led = PWMLED(17)

for i in range(5):
    print(pot.raw_value)
    sleep(1)
led.source = pot
pause()""",
        S("serial", "Bật SPI trong raspi-config", hl=["MCP3008(ch"], head="MCP3008 → GPIO", color="blue",
          out=["VDD, VREF → 3.3V", "CLK → 11   DIN → 10", "DOUT → 9   CS  → 8"]),
        S("adc", "Số thô 0–1023 (minh họa)", hl=["for i", "raw_value"], fn="raw_value", src="gauge",
          bits="10 bit", top=1023, trace="Điện áp từ núm xoay (minh họa)", color="amber"),
        S("led", "led.source = pot: đèn theo núm xoay", "dim", ["led.source"], state="pot → led", color="green"),
        file="num_xoay.py",
    )
    x.code(
        "Xoay động cơ tới đúng góc",
        "Giờ tới chuyển động. Động cơ xoay góc có ba dây: nguồn, nối đất và tín hiệu. Nếu dùng nguồn riêng, hãy nối chung dây nối đất với máy. "
        "| Ta khai báo góc nhỏ nhất và lớn nhất. Mỗi 20 mi li giây, chân phát một xung, và độ rộng xung quyết định góc. "
        "| Gán 0 độ thì trục quay về một đầu. | Còn gán 180 độ thì quay sang đầu kia. Khi làm thật, hãy đo lại hai góc này.",
        """
from gpiozero import AngularServo
from time import sleep

servo = AngularServo(
    17, min_angle=0,
    max_angle=180)

while True:
    servo.angle = 0
    sleep(2)
    servo.angle = 180
    sleep(2)""",
        S("link", "Đỏ: nguồn, nâu: GND, cam: GPIO17", "out", ["AngularServo("], icon="gear", label="Servo", tone="orange", color="blue"),
        S("servo", "Xung 1–2 ms, lặp mỗi 20 ms", hl=["min_angle", "max_angle"], angle=90, color="teal"),
        S("servo", "angle = 0 (góc minh họa)", hl=["= 0"], angle=0, color="amber"),
        S("servo", "angle = 180 (góc minh họa)", hl=["angle = 180"], angle=180, color="green"),
        file="servo.py", part="Động cơ và mạng",
    )
    x.code(
        "Cho động cơ quay tới và lùi",
        "Động cơ quay tròn phải đi qua một mạch lái riêng, được cấp nguồn từ bộ pin. Tuyệt đối không nối thẳng động cơ vào chân tín hiệu. "
        "| Ta báo cho thư viện hai chân điều khiển chiều tới và chiều lùi. "
        "| Lệnh quay tới nhận tốc độ từ 0 đến 1, ở đây là một nửa. Sau 5 giây, động cơ đổi chiều quay lùi. Lát nữa hai động cơ sẽ thành một chiếc xe.",
        """
from gpiozero import Motor
from time import sleep

motor = Motor(forward=4,
              backward=14)

while True:
    motor.forward(0.5)
    sleep(5)
    motor.backward(0.5)
    sleep(5)""",
        S("link", "Pi → mạch cầu H → động cơ", "out", ["import Motor"], icon="chip", label="Mạch cầu H", tone="red", color="red"),
        S("tasks", "Hai chân điều khiển chiều quay", hl=["Motor(f", "backward=14"], color="blue",
          rows=[["GPIO4", "Chiều tới"], ["GPIO14", "Chiều lùi"]]),
        S("motor", "Tốc độ 0.5, đổi chiều mỗi 5 giây", hl=["forward(0.5)", "backward(0.5)"], color="orange"),
        file="dong_co.py",
    )
    x.code(
        "Đèn báo tình trạng mạng",
        "Thư viện còn coi kết nối mạng như một cảm biến. Ta tạo đèn xanh, đèn đỏ và một bộ dò mạng gửi tín hiệu hỏi thăm tới một trang web. "
        "| Cứ 10 giây kiểm tra một lần. Có hồi đáp thì đèn xanh sáng. "
        "| Đèn đỏ lấy trạng thái ngược lại của đèn xanh, nên mất mạng là đỏ lên. Đổi địa chỉ là bạn theo dõi được máy chủ trong nhà.",
        """
from gpiozero import (
    LED, PingServer)
from gpiozero.tools import negated
from signal import pause

green, red = LED(17), LED(18)
net = PingServer("google.com")

green.source_delay = 10
green.source = net
red.source = negated(green)
pause()""",
        S("link", "Gửi ping tới google.com", "both", ["PingServer(\""], icon="globe", label="Internet", color="blue"),
        S("count", "Có mạng: đèn xanh sáng (minh họa)", hl=["source_delay", "= net"], icon="globe", fn="Lần kiểm tra", start=1, every=1.5, color="green"),
        S("link", "Mất mạng: đèn đỏ sáng", "cut", ["negated(green)"], icon="globe", label="Mất kết nối", tone="red", color="red"),
        file="bao_mang.py",
    )
    x.show(
        "Bốn lỗi người mới hay gặp",
        "Mạch không chạy thì soát bốn lỗi sau. Đặt tên tệp trùng tên thư viện thì Python sẽ nạp nhầm chính tệp đó. Hãy đổi tên khác. "
        "| Thừa cặp ngoặc khi gán sự kiện khiến hàm chạy ngay một lần rồi thôi. Hãy bỏ ngoặc. "
        "| Đèn lóe lên rồi tắt thường do thiếu lệnh giữ chương trình. "
        "| Cuối cùng, thư viện chân đời cũ không hỗ trợ máy đời 5, hãy chuyển sang thư viện này.",
        "cards",
        ("code", "Trùng tên tệp", "Tránh gpiozero.py", "red"),
        ("cross", "Thừa dấu ngoặc", "led.on, bỏ ()", "amber"),
        ("clock", "Chạy xong là tắt", "Thêm pause()", "blue"),
        ("warn", "Thư viện cũ", "Bỏ RPi.GPIO", "purple"),
        part="Lỗi thường gặp",
    )

    # ------------------------------------------------------------ ứng dụng
    x.after("Raspberry Pi trong đời sống")
    x.show(
        "Kho tệp chung cho cả nhà",
        "Giả sử cả nhà muốn chung một kho ảnh. Bạn cắm ổ cứng vào cổng USB của máy và gắn nó cố định vào một thư mục. Nên dùng nguồn 5 am pe để cổng USB có đủ điện. "
        "| Tiếp theo, cài phần mềm chia sẻ tệp và tạo mật khẩu truy cập. "
        "| Khai báo thư mục cần chia sẻ trong tệp cấu hình. "
        "| Thế là máy tính cùng mạng mở được kho ảnh bằng tài khoản vừa tạo.",
        "steps",
        ("usb", "Gắn ổ cứng USB", "Gắn cố định vào /mnt/mydisk"),
        ("download", "Cài Samba", "sudo apt install samba"),
        ("key", "Khai báo thư mục", "/etc/samba/smb.conf"),
        ("home", "Mở từ máy khác", "Windows, macOS, Linux"),
    )
    x.show(
        "Quay lại quá trình cây lớn lên",
        "Muốn ghi lại cảnh cây lớn, bạn đặt camera cố định trước chậu. "
        "| Bộ hẹn lịch của hệ điều hành ra lệnh chụp theo chu kỳ, chẳng hạn mỗi phút một tấm. "
        "| Mỗi tấm được đặt tên theo ngày giờ để xếp đúng thứ tự. Muốn dừng, bạn chỉ cần xóa dòng hẹn lịch. "
        "| Sau cùng, ghép ảnh thành phim ngay trên máy. Ghép 10 ảnh cho mỗi giây thì một giờ chụp gói gọn trong 6 giây.",
        "flow",
        ("plant", "Đặt camera", "Cố định trước chậu cây"),
        ("clock", "Hẹn lịch chụp", "cron + rpicam-still"),
        ("memory", "Lưu theo giờ", "2026-12-30_0900.jpg"),
        ("play", "Ghép thành phim", "ffmpeg, 10 khung/giây"),
        note="Dựa trên hướng dẫn time-lapse của hãng",
    )

    # ------------------------------------------------------------ đồ án
    x.after("Ví dụ: camera an ninh")
    x.show(
        "Các bước dựng camera an ninh",
        "Để tự dựng, hãy làm từng bước. Máy đời 5 dùng cổng camera loại nhỏ 22 chân, nên cần đúng sợi cáp chuyển. Cắm cáp khi đã rút nguồn. "
        "| Chạy lệnh thử để chắc rằng camera có hình. "
        "| Sau đó viết code với thư viện camera thế hệ mới. Bài cũ hay dùng thư viện đời trước đã bị thay thế. "
        "| Chạy ổn rồi thì phát hình qua mạng hoặc thêm nhận diện người.",
        "steps",
        ("link", "Chọn đúng cáp", "Cáp Standard–Mini, đầu 22 chân"),
        ("camera", "Thử camera", "rpicam-hello"),
        ("code", "Viết code chụp ảnh", "Picamera2 + MotionSensor"),
        ("wifi", "Mở rộng", "Phát hình qua mạng, nhận diện vật thể"),
    )
    x.show(
        "Gợi ý: xe rô bốt điều khiển từ xa",
        "Với xe rô bốt, bạn cần khung xe hai bánh, mạch lái động cơ và bộ pin. "
        "| Bật truy cập từ xa để gõ lệnh từ máy tính khác mà không cần màn hình. "
        "| Kê xe lên cho bánh quay tự do, thử từng bánh rồi ghép lại. Thư viện lo việc phối hợp hai bánh khi xe rẽ. "
        "| Sau đó thêm cảm biến siêu âm để xe tự lùi, hoặc lái bằng điện thoại qua Bluetooth.",
        "flow",
        ("car", "Lắp phần cứng", "Khung xe, cầu H, pin"),
        ("remote", "Truy cập từ xa", "Bật SSH"),
        ("gear", "Thử hai bánh", "Robot(left, right)"),
        ("bt", "Nâng cấp", "Tránh vật cản, BlueDot"),
        note="Đồ án gợi ý. Động cơ phải đi qua mạch lái",
    )
    x.demo(
        "Gợi ý: trung tâm nhà thông minh",
        "Nhà thông minh nên bắt đầu từ một mô hình nhỏ trên bàn. Cảm biến chuyển động và nhiệt độ gửi tin về máy. "
        "| Chương trình áp dụng luật bạn đặt, ví dụ bật đèn khi có người hoặc theo khung giờ. Lúc hẹn giờ, nhớ chọn giờ địa phương vì mặc định là giờ quốc tế. "
        "| Hãy thử bằng đèn LED trước. Muốn đóng cắt thiết bị điện lưới, dùng ổ cắm điều khiển từ xa làm sẵn. Sau này thêm trang web để điều khiển từ điện thoại.",
        S("link", "Cảm biến gửi dữ liệu về", "in", icon="thermo", label="Cảm biến", color="teal"),
        S("tasks", "Luật tự động chạy song song", color="amber",
          rows=[["MotionSensor", "Có người thì bật đèn"], ["TimeOfDay", "utc=False: giờ địa phương"], ["PingServer", "Theo dõi thiết bị mạng"]]),
        S("link", "Dùng ổ cắm điều khiển từ xa làm sẵn", "out", icon="bulb", label="Ổ cắm thông minh", tone="orange", color="red"),
    )
