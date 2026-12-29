# YouTube AI Company

Dashboard CEO cho 3 kênh YouTube. Mỗi kênh có 5 phòng ban riêng:

- Create
- Review
- Compare
- Post
- Review Weekly

Vòng ngày: Create → Review → Compare → Post. Bước chưa đạt trả về bước trước. Post chỉ nhận hàng khi Review và Compare cùng đạt trên một artifact.

Mỗi phòng là một robot riêng ngồi laptop, nối nhau bằng dây chuyền. Web luôn mở. 07:00 giờ Việt Nam từng robot cập nhật skill. 08:00 Bé Vui English và Hiếu IoT làm video rồi đăng. 18:00 giờ Việt Nam, sáng bên Mỹ, AMERICAN DATA DAILY lấy tin mới nhất trong ngày từ NPR, New York Times và PBS NewsHour rồi mới làm video.

Gói vận hành 20 USD/tháng. Mỗi sáng mỗi robot nhận lương token trong ngày. Hết lương thì nghỉ, không làm thêm, để còn token tới cuối tháng.

Mỗi robot có bộ skill riêng theo phòng và theo thể loại kênh: tin tức Mỹ, tiếng Anh cho trẻ em, bài học IoT. Mỗi ngày cả 15 robot lên Google News và feed YouTube công khai để cập nhật skill làm video. Mức skill chỉ tăng hoặc giữ, không đi lùi. Nếu mạng lỗi, giữ skill cũ và thử lại.

Dashboard hiện mục tiêu kênh, số công khai khi đọc được, và trạng thái công ty: đang chạy, đủ điều kiện thưởng, hoặc nguy cơ giải thể. Mốc 30 ngày của AMERICAN DATA DAILY giữ nguyên: 40 subscriber, 32134 view Shorts, 3 Short trên 500 view, trung vị 120, hạn 21/01/2027. Bé Vui English và Hiếu IoT giữ mục tiêu video tốt hơn và doanh thu kênh. Dashboard không bịa số Studio.

Mỗi robot dùng mẫu agent của khóa học: lập kế hoạch, gọi công cụ của phòng mình, nhớ quyết định, tự kiểm tra, và ghi trace. Output của robot này là input của robot kế tiếp. Create giao Review, Review đạt thì giao Compare, Compare đạt thì giao Post. Chưa đạt thì trả output về phòng trước. Review thiếu input thì dừng, không gọi Create hộ. Post thiếu cổng thì từ chối, không upload.

Từ 07:00 giờ Việt Nam mỗi ngày, từng robot tự tìm skill mới trên mạng cho đúng việc được giao: Create tìm hook và kịch bản, Review tìm cách soát nguồn, Compare tìm đối thủ cùng niche, Post tìm cách đóng gói, Review Weekly tìm hướng tăng trưởng. Skill chỉ tăng hoặc giữ. Nếu mạng lỗi, giữ skill cũ và thử lại.

Bản này chạy chế độ xem thử. `LIVE_POST=0`. Không upload YouTube, không đổi lịch `us-daily`.

Mail chỉ gửi khi Post xong và khi Review Weekly. Người nhận: `huynhtronghieuiuh@gmail.com`. Create, Review và Compare không gửi mail.

Worker cần secret `MAIL_APP_PASSWORD`, cùng mật khẩu ứng dụng Gmail mà lịch kênh đang dùng. Không ghi mật khẩu vào repo.

Local: đặt `MAIL_APP_PASSWORD` trong `ai-company/.dev.vars`.

Deploy kèm secret:

```bash
npx wrangler deploy --temporary --secrets-file .dev.vars
```

## Chạy local

```bash
cd ai-company
npx wrangler dev --local --port 8787
```

Mở `http://127.0.0.1:8787`.

## Test

```bash
cd ai-company
npm test
```

## Deploy Cloudflare

Cần đăng nhập Wrangler trên tài khoản Cloudflare của bạn:

```bash
cd ai-company
npx wrangler login
npx wrangler deploy
```

Khi chưa có tài khoản, có thể thử bản tạm:

```bash
npx wrangler deploy --temporary
```
