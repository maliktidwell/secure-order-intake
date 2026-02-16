from __future__ import annotations

import time
from typing import Any, Dict

from botocore.exceptions import ClientError


def is_blocked_ip(blocked_ips_table, ip: str) -> bool:
    pk = f"IP#{ip}"
    try:
        r = blocked_ips_table.get_item(Key={"PK": pk})
        return "Item" in r
    except Exception:
        return False


def get_customer(customers_table, customer_id: str) -> Dict[str, Any]:
    pk = f"CUST#{customer_id}"
    try:
        r = customers_table.get_item(Key={"PK": pk})
        return r.get("Item") or {}
    except Exception:
        return {}


def update_ip_stats(ip_stats_table, ip: str, customer_id: str) -> int:
    pk = f"IP#{ip}"
    now = int(time.time())
    ttl = now + 24 * 3600

    cust_set = {customer_id}

    try:
        resp = ip_stats_table.update_item(
            Key={"PK": pk},
            UpdateExpression="ADD #customers :c SET #ttl = :ttl, #updatedAt = :now",
            ExpressionAttributeNames={
                "#customers": "customers",
                "#ttl": "ttl",
                "#updatedAt": "updatedAt",
            },
            ExpressionAttributeValues={
                ":c": cust_set,
                ":ttl": ttl,
                ":now": now,
            },
            ReturnValues="ALL_NEW",
        )

        item = resp.get("Attributes") or {}
        customers = item.get("customers") or set()
        try:
            return len(customers)
        except Exception:
            return 0

    except ClientError:
        return 0
    except Exception:
        return 0


def calculate_risk_score(
    *,
    total: float,
    item_count: int,
    payment_method: str,
    chargebacks90d: int,
    ip_customer_count: int,
) -> int:
    score = 0
    if total > 2000:
        score += 30
    if item_count > 5:
        score += 25
    if payment_method == "card" and total > 1000:
        score += 20
    if chargebacks90d > 3:
        score += 40
    if ip_customer_count > 5:
        score += 50
    return min(100, score)
