"""
Socket-Based VFS / Metadata Server (NameNode + NFS RPC Server) for Lab 12:
Distributed File System (NFS/HDFS) Simulator.

Responsibilities:
1. NFS VFS Path Lookup Table & Opaque File Handle generation (volume + inode + generation).
2. File Attribute Management (mtime, version, size) supporting Close-to-Open TTL caching.
3. HDFS Chunk Slicing & 2x Chunk Replication across DataNodes, plus replica failover & re-replication.
"""

import hashlib
import socket
import threading
import time
from typing import Any, Dict, List, Optional, Tuple
from protocol import recv_frame, rpc_call, send_frame


class VFSMetadataServer:
    def __init__(
        self,
        datanodes: Dict[str, Tuple[str, int]],
        host: str = "127.0.0.1",
        port: int = 0,
        chunk_size: int = 32,
        replication_factor: int = 2,
    ):
        self.host = host
        self.port = port
        self.datanodes = dict(datanodes)  # node_id -> (host, port)
        self.chunk_size = chunk_size
        self.replication_factor = replication_factor

        self._lock = threading.Lock()
        self._next_inode = 1001
        self._next_chunk_seq = 1
        self._rr_cursor = 0

        # VFS tables: path -> opaque_fh, and opaque_fh -> metadata record
        self.path_to_fh: Dict[str, str] = {}
        self.files: Dict[str, Dict[str, Any]] = {}

        self.running = False
        self._sock: Optional[socket.socket] = None
        self._thread: Optional[threading.Thread] = None

    def start(self) -> int:
        self._sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self._sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self._sock.bind((self.host, self.port))
        self.port = self._sock.getsockname()[1]
        self._sock.listen(32)
        self._sock.settimeout(0.3)
        self.running = True
        self._thread = threading.Thread(target=self._serve, daemon=True)
        self._thread.start()
        return self.port

    def stop(self) -> None:
        self.running = False
        if self._sock:
            try:
                self._sock.close()
            except OSError:
                pass

    def _generate_opaque_fh(self, inode: int, path: str, generation: int = 1) -> str:
        """Create an opaque NFS-style file handle encoding volume, inode, and generation."""
        digest = hashlib.sha256(f"VOL01:{inode}:{generation}:{path}".encode("utf-8")).hexdigest()[:12]
        return f"FH-{inode}-{generation}-{digest}"

    def _healthy_datanodes(self) -> List[str]:
        alive = []
        for nid, (h, p) in self.datanodes.items():
            try:
                r = rpc_call(h, p, {"op": "PING"}, timeout=0.6)
                if r.get("status") == "OK":
                    alive.append(nid)
            except Exception:
                pass
        return alive

    def _pick_datanodes(self, count: int) -> List[str]:
        alive = self._healthy_datanodes()
        if len(alive) < count:
            raise RuntimeError(f"Insufficient healthy DataNodes: need {count}, have {len(alive)}")
        chosen = []
        for _ in range(count):
            chosen.append(alive[self._rr_cursor % len(alive)])
            self._rr_cursor += 1
        return chosen

    def _store_hdfs_chunks(self, fh: str, content: str) -> List[Dict[str, Any]]:
        """Slice content into fixed-size chunks and replicate each chunk 2x across DataNodes."""
        slices = [content[i : i + self.chunk_size] for i in range(0, len(content), self.chunk_size)]
        if not slices:
            slices = [""]

        chunk_entries = []
        for idx, piece in enumerate(slices):
            cid = f"BLK_{self._next_chunk_seq:04d}"
            self._next_chunk_seq += 1
            targets = self._pick_datanodes(self.replication_factor)
            placed = []
            for nid in targets:
                dh, dp = self.datanodes[nid]
                resp = rpc_call(dh, dp, {"op": "PUT_CHUNK", "chunk_id": cid, "data": piece})
                if resp.get("status") == "OK":
                    placed.append(nid)
            if len(placed) < self.replication_factor:
                raise RuntimeError(f"Failed to achieve {self.replication_factor}x replication for {cid}")
            chunk_entries.append({"chunk_id": cid, "index": idx, "size": len(piece), "replicas": placed})
        return chunk_entries

    def _serve(self) -> None:
        assert self._sock is not None
        while self.running:
            try:
                conn, _ = self._sock.accept()
            except socket.timeout:
                continue
            except OSError:
                break
            threading.Thread(target=self._handle_conn, args=(conn,), daemon=True).start()

    def _handle_conn(self, conn: socket.socket) -> None:
        try:
            conn.settimeout(3.0)
            req = recv_frame(conn)
            resp = self._dispatch(req)
            send_frame(conn, resp)
        except Exception as exc:
            try:
                send_frame(conn, {"status": "ERROR", "error": str(exc)})
            except Exception:
                pass
        finally:
            conn.close()

    def _dispatch(self, req: Dict[str, Any]) -> Dict[str, Any]:
        op = req.get("op")
        if op == "CREATE":
            return self._rpc_create(req)
        if op == "LOOKUP":
            return self._rpc_lookup(req)
        if op == "GETATTR":
            return self._rpc_getattr(req)
        if op == "WRITE_CLOSE":
            return self._rpc_write_close(req)
        if op == "GET_BLOCK_LOCATIONS":
            return self._rpc_get_block_locations(req)
        if op == "RECOVER_UNDER_REPLICATED":
            return self._rpc_recover_under_replicated(req)
        return {"status": "ERROR", "error": f"Unknown VFS RPC op: {op}"}

    def _rpc_create(self, req: Dict[str, Any]) -> Dict[str, Any]:
        path = req["path"]
        content = req.get("content", "")
        client_id = req.get("client_id", "unknown")

        with self._lock:
            if path in self.path_to_fh:
                return {"status": "ERROR", "error": f"Path already exists: {path}"}
            inode = self._next_inode
            self._next_inode += 1
            fh = self._generate_opaque_fh(inode, path, generation=1)
            chunks = self._store_hdfs_chunks(fh, content)
            mtime = round(time.time(), 4)
            meta = {
                "path": path,
                "inode": inode,
                "fh": fh,
                "version": 1,
                "mtime": mtime,
                "size": len(content),
                "chunks": chunks,
                "last_writer": client_id,
            }
            self.path_to_fh[path] = fh
            self.files[fh] = meta
            return {"status": "OK", "fh": fh, "metadata": meta}

    def _rpc_lookup(self, req: Dict[str, Any]) -> Dict[str, Any]:
        path = req["path"]
        with self._lock:
            fh = self.path_to_fh.get(path)
            if not fh:
                return {"status": "ERROR", "error": f"ENOENT: path not found: {path}"}
            meta = self.files[fh]
            return {"status": "OK", "fh": fh, "metadata": meta}

    def _rpc_getattr(self, req: Dict[str, Any]) -> Dict[str, Any]:
        fh = req["fh"]
        with self._lock:
            meta = self.files.get(fh)
            if not meta:
                return {"status": "ERROR", "error": f"ESTALE: invalid file handle {fh}"}
            return {
                "status": "OK",
                "fh": fh,
                "mtime": meta["mtime"],
                "version": meta["version"],
                "size": meta["size"],
            }

    def _rpc_write_close(self, req: Dict[str, Any]) -> Dict[str, Any]:
        """Close-to-Open server commit: persist flushed client buffer to 2x HDFS chunks and bump mtime."""
        fh = req["fh"]
        content = req["content"]
        client_id = req.get("client_id", "unknown")

        with self._lock:
            meta = self.files.get(fh)
            if not meta:
                return {"status": "ERROR", "error": f"ESTALE: invalid file handle {fh}"}
            chunks = self._store_hdfs_chunks(fh, content)
            now = round(time.time(), 4)
            # Ensure strictly increasing mtime even on sub-millisecond fast commits
            if now <= meta["mtime"]:
                now = round(meta["mtime"] + 0.001, 4)
            meta["version"] += 1
            meta["mtime"] = now
            meta["size"] = len(content)
            meta["chunks"] = chunks
            meta["last_writer"] = client_id
            return {"status": "OK", "fh": fh, "metadata": meta}

    def _rpc_get_block_locations(self, req: Dict[str, Any]) -> Dict[str, Any]:
        fh = req["fh"]
        with self._lock:
            meta = self.files.get(fh)
            if not meta:
                return {"status": "ERROR", "error": f"ESTALE: invalid file handle {fh}"}
            dn_map = {nid: {"host": h, "port": p} for nid, (h, p) in self.datanodes.items()}
            return {
                "status": "OK",
                "fh": fh,
                "mtime": meta["mtime"],
                "version": meta["version"],
                "chunks": meta["chunks"],
                "datanodes": dn_map,
            }

    def _rpc_recover_under_replicated(self, req: Dict[str, Any]) -> Dict[str, Any]:
        """Scan files for chunks on dead DataNodes and re-replicate them to restore 2x durability."""
        alive = self._healthy_datanodes()
        recovered = []
        with self._lock:
            for fh, meta in self.files.items():
                for ch in meta["chunks"]:
                    live_holders = [nid for nid in ch["replicas"] if nid in alive]
                    dead_holders = [nid for nid in ch["replicas"] if nid not in alive]
                    if dead_holders and live_holders:
                        src_id = live_holders[0]
                        sh, sp = self.datanodes[src_id]
                        data_resp = rpc_call(sh, sp, {"op": "GET_CHUNK", "chunk_id": ch["chunk_id"]})
                        if data_resp.get("status") != "OK":
                            continue
                        candidates = [nid for nid in alive if nid not in live_holders]
                        while len(live_holders) < self.replication_factor and candidates:
                            dst_id = candidates.pop(0)
                            dh, dp = self.datanodes[dst_id]
                            put_r = rpc_call(
                                dh,
                                dp,
                                {"op": "PUT_CHUNK", "chunk_id": ch["chunk_id"], "data": data_resp["data"]},
                            )
                            if put_r.get("status") == "OK":
                                live_holders.append(dst_id)
                                recovered.append(
                                    {
                                        "chunk_id": ch["chunk_id"],
                                        "lost_node": dead_holders,
                                        "source_node": src_id,
                                        "new_replica": dst_id,
                                        "replicas": list(live_holders),
                                    }
                                )
                        ch["replicas"] = live_holders
        return {"status": "OK", "alive_datanodes": alive, "recovered": recovered}
