"""
End-to-End Socket Simulation for Lab 12:
Distributed File System (NFS/HDFS) Simulator.

Demonstrates across real TCP sockets (1 Metadata Server, 3 DataNodes, 3 Clients):
1. NFS Opaque File Handle generation & VFS path lookup table.
2. Close-to-Open client caching + TTL mtime attribute validation & cache invalidation.
3. HDFS 2x chunk slicing across DataNodes + DataNode crash failover & re-replication recovery.
"""

import sys
import time

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

from client import DFSClient
from datanode import DataNodeServer
from metadata_server import VFSMetadataServer
from protocol import rpc_call


def run_lab12_simulation():
    print("=" * 78)
    print("LAB 12: DISTRIBUTED FILE SYSTEM (NFS / HDFS) SIMULATOR")
    print("Architecture: 1 VFS/Metadata Server + 3 HDFS DataNodes (2x chunks) + 3 Clients")
    print("=" * 78)

    # 1. Start 3 DataNode TCP Servers
    dn1 = DataNodeServer("DN1")
    dn2 = DataNodeServer("DN2")
    dn3 = DataNodeServer("DN3")
    p1, p2, p3 = dn1.start(), dn2.start(), dn3.start()
    dn_map = {"DN1": ("127.0.0.1", p1), "DN2": ("127.0.0.1", p2), "DN3": ("127.0.0.1", p3)}

    # 2. Start VFS / Metadata TCP Server (chunk_size=32B, 2x replication)
    meta_srv = VFSMetadataServer(datanodes=dn_map, chunk_size=32, replication_factor=2)
    meta_port = meta_srv.start()
    print(f"[SETUP] DataNodes listening on TCP ports: DN1={p1}, DN2={p2}, DN3={p3}")
    print(f"[SETUP] VFS/Metadata Server listening on 127.0.0.1:{meta_port} (chunk_size=32B, 2x replication)")

    # 3. Create 3 Clients with 1.2s attribute cache TTL
    c1 = DFSClient("Client_1", "127.0.0.1", meta_port, attr_ttl_seconds=1.2)
    c2 = DFSClient("Client_2", "127.0.0.1", meta_port, attr_ttl_seconds=1.2)
    c3 = DFSClient("Client_3", "127.0.0.1", meta_port, attr_ttl_seconds=1.2)

    try:
        # ------------------------------------------------------------------
        # PHASE 1: NFS File Handle Creation, VFS Lookup & HDFS 2x Chunking
        # ------------------------------------------------------------------
        print("\n" + "=" * 78)
        print("[PHASE 1] NFS OPAQUE FILE HANDLE, VFS LOOKUP & HDFS 2x CHUNK SLICING")
        print("=" * 78)
        initial_text = (
            "INT1405 Distributed File System Lab 12: "
            "Combining NFS opaque file handles with HDFS 2x chunk replication."
        )
        res_create = c1.create_file("/data/report.txt", initial_text)
        fh = res_create["fh"]
        chunks = res_create["metadata"]["chunks"]
        print(f"[Client_1] RPC CREATE '/data/report.txt' -> Opaque Handle: {fh}")
        print(f"[META_SRV] Sliced {len(initial_text)} bytes into {len(chunks)} chunks (2x replicated):")
        for ch in chunks:
            print(f"           - {ch['chunk_id']} ({ch['size']}B) -> Replicas: {ch['replicas']}")

        looked_up_fh = c2.lookup("/data/report.txt")
        assert looked_up_fh == fh
        print(f"[Client_2] RPC LOOKUP '/data/report.txt' -> Resolved Handle: {looked_up_fh}")

        r_c2_cold = c2.read_file(looked_up_fh)
        print(f"[Client_2] First Read -> {r_c2_cold['cache_status']} | Ver {r_c2_cold['version']} | Len={len(r_c2_cold['content'])}B")
        assert r_c2_cold["content"] == initial_text and r_c2_cold["cache_status"] == "CACHE_MISS_LOADED"

        # ------------------------------------------------------------------
        # PHASE 2: Close-to-Open Caching & TTL mtime Attribute Validation
        # ------------------------------------------------------------------
        print("\n" + "=" * 78)
        print("[PHASE 2] CLOSE-TO-OPEN SEMANTICS & TTL ATTRIBUTE CACHE VALIDATION")
        print("=" * 78)
        updated_text = (
            "INT1405 Lab 12 UPDATED v2: Client_1 flushed new payload on CLOSE(); "
            "Client_2 detects mtime change after TTL expiration."
        )
        c1.write_local(fh, updated_text)
        print("[Client_1] Buffered local write (not closed yet) -> Server still serves Ver 1")

        # Client_2 reads within TTL -> CACHE_HIT (fast local read)
        r_c2_hit = c2.read_file(looked_up_fh)
        print(f"[Client_2] Read within TTL (1.2s) -> {r_c2_hit['cache_status']} | Ver {r_c2_hit['version']}")
        assert r_c2_hit["cache_status"] == "CACHE_HIT" and r_c2_hit["version"] == 1

        # Client_1 calls close() -> Close-to-Open flush commits Ver 2 & updates mtime
        res_close = c1.close(fh)
        v2_meta = res_close["metadata"]
        print(f"[Client_1] RPC CLOSE('{fh}') -> Flushed Ver {v2_meta['version']} (mtime={v2_meta['mtime']}, {len(v2_meta['chunks'])} chunks)")

        # Wait for Client_2 TTL to expire -> GETATTR detects new mtime -> invalidate & reload
        print("[SYSTEM  ] Waiting 1.3s for Client_2 attribute cache TTL to expire...")
        time.sleep(1.3)
        r_c2_reloaded = c2.read_file(looked_up_fh)
        print(f"[Client_2] TTL Expired -> RPC GETATTR mtime mismatch -> {r_c2_reloaded['cache_status']} (Ver {r_c2_reloaded['version']})")
        assert r_c2_reloaded["cache_status"] == "CACHE_INVALIDATED_RELOAD"
        assert r_c2_reloaded["content"] == updated_text and r_c2_reloaded["version"] == 2

        # ------------------------------------------------------------------
        # PHASE 3: HDFS DataNode Crash, Failover Read & 2x Re-Replication
        # ------------------------------------------------------------------
        print("\n" + "=" * 78)
        print("[PHASE 3] HDFS DATANODE FAILURE, CLIENT FAILOVER & 2x RE-REPLICATION")
        print("=" * 78)
        print("[SYSTEM  ] Fault Injection: Crashing DataNode DN1!")
        dn1.crash()

        # Client_3 looks up & reads file -> automatically fails over to surviving replicas on DN2/DN3
        fh_c3 = c3.lookup("/data/report.txt")
        r_c3 = c3.read_file(fh_c3)
        print(f"[Client_3] Read after DN1 crash -> Ver {r_c3['version']} | Len={len(r_c3['content'])}B | Match={r_c3['content'] == updated_text}")
        for tr in r_c3["chunk_trace"]:
            print(f"           - {tr}")
        assert r_c3["content"] == updated_text

        # Trigger NameNode/Metadata Server automatic 2x re-replication onto healthy DataNodes (DN2, DN3)
        rec = rpc_call("127.0.0.1", meta_port, {"op": "RECOVER_UNDER_REPLICATED"})
        print(f"[META_SRV] Alive DataNodes: {rec['alive_datanodes']} | Re-replicated {len(rec['recovered'])} under-replicated chunks:")
        for entry in rec["recovered"]:
            print(
                f"           - {entry['chunk_id']}: lost {entry['lost_node']} -> copied {entry['source_node']} -> {entry['new_replica']} | Active: {entry['replicas']}"
            )
            assert len(entry["replicas"]) == 2 and "DN1" not in entry["replicas"]

        print("\n" + "=" * 78)
        print(">>> ALL LAB 12 NFS/HDFS SCENARIOS PASSED (HANDLES + TTL + 2x RECOVERY)! <<<")
        print("=" * 78)
    finally:
        meta_srv.stop()
        dn1.stop()
        dn2.stop()
        dn3.stop()


if __name__ == "__main__":
    run_lab12_simulation()
