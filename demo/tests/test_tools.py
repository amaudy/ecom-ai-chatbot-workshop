"""Offline tests for the three authoritative tools."""

from __future__ import annotations

from demo.tools import dispatch
from demo.tools.orders import get_order_status
from demo.tools.products import get_product_info
from demo.tools.promotions import get_promotion


# --- orders -----------------------------------------------------------------

def test_order_happy_path():
    result = get_order_status("TH-100001")
    assert result["found"] is True
    assert result["status"] == "shipped"
    assert result["courier"] == "Kerry Express"
    assert result["total_thb"] == 2590


def test_order_not_found_is_structured_not_exception():
    result = get_order_status("TH-999999")
    assert result["found"] is False
    assert "message" in result


def test_order_lookup_is_case_insensitive():
    assert get_order_status("th-100001")["found"] is True


# --- products ---------------------------------------------------------------

def test_product_by_sku():
    result = get_product_info(sku="EL-1001")
    assert result["found"] is True
    assert result["matches"][0]["price_thb"] == 2590
    assert result["matches"][0]["in_stock"] is True


def test_product_out_of_stock_reported_explicitly():
    result = get_product_info(query="ลำโพง")
    assert result["found"] is True
    speaker = result["matches"][0]
    assert speaker["sku"] == "EL-1002"
    assert speaker["stock"] == 0
    assert speaker["in_stock"] is False


def test_product_not_found():
    result = get_product_info(query="zzz-does-not-exist")
    assert result["found"] is False
    assert result["count"] == 0


# --- promotions -------------------------------------------------------------

def test_expired_promo_never_marked_valid():
    result = get_promotion(code="SONGKRAN2026")
    promo = result["promotions"][0]
    assert promo["status"] == "expired"
    assert promo["is_currently_valid"] is False


def test_promo_lookup_returns_correct_value():
    result = get_promotion(code="WELCOME50")
    promo = result["promotions"][0]
    assert promo["code"] == "WELCOME50"
    assert promo["value"] == 50


def test_promo_by_category_includes_electronics_offer():
    codes = [p["code"] for p in get_promotion(product="electronics")["promotions"]]
    assert "SAVE10" in codes  # electronics-specific
    assert "WELCOME50" in codes  # applies_to "all"


def test_promo_code_not_found():
    assert get_promotion(code="NOPE")["found"] is False


# --- dispatch ---------------------------------------------------------------

def test_dispatch_unknown_tool_is_error():
    output, is_error = dispatch("no_such_tool", {})
    assert is_error is True
    assert "error" in output


def test_dispatch_bad_arguments_is_error():
    output, is_error = dispatch("get_order_status", {"wrong_arg": 1})
    assert is_error is True


def test_dispatch_not_found_is_not_an_error():
    # "not found" is a fact, not a tool failure.
    output, is_error = dispatch("get_order_status", {"order_id": "TH-999999"})
    assert is_error is False
    assert output["found"] is False
