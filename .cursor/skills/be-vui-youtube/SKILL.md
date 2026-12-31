---
name: be-vui-youtube
description: >-
  Applies the eleven YouTube agent skills to Bé Vui English kids Shorts:
  hook, title, edit, retention, niche comparison, and channel audit. Use when
  making or reviewing Bé Vui videos, titles, or weekly channel decisions.
---

# Bé Vui và bộ skill YouTube

Nguồn: `vendor/youtube-agent-skill`, giấy phép MIT, bản quyền Jake Schincariol. Đọc skill gốc khi cần công cụ. Kênh này là nội dung trẻ em, nên các luật dưới đây thắng skill gốc.

Giọng kênh: `bevui/voice.md`. Từ 31/12/2026 video nói song ngữ: một câu tiếng Anh, ngay sau là câu tiếng Việt dịch câu đó.

## Dùng thế nào

- `/yt-script`: mở bằng một câu gây tò mò như "What is inside the magic box?". Không intro kênh. Các video nối tiếp nhau theo kế hoạch trong `bevui/ke_hoach.txt`. Mỗi ngày một chặng với kiểu chơi khác hôm trước. Video dài gồm bốn phần, mỗi phần bốn từ chưa dạy kèm câu ngắn và một câu đố, xen giữa là các trò chơi khác nhau, một truyện ngắn, màn diễu hành các từ và câu kết dẫn sang ngày mai.
- `/yt-package`: tên chủ đề tiếng Anh đứng đầu, rồi tên tiếng Việt gợi tò mò, rồi "Tiếng Anh cho bé song ngữ".
- `/yt-edit`: video dài từ 9 phút trở lên (không ghép lặp để kéo dài), Short khoảng 50 giây (cho phép 40–75). Đổi cảnh liên tục, có hiệu ứng và âm thanh khi hình xuất hiện. Chừa nhịp nghỉ để bé nhắc lại.
- `/yt-retention`: khi Studio có số, so tỷ lệ ở lại và lượt xem giữa các kiểu chủ đề. Không bịa số.
- `/yt-audit`: mỗi tuần chọn một việc sửa trước và viết thêm chủ đề theo kiểu đang hiệu quả.
- `/yt-seo`: hai dòng đầu mô tả nêu chủ đề và câu phụ huynh tìm. Không nhồi tag. Danh mục Giáo dục.
- `/yt-shorts`: mỗi ngày một Short, cắt nguyên một phần từ video dài cùng ngày. Phần đó phải tự đứng được.
- `/yt-viral`: so kênh cùng ngách bằng mức vượt trung vị của chính kênh đó. Chỉ xem trang công khai. Không lấy hình, nhạc, nhân vật.
- `/yt-plan`: dựng lúc 07:00 giờ Việt Nam và đăng ngay khi kiểm định đạt. Review kênh lúc 19:00 Chủ nhật để chốt hướng tuần mới tới doanh thu.
- `/yt-chapters`: chỉ dùng cho video dài, và chỉ khi đủ luật chương của YouTube.
- `/yt-comment`: 08:00 mỗi ngày trả lời bình luận mới trên từng video nếu có. Trả lời ngắn, thân thiện, hợp với trẻ em, không hỏi thông tin cá nhân. Giữ chế độ dành cho trẻ em.

## Cổng

`bevui/kiem_dinh.py` và `bevui/so_sanh.py` phải đạt trước khi đăng. Mỗi câu tiếng Anh phải có câu tiếng Việt ngay sau. Skill này không tự đăng.

Sau khi đăng, mở lại trang sửa và chỉ báo đã gắn thẻ, playlist khi đã lưu. Video dài đăng trước Short, vào playlist chủ đề của chặng và có ảnh thu nhỏ riêng. Ưu tiên hạn mức tải lên cho gói hằng ngày. Không đăng lại các video một từ kiểu cũ.
