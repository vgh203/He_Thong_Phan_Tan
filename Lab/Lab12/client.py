"""
DFS Client implementing NFS Opaque File Handles, Close-to-Open Caching with TTL
Attribute Validation (GETATTR mtime), and HDFS Chunk Failover Reads (Lab 12).
"""

import time
from typing import Any, Dict, List, Optional, Tuple
from protocol import rpc_call


class DFSClient:
    def __init__(
        self,
        client_id: str,
        meta_host: str,
        meta_port: int,
        attr_ttl_seconds: float = 1.5,
    ):
        self.client_id = client_id
        self.meta_host = meta_host
        self.meta_port = meta_port
        self.attr_ttl_seconds = attr_ttl_seconds

        # fh -> {content, mtime, version, validated_at}
        self.cache: Dict[str, Dict[str, Any]] = {}
        # Open dirty write buffers (Close-to-Open): fh -> pending_content
        self.dirty_buffers: Dict[str, str] = {}

    def _meta_rpc(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        payload["client_id"] = self.client_id
        return rpc_call(self.meta_host, self.meta_port, payload)

    def create_file(self, path: str, content: str) -> Dict[str, Any]:
        resp = self._meta_rpc({"op": "CREATE", "path": path, "content": content})
        if resp.get("status") != "OK":
            raise RuntimeError(resp.get("error", "CREATE failed"))
        fh = resp["fh"]
        meta = resp["metadata"]
        self.cache[fh] = {
            "content": content,
            "mtime": meta["mtime"],
            "version": meta["version"],
            "validated_at": time.time(),
        }
        return resp

    def lookup(self, path: str) -> str:
        resp = self._meta_rpc({"op": "LOOKUP", "path": path})
        if resp.get("status") != "OK":
            raise FileNotFoundError(resp.get("error", f"Path not found: {path}"))
        return resp["fh"]

    def write_local(self, fh: str, new_content: str) -> None:
        """Buffer writes locally until close() flushes them (NFS Close-to-Open semantics)."""
        self.dirty_buffers[fh] = new_content

    def close(self, fh: str) -> Optional[Dict[str, Any]]:
        """Flush dirty local write buffer to Metadata Server & 2x HDFS DataNodes on close."""
        if fh not in self.dirty_buffers:
            return None
        content = self.dirty_buffers.pop(fh)
        resp = self._meta_rpc({"op": "WRITE_CLOSE", "fh": fh, "content": content})
        if resp.get("status") != "OK":
            raise RuntimeError(resp.get("error", "WRITE_CLOSE failed"))
        meta = resp["metadata"]
        self.cache[fh] = {
            "content": content,
            "mtime": meta["mtime"],
            "version": meta["version"],
            "validated_at": time.time(),
        }
        return resp

    def _fetch_from_hdfs_datanodes(self, fh: str) -> Tuple[str, Dict[str, Any], List[str]]:
        """Fetch chunk locations from Metadata Server and read chunks with automatic replica failover."""
        loc_resp = self._meta_rpc({"op": "GET_BLOCK_LOCATIONS", "fh": fh})
        if loc_resp.get("status") != "OK":
            raise RuntimeError(loc_resp.get("error", "GET_BLOCK_LOCATIONS failed"))

        dn_map = loc_resp["datanodes"]
        pieces = []
        read_trace = []
        for ch in sorted(loc_resp["chunks"], key=lambda x: x["index"]):
            cid = ch["chunk_id"]
            chunk_data = None
            errors = []
            for nid in ch["replicas"]:
                info = dn_map[nid]
                try:
                    r = rpc_call(info["host"], info["port"], {"op": "GET_CHUNK", "chunk_id": cid}, timeout=1.0)
                    if r.get("status") == "OK":
                        chunk_data = r["data"]
                        if errors:
                            read_trace.append(
                                f"{cid}: failover {errors[0]} -> served by replica {nid}"
                            )
                        else:
                            read_trace.append(f"{cid}: served by {nid}")
                        break
                    errors.append(f"{nid}({r.get('error')})")
                except Exception:
                    errors.append(f"{nid}(OFFLINE)")
            if chunk_data is None:
                raise RuntimeError(f"All replicas unreachable for {cid}: {errors}")
            pieces.append(chunk_data)

        content = "".join(pieces)
        return content, loc_resp, read_trace

    def read_file(self, fh: str, force_open_check: bool = False) -> Dict[str, Any]:
        """
        Read file with NFS Client Caching + TTL Attribute Validation:
        - Within TTL (and not force_open_check): serve directly from local cache (CACHE_HIT).
        - When TTL expires (or on Close-to-Open reopen): call GETATTR(fh) to compare mtime.
          * If mtime unchanged -> refresh TTL (CACHE_REVALIDATED).
          * If mtime changed   -> invalidate stale cache and fetch fresh HDFS chunks (CACHE_INVALIDATED_RELOAD).
        """
        now = time.time()
        entry = self.cache.get(fh)

        if entry is not None:
            age = now - entry["validated_at"]
            if not force_open_check and age < self.attr_ttl_seconds:
                return {
                    "content": entry["content"],
                    "version": entry["version"],
                    "mtime": entry["mtime"],
                    "cache_status": "CACHE_HIT",
                    "chunk_trace": [],
                }

            # TTL expired or Close-to-Open validation required -> RPC GETATTR
            attr = self._meta_rpc({"op": "GETATTR", "fh": fh})
            if attr.get("status") != "OK":
                raise RuntimeError(attr.get("error", "GETATTR failed"))

            if attr["mtime"] == entry["mtime"] and attr["version"] == entry["version"]:
                entry["validated_at"] = now
                return {
                    "content": entry["content"],
                    "version": entry["version"],
                    "mtime": entry["mtime"],
                    "cache_status": "CACHE_REVALIDATED",
                    "chunk_trace": [],
                }

            # mtime mismatch -> invalidate stale cache and reload from DataNodes
            content, loc_resp, chunk_trace = self._fetch_from_hdfs_datanodes(fh)
            self.cache[fh] = {
                "content": content,
                "mtime": loc_resp["mtime"],
                "version": loc_resp["version"],
                "validated_at": now,
            }
            return {
                "content": content,
                "version": loc_resp["version"],
                "mtime": loc_resp["mtime"],
                "cache_status": "CACHE_INVALIDATED_RELOAD",
                "chunk_trace": chunk_trace,
            }

        # Cold cache miss -> load chunks from HDFS DataNodes
        content, loc_resp, chunk_trace = self._fetch_from_hdfs_datanodes(fh)
        self.cache[fh] = {
            "content": content,
            "mtime": loc_resp["mtime"],
            "version": loc_resp["version"],
            "validated_at": now,
        }
        return {
            "content": content,
            "version": loc_resp["version"],
            "mtime": loc_resp["mtime"],
            "cache_status": "CACHE_MISS_LOADED",
            "chunk_trace": chunk_trace,
        }
