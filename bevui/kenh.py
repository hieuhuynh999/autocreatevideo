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
    {"id": "1LVjKSV0Ft8", "kind": "short", "title": "Goodbye | Tạm biệt | Bé học tiếng Anh | Bé Vui English", "views": 0, "duration": 21},
    {"id": "J8M8aIxC7vE", "kind": "short", "title": "Hello | Xin chào | Bé học tiếng Anh | Bé Vui English", "views": 5, "duration": 21},
    {"id": "ujmqc6e35wg", "kind": "short", "title": "Banana | Quả chuối | Bé học tiếng Anh | Bé Vui English", "views": 0, "duration": 21},
    {"id": "-_Oa81pnYNU", "kind": "short", "title": "Apple | Quả táo | Quả táo tiếng Anh | Bé Vui English", "views": 0, "duration": 20},
)

# Việc còn lại sau khi đã ẩn video lỗi và video watermark.
CLEANUP = (
    "Mỗi ngày một video dài từ 9 phút trở lên và một Short khoảng 50 giây cắt từ video dài đó. Các ngày nối tiếp nhau theo chuyến phiêu lưu của Thỏ thầy. Mỗi ngày một kiểu chơi, không lặp chủ đề hay từ. Mỗi câu tiếng Anh có câu tiếng Việt đọc ngay sau.",
    "Dựng lúc 07:00 giờ Việt Nam và đăng ngay khi kiểm định đạt. Ngày không đăng được thì dời bài sang ngày kế tiếp.",
    "Tiêu đề mở đầu bằng tên chủ đề tiếng Anh, rồi tên tiếng Việt gợi tò mò và câu tìm tiếng Anh cho bé.",
    "Giữ playlist Chào hỏi, Trái cây, Con vật. Tạo sẵn playlist chủ đề còn thiếu trước ngày từ đó được đăng.",
    "Video mới đăng phải được gắn vào playlist đúng chủ đề.",
)

RIVALS = (
    {"name": "Super Simple Songs", "handle": "@SuperSimpleSongs", "subs": "47,4 triệu", "note": "bài hát mẫu giáo, một chủ đề một video, nhân vật cố định"},
    {"name": "Magic English For Kids", "handle": "@magicenglishforkids", "subs": "16,9 nghìn", "note": "kênh Việt, video dài khoảng 4 phút, chữ cái và phát âm, đăng theo tuần"},
    {"name": "English Singsing", "handle": "@EnglishSingsing", "subs": "31,5 nghìn", "note": "bài hát tiếng Anh cho bé, tiêu đề nêu đúng từ cần học"},
)
