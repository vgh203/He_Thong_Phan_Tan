"""
Pytest verification suite for Lab 12: Distributed File System (NFS/HDFS) Simulator.
"""

import time
import pytest
from client import DFSClient
from datanode import DataNodeServer
from metadata_server import VFSMetadataServer
from protocol import rpc_call


@pytest.fixture
def dfs_cluster():
    dn1 = DataNodeServer("DN1")
    dn2 = DataNodeServer("DN2")
    dn3 = DataNodeServer("DN3")
    p1, p2, p3 = dn1.start(), dn2.start(), dn3.start()
    dn_map = {"DN1": ("127.0.0.1", p1), "DN2": ("127.0.0.1", p2), "DN3": ("127.0.0.1", p3)}
    meta = VFSMetadataServer(datanodes=dn_map, chunk_size=24, replication_factor=2)
    mp = meta.start()
    yield {"meta": meta, "meta_port": mp, "dn1": dn1, "dn2": dn2, "dn3": dn3}
    meta.stop()
    dn1.stop()
    dn2.stop()
    dn3.stop()


def test_01_nfs_opaque_file_handle_and_vfs_lookup(dfs_cluster):
    c1 = DFSClient("C1", "127.0.0.1", dfs_cluster["meta_port"])
    res = c1.create_file("/docs/hello.txt", "Hello Distributed File System!")
    fh = res["fh"]
    assert fh.startswith("FH-")
    assert c1.lookup("/docs/hello.txt") == fh

    with pytest.raises(FileNotFoundError):
        c1.lookup("/docs/nonexistent.txt")


def test_02_hdfs_chunk_slicing_and_2x_replication(dfs_cluster):
    c1 = DFSClient("C1", "127.0.0.1", dfs_cluster["meta_port"])
    payload = "A" * 24 + "B" * 24 + "C" * 10  # 58 bytes -> 3 chunks (24, 24, 10)
    res = c1.create_file("/big/data.bin", payload)
    chunks = res["metadata"]["chunks"]
    assert len(chunks) == 3
    for ch in chunks:
        assert len(ch["replicas"]) == 2
        assert len(set(ch["replicas"])) == 2  # distinct DataNodes


def test_03_close_to_open_and_ttl_cache_invalidation(dfs_cluster):
    mp = dfs_cluster["meta_port"]
    c1 = DFSClient("C1", "127.0.0.1", mp, attr_ttl_seconds=0.5)
    c2 = DFSClient("C2", "127.0.0.1", mp, attr_ttl_seconds=0.5)

    fh = c1.create_file("/shared/config.ini", "mode=v1")["fh"]
    r_cold = c2.read_file(fh)
    assert r_cold["cache_status"] == "CACHE_MISS_LOADED" and r_cold["content"] == "mode=v1"

    # Buffer write locally without closing -> server untouched
    c1.write_local(fh, "mode=v2")
    r_hit = c2.read_file(fh)
    assert r_hit["cache_status"] == "CACHE_HIT" and r_hit["content"] == "mode=v1"

    # Flush via Close-to-Open
    c1.close(fh)
    time.sleep(0.6)  # expire TTL

    r_reload = c2.read_file(fh)
    assert r_reload["cache_status"] == "CACHE_INVALIDATED_RELOAD"
    assert r_reload["content"] == "mode=v2" and r_reload["version"] == 2


def test_04_ttl_revalidation_when_file_unchanged(dfs_cluster):
    mp = dfs_cluster["meta_port"]
    c1 = DFSClient("C1", "127.0.0.1", mp, attr_ttl_seconds=0.3)
    fh = c1.create_file("/static/readme.txt", "immutable content")["fh"]
    time.sleep(0.4)
    r = c1.read_file(fh)
    assert r["cache_status"] == "CACHE_REVALIDATED" and r["content"] == "immutable content"


def test_05_datanode_crash_failover_and_2x_rereplication(dfs_cluster):
    mp = dfs_cluster["meta_port"]
    c1 = DFSClient("C1", "127.0.0.1", mp)
    c3 = DFSClient("C3", "127.0.0.1", mp)
    content = "Chunk0-Data-012345678901" + "Chunk1-Data-ABCDEFGHIJKL" + "Chunk2-Tail"
    fh = c1.create_file("/hdfs/archive.log", content)["fh"]

    # Crash DN1
    dfs_cluster["dn1"].crash()

    # Client 3 reads intact file via failover to DN2/DN3
    res_read = c3.read_file(fh)
    assert res_read["content"] == content

    # Metadata server restores 2x replication across remaining healthy DataNodes
    rec = rpc_call("127.0.0.1", mp, {"op": "RECOVER_UNDER_REPLICATED"})
    assert rec["status"] == "OK"
    assert set(rec["alive_datanodes"]) == {"DN2", "DN3"}
    locs = rpc_call("127.0.0.1", mp, {"op": "GET_BLOCK_LOCATIONS", "fh": fh})
    for ch in locs["chunks"]:
        assert set(ch["replicas"]) == {"DN2", "DN3"}
