"""
Automated End-to-End HTTP Execution Trace Simulator for Lab 11:
RESTful Order Management & OpenAPI 3.0 Simulator.

Starts the real Flask HTTP server in a background thread and executes
real HTTP requests demonstrating:
1. JWT Authentication (401 Unauthorized without token, 200 OK token issuance)
2. Full RESTful CRUD on /api/v1/orders (POST 201, GET 200, PUT 200, DELETE 204)
3. Proper 4xx semantics (400 Bad Request, 401 Invalid/Tampered JWT, 403 Forbidden RBAC,
   404 Not Found, 409 Conflict on invalid state transition)
4. HATEOAS _links discovery & state machine transitions (CREATED -> PAID -> SHIPPED, CANCELLED)
5. OpenAPI 3.0.3 YAML specification retrieval (/openapi.yaml)
"""

import json
import logging
import os
import sys
import threading
import time
import requests
from werkzeug.serving import make_server

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

from app import create_app

HOST = "127.0.0.1"
PORT = 5011
BASE_URL = f"http://{HOST}:{PORT}"


def run_lab11_simulation(save_trace: bool = True) -> bool:
    # Suppress noisy Werkzeug per-request logs so trace output stays crisp
    logging.getLogger("werkzeug").setLevel(logging.ERROR)

    flask_app = create_app(seed=False)
    server = make_server(HOST, PORT, flask_app)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    time.sleep(0.3)

    trace_lines = []

    def emit(line: str) -> None:
        print(line, flush=True)
        trace_lines.append(line)

    def trace_http(step: str, method: str, path: str, resp: requests.Response) -> None:
        emit(f"[{step}] {method:<6} {path:<30} -> HTTP {resp.status_code} {resp.reason}")
        if resp.headers.get("Location"):
            emit(f"        Location: {resp.headers['Location']}")
        if resp.content and "application/json" in resp.headers.get("Content-Type", ""):
            data = resp.json()
            if "status" in data and "_links" in data:
                rels = ", ".join(data["_links"].keys())
                emit(
                    f"        Order #{data['id']} | State: {data['status']} | "
                    f"Total: ${data['total_amount']:.2f} | _links: [{rels}]"
                )
            elif "access_token" in data:
                tok = data["access_token"]
                emit(
                    f"        JWT Issued | User: {data['user']['username']} "
                    f"(role={data['user']['role']}) | Token: {tok[:26]}..."
                )
            elif "error" in data:
                emit(f"        Error ({data['error']}): {data['detail']}")
            elif "orders" in data:
                emit(f"        Collection Count: {data['count']} | _links: [{', '.join(data['_links'].keys())}]")

    try:
        emit("=" * 78)
        emit("LAB 11: RESTful ORDER MANAGEMENT & OPENAPI 3.0 SIMULATOR")
        emit("Richardson Level 3 (REST + HTTP Semantics + HATEOAS _links) | JWT Auth | OpenAPI 3.0")
        emit("=" * 78)

        # 1. Verify OpenAPI 3.0 YAML endpoint
        r_spec = requests.get(f"{BASE_URL}/openapi.yaml", timeout=5)
        assert r_spec.status_code == 200 and "openapi: 3.0.3" in r_spec.text
        emit(f"[OPENAPI] GET    /openapi.yaml                  -> HTTP {r_spec.status_code} OK ({len(r_spec.text)} bytes, OpenAPI 3.0.3)")

        # 2. Unauthenticated request -> 401 Unauthorized
        r_unauth = requests.get(f"{BASE_URL}/api/v1/orders", timeout=5)
        trace_http("AUTH-01", "GET", "/api/v1/orders (no token)", r_unauth)
        assert r_unauth.status_code == 401

        # 3. Acquire JWT Tokens (admin + customer)
        r_admin = requests.post(
            f"{BASE_URL}/api/v1/auth/token",
            json={"username": "admin", "password": "admin123"},
            timeout=5,
        )
        trace_http("AUTH-02", "POST", "/api/v1/auth/token", r_admin)
        assert r_admin.status_code == 200
        admin_headers = {"Authorization": f"Bearer {r_admin.json()['access_token']}"}

        r_cust = requests.post(
            f"{BASE_URL}/api/v1/auth/token",
            json={"username": "customer", "password": "user123"},
            timeout=5,
        )
        trace_http("AUTH-03", "POST", "/api/v1/auth/token", r_cust)
        assert r_cust.status_code == 200
        cust_headers = {"Authorization": f"Bearer {r_cust.json()['access_token']}"}

        # 4. Tampered JWT -> 401 Unauthorized
        bad_headers = {"Authorization": f"Bearer {r_admin.json()['access_token']}TAMPERED"}
        r_tamper = requests.get(f"{BASE_URL}/api/v1/orders", headers=bad_headers, timeout=5)
        trace_http("AUTH-04", "GET", "/api/v1/orders (tampered JWT)", r_tamper)
        assert r_tamper.status_code == 401

        emit("-" * 78)
        # 5. POST /api/v1/orders with invalid payload -> 400 Bad Request
        r_bad = requests.post(
            f"{BASE_URL}/api/v1/orders",
            headers=admin_headers,
            json={"customer_name": "", "items": []},
            timeout=5,
        )
        trace_http("REST-01", "POST", "/api/v1/orders (invalid)", r_bad)
        assert r_bad.status_code == 400

        # 6. POST /api/v1/orders -> 201 Created + Location + HATEOAS _links
        order_payload = {
            "customer_name": "Alice Nguyen",
            "shipping_address": "97 Man Thien, Thu Duc, TP.HCM",
            "items": [
                {"sku": "DS-001", "name": "Cloud Server Instance", "quantity": 2, "unit_price": 120.0},
                {"sku": "DS-002", "name": "SSL Wildcard Certificate", "quantity": 1, "unit_price": 60.0},
            ],
        }
        r_create = requests.post(
            f"{BASE_URL}/api/v1/orders", headers=admin_headers, json=order_payload, timeout=5
        )
        trace_http("REST-02", "POST", "/api/v1/orders", r_create)
        assert r_create.status_code == 201
        order_id = r_create.json()["id"]
        assert "pay" in r_create.json()["_links"] and "cancel" in r_create.json()["_links"]
        assert "ship" not in r_create.json()["_links"]

        # 7. GET /api/v1/orders/{id} -> 200 OK
        r_get = requests.get(f"{BASE_URL}/api/v1/orders/{order_id}", headers=admin_headers, timeout=5)
        trace_http("REST-03", "GET", f"/api/v1/orders/{order_id}", r_get)
        assert r_get.status_code == 200

        # 8. PUT /api/v1/orders/{id} -> 200 OK (allowed in CREATED state)
        updated_payload = dict(order_payload)
        updated_payload["items"] = [
            {"sku": "DS-001", "name": "Cloud Server Instance", "quantity": 3, "unit_price": 120.0}
        ]
        r_put = requests.put(
            f"{BASE_URL}/api/v1/orders/{order_id}", headers=admin_headers, json=updated_payload, timeout=5
        )
        trace_http("REST-04", "PUT", f"/api/v1/orders/{order_id}", r_put)
        assert r_put.status_code == 200 and r_put.json()["total_amount"] == 360.0

        emit("-" * 78)
        # 9. Invalid State Transition: Attempt SHIP before PAY -> 409 Conflict
        r_bad_ship = requests.post(
            f"{BASE_URL}/api/v1/orders/{order_id}/ship", headers=admin_headers, timeout=5
        )
        trace_http("HATEOAS", "POST", f"/api/v1/orders/{order_id}/ship (premature)", r_bad_ship)
        assert r_bad_ship.status_code == 409

        # 10. Follow HATEOAS 'pay' link -> CREATED -> PAID (200 OK)
        pay_href = r_put.json()["_links"]["pay"]["href"]
        r_pay = requests.post(
            f"{BASE_URL}{pay_href}",
            headers=cust_headers,
            json={"note": "Payment authorized via HATEOAS link"},
            timeout=5,
        )
        trace_http("HATEOAS", "POST", pay_href, r_pay)
        assert r_pay.status_code == 200 and r_pay.json()["status"] == "PAID"
        assert "ship" in r_pay.json()["_links"] and "pay" not in r_pay.json()["_links"]

        # 11. RBAC Enforcement: customer tries to SHIP -> 403 Forbidden
        ship_href = r_pay.json()["_links"]["ship"]["href"]
        r_forbid = requests.post(f"{BASE_URL}{ship_href}", headers=cust_headers, timeout=5)
        trace_http("RBAC-01", "POST", f"{ship_href} (as customer)", r_forbid)
        assert r_forbid.status_code == 403

        # 12. Admin follows HATEOAS 'ship' link -> PAID -> SHIPPED (200 OK, terminal state)
        r_ship = requests.post(
            f"{BASE_URL}{ship_href}",
            headers=admin_headers,
            json={"note": "Dispatched via Express Logistics"},
            timeout=5,
        )
        trace_http("HATEOAS", "POST", ship_href, r_ship)
        assert r_ship.status_code == 200 and r_ship.json()["status"] == "SHIPPED"
        assert set(r_ship.json()["_links"].keys()) == {"self", "collection"}

        # 13. Attempt CANCEL on SHIPPED order -> 409 Conflict
        r_cancel_shipped = requests.post(
            f"{BASE_URL}/api/v1/orders/{order_id}/cancel", headers=admin_headers, timeout=5
        )
        trace_http("HATEOAS", "POST", f"/api/v1/orders/{order_id}/cancel (shipped)", r_cancel_shipped)
        assert r_cancel_shipped.status_code == 409

        emit("-" * 78)
        # 14. Create a second order, CANCEL it via HATEOAS, then DELETE -> 204 No Content
        r_create2 = requests.post(
            f"{BASE_URL}/api/v1/orders",
            headers=cust_headers,
            json={
                "customer_name": "Bob Tran",
                "items": [{"sku": "NET-10", "name": "Switch Gigabit 8-Port", "quantity": 1, "unit_price": 85.0}],
            },
            timeout=5,
        )
        trace_http("REST-05", "POST", "/api/v1/orders", r_create2)
        order2_id = r_create2.json()["id"]

        cancel_href = r_create2.json()["_links"]["cancel"]["href"]
        r_cancel2 = requests.post(f"{BASE_URL}{cancel_href}", headers=cust_headers, timeout=5)
        trace_http("HATEOAS", "POST", cancel_href, r_cancel2)
        assert r_cancel2.status_code == 200 and r_cancel2.json()["status"] == "CANCELLED"

        del_href = r_cancel2.json()["_links"]["delete"]["href"]
        r_del = requests.delete(f"{BASE_URL}{del_href}", headers=admin_headers, timeout=5)
        trace_http("REST-06", "DELETE", del_href, r_del)
        assert r_del.status_code == 204

        # 15. Fetch deleted order -> 404 Not Found
        r_404 = requests.get(f"{BASE_URL}/api/v1/orders/{order2_id}", headers=admin_headers, timeout=5)
        trace_http("REST-07", "GET", f"/api/v1/orders/{order2_id} (deleted)", r_404)
        assert r_404.status_code == 404

        # 16. List remaining orders -> 200 OK
        r_list = requests.get(f"{BASE_URL}/api/v1/orders", headers=admin_headers, timeout=5)
        trace_http("REST-08", "GET", "/api/v1/orders", r_list)
        assert r_list.status_code == 200 and r_list.json()["count"] == 1

        emit("=" * 78)
        emit(">>> ALL 16 HTTP TRACE SCENARIOS PASSED (REST + HATEOAS + JWT + OpenAPI 3.0)! <<<")
        emit("=" * 78)

        if save_trace:
            out_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "sample_http_trace.log")
            with open(out_path, "w", encoding="utf-8") as fh:
                fh.write("\n".join(trace_lines) + "\n")
        return True
    finally:
        server.shutdown()


if __name__ == "__main__":
    run_lab11_simulation()
