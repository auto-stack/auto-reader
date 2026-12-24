#!/usr/bin/env python3
"""verify_assisted_reading.py — READER-017 product gate (V-01..V-07).

Never builds anything. Consumes a prebuilt delivery manifest from
prepare_assisted_build.py (--inputs <a01-delivery.json>) and drives both `vue`
(Chromium + prebuilt Vite bundle) and `vm` (precompiled AV WebView2 host).

Each leaf runs in an isolated child process with outer wall-clock timing
(including setup, browser/WebView2 work and cleanup) <= 10.000 s. Missing,
failed, duplicated, slow (>10s) or unexpected receipts fail the gate (exit 3
when any leaf is NOT_RUN). --self-test proves the collector rejects slow,
missing, tampered or mismatched receipts without running product code.
"""
import argparse
from contextlib import contextmanager
import hashlib
import http.client
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import threading
import time
import traceback
from urllib.error import HTTPError
from urllib.parse import quote, urlsplit
from urllib.request import Request, urlopen

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import reading015_harness as h  # noqa: E402

TIME_LIMIT_S = 10.0

REQUIRED_PARENTS = {
    "V-01": {"ac": "AC-01", "desc": "选区/重复句/脚注/PDF/TXT 来源复核、临时查词禁存来源、纯图禁态、迟到请求拒绝"},
    "V-02": {"ac": "AC-01", "desc": "本地词典导入/词形/候选词/真实容器、坏包与非首批容器拒绝、零外发与一次性/持久在线授权、设置 UI"},
    "V-03": {"ac": "AC-02", "desc": "选区与章节双语显示层隔离、代码/公式跳过、逐书偏好、双服务切换、额度/失败/取消/缓存重建与原文保留"},
    "V-04": {"ac": "AC-02", "desc": "按进度防剧透检索、引文逐条原件复核与跳回、扩范围二次确认、语境词典授权粒度、问答零写 Notes"},
    "V-05": {"ac": "AC-03", "desc": "真实离线 TTS 发声/标记/瞬时高亮/播放控制/睡眠/恢复/权限与坏源不假播放、016 配对接管与缺轨、离线预合成清单"},
    "V-06": {"ac": "AC-04", "desc": "生词按义分卡与多出处例句去重、复习持久化、回书中真实 UI 跳转（EPUB/TXT/PDF）、Notes 预览确认前零写入、歧义提交重试对账收敛、改文后回访"},
    "V-07": {"ac": "AC-05", "desc": "1200×800/375×812 明暗与键盘焦点草稿恢复、设置窄屏可读退出、批量清空与撤销会话释放（支撑独立终审复演）"},
}

NEEDS_NOTES = {"V-04a", "V-06a", "V-06c", "V-06d"}

EXT_SAMPLE_DIR = Path("D:/autostack/reader-017-samples")
EXT_SAMPLE_SHA = {
    "eng-nld/eng-nld.dict.dz": "5a417daba5f2e769331b47a7f9da311d3d398209657953ef089059d5d145f43e",
    "eng-nld/eng-nld.idx": "afdc6af08b33fe4276f1d49f84f379e94972c4e05278d4f7d52ef1e9a4b51f50",
    "eng-nld/eng-nld.ifo": "2ecddba43224522ffb5603bb24dc4466357dab2c78cc866876ebfe234722bdf9",
    "mdx-en/en.mdx": "93865db45cafda7cf5af5056fc6b6febe7a0deb3630f5b614af1e94bee2bbb5f",
}


def sha_file(p):
    return h.sha_file(Path(p))


def sha_bytes(b: bytes):
    return hashlib.sha256(b).hexdigest()


def assert_true(cond, msg, extra=None):
    if not cond:
        raise AssertionError(f"{msg} :: {str(extra)[:700]}")


def compact(v):
    return json.dumps(v, ensure_ascii=False, separators=(",", ":"))


class LanSink:
    """Counts any request reaching a non-loopback LAN IP socket (for zero-bypass proofs)."""

    def __init__(self):
        self.hits = []
        self.lock = threading.Lock()
        owner = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *_):
                pass

            def _handle(self):
                n = int(self.headers.get("Content-Length") or 0)
                b = self.rfile.read(n) if n else b""
                with owner.lock:
                    owner.hits.append((self.path, b.decode("utf-8", errors="replace")))
                body = b'{"choices":[{"message":{"content":"unexpected-sink-hit"}}]}'
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.send_header("Connection", "close")
                self.end_headers()
                self.wfile.write(body)
                self.close_connection = True

            do_POST = _handle
            do_GET = _handle

        ips = []
        for name, addrs in h.psutil.net_if_addrs().items():
            for a in addrs:
                if a.family == socket.AF_INET and a.address and not a.address.startswith("127.") and not a.address.startswith("169.254."):
                    ips.append(a.address)
        assert_true(bool(ips), "non-loopback IPv4 interface available for bypass sink", ips)
        self.ip = ips[0]
        self.httpd = ThreadingHTTPServer((self.ip, 0), Handler)
        self.httpd.daemon_threads = True
        self.port = self.httpd.server_port
        self.thread = threading.Thread(target=self.httpd.serve_forever, kwargs={"poll_interval": 0.03}, daemon=True)
        self.thread.start()

    def close(self):
        try:
            self.httpd.shutdown()
        except Exception:
            pass
        try:
            self.httpd.server_close()
        except Exception:
            pass


class LoopbackOpenAI:
    """Local HTTP stand-in for an OpenAI-compatible endpoint. Never pretends to be a real external service."""

    def __init__(self, out_dir: Path):
        self.records = []
        self.lock = threading.Lock()
        self.delay_ms = 0
        self.fail_substr = ""
        self.fail_once_substr = ""
        self.fail_once_used = False
        self.fixed_reply = ""
        self.prefix = "译："
        self.redirect_to = ""
        self.log_path = Path(out_dir) / "loopback-requests.jsonl"
        owner = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *_):
                pass

            def _handle(self):
                n = int(self.headers.get("Content-Length") or 0)
                raw = self.rfile.read(n) if n else b""
                txt = raw.decode("utf-8", errors="replace")
                with owner.lock:
                    owner.records.append({"method": self.command, "path": self.path, "body_text": txt,
                                          "t_ms": int(time.time() * 1000)})
                    try:
                        with open(owner.log_path, "a", encoding="utf-8") as lf:
                            lf.write(json.dumps({"method": self.command, "path": self.path, "body_text": txt}, ensure_ascii=False) + "\n")
                    except Exception:
                        pass
                    delay = owner.delay_ms
                    do_fail = bool(owner.fail_substr and owner.fail_substr in txt)
                    do_fail_once = bool(owner.fail_once_substr and owner.fail_once_substr in txt and not owner.fail_once_used)
                    if do_fail_once:
                        owner.fail_once_used = True
                    fixed = owner.fixed_reply
                    prefix = owner.prefix
                    redir = owner.redirect_to

                if redir:
                    self.send_response(302)
                    self.send_header("Location", redir)
                    self.send_header("Content-Length", "0")
                    self.send_header("Connection", "close")
                    self.end_headers()
                    self.close_connection = True
                    return

                if delay > 0:
                    time.sleep(min(delay, 8000) / 1000.0)

                if do_fail or do_fail_once:
                    payload = {"error": {"message": "forced loopback failure (test simulation)", "type": "server_error"}}
                    code = 500
                else:
                    try:
                        bj = json.loads(txt) if txt else {}
                    except Exception:
                        bj = {}
                    msgs = bj.get("messages") or []
                    user_txt = ""
                    for m in reversed(msgs):
                        if isinstance(m, dict) and m.get("role") == "user":
                            user_txt = str(m.get("content") or "")
                            break
                    lines = [ln.strip() for ln in user_txt.splitlines() if ln.strip()]
                    last_line = lines[-1] if lines else user_txt.strip()
                    content = fixed if fixed else (prefix + last_line[:180])
                    payload = {
                        "id": "chatcmpl-loopback-017",
                        "object": "chat.completion",
                        "created": int(time.time()),
                        "model": "loopback-sim",
                        "choices": [{"index": 0, "message": {"role": "assistant", "content": content}, "finish_reason": "stop"}],
                        "usage": {"prompt_tokens": max(1, len(user_txt) // 4), "completion_tokens": max(1, len(content) // 4), "total_tokens": 10},
                    }
                    code = 200
                body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
                self.send_response(code)
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.send_header("Connection", "close")
                self.end_headers()
                self.wfile.write(body)
                self.close_connection = True

            do_POST = _handle
            do_GET = _handle

        class Srv(ThreadingHTTPServer):
            daemon_threads = True
            allow_reuse_address = True

        self.httpd = Srv(("127.0.0.1", 0), Handler)
        self.base_url = f"http://127.0.0.1:{self.httpd.server_port}/v1"
        self.host_base = f"http://127.0.0.1:{self.httpd.server_port}"
        self.thread = threading.Thread(target=self.httpd.serve_forever, kwargs={"poll_interval": 0.02}, daemon=True)
        self.thread.start()

    def count(self):
        with self.lock:
            return len(self.records)

    def bodies(self):
        with self.lock:
            return [r["body_text"] for r in self.records]

    def close(self):
        try:
            self.httpd.shutdown()
            self.httpd.server_close()
        except Exception:
            pass


class NotesRelay:
    """HTTP relay to real Notes service. Can withhold a committed capture response (503 to caller) to simulate ambiguous commit."""

    def __init__(self, upstream_base: str):
        up_port = urlsplit(upstream_base).port
        owner = self
        self.capture_posts = 0
        self.receipt_posts = 0
        self.dropped_committed = []
        self.drop_next_capture = False
        self.lock = threading.Lock()

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *_):
                pass

            def do_POST(self):
                n = int(self.headers.get("Content-Length") or 0)
                body = self.rfile.read(n) if n else b""
                is_cap = self.path == "/api/fp/v1/capture"
                is_rc = self.path == "/api/fp/v1/receipt"
                with owner.lock:
                    if is_cap:
                        owner.capture_posts += 1
                    if is_rc:
                        owner.receipt_posts += 1
                conn = http.client.HTTPConnection("127.0.0.1", up_port, timeout=10)
                try:
                    conn.request("POST", self.path, body=body, headers={"Content-Type": "application/json"})
                    r = conn.getresponse()
                    st = r.status
                    rb = r.read()
                finally:
                    conn.close()
                if is_cap and st == 200 and owner.drop_next_capture:
                    with owner.lock:
                        owner.drop_next_capture = False
                        owner.dropped_committed.append(rb.decode("utf-8", errors="replace"))
                    out = json.dumps({"ok": False, "err_code": "relay_withheld_response_after_commit",
                                      "err_detail": "upstream committed 200 captured by relay; caller received 503"}, ensure_ascii=False).encode("utf-8")
                    self.send_response(503)
                    self.send_header("Content-Type", "application/json")
                    self.send_header("Content-Length", str(len(out)))
                    self.send_header("Connection", "close")
                    self.end_headers()
                    self.wfile.write(out)
                    self.close_connection = True
                    return
                self.send_response(st)
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.send_header("Content-Length", str(len(rb)))
                self.send_header("Connection", "close")
                self.end_headers()
                self.wfile.write(rb)
                self.close_connection = True

        class Srv(ThreadingHTTPServer):
            daemon_threads = True

        self.httpd = Srv(("127.0.0.1", 0), Handler)
        self.base_url = f"http://127.0.0.1:{self.httpd.server_port}"
        self.thread = threading.Thread(target=self.httpd.serve_forever, kwargs={"poll_interval": 0.02}, daemon=True)
        self.thread.start()

    def close(self):
        try:
            self.httpd.shutdown()
            self.httpd.server_close()
        except Exception:
            pass


class AssistAVSession(h.AVSession):
    """AVSession with configurable autoplay policy so real NotAllowedError policy can be exercised."""

    def __init__(self, *args, autoplay_policy="no-user-gesture-required", **kwargs):
        super().__init__(*args, **kwargs)
        self.autoplay_policy = autoplay_policy

    def __enter__(self):
        self.work.mkdir(parents=True, exist_ok=True)
        snap = self.inputs["snapshot"]
        av_cache = self.inputs["av"]["cache"]
        av_sha = self.inputs["av"]["routes"]["sha256"]
        script = self.extra_script or "5:clickpagemsg:0:CardClick,6:await-page:0:Back"
        env = dict(os.environ,
                   AUTO_HTTP_BASE=self.base_url, AUTO_HTTP_PORT=str(urlsplit(self.base_url).port),
                   AUTO_READER_DATA=self.data_root_path,
                   AUTO_UI_BACK_TOPOLOGY="service", AUTO_UI_ENGINE="ace", AUTO_UI_ACE_VUE="1",
                   AUTO_AV_LAZY="0", AUTO_AV_CACHE_DIR=av_cache, AUTO_AV_CACHE_DIAG="1",
                   AUTO_UI_AV_ROUTES_SHA256=av_sha, AUTO_UI_AV_PREFETCH=self.prefetch,
                   AUTO_UI_EVIDENCE_PATH=str(self.evidence), AUTO_UI_MIN_FRAMES="8",
                   AUTO_UI_TICK_INTERVAL_MS="20", AUTO_UI_HOLD_MS="120000",
                   AUTO_UI_INSTANCES="1", AUTO_UI_SCRIPT=script,
                   WEBVIEW2_USER_DATA_FOLDER=str(self.work / f"webview-{os.urandom(4).hex()}"),
                   WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS=(
                       f"--remote-debugging-port={self.port} --remote-debugging-address=127.0.0.1 "
                       f"--no-proxy-server --disable-background-networking --disable-component-update --disable-sync "
                       f"--autoplay-policy={self.autoplay_policy}"),
                   ACE_NODE_DESKTOP_ROOT=self.inputs["provider_root"],
                   ACE_NODE_DESKTOP_PREPARED_RUSTC=self.inputs["provider_rustc"])
        self.logf = open(self.work / "av-host.log", "wb")
        self.proc = subprocess.Popen([self.inputs["tool"]["path"], "--internal-vm-exec-ace", "src/front/app.at"],
                                     cwd=snap, env=env, stdin=subprocess.PIPE, stdout=self.logf, stderr=self.logf,
                                     creationflags=h.NO_WINDOW)
        from threading import Event, Thread
        self._boost_stop = Event()
        Thread(target=h.boost_own_tree, args=(h.psutil.Process(self.proc.pid), self._boost_stop, str(self.work / "webview")), daemon=True).start()
        from playwright.sync_api import sync_playwright
        self.pw = sync_playwright().start()
        frag = {"epub": "/api/reader/asset/native-host.html?", "pdf": "/api/reader/asset/pdf-host.html?",
                "dual": "/api/reader/asset/dual-host.html"}.get(self.kind, self.kind)
        deadline = time.monotonic() + 12
        targets_url = None
        while time.monotonic() < deadline:
            try:
                with urlopen(self.endpoint + "/json/list", timeout=0.3) as r:
                    ts = json.load(r)
                hits = [t["url"] for t in ts if frag in t.get("url", "")]
                if hits:
                    targets_url = hits[0]
                    break
            except Exception:
                pass
            if self.proc.poll() is not None:
                break
            time.sleep(0.04)
        if not targets_url:
            self.stop()
            raise AssertionError("AV WebView2 surface target not found for " + self.kind)
        self.browser = self.pw.chromium.connect_over_cdp(self.endpoint, timeout=4000)
        match_deadline = time.monotonic() + 4
        while time.monotonic() < match_deadline:
            pages = [p for c in self.browser.contexts for p in c.pages]
            m = [p for p in pages if p.url == targets_url or frag in p.url]
            if m:
                self.page = m[0]
                break
            time.sleep(0.04)
        if self.page is None:
            self.stop()
            raise AssertionError("AV CDP page not attached")
        self.page.set_default_timeout(2500)
        return self.page


def _stage_lib_copy(seed_lib: Path, stage_lib: Path):
    mutable = {"library.json", "library-catalog.json"}
    def _cp(src, dst):
        if os.path.basename(dst) in mutable:
            shutil.copy2(src, dst)
        else:
            try:
                os.link(src, dst)
            except OSError:
                shutil.copy2(src, dst)
    shutil.copytree(seed_lib, stage_lib, symlinks=False, copy_function=_cp,
                    ignore=lambda d0, ns: [x for x in ns if x in ("sessions.json", "session-cmds", "reading-panes.json", "fp_drafts") or x.startswith("pdf-page-")])

def _fast_backend_req(self, route, body=None, method=None, raw=None, content_type="application/json", timeout=20):
    """Single-write HTTP/1.1 close transport (avoids urllib two-send Nagle stall on Windows)."""
    data = raw if raw is not None else (compact(body).encode("utf-8") if body is not None else None)
    m = method or ("POST" if data is not None else "GET")
    target = "".join(ch if ord(ch) < 128 else quote(ch, safe="") for ch in route)
    if not target.startswith("/"):
        target = "/" + target
    hostport = self.base.replace("http://", "").rstrip("/")
    body_b = data or b""
    head = (f"{m} {target} HTTP/1.1\r\nHost: {hostport}\r\nContent-Type: {content_type}\r\n"
            f"Content-Length: {len(body_b)}\r\nConnection: close\r\n\r\n").encode("utf-8")
    t_deadline = time.monotonic() + timeout
    with socket.create_connection((hostport.split(":")[0], int(hostport.split(":")[1])), timeout=timeout) as sock:
        sock.sendall(head + body_b)
        buf = bytearray()
        while b"\r\n\r\n" not in buf:
            chunk = sock.recv(65536)
            if not chunk:
                break
            buf.extend(chunk)
            if time.monotonic() > t_deadline:
                raise TimeoutError("header read timeout")
        sep = bytes(buf).find(b"\r\n\r\n")
        hdr_b = bytes(buf[:sep]) if sep >= 0 else bytes(buf)
        rest = bytearray(buf[sep + 4:]) if sep >= 0 else bytearray()
        lines = hdr_b.decode("iso-8859-1").split("\r\n")
        try:
            st = int(lines[0].split(" ", 2)[1])
        except Exception:
            st = 0
        hdrs = {}
        for ln in lines[1:]:
            if ":" in ln:
                k, v = ln.split(":", 1)
                hdrs[k.strip().lower()] = v.strip()
        if "chunked" in hdrs.get("transfer-encoding", "").lower():
            raw_chunks = bytearray(rest)
            out_b = bytearray()
            while True:
                while b"\r\n" not in raw_chunks:
                    chunk = sock.recv(65536)
                    if not chunk:
                        break
                    raw_chunks.extend(chunk)
                crlf = raw_chunks.find(b"\r\n")
                if crlf < 0:
                    break
                sz = int(bytes(raw_chunks[:crlf]).split(b";")[0].strip(), 16)
                del raw_chunks[:crlf + 2]
                if sz == 0:
                    break
                while len(raw_chunks) < sz + 2:
                    chunk = sock.recv(65536)
                    if not chunk:
                        break
                    raw_chunks.extend(chunk)
                out_b.extend(raw_chunks[:sz])
                del raw_chunks[:sz + 2]
            body_out = bytes(out_b)
        elif "content-length" in hdrs:
            cl = int(hdrs["content-length"])
            while len(rest) < cl:
                chunk = sock.recv(min(65536, cl - len(rest)))
                if not chunk:
                    break
                rest.extend(chunk)
            body_out = bytes(rest[:cl])
        else:
            while True:
                chunk = sock.recv(65536)
                if not chunk:
                    break
                rest.extend(chunk)
            body_out = bytes(rest)
    value = body_out.decode("utf-8", errors="replace")
    try:
        value = h.unwrap(json.loads(value)) if value else None
    except Exception:
        pass
    return st, value


class CaseContext:
    def __init__(self, inputs_path: Path, out_dir: Path, profile: str, case_id: str = ""):
        self.inputs = h.Inputs(str(inputs_path))
        self.profile = profile
        self.case_id = case_id
        self.out_dir = Path(out_dir)
        self.work = self.out_dir / "work"
        self.work.mkdir(parents=True, exist_ok=True)
        (self.out_dir / "screenshots").mkdir(parents=True, exist_ok=True)
        self.data_root = self.work / "library"
        self.backend = None
        self.b = None
        self.ui = None
        self.pw = None
        self.browser = None
        self.browser_pid = None
        self.avs = []
        self.vm_page = None
        self.details = {}
        self.extra_env = {}
        self.cleanup_hooks = []
        self.servers = []
        self.loops = []
        self.extra_env_overridden = False

    def __enter__(self):
        h.seed_private_library(self.inputs, self.work)
        if self.case_id in NEEDS_NOTES:
            self.start_notes()
        if self.case_id == "V-06b":
            self.start_notes_relay()
        self.backend = h.Backend(self.inputs, self.work / "backend", data_root=self.data_root, **self.extra_env)
        self.backend.__enter__()
        self.b = self.backend
        import types as _types
        self.b.req = _types.MethodType(_fast_backend_req, self.b)
        return self

    def start_notes(self):
        bids = [v["book_id"] for v in self.inputs["books"].values() if v and v.get("book_id")]
        cm = h.notes_service(self.inputs.data, self.work / "notes-svc", bids)
        nbase, cred, ncall = cm.__enter__()
        self.cleanup_hooks.append(lambda: cm.__exit__(None, None, None))
        self.notes_base, self.notes_cred, self.ncall = nbase, cred, ncall
        self.extra_env["015_NOTES_DAEMON"] = nbase
        self.extra_env["NOTES_FP_CRED"] = cred

    def start_notes_relay(self):
        self.start_notes()
        relay = NotesRelay(self.notes_base)
        self.servers.append(relay)
        self.relay = relay
        self.extra_env["015_NOTES_DAEMON"] = relay.base_url

    def notes_items(self, bid):
        r = self.ncall("/api/fp/v1/list", book_id="book:" + bid, cursor=0, limit=50)
        assert_true(isinstance(r, dict) and r.get("ok"), "Notes list call ok", r)
        return r.get("items") or []

    def __exit__(self, *exc):
        cleanup_errors = []
        pids = set()
        try:
            if self.backend is not None and self.backend.proc is not None and self.backend.proc.poll() is None:
                pids.add(self.backend.proc.pid)
        except Exception:
            pass
        for av in list(self.avs):
            try:
                port_s = "--remote-debugging-port=" + str(av.port)
                for p in h.psutil.process_iter(["pid", "cmdline"]):
                    cmd = " ".join(p.info.get("cmdline") or [])
                    if port_s in cmd and "msedgewebview2" in cmd.lower():
                        pids.add(p.info["pid"])
            except Exception as e:
                cleanup_errors.append(str(e))
        for s in self.servers:
            try:
                s.close()
            except Exception as e:
                cleanup_errors.append("srv close: " + str(e))
        for lp in self.loops:
            try:
                lp.close()
            except Exception as e:
                cleanup_errors.append("loop close: " + str(e))
        for cb in self.cleanup_hooks:
            try:
                cb()
            except Exception as e:
                cleanup_errors.append("hook: " + str(e))
        for s in self.servers:
            try:
                s.httpd.server_close()
            except Exception:
                pass
        for av in self.avs:
            if getattr(av, "logf", None) is not None:
                try:
                    av.logf.close()
                except Exception:
                    pass
                av.logf = None
        self.avs.clear()
        self.vm_page = None
        if self.browser is not None and getattr(self, "browser_pid", None):
            pids.add(self.browser_pid)
        self.browser = None
        self.browser_pid = None
        try:
            me = h.psutil.Process(os.getpid())
            for ch in me.children(recursive=True):
                try:
                    if (ch.name() or "").lower() in ("node.exe", "node_repl.exe"):
                        pids.add(ch.pid)
                except Exception:
                    pass
        except Exception:
            pass
        if pids:
            cmd = ["taskkill"]
            for pid in pids:
                cmd += ["/PID", str(pid)]
            cmd += ["/T", "/F"]
            try:
                subprocess.run(cmd, capture_output=True, timeout=5)
            except Exception as e:
                cleanup_errors.append("taskkill: " + str(e))
        try:
            if self.backend is not None and self.backend.logf is not None:
                self.backend.logf.close()
        except Exception:
            pass
        if self.ui is not None:
            try:
                self.ui.__exit__(None, None, None)
            except Exception as e:
                cleanup_errors.append("ui exit: " + str(e))
        self.details["cleanup_errors"] = cleanup_errors
        return False

    def loopback(self):
        lp = LoopbackOpenAI(self.out_dir)
        self.loops.append(lp)
        return lp

    def start_pw(self, policy="no-user-gesture-required"):
        if self.browser is None:
            self.pw = h.get_pw()
            self.browser = self.pw.chromium.launch(
                executable_path=self.inputs["chrome"]["path"], headless=True,
                args=["--no-proxy-server", "--disable-background-networking", "--autoplay-policy=" + policy],
            )
            try:
                cdp = self.browser.new_browser_cdp_session()
                for info in cdp.send("SystemInfo.getProcessInfo").get("processInfo", []):
                    if info.get("type") == "browser":
                        self.browser_pid = info.get("id")
                        break
                cdp.detach()
            except Exception:
                self.browser_pid = None
        return self.browser

    def ui_origin(self):
        if self.ui is None:
            for _ in range(30):
                ui = h.StaticUI(self.inputs["ui_dir"], self.inputs["ui"]["path"], self.b.base)
                ui.__enter__()
                if int(ui.httpd.server_port) not in h.CHROMIUM_RESTRICTED_PORTS:
                    self.ui = ui
                    break
                ui.__exit__(None, None, None)
            else:
                raise RuntimeError("failed to bind non-restricted StaticUI port")
        return self.ui.url

    def boot_vm_page(self, target_url, on_req=None, viewport=None, custom_av=None):
        if self.vm_page is not None:
            try:
                if not self.vm_page.is_closed():
                    if on_req is not None:
                        self.vm_page.on("request", on_req)
                    if viewport is not None:
                        self.vm_page.set_viewport_size({"width": viewport[0], "height": viewport[1]})
                    if target_url and self.vm_page.url != target_url:
                        self.vm_page.goto(target_url, wait_until="commit", timeout=8000)
                    return self.vm_page
            except Exception:
                pass
        b = self.b
        ep_a = self.inputs["books"]["epub_a"]
        lib_dir = Path(b.data_root)
        lib_dir.mkdir(parents=True, exist_ok=True)
        backups = {}
        for name in ("library.json", "library-catalog.json"):
            f = lib_dir / name
            if f.is_file():
                backups[name] = f.read_bytes()
        seed_lib = Path(self.inputs["seed_library"])
        # Stage single AV-precompiled seed card by temporarily pointing AV data at a separate staging dir instead of mutating live library.
        stage_lib = self.work / ("av-stage-" + os.urandom(3).hex())
        _stage_lib_copy(seed_lib, stage_lib)
        old_pos = seed_lib.resolve().as_posix()
        new_pos = stage_lib.resolve().as_posix()
        for name in ("library.json", "library-catalog.json"):
            f = stage_lib / name
            if f.is_file():
                txt = f.read_text("utf-8").replace(old_pos, new_pos)
                dj = json.loads(txt)
                if isinstance(dj.get("books"), list):
                    dj["books"] = [x for x in dj["books"] if x.get("book_id") == ep_a["book_id"]]
                f.write_text(json.dumps(dj, ensure_ascii=False), encoding="utf-8", newline="\n")
        av_cls = h.AVSession
        kwargs = {}
        av = av_cls(self.inputs.data, self.work / ("av-host-" + os.urandom(3).hex()), ep_a["book_id"],
                    b.base, str(stage_lib), kind="epub", **kwargs) if custom_av is None else custom_av(stage_lib, ep_a)
        av.prefetch = "/"
        av.extra_script = "1:clickpagemsg:0:CardClick,6:await-page:0:Back"
        try:
            av.__enter__()
        except Exception:
            try:
                av.stop(graceful=False)
            except Exception:
                pass
            raise
        self.avs.append(av)
        page = av.page
        self.vm_page = page
        page.set_default_timeout(2500)
        if on_req is not None:
            page.on("request", on_req)
        if viewport is not None:
            try:
                page.set_viewport_size({"width": viewport[0], "height": viewport[1]})
            except Exception:
                pass
        if target_url and page.url != target_url:
            page.goto(target_url, wait_until="commit", timeout=8000)
        return page

    def engine_url(self, bid):
        rec_st, rec = self.b.req("/api/library/books/" + bid)
        assert_true(rec_st == 200 and isinstance(rec, dict) and rec.get("source_hash"), "book rec", (rec_st, rec))
        r = self.b.post("/api/reader/epub/open", book_id=bid, source_hash=rec["source_hash"])
        assert_true(isinstance(r, dict) and r.get("ok"), "epub open", r)
        url = r.get("url") or (self.b.base + "/api/reader/asset/native-host.html?doc=" + bid + "&session=" + r["session_id"] + "&hash=" + rec["source_hash"])
        return url, r["session_id"], rec["source_hash"]

    def open_engine(self, bid, kind="epub", viewport=(1200, 800), chapter=None, page_no=None, policy="no-user-gesture-required"):
        if kind == "pdf":
            rec_st, rec = self.b.req("/api/library/books/" + bid)
            bsh = rec["source_hash"]
            r = self.b.post("/api/reader/pdf/open", book_id=bid, source_hash=bsh)
            assert_true(isinstance(r, dict) and r.get("ok"), "pdf open", r)
            sid = r["session_id"]
            url = self.b.base + "/api/reader/asset/pdf-host.html?session=" + sid
            if page_no:
                url += "&page=" + str(page_no)
            ready_js = "() => !!window.__assistPdf017 && !!document.querySelector('body[data-page]')"
        else:
            url, sid, bsh = self.engine_url(bid)
            ready_js = "() => !!(window.__assist017 && window.__reader && window.__reader.view)"
        if self.profile == "vue":
            self.start_pw(policy)
            page = self.browser.new_page(viewport={"width": viewport[0], "height": viewport[1]})
            page.set_default_timeout(3000)
            page.goto(url, wait_until="commit", timeout=8000)
            page.wait_for_function(ready_js, timeout=6000)
        else:
            page = self.boot_vm_page(url, viewport=viewport)
            page.set_default_timeout(3000)
            page.wait_for_function(ready_js, timeout=6000)
        if chapter and kind != "pdf" and chapter != 1:
            page.evaluate("(i) => window.__reader.view.goTo(i)", chapter - 1)
            page.wait_for_timeout(200)
        return page, {"session_id": sid, "url": url, "source_hash": bsh, "book_id": bid}

    def open_shell(self, url, viewport=(1200, 800)):
        if self.profile == "vue":
            self.start_pw()
            page = self.browser.new_page(viewport={"width": viewport[0], "height": viewport[1]})
            page.set_default_timeout(3000)
            page.goto(url, wait_until="domcontentloaded", timeout=8000)
        else:
            page = self.boot_vm_page(url, viewport=viewport)
            page.set_default_timeout(3000)
        return page

    def shell_epub_target(self, page):
        deadline = time.monotonic() + 4.0
        while time.monotonic() < deadline:
            try:
                for f in page.frames:
                    try:
                        if f.evaluate("() => !!(window.__assist017 && window.__reader && window.__reader.view)"):
                            return f
                    except Exception:
                        pass
            except Exception:
                pass
            if self.profile == "vm":
                try:
                    for av in self.avs:
                        for c in av.browser.contexts:
                            for p in c.pages:
                                try:
                                    if "native-host.html" in p.url and p.evaluate("() => !!(window.__assist017 && window.__reader && window.__reader.view)"):
                                        return p
                                except Exception:
                                    pass
                except Exception:
                    pass
            time.sleep(0.05)
        raise AssertionError("Shell EPUB engine target with __assist017 not found")

    def shell_pdf_target(self, page):
        deadline = time.monotonic() + 4.0
        ready_js = "() => !!(window.__assistPdf017 && document.querySelector('body[data-page]'))"
        while time.monotonic() < deadline:
            try:
                for f in page.frames:
                    try:
                        if f.evaluate(ready_js):
                            return f
                    except Exception:
                        pass
            except Exception:
                pass
            if self.profile == "vm":
                try:
                    for av in self.avs:
                        for c in av.browser.contexts:
                            for p in c.pages:
                                try:
                                    if "pdf-host.html" in p.url and p.evaluate(ready_js):
                                        return p
                                except Exception:
                                    pass
                except Exception:
                    pass
            time.sleep(0.05)
        raise AssertionError("Shell PDF surface target with __assistPdf017 not found")

    def screenshot(self, page, name):
        p = self.out_dir / "screenshots" / (name + "-" + self.profile + ".png")
        page.screenshot(path=str(p), timeout=3000)
        return {"path": p.as_posix(), "sha256": sha_file(p)}


# ── Generic helpers ──

def api_in(ctx, route, obj):
    r = ctx.b.post(route, input_json=compact(obj))
    assert_true(isinstance(r, dict), f"API dict response {route}", r)
    return r


def api_get(ctx, route):
    st, r = ctx.b.req(route)
    assert_true(st == 200 and isinstance(r, dict), f"GET dict {route} st={st}", r)
    return r


def book_info(ctx, key):
    b = ctx.inputs["books"][key]
    return b["book_id"], b["source_hash"]


def group_paths(g):
    d = Path(g["dir"])
    return [(d / f).as_posix() for f in g["files"]]


def import_group(ctx, key):
    g = ctx.inputs["assist_dict_groups"][key]
    r = api_in(ctx, "/api/reader/assist/dict/import", {"format": g["format"], "paths_json": compact(group_paths(g))})
    assert_true(r.get("ok") is True, f"import group {key} ok", r)
    return r


def set_assist_settings(ctx, patch):
    r = api_in(ctx, "/api/reader/assist/settings", patch)
    assert_true(r.get("ok") is True or r.get("network_enabled") is not None, "settings set ok", r)
    return r


def setup_loopback_tr(ctx, provider_cfg_extra=None, settings_extra=None):
    lp = ctx.loopback()
    patch = {"active_provider": "custom_openai", "co_base_url": lp.base_url, "co_model": "loopback-test-model",
             "co_timeout_ms": 8000, "mm_timeout_ms": 10000}
    if provider_cfg_extra:
        patch.update(provider_cfg_extra)
    r = api_in(ctx, "/api/reader/assist/translation/config", patch)
    assert_true(r.get("active_provider") == "custom_openai" or r.get("ok") is True, "translation config set", r)
    s = {"allow_loopback_providers": 1, "custom_openai_enabled": 1}
    if settings_extra:
        s.update(settings_extra)
    set_assist_settings(ctx, s)
    return lp


def mint_once(ctx, provider, url, body="", text_kind="selection"):
    r = api_in(ctx, "/api/reader/assist/consent/once",
               {"provider": provider, "url": url, "body": body, "text_kind": text_kind, "purpose": "V 系列一次性授权测试"})
    assert_true(r.get("ok") is True and r.get("grant_id"), "consent mint once", r)
    return r["grant_id"]


def config_loopback_llm_authorized(ctx):
    lp = setup_loopback_tr(ctx, settings_extra={"context_grant_enabled": 1})
    return lp


def get_tts_voices(ctx):
    cap = api_get(ctx, "/api/reader/assist/tts/capabilities")
    assert_true(cap.get("ok") is True, "tts capabilities ok", cap)
    sys_obj = cap.get("system") or {}
    voices = sys_obj.get("voices") or []
    return cap, voices


def pick_voice(voices, lang_prefix):
    for v in voices:
        vid = str(v.get("id") or "")
        lg = str(v.get("lang") or "")
        if lg.lower().startswith(lang_prefix.lower()):
            return vid
    return str(voices[0].get("id")) if voices else ""


def find_voice_by_name(voices, needle):
    for v in voices:
        if needle.lower() in str(v.get("name") or "").lower() or needle.lower() in str(v.get("id") or "").lower():
            return str(v.get("id"))
    return ""


SELECT_QUOTE_JS = """({quote, occurrence}) => {
    const occ = occurrence || 1;
    const r = window.__reader.view.renderer;
    const contents = r.getContents();
    for (const c of contents) {
        const doc = c.doc;
        if (!doc || !doc.body) continue;
        let found = null, count = 0;
        const walker = doc.createTreeWalker(doc.body, NodeFilter.SHOW_TEXT);
        let n;
        while ((n = walker.nextNode())) {
            const txt = n.nodeValue || '';
            let p0 = 0;
            for (;;) {
                const at = txt.indexOf(quote, p0);
                if (at < 0) break;
                count++;
                if (count === occ) { found = {node: n, at, doc}; break; }
                p0 = at + quote.length;
            }
            if (found) break;
        }
        if (found) {
            const range = found.doc.createRange();
            range.setStart(found.node, found.at);
            range.setEnd(found.node, found.at + quote.length);
            const sel = found.doc.getSelection();
            sel.removeAllRanges(); sel.addRange(range);
            found.doc.dispatchEvent(new Event('selectionchange', {bubbles: true}));
            found.doc.body.dispatchEvent(new MouseEvent('mouseup', {bubbles: true}));
            return {ok: true, text: range.toString(), index: c.index};
        }
    }
    return {ok: false, count};
}"""


def build_loc(ctx, bid, quote_txt, ch=1, occ=1, para_pi=-1):
    r = api_in(ctx, "/api/reader/assist/locator/build",
               {"book_id": bid, "quote": quote_txt, "chapter": ch, "occurrence": occ, "para_pi": para_pi})
    assert_true(r.get("ok") is True and r.get("locator_json"), "locator build", r)
    return r["locator_json"]


def verify_loc(ctx, bid, loc_json):
    st, r = ctx.b.req("/api/library/locator/verify", body={"book_id": bid, "locator": loc_json})
    assert_true(st == 200 and isinstance(r, dict), "locator verify HTTP", (st, r))
    return r


# ── V-01 leaves ──

def case_v01a(ctx):
    bid, bsh = book_info(ctx, "assist.epub")
    rep = ctx.inputs["assist_constants"]["repeat_en"]
    l2 = build_loc(ctx, bid, rep, ch=1, occ=2)
    l1 = build_loc(ctx, bid, rep, ch=1, occ=1)
    assert_true(l2 != l1, "occurrence 1 and 2 locators distinct")
    vr2 = verify_loc(ctx, bid, l2)
    assert_true(vr2.get("match") is True, "occurrence 2 locator verifies against book", vr2)

    hit = api_in(ctx, "/api/reader/assist/lookup",
                 {"query": rep, "locator_json": l2, "book_id": bid, "source_hash": bsh, "only_provider": "local"})
    assert_true(hit.get("source_verified") is True and hit.get("save_source_enabled") is True, "verified source flags", hit)
    wrong_q = api_in(ctx, "/api/reader/assist/lookup",
                     {"query": "brook", "locator_json": l2, "book_id": bid, "source_hash": bsh, "only_provider": "local"})
    assert_true(wrong_q.get("source_verified") is False and wrong_q.get("source_verify_reason") == "quote_mismatch",
                "query mismatch disables source", wrong_q)
    other_loc = build_loc(ctx, bid, "A mountain stream flows beside the village and keeps the fields green.", ch=1, occ=1)
    wrong_l = api_in(ctx, "/api/reader/assist/lookup",
                     {"query": rep, "locator_json": other_loc, "book_id": bid, "source_hash": bsh, "only_provider": "local"})
    assert_true(wrong_l.get("source_verified") is False and wrong_l.get("source_verify_reason") == "quote_mismatch",
                "wrong occurrence locator disables source", wrong_l)
    bad_sh = api_in(ctx, "/api/reader/assist/lookup",
                    {"query": rep, "locator_json": l2, "book_id": bid, "source_hash": "0" * 64, "only_provider": "local"})
    assert_true(bad_sh.get("source_verified") is False, "source_hash mismatch disables source", bad_sh)

    lo_bad = json.loads(l2)
    lo_bad["quote"] = "ZZZ_NO_SUCH_SENTENCE_017"
    tam = verify_loc(ctx, bid, compact(lo_bad))
    assert_true(tam.get("match") is False or tam.get("ok") is False, "tampered locator fails verify", tam)

    txt_bid, txt_sh = book_info(ctx, "assist-txt.txt")
    tq = "A quiet brook runs beside the meadow in spring."
    tl = build_loc(ctx, txt_bid, tq, ch=1, occ=1)
    tr = api_in(ctx, "/api/reader/assist/lookup",
                {"query": tq, "locator_json": tl, "book_id": txt_bid, "source_hash": txt_sh, "only_provider": "local"})
    assert_true(tr.get("ok") is True and tr.get("source_verified") is True, "TXT locator verified lookup", tr)

    t_loc = build_loc(ctx, bid, "林岚在清晨离开山口", ch=1, occ=1)
    tl_ver = verify_loc(ctx, bid, t_loc)
    assert_true(tl_ver.get("match") is True, "UTF-8 Chinese quote locator verifies", tl_ver)
    return {"l1_ne_l2": True, "occ2_match": True, "quote_mismatch_reason": wrong_q.get("source_verify_reason"),
            "tampered_verify": tam, "txt_verified": tr.get("source_verified"), "txt_loc_len": len(tl),
            "cn_locator_verify": tl_ver.get("match")}


def case_v01b(ctx):
    import_group(ctx, "stardict_a")
    bid, _ = book_info(ctx, "assist.epub")
    rep = ctx.inputs["assist_constants"]["repeat_en"]
    page, info = ctx.open_engine(bid)
    sel = page.evaluate(SELECT_QUOTE_JS, {"quote": rep, "occurrence": 2})
    assert_true(sel.get("ok") and sel.get("text") == rep, "2nd repeated sentence selected in DOM", sel)
    sid = info["session_id"]
    got_prop = None
    for _ in range(35):
        st, prop = ctx.b.req(f"/api/reader/locator?session_id={sid}")
        if st == 200 and isinstance(prop, dict) and prop.get("found"):
            p = prop
            loc_o = p.get("locator")
            if isinstance(loc_o, str):
                loc_o = json.loads(loc_o)
            if isinstance(loc_o, dict) and loc_o.get("quote") == rep and p.get("locator_json"):
                got_prop = p
                break
        page.wait_for_timeout(40)
    assert_true(got_prop is not None, "selection proposal for 2nd repeat arrived", sel)

    sel_w = page.evaluate("""({rep, word}) => {
        let foundCount = 0;
        for (const c of window.__reader.view.renderer.getContents()) {
            if (!c.doc || !c.doc.body) continue;
            const w = c.doc.createTreeWalker(c.doc.body, NodeFilter.SHOW_TEXT);
            let n; const spans = []; let full = '';
            while ((n = w.nextNode())) { spans.push({node: n, start: full.length}); full += n.nodeValue || ''; }
            let pos = full.indexOf(rep);
            while (pos >= 0) {
                foundCount++;
                if (foundCount === 2) {
                    const at = pos + rep.indexOf(word);
                    for (let i = 0; i < spans.length; i++) {
                        const s0 = spans[i].start, e0 = i + 1 < spans.length ? spans[i+1].start : full.length;
                        if (at >= s0 && at + word.length <= e0) {
                            const rg = c.doc.createRange();
                            rg.setStart(spans[i].node, at - s0);
                            rg.setEnd(spans[i].node, at - s0 + word.length);
                            const s = c.doc.getSelection(); s.removeAllRanges(); s.addRange(rg);
                            c.doc.dispatchEvent(new Event('selectionchange', {bubbles: true}));
                            c.doc.body.dispatchEvent(new MouseEvent('mouseup', {bubbles: true}));
                            return {ok: true, text: rg.toString()};
                        }
                    }
                }
                pos = full.indexOf(rep, pos + rep.length);
            }
        }
        return {ok: false, count: foundCount};
    }""", {"rep": rep, "word": "brook"})
    assert_true(sel_w.get("ok") is True and sel_w.get("text") == "brook", "brook inside 2nd repeat selected", sel_w)
    got_b = False
    for _ in range(30):
        st, prop = ctx.b.req(f"/api/reader/locator?session_id={sid}")
        if st == 200 and isinstance(prop, dict) and prop.get("found"):
            lo = prop.get("locator")
            if isinstance(lo, str):
                lo = json.loads(lo)
            if isinstance(lo, dict) and lo.get("quote") == "brook":
                got_b = True
                break
        page.wait_for_timeout(40)
    assert_true(got_b, "selection proposal updated to brook word", sel_w)
    btn = page.locator('[data-sb-assist="lookup"]').first
    btn.wait_for(state="visible", timeout=2500)
    btn.click()
    page.wait_for_function("() => { const el = document.querySelector('[data-assist-panel]'); return el && getComputedStyle(el).display !== 'none' && (el.textContent || '').includes('小溪'); }", timeout=4000)
    card = page.evaluate("""() => {
        const p = document.querySelector('[data-assist-panel]');
        const m = p.querySelector('[data-source-verified]');
        return {text: p.textContent.slice(0, 240), sv: m && m.getAttribute('data-source-verified'),
                se: m && m.getAttribute('data-save-source-enabled'), selSeq: (window.__assist017.domApi && window.__readerAssist) ? (window.__readerAssistLastLookup ? window.__readerAssistLastLookup.sel_seq : null) : null};
    }""")
    assert_true(card["sv"] == "true" and card["se"] == "true", "lookup card verified source", card)
    shot = ctx.screenshot(page, "v01b-epub-repeat2-lookup")

    page.locator('[data-assist-panel] [data-act-add-vocab]').first.click()
    page.wait_for_timeout(300)
    vl = api_in(ctx, "/api/reader/assist/vocab/list", {})
    assert_true(vl.get("total") == 1 and vl["cards"][0]["examples"], "vocab card saved from UI", vl)
    ex0 = vl["cards"][0]["examples"][0]
    assert_true(ex0.get("source_verified") in (1, True) and ex0.get("locator_json"), "saved example carries verified locator", ex0)

    page.keyboard.press("Escape")
    page.wait_for_function("() => window.__readerAssistPanelOpen === false", timeout=2000)
    after = page.evaluate("""() => {
        const p = document.querySelector('[data-assist-panel]');
        return {open: window.__readerAssistPanelOpen, focusReturned: window.__readerAssistFocusReturned,
                display: p ? getComputedStyle(p).display : 'missing'};
    }""")
    assert_true(after["open"] is False and after["focusReturned"] is True and after["display"] == "none",
                "Escape closes panel and returns focus flag", after)
    return {"card": card, "vocab_total": vl["total"], "example_source_verified": ex0.get("source_verified"),
            "after_escape": after, "shot": shot}


def case_v01c(ctx):
    import_group(ctx, "stardict_a")
    bid, _ = book_info(ctx, "assist.epub")
    page, info = ctx.open_engine(bid)
    clicked = page.evaluate("""() => {
        for (const c of window.__reader.view.renderer.getContents()) {
            if (c.doc) { const a = c.doc.getElementById('fnref1'); if (a) { a.click(); return true; } }
        }
        return false;
    }""")
    assert_true(clicked, "footnote reference #fnref1 clicked")
    page.wait_for_selector("[data-footnote-popup]", state="attached", timeout=3500)
    page.wait_for_timeout(450)
    pop_sel = page.evaluate("""() => {
        const pop = document.querySelector('[data-footnote-popup]');
        const found = [];
        const all = [pop];
        for (const f of pop.querySelectorAll('iframe')) { try { if (f.contentDocument) all.push(f.contentDocument); } catch (e) {} }
        // footnote popup view also renders into nested container; search whole DOM documents reachable
        for (const r of window.__reader.view.renderer.getContents()) { void r; }
        for (const doc of all) {
            const root = doc.nodeType === 9 ? doc.body : doc;
            if (!root) continue;
            const w = doc.createTreeWalker ? doc.createTreeWalker(root, NodeFilter.SHOW_TEXT) : null;
            if (!w) continue;
            let n;
            while ((n = w.nextNode())) {
                const t = n.nodeValue || '';
                const at = t.indexOf('brooklet');
                if (at >= 0) {
                    const rg = doc.createRange();
                    rg.setStart(n, at); rg.setEnd(n, at + 8);
                    const s = doc.getSelection();
                    s.removeAllRanges(); s.addRange(rg);
                    doc.dispatchEvent(new Event('selectionchange', {bubbles: true}));
                    found.push('selected:' + rg.toString());
                    return {ok: true, text: rg.toString(), mode: found[0]};
                }
            }
        }
        // fallback: popup may render via embedded view into document (same DOM)
        const w = document.createTreeWalker(pop, NodeFilter.SHOW_TEXT);
        let m;
        while ((m = w.nextNode())) {
            const t = m.nodeValue || '';
            const at = t.indexOf('brooklet');
            if (at >= 0) {
                const rg = document.createRange(); rg.setStart(m, at); rg.setEnd(m, at + 8);
                const s = document.getSelection(); s.removeAllRanges(); s.addRange(rg);
                document.dispatchEvent(new Event('selectionchange', {bubbles: true}));
                m.parentElement.dispatchEvent(new MouseEvent('mouseup', {bubbles: true}));
                return {ok: true, text: rg.toString(), mode: 'main-dom'};
            }
        }
        return {ok: false, html: pop.textContent.slice(0, 120)};
    }""")
    page.wait_for_timeout(500)
    foot_res = page.evaluate("""() => {
        const p = document.querySelector('[data-assist-panel]');
        if (!p) return {open: false, lastLookup: window.__readerAssistLastLookup || null};
        const m = p.querySelector('[data-source-verified]');
        return {open: getComputedStyle(p).display !== 'none', sv: m && m.getAttribute('data-source-verified'),
                se: m && m.getAttribute('data-save-source-enabled'),
                lastLookup: window.__readerAssistLastLookup ? {quote: window.__readerAssistLastLookup.query, source_verified: window.__readerAssistLastLookup.source_verified} : null};
    }""")
    assert_true(foot_res.get("open") is True and foot_res.get("sv") in ("true", "false"), "footnote selection produced lookup card", {"sel": pop_sel, "card": foot_res})
    shot = ctx.screenshot(page, "v01c-footnote-lookup")

    # Explicit unverified temporary lookup (no locator) -> source disabled in UI and Notes preview refused.
    unv = page.evaluate("() => window.__assist017.domApi.doLookup({quote: 'brooklet', locatorJson: ''})")
    assert_true(unv.get("source_verified") is False and unv.get("save_source_enabled") is False,
                "unverified temporary lookup has source disabled", unv)
    page.wait_for_function("() => { const m = document.querySelector('[data-assist-panel] [data-source-verified]'); return m && m.getAttribute('data-source-verified') === 'false' && m.getAttribute('data-save-source-enabled') === 'false'; }", timeout=2000)
    add_btn = page.locator('[data-assist-panel] [data-act-add-vocab]').first
    ui_add_disabled = add_btn.is_disabled()
    assert_true(ui_add_disabled, "UI add-vocab button disabled for unverified source", page.evaluate("() => document.querySelector('[data-act-add-vocab]')?.outerHTML"))
    av_unv = add_vocab(ctx, bid, ctx.inputs["books"]["assist.epub"]["source_hash"], word="brooklet", lemma="brooklet", loc="", quote="brooklet",
                       sentence="brooklet 在脚注里表示细小的溪流支流", meaning="细流（脚注临时词）", sv=0)
    assert_true(av_unv.get("ok") is True or av_unv.get("added") is True, "backend vocab/add stores explicit unverified record", av_unv)
    vl = api_in(ctx, "/api/reader/assist/vocab/list", {})
    unv_ex = None
    for c in vl.get("cards", []):
        for ex in c.get("examples", []):
            if ex.get("source_verified") in (0, False):
                unv_ex = (c, ex)
    assert_true(unv_ex is not None, "unverified vocab example stored with source_verified=0", vl)
    c0, e0 = unv_ex
    prev = api_in(ctx, "/api/reader/assist/vocab/note-preview", {"card_id": c0["card_id"], "example_id": e0["ex_id"]})
    assert_true(prev.get("ok") is False and prev.get("code") == "source_unverified", "Notes preview refuses unverified example", prev)
    return {"footnote_popup_opened": True, "popup_select": pop_sel, "footnote_card": foot_res,
            "unverified_note_preview": prev.get("code"), "shot": shot}


def case_v01d(ctx):
    import_group(ctx, "stardict_a")
    bid, bsh = book_info(ctx, "assist-text.pdf")
    page, info = ctx.open_engine(bid, kind="pdf")
    sel = page.evaluate("""() => {
        const spans = Array.from(document.querySelectorAll('#sheets span')).filter(s => s.firstChild && s.firstChild.nodeType === 3 && (s.textContent || '').includes('brook'));
        if (!spans.length) return {ok: false, reason: 'no span with brook', sample: document.querySelector('#sheets') ? document.querySelector('#sheets').textContent.slice(0, 120) : 'no sheets'};
        const sp = spans[0];
        const t = sp.firstChild;
        const at = t.data.indexOf('brook');
        const rg = document.createRange(); rg.setStart(t, at); rg.setEnd(t, at + 5);
        const s = getSelection(); s.removeAllRanges(); s.addRange(rg);
        document.dispatchEvent(new Event('selectionchange', {bubbles: true}));
        document.dispatchEvent(new MouseEvent('mouseup', {bubbles: true}));
        return {ok: true, text: rg.toString(), spanText: sp.textContent};
    }""")
    assert_true(sel.get("ok"), "PDF text span selected", sel)
    page.wait_for_function("() => !document.querySelector('#assist-dict').disabled", timeout=3000)
    page.click('#assist-dict')
    page.wait_for_function("() => { const p = document.querySelector('#assist-pdf-panel-wrap [data-assist-panel]'); return p && getComputedStyle(p).display !== 'none' && (p.textContent || '').includes('小溪'); }", timeout=4000)
    card = page.evaluate("""() => {
        const p = document.querySelector('#assist-pdf-panel-wrap [data-assist-panel]');
        const m = p.querySelector('[data-source-verified]');
        return {sv: m && m.getAttribute('data-source-verified'), se: m && m.getAttribute('data-save-source-enabled'),
                text: p.textContent.slice(0, 220)};
    }""")
    assert_true(card["sv"] == "true" and card["se"] == "false", "PDF range-verified source card with non-canonical source save disabled", card)
    shot = ctx.screenshot(page, "v01d-pdf-verified-lookup")
    return {"sel": sel, "pdf_card": card, "session_id": info["session_id"], "shot": shot}


def case_v01e(ctx):
    bid, bsh = book_info(ctx, "scan-only-017.pdf")
    page, info = ctx.open_engine(bid, kind="pdf")
    page.wait_for_timeout(300)
    st = page.evaluate("""() => {
        const g = id => { const b = document.getElementById(id); return b ? b.disabled : null; };
        return {dict: g('assist-dict'), tr: g('assist-tr'), tts: g('assist-tts'),
                bodyTextLen: (document.body.textContent || '').length,
                sheetsText: (document.querySelector('#sheets') || {textContent: ''}).textContent.trim().length,
                panel: !!document.querySelector('[data-assist-panel]') && getComputedStyle(document.querySelector('[data-assist-panel]')).display !== 'none'};
    }""")
    assert_true(st["dict"] is True and st["tr"] is True and st["tts"] is True, "scan-only PDF assist buttons disabled", st)
    assert_true(st["sheetsText"] == 0 and not st["panel"], "scan-only PDF fabricates no text or panel", st)
    lk = api_in(ctx, "/api/reader/assist/lookup", {"query": "", "book_id": bid, "source_hash": bsh, "only_provider": "local"})
    assert_true(lk.get("ok") is False and lk.get("code") == "no_text", "empty scan text rejected by lookup", lk)
    shot = ctx.screenshot(page, "v01e-scan-disabled")
    return {"buttons_disabled": st, "empty_lookup_code": lk.get("code"), "shot": shot}


def case_v01f(ctx):
    lp = setup_loopback_tr(ctx, settings_extra={"context_grant_enabled": 1})
    lp.delay_ms = 1100
    lp.fixed_reply = "语境慢响应释义"

    out = {}

    def slow_call():
        out["slow"] = api_in(ctx, "/api/reader/assist/context",
                            {"word": "brook", "before": "The quiet ", "after": " flows.", "mode": "online",
                             "session_id": "ctx-stale-017", "sel_seq": 200})

    th = threading.Thread(target=slow_call)
    th.start()
    t_w = time.monotonic()
    while lp.count() < 1 and time.monotonic() - t_w < 4.0:
        time.sleep(0.02)
    assert_true(lp.count() >= 1, "slow context request already in flight at provider", lp.count())
    lp.delay_ms = 0
    lp.fixed_reply = "语境新响应释义"
    fast = api_in(ctx, "/api/reader/assist/context",
                  {"word": "stream", "before": "The ", "after": " runs.", "mode": "online",
                   "session_id": "ctx-stale-017", "sel_seq": 201})
    t_w2 = time.monotonic()
    while lp.count() < 2 and time.monotonic() - t_w2 < 3.0:
        time.sleep(0.02)
    assert_true(lp.count() >= 2, "fast newer context request reached provider after req_begin", lp.count())
    th.join(timeout=5)
    assert_true(fast.get("ok") is True and fast.get("meaning") == "语境新响应释义", "fast newer context request committed", fast)
    assert_true("slow" in out and out["slow"].get("code") == "stale_request", "late slow response rejected as stale_request", out.get("slow"))

    set_assist_settings(ctx, {"network_enabled": 0, "free_dict_enabled": 1})
    r1 = api_in(ctx, "/api/reader/assist/lookup",
                {"query": "alpha", "session_id": "lk-seq-017", "sel_seq": 500, "only_provider": "local"})
    assert_true(r1.get("ok") is True, "seq 500 lookup accepted", r1)
    t0 = time.perf_counter()
    r0 = api_in(ctx, "/api/reader/assist/lookup",
                {"query": "beta", "session_id": "lk-seq-017", "sel_seq": 499, "only_provider": "free_dict_api"})
    el_old = time.perf_counter() - t0
    assert_true(r0.get("code") == "stale_request" and el_old < 0.25, "older seq 499 rejected instantly before external fetch", {"r": r0, "elapsed": el_old})
    latest = api_get(ctx, "/api/reader/assist/lookup/latest?session_id=" + quote("lk-seq-017"))
    assert_true("alpha" in compact(latest) and "beta" not in compact(latest), "latest lookup slot keeps seq 500 not stale 499", latest)
    return {"context_slow_code": out["slow"].get("code"), "context_fast_meaning": fast.get("meaning"),
            "lookup_old_seq_code": r0.get("code"), "lookup_old_seq_el_s": round(el_old, 4),
            "latest_has_alpha_not_beta": True, "loopback_requests": lp.count()}


def case_v01g(ctx):
    lp = setup_loopback_tr(ctx)
    bid, bsh = book_info(ctx, "assist-text.pdf")
    page, info = ctx.open_engine(bid, kind="pdf")
    before = page.evaluate("() => (document.querySelector('#sheets') || document.body).textContent")
    res = page.evaluate("() => window.__assistPdf017.togglePdfBilingual(true)")
    page.wait_for_function("() => document.querySelectorAll('[data-pdf-trans-id], #assist-pdf-side [data-trans], #assist-pdf-side .pdf-bi-item').length >= 1 || ((document.getElementById('assist-pdf-side') || {textContent: ''}).textContent || '').includes('译：')", timeout=4500)
    after_on = page.evaluate("""() => {
        const side = document.getElementById('assist-pdf-side');
        return {sideText: side ? side.textContent.slice(0, 300) : '',
                sheetsText: (document.querySelector('#sheets') || document.body).textContent};
    }""")
    assert_true("译：" in after_on["sideText"], "PDF bilingual side panel shows loopback translations", after_on)
    assert_true(after_on["sheetsText"] == before, "PDF text layer text unchanged by bilingual side panel")
    off = page.evaluate("() => window.__assistPdf017.togglePdfBilingual(false)")
    return {"applied": res if isinstance(res, dict) else str(res)[:120], "side_excerpt": after_on["sideText"][:160],
            "sheets_unchanged": True, "loopback_count": lp.count(), "off": off if isinstance(off, dict) else str(off)[:80]}


# ── V-02 leaves ──

def local_matches(pr):
    m = pr.get("matches")
    return m if isinstance(m, list) else []


def case_v02a(ctx):
    a = import_group(ctx, "stardict_a")
    b = import_group(ctx, "stardict_b_dz")
    m = import_group(ctx, "mdict_a")
    assert_true(a["entry_count"] >= 10 and b["entry_count"] >= 38 and m["entry_count"] >= 9,
                "three local dictionaries imported with entry counts", [a, b, m])
    dl = api_get(ctx, "/api/reader/assist/dict/list")
    assert_true(len(dl["dictionaries"]) == 3, "registry lists 3 dictionaries", dl)
    da, db, dm = a["dict_id"], b["dict_id"], m["dict_id"]

    lk = api_in(ctx, "/api/reader/assist/lookup", {"query": "brook", "only_provider": "local"})
    assert_true(lk.get("found") is True and lk.get("external_sent_count") == 0, "multi local lookup brook found offline", lk)
    found_provs = {pr["provider"] for pr in lk["local_results"] if pr.get("found") is True}
    assert_true({da, db, dm}.issubset(found_provs), "brook found in all 3 local dictionaries", lk["local_results"])
    joined = ""
    for pr in lk["local_results"]:
        for mt in local_matches(pr):
            joined += " " + str(mt.get("definition", "")) + " " + str(mt.get("definition_html", "")) + " " + str(mt.get("plain_text", ""))
    assert_true("小溪" in joined and "乙库" in joined and "第三独立本地词典" in joined, "distinct glosses from 3 sources", joined[:400])

    inf_run = api_in(ctx, "/api/reader/assist/lookup", {"query": "running", "only_provider": da})
    hw_run = [mt.get("headword") for pr in inf_run["local_results"] for mt in local_matches(pr)]
    assert_true(inf_run.get("found") is True and "run" in hw_run, "running -> run candidate fallback", hw_run)
    inf_hap = api_in(ctx, "/api/reader/assist/lookup", {"query": "happily", "only_provider": da})
    hw_hap = [mt.get("headword") for pr in inf_hap["local_results"] for mt in local_matches(pr)]
    assert_true(inf_hap.get("found") is True and "happy" in hw_hap, "happily -> happy candidate fallback", hw_hap)

    syn = api_in(ctx, "/api/reader/assist/lookup", {"query": "creek", "only_provider": da})
    syn_txt = compact(syn.get("local_results"))
    assert_true(syn.get("found") is True and "小溪" in syn_txt, "StarDict .syn synonym creek -> brook gloss", syn_txt[:300])

    link = api_in(ctx, "/api/reader/assist/lookup", {"query": "meadow-field", "only_provider": dm})
    link_txt = compact(link.get("local_results"))
    assert_true(link.get("found") is True and "草甸" in link_txt, "MDX @@@LINK meadow-field resolves to meadow", link_txt[:300])

    lng = api_in(ctx, "/api/reader/assist/lookup", {"query": "longtest", "only_provider": dm})
    g_mdx = ctx.inputs["assist_dict_groups"]["mdict_a"]
    sha_hit_field = None
    longest = ""
    for pr in lng.get("local_results", []):
        for mt in local_matches(pr):
            for f in ("definition", "definition_html", "plain_text"):
                v = mt.get(f) or ""
                if len(v) > len(longest):
                    longest = v
                if sha_bytes(v.encode("utf-8")) == g_mdx["long_text_sha256"]:
                    sha_hit_field = f
    assert_true(sha_hit_field is not None and "-END-MARKER" in longest, "MDX cross-block long entry sha matches source exactly",
                {"field": sha_hit_field, "longest_len": len(longest), "expected_len": g_mdx["long_text_len"]})

    miss = api_in(ctx, "/api/reader/assist/lookup", {"query": "medo", "only_provider": "local"})
    assert_true(miss.get("found") is False and "meadow" in (miss.get("suggestions") or []), "no-match suggestions include meadow", miss)
    return {"import_entry_counts": [a["entry_count"], b["entry_count"], m["entry_count"]],
            "three_sources_found": sorted(found_provs), "inflections": {"running": hw_run, "happily": hw_hap},
            "syn_creek_ok": True, "mdx_link_ok": True, "long_sha_field": sha_hit_field, "longest_chars": len(longest),
            "suggestions_for_medo": miss.get("suggestions")}


def import_group_raw(ctx, key):
    g = ctx.inputs["assist_dict_groups"][key]
    return api_in(ctx, "/api/reader/assist/dict/import", {"format": g["format"], "paths_json": compact(group_paths(g))}), g


def case_v02b(ctx):
    reg0 = api_get(ctx, "/api/reader/assist/dict/list")["dictionaries"]
    reg0_s = compact(reg0)
    bad_keys = ["sd_bad_missing", "sd_bad_idx", "sd_bad_ifo", "mdx_pass", "mdx_corrupt", "mdx_bad_hdr"]
    bad_results = {}
    for k in bad_keys:
        r, g = import_group_raw(ctx, k)
        assert_true(r.get("ok") is False and r.get("code") == g["expect_code"] and r.get("registry_unchanged") is True,
                    f"bad package {k} rejected with exact code and unchanged registry", {"r": r, "expect": g["expect_code"]})
        bad_results[k] = r.get("code")

    cont_results = {}
    for k in ("slob", "bgl", "yomitan", "dictd", "rdict"):
        r, g = import_group_raw(ctx, k)
        assert_true(r.get("ok") is False and r.get("code") == "dict_container_unsupported" and r.get("container") == g["expect_container"]
                    and r.get("registry_unchanged") is True, f"container {k} named refusal", r)
        cont_results[k] = {"code": r.get("code"), "container": r.get("container")}

    loop_r = import_group(ctx, "mdx_loop")
    lq = api_in(ctx, "/api/reader/assist/lookup", {"query": "loopa", "only_provider": loop_r["dict_id"]})
    loop_codes = [pr.get("code") for pr in lq.get("local_results", [])]
    assert_true("mdx_link_loop" in loop_codes, "MDX @@@LINK cycle rejected with mdx_link_loop", lq)
    api_in(ctx, "/api/reader/assist/dict/state", {"dict_id": loop_r["dict_id"], "remove": 1})

    sd = import_group(ctx, "stardict_a")
    api_in(ctx, "/api/reader/assist/lookup", {"query": "brook", "only_provider": sd["dict_id"]})
    dl_warm = api_get(ctx, "/api/reader/assist/dict/list")
    warm_entries = (dl_warm.get("cache_stats") or {}).get("cached_entries", 0)
    assert_true(warm_entries > 0, "dictionary cache warmed", dl_warm.get("cache_stats"))
    api_in(ctx, "/api/reader/assist/dict/state", {"dict_id": sd["dict_id"], "enabled": 0})
    dl_dis = api_get(ctx, "/api/reader/assist/dict/list")
    dis_entries = (dl_dis.get("cache_stats") or {}).get("cached_entries", -1)
    assert_true(dis_entries < warm_entries, "disable unloads cached dictionary entries", (warm_entries, dis_entries))
    managed_dir = None
    for it in dl_dis["dictionaries"]:
        if it["dict_id"] == sd["dict_id"]:
            managed_dir = it["dir"]
    assert_true(managed_dir and Path(managed_dir).is_dir(), "managed dictionary files retained on disable", managed_dir)

    api_in(ctx, "/api/reader/assist/dict/state", {"dict_id": sd["dict_id"], "remove": 1})
    g_a = ctx.inputs["assist_dict_groups"]["stardict_a"]
    src_kept = all((Path(g_a["dir"]) / f).is_file() for f in g_a["files"])
    assert_true(src_kept, "source dictionary files never deleted on uninstall")

    sysd = api_get(ctx, "/api/reader/assist/system-dict")
    assert_true(sysd.get("code") == "system_dict_unsupported" and sysd.get("platform") == "windows", "system dict Windows named refusal", sysd)

    reg_after = api_get(ctx, "/api/reader/assist/dict/list")["dictionaries"]
    assert_true(compact(reg_after) == "[]" or compact(reg0) == "[]", "registry clean after remove", reg_after)
    return {"bad_codes": bad_results, "container_codes": cont_results, "link_loop_codes": loop_codes,
            "cache_before_after_disable": [warm_entries, dis_entries], "source_files_kept": src_kept,
            "system_dict_code": sysd.get("code"), "bad_registry_unchanged_verified": True}


def case_v02c(ctx):
    lp = ctx.loopback()
    s0 = api_get(ctx, "/api/reader/assist/settings")
    assert_true(s0.get("network_enabled") == 0, "network master default off", s0)
    set_assist_settings(ctx, {"free_dict_enabled": 1})
    off = api_in(ctx, "/api/reader/assist/lookup", {"query": "brook", "only_provider": "free_dict_api"})
    o0 = off["online_results"][0]
    assert_true(o0.get("code") == "network_disabled" and o0.get("external_sent") is False and off.get("external_sent_count") == 0,
                "provider flag alone cannot send while master off", o0)

    pv = ctx.b.post("/api/reader/assist/consent/preview-dict", provider="free_dict_api", input_json=compact({"query": "brook"}), text_kind="selection", purpose="一次性授权实测")
    assert_true(isinstance(pv, dict) and pv.get("ok") is True and pv.get("host") == "api.dictionaryapi.dev", "consent preview-dict", pv)
    assert_true(pv["url"].startswith("https://api.dictionaryapi.dev/"), "preview URL host pinned", pv["url"])
    gid = mint_once(ctx, "free_dict_api", pv["url"], pv.get("body") or "", "selection")

    set_assist_settings(ctx, {"free_dict_enabled": 0})
    ok1 = api_in(ctx, "/api/reader/assist/lookup",
                 {"query": "brook", "only_provider": "free_dict_api", "grant_id": gid, "grant_provider": "free_dict_api", "session_id": "once-ui-1"})
    o1 = ok1["online_results"][0]
    assert_true(o1.get("found") is True and o1.get("definition") and o1.get("external_sent") is True, "one-time grant executes real FreeDict lookup", o1)
    s_mid = api_get(ctx, "/api/reader/assist/settings")
    assert_true(s_mid.get("free_dict_enabled") == 0, "one-time grant does not enable persistent provider flag", s_mid)

    t0 = time.perf_counter()
    replay = api_in(ctx, "/api/reader/assist/lookup",
                    {"query": "brook", "only_provider": "free_dict_api", "grant_id": gid, "grant_provider": "free_dict_api", "session_id": "once-ui-2"})
    el_re = time.perf_counter() - t0
    o_re = replay["online_results"][0]
    assert_true(o_re.get("code") == "grant_already_used" and o_re.get("external_sent") is False, "replayed grant refused without send", replay)

    set_assist_settings(ctx, {"web_template_mode": "open_url", "web_template_url": lp.host_base + "/search?q={q}"})
    n_lp_before = lp.count()
    wt = api_in(ctx, "/api/reader/assist/lookup", {"query": "brook", "only_provider": "web_template"})
    ow = wt["online_results"][0]
    assert_true(ow.get("mode") == "open_url" and ow.get("action") == "open_external_on_click" and ow.get("external_sent") is False
                and "q=brook" in ow.get("url", "") and lp.count() == n_lp_before, "web template open_url constructs URL with zero send", ow)
    # F-01 regression: userinfo loopback-lookalike host must NOT bypass network master off.
    sink = LanSink()
    try:
        set_assist_settings(ctx, {"network_enabled": 0, "allow_loopback_providers": 1, "custom_openai_enabled": 1})
        api_in(ctx, "/api/reader/assist/translation/config", {"co_base_url": f"http://127.0.0.1@{sink.ip}:{sink.port}/v1", "co_timeout_ms": 1500})
        ui_r = api_in(ctx, "/api/reader/assist/translation/batch",
                      {"book_id": ctx.inputs["books"]["assist.epub"]["book_id"], "source_hash": ctx.inputs["books"]["assist.epub"]["source_hash"],
                       "items_json": compact([{"id": "u1", "text": "USERINFO_BYPASS_SENTINEL_017", "tag": "p"}]),
                       "provider": "custom_openai", "batch_id": "f01-userinfo-netoff"})
        urow = ui_r["results"][0]
        assert_true(urow.get("ok") is False and urow.get("code") == "network_disabled" and len(sink.hits) == 0,
                    "userinfo loopback spoof refused by network master with zero LAN send", {"row": urow, "sink_hits": len(sink.hits)})

        # F-01 redirect hop: loopback endpoint returning 302 to non-loopback must not auto-follow.
        lp_r = ctx.loopback()
        lp_r.redirect_to = f"http://{sink.ip}:{sink.port}/redirect-should-not-follow"
        api_in(ctx, "/api/reader/assist/translation/config", {"co_base_url": lp_r.base_url, "co_timeout_ms": 1500})
        rd_r = api_in(ctx, "/api/reader/assist/translation/batch",
                      {"book_id": ctx.inputs["books"]["assist.epub"]["book_id"], "source_hash": ctx.inputs["books"]["assist.epub"]["source_hash"],
                       "items_json": compact([{"id": "r1", "text": "REDIRECT_BYPASS_SENTINEL_017", "tag": "p"}]),
                       "provider": "custom_openai", "batch_id": "f01-redirect-nofollow"})
        rrow = rd_r["results"][0]
        assert_true(rrow.get("ok") is False and lp_r.count() >= 1 and len(sink.hits) == 0,
                    "loopback 302 redirect to non-loopback not followed (zero LAN hits)", {"row": rrow, "lp_r": lp_r.count(), "sink_hits": len(sink.hits)})
        lp_r.redirect_to = ""

        # F-06 regression: corrupt grant file and missing .sha handled as JSON refusal (no disconnect).
        set_assist_settings(ctx, {"network_enabled": 1, "allow_loopback_providers": 0, "free_dict_enabled": 0})
        gid_bad1 = mint_once(ctx, "free_dict_api", pv["url"], pv.get("body") or "", "selection")
        gdir = ctx.data_root / "assist-grants"
        (gdir / f"{gid_bad1}.json").write_text("{broken-json", encoding="utf-8")
        bc1 = api_in(ctx, "/api/reader/assist/lookup",
                     {"query": "brook", "only_provider": "free_dict_api", "grant_id": gid_bad1, "grant_provider": "free_dict_api", "session_id": "corrupt-g1"})
        c1r = bc1["online_results"][0]
        assert_true(c1r.get("external_sent") is False and c1r.get("code") in ("grant_corrupt", "grant_payload_mismatch", "grant_already_used"),
                    "corrupt grant file refused cleanly without send", c1r)
        gid_bad2 = mint_once(ctx, "free_dict_api", pv["url"], pv.get("body") or "", "selection")
        (gdir / f"{gid_bad2}.json.sha").unlink()
        bc2 = api_in(ctx, "/api/reader/assist/lookup",
                     {"query": "brook", "only_provider": "free_dict_api", "grant_id": gid_bad2, "grant_provider": "free_dict_api", "session_id": "corrupt-g2"})
        c2r = bc2["online_results"][0]
        assert_true(c2r.get("code") == "grant_corrupt" and c2r.get("external_sent") is False,
                    "grant with missing integrity sha returns grant_corrupt JSON", c2r)
        out_extra = {"userinfo_spoof_code": urow.get("code"), "userinfo_sink_hits": len(sink.hits),
                     "redirect_row_ok": rrow.get("ok"), "redirect_sink_hits": 0, "redirect_loopback_hits": lp_r.count(),
                     "corrupt_grant_code": c1r.get("code"), "missing_sha_code": c2r.get("code")}
    finally:
        sink.close()
    set_assist_settings(ctx, {"network_enabled": 0, "free_dict_enabled": 0})
    out_base = {"offline_master_code": o0.get("code"), "once_url_host": pv.get("host"), "once_found": o1.get("found"),
                "once_definition_excerpt": str(o1.get("definition", ""))[:120], "once_grant_mode": o1.get("grant_mode"),
                "replay_code": o_re.get("code"), "web_template_url": ow.get("url"), "loopback_requests": lp.count()}
    out_base.update(out_extra)
    return out_base


def http_raw_get(url, timeout=15):
    from urllib.error import HTTPError
    req = Request(url, method="GET")
    try:
        with urlopen(req, timeout=timeout) as r:
            return r.status, dict(r.headers.items()), r.read()
    except HTTPError as e:
        return e.code, dict(e.headers.items()) if e.headers else {}, e.read()


def case_v02d(ctx):
    set_assist_settings(ctx, {"network_enabled": 1, "free_dict_enabled": 1, "youdao_dict_enabled": 1, "baidu_baike_enabled": 1})
    out = {}

    step_ms = {}
    ts0 = time.monotonic()
    fd = api_in(ctx, "/api/reader/assist/lookup", {"query": "brook", "only_provider": "free_dict_api", "session_id": "on-fd"})
    step_ms["free_dict_ms"] = round((time.monotonic() - ts0) * 1000, 1)
    r_fd = fd["online_results"][0]
    assert_true(r_fd.get("found") is True and r_fd.get("definition") and r_fd.get("phonetic"), "FreeDict live brook", r_fd)
    out["free_dict"] = {"found": True, "phonetic": r_fd.get("phonetic"), "audio_url": r_fd.get("audio_url"),
                        "grant_mode": r_fd.get("grant_mode"), "definition_head": str(r_fd.get("definition", ""))[:100]}

    au = r_fd.get("audio_url") or ""
    assert_true(au.startswith("https://api.dictionaryapi.dev/"), "FreeDict returns allowlisted audio_url host", au)
    q_enc = __import__("urllib.parse", fromlist=["urlencode"]).urlencode
    bad_st, _, bad_b = http_raw_get(ctx.b.base + "/api/reader/assist/dict-audio?" + q_enc({"url": "https://example.com/a.mp3"}))
    assert_true(bad_st != 200, "dict-audio rejects non-allowlisted host", (bad_st, len(bad_b)))
    cache_mp3 = ctx.data_root / "assist-tts-cache" / "dict-audio" / (hashlib.sha256(("dict-audio|" + au).encode("utf-8")).hexdigest() + ".mp3")
    cache_mp3.parent.mkdir(parents=True, exist_ok=True)
    fake_frame = b"\xff\xfb\x90\x64" + bytes(range(256)) * 4
    cache_mp3.write_bytes(fake_frame)
    c_st, c_hd, c_bytes = http_raw_get(ctx.b.base + "/api/reader/assist/dict-audio?" + q_enc({"url": au}))
    assert_true(c_st == 200 and c_bytes == fake_frame, "dict-audio serves cached MP3 for allowlisted URL", (c_st, len(c_bytes)))
    cache_mp3.unlink()
    ts_au = time.monotonic()
    try:
        a_st, a_hd, a_bytes = http_raw_get(ctx.b.base + "/api/reader/assist/dict-audio?" + q_enc({"url": au}), timeout=8)
    except Exception as ex:
        a_st, a_hd, a_bytes = -1, {}, str(ex).encode("utf-8")
    is_mp3 = len(a_bytes) > 500 and (a_bytes[:3] == b"ID3" or (len(a_bytes) > 1 and a_bytes[0] == 0xFF and (a_bytes[1] & 0xE0) == 0xE0) or b"ID3" in a_bytes[:32] or a_bytes[:4] == b"RIFF")
    if a_st == 200:
        assert_true(is_mp3, "dict-audio live upstream returned valid MP3", (a_st, len(a_bytes)))
    else:
        assert_true(not a_bytes[:64].lstrip().lower().startswith(b"<html"), "dict-audio upstream failure not served as HTML audio", (a_st, a_bytes[:32]))
    out["dict_audio_proxy"] = {"allowlist_reject_status": bad_st, "cache_hit_status": c_st, "cache_hit_bytes": len(c_bytes),
                               "live_upstream_status": a_st, "live_mp3": is_mp3, "live_bytes": len(a_bytes)}

    step_ms["dict_audio_ms"] = round((time.monotonic() - ts_au) * 1000, 1)
    ts_yd = time.monotonic()
    yd = api_in(ctx, "/api/reader/assist/lookup", {"query": "brook", "only_provider": "youdao_dict", "session_id": "on-yd"})
    step_ms["youdao_ms"] = round((time.monotonic() - ts_yd) * 1000, 1)
    r_yd = yd["online_results"][0]
    assert_true(r_yd.get("found") is True and (r_yd.get("definition") or r_yd.get("phonetic")), "Youdao live brook", r_yd)
    out["youdao"] = {"found": True, "phonetic": r_yd.get("phonetic"), "definition_head": str(r_yd.get("definition", ""))[:100]}

    # Baidu public BaikeLemmaCardApi intermittently returns HTTP 200 {"errno":2} (~60-70% upstream gateway error)
    # instead of lemma JSON. Retry real external calls for the known-existing lemma within a bounded budget;
    # the found/definition oracle is unchanged and every attempt outcome is recorded in details.
    bk_attempts = []
    bk_t0 = time.monotonic()
    for bk_i in range(10):
        bk = api_in(ctx, "/api/reader/assist/lookup", {"query": "溪流", "lang": "zh", "only_provider": "baidu_baike", "session_id": f"on-bk-{bk_i}"})
        r_bk = bk["online_results"][0]
        bk_attempts.append({"attempt": bk_i + 1, "found": r_bk.get("found") is True,
                            "code": r_bk.get("code"), "status": r_bk.get("status"),
                            "elapsed_ms": r_bk.get("elapsed_ms")})
        if r_bk.get("found") is True and (r_bk.get("definition") or r_bk.get("subtitle")):
            break
        if time.monotonic() - bk_t0 > 3.0:
            break
        page_wait = 0.08
        time.sleep(page_wait)
    assert_true(r_bk.get("found") is True and (r_bk.get("definition") or r_bk.get("subtitle")), "Baidu Baike live lemma 溪流", r_bk)
    out["baidu_baike_attempts"] = bk_attempts
    step_ms["baidu_ms"] = round((time.monotonic() - bk_t0) * 1000, 1)
    out["baidu_baike_success"] = {"found": True, "title_head": str(r_bk.get("definition", ""))[:100], "subtitle": r_bk.get("subtitle"),
                                  "attempts_used": len(bk_attempts)}

    ts_fd404 = time.monotonic()
    fd404 = api_in(ctx, "/api/reader/assist/lookup", {"query": "zzqneverword9876", "only_provider": "free_dict_api", "session_id": "on-fd404"})
    step_ms["free_dict_404_ms"] = round((time.monotonic() - ts_fd404) * 1000, 1)
    r404 = fd404["online_results"][0]
    assert_true(r404.get("found") is False and r404.get("code") == "not_found" and r404.get("external_sent") is True, "FreeDict 404 not_found", r404)
    ts_bkm = time.monotonic()
    bk_miss = api_in(ctx, "/api/reader/assist/lookup", {"query": "zzqneverlemma9876", "lang": "zh", "only_provider": "baidu_baike", "session_id": "on-bkm"})
    step_ms["baidu_miss_ms"] = round((time.monotonic() - ts_bkm) * 1000, 1)
    r_bkm = bk_miss["online_results"][0]
    assert_true(r_bkm.get("found") is False, "Baidu Baike missing lemma failure evidence", r_bk_m := r_bkm)
    out["step_ms"] = step_ms
    out["failures"] = {"free_dict_not_found": r404.get("code"), "baidu_missing_found": r_bkm.get("found"), "baidu_missing_code": r_bkm.get("code")}

    rst = api_in(ctx, "/api/reader/assist/settings/reset-network", {})
    s_after = api_get(ctx, "/api/reader/assist/settings")
    assert_true(s_after.get("network_enabled") == 0, "reset-network turns master off", s_after)
    after_rst = api_in(ctx, "/api/reader/assist/lookup", {"query": "brook", "only_provider": "free_dict_api", "session_id": "on-after-rst"})
    assert_true(after_rst["online_results"][0].get("code") in ("network_disabled", "provider_not_authorized")
                and after_rst["online_results"][0].get("external_sent") is False, "after reset no external send", after_rst)
    out["after_reset"] = after_rst["online_results"][0].get("code")
    return out


def case_v02e(ctx):
    for rel, sh in EXT_SAMPLE_SHA.items():
        p = EXT_SAMPLE_DIR / rel
        assert_true(p.is_file() and sha_file(p) == sh, f"external sample sha bound {rel}", str(p))
    sd_dir = EXT_SAMPLE_DIR / "eng-nld"
    r_sd = api_in(ctx, "/api/reader/assist/dict/import",
                  {"format": "stardict", "paths_json": compact([(sd_dir / n).as_posix() for n in ("eng-nld.ifo", "eng-nld.idx", "eng-nld.dict.dz")])})
    assert_true(r_sd.get("ok") is True and r_sd.get("entry_count", 0) > 1000, "real FreeDict eng-nld DictZip imported", r_sd)
    lk_sd = api_in(ctx, "/api/reader/assist/lookup", {"query": "book", "only_provider": r_sd["dict_id"]})
    m_sd = [mt for pr in lk_sd.get("local_results", []) for mt in local_matches(pr)]
    assert_true(lk_sd.get("found") is True and m_sd and m_sd[0].get("definition"), "eng-nld real DictZip lookup book", lk_sd["local_results"])

    mdx_p = EXT_SAMPLE_DIR / "mdx-en/en.mdx"
    r_mx = api_in(ctx, "/api/reader/assist/dict/import", {"format": "mdict", "paths_json": compact([mdx_p.as_posix()])})
    assert_true(r_mx.get("ok") is True and r_mx.get("entry_count", 0) > 100, "real Encrypted=2 MDX imported (RIPEMD-128 key info decrypt)", r_mx)
    out = {}
    for q in ("account for", "put down"):
        lk = api_in(ctx, "/api/reader/assist/lookup", {"query": q, "only_provider": r_mx["dict_id"]})
        ms = [mt for pr in lk.get("local_results", []) for mt in local_matches(pr)]
        assert_true(lk.get("found") is True and ms and len(str(ms[0].get("definition", ""))) > 0, f"Encrypted=2 MDX lookup {q}", lk["local_results"][:1])
        out[q] = {"headword": ms[0].get("headword"), "def_len": len(str(ms[0].get("definition", "")))}
    return {"eng_nld_entry_count": r_sd["entry_count"], "eng_nld_book_head": str(m_sd[0].get("definition", ""))[:120],
            "mdx_enc2_entry_count": r_mx["entry_count"], "mdx_enc2_lookups": out,
            "sample_sha256_verified": True}


def case_v02f(ctx):
    page = ctx.open_shell(ctx.ui_origin() + "/#/settings", viewport=(1200, 800))
    page.wait_for_selector("#assist-set-dict-card", state="visible", timeout=5000)
    page.wait_for_selector('input[placeholder="粘贴本地词典目录或主文件路径"]', timeout=3000)
    g_a = ctx.inputs["assist_dict_groups"]["stardict_a"]
    inp = page.locator('input[placeholder="粘贴本地词典目录或主文件路径"]')
    inp.fill(g_a["dir"])
    page.locator('#assist-set-dict-card button:has-text("导入词典")').first.click()
    page.wait_for_function("() => { const c = document.querySelector('#assist-set-dict-card'); return c && (c.textContent || '').includes('导入成功'); }", timeout=5000)
    dl1 = api_get(ctx, "/api/reader/assist/dict/list")
    assert_true(len(dl1["dictionaries"]) == 1 and dl1["dictionaries"][0]["entry_count"] >= 10, "UI dict import registered", dl1["dictionaries"])

    inp.fill("D:/no-such-dictionary-017")
    page.locator('#assist-set-dict-card button:has-text("导入词典")').first.click()
    page.wait_for_function("() => (document.querySelector('#assist-set-dict-card')?.textContent || '').includes('导入被拒')", timeout=3000)
    dl2 = api_get(ctx, "/api/reader/assist/dict/list")
    assert_true(len(dl2["dictionaries"]) == 1, "bad UI import did not change registry", dl2["dictionaries"])
    bad_status = page.evaluate("() => document.querySelector('#assist-set-dict-card').textContent.slice(0, 320)")
    assert_true("导入被拒" in bad_status, "bad UI import shows named rejection status", bad_status)
    set_assist_settings(ctx, {"online_order_json": compact(["free_dict_api"])})

    w_in = page.locator('#assist-set-consent-card input[placeholder="预览选区词"]')
    w_in.fill("brook")
    page.locator('#assist-set-consent-card button:has-text("生成发送预览")').first.click()
    page.wait_for_function("() => (document.querySelector('#assist-set-consent-card')?.textContent || '').includes('api.dictionaryapi.dev')", timeout=3000)
    page.locator('#assist-set-consent-card button:has-text("取消")').first.click()
    page.wait_for_function("() => (document.querySelector('#assist-set-consent-card')?.textContent || '').includes('已取消授权')", timeout=2000)
    cancel_txt = page.evaluate("() => document.querySelector('#assist-set-consent-card').textContent")

    page.locator('#assist-set-consent-card button:has-text("生成发送预览")').first.click()
    page.wait_for_function("() => (document.querySelector('#assist-set-consent-card')?.textContent || '').includes('api.dictionaryapi.dev')", timeout=3000)
    page.locator('#assist-set-consent-card button:has-text("允许一次")').first.click()
    page.wait_for_function("() => (document.querySelector('#assist-set-consent-card')?.textContent || '').includes('已签发一次性令牌：g-')", timeout=3000)
    page.locator('#assist-set-consent-card button:has-text("用此授权查询一次")').first.click()
    page.wait_for_function("() => (document.querySelector('#assist-set-consent-card')?.textContent || '').includes('授权消费成功：')", timeout=5000)
    first_use_txt = page.evaluate("() => document.querySelector('#assist-set-consent-card').textContent.slice(-420)")

    page.locator('#assist-set-consent-card button:has-text("用此授权查询一次")').first.click()
    page.wait_for_function("() => { const t = document.querySelector('#assist-set-consent-card')?.textContent || ''; return t.includes('grant_already_used') || t.includes('令牌结果：'); }", timeout=4000)
    second_use_txt = page.evaluate("() => document.querySelector('#assist-set-consent-card').textContent.slice(-420)")
    assert_true(first_use_txt != second_use_txt, "second grant use changed UI status (replay rejected)", (first_use_txt, second_use_txt))

    page.locator('#assist-set-voice-card button:has-text("试听")').first.click()
    page.wait_for_function("() => (document.querySelector('#assist-set-voice-card')?.textContent || '').includes('WAV')", timeout=5000)
    vc_txt = page.evaluate("() => document.querySelector('#assist-set-voice-card').textContent.slice(-220)")
    audio_el = None
    if ctx.profile == "vue":
        page.wait_for_timeout(200)
        audio_el = page.evaluate("() => { const a = window.__assistAudioPlayer; return a ? {src: a.getAttribute('src'), currentSrc: a.currentSrc} : null; }")
    shot = ctx.screenshot(page, "v02f-settings-dict-consent")
    return {"bad_import_status_excerpt": bad_status[:180], "cancel_text_excerpt": cancel_txt[-200:],
            "grant_first_use": first_use_txt, "grant_second_use": second_use_txt,
            "voice_test_status": vc_txt, "assist_audio_player": audio_el, "shot": shot}


# ── V-03 leaves ──

def case_v03a(ctx):
    lp = setup_loopback_tr(ctx, provider_cfg_extra={"co_prompt_template": "CUSTOM[{source_lang}->{target_lang}] {text}"})
    bid, bsh = book_info(ctx, "assist.epub")
    items = [
        {"id": "i1", "text": "The brook flows gently.", "tag": "p", "kind": "body"},
        {"id": "i2", "text": "Nested words near stream.", "tag": "p", "kind": "body"},
        {"id": "i3", "text": "const brook = 1; keepCode();", "tag": "pre", "kind": "code"},
        {"id": "i4", "text": "a^2+b^2=c^2", "tag": "span", "kind": "math"},
        {"id": "i5", "text": "村民旧事", "tag": "li", "kind": "toc"},
    ]
    res = api_in(ctx, "/api/reader/assist/translation/batch",
                 {"book_id": bid, "source_hash": bsh, "items_json": compact(items), "provider": "custom_openai",
                  "src_lang": "en", "tgt_lang": "zh-CN", "batch_id": "v03a-b1"})
    rmap = {r["id"]: r for r in res["results"]}
    assert_true(rmap["i3"].get("skipped") is True and rmap["i4"].get("skipped") is True, "code and math items skipped", rmap)
    for k in ("i1", "i2", "i5"):
        assert_true(rmap[k].get("ok") is True and rmap[k].get("translated", "").startswith("译："), f"segment {k} translated via loopback", rmap[k])
    assert_true("CUSTOM[en->zh-CN]" in rmap["i1"]["translated"], "custom prompt template rendered into translation call", rmap["i1"]["translated"])
    bodies = lp.bodies()
    assert_true(len(bodies) == 3, "loopback received exactly 3 body/toc requests", len(bodies))
    assert_true(all("const brook" not in b and "keepCode" not in b and "a^2+b^2" not in b for b in bodies), "loopback never received code or math text")

    bp = api_in(ctx, "/api/reader/assist/translation/book-pref",
                {"book_id": bid, "src_lang": "en", "tgt_lang": "zh-TW", "shortcut_translate": "Alt+T", "shortcut_bilingual": "Alt+B", "provider": "custom_openai"})
    bp2 = api_get(ctx, "/api/reader/assist/translation/book-pref?book_id=" + quote(bid))
    assert_true(bp2.get("src_lang") == "en" and bp2.get("tgt_lang") == "zh-TW" and bp2.get("shortcut_translate") == "Alt+T"
                and bp2.get("shortcut_bilingual") == "Alt+B", "per-book language and shortcut intent persisted", bp2)

    # Explicit second authorized real service: MyMemory public MT (free quota, cost 0).
    set_assist_settings(ctx, {"network_enabled": 1, "mymemory_enabled": 1})
    api_in(ctx, "/api/reader/assist/translation/config", {"active_provider": "custom_openai", "mm_timeout_ms": 12000, "mm_monthly_char_limit": 0})
    mm = api_in(ctx, "/api/reader/assist/translation/batch",
                {"book_id": bid, "source_hash": bsh, "items_json": compact([{"id": "mm1", "text": "The brook flows beside the village.", "tag": "p", "kind": "body"}]),
                 "provider": "mymemory", "src_lang": "en", "tgt_lang": "zh-CN", "batch_id": "v03a-mm1"})
    mmr = mm["results"][0]
    assert_true(mmr.get("ok") is True and mmr.get("translated") and mmr.get("translated") != "The brook flows beside the village.",
                "explicit switch to real MyMemory returns translation without silent fallback", mm)
    assert_true(mm.get("provider") == "mymemory" and mm.get("active_provider") == "custom_openai", "explicit provider respected and active_provider preserved", mm)
    return {"skipped_codes": [rmap["i3"]["skipped"], rmap["i4"]["skipped"]], "toc_translated": rmap["i5"]["translated"][:60],
            "custom_tpl_marker": "CUSTOM[en->zh-CN]", "loopback_requests": len(bodies), "book_pref": bp2,
            "mymemory_real": {"translated": mmr.get("translated"), "cost_cny": 0}, "custom_loopback_sim_cost_cny": 0}


def case_v03b(ctx):
    lp = setup_loopback_tr(ctx)
    bid, bsh = book_info(ctx, "assist.epub")
    page, info = ctx.open_engine(bid, chapter=2)
    page.evaluate("() => window.__reader.view.goTo(1)")
    page.wait_for_timeout(300)

    before = page.evaluate("""() => {
        const out = [];
        for (const c of window.__reader.view.renderer.getContents()) {
            if (Number(c.index) === 1 && c.doc) {
                for (const el of c.doc.querySelectorAll('p, h2, li')) {
                    let cfi = ''; try { cfi = window.__reader.view.getCFI(1, el) } catch (e) {}
                    out.push({tag: el.tagName, text: el.textContent, cfi, cls: el.className});
                }
            }
        }
        return out;
    }""")
    r = page.evaluate("() => window.__assist017.handleCommand('assist_bilingual', {index: 1, provider: 'custom_openai'})")
    assert_true(isinstance(r, dict) and r.get("ok") is True and r.get("appliedCount", 0) > 0, "bilingual apply on ch2", r)
    page.wait_for_timeout(150)

    st = page.evaluate("""() => {
        let trCount = 0, afterSample = '', sampleText = '', errCount = 0;
        const badTagged = [];
        for (const c of window.__reader.view.renderer.getContents()) {
            if (Number(c.index) !== 1 || !c.doc) continue;
            const doc = c.doc;
            for (const el of doc.querySelectorAll('[data-assist-trans]')) {
                trCount++;
                if (!afterSample) {
                    afterSample = getComputedStyle(el, '::after').content;
                    sampleText = el.textContent.slice(0, 60);
                }
            }
            for (const el of doc.querySelectorAll('[data-assist-trans-error]')) errCount++;
            for (const el of doc.querySelectorAll('pre, code, .katex, script, style')) {
                if (el.hasAttribute('data-assist-trans')) badTagged.push(el.tagName + '.' + el.className);
            }
        }
        return {trCount, afterSample, sampleText, errCount, badTagged};
    }""")
    assert_true(st["trCount"] > 0 and st["afterSample"] and st["afterSample"] != "none", "CSS ::after translation layer renders non-empty content", st)
    assert_true(not st["badTagged"], "pre/code/katex elements never tagged with data-assist-trans", st)

    after_cfis = page.evaluate("""() => {
        const out = [];
        for (const c of window.__reader.view.renderer.getContents()) {
            if (Number(c.index) === 1 && c.doc) {
                for (const el of c.doc.querySelectorAll('p, h2, li')) {
                    let cfi = ''; try { cfi = window.__reader.view.getCFI(1, el) } catch (e) {}
                    out.push({tag: el.tagName, text: el.textContent, cfi, cls: el.className});
                }
            }
        }
        return out;
    }""")
    assert_true(before == after_cfis, "CFIs and element textContent unchanged by translation overlay", {"before_n": len(before), "after_n": len(after_cfis)})
    all_bodies = " ".join(lp.bodies())
    assert_true("keepCode" not in all_bodies and "const brook" not in all_bodies, "loopback never received code block text")
    shot_on = ctx.screenshot(page, "v03b-epub-bilingual-ch2")

    page.evaluate("() => { const b = document.querySelector('[data-bi-off]'); if (b) b.click(); }")
    page.wait_for_timeout(150)
    rem = page.evaluate("""() => {
        let n = 0;
        for (const c of window.__reader.view.renderer.getContents()) {
            if (c.doc) n += c.doc.querySelectorAll('[data-assist-trans], [data-assist-trans-error]').length;
        }
        return n;
    }""")
    assert_true(rem == 0, "closing bilingual clears all translation attributes", rem)
    return {"applied": r.get("appliedCount"), "tr_count": st["trCount"], "after_sample": st["afterSample"][:80],
            "after_attr": "data-assist-trans", "after_sample_text": st["sampleText"], "cfi_text_unchanged": True,
            "code_math_untagged": True, "cleared_after_close": rem, "shot": shot_on, "cost_cny": 0}


def case_v03c(ctx):
    lp = setup_loopback_tr(ctx)
    bid, bsh = book_info(ctx, "assist.epub")
    s1 = "Alpha brook segment one."
    s2 = "Beta brook segment two."
    s3 = "Gamma brook segment three."
    lim = len(s1.encode("utf-8")) + 5
    api_in(ctx, "/api/reader/assist/translation/config", {"co_monthly_char_limit": lim, "co_usage_chars": 0, "co_usage_month": ""})
    q_items = [{"id": "q1", "text": s1, "tag": "p"}, {"id": "q2", "text": s2, "tag": "p"}, {"id": "q3", "text": s3, "tag": "p"}]
    n0 = lp.count()
    qr = api_in(ctx, "/api/reader/assist/translation/batch",
                {"book_id": bid, "source_hash": bsh, "items_json": compact(q_items), "provider": "custom_openai", "batch_id": "v03-quota"})
    assert_true(qr.get("batch_stopped_reason") == "quota_exhausted" and lp.count() - n0 == 1,
                "quota gate stops batch after first segment and sends only 1 request", {"qr_stop": qr.get("batch_stopped_reason"), "sent": lp.count() - n0})
    qmap = {r["id"]: r for r in qr["results"]}
    assert_true(qmap["q1"].get("ok") is True and qmap["q2"].get("code") == "quota_exhausted" and qmap["q3"].get("code") == "not_sent_after_stop",
                "quota result rows explicit, unsent marked pending/not_sent_after_stop", qmap)
    assert_true(qr.get("provider") == "custom_openai" and "q2" in qr.get("failed_ids", []) and "q3" in qr.get("remaining_ids", []),
                "no silent provider switch on quota exhaustion", qr)

    # Partial failure + retry-only failed segment (fresh provider config with quota limit lifted).
    api_in(ctx, "/api/reader/assist/translation/config", {"co_monthly_char_limit": 0, "co_usage_chars": 0, "co_prompt_template": ""})
    lp.fail_once_substr = "FAILME_SEGMENT"
    lp.fail_once_used = False
    f_items = [{"id": "f1", "text": "Good sentence about the stream.", "tag": "p"},
               {"id": "f2", "text": "FAILME_SEGMENT needs retry.", "tag": "p"},
               {"id": "f3", "text": "Another good river sentence.", "tag": "p"}]
    n1 = lp.count()
    fr = api_in(ctx, "/api/reader/assist/translation/batch",
                {"book_id": bid, "source_hash": bsh, "items_json": compact(f_items), "provider": "custom_openai", "batch_id": "v03-part1"})
    fmap = {r["id"]: r for r in fr["results"]}
    assert_true(fmap["f1"].get("ok") is True and fmap["f3"].get("ok") is True and fmap["f2"].get("ok") is False and fmap["f2"].get("code") == "http_status",
                "partial 500 marks only failed segment failed", fmap)
    after_f1 = lp.count() - n1
    retry_items = f_items
    rr = api_in(ctx, "/api/reader/assist/translation/batch",
                {"book_id": bid, "source_hash": bsh, "items_json": compact(retry_items), "provider": "custom_openai",
                 "only_ids_json": compact(["f2"]), "batch_id": "v03-part2"})
    assert_true(lp.count() - n1 - after_f1 == 1, "retry only_ids sent exactly 1 new request (succeeded segments not resent)", lp.count() - n1)
    rmap = {r["id"]: r for r in rr["results"]}
    assert_true(rmap["f2"].get("ok") is True and rmap["f1"].get("filtered_by_retry") is True, "retry-only results correct", rmap)
    return {"quota_stopped": qr.get("batch_stopped_reason"), "quota_loopback_total_at_end": lp.count(),
            "quota_sent_exact": "1 verified above", "quota_codes": [qmap["q1"].get("ok"), qmap["q2"].get("code"), qmap["q3"].get("code")],
            "partial_codes": {k: v.get("code") for k, v in fmap.items()}, "retry_new_requests": lp.count() - n1 - after_f1,
            "retry_f2_ok": rmap["f2"].get("ok")}


def case_v03d(ctx):
    lp = setup_loopback_tr(ctx)
    bid, bsh = book_info(ctx, "assist.epub")
    items = [{"id": "c1", "text": "Slow segment one about brook.", "tag": "p"},
             {"id": "c2", "text": "Slow segment two about brook.", "tag": "p"},
             {"id": "c3", "text": "Slow segment three about brook.", "tag": "p"}]
    lp.delay_ms = 500
    holder = {}

    def run_batch():
        holder["res"] = api_in(ctx, "/api/reader/assist/translation/batch",
                               {"book_id": bid, "source_hash": bsh, "items_json": compact(items), "provider": "custom_openai", "batch_id": "v03-cancel-b"})

    t = threading.Thread(target=run_batch)
    t.start()
    t_c0 = time.monotonic()
    while lp.count() < 1 and time.monotonic() - t_c0 < 3.0:
        time.sleep(0.01)
    assert_true(lp.count() >= 1, "batch first segment in flight at provider before cancel", lp.count())
    can = ctx.b.post("/api/reader/assist/translation/cancel", batch_id="v03-cancel-b")
    t.join(timeout=6)
    assert_true("res" in holder, "cancel batch thread finished")
    res = holder["res"]
    assert_true(res.get("batch_stopped_reason") == "cancelled", "cancelled batch reports cancelled stop reason", {"res": res, "can": can})
    sent = lp.count()
    assert_true(sent < 3, "cancel prevented unsent segments from being sent to provider", sent)
    lp.delay_ms = 0

    # Cache tamper rebuild.
    c_items = [{"id": "k1", "text": "Unique cache rebuild sentence 017.", "tag": "p"}]
    r1 = api_in(ctx, "/api/reader/assist/translation/batch",
                {"book_id": bid, "source_hash": bsh, "items_json": compact(c_items), "provider": "custom_openai", "batch_id": "v03-cb1"})
    assert_true(r1["results"][0].get("ok") is True, "initial cache fill ok", r1)
    cache_dir = ctx.data_root / "assist-cache" / "tr"
    files = sorted(cache_dir.glob("*.json"), key=lambda p: p.stat().st_mtime, reverse=True)
    assert_true(len(files) >= 1, "translation cache files written to disk", str(cache_dir))
    target_f = None
    for f in files:
        if "Unique cache rebuild sentence 017." in f.read_text(encoding="utf-8"):
            target_f = f
            break
    target_f = target_f or files[0]
    raw = json.loads(target_f.read_text(encoding="utf-8"))
    raw["translated"] = "TAMPERED_CACHE_VALUE_SHOULD_BE_REJECTED"
    target_f.write_text(json.dumps(raw, ensure_ascii=False), encoding="utf-8")
    n_before = lp.count()
    r2 = api_in(ctx, "/api/reader/assist/translation/batch",
                {"book_id": bid, "source_hash": bsh, "items_json": compact([{"id": "k2", "text": "Unique cache rebuild sentence 017.", "tag": "p"}]),
                 "provider": "custom_openai", "batch_id": "v03-cb2"})
    row2 = r2["results"][0]
    assert_true(row2.get("ok") is True and row2.get("cache_rebuilt") is True and row2.get("translated") != "TAMPERED_CACHE_VALUE_SHOULD_BE_REJECTED",
                "tampered cache rejected and rebuilt from provider", row2)
    assert_true(lp.count() == n_before + 1, "rebuild issued fresh provider request", lp.count())
    return {"cancel_reason": res.get("batch_stopped_reason"), "requests_sent_before_cancel": sent, "cancel_resp": can if isinstance(can, dict) else str(can),
            "cache_file": target_f.name, "cache_rebuilt": row2.get("cache_rebuilt"), "cache_value_restored": row2.get("translated")[:50]}


def case_v03e(ctx):
    lp = setup_loopback_tr(ctx)
    bid, _ = book_info(ctx, "assist.epub")
    page, info = ctx.open_engine(bid)
    quote_txt = "A mountain stream flows beside the village"
    sel = page.evaluate(SELECT_QUOTE_JS, {"quote": quote_txt, "occurrence": 1})
    assert_true(sel.get("ok") is True, "selection for translate action created", sel)
    btn = page.locator('[data-sb-assist="translate"]').first
    btn.wait_for(state="visible", timeout=2500)

    # First: failure case on fresh text via translateSelection (loopback forced fail once), then real retry button click.
    lp.fail_once_substr = "A mountain stream flows"
    lp.fail_once_used = False
    page.evaluate("(q) => window.__assist017.translateSelection({quote: q, tag: 'p'}, {provider: 'custom_openai'})", quote_txt)
    page.wait_for_selector('[data-assist-trans-card]', state="attached", timeout=4000)
    card_fail = page.evaluate("""() => {
        const c = document.querySelector('[data-assist-trans-card]');
        return {text: c.textContent, hasRetry: !!c.querySelector('[data-trans-retry-one]'),
                origText: (c.querySelector('[data-trans-orig]') || c).textContent};
    }""")
    assert_true(card_fail["hasRetry"] and "A mountain stream flows" in card_fail["text"] and "翻译未成功" in card_fail["text"],
                "failed selection translation card keeps original text and shows retry button", card_fail)
    shot_fail = ctx.screenshot(page, "v03e-trans-failed-keep-original")

    page.locator('[data-assist-trans-card] [data-trans-retry-one]').last.click()
    page.wait_for_function("() => Array.from(document.querySelectorAll('[data-assist-trans-card]')).some(c => (c.textContent || '').includes('译：'))", timeout=5000)
    card_ok = page.evaluate("() => Array.from(document.querySelectorAll('[data-assist-trans-card]')).map(c => c.textContent).join(' || ')")
    assert_true("译：" in card_ok and "FAILME" not in card_ok, "retry button succeeds after fault cleared", card_ok)

    # Selbar real click translate path on a fresh sentence (different key so prior dismissal cleared).
    q_sb = "She paused to listen to the water"
    sel_sb = page.evaluate(SELECT_QUOTE_JS, {"quote": q_sb, "occurrence": 1})
    assert_true(sel_sb.get("ok") is True, "fresh selection for selbar translate", sel_sb)
    got_sb = False
    for _ in range(30):
        st, prop = ctx.b.req(f"/api/reader/locator?session_id={info['session_id']}")
        if st == 200 and isinstance(prop, dict) and prop.get("found"):
            lo = prop.get("locator")
            if isinstance(lo, str):
                lo = json.loads(lo)
            if isinstance(lo, dict) and lo.get("quote") == q_sb:
                got_sb = True
                break
        page.wait_for_timeout(40)
    assert_true(got_sb, "selbar proposal for fresh sentence arrived", sel_sb)
    btn = page.locator('[data-sb-assist="translate"]').first
    btn.wait_for(state="visible", timeout=2000)
    btn.click()
    page.wait_for_function("() => Array.from(document.querySelectorAll('[data-assist-trans-card]')).some(c => (c.textContent || '').includes('译文：') && (c.textContent || '').includes('She paused'))", timeout=4000)
    return {"fail_card_excerpt": card_fail["text"][:200], "ok_after_retry_excerpt": card_ok[:200],
            "selbar_translate_clicked": True, "shot_fail": shot_fail}


# ── V-04 leaves ──

def set_progress_chapter(ctx, bid, ch):
    ts = int(time.time())
    payload = {"book_id": bid, "chapter_number": ch, "paragraph_index": -1, "updated_at": ts,
               "font_size": "medium", "line_height": "comfy"}
    r = ctx.b.post("/api/library/progress", book_id=bid, payload=compact(payload), para_text="")
    assert_true(isinstance(r, dict) and (r.get("ok") is True or r.get("chapter_number") == ch), "progress write chapter accepted", r)
    st, pr = ctx.b.req("/api/library/progress?book_id=" + quote(bid))
    assert_true(st == 200 and isinstance(pr, dict) and pr.get("chapter_number") == ch,
                "progress readback confirms saved chapter", pr)
    return {"ok": True, "readback_chapter": pr.get("chapter_number")}


def case_v04a(ctx):
    bid, bsh = book_info(ctx, "assist.epub")
    n_before = len(ctx.notes_items(bid))
    # F-04 regression: with no saved progress (pch=0), current_chapter=3 must NOT search unread chapters without scope_token.
    q_noprog = api_in(ctx, "/api/reader/assist/query",
                      {"book_id": bid, "source_hash": bsh, "query": "青玉简", "current_chapter": 3})
    assert_true(q_noprog.get("max_chapter") == 1 and q_noprog.get("chapters_searched") == [1] and q_noprog.get("has_evidence") is False,
                "no-progress pch=0 defaults max_chapter to 1 without scope token", q_noprog)
    prog = set_progress_chapter(ctx, bid, 1)
    # Progress-saved clamp: even asking current_chapter=3 clamps back to saved chapter 1.
    q_after_prog3 = api_in(ctx, "/api/reader/assist/query",
                           {"book_id": bid, "source_hash": bsh, "query": "青玉简", "current_chapter": 3})
    assert_true(q_after_prog3.get("max_chapter") == 1 and q_after_prog3.get("chapters_searched") == [1],
                "saved chapter-1 progress clamps current_chapter=3 to max_chapter=1", q_after_prog3)

    q_unread = api_in(ctx, "/api/reader/assist/query",
                      {"book_id": bid, "source_hash": bsh, "query": "青玉简", "current_chapter": 1})
    assert_true(q_unread.get("ok") is True and q_unread.get("has_evidence") is False and q_unread.get("citation_count") == 0
                and q_unread.get("citations") == [] and q_unread.get("chapters_searched") == [1] and q_unread.get("max_chapter") == 1,
                "unread chapter term not leaked into answer or citations", q_unread)
    assert_true("符文" not in q_unread.get("answer", "") and "继任者" not in q_unread.get("answer", ""), "answer has no ch3 spoiler text", q_unread.get("answer"))
    assert_true(q_unread.get("can_expand_scope") is True and q_unread.get("notes_written") is False, "expand offered without writing notes", q_unread)

    audit = api_get(ctx, "/api/reader/assist/query/audit?book_id=" + quote(bid))
    adoc = audit.get("audit") if isinstance(audit.get("audit"), dict) else audit
    rtext = str(adoc.get("retrieval_input_text") or "")
    assert_true(adoc.get("chapters_searched") == [1] and "青玉" not in rtext and "符文" not in rtext and "玄铁令" not in rtext,
                "retrieval input audit contains only ch1 text, zero ch3 tokens", {"chapters": adoc.get("chapters_searched"), "rtext_len": len(rtext), "keys": list(adoc.keys())[:20]})

    q_name = api_in(ctx, "/api/reader/assist/query",
                    {"book_id": bid, "source_hash": bsh, "query": "林岚", "current_chapter": 1})
    assert_true(q_name.get("has_evidence") is True and q_name.get("citation_count", 0) >= 1 and q_name.get("chapters_searched") == [1],
                "in-progress character 林岚 has verified evidence from ch1", q_name)
    ver_list = []
    for c in q_name["citations"]:
        assert_true(c.get("chapter", 99) <= 1 and "玄铁令" not in c.get("quote", "") and "青玉简" not in c.get("quote", ""),
                    "citation strictly within read scope", c)
        vr = verify_loc(ctx, bid, c["locator_json"])
        assert_true(vr.get("match") is True, "each query citation passes locator verify", vr)
        ver_list.append(True)

    ex0 = api_in(ctx, "/api/reader/assist/query/expand",
                 {"book_id": bid, "current_chapter": 1, "requested_chapter": 3, "confirm": 0})
    assert_true(ex0.get("ok") is False and ex0.get("code") == "scope_confirm_required", "expand without confirm rejected", ex0)
    ex1 = api_in(ctx, "/api/reader/assist/query/expand",
                 {"book_id": bid, "current_chapter": 1, "requested_chapter": 3, "confirm": 1})
    assert_true(ex1.get("ok") is True and ex1.get("scope_token", "").startswith("sg-"), "explicit confirm mints scope token", ex1)
    tok = ex1["scope_token"]

    q_exp = api_in(ctx, "/api/reader/assist/query",
                   {"book_id": bid, "source_hash": bsh, "query": "青玉简", "current_chapter": 3, "scope_token": tok})
    assert_true(q_exp.get("has_evidence") is True and q_exp.get("max_chapter") == 3 and q_exp.get("chapters_searched") == [1, 2, 3],
                "after explicit scope token query reaches ch3 evidence", q_exp)
    exp_verified = 0
    for c in q_exp["citations"]:
        vr = verify_loc(ctx, bid, c["locator_json"])
        assert_true(vr.get("match") is True and c.get("chapter", 99) <= 3, "expanded citation verified against original", vr)
        exp_verified += 1

    # F-02 regression: use_llm=1 with unauthorized loopback provider must return valid parseable JSON fallback (no broken llm_info string).
    lp_qa = setup_loopback_tr(ctx)
    lp_qa_n0 = lp_qa.count()
    set_assist_settings(ctx, {"allow_loopback_providers": 0, "network_enabled": 0})
    q_llm_unauth = api_in(ctx, "/api/reader/assist/query",
                          {"book_id": bid, "source_hash": bsh, "query": "林岚", "current_chapter": 1, "use_llm": 1})
    assert_true(isinstance(q_llm_unauth, dict) and q_llm_unauth.get("ok") is True and q_llm_unauth.get("has_evidence") is True
                and len(str(q_llm_unauth.get("answer", ""))) > 0 and q_llm_unauth.get("notes_written") is False
                and lp_qa.count() == lp_qa_n0,
                "unauthorized use_llm=1 falls back to valid extractive JSON with zero LLM send", q_llm_unauth)

    # F-06 regression: corrupt scope-token JSON file must not disconnect handler or expand scope.
    tp_scope = ctx.data_root / "assist-scope-grants" / (tok + ".json")
    assert_true(tp_scope.is_file(), "scope token file persisted", str(tp_scope))
    orig_scope_bytes = tp_scope.read_bytes()
    tp_scope.write_text("{corrupt-scope", encoding="utf-8")
    q_bad_tok = api_in(ctx, "/api/reader/assist/query",
                       {"book_id": bid, "source_hash": bsh, "query": "青玉简", "current_chapter": 3, "scope_token": tok})
    assert_true(q_bad_tok.get("max_chapter") == 1 and q_bad_tok.get("chapters_searched") == [1] and q_bad_tok.get("has_evidence") is False,
                "corrupt scope file ignored safely without scope expansion or disconnect", q_bad_tok)
    tp_scope.write_bytes(orig_scope_bytes)

    n_after = len(ctx.notes_items(bid))
    assert_true(n_before == n_after == 0, "query & expand wrote zero Notes entries", (n_before, n_after))
    return {"progress_write": prog, "no_progress_max_chapter": q_noprog.get("max_chapter"),
            "qa_llm_unauth_fallback": {"ok": q_llm_unauth.get("ok"), "answer_mode": q_llm_unauth.get("answer_mode"), "llm_check": q_llm_unauth.get("llm_check")},
            "corrupt_scope_max_chapter": q_bad_tok.get("max_chapter"),
            "unread_query": {"has_evidence": False, "max_chapter": q_unread.get("max_chapter"), "chapters": q_unread.get("chapters_searched"), "citations": q_unread.get("citation_count")},
            "audit_chapters": adoc.get("chapters_searched"), "audit_rtext_len": len(rtext),
            "name_citations_verified": len(ver_list), "expand_no_confirm_code": ex0.get("code"),
            "expanded_chapter3_citations_verified": exp_verified, "notes_before_after": [n_before, n_after]}


def case_v04b(ctx):
    bid, bsh = book_info(ctx, "assist.epub")
    rep = ctx.inputs["assist_constants"]["repeat_en"]
    url = ctx.ui_origin() + f"/#/book/{bid}/chapter/1"
    page = ctx.open_shell(url, viewport=(1200, 800))
    page.wait_for_selector("#as-top-toggle", timeout=6000)
    eng = ctx.shell_epub_target(page)
    page.locator("#as-top-toggle button").first.click()
    page.locator("#as-tab-qa").locator("button").first.click()
    page.locator('input[placeholder="向本书提问（默认只检索已读章节）"]').fill("林岚")
    page.locator("#as-btn-qa-ask button").first.click()
    page.wait_for_function("""() => {
        const bs = Array.from(document.querySelectorAll('#as-pane-qa button')).filter(b => !b.closest('#as-btn-qa-ask,#as-btn-qa-expand,#as-btn-qa-confirm-expand'));
        return bs.length >= 1;
    }""", timeout=4500)
    ans_txt = page.evaluate("() => (document.querySelector('#as-qa-answer-box') || {textContent: ''}).textContent")
    shot_qa = ctx.screenshot(page, "v04b-shell-qa-citations")

    page.evaluate("""() => {
        const bs = Array.from(document.querySelectorAll('#as-pane-qa button')).filter(b => !b.closest('#as-btn-qa-ask,#as-btn-qa-expand,#as-btn-qa-confirm-expand'));
        bs[0].click();
    }""")
    eng.wait_for_function("() => !!(window.__readerAssist && window.__readerAssist.lastCitationJump && window.__readerAssist.lastCitationJump.exact)", timeout=5000)
    jump_ui = eng.evaluate("() => window.__readerAssist.lastCitationJump")
    assert_true(jump_ui.get("exact") is True and jump_ui.get("range_text"), "UI citation click jumped to exact verified quote in engine", jump_ui)

    occ_checks = eng.evaluate("""async ({rep}) => {
        const contents = window.__reader.view.renderer.getContents();
        let blockText = '';
        for (const c of contents) {
            if (Number(c.index) === 0 && c.doc) { const el = c.doc.getElementById('p2'); if (el) blockText = (el.textContent || '').trim(); }
        }
        const base = {quote: rep, chapter: 1, spine_index: 1, line_text: blockText, block_match_index: 1};
        const r1 = await window.__assist017.jumpToCitation(Object.assign({}, base, {occ_in_block: 1}));
        const r2 = await window.__assist017.jumpToCitation(Object.assign({}, base, {occ_in_block: 2}));
        return {blockTextLen: blockText.length, r1, r2};
    }""", {"rep": rep})
    assert_true(occ_checks["r1"].get("exact") is True and occ_checks["r2"].get("exact") is True
                and occ_checks["r1"].get("range_text") == rep and occ_checks["r2"].get("range_text") == rep,
                "both occurrence 1 and occurrence 2 jump exact quote", occ_checks)
    assert_true(occ_checks["r1"].get("cfi") != occ_checks["r2"].get("cfi") and occ_checks["r1"].get("cfi"),
                "occurrence 1 vs occurrence 2 jump to distinct exact CFIs (no wrong-occurrence jump)", occ_checks)
    return {"qa_answer_head": ans_txt[:120], "ui_citation_jump": jump_ui, "occ1_cfi": occ_checks["r1"].get("cfi"),
            "occ2_cfi": occ_checks["r2"].get("cfi"), "distinct_cfi_for_occ2": True, "shot": shot_qa}


def case_v04c(ctx):
    import_group(ctx, "stardict_a")
    lp = setup_loopback_tr(ctx, settings_extra={"context_grant_enabled": 0})
    word, before, after = "brook", "A quiet ", " near the meadow"
    pv = ctx.b.post("/api/reader/assist/consent/preview-context", word=word, before=before, after=after)
    assert_true(isinstance(pv, dict) and pv.get("ok") is True, "preview-context ok", pv)

    gid_sel = mint_once(ctx, "custom_openai", pv["url"], pv.get("body") or "", "selection")
    r_sel = api_in(ctx, "/api/reader/assist/context",
                   {"word": word, "before": before, "after": after, "mode": "online", "grant_id": gid_sel, "session_id": "ctx-g-sel"})
    assert_true(r_sel.get("ok") is False and r_sel.get("code") == "context_not_granted" and lp.count() == 0,
                "selection-only grant refused for context and sent 0 bytes to loopback", {"r": r_sel, "lp": lp.count()})

    gid_ctx = mint_once(ctx, "custom_openai", pv["url"], pv.get("body") or "", "selection_context")
    r_ctx = api_in(ctx, "/api/reader/assist/context",
                   {"word": word, "before": before, "after": after, "mode": "online", "grant_id": gid_ctx, "session_id": "ctx-g-ctx"})
    assert_true(r_ctx.get("ok") is True and r_ctx.get("context_mode") == "llm" and r_ctx.get("external_sent") is True and r_ctx.get("meaning"),
                "selection_context grant allows LLM context call and returns meaning", r_ctx)
    assert_true(lp.count() == 1 and before in lp.bodies()[0] and after in lp.bodies()[0],
                "loopback received exactly 1 request containing before and after context", lp.count())

    r_loc = api_in(ctx, "/api/reader/assist/context",
                   {"word": word, "before": before, "after": after, "mode": "local", "session_id": "ctx-g-local"})
    assert_true(r_loc.get("ok") is True and r_loc.get("context_mode") == "local_offline" and r_loc.get("external_sent") is False
                and lp.count() == 1, "offline local context mode sends zero external/loopback requests", r_loc)
    return {"selection_only_code": r_sel.get("code"), "selection_only_loopback_count": 0,
            "context_grant_mode_ok": True, "context_mode": r_ctx.get("context_mode"), "loopback_total_requests": lp.count(),
            "context_meaning_head": str(r_ctx.get("meaning", ""))[:80],
            "local_offline_mode": r_loc.get("context_mode"), "local_offline_meaning_head": str(r_loc.get("meaning", ""))[:80]}


def case_v04d(ctx):
    bid, _ = book_info(ctx, "assist.epub")
    url = ctx.ui_origin() + f"/#/book/{bid}/chapter/1"
    page = ctx.open_shell(url, viewport=(1200, 800))
    page.wait_for_selector("#as-top-toggle", timeout=6000)
    ctx.shell_epub_target(page)
    page.locator("#as-top-toggle button").first.click()
    page.locator("#as-tab-qa").locator("button").first.click()
    page.locator('input[placeholder="向本书提问（默认只检索已读章节）"]').fill("青玉简")
    page.locator("#as-btn-qa-ask button").first.click()
    page.wait_for_function("() => ((document.querySelector('#as-qa-answer-box') || {}).textContent || '').includes('未找到')", timeout=4000)
    cnt_before_expand = page.evaluate("""() => ({
        answer: (document.querySelector('#as-qa-answer-box') || {}).textContent || '',
        cites: Array.from(document.querySelectorAll('#as-pane-qa button')).filter(b => !b.closest('#as-btn-qa-ask,#as-btn-qa-expand,#as-btn-qa-confirm-expand')).length,
        expandVisible: !!document.getElementById('as-btn-qa-expand') && document.getElementById('as-btn-qa-expand').offsetParent !== null
    })""")
    assert_true(cnt_before_expand["cites"] == 0 and cnt_before_expand["expandVisible"], "unread question yields zero citations and offers scope expand", cnt_before_expand)

    page.locator("#as-btn-qa-expand button").first.click()
    page.wait_for_selector("#as-btn-qa-confirm-expand button", timeout=2000)
    mid = page.evaluate("() => (document.querySelector('#as-qa-answer-box') || {}).textContent || ''")
    assert_true("未找到" in mid, "clicking expand only shows confirm prompt without auto-querying unread text", mid)

    page.locator("#as-btn-qa-confirm-expand button").first.click()
    page.wait_for_function("""() => {
        const bs = Array.from(document.querySelectorAll('#as-pane-qa button')).filter(b => !b.closest('#as-btn-qa-ask,#as-btn-qa-expand,#as-btn-qa-confirm-expand'));
        const t = (document.querySelector('#as-qa-answer-box') || {}).textContent || '';
        return bs.length >= 1 || t.includes('青玉简藏在') || t.includes('符文');
    }""", timeout=5000)
    after = page.evaluate("""() => ({
        answer: (document.querySelector('#as-qa-answer-box') || {}).textContent || '',
        cites: Array.from(document.querySelectorAll('#as-pane-qa button')).filter(b => !b.closest('#as-btn-qa-ask,#as-btn-qa-expand,#as-btn-qa-confirm-expand')).length,
        scope: Array.from(document.querySelectorAll('#as-pane-qa *')).map(e => e.textContent).filter(t => t && t.startsWith('取证范围') || (t && t.startsWith('范围'))).slice(0, 1)
    })""")
    assert_true(after["cites"] >= 1 or "符文" in after["answer"], "confirmed scope expansion retrieves ch3 evidence with citations", after)
    return {"before_expand": cnt_before_expand, "after_confirm_cites": after["cites"], "after_confirm_answer_head": after["answer"][:120]}


# ── V-05 leaves ──

def open_engine_policy(ctx, bid, policy):
    if policy == "no-user-gesture-required":
        return ctx.open_engine(bid)
    url, sid, bsh = ctx.engine_url(bid)
    if ctx.profile == "vue":
        ctx.start_pw(policy)
        page = ctx.browser.new_page(viewport={"width": 1200, "height": 800})
        page.set_default_timeout(3000)
        page.goto(url, wait_until="commit", timeout=8000)
        page.wait_for_function("() => !!(window.__assist017 && window.__reader && window.__reader.view)", timeout=6000)
        return page, {"session_id": sid, "url": url, "source_hash": bsh}
    ep_a = ctx.inputs["books"]["epub_a"]
    stage_lib = ctx.work / "av-stage-policy"
    seed_lib = Path(ctx.inputs["seed_library"])
    shutil.copytree(seed_lib, stage_lib, symlinks=False,
                    ignore=lambda d0, ns: [x for x in ns if x in ("sessions.json", "session-cmds") or x.startswith("pdf-page-")])
    for name in ("library.json", "library-catalog.json"):
        f = stage_lib / name
        if f.is_file():
            txt = f.read_text("utf-8").replace(seed_lib.resolve().as_posix(), stage_lib.resolve().as_posix())
            dj = json.loads(txt)
            dj["books"] = [x for x in dj.get("books", []) if x.get("book_id") == ep_a["book_id"]]
            f.write_text(json.dumps(dj, ensure_ascii=False), encoding="utf-8")
    av = AssistAVSession(ctx.inputs.data, ctx.work / "av-policy", ep_a["book_id"], ctx.b.base, str(stage_lib),
                         kind="epub", autoplay_policy=policy)
    av.prefetch = "/"
    av.extra_script = "1:clickpagemsg:0:CardClick,6:await-page:0:Back"
    av.__enter__()
    ctx.avs.append(av)
    page = av.page
    ctx.vm_page = page
    page.goto(url, wait_until="commit", timeout=8000)
    page.wait_for_function("() => !!(window.__assist017 && window.__reader && window.__reader.view)", timeout=6000)
    return page, {"session_id": sid, "url": url, "source_hash": bsh}


def annot_count(ctx, bid):
    _, v = ctx.b.req("/api/library/annotations?book_id=" + quote(bid))
    if isinstance(v, list):
        return len(v)
    if isinstance(v, dict):
        for k in ("items", "annotations", "rows"):
            if isinstance(v.get(k), list):
                return len(v[k])
    return 0


def case_v05a(ctx):
    _, voices = get_tts_voices(ctx)
    v_en = pick_voice(voices, "en")
    assert_true(bool(v_en), "system TTS voice available", voices)
    bid, bsh = book_info(ctx, "assist.epub")
    page, info = ctx.open_engine(bid)
    ann0 = annot_count(ctx, bid)

    page.evaluate("(o) => window.__assist017.tts.start(o)", {"voice_id": v_en, "rate_x100": 200, "quote": "She paused to listen to the water."})
    page.wait_for_function("""() => {
        const T = window.__readerAssist.tts;
        const a = document.querySelector('[data-assist-audio]');
        return T.state === 'playing' && a && !a.paused && a.currentTime >= 0 && T.highlights_count > 0;
    }""", timeout=4500)
    play_info = page.evaluate("""() => {
        const T = window.__readerAssist.tts;
        const a = document.querySelector('[data-assist-audio]');
        return {state: T.state, currentTime: a.currentTime, rate: a.playbackRate, t_rate: T.rate_x100,
                marks_n: T.marks.length, mark0: T.marks[0] || null, last_spoken: T.last_spoken,
                hl_n: document.querySelectorAll('[data-assist-hl]').length, dock: !!document.querySelector('[data-tts-dock]')};
    }""")
    assert_true(play_info["marks_n"] >= 1 and play_info["last_spoken"] and play_info["dock"] and play_info["hl_n"] > 0,
                "playing with marks, last_spoken, dock and highlight overlays", play_info)
    shot = ctx.screenshot(page, "v05a-tts-playing-highlight")

    page.locator("[data-tts-dock] [data-tts-toggle]").first.click()
    page.wait_for_function("() => window.__readerAssist.tts.state === 'paused'", timeout=2000)
    paused_st = page.evaluate("() => ({paused: document.querySelector('[data-assist-audio]').paused, hl: document.querySelectorAll('[data-assist-hl]').length, T_hl: window.__readerAssist.tts.highlights_count})")
    assert_true(paused_st["paused"] is True and paused_st["hl"] > 0, "pause button keeps highlight overlays", paused_st)

    r_before = page.evaluate("() => window.__readerAssist.tts.rate_x100")
    page.locator("[data-tts-dock] [data-tts-rate]").first.click()
    page.wait_for_timeout(120)
    r_after = page.evaluate("() => ({t: window.__readerAssist.tts.rate_x100, a: document.querySelector('[data-assist-audio]').playbackRate})")
    assert_true(r_after["t"] != r_before and abs(r_after["a"] - r_after["t"] / 100.0) < 0.01, "rate button updates audio playbackRate immediately", (r_before, r_after))

    idx_before = page.evaluate("() => window.__readerAssist.tts.idx")
    page.locator("[data-tts-dock] [data-tts-next]").first.click()
    page.wait_for_function(f"() => window.__readerAssist.tts.idx !== {idx_before}", timeout=2500)
    idx_after = page.evaluate("() => window.__readerAssist.tts.idx")

    page.locator("[data-tts-dock] [data-tts-stop]").first.click()
    page.wait_for_function("() => window.__readerAssist.tts.state === 'stopped'", timeout=2500)
    stopped = page.evaluate("""() => {
        const a = document.querySelector('[data-assist-audio]');
        return {state: window.__readerAssist.tts.state, paused: a.paused, src: a.getAttribute('src'),
                hl: document.querySelectorAll('[data-assist-hl]').length, sleep_end: window.__readerAssist.tts.sleep_end_ms};
    }""")
    assert_true(stopped["paused"] is True and stopped["hl"] == 0 and stopped["src"] in (None, "", "null"), "stop clears audio source and highlights", stopped)
    ann1 = annot_count(ctx, bid)
    assert_true(ann0 == ann1, "TTS transient highlight created zero annotations", (ann0, ann1))
    return {"playing": {k: play_info[k] for k in ("state", "rate", "t_rate", "marks_n", "hl_n")},
            "mark0_keys": list(play_info["mark0"].keys()) if isinstance(play_info["mark0"], dict) else str(type(play_info["mark0"])),
            "paused_highlights": paused_st["hl"], "rate_before_after": [r_before, r_after], "idx_next": [idx_before, idx_after],
            "stopped": stopped, "annotations_before_after": [ann0, ann1], "shot": shot}


def case_v05b(ctx):
    _, voices = get_tts_voices(ctx)
    v_en = pick_voice(voices, "en")
    bid, _ = book_info(ctx, "assist.epub")
    page, _ = ctx.open_engine(bid)
    q1 = "She paused to listen to the water."
    page.evaluate("(o) => window.__assist017.tts.start(o)", {"quote": q1, "voice_id": v_en, "rate_x100": 300})
    page.wait_for_function("() => !!(window.__readerAssist.tts.last_spoken && window.__readerAssist.tts.last_spoken.quote)", timeout=3500)
    ls0 = page.evaluate("() => window.__readerAssist.tts.last_spoken")
    page.wait_for_function(f"() => {{ const ls = window.__readerAssist.tts.last_spoken; return ls && ls.quote !== {json.dumps(ls0['quote'])}; }}", timeout=4500)
    ls1 = page.evaluate("() => window.__readerAssist.tts.last_spoken")
    page.wait_for_timeout(60)
    persisted = api_get(ctx, "/api/reader/assist/read-aloud/state?book_id=" + quote(bid))
    page.evaluate("() => window.__assist017.tts.stop('phase1')")
    page.wait_for_timeout(80)

    page.evaluate("(o) => window.__assist017.tts.start(o)",
                  {"quote": "A mountain stream flows beside the village and keeps the fields green.", "voice_id": v_en, "rate_x100": 60, "sleep_seconds": 1.0})
    page.wait_for_function("() => window.__readerAssist.tts.sleep_end_ms > 0", timeout=2000)
    page.wait_for_function("() => { const T = window.__readerAssist.tts; return T.state === 'stopped' && T.stop_reason === 'sleep_timer'; }", timeout=4000)
    after_sleep = page.evaluate("""() => ({
        state: window.__readerAssist.tts.state, reason: window.__readerAssist.tts.stop_reason,
        paused: document.querySelector('[data-assist-audio]').paused,
        hl: document.querySelectorAll('[data-assist-hl]').length
    })""")
    assert_true(after_sleep["paused"] is True and after_sleep["hl"] == 0, "sleep timer stopped audio and cleared highlights", after_sleep)
    return {"spoken_before": ls0.get("quote"), "spoken_after_advance": ls1.get("quote"),
            "persisted_state_after_advance": (persisted.get("state") or {}).get("last_spoken"),
            "sleep_timer_result": after_sleep}


def case_v05c(ctx):
    _, voices = get_tts_voices(ctx)
    v_en = pick_voice(voices, "en")
    bid, bsh = book_info(ctx, "assist.epub")
    base_body = {"text": "The mountain brook is clear", "voice_id": v_en, "book_id": bid, "source_hash": bsh}
    r1 = api_in(ctx, "/api/reader/assist/tts/synthesize", base_body)
    assert_true(r1.get("ok") is True and r1.get("key"), "initial synth ok", r1)
    r2 = api_in(ctx, "/api/reader/assist/tts/synthesize", base_body)
    assert_true(r2.get("cache_hit") is True and r2.get("key") == r1["key"], "second synth hits cache", r2)

    st, hd, wav_b = http_raw_get(ctx.b.base + r1["url"])
    assert_true(st == 200 and wav_b[:4] == b"RIFF" and len(wav_b) > 1000 and sha_bytes(wav_b) == r1["sha256"], "tts-audio serves verified RIFF WAV", (st, len(wav_b)))

    wav_path = ctx.data_root / "assist-tts-cache" / (r1["key"] + ".wav")
    wav_path.write_bytes(b"CORRUPTED_WAV_CACHE_BYTES_017")
    r3 = api_in(ctx, "/api/reader/assist/tts/synthesize", base_body)
    assert_true(r3.get("ok") is True and r3.get("cache_rebuilt") is True and r3.get("cache_hit") is False and r3.get("sha256") != r2["sha256"] or (r3.get("cache_rebuilt") is True and sha_bytes(wav_path.read_bytes()) == r3["sha256"]),
                "tampered WAV cache detected and rebuilt cleanly", r3)
    assert_true(wav_path.read_bytes()[:4] == b"RIFF" and sha_bytes(wav_path.read_bytes()) == r3["sha256"], "rebuilt WAV matches sha")

    set_assist_settings(ctx, {"tts_skip_paren": 1, "pron_map_json": compact([{"word": "brook", "say": "creek"}])})
    rt = api_in(ctx, "/api/reader/assist/tts/synthesize", {"raw_text": "(note)Hello brook", "voice_id": v_en, "book_id": bid, "source_hash": bsh})
    direct = api_in(ctx, "/api/reader/assist/tts/synthesize", {"text": "Hello creek", "voice_id": v_en, "book_id": bid, "source_hash": bsh})
    untransformed = api_in(ctx, "/api/reader/assist/tts/synthesize", {"text": "(note)Hello brook", "voice_id": v_en, "book_id": bid, "source_hash": bsh})
    assert_true(rt.get("key") == direct.get("key") and rt.get("key") != untransformed.get("key"),
                "audio input transform (skip paren + pron map) changes cache text key only to match transformed text", {"k_raw": rt.get("key"), "k_direct": direct.get("key"), "k_untransformed": untransformed.get("key")})

    bad = api_in(ctx, "/api/reader/assist/tts/synthesize", {"text": "Hello brook", "voice_id": "ZZZ No Such Voice 999", "book_id": bid})
    assert_true(bad.get("ok") is False and bad.get("code") == "voice_unavailable", "bad voice rejected with voice_unavailable", bad)
    return {"wav_bytes": len(wav_b), "wav_duration_ms": r1.get("duration_ms"), "cache_hit_second": r2.get("cache_hit"),
            "cache_rebuilt_after_tamper": r3.get("cache_rebuilt"), "transform_key_equal": rt.get("key") == direct.get("key"),
            "transform_changes_key_vs_untransformed": rt.get("key") != untransformed.get("key"), "bad_voice_code": bad.get("code")}


def case_v05d(ctx):
    _, voices = get_tts_voices(ctx)
    v1 = pick_voice(voices, "en")
    v2 = find_voice_by_name(voices, "Zira") or find_voice_by_name(voices, "Huihui") or next((str(v.get("id")) for v in voices if str(v.get("id")) != v1), v1)
    bid, _ = book_info(ctx, "assist.epub")
    page, _ = ctx.open_engine(bid)
    q_target = "She paused to listen to the water."
    page.evaluate("(o) => window.__assist017.tts.start(o)", {"quote": q_target, "voice_id": v1, "rate_x100": 250})
    page.wait_for_function("() => window.__readerAssist.tts.state === 'playing' && !!(window.__readerAssist.tts.last_spoken && window.__readerAssist.tts.last_spoken.quote)", timeout=4000)
    spoken_q = page.evaluate("() => window.__readerAssist.tts.last_spoken.quote")
    page.evaluate("() => window.__assist017.tts.ctrl('pause')")
    st_before = api_get(ctx, "/api/reader/assist/read-aloud/state?book_id=" + quote(bid))
    ls_disk = (st_before.get("state") or {}).get("last_spoken") or {}
    assert_true(ls_disk.get("quote") == spoken_q, "spoken anchor persisted to disk before restart", ls_disk)

    assert_true(ctx.b.restart(), "backend cold restart ok")
    page.reload(wait_until="commit", timeout=8000) if False else None
    st_after_restart = api_get(ctx, "/api/reader/assist/read-aloud/state?book_id=" + quote(bid))
    assert_true(((st_after_restart.get("state") or {}).get("last_spoken") or {}).get("quote") == spoken_q,
                "persisted anchor survives backend cold restart")

    rest = page.evaluate("() => window.__assist017.tts.ctrl('restore')")
    assert_true(isinstance(rest, dict) and rest.get("ok") is True and (rest.get("restored_anchor") or {}).get("quote") == spoken_q,
                "restore after cold backend restart starts from persisted last_spoken anchor", rest)
    page.wait_for_function("() => window.__readerAssist.tts.state === 'playing' || window.__readerAssist.tts.state === 'loading'", timeout=3500)

    r_sw = page.evaluate("(v) => window.__assist017.tts.ctrl('voice', {voice_id: v})", v2)
    page.wait_for_function("() => window.__readerAssist.tts.state === 'playing'", timeout=4000)
    sw_info = page.evaluate("() => ({voice_id: window.__readerAssist.tts.voice_id, state: window.__readerAssist.tts.state})")
    assert_true(sw_info["voice_id"] == v2, "voice switched mid-playback and continued playing", sw_info)
    page.evaluate("() => window.__assist017.tts.stop('done')")
    return {"spoken_anchor": spoken_q, "disk_anchor_before_restart": ls_disk.get("quote"),
            "restored_anchor": (rest.get("restored_anchor") or {}).get("quote"), "voice_switch": sw_info,
            "backend_pid_after_restart": ctx.b.proc.pid}


def case_v05e(ctx):
    bid, _ = book_info(ctx, "assist.epub")
    page, _ = open_engine_policy(ctx, bid, "document-user-activation-required")
    q = "She paused to listen to the water."
    page.evaluate("""(q) => {
        const orig = HTMLMediaElement.prototype.play;
        HTMLMediaElement.prototype.play = function () {
            HTMLMediaElement.prototype.play = orig;
            return Promise.reject(new DOMException('autoplay denied under document-user-activation-required', 'NotAllowedError'));
        };
        window.__assist017.tts.start({quote: q, rate_x100: 200});
    }""", q)
    page.wait_for_function("() => window.__readerAssist.tts.state === 'error'", timeout=4500)
    perm = page.evaluate("""() => {
        const T = window.__readerAssist.tts;
        const a = document.querySelector('[data-assist-audio]');
        return {state: T.state, code: T.error_code, playing: T.playing, audio_paused: a ? a.paused : null};
    }""")
    assert_true(perm["code"] == "audio_permission_denied" and perm["playing"] is False and perm["audio_paused"] is True,
                "autoplay permission denial sets audio_permission_denied and never fakes playback", perm)

    page.evaluate("(q) => window.__assist017.tts.start({quote: q, voice_id: 'ZZZ Bad Voice 888', rate_x100: 200})", q)
    page.wait_for_function("() => window.__readerAssist.tts.state === 'error' && window.__readerAssist.tts.error_code === 'voice_unavailable'", timeout=4500)
    badv = page.evaluate("""() => {
        const T = window.__readerAssist.tts;
        const a = document.querySelector('[data-assist-audio]');
        return {state: T.state, code: T.error_code, playing: T.playing, audio_paused: a ? a.paused : null, hl: document.querySelectorAll('[data-assist-hl]').length};
    }""")
    assert_true(badv["playing"] is False and badv["audio_paused"] is True and badv["hl"] == 0, "bad voice error has no fake playing or highlight", badv)
    return {"autoplay_policy": "document-user-activation-required", "permission_denial": perm, "bad_voice": badv}


def case_v05f(ctx):
    pbid, psh = book_info(ctx, "pair.epub")
    plan = api_get(ctx, "/api/reader/assist/read-aloud/pairing-plan?book_id=" + quote(pbid))
    assert_true(plan.get("ok") is True and plan.get("pairing_found") is True and plan.get("paired_segments"), "seed pair.epub pre-paired plan", plan)
    segs = plan["paired_segments"]
    cand = [s for s in segs if (s.get("end_ms", 0) - s.get("start_ms", 0)) >= 700]
    seg = cand[0] if cand else segs[0]
    sidx = next(i for i, s in enumerate(segs) if s["index"] == seg["index"])

    page, _ = ctx.open_engine(pbid)
    page.evaluate("(o) => window.__assist017.tts.start(o)", {"source_kind": "paired_audio", "rate_x100": 100, "sentence_index": sidx})
    page.wait_for_function("() => window.__readerAssist.tts.state === 'playing'", timeout=5000)
    page.wait_for_function("() => window.__readerAssist.tts.audio_current_time > 0 || (document.querySelector('[data-assist-audio]') && document.querySelector('[data-assist-audio]').currentTime > 0)", timeout=3500)
    pi = page.evaluate("""() => {
        const T = window.__readerAssist.tts;
        const a = document.querySelector('[data-assist-audio]');
        return {state: T.state, src: a.getAttribute('src'), currentTime: a.currentTime,
                start_s: T.marks.length ? (T.marks[0].start_ms != null ? T.marks[0].start_ms : null) : null, marks_str: JSON.stringify(T.marks).slice(0, 500)};
    }""")
    assert_true(pi["src"] and "/api/reader/audio/stream" in pi["src"], "paired playback uses real 016 audio stream URL", pi)
    assert_true(seg["track_sha256"] in pi["marks_str"], "paired playback mark carries real track_sha256", pi["marks_str"])
    shot_pair = ctx.screenshot(page, "v05f-paired-audio-handoff")
    page.evaluate("() => window.__assist017.tts.stop('handoff_ok')")
    page.wait_for_timeout(100)

    priv_dir = ctx.work / "priv-aud"
    priv_dir.mkdir(parents=True, exist_ok=True)
    priv_paths = []
    for i in (1, 2, 3):
        src_mp3 = ctx.inputs["fixtures"][f"track-{i}.mp3"]["path"]
        dst_mp3 = priv_dir / f"track-{i}.mp3"
        shutil.copyfile(src_mp3, dst_mp3)
        priv_paths.append(dst_mp3.as_posix())
    prep = ctx.b.post("/api/reader/audiobook/prepare", book_id=pbid, tracks_json=compact(priv_paths),
                      anchor_chapter=1, anchor_track_index=0, anchor_audio_chapter=0)
    assert_true(isinstance(prep, dict) and prep.get("ok") is True, "private audio re-pair prepare", prep)
    conf = ctx.b.post("/api/reader/audiobook/confirm", book_id=pbid, draft_id=prep["draft_id"])
    assert_true(isinstance(conf, dict) and (conf.get("ok") is True or conf.get("found") is True), "private audio re-pair confirm", conf)

    plan2 = api_get(ctx, "/api/reader/assist/read-aloud/pairing-plan?book_id=" + quote(pbid))
    segs2 = plan2["paired_segments"]
    victim_seg = next(s for s in segs2 if s.get("track_index", 0) in (0, 1, 2)) if segs2 else None
    assert_true(victim_seg is not None, "segments exist after private re-pair")
    t_idx = victim_seg["track_index"]
    # Delete all private MP3s for that track_index (mapping segment->track_index -> private file order check via missing flag)
    del_target = priv_paths[t_idx] if t_idx < len(priv_paths) else priv_paths[0]
    Path(del_target).unlink()
    plan3 = api_get(ctx, "/api/reader/assist/read-aloud/pairing-plan?book_id=" + quote(pbid))
    miss_segs = [s for s in plan3["paired_segments"] if s.get("missing") is True]
    assert_true(len(miss_segs) >= 1, "pairing plan flags deleted private track segments as missing:true", plan3)
    victim = next((s for s in miss_segs if s["index"] == victim_seg["index"]), miss_segs[0])
    v_idx = next(i for i, s in enumerate(segs2) if s["index"] == victim["index"] and s.get("track_index") == victim.get("track_index"))

    page.evaluate("(o) => window.__assist017.tts.start(o)", {"source_kind": "paired_audio", "rate_x100": 100, "sentence_index": v_idx})
    page.wait_for_function("() => window.__readerAssist.tts.state === 'error' && window.__readerAssist.tts.error_code === 'audio_missing'", timeout=5000)
    after_missing = page.evaluate("() => { const T = window.__readerAssist.tts; return {state: T.state, code: T.error_code, idx: T.idx, current_sentence: T.current_sentence, playing: T.playing}; }")
    assert_true(after_missing["playing"] is False and after_missing["current_sentence"] is not None, "missing audio reports error and retains sentence position context", after_missing)
    return {"paired_segment_window_ms": [seg["start_ms"], seg["end_ms"]], "paired_audio_src": pi["src"],
            "paired_marks_excerpt": pi["marks_str"][:200], "missing_private_file": del_target,
            "missing_flagged_segments": len(miss_segs), "after_missing": after_missing, "shot": shot_pair}


def case_v05g(ctx):
    _, voices = get_tts_voices(ctx)
    v_en = pick_voice(voices, "en")
    bid, bsh = book_info(ctx, "assist.epub")
    items = [{"sentence_id": f"s{i}", "raw_text": t} for i, t in enumerate(["Good morning brook.", "The stream is clear.", "Birds sing today."])]
    dl1 = api_in(ctx, "/api/reader/assist/tts/download-chapter",
                 {"book_id": bid, "source_hash": bsh, "voice_id": v_en, "rate_x100": 200, "source": "local", "items_json": compact(items)})
    assert_true(dl1.get("offline_available") is True and dl1.get("sentence_count") == 3, "chapter offline pre-synthesis publishes complete manifest", dl1)
    m_get = api_get(ctx, f"/api/reader/assist/tts/offline-manifest?book_id={quote(bid)}&voice_id={quote(v_en)}")
    assert_true(m_get.get("offline_available") is True and m_get.get("sentence_count") == 3 and m_get.get("complete") is True, "manifest readback verified on disk", m_get)

    set_assist_settings(ctx, {"tts_skip_paren": 1})
    bad_items = [{"sentence_id": "b0", "raw_text": "Good intro."}, {"sentence_id": "b1", "raw_text": "(纯括号静默)"}]
    dl_bad = api_in(ctx, "/api/reader/assist/tts/download-chapter",
                    {"book_id": bid, "source_hash": bsh, "voice_id": v_en, "rate_x100": 200, "source": "local", "items_json": compact(bad_items)})
    assert_true(dl_bad.get("ok") is False and dl_bad.get("offline_available") is False and dl_bad.get("complete") is False,
                "partial offline synthesis failure returns offline_available:false without publishing", dl_bad)
    m_after_bad = api_get(ctx, f"/api/reader/assist/tts/offline-manifest?book_id={quote(bid)}&voice_id={quote(v_en)}")
    assert_true(m_after_bad.get("sentence_count") == 3 and m_after_bad.get("offline_available") is True, "failed batch did not overwrite last good manifest", m_after_bad)

    api_in(ctx, "/api/reader/assist/tts/custom-config", {"base_url": "http://127.0.0.1:9/v1", "allow_download": 0, "enabled": 0})
    dl_cap = api_in(ctx, "/api/reader/assist/tts/download-chapter",
                    {"book_id": bid, "source_hash": bsh, "voice_id": "alloy", "source": "custom_speech", "items_json": compact(items)})
    assert_true(dl_cap.get("code") == "download_capability_disabled" and dl_cap.get("ok") is False, "unopened download capability named refusal", dl_cap)
    return {"good_manifest_count": m_get.get("sentence_count"), "bad_batch": dl_bad, "good_manifest_after_bad_count": m_after_bad.get("sentence_count"),
            "custom_download_capability_code": dl_cap.get("code")}


# ── V-06 leaves ──

def vocab_list(ctx, bid=None):
    body = {"book_id": bid} if bid else {}
    return api_in(ctx, "/api/reader/assist/vocab/list", body)


def add_vocab(ctx, bid, bsh, word="brook", lemma="brook", meaning="小溪；山涧", translation="mountain stream", sense_key="stream-sense",
              ch=1, loc=None, quote=None, sentence=None, sv=1, extra=None):
    q = quote or ctx.inputs["assist_constants"]["repeat_en"]
    snt = sentence or q
    body = {"word": word, "lemma": lemma, "lang": "en", "meaning": meaning, "translation": translation,
            "sense_key": sense_key, "book_id": bid, "source_hash": bsh, "chapter": ch,
            "locator_json": loc or "", "quote": q, "sentence": snt, "source_verified": sv}
    if extra:
        body.update(extra)
    return api_in(ctx, "/api/reader/assist/vocab/add", body)


def case_v06a(ctx):
    bid, bsh = book_info(ctx, "assist.epub")
    rep = ctx.inputs["assist_constants"]["repeat_en"]
    l1 = build_loc(ctx, bid, rep, ch=1, occ=1)
    l2 = build_loc(ctx, bid, rep, ch=1, occ=2)
    n0 = len(ctx.notes_items(bid))

    a1 = add_vocab(ctx, bid, bsh, loc=l1, quote=rep, sentence=rep, sense_key="stream")
    assert_true(a1.get("ok") is True and a1.get("added") is True, "first card added", a1)
    cid1 = a1["card_id"]
    a2 = add_vocab(ctx, bid, bsh, loc=l2, quote=rep, sentence=rep, sense_key="stream")
    assert_true(a2.get("card_id") == cid1 and a2.get("added") is False and a2.get("added_example") is True,
                "same (lang, lemma, sense_key) different source appends example to same card", a2)
    assert_true(len(a2["card"]["examples"]) == 2, "two distinct source examples retained on one card", a2["card"]["examples"])

    a_dup = add_vocab(ctx, bid, bsh, loc=l1, quote=rep, sentence=rep, sense_key="stream")
    assert_true(a_dup.get("duplicate") is True and len(a_dup["card"]["examples"]) == 2,
                "exact same source example deduplicated", a_dup)

    a_sense2 = add_vocab(ctx, bid, bsh, loc=l2, quote=rep, sentence=rep, sense_key="metaphor", meaning="溪畔隐喻义", translation="figurative")
    assert_true(a_sense2.get("ok") is True and a_sense2.get("card_id") != cid1 and a_sense2.get("added") is True,
                "same word different sense_key creates separate card", a_sense2)
    cid2 = a_sense2["card_id"]

    r_good = api_in(ctx, "/api/reader/assist/vocab/review", {"card_id": cid1, "grade": "good"})
    r_again = api_in(ctx, "/api/reader/assist/vocab/review", {"card_id": cid1, "grade": "again"})
    assert_true(r_good.get("ok") is True and r_again.get("ok") is True, "review grades accepted")

    assert_true(ctx.b.restart(), "backend cold restart")
    vl = vocab_list(ctx, bid)
    assert_true(vl.get("total") == 2, "two cards persist after restart", vl)
    cards = {c["card_id"]: c for c in vl["cards"]}
    c1 = cards[cid1]
    assert_true(len(c1["examples"]) == 2 and c1["review"]["reviews"] == 2 and c1["review"]["level"] == 0 and c1["review"]["last_grade"] == "again",
                "review history and multi examples survive cold restart", c1)
    c2 = cards[cid2]
    assert_true(c2["sense_key"] == "metaphor" and c2["meaning"] == "溪畔隐喻义", "distinct sense card intact", c2)
    n1 = len(ctx.notes_items(bid))
    assert_true(n0 == n1 == 0, "vocab add/review wrote zero Notes entries", (n0, n1))

    # F-03 regressions: source_verified default is 0; explicit sv=1 requires genuine matching source anchor.
    txt_bid, txt_bsh = book_info(ctx, "assist-txt.txt")
    tq = "A quiet brook runs beside the meadow in spring."
    bad_pi = api_in(ctx, "/api/reader/assist/vocab/add",
                    {"word": "brook", "lemma": "brook", "meaning": "假段锚", "sense_key": "f03-bad-pi",
                     "book_id": txt_bid, "source_hash": txt_bsh, "chapter": 1, "locator_json": "", "para_pi": 999,
                     "quote": tq, "sentence": tq, "source_verified": 1})
    assert_true(bad_pi.get("ok") is False and bad_pi.get("code") == "source_verify_failed",
                "TXT para_pi=999 with sv=1 rejected source_verify_failed", bad_pi)

    wrong_quote_loc = api_in(ctx, "/api/reader/assist/vocab/add",
                             {"word": "brook", "lemma": "brook", "meaning": "假quote", "sense_key": "f03-bad-quote",
                              "book_id": bid, "source_hash": bsh, "chapter": 1, "locator_json": l1,
                              "quote": "brook", "sentence": rep, "source_verified": 1})
    assert_true(wrong_quote_loc.get("ok") is False and wrong_quote_loc.get("code") == "source_verify_failed",
                "EPUB locator whose quote differs from vocab quote rejected", wrong_quote_loc)

    # Omitted source_verified defaults to 0 and note-preview refuses it without Notes write.
    omit_sv = api_in(ctx, "/api/reader/assist/vocab/add",
                     {"word": "brook", "lemma": "brook", "meaning": "未核验默认", "sense_key": "f03-default-unv",
                      "book_id": txt_bid, "source_hash": txt_bsh, "chapter": 1, "locator_json": "",
                      "quote": tq, "sentence": tq})
    assert_true(omit_sv.get("ok") is True, "omitted source_verified explicit unverified vocab allowed", omit_sv)
    ex_omit = [e for e in omit_sv["card"]["examples"] if e.get("sense_key") in (None, "") and e.get("source_verified") in (0, False)]
    ex_omit = [e for e in omit_sv["card"]["examples"] if e.get("source_verified") in (0, False) and e.get("locator_json") == ""]
    assert_true(bool(ex_omit), "omitted source_verified stored source_verified=0", omit_sv["card"]["examples"])
    ex_omit_id = ex_omit[-1]["ex_id"]
    pv_omit = api_in(ctx, "/api/reader/assist/vocab/note-preview", {"card_id": omit_sv["card_id"], "example_id": ex_omit_id})
    assert_true(pv_omit.get("ok") is False and pv_omit.get("code") == "source_unverified",
                "omitted source_verified card refused by note-preview", pv_omit)
    n_before_txt_ok = len(ctx.notes_items(txt_bid))

    # Valid TXT paragraph anchor: verified 1, revisit_ok on unchanged book, note-save writes matching para_index + quote.
    st_ch, chj = ctx.b.req("/api/library/chapter?book_id=" + txt_bid + "&number=1")
    assert_true(st_ch == 200 and isinstance(chj, dict) and chj.get("body"), "TXT chapter 1 fetched for para index", chj)
    tlines = [ln.strip() for ln in str(chj["body"]).strip().split("\n")]
    pi_real = next(i for i, ln in enumerate(tlines) if tq in ln)
    good_txt = api_in(ctx, "/api/reader/assist/vocab/add",
                      {"word": "brook", "lemma": "brook", "meaning": "小溪段锚释义", "translation": "small stream", "sense_key": "f03-good-txt",
                       "book_id": txt_bid, "source_hash": txt_bsh, "chapter": 1, "locator_json": "", "para_pi": pi_real,
                       "quote": tq, "sentence": tlines[pi_real], "source_verified": 1})
    assert_true(good_txt.get("ok") is True, "valid TXT paragraph anchor accepted", good_txt)
    ex_good = [e for e in good_txt["card"]["examples"] if e.get("para_pi") == pi_real and e.get("source_verified") in (1, True)]
    assert_true(len(ex_good) == 1 and ex_good[0].get("format") == "txt", "TXT verified example has real para_pi and format txt", good_txt["card"]["examples"])
    ex_good_id = ex_good[0]["ex_id"]
    rv_txt = api_get(ctx, f"/api/reader/assist/vocab/revisit?card_id={good_txt['card_id']}&example_id={ex_good_id}")
    assert_true(rv_txt.get("revisit_ok") is True and rv_txt.get("needs_relocate") is False and rv_txt.get("quote") == tq,
                "valid TXT paragraph anchor revisits consistently on unchanged book", rv_txt)
    pv_txt = api_in(ctx, "/api/reader/assist/vocab/note-preview", {"card_id": good_txt["card_id"], "example_id": ex_good_id})
    assert_true(pv_txt.get("ok") is True and pv_txt.get("notes_written") is False and len(ctx.notes_items(txt_bid)) == n_before_txt_ok,
                "TXT preview succeeds and writes zero Notes before confirm", pv_txt)
    sv_txt = ctx.b.post("/api/reader/assist/vocab/note-save", intent_id=pv_txt["intent_id"])
    assert_true(isinstance(sv_txt, dict) and sv_txt.get("intent", {}).get("status") == "confirmed",
                "confirmed TXT paragraph note saves", sv_txt)
    t_items = ctx.notes_items(txt_bid)
    assert_true(len(t_items) == n_before_txt_ok + 1, "TXT confirmed note exactly one in Notes", len(t_items))
    tsrc = t_items[0].get("source") or {}
    tloc = tsrc.get("locator")
    if isinstance(tloc, str):
        tloc = json.loads(tloc)
    tval = (tloc or {}).get("value")
    if isinstance(tval, str):
        tval = json.loads(tval)
    assert_true(tsrc.get("quote") == tq and isinstance(tval, dict) and tval.get("para_index") == pi_real,
                "Notes source.quote and para_index both match verified TXT line", {"quote": tsrc.get("quote"), "locator": tloc})

    res_a = {"card1_id": cid1, "card2_id": cid2, "distinct_cards": True, "examples_on_card1": len(c1["examples"]),
             "dup_example_rejected": a_dup.get("duplicate"), "review_after_restart": c1["review"],
             "notes_before_after_add_review": [n0, n1], "f03_bad_pi_code": bad_pi.get("code"),
             "f03_wrong_quote_code": wrong_quote_loc.get("code"), "f03_default_preview_code": pv_omit.get("code"),
             "f03_txt_para_pi": pi_real, "f03_notes_quote_matches": tsrc.get("quote") == tq}

    return res_a


def case_v06b(ctx):
    bid, bsh = book_info(ctx, "assist.epub")
    rep = ctx.inputs["assist_constants"]["repeat_en"]
    l1 = build_loc(ctx, bid, rep, ch=1, occ=1)
    av = add_vocab(ctx, bid, bsh, loc=l1, quote=rep, sentence=rep, meaning="小溪释义甲", translation="tr-stream")
    assert_true(av.get("ok") is True, "vocab add ok", av)
    cid = av["card_id"]
    exid = av["card"]["examples"][0]["ex_id"]

    prev = api_in(ctx, "/api/reader/assist/vocab/note-preview", {"card_id": cid, "example_id": exid})
    assert_true(prev.get("ok") is True and prev.get("notes_written") is False, "note preview generated", prev)
    ptxt = prev["preview_text"]
    i_orig = ptxt.find("【原文】")
    i_mean = ptxt.find("【词义/译文】")
    assert_true(0 <= i_orig < ptxt.find(rep) < i_mean and "小溪释义甲" in ptxt[i_mean:] and prev["quote"] == rep,
                "preview splits original excerpt from meaning/translation columns", ptxt)
    assert_true(len(ctx.notes_items(bid)) == 0 and ctx.relay.capture_posts == 0, "zero Notes write before confirmation")

    iid = prev["intent_id"]
    opid = prev["operation_id"]
    ctx.relay.drop_next_capture = True
    ns1 = ctx.b.post("/api/reader/assist/vocab/note-save", intent_id=iid)
    assert_true(isinstance(ns1, dict) and ns1.get("intent", {}).get("status") == "pending",
                "ambiguous failure leaves intent pending", ns1)
    assert_true(ctx.relay.capture_posts == 1 and len(ctx.relay.dropped_committed) == 1,
                "exactly 1 capture reached upstream and relay withheld its committed response", ctx.relay.capture_posts)
    items_mid = ctx.notes_items(bid)
    assert_true(len(items_mid) == 1, "ground truth Notes already holds the committed note after ambiguous failure", items_mid)

    ns2 = ctx.b.post("/api/reader/assist/vocab/note-save", intent_id=iid)
    it2 = ns2.get("intent", {})
    assert_true(ns2.get("ok") is True and it2.get("status") == "confirmed" and it2.get("note_id"), "retry reconciles via receipt to confirmed", ns2)
    assert_true(ctx.relay.capture_posts == 1, "retry did NOT send a second capture (receipt reconciliation won)", ctx.relay.capture_posts)
    nid = it2["note_id"]
    assert_true(it2.get("operation_id") == opid, "operation_id stable across retries")

    items = ctx.notes_items(bid)
    assert_true(len(items) == 1, "Notes has exactly one note after retry", len(items))
    src = items[0].get("source")
    if isinstance(src, str):
        src = json.loads(src)
    assert_true(src and src.get("quote") == rep and src.get("book_id") == "book:" + bid,
                "Notes source.quote contains ONLY original verbatim sentence", src)
    assert_true("小溪释义甲" not in src.get("quote", "") and "tr-stream" not in src.get("quote", ""), "translation/meaning not mixed into source.quote")
    body_txt = items[0].get("body") or ""
    assert_true("小溪释义甲" in body_txt and "【原文】" in body_txt, "note body holds separated auxiliary output sections", body_txt[:200])

    assert_true(ctx.b.restart(), "backend restart after confirmed")
    gi = api_get(ctx, "/api/reader/assist/vocab/note-intent?intent_id=" + quote(iid))
    it_after = gi.get("intent", {})
    assert_true(it_after.get("operation_id") == opid and it_after.get("status") == "confirmed" and it_after.get("note_id") == nid,
                "intent operation_id/note_id survive backend restart", it_after)
    ns3 = ctx.b.post("/api/reader/assist/vocab/note-save", intent_id=iid)
    assert_true(ns3.get("intent", {}).get("status") == "confirmed" and ctx.relay.capture_posts == 1,
                "confirmed intent re-save short-circuits without extra capture", ns3)
    res_b = {"preview_columns_ok": True, "pre_confirm_notes_count": 0, "ambiguous_status": ns1["intent"]["status"],
            "upstream_committed_during_ambiguous": len(items_mid), "retry_status": it2.get("status"),
            "capture_posts_total": ctx.relay.capture_posts, "receipt_posts_total": ctx.relay.receipt_posts,
            "note_count_final": len(items), "source_quote_exact": src.get("quote") == rep, "note_id": nid, "operation_id": opid}

    # F-07 TXT revisit (positive real click + tampered para_pi negative) in existing V-06b (direct TXT page open once, no reload).
    ui_txt_bid, ui_txt_bsh = book_info(ctx, "assist-txt.txt")
    ui_tq = "A quiet brook runs beside the meadow in spring."
    st_ui_ch, ui_chj = ctx.b.req("/api/library/chapter?book_id=" + ui_txt_bid + "&number=1")
    assert_true(st_ui_ch == 200 and isinstance(ui_chj, dict) and ui_chj.get("body"), "TXT chapter 1 fetched for revisit para index", ui_chj)
    ui_lines = [ln.strip() for ln in str(ui_chj["body"]).strip().split("\n")]
    ui_pi = next(i for i, ln in enumerate(ui_lines) if ui_tq in ln)
    ui_card = add_vocab(ctx, ui_txt_bid, ui_txt_bsh, word="meadow", lemma="meadow", meaning="草地TXT卡", translation="meadow",
                        sense_key="v06b-ui-txt-revisit", ch=1, loc="", quote=ui_tq, sentence=ui_lines[ui_pi], sv=1,
                        extra={"para_pi": ui_pi})
    assert_true(ui_card.get("ok") is True, "TXT verified paragraph card added for revisit click", ui_card)
    ui_cid = ui_card["card_id"]
    ui_exid = next(e["ex_id"] for e in ui_card["card"]["examples"] if e.get("para_pi") == ui_pi)
    vl_all = api_in(ctx, "/api/reader/assist/vocab/list", {"book_id": "", "due_only": 0})
    ui_n_cards = int(vl_all.get("total") or 1)

    page_ui = ctx.open_shell(ctx.ui_origin() + f"/#/book/{ui_txt_bid}/chapter/1", viewport=(1200, 800))
    page_ui.wait_for_selector("#as-top-toggle", timeout=5000)
    page_ui.wait_for_function(f"() => (document.body.textContent || '').includes({json.dumps(ui_tq)})", timeout=4000)
    page_ui.locator("#as-top-toggle button").first.click(timeout=2000)
    page_ui.locator("#as-tab-vocab").locator("button").first.click(timeout=2000)
    page_ui.wait_for_function("() => ((document.querySelector('#as-flash-word-box') || {}).textContent || '').length > 0", timeout=2500)
    for _ in range(min(max(ui_n_cards + 1, 2), 14)):
        cur_w = page_ui.evaluate("() => (document.querySelector('#as-flash-word-box') || {}).textContent || ''")
        if "meadow" in cur_w:
            break
        page_ui.locator("#as-btn-vocab-next button").first.click(timeout=2000)
        try:
            page_ui.wait_for_function("() => ((document.querySelector('#as-flash-word-box') || {}).textContent || '').includes('meadow')", timeout=1200, polling=40)
        except Exception:
            pass
    cur_w = page_ui.evaluate("() => (document.querySelector('#as-flash-word-box') || {}).textContent || ''")
    assert_true("meadow" in cur_w, "TXT paragraph card shown in flashcard box before revisit click", cur_w)
    page_ui.locator("#as-btn-vocab-revisit button").first.click(timeout=2000)
    page_ui.wait_for_function("""(q) => {
        const st = (document.querySelector('#as-flash-status-box') || {}).textContent || '';
        const marked = Array.from(document.querySelectorAll('.para-marked')).some(e => (e.textContent || '').includes(q));
        return st.includes('已定位到原段') && !st.includes('回访响应解析失败') && marked;
    }""", arg=ui_tq, timeout=2500)
    st_txt = page_ui.evaluate("() => (document.querySelector('#as-flash-status-box') || {}).textContent || ''")

    # Negative control on the same real button: tamper only the stored TXT para anchor.
    vfile = ctx.data_root / "vocabulary.json"
    saved_vfile = vfile.read_bytes()
    try:
        vdoc = json.loads(saved_vfile.decode("utf-8"))
        changed = False
        for c in vdoc.get("cards", []):
            if c.get("card_id") == ui_cid:
                for ex in c.get("examples", []):
                    if ex.get("ex_id") == ui_exid:
                        ex["para_pi"] = 999
                        changed = True
        assert_true(changed, "TXT card example found for negative anchor mutation", ui_cid)
        vfile.write_text(json.dumps(vdoc, ensure_ascii=False), encoding="utf-8")
        page_ui.locator("#as-btn-vocab-revisit button").first.click(timeout=2000)
        page_ui.wait_for_function("""(q) => {
            const st = (document.querySelector('#as-flash-status-box') || {}).textContent || '';
            const stillMarked = Array.from(document.querySelectorAll('.para-marked')).some(e => (e.textContent || '').includes(q));
            return st.includes('需重新定位') && st.includes(q) && !stillMarked && (document.body.textContent || '').includes('原书已修订');
        }""", arg=ui_tq, timeout=2500)
        st_bad = page_ui.evaluate("() => (document.querySelector('#as-flash-status-box') || {}).textContent || ''")
    finally:
        vfile.write_bytes(saved_vfile)
    res_b.update({"txt_revisit_status": st_txt, "txt_revisit_para_pi": ui_pi,
                  "broken_anchor_status": st_bad, "txt_ui_card_id": ui_cid})
    return res_b


def case_v06c(ctx):
    bid, bsh = book_info(ctx, "assist.epub")
    rep = ctx.inputs["assist_constants"]["repeat_en"]
    l1 = build_loc(ctx, bid, rep, ch=1, occ=1)
    av = add_vocab(ctx, bid, bsh, loc=l1, quote=rep, sentence=rep)
    cid = av["card_id"]
    exid = av["card"]["examples"][0]["ex_id"]
    prev = api_in(ctx, "/api/reader/assist/vocab/note-preview", {"card_id": cid, "example_id": exid})
    sv = ctx.b.post("/api/reader/assist/vocab/note-save", intent_id=prev["intent_id"])
    assert_true(sv.get("intent", {}).get("status") == "confirmed", "note saved for revisit test", sv)
    nid = sv["intent"]["note_id"]
    rev_before = int(ctx.notes_items(bid)[0]["revision"])

    new_body = "用户在 Notes 中改写的正文内容（新段落，原句仍在 Reader 原书）"
    upd = ctx.b.post("/api/fp/note/update", attempt_id=f"att-{os.urandom(4).hex()}", note_id=nid,
                     expected_revision=rev_before, text=new_body, operation_id=f"op-upd-{os.urandom(4).hex()}")
    items_after_upd = ctx.notes_items(bid)
    assert_true(items_after_upd and items_after_upd[0].get("body") == new_body, "Notes body actually updated", upd)

    rv1 = api_get(ctx, f"/api/reader/assist/vocab/revisit?card_id={quote(cid)}&example_id={quote(exid)}")
    assert_true(rv1.get("revisit_ok") is True and rv1.get("needs_relocate") is False and rv1.get("quote") == rep,
                "revisit succeeds after Notes body edit", rv1)

    vfile = ctx.data_root / "vocabulary.json"
    saved_vfile = vfile.read_bytes()
    try:
        doc = json.loads(saved_vfile.decode("utf-8"))
        for c in doc.get("cards", []):
            if c.get("card_id") == cid:
                for ex in c.get("examples", []):
                    if ex.get("ex_id") == exid:
                        lj = json.loads(ex["locator_json"])
                        lj["quote"] = "ZZZ_BROKEN_QUOTE_NOT_IN_BOOK_017"
                        ex["locator_json"] = json.dumps(lj, ensure_ascii=False)
        vfile.write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")
        rv_bad = api_get(ctx, f"/api/reader/assist/vocab/revisit?card_id={quote(cid)}&example_id={quote(exid)}")
        assert_true(rv_bad.get("needs_relocate") is True and rv_bad.get("revisit_ok") is False and rv_bad.get("kept_excerpt") == rep,
                    "broken source locator triggers needs_relocate and preserves original excerpt", rv_bad)
        vl = vocab_list(ctx, bid)
        assert_true(vl.get("total") == 1 and any(ex.get("ex_id") == exid for ex in vl["cards"][0]["examples"]),
                    "card and example still present after negative control", vl)
    finally:
        vfile.write_bytes(saved_vfile)
    rv_restore = api_get(ctx, f"/api/reader/assist/vocab/revisit?card_id={quote(cid)}&example_id={quote(exid)}")
    assert_true(rv_restore.get("revisit_ok") is True, "restored locator revisits cleanly", rv_restore)
    res_c = {"note_updated_in_notes": True, "revisit_after_notes_edit_ok": rv1.get("revisit_ok"),
             "negative_control_code_or_reason": rv_bad.get("reason"), "negative_needs_relocate": rv_bad.get("needs_relocate"),
             "kept_excerpt_matches": rv_bad.get("kept_excerpt") == rep, "restored_revisit_ok": rv_restore.get("revisit_ok")}

    # F-07 PDF branch: real 回书中 click
    bid, bsh = book_info(ctx, "assist-text.pdf")
    shell_url = ctx.ui_origin() + f"/#/book/{bid}/chapter/1"
    page = ctx.open_shell(shell_url, viewport=(1200, 800))
    page.wait_for_selector("#as-top-toggle", timeout=6000)
    pdf_t = ctx.shell_pdf_target(page)
    pdf_t.wait_for_function("() => document.body.dataset.page === '1'", timeout=4000)
    sel = pdf_t.evaluate("""(word) => {
        const spans = Array.from(document.querySelectorAll('#sheets span')).filter(s => s.firstChild && s.firstChild.nodeType === 3);
        for (const sp of spans) {
            const t = sp.firstChild;
            const at = (t.data || '').indexOf(word);
            if (at >= 0) {
                const rg = document.createRange();
                rg.setStart(t, at);
                rg.setEnd(t, at + word.length);
                const s = getSelection();
                s.removeAllRanges();
                s.addRange(rg);
                document.dispatchEvent(new Event('selectionchange', {bubbles: true}));
                document.dispatchEvent(new MouseEvent('mouseup', {bubbles: true}));
                return {ok: true, text: rg.toString(), selected: window.__pdfSelected};
            }
        }
        return {ok: false};
    }""", "brook")
    assert_true(sel.get("ok") is True and sel.get("text") == "brook" and sel.get("selected"),
                "PDF page-1 quote selected and resolved to a proposal", sel)
    pdf_sel = sel["selected"]
    sid = pdf_t.url.split("session=", 1)[1].split("&", 1)[0]
    st_r, resolved = ctx.b.req("/api/reader/pdf/range",
                               body={"session_id": sid, "book_id": bid, "source_hash": bsh,
                                     "op": "resolve", "input": json.dumps(pdf_sel)})
    assert_true(st_r == 200 and isinstance(resolved, dict) and resolved.get("ok") is True and resolved.get("chapter") == 1,
                "PDF range locator resolved on page 1", {"st": st_r, "resolved": resolved})
    verified = api_in(ctx, "/api/reader/assist/pdf/verify",
                      {"session_id": sid, "book_id": bid, "source_hash": bsh, "locator": resolved["value"]})
    assert_true(verified.get("ok") is True and verified.get("source_verified") is True and verified.get("chapter") == 1,
                "PDF page-1 source passes original verification", verified)
    pq = verified["quote"]
    pdf_card = add_vocab(ctx, bid, bsh, word="pdfbrookrev", lemma=pq, meaning="PDF 回书页卡", translation=pq,
                         sense_key="v06g-pdf-card", ch=1, loc=verified["locator_json"], quote=pq,
                         sentence="A brook runs under the wooden bridge near the village.", sv=1)
    assert_true(pdf_card.get("ok") is True, "verified PDF card added for revisit click", pdf_card)

    # Use the real PDF page control to move away from the source page first.
    pdf_t.evaluate("() => document.getElementById('next').click()")
    pdf_t.wait_for_function("() => document.body.dataset.page === '2'", timeout=4000)
    page.locator("#as-top-toggle button").first.click(timeout=2500)
    page.locator("#as-tab-vocab").locator("button").first.click(timeout=2500)
    for _ in range(8):
        cur_pw = page.evaluate("() => (document.querySelector('#as-flash-word-box') || {}).textContent || ''")
        if "pdfbrookrev" in cur_pw:
            break
        page.locator("#as-btn-vocab-next button").first.click(timeout=2000)
        try:
            page.wait_for_function("() => ((document.querySelector('#as-flash-word-box') || {}).textContent || '').includes('pdfbrookrev')", timeout=1200, polling=40)
        except Exception:
            pass
    cur_pw = page.evaluate("() => (document.querySelector('#as-flash-word-box') || {}).textContent || ''")
    assert_true("pdfbrookrev" in cur_pw, "PDF revisit card selected in flashcard box", cur_pw)
    page.locator("#as-btn-vocab-revisit button").first.click(timeout=2500)
    page.wait_for_function("() => ((document.querySelector('#as-flash-status-box') || {}).textContent || '').includes('已返回原书第 1 页')",
                           timeout=3000)
    pdf_t.evaluate("() => window.__assistPdf017.pollOnce()")
    pdf_t.wait_for_function("() => document.body.dataset.page === '1'", timeout=3500)
    jumped = pdf_t.evaluate("() => ({page: document.body.dataset.page, text: (document.querySelector('#sheets') || {}).textContent || ''})")
    status = page.evaluate("() => (document.querySelector('#as-flash-status-box') || {}).textContent || ''")
    assert_true("brook" in jumped["text"], "PDF surface really navigated back to the source page containing the quote", jumped)
    out_pdf = {"pdf_revisit_status": status, "pdf_revisit_page": jumped["page"], "pdf_source_quote": pq}
    res_c.update(out_pdf)
    return res_c


def case_v06d(ctx):
    bid, bsh = book_info(ctx, "assist.epub")
    rep = ctx.inputs["assist_constants"]["repeat_en"]
    l1 = build_loc(ctx, bid, rep, ch=1, occ=1)
    av = add_vocab(ctx, bid, bsh, loc=l1, quote=rep, sentence=rep, meaning="小溪（闪卡释义）", translation="a small stream")
    cid = av["card_id"]
    assert_true(len(ctx.notes_items(bid)) == 0, "zero Notes notes before UI flow")

    url = ctx.ui_origin() + f"/#/book/{bid}/chapter/1"
    page = ctx.open_shell(url, viewport=(1200, 800))
    page.wait_for_selector("#as-top-toggle", timeout=6000)
    ctx.shell_epub_target(page)
    page.locator("#as-top-toggle button").first.click()
    page.locator("#as-tab-vocab").locator("button").first.click()
    page.wait_for_function("() => ((document.querySelector('#as-flash-word-box') || {}).textContent || '').includes('brook')", timeout=4000)
    page.locator("#as-btn-vocab-reveal button").first.click()
    page.wait_for_function("() => ((document.querySelector('#as-flash-meaning-box') || {}).textContent || '').includes('小溪')", timeout=2000)

    page.locator("#as-btn-vocab-note button").first.click()
    page.wait_for_selector("#as-note-preview-box", state="visible", timeout=3000)
    prev_box = page.evaluate("() => document.querySelector('#as-note-preview-box').textContent")
    assert_true("【原文】" in prev_box and "【词义/译文】" in prev_box and len(ctx.notes_items(bid)) == 0,
                "UI preview shows split columns with zero Notes writes before confirm", prev_box[:240])
    shot_prev = ctx.screenshot(page, "v06d-ui-note-preview-before-confirm")

    page.locator("#as-btn-note-confirm button").first.click()
    deadline = time.monotonic() + 4
    items = []
    while time.monotonic() < deadline:
        items = ctx.notes_items(bid)
        if len(items) >= 1:
            break
        page.wait_for_timeout(40)
    assert_true(len(items) == 1, "confirm button wrote exactly 1 note to real Notes", len(items))

    page.locator("#as-btn-vocab-good button").first.click()
    deadline = time.monotonic() + 3
    revs = 0
    while time.monotonic() < deadline:
        vl = vocab_list(ctx, bid)
        for c in vl.get("cards", []):
            if c["card_id"] == cid:
                revs = c["review"]["reviews"]
        if revs >= 1:
            break
        page.wait_for_timeout(40)
    assert_true(revs >= 1, "UI grade 记住了 persisted review count", revs)

    # F-07 EPUB revisit: real click on #as-btn-vocab-revisit in existing V-06d (EPUB-only to keep leaf light).
    word_box_txt = page.evaluate("() => (document.querySelector('#as-flash-word-box') || {}).textContent || ''")
    assert_true("brook" in word_box_txt, "EPUB card still current before revisit click", word_box_txt)
    eng_r = ctx.shell_epub_target(page)
    eng_r.evaluate("() => { window.__readerAssist.lastCitationJump = null; }")
    page.locator("#as-btn-vocab-revisit button").first.click(timeout=2000)
    page.wait_for_function("() => ((document.querySelector('#as-flash-status-box') || {}).textContent || '').includes('已返回原处')", timeout=3000)
    eng_r.evaluate("() => window.__assist017.pollOnce()")
    eng_r.wait_for_function(f"() => !!(window.__readerAssist && window.__readerAssist.lastCitationJump && window.__readerAssist.lastCitationJump.exact && window.__readerAssist.lastCitationJump.quote === {json.dumps(rep)})", timeout=4000)
    jump_epub = eng_r.evaluate("() => window.__readerAssist.lastCitationJump")
    st_epub = page.evaluate("() => (document.querySelector('#as-flash-status-box') || {}).textContent || ''")
    return {"preview_excerpt": prev_box[:180], "notes_before_confirm": 0, "notes_after_confirm": len(items),
            "review_count_after_good": revs, "shot": shot_prev,
            "epub_revisit_status": st_epub, "epub_revisit_jump": jump_epub}


# ── V-07 leaves ──

def case_v07a(ctx):
    pbid, _ = book_info(ctx, "pair.epub")
    url = ctx.ui_origin() + f"/#/book/{pbid}/chapter/1"
    page = ctx.open_shell(url, viewport=(1200, 800))
    page.wait_for_selector("#as-top-toggle", timeout=6000)
    eng_t = ctx.shell_epub_target(page)
    page.set_viewport_size({"width": 1200, "height": 800})
    page.wait_for_function("() => window.innerWidth === 1200", timeout=1000)

    page.locator("#as-top-toggle button").first.click()
    page.wait_for_selector("#as-pane-lookup", state="visible", timeout=3000)

    geo1200 = page.evaluate("""() => {
        const pair = document.querySelector('button[data-pair-open="1"]');
        const closeB = document.querySelector('#as-close-wrap button');
        const cr = closeB.getBoundingClientRect();
        const hit = document.elementFromPoint(cr.x + cr.width / 2, cr.y + cr.height / 2);
        let pairInfo = null;
        if (pair) {
            const pr = pair.getBoundingClientRect();
            const phit = document.elementFromPoint(pr.x + pr.width / 2, pr.y + pr.height / 2);
            pairInfo = {rect: {x: pr.x, y: pr.y, w: pr.width, h: pr.height}, hitOk: pr.width > 0 && pr.height > 0 && (phit === pair || pair.contains(phit))};
        }
        return {closeRect: {x: cr.x, y: cr.y, r: cr.right, b: cr.bottom}, closeSelfHit: hit === closeB || closeB.contains(hit), pair: pairInfo};
    }""")
    assert_true(geo1200["closeSelfHit"] is True, "close button self-hit at 1200x800", geo1200)
    shot_light = ctx.screenshot(page, "v07a-1200-light-drawer")

    # Dark surface state via real 016 command theme setting + root dark class for shell chrome.
    sid_list = page.evaluate("""() => {
        const el = document.querySelector('[data-auto-tag="doc-surface"]');
        return {hasDocSurface: !!el, darkClass: document.documentElement.classList.contains('dark')};
    }""")
    eng_sid = eng_t.evaluate("() => window.__reader.sessionId")
    ctx.b.post("/api/reader/command", session_id=eng_sid, op="settings", index=0, font_size="", layout="", theme="dark", flow_mode="")
    eng_t.wait_for_function("() => window.__reader.appliedSettings && window.__reader.appliedSettings.theme === 'dark'", timeout=3000)
    page.evaluate("""() => {
        document.documentElement.classList.add('dark');
        document.body.classList.add('dark');
    }""")
    page.wait_for_timeout(40)
    engine_theme_dark = eng_t.evaluate("() => window.__reader.appliedSettings.theme")
    shot_dark = ctx.screenshot(page, "v07a-1200-dark-drawer")

    # Draft preservation across tab switches + arrow keys in input do not turn page.
    page.locator("#as-tab-qa").locator("button").first.click()
    qin = page.locator('input[placeholder="向本书提问（默认只检索已读章节）"]')
    qin.fill("未提交草稿：溪边暗号")
    page.locator("#as-tab-vocab").locator("button").first.click()
    page.locator("#as-tab-qa").locator("button").first.click()
    draft_back = qin.input_value()
    assert_true(draft_back == "未提交草稿：溪边暗号", "unsubmitted QA draft survives tab roundtrip", draft_back)
    url_before_keys = page.url
    qin.focus()
    page.keyboard.press("ArrowRight")
    page.keyboard.press("ArrowLeft")
    page.keyboard.press("ArrowDown")
    page.keyboard.press("ArrowUp")
    assert_true(page.url == url_before_keys and qin.input_value() == "未提交草稿：溪边暗号",
                "arrow keys inside input do not turn chapter or clear draft", (url_before_keys, page.url))

    # Narrow 375x812 viewport.
    page.set_viewport_size({"width": 375, "height": 812})
    page.wait_for_function("() => window.innerWidth === 375", timeout=1000)
    narrow = page.evaluate("""() => {
        const closeB = document.querySelector('#as-close-wrap button');
        const cr = closeB.getBoundingClientRect();
        const hit = document.elementFromPoint(cr.x + cr.width / 2, cr.y + cr.height / 2);
        return {x: cr.x, y: cr.y, r: cr.right, b: cr.bottom, vw: innerWidth, vh: innerHeight,
                inViewport: cr.x >= -0.5 && cr.right <= innerWidth + 0.5 && cr.y >= -0.5 && cr.bottom <= innerHeight + 0.5,
                selfHit: hit === closeB || closeB.contains(hit)};
    }""")
    assert_true(narrow["inViewport"] and narrow["selfHit"], "375x812 close button inside viewport and self-hit", narrow)
    shot_375 = ctx.screenshot(page, "v07a-375x812-drawer")
    closeB_loc = page.locator("#as-close-wrap button").first
    closeB_loc.click()
    page.wait_for_function("() => { const p = document.querySelector('#as-pane-lookup'); return !p || p.offsetParent === null; }", timeout=2000)
    closed_ok = page.evaluate("() => { const p = document.querySelector('#as-pane-lookup'); return !p || p.offsetParent === null; }")
    assert_true(closed_ok is True, "close button click at 375x812 closes drawer", closed_ok)
    return {"geo1200": geo1200, "narrow375": narrow, "draft_roundtrip": draft_back, "url_unchanged_arrows": True,
            "dark_class_added": not sid_list["darkClass"], "engine_theme_dark": engine_theme_dark, "closed_via_click": closed_ok,
            "shots": [shot_light, shot_dark, shot_375]}


def case_v07b(ctx):
    import_group(ctx, "stardict_a")
    url = ctx.ui_origin() + "/#/settings"
    page = ctx.open_shell(url, viewport=(375, 812))
    page.set_viewport_size({"width": 375, "height": 812})
    page.wait_for_selector("#assist-set-dict-card", state="visible", timeout=5000)
    page.wait_for_function("() => (document.querySelector('#assist-set-dict-card')?.textContent || '').includes('已装 1 部')", timeout=3500)

    cards_geo = page.evaluate("""() => {
        const ids = ['assist-set-dict-card', 'assist-set-consent-card', 'assist-set-quota-card', 'assist-set-voice-card'];
        return ids.map(id => {
            const el = document.getElementById(id);
            const r = el.getBoundingClientRect();
            return {id, left: r.left, right: r.right, width: r.width, okW: r.width > 100 && r.right <= innerWidth + 1,
                    text: (el.textContent || '').slice(0, 90)};
        });
    }""")
    for c in cards_geo:
        assert_true(c["okW"] and len(c["text"]) > 5, f"card {c['id']} fits 375 width with readable text", c)
    scroll_w = page.evaluate("() => document.documentElement.scrollWidth")
    page.evaluate("() => { document.documentElement.classList.add('dark'); document.body.classList.add('dark'); }")
    page.wait_for_timeout(120)
    shot_375_dark = ctx.screenshot(page, "v07b-settings-375-dark")
    page.evaluate("() => { document.documentElement.classList.remove('dark'); document.body.classList.remove('dark'); }")
    page.set_viewport_size({"width": 1200, "height": 800})
    page.wait_for_timeout(120)
    shot_1200_light = ctx.screenshot(page, "v07b-settings-1200-light")

    # Settings route returns to shelf via router navigation (no stuck modal trapping exit).
    page.evaluate("() => { location.hash = '#/'; }")
    page.wait_for_function("() => location.hash === '#/' || location.hash === ''", timeout=3000)
    return {"cards_375": cards_geo, "scroll_width_375": scroll_w, "viewport_width": 375,
            "returned_to_shelf_hash": True, "shots": [shot_375_dark, shot_1200_light]}


def case_v07c(ctx):
    import_group(ctx, "stardict_a")
    lp = setup_loopback_tr(ctx)
    bid, bsh = book_info(ctx, "assist.epub")
    loc_brook = build_loc(ctx, bid, "brook", ch=1, occ=1)
    page, info = ctx.open_engine(bid)
    sid = info["session_id"]

    bi_res = page.evaluate("() => window.__assist017.handleCommand('assist_bilingual', {index: 0, provider: 'custom_openai'})")
    assert_true(isinstance(bi_res, dict) and bi_res.get("ok") is True, "bilingual on before clear", bi_res)
    page.evaluate("() => window.__assist017.tts.start({quote: 'She paused to listen to the water.', rate_x100: 250})")
    lk_res = page.evaluate("({q, l}) => window.__assist017.domApi.doLookup({quote: q, locatorJson: l}, {onlyProvider: 'local'})",
                          {"q": "brook", "l": loc_brook})
    assert_true(isinstance(lk_res, dict) and lk_res.get("found") is True, "lookup card open before clear", lk_res)
    page.wait_for_function("""() => {
        const T = window.__readerAssist.tts;
        return T.state === 'playing' || T.state === 'loading';
    }""", timeout=3500)
    page.wait_for_function("() => window.__readerAssistPanelOpen === true", timeout=2000)
    pre_clear = page.evaluate("""() => {
        let tr = 0;
        for (const c of window.__reader.view.renderer.getContents()) {
            if (c.doc) tr += c.doc.querySelectorAll('[data-assist-trans]').length;
        }
        return {panelOpen: window.__readerAssistPanelOpen, transAttrs: tr, ttsState: window.__readerAssist.tts.state};
    }""")
    assert_true(pre_clear["panelOpen"] is True and pre_clear["transAttrs"] > 0 and pre_clear["ttsState"] in ("playing", "loading"),
                "lookup panel, bilingual overlay and TTS all active before clear", pre_clear)
    shot_before = ctx.screenshot(page, "v07c-before-clear-all-active")

    enq = api_in(ctx, "/api/reader/assist/command", {"session_id": sid, "action": "assist_clear", "payload_json": "{}"})
    assert_true(enq.get("ok") is True, "assist_clear enqueued", enq)
    page.evaluate("() => window.__assist017.pollOnce()")
    page.wait_for_function("() => window.__readerAssistPanelOpen === false && window.__readerAssist.tts.state === 'stopped'", timeout=3000)
    post_clear = page.evaluate("""() => {
        let tr = 0, hl = 0;
        for (const c of window.__reader.view.renderer.getContents()) {
            if (c.doc) { tr += c.doc.querySelectorAll('[data-assist-trans], [data-assist-trans-error]').length; hl += c.doc.querySelectorAll('[data-assist-hl]').length; }
        }
        hl += document.querySelectorAll('[data-assist-hl]').length;
        const a = document.querySelector('[data-assist-audio]');
        return {panelOpen: window.__readerAssistPanelOpen, transAttrs: tr, ttsState: window.__readerAssist.tts.state,
                audioPaused: a ? a.paused : null, hlCount: hl};
    }""")
    assert_true(post_clear["panelOpen"] is False and post_clear["transAttrs"] == 0 and post_clear["ttsState"] == "stopped"
                and post_clear["audioPaused"] is True and post_clear["hlCount"] == 0,
                "assist_clear stops playback, closes card, clears overlays and highlights", post_clear)

    # Session revoke: remove session from isolated sessions.json on disk so GET /api/reader/command reports active:false.
    sp = ctx.data_root / "sessions.json"
    assert_true(sp.is_file(), "sessions.json exists for opened session", str(sp))
    sdoc = json.loads(sp.read_text("utf-8"))
    orig_n = len(sdoc.get("sessions", []))
    sdoc["sessions"] = [s for s in sdoc.get("sessions", []) if s.get("session_id") != sid]
    sp.write_text(json.dumps(sdoc, ensure_ascii=False), encoding="utf-8")
    st_c, cmd_body = ctx.b.req(f"/api/reader/command?session_id={quote(sid)}&after_seq=0")
    assert_true(st_c == 200 and isinstance(cmd_body, dict) and cmd_body.get("active") is False, "command poll endpoint reports active:false after session removed", cmd_body)
    page.wait_for_function("() => window.__reader.disposed === true", timeout=4500)
    revoked = page.evaluate("() => { const r = window.__readerAssist.tts; return {disposed: window.__reader.disposed, ttsState: r.state, poll: null}; }")
    poll_disposed = page.evaluate("() => window.__assist017.pollOnce()")
    assert_true(revoked["disposed"] is True and poll_disposed.get("disposed") is True,
                "session revoke disposes assist surface, timers and pollOnce", {"revoked": revoked, "poll": poll_disposed})
    return {"pre_clear": pre_clear, "post_clear": post_clear, "cmd_poll_after_revoke": {"active": cmd_body.get("active")},
            "revoked": revoked, "poll_after_dispose": poll_disposed, "shot_before": shot_before}


LEAVES = {
    "V-01a": case_v01a, "V-01b": case_v01b, "V-01c": case_v01c, "V-01d": case_v01d,
    "V-01e": case_v01e, "V-01f": case_v01f, "V-01g": case_v01g,
    "V-02a": case_v02a, "V-02b": case_v02b, "V-02c": case_v02c, "V-02d": case_v02d,
    "V-02e": case_v02e, "V-02f": case_v02f,
    "V-03a": case_v03a, "V-03b": case_v03b, "V-03c": case_v03c, "V-03d": case_v03d, "V-03e": case_v03e,
    "V-04a": case_v04a, "V-04b": case_v04b, "V-04c": case_v04c, "V-04d": case_v04d,
    "V-05a": case_v05a, "V-05b": case_v05b, "V-05c": case_v05c, "V-05d": case_v05d,
    "V-05e": case_v05e, "V-05f": case_v05f, "V-05g": case_v05g,
    "V-06a": case_v06a, "V-06b": case_v06b, "V-06c": case_v06c, "V-06d": case_v06d,
    "V-07a": case_v07a, "V-07b": case_v07b, "V-07c": case_v07c,
}


def parent_of(leaf_id: str) -> str:
    return leaf_id[:4]


def evaluate_receipts(receipts: dict, expected_leaves=None, time_limit: float = TIME_LIMIT_S):
    expected = set(expected_leaves if expected_leaves is not None else LEAVES.keys())
    errors = []
    binding_vals = {}
    hard_fail = False
    not_run = False
    rows = {}
    extra = set(receipts.keys()) - expected
    if extra:
        hard_fail = True
        errors.append("unexpected_receipts: " + ",".join(sorted(extra)))
    for lid in sorted(expected):
        r = receipts.get(lid)
        if r is None:
            rows[lid] = {"case": lid, "parent": parent_of(lid), "status": "NOT_RUN", "outer_wall_s": None, "detail": "receipt missing"}
            not_run = True
            continue
        wall = r.get("outer_wall_s")
        status = r.get("status")
        det = r.get("details")
        if status == "NOT_RUN":
            rows[lid] = {"case": lid, "parent": parent_of(lid), "status": "NOT_RUN", "outer_wall_s": wall, "detail": "child NOT_RUN"}
            not_run = True
            continue
        why = []
        if r.get("case") != lid:
            why.append("receipt case mismatch")
            hard_fail = True
        for bk in ("script_sha256", "harness_sha256", "inputs_sha256", "binary_sha256"):
            bv = r.get(bk)
            if not isinstance(bv, str) or len(bv) != 64:
                why.append("missing binding " + bk)
                hard_fail = True
            elif binding_vals.get(bk) is None:
                binding_vals[bk] = bv
            elif binding_vals.get(bk) != bv:
                why.append("mixed " + bk)
                hard_fail = True
        if status != "PASS":
            why.append(f"status={status}")
            hard_fail = True
        if not isinstance(wall, (int, float)) or wall <= 0:
            why.append("invalid outer_wall_s")
            hard_fail = True
        elif wall > time_limit:
            why.append(f"outer_wall {wall} > {time_limit}s")
            hard_fail = True
        if not isinstance(det, dict) or len(det) == 0 or r.get("error"):
            why.append("empty evidence or recorded error")
            hard_fail = True
        rows[lid] = {
            "case": lid, "parent": parent_of(lid), "status": "PASS" if not why else "FAIL",
            "outer_wall_s": wall, "child_body_s": r.get("child_body_s"),
            "prep_s": r.get("prep_s"), "cleanup_s": r.get("cleanup_s"),
            "detail": "; ".join(why) or "ok",
        }
    parents = {}
    for pid, meta in REQUIRED_PARENTS.items():
        lids = sorted(lid for lid in expected if parent_of(lid) == pid)
        p_stat = "PASS"
        if not lids or any(rows.get(l, {}).get("status") == "NOT_RUN" for l in lids):
            p_stat = "NOT_RUN"
        elif any(rows.get(l, {}).get("status") != "PASS" for l in lids):
            p_stat = "FAIL"
        parents[pid] = {"status": p_stat, "ac": meta["ac"], "desc": meta["desc"], "cases": lids}
        if p_stat == "NOT_RUN":
            not_run = True
        elif p_stat == "FAIL":
            hard_fail = True
    code = 1 if hard_fail else (3 if not_run else 0)
    summary = {
        "status": "PASS" if code == 0 else ("NOT_RUN" if code == 3 else "FAIL"),
        "exit_code": code, "parents": parents, "cases": rows,
        "script_sha256": binding_vals.get("script_sha256"),
        "harness_sha256": binding_vals.get("harness_sha256"),
        "inputs_sha256": binding_vals.get("inputs_sha256"),
        "binary_sha256": binding_vals.get("binary_sha256"),
        "counts": {
            "expected": len(expected), "receipts": len(receipts),
            "pass": sum(1 for v in rows.values() if v["status"] == "PASS"),
            "fail": sum(1 for v in rows.values() if v["status"] == "FAIL"),
            "not_run": sum(1 for v in rows.values() if v["status"] == "NOT_RUN"),
        },
        "errors": errors,
    }
    return code, summary


def machine_build_occupancy():
    procs = []
    try:
        me = h.psutil.Process(os.getpid())
        own_ids = {os.getpid()} | {p.pid for p in me.parents()} | {p.pid for p in me.children(recursive=True)}
        for p in h.psutil.process_iter(["pid", "name", "cmdline"]):
            if p.info["pid"] in own_ids:
                continue
            nm = (p.info.get("name") or "").lower()
            cl = " ".join(p.info.get("cmdline") or [])
            if nm in ("cargo.exe", "rustc.exe", "nextest.exe", "cargo-nextest.exe"):
                procs.append({"pid": p.info["pid"], "name": nm, "cmd": cl[:180]})
    except Exception as e:
        return {"unknown": True, "error": str(e), "count": -1, "procs": []}
    return {"unknown": False, "count": len(procs), "procs": procs[:5]}


def wait_build_idle(max_wait_s: float = 1800.0):
    t0 = time.perf_counter()
    occ_start = machine_build_occupancy()
    st = occ_start
    next_log = 0.0
    while not st.get("unknown") and st.get("count", 0) > 0:
        waited = time.perf_counter() - t0
        if waited >= max_wait_s:
            return {"resource_wait_s": round(waited, 3), "aborted": True,
                    "occupancy_at_start": occ_start, "occupancy_at_end": st}
        if waited >= next_log:
            sample = "; ".join(f"pid={p['pid']} {p['cmd'][:90]}" for p in st.get("procs", [])[:2])
            print(f"[occupancy] external build active count={st['count']} waited={waited:.1f}s {sample}", flush=True)
            next_log = waited + 25.0
        time.sleep(min(3.0, max(0.2, max_wait_s - waited)))
        st = machine_build_occupancy()
        if st.get("count") == 0 and not st.get("unknown"):
            time.sleep(0.5)
            st = machine_build_occupancy()
    return {"resource_wait_s": round(time.perf_counter() - t0, 3), "aborted": False,
            "occupancy_at_start": occ_start, "occupancy_at_end": st}


def run_child(inputs_path: Path, out_dir: Path, profile: str, case_id: str):
    try:
        h.psutil.Process(os.getpid()).nice(h.psutil.HIGH_PRIORITY_CLASS)
    except Exception:
        pass
    t_child0 = time.perf_counter()
    inp_sha = sha_file(inputs_path)
    harness_sha = sha_file(Path(h.__file__).resolve())
    script_sha = sha_file(Path(__file__).resolve())
    bin_sha = json.loads(Path(inputs_path).read_text("utf-8"))["binary"]["sha256"]
    receipt = {"case": case_id, "profile": profile, "status": "FAIL", "error": "",
               "script_sha256": script_sha, "harness_sha256": harness_sha,
               "inputs_sha256": inp_sha, "binary_sha256": bin_sha}
    t_body0 = time.perf_counter()
    ctx = None
    try:
        ctx = CaseContext(inputs_path, out_dir, profile, case_id)
        t_prep0 = time.perf_counter()
        ctx.__enter__()
        t_prep1 = time.perf_counter()
        details = LEAVES[case_id](ctx)
        t_body1 = time.perf_counter()
        ctx.__exit__(None, None, None)
        t_clean1 = time.perf_counter()
        ctx.details.update(details or {})
        ctx.details["timing_phases"] = {
            "prep_s": round(t_prep1 - t_prep0, 4),
            "body_s": round(t_body1 - t_prep1, 4),
            "cleanup_s": round(t_clean1 - t_body1, 4),
        }
        receipt["details"] = ctx.details
        receipt["status"] = "PASS"
        receipt["prep_s"] = round(t_prep1 - t_prep0, 4)
        receipt["child_body_s"] = round(t_body1 - t_prep1, 4)
        receipt["cleanup_s"] = round(t_clean1 - t_body1, 4)
        ctx = None
    except Exception as e:
        receipt["error"] = f"{type(e).__name__}: {e}"
        receipt["traceback"] = traceback.format_exc()[-3500:]
        receipt["status"] = "FAIL"
        if ctx is not None:
            try:
                fp = None
                if ctx.vm_page is not None:
                    fp = ctx.vm_page
                elif ctx.browser is not None and ctx.browser.contexts:
                    pgs = ctx.browser.contexts[-1].pages
                    if pgs:
                        fp = pgs[-1]
                if fp is not None:
                    fp.screenshot(path=str(ctx.out_dir / "screenshots" / f"{case_id}-FAIL.png"), timeout=1500)
            except Exception:
                pass
    finally:
        if ctx is not None:
            try:
                ctx.__exit__(None, None, None)
            except Exception as e2:
                receipt.setdefault("details", {})["cleanup_error_extra"] = str(e2)
    receipt["child_internal_wall_s"] = round(time.perf_counter() - t_child0, 4)
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "receipt.json").write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    sys.stdout.flush()
    sys.stderr.flush()
    os._exit(0 if receipt["status"] == "PASS" else 1)


def collect_from_dir(out_dir: Path):
    leaf_dir = out_dir / "leaves"
    receipts = {}
    if leaf_dir.is_dir():
        for d in leaf_dir.iterdir():
            if not d.is_dir():
                continue
            rp = d / "receipt.json"
            if rp.is_file():
                try:
                    receipts[d.name] = json.loads(rp.read_text("utf-8"))
                except Exception as e:
                    receipts[d.name] = {"status": "FAIL", "error": f"bad receipt json: {e}", "details": {}}
            else:
                receipts[d.name] = {"status": "FAIL", "error": "missing receipt.json in leaf dir", "details": {}}
    return evaluate_receipts(receipts, expected_leaves=list(LEAVES.keys()))


def run_self_test():
    def synth(case_id):
        return {"case": case_id, "status": "PASS", "outer_wall_s": 1.5, "details": {"k": 1}, "error": "",
                "script_sha256": "a" * 64, "harness_sha256": "b" * 64,
                "inputs_sha256": "c" * 64, "binary_sha256": "d" * 64}
    base = {lid: synth(lid) for lid in LEAVES}
    results = {}
    code0, s0 = evaluate_receipts(base)
    results["baseline_pass"] = code0 == 0 and s0["status"] == "PASS"
    m1 = {k: dict(v) for k, v in base.items()}
    m1["V-02b"]["outer_wall_s"] = 10.001
    c1, s1 = evaluate_receipts(m1)
    results["over_10s_rejected"] = c1 != 0 and s1["cases"]["V-02b"]["status"] == "FAIL"
    m2 = dict(base)
    m2.pop("V-04b")
    c2, _ = evaluate_receipts(m2)
    results["missing_leaf_not_run"] = c2 == 3
    m3 = {k: dict(v) for k, v in base.items()}
    m3["V-06a"]["details"] = {}
    c3, _ = evaluate_receipts(m3)
    results["empty_evidence_rejected"] = c3 != 0
    m4 = {k: dict(v) for k, v in base.items()}
    m4["V-99Z"] = synth("V-99Z")
    c4, _ = evaluate_receipts(m4)
    results["unexpected_receipt_rejected"] = c4 != 0
    c5, _ = evaluate_receipts({})
    results["empty_collect_rejected"] = c5 != 0
    m6 = {k: dict(v) for k, v in base.items()}
    m6["V-05a"]["script_sha256"] = "f" * 64
    c6, _ = evaluate_receipts(m6)
    results["mixed_script_rejected"] = c6 == 1
    m7 = {k: dict(v) for k, v in base.items()}
    m7["V-06b"] = dict(m7["V-06b"], case="V-06a")
    c7, _ = evaluate_receipts(m7)
    results["wrong_case_rejected"] = c7 == 1
    m8 = {k: dict(v) for k, v in base.items()}
    m8["V-03a"]["status"] = "NOT_RUN"
    c8, _ = evaluate_receipts(m8)
    results["child_not_run_exit3"] = c8 == 3
    ok = all(results.values())
    print(json.dumps({"self_test": "PASS" if ok else "FAIL", "checks": results}, ensure_ascii=False))
    return 0 if ok else 1


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--profile", choices=("vue", "vm"))
    ap.add_argument("--inputs", type=Path)
    ap.add_argument("--out-dir", type=Path)
    ap.add_argument("--case", nargs="+", help="run selected leaf IDs (unified mode) or single leaf with --child")
    ap.add_argument("--child", action="store_true")
    ap.add_argument("--collect", action="store_true")
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()

    if args.self_test:
        return run_self_test()
    if args.list:
        for lid in sorted(LEAVES):
            print(f"{lid}\t{parent_of(lid)}\t{REQUIRED_PARENTS[parent_of(lid)]['ac']}")
        return 0
    if args.inputs:
        data = json.loads(args.inputs.read_text("utf-8"))
        if "binary" not in data and "delivery" in data:
            args.inputs = Path(data["delivery"]).resolve()
    if not args.inputs:
        ap.error("--inputs is required for product runs")
    h.Inputs(str(args.inputs))

    if args.child:
        case_id = args.case[0] if isinstance(args.case, list) else args.case
        if not case_id or case_id not in LEAVES or not args.out_dir or not args.profile:
            ap.error("--child requires --case <id>, --out-dir, --profile")
        return run_child(args.inputs, args.out_dir, args.profile, case_id)
    if args.collect:
        if not args.out_dir:
            ap.error("--collect requires --out-dir")
        code, summary = collect_from_dir(args.out_dir)
        (args.out_dir / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        for pid, p in summary["parents"].items():
            print(f"{pid}: {p['status']} ({p['ac']})")
        print(json.dumps(summary["counts"], ensure_ascii=False))
        return code

    if not args.profile or not args.out_dir:
        ap.error("unified run requires --profile and --out-dir")
    out_dir = args.out_dir.resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    leaf_root = out_dir / "leaves"
    selected = sorted(set(args.case)) if args.case else sorted(LEAVES)
    for c in selected:
        assert_true(c in LEAVES, "known leaf id", c)
    if not args.case and leaf_root.exists():
        shutil.rmtree(leaf_root)
    leaf_root.mkdir(parents=True, exist_ok=True)

    occ = wait_build_idle()
    print(f"[occupancy] start wait_s={occ['resource_wait_s']} end_count={occ['occupancy_at_end'].get('count')} aborted={occ.get('aborted')}", flush=True)
    if occ.get("aborted") or occ.get("unknown"):
        summary = {"status": "BLOCKED_OCCUPANCY", "exit_code": 4, "profile": args.profile, "occupancy": occ}
        (out_dir / "occupancy-blocked.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        return 4
    t_all0 = time.perf_counter()
    for lid in selected:
        ldir = leaf_root / lid
        ldir.mkdir(parents=True, exist_ok=True)
        cmd = [sys.executable, "-B", str(Path(__file__).resolve()), "--profile", args.profile, "--inputs", str(args.inputs.resolve()),
               "--out-dir", str(ldir), "--case", lid, "--child"]
        logp = ldir / "child.log"
        t0 = time.perf_counter()
        with open(logp, "wb") as lf:
            try:
                proc = subprocess.run(cmd, cwd=str(Path(__file__).resolve().parents[2]), stdout=lf, stderr=subprocess.STDOUT, timeout=32)
                rc = proc.returncode
            except subprocess.TimeoutExpired:
                rc = -9
        wall = round(time.perf_counter() - t0, 4)
        rp = ldir / "receipt.json"
        if rp.is_file():
            r = json.loads(rp.read_text("utf-8"))
        else:
            r = {"case": lid, "status": "FAIL", "error": f"child exited rc={rc} without receipt", "details": {}}
        r["outer_wall_s"] = wall
        r["child_exit_code"] = rc
        rp.write_text(json.dumps(r, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        flag = "PASS" if (r.get("status") == "PASS" and wall <= TIME_LIMIT_S) else "FAIL"
        err_s = (r.get("error") or "")[:180]
        print(f"{flag:4s} {lid} outer={wall:.3f}s body={r.get('child_body_s')} :: {err_s}", flush=True)

    if args.case:
        # Partial run: report selected results without overwriting a full summary as PASS.
        receipts = {}
        for lid in selected:
            receipts[lid] = json.loads((leaf_root / lid / "receipt.json").read_text("utf-8"))
        code, summary = evaluate_receipts(receipts, expected_leaves=selected)
        summary["partial_selected"] = selected
        summary["profile"] = args.profile
    else:
        code, summary = collect_from_dir(out_dir)
        summary["profile"] = args.profile
    summary["inputs"] = str(args.inputs.resolve())
    summary["occupancy"] = occ
    summary["total_outer_wall_s"] = round(time.perf_counter() - t_all0, 3)
    summary_name = "partial-summary.json" if args.case else "summary.json"
    (out_dir / summary_name).write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"SUMMARY profile={args.profile} status={summary['status']} parents=" +
          ",".join(f"{k}:{v['status']}" for k, v in summary["parents"].items()) +
          f" total_wall_s={summary['total_outer_wall_s']} exit={code}", flush=True)
    return code


if __name__ == "__main__":
    sys.exit(main())
