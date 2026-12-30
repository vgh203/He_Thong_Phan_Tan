"""
HDFS-Style DataNode TCP Socket Server (Lab 12).
Stores replicated file chunks and supports simulated crash/failure injection.
"""

import socket
import threading
from typing import Any, Dict, Optional
from protocol import recv_frame, send_frame


class DataNodeServer:
    def __init__(self, node_id: str, host: str = "127.0.0.1", port: int = 0):
        self.node_id = node_id
        self.host = host
        self.port = port
        self.chunks: Dict[str, str] = {}
        self.alive = True
        self.running = False
        self._lock = threading.Lock()
        self._sock: Optional[socket.socket] = None
        self._thread: Optional[threading.Thread] = None

    def start(self) -> int:
        self._sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self._sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self._sock.bind((self.host, self.port))
        self.port = self._sock.getsockname()[1]
        self._sock.listen(16)
        self._sock.settimeout(0.3)
        self.running = True
        self.alive = True
        self._thread = threading.Thread(target=self._serve, daemon=True)
        self._thread.start()
        return self.port

    def _serve(self) -> None:
        assert self._sock is not None
        while self.running:
            try:
                conn, _ = self._sock.accept()
            except socket.timeout:
                continue
            except OSError:
                break
            if not self.alive:
                conn.close()
                continue
            threading.Thread(target=self._handle, args=(conn,), daemon=True).start()

    def _handle(self, conn: socket.socket) -> None:
        try:
            conn.settimeout(2.0)
            req = recv_frame(conn)
            resp = self._dispatch(req)
            send_frame(conn, resp)
        except Exception:
            pass
        finally:
            conn.close()

    def _dispatch(self, req: Dict[str, Any]) -> Dict[str, Any]:
        if not self.alive:
            return {"status": "ERROR", "error": f"{self.node_id} is offline"}
        op = req.get("op")
        if op == "PING":
            return {"status": "OK", "node_id": self.node_id}
        if op == "PUT_CHUNK":
            cid = req["chunk_id"]
            data = req["data"]
            with self._lock:
                self.chunks[cid] = data
            return {"status": "OK", "node_id": self.node_id, "chunk_id": cid, "size": len(data)}
        if op == "GET_CHUNK":
            cid = req["chunk_id"]
            with self._lock:
                if cid not in self.chunks:
                    return {"status": "ERROR", "error": f"Chunk {cid} not found on {self.node_id}"}
                data = self.chunks[cid]
            return {"status": "OK", "node_id": self.node_id, "chunk_id": cid, "data": data}
        return {"status": "ERROR", "error": f"Unknown DataNode op: {op}"}

    def crash(self) -> None:
        """Simulate abrupt DataNode failure."""
        self.alive = False
        self.running = False
        if self._sock:
            try:
                self._sock.close()
            except OSError:
                pass

    def stop(self) -> None:
        self.crash()
