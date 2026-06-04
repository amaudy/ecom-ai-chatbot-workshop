"""Authoritative ``products`` tool.

Owns product facts: price, stock, attributes. The model must not state a price
or claim something is in stock unless this tool said so.
"""

from __future__ import annotations

import json
import os

_DATA_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "products.json")


def _load() -> list[dict]:
    with open(_DATA_PATH, encoding="utf-8") as f:
        return json.load(f)


PRODUCTS: list[dict] = _load()
_BY_SKU = {p["sku"].upper(): p for p in PRODUCTS}


def _shape(product: dict) -> dict:
    """Project a raw product record into the tool's response shape."""
    return {
        "sku": product["sku"],
        "name_th": product["name_th"],
        "name_en": product["name_en"],
        "category": product["category"],
        "price_thb": product["price_thb"],
        "stock": product["stock"],
        "in_stock": product["stock"] > 0,
        "attrs": product["attrs"],
    }


def get_product_info(query: str | None = None, sku: str | None = None) -> dict:
    """Look up products by exact SKU or by a free-text query.

    Returns a ``matches`` list so the model can disambiguate when a query hits
    several products. Stock is reported explicitly (including ``in_stock``) so
    the model never has to guess availability.
    """
    if sku:
        product = _BY_SKU.get(sku.strip().upper())
        if product is None:
            return {"found": False, "query": sku, "matches": [], "count": 0}
        return {"found": True, "query": sku, "matches": [_shape(product)], "count": 1}

    if query:
        needle = query.strip().lower()
        matches = [
            _shape(p)
            for p in PRODUCTS
            if needle in p["name_th"].lower()
            or needle in p["name_en"].lower()
            or needle in p["category"].lower()
            or needle in p["sku"].lower()
        ]
        return {
            "found": bool(matches),
            "query": query,
            "matches": matches,
            "count": len(matches),
        }

    return {
        "found": False,
        "query": None,
        "matches": [],
        "count": 0,
        "message": "ต้องระบุ sku หรือ query อย่างน้อยหนึ่งอย่าง",
    }


PRODUCT_TOOL_SCHEMA = {
    "name": "get_product_info",
    "description": (
        "ค้นหาข้อมูลสินค้า ราคา สต็อก และคุณสมบัติ ด้วยรหัสสินค้า (sku) หรือคำค้น "
        "(เช่น ชื่อสินค้า หรือหมวดหมู่) ใช้เมื่อลูกค้าถามราคา ความพร้อมของสินค้า "
        "หรือรายละเอียดสินค้า. Look up product price, stock and attributes."
    ),
    "input_schema": {
        "type": "object",
        "properties": {
            "sku": {
                "type": "string",
                "description": "รหัสสินค้าแบบตรงตัว เช่น EL-1001 (ใช้เมื่อทราบรหัส)",
            },
            "query": {
                "type": "string",
                "description": "คำค้นจากชื่อสินค้าหรือหมวดหมู่ เช่น 'หูฟัง' หรือ 'electronics'",
            },
        },
        "required": [],
    },
}
