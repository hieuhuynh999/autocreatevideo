"""Áp dụng skill làm video YouTube cho kênh Hiếu IoT.

Quy tắc lấy từ bộ MIT youtube-agent-skill của Jake Schincariol.
Công cụ gốc chấm tiếng Anh. File này giữ cùng cách chấm, viết lại cho lời thoại tiếng Việt.

    python kenh-hieu/ky_nang.py --hook "một câu"
"""

from __future__ import annotations

import json
import re
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
HOOKS = json.loads((ROOT / "youtube-agent" / "skills" / "yt-script" / "hooks.json").read_text(encoding="utf-8"))

FILLER = {
    "thì", "là", "à", "ờ", "nhé", "nha", "ạ", "ừ", "ờm", "kiểu", "kiểu như",
    "các bạn ơi", "hôm nay", "video", "kênh", "đăng ký",
}
VAGUE = {
    "tuyệt vời", "siêu", "đỉnh", "bí mật", "đột phá", "hay nhất", "tốt nhất",
    "khủng", "ảo", "max", "ultimate", "amazing",
}
CONCRETE = re.compile(
    r"(\d+|ESP32|Raspberry|Pico|Uno|Python|Bluetooth|GPIO|Wi-?Fi|ADC|PWM|LED|ThingSpeak|Arduino|WL_CONNECTED|INPUT_PULLUP|pinMode)",
    re.I,
)
YOU = re.compile(r"\b(bạn|các bạn)\b", re.I)
STAKE = re.compile(r"\b(sai|lỗi|hỏng|mất|đừng|chưa|quên|treo|không|chỉ với|chỉ cần|bỏ lỡ)\b", re.I)
CURIOSITY = re.compile(r"\b(vì sao|tại sao|làm sao|ra sao|cách|nếu|nhưng|trước khi|khi nào|có biết|được gì|những gì|là gì)\b", re.I)
NAMES = {"ESP32", "GPIO", "ADC", "PWM", "LED", "Wi-Fi", "WIFI", "STA", "AP"}


def words(text: str) -> list[str]:
    return re.findall(r"[0-9A-Za-zÀ-ỹ_]+", text.lower())


def _clamp(value: float) -> int:
    return max(0, min(100, int(round(value))))


def specificity(text: str) -> int:
    tokens = words(text)
    if not tokens:
        return 0
    nums = len(CONCRETE.findall(text))
    vague = sum(1 for item in VAGUE if item in text.lower())
    filler = sum(1 for token in tokens if token in FILLER)
    score = 34 + nums * 18 - vague * 16 - filler * 4
    named = sum(1 for token in text.split()[1:] if token[:1].isupper() or token.upper() in NAMES)
    return _clamp(score + min(18, 6 * named))


def address(text: str) -> int:
    count = len(YOU.findall(text))
    first = 30 if YOU.search(" ".join(text.split()[:8])) else 0
    # Hướng dẫn kỹ thuật thường gọi tên board thay vì chữ "bạn". Vẫn phải nói với người xem.
    board = 18 if re.search(r"\b(ESP32|ESP8266|STM32|Arduino|Raspberry|Pico|nRF52|micro:bit|8051)\b", text) else 0
    return _clamp(26 + count * 20 + first + board)


def stakes(text: str) -> int:
    count = len(STAKE.findall(text))
    return _clamp(22 + count * 22 + (14 if CONCRETE.search(text) else 0))


def curiosity(text: str) -> int:
    count = len(CURIOSITY.findall(text))
    question = 18 if text.strip().endswith("?") else 0
    closed = -18 if re.search(r"\b(vì vậy|cho nên|nghĩa là)\b", text, re.I) else 0
    return _clamp(24 + count * 17 + question + closed)


def brevity(text: str) -> int:
    count = len(words(text))
    if count == 0:
        return 0
    if 9 <= count <= 24:
        return 100
    if count < 9:
        return max(30, 100 - (9 - count) * 11)
    return max(10, 100 - (count - 24) * 7)


PROPS = (
    ("SPECIFICITY", specificity),
    ("ADDRESS", address),
    ("STAKES", stakes),
    ("CURIOSITY", curiosity),
    ("BREVITY", brevity),
)

FIX = {
    "SPECIFICITY": "đổi một tính từ thành tên hàm, tên board hoặc một con số có trong tài liệu",
    "ADDRESS": "nói với người đang làm mạch, hoặc gọi đúng tên bo mạch ngay câu đầu",
    "STAKES": "nói lỗi sẽ gặp nếu bỏ bước này",
    "CURIOSITY": "mở một câu hỏi mà câu sau mới trả lời",
    "BREVITY": "giữ hook trong khoảng 9 đến 24 chữ",
}


def classify(text: str) -> str:
    best, hits = "Unclassified", 0
    viet = (
        ("The Question", r"^(vì sao|tại sao|làm sao|cách)\b|\?\s*$"),
        ("The Mistake", r"\b(sai|lỗi|chưa|đừng)\b"),
        ("The Clock", r"\b(\d+\s*(giây|phút)|trong video này)\b"),
        ("The Reveal", r"\b(đây là|trên hình|tôi sẽ chỉ)\b"),
        ("The Warning", r"\b(đừng|trước khi)\b"),
    )
    for name, pattern in viet:
        if re.search(pattern, text, re.I):
            return name
    for formula in HOOKS["hooks"]:
        matched = sum(1 for pattern in formula["match"] if re.search(pattern, text, re.I))
        if matched > hits:
            best, hits = formula["name"], matched
    return best


def score_hook(text: str) -> dict:
    parts = {name: fn(text) for name, fn in PROPS}
    values = list(parts.values())
    verdict = round(0.6 * (sum(values) / len(values)) + 0.4 * min(values))
    band = "STRONG" if verdict >= 72 else "WORKABLE" if verdict >= 55 else "WEAK"
    weakest = min(parts, key=parts.get)
    return {
        "hook": text.strip(),
        "properties": parts,
        "verdict": verdict,
        "band": band,
        "formula": classify(text),
        "weakest": weakest,
        "fix": FIX[weakest],
    }


def lint_pair(title: str, thumb: str) -> dict:
    title = title.strip()
    thumb = thumb.strip()
    issues = []
    notes = []
    if not title or len(title) > 100:
        issues.append(f"tiêu đề {len(title)} ký tự, cần 1–100")
    if len(title) > 60:
        notes.append(f"tiêu đề {len(title)} ký tự, tìm kiếm máy tính cắt khoảng 60")
    if len(title) > 40:
        notes.append("feed điện thoại chỉ hiện khoảng 40 ký tự đầu, cần giữ chủ đề ở đầu tiêu đề")
    title_words = set(words(title))
    thumb_words = words(thumb)
    if not thumb_words:
        issues.append("thumbnail chưa có chữ")
    if len(thumb_words) > 3:
        issues.append(f"thumbnail có {len(thumb_words)} chữ, tối đa 3")
    shared = title_words & set(thumb_words) - {"esp32"}
    if shared:
        issues.append("thumbnail lặp chữ của tiêu đề: " + ", ".join(sorted(shared)))
    vague = [item for item in VAGUE if item in title.lower()]
    if vague:
        issues.append("tiêu đề còn chữ chung chung: " + ", ".join(vague))
    if not CONCRETE.search(title):
        notes.append("tiêu đề chưa có số, tên hàm hoặc tên board")
    return {"title": title, "thumb": thumb, "issues": issues, "notes": notes, "ok": not issues}


def chapters_from_beats(beats: list[dict], spans: list[tuple[float, float]]) -> dict:
    rows = []
    for beat, (start, end) in zip(beats, spans):
        chapter = beat.get("chapter")
        if chapter:
            if rows and rows[-1]["title"] == chapter:
                rows[-1]["end"] = end
                rows[-1]["seconds"] = end - rows[-1]["start"]
            else:
                rows.append({"start": start, "end": end, "title": chapter, "seconds": end - start})
            continue
        label = (beat.get("title") or beat.get("kicker") or "Bước").strip()
        rows.append({"start": start, "end": end, "title": label, "seconds": end - start})
    # Gộp bước ngắn hơn 10 giây vào chương trước, đúng luật YouTube.
    merged: list[dict] = []
    for row in rows:
        if merged and row["seconds"] < 10:
            merged[-1]["end"] = row["end"]
            merged[-1]["seconds"] = merged[-1]["end"] - merged[-1]["start"]
            continue
        if merged and (row["start"] - merged[-1]["start"]) < 10:
            merged[-1]["end"] = row["end"]
            merged[-1]["seconds"] = merged[-1]["end"] - merged[-1]["start"]
            continue
        merged.append(dict(row))
    if merged:
        merged[0]["start"] = 0.0
    valid = len(merged) >= 3 and merged[0]["start"] == 0 and all(item["seconds"] >= 10 for item in merged)
    lines = []
    for item in merged:
        total = int(item["start"])
        stamp = f"{total // 60}:{total % 60:02d}"
        lines.append(f"{stamp} {item['title']}")
    return {"valid": valid, "chapters": merged, "text": "\n".join(lines)}


def dead_air(cues: list[tuple[float, float, str]], floor: float = 0.45) -> list[dict]:
    cuts = []
    filler = re.compile(r"^[\s,.-]*(ừ+|ờ+|à+|ừm+|ờm+)[\s,.-]*$", re.I)
    for index, (start, end, text) in enumerate(cues):
        if filler.match(text or ""):
            cuts.append({"kind": "FILLER", "start": start, "end": end, "why": text})
        if index:
            gap = start - cues[index - 1][1]
            if gap > floor:
                keep = floor / 2
                cuts.append({
                    "kind": "DEAD",
                    "start": round(cues[index - 1][1] + keep, 3),
                    "end": round(start - keep, 3),
                    "why": f"{gap:.2f}s",
                })
    return [cut for cut in cuts if cut["end"] > cut["start"]]


def rank_outliers(rows: list[dict], minimum: float = 1.5) -> dict:
    by_channel: dict[str, list[dict]] = {}
    for row in rows:
        by_channel.setdefault(row.get("channel") or "?", []).append(row)
    outliers, thin = [], []
    for channel, videos in by_channel.items():
        views = [float(item.get("views") or 0) for item in videos]
        if len(videos) < 4:
            thin.append({"channel": channel, "sample": len(videos)})
            continue
        median = statistics.median(views) if views else 0
        for item in videos:
            multiple = (float(item.get("views") or 0) / median) if median else 0
            if multiple >= minimum:
                outliers.append({
                    "channel": channel,
                    "title": item.get("title") or "",
                    "views": int(item.get("views") or 0),
                    "median": int(median),
                    "multiple": round(multiple, 2),
                    "formula": classify(item.get("title") or ""),
                })
    outliers.sort(key=lambda item: -item["multiple"])
    return {"outliers": outliers, "skipped_thin_channels": thin}


def main() -> int:
    if "--hook" in sys.argv:
        text = sys.argv[sys.argv.index("--hook") + 1]
        print(json.dumps(score_hook(text), ensure_ascii=False, indent=2))
        return 0
    print(__doc__)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
