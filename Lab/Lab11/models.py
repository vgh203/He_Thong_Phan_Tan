"""
Order Domain Model, In-Memory Repository, and HATEOAS Link Builder
for Lab 11: RESTful Order Management & OpenAPI 3.0 Simulator.

Implements Richardson Maturity Model Level 3 (Resources + HTTP Verbs + HATEOAS _links).
"""

from datetime import datetime, timezone
from threading import Lock
from typing import Any, Dict, List, Optional, Tuple

VALID_STATUSES = ("CREATED", "PAID", "SHIPPED", "CANCELLED")

# Allowed state transitions map: current_status -> {action: next_status}
STATE_TRANSITIONS: Dict[str, Dict[str, str]] = {
    "CREATED": {"pay": "PAID", "cancel": "CANCELLED"},
    "PAID": {"ship": "SHIPPED", "cancel": "CANCELLED"},
    "SHIPPED": {},
    "CANCELLED": {},
}


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def build_order_links(order_id: int, status: str, base_url: str = "") -> Dict[str, Dict[str, str]]:
    """
    Build HATEOAS _links hypermedia controls dynamically according to the order's current state.
    Clients discover valid next actions (Pay, Cancel, Ship, Update, Delete) from _links.
    """
    prefix = f"{base_url.rstrip('/')}/api/v1/orders"
    order_href = f"{prefix}/{order_id}"

    links: Dict[str, Dict[str, str]] = {
        "self": {"href": order_href, "method": "GET", "title": "Fetch order details"},
        "collection": {"href": prefix, "method": "GET", "title": "List all orders"},
    }

    if status == "CREATED":
        links["update"] = {
            "href": order_href,
            "method": "PUT",
            "title": "Update order items or customer details",
        }
        links["delete"] = {
            "href": order_href,
            "method": "DELETE",
            "title": "Delete unpaid order",
        }
        links["pay"] = {
            "href": f"{order_href}/pay",
            "method": "POST",
            "title": "Process payment (CREATED -> PAID)",
        }
        links["cancel"] = {
            "href": f"{order_href}/cancel",
            "method": "POST",
            "title": "Cancel order (CREATED -> CANCELLED)",
        }
    elif status == "PAID":
        links["ship"] = {
            "href": f"{order_href}/ship",
            "method": "POST",
            "title": "Dispatch shipment (PAID -> SHIPPED)",
        }
        links["cancel"] = {
            "href": f"{order_href}/cancel",
            "method": "POST",
            "title": "Refund and cancel order (PAID -> CANCELLED)",
        }
    elif status == "CANCELLED":
        links["delete"] = {
            "href": order_href,
            "method": "DELETE",
            "title": "Remove cancelled order record",
        }
    # SHIPPED is a terminal state: only 'self' and 'collection' links are valid.

    return links


def validate_order_payload(payload: Any) -> Tuple[Optional[Dict[str, Any]], Optional[str]]:
    """Validate POST/PUT request JSON body for an order."""
    if not isinstance(payload, dict):
        return None, "Request body must be a valid JSON object."

    customer_name = payload.get("customer_name")
    if not isinstance(customer_name, str) or not customer_name.strip():
        return None, "Field 'customer_name' is required and must be a non-empty string."

    items = payload.get("items")
    if not isinstance(items, list) or len(items) == 0:
        return None, "Field 'items' is required and must be a non-empty list."

    normalized_items = []
    total_amount = 0.0
    for idx, item in enumerate(items):
        if not isinstance(item, dict):
            return None, f"Item at index {idx} must be a JSON object."
        sku = item.get("sku")
        name = item.get("name")
        qty = item.get("quantity")
        unit_price = item.get("unit_price")

        if not isinstance(sku, str) or not sku.strip():
            return None, f"Item[{idx}].sku must be a non-empty string."
        if not isinstance(name, str) or not name.strip():
            return None, f"Item[{idx}].name must be a non-empty string."
        if not isinstance(qty, int) or isinstance(qty, bool) or qty <= 0:
            return None, f"Item[{idx}].quantity must be a positive integer."
        if not isinstance(unit_price, (int, float)) or isinstance(unit_price, bool) or unit_price < 0:
            return None, f"Item[{idx}].unit_price must be a non-negative number."

        subtotal = round(qty * float(unit_price), 2)
        total_amount = round(total_amount + subtotal, 2)
        normalized_items.append(
            {
                "sku": sku.strip(),
                "name": name.strip(),
                "quantity": qty,
                "unit_price": round(float(unit_price), 2),
                "subtotal": subtotal,
            }
        )

    shipping_address = payload.get("shipping_address", "PTITHCM Campus, Thu Duc, HCMC")
    if not isinstance(shipping_address, str) or not shipping_address.strip():
        return None, "Field 'shipping_address' must be a non-empty string."

    return {
        "customer_name": customer_name.strip(),
        "shipping_address": shipping_address.strip(),
        "items": normalized_items,
        "total_amount": total_amount,
    }, None


class OrderStore:
    """Thread-safe in-memory Order repository with state machine validation."""

    def __init__(self, seed: bool = True):
        self._lock = Lock()
        self._orders: Dict[int, Dict[str, Any]] = {}
        self._next_id = 1001
        if seed:
            self.seed_sample_data()

    def reset(self, seed: bool = False) -> None:
        with self._lock:
            self._orders.clear()
            self._next_id = 1001
        if seed:
            self.seed_sample_data()

    def seed_sample_data(self) -> None:
        """Populate initial sample orders demonstrating distinct HATEOAS states."""
        o1 = self.create_order(
            {
                "customer_name": "Vo Gia Huy",
                "shipping_address": "97 Man Thien, Thu Duc, TP.HCM",
                "items": [
                    {
                        "sku": "DS-BOOK-01",
                        "name": "Distributed Systems: Principles and Paradigms",
                        "quantity": 1,
                        "unit_price": 45.0,
                        "subtotal": 45.0,
                    }
                ],
                "total_amount": 45.0,
            },
            created_by="admin",
        )
        self.transition_order(o1["id"], "pay", actor="admin", note="Paid via VNPay QR")

    def list_orders(self, status: Optional[str] = None) -> List[Dict[str, Any]]:
        with self._lock:
            records = list(self._orders.values())
        if status:
            records = [r for r in records if r["status"] == status.upper()]
        return [dict(r) for r in records]

    def get_order(self, order_id: int) -> Optional[Dict[str, Any]]:
        with self._lock:
            record = self._orders.get(order_id)
            return dict(record) if record else None

    def create_order(self, validated: Dict[str, Any], created_by: str) -> Dict[str, Any]:
        with self._lock:
            order_id = self._next_id
            self._next_id += 1
            now = utc_now_iso()
            order = {
                "id": order_id,
                "customer_name": validated["customer_name"],
                "shipping_address": validated["shipping_address"],
                "items": validated["items"],
                "total_amount": validated["total_amount"],
                "currency": "USD",
                "status": "CREATED",
                "created_by": created_by,
                "created_at": now,
                "updated_at": now,
                "history": [
                    {
                        "timestamp": now,
                        "from_status": None,
                        "to_status": "CREATED",
                        "actor": created_by,
                        "note": "Order created",
                    }
                ],
            }
            self._orders[order_id] = order
            return dict(order)

    def update_order(
        self, order_id: int, validated: Dict[str, Any], actor: str
    ) -> Tuple[Optional[Dict[str, Any]], int, Optional[str]]:
        with self._lock:
            order = self._orders.get(order_id)
            if not order:
                return None, 404, f"Order {order_id} not found."
            if order["status"] != "CREATED":
                return (
                    None,
                    409,
                    f"Order {order_id} cannot be modified in status '{order['status']}'. Only 'CREATED' orders are mutable.",
                )
            now = utc_now_iso()
            order["customer_name"] = validated["customer_name"]
            order["shipping_address"] = validated["shipping_address"]
            order["items"] = validated["items"]
            order["total_amount"] = validated["total_amount"]
            order["updated_at"] = now
            order["history"].append(
                {
                    "timestamp": now,
                    "from_status": "CREATED",
                    "to_status": "CREATED",
                    "actor": actor,
                    "note": "Order updated via PUT",
                }
            )
            return dict(order), 200, None

    def delete_order(self, order_id: int) -> Tuple[bool, int, Optional[str]]:
        with self._lock:
            order = self._orders.get(order_id)
            if not order:
                return False, 404, f"Order {order_id} not found."
            if order["status"] not in ("CREATED", "CANCELLED"):
                return (
                    False,
                    409,
                    f"Order {order_id} in status '{order['status']}' cannot be deleted. Cancel the order first.",
                )
            del self._orders[order_id]
            return True, 204, None

    def transition_order(
        self, order_id: int, action: str, actor: str, note: str = ""
    ) -> Tuple[Optional[Dict[str, Any]], int, Optional[str]]:
        with self._lock:
            order = self._orders.get(order_id)
            if not order:
                return None, 404, f"Order {order_id} not found."
            current_status = order["status"]
            allowed = STATE_TRANSITIONS.get(current_status, {})
            if action not in allowed:
                valid_actions = list(allowed.keys()) or ["none (terminal state)"]
                return (
                    None,
                    409,
                    (
                        f"Invalid state transition '{action}' for Order {order_id} in status '{current_status}'. "
                        f"Valid actions: {', '.join(valid_actions)}."
                    ),
                )
            new_status = allowed[action]
            now = utc_now_iso()
            order["status"] = new_status
            order["updated_at"] = now
            order["history"].append(
                {
                    "timestamp": now,
                    "from_status": current_status,
                    "to_status": new_status,
                    "actor": actor,
                    "note": note or f"Transitioned via action '{action}'",
                }
            )
            return dict(order), 200, None
