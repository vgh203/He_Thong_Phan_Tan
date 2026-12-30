"""
JWT Authentication & RBAC Utilities for Lab 11:
RESTful Order Management & OpenAPI 3.0 Simulator.
"""

from datetime import datetime, timedelta, timezone
from functools import wraps
from typing import Any, Dict, List, Optional, Tuple
import jwt
from flask import g, jsonify, request

JWT_SECRET_KEY = "INT1405-PTITHCM-N23DCCN163-ORDER-REST-SECRET-2026"
JWT_ALGORITHM = "HS256"
JWT_EXPIRATION_MINUTES = 60

# Pre-configured demo users for JWT issuance
DEMO_USERS: Dict[str, Dict[str, str]] = {
    "admin": {"password": "admin123", "role": "admin", "full_name": "Vo Gia Huy (Admin)"},
    "customer": {"password": "user123", "role": "customer", "full_name": "Alice Nguyen (Customer)"},
}


def generate_jwt_token(username: str, role: str, expires_in_seconds: Optional[int] = None) -> str:
    """Generate a signed HS256 JWT token containing subject, role, issued-at, and expiry."""
    now = datetime.now(timezone.utc)
    delta = (
        timedelta(seconds=expires_in_seconds)
        if expires_in_seconds is not None
        else timedelta(minutes=JWT_EXPIRATION_MINUTES)
    )
    payload = {
        "sub": username,
        "role": role,
        "iss": "int1405-order-api",
        "iat": int(now.timestamp()),
        "exp": int((now + delta).timestamp()),
    }
    return jwt.encode(payload, JWT_SECRET_KEY, algorithm=JWT_ALGORITHM)


def verify_jwt_token(token: str) -> Tuple[Optional[Dict[str, Any]], Optional[str]]:
    """Verify JWT signature and expiration. Returns (payload, error_message)."""
    try:
        payload = jwt.decode(token, JWT_SECRET_KEY, algorithms=[JWT_ALGORITHM])
        return payload, None
    except jwt.ExpiredSignatureError:
        return None, "JWT token has expired. Please request a new token via POST /api/v1/auth/token."
    except jwt.InvalidTokenError as exc:
        return None, f"Invalid JWT token: {exc}"


def require_jwt(allowed_roles: Optional[List[str]] = None):
    """Flask route decorator enforcing Bearer JWT authentication and optional RBAC roles."""

    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            auth_header = request.headers.get("Authorization", "")
            if not auth_header.startswith("Bearer "):
                return (
                    jsonify(
                        {
                            "error": "Unauthorized",
                            "status": 401,
                            "detail": "Missing or malformed Authorization header. Expected 'Bearer <token>'.",
                            "path": request.path,
                        }
                    ),
                    401,
                    {"WWW-Authenticate": 'Bearer realm="INT1405-Order-API"'},
                )

            token = auth_header.split(" ", 1)[1].strip()
            payload, error = verify_jwt_token(token)
            if error or payload is None:
                return (
                    jsonify(
                        {
                            "error": "Unauthorized",
                            "status": 401,
                            "detail": error,
                            "path": request.path,
                        }
                    ),
                    401,
                    {"WWW-Authenticate": 'Bearer error="invalid_token"'},
                )

            if allowed_roles and payload.get("role") not in allowed_roles:
                return (
                    jsonify(
                        {
                            "error": "Forbidden",
                            "status": 403,
                            "detail": (
                                f"Role '{payload.get('role')}' is not authorized for this action. "
                                f"Required role(s): {', '.join(allowed_roles)}."
                            ),
                            "path": request.path,
                        }
                    ),
                    403,
                )

            g.current_user = payload
            return fn(*args, **kwargs)

        return wrapper

    return decorator
