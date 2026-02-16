import json
import os
import time
import hashlib
import random
from decimal import Decimal

import boto3
from botocore.exceptions import ClientError

try:
    from validation import validate_order
    from fraud import (
        is_blocked_ip,
        get_customer,
        update_ip_stats,
        calculate_risk_score,
    )
except ImportError:
    from app.validation import validate_order  # type: ignore
    from app.fraud import (  # type: ignore
        is_blocked_ip,
        get_customer,
        update_ip_stats,
        calculate_risk_score,
    )


def json_default(o):
    if isinstance(o, Decimal):
        return int(o) if o % 1 == 0 else float(o)
    raise TypeError(f"Object of type {type(o)} is not JSON serializable")


dynamodb = boto3.resource("dynamodb")
sqs = boto3.client("sqs")
cloudwatch = boto3.client("cloudwatch")

ORDERS_TABLE = os.getenv("ORDERS_TABLE", "dev-orders")
CUSTOMERS_TABLE = os.getenv("CUSTOMERS_TABLE", "dev-customers")
BLOCKED_IPS_TABLE = os.getenv("BLOCKED_IPS_TABLE", "dev-blocked-ips")
IP_STATS_TABLE = os.getenv("IP_STATS_TABLE", "dev-ip-stats")
QUEUE_FULFILLMENT_URL = os.getenv("QUEUE_FULFILLMENT_URL", "http://localhost")
QUEUE_REVIEW_URL = os.getenv("QUEUE_REVIEW_URL", "http://localhost")

orders_t = dynamodb.Table(ORDERS_TABLE)
customers_t = dynamodb.Table(CUSTOMERS_TABLE)
blocked_ips_t = dynamodb.Table(BLOCKED_IPS_TABLE)
ip_stats_t = dynamodb.Table(IP_STATS_TABLE)

MAX_BODY_BYTES = 64 * 1024

def resp(status_code: int, body: dict):
    return {
        "statusCode": status_code,
        "headers": {"content-type": "application/json"},
        "body": json.dumps(body, default=json_default),
    }


def put_metric(name: str, value: float = 1.0):
    try:
        cloudwatch.put_metric_data(
            Namespace="SecureOrderIntake",
            MetricData=[{"MetricName": name, "Value": value, "Unit": "Count"}],
        )
    except Exception:
        pass


def canonical_hash(obj: dict) -> str:
    s = json.dumps(obj, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(s).hexdigest()


def send_sqs_with_one_retry(queue_url: str, message: dict):
    try:
        sqs.send_message(QueueUrl=queue_url, MessageBody=json.dumps(message))
        return
    except ClientError:
        time.sleep(0.2 + random.random() * 0.2)
        sqs.send_message(QueueUrl=queue_url, MessageBody=json.dumps(message))


def handler(event, context):
    body_str = event.get("body") or ""
    if len(body_str.encode("utf-8")) > MAX_BODY_BYTES:
        put_metric("ValidationErrors")
        return resp(400, {"error": "Request body too large"})

    try:
        order = json.loads(body_str)
    except Exception:
        put_metric("ValidationErrors")
        return resp(400, {"error": "Bad JSON"})

    ok, v = validate_order(order)
    if not ok:
        put_metric("ValidationErrors")
        return resp(400, {"error": v})

    order_id = order["orderId"]
    customer_id = order["customerId"]
    ip = order["ipAddress"]

    if is_blocked_ip(blocked_ips_t, ip):
        put_metric("OrdersRejected")
        return resp(403, {"status": "REJECTED", "reason": "IP_BLOCKED"})

    cust = get_customer(customers_t, customer_id)
    if cust.get("banned") is True:
        put_metric("OrdersRejected")
        return resp(403, {"status": "REJECTED", "reason": "CUSTOMER_BANNED"})

    req_hash = canonical_hash(order)
    pk = f"ORDER#{order_id}"
    sk = "META"
    now = int(time.time())
    ttl = now + 24 * 3600

    existing = orders_t.get_item(Key={"PK": pk, "SK": sk}).get("Item")
    if existing:
        if existing.get("requestHash") == req_hash and existing.get("responsePayload"):
            cached = existing["responsePayload"]

            if isinstance(cached.get("total"), str):
                try:
                    cached["total"] = float(cached["total"])
                except Exception:
                    pass

            return resp(202 if cached.get("status") == "REVIEW_REQUIRED" else 200, cached)

        put_metric("OrdersRejected")
        return resp(409, {"error": "Idempotency conflict: same orderId with different payload"})

    chargebacks90d = int(cust.get("chargebacks90d", 0))
    ip_customer_count = update_ip_stats(ip_stats_t, ip, customer_id)

    total_dec = v["total"]          
    total = float(total_dec)        

    score = calculate_risk_score(
        total=total,
        item_count=int(v["itemCount"]),
        payment_method=order["paymentMethod"],
        chargebacks90d=chargebacks90d,
        ip_customer_count=ip_customer_count,
    )

    if score >= 70:
        status = "REVIEW_REQUIRED"
        http_status = 202
        queue_url = QUEUE_REVIEW_URL
        put_metric("OrdersReview")
    else:
        status = "ACCEPTED"
        http_status = 200
        queue_url = QUEUE_FULFILLMENT_URL
        put_metric("OrdersAccepted")

    response_payload = {
        "status": status,
        "orderId": order_id,
        "customerId": customer_id,
        "riskScore": score,
        "total": total,
    }

    orders_t.put_item(
        Item={
            "PK": pk,
            "SK": sk,
            "createdAt": now,
            "ttl": ttl,
            "customerId": customer_id,
            "ipAddress": ip,
            "status": status,
            "riskScore": score,
            "totals": {"total": total_dec, "itemCount": v["itemCount"]},
            "requestHash": req_hash,
            "responsePayload": {**response_payload, "total": str(total_dec)},
        }
    )

    try:
        send_sqs_with_one_retry(
            queue_url,
            {
                "orderId": order_id,
                "customerId": customer_id,
                "status": status,
                "riskScore": score,
                "createdAt": now,
            },
        )
    except Exception as e:
        put_metric("OrdersRejected")
        print(json.dumps({"level": "error", "orderId": order_id, "msg": "SQS send failed", "err": str(e)}))
        return resp(500, {"error": "Failed to enqueue order"})

    print(json.dumps({"orderId": order_id, "customerId": customer_id, "riskScore": score, "status": status}))

    return resp(http_status, response_payload)

