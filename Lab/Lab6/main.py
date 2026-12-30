"""
Automated Quorum Voting Validator & Scenario Simulator (Lab 06).
Tests Gifford's overlap rules across Read-Heavy, Balanced Majority, Write-Oriented,
Invalid (Stale Read hazard), and Crash-Tolerance configurations.
"""

import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

from quorum_store import QuorumKVStore, validate_gifford_quorum


def run_lab6_simulation():
    print("=" * 74)
    print("LAB 6: QUORUM-BASED KEY-VALUE STORE (GIFFORD VOTING RULES)")
    print("Rules: (1) NR + NW > N [Read-Write Overlap]  (2) NW > N/2 [Write-Write Overlap]")
    print("=" * 74)

    # ------------------------------------------------------------------
    # 1. Validate Gifford Inequalities Matrix (N = 5)
    # ------------------------------------------------------------------
    print("\n[SECTION 1] GIFFORD QUORUM CONFIGURATION VALIDATION (N = 5)")
    configs = [
        ("Read-Heavy (Fast Reads)", 5, 1, 5),
        ("Balanced Majority", 5, 3, 3),
        ("Write-Conservative", 5, 4, 3),
        ("Invalid (No R/W Overlap)", 5, 2, 2),
        ("Invalid (No W/W Overlap)", 5, 4, 2),
    ]
    for label, n, nr, nw in configs:
        res = validate_gifford_quorum(n, nr, nw)
        status = "PASS" if res.valid else "REJECT"
        print(f"  [{status:<6}] {label:<26} | N={n}, NR={nr}, NW={nw} -> {res.summary}")

    # ------------------------------------------------------------------
    # 2. Read-Heavy Configuration (N=5, NR=1, NW=5)
    # ------------------------------------------------------------------
    print("\n[SECTION 2] READ-HEAVY TEST (N=5, NR=1, NW=5)")
    rh_store = QuorumKVStore(n=5, nr=1, nw=5, enforce_rules=True)
    w_rh = rh_store.write("config:theme", "dark")
    print(f"  [WRITE] key='config:theme' val='dark' -> Ver {w_rh['version']} | Voters: {['R'+str(i) for i in w_rh['voters']]}")
    r_rh = rh_store.read("config:theme", target_ids=[5])
    print(f"  [READ ] Single-replica fast read (R5) -> val='{r_rh['value']}' (Ver {r_rh['version']})")
    assert r_rh["ok"] and r_rh["value"] == "dark" and r_rh["version"] == 1

    # Single node crash breaks write availability when NW = 5, while reads still survive
    rh_store.crash_replica(5)
    w_rh_fail = rh_store.write("config:theme", "light")
    r_rh_ok = rh_store.read("config:theme", target_ids=[1])
    print(f"  [CRASH] R5 down -> Write (NW=5): ok={w_rh_fail['ok']} ({w_rh_fail['error']})")
    print(f"  [CRASH] R5 down -> Read  (NR=1): ok={r_rh_ok['ok']} (val='{r_rh_ok['value']}')")
    assert not w_rh_fail["ok"] and r_rh_ok["ok"]

    # ------------------------------------------------------------------
    # 3. Balanced Majority Quorum (N=5, NR=3, NW=3) + Crash Tolerance
    # ------------------------------------------------------------------
    print("\n[SECTION 3] BALANCED MAJORITY & CRASH-TOLERANCE TEST (N=5, NR=3, NW=3)")
    bal_store = QuorumKVStore(n=5, nr=3, nw=3, enforce_rules=True)
    w1 = bal_store.write("balance:alice", 500, target_ids=[1, 2, 3])
    print(f"  [WRITE] Ver {w1['version']} written to R1, R2, R3 (R4, R5 still Ver 0)")

    # Read from R3, R4, R5 -> overlaps on R3 so highest version (Ver 1 = 500) wins!
    r1 = bal_store.read("balance:alice", target_ids=[3, 4, 5])
    print(f"  [READ ] Quorum [R3, R4, R5] responses: {r1['responses']} -> Resolved val={r1['value']} (Ver {r1['version']})")
    assert r1["ok"] and r1["value"] == 500 and r1["version"] == 1

    # Tolerate 2 simultaneous crashes (R4, R5 down -> 3 alive >= NR, NW)
    bal_store.crash_replica(4)
    bal_store.crash_replica(5)
    w2 = bal_store.write("balance:alice", 850)
    r2 = bal_store.read("balance:alice")
    print(f"  [FAULT] 2 nodes down (R4, R5) -> Write Ver {w2['version']} ok={w2['ok']} | Read val={r2['value']} (Ver {r2['version']})")
    assert w2["ok"] and w2["version"] == 2 and r2["value"] == 850

    # 3rd crash (R3 down -> only 2 alive < 3) must reject to prevent split-brain
    bal_store.crash_replica(3)
    w3 = bal_store.write("balance:alice", 999)
    r3 = bal_store.read("balance:alice")
    print(f"  [FAULT] 3 nodes down (R3, R4, R5) -> Write ok={w3['ok']} | Read ok={r3['ok']} (Safety preserved)")
    assert not w3["ok"] and not r3["ok"]

    # ------------------------------------------------------------------
    # 4. Demonstrating Stale Read Hazard on INVALID Config (N=5, NR=2, NW=2)
    # ------------------------------------------------------------------
    print("\n[SECTION 4] INVALID CONFIG HAZARD DEMO (N=5, NR=2, NW=2 -> NR+NW=4 <= 5)")
    bad_store = QuorumKVStore(n=5, nr=2, nw=2, enforce_rules=False)
    w_bad = bad_store.write("price:item1", 250, target_ids=[1, 2])
    r_bad = bad_store.read("price:item1", target_ids=[4, 5])
    print(f"  [WRITE] Committed Ver {w_bad['version']} (val=250) on R1, R2")
    print(f"  [READ ] Quorum [R4, R5] responses: {r_bad['responses']} -> STALE READ val={r_bad['value']} (Ver {r_bad['version']})")
    assert r_bad["value"] is None and r_bad["version"] == 0

    print("\n" + "=" * 74)
    print(">>> ALL LAB 6 QUORUM VALIDATION & FAULT-TOLERANCE SCENARIOS PASSED! <<<")
    print("=" * 74)


if __name__ == "__main__":
    run_lab6_simulation()
