---
name: hieu-iot-youtube
description: >-
  Builds and reviews Hiếu IoT microcontroller and IoT videos with the copied YouTube agent
  skills: scored Vietnamese hook, title and thumbnail pairing, chapters,
  dead-air check, and rival ranking by each channel's own median. Use when
  making, checking, or reviewing Hiếu IoT videos.
---

# Hiếu IoT YouTube skills

Reply to the user in Vietnamese.

This channel is Hiếu IoT only. Do not mix AMERICAN DATA DAILY into this work.

The skill pack is copied from `https://github.com/Jakeschincariol/youtube-agent-skill` under the MIT license in `kenh-hieu/youtube-agent/LICENSE`. Read `kenh-hieu/youtube-agent/voice.md` before writing a script.

## Cách dựng đã duyệt

Ngày 30/12/2026 chủ kênh duyệt cách dựng video trên nhánh `cursor/video-ung-dung-31e7`: một giọng tiếng Việt, bốn phần nội dung, mô phỏng riêng cho từng chức năng, và Short tóm tắt bài dài. Mọi lượt dựng hằng ngày và mọi bài mới giữ cách này. Các cải tiến hằng ngày và hướng tuần mới làm bên trong khung đó. Chỉ đổi khung khi chủ kênh yêu cầu.

## Thời lượng video dài

Ngày 30/12/2026 chủ kênh đã duyệt thời lượng này trên nhánh `cursor/video-dai-9-phut-31e7` để tiến tới doanh thu. Video dài phải nằm trong khoảng 8 phút 30 đến 10 phút, nhắm khoảng 9 phút (khoảng 1850 đến 1950 từ).

- Mốc này vượt ngưỡng 8 phút để bật quảng cáo giữa video khi kênh được kiếm tiền, và tăng số phút xem trên mỗi lượt xem.
- Kéo dài bằng nội dung thật: nguyên lý bên trong, chuẩn bị và nối dây, thêm 4 đến 6 ví dụ code có mô phỏng riêng, lỗi thường gặp, tình huống thực tế và hướng dẫn triển khai 2 đến 3 đồ án. Không lặp ý, không chèn khoảng lặng, không giảm tốc độ đọc.
- Mỗi cảnh khoảng 60 đến 95 từ. Chia phần code thành 2 đến 3 chương con bằng `part`.
- Bài cũ được mở rộng bằng một tệp trong `kenh-hieu/mo_rong/`. Soát bằng `python3 kenh-hieu/soat_bai.py <mã bài> --giong` trước khi dựng.
- Short giữ nguyên cách tóm tắt dưới 60 giây.

## Lộ trình và chống trùng

Ngày 30/12/2026 chủ kênh yêu cầu lên kế hoạch trước, mỗi ngày một chủ đề mới và xoay vòng nhiều loại chip.

- `kenh-hieu/lo-trinh.json` là nguồn duy nhất cho thứ tự đăng. `da_lam` giữ mọi chủ đề đã đăng, `sap_toi` là kế hoạch, mỗi mục một ngày. Xem bằng `python3 kenh-hieu/lo_trinh.py`.
- Không làm lại cùng một chủ đề trên cùng một nền tảng, kể cả khi đổi tiêu đề. Dùng lại đúng tên `nen_tang` và `chu_de` đã có cho cùng khái niệm (ví dụ `pwm`, `adc`, `i2c`, `tong-quan`).
- Hai bài cùng nền tảng phải cách nhau ít nhất 3 bài về nền tảng khác. Không thêm `ngoai_le` mới. Ưu tiên giới thiệu nền tảng kênh chưa làm.
- Đăng đúng mục đầu của `sap_toi` qua `noi_dung.next_lesson()`. Không bỏ qua mục chưa soạn để lấy bài có sẵn.
- Luôn giữ ít nhất 3 mục đầu đã soạn đủ thời lượng và ít nhất 14 mục trong `sap_toi`. Sau mỗi lần sửa chạy `python3 kenh-hieu/lo_trinh.py --kiem`.
- Soạn bài mới trong `kenh-hieu/bai_nen_tang.py` với `vendor`, `board` và `video_tags`. Nền tảng mới cần kiểu bo riêng trong `canh.py` và tên bo trong `ky_nang.py`.
- `noi_dung.mark_published` tự chuyển mục sang `da_lam`. Commit cả `da-dang.json` và `lo-trinh.json`.

## Before a video

1. Write five hooks, score them with `python kenh-hieu/ky_nang.py --hook "..."`, keep the best one that is at least WORKABLE.
2. The first 15 seconds confirm the title, open one question, and show the board doing the thing.
3. No channel greeting. No invented measurement.
4. Title and thumbnail text are one pairing. Thumbnail has at most 3 words and does not repeat the title.
5. Mỗi bài dài trong `kenh-hieu/noi_dung.py` và `kenh-hieu/bai_nen_tang.py` có đủ bốn phần: làm được gì, code thế nào, ứng dụng trong đời sống và gợi ý đồ án. Nói tự nhiên, không mở câu bằng «Trên hình».
6. Một giọng tiếng Việt duy nhất (`vi-VN-NamMinhNeural`) đọc cả câu, kể cả từ tiếng Anh. Không ghép giọng tiếng Anh. Thuật ngữ khó đọc thì thêm cách đọc vào `kenh-hieu/phat_am.py`; tên hàm dài để trên hình và diễn giải bằng tiếng Việt. Phụ đề giữ chữ gốc.
7. Captions stay outside the simulation stage.
8. Short là bản tóm tắt của bài dài cùng ngày. Đánh dấu các nhịp chính của bài dài bằng `short`, `keep` và `cues` để Short giữ đúng thứ tự, đúng cảnh và đủ bốn phần. Hook Short khoảng 12 đến 14 từ.
9. Mỗi nhịp khai báo cảnh riêng. Hàm nào được giải thích thì dòng code đó sáng lên và mô phỏng bên cạnh làm đúng việc của hàm đó. Chưa có mô phỏng phù hợp thì thêm vào `kenh-hieu/canh.py`. Dùng `at` để từng bước hiện đúng lúc được nhắc tới.

## After a video

1. `python kenh-hieu/kiem_dinh.py output/kenh-hieu/YYYY-MM-DD` must print `ĐẠT` before upload.
2. Long videos get chapters only when the list starts at `00:00`, has at least 3 chapters, and each chapter is at least 10 seconds.
3. Review ranks rival videos by multiple over that channel's own median, and says the formula label is about the title words, not the cause of the views.
4. Retention export is read only when a Studio CSV exists. Do not invent a retention curve.
5. After both videos are public, add each video to the `playlist` named in `lich.json`: `ESP32 từ đầu` and `Short ESP32` for ESP32, `Khám phá vi điều khiển và IoT` and `Short vi điều khiển và IoT` for other platforms. A ThingSpeak lesson also goes into `ESP32 và ThingSpeak`.
6. Put the sibling link in both descriptions: the Short points to the long video, and the long video points to the Short. Keep the source links already in the description.
7. On each new long video, add an end screen with the next lesson and a subscribe button. If there is no next lesson yet, point the end screen at that video's playlist.
8. YouTube does not make URLs in a Short description clickable. `short_from_long` ends every Short with a card that shows the long video title and invites viewers to watch it. After the channel finishes the one-time verification, set the Short related video to that long video.

## Lịch giờ Việt Nam

- 07:00 mỗi ngày: dựng video của ngày đó, chạy `python3 kenh-hieu/kiem_dinh.py`, và chỉ đăng ngay sau khi cổng in `ĐẠT`. Nếu chưa đạt thì dựng lại, không đăng.
- 19:00 Chủ nhật: review kênh của tuần. Đọc YouTube Studio, trang Kiếm tiền, và đối thủ cùng ngách. Đánh giá tuần vừa rồi và chọn hướng tuần mới để tiến tới doanh thu.
- Khi một trong 3 mục đầu của lộ trình chưa được soạn hoặc chưa đủ thời lượng, soạn thêm bài theo cách dựng đã duyệt để lịch không bị ngắt.
- Không đăng bài trước ngày đã xếp. Không merge vào `main`.
- Chỉ tự chạy theo hai lịch trên. Làm xong một lượt thì dừng và chờ lịch kế tiếp. Không tạo mục tiêu chạy liên tục.

## Review Chủ nhật

Review cuối tuần quyết định việc làm của tuần sau. Lượt review không đăng video.

1. Đọc Studio trong 7 ngày và 28 ngày: người đăng ký, lượt xem, giờ xem, nguồn truy cập, và trang Kiếm tiền kèm ngày dữ liệu. Nếu hai thẻ Studio cho số khác nhau thì ghi cả hai.
2. Với từng video đăng trong tuần, ghi lượt xem, tỷ lệ ở lại xem và bỏ qua của Short, tỷ lệ đã xem trung bình, lượt thích, người đăng ký và bình luận thật của người xem. Bình luận dẫn link của chính kênh không tính là câu hỏi của người xem.
3. So với kế hoạch tuần trước trong `kenh-hieu/ke-hoach-tuan.md`: việc nào đã làm, số đo nào đổi, việc nào bỏ.
4. So với đối thủ cùng ngách bằng số đo được.
5. Chọn một hướng chính cho tuần sau để tiến tới doanh thu, kèm tối đa ba việc cụ thể. Mỗi việc có lý do bằng số đo, cách làm và số sẽ dùng để chấm vào Chủ nhật sau.
6. Ghi kế hoạch mới vào `kenh-hieu/ke-hoach-tuan.md`, giữ lịch sử các tuần trước trong cùng file, rồi commit lên nhánh Hiếu IoT đang dùng.
7. So sánh kết quả giữa các nền tảng, chỉnh `lo-trinh.json` trong giới hạn chống trùng và xoay vòng, rồi soạn đủ 7 bài kế tiếp từ tài liệu gốc của hãng làm chip đó, theo cấu trúc bốn phần ở trên.
8. Gửi chủ kênh số liệu thật, đánh giá tuần, hướng tuần sau và bước tiếp theo.

Mỗi lượt dựng video trong tuần đọc `kenh-hieu/ke-hoach-tuan.md` trước và làm theo hướng đã chọn.

## Mỗi lần chạy

Mục tiêu cố định: làm video hay hơn và tiến tới kiếm tiền. Không bịa số.

1. Đọc YouTube Studio: người đăng ký, giờ xem, và trang Kiếm tiền. Chỉ dùng giờ xem đủ điều kiện và lượt xem Shorts đủ điều kiện trên trang Kiếm tiền. Lượt xem công khai không thay cho hai số đó.
2. Mỗi video thử một cải tiến cụ thể so với bài trước: hook, thao tác trên hình, hoặc cách Short dẫn sang bài dài. Ghi cải tiến đó vào mail.
3. So với đối thủ cùng ngách bằng số đo được. Nói rõ công thức là về chữ trên tiêu đề, không phải nguyên nhân của lượt xem.
4. Mail và câu trả lời cho chủ kênh gồm: số liệu thật, việc đã cải thiện, và bước tiếp theo.

Mốc trên trang Kiếm tiền, khi Studio còn hiện các ngưỡng này:
- Tài trợ sớm: 500 người đăng ký, 3 video công khai trong 90 ngày, và 3.000 giờ xem đủ điều kiện trong 12 tháng hoặc 3 triệu lượt xem Shorts đủ điều kiện trong 90 ngày.
- Quảng cáo: 1.000 người đăng ký, và 4.000 giờ xem đủ điều kiện trong 12 tháng hoặc 10 triệu lượt xem Shorts đủ điều kiện trong 90 ngày.
- Từ 01/02/2027, kênh mới xin vào YPP cần 1.000 người đăng ký cùng 8.000 giờ xem đủ điều kiện trong 365 ngày hoặc 20 triệu lượt xem Shorts đủ điều kiện trong 90 ngày. Ngưỡng tài trợ sớm giữ nguyên. Nguồn: https://support.google.com/youtube/answer/12843009
Giờ xem Shorts trên Trang Shorts không tính vào ngưỡng giờ xem video dài.

## What the original pack does not do here

The original skills stop before publishing. This channel's upload job still waits for local `ĐẠT`. A high hook score is not a promise of views.
