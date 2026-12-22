"""Hằng số kênh Bé Vui English. Ngách: video tiếng Anh cho bé 1–6 tuổi."""

CHANNEL_ID = "UCaPmY_-r53SO7qrmvAPlr4g"
HANDLE = "@BeVuiEnglish"
CHANNEL_URL = "https://www.youtube.com/@BeVuiEnglish"
VIDEOS_URL = "https://www.youtube.com/@BeVuiEnglish/videos"
SHORTS_URL = "https://www.youtube.com/@BeVuiEnglish/shorts"
STUDIO = f"https://studio.youtube.com/channel/{CHANNEL_ID}"
MAIL_TO = "huynhtronghieuiuh@gmail.com"

# Video công khai đo ngày 2026-12-22. Dùng khi trang xem không trả đủ số.
KNOWN = (
    {"id": "yqf_DlpIBWI", "kind": "dai", "title": "Lớp Học Đếm Số Của Thầy Thỏ 🐰 | Bé Vui English Cùng Các Con Vật Đáng Yêu", "views": 2, "duration": 9},
    {"id": "8lLfGI4CtSM", "kind": "dai", "title": "Lớp Học Đếm Số Của Thầy Thỏ 🐰 | Bé Vui English Cùng Các Con Vật Đáng Yêu", "views": 0, "duration": 9},
    {"id": "thO-H8TnpUA", "kind": "dai", "title": "Bé Học Đếm Số Từ 1 Đến 10 Qua Bài Hát Tiếng Anh 🎈 | Bé Vui English", "views": 3, "duration": 9},
    {"id": "w5i8NFxJ7K4", "kind": "short", "title": "Học Tiếng Anh Cùng Bé: Các Câu Chào Hỏi Cơ Bản (Hello & Goodbye)", "views": 5, "duration": 18},
    {"id": "FO9PQwDzsTk", "kind": "short", "title": "Ong Bông và Châu Chấu Lá: Bài Học Nhỏ Về Sự Quan Tâm Và Sẻ Chia", "views": 4, "duration": 52},
    {"id": "9oRQQvoHhPM", "kind": "short", "title": "Learn Fruits in English 🍎🍌🍊 | Apple Banana Orange | For Kids 2–5", "views": 21, "duration": 43},
    {"id": "JFgcmIbPvug", "kind": "short", "title": "Chú Chó Nhỏ Woof Woof 🐶 | Bé Học Tiếng Anh Về Con Vật Cực Vui", "views": 5, "duration": 23},
    {"id": "5yjUNaJoxLQ", "kind": "short", "title": "Chú Thỏ Con Đáng Yêu 🐰 Bé Học Tiếng Anh Qua Bài Hát \"I'm a Little Bunny\"", "views": 5, "duration": 20},
    {"id": "gDYpsstcn3s", "kind": "short", "title": "Học Chữ Cái Tiếng Anh Qua Hình Ảnh: Táo, Bóng, Mèo, Chó 🐱🐶 | Bé Vui English", "views": 36, "duration": 29},
    {"id": "Eq3DL4U-FAo", "kind": "short", "title": "Chào Bạn, Tớ Là Sư Tử Leo! Video Giới Thiệu Bản Thân Siêu Đáng Yêu", "views": 14, "duration": 8},
)

# Việc dọn kênh trước khi đăng bài mới. Không tự ẩn video.
CLEANUP = (
    "Ẩn 3 video dài 9 giây: yqf_DlpIBWI, 8lLfGI4CtSM, thO-H8TnpUA. Tiêu đề hứa bài hát đếm số nhưng video chỉ vài giây, và hai video trùng tên.",
    "Ẩn Short 8 giây Eq3DL4U-FAo nếu không dựng lại. Video quá ngắn, có watermark Pippit.",
    "Làm lại các Short còn watermark Veo, Pippit hoặc Canva trước khi dùng làm video đại diện.",
    "Đánh dấu cả kênh là nội dung dành cho trẻ em. Tắt bình luận theo quy định trẻ em.",
    "Đặt banner, avatar Thỏ thầy và 5 playlist: Chữ cái, Số đếm, Màu sắc, Con vật, Chào hỏi.",
)

RIVALS = (
    {"name": "Super Simple Songs", "handle": "@SuperSimpleSongs", "subs": "47,4 triệu", "note": "bài hát mẫu giáo, một chủ đề một video, nhân vật cố định"},
    {"name": "Magic English For Kids", "handle": "@magicenglishforkids", "subs": "16,9 nghìn", "note": "kênh Việt, video dài khoảng 4 phút, chữ cái và phát âm, đăng theo tuần"},
    {"name": "English Singsing", "handle": "@EnglishSingsing", "subs": "31,5 nghìn", "note": "bài hát tiếng Anh cho bé, tiêu đề nêu đúng từ cần học"},
)
