"""Lộ trình nội dung kênh Hiếu IoT: mỗi ngày một chủ đề mới, xoay vòng nền tảng.

    python kenh-hieu/lo_trinh.py          # in lộ trình sắp tới
    python kenh-hieu/lo_trinh.py --kiem   # kiểm tra trùng lặp và thứ tự

lo-trinh.json gồm:
  da_lam  các chủ đề đã đăng, theo thứ tự thời gian
  sap_toi các chủ đề sắp làm, mỗi mục một ngày

Mỗi mục có id, nen_tang, chu_de, ten. Mục đã làm có thêm ngay.
"""

from __future__ import annotations

import json
import re
import sys
import unicodedata
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

PLAN = Path(__file__).resolve().parent / "lo-trinh.json"
VN = ZoneInfo("Asia/Ho_Chi_Minh")
# Một nền tảng chỉ quay lại sau khi đã có ít nhất chừng này bài về nền tảng khác.
SPACING = 3
SIMILAR = 0.6
_STOP = {"la", "gi", "va", "tren", "voi", "bang", "cho", "cua", "mot", "cach", "lam", "duoc", "code", "ra", "sao",
         "nhanh", "tom", "tat", "ban", "de", "khi", "tu", "trong", "do", "an", "gioi", "thieu", "khong", "can"}


def load() -> dict:
    return json.loads(PLAN.read_text(encoding="utf-8"))


def _fold(text: str) -> str:
    text = unicodedata.normalize("NFD", text.lower().replace("đ", "d"))
    return "".join(ch for ch in text if unicodedata.category(ch) != "Mn")


def _key(row: dict) -> tuple[str, str]:
    return _fold(row["nen_tang"]).strip(), _fold(row["chu_de"]).strip()


def _words(row: dict) -> set[str]:
    own = set(re.findall(r"[a-z0-9]+", _fold(row["nen_tang"])))
    return set(re.findall(r"[a-z0-9]+", _fold(row["ten"]))) - _STOP - own


def similarity(a: dict, b: dict) -> float:
    x, y = _words(a), _words(b)
    return len(x & y) / len(x | y) if x and y else 0.0


def problems(plan: dict | None = None) -> list[str]:
    """Trùng chủ đề, tiêu đề quá giống, hoặc quay lại một nền tảng quá sớm."""
    plan = plan or load()
    seen = list(plan["da_lam"])
    bad = []
    for row in plan["sap_toi"]:
        name = row["ten"]
        for old in seen:
            if row["id"] == old["id"]:
                bad.append(f"«{name}» trùng mã {row['id']}")
            elif _key(row) == _key(old):
                bad.append(f"«{name}» lặp chủ đề {row['nen_tang']} / {row['chu_de']} của «{old['ten']}»")
            elif _key(row)[0] == _key(old)[0] and similarity(row, old) >= SIMILAR:
                bad.append(f"«{name}» quá giống «{old['ten']}»")
        if not row.get("ngoai_le") and any(_key(old)[0] == _key(row)[0] for old in seen[-SPACING:]):
            bad.append(f"«{name}» quay lại {row['nen_tang']} quá sớm, cần cách ít nhất {SPACING} bài khác")
        seen.append(row)
    return bad


def upcoming(plan: dict | None = None) -> list[dict]:
    return (plan or load())["sap_toi"]


def platform(lesson_id: str) -> str:
    plan = load()
    return next((r["nen_tang"] for r in plan["da_lam"] + plan["sap_toi"] if r["id"] == lesson_id), "ESP32")


def record(lesson_id: str, day: str = "") -> bool:
    """Chuyển một chủ đề từ danh sách sắp làm sang đã làm."""
    plan = load()
    row = next((r for r in plan["sap_toi"] if r["id"] == lesson_id), None)
    if row is None:
        return False
    plan["sap_toi"].remove(row)
    plan["da_lam"].append(dict(row, ngay=day or datetime.now(VN).strftime("%Y-%m-%d")))
    PLAN.write_text(json.dumps(plan, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return True


def schedule(plan: dict | None = None, today: date | None = None) -> list[tuple[date, dict]]:
    plan = plan or load()
    start = today or datetime.now(VN).date()
    last = max((date.fromisoformat(r["ngay"]) for r in plan["da_lam"] if r.get("ngay")), default=None)
    if last and last >= start:
        start = last + timedelta(days=1)
    return [(start + timedelta(days=i), row) for i, row in enumerate(plan["sap_toi"])]


def main() -> int:
    import noi_dung

    plan = load()
    bad = problems(plan)
    ready = {item["id"] for item in noi_dung.LESSONS}
    planned = {r["id"] for r in plan["da_lam"] + plan["sap_toi"]}
    bad += [f"bài {i} chưa có trong lộ trình" for i in sorted(ready - planned)]
    if "--kiem" not in sys.argv:
        for day, row in schedule(plan):
            state = "đã soạn" if row["id"] in ready else "cần soạn"
            print(f"{day:%d/%m/%Y}  {row['nen_tang']:<18} {row['ten']}  [{state}]")
    for line in bad:
        print("LỖI:", line)
    if not bad:
        print("Lộ trình hợp lệ: không trùng chủ đề, các nền tảng xen kẽ.")
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
