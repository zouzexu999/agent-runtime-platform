from __future__ import annotations

import json
from pathlib import Path
from typing import Any


_ORDERS_PATH = Path(__file__).resolve().parents[2] / "data" / "orders.json"


def _load_orders() -> list[dict[str, Any]]:
    with _ORDERS_PATH.open("r", encoding="utf-8") as file:
        return json.load(file)


def query_order(order_id: str) -> dict[str, Any]:
    for order in _load_orders():
        if order.get("order_id") == order_id:
            return order
    return {"error": "order_not_found", "order_id": order_id}
