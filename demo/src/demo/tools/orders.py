"""Authoritative ``orders`` tool.

This module is a *mock authoritative source*: it owns the truth about order
status and never lets the model invent it. The model may only repeat what
:func:`get_order_status` returns.
"""

from __future__ import annotations

import json
import os

_DATA_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "orders.json")


def _load() -> list[dict]:
    with open(_DATA_PATH, encoding="utf-8") as f:
        return json.load(f)


# Loaded once at import. For a real system this would be a database/API call.
ORDERS: list[dict] = _load()
_BY_ID = {o["id"].upper(): o for o in ORDERS}


def get_order_status(order_id: str) -> dict:
    """Return the status of a single order.

    On a miss we return a structured ``found: false`` result (not an
    exception): "order not found" is a legitimate, factual answer the model
    should relay honestly — it is not a tool error.
    """
    key = (order_id or "").strip().upper()
    order = _BY_ID.get(key)
    if order is None:
        return {
            "found": False,
            "order_id": order_id,
            "message": "ไม่พบคำสั่งซื้อหมายเลขนี้ในระบบ",
        }
    return {
        "found": True,
        "order_id": order["id"],
        "status": order["status"],
        "delivery_state": order["delivery_state"],
        "courier": order["courier"],
        "eta": order["eta"],
        "ordered_at": order["ordered_at"],
        "items": order["items"],
        "total_thb": order["total_thb"],
        # Customer identifiers are already masked in the data (PDPA-friendly).
        "customer": order["customer"],
    }


# Anthropic tool schema. The description is written *for the model*: it tells it
# when to reach for this tool and that order ids look like "TH-100001".
ORDER_TOOL_SCHEMA = {
    "name": "get_order_status",
    "description": (
        "ค้นหาสถานะคำสั่งซื้อจากหมายเลขออเดอร์ (เช่น TH-100001) "
        "ใช้เมื่อลูกค้าถามถึงสถานะการจัดส่ง ขนส่ง วันที่ส่ง หรือรายละเอียดคำสั่งซื้อ "
        "Look up an order's status, courier, ETA, items and total by its order id."
    ),
    "input_schema": {
        "type": "object",
        "properties": {
            "order_id": {
                "type": "string",
                "description": "หมายเลขคำสั่งซื้อ เช่น TH-100001",
            }
        },
        "required": ["order_id"],
    },
}
