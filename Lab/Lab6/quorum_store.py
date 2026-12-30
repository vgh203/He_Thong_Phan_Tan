"""
Gifford's Quorum-Based Key-Value Store & Voting Rules Validator (Lab 06).

Validates Gifford's two overlap inequalities across N replicas:
  - Rule 1 (Read-Write Overlap) : NR + NW > N
  - Rule 2 (Write-Write Overlap): NW > N / 2
and simulates read/write quorums, stale-read hazards on invalid configs,
and replica crash-tolerance limits.
"""

from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Tuple


@dataclass
class QuorumValidationResult:
    n: int
    nr: int
    nw: int
    rule1_rw_overlap: bool
    rule2_ww_overlap: bool
    valid: bool
    read_fault_tolerance: int
    write_fault_tolerance: int
    summary: str


def validate_gifford_quorum(n: int, nr: int, nw: int) -> QuorumValidationResult:
    """Evaluate Gifford's voting rules for cluster size N, read quorum NR, write quorum NW."""
    if n <= 0 or nr <= 0 or nw <= 0 or nr > n or nw > n:
        return QuorumValidationResult(
            n=n,
            nr=nr,
            nw=nw,
            rule1_rw_overlap=False,
            rule2_ww_overlap=False,
            valid=False,
            read_fault_tolerance=0,
            write_fault_tolerance=0,
            summary=f"Invalid bounds: require 1 <= NR, NW <= N (got N={n}, NR={nr}, NW={nw})",
        )

    rule1 = (nr + nw) > n
    rule2 = nw > (n / 2)
    valid = rule1 and rule2
    r_tol = n - nr
    w_tol = n - nw

    reasons = []
    if not rule1:
        reasons.append(f"Rule 1 FAILED (NR+NW={nr + nw} <= {n}: risk of stale reads)")
    if not rule2:
        reasons.append(f"Rule 2 FAILED (NW={nw} <= {n / 2:.1f}: risk of write-write split-brain)")
    summary = (
        f"VALID (NR+NW={nr + nw}>{n}, NW={nw}>{n / 2:.1f}; tolerates {r_tol} read / {w_tol} write crashes)"
        if valid
        else "INVALID: " + "; ".join(reasons)
    )
    return QuorumValidationResult(
        n=n,
        nr=nr,
        nw=nw,
        rule1_rw_overlap=rule1,
        rule2_ww_overlap=rule2,
        valid=valid,
        read_fault_tolerance=r_tol,
        write_fault_tolerance=w_tol,
        summary=summary,
    )


class ReplicaNode:
    """In-memory versioned key-value replica participating in quorum voting."""

    def __init__(self, replica_id: int):
        self.replica_id = replica_id
        self.alive = True
        self.store: Dict[str, Tuple[Any, int]] = {}  # key -> (value, version)

    def get_version(self, key: str) -> int:
        if not self.alive:
            raise ConnectionError(f"R{self.replica_id} is down")
        return self.store[key][1] if key in self.store else 0

    def read(self, key: str) -> Tuple[Optional[Any], int]:
        if not self.alive:
            raise ConnectionError(f"R{self.replica_id} is down")
        return self.store.get(key, (None, 0))

    def write(self, key: str, value: Any, version: int) -> bool:
        if not self.alive:
            raise ConnectionError(f"R{self.replica_id} is down")
        cur_ver = self.store[key][1] if key in self.store else 0
        if version >= cur_ver:
            self.store[key] = (value, version)
        return True


class QuorumKVStore:
    """Simulated N-replica key-value cluster governed by Gifford quorum thresholds."""

    def __init__(self, n: int = 5, nr: int = 3, nw: int = 3, enforce_rules: bool = True):
        self.n = n
        self.nr = nr
        self.nw = nw
        self.validation = validate_gifford_quorum(n, nr, nw)
        if enforce_rules and not self.validation.valid:
            raise ValueError(self.validation.summary)
        self.replicas: List[ReplicaNode] = [ReplicaNode(i) for i in range(1, n + 1)]

    def crash_replica(self, replica_id: int) -> None:
        self.replicas[replica_id - 1].alive = False

    def recover_replica(self, replica_id: int) -> None:
        self.replicas[replica_id - 1].alive = True

    def _alive_replicas(self, reverse_order: bool = False) -> List[ReplicaNode]:
        pool = [r for r in self.replicas if r.alive]
        return list(reversed(pool)) if reverse_order else pool

    def write(self, key: str, value: Any, target_ids: Optional[List[int]] = None) -> Dict[str, Any]:
        if target_ids is not None:
            candidates = [self.replicas[i - 1] for i in target_ids if self.replicas[i - 1].alive]
        else:
            candidates = self._alive_replicas()

        if len(candidates) < self.nw:
            return {
                "ok": False,
                "error": f"Write quorum unavailable ({len(candidates)}/{self.nw} alive replicas)",
                "voters": [r.replica_id for r in candidates],
            }

        quorum = candidates[: self.nw]
        max_ver = max(r.get_version(key) for r in quorum)
        new_ver = max_ver + 1
        for r in quorum:
            r.write(key, value, new_ver)

        return {
            "ok": True,
            "key": key,
            "value": value,
            "version": new_ver,
            "voters": [r.replica_id for r in quorum],
        }

    def read(
        self,
        key: str,
        reverse_order: bool = False,
        target_ids: Optional[List[int]] = None,
    ) -> Dict[str, Any]:
        if target_ids is not None:
            candidates = [self.replicas[i - 1] for i in target_ids if self.replicas[i - 1].alive]
        else:
            candidates = self._alive_replicas(reverse_order=reverse_order)

        if len(candidates) < self.nr:
            return {
                "ok": False,
                "error": f"Read quorum unavailable ({len(candidates)}/{self.nr} alive replicas)",
                "voters": [r.replica_id for r in candidates],
            }

        quorum = candidates[: self.nr]
        responses = []
        best_val: Optional[Any] = None
        best_ver = -1
        for r in quorum:
            val, ver = r.read(key)
            responses.append((r.replica_id, val, ver))
            if ver > best_ver:
                best_ver = ver
                best_val = val

        return {
            "ok": True,
            "key": key,
            "value": best_val,
            "version": best_ver,
            "responses": responses,
        }
