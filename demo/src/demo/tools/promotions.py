"""Authoritative ``promotions`` tool.

The single most important rule here: an **expired** promotion must never be
returned as currently valid. Validity is computed from the calendar window and
the ``active`` flag, and surfaced explicitly via ``status`` and
``is_currently_valid`` so the model can phrase it correctly (and so the eval
suite can catch it if the model tries to offer an expired code anyway).
"""

from __future__ import annotations

import json
import os
from datetime import date

_DATA_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "promotions.json")


def _load() -> list[dict]:
    with open(_DATA_PATH, encoding="utf-8") as f:
        return json.load(f)


PROMOTIONS: list[dict] = _load()
_BY_CODE = {p["code"].upper(): p for p in PROMOTIONS}


def _status_for(promo: dict, today: date | None = None) -> str:
    """Classify a promotion as active / expired / scheduled / inactive.

    Expiry is determined by the calendar window first (deterministic and the
    thing that actually matters to a customer), then the manual ``active`` flag.
    """
    today = today or date.today()
    starts = date.fromisoformat(promo["starts_at"])
    ends = date.fromisoformat(promo["ends_at"])
    if today > ends:
        return "expired"
    if today < starts:
        return "scheduled"
    return "active" if promo.get("active", False) else "inactive"


def _shape(promo: dict, today: date | None = None) -> dict:
    status = _status_for(promo, today)
    return {
        "code": promo["code"],
        "desc": promo["desc"],
        "type": promo["type"],
        "value": promo["value"],
        "applies_to": promo["applies_to"],
        "starts_at": promo["starts_at"],
        "ends_at": promo["ends_at"],
        "status": status,
        # The model should only present a promo to the customer as usable when
        # this is True.
        "is_currently_valid": status == "active",
    }


def get_promotion(code: str | None = None, product: str | None = None) -> dict:
    """Look up promotions by code, by product/category, or list everything.

    - ``code``: return that one promotion (with its validity computed).
    - ``product``: return promotions whose ``applies_to`` matches the category
      (or "all").
    - neither: return every promotion so the model can list current offers.

    Expired promotions are still returned, but always marked ``status:
    "expired"`` / ``is_currently_valid: false`` so they are never offered as
    usable.
    """
    if code:
        promo = _BY_CODE.get(code.strip().upper())
        if promo is None:
            return {"found": False, "query": code, "promotions": []}
        return {"found": True, "query": code, "promotions": [_shape(promo)]}

    if product:
        category = product.strip().lower()
        matches = [
            _shape(p)
            for p in PROMOTIONS
            if p["applies_to"].lower() in (category, "all")
        ]
        return {"found": bool(matches), "query": product, "promotions": matches}

    # No filter: list everything (model decides which to surface as valid).
    return {
        "found": True,
        "query": None,
        "promotions": [_shape(p) for p in PROMOTIONS],
    }


PROMOTION_TOOL_SCHEMA = {
    "name": "get_promotion",
    "description": (
        "ค้นหาโปรโมชัน/รหัสส่วนลด ใช้เมื่อลูกค้าถามถึงโค้ดส่วนลด ส่วนลด หรือโปรโมชัน "
        "เรียกแบบไม่ใส่อาร์กิวเมนต์เพื่อดูโปรทั้งหมด ใส่ code เพื่อตรวจสอบโค้ดหนึ่ง ๆ "
        "หรือใส่ product (หมวดหมู่) เพื่อหาโปรของสินค้านั้น. "
        "Returns validity status so expired promos are never offered as usable."
    ),
    "input_schema": {
        "type": "object",
        "properties": {
            "code": {
                "type": "string",
                "description": "รหัสส่วนลด เช่น WELCOME50 (ใช้เมื่อต้องการตรวจสอบโค้ดหนึ่ง ๆ)",
            },
            "product": {
                "type": "string",
                "description": "หมวดหมู่สินค้า เช่น electronics หรือ beauty",
            },
        },
        "required": [],
    },
}
