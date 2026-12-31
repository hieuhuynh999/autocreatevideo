# affiliate-kit: chuẩn bị video TikTok Affiliate thời trang nam

Bộ công cụ chạy offline trên máy của bạn. Nó chọn sản phẩm từ dữ liệu shop gửi, kiểm tra quyền dùng clip, viết kịch bản, dựng video dọc, kiểm tra kỹ thuật rồi xuất gói chờ duyệt.

**Hệ thống không đăng bài, không mở LIVE và không cần token.** Chỉ cần mạng ở lần đầu tải clip minh họa cho bản demo và tải mô hình giọng đọc tùy chọn. Trạng thái cuối là `READY_FOR_REVIEW`. Bạn tự xem lại, đăng và gắn sản phẩm trên TikTok.

## Cài đặt (Windows, Python 3.11 trở lên)

```bat
cd affiliate-kit
py -3 -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

Trên Linux dùng `python3 -m venv .venv` và `source .venv/bin/activate`.

## Chạy thử

```bat
python -m unittest discover -v
python -m tiktok_affiliate doctor
python -m tiktok_affiliate demo
```

`demo` dùng dữ liệu sản phẩm giả lập trong `fixtures/`, clip người thật minh họa tải từ [Coverr](https://coverr.co) và đồng hồ giả lập chạy hết 13 mốc của ngày 31/12/2026. Kết quả nằm riêng trong `demo-run/output/2026-12-31/`. Mở `report.html` để xem toàn bộ. Chạy lại lần hai sẽ không tạo job trùng. Muốn làm lại từ đầu thì xóa thư mục `demo-run`. Clip đã tải được giữ trong `demo-cache/`. Nếu không có mạng, chạy `demo --offline` để dùng hình thử do FFmpeg tạo. Các clip minh họa chỉ dành cho bản demo.

## Lịch hằng ngày (giờ Việt Nam)

| Giờ | Việc | Hệ thống làm gì |
|---|---|---|
| 00:00 | Tổng hợp doanh thu | Nhập `inputs/metrics.csv` nếu có |
| 01:00 | Đồng bộ sản phẩm | Đọc `inputs/catalog.json` |
| 02:00 | Đồng bộ video | Đối chiếu clip với `inputs/manifest.json` |
| 03:00 | Lựa chọn sản phẩm | Chấm điểm và gán slot |
| 04:00 | Tạo kịch bản | Kiểm tra lại và ghi `script.json` |
| 05:00 | Render | Dựng lần lượt từng video |
| 06:30 | Kiểm tra chất lượng | Giải mã toàn bộ, đo kích thước, thời lượng, cảnh tối, chữ tràn, quyền |
| 08:00, 11:30, 17:30 | Khung đăng | Kiểm tra lại giá, tồn, quyền rồi xuất gói chờ duyệt |
| 19:00 | Chuẩn bị LIVE | Ghi `live-plan.txt` cho người dẫn |
| 20:00 | Khung video tối | Xuất gói slot 4 |
| 23:00 | Báo cáo và tối ưu | Cập nhật doanh thu, ghi `report.html` kèm gợi ý |

`run-daily` chạy mọi bước đã tới giờ trong hôm nay và bỏ qua bước đã xong. Nó không chạy bù ngày trước. Khung đăng trễ quá 90 phút bị bỏ. Nếu feed chưa tới, lần chạy sau trong cùng ngày sẽ thử lại.

Mặc định tối đa 4 video/ngày. Nếu tài khoản của bạn đang bị giới hạn số video gắn giỏ, hãy giảm `max_videos_per_day`. Khi giảm, các khung muộn được giữ lại.

## Lệnh

| Lệnh | Tác dụng |
|---|---|
| `doctor` | Kiểm tra môi trường |
| `demo` | Chạy bản demo |
| `plan` | Đồng bộ, chọn hàng, tạo kịch bản ngay |
| `render` | Render và kiểm tra chất lượng ngay |
| `run-daily` | Chạy theo lịch, gồm cả xuất gói ở khung đăng |
| `report` | Xuất báo cáo |
| `live-plan` | Soạn nội dung LIVE |
| `tts-setup` | Tải mô hình giọng đọc và tạo câu nghe thử |
| `demo --voice` | Chạy demo có giọng đọc AI |
| `hash <file>` | Tính SHA256 để điền manifest |

## Dùng dữ liệu thật

Chép `settings.toml` thành `settings.local.toml` rồi sửa trên bản đó. Đặt dữ liệu như sau:

```
inputs/
  catalog.json     dữ liệu shop gửi, cập nhật mỗi ngày
  manifest.json    danh sách quyền do bạn duyệt
  metrics.csv      tùy chọn
  clips/           video gốc
  evidence/        văn bản cho phép dùng clip
```

### Catalog

Xem `catalog.example.json`. `updated_at` phải có múi giờ và không cũ quá 24 giờ. `commission_rate` ghi dạng 0.15 cho 15%. Chỉ đặt `facts.verified = true` sau khi đã đối chiếu với nguồn ghi ở `facts.source`.

Kịch bản có ba góc: phối đồ (cần `pair_with`), chọn size (cần `size_chart`) và phân biệt màu (cần clip của ít nhất hai màu). Mỗi câu chỉ dùng dữ kiện có sẵn. Cùng một sản phẩm với cùng một góc, hoặc cùng một bộ clip, sẽ không được dùng lại. Clip không bị lặp để kéo dài.

### Khung hình

Video được dựng toàn màn hình dọc, chữ nằm gọn ở phía dưới và tránh các nút của TikTok. Khi có lồng tiếng, phụ đề chạy theo lời đọc. Chỉnh `framing` trong mục `[video]`:

- `auto` (mặc định): clip dọc phủ kín màn hình. Clip ngang giữ trọn khung trên nền mờ để không cắt mất áo.
- `fill`: mọi clip đều phủ kín màn hình.
- `fit`: luôn giữ trọn khung hình.

Mỗi clip có thể ghi `"shows"` là danh sách những gì nhìn thấy trong clip, ví dụ `"shows": ["áo khoác màu kem"]`. Khi lập kịch bản phối đồ, hệ thống ưu tiên clip có `shows` chứa món đồ đang được nhắc tới, để lời đọc khớp với hình. Clip không có `shows` được xem là hợp với mọi câu.

### Gắn sản phẩm vào giỏ hàng

Hệ thống không tự gắn sản phẩm lên TikTok. Mỗi gói chờ duyệt có `product.json` ghi `product_id` và `sku`. Khi đăng, bạn chọn đúng sản phẩm đó trong phần thêm liên kết sản phẩm của TikTok. Nếu catalog có `product_url`, địa chỉ này được chép vào `product.json` và `caption.txt` để bạn đối chiếu. TikTok không biến đường link trong mô tả thành giỏ hàng.

Với clip ngang, thêm `"focus_x"` vào clip trong catalog để chỉ vị trí người mẫu theo chiều ngang (0 là mép trái, 0.5 là giữa, 1 là mép phải). Clip đó sẽ được cắt quanh vị trí này để phủ kín màn hình.

### Duyệt manifest

1. Xin shop văn bản cho phép (mẫu ở dưới) và lưu vào `inputs/evidence/`.
2. Chép `manifest.example.json` thành `inputs/manifest.json`.
3. Điền từng clip. Lấy `sha256` bằng `python -m tiktok_affiliate hash inputs\clips\ten.mp4`.
4. Xem clip để xác nhận đúng `sku` và `color`.
5. Điền `owner`, `approved_by`, `expires_at`, đặt `tiktok_commercial` và `edit_allowed` là `true`.
6. `model_scope`: `none` nếu không có người mẫu, `allowed` nếu có quyền. `audio_scope`: `none`, `allowed` hoặc `denied`. Âm thanh gốc của clip luôn bị tắt.

Cờ tự khai trong catalog bị bỏ qua. Clip bị thay nội dung sẽ lệch SHA256 và bị chặn.

### Giọng đọc AI (tùy chọn)

`affiliate-kit` có thể lồng tiếng bằng [VieNeu-TTS](https://github.com/pnnbao97/VieNeu-TTS) v3 Turbo. Mặc định dùng giọng nam miền Nam `Adam` cho mọi video.

```bat
pip install -r requirements-tts.txt
python -m tiktok_affiliate tts-setup
python -m tiktok_affiliate demo --voice
```

`tts-setup` tải khoảng 600 MB mô hình một lần. Sau đó giọng đọc được tạo hoàn toàn trên máy. Kết quả demo có tiếng nằm trong `demo-voice/`. Để bật cho dữ liệu thật, đặt `enabled = true` trong mục `[tts]` của `settings.local.toml`.

- Lời đọc được dựng từ cùng dữ kiện với phụ đề. Mỗi câu được đọc riêng và kiểm tra độ dài, khoảng lặng. Câu lỗi được đọc lại tối đa 2 lần. Bước này không nhận dạng từng chữ, nên bạn vẫn cần nghe lại.
- Độ dài cảnh tự canh theo lời đọc. Nếu cần, giọng được tăng tốc tối đa 1,2 lần. Clip vẫn quá ngắn thì job bị chặn, vì vậy nên chuẩn bị clip dài từ 10 giây.
- Caption ghi rõ giọng đọc do AI tạo và gói xuất có thêm `luu-y-khi-dang.txt`. Khi đăng, hãy bật nhãn nội dung do AI tạo trên TikTok.
- Mô hình chạy trong tiến trình riêng và giải phóng RAM trước khi dựng hình. Lúc thử nghiệm cần khoảng 1,5 GB RAM.
- Theo [trang mô hình](https://huggingface.co/pnnbao-ump/VieNeu-TTS-v3-Turbo), mô hình và các giọng có sẵn dùng giấy phép Apache 2.0 và được phép dùng thương mại. Công cụ chỉ dùng giọng có sẵn và không nhân bản giọng.

### Giọng đọc thu sẵn (tùy chọn)

Nếu sản phẩm có file WAV thu sẵn hợp lệ, file đó được ưu tiên hơn giọng AI.

Thêm vào sản phẩm `"voices": {"outfit": "voice/a.wav"}` và thêm một mục manifest có `"kind": "voice"`, `"angle": "outfit"`, `"audio_scope": "allowed"`. File phải ngắn hơn video. Không có giọng đọc nào thì video chỉ có phụ đề.

### Mẫu xin quyền dùng clip

> Chào [tên shop], mình là [tên], chủ kênh TikTok [tên kênh]. Mình xin phép dùng các video [liệt kê file] của sản phẩm [tên, SKU, màu] để làm video tiếp thị liên kết trên TikTok. Mong shop xác nhận bằng văn bản: (1) shop sở hữu hoặc có quyền cấp phép các video này; (2) cho phép dùng thương mại trên TikTok; (3) cho phép cắt, ghép và chèn chữ; (4) người mẫu trong video đã đồng ý cho mục đích này; (5) phạm vi sử dụng âm thanh; (6) thời hạn cho phép đến ngày [ngày]. Cảm ơn shop.

### Thay nguồn feed

Viết một script chuyển dữ liệu của nhà cung cấp sang cấu trúc `catalog.example.json`, giữ nguyên thời điểm cập nhật gốc, rồi ghi đè `inputs/catalog.json`. Không cần sửa code trong `tiktok_affiliate/`.

### Số liệu

`inputs/metrics.csv` có các cột `date,product_id,views,clicks,settled_commission_vnd`. Để trống ô chưa có số liệu. Hoa hồng trên 1.000 lượt xem = tổng hoa hồng đã quyết toán × 1000 / tổng lượt xem, chỉ tính các dòng có đủ hai số. Hệ thống chỉ gợi ý và không tự đổi trọng số.

### LIVE

Đặt `host_available = true` khi có người dẫn thật. Nếu không có, phiên LIVE bị bỏ và sản phẩm tốt nhất được xếp vào khung tối trước.

## Hẹn giờ trên Windows

```bat
powershell -ExecutionPolicy Bypass -File scripts\install_task.ps1
powershell -ExecutionPolicy Bypass -File scripts\uninstall_task.ps1
```

Task chạy dưới tài khoản đang đăng nhập, không cần quyền admin. Máy phải bật và đặt múi giờ UTC+7. Sau khi sửa giờ trong cấu hình, chạy lại `install_task.ps1`.

## Kết quả và xử lý lỗi

- Gói chờ duyệt: `output/YYYY-MM-DD/slot-N/` gồm `video.mp4`, `caption.txt`, `product.json`, `qc.json`, `preview.jpg`.
- File trung gian: `data/work/`. Bạn tự dọn khi cần. Hệ thống không xóa clip gốc.
- Log xoay vòng: `logs/run.log`.
- Lỗi tạm thời được thử lại tối đa 2 lần. Lỗi quyền, SKU, giá, tồn kho chuyển sang `BLOCKED` ngay.
- Nếu máy tắt giữa lúc render, job được thu hồi sau khi hết 30 phút giữ chỗ.
- Ổ đĩa còn dưới 10 GB thì dừng render.

Kiểm tra tự động không xác nhận được hình trong video có đúng mẫu áo hay không. Hãy xem lại từng video trước khi đăng.

## Nguồn tham khảo

Font Be Vietnam Pro trong `fonts/` dùng giấy phép SIL Open Font License.

Cách gọi FFmpeg, đọc thông tin video, ngắt dòng chữ, vùng an toàn và phát hiện cảnh tối được chuyển thể từ `us-daily/cat_short.py`, `us-daily/lam_short.py` và `us-daily/kiem_dinh.py`.
