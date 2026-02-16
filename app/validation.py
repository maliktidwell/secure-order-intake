from __future__ import annotations

from decimal import Decimal, InvalidOperation
from ipaddress import ip_address
from typing import Any, Dict, Tuple, Union

MAX_BODY_BYTES = 64 * 1024
MAX_ITEMS = 20
MAX_QTY_PER_ITEM = 10
MAX_UNIT_PRICE = Decimal("5000")
MAX_TOTAL = Decimal("10000")
ALLOWED_CURRENCY = "USD"
ALLOWED_PAYMENT_METHODS = {"card", "paypal", "ach"}


def validate_order(order: Dict[str, Any]) -> Tuple[bool, Union[str, Dict[str, Any]]]:
    required = ["orderId", "customerId", "items", "currency", "paymentMethod", "ipAddress", "timestamp"]
    for f in required:
        if f not in order:
            return False, f"Missing required field: {f}"

    if not isinstance(order["orderId"], str) or not order["orderId"].strip():
        return False, "orderId must be a non-empty string"
    if not isinstance(order["customerId"], str) or not order["customerId"].strip():
        return False, "customerId must be a non-empty string"

    if order["currency"] != ALLOWED_CURRENCY:
        return False, f"currency must be {ALLOWED_CURRENCY}"

    if order["paymentMethod"] not in ALLOWED_PAYMENT_METHODS:
        return False, "paymentMethod must be one of: card, paypal, ach"

    if not isinstance(order["ipAddress"], str) or not order["ipAddress"].strip():
        return False, "ipAddress must be a non-empty string"
    if not _is_valid_ip(order["ipAddress"]):
        return False, "ipAddress must be a valid IPv4 or IPv6 address"

    items = order["items"]
    if not isinstance(items, list) or len(items) == 0:
        return False, "items must be a non-empty array"
    if len(items) > MAX_ITEMS:
        return False, f"Max items = {MAX_ITEMS}"

    total = Decimal("0")
    for i, it in enumerate(items):
        if not isinstance(it, dict):
            return False, f"items[{i}] must be an object"

        for f in ("sku", "qty", "unitPrice"):
            if f not in it:
                return False, f"items[{i}] missing {f}"

        sku = it["sku"]
        if not isinstance(sku, str) or not sku.strip():
            return False, f"items[{i}].sku must be a non-empty string"

        try:
            qty = int(it["qty"])
        except (ValueError, TypeError):
            return False, f"items[{i}].qty must be an integer"
        if qty < 1 or qty > MAX_QTY_PER_ITEM:
            return False, f"items[{i}].qty must be 1..{MAX_QTY_PER_ITEM}"

        try:
            unit_price = Decimal(str(it["unitPrice"]))
        except (InvalidOperation, ValueError, TypeError):
            return False, f"items[{i}].unitPrice must be a valid number"

        if unit_price <= 0 or unit_price >= MAX_UNIT_PRICE:
            return False, f"items[{i}].unitPrice must be > 0 and < {MAX_UNIT_PRICE}"

        total += unit_price * qty

    if total >= MAX_TOTAL:
        return False, f"Total order value must be < {MAX_TOTAL}"

    if not isinstance(order["timestamp"], str) or not order["timestamp"].strip():
        return False, "timestamp must be a non-empty string"

    return True, {"total": total, "itemCount": len(items)}


def _is_valid_ip(ip_str: str) -> bool:
    try:
        ip_address(ip_str)
        return True
    except ValueError:
        return False
