#!/usr/bin/env python3
"""picker_session.py — W-02/W-03 真实picker腿的用户协助会话（round48）。

IFileDialog文件名框=DirectUI无HWND Edit（probe-13 DIAG实课示：对话框内
Edit类子件=Explorer搜索带碎片），合成输入通道（WM_SETTEXT/SendInput）均
无法触达——文件选择由用户手点（round30先例同型：真实picker最本真形态），
oracle=脚本侧独立catalog/API读回+受管字节身份，不采信用户口头结果。

腿序（每腿打印提示→600s轮询→记录）：
  1 picker-mixed-batch   混合批三文件（新txt+新epub+坏epub）
  2 small-batch-budget   同腿逐书时延分账（≤240s/文件）
  3 picker-duplicate-bad 重复批（epub重复+新txt+坏epub）
  4 picker-cancel (W-02) 脚本按导入→用户点取消
  5 picker-png/jpg/webp  封面替换三格式（搜索定位alpha→detail→替换封面）
  6 picker-cancel (W-03) 封面对话框取消

gate-runner协议：results.json（results.{case: outcome,detail}）+ exit0/1。
"""
import base64
import hashlib
import json
import os
import re
import socket
import subprocess
import sys
import time
import urllib.request
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
ART = Path(os.environ.get(
    "PICKER_ART", r"D:\autostack\plan-artifacts\plan-009\picksession"))


def jget(b, path, timeout=30):
    with urllib.request.urlopen(f"http://127.0.0.1:{b}{path}", timeout=timeout) as r:
        v = json.loads(r.read().decode())
    for _ in range(2):
        if isinstance(v, str):
            v = json.loads(v)
    return v


def jpost(b, path, body, timeout=60):
    req = urllib.request.Request(
        f"http://127.0.0.1:{b}{path}", data=json.dumps(body).encode(),
        method="POST", headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        v = json.loads(r.read().decode())
    for _ in range(2):
        if isinstance(v, str):
            v = json.loads(v)
    return v


def mcp_call(port, tool, args=None):
    req = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                      "params": {"name": tool, "arguments": args or {}}}).encode()
    rq = urllib.request.Request(f"http://127.0.0.1:{port}/mcp", data=req,
                                headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(rq, timeout=30) as r:
        out = json.loads(r.read().decode()).get("result", {})
    c = out.get("content", [{}])
    return c[0].get("text", "") if c else ""


def book_by(b, field, val):
    for it in jget(b, "/api/library/catalog").get("catalog", {}).get("books", []):
        if (it.get(field) or "") == val:
            return it
    return None


def prompt(leg, msg):
    print(f"\n{'='*62}\n【腿 {leg}】{msg}\n（完成或取消后脚本自动检测；600s超时）\n{'='*62}",
          flush=True)


def wait_books(b, preds, deadline_s=180):
    """轮询catalog直到所有preds(book)->bool满足或超时。返回{key: latency}。"""
    lat = {}
    t0 = time.monotonic()
    while time.monotonic() - t0 < deadline_s and len(lat) < len(preds):
        cat = jget(b, "/api/library/catalog").get("catalog", {}).get("books", [])
        for key, fn, pred in preds:
            if key in lat:
                continue
            it = fn(cat)
            if it is not None and pred(it):
                lat[key] = round(time.monotonic() - t0, 1)
        time.sleep(1.0)
    return lat


def main():
    results = {}
    ART.mkdir(parents=True, exist_ok=True)
    outd = ART / "session"
    outd.mkdir(exist_ok=True)

    def record(case, ok, detail=""):
        results[case] = {"outcome": "PASS" if ok else "FAIL",
                         "detail": str(detail)[:240]}
        print(f"{'PASS' if ok else 'FAIL'} {case} :: {str(detail)[:160]}", flush=True)

    auto_bin = os.environ.get(
        "T06_AUTO_BIN",
        r"D:\autostack\plan-artifacts\plan-009\t01\toolchain-target\debug\auto.exe")
    ui_tool = os.environ.get(
        "T06_UI_TOOL",
        r"D:\autostack\plan-artifacts\plan-009\t04\reader-069-ui.exe")
    data = outd / "data"
    data.mkdir(exist_ok=True)
    fx = outd / "fixtures"
    fx.mkdir(exist_ok=True)

    def free():
        with socket.socket() as s:
            s.bind(("127.0.0.1", 0))
            return s.getsockname()[1]
    b, f, m = free(), free(), free()
    env = dict(os.environ,
               AUTO_READER_DATA=str(data),
               AUTO_READER_ENGINE_ASSETS=str(ROOT / "src/assets/engine-assets"),
               AUTO_READER_PUBLIC_BASE=f"http://127.0.0.1:{b}",
               AUTO_UI_TOOL_BIN=ui_tool,
               AUTO_LANG_ROOT=str(ROOT.parent / "auto-lang"),
               AUTO_UI_ROOT=str(ROOT.parent / "auto-ui"),
               AUTO_MAN_ROOT=str(ROOT.parent / "auto-man"),
               AUTO_DOWN_ROOT=str(ROOT.parent / "auto-down"),
               AUTO_WEB_ROOT=str(ROOT.parent / "auto-web"),
               AUTOUI_MCP_PORT=str(m),
               AUTO_VM_TITLE="Picker Session 009")
    log = open(outd / "app.log", "w", encoding="utf-8", errors="replace")
    proc = subprocess.Popen(
        [auto_bin, "run", "-r", "vm", "--server", "vm", "-B", str(b), "-F", str(f)],
        cwd=str(ROOT), env=env, stdout=log, stderr=subprocess.STDOUT,
        creationflags=subprocess.CREATE_NO_WINDOW)
    try:
        t0 = time.time()
        while time.time() - t0 < 90:
            try:
                jget(b, "/api/library/books")
                break
            except Exception:
                time.sleep(2)
        else:
            record("picker-mixed-batch", False, "backend not ready")
            record("small-batch-budget", False, "backend not ready")
            record("picker-duplicate-bad", False, "backend not ready")
            record("picker-cancel", False, "backend not ready")
            record("picker-png", False, "backend not ready")
            record("picker-jpg", False, "backend not ready")
            record("picker-webp", False, "backend not ready")
            return 1
        time.sleep(3)
        mcp_port = None
        for line in open(outd / "app.log", encoding="utf-8", errors="replace"):
            if "AutoUI MCP: listening" in line:
                mcp_port = line.split("http://127.0.0.1:")[1].split()[0]
        if not mcp_port:
            raise RuntimeError("MCP not listening")

        # 夹具
        f_new1 = fx / "picker-new-jia.txt"
        f_new1.write_text("W-02 picker混合批新文件甲——真实picker通道内容。\n第二行。\n",
                          encoding="utf-8")
        f_new2 = fx / "picker-new-yi.txt"
        f_new2.write_text("W-02 picker重复批新文件乙。\n", encoding="utf-8")
        f_alpha = fx / "picker-alpha.epub"
        container = ('<?xml version="1.0"?><container version="1.0" '
                     'xmlns="urn:oasis:names:tc:opendocument:xmlns:container">'
                     '<rootfiles><rootfile full-path="OEBPS/content.opf" '
                     'media-type="application/oebps-package+xml"/></rootfiles></container>')
        opf = ('<?xml version="1.0" encoding="UTF-8"?><package '
               'xmlns="http://www.idpf.org/2007/opf" version="3.0" '
               'unique-identifier="id"><metadata '
               'xmlns:dc="http://purl.org/dc/elements/1.1/">'
               '<dc:identifier id="id">urn:uuid:00000000-0048-4008-8008-004800000001'
               '</dc:identifier><dc:title>Picker混合批甲</dc:title>'
               '<dc:creator>picker-session</dc:creator>'
               '<meta property="dcterms:modified">2026-11-10T00:00:00Z</meta>'
               '</metadata><manifest><item id="c1" href="c1.xhtml" '
               'media-type="application/xhtml+xml"/></manifest>'
               '<spine><itemref idref="c1"/></spine></package>')
        c1 = ('<?xml version="1.0" encoding="UTF-8"?><html '
              'xmlns="http://www.w3.org/1999/xhtml"><head><title>c1</title></head>'
              '<body><h1>Picker混合批甲</h1><p>picker通道正文。</p></body></html>')
        with zipfile.ZipFile(f_alpha, "w", zipfile.ZIP_DEFLATED) as z:
            z.writestr("mimetype", "application/epub+zip",
                       compress_type=zipfile.ZIP_STORED)
            z.writestr("META-INF/container.xml", container)
            z.writestr("OEBPS/content.opf", opf)
            z.writestr("OEBPS/c1.xhtml", c1)
        f_bad = fx / "picker-bad.epub"
        f_bad.write_bytes(b"this is not an epub container at all")
        import struct as _s, zlib as _z
        w = h = 4

        def chunk(t, dd):
            c = _s.pack(">I", len(dd)) + t + dd
            return c + _s.pack(">I", _z.crc32(t + dd) & 0xFFFFFFFF)
        f_png = fx / "picker-cover.png"
        ihdr = _s.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)
        row = b"\x00" + b"\x10\x40\x80" * w
        f_png.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
                          + chunk(b"IDAT", _z.compress(row * h)) + chunk(b"IEND", b""))
        f_jpg = fx / "picker-cover.jpg"
        f_jpg.write_bytes(base64.b64decode(
            "/9j/4AAQSkZJRgABAQEAYABgAAD/2wBDAAgGBgcGBQgHBwcJCQgKDBQNDAsLDBkSEw8UHRof"
            "Hh0aHBwgJC4nICIsIxwcKDcpLDAxNDQ0Hyc5PTgyPC4zNDL/2wBDAQkJCQwLDBgNDRgyIRwh"
            "MjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjL/wAARC"
            "AABAAEDASIAAhEBAxEB/8QAHwAAAQUBAQEBAQEAAAAAAAAAAAECAwQFBgcICQoL/8QAtRAAAg"
            "EDAwIEAwUFBAQAAAF9AQIDAAQRBRIhMUEGE1FhByJxFDKBkaEII0KxwRVS0fAkM2JyggkKFhc"
            "YGRolJicoKSo0NTY3ODk6Q0RFRkdISUpTVFVWV1hZWmNkZWZnaGlqc3R1dnd4eXqDhIWGh4iJ"
            "ipKTlJWWl5iZmqKjpKWmp6ipqrKztLW2t7i5usLDxMXGx8jJytLT1NXW19jZ2uHi4+Tl5ufo6"
            "erx8vP09fb3+Pn6/9oACAEBAAA/APn+v//Z"))
        f_webp = fx / "picker-cover.webp"
        f_webp.write_bytes(base64.b64decode(
            "UklGRhoAAABXRUJQVlA4TA0AAAAvAAAAEAcQERGIiP4HAA=="))

        def q(paths):
            return " ".join(f'"{p}"' for p in paths)

        def press_import():
            st = mcp_call(mcp_port, "autoui_find", {"label": "导入书籍", "limit": 5})
            btn = re.search(r"button vnode_(\d+)", st)
            el = btn.group(1) if btn else (re.findall(r"vnode_(\d+)", st) or [""])[-1]
            if el:
                mcp_call(mcp_port, "autoui_action",
                         {"element_id": "vnode_" + el, "action": "press"})
            time.sleep(2.5)

        # ── 腿1+2：混合批 ──
        press_import()
        prompt("picker-mixed-batch",
               "请把下面整串粘贴到文件名框后点【打开(O)】（3个文件：新txt+新epub+坏epub）：\n"
               + q([f_new1, f_alpha, f_bad]))
        t0 = time.monotonic()
        lat = wait_books(b, [
            ("new1", lambda cat: book_by(b, "original_path",
                                         "file:picker-new-jia.txt"),
             lambda it: True),
            ("alpha", lambda cat: book_by(b, "title", "Picker混合批甲"),
             lambda it: True),
        ])
        dt = round(time.monotonic() - t0, 1)
        b_new1 = book_by(b, "original_path", "file:picker-new-jia.txt")
        b_alpha = book_by(b, "title", "Picker混合批甲")
        bad_absent = not any("picker-bad" in (it.get("original_path") or "")
                             for it in jget(b, "/api/library/catalog")
                             .get("catalog", {}).get("books", []))
        managed_ok = False
        if b_alpha:
            mp = b_alpha.get("managed_path") or ""
            managed_ok = (mp and os.path.exists(mp)
                          and open(mp, "rb").read() == f_alpha.read_bytes())
        mixed_ok = bool(b_new1 and b_alpha and bad_absent and managed_ok)
        record("picker-mixed-batch", mixed_ok,
               f"new1={bool(b_new1)} alpha={bool(b_alpha)} bad_absent={bad_absent} "
               f"managed_ident={managed_ok} lat={lat}")
        budget_ok = mixed_ok and dt <= 240 and all(v <= 240 for v in lat.values())
        record("small-batch-budget", budget_ok,
               f"逐书分账={lat} 批总={dt}s 预算=240s/文件")

        # ── 腿3：重复批 ──
        alpha_bid = (b_alpha or {}).get("book_id", "")
        press_import()
        prompt("picker-duplicate-bad",
               "请再次粘贴并【打开(O)】（epub=重复应拒、新txt乙、坏epub）：\n"
               + q([f_alpha, f_new2, f_bad]))
        lat3 = wait_books(b, [
            ("new2", lambda cat: book_by(b, "original_path",
                                         "file:picker-new-yi.txt"),
             lambda it: True),
        ])
        cat_d = jget(b, "/api/library/catalog").get("catalog", {}).get("books", [])
        alpha_after = [it for it in cat_d if it.get("title") == "Picker混合批甲"]
        dup_ok = (bool(lat3) and len(alpha_after) == 1
                  and alpha_after[0].get("book_id") == alpha_bid
                  and not any("picker-bad" in (it.get("original_path") or "")
                              for it in cat_d))
        record("picker-duplicate-bad", dup_ok,
               f"alpha唯一且id不变={len(alpha_after) == 1 and (alpha_after[0].get('book_id') == alpha_bid if alpha_after else False)} "
               f"new2={bool(lat3)} bad_absent={not any('picker-bad' in (it.get('original_path') or '') for it in cat_d)}")

        # ── 腿4：W-02 picker-cancel（脚本按导入→用户点取消）──
        pre_n = len(jget(b, "/api/library/catalog").get("catalog", {}).get("books", []))
        st = mcp_call(mcp_port, "autoui_find", {"label": "导入书籍", "limit": 5})
        vn = re.findall(r"vnode_(\d+)", st)
        btn = re.search(r"button vnode_(\d+)", st)
        el = (btn.group(1) if btn else (vn or [""])[-1])
        if el:
            mcp_call(mcp_port, "autoui_action",
                     {"element_id": "vnode_" + el, "action": "press"})
        press_import()
        prompt("picker-cancel(W-02)", "请直接点击对话框的【取消】按钮。")
        time.sleep(6)
        post_n = len(jget(b, "/api/library/catalog")
                     .get("catalog", {}).get("books", []))
        snap = mcp_call(mcp_port, "autoui_snapshot", {"include_styles": False})
        cancel_ok = pre_n == post_n and "已取消" in snap
        record("picker-cancel", cancel_ok,
               f"本数不变={pre_n == post_n} 具名取消态={'已取消' in snap}")

        # ── 腿5：W-03封面三格式（detail页替换封面）──
        # 过滤定位alpha→detail
        st = mcp_call(mcp_port, "autoui_snapshot", {"include_styles": False})
        mq = re.search(r'input #vnode_(\d+) \{[^}]*placeholder: "搜索书籍', st)
        if mq:
            mcp_call(mcp_port, "autoui_type",
                     {"element_id": "vnode_" + mq.group(1),
                      "text": "Picker混合批甲", "clear_first": False})
            time.sleep(3)
        st = mcp_call(mcp_port, "autoui_find", {"label": "Picker混合批甲", "limit": 5})
        vn = re.findall(r"vnode_(\d+)", st)
        el = (vn or [""])[-1]
        if el:
            mcp_call(mcp_port, "autoui_action",
                     {"element_id": "vnode_" + el, "action": "press"})
        time.sleep(3)
        st = mcp_call(mcp_port, "autoui_find", {"label": "继续阅读", "limit": 5})
        btn2 = re.search(r"button vnode_(\d+)", st)
        if btn2:
            mcp_call(mcp_port, "autoui_action",
                     {"element_id": "vnode_" + btn2.group(1), "action": "press"})
        time.sleep(3)
        st = mcp_call(mcp_port, "autoui_find", {"label": "←", "limit": 5})
        vn2 = re.findall(r"vnode_(\d+)", st)
        if vn2:
            mcp_call(mcp_port, "autoui_action",
                     {"element_id": "vnode_" + vn2[-1], "action": "press"})
        time.sleep(3)

        def cover_leg(fmt, f_img, case):
            st = mcp_call(mcp_port, "autoui_find", {"label": "替换封面", "limit": 5})
            btn3 = re.search(r"button vnode_(\d+)", st)
            if not btn3:
                record(case, False, "替换封面 button not found")
                return
            mcp_call(mcp_port, "autoui_action",
                     {"element_id": "vnode_" + btn3.group(1), "action": "press"})
            prompt(f"picker-{fmt}",
                   "请把封面路径粘贴到文件名框后点【打开(O)】：\n" + str(f_img))
            t0c = time.monotonic()
            want = hashlib.sha256(f_img.read_bytes()).hexdigest()
            sha, got = "", False
            while time.monotonic() - t0c < 180:
                it = book_by(b, "title", "Picker混合批甲")
                if it and (it.get("cover") or ""):
                    try:
                        with urllib.request.urlopen(
                                f"http://127.0.0.1:{b}/api/library/cover/"
                                + (it.get("book_id") or ""), timeout=20) as r:
                            sha = hashlib.sha256(r.read()).hexdigest()
                        got = (sha == want)
                        if got:
                            break
                    except Exception:
                        pass
                time.sleep(1.5)
            record(case, got, f"{fmt} cover_sha等={got}")

        cover_leg("png", f_png, "picker-png")
        cover_leg("jpg", f_jpg, "picker-jpg")
        cover_leg("webp", f_webp, "picker-webp")

        # ── 腿6：W-03 picker-cancel（封面对话框取消）──
        st = mcp_call(mcp_port, "autoui_find", {"label": "替换封面", "limit": 5})
        btn4 = re.search(r"button vnode_(\d+)", st)
        if btn4:
            mcp_call(mcp_port, "autoui_action",
                     {"element_id": "vnode_" + btn4.group(1), "action": "press"})
        prompt("picker-cancel(W-03)", "请直接点击封面对话框的【取消】按钮。")
        time.sleep(6)
        it = book_by(b, "title", "Picker混合批甲")
        want = hashlib.sha256(f_webp.read_bytes()).hexdigest()
        sha_now = ""
        if it:
            try:
                with urllib.request.urlopen(
                        f"http://127.0.0.1:{b}/api/library/cover/"
                        + (it.get("book_id") or ""), timeout=20) as r:
                    sha_now = hashlib.sha256(r.read()).hexdigest()
            except Exception:
                pass
        # webp是最后一次成功替换的封面——取消后应保持webp（未被清除/替换）
        cancel3 = (sha_now == want) if it else False
        record("picker-cancel-w03", cancel3,
               f"取消后封面保持webp sha={cancel3}")

        (ART / "results.json").write_text(
            json.dumps({"results": results}, ensure_ascii=False, indent=1),
            encoding="utf-8")
        fails = [c for c, v in results.items() if v["outcome"] != "PASS"]
        print(f"\nSESSION: {len(fails)} failures"
              + (": " + ", ".join(fails) if fails else ""))
        return 1 if fails else 0
    finally:
        subprocess.run(["taskkill", "/PID", str(proc.pid), "/T", "/F"],
                       capture_output=True)
        proc.wait()
        log.close()


if __name__ == "__main__":
    sys.exit(main())
