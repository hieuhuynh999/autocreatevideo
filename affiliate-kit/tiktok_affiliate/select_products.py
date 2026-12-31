"""Chấm điểm và xếp hạng sản phẩm. Không gọi mạng."""

from __future__ import annotations

import json
import math
import re
import sys
from datetime import datetime
from pathlib import Path

from .config import load_settings, parse_time

ID_PATTERN = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}")
NUMERIC = ("price_vnd", "stock", "commission_rate", "rating", "shop_rating")


def valid_id(value) -> bool:
    return isinstance(value, str) and ID_PATTERN.fullmatch(value) is not None


def finite(value) -> bool:
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        return False
    try:
        return math.isfinite(value)
    except OverflowError:
        return False


def evaluate(record: dict, settings, now: datetime) -> dict:
    """Trả về {product_id, score, reasons}. score là None khi bị loại."""
    rules = settings["selection"]
    reasons: list[str] = []
    product_id = record.get("product_id")
    if not valid_id(product_id):
        reasons.append("product_id không hợp lệ")
    if not valid_id(record.get("sku")):
        reasons.append("sku không hợp lệ")
    if not isinstance(record.get("name"), str) or not record["name"].strip():
        reasons.append("thiếu tên sản phẩm")
    if record.get("category") != settings["channel"]["category"]:
        reasons.append("sai ngành hàng")

    bad = [key for key in NUMERIC if not finite(record.get(key))]
    if bad:
        reasons.append("thiếu hoặc sai số liệu: " + ", ".join(bad))
    else:
        if not rules["min_price_vnd"] <= record["price_vnd"] <= rules["max_price_vnd"]:
            reasons.append("giá ngoài khoảng cho phép")
        if record["stock"] < rules["min_stock"]:
            reasons.append("tồn kho thấp")
        if not rules["min_commission_rate"] <= record["commission_rate"] <= 1:
            reasons.append("hoa hồng ngoài khoảng cho phép")
        if not rules["min_rating"] <= record["rating"] <= 5:
            reasons.append("điểm sản phẩm thấp hoặc sai")
        if not rules["min_shop_rating"] <= record["shop_rating"] <= 5:
            reasons.append("điểm shop thấp hoặc sai")

    reasons += freshness_problems(record, settings, now)

    facts = record.get("facts")
    if not isinstance(facts, dict) or facts.get("verified") is not True or not str(facts.get("source") or "").strip():
        reasons.append("thiếu thông tin sản phẩm đã xác minh")
    if not isinstance(record.get("clips"), list) or not record["clips"]:
        reasons.append("không có clip")

    score = None
    if not reasons:
        commission = min(record["commission_rate"] / 0.25, 1.0)
        rating = (record["rating"] - rules["min_rating"]) / max(5 - rules["min_rating"], 0.01)
        stock = min(record["stock"] / 200, 1.0)
        score = round(
            100 * (rules["weight_commission"] * commission + rules["weight_rating"] * rating + rules["weight_stock"] * stock),
            2,
        )
    return {"product_id": product_id, "score": score, "reasons": reasons}


def freshness_problems(record: dict, settings, now: datetime) -> list[str]:
    try:
        updated = parse_time(record.get("updated_at"))
    except ValueError:
        return ["updated_at thiếu hoặc sai"]
    age = (now - updated).total_seconds() / 3600
    if age < -0.1:
        return ["updated_at nằm ở tương lai"]
    if age > settings["selection"]["max_data_age_hours"]:
        return ["dữ liệu giá và tồn kho đã cũ"]
    return []


def latest_records(records: list) -> tuple[list[dict], list[dict]]:
    """Giữ bản mới nhất mỗi product_id. Hai bản khác nhau cùng thời điểm thì chặn."""
    groups: dict[str, list[dict]] = {}
    rejected: list[dict] = []
    for record in records:
        if not isinstance(record, dict) or not valid_id(record.get("product_id")):
            rejected.append({"product_id": None, "score": None, "reasons": ["product_id không hợp lệ"]})
            continue
        groups.setdefault(record["product_id"], []).append(record)
    kept = []
    for product_id, group in groups.items():
        try:
            dated = [(parse_time(item.get("updated_at")), item) for item in group]
        except ValueError:
            rejected.append({"product_id": product_id, "score": None, "reasons": ["updated_at thiếu hoặc sai"]})
            continue
        newest = max(moment for moment, _ in dated)
        top = [item for moment, item in dated if moment == newest]
        if any(item != top[0] for item in top[1:]):
            rejected.append({"product_id": product_id, "score": None, "reasons": ["xung đột dữ liệu cùng thời điểm"]})
            continue
        kept.append(top[0])
    return kept, rejected


def rank(records: list, settings, now: datetime) -> tuple[list[dict], list[dict]]:
    """Trả về (được chọn theo điểm giảm dần, bị loại)."""
    kept, rejected = latest_records(records)
    chosen = []
    for record in kept:
        result = evaluate(record, settings, now)
        if result["score"] is None:
            rejected.append(result)
        else:
            chosen.append({**result, "record": record})
    chosen.sort(key=lambda item: (-item["score"], item["product_id"]))
    return chosen, rejected


def main(argv: list[str]) -> int:
    from .catalog import load_catalog
    from .rights import Manifest, usable_clips

    if len(argv) != 1:
        print("Dùng: python -m tiktok_affiliate.select_products catalog.example.json")
        return 2
    path = Path(argv[0]).resolve()
    settings = load_settings()
    now = datetime.now(settings.tz)
    chosen, rejected = rank(load_catalog(path), settings, now)
    manifest = Manifest.load(path.parent / "manifest.json", path.parent)
    accepted = []
    for item in chosen:
        clips, problems = usable_clips(item["record"], manifest, now)
        if len(clips) >= settings["video"]["min_clips"]:
            accepted.append({"product_id": item["product_id"], "score": item["score"]})
        else:
            rejected.append({"product_id": item["product_id"], "score": None, "reasons": problems or ["không đủ clip"]})
    print(json.dumps({"accepted": accepted, "rejected": rejected}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main(sys.argv[1:]))
