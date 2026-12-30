"""
Automated End-to-End Verification Script for Lab 02:
Communication & Naming Lab (TCP RPC Stub, Chord Flat Naming & DNS Hierarchical Resolution).

Demonstrates:
1. TCP JSON RPC Marshaling Stub & Chord DHT Flat Name Resolution (3 live socket nodes).
   - Node registration, O(log N) lookup, direct RPC messaging, and transparent re-resolution after IP/port change.
2. Hierarchical DNS Zone Configuration & Iterative Resolution Trace (Root -> .vn TLD -> ptithcm.edu.vn Authoritative)
   supporting NS, CNAME, and A resource records.
"""

import logging
import sys
import time

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

from chord.network import send_rpc
from chord.node import ChordNode
from chord.utils import hash_key


# ------------------------------------------------------------------
# Part 2 Helper: Hierarchical DNS Zone Tables (NS, CNAME, A)
# ------------------------------------------------------------------
DNS_ZONES = {
    "root": {
        "zone": ".",
        "records": [
            {"name": "vn.", "type": "NS", "value": "ns1.vn-tld.net"},
            {"name": "edu.vn.", "type": "NS", "value": "ns1.vn-tld.net"},
        ],
    },
    "ns1.vn-tld.net": {
        "zone": "vn.",
        "records": [
            {"name": "ptithcm.edu.vn.", "type": "NS", "value": "ns1.ptithcm.edu.vn"},
            {"name": "ns1.ptithcm.edu.vn.", "type": "A", "value": "203.162.4.190"},
        ],
    },
    "ns1.ptithcm.edu.vn": {
        "zone": "ptithcm.edu.vn.",
        "records": [
            {"name": "portal.ptithcm.edu.vn.", "type": "CNAME", "value": "web-01.ptithcm.edu.vn."},
            {"name": "web-01.ptithcm.edu.vn.", "type": "A", "value": "14.225.254.101"},
            {"name": "lms.ptithcm.edu.vn.", "type": "A", "value": "14.225.254.108"},
        ],
    },
}


def iterative_dns_resolve(qname: str, qtype: str = "A"):
    """Perform iterative DNS resolution starting from Root -> TLD -> Authoritative Zone."""
    if not qname.endswith("."):
        qname = qname + "."

    print(f"  [RESOLVER] Iterative Query: {qname} IN {qtype}")
    current_server = "root"
    target = qname

    for hop in range(1, 8):
        zone_info = DNS_ZONES[current_server]
        records = zone_info["records"]

        # Exact A match
        for rec in records:
            if rec["name"] == target and rec["type"] == qtype:
                print(
                    f"    Hop {hop} [{current_server}] -> ANSWER: "
                    f"{rec['name']} IN {rec['type']} {rec['value']}"
                )
                return rec["value"]

        # CNAME alias follow
        cname = next((r for r in records if r["name"] == target and r["type"] == "CNAME"), None)
        if cname:
            print(
                f"    Hop {hop} [{current_server}] -> CNAME ALIAS: "
                f"{cname['name']} -> {cname['value']}"
            )
            target = cname["value"]
            continue

        # NS delegation referral (longest matching suffix)
        ns_matches = [r for r in records if r["type"] == "NS" and target.endswith(r["name"])]
        if ns_matches:
            best_ns = max(ns_matches, key=lambda r: len(r["name"]))
            print(
                f"    Hop {hop} [{current_server}] -> REFERRAL ({best_ns['name']} IN NS {best_ns['value']})"
            )
            current_server = best_ns["value"]
            continue

        raise LookupError(f"NXDOMAIN: {target}")

    raise LookupError(f"Resolution loop limit exceeded for {qname}")


def run_lab2_demo():
    logging.getLogger("chord").setLevel(logging.WARNING)
    print("=" * 76)
    print("LAB 2: COMMUNICATION & NAMING LAB (TCP RPC STUB, CHORD DHT & DNS ZONES)")
    print("Reference: Lecture 02 - RPC Marshaling, Flat Naming (Chord) & Hierarchical DNS")
    print("=" * 76)

    # ------------------------------------------------------------------
    # PART 1: End-to-End TCP RPC Stub & Chord DHT Name Resolution
    # ------------------------------------------------------------------
    print("\n[PART 1] END-TO-END TCP JSON RPC STUB & CHORD DHT NAME RESOLUTION")
    alice = ChordNode("127.0.0.1", 5201, name="alice")
    bob = ChordNode("127.0.0.1", 5202, name="bob")
    carol = ChordNode("127.0.0.1", 5203, name="carol")
    bob_moved = None

    try:
        alice.start()
        bob.start(bootstrap_ip="127.0.0.1", bootstrap_port=5201)
        carol.start(bootstrap_ip="127.0.0.1", bootstrap_port=5201)
        # Trigger immediate stabilization rounds so ring pointers & finger tables converge quickly
        for _ in range(4):
            for n in (alice, bob, carol):
                n.stabilize()
            time.sleep(0.1)
        for n in (alice, bob, carol):
            for idx in range(6):
                n.fix_fingers()

        print(f"  [RING] Started 3 TCP RPC Nodes:")
        for n in (alice, bob, carol):
            succ = f"{n.successor.name}(id={n.successor.id})" if n.successor else "None"
            print(f"         - {n.name:<5} | addr={n.ip}:{n.port} | ring_id={n.id:<3} | succ={succ}")

        # 1. Chord DHT STORE via TCP RPC: route each key to its responsible successor node
        for n in (alice, bob, carol):
            key = f"node:{n.name}"
            key_id = hash_key(key)
            resp_node = alice.find_successor(key_id)
            alice.store(key, n.info.to_dict())
            print(
                f"  [RPC STORE ] key='{key}' (id={key_id:<2}) -> routed to {resp_node.name}(id={resp_node.id}) [OK]"
            )

        # 2. Chord DHT LOOKUP from carol(:5203) -> O(log N) RPC lookup to resolve 'bob'
        val = carol.lookup("node:bob")
        assert val and val["port"] == 5202, f"LOOKUP failed: {val}"
        print(f"  [RPC LOOKUP] carol -> lookup('node:bob') -> resolved {val['ip']}:{val['port']} (id={val['id']})")

        # 3. Direct TCP RPC MESSAGE delivery using resolved address
        msg_resp = send_rpc(
            val["ip"], val["port"], {"type": "MESSAGE", "from": "carol", "content": "Hello via Chord RPC!"}
        )
        assert msg_resp.get("status") == "ok"
        print(f"  [RPC MSG   ] carol -> bob({val['ip']}:{val['port']}): delivered [status={msg_resp['status']}]")

        # 4. Mobility / Address Change Test: Bob relocates to port 5204 and re-registers
        bob_moved = ChordNode("127.0.0.1", 5204, name="bob")
        bob_moved.start(bootstrap_ip="127.0.0.1", bootstrap_port=5201)
        for _ in range(3):
            for n in (alice, bob, carol, bob_moved):
                n.stabilize()
            time.sleep(0.08)
        bob_moved.register()
        val2 = carol.lookup("node:bob")
        assert val2 and val2["port"] == 5204, f"Mobility LOOKUP failed: {val2}"
        msg_resp2 = send_rpc(val2["ip"], val2["port"], {"type": "MESSAGE", "from": "carol", "content": "Found at new port!"})
        assert msg_resp2.get("status") == "ok"
        print(f"  [MOBILITY  ] 'bob' moved 5202 -> 5204 | Re-resolved {val2['ip']}:{val2['port']} | RPC MSG [OK]")
    finally:
        for n in (bob_moved, carol, bob, alice):
            if n is not None:
                n.stop()

    # ------------------------------------------------------------------
    # PART 2: Hierarchical DNS Zone Records & Iterative Resolution Trace
    # ------------------------------------------------------------------
    print("\n[PART 2] HIERARCHICAL DNS ZONE CONFIGURATION & ITERATIVE RESOLUTION TRACE")
    ip_portal = iterative_dns_resolve("portal.ptithcm.edu.vn", "A")
    assert ip_portal == "14.225.254.101"

    ip_lms = iterative_dns_resolve("lms.ptithcm.edu.vn", "A")
    assert ip_lms == "14.225.254.108"

    print("\n" + "=" * 76)
    print(">>> ALL LAB 2 RPC STUB, CHORD DHT & DNS NAMING CHECKS PASSED! <<<")
    print("=" * 76)


if __name__ == "__main__":
    run_lab2_demo()
