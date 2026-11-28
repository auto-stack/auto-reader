#!/usr/bin/env python3
"""READER-011 permanent-gate transport shim between the Reader backend and the Notes service.

usage: python notes_shim.py <listen_port> <target_port> <ctl_json_path> <trace_log_path>

Reads <ctl_json_path> before every request:
  {"delay": {"/api/fp/v1/update": 2.5}, "delay_before": {"/api/fp/v1/update": 2.5},
   "drop": ["/api/fp/v1/update"], "down": false}
`delay` holds the response AFTER the upstream has answered (late acknowledgement);
`delay_before` holds the request BEFORE forwarding it upstream (deterministic conflict
receipts: an external change can land on Notes while Reader's own update is held).
Pure pass-through when the control file says nothing (or is missing/unreadable).
Purpose: make the Notes side slow / failing **deterministically** so in-flight saves,
late acknowledgements and transport failures can be observed through real UI input
(plan N-02 declared legs: 切书/迟到写/写失败). One trace line per request is
appended to <trace_log_path>.
"""
import http.client
import json
import os
import socket
import sys
import threading
import time


def trace(log_path, msg):
    try:
        with open(log_path, "a", encoding="utf-8") as f:
            f.write("%.3f %s\n" % (time.time(), msg))
    except Exception:
        pass


def ctl(path):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def read_req(conn):
    buf = b""
    while b"\r\n\r\n" not in buf:
        chunk = conn.recv(65536)
        if not chunk:
            return None, None
        buf += chunk
    head, rest = buf.split(b"\r\n\r\n", 1)
    lines = head.decode("latin-1").split("\r\n")
    parts = lines[0].split(" ")
    method, path = parts[0], parts[1]
    clen = 0
    chunked = False
    for l in lines[1:]:
        low = l.lower()
        if low.startswith("content-length:"):
            clen = int(l.split(":", 1)[1].strip())
        if low.startswith("transfer-encoding:") and "chunked" in low:
            chunked = True
    if chunked:
        out = b""
        while True:
            while b"\r\n" not in rest:
                rest += conn.recv(65536)
            size_line, rest = rest.split(b"\r\n", 1)
            size = int(size_line.split(b";")[0].strip() or b"0", 16)
            while len(rest) < size + 2:
                rest += conn.recv(65536)
            out += rest[:size]
            rest = rest[size + 2:]
            if size == 0:
                break
        return (method, path, head.decode("latin-1")), out
    while len(rest) < clen:
        chunk = conn.recv(65536)
        if not chunk:
            break
        rest += chunk
    return (method, path, head.decode("latin-1")), rest


def serve(conn, target_port, ctl_path, log_path):
    try:
        conn.settimeout(120)
        req, body = read_req(conn)
        if req is None:
            trace(log_path, "closed-without-request")
            return
        method, path, head = req
        c = ctl(ctl_path)
        if any(path.startswith(p) for p in (c.get("drop") or [])) or c.get("down"):
            trace(log_path, "DROP %s %s" % (method, path))
            conn.close()
            return
        for prefix, secs in (c.get("delay_before") or {}).items():
            if path.startswith(prefix):
                trace(log_path, "HOLD %s %s %.1fs" % (method, path, float(secs)))
                time.sleep(float(secs))
        try:
            upstream = http.client.HTTPConnection("127.0.0.1", target_port, timeout=120)
            upstream.request(method, path, body=body if method == "POST" else None,
                             headers={"Content-Type": "application/json", "Content-Length": str(len(body))})
            resp = upstream.getresponse()
            data = resp.read()
            status, reason, ctype = resp.status, resp.reason, resp.getheader("Content-Type", "application/json")
            upstream.close()
        except Exception as e:
            trace(log_path, "UPSTREAM-ERR %s %s :: %r" % (method, path, e))
            conn.close()
            return
        for prefix, secs in (c.get("delay") or {}).items():
            if path.startswith(prefix):
                time.sleep(float(secs))
        out = ("HTTP/1.1 %d %s\r\nContent-Type: %s\r\nContent-Length: %d\r\nConnection: close\r\n\r\n"
               % (status, reason, ctype, len(data))).encode("latin-1") + data
        conn.sendall(out)
        trace(log_path, "OK %s %s -> %d (%d bytes)" % (method, path, status, len(data)))
    except Exception as e:
        trace(log_path, "SERVE-ERR %r" % (e,))
    finally:
        try:
            conn.close()
        except Exception:
            pass


def main():
    listen, target, ctl_path, log_path = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3], sys.argv[4]
    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind(("127.0.0.1", listen))
    srv.listen(64)
    trace(log_path, "LISTENING %d -> %d" % (listen, target))
    while True:
        conn, _ = srv.accept()
        threading.Thread(target=serve, args=(conn, target, ctl_path, log_path), daemon=True).start()


if __name__ == "__main__":
    main()
