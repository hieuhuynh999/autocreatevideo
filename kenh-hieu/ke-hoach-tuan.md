# Kế hoạch tuần kênh Hiếu IoT

Kế hoạch mới nhất nằm trên cùng. Review lúc 19:00 Chủ nhật giờ Việt Nam thêm kế hoạch của tuần sau vào đây.

## Tuần 28/12/2026 – 03/01/2027

Đây là kế hoạch khởi đầu, lập ngày 28/12/2026 từ số liệu Studio. Lần review Chủ nhật đầu tiên là 19:00 ngày 03/01/2027.

### Số liệu đầu tuần

- 2 người đăng ký. 28 ngày: 508 lượt xem và 0,6 giờ xem.
- Trang Kiếm tiền, dữ liệu đến 22/12/2026: 0 giờ xem đủ điều kiện, 92 lượt xem Shorts đủ điều kiện.
- Short GPIO INPUT_PULLUP: 15,3% ở lại xem, 84,7% bỏ qua. Video này mở bằng thẻ chữ.
- Short quét Wi-Fi ngày 28/12: 11 lượt xem, tỷ lệ đã xem trung bình 19,0%. Cảnh đầu của Short này dài khoảng 22 giây.

### Hướng chính

Giữ người xem Short lâu hơn và dẫn họ sang video dài, vì giờ xem đủ điều kiện của kênh vẫn là 0.

### Việc cần làm

1. Rút ngắn cảnh mở đầu của Short để thao tác chính hiện sớm. Số chấm: tỷ lệ ở lại xem và tỷ lệ đã xem trung bình của Short mới.
2. Hiện rõ tên bài dài trên hình ở cuối Short. Số chấm: lượt xem của video dài cùng bài.
3. Khi chủ kênh xác minh xong, gắn video liên quan cho mọi Short. Số chấm: số Short đã có video liên quan.

### Đã làm ngày 28/12/2026

- Việc 1: hook Short gọn hơn và mỗi nhịp chỉ đọc tên nhãn một lần. Nhãn trên Short được phóng to cạnh board.
- Việc 2: cảnh cuối Short hiện thẻ có tên bài dài và đọc đúng tên đó.
- Việc 3: vẫn chờ chủ kênh xác minh.

### Đã làm ngày 30/12/2026

- Short ADC sau gần 24 giờ: 14 lượt xem, 53,3% ở lại xem, tỷ lệ đã xem trung bình 23,2%. Mẫu còn rất nhỏ. Bài dài ADC có 2 lượt xem.
- Short LEDC: cảnh đầu chỉ đọc hook, dài khoảng 6,3 giây. Cả Short dài 28 giây và có thêm dòng code.
- Cả hai video LEDC có xung PWM minh họa đổi theo độ sáng đèn.

### Làm lại cách dựng video ngày 30/12/2026

Theo góp ý của chủ kênh, từ bài kế tiếp:

- Một giọng tiếng Việt đọc cả tiếng Việt lẫn tiếng Anh.
- Mỗi bài dài có bốn phần: làm được gì, code thế nào, ứng dụng thực tế và gợi ý đồ án. Mỗi hàm có mô phỏng riêng chạy theo dòng code.
- Short tóm tắt bài dài cùng ngày và kết bằng thẻ có tên bài dài.
- Số chấm vào Chủ nhật: tỷ lệ ở lại xem và tỷ lệ đã xem trung bình của Short, cùng lượt xem của video dài.
- Chủ kênh đã duyệt cách dựng này. Cặp video mẫu tổng quan ESP32 được đăng ngay ngày 30/12/2026 theo yêu cầu của chủ kênh. Lịch 07:00 hằng ngày tiếp tục theo cách này.

### Nâng video dài lên khoảng 9 phút từ 31/12/2026

- Chủ kênh đã duyệt ngày 30/12/2026 và yêu cầu đăng đều mỗi ngày.

- Lý do: video từ 8 phút được bật quảng cáo giữa video sau khi kênh vào YPP. Từ 01/02/2027 kênh mới cần 8.000 giờ xem. 12 video gần nhất của kênh đối thủ E-smart có trung vị khoảng 10,8 phút.
- Khoảng cho phép: 8 phút 30 đến 10 phút. Phần thêm là nguyên lý, ví dụ code, lỗi thường gặp và cách triển khai đồ án.
- Số chấm mỗi Chủ nhật: thời lượng xem trung bình, tỷ lệ đã xem trung bình và tổng giờ xem của video dài. Nếu người xem rời đi sớm hàng loạt thì sửa phần nội dung đó trước, rồi mới đề xuất đổi thời lượng với chủ kênh.

### Lịch đăng dự kiến (cập nhật 30/12/2026)

Theo yêu cầu của chủ kênh, mỗi ngày là một chủ đề mới và các nền tảng được xoay vòng. Bài tổng quan ESP32 đã đăng ngày 30/12. Các bài ESP32 chuyên sâu được rải ra những tuần sau. Lộ trình đầy đủ nằm trong `lo-trinh.json`.

- 31/12/2026 (STM32): STM32 là gì? Cách lập trình và 4 đồ án cho người mới
- 01/01/2027 (Raspberry Pi Pico): Raspberry Pi Pico: lập trình vi điều khiển bằng Python
- 02/01/2027 (Arduino Uno): Arduino Uno cho người mới: từ con số 0 đến đồ án đầu tiên
- 03/01/2027 (Raspberry Pi): Raspberry Pi 5: chiếc máy tính tí hon làm được những gì?
- 04/01/2027 (nRF52): nRF52840: chip Bluetooth tiết kiệm pin cho thiết bị đeo
- 05/01/2027 (ESP32): ESP32 tự phát Wi-Fi: điều khiển đèn không cần Internet
- 06/01/2027 (micro:bit): BBC micro:bit: bo mạch học lập trình có sẵn cảm biến
- 07/01/2027 (STM32): Timer trên STM32: tạo xung PWM điều khiển servo
- 08/01/2027 (8051): Vi điều khiển 8051: nền tảng kinh điển để hiểu phần cứng
- 09/01/2027 (ESP32): Ngắt GPIO trên ESP32: phản ứng ngay khi nhấn nút

Chủ nhật 03/01 so sánh lượt xem và tỷ lệ giữ chân giữa các nền tảng đã đăng, rồi soạn tiếp các bài cho tuần sau.
