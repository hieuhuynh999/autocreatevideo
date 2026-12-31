"""Nhập catalog do shop cung cấp. Không gọi mạng và không sửa timestamp."""

from __future__ import annotations

from pathlib import Path

from .config import Blocked, read_json


def load_catalog(path: Path) -> list:
    try:
        data = read_json(path)
    except FileNotFoundError:
        raise Blocked(f"không có feed: {Path(path).name}") from None
    except (OSError, ValueError) as exc:
        raise Blocked(f"feed không đọc được: {exc}") from None
    products = data.get("products") if isinstance(data, dict) else data
    if not isinstance(products, list):
        raise Blocked("catalog.json cần danh sách 'products'")
    return products
