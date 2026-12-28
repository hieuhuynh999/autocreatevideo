# YouTube AI Company

Dashboard CEO cho 3 kênh YouTube. Mỗi kênh có 5 phòng ban riêng:

- Create
- Review
- Compare
- Post
- Review Weekly

Vòng ngày: Create → Review → Compare → Post. Bước chưa đạt trả về bước trước. Post chỉ nhận hàng khi Review và Compare cùng đạt trên một artifact.

Bản này chạy chế độ xem thử. `LIVE_POST=0`. Không upload YouTube, không gửi mail, không đổi lịch `us-daily`.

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
