"""So Short Bé Vui với khuôn đối thủ cùng ngách trước khi đăng.

Đối thủ mẫu giáo giữ một chủ đề, chữ to, hình chuyển động, Short dưới 60 giây.
Không lấy hình, nhạc hay nhân vật của họ.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import dung
import kiem_dinh

# Short đối thủ cùng ngách thường nằm trong khoảng này.
RIVAL_SHORT = (15.0, 59.0)
# English Singsing và Super Simple để nhân vật và chữ chiếm gần hết khung, đổi cảnh liên tục.
MIN_MOTION = 8.0


def _motion_score(video: Path) -> float:
    """Đo mức đổi hình ở vùng chữ và hình, so với Short đối thủ đã xem."""
    from PIL import Image, ImageChops, ImageStat

    shots = []
    for stamp in ("0.7", "1.8", "6.2", "7.6"):
        dest = video.with_name(video.stem + f"-{stamp}.rival.png")
        subprocess.run(
            [dung.ffmpeg(), "-y", "-ss", stamp, "-i", str(video), "-frames:v", "1", str(dest)],
            capture_output=True,
        )
        if dest.exists():
            shots.append(Image.open(dest).convert("RGB").crop((60, 340, 1020, 1040)))
            dest.unlink(missing_ok=True)
    if len(shots) < 4:
        return 0.0
    scores = []
    for left, right in zip(shots, shots[1:]):
        diff = ImageChops.difference(left, right)
        scores.append(sum(ImageStat.Stat(diff).mean) / 3)
    return sum(scores) / len(scores)


def _scene_score(video: Path, duration: float) -> float:
    """Mức đổi cảnh giữa các khung rải đều trong video song ngữ."""
    from PIL import Image, ImageChops, ImageStat

    shots = []
    for i in range(8):
        dest = video.with_name(f".{video.stem}-{i}.rival.png")
        subprocess.run([dung.ffmpeg(), "-y", "-ss", f"{duration * (i + 0.5) / 8:.2f}", "-i", str(video),
                        "-frames:v", "1", "-vf", "scale=270:480", str(dest)], capture_output=True)
        if dest.exists():
            shots.append(Image.open(dest).convert("RGB").crop((15, 80, 255, 270)))
            dest.unlink(missing_ok=True)
    if len(shots) < 8:
        return 0.0
    return sum(sum(ImageStat.Stat(ImageChops.difference(a, b)).mean) / 3 for a, b in zip(shots, shots[1:])) / 7


def _compare_new(folder: Path) -> tuple[bool, str]:
    errors = []
    lines = [
        "So với đối thủ cùng ngách trước khi đăng:",
        "- Super Simple Songs: một chủ đề, nhân vật chuyển động, Short khoảng 19–79 giây.",
        "- English Singsing: chữ và hình đi cùng từ, có trò chơi nhắc lại.",
        "- Magic English For Kids: tiêu đề nêu rõ điều bé sẽ học.",
        "Bản của mình: video dài từ 9 phút, 16 từ, truyện ngắn và trò chơi ôn tập; Short 40–75 giây cắt từ video dài.",
    ]
    long_video = folder / "video-dai.mp4"
    length = (kiem_dinh.probe(long_video)["duration"] or 0) if long_video.exists() else 0
    if not kiem_dinh.NEW_LONG[0] <= length <= kiem_dinh.NEW_LONG[1]:
        errors.append(f"video-dai: {length:.1f}s ngoài khoảng 9–15 phút")
    else:
        score = _scene_score(long_video, length)
        if score < MIN_MOTION:
            errors.append(f"video-dai: mức đổi cảnh {score:.1f} còn yếu")
        lines.append(f"video-dai: {length:.1f}s, mức đổi cảnh {score:.1f}")
    for name in ("short-1",):
        video, meta_path = folder / f"{name}.mp4", folder / f"{name}.json"
        if not video.exists() or not meta_path.exists():
            errors.append(f"Thiếu {name}")
            continue
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        duration = kiem_dinh.probe(video)["duration"] or 0
        if not kiem_dinh.NEW_SHORT[0] <= duration <= kiem_dinh.NEW_SHORT[1]:
            errors.append(f"{name}: {duration:.1f}s ngoài khoảng 40–75 giây")
        if meta.get("voice") != "en-vi" or (meta.get("scenes") or 0) < 6:
            errors.append(f"{name}: thiếu lời song ngữ hoặc quá ít cảnh")
        score = _scene_score(video, duration)
        if score < MIN_MOTION:
            errors.append(f"{name}: mức đổi cảnh {score:.1f} còn yếu")
        lines.append(f"{name}: {duration:.1f}s, chủ đề {meta.get('word')}, mức đổi cảnh {score:.1f}")
    report = "\n".join(lines)
    if errors:
        return False, "CHƯA ĐẠT SO ĐỐI THỦ\n" + "\n".join(f"- {item}" for item in errors) + "\n" + report
    return True, "ĐẠT SO ĐỐI THỦ\n" + report


def compare(folder: Path) -> tuple[bool, str]:
    if kiem_dinh._new_day(folder):
        return _compare_new(folder)
    errors = []
    lines = [
        "So với đối thủ cùng ngách trước khi đăng:",
        "- Super Simple Songs: một chủ đề, nhân vật chuyển động, Short khoảng 19–79 giây.",
        "- English Singsing: chữ và hình đi cùng từ, nhịp nhắc lại.",
        "- Magic English For Kids: tiêu đề nêu đúng từ cần học.",
        "Bản của mình phải có chữ bay nhảy hoặc hóa thành hình, một từ, 15–59 giây.",
    ]
    for name in ("short-1", "short-2"):
        video = folder / f"{name}.mp4"
        meta_path = folder / f"{name}.json"
        if not video.exists() or not meta_path.exists():
            errors.append(f"Thiếu {name}")
            continue
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        duration = kiem_dinh.probe(video)["duration"] or 0
        if not RIVAL_SHORT[0] <= duration <= RIVAL_SHORT[1]:
            errors.append(f"{name}: {duration:.1f}s lệch khoảng Short đối thủ 15–59 giây")
        if meta.get("motion") != "chu-bay-va-hoa":
            errors.append(f"{name}: chưa đạt mức chuyển động của đối thủ")
        if meta.get("action") != "nhan-vat" or meta.get("voice") != "full-en":
            errors.append(f"{name}: đối thủ cho nhân vật diễn và nói tiếng Anh, bản này chưa làm vậy")
        if not meta.get("word"):
            errors.append(f"{name}: thiếu từ để so với tiêu đề đối thủ")
        score = _motion_score(video)
        if score < MIN_MOTION:
            errors.append(f"{name}: chuyển động {score:.1f} yếu hơn mức đối thủ đang dùng, hình và chữ phải đổi rõ")
        lines.append(
            f"{name}: {duration:.1f}s, từ {meta.get('word')}, chuyển động {meta.get('motion')}, mức đổi hình {score:.1f}"
        )
    report = "\n".join(lines)
    if errors:
        return False, "CHƯA ĐẠT SO ĐỐI THỦ\n" + "\n".join(f"- {item}" for item in errors) + "\n" + report
    return True, "ĐẠT SO ĐỐI THỦ\n" + report


def main() -> int:
    if len(sys.argv) < 2:
        print("usage: python bevui/so_sanh.py output/bevui/YYYY-MM-DD")
        return 1
    passed, report = compare(Path(sys.argv[1]))
    print(report)
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
