"""Phần mở rộng đưa mỗi bài dài lên khoảng 8,5 đến 10 phút.

Mỗi tệp trong thư mục này ứng với một bài và khai báo:
  LESSON   mã bài
  SOURCES  [(tên, url)] nguồn bổ sung
  def extend(x): ...

Trong `extend`, lời đọc được ngăn bằng dấu `|` tại chỗ bước kế tiếp bắt đầu.
"""

from __future__ import annotations

import importlib
import pkgutil
import re


def _norm(word: str) -> str:
    return re.sub(r"[^\w\-]", "", word.lower())


def split_cues(text: str) -> tuple[str, list[str]]:
    """Đổi lời có dấu `|` thành lời sạch và các cụm mốc cho từng bước."""
    chunks = [c.split() for c in text.split("|")]
    words = [_norm(w) for c in chunks for w in c]
    cues, pos, cursor = [], len(chunks[0]), 0
    for chunk in chunks[1:]:
        for n in range(2, len(chunk) + 1):
            key = words[pos:pos + n]
            first = next(i for i in range(cursor, pos + 1) if words[i:i + n] == key)
            if first == pos:
                break
        else:
            raise ValueError(f"Không tìm được mốc cho: {' '.join(chunk[:5])}")
        cues.append(" ".join(chunk[:n]))
        cursor = pos + 1
        pos += len(chunk)
    return " ".join(w for c in chunks for w in c), cues


class Extender:
    def __init__(self, lesson, lib):
        self.lesson, self.lib = lesson, lib
        self.beats = lesson["long_beats"]
        self.cursor = None

    def after(self, title: str):
        """Chọn chỗ chèn: ngay sau nhịp có tiêu đề này."""
        self.cursor = next((i for i, b in enumerate(self.beats) if b["title"] == title), None)
        if self.cursor is None:
            raise KeyError(f"{self.lesson['id']}: không có nhịp «{title}»")
        return self

    def _add(self, title, text, scene, part):
        spoken, cues = split_cues(text)
        parts = scene.get("steps") or scene["items"]
        if len(cues) != len(parts) - 1:
            raise ValueError(f"«{title}»: {len(parts)} bước nhưng {len(cues)} mốc")
        for p, cue in zip(parts[1:], cues):
            p["at"] = cue
        row = self.lib["beat"](self.beats[self.cursor]["section"], title, spoken, scene)
        if part:
            row["part"] = part
        self.cursor += 1
        self.beats.insert(self.cursor, row)
        return self

    def show(self, title, text, kind, *items, note="", part=""):
        """Cảnh hub, cards, flow, steps hoặc compare. Mỗi mục là (icon, nhãn, ghi chú[, màu])."""
        rows = [self.lib["it"](i[0], i[1], i[2] if len(i) > 2 else "", "", i[3] if len(i) > 3 else "") for i in items]
        extra = {"note": note} if note else {}
        return self._add(title, text, self.lib["scene"](kind, *rows, **extra), part)

    def _step(self, spec):
        spec = dict(spec)
        return self.lib["st"](spec.pop("demo"), spec.pop("mode", ""), "", spec.pop("hl", ()), spec.pop("say", ""), **spec)

    def demo(self, title, text, *steps, part=""):
        return self._add(title, text, self.lib["demo"](*[self._step(s) for s in steps]), part)

    def code(self, title, text, src, *steps, file="sketch.ino", part=""):
        """`hl` của mỗi bước là danh sách chỉ số dòng hoặc chuỗi con duy nhất của dòng."""
        lines = src.strip("\n").split("\n")
        rows = []
        for s in steps:
            row = self._step(s)
            row["hl"] = [h if isinstance(h, int) else next(i for i, l in enumerate(lines) if h in l) for h in row["hl"]]
            rows.append(row)
        return self._add(title, text, self.lib["code"](src, *rows, file=file), part)


def S(demo, say, mode="", hl=(), **extra):
    return {"demo": demo, "say": say, "mode": mode, "hl": hl, **extra}


def apply(lessons, lib):
    by_id = {item["id"]: item for item in lessons}
    for info in pkgutil.iter_modules(__path__):
        mod = importlib.import_module(f"{__name__}.{info.name}")
        item = by_id[mod.LESSON]
        mod.extend(Extender(item, lib))
        for name, url in getattr(mod, "SOURCES", []):
            if url not in item["sources"]:
                item["sources"] = (*item["sources"], url)
                item["long_description"] += f"\n{name}:\n{url}"
                item["short_description"] = item["short_description"].replace("\n\n#Shorts", f"\n{name}:\n{url}\n\n#Shorts")
