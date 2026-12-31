"""Kịch bản tiếng Việt theo mẫu. Mỗi câu gắn với dữ kiện đã xác minh."""

from __future__ import annotations

import unicodedata

from .config import Blocked, digest
from .rights import norm
from .select_products import finite

ANGLES = {"outfit": "Gợi ý phối đồ", "size": "Chọn size theo bảng", "color": "Phân biệt màu"}
FPS = 24


def clean(value) -> str:
    if not isinstance(value, str):
        return ""
    return " ".join(unicodedata.normalize("NFC", value).split())


def _texts(value) -> list[str]:
    return [clean(v) for v in value if clean(v)] if isinstance(value, list) else []


def _num(value) -> str:
    return f"{value:g}"


def size_rows(facts: dict) -> list[dict]:
    rows = facts.get("size_chart")
    if not isinstance(rows, list):
        return []
    good = []
    for row in rows:
        if isinstance(row, dict) and clean(row.get("size")) and all(
            finite(row.get(k)) and 0 < row[k] < 300 for k in ("chest_cm", "length_cm")
        ):
            good.append({"size": clean(row["size"]), "chest_cm": row["chest_cm"], "length_cm": row["length_cm"]})
    return good


def _line(text: str, record: dict, *fields: str, say: str = "") -> dict:
    facts = record["facts"]
    evidence = []
    for field in fields:
        value = facts.get(field[6:]) if field.startswith("facts.") else record.get(field)
        evidence.append({"field": field, "value": value, "source": clean(facts.get("source"))})
    return {"text": text, "evidence": evidence, "say": say or text}


def _join(items: list[str]) -> str:
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " và " + items[-1]


def _extra(record: dict) -> list[dict]:
    facts, lines = record["facts"], []
    colors = _texts(facts.get("colors"))
    material, shape = clean(facts.get("material")), clean(facts.get("fit"))
    if material:
        lines.append(_line(f"Chất liệu theo shop: {material}", record, "facts.material",
                           say=f"Theo thông tin của cửa hàng, chất liệu của sản phẩm là {material}."))
    if shape:
        lines.append(_line(f"Form dáng theo shop: {shape}", record, "facts.fit",
                           say=f"Còn về form dáng của mẫu này, thông tin cửa hàng cung cấp là {shape}."))
    if colors:
        lines.append(_line(f"Màu theo thông tin shop: {', '.join(colors)}", record, "facts.colors",
                           say=f"Theo thông tin của cửa hàng, mẫu này có màu {_join(colors)}."))
    return lines


def _by_color(clips: list[dict]) -> list[dict]:
    first: dict[str, dict] = {}
    for clip in clips:
        first.setdefault(norm(clip["color"]), clip)
    return list(first.values())


def build(record: dict, clips: list[dict], angle: str, limit: int, speech: bool = False) -> list[tuple[dict, dict]]:
    """Ghép từng clip với một câu. Trả về [] nếu thiếu dữ kiện cho góc này."""
    pairs = _build(record, clips, angle, limit)
    if not speech:
        for _, line in pairs:
            del line["say"]
    return pairs


def _build(record: dict, clips: list[dict], angle: str, limit: int) -> list[tuple[dict, dict]]:
    facts, name = record["facts"], clean(record["name"])
    if angle == "color":
        chosen = _by_color(clips)[:limit]
        if len(chosen) < 2:
            return []
        pairs = []
        for i, clip in enumerate(chosen):
            color = clean(clip["color"])
            text = f"{name}: màu {color}" if i == 0 else f"Cùng mẫu, màu {color}"
            say = (f"Chào bạn. Đây là {name}, phiên bản màu {color}. Mình cùng xem qua các màu khác nhé." if i == 0
                   else (f"Vẫn là mẫu đó, nhưng lần này là phiên bản màu {color}. Bạn xem kỹ màu trong video nhé." if i == 1
                         else f"Tiếp theo là phiên bản màu {color} của cùng mẫu này."))
            line = _line(text, record, *(("name", "facts.colors") if i == 0 else ("facts.colors",)), say=say)
            line["evidence"].append({"field": "manifest.color", "value": clip["color"], "source": clip["evidence"]})
            pairs.append((clip, line))
        rest = [c for c in clips if not any(c is used for used in chosen)]
        return (pairs + list(zip(rest, _extra(record))))[:limit]
    if angle == "outfit":
        items = _texts(facts.get("pair_with"))
        if not items:
            return []
        lines = [_line(f"Gợi ý phối {name} cùng {items[0]}", record, "name", "facts.pair_with",
                       say=f"Chào bạn. Hôm nay mình gợi ý cho bạn một cách phối {name} cùng với {items[0]}.")]
        lines += [_line(f"Hoặc thử phối cùng {item}", record, "facts.pair_with",
                        say=f"Còn nếu muốn đổi sang một kiểu khác, bạn có thể thử phối mẫu này cùng với {item}.") for item in items[1:]]
    elif angle == "size":
        rows = size_rows(facts)
        if not rows:
            return []
        lines = [_line(f"Chọn size {name} theo bảng của shop", record, "name", "facts.size_chart",
                       say=f"Chào bạn. Trước khi đặt {name}, mình cùng xem qua bảng size do cửa hàng cung cấp nhé.")]
        for i in range(0, len(rows), 2):
            group = rows[i:i + 2]
            text = "\n".join(f"{r['size']}: ngực {_num(r['chest_cm'])}, dài {_num(r['length_cm'])} cm" for r in group)
            say = " ".join(f"Size {r['size']}, ngực {_num(r['chest_cm'])}, dài {_num(r['length_cm'])} xăng ti mét." for r in group)
            lines.append(_line(text, record, "facts.size_chart", say=say))
    else:
        raise ValueError(angle)
    lines += _extra(record)
    return list(zip(clips[:limit], lines))


def allocate(lengths: list[float], video: dict) -> list[int] | None:
    """Chia số frame cho từng cảnh, không vượt độ dài clip và không lặp."""
    caps = [int(length * FPS) - 2 for length in lengths]  # chừa 2 frame cuối
    floor = int(video["min_clip_seconds"] * FPS)
    if any(cap < floor for cap in caps) or sum(caps) < video["min_seconds"] * FPS:
        return None
    target = min(int(video["target_seconds"] * FPS), sum(caps))
    frames = [floor] * len(caps)
    left = target - sum(frames)
    while left > 0:
        open_ = [i for i, cap in enumerate(caps) if frames[i] < cap]
        share = max(1, left // len(open_))
        for i in open_:
            add = min(share, caps[i] - frames[i], left)
            frames[i] += add
            left -= add
    return frames


def _pair_item(line: dict) -> str:
    text = line["text"]
    for prefix in ("Gợi ý phối ", "Hoặc thử phối cùng "):
        if text.startswith(prefix):
            return text.split(" cùng ", 1)[-1] if prefix.startswith("Gợi") else text[len(prefix):]
    return ""


def align_shows(pairs: list[tuple[dict, dict]]) -> list[tuple[dict, dict]]:
    """Gán clip có 'shows' khớp món đồ đang được nói tới. Clip không khai báo thì dùng được cho mọi câu."""
    if not any(c.get("shows") for c, _ in pairs):
        return pairs
    left, out = list(pairs), []
    for _, line in pairs:
        want = norm(_pair_item(line))
        pick = next((i for i, (c, _) in enumerate(left)
                     if not want or not c.get("shows") or any(want in norm(x) or norm(x) in want for x in c["shows"])), None)
        if pick is None:
            raise Blocked(f"không có clip nào cho thấy {_pair_item(line)}")
        clip, _ = left.pop(pick)
        out.append((clip, line))
    return out


def clip_set(clips: list[dict]) -> str:
    return digest(sorted(c["sha256"] for c in clips))


def make_plan(record: dict, clips: list[dict], settings, used, fits=lambda text: True) -> dict:
    """clips cần có 'duration'. Ưu tiên clip chưa dùng."""
    video = settings["video"]
    topics, sets, used_clips = used
    long_enough = [c for c in clips if c["duration"] * FPS - 2 >= video["min_clip_seconds"] * FPS]
    if len(long_enough) < video["min_clips"]:
        raise Blocked("clip quá ngắn hoặc không đủ clip")
    orders = [sorted(long_enough, key=lambda c: c["sha256"] in used_clips),
              sorted(long_enough, key=lambda c: -c["duration"])]
    reasons = []
    for angle in ANGLES:
        if (record["product_id"], angle) in topics:
            reasons.append(f"{angle}: chủ đề đã dùng")
            continue
        problem = ""
        for ordered in orders:
            pairs = build(record, ordered, angle, video["max_clips"])
            frames, problem = None, ""
            if not pairs:
                problem = "thiếu dữ kiện"
            elif not fits(pairs[0][1]["text"]):
                problem = "câu mở đầu quá dài"
            else:
                pairs = [(c, line) for c, line in pairs if fits(line["text"])]
                if angle == "outfit":
                    try:
                        pairs = align_shows(pairs)
                    except Blocked as exc:
                        problem = str(exc)
                        pairs = []
                if len(pairs) >= video["min_clips"]:
                    frames = allocate([c["duration"] for c, _ in pairs], video)
                key = clip_set([c for c, _ in pairs])
                if not frames:
                    problem = "clip hoặc câu hợp lệ không đủ độ dài"
                elif key in sets:
                    problem = "bộ clip đã dùng"
            if not problem:
                break
        if problem:
            reasons.append(f"{angle}: {problem}")
            continue
        return {
            "angle": angle,
            "title": ANGLES[angle],
            "clip_set": key,
            "product": {k: record[k] for k in ("product_id", "sku", "name", "price_vnd", "stock", "updated_at")},
            "scenes": [
                {"path": c["path"], "sha256": c["sha256"], "color": c["color"], "frames": f, **line,
                 **({"focus_x": c["focus_x"]} if finite(c.get("focus_x")) and 0 <= c["focus_x"] <= 1 else {})}
                for (c, line), f in zip(pairs, frames)
            ],
        }
    raise Blocked("; ".join(reasons))


def verify_plan(plan: dict, record: dict) -> None:
    """Bảo đảm mọi câu vẫn khớp dữ kiện hiện tại."""
    clips = [{"color": s["color"], "evidence": s["evidence"][-1]["source"]} for s in plan["scenes"]]
    expected = [line for _, line in build(record, clips, plan["angle"], len(clips))]
    for scene in plan["scenes"]:
        if {"text": scene["text"], "evidence": scene["evidence"]} not in expected:
            raise Blocked("dữ kiện sản phẩm đã thay đổi sau khi lập kịch bản")


def speech_lines(plan: dict, record: dict) -> list[str]:
    """Lời đọc cho từng cảnh, dựng lại từ cùng dữ kiện với phụ đề."""
    verify_plan(plan, record)
    clips = [{"color": s["color"], "evidence": s["evidence"][-1]["source"]} for s in plan["scenes"]]
    table = {line["text"]: line["say"] for _, line in build(record, clips, plan["angle"], len(clips), speech=True)}
    lines = [table[s["text"]] for s in plan["scenes"]]
    if plan["angle"] != "color":
        lines[0] += f" Mẫu trong video có màu {clean(plan['scenes'][0]['color'])}."
    lines[-1] += " " + CLOSING
    return lines


CLOSING = "Bạn bấm vào giỏ hàng để xem chi tiết nhé."


def scene_rows(scene: dict) -> list[dict]:
    """Các dòng bảng size mà cảnh này đang nói tới."""
    for ev in scene["evidence"]:
        if ev["field"] == "facts.size_chart":
            rows = size_rows({"size_chart": ev["value"]})
            return [r for r in rows if any(part.startswith(r["size"] + ":") for part in scene["text"].split("\n"))]
    return []
