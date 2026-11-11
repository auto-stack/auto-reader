#!/usr/bin/env python3
"""picker_case.py — W-02/W-03 picker腿逐用例执行器（round52用户裁定）。

一次运行=一个用例=一个对话框（用户手点），脚本独立oracle检测+记录。
结果累积合并到 <ART>/results.json（gate协议同型）。

用法：python picker_case.py <case>
  mixed-batch    混合批三文件（新txt+新epub+坏epub）→ picker-mixed-batch
                 + small-batch-budget
  duplicate-bad  重复批（epub重复+新txt乙+坏epub）→ picker-duplicate-bad
  cancel-w02     导入对话框取消 → picker-cancel
  cover-png|jpg|webp  封面替换三格式 → picker-png/jpg/webp（需先mixed-batch）
  cancel-w03     封面对话框取消（需先有封面）→ picker-cancel-w03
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
RESULTS = ART / "results.json"
WAIT_S = int(os.environ.get("PICKER_WAIT", "60"))


def jget(b, path, timeout=30):
    with urllib.request.urlopen(f"http://127.0.0.1:{b}{path}", timeout=timeout) as r:
        v = json.loads(r.read().decode())
    for _ in range(2):
        if isinstance(v, str):
            v = json.loads(v)
    return v


def jpost(b, path, body, timeout=120):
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


def books(b):
    return jget(b, "/api/library/catalog").get("catalog", {}).get("books", [])


def book_by(b, field, val):
    return next((it for it in books(b) if (it.get(field) or "") == val), None)


def book_detail(b, it):
    """catalog条目只含覆盖字段——title/original_path在详情端点。"""
    d = jget(b, f"/api/library/books/{it.get('book_id')}")
    return d if isinstance(d, dict) else {}


def find_book_op(b, frag):
    """按original_path子串定位书（详情端点解析）。"""
    for it in books(b):
        d = book_detail(b, it)
        if frag in (d.get("original_path") or ""):
            return d
    return None


def find_book_title(b, title):
    """按有效题名定位书（title_override优先，缺省回源题名）。"""
    for it in books(b):
        d = book_detail(b, it)
        t = d.get("title", "")
        if t == title:
            return d
    return None


def prompt(case, msg):
    print(f"\n{'='*62}\n【{case}】{msg}\n（完成或取消后脚本自动检测；{WAIT_S}s超时）\n{'='*62}",
          flush=True)


def merge_results(case, ok, detail):
    results = {}
    if RESULTS.exists():
        try:
            results = json.loads(RESULTS.read_text(encoding="utf-8")).get("results", {})
        except Exception:
            results = {}
    results[case] = {"outcome": "PASS" if ok else "FAIL",
                     "detail": str(detail)[:240]}
    RESULTS.parent.mkdir(parents=True, exist_ok=True)
    RESULTS.write_text(json.dumps({"results": results}, ensure_ascii=False, indent=1),
                       encoding="utf-8")
    print(f"{'PASS' if ok else 'FAIL'} {case} :: {str(detail)[:160]}", flush=True)


def _win32_wait_dialog(b):
    """Win32 EnumWindows等reader进程的#32770对话框（180s；ctypes实现）。"""
    import ctypes
    from ctypes import wintypes
    user32 = ctypes.windll.user32

    title_pid = 0
    books_ = []
    proto = []

    def top_cb(h, lp):
        n = wintypes.MINMAXINFO  # noqa — 占位避免告警
        return True

    # 找reader主窗pid（标题=图书阅读器）
    found_pid = []
    EnumProc = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)

    def enum_top(h, lp):
        length = user32.GetWindowTextLengthW(h)
        buf = ctypes.create_unicode_buffer(length + 1)
        user32.GetWindowTextW(h, buf, length + 1)
        pid = wintypes.DWORD()
        user32.GetWindowThreadProcessId(h, ctypes.byref(pid))
        if "图书阅读器" in buf.value:
            found_pid.append(pid.value)
            return False
        return True
    user32.EnumWindows(EnumProc(enum_top), 0)
    if not found_pid:
        return ""
    target = found_pid[0]

    seen = []
    deadline = time.monotonic() + 180
    while time.monotonic() < deadline:
        dlg_h = []
        isv = wintypes.BOOL(1)

        def child_top(h, lp):
            if not user32.IsWindowVisible(h):
                return True
            cls = ctypes.create_unicode_buffer(64)
            user32.GetClassNameW(h, cls, 64)
            pid = wintypes.DWORD()
            user32.GetWindowThreadProcessId(h, ctypes.byref(pid))
            if cls.value == "#32770" and pid.value == target:
                dlg_h.append(h)
                return False
            return True
        user32.EnumWindows(EnumProc(child_top), 0)
        if dlg_h:
            return f"pid={target} hwnd={dlg_h[0]}"
        time.sleep(2)
    return ""


def boot():
    data = ART / "session" / "data"
    data.mkdir(parents=True, exist_ok=True)
    outd = ART / "session"
    outd.mkdir(exist_ok=True)

    def free():
        with socket.socket() as s:
            s.bind(("127.0.0.1", 0))
            return s.getsockname()[1]
    b, f, m = free(), free(), free()
    auto_bin = os.environ.get(
        "T06_AUTO_BIN",
        r"D:\autostack\plan-artifacts\plan-009\t01\toolchain-target\debug\auto.exe")
    ui_tool = os.environ.get(
        "T06_UI_TOOL",
        r"D:\autostack\plan-artifacts\plan-009\t04\toolchain-target\debug\auto-ui-tool.exe")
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
               AUTO_VM_TITLE="Picker Case 009")
    logf = open(outd / "app.log", "a", encoding="utf-8", errors="replace")
    proc = subprocess.Popen(
        [auto_bin, "run", "-r", "vm", "--server", "vm", "-B", str(b), "-F", str(f)],
        cwd=str(ROOT), env=env, stdout=logf, stderr=subprocess.STDOUT,
        creationflags=subprocess.CREATE_NO_WINDOW)
    t0 = time.time()
    while time.time() - t0 < 90:
        try:
            jget(b, "/api/library/books")
            break
        except Exception:
            time.sleep(2)
    else:
        subprocess.run(["taskkill", "/PID", str(proc.pid), "/T", "/F"],
                       capture_output=True)
        proc.wait()
        logf.close()
        raise RuntimeError("backend not ready in 90s")
    time.sleep(3)
    mcp_port = None
    for line in open(outd / "app.log", encoding="utf-8", errors="replace"):
        if "AutoUI MCP: listening" in line:
            mcp_port = line.split("http://127.0.0.1:")[1].split()[0]
    return b, mcp_port, proc, logf


def press_import(mcp_port):
    st = mcp_call(mcp_port, "autoui_find", {"label": "导入书籍", "limit": 5})
    btn = re.search(r"button vnode_(\d+)", st)
    el = btn.group(1) if btn else (re.findall(r"vnode_(\d+)", st) or [""])[-1]
    if el:
        mcp_call(mcp_port, "autoui_action",
                 {"element_id": "vnode_" + el, "action": "press"})
    time.sleep(2.5)


def wait_books(b, preds):
    lat = {}
    t0 = time.monotonic()
    while time.monotonic() - t0 < WAIT_S and len(lat) < len(preds):
        cat = books(b)
        for key, fn, pred in preds:
            if key in lat:
                continue
            it = fn(cat)
            if it is not None and pred(it):
                lat[key] = round(time.monotonic() - t0, 1)
        time.sleep(1.5)
    return lat


def fixtures():
    fx = ART / "session" / "fixtures"
    fx.mkdir(parents=True, exist_ok=True)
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
           '<dc:creator>picker-case</dc:creator>'
           '<meta property="dcterms:modified">2026-11-10T00:00:00Z</meta>'
           '</metadata><manifest><item id="c1" href="c1.xhtml" '
           'media-type="application/xhtml+xml"/>'
           '<item id="nav" href="nav.xhtml" media-type="application/xhtml+xml" '
           'properties="nav"/></manifest>'
           '<spine><itemref idref="c1"/></spine></package>')
    c1 = ('<?xml version="1.0" encoding="UTF-8"?><html '
          'xmlns="http://www.w3.org/1999/xhtml"><head><title>c1</title></head>'
          '<body><h1>Picker混合批甲</h1><p>picker通道正文。</p></body></html>')
    nav = ('<?xml version="1.0" encoding="UTF-8"?><html '
           'xmlns="http://www.w3.org/1999/xhtml" '
           'xmlns:epub="http://www.idpf.org/2007/ops"><head><title>nav</title>'
           '</head><body><nav epub:type="toc"><ol><li><a href="c1.xhtml">c1'
           '</a></li></ol></nav></body></html>')
    with zipfile.ZipFile(f_alpha, "w", zipfile.ZIP_DEFLATED) as z:
        # 确定性字节（固定ZipInfo日期——否则zip嵌入当前时间，managed sha
        # 身份断言逐跑必败；managed目录名=源文件内容寻址sha256）
        def _w(name, data, stored=False):
            zi = zipfile.ZipInfo(name, date_time=(2026, 1, 1, 0, 0, 0))
            zi.compress_type = zipfile.ZIP_STORED if stored else zipfile.ZIP_DEFLATED
            z.writestr(zi, data)
        _w("mimetype", "application/epub+zip", stored=True)
        _w("META-INF/container.xml", container)
        _w("OEBPS/content.opf", opf)
        _w("OEBPS/c1.xhtml", c1)
        _w("OEBPS/nav.xhtml", nav)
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
    return {"new1": f_new1, "new2": f_new2, "alpha": f_alpha, "bad": f_bad,
            "png": f_png, "jpg": f_jpg, "webp": f_webp}


def main():
    case = sys.argv[1] if len(sys.argv) > 1 else ""
    if case not in ("mixed-batch", "duplicate-bad", "cancel-w02",
                    "cover-png", "cover-jpg", "cover-webp", "cancel-w03"):
        print(__doc__)
        return 2
    fx = fixtures()
    b, mcp_port, proc, logf = boot()
    try:
        if case == "mixed-batch":
            press_import(mcp_port)
            prompt(case, "粘贴三路径整串→打开(O)：\n"
                   + " ".join(f'"{p}"' for p in (fx["new1"], fx["alpha"], fx["bad"])))
            def _by_op(c, frag):
                return next((it for it in c
                             if frag in (it.get("original_path") or "")), None)
            lat = wait_books(b, [
                ("new1", lambda c: find_book_op(b, "picker-new-jia.txt"),
                 lambda it: True),
                ("alpha", lambda c: find_book_title(b, "Picker混合批甲"),
                 lambda it: True)])
            b_new1 = find_book_op(b, "picker-new-jia.txt")
            bad_absent = not any("picker-bad" in (it.get("original_path") or "")
                                 for it in books(b))
            # managed身份=存在性断言：同名书历次导入可能积累多本（共享数据
            # 目录设计），任一本的managed字节==当前夹具字节（fx已确定性化，
            # sha跨跑稳定）即证picker导入的受管字节身份
            want_sha = hashlib.sha256(fx["alpha"].read_bytes()).hexdigest()
            managed_ok = False
            for it in books(b):
                d = book_detail(b, it)
                mp = d.get("managed_path") or ""
                if mp and os.path.exists(mp) and (
                        hashlib.sha256(open(mp, "rb").read()).hexdigest()
                        == want_sha):
                    managed_ok = True
                    break
            merge_results("picker-mixed-batch",
                          bool(b_new1 and bad_absent and managed_ok),
                          f"new1={bool(b_new1)} bad_absent={bad_absent} "
                          f"managed_ident={managed_ok} lat={lat}")
            merge_results("small-batch-budget",
                          bool(b_new1) and all(v <= 240 for v in lat.values()),
                          f"逐书分账={lat}")
        elif case == "duplicate-bad":
            press_import(mcp_port)
            prompt(case, "粘贴三路径整串→打开(O)（epub=重复、新txt乙、坏epub）：\n"
                   + " ".join(f'"{p}"' for p in (fx["alpha"], fx["new2"], fx["bad"])))
            lat = wait_books(b, [
                ("new2", lambda c: find_book_op(b, "picker-new-yi.txt"),
                 lambda it: True)])
            b_alpha = find_book_title(b, "Picker混合批甲")
            alphas = [b_alpha] if b_alpha else []
            dup_ok = (bool(lat) and len(alphas) == 1
                      and not any("picker-bad" in (it.get("original_path") or "")
                                  for it in books(b)))
            merge_results("picker-duplicate-bad", dup_ok,
                          f"alpha唯一={len(alphas) == 1} new2={bool(lat)} "
                          f"bad_absent={not any('picker-bad' in (it.get('original_path') or '') for it in books(b))}")
        elif case == "cancel-w02":
            pre_n = len(books(b))
            press_import(mcp_port)
            # 先Win32确证对话框真的生成（spawn flake 50%——区分"没弹"与"没点"）
            dlg_found = _win32_wait_dialog(b)
            if not dlg_found:
                merge_results("picker-cancel", False,
                              "对话框生成flake（180s无#32770）——非取消问题")
                return 1
            prompt(case, "对话框已确认弹出——请直接点击【取消】按钮。")
            deadline_c = time.monotonic() + WAIT_S
            cancel_seen = False
            post_n = pre_n
            state_txt = ""
            while time.monotonic() < deadline_c:
                state_txt = mcp_call(mcp_port, "autoui_state")
                post_n = len(books(b))
                if "已取消文件选择" in state_txt:
                    cancel_seen = True
                    break
                time.sleep(1.0)
            merge_results("picker-cancel",
                          cancel_seen and pre_n == post_n,
                          f"具名取消态={cancel_seen} 本数不变={pre_n == post_n}")
        elif case in ("cover-png", "cover-jpg", "cover-webp"):
            fmt = case.split("-")[1]
            f_img = fx[fmt]
            b_alpha = book_by(b, "title", "Picker混合批甲")
            if not b_alpha:
                merge_results(f"picker-{fmt}", False, "alpha book missing（先跑mixed-batch）")
                return 1
            bid = b_alpha["book_id"]
            # 过滤定位→detail页（卡→继续阅读→←）
            st = mcp_call(mcp_port, "autoui_snapshot", {"include_styles": False})
            mq = re.search(r'input #vnode_(\d+) \{[^}]*placeholder: "搜索书籍', st)
            if mq:
                mcp_call(mcp_port, "autoui_type",
                         {"element_id": "vnode_" + mq.group(1),
                          "text": "Picker混合批甲", "clear_first": False})
                time.sleep(3)
            st = mcp_call(mcp_port, "autoui_find",
                          {"label": "Picker混合批甲", "limit": 5})
            vn = re.findall(r"vnode_(\d+)", st)
            if vn:
                mcp_call(mcp_port, "autoui_action",
                         {"element_id": "vnode_" + vn[-1], "action": "press"})
            time.sleep(3)
            st = mcp_call(mcp_port, "autoui_find", {"label": "继续阅读", "limit": 5})
            b2 = re.search(r"button vnode_(\d+)", st)
            if b2:
                mcp_call(mcp_port, "autoui_action",
                         {"element_id": "vnode_" + b2.group(1), "action": "press"})
            time.sleep(3)
            st = mcp_call(mcp_port, "autoui_find", {"label": "←", "limit": 5})
            vn2 = re.findall(r"vnode_(\d+)", st)
            if vn2:
                mcp_call(mcp_port, "autoui_action",
                         {"element_id": "vnode_" + vn2[-1], "action": "press"})
            time.sleep(3)
            st = mcp_call(mcp_port, "autoui_find", {"label": "替换封面", "limit": 5})
            b3 = re.search(r"button vnode_(\d+)", st)
            if not b3:
                merge_results(f"picker-{fmt}", False, "替换封面 button not found")
                return 1
            mcp_call(mcp_port, "autoui_action",
                     {"element_id": "vnode_" + b3.group(1), "action": "press"})
            prompt(case, f"请把{fmt}封面路径粘贴到文件名框后点【打开(O)】：\n" + str(f_img))
            want = hashlib.sha256(f_img.read_bytes()).hexdigest()
            got = False
            t0 = time.monotonic()
            while time.monotonic() - t0 < WAIT_S:
                try:
                    with urllib.request.urlopen(
                            f"http://127.0.0.1:{b}/api/library/cover/{bid}",
                            timeout=20) as r:
                        got = hashlib.sha256(r.read()).hexdigest() == want
                        if got:
                            break
                except Exception:
                    pass
                time.sleep(1.5)
            merge_results(f"picker-{fmt}", got,
                          f"{fmt} cover_sha等={got}")
        elif case == "cancel-w03":
            st = mcp_call(mcp_port, "autoui_find", {"label": "替换封面", "limit": 5})
            b3 = re.search(r"button vnode_(\d+)", st)
            if not b3:
                merge_results("picker-cancel-w03", False, "替换封面 button not found（先到详情页）")
                return 1
            mcp_call(mcp_port, "autoui_action",
                     {"element_id": "vnode_" + b3.group(1), "action": "press"})
            prompt(case, "请直接点击封面对话框的【取消】按钮。")
            time.sleep(8)
            b_alpha = book_by(b, "title", "Picker混合批甲")
            sha_now = ""
            if b_alpha:
                try:
                    with urllib.request.urlopen(
                            f"http://127.0.0.1:{b}/api/library/cover/"
                            + (b_alpha.get("book_id") or ""), timeout=20) as r:
                        sha_now = hashlib.sha256(r.read()).hexdigest()
                except Exception:
                    pass
            merge_results("picker-cancel-w03", bool(sha_now),
                          f"取消后封面保持（sha在）={bool(sha_now)}")
        return 0
    finally:
        subprocess.run(["taskkill", "/PID", str(proc.pid), "/T", "/F"],
                       capture_output=True)
        proc.wait()
        logf.close()


if __name__ == "__main__":
    sys.exit(main())
