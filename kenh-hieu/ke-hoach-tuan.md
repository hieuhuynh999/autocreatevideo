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
- Chủ kênh đã duyệt cách dựng này. Áp dụng từ lượt đăng 07:00 ngày 31/12/2026.

### Lịch đăng dự kiến

- 31/12/2026: ESP32 là gì? Làm được gì, code ra sao và 4 đồ án hay
- 01/01/2027: ESP32 tự phát Wi-Fi: điều khiển đèn không cần Internet
- 02/01/2027: Ngắt GPIO trên ESP32: phản ứng ngay khi nhấn nút
- 03/01/2027: I2C trên ESP32: 2 dây nối nhiều cảm biến và màn hình
- 04/01/2027: Cảm ứng chạm trên ESP32: làm nút bấm không cần nút
