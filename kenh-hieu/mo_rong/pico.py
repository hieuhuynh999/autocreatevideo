"""Mở rộng bài Raspberry Pi Pico. Ví dụ code dựa trên raspberrypi/pico-micropython-examples."""

from mo_rong import S

LESSON = "pico"

DS = "https://datasheets.raspberrypi.com/"
MP = "https://docs.micropython.org/en/latest/"
SOURCES = [
    ("Raspberry Pi, Pico-series Python SDK", DS + "pico/raspberry-pi-pico-python-sdk.pdf"),
    ("Raspberry Pi, Pico Datasheet", DS + "pico/pico-datasheet.pdf"),
    ("Raspberry Pi, RP2040 Datasheet", DS + "rp2040/rp2040-datasheet.pdf"),
    ("Raspberry Pi, Wi-Fi and Bluetooth on Pico W", DS + "picow/connecting-to-the-internet-with-pico-w.pdf"),
    ("MicroPython, Writing interrupt handlers", MP + "reference/isr_rules.html"),
    ("MicroPython, machine.I2C", MP + "library/machine.I2C.html"),
]


def extend(x):
    # ------------------------------------------------------------ làm được gì
    x.after("Raspberry Pi Pico là gì?")
    x.show("Bộ nhớ của Pico chia làm hai",
           "Hai nhân xử lý giống hai đầu bếp trong cùng căn bếp. Mỗi người nấu một món, với nhịp chạy tới 133 mê ga héc. "
           "Họ dùng chung mặt bàn là 264 ki lô bai bộ nhớ tạm. Muốn cùng sửa một công thức thì phải chờ nhau, nếu không sẽ ghi đè. "
           "| Còn tủ chứa là 2 mê ga bai bộ nhớ lưu trữ nằm cạnh chip. Code của bạn cất ở đó, mất điện vẫn còn.",
           "compare",
           ("memory", "Mặt bàn: 264 kB SRAM", "Hai nhân tới 133 MHz dùng chung, mất điện là mất", "teal"),
           ("book", "Tủ chứa: 2 MB Flash", "Nằm ngoài chip, giữ code cả khi mất điện", "amber"))

    x.after("Pico làm được gì?")
    x.demo("Bên trong bộ tạo xung",
           "Chân số chỉ biết bật hoặc tắt. Để làm đèn sáng vừa phải, bộ tạo xung bật tắt chân thật nhanh. Giống như mở vòi nước ngắt quãng, thời gian mở trong mỗi nhịp càng dài thì đèn càng sáng. "
           "| Mười sáu kênh này chia thành tám nhóm. Mỗi nhóm có một bộ đếm chung cho hai chân liền nhau, như chân 0 và chân 1. Vì vậy hai chân cùng nhóm luôn chung tần số, chỉ khác độ rộng xung.",
           S("led", "Xung càng rộng, đèn càng sáng", "dim", state="duty cycle", color="amber"),
           S("tasks", "8 nhóm PWM, mỗi nhóm 2 kênh", color="teal",
             rows=[["Nhóm 0", "Một bộ đếm 16 bit chung"], ["Kênh A · GP0", "Độ rộng xung riêng"], ["Kênh B · GP1", "Độ rộng xung riêng"]]))

    x.show("Bộ đo điện áp hoạt động ra sao",
           "Bộ đo điện áp giống một cây thước chia vạch. Nguồn đo có thể là điện áp từ 0 đến 3.3 vôn ở chân 26 đến 28, hoặc đi ốt đo nhiệt trong chip, vốn giảm áp khi nóng lên. "
           "| Phần cứng chia toàn dải thành hơn bốn nghìn mức. "
           "| Python trên Pico kéo giãn thang đó khoảng mười sáu lần cho giống các bo khác. Con số to hơn nhưng thước không chi tiết hơn.",
           "flow",
           ("thermo", "Nguồn tín hiệu", "GP26–GP28 hoặc đi ốt đo nhiệt"),
           ("chip", "ADC 12 bit", "0 đến 4095"),
           ("chart", "read_u16()", "Quy đổi 0 đến 65535"),
           note="Số đo nhảy nhẹ thì lấy trung bình nhiều lần đọc")

    x.show("Bộ vào ra lập trình được",
           "Mỗi bộ vào ra lập trình được như một thợ phụ chỉ thuộc chín thao tác. "
           "| Bốn thợ một nhóm dùng chung cuốn sổ 32 lệnh. Mỗi lệnh thường tốn đúng một nhịp, nên bạn tính trước được thời điểm tín hiệu đổi. "
           "| Nhân chính đặt dữ liệu vào hàng chờ bốn ô rồi đi làm việc khác. "
           "| Nhờ vậy Pico tạo thêm được cổng nối tiếp, thậm chí xuất hình ra màn hình. Lát nữa ta sẽ tự viết thử.",
           "steps",
           ("code", "Chỉ 9 loại lệnh", "set, jmp, wait, in, out và 4 lệnh khác"),
           ("clock", "Chung 32 lệnh mỗi khối", "Mỗi lệnh thường mất đúng 1 chu kỳ"),
           ("conveyor", "Hàng chờ FIFO", "4 ô mỗi chiều, vào trước ra trước"),
           ("screen", "Tự tạo giao tiếp mới", "UART, SPI, I2C, thẻ SD, VGA"))

    # ------------------------------------------------------------ code
    x.after("Cài đặt bằng cách kéo thả")
    x.show("Chuẩn bị trước khi viết code",
           "Trước khi thực hành, bạn chuẩn bị một bo Pico đã hàn chân cắm, một bảng cắm thử và cáp USB có truyền dữ liệu. "
           "| Thêm một đèn LED kèm điện trở hạn dòng, một nút nhấn và vài dây nối. "
           "| Trong trình soạn thảo, bấm vào góc dưới bên phải để chọn trình thông dịch của Pico. "
           "| Gõ thử một lệnh in chữ ở khung bên dưới. Thấy bo trả lời là bạn đã sẵn sàng.",
           "hub",
           ("usb", "Bo và cáp", "Cáp micro USB"),
           ("bulb", "Linh kiện", "LED, điện trở, nút nhấn"),
           ("gear", "Chọn trình thông dịch", "Góc dưới phải Thonny"),
           ("check", "Gõ thử", "print('Hello Pico!')"))

    x.show("Ba nguyên tắc nối dây an toàn",
           "Các chân tín hiệu của Pico làm việc cố định ở 3.3 vôn. Gặp linh kiện phát ra 5 vôn, bạn phải qua mạch chuyển mức. "
           "| Tổng dòng do các chân của chip cấp ra không được vượt 50 mi li am pe. Động cơ hay quạt phải đi qua mạch công suất có nguồn riêng và nối chung dây mát. "
           "| Ngõ ra 3.3 vôn trên bo chỉ nên tải dưới 300 mi li am pe. Hãy rút cáp mỗi lần thay đổi dây nối.",
           "cards",
           ("warn", "Mức 3,3 V", "Tín hiệu 5 V cần chuyển mức", "amber"),
           ("gear", "Tổng tối đa 50 mA", "Động cơ qua mạch công suất", "red"),
           ("bolt", "3V3(OUT) < 300 mA", "Chân số 36 trên bo", "blue"))

    x.after("Đọc nhiệt độ ngay trong chip")
    x.code("Cho đèn sáng dần rồi tối dần",
           "Nối đèn LED ngoài qua điện trở vào chân 15 như gợi ý của hãng, để chạy được cả bản có Wi-Fi. Ta tạo bộ phát xung với một nghìn xung mỗi giây. "
           "| Mỗi vòng lặp, mức sáng nhích một nấc. Chạm tới hai đầu thang thì đổi chiều. "
           "| Mức sáng được nhân với chính nó để phủ gần hết thang 16 bit. Ví dụ gốc của hãng chỉ chạy vài lượt, ở đây ta cho lặp mãi.",
           """
import time
from machine import Pin, PWM

pwm = PWM(Pin(15))
pwm.freq(1000)
duty, step = 0, 1

while True:
    duty += step
    if duty in (0, 255):
        step = -step
    pwm.duty_u16(duty * duty)
    time.sleep(0.001)""",
           S("led", "LED ngoài qua điện trở ở GP15", "setup", [3, 4], state="1000 Hz", color="blue"),
           S("count", "duty nhích từng nấc (hình chậm lại)", hl=[8, 9, 10], icon="gauge", fn="duty", every=0.6, start=1, color="amber"),
           S("led", "duty_u16 = duty × duty (hình chậm lại)", "dim", [11, 12], state="duty * duty", color="green"),
           file="pwm_fade.py", part="Điều khiển đèn và nút nhấn")

    x.code("Bắt nút nhấn bằng ngắt",
           "Nối nút nhấn giữa chân 2 và dây mát. Điện trở kéo lên trong chip giữ chân ở mức cao, nhấn nút thì chân xuống mức thấp. "
           "| Ta đăng ký một hàm ngắt, chạy ngay khi tín hiệu đi xuống. Ví dụ gốc in thẳng ra màn hình. "
           "| Ở đây hàm ngắt chỉ tăng bộ đếm và bật cờ cho thật ngắn. "
           "| Vòng lặp chính thấy cờ thì in số lần nhấn rồi xóa cờ.",
           """
from machine import Pin
count, pressed = 0, False
p2 = Pin(2, Pin.IN, Pin.PULL_UP)

def hit(pin):
    global count, pressed
    count += 1
    pressed = True
p2.irq(hit, Pin.IRQ_FALLING)
while True:
    if pressed:
        print(count)
        pressed = False""",
           S("irq", "Nút nối giữa GP2 và GND", "pullup", [2], r="Kéo lên trong chip 50–80 kΩ", v="3.3V", color="blue"),
           S("irq", "Pin.IRQ_FALLING: bắt sườn xuống", "falling", [8], color="amber"),
           S("irq", "Hàm ngắt nhận đúng 1 tham số: pin", "isr", [4, 5, 6, 7], isr="hit(pin)", main="while True:", color="orange"),
           S("irq", "Vòng lặp chính in kết quả", "handle", [10, 11, 12], isr="hit(pin)", main="while True:", color="green"),
           file="irq.py")

    x.code("Gửi chữ qua cổng nối tiếp",
           "Để thử cổng nối tiếp trên một bo, nối chân 8 sang chân 1 và chân 0 sang chân 9. Chân phát bên này luôn đi vào chân thu bên kia. Hai cổng phải đặt cùng tốc độ. "
           "| Cổng số 1 gửi đi một dòng chữ rồi chờ một phần mười giây. "
           "| Nếu cổng số 0 đã có dữ liệu, ta đọc về, đổi thành chữ và in ra. Khi nối sang bo khác, nhớ nối chung dây mát.",
           """
from machine import UART, Pin
import time

u1 = UART(1, baudrate=9600,
          tx=Pin(8), rx=Pin(9))
u0 = UART(0, baudrate=9600,
          tx=Pin(0), rx=Pin(1))
u1.write(b"hello world\\n")
time.sleep(0.1)
if u0.any() > 0:
    data = u0.read()
    print(data.decode("utf-8"))""",
           S("link", "Nối chéo TX sang RX, cùng 9600 baud", "both", [3, 4, 5, 6], icon="link", name="UART1", label="UART0", color="blue"),
           S("link", "Gửi từ GP8 sang GP1", "out", [7, 8], icon="download", name="UART1 · TX", label="UART0 · RX", tone="amber"),
           S("serial", "UART0 nhận đủ dòng chữ", hl=[9, 10, 11], head="Thonny Shell", out=["hello world"], color="green"),
           file="uart.py", part="Giao tiếp với thiết bị khác")

    x.code("Tìm và điều khiển màn hình nhỏ",
           "Giao tiếp hai dây cho nhiều thiết bị chung một đường truyền. Nối dây dữ liệu vào chân 8, dây nhịp vào chân 9 và cấp nguồn 3.3 vôn. Cả hai dây cần điện trở kéo lên, hay có sẵn trên mạch cảm biến. "
           "| Lệnh quét gọi lần lượt từng địa chỉ, như điểm danh, và in ra ai trả lời. "
           "| Tiếp theo xóa nền và viết chữ vào bộ đệm. Tới lệnh cuối, chữ mới hiện ra. Nhớ cài trước thư viện điều khiển màn hình lên bo.",
           """
from machine import Pin, I2C
from ssd1306 import SSD1306_I2C

i2c = I2C(0, scl=Pin(9),
          sda=Pin(8), freq=200000)
print(i2c.scan())

oled = SSD1306_I2C(128, 32, i2c)
oled.fill(0)
oled.text("Raspberry Pi", 5, 5)
oled.text("Pico", 5, 15)
oled.show()""",
           S("i2c", "GP8, GP9. Cần kéo lên 1–10 kΩ", "bus", [3, 4], color="teal"),
           S("i2c", "scan() liệt kê địa chỉ có trả lời", "addr", [5], color="amber"),
           S("serial", "Cần cài: mpremote mip install ssd1306", hl=[8, 9, 10, 11], head="OLED 128x32",
             out=["Raspberry Pi", "Pico"], color="green"),
           file="i2c_oled.py")

    x.code("Giao việc cho nhân thứ hai",
           "Muốn dùng nhân thứ hai, bạn gói công việc vào một hàm. Hàm này nhận số lần nháy và thời gian chờ. "
           "| Bên trong, đèn trên bo được bật rồi tắt, xong hết thì báo hoàn thành. "
           "| Dòng cuối khởi chạy hàm trên nhân còn lại, nháy mười lần, mỗi trạng thái giữ nửa giây. Chỉ có một luồng phụ chạy được cùng lúc. Nếu hai nhân sửa chung dữ liệu, hãy dùng khóa để lần lượt từng bên.",
           """
import time, _thread
from machine import Pin
def task(n, delay):
    led = Pin("LED", Pin.OUT)
    for i in range(n):
        led.high()
        time.sleep(delay)
        led.low()
        time.sleep(delay)
    print("done")

_thread.start_new_thread(
    task, (10, 0.5))""",
           S("led", "Hàm task nhận n và delay", "setup", [2, 3], state='Pin("LED")', color="blue"),
           S("led", "Bật 0,5 giây, tắt 0,5 giây", "blink", [4, 5, 6, 7, 8], half=0.5, color="green"),
           S("tasks", "Hai nhân chạy Python cùng lúc", hl=[11, 12], color="purple",
             rows=[["Nhân 0", "Chương trình chính vẫn rảnh"], ["Nhân 1", "task(10, 0.5)"]]),
           file="multicore.py", part="Chạy song song và sửa lỗi")

    x.code("Tự viết chương trình cho bộ vào ra",
           "Dòng đánh dấu trước hàm báo rằng đây là chương trình cho bộ vào ra. "
           "| Hai vòng lặp chỉ giúp viết gọn. Chúng sinh ra đúng chuỗi lệnh bật, chờ, tắt, chờ như ví dụ gốc. Số trong ngoặc vuông là số nhịp chờ thêm. "
           "| Ta nạp nó vào máy số 0, chạy hai nghìn nhịp mỗi giây ở chân 15. "
           "| Bật máy lên. Dù nhân chính nghỉ ba giây, đèn vẫn tự nháy cho tới khi bạn ra lệnh dừng.",
           """
import rp2, time
from machine import Pin
LOW = rp2.PIO.OUT_LOW
@rp2.asm_pio(set_init=LOW)
def blink():
    for v in (1, 0):
        set(pins, v) [31]
        for _ in range(4):
            nop() [31]
sm = rp2.StateMachine(0, blink,
    freq=2000, set_base=Pin(15))
sm.active(1)
time.sleep(3)""",
           S("led", "Chân ra bắt đầu ở mức thấp", "setup", [2, 3, 4], state="OUT_LOW", color="blue"),
           S("count", "Mỗi nửa chu kỳ dài 160 nhịp", hl=[5, 6, 7, 8], icon="pulse", fn="Nhịp (minh họa)", every=0.5, color="pink"),
           S("tasks", "Máy trạng thái 0 ở 2000 Hz", hl=[9, 10], color="teal",
             rows=[["Nhân chính", "Nạp chương trình"], ["PIO · máy 0", "Gắn với GP15"]]),
           S("led", "Hình chậm lại. Dừng bằng sm.active(0)", "blink", [11, 12], half=0.3, color="green"),
           file="pio_blink.py")

    x.show("Bốn lỗi người mới hay gặp",
           "Nếu máy báo không có thư viện phần cứng, nhiều khả năng code đang chạy trên máy tính. Hãy chọn lại trình thông dịch của Pico. "
           "| Đèn trên bản có Wi-Fi không sáng với chân 25, vì đèn nối qua chip không dây. Hãy gọi đèn bằng tên. "
           "| Số trong code là số chân tín hiệu, khác số thứ tự chân trên bo. Hãy đối chiếu sơ đồ chân. "
           "| Lỡ chương trình tự chạy bị kẹt, bấm tổ hợp phím dừng rồi xóa tệp đó.",
           "steps",
           ("cross", "ImportError: machine", "Chọn lại MicroPython (Raspberry Pi Pico)"),
           ("bulb", "Pin(25) trên Pico W", 'Dùng Pin("LED") hoặc LED ngoài'),
           ("book", "Nhầm số chân", "GP2 nằm ở chân vật lý số 4"),
           ("lock", "main.py bị kẹt", "Ctrl-C rồi os.remove('main.py')"))

    # ------------------------------------------------------------ ứng dụng
    x.after("Pico được dùng vào đâu?")
    x.show("Tình huống: bảng hiệu tự chỉnh sáng",
           "Thử hình dung một bảng hiệu nhỏ ở quầy cà phê. "
           "Cảm biến ánh sáng đo độ sáng xung quanh qua chân đo điện áp. "
           "| Pico lấy trung bình vài lần đo để bỏ qua lúc có người đi ngang che khuất. "
           "| Trời càng tối, chương trình càng giảm độ rộng xung cho đỡ chói. "
           "| Xung đi qua mạch công suất để lái dải đèn. Bạn cũng có thể dùng đồng hồ trong chip để tắt hẳn sau giờ đóng cửa.",
           "flow",
           ("eye", "Cảm biến sáng", "Đọc qua ADC"),
           ("chip", "Pico", "Lấy trung bình"),
           ("pulse", "Xung PWM", "Tối thì giảm sáng"),
           ("bulb", "Bảng hiệu", "Qua mạch công suất"),
           note="Tình huống minh họa. Đặt giờ bằng RTC().datetime()")

    x.demo("Tình huống: đếm sản phẩm trên băng chuyền",
           "Ở một xưởng đóng gói nhỏ, mỗi hộp đi qua cảm biến sẽ tạo một sườn xuống. Hàm ngắt cộng thêm một, kể cả khi chương trình đang bận. "
           "| Định kỳ, Pico gửi tổng số qua cổng nối tiếp về máy tính của quản lý. "
           "| Nếu số hộp trong một phút thấp hơn ngưỡng, đèn cảnh báo bật lên để báo băng chuyền đang chậm. Cảm biến công nghiệp điện áp cao cần mạch cách ly trước khi vào Pico.",
           S("count", "Mỗi hộp một lần ngắt (minh họa)", icon="conveyor", fn="Số hộp", every=0.8, start=120, color="teal"),
           S("serial", "Gửi tổng số qua UART (minh họa)", head="UART 9600", out=["COUNT 128", "COUNT 135", "COUNT 141"], color="blue"),
           S("level", "Chậm hơn ngưỡng thì cảnh báo", "below", limit=0.45, trace="Số hộp mỗi phút (minh họa)",
             fn="Hộp/phút", range=(0, 60), icon="bell", names=("CHẬM", "ỔN"), color="red"))

    # ------------------------------------------------------------ đồ án
    x.after("Ví dụ: dải đèn nhiều màu")
    x.demo("Các bước làm dải đèn màu",
           "Để tự làm gợi ý này, chuẩn bị một dải hoặc vòng đèn và nối dây dữ liệu vào chân 6 như ví dụ của hãng. "
           "| Chạy thử với độ sáng thấp, ví dụ gốc để ở một phần năm. Mỗi đèn nhận 24 bit màu, xếp theo thứ tự xanh lá, đỏ, xanh dương. "
           "| Chạy ổn rồi thì thêm hiệu ứng chạy đuổi và cầu vồng. Muốn mở rộng, gắn nút nhấn để đổi kiểu. Dải dài cần nguồn riêng, nối chung dây mát.",
           S("link", "Dây dữ liệu vào GP6", "out", icon="bulb", label="WS2812", color="blue"),
           S("strip", "brightness = 0.2, thứ tự màu G, R, B", "chase", n=16, color="amber"),
           S("strip", "Hiệu ứng rainbow_cycle()", n=16, color="pink"),
           part="Triển khai từng đồ án")

    x.show("Đồ án máy ghi nhiệt độ",
           "Với máy ghi nhiệt độ, hãy bắt đầu bằng cảm biến trong chip để thử phần mềm. "
           "| Sau đó gắn cảm biến nhiệt bên ngoài, kèm điện trở kéo lên 4.7 ki lô ôm trên dây dữ liệu. "
           "| Cứ vài phút, ghi thêm một dòng vào tệp trên bo rồi đóng tệp lại. "
           "| Cuối ngày, chép tệp về máy tính để vẽ biểu đồ. Bạn có thể thêm màn hình nhỏ hoặc cấp nguồn bằng ba viên pin tiểu nối tiếp.",
           "steps",
           ("thermo", "Thử với cảm biến trong chip", "machine.ADC(4)"),
           ("drop", "Gắn cảm biến ngoài DS18B20", "Kéo lên 4,7 kΩ, chờ 750 ms mỗi lần đo"),
           ("memory", "Ghi nối vào tệp", "Mở ở chế độ nối thêm: open('log.csv', 'a')"),
           ("chart", "Chép về máy tính", "mpremote fs cp :log.csv log.csv"))

    x.show("Đồ án trạm cảm biến qua mạng",
           "Trạm cảm biến cần bản Pico có Wi-Fi và một cảm biến. "
           "| Việc đầu tiên là kết nối vào mạng băng tần 2.4 gi ga héc và in địa chỉ mạng ra. "
           "| Tiếp theo, cho bo phục vụ một trang nhỏ hiện số đo, dựa trên ví dụ máy chủ của hãng. "
           "| Khi đã ổn, chuyển sang gửi số liệu lên máy chủ. Nhớ đóng phản hồi sau mỗi lần gửi và tự kết nối lại khi rớt mạng.",
           "flow",
           ("thermo", "Cảm biến", "Đọc định kỳ"),
           ("router", "Wi-Fi 2,4 GHz", "network.WLAN"),
           ("phone", "Trang web nội bộ", "webserver.py"),
           ("cloud", "Gửi lên máy chủ", "Gửi xong gọi close()"),
           note="Đồ án gợi ý. Bọc lệnh gửi trong try/except để tự nối lại")
