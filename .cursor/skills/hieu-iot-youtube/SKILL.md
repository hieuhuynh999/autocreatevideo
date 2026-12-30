---
name: hieu-iot-youtube
description: >-
  Builds and reviews Hiếu IoT ESP32 videos with the copied YouTube agent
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

## Before a video

1. Write five hooks, score them with `python kenh-hieu/ky_nang.py --hook "..."`, keep the best one that is at least WORKABLE.
2. The first 15 seconds confirm the title, open one question, and show the board doing the thing.
3. No channel greeting. No invented measurement.
4. Title and thumbnail text are one pairing. Thumbnail has at most 3 words and does not repeat the title.
5. Mỗi bài dài trong `kenh-hieu/noi_dung.py` có đủ bốn phần: làm được gì, code thế nào, ứng dụng trong đời sống và gợi ý đồ án. Nói tự nhiên, không mở câu bằng «Trên hình».
6. Một giọng tiếng Việt duy nhất (`vi-VN-NamMinhNeural`) đọc cả câu, kể cả từ tiếng Anh. Không ghép giọng tiếng Anh. Thuật ngữ khó đọc thì thêm cách đọc vào `kenh-hieu/phat_am.py`; tên hàm dài để trên hình và diễn giải bằng tiếng Việt. Phụ đề giữ chữ gốc.
7. Captions stay outside the simulation stage.
8. Short là bản tóm tắt của bài dài cùng ngày. Đánh dấu các nhịp chính của bài dài bằng `short`, `keep` và `cues` để Short giữ đúng thứ tự, đúng cảnh và đủ bốn phần. Hook Short khoảng 12 đến 14 từ.
9. Mỗi nhịp khai báo cảnh riêng. Hàm nào được giải thích thì dòng code đó sáng lên và mô phỏng bên cạnh làm đúng việc của hàm đó. Chưa có mô phỏng phù hợp thì thêm vào `kenh-hieu/canh.py`. Dùng `at` để từng bước hiện đúng lúc được nhắc tới.

## After a video

1. `python kenh-hieu/kiem_dinh.py output/kenh-hieu/YYYY-MM-DD` must print `ĐẠT` before upload.
2. Long videos get chapters only when the list starts at `00:00`, has at least 3 chapters, and each chapter is at least 10 seconds.
3. Review ranks rival videos by multiple over that channel's own median, and says the formula label is about the title words, not the cause of the views.
4. Retention export is read only when a Studio CSV exists. Do not invent a retention curve.
5. After both videos are public, add the long video to playlist `ESP32 từ đầu` and the Short to playlist `Short ESP32`. A ThingSpeak lesson also goes into `ESP32 và ThingSpeak`.
6. Put the sibling link in both descriptions: the Short points to the long video, and the long video points to the Short. Keep the source links already in the description.
7. On each new long video, add an end screen with the next lesson and a subscribe button. If there is no next lesson yet, point the end screen at playlist `ESP32 từ đầu`.
8. YouTube does not make URLs in a Short description clickable. `short_from_long` ends every Short with a card that shows the long video title and invites viewers to watch it. After the channel finishes the one-time verification, set the Short related video to that long video.

## Lịch giờ Việt Nam

- 07:00 mỗi ngày: dựng video của ngày đó, chạy `python3 kenh-hieu/kiem_dinh.py`, và chỉ đăng ngay sau khi cổng in `ĐẠT`. Nếu chưa đạt thì dựng lại, không đăng.
- 19:00 Chủ nhật: review kênh của tuần. Đọc YouTube Studio, trang Kiếm tiền, và đối thủ cùng ngách. Đánh giá tuần vừa rồi và chọn hướng tuần mới để tiến tới doanh thu.
- Khi kho còn dưới 2 bài chưa đăng, soạn thêm bài mới theo cách dựng đã duyệt để lịch không bị ngắt.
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
7. Chuẩn bị đủ bài cho tuần sau từ tài liệu gốc của hãng (Espressif, MathWorks, hoặc hãng của dòng chip được giới thiệu), theo cấu trúc bốn phần ở trên.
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
Giờ xem Shorts trên Trang Shorts không tính vào ngưỡng giờ xem video dài.

## What the original pack does not do here

The original skills stop before publishing. This channel's upload job still waits for local `ĐẠT`. A high hook score is not a promise of views.
