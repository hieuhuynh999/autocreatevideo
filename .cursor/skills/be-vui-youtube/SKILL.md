---
name: be-vui-youtube
description: >-
  Applies the eleven YouTube agent skills to Bé Vui English kids Shorts:
  hook, title, edit, retention, niche comparison, and channel audit. Use when
  making or reviewing Bé Vui videos, titles, or weekly channel decisions.
---

# Bé Vui và bộ skill YouTube

Nguồn: `vendor/youtube-agent-skill`, giấy phép MIT, bản quyền Jake Schincariol. Đọc skill gốc khi cần công cụ. Kênh này là nội dung trẻ em, nên các luật dưới đây thắng skill gốc.

Giọng kênh: `bevui/voice.md`. Lời nói full tiếng Anh. Nghĩa tiếng Việt chỉ hiện trên hình.

## Dùng thế nào

- `/yt-script`: mở bằng `Look!` cộng đúng từ. Không intro kênh. Mỗi nhịp ghi rõ hình và động tác Thỏ thầy. Chấm hook người lớn bằng `hookscore.py` chỉ để loại câu dài, không bắt Short trẻ em phải có stakes hay chữ "you".
- `/yt-package`: từ tiếng Anh đứng đầu tiêu đề. Thumbnail là một từ, không lặp cả tiêu đề. Bỏ luật bắt buộc có số. Short bị cắt trên điện thoại vẫn phải còn từ cần học.
- `/yt-edit`: cắt khoảng lặng dài. Giữ nhịp nhắc lại, vì bé cần nghe lại.
- `/yt-shorts`: video Chủ nhật dài có thể cắt thành Short một từ. Mỗi Short vẫn phải tự đứng được.
- `/yt-retention`: khi Studio xuất được file giữ chân, tìm giây bé thoát. Kênh mới thường chưa đủ dữ liệu. Không bịa số.
- `/yt-viral`: so kênh cùng ngách bằng mức vượt trung vị của chính kênh đó. Chỉ xem trang công khai. Không lấy hình, nhạc, nhân vật.
- `/yt-audit`: mỗi lần chỉ chọn một việc sửa trước. Với kênh này, việc đó là 2 giây đầu phải thấy từ và nhân vật đang diễn đúng từ đó. Hình của từ không được biến mất khi chữ bay. Khi Thỏ thầy ăn, tay đặt lên quả và mặt vẫn hiện rõ. Khi Thỏ thầy cầm, hai tay đặt lên con vật và mặt con vật vẫn hiện rõ. Hình của từ phải khác Thỏ thầy: con thỏ bài học là một chú thỏ nâu, không mặc áo xanh. Màu hiện bằng quả bóng lớn. Số hiện bằng đúng số quả táo. Chữ B hiện bằng quả bóng rổ có đường kẻ, không vẽ mặt. Hình tròn, hình vuông và ngôi sao hiện bằng hình đặc. Ngôi sao có 5 cánh. Mom là người lớn tóc dài, mặc váy. Dad là người lớn tóc ngắn, mặc áo. Eyes là hai mắt to biết chớp. Hands là hai bàn tay có ngón. Bird là con chim có đầu, cánh, mỏ và đuôi. Hello là một bàn tay vẫy thẳng. Goodbye là bàn tay vẫy ngang. Please là hai bàn tay chắp lại. Thank you là một trái tim. Fish là con cá có đuôi và vây. Duck là con vịt vàng có mỏ. Grapes là chùm nho. Milk là hộp sữa. Pink và Black hiện bằng quả bóng lớn. Four và Five hiện bằng đúng số quả táo. Triangle là hình tam giác đặc. Rectangle là hình chữ nhật đặc. Baby là em bé. Grandma là bà tóc bạc. Nose là một khuôn mặt có chiếc mũi to. Ears là một khuôn mặt có hai tai. Water là một cốc nước. Bread là ổ bánh mì. White và Brown hiện bằng quả bóng lớn. Mouth là một khuôn mặt có miệng mở. Feet là hai bàn chân có gót và ngón ở phía trước. Grandpa là ông tóc bạc đeo kính. Brother là anh trai. Sun là mặt trời có tia. Moon là mặt trăng khuyết. Jump là một bạn nhỏ đang nhảy. Run là một bạn nhỏ đang chạy. Happy là mặt cười. Sad là mặt buồn có giọt nước mắt. Chữ H và Hat hiện bằng một cái mũ có vành. Chữ I hiện bằng cây kem ốc quế. Rice là một bát cơm có hơi. Egg là quả trứng. Purple hiện bằng quả bóng lớn. Six hiện bằng đúng sáu quả táo. Cow là con bò có sừng. Pig là con heo hồng có mũi. Sister là chị gái mặc váy. Hair là một khuôn mặt có tóc. Rain là đám mây có giọt mưa rơi. Tree là cái cây có tán lá. Sleep là một bạn nhỏ đang nằm ngủ. Sit là một bạn nhỏ đang ngồi ghế. Shoes là hai chiếc giày, khác với đôi chân trần. Chữ J và Juice là ly nước ép có ống hút. Chữ K là cái diều có đuôi. Cake là bánh kem có một cây nến. Seven và Eight hiện bằng đúng số quả táo. Horse là con ngựa có bờm. Sheep là con cừu có lông xoăn. Flower là bông hoa có cánh. Cloud là đám mây, không có mưa. Walk là một bạn nhỏ đang bước. Drink là một bạn nhỏ đang uống nước. Book là quyển sách mở. Cup là cái cốc có quai. Chữ L và Lemon là quả chanh vàng có lá. Chữ M là mặt trăng khuyết. Corn là bắp ngô vàng có lá xanh. Nine và Ten hiện bằng đúng số quả táo. Goat là con dê có sừng và râu. Chicken là con gà có mào đỏ và mỏ. Leaf là chiếc lá có gân. Sky là bầu trời xanh có mặt trời và mây. Clap là hai bàn tay đang vỗ. Eat là một bạn nhỏ đang ăn táo. Pencil là bút chì có đầu nhọn. Bag là cái cặp có quai. Chữ N và Nest là tổ chim có trứng. Chữ O hiện bằng quả cam. Lion là con sư tử có bờm. Elephant là con voi có vòi. Spoon là cái thìa. Soup là bát súp có hơi. Mango là quả xoài có lá. Monkey là con khỉ có tai tròn và đuôi. Frog là con ếch xanh có mắt to. Gray hiện bằng quả bóng lớn. Arm là một cánh tay có bàn tay. Stand là một bạn nhỏ đứng thẳng. Door là cái cửa có tay nắm. Chữ P hiện bằng con heo. Chữ Q hiện bằng vương miện. Bear là con gấu có tai tròn. Turtle là con rùa có mai. Bed là cái giường có gối. Window là cửa sổ bốn ô kính. Noodles là bát mì có hơi. Cheese là miếng phô mai có lỗ. Grass là các ngọn cỏ. Bee là con ong vàng có sọc và cánh. Open là cánh cửa đang mở. Close là cánh cửa đang đóng. Car là xe hơi có bánh. Bus là xe buýt có cửa kính.
- `/yt-plan`: giữ nhịp đăng đều lúc 19:00 giờ Việt Nam. Không đổi sang lịch người lớn nếu chưa có số liệu kênh.
- `/yt-seo`: hai dòng đầu mô tả nêu từ tiếng Anh và nghĩa, rồi mới tới câu bé nhắc lại. Tag chỉ để phụ huynh gõ đúng từ. Không nhồi tag. Video để tiếng Anh, tiêu đề để tiếng Việt, danh mục Giáo dục.
- `/yt-chapters`: chỉ dùng cho video dài Chủ nhật, và chỉ khi đủ luật chương của YouTube.
- `/yt-comment`: kênh trẻ em tắt bình luận. Không trả lời, không ghim, không thả tim.

## Cổng

Kiểm định `bevui/kiem_dinh.py` và `bevui/so_sanh.py` vẫn phải đạt trước khi đăng. Chữ bay phải nằm bên trái mặt trời, không đè lên mặt trời. Skill này không tự đăng.

Sau khi đăng, mở lại trang sửa và chỉ báo đã gắn thẻ khi còn đủ thẻ, gồm câu nghĩa tiếng Việt cộng "tiếng Anh". Mở playlist chủ đề và đếm video. Chỉ báo đã gắn playlist khi Short mới nằm trong danh sách đó. Video dài Chủ nhật vào playlist Ôn tuần, tiêu đề mở đầu bằng "Học tiếng Anh cho bé" rồi nêu từ đầu và từ cuối của tuần, ảnh thu nhỏ ghi Ôn cả tuần. Câu tìm rộng "học tiếng anh cho bé" đang do video dài khoảng 5 phút đứng đầu, nên video Chủ nhật phải mang đúng câu đó. Thẻ Trang chủ của kênh trẻ em đang để trống, nên giữ thẻ này tắt để người vào kênh thấy ngay video. Phần lớn lượt xem Short đến từ tìm kiếm YouTube, nên tiêu đề vẫn mở đầu bằng từ tiếng Anh và nghĩa tiếng Việt.
