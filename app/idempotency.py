from __future__ import annotations

import json
import hashlib
from typing import Any, Dict, Optional, Tuple


def canonical_hash(obj: Dict[str, Any]) -> str:
    s = json.dumps(obj, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(s).hexdigest()


def order_keys(order_id: str) -> Tuple[str, str]:
    return (f"ORDER#{order_id}", "META")


def is_idempotent_hit(existing_item: Dict[str, Any], req_hash: str) -> bool:
    return existing_item.get("requestHash") == req_hash and bool(existing_item.get("responsePayload"))


def is_idempotent_conflict(existing_item: Dict[str, Any], req_hash: str) -> bool:
    return existing_item.get("requestHash") != req_hash
