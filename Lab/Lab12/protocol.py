"""
TCP JSON RPC Framing Helpers for Lab 12:
Distributed File System (NFS/HDFS) Simulator.
"""

import json
import socket
import struct
from typing import Any, Dict


def send_frame(sock: socket.socket, payload: Dict[str, Any]) -> None:
    raw = json.dumps(payload).encode("utf-8")
    sock.sendall(struct.pack("!I", len(raw)) + raw)


def recv_exact(sock: socket.socket, n: int) -> bytes:
    buf = bytearray()
    while len(buf) < n:
        chunk = sock.recv(n - len(buf))
        if not chunk:
            raise ConnectionError("Peer closed TCP connection")
        buf.extend(chunk)
    return bytes(buf)


def recv_frame(sock: socket.socket) -> Dict[str, Any]:
    hdr = recv_exact(sock, 4)
    length = struct.unpack("!I", hdr)[0]
    body = recv_exact(sock, length)
    return json.loads(body.decode("utf-8"))


def rpc_call(host: str, port: int, request: Dict[str, Any], timeout: float = 3.0) -> Dict[str, Any]:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(timeout)
        s.connect((host, port))
        send_frame(s, request)
        return recv_frame(s)
