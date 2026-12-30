"""Chủ đề mới cho Short song ngữ Bé Vui English.

Mỗi tập là một chuyến phiêu lưu hoặc trò chơi nhỏ với bốn từ. Mỗi câu tiếng Anh
luôn có câu tiếng Việt đi ngay sau. Hình lấy từ bộ Noto Emoji 3D (giấy phép OFL),
lưu trong bevui/assets/hinh.
"""

from __future__ import annotations

from pathlib import Path

ASSETS = Path(__file__).resolve().parent / "assets"
ART = ASSETS / "hinh"


def art_name(emoji: str) -> str:
    return "_".join(f"{ord(ch):x}" for ch in emoji if ord(ch) != 0xFE0F)


def art_path(emoji: str) -> Path:
    return ART / f"{art_name(emoji)}.webp"


# (hình, từ Anh, nghĩa Việt, câu Anh, câu Việt, phụ kiện hoặc số lượng)
def _ep(slug, key, meaning, topic, scene, style, cover, hook, items, search):
    rows = []
    for item in items:
        art, en, vi, line, line_vi = item[:5]
        extra = item[5] if len(item) > 5 else None
        rows.append({
            "art": art, "en": en, "vi": vi, "line": line, "line_vi": line_vi,
            "prop": extra if isinstance(extra, str) else "",
            "count": extra if isinstance(extra, int) else 1,
        })
    return {
        "slug": slug, "word": key, "meaning": meaning, "topic": topic, "scene": scene,
        "style": style, "cover": cover, "hook": list(hook), "items": rows, "search": search,
        "format": "song-ngu",
    }


EPISODES = (
    _ep("dino-egg", "Dinosaur Egg", "Trứng khủng long nở rồi", "kham-pha", "jungle", "box", "🥚",
        ("Look! A giant egg is cracking!", "Nhìn kìa! Quả trứng khổng lồ đang nứt!"),
        [("🦖", "Dinosaur", "Khủng long", "The dinosaur says roar!", "Khủng long kêu gầm gừ!"),
         ("🦕", "Long neck", "Cổ dài", "It has a very long neck.", "Nó có cái cổ rất dài."),
         ("🌋", "Volcano", "Núi lửa", "The volcano is so hot!", "Núi lửa nóng quá!"),
         ("🦴", "Bone", "Khúc xương", "I found a big bone!", "Mình tìm thấy một khúc xương to!")],
        "khủng long tiếng Anh"),
    _ep("shadow-zoo", "Guess the Shadow", "Đoán bóng con vật bí ẩn", "do-vui", "meadow", "shadow", "❓",
        ("Who is hiding in the shadow?", "Ai đang trốn trong cái bóng?"),
        [("🐘", "Elephant", "Con voi", "The elephant has a long nose.", "Con voi có cái vòi dài."),
         ("🦒", "Giraffe", "Hươu cao cổ", "The giraffe is very tall.", "Hươu cao cổ cao lắm."),
         ("🐧", "Penguin", "Chim cánh cụt", "The penguin waddles.", "Chim cánh cụt đi lạch bạch."),
         ("🦘", "Kangaroo", "Chuột túi", "The kangaroo can jump high!", "Chuột túi nhảy cao được!")],
        "đoán con vật tiếng Anh"),
    _ep("space-trip", "Space Trip", "Bay lên vũ trụ cùng Thỏ", "kham-pha", "space", "explore", "🚀",
        ("Three, two, one, blast off!", "Ba, hai, một, phóng lên nào!"),
        [("🚀", "Rocket", "Tên lửa", "The rocket flies so fast!", "Tên lửa bay nhanh quá!"),
         ("🪐", "Planet", "Hành tinh", "This planet has a ring.", "Hành tinh này có một cái vòng."),
         ("👽", "Alien", "Người ngoài hành tinh", "Hello, little alien!", "Xin chào, bạn ngoài hành tinh nhỏ!"),
         ("🌕", "Moon", "Mặt trăng", "I can jump on the moon!", "Mình nhảy được trên mặt trăng!")],
        "vũ trụ tiếng Anh"),
    _ep("silly-animals", "Silly Animals", "Con vật làm chuyện lạ", "hai-huoc", "candy", "silly", "🤪",
        ("Oh no! The animals are so silly today!", "Ôi trời! Hôm nay các con vật ngộ quá!"),
        [("🐷", "Pig", "Con heo", "The pig wears sunglasses!", "Con heo đeo kính râm!", "🕶️"),
         ("🐮", "Cow", "Con bò", "The cow is eating pizza!", "Con bò đang ăn bánh pizza!", "🍕"),
         ("🐸", "Frog", "Con ếch", "The frog is a king!", "Con ếch làm vua!", "👑"),
         ("🐵", "Monkey", "Con khỉ", "The monkey plays the drum!", "Con khỉ chơi trống!", "🥁")],
        "con vật vui nhộn tiếng Anh"),
    _ep("magic-box", "Magic Box", "Hộp quà phép thuật", "do-vui", "magic", "box", "🎁",
        ("What is inside the magic box?", "Trong hộp phép thuật có gì?"),
        [("🧸", "Teddy bear", "Gấu bông", "I love my teddy bear.", "Mình yêu gấu bông của mình."),
         ("🎈", "Balloon", "Bóng bay", "The balloon floats away!", "Bóng bay bay lên rồi!"),
         ("🪁", "Kite", "Con diều", "Let's fly a kite!", "Mình cùng thả diều nhé!"),
         ("🥁", "Drum", "Cái trống", "Boom boom goes the drum!", "Cái trống kêu bùm bùm!")],
        "đồ chơi tiếng Anh"),
    _ep("under-sea", "Under the Sea", "Lặn xuống đáy biển", "kham-pha", "ocean", "explore", "🐳",
        ("Splash! Let's dive under the sea!", "Ùm! Cùng lặn xuống biển nào!"),
        [("🐙", "Octopus", "Bạch tuộc", "The octopus has eight arms.", "Bạch tuộc có tám cái tay."),
         ("🐳", "Whale", "Cá voi", "The whale is huge!", "Cá voi to khổng lồ!"),
         ("🦀", "Crab", "Con cua", "The crab walks sideways.", "Con cua đi ngang."),
         ("🪼", "Jellyfish", "Con sứa", "The jellyfish is dancing.", "Con sứa đang nhảy múa.")],
        "sinh vật biển tiếng Anh"),
    _ep("rescue-team", "Rescue Team", "Đội xe cứu hộ xuất phát", "kham-pha", "city", "explore", "🚒",
        ("Hurry! The rescue team is coming!", "Nhanh lên! Đội cứu hộ đang tới!"),
        [("🚒", "Fire truck", "Xe cứu hỏa", "The fire truck sprays water.", "Xe cứu hỏa phun nước."),
         ("🚑", "Ambulance", "Xe cứu thương", "The ambulance helps sick people.", "Xe cứu thương giúp người bệnh."),
         ("🚓", "Police car", "Xe cảnh sát", "The police car keeps us safe.", "Xe cảnh sát giữ an toàn cho mình."),
         ("🚁", "Helicopter", "Trực thăng", "The helicopter flies up high.", "Trực thăng bay lên cao.")],
        "xe cứu hỏa tiếng Anh"),
    _ep("talking-food", "Talking Food", "Đồ ăn biết nói", "hai-huoc", "kitchen", "explore", "😋",
        ("Hello! The food can talk today!", "Xin chào! Hôm nay đồ ăn biết nói!"),
        [("🥦", "Broccoli", "Bông cải xanh", "I look like a little tree!", "Mình trông giống một cái cây nhỏ!"),
         ("🥕", "Carrot", "Cà rốt", "Rabbits love to eat me!", "Thỏ thích ăn mình lắm!"),
         ("🍩", "Donut", "Bánh vòng", "I have a hole in the middle!", "Mình có một cái lỗ ở giữa!"),
         ("🍦", "Ice cream", "Kem", "Eat me fast, I am melting!", "Ăn mình nhanh lên, mình đang tan!")],
        "đồ ăn tiếng Anh"),
    _ep("fairy-land", "Fairy Land", "Lạc vào xứ cổ tích", "kham-pha", "magic", "explore", "🦄",
        ("Abracadabra! Welcome to fairyland!", "Úm ba la! Chào mừng đến xứ cổ tích!"),
        [("🦄", "Unicorn", "Kỳ lân", "The unicorn has one horn.", "Kỳ lân có một chiếc sừng."),
         ("🐉", "Dragon", "Con rồng", "The dragon can fly.", "Con rồng biết bay."),
         ("🏰", "Castle", "Lâu đài", "The castle is very big.", "Lâu đài to lắm."),
         ("🪄", "Magic wand", "Đũa phép", "Wave the magic wand!", "Vẫy cây đũa phép nào!")],
        "kỳ lân tiếng Anh"),
    _ep("count-bugs", "Count the Bugs", "Đếm côn trùng trong vườn", "dem-choi", "meadow", "count", "🐞",
        ("Buzz buzz! How many bugs can you see?", "Vo ve! Bé thấy bao nhiêu bạn côn trùng?"),
        [("🐞", "One ladybug", "Một con bọ rùa", "The ladybug has spots.", "Bọ rùa có chấm tròn.", 1),
         ("🐝", "Two bees", "Hai con ong", "The bees make honey.", "Những con ong làm mật.", 2),
         ("🦋", "Three butterflies", "Ba con bướm", "The butterflies are pretty.", "Những con bướm thật xinh.", 3),
         ("🐜", "Four ants", "Bốn con kiến", "The ants work hard.", "Những con kiến chăm chỉ.", 4)],
        "đếm số tiếng Anh"),
    _ep("rainbow-paint", "Rainbow Paint", "Cơn mưa màu sắc", "sac-mau", "candy", "explore", "🌈",
        ("Wow! It is raining colors!", "Ôi! Trời đang mưa màu sắc!"),
        [("🍓", "Red", "Màu đỏ", "The strawberry is red.", "Quả dâu tây màu đỏ.", "🔴"),
         ("🍋", "Yellow", "Màu vàng", "The lemon is yellow.", "Quả chanh màu vàng.", "🟡"),
         ("🥒", "Green", "Màu xanh lá", "The cucumber is green.", "Quả dưa leo màu xanh lá.", "🟢"),
         ("🍆", "Purple", "Màu tím", "The eggplant is purple.", "Quả cà tím màu tím.", "🟣")],
        "màu sắc tiếng Anh"),
    _ep("shadow-ride", "Guess the Ride", "Đoán bóng xe cộ", "do-vui", "city", "shadow", "🚦",
        ("Beep beep! Guess what is coming!", "Bíp bíp! Đoán xem xe gì đang tới!"),
        [("🚂", "Train", "Tàu hỏa", "Choo choo goes the train!", "Tàu hỏa kêu tu tu!"),
         ("🚜", "Tractor", "Máy kéo", "The tractor works on the farm.", "Máy kéo làm việc ở nông trại."),
         ("✈️", "Airplane", "Máy bay", "The airplane is in the sky.", "Máy bay ở trên bầu trời."),
         ("🛵", "Scooter", "Xe tay ga", "My dad rides a scooter.", "Bố mình đi xe tay ga.")],
        "phương tiện giao thông tiếng Anh"),
    _ep("snow-day", "Snow Day", "Thỏ đi chơi xứ tuyết", "kham-pha", "snow", "explore", "⛄",
        ("Brrr! It is snowing!", "Lạnh quá! Tuyết đang rơi!"),
        [("⛄", "Snowman", "Người tuyết", "Let's build a snowman!", "Mình cùng đắp người tuyết nhé!"),
         ("❄️", "Snowflake", "Bông tuyết", "A snowflake fell on my nose.", "Một bông tuyết rơi lên mũi mình."),
         ("🧣", "Scarf", "Khăn quàng", "My scarf keeps me warm.", "Khăn quàng giữ ấm cho mình."),
         ("🐻‍❄️", "Polar bear", "Gấu Bắc Cực", "The polar bear loves the snow.", "Gấu Bắc Cực thích tuyết.")],
        "người tuyết tiếng Anh"),
    _ep("animal-band", "Animal Band", "Ban nhạc của muôn thú", "hai-huoc", "stage", "silly", "🎵",
        ("The animal concert is starting!", "Buổi hòa nhạc của muôn thú bắt đầu!"),
        [("🐱", "Piano", "Đàn piano", "The cat plays the piano.", "Mèo chơi đàn piano.", "🎹"),
         ("🐶", "Guitar", "Đàn ghi ta", "The dog plays the guitar.", "Chó chơi đàn ghi ta.", "🎸"),
         ("🐼", "Trumpet", "Kèn đồng", "The panda plays the trumpet.", "Gấu trúc thổi kèn đồng.", "🎺"),
         ("🦊", "Microphone", "Mi-crô", "The fox sings a song.", "Cáo hát một bài hát.", "🎤")],
        "nhạc cụ tiếng Anh"),
    _ep("robot-friend", "Robot Friend", "Người bạn rô-bốt", "kham-pha", "space", "explore", "🤖",
        ("Beep boop! I am a friendly robot!", "Bíp búp! Mình là rô-bốt thân thiện!"),
        [("🤖", "Robot", "Rô-bốt", "The robot can dance.", "Rô-bốt biết nhảy."),
         ("🔋", "Battery", "Cục pin", "The robot needs a battery.", "Rô-bốt cần một cục pin."),
         ("💡", "Light bulb", "Bóng đèn", "The light bulb is bright.", "Bóng đèn sáng quá."),
         ("⚙️", "Gear", "Bánh răng", "The gear goes round and round.", "Bánh răng quay tròn tròn.")],
        "rô-bốt tiếng Anh"),
    _ep("treasure-hunt", "Treasure Hunt", "Đi tìm kho báu", "kham-pha", "beach", "box", "🗺️",
        ("I found a treasure map!", "Mình tìm thấy bản đồ kho báu!"),
        [("🏝️", "Island", "Hòn đảo", "The treasure is on the island.", "Kho báu ở trên hòn đảo."),
         ("🦜", "Parrot", "Con vẹt", "The parrot says hello!", "Con vẹt nói xin chào!"),
         ("🗝️", "Key", "Chìa khóa", "This key opens the box.", "Chìa khóa này mở được chiếc hộp."),
         ("💎", "Diamond", "Kim cương", "The diamond is shiny!", "Viên kim cương lấp lánh!")],
        "kho báu tiếng Anh"),
    _ep("animal-sounds", "Who Says That", "Ai kêu thế nhỉ", "do-vui", "farm", "shadow", "👂",
        ("Listen! Who makes that sound?", "Nghe này! Ai kêu thế nhỉ?"),
        [("🦁", "Lion", "Sư tử", "The lion roars loudly.", "Sư tử gầm thật to."),
         ("🐑", "Sheep", "Con cừu", "The sheep says baa baa.", "Con cừu kêu be be."),
         ("🐓", "Rooster", "Gà trống", "The rooster wakes me up.", "Gà trống đánh thức mình dậy."),
         ("🦉", "Owl", "Cú mèo", "The owl says hoo hoo.", "Cú mèo kêu hú hú.")],
        "tiếng kêu con vật tiếng Anh"),
    _ep("move-like", "Move Like Animals", "Vận động như muôn thú", "van-dong", "jungle", "explore", "🤸",
        ("Stand up and move with me!", "Đứng dậy và vận động cùng mình nào!"),
        [("🐇", "Jump", "Nhảy", "Jump like a bunny!", "Nhảy như chú thỏ!"),
         ("🦅", "Flap", "Vỗ cánh", "Flap your arms like a bird!", "Vỗ tay như cánh chim!"),
         ("🐢", "Walk slowly", "Đi chậm", "Walk slowly like a turtle.", "Đi chậm như chú rùa."),
         ("🐆", "Run fast", "Chạy nhanh", "Run fast like a cheetah!", "Chạy nhanh như báo!")],
        "vận động tiếng Anh cho bé"),
    _ep("weather-magic", "Weather Magic", "Thời tiết đổi xoành xoạch", "kham-pha", "sky", "explore", "🌦️",
        ("Look up! The weather keeps changing!", "Nhìn lên! Thời tiết thay đổi liên tục!"),
        [("☀️", "Sunny", "Trời nắng", "It is sunny today.", "Hôm nay trời nắng."),
         ("🌧️", "Rainy", "Trời mưa", "Take your umbrella!", "Mang ô theo nhé!", "☂️"),
         ("🌬️", "Windy", "Trời gió", "My hat is flying away!", "Mũ của mình bay mất rồi!", "👒"),
         ("⛈️", "Thunder", "Sấm", "Boom! I hear thunder!", "Đùng! Mình nghe thấy sấm!")],
        "thời tiết tiếng Anh"),
    _ep("birthday-party", "Birthday Party", "Tiệc sinh nhật bất ngờ", "hai-huoc", "candy", "box", "🎂",
        ("Surprise! Happy birthday!", "Bất ngờ chưa! Chúc mừng sinh nhật!"),
        [("🎂", "Cake", "Bánh kem", "Blow out the candles!", "Thổi nến nào!"),
         ("🎉", "Party", "Bữa tiệc", "Let's have a party!", "Mình cùng mở tiệc nào!"),
         ("🍭", "Lollipop", "Kẹo mút", "The lollipop is sweet.", "Kẹo mút ngọt lắm."),
         ("🍪", "Cookie", "Bánh quy", "One cookie for you!", "Một chiếc bánh cho bạn!")],
        "sinh nhật tiếng Anh"),
    _ep("count-stars", "Count in Space", "Đếm sao trên trời", "dem-choi", "space", "count", "🔭",
        ("Look through the telescope!", "Nhìn qua kính thiên văn nào!"),
        [("⭐", "One star", "Một ngôi sao", "The star is twinkling.", "Ngôi sao đang lấp lánh.", 1),
         ("🛸", "Two spaceships", "Hai phi thuyền", "The spaceships are flying.", "Hai phi thuyền đang bay.", 2),
         ("☄️", "Three comets", "Ba sao chổi", "The comets zoom by.", "Ba sao chổi vụt qua.", 3),
         ("🌍", "Four planets", "Bốn hành tinh", "The planets go around.", "Bốn hành tinh quay vòng quanh.", 4)],
        "số đếm tiếng Anh"),
    _ep("little-doctor", "Little Doctor", "Bác sĩ nhí khám bệnh", "kham-pha", "room", "explore", "🩺",
        ("Teddy is sick. Let's help him!", "Gấu bông bị ốm. Mình giúp bạn ấy nhé!"),
        [("🩺", "Doctor", "Bác sĩ", "I am a little doctor.", "Mình là bác sĩ nhí."),
         ("🌡️", "Thermometer", "Nhiệt kế", "Let's check your temperature.", "Để mình đo nhiệt độ cho bạn."),
         ("🩹", "Bandage", "Băng dán", "A bandage for your knee.", "Một miếng băng cho đầu gối của bạn."),
         ("❤️", "Heart", "Trái tim", "Thump thump! Your heart is strong.", "Thình thịch! Tim bạn khỏe lắm.")],
        "bác sĩ tiếng Anh"),
    _ep("shadow-fruit", "Guess the Fruit", "Đoán bóng trái cây", "do-vui", "kitchen", "shadow", "🧺",
        ("Yummy! Can you guess this fruit?", "Ngon quá! Bé đoán được quả gì không?"),
        [("🍍", "Pineapple", "Quả dứa", "The pineapple wears a crown.", "Quả dứa đội vương miện."),
         ("🍉", "Watermelon", "Dưa hấu", "Watermelon is juicy.", "Dưa hấu nhiều nước."),
         ("🥥", "Coconut", "Quả dừa", "I drink coconut water.", "Mình uống nước dừa."),
         ("🥝", "Kiwi", "Quả kiwi", "The kiwi is green inside.", "Bên trong quả kiwi màu xanh.")],
        "trái cây tiếng Anh"),
    _ep("night-forest", "Night Forest", "Khu rừng về đêm", "kham-pha", "night", "explore", "🌙",
        ("Shh! Who is awake at night?", "Suỵt! Ai còn thức vào ban đêm?"),
        [("🦇", "Bat", "Con dơi", "The bat sleeps upside down.", "Con dơi ngủ treo ngược."),
         ("🦝", "Raccoon", "Gấu mèo", "The raccoon wears a mask.", "Gấu mèo đeo mặt nạ."),
         ("🦔", "Hedgehog", "Con nhím", "The hedgehog rolls into a ball.", "Con nhím cuộn tròn như quả bóng."),
         ("🐺", "Wolf", "Chó sói", "The wolf howls at the moon.", "Chó sói hú dưới trăng.")],
        "động vật ban đêm tiếng Anh"),
    _ep("giant-tiny", "Big and Small", "Khổng lồ và tí hon", "hai-huoc", "meadow", "size", "🔍",
        ("Is it big or is it small?", "Nó to hay nó nhỏ?"),
        [("🐋", "Big", "To", "The whale is big.", "Cá voi thì to.", "big"),
         ("🐟", "Small", "Nhỏ", "The fish is small.", "Con cá thì nhỏ.", "small"),
         ("🦒", "Tall", "Cao", "The giraffe is tall.", "Hươu cao cổ thì cao.", "big"),
         ("🐁", "Short", "Thấp", "The mouse is short.", "Con chuột thì thấp.", "small")],
        "từ trái nghĩa tiếng Anh"),
    _ep("face-game", "Funny Faces", "Trò chơi làm mặt", "cam-xuc-moi", "candy", "explore", "😜",
        ("Make a funny face with me!", "Làm mặt ngộ nghĩnh cùng mình nào!"),
        [("😄", "Happy", "Vui", "I am so happy!", "Mình vui quá!"),
         ("😲", "Surprised", "Ngạc nhiên", "Wow, I am surprised!", "Ôi, mình ngạc nhiên quá!"),
         ("😠", "Angry", "Tức giận", "Take a deep breath.", "Hít một hơi thật sâu."),
         ("😴", "Sleepy", "Buồn ngủ", "I am sleepy now.", "Giờ mình buồn ngủ rồi.")],
        "cảm xúc tiếng Anh"),
    _ep("camp-out", "Camping Trip", "Chuyến cắm trại trong rừng", "kham-pha", "jungle", "explore", "🏕️",
        ("Pack your bag! We are going camping!", "Xếp ba lô nào! Mình đi cắm trại!"),
        [("🎒", "Backpack", "Ba lô", "My backpack is ready.", "Ba lô của mình sẵn sàng rồi."),
         ("⛺", "Tent", "Cái lều", "We sleep in a tent.", "Chúng mình ngủ trong lều."),
         ("🔦", "Flashlight", "Đèn pin", "Turn on the flashlight.", "Bật đèn pin lên."),
         ("🍄", "Mushroom", "Cây nấm", "Look, but do not eat it!", "Chỉ nhìn thôi, đừng ăn nhé!")],
        "cắm trại tiếng Anh"),
    _ep("construction", "Build It Up", "Công trường tí hon", "kham-pha", "city", "explore", "🏗️",
        ("Rumble rumble! Let's build a house!", "Rầm rầm! Cùng xây nhà nào!"),
        [("🚚", "Truck", "Xe tải", "The truck carries sand.", "Xe tải chở cát."),
         ("🏗️", "Crane", "Cần cẩu", "The crane lifts heavy things.", "Cần cẩu nâng những vật nặng."),
         ("🧱", "Brick", "Viên gạch", "Stack the bricks.", "Xếp gạch lên nào."),
         ("🔨", "Hammer", "Cái búa", "Tap tap with the hammer.", "Gõ cốc cốc bằng búa.")],
        "xe công trình tiếng Anh"),
)

TOPIC_NAMES = {
    "kham-pha": "Phiêu lưu khám phá",
    "do-vui": "Đố vui đoán hình",
    "hai-huoc": "Chuyện lạ vui nhộn",
    "dem-choi": "Vừa chơi vừa đếm",
    "sac-mau": "Sắc màu kỳ diệu",
    "van-dong": "Vận động theo",
    "cam-xuc-moi": "Trò chơi cảm xúc",
}

# Mỗi tập vào một playlist đã có trên Studio.
PLAYLISTS = {
    "dino-egg": "Con vật", "shadow-zoo": "Con vật", "space-trip": "Thiên nhiên",
    "silly-animals": "Con vật", "magic-box": "Đồ dùng", "under-sea": "Con vật",
    "rescue-team": "Xe cộ", "talking-food": "Đồ ăn", "fairy-land": "Con vật",
    "count-bugs": "Số đếm", "rainbow-paint": "Màu sắc", "shadow-ride": "Xe cộ",
    "snow-day": "Thiên nhiên", "animal-band": "Đồ dùng", "robot-friend": "Đồ dùng",
    "treasure-hunt": "Thiên nhiên", "animal-sounds": "Con vật", "move-like": "Hành động",
    "weather-magic": "Thiên nhiên", "birthday-party": "Đồ ăn", "count-stars": "Số đếm",
    "little-doctor": "Đồ dùng", "shadow-fruit": "Trái cây", "night-forest": "Con vật",
    "giant-tiny": "Con vật", "face-game": "Cảm xúc", "camp-out": "Thiên nhiên",
    "construction": "Xe cộ",
}

DECOR = ("✨", "⭐", "❓", "☁️", "🌴", "🌲", "🌳", "🐚", "🪸", "🌼", "🌻", "🌙", "🎵", "🎶", "❤️", "🌿")

OUTROS = (
    ("Great job! Bye-bye!", "Giỏi quá! Tạm biệt nhé!"),
    ("You did it! See you soon!", "Bé làm được rồi! Hẹn gặp lại nhé!"),
    ("Wonderful! High five!", "Tuyệt vời! Đập tay nào!"),
)


def by_key(key: str) -> dict | None:
    return next((ep for ep in EPISODES if ep["word"] == key), None)


def playlist_for(ep: dict) -> str:
    return f"{PLAYLISTS[ep['slug']]} | Bé Vui English"


def script(ep: dict, quiz: bool = True) -> list[dict]:
    """Danh sách cảnh. Mỗi cảnh gồm các cặp (Anh, Việt)."""
    index = EPISODES.index(ep) if ep in EPISODES else 0
    scenes = [{"kind": "hook", "pairs": [tuple(ep["hook"])]}]
    for i, item in enumerate(ep["items"]):
        scenes.append({"kind": "item", "item": i, "pairs": [(item["en"], item["vi"]), (item["line"], item["line_vi"])]})
    if quiz:
        target = (index * 3 + 1) % 4
        item = ep["items"][target]
        others = [i for i in range(4) if i != target][:2]
        choices = others[:]
        choices.insert(index % 3, target)
        scenes.append({"kind": "quiz", "item": target, "choices": choices,
                       "pairs": [(f"Find this one: {item['en']}!", f"Tìm hình này nhé: {item['vi']}!")]})
        scenes.append({"kind": "answer", "item": target, "choices": choices,
                       "pairs": [(f"Yes! {item['en']}!", f"Đúng rồi! {item['vi']}!")]})
    scenes.append({"kind": "outro", "pairs": [OUTROS[index % len(OUTROS)]]})
    return scenes


def title_for(ep: dict) -> str:
    for tail in (" | Tiếng Anh cho bé song ngữ", " | Tiếng Anh cho bé", ""):
        title = f"{ep['word']} | {ep['meaning']}{tail}"
        if len(title) <= 100:
            return title
    return title[:100]


def tags_for(ep: dict) -> list[str]:
    tags = [ep["word"], ep["meaning"], ep["search"], "tiếng Anh cho bé", "tiếng Anh song ngữ cho bé"]
    tags += [item["en"] for item in ep["items"][:2]]
    return list(dict.fromkeys(tags))


def description_for(ep: dict) -> str:
    lines = "\n".join(f"{it['en']} — {it['vi']}: {it['line']} {it['line_vi']}" for it in ep["items"])
    return (
        f"{ep['word']} — {ep['meaning']}. {ep['search'].capitalize()} cho bé.\n"
        "Học tiếng Anh song ngữ: một câu tiếng Anh, một câu tiếng Việt ngay sau.\n\n"
        f"{lines}\n\n"
        "Bé Vui English — Thỏ thầy cùng bé 1 đến 6 tuổi khám phá thế giới.\n"
        "Ba mẹ xem cùng bé và nhắc lại theo Thỏ thầy.\n"
        "Video dành cho trẻ em. Nội dung học mà chơi, không có đường link ngoài.\n\n"
        "#BeVuiEnglish #HocTiengAnhChoBe #TiengAnhSongNgu #Shorts"
    )


def all_art() -> set[str]:
    found = set(DECOR)
    for ep in EPISODES:
        found.add(ep["cover"])
        for it in ep["items"]:
            found.add(it["art"])
            if it["prop"] and it["prop"] not in ("big", "small"):
                found.add(it["prop"])
    return found
