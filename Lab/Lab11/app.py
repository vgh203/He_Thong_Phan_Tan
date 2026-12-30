"""
Flask RESTful Order Management & OpenAPI 3.0 Simulator (Lab 11).

Implements:
- Richardson Maturity Model Level 3 (/api/v1/orders, HTTP Verbs, 2xx/4xx Status Codes, HATEOAS _links)
- JWT Bearer Authentication & Role-Based Access Control (admin / customer)
- OpenAPI 3.0.3 YAML Specification (/openapi.yaml) + Interactive Swagger UI (/docs)
"""

import os
from typing import Any, Dict
from flask import Flask, Response, g, jsonify, render_template, request
from auth import DEMO_USERS, JWT_EXPIRATION_MINUTES, generate_jwt_token, require_jwt
from models import (
    VALID_STATUSES,
    OrderStore,
    build_order_links,
    validate_order_payload,
)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
OPENAPI_SPEC_PATH = os.path.join(BASE_DIR, "openapi.yaml")


def create_app(seed: bool = True) -> Flask:
    app = Flask(__name__, template_folder=os.path.join(BASE_DIR, "templates"))
    app.config["JSON_SORT_KEYS"] = False
    store = OrderStore(seed=seed)
    app.order_store = store  # type: ignore[attr-defined]

    def serialize_order(order: Dict[str, Any]) -> Dict[str, Any]:
        enriched = dict(order)
        enriched["_links"] = build_order_links(order["id"], order["status"])
        return enriched

    # ------------------------------------------------------------------
    # Documentation & Interactive Dashboard
    # ------------------------------------------------------------------
    @app.route("/", methods=["GET"])
    def index():
        return render_template("index.html")

    @app.route("/openapi.yaml", methods=["GET"])
    def openapi_yaml():
        with open(OPENAPI_SPEC_PATH, "r", encoding="utf-8") as fh:
            spec_content = fh.read()
        return Response(spec_content, mimetype="application/yaml")

    @app.route("/docs", methods=["GET"])
    def swagger_ui():
        html = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <title>Lab 11 - OpenAPI 3.0 Swagger UI</title>
  <link rel="stylesheet" href="https://unpkg.com/swagger-ui-dist@5/swagger-ui.css" />
</head>
<body>
  <div id="swagger-ui"></div>
  <script src="https://unpkg.com/swagger-ui-dist@5/swagger-ui-bundle.js"></script>
  <script>
    window.onload = function() {
      SwaggerUIBundle({ url: '/openapi.yaml', dom_id: '#swagger-ui' });
    };
  </script>
</body>
</html>"""
        return Response(html, mimetype="text/html")

    @app.route("/health", methods=["GET"])
    def health():
        return jsonify({"status": "UP", "service": "order-management-rest-api", "version": "1.0.0"}), 200

    # ------------------------------------------------------------------
    # Authentication: Issue JWT Bearer Token
    # ------------------------------------------------------------------
    @app.route("/api/v1/auth/token", methods=["POST"])
    def issue_token():
        body = request.get_json(silent=True) or {}
        username = str(body.get("username", "")).strip()
        password = str(body.get("password", ""))
        user = DEMO_USERS.get(username)
        if not user or user["password"] != password:
            return (
                jsonify(
                    {
                        "error": "Unauthorized",
                        "status": 401,
                        "detail": "Invalid username or password.",
                        "path": request.path,
                    }
                ),
                401,
            )

        token = generate_jwt_token(username=username, role=user["role"])
        return (
            jsonify(
                {
                    "access_token": token,
                    "token_type": "Bearer",
                    "expires_in": JWT_EXPIRATION_MINUTES * 60,
                    "user": {
                        "username": username,
                        "role": user["role"],
                        "full_name": user["full_name"],
                    },
                    "_links": {
                        "orders": {"href": "/api/v1/orders", "method": "GET"},
                        "openapi": {"href": "/openapi.yaml", "method": "GET"},
                    },
                }
            ),
            200,
        )

    # ------------------------------------------------------------------
    # RESTful Collection Endpoint: /api/v1/orders
    # ------------------------------------------------------------------
    @app.route("/api/v1/orders", methods=["GET"])
    @require_jwt()
    def list_orders():
        status_filter = request.args.get("status")
        if status_filter and status_filter.upper() not in VALID_STATUSES:
            return (
                jsonify(
                    {
                        "error": "Bad Request",
                        "status": 400,
                        "detail": f"Invalid status filter '{status_filter}'. Allowed: {', '.join(VALID_STATUSES)}.",
                        "path": request.path,
                    }
                ),
                400,
            )
        orders = [serialize_order(o) for o in store.list_orders(status=status_filter)]
        return (
            jsonify(
                {
                    "count": len(orders),
                    "orders": orders,
                    "_links": {
                        "self": {"href": request.full_path.rstrip("?"), "method": "GET"},
                        "create": {"href": "/api/v1/orders", "method": "POST"},
                        "openapi": {"href": "/openapi.yaml", "method": "GET"},
                    },
                }
            ),
            200,
        )

    @app.route("/api/v1/orders", methods=["POST"])
    @require_jwt()
    def create_order():
        payload = request.get_json(silent=True)
        validated, error = validate_order_payload(payload)
        if error or validated is None:
            return (
                jsonify(
                    {
                        "error": "Bad Request",
                        "status": 400,
                        "detail": error,
                        "path": request.path,
                    }
                ),
                400,
            )

        actor = g.current_user["sub"]
        order = store.create_order(validated, created_by=actor)
        response_body = serialize_order(order)
        return (
            jsonify(response_body),
            201,
            {"Location": f"/api/v1/orders/{order['id']}"},
        )

    # ------------------------------------------------------------------
    # RESTful Item Endpoint: /api/v1/orders/<order_id>
    # ------------------------------------------------------------------
    @app.route("/api/v1/orders/<int:order_id>", methods=["GET"])
    @require_jwt()
    def get_order(order_id: int):
        order = store.get_order(order_id)
        if not order:
            return (
                jsonify(
                    {
                        "error": "Not Found",
                        "status": 404,
                        "detail": f"Order {order_id} not found.",
                        "path": request.path,
                    }
                ),
                404,
            )
        return jsonify(serialize_order(order)), 200

    @app.route("/api/v1/orders/<int:order_id>", methods=["PUT"])
    @require_jwt()
    def update_order(order_id: int):
        payload = request.get_json(silent=True)
        validated, error = validate_order_payload(payload)
        if error or validated is None:
            return (
                jsonify(
                    {
                        "error": "Bad Request",
                        "status": 400,
                        "detail": error,
                        "path": request.path,
                    }
                ),
                400,
            )
        actor = g.current_user["sub"]
        order, status_code, err = store.update_order(order_id, validated, actor=actor)
        if err or order is None:
            title = "Not Found" if status_code == 404 else "Conflict"
            return (
                jsonify(
                    {
                        "error": title,
                        "status": status_code,
                        "detail": err,
                        "path": request.path,
                    }
                ),
                status_code,
            )
        return jsonify(serialize_order(order)), 200

    @app.route("/api/v1/orders/<int:order_id>", methods=["DELETE"])
    @require_jwt(allowed_roles=["admin"])
    def delete_order(order_id: int):
        ok, status_code, err = store.delete_order(order_id)
        if not ok:
            title = "Not Found" if status_code == 404 else "Conflict"
            return (
                jsonify(
                    {
                        "error": title,
                        "status": status_code,
                        "detail": err,
                        "path": request.path,
                    }
                ),
                status_code,
            )
        return "", 204

    # ------------------------------------------------------------------
    # HATEOAS State Transition Endpoints: Pay / Ship / Cancel
    # ------------------------------------------------------------------
    def _handle_transition(order_id: int, action: str):
        body = request.get_json(silent=True) or {}
        note = str(body.get("note", "")).strip()
        actor = g.current_user["sub"]
        order, status_code, err = store.transition_order(order_id, action, actor=actor, note=note)
        if err or order is None:
            title = "Not Found" if status_code == 404 else "Conflict"
            return (
                jsonify(
                    {
                        "error": title,
                        "status": status_code,
                        "detail": err,
                        "path": request.path,
                    }
                ),
                status_code,
            )
        return jsonify(serialize_order(order)), 200

    @app.route("/api/v1/orders/<int:order_id>/pay", methods=["POST"])
    @require_jwt()
    def pay_order(order_id: int):
        return _handle_transition(order_id, "pay")

    @app.route("/api/v1/orders/<int:order_id>/ship", methods=["POST"])
    @require_jwt(allowed_roles=["admin"])
    def ship_order(order_id: int):
        return _handle_transition(order_id, "ship")

    @app.route("/api/v1/orders/<int:order_id>/cancel", methods=["POST"])
    @require_jwt()
    def cancel_order(order_id: int):
        return _handle_transition(order_id, "cancel")

    return app


app = create_app(seed=True)

if __name__ == "__main__":
    print("=" * 72)
    print("  LAB 11: RESTful Order Management & OpenAPI 3.0 Simulator")
    print("  Server running at  : http://127.0.0.1:5011")
    print("  Web Dashboard      : http://127.0.0.1:5011/")
    print("  OpenAPI 3.0 YAML   : http://127.0.0.1:5011/openapi.yaml")
    print("  Swagger UI Docs    : http://127.0.0.1:5011/docs")
    print("=" * 72)
    app.run(host="127.0.0.1", port=5011, debug=False)
