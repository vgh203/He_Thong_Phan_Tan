"""
Comprehensive Pytest Suite for Lab 11:
RESTful Order Management & OpenAPI 3.0 Simulator.

Verifies:
1. RESTful Resource CRUD & HTTP 2xx/4xx Status Codes (35%)
2. HATEOAS _links Hypermedia Controls & State Machine Transitions (25%)
3. JWT Authentication, Signature Integrity, Expiration & RBAC (20%)
4. OpenAPI 3.0.3 YAML Specification Validity & Exposure (20%)
"""

import time
import pytest
from app import create_app
from auth import generate_jwt_token


@pytest.fixture
def client():
    app = create_app(seed=False)
    app.config["TESTING"] = True
    with app.test_client() as test_client:
        yield test_client


def _auth_header(username="admin", role="admin"):
    token = generate_jwt_token(username=username, role=role)
    return {"Authorization": f"Bearer {token}"}


def _sample_order():
    return {
        "customer_name": "Vo Gia Huy",
        "shipping_address": "97 Man Thien, Thu Duc, TP.HCM",
        "items": [
            {"sku": "DS-101", "name": "Distributed Cache License", "quantity": 2, "unit_price": 150.0}
        ],
    }


def test_01_jwt_authentication_required_and_token_issuance(client):
    # Unauthenticated access must return 401
    res = client.get("/api/v1/orders")
    assert res.status_code == 401

    # Invalid credentials must return 401
    res_bad = client.post("/api/v1/auth/token", json={"username": "admin", "password": "wrong"})
    assert res_bad.status_code == 401

    # Valid credentials issue JWT Bearer token
    res_ok = client.post("/api/v1/auth/token", json={"username": "admin", "password": "admin123"})
    assert res_ok.status_code == 200
    body = res_ok.get_json()
    assert body["token_type"] == "Bearer"
    assert "access_token" in body

    # Authenticated GET succeeds with 200
    res_list = client.get("/api/v1/orders", headers={"Authorization": f"Bearer {body['access_token']}"})
    assert res_list.status_code == 200
    assert res_list.get_json()["count"] == 0


def test_02_jwt_expired_and_tampered_tokens_rejected(client):
    # Tampered signature
    valid_token = generate_jwt_token("admin", "admin")
    res_tampered = client.get("/api/v1/orders", headers={"Authorization": f"Bearer {valid_token}xyz"})
    assert res_tampered.status_code == 401

    # Expired token
    expired_token = generate_jwt_token("admin", "admin", expires_in_seconds=-5)
    res_expired = client.get("/api/v1/orders", headers={"Authorization": f"Bearer {expired_token}"})
    assert res_expired.status_code == 401
    assert "expired" in res_expired.get_json()["detail"].lower()


def test_03_restful_crud_and_http_status_semantics(client):
    headers = _auth_header("admin", "admin")

    # Validation failure -> 400 Bad Request
    r_invalid = client.post("/api/v1/orders", headers=headers, json={"customer_name": "", "items": []})
    assert r_invalid.status_code == 400

    # Create -> 201 Created + Location header
    r_create = client.post("/api/v1/orders", headers=headers, json=_sample_order())
    assert r_create.status_code == 201
    order = r_create.get_json()
    oid = order["id"]
    assert r_create.headers["Location"] == f"/api/v1/orders/{oid}"
    assert order["total_amount"] == 300.0
    assert order["status"] == "CREATED"

    # Read -> 200 OK
    r_get = client.get(f"/api/v1/orders/{oid}", headers=headers)
    assert r_get.status_code == 200
    assert r_get.get_json()["customer_name"] == "Vo Gia Huy"

    # Update -> 200 OK
    updated = _sample_order()
    updated["items"][0]["quantity"] = 4
    r_put = client.put(f"/api/v1/orders/{oid}", headers=headers, json=updated)
    assert r_put.status_code == 200
    assert r_put.get_json()["total_amount"] == 600.0

    # Delete -> 204 No Content
    r_del = client.delete(f"/api/v1/orders/{oid}", headers=headers)
    assert r_del.status_code == 204

    # Read deleted -> 404 Not Found
    r_missing = client.get(f"/api/v1/orders/{oid}", headers=headers)
    assert r_missing.status_code == 404


def test_04_hateoas_links_and_valid_state_transitions(client):
    admin_h = _auth_header("admin", "admin")

    r_create = client.post("/api/v1/orders", headers=admin_h, json=_sample_order())
    order = r_create.get_json()
    oid = order["id"]

    # CREATED state exposes pay, cancel, update, delete (NOT ship)
    assert {"self", "collection", "update", "delete", "pay", "cancel"}.issubset(order["_links"].keys())
    assert "ship" not in order["_links"]

    # Follow HATEOAS pay link -> PAID
    r_pay = client.post(order["_links"]["pay"]["href"], headers=admin_h)
    assert r_pay.status_code == 200
    paid_order = r_pay.get_json()
    assert paid_order["status"] == "PAID"
    assert {"self", "collection", "ship", "cancel"} == set(paid_order["_links"].keys())

    # Follow HATEOAS ship link -> SHIPPED (terminal)
    r_ship = client.post(paid_order["_links"]["ship"]["href"], headers=admin_h)
    assert r_ship.status_code == 200
    shipped_order = r_ship.get_json()
    assert shipped_order["status"] == "SHIPPED"
    assert {"self", "collection"} == set(shipped_order["_links"].keys())


def test_05_invalid_transitions_return_409_conflict(client):
    admin_h = _auth_header("admin", "admin")
    oid = client.post("/api/v1/orders", headers=admin_h, json=_sample_order()).get_json()["id"]

    # Cannot ship before payment -> 409
    assert client.post(f"/api/v1/orders/{oid}/ship", headers=admin_h).status_code == 409

    # Pay then try PUT / DELETE / double PAY -> 409
    assert client.post(f"/api/v1/orders/{oid}/pay", headers=admin_h).status_code == 200
    assert client.put(f"/api/v1/orders/{oid}", headers=admin_h, json=_sample_order()).status_code == 409
    assert client.delete(f"/api/v1/orders/{oid}", headers=admin_h).status_code == 409
    assert client.post(f"/api/v1/orders/{oid}/pay", headers=admin_h).status_code == 409

    # Ship then try Cancel -> 409
    assert client.post(f"/api/v1/orders/{oid}/ship", headers=admin_h).status_code == 200
    assert client.post(f"/api/v1/orders/{oid}/cancel", headers=admin_h).status_code == 409


def test_06_rbac_forbidden_for_customer_on_admin_actions(client):
    cust_h = _auth_header("customer", "customer")
    oid = client.post("/api/v1/orders", headers=cust_h, json=_sample_order()).get_json()["id"]
    assert client.post(f"/api/v1/orders/{oid}/pay", headers=cust_h).status_code == 200

    # Customer cannot ship or delete -> 403 Forbidden
    assert client.post(f"/api/v1/orders/{oid}/ship", headers=cust_h).status_code == 403
    assert client.delete(f"/api/v1/orders/{oid}", headers=cust_h).status_code == 403


def test_07_openapi_3_yaml_and_swagger_ui_available(client):
    r_yaml = client.get("/openapi.yaml")
    assert r_yaml.status_code == 200
    spec_text = r_yaml.get_data(as_text=True)
    assert "openapi: 3.0.3" in spec_text
    assert "/api/v1/orders:" in spec_text
    assert "/api/v1/orders/{order_id}/pay:" in spec_text
    assert "/api/v1/orders/{order_id}/ship:" in spec_text
    assert "/api/v1/orders/{order_id}/cancel:" in spec_text
    assert "BearerAuth:" in spec_text

    r_docs = client.get("/docs")
    assert r_docs.status_code == 200
    assert "SwaggerUIBundle" in r_docs.get_data(as_text=True)
