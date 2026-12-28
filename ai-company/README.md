# YouTube AI Company

Dashboard CEO cho 3 kênh YouTube. Mỗi kênh có 5 phòng ban riêng:

- Create
- Review
- Compare
- Post
- Review Weekly

Vòng ngày: Create → Review → Compare → Post. Bước chưa đạt trả về bước trước. Post chỉ nhận hàng khi Review và Compare cùng đạt trên một artifact.

Mỗi phòng là một robot riêng ngồi laptop, nối nhau bằng dây chuyền. Ca làm 8:00–17:00 giờ Việt Nam, đủ 30/30 ngày, kể cả thứ 7, chủ nhật và ngày lễ.

Gói vận hành 20 USD/tháng. Mỗi sáng mỗi robot nhận lương token trong ngày. Hết lương thì nghỉ, không làm thêm, để còn token tới cuối tháng.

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
