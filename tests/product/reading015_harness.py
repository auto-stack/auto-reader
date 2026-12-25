"""Support harness for READER-015 product cases. Never builds anything.

All binaries, routes, UI bundles and fixtures are prebuilt by
prepare_reading_build.py and SHA-256 verified before any test action.
"""
from contextlib import contextmanager
import atexit
from http.client import HTTPConnection
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from functools import partial
from pathlib import Path
from threading import Thread, Event
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen
import hashlib
import json
import os
import secrets
import psutil
import shutil
import socket
import subprocess
import sys
import tempfile
import time

from playwright.sync_api import sync_playwright

NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)


_PW_SHARED = None


def get_pw():
    global _PW_SHARED
    if _PW_SHARED is None:
        _PW_SHARED = sync_playwright().start()
    return _PW_SHARED


@atexit.register
def _stop_shared_pw():
    global _PW_SHARED
    if _PW_SHARED is not None:
        try:
            _PW_SHARED.stop()
        except Exception:
            pass
        _PW_SHARED = None




def boost_own_tree(root_proc, stop_event=None, udf_marker=None):
    marker = str(udf_marker or "")
    boosted = set()
    def _one_pass():
        try:
            procs = [root_proc] + root_proc.children(recursive=True)
        except Exception:
            procs = []
        if marker:
            try:
                for p in psutil.process_iter(['name', 'cmdline']):
                    if p.pid not in boosted:
                        args = p.info['cmdline'] or []
                        for a in args:
                            if isinstance(a, str) and marker in a:
                                procs.append(p)
                                break
            except Exception:
                pass
        for pr in procs:
            try:
                pr.nice(psutil.HIGH_PRIORITY_CLASS)
                boosted.add(pr.pid)
            except Exception:
                pass
    _one_pass()
    if stop_event is None:
        return
    while not stop_event.is_set():
        _one_pass()
        stop_event.wait(0.12)


def kill_browser_fast(browser):
    """Kill browser OS process tree directly (avoids multi-second graceful CDP waits under load)."""
    if browser is None:
        return
    pid = None
    try:
        cdp = browser.new_browser_cdp_session()
        info = cdp.send("SystemInfo.getProcessInfo")
        for p in info.get("processInfo", []):
            if p.get("type") == "browser":
                pid = p.get("id")
                break
        try:
            cdp.detach()
        except Exception:
            pass
    except Exception:
        pid = None
    if pid:
        try:
            subprocess.run(["taskkill", "/PID", str(pid), "/T", "/F"], capture_output=True, timeout=5)
            return
        except Exception:
            pass
    try:
        browser.close()
    except Exception:
        pass



class PrepStale(RuntimeError):
    pass


def sha_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def unwrap(v):
    for _ in range(4):
        if isinstance(v, str) and v and v[0] in "{[\"":
            try:
                n = json.loads(v)
                if isinstance(n, (str, int, float)) and not v.startswith("\""):
                    break
                v = n
            except Exception:
                break
        else:
            break
    return v


def compact(v):
    return json.dumps(v, separators=(",", ":"), ensure_ascii=False)


CHROMIUM_RESTRICTED_PORTS = frozenset({
    1, 7, 9, 11, 13, 15, 17, 19, 20, 21, 22, 23, 25, 37, 42, 43, 53, 69, 77, 79, 87, 95, 101, 102, 103, 104,
    109, 110, 111, 113, 115, 117, 119, 123, 135, 137, 139, 143, 161, 179, 389, 427, 465, 512, 513, 514, 515,
    526, 530, 531, 532, 540, 548, 554, 556, 563, 587, 601, 636, 989, 990, 993, 995, 1719, 1720, 1723, 2049,
    3659, 4045, 4190, 5060, 5061, 6000, 6566, 6665, 6666, 6667, 6668, 6669, 6697, 10080,
})


def free_port():
    # Avoid Chromium ERR_UNSAFE_PORT destinations (net/base/port_util.cc restricted ports, e.g. 6666).
    for _ in range(200):
        with socket.socket() as s:
            s.bind(("127.0.0.1", 0))
            port = s.getsockname()[1]
        if port not in CHROMIUM_RESTRICTED_PORTS:
            return port
    raise RuntimeError("failed to allocate non-restricted loopback port")


class Inputs:
    def __init__(self, path):
        self.path = Path(path).resolve()
        self.data = json.loads(self.path.read_text("utf-8"))
        self._verify()

    def __getitem__(self, k):
        return self.data[k]

    def __contains__(self, k):
        return k in self.data

    def _check_entry(self, key):
        e = self.data.get(key)
        if not isinstance(e, dict) or "path" not in e or "sha256" not in e:
            raise PrepStale("manifest field missing: " + key)
        p = Path(e["path"])
        if not p.is_file():
            raise PrepStale("missing file for " + key)
        if sha_file(p) != e["sha256"]:
            raise PrepStale("sha mismatch: " + key)

    def _verify(self):
        for k in ("binary", "ui", "tool", "notes", "chrome", "grant", "engine_manifest", "fixtures_manifest"):
            self._check_entry(k)
        if "jade" in self.data and isinstance(self.data["jade"], dict):
            self._check_entry("jade")
        if "av" not in self.data or "routes" not in self.data["av"]:
            raise PrepStale("av routes missing")
        avr = self.data["av"]["routes"]
        if not Path(avr["path"]).is_file() or sha_file(avr["path"]) != avr["sha256"]:
            raise PrepStale("av routes sha")
        nui = Path(self.data["notes_ui"])
        for rel, dig in self.data["notes_ui_hashes"].items():
            f = nui / rel
            if not f.is_file() or sha_file(f) != dig:
                raise PrepStale("notes ui asset: " + rel)
        em = json.loads(Path(self.data["engine_manifest"]["path"]).read_text("utf-8"))
        assets_root = Path(self.data["engine_assets"])
        for rel, dig in em["files"].items():
            f = assets_root / rel
            if not f.is_file() or sha_file(f) != dig:
                raise PrepStale("engine asset: " + rel)
        snap = Path(self.data["snapshot"])
        if not (snap / "src/front/app.at").is_file():
            raise PrepStale("snapshot app.at missing")


class Backend:
    """Prebuilt Reader binary process with isolated AUTO_READER_DATA."""

    def __init__(self, inputs, work, data_root=None, **extra_env):
        self.inputs = inputs
        self.work = Path(work)
        self.work.mkdir(parents=True, exist_ok=True)
        self.data_root = Path(data_root) if data_root else Path(extra_env.get("AUTO_READER_DATA", str(self.work / "library")))
        self.extra_env = extra_env
        self.proc = None
        self.port = None
        self.base = None
        self._enter_env = None

    def __enter__(self):
        self.port = free_port()
        self.base = f"http://127.0.0.1:{self.port}"
        env = dict(os.environ,
                   AUTO_HTTP_PORT=str(self.port), AUTO_HTTP_BASE=self.base, AUTO_READER_PUBLIC_BASE=self.base,
                   AUTO_READER_DATA=str(self.data_root),
                   AUTO_READER_ENGINE_ASSETS=self.inputs["engine_assets"],
                   AUTO_HTTP_STEP_BUDGET="1000000000", AUTO_HTTP_REQUEST_TIMEOUT_MS="300000",
                   PYTHONUTF8="1")
        for k in ("NOTES_FP_CRED", "015_NOTES_DAEMON", "NOTES_DAEMON", "AUTO_READER_PDF_PROBE"):
            env.pop(k, None)
        env.update(self.extra_env)
        self.log_path = self.work / (Path(self.inputs["binary"]["path"]).stem + "-server.log")
        self._enter_env = dict(env)
        self._cwd = str(self.work)
        self.logf = open(self.log_path, "ab")
        self.proc = subprocess.Popen([self.inputs["binary"]["path"]], cwd=str(self.work), env=env,
                                     stdout=self.logf, stderr=self.logf, creationflags=NO_WINDOW)
        try:
            self.proc_boost_stop = None
            psutil.Process(self.proc.pid).nice(psutil.HIGH_PRIORITY_CLASS)
        except Exception:
            pass
        deadline = time.monotonic() + 6
        while time.monotonic() < deadline:
            try:
                with socket.create_connection(("127.0.0.1", self.port), timeout=0.05):
                    pass
                self.req("/api/library/books", timeout=1)
                return self
            except Exception:
                if self.proc.poll() is not None:
                    break
                time.sleep(0.03)
        self.__exit__(None, None, None)
        raise PrepStale("backend failed to listen; log=" + self.log_path.as_posix())

    def __exit__(self, *exc):
        t0 = time.perf_counter()
        try:
            if self.proc and self.proc.poll() is None:
                self.proc.terminate()
                try:
                    self.proc.wait(timeout=1.5)
                except subprocess.TimeoutExpired:
                    subprocess.run(["taskkill", "/PID", str(self.proc.pid), "/T", "/F"], capture_output=True, timeout=5)
                    try:
                        self.proc.wait(timeout=1.5)
                    except Exception:
                        pass
        finally:
            if self.logf:
                self.logf.close()
        return False

    def req(self, route, body=None, method=None, raw=None, content_type="application/json", timeout=20):
        data = raw if raw is not None else (compact(body).encode("utf-8") if body is not None else None)
        m = method or ("POST" if data is not None else "GET")
        req = Request(self.base + route, data=data, method=m, headers={"Content-Type": content_type})
        try:
            with urlopen(req, timeout=timeout) as r:
                st, raw_b = r.status, r.read()
        except HTTPError as e:
            st, raw_b = e.code, e.read()
        value = raw_b.decode("utf-8", errors="replace") if raw_b else ""
        try:
            value = unwrap(json.loads(value)) if value else None
        except Exception:
            pass
        return st, value

    def post(self, route, **body):
        st, v = self.req(route, body=body, timeout=30)
        if st >= 400 and isinstance(v, dict):
            return v
        return v

    def restart(self):
        import time as _t
        if self.proc and self.proc.poll() is None:
            try:
                subprocess.run(["taskkill", "/PID", str(self.proc.pid), "/T", "/F"], capture_output=True, timeout=5)
                self.proc.wait(timeout=2)
            except Exception:
                try:
                    self.proc.kill()
                    self.proc.wait(timeout=1)
                except Exception:
                    pass
        if self.logf:
            self.logf.close()
        self.logf = open(self.log_path, "ab")
        self.proc = subprocess.Popen([self.inputs["binary"]["path"]], cwd=self._cwd, env=self._enter_env,
                                     stdout=self.logf, stderr=self.logf, creationflags=NO_WINDOW)
        try:
            psutil.Process(self.proc.pid).nice(psutil.HIGH_PRIORITY_CLASS)
        except Exception:
            pass
        deadline = _t.monotonic() + 5
        while _t.monotonic() < deadline:
            try:
                self.req("/api/library/books", timeout=1)
                return True
            except Exception:
                _t.sleep(0.03)
        return False

    def upload_file(self, file_path, name, declared_size=None, kind="book", finish_path="/api/library/import-upload"):
        size = Path(file_path).stat().st_size if declared_size is None else declared_size
        st, beg = self.req("/api/library/uploads/begin", body={"name": name, "kind": kind, "size": size})
        beg = unwrap(beg) if not isinstance(beg, dict) else beg
        if st != 200 or not isinstance(beg, dict) or not beg.get("ok"):
            return {"begin_status": st, "begin": beg, "stage": "begin"}
        handle = beg["handle"]
        conn = HTTPConnection("127.0.0.1", self.port, timeout=30)
        with open(file_path, "rb") as f:
            actual = os.fstat(f.fileno()).st_size
            conn.putrequest("POST", "/api/library/uploads/" + handle)
            conn.putheader("Content-Type", "application/octet-stream")
            conn.putheader("Content-Length", str(actual))
            conn.endheaders()
            while True:
                b = f.read(1 << 20)
                if not b:
                    break
                conn.send(b)
        r = conn.getresponse()
        raw = r.read()
        st_wire = r.status
        conn.close()
        try:
            wire = unwrap(json.loads(raw)) if raw else {}
        except Exception:
            wire = raw.decode("utf-8", errors="replace")
        fin_st, fin = self.req(finish_path, body={"handle": handle, "author": "Reader015", "force": False}, timeout=30)
        return {"begin_status": st, "handle": handle, "wire_status": st_wire, "wire": wire, "finish_status": fin_st, "finish": fin}


@contextmanager
def notes_service(inputs, work, book_ids, operations=None):
    port = free_port()
    base = f"http://127.0.0.1:{port}"
    cred = secrets.token_hex(32)
    ops = operations or ["capture", "read", "list_by_book", "update", "receipt", "tags", "search", "import", "delete", "restore"]
    policy = {"entries": [{
        "cred": cred, "principal": "fp-reader", "operations": ops,
        "book_scopes": ["book:" + b for b in book_ids],
    }]}
    work = Path(work)
    work.mkdir(parents=True, exist_ok=True)
    policy_path = work / "fp-policy.json"
    policy_path.write_text(compact(policy), encoding="utf-8")
    env = dict(os.environ,
               AUTO_HTTP_PORT=str(port), AUTO_HTTP_BASE=base, AUTO_READER_PUBLIC_BASE=base,
               NOTES_DATA_DIR=str(work / "notes-data"), NOTES_TEST_MODE="0",
               NOTES_FP_POLICY=str(policy_path), AUTO_ALLOW_PARTIAL_DB="1", PYTHONUTF8="1")
    logf = open(work / "notes-service.log", "ab")
    proc = subprocess.Popen([inputs["notes"]["path"]], cwd=str(work), env=env, stdout=logf, stderr=logf, creationflags=NO_WINDOW)
    try:
        deadline = time.monotonic() + 5
        while time.monotonic() < deadline:
            try:
                req = Request(base + "/api/health")
                with urlopen(req, timeout=0.5) as r:
                    if r.status == 200:
                        break
            except Exception:
                if proc.poll() is not None:
                    raise PrepStale("Notes service exited early")
                time.sleep(0.03)
        else:
            raise PrepStale("Notes health timeout")

        def call(route, **body):
            payload = dict(interface_version="notes.fpack/1", cred=cred, **body)
            req = Request(base + route, data=compact(payload).encode("utf-8"), method="POST",
                          headers={"Content-Type": "application/json"})
            try:
                with urlopen(req, timeout=10) as r:
                    raw = r.read().decode("utf-8")
            except HTTPError as e:
                raw = e.read().decode("utf-8", errors="replace")
            return unwrap(json.loads(raw)) if raw else None

        yield base, cred, call
    finally:
        if proc.poll() is None:
            proc.terminate()
            try:
                proc.wait(timeout=1.5)
            except subprocess.TimeoutExpired:
                subprocess.run(["taskkill", "/PID", str(proc.pid), "/T", "/F"], capture_output=True, timeout=5)
                try:
                    proc.wait(timeout=1.5)
                except Exception:
                    pass
        logf.close()


class StaticUI:
    """Serve prebuilt Vite dev output (gzip variants) and proxy /api/ to backend."""

    def __init__(self, ui_dir, manifest_json, base):
        self.ui_dir = Path(ui_dir)
        self.assets = json.loads(Path(manifest_json).read_text("utf-8"))
        self.base = base
        self.errors = []
        outer = self

        class Handler(SimpleHTTPRequestHandler):
            protocol_version = "HTTP/1.1"

            def log_message(self, *_):
                pass

            def copyfile(self, source, outputfile):
                while chunk := source.read(512 * 1024):
                    outputfile.write(chunk)

            def handle_one_request(self):
                try:
                    super().handle_one_request()
                except (ConnectionResetError, ConnectionAbortedError, BrokenPipeError):
                    self.close_connection = True

            def do_GET(self):
                p = urlsplit(self.path).path
                key = p.lstrip("/") or "index.html"
                if p.startswith("/api/") or p.startswith("/pdf-assets/"):
                    self.proxy()
                elif key in outer.assets and key + ".gz" in outer.assets and "gzip" in self.headers.get("Accept-Encoding", ""):
                    with (outer.ui_dir / (key + ".gz")).open("rb") as src:
                        self.send_response(200)
                        self.send_header("Content-Type", self.guess_type(key))
                        self.send_header("Content-Encoding", "gzip")
                        self.send_header("Content-Length", str(os.fstat(src.fileno()).st_size))
                        self.end_headers()
                        self.copyfile(src, self.wfile)
                elif key in outer.assets:
                    super().do_GET()
                elif p == "/favicon.ico":
                    self.send_response(204)
                    self.end_headers()
                else:
                    # SPA hash routes never hit this path; keep 404 explicit.
                    self.send_error(404)

            def do_POST(self):
                self.proxy()

            do_PUT = do_POST
            do_DELETE = do_POST

            def proxy(self):
                size = int(self.headers.get("Content-Length", 0))
                data = self.rfile.read(size) if size else None
                headers = {k: v for k, v in self.headers.items() if k.lower() in ("content-type", "range", "accept")}
                con = HTTPConnection("127.0.0.1", urlsplit(outer.base).port, timeout=20)
                try:
                    con.request(self.command, self.path, data, headers)
                    res = con.getresponse()
                    body = res.read()
                    self.send_response(res.status)
                    for k, v in res.getheaders():
                        if k.lower() in ("content-type", "content-range", "accept-ranges", "cache-control"):
                            self.send_header(k, v)
                    self.send_header("Content-Length", str(len(body)))
                    self.end_headers()
                    if body:
                        self.wfile.write(body)
                except Exception as e:
                    outer.errors.append(f"proxy {self.path}: {e}")
                    try:
                        self.send_error(502)
                    except Exception:
                        pass
                finally:
                    con.close()

        class QuietHTTPServer(ThreadingHTTPServer):
            daemon_threads = True
            def handle_error(self, request, client_address):
                pass
        for _ in range(200):
            self.httpd = QuietHTTPServer(("127.0.0.1", 0), partial(Handler, directory=str(self.ui_dir)))
            if self.httpd.server_port not in CHROMIUM_RESTRICTED_PORTS:
                break
            self.httpd.server_close()
        else:
            raise RuntimeError("failed to allocate non-restricted StaticUI port")
        self.url = f"http://127.0.0.1:{self.httpd.server_port}"

    def __enter__(self):
        self.thread = Thread(target=self.httpd.serve_forever, args=(0.05,), daemon=True)
        self.thread.start()
        return self

    def __exit__(self, *exc):
        self.httpd.shutdown()
        self.httpd.server_close()
        self.thread.join(timeout=2)
        return False


def seed_private_library(inputs, work, only_ids=None):
    """Copy seed catalog + managed files into private work dir and rebind paths."""
    old_lib = Path(inputs["seed_library"]).resolve()
    new_lib = Path(work).resolve() / "library"
    if new_lib.exists():
        shutil.rmtree(new_lib)
    shutil.copytree(old_lib, new_lib, symlinks=False,
                    ignore=lambda d, names: [n for n in names if n in ("sessions.json", "session-cmds", "reading-panes.json", "fp_drafts") or n.startswith("pdf-page-")])
    old_pos = old_lib.as_posix()
    new_pos = new_lib.as_posix()
    for f in new_lib.glob("*.json"):
        txt = f.read_text("utf-8")
        if old_pos in txt:
            f.write_text(txt.replace(old_pos, new_pos), encoding="utf-8", newline="\n")
    doc = json.loads((new_lib / "library.json").read_text("utf-8"))
    if only_ids is not None:
        keep = set(only_ids)
        doc["books"] = [b for b in doc.get("books", []) if b.get("book_id") in keep]
        (new_lib / "library.json").write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")
        catp = new_lib / "library-catalog.json"
        if catp.is_file():
            cdoc = json.loads(catp.read_text("utf-8"))
            if isinstance(cdoc.get("books"), list):
                cdoc["books"] = [b for b in cdoc["books"] if b.get("book_id") in keep]
                catp.write_text(json.dumps(cdoc, ensure_ascii=False), encoding="utf-8")
    return doc


class AVSession:
    """Desktop AV route host (real WebView2) with prebuilt route cache and CDP."""

    def __init__(self, inputs, work, book_id, base, data_root, kind="epub", prefetch=None, extra_script=None):
        self.inputs = inputs
        self.work = Path(work)
        self.book_id = book_id
        self.base_url = base
        self.data_root_path = str(data_root)
        self.kind = kind
        self.prefetch = prefetch or (f"/book/{book_id}/chapter/0" if kind == "pdf" else f"/book/{book_id}/chapter/1")
        self.extra_script = extra_script
        self.proc = None
        self.pw = None
        self.browser = None
        self.page = None
        self.port = free_port()
        self.endpoint = f"http://127.0.0.1:{self.port}"
        self.evidence = self.work / "av-evidence.json"
        self.logf = None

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
                   WEBVIEW2_USER_DATA_FOLDER=str(self.work / f"webview-{secrets.token_hex(4)}"),
                   WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS=(
                       f"--remote-debugging-port={self.port} --remote-debugging-address=127.0.0.1 "
                       "--no-proxy-server --disable-background-networking --disable-component-update --disable-sync"),
                   ACE_NODE_DESKTOP_ROOT=self.inputs["provider_root"],
                   ACE_NODE_DESKTOP_PREPARED_RUSTC=self.inputs["provider_rustc"])
        self.logf = open(self.work / "av-host.log", "wb")
        self.proc = subprocess.Popen([self.inputs["tool"]["path"], "--internal-vm-exec-ace", "src/front/app.at"],
                                     cwd=snap, env=env, stdin=subprocess.PIPE, stdout=self.logf, stderr=self.logf,
                                     creationflags=NO_WINDOW)
        self._boost_stop = Event()
        from threading import Thread as _BThread
        _BThread(target=boost_own_tree, args=(psutil.Process(self.proc.pid), self._boost_stop, str(self.work / "webview")), daemon=True).start()
        self.pw = sync_playwright().start()
        frag = {"epub": "/api/reader/asset/native-host.html?", "pdf": "/api/reader/asset/pdf-host.html?",
                "dual": "/api/reader/asset/dual-host.html"}.get(self.kind, self.kind)
        deadline = time.monotonic() + 14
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
            time.sleep(0.05)
        if not targets_url:
            self.stop()
            raise AssertionError("AV WebView2 surface target not found for " + self.kind)
        self.browser = self.pw.chromium.connect_over_cdp(self.endpoint, timeout=4000)
        match_deadline = time.monotonic() + 5
        while time.monotonic() < match_deadline:
            pages = [p for c in self.browser.contexts for p in c.pages]
            m = [p for p in pages if p.url == targets_url or frag in p.url]
            if m:
                self.page = m[0]
                break
            if pages and time.monotonic() > match_deadline - 3.0:
                self.page = pages[-1]
                break
            time.sleep(0.05)
        if self.page is None:
            self.stop()
            raise AssertionError("AV CDP page not attached")
        self.page.set_default_timeout(2500)
        return self.page

    def __exit__(self, *exc):
        return self.stop()

    def stop(self, graceful=True):
        t0 = time.perf_counter()
        if getattr(self, "_boost_stop", None) is not None:
            self._boost_stop.set()
        self.browser = None
        if not graceful and self.proc is not None and self.proc.poll() is None:
            subprocess.run(["taskkill", "/PID", str(self.proc.pid), "/T", "/F"], capture_output=True, timeout=5)
        if self.pw is not None:
            try:
                self.pw.stop()
            except Exception:
                pass
            self.pw = None
        if self.proc is not None:
            if self.proc.poll() is None and graceful:
                try:
                    if self.proc.stdin and not self.proc.stdin.closed:
                        self.proc.stdin.write(b"Back\n")
                        self.proc.stdin.flush()
                        self.proc.stdin.close()
                except Exception:
                    pass
                if graceful:
                    deadline = time.monotonic() + 3.0
                    while self.proc.poll() is None and time.monotonic() < deadline:
                        time.sleep(0.05)
                else:
                    try:
                        self.proc.terminate()
                    except Exception:
                        pass
                    time.sleep(0.1)
                if self.proc.poll() is None:
                    subprocess.run(["taskkill", "/PID", str(self.proc.pid), "/T", "/F"], capture_output=True)
                    try:
                        self.proc.wait(timeout=2)
                    except Exception:
                        pass
            try:
                if self.proc.stdin and not self.proc.stdin.closed:
                    self.proc.stdin.close()
            except Exception:
                pass
            self.proc = None
        if self.logf is not None:
            self.logf.close()
            self.logf = None
        self.stop_seconds = round(time.perf_counter() - t0, 4)
        return False


@contextmanager
def desktop_tempdir(parent):
    tmp = tempfile.TemporaryDirectory(dir=str(parent))
    try:
        yield Path(tmp.name)
    finally:
        deadline = time.monotonic() + 1.5
        while True:
            try:
                tmp.cleanup()
                break
            except OSError as e:
                if getattr(e, "winerror", None) not in (32, 145) or time.monotonic() >= deadline:
                    raise
                time.sleep(0.05)


def _book_source_hash(b, book_id):
    st, rec = b.req("/api/library/books/" + book_id)
    if st == 200 and isinstance(rec, dict) and rec.get("source_hash"):
        return rec["source_hash"]
    raise AssertionError("book record not found for surface open: " + book_id)


@contextmanager
def vm_engine_page(inputs, b, book_id, kind="epub", page_ch=1):
    """Deterministic desktop WebView2 surface for ANY book via real import/session.
    Boot AV on a single-card epub_a shelf (guaranteed prebuilt route), then import
    target sample through the real API if needed and load its native/pdf surface.
    """
    av_inputs = inputs.data if isinstance(inputs, Inputs) else inputs
    ep_a = av_inputs["books"]["epub_a"]
    lib_dir = Path(b.data_root)
    # Restrict catalog files on disk to epub_a before AV shelf Init (library reads per call).
    for name in ("library.json", "library-catalog.json"):
        f = lib_dir / name
        if f.is_file():
            doc = json.loads(f.read_text("utf-8"))
            if isinstance(doc.get("books"), list):
                doc["books"] = [x for x in doc["books"] if x.get("book_id") == ep_a["book_id"]]
                f.write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")
    av = AVSession(av_inputs, lib_dir.parent / "av-host", ep_a["book_id"],
                   b.base, str(lib_dir), kind="epub")
    av.prefetch = "/"
    page = av.__enter__()
    page.wait_for_timeout(150)
    # Import target sample through the real import endpoint to obtain canonical book record.
    fix_key_by_bid = {v["book_id"]: k for k, v in av_inputs["books"].items() if v}
    fix_key = fix_key_by_bid.get(book_id)
    target_bid = ep_a["book_id"] if kind == "epub_a_boot" else book_id
    if fix_key and fix_key in av_inputs["fixtures"]:
        r = b.post("/api/library/import", path=av_inputs["fixtures"][fix_key]["path"], author="Reader015", force=False)
        assert r.get("code") in ("ok", "duplicate"), r
        target_bid = r["book_id"] if r["code"] == "ok" else r.get("existing_id") or book_id
    sh = _book_source_hash(b, target_bid)
    if kind == "pdf":
        created = b.post("/api/reader/pdf/open", book_id=target_bid, source_hash=sh)
        assert created.get("ok"), created
        url = b.base + "/api/reader/asset/pdf-host.html?session=" + created["session_id"]
        if page_ch > 0:
            url += "&page=" + str(page_ch)
    else:
        created = b.post("/api/reader/epub/open", book_id=target_bid, source_hash=sh)
        assert created.get("ok"), created
        url = b.base + "/api/reader/asset/native-host.html?doc=" + target_bid + "&session=" + created["session_id"] + "&hash=" + sh
    page.goto(url, wait_until="commit", timeout=8000)
    if kind == "pdf":
        page.locator('body[data-page]').wait_for(timeout=5000)
    else:
        page.wait_for_function("() => !!(window.__reader && window.__reader.view)", timeout=6000)
    page.set_default_timeout(2500)
    try:
        yield page, av
    finally:
        av.stop(graceful=False)


def vm_open_url(inputs, b, url, ready="epub"):
    """Boot proven AV WebView2 surface (single-card shelf + CardClick), restore catalog, goto target URL."""
    from pathlib import Path as _P
    av_inputs = inputs.data if isinstance(inputs, Inputs) else inputs
    ep_a = av_inputs["books"]["epub_a"]
    lib_dir = _P(b.data_root)
    boot_pdf = (ready == "pdf")
    target_card = ep_a
    if boot_pdf:
        cr = av_inputs["books"]["cross"]
        _, rec = b.req("/api/library/books/" + cr["book_id"])
        if not isinstance(rec, dict) or not rec.get("book_id"):
            b.post("/api/library/import", path=av_inputs["fixtures"]["cross"]["path"], author="Reader015", force=False)
        target_card = cr
    backups = {}
    for name in ("library.json", "library-catalog.json"):
        f = lib_dir / name
        if f.is_file():
            raw = f.read_text("utf-8")
            backups[name] = raw
            doc = json.loads(raw)
            if isinstance(doc.get("books"), list):
                doc["books"] = [x for x in doc["books"] if x.get("book_id") == target_card["book_id"]]
                f.write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")
    av = AVSession(av_inputs, lib_dir.parent / ("av-open-" + secrets.token_hex(3)), target_card["book_id"],
                   b.base, str(lib_dir), kind="pdf" if boot_pdf else "epub")
    av.prefetch = "/"
    # Use default CardClick script to navigate from shelf to the single prebuilt card route.
    try:
        page = av.__enter__()
    except Exception:
        for name, raw in backups.items():
            (lib_dir / name).write_text(raw, encoding="utf-8")
        raise
    for name, raw in backups.items():
        (lib_dir / name).write_text(raw, encoding="utf-8")
    page.set_default_timeout(3000)
    page.goto(url, wait_until="commit", timeout=8000)
    if ready == "pdf":
        page.locator("body[data-page]").wait_for(timeout=5000)
    elif ready == "epub":
        page.wait_for_function("() => !!(window.__reader && window.__reader.view)", timeout=6000)
    elif ready == "dual":
        page.wait_for_function("() => !!(window.__dual)", timeout=5000)
    return page, av
