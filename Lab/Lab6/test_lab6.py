"""
Pytest verification suite for Lab 06: Gifford Quorum-Based Key-Value Store.
"""

import pytest
from quorum_store import QuorumKVStore, validate_gifford_quorum


def test_read_heavy_valid():
    res = validate_gifford_quorum(n=5, nr=1, nw=5)
    assert res.valid and res.rule1_rw_overlap and res.rule2_ww_overlap
    assert res.read_fault_tolerance == 4 and res.write_fault_tolerance == 0


def test_balanced_majority_valid():
    res = validate_gifford_quorum(n=5, nr=3, nw=3)
    assert res.valid and res.read_fault_tolerance == 2 and res.write_fault_tolerance == 2


def test_invalid_configs_rejected():
    r_no_rw = validate_gifford_quorum(n=5, nr=2, nw=2)
    assert not r_no_rw.valid and not r_no_rw.rule1_rw_overlap and not r_no_rw.rule2_ww_overlap

    r_no_ww = validate_gifford_quorum(n=5, nr=4, nw=2)
    assert not r_no_ww.valid and r_no_ww.rule1_rw_overlap and not r_no_ww.rule2_ww_overlap

    with pytest.raises(ValueError):
        QuorumKVStore(n=5, nr=2, nw=2, enforce_rules=True)


def test_highest_version_read_resolution():
    store = QuorumKVStore(n=5, nr=3, nw=3)
    w = store.write("k1", "v1", target_ids=[1, 2, 3])
    assert w["ok"] and w["version"] == 1
    r = store.read("k1", target_ids=[3, 4, 5])
    assert r["ok"] and r["value"] == "v1" and r["version"] == 1


def test_crash_tolerance_boundaries():
    store = QuorumKVStore(n=5, nr=3, nw=3)
    store.crash_replica(4)
    store.crash_replica(5)
    assert store.write("k1", "v1")["ok"]
    assert store.read("k1")["value"] == "v1"

    store.crash_replica(3)
    assert not store.write("k1", "v2")["ok"]
    assert not store.read("k1")["ok"]


def test_invalid_quorum_exposes_stale_read():
    unsafe = QuorumKVStore(n=5, nr=2, nw=2, enforce_rules=False)
    unsafe.write("k1", "fresh", target_ids=[1, 2])
    r = unsafe.read("k1", target_ids=[4, 5])
    assert r["value"] is None and r["version"] == 0
