"""Soạn nội dung cho người dẫn LIVE. Không mở LIVE và không phát video."""

from __future__ import annotations

from datetime import datetime

from .script import clean, size_rows
from .select_products import finite, freshness_problems, latest_records, valid_id


def _faq(facts: dict) -> list[dict]:
    rows = facts.get("faq") if isinstance(facts.get("faq"), list) else []
    return [{"q": clean(r.get("q")), "a": clean(r.get("a"))} for r in rows
            if isinstance(r, dict) and clean(r.get("q")) and clean(r.get("a"))]


def build(records: list, settings, now: datetime) -> dict:
    cfg = settings["live"]
    plan = {"date": now.date().isoformat(), "auto_live": False, "items": []}
    if cfg["host_available"] is not True:
        return {**plan, "status": "SKIPPED", "reason": "Không có người trực LIVE. Bỏ phiên và ưu tiên slot video tối."}
    kept, _ = latest_records(records)
    for r in sorted(kept, key=lambda r: -(r["stock"] if finite(r.get("stock")) else 0)):
        facts = r.get("facts")
        if (r.get("category") != settings["channel"]["category"] or not valid_id(r.get("sku"))
                or not finite(r.get("stock")) or r["stock"] < settings["selection"]["min_stock"]
                or not finite(r.get("price_vnd")) or r["price_vnd"] <= 0
                or any(not finite(r.get(k)) or r[k] < settings["selection"]["min_" + k] for k in ("rating", "shop_rating"))
                or freshness_problems(r, settings, now)
                or not isinstance(facts, dict) or facts.get("verified") is not True or not clean(facts.get("source"))):
            continue
        plan["items"].append({
            "sku": r["sku"], "product_id": r["product_id"], "name": clean(r.get("name")),
            "price_vnd": r["price_vnd"], "stock": r["stock"], "updated_at": r["updated_at"],
            "source": clean(facts["source"]), "faq": _faq(facts), "size_chart": size_rows(facts),
        })
        if len(plan["items"]) >= cfg["max_products"]:
            break
    if not plan["items"]:
        return {**plan, "status": "SKIPPED", "reason": "Không có SKU còn hàng với dữ liệu mới."}
    return {**plan, "status": "READY_FOR_HOST", "reason": "Tài liệu cho người dẫn thật. Hệ thống không tự phát LIVE."}


def to_text(plan: dict) -> str:
    out = [f"KẾ HOẠCH LIVE {plan['date']} - {plan['status']}", plan["reason"], ""]
    for item in plan["items"]:
        out.append(f"[{item['sku']}] {item['name']} | {item['price_vnd']:,.0f} đ | tồn {item['stock']} | nguồn: {item['source']}")
        out += [f"  Size {r['size']}: ngực {r['chest_cm']:g} cm, dài {r['length_cm']:g} cm" for r in item["size_chart"]]
        out += [f"  Hỏi: {f['q']}\n  Đáp: {f['a']}" for f in item["faq"]]
        out.append("")
    return "\n".join(out)
