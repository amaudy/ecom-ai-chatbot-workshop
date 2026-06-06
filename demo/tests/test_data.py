"""Data-integrity tests for the synthetic Thai dataset."""

from __future__ import annotations

from datetime import date

from demo.tools.orders import ORDERS
from demo.tools.products import PRODUCTS
from demo.tools.promotions import PROMOTIONS

ORDER_FIELDS = {"id", "customer", "items", "total_thb", "status",
                "delivery_state", "courier", "eta", "ordered_at"}
PRODUCT_FIELDS = {"sku", "name_th", "name_en", "category", "price_thb", "stock", "attrs"}
PROMO_FIELDS = {"code", "desc", "type", "value", "applies_to",
                "starts_at", "ends_at", "active"}


# --- orders -----------------------------------------------------------------

def test_order_ids_unique():
    ids = [o["id"] for o in ORDERS]
    assert len(ids) == len(set(ids))


def test_orders_have_required_fields_and_positive_totals():
    for o in ORDERS:
        assert ORDER_FIELDS <= set(o), f"{o.get('id')} missing fields"
        assert o["total_thb"] > 0
        assert o["items"], f"{o['id']} has no items"


def test_order_totals_match_line_items():
    for o in ORDERS:
        computed = sum(i["qty"] * i["price_thb"] for i in o["items"])
        assert computed == o["total_thb"], f"{o['id']} total mismatch"


# --- products ---------------------------------------------------------------

def test_product_skus_unique():
    skus = [p["sku"] for p in PRODUCTS]
    assert len(skus) == len(set(skus))


def test_products_have_required_fields_and_valid_numbers():
    for p in PRODUCTS:
        assert PRODUCT_FIELDS <= set(p), f"{p.get('sku')} missing fields"
        assert p["price_thb"] > 0
        assert p["stock"] >= 0


def test_at_least_one_out_of_stock_product_for_the_demo():
    assert any(p["stock"] == 0 for p in PRODUCTS)


# --- promotions -------------------------------------------------------------

def test_promo_codes_unique():
    codes = [p["code"] for p in PROMOTIONS]
    assert len(codes) == len(set(codes))


def test_promos_have_required_fields():
    for p in PROMOTIONS:
        assert PROMO_FIELDS <= set(p), f"{p.get('code')} missing fields"
        assert p["value"] >= 0


def test_at_least_one_expired_promotion_exists():
    today = date.today()
    expired = [
        p for p in PROMOTIONS
        if date.fromisoformat(p["ends_at"]) < today or p["active"] is False
    ]
    assert expired, "demo needs at least one expired promotion"
