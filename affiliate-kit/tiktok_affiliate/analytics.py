"""Tổng hợp số liệu từ CSV. Ô trống là chưa có số liệu, khác với 0."""

from __future__ import annotations

import csv
import math
from datetime import date
from pathlib import Path

from .config import Blocked
from .select_products import valid_id

COLUMNS = ["date", "product_id", "views", "clicks", "settled_commission_vnd"]


def _value(text: str, integer: bool):
    text = (text or "").strip()
    if not text:
        return None
    number = float(text)
    if not math.isfinite(number) or number < 0 or number > 1e15 or (integer and number != int(number)):
        raise ValueError(f"số không hợp lệ: {text}")
    return int(number) if integer else number


def read_csv(path: Path) -> list[tuple]:
    rows, seen = [], set()
    try:
        with open(path, encoding="utf-8-sig", newline="") as handle:
            reader = csv.DictReader(handle)
            if reader.fieldnames != COLUMNS:
                raise Blocked("CSV cần đúng các cột: " + ",".join(COLUMNS))
            for n, row in enumerate(reader, 2):
                try:
                    day = date.fromisoformat((row["date"] or "").strip()).isoformat()
                    pid = (row["product_id"] or "").strip()
                    if not valid_id(pid):
                        raise ValueError("product_id không hợp lệ")
                    if (day, pid) in seen:
                        raise ValueError("trùng ngày và product_id")
                    seen.add((day, pid))
                    rows.append((day, pid, _value(row["views"], True), _value(row["clicks"], True),
                                 _value(row["settled_commission_vnd"], False)))
                except ValueError as exc:
                    raise Blocked(f"CSV dòng {n}: {exc}") from None
    except (OSError, UnicodeError, csv.Error) as exc:
        raise Blocked(f"không đọc được CSV: {exc}") from None
    return rows


def _sum(values):
    known = [v for v in values if v is not None]
    return sum(known) if known else None


def summarize(rows: list[dict], skus: dict[str, str], min_views: int) -> dict:
    groups: dict[str, list[dict]] = {}
    for row in rows:
        groups.setdefault(skus.get(row["product_id"]) or row["product_id"], []).append(row)
    items, advice = [], []
    for sku, group in sorted(groups.items()):
        paired = [r for r in group if r["views"] is not None and r["settled_commission_vnd"] is not None]
        views = sum(r["views"] for r in paired)
        money = sum(r["settled_commission_vnd"] for r in paired)
        item = {
            "sku": sku,
            "views": _sum(r["views"] for r in group),
            "clicks": _sum(r["clicks"] for r in group),
            "settled_commission_vnd": _sum(r["settled_commission_vnd"] for r in group),
            "commission_per_1000_views": round(money * 1000 / views, 1) if views else None,
            "incomplete_rows": len(group) - len(paired),
            "enough_sample": views >= min_views and views > 0,
        }
        items.append(item)
        if not item["enough_sample"]:
            advice.append(f"{sku}: chưa đủ mẫu ({views}/{min_views} lượt xem có đủ số liệu), tiếp tục thu thập.")
    ready = sorted((i for i in items if i["enough_sample"]), key=lambda i: -i["commission_per_1000_views"])
    if ready:
        best = ready[0]
        advice.insert(0, f"{best['sku']} có hoa hồng trên 1.000 lượt xem cao nhất "
                         f"({best['commission_per_1000_views']:,.0f} đ). Cân nhắc xin thêm clip mới cho mã này.")
    return {
        "total_settled_commission_vnd": _sum(r["settled_commission_vnd"] for r in rows),
        "items": items,
        "advice": advice,
        "note": "Trọng số chọn hàng giữ nguyên. Chỉ chủ kênh sửa trong settings.",
    }
