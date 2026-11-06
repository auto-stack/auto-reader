#!/usr/bin/env python3
"""Windows cold default Vue/Rust gate; requires auto + matching auto-ui-tool.

All generated code, Cargo/Node output and data belong to a new --output root.
The product copy is byte-checked; no source patch or server selector is applied.
Pass --browser for the installed Playwright shelf/reading-page check.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import time
import urllib.request

ROOT = Path(__file__).resolve().parents[2]


def free_port():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def request(url, body=None):
    wire = None if body is None else json.dumps(body, ensure_ascii=False).encode()
    req = urllib.request.Request(url, wire, {"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=10) as response:
        value = response.read().decode("utf-8")
    try:
        value = json.loads(value)
        if isinstance(value, str):
            try:
                value = json.loads(value)
            except ValueError:
                pass
    except ValueError:
        pass
    return value


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--auto-bin", default=shutil.which("auto"), required=not shutil.which("auto"))
    parser.add_argument("--tool-bin", required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--browser", action="store_true")
    parser.add_argument("--browser-module-root", type=Path, default=ROOT / "tests",
                        help="directory containing installed test dependencies")
    args = parser.parse_args()
    assert sys.platform == "win32", "listener identity check currently requires Windows"
    if args.browser:
        subprocess.run(["node", "-e",
                        "const {chromium}=require(require.resolve('@playwright/test', {paths:[process.argv[1]]}));"
                        "chromium.launch({headless:true}).then(b=>b.close()).catch(e=>{console.error(e);process.exit(1)})",
                        str(args.browser_module_root.resolve())], check=True)
    out = args.output.resolve()
    out.mkdir(parents=True, exist_ok=False)
    # Explicit managed roots must already exist; both remain completely empty.
    (out / "workspace").mkdir()
    (out / "target").mkdir()
    app = out / "app"
    app.mkdir()
    for name in ("src", "vendor"):
        for path in (ROOT / name).rglob("*"):
            assert not path.is_symlink() and not path.is_junction(), path
        shutil.copytree(ROOT / name, app / name)
    shutil.copy2(ROOT / "pac.at", app / "pac.at")
    inputs = {}
    for path in sorted(app.rglob("*")):
        if path.is_file():
            rel = path.relative_to(app)
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            assert digest == hashlib.sha256((ROOT / rel).read_bytes()).hexdigest()
            inputs[rel.as_posix()] = digest
    (out / "inputs.json").write_text(json.dumps(inputs, indent=2))
    front, back = free_port(), free_port()
    assert front != back
    env = dict(os.environ, AUTO_UI_TOOL_BIN=str(Path(args.tool_bin).resolve()),
               AUTO_RUST_WORKSPACE=(out / "workspace").as_posix(),
               CARGO_TARGET_DIR=(out / "target").as_posix(),
               AUTO_READER_DATA=(out / "data").as_posix(), npm_config_node_linker="hoisted")
    for key in ("AUTO_BACKEND_IMPL", "AUTO_HTTP_SERVICE_JSON", "AUTO_REUSE_BACKEND",
                "AUTO_READER_ENGINE_ASSETS"):
        env.pop(key, None)
    command = [args.auto_bin, "run", "-F", str(front), "-B", str(back)]
    log = open(out / "cli.log", "wb")
    child = subprocess.Popen(command, cwd=app, env=env, stdin=subprocess.PIPE,
                             stdout=log, stderr=subprocess.STDOUT)
    started = time.monotonic()
    result = {"command": command, "front": front, "back": back, "selector_override": None}
    (out / "config.json").write_text(json.dumps(result, indent=2))
    try:
        while time.monotonic() - started < 1800:
            assert child.poll() is None, f"CLI exited {child.returncode}; see {out / 'cli.log'}"
            try:
                books = request(f"http://127.0.0.1:{back}/api/library/books")
                html = request(f"http://localhost:{front}/")
                if isinstance(books, dict) and isinstance(html, str) and "<html" in html:
                    break
            except (OSError, ValueError):
                pass
            time.sleep(1)
        else:
            raise AssertionError("cold startup deadline exceeded")
        assert books == {"version": 1, "books": []}, books
        asset = request(f"http://localhost:{front}/api/reader/asset/engine-adapter.js")
        assert asset == (app / "src/assets/engine-assets/engine-adapter.js").read_bytes().decode("utf-8")
        imported = request(f"http://localhost:{front}/api/library/import", {
            "path": (ROOT / "tests/fixtures/library/xiaoshuo.txt").as_posix(),
            "author": "作者😀", "force": False})
        assert imported["code"] == "ok", imported
        bid = imported["book_id"]
        chapter = request(f"http://localhost:{front}/api/library/chapter?book_id={bid}&number=1")
        assert chapter["body"] == "山月不知心底事，水风空落眼前花。", chapter
        script = f'Get-NetTCPConnection -LocalPort {back} -State Listen | Select-Object -First 1 -ExpandProperty OwningProcess | ForEach-Object {{ Get-CimInstance Win32_Process -Filter "ProcessId = $_" | Select-Object ProcessId,Name,ExecutablePath }} | ConvertTo-Json -Compress'
        listener = json.loads(subprocess.check_output(["powershell", "-NoProfile", "-Command", script], text=True))
        assert listener["Name"].endswith("-back.exe"), listener
        assert Path(listener["ExecutablePath"]).resolve().is_relative_to(out), listener
        result.update(listener=listener, book_id=bid, elapsed_seconds=time.monotonic() - started)
        (out / "live.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
        if args.browser:
            subprocess.run(["node", str(ROOT / "tests/spec/vue_rust_default_browser.cjs"),
                            str(args.browser_module_root.resolve()), str(out)], check=True)
        result["result"] = "PASS"
        (out / "result.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
        print("PASS cold default auto run: Vue proxy, native Rust listener, engine asset and Chinese chapter")
    finally:
        if child.poll() is None:
            try:
                child.stdin.write(b"q\n")
                child.stdin.flush()
                child.wait(timeout=30)
            except (OSError, subprocess.TimeoutExpired):
                subprocess.run(["taskkill", "/PID", str(child.pid), "/T", "/F"], capture_output=True)
        log.close()


if __name__ == "__main__":
    main()
