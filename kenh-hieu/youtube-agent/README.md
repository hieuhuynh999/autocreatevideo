# Skill làm video YouTube

Bộ này lấy từ [Jakeschincariol/youtube-agent-skill](https://github.com/Jakeschincariol/youtube-agent-skill), giấy phép MIT. Bản quyền gốc nằm trong `LICENSE`.

Mười một skill và sáu công cụ Python được giữ nguyên trong `skills/` và `templates/`.

Kênh Hiếu IoT nói tiếng Việt, nên `kenh-hieu/ky_nang.py` chạy cùng các quy tắc đó trên lời thoại tiếng Việt:

- chấm hook 15 giây đầu theo 5 thuộc tính
- kiểm tiêu đề và chữ thumbnail như một cặp
- tìm khoảng lặng và câu đệm
- viết chương khi video dài đủ điều kiện
- xếp video đối thủ theo mức vượt trung vị của chính kênh đó

Điểm hook là heuristic, không phải lời hứa về lượt xem. Không bịa số liệu.
