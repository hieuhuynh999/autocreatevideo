"""Hằng số kênh Bé Vui English. Ngách: video tiếng Anh cho bé 1–6 tuổi."""

CHANNEL_ID = "UCaPmY_-r53SO7qrmvAPlr4g"
HANDLE = "@BeVuiEnglish"
CHANNEL_URL = "https://www.youtube.com/@BeVuiEnglish"
VIDEOS_URL = "https://www.youtube.com/@BeVuiEnglish/videos"
SHORTS_URL = "https://www.youtube.com/@BeVuiEnglish/shorts"
STUDIO = f"https://studio.youtube.com/channel/{CHANNEL_ID}"
MAIL_TO = "huynhtronghieuiuh@gmail.com"

# Video đang công khai. Số view chỉ dùng khi Studio và trang xem không trả số mới.
KNOWN = (
    {"id": "1LVjKSV0Ft8", "kind": "short", "title": "Bé học tiếng Anh: Goodbye nghĩa là Tạm biệt | Bé Vui English", "views": 0, "duration": 21},
    {"id": "J8M8aIxC7vE", "kind": "short", "title": "Bé học tiếng Anh: Hello nghĩa là Xin chào | Bé Vui English", "views": 5, "duration": 21},
    {"id": "ujmqc6e35wg", "kind": "short", "title": "Bé học tiếng Anh: Banana nghĩa là Quả chuối | Bé Vui English", "views": 0, "duration": 21},
    {"id": "6vuWEEZiTLk", "kind": "short", "title": "Bé học tiếng Anh: Apple nghĩa là Quả táo | Bé Vui English", "views": 0, "duration": 20},
    {"id": "w5i8NFxJ7K4", "kind": "short", "title": "Học Tiếng Anh Cùng Bé: Các Câu Chào Hỏi Cơ Bản (Hello & Goodbye)", "views": 5, "duration": 18},
    {"id": "FO9PQwDzsTk", "kind": "short", "title": "Ong Bông và Châu Chấu Lá: Bài Học Nhỏ Về Sự Quan Tâm Và Sẻ Chia", "views": 6, "duration": 53},
)

# Việc còn lại sau khi đã ẩn video lỗi và video watermark.
CLEANUP = (
    "Giữ công khai các Short chữ chuyển động. Không lấy view từ video đã chuyển riêng tư.",
    "Đăng đều lúc 19:00 giờ Việt Nam. Nếu từ trong ngày đã công khai thì đăng gói kế tiếp đã kiểm đạt.",
    "Tiêu đề mở đầu bằng từ tiếng Anh để phụ huynh tìm thấy.",
    "Giữ playlist Chào hỏi, Trái cây, Con vật, Màu sắc, Số đếm.",
)

RIVALS = (
    {"name": "Super Simple Songs", "handle": "@SuperSimpleSongs", "subs": "47,4 triệu", "note": "bài hát mẫu giáo, một chủ đề một video, nhân vật cố định"},
    {"name": "Magic English For Kids", "handle": "@magicenglishforkids", "subs": "16,9 nghìn", "note": "kênh Việt, video dài khoảng 4 phút, chữ cái và phát âm, đăng theo tuần"},
    {"name": "English Singsing", "handle": "@EnglishSingsing", "subs": "31,5 nghìn", "note": "bài hát tiếng Anh cho bé, tiêu đề nêu đúng từ cần học"},
)
