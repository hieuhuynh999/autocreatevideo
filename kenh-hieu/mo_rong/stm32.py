"""Mở rộng bài tổng quan STM32, dùng ví dụ HAL của STM32CubeF1 cho NUCLEO-F103RB."""

from mo_rong import S

LESSON = "stm32"

SOURCES = [
    ("STMicroelectronics, Datasheet STM32F103x8/xB (DS5319)",
     "https://www.st.com/resource/en/datasheet/stm32f103rb.pdf"),
    ("STMicroelectronics, UM1724 STM32 Nucleo-64",
     "https://www.st.com/resource/en/user_manual/um1724-stm32-nucleo64-boards-mb1136-stmicroelectronics.pdf"),
    ("STMicroelectronics, Ví dụ STM32CubeF1",
     "https://github.com/STMicroelectronics/STM32CubeF1/tree/master/Projects"),
    ("STMicroelectronics, Thư viện HAL STM32F1", "https://github.com/STMicroelectronics/stm32f1xx-hal-driver"),
    ("STMicroelectronics, AN4013 Giới thiệu timer STM32",
     "https://www.st.com/resource/en/application_note/an4013-introduction-to-timers-for-stm32-mcus-stmicroelectronics.pdf"),
    ("STMicroelectronics, STM32CubeMX vùng USER CODE",
     "https://dev.st.com/stm32cube-docs/stm32cubemx/6.19.0/en/docs/markup/CubeMX_UserManual/chapters/"
     "20_appendix_b_stm32cubemx_c_code_generation_design_choices_and_limitations.html"),
]

BTN = {"fn": "HAL_GPIO_ReadPin", "values": ["RESET", "SET"]}
IRQ = {"isr": "HAL_GPIO_EXTI_Callback", "main": "while (1)"}


def extend(x):
    # ------------------------------------------------------------ làm được gì
    x.after("Bên trong một con STM32F103")
    x.show("Bộ định thời tạo xung thế nào?",
           "Bộ định thời giống một người đếm nhịp. Nhịp của chip quá nhanh nên bộ chia làm nó chậm lại. "
           "| Bộ đếm tăng dần tới một mốc đã đặt rồi quay về không. Mốc này quyết định độ dài mỗi chu kỳ xung. "
           "| Khi số đếm còn dưới ngưỡng so sánh, chân ở mức cao, chạm ngưỡng thì xuống thấp. "
           "| Nâng ngưỡng lên, xung rộng ra và động cơ quay nhanh hơn.",
           "flow",
           ("clock", "Bộ chia", "Prescaler làm chậm nhịp"),
           ("counter", "Bộ đếm 16 bit", "Đếm tới ARR rồi về 0"),
           ("gauge", "Ngưỡng so sánh", "CNT < CCR thì mức cao"),
           ("pulse", "Xung PWM", "CCR lớn, xung rộng"))
    x.demo("Ngắt: chuông cửa cho bộ xử lý",
           "Muốn biết có khách không, bạn có thể thỉnh thoảng ra cửa ngó. Nhưng nếu đang bận mà khách gõ rất nhanh, bạn sẽ lỡ. "
           "| Ngắt giống chiếc chuông cửa. Tín hiệu trên chân vừa chuyển từ cao xuống thấp là phần cứng tự báo. "
           "| Bộ xử lý cất việc đang làm, xử lý nhanh rồi quay lại. Chip F103 có 16 mức ưu tiên để việc gấp được chen trước.",
           S("irq", "Hỏi vòng: dễ lỡ lần nhấn ngắn", "poll", color="red"),
           S("irq", "EXTI bắt cạnh xuống của tín hiệu", "falling"),
           S("irq", "NVIC: 16 mức ưu tiên", "attach", color="teal", isr="Hàm xử lý ngắt", main="main()"))

    x.after("Phần cứng làm thay cho bộ xử lý")
    x.show("Ba mức ngủ để tiết kiệm điện",
           "Lúc rảnh, chip có ba mức ngủ. Mức nhẹ nhất giống chợp mắt trên ghế: chỉ bộ xử lý nghỉ, các khối khác vẫn chạy và gọi dậy được. "
           "| Mức thứ hai dừng gần hết xung nhịp mà vẫn giữ dữ liệu trong bộ nhớ. Một lần nhấn nút hay chuông hẹn giờ là đủ đánh thức. "
           "| Mức sâu nhất tốn ít điện nhất, nhưng dữ liệu trong bộ nhớ chính bị mất, chỉ còn vùng dự phòng.",
           "cards",
           ("moon", "Ngủ nhẹ", "Sleep: chỉ CPU dừng", "blue"),
           ("battery", "Dừng", "Stop: giữ SRAM", "purple"),
           ("lock", "Chờ sâu", "Standby: mất SRAM", "pink"))

    # ------------------------------------------------------------ code
    x.after("Quy trình lập trình STM32")
    x.show("Cần chuẩn bị những gì?",
           "Các ví dụ sau dùng bo mạch mẫu của hãng gắn chip F103. Bo có sẵn mạch nạp và gỡ lỗi, khỏi phải mua rời. "
           "| Bạn chỉ cần sợi cáp USB đúng chuẩn để cấp nguồn và nạp code. "
           "| Trên bo đã có một đèn xanh lá và một nút nhấn cho mấy bài đầu. "
           "| Để đo điện áp, sắm thêm một biến trở, vài sợi dây và bo cắm thử.",
           "hub",
           ("chip", "NUCLEO-F103RB", "Có sẵn ST-LINK"),
           ("usb", "Cáp USB", "Type-A sang Mini-B"),
           ("button", "LED và nút", "LD2 (PA5), B1 (PC13)"),
           ("gauge", "Biến trở", "Kèm dây và bo cắm"))
    x.show("Đấu dây an toàn",
           "Nhớ rằng chân của bo làm việc ở mức 3.3 vôn. Hàng chân giống Arduino nhưng đừng mặc định chịu được 5 vôn. "
           "| Nối hai chân ngoài của biến trở vào 3.3 vôn và đất, chân giữa vào ngõ đo. "
           "| Khi nối cổng nối tiếp sang bo khác, chân phát bên này sang chân thu bên kia và chung đất. "
           "| Động cơ phải qua mạch công suất có nguồn riêng, vì mỗi chân chỉ chịu dòng rất nhỏ.",
           "flow",
           ("warn", "Mức 3,3 V", "Cẩn thận với mạch 5 V", "red"),
           ("gauge", "Biến trở", "3V3, GND, giữa vào A2"),
           ("link", "UART chéo dây", "TX sang RX, chung GND"),
           ("gear", "Động cơ", "Qua mạch công suất"),
           note="Giới hạn tuyệt đối mỗi chân: 25 mA")

    x.after("Nháy đèn với thư viện của hãng")
    x.code("Nhấn nút để bật đèn",
           "Giờ cho mạch nghe nút nhấn. Nút nối vào chân 13 cổng C, đặt làm ngõ vào. Lúc thả, chân ở mức cao. "
           "| Khi nhấn, chân xuống mức thấp và ta bật đèn. "
           "| Buông tay thì nhánh còn lại tắt đèn. Cách hỏi liên tục này dễ hiểu, nhưng nếu vòng lặp có lệnh chờ dài, bạn dễ lỡ một lần nhấn. Ngắt sẽ giải quyết chuyện đó.",
           """
// PC13: GPIO_MODE_INPUT
while (1) {
  if (HAL_GPIO_ReadPin(GPIOC,
      GPIO_PIN_13)
      == GPIO_PIN_RESET) {
    HAL_GPIO_WritePin(GPIOA,
      GPIO_PIN_5, GPIO_PIN_SET);
  } else {
    HAL_GPIO_WritePin(GPIOA,
      GPIO_PIN_5, GPIO_PIN_RESET);
  }
}""",
           S("button", "Thả nút: PC13 ở mức cao", "idle", [0, 2, 3], **BTN),
           S("button", "Nhấn nút: PC13 xuống thấp", "press", [4, 5, 6], color="green", **BTN),
           S("button", "Đèn sáng theo nút", "loop", [7, 8, 9], **BTN),
           file="main.c", part="Nút nhấn và ngắt")
    x.code("Đếm số lần nhấn bằng ngắt",
           "Để khỏi lỡ, chuyển chân nút sang chế độ ngắt cạnh xuống và bật ngắt đó trong công cụ cấu hình. "
           "| Mỗi lần nhấn, thư viện tự gọi hàm này. Hàm chỉ tăng biến đếm, dựng cờ rồi thoát ngay. "
           "| Vòng lặp chính thấy cờ thì hạ cờ và in số lần nhấn qua cổng nối tiếp, phần ta sẽ gặp ngay sau đây. Biến dùng chung cần khai báo sao cho luôn được đọc lại.",
           """
// PC13 EXTI13, <stdbool.h>
volatile bool pressed;
volatile int count;
void HAL_GPIO_EXTI_Callback(
    uint16_t GPIO_Pin) {
  count++;
  pressed = true;
}
// trong while (1)
if (pressed) {
  pressed = false;
  printf("%d\\r\\n", count);
}""",
           S("irq", "Bật EXTI line[15:10] trong NVIC", "falling", [0]),
           S("irq", "Hàm ngắt chỉ ghi nhận", "isr", [1, 2, 3, 4, 5, 6], **IRQ),
           S("irq", "printf: xem ví dụ UART_Printf", "handle", [9, 10, 11], color="teal", **IRQ),
           file="main.c")
    x.code("Hẹn giờ mà không phải đứng chờ",
           "Lệnh chờ giữ chân cả chương trình, còn bộ định thời tự đếm. Theo ví dụ của hãng, nhịp 64 mê ga héc được chia còn 10000 nhịp mỗi giây. "
           "| Đếm đủ 10000 nhịp là một giây. Hai số đều trừ một vì phần cứng đếm từ không. "
           "| Cho chạy kèm ngắt, cứ mỗi giây đèn lại đổi trạng thái, còn vòng lặp chính rảnh tay làm việc khác.",
           """
// TIM3 clock = 64 MHz
htim3.Init.Prescaler = 6400-1;
htim3.Init.Period = 10000-1;
HAL_TIM_Base_Init(&htim3);
HAL_TIM_Base_Start_IT(&htim3);

void
HAL_TIM_PeriodElapsedCallback(
    TIM_HandleTypeDef *htim) {
  HAL_GPIO_TogglePin(GPIOA,
                     GPIO_PIN_5);
}""",
           S("count", "64 MHz chia 6400 còn 10 kHz", "", [0, 1], fn="Nhịp (minh họa)", every=0.5, color="blue"),
           S("count", "10000 nhịp = 1 giây", "", [2, 3], fn="Chu kỳ (giây)", every=1.0, icon="counter"),
           S("led", "Đảo đèn mỗi giây", "blink", [4, 6, 7, 8, 9, 10], half=1.0, color="green"),
           file="main.c", part="Định thời, đo và giao tiếp")
    x.code("Chỉnh tốc độ bằng độ rộng xung",
           "Giờ dùng bộ định thời để tạo xung. Ví dụ của hãng cho đếm 2 triệu nhịp mỗi giây, mỗi chu kỳ 700 nhịp. "
           "| Lệnh khởi động đưa xung ra chân 0 cổng A. "
           "| Trong vòng lặp, ngưỡng so sánh đổi từng bước và quay chiều ở hai đầu. Động cơ qua mạch công suất sẽ nhanh dần rồi chậm dần. Nhớ nối chung đất giữa hai nguồn và thử ở mức thấp trước.",
           """
// TIM2: 2 MHz, Period = 699
int d = 0, s = 10;
HAL_TIM_PWM_Start(&htim2,
                  TIM_CHANNEL_1);
while (1) {
  d += s;
  if (d == 0 || d == 700) s = -s;
  __HAL_TIM_SET_COMPARE(&htim2,
      TIM_CHANNEL_1, d);
  HAL_Delay(20);
}""",
           S("count", "Mỗi chu kỳ đếm 700 nhịp", "", [0], fn="CNT (minh họa)", every=0.4, wrap=700, icon="counter", color="blue"),
           S("link", "Xung ra PA0 (chân A0)", "out", [2, 3], icon="gear", label="Mạch công suất", tone="orange", color="orange"),
           S("motor", "Đổi CCR để đổi tốc độ", "", [5, 6, 7, 8, 9], color="orange"),
           file="main.c")
    x.code("Đọc điện áp từ biến trở",
           "Tiếp theo là biến trở. Trước lần đo đầu, cho bộ chuyển đổi tự hiệu chỉnh để đo chính xác hơn. "
           "| Mỗi lượt, ta bắt đầu đo, chờ xong rồi lấy kết quả, một số từ 0 đến 4095. "
           "| Nhân 3300 rồi chia 4095 sẽ ra số mi li vôn, nếu điện áp tham chiếu là 3.3 vôn. Con số này là nền cho đồ án máy đo ở cuối bài.",
           """
// PA4 (A2): ADC1_IN4
HAL_ADCEx_Calibration_Start(
  &hadc1);
while (1) {
  HAL_ADC_Start(&hadc1);
  HAL_ADC_PollForConversion(
    &hadc1, 10);
  uint32_t v =
    HAL_ADC_GetValue(&hadc1);
  uint32_t mv = v * 3300 / 4095;
  HAL_ADC_Stop(&hadc1);
  HAL_Delay(100);
}""",
           S("tasks", "Tự hiệu chỉnh ADC một lần", "", [0, 1, 2], rows=[["PA4", "Chế độ analog"], ["ADC1", "Tự hiệu chỉnh"]], color="blue"),
           S("adc", "Giá trị 0 đến 4095 (minh họa)", "", [4, 5, 6, 7, 8], fn="v", src="gauge",
             trace="Điện áp biến trở (minh họa)"),
           S("serial", "Quy đổi ra mV (minh họa)", "", [9], head="Debug (minh họa)",
             out=["v  = 0     mv = 0", "v  = 2048  mv = 1650", "v  = 4095  mv = 3300"], color="green"),
           file="main.c")

    x.after("Gửi dữ liệu sang máy tính")
    x.code("Nhận lệnh từ máy tính",
           "Chiều ngược lại cũng dễ. Cổng nối tiếp số 2 đi chung cáp USB nên khỏi đấu dây. Ta dặn cổng nhận một ký tự bằng ngắt. "
           "| Ký tự tới, đèn bật nếu là số 1 và tắt với ký tự khác. "
           "| Dòng cuối rất dễ quên: phải dặn nhận tiếp, nếu không mạch chỉ nghe một lần. Hai bên cũng phải đặt cùng tốc độ truyền, chẳng hạn 9600 bit mỗi giây.",
           """
uint8_t rx;
HAL_UART_Receive_IT(&huart2,
                    &rx, 1);
void HAL_UART_RxCpltCallback(
    UART_HandleTypeDef *huart) {
  HAL_GPIO_WritePin(GPIOA,
    GPIO_PIN_5, rx == '1' ?
    GPIO_PIN_SET :
    GPIO_PIN_RESET);
  HAL_UART_Receive_IT(&huart2,
                      &rx, 1);
}""",
           S("link", "USART2 qua cổng COM ảo", "in", [0, 1, 2], icon="screen", label="Máy tính", name="USART2"),
           S("serial", "Gõ 1 để bật, 0 để tắt", "", [3, 4, 5, 6, 7, 8], head="UART Terminal",
             out=["> 1   (LED bat)", "> 0   (LED tat)", "> 1   (LED bat)"], color="green"),
           S("led", "Nhận tiếp lệnh kế", "blink", [9, 10], half=1.2, color="teal"),
           file="main.c")
    x.show("Lỗi hay gặp khi mới viết code",
           "Code biến mất sau khi sinh lại dự án là do viết ngoài vùng dành riêng. Hãy đặt code giữa hai dòng chú thích đánh dấu. "
           "| Tự viết tay mà chân im lặng thì kiểm tra xem đã bật xung nhịp cho cổng đó chưa. "
           "| Hàm ngắt không chạy thường do quên bật ngắt trong công cụ cấu hình hoặc gõ sai tên hàm. "
           "| Còn lệnh chờ trong hàm ngắt có thể gây treo, hãy đưa việc chờ ra vòng lặp chính.",
           "cards",
           ("code", "Mất code", "Viết trong USER CODE", "red"),
           ("clock", "Chân im lặng", "Bật clock cho cổng", "amber"),
           ("bell", "Ngắt không chạy", "Bật NVIC, đúng tên hàm", "orange"),
           ("warn", "Treo trong ngắt", "Tránh HAL_Delay", "pink"),
           part="Lỗi thường gặp và cách sửa")
    x.show("Hai lỗi khó đoán hơn",
           "Còn hai lỗi khó đoán hơn. Nhịp cấp cho bộ chuyển đổi của dòng F1 tối đa 14 mê ga héc. Khi tăng tốc chip, hãy chọn hệ số chia phù hợp trong phần cấu hình xung nhịp. "
           "| Lỗi kia ở cổng I2C. Thư viện yêu cầu dịch trái một bit địa chỉ 7 bit trong tài liệu cảm biến, nếu không thiết bị sẽ im lặng. Hai dây tín hiệu cũng cần điện trở kéo lên.",
           "compare",
           ("gauge", "Clock ADC quá nhanh", "Tối đa 14 MHz. Chọn bộ chia ADC trong Clock Configuration", "amber"),
           ("link", "Sai địa chỉ I2C", "Dùng (addr << 1). Kéo lên SDA, SCL, ví dụ 4,7 kΩ", "teal"))

    # ------------------------------------------------------------ ứng dụng
    x.after("STM32 dùng ở đâu?")
    x.show("Bên trong bộ điều khiển động cơ",
           "Thử hình dung một bộ điều khiển động cơ ba pha. Bộ định thời chuyên dụng phát ba cặp xung bù nhau để đóng cắt sáu khóa công suất. "
           "| Giữa lúc khóa này tắt và khóa kia bật, phần cứng tự chèn một khoảng nghỉ ngắn đã cài trước. "
           "| Cũng bộ đó kích việc đo dòng điện đúng nhịp với xung. "
           "| Khi tầng công suất báo lỗi, ngõ dừng khẩn cấp lập tức đưa các ngõ ra về trạng thái an toàn đã định.",
           "flow",
           ("pulse", "3 cặp xung", "TIM1 điều khiển 6 khóa"),
           ("clock", "Khoảng nghỉ", "Dead time tự chèn"),
           ("gauge", "Đo dòng", "ADC đồng bộ với timer"),
           ("warn", "Dừng khẩn", "Ngõ BKIN khi có lỗi", "red"),
           note="Cách phối hợp phần cứng (minh họa)")
    x.demo("Một cảm biến cửa chạy pin",
           "Với hệ thống báo động, hình dung một cảm biến cửa chạy pin. Phần lớn thời gian chip ở chế độ dừng để giữ pin. "
           "| Cửa mở, công tắc tạo ngắt đánh thức chip, và dữ liệu cũ vẫn còn nguyên. "
           "| Chip báo về bộ trung tâm qua một mô đun truyền tin rồi ngủ tiếp. Nếu chương trình treo, bộ canh chừng độc lập sẽ khởi động lại chip.",
           S("sleep", "Stop mode, thức dậy nhờ EXTI", "", wake="door", color="purple"),
           S("irq", "Công tắc cửa kéo chân xuống", "falling", color="amber"),
           S("link", "Gửi cảnh báo, có IWDG canh chừng", "out", icon="home", label="Bộ trung tâm", tone="red", color="red"))

    # ------------------------------------------------------------ đồ án
    x.after("Gợi ý đồ án STM32")
    x.show("Gợi ý: làm xe dò đường",
           "Gợi ý xe dò đường cần hàng cảm biến dò vạch, hai động cơ có bộ mã hóa, mạch công suất và pin. "
           "| Đọc thử cảm biến trên vạch và ngoài vạch để chọn ngưỡng. "
           "| Kê bánh lên, quay thử từng bánh và xem bộ định thời có tự đếm xung đúng chiều không. "
           "| Sau đó thả xe, lái theo độ lệch khỏi vạch. Về sau có thể thêm cảm biến tránh vật cản.",
           "steps",
           ("car", "Chuẩn bị linh kiện", "Cảm biến, 2 động cơ, mạch lái"),
           ("eye", "Đọc thử cảm biến", "Chọn ngưỡng vạch và nền"),
           ("gear", "Thử từng bánh", "Encoder vào chế độ đếm của timer"),
           ("play", "Chạy và mở rộng", "Lái theo độ lệch, thêm né vật cản"))

    x.after("Ví dụ: giữ tốc độ cho động cơ")
    x.show("Gợi ý: máy đo điện áp",
           "Máy đo điện áp gọn hơn. Để đo trên 3.3 vôn, dùng hai điện trở chia áp hạ xuống. "
           "| Lấy nhiều mẫu rồi tính trung bình cho số đỡ nhảy. "
           "| Quy ra điện áp ở chân rồi nhân ngược theo tỉ lệ chia. "
           "| Gửi số lên máy tính, so với đồng hồ đo rồi mới thêm màn hình. Chỉ thử với pin hoặc nguồn một chiều điện áp thấp, tuyệt đối tránh điện lưới.",
           "flow",
           ("battery", "Cầu chia áp", "Hạ về dưới 3,3 V"),
           ("chip", "ADC", "Lấy trung bình nhiều mẫu"),
           ("chart", "Quy đổi", "Nhân lại tỉ lệ chia áp"),
           ("screen", "Hiển thị", "UART trước, màn hình sau"),
           note="Tuyệt đối không đo điện lưới")
    x.demo("Gợi ý: tay cầm chơi game",
           "Cuối cùng là gợi ý tay cầm chơi game. Bo mẫu thiếu cổng USB riêng cho chip, nên bạn gắn thêm cổng và điện trở kéo lên 1.5 ki lô ôm trên dây dữ liệu dương. "
           "| Bắt đầu từ ví dụ chuột của hãng, vốn tự di chuyển con trỏ. "
           "| Rồi thay chuyển động tự động bằng số đọc từ cần điều khiển và các nút. Muốn thành tay cầm thật, hãy sửa phần mô tả thiết bị.",
           S("link", "PA12 (D+), PA11 (D-), kéo lên 1,5 kΩ", "both", icon="usb", label="Cổng USB rời", color="blue"),
           S("link", "Ví dụ HID_Standalone: chuột USB", "out", icon="screen", label="Con trỏ chuột", tone="green", color="green"),
           S("adc", "Cần điều khiển vào ADC (minh họa)", "", fn="Trục X", src="game", trace="Trục cần điều khiển (minh họa)"))
