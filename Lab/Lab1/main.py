"""
Automated Latency-Hiding Benchmark for Lab 01:
Client-Server Form-Validation Split Layout.

Starts the real Flask backend (which simulates a 1000ms WAN round-trip delay)
and compares:
  1. Server-side only validation on invalid input (synchronous WAN RTT ~1000ms).
  2. Client-side split validation rejecting invalid input locally (< 5ms, 0 WAN RTT).
  3. Valid payload submitted through the server authoritative check (1 WAN RTT).
"""

import logging
import sys
import threading
import time
import requests
from werkzeug.serving import make_server

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

from app import app

HOST = "127.0.0.1"
PORT = 5051
BASE_URL = f"http://{HOST}:{PORT}"


def client_side_validate(username: str, email: str, password: str):
    """Mirrors the JavaScript client-side validation rules in templates/index.html."""
    errors = []
    if len(username) < 5:
        errors.append("Username must be at least 5 characters long.")
    if "@" not in email or "." not in email:
        errors.append("Invalid email address format.")
    if len(password) < 8:
        errors.append("Password must be at least 8 characters long.")
    return errors


def run_lab1_benchmark():
    logging.getLogger("werkzeug").setLevel(logging.ERROR)
    server = make_server(HOST, PORT, app)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    time.sleep(0.25)

    invalid_payload = {"username": "huy", "email": "invalid-email", "password": "123"}
    valid_payload = {
        "username": "vogiahuy",
        "email": "n23dccn163@student.ptithcm.edu.vn",
        "password": "StrongPassword123",
    }

    try:
        print("=" * 74)
        print("LAB 1: CLIENT-SERVER FORM-VALIDATION SPLIT & LATENCY HIDING BENCHMARK")
        print("Reference: Lecture 01 - Fallacy #2 (Latency is zero) | Flask + JS Split")
        print("=" * 74)

        # Case 1: Invalid input sent directly to server (No Latency Hiding)
        print("\n[CASE 1] SERVER-SIDE VALIDATION ONLY (Invalid Form Input -> WAN RTT)")
        t0 = time.perf_counter()
        r1 = requests.post(f"{BASE_URL}/register", json=invalid_payload, timeout=5)
        ms_server_invalid = (time.perf_counter() - t0) * 1000.0
        body1 = r1.json()
        print(f"  Payload : {invalid_payload}")
        print(f"  HTTP    : {r1.status_code} | success={body1['success']} | errors={len(body1['errors'])}")
        print(f"  Elapsed : {ms_server_invalid:.2f} ms (blocked by 1000ms simulated WAN RTT)")
        assert not body1["success"] and len(body1["errors"]) == 3

        # Case 2: Client-side validation rejects invalid input before network call
        print("\n[CASE 2] CLIENT-SIDE SPLIT VALIDATION (Invalid Form Input -> Local Reject)")
        t1 = time.perf_counter()
        local_errors = client_side_validate(
            invalid_payload["username"], invalid_payload["email"], invalid_payload["password"]
        )
        ms_client_invalid = (time.perf_counter() - t1) * 1000.0
        print(f"  Payload : {invalid_payload}")
        print(f"  Result  : Blocked locally before HTTP POST | errors={len(local_errors)}")
        print(f"  Elapsed : {ms_client_invalid:.4f} ms (0 WAN RTTs)")
        assert len(local_errors) == 3

        # Case 3: Valid input passes client validation, then executes authoritative server check
        print("\n[CASE 3] AUTHORITATIVE SERVER SUBMISSION (Valid Form Input -> 1 WAN RTT)")
        t2 = time.perf_counter()
        local_ok = client_side_validate(
            valid_payload["username"], valid_payload["email"], valid_payload["password"]
        )
        assert len(local_ok) == 0
        r3 = requests.post(f"{BASE_URL}/register", json=valid_payload, timeout=5)
        ms_valid = (time.perf_counter() - t2) * 1000.0
        body3 = r3.json()
        print(f"  Payload : username='{valid_payload['username']}', email='{valid_payload['email']}'")
        print(f"  HTTP    : {r3.status_code} | success={body3['success']} | message='{body3['message']}'")
        print(f"  Elapsed : {ms_valid:.2f} ms (authoritative backend check preserved)")
        assert body3["success"]

        speedup = ms_server_invalid / max(ms_client_invalid, 0.001)
        print("\n" + "=" * 74)
        print("LATENCY COMPARISON SUMMARY:")
        print(f"  Server-side invalid feedback : {ms_server_invalid:8.2f} ms  (1 synchronous WAN RTT)")
        print(f"  Client-side invalid feedback : {ms_client_invalid:8.4f} ms  (0 network RTTs)")
        print(f"  Latency reduction factor     : > {speedup:,.0f}x faster feedback on user typos")
        print("=" * 74)
        print(">>> ALL LAB 1 LATENCY-HIDING BENCHMARK CHECKS PASSED! <<<")
    finally:
        server.shutdown()


if __name__ == "__main__":
    run_lab1_benchmark()
