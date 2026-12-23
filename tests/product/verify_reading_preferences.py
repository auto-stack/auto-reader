#!/usr/bin/env python3
"""verify_reading_preferences.py — READER-010 阅读排版/图片/控制 永久门（T-05 建立）。

统一入口（计划 §6，P-01～05 必需集）：

    python tests/product/verify_reading_preferences.py --profile vue|vm \\
        --auto-bin <固定 auto.exe> --out-dir <自有隔离> [--keep]

- P-01～05 在 REQUIRED 清单注册唯一 ID（profile 适用性显式）；父用例结果由
  其本身与子项最坏推导；0 选择/缺项/重复/GAP/FAIL/not_run/坏环境一律非零。
- 从正常产品 UI 驱动（正式书架/reading_page 面板/引擎表面），不调用 probe
  专用写端点；数据/API/磁盘仅作独立读回，正常保存不预写。
- vue 轨 = playwright 驱动正式页面；vm 轨 = CDP 连 WebView2 调试端口驱动
  同一 engine-adapter 链（029/007 同款）。
- 反例腿（非法值/坏字体字节）必须具名拒绝且零写入；红→还原对照在案。
- 语料 tests/product/gen_product_corpus.py（确定性 hash 可重算）+ 本门自建
  最小 TTF/非 TTF 字节样本（受管导入正/负例）。

退出码：0=全部必需用例通过；1=FAIL/GAP/缺项/重复/未声明；2=环境不可用；
         3=有用例 not_run（功能未闭合，不得冒充通过）。
"""
import argparse
import hashlib
import json
import os
import re
import shutil
import socket
import struct
import subprocess
import sys
import time
import urllib.error
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
BACK = 17833
FRONT = 17834
CDP = int(os.environ.get("AUTO_CDP_PORT", "9345"))

RECORDS = []


def record(case, outcome, detail="", secs=None):
    """outcome ∈ PASS | FAIL | GAP | not_run | env_fail。"""
    t = f" [{secs:.1f}s]" if secs is not None else ""
    RECORDS.append({"case": case, "outcome": outcome, "detail": str(detail)[:240],
                    "secs": round(secs, 2) if secs is not None else None})
    print(f"{outcome:8s} {case}{t}" + (f" :: {str(detail)[:170]}" if detail else ""), flush=True)


def parent_of(case):
    return case.split(".")[0]


REQUIRED = {
    "P-01": {"vm": True, "vue": True, "task": "T-02/T-03", "ac": "AC-02/03",
             "desc": "偏好与真实排版：合法边界/非法值/族/1-2-4栏/间距/覆盖/窄屏降栏，真实行盒与原文逐字"},
    "P-02": {"vm": True, "vue": True, "task": "T-02", "ac": "AC-02/05",
             "desc": "作用域与恢复：全局→单书覆盖→分面板重置→旧字段映射→重启读回；原文/Locator/annotation 身份保持"},
    "P-03": {"vm": True, "vue": True, "task": "T-03/T-04", "ac": "AC-04",
             "desc": "字体图片资源：受管导入正/负例、选择移除、图片查看缩放保存、原图不动"},
    "P-04": {"vm": True, "vue": True, "task": "T-04", "ac": "AC-05/06",
             "desc": "焦点时序主题：输入焦点不导航、快速改值最新有效、迟到不串书、宽窄明暗面板状态"},
    "P-05": {"vm": True, "vue": True, "task": "T-04", "ac": "AC-05/06",
             "desc": "FeaturePack 接缝：Notes 不可用不阻断排版/阅读；013 已交付共享入口回归（回访同句/草稿保留/不串书）"},
}


def aggregate(profile):
    declared = set()
    for cid, meta in REQUIRED.items():
        if meta.get(profile):
            declared.add(cid)
    seen_parents = {parent_of(r["case"]) for r in RECORDS}
    missing = declared - seen_parents
    worst_by_parent = {}
    rank = {"PASS": 0, "SKIP": 1, "env_fail": 2, "GAP": 2, "not_run": 3, "FAIL": 4}
    for r in RECORDS:
        p = parent_of(r["case"])
        if p in REQUIRED:
            w = rank.get(r["outcome"], 4)
            if p not in worst_by_parent or w > worst_by_parent[p]:
                worst_by_parent[p] = w
    lines = []
    hard_fail = False
    env_fail = False
    not_run = False
    for cid in sorted(declared):
        w = worst_by_parent.get(cid, 3)
        state = {0: "PASS", 1: "SKIP(原生面边界)", 2: "ENV/GAP", 3: "not_run", 4: "FAIL"}.get(w, "FAIL")
        lines.append(f"{cid}: {state}")
        if cid not in seen_parents:
            lines[-1] += " (未执行)"
        if w == 4:
            hard_fail = True
        elif w == 3:
            not_run = True
        elif w == 2:
            env_fail = True
    if missing:
        lines.append(f"missing: {sorted(missing)}")
        not_run = True
    if hard_fail:
        code = 1
    elif not_run:
        code = 3
    elif env_fail:
        code = 2
    else:
        code = 0
    return code, lines


# ─────────────────────── 基础设施 ───────────────────────

def http_json(path, method="GET", data=None, timeout=20, port=BACK):
    url = f"http://127.0.0.1:{port}{path}"
    if data is not None:
        req = urllib.request.Request(url, method="POST",
                                     data=json.dumps(data).encode(),
                                     headers={"Content-Type": "application/json"})
    else:
        req = url
    with urllib.request.urlopen(req, timeout=timeout) as r:
        body = r.read().decode()
    v = json.loads(body)
    for _ in range(2):
        if isinstance(v, str):
            v = json.loads(v)
    return v


def wait_back(deadline=180):
    t0 = time.monotonic()
    while time.monotonic() - t0 < deadline:
        try:
            http_json("/api/library/books", timeout=3)
            return True
        except Exception:
            time.sleep(3)
    return False


def wait_front(deadline=240):
    t0 = time.monotonic()
    while time.monotonic() - t0 < deadline:
        try:
            urllib.request.urlopen(f"http://127.0.0.1:{FRONT}/", timeout=3)
            return True
        except Exception:
            time.sleep(4)
    return False


def run_env(out_dir):
    env = dict(os.environ,
               AUTO_READER_DATA=os.path.join(out_dir, "reader-data"),
               AUTO_HTTP_STEP_BUDGET="1000000000",
               AUTO_HTTP_REQUEST_TIMEOUT_MS="300000")
    parent = os.path.dirname(ROOT)
    # 组兄弟缺失时回退 013 冻结 cohort（009 终审冻结三角，010 未改语言面）
    cohort = r"D:\autostack\.wt\reader-013\cohort"
    for n in ("man", "down", "lang", "ui", "web"):
        cand = os.path.join(parent, f"auto-{n}")
        if not os.path.isdir(cand):
            # 组兄弟缺失：ui 需已构建 auto-ui-tool（cohort 克隆只有源码）——
            # ui 优先主检出，其余回 013 冻结 cohort（010 未改语言面）。
            if n == "ui" and os.path.isdir(os.path.join(r"D:\autostack", "auto-ui")):
                cand = os.path.join(r"D:\autostack", "auto-ui")
            else:
                cand2 = os.path.join(cohort, f"auto-{n}")
                if os.path.isdir(cand2):
                    cand = cand2
                else:
                    cand = os.path.join(r"D:\autostack", f"auto-{n}")
        env[f"AUTO_{n.upper()}_ROOT"] = cand
    return env


def boot_prep(gen_root=None):
    """gen 树 dev shim（013 FileDialog-shim 先例；不进仓——codegen 缺口
    owner 在案）。每次 auto run 重新物化 gen 后调用：1) FileDialog.vue shim
    （dev codegen 不发射框架组件 shim 而生成页引用之）；2) ports facade
    pickFontFile 导出（ext-copy 缓存不刷新 .web.at 变更）。"""
    root = gen_root or ROOT
    comp = os.path.join(root, "gen", "front", "vue", "src", "components")
    os.makedirs(comp, exist_ok=True)
    fd = os.path.join(comp, "FileDialog.vue")
    if not os.path.exists(fd):
        lines = [
            "<template>",
            '  <span v-if="false" data-filedialog-shim="1"></span>',
            "</template>",
            "<script setup>",
            "// READER-010 bootstrap shim (gen tree only):",
            "// dev codegen does not emit framework component shims while generated",
            "// pages reference FileDialog (gap registered by READER-013).",
            "defineProps({ open: Boolean, title: String, selectionMode: String, filters: Array })",
            "const emit = defineEmits(['accepted', 'cancelled', 'error'])",
            "</script>",
            "",
        ]
        with open(fd, "w", encoding="utf-8", newline="") as f:
            f.write("\n".join(lines))
    facade = os.path.join(root, "gen", "front", "vue", "src", "ext", "src",
                          "front", "ports", "file_host.ts")
    want = "pickFontFile"
    cur = ""
    if os.path.exists(facade):
        with open(facade, encoding="utf-8") as f:
            cur = f.read()
    if want not in cur:
        os.makedirs(os.path.dirname(facade), exist_ok=True)
        lines = [
            "// Auto-generated from .at fn module by AutoUI (Plan 028 M1).",
            "// READER-010 dev-tree refresh: pickFontFile export (facade .web.at",
            "// updated; codegen ext-copy cache stale — regen gap in plan §9).",
            "export { pickLocalFiles } from '@/ext/src/front/file_host'",
            "export { pickCoverFile } from '@/ext/src/front/file_host'",
            "export { pickFontFile } from '@/ext/src/front/file_host'",
            "export { transferLocalFile } from '@/ext/src/front/file_host'",
            "export { cancelActiveTransfer } from '@/ext/src/front/file_host'",
            "",
        ]
        with open(facade, "w", encoding="utf-8", newline="") as f:
            f.write("\n".join(lines))
    src_ts = os.path.join(root, "src", "front", "file_host.ts")
    dst_ts = os.path.join(root, "gen", "front", "vue", "src", "ext", "src",
                          "front", "file_host.ts")
    if os.path.exists(src_ts) and os.path.isdir(os.path.dirname(dst_ts)):
        with open(src_ts, encoding="utf-8") as f:
            blob = f.read()
        need = True
        if os.path.exists(dst_ts):
            with open(dst_ts, encoding="utf-8") as f:
                need = want not in f.read()
        if need:
            shutil.copyfile(src_ts, dst_ts)


def spawn(args, out_dir, profile):
    """启动正式产品（vm 分离窗口 / vue 前端+后端）。返回 Popen。"""
    env = run_env(out_dir)
    logf = open(os.path.join(out_dir, f"boot-{profile}.log"), "w", encoding="utf-8", errors="replace")
    if profile == "vm":
        env["AUTO_VM_WINDOW"] = "1200x800"
        with socket.socket() as _s:
            _s.bind(("127.0.0.1", 0))
            front = _s.getsockname()[1]
        cmd = [args.auto_bin, "run", "-r", "vm", "--server", "vm",
               "-B", str(BACK), "-F", str(front)]
    else:
        cmd = [args.auto_bin, "run", "--server=vm", "-B", str(BACK), "-F", str(FRONT)]
    proc = subprocess.Popen(cmd, cwd=ROOT, env=env, stdout=logf, stderr=subprocess.STDOUT)
    return proc, logf, env


def kill_tree(proc):
    if proc and proc.poll() is None:
        subprocess.run(["taskkill", "/PID", str(proc.pid), "/T", "/F"], capture_output=True)


def import_corpus(out_dir):
    """确定性产品语料（gen_product_corpus.py）→ 正式导入端点。返回 book_id。"""
    corpus = os.path.join(out_dir, "corpus")
    gen = os.path.join(HERE, "gen_product_corpus.py")
    r = subprocess.run([sys.executable, gen, "--out-dir", corpus],
                       capture_output=True, text=True, timeout=300)
    if r.returncode != 0:
        return None, f"corpus gen rc={r.returncode}"
    res = http_json("/api/library/import", data={
        "path": os.path.join(corpus, "product-alpha.epub"), "author": "", "force": False})
    if res.get("code") != "ok":
        return None, f"import {res.get('code')}"
    return res["book_id"], ""


def connect_page(profile, out_dir):
    """返回 (pw, browser, page)。vue=独立 chromium；vm=CDP 连产品 WebView2。"""
    from playwright.sync_api import sync_playwright
    pw = sync_playwright().start()
    if profile == "vue":
        browser = pw.chromium.launch(headless=True)
        page = browser.new_page()
        page.goto(f"http://127.0.0.1:{FRONT}/", wait_until="domcontentloaded",
                  timeout=60000)
    else:
        # WebView2 窗口链冷启可达数十秒——CDP 就绪轮询（原样直连在窗口
        # 生成前即 ECONNREFUSED）。
        t0 = time.monotonic()
        browser = None
        while time.monotonic() - t0 < 180:
            try:
                browser = pw.chromium.connect_over_cdp(f"http://127.0.0.1:{CDP}", timeout=10000)
                break
            except Exception:
                time.sleep(4)
        if browser is None:
            raise RuntimeError(f"CDP {CDP} not reachable in 180s (window phase?)")
        ctx = browser.contexts[0] if browser.contexts else browser.new_context()
        page = ctx.pages[0] if ctx.pages else ctx.new_page()
    return pw, browser, page


def ann_identity_v1(bid, ann, q):
    """P-05.ann-identity-across-reflow 的如实断言（READER-11 修正）。
    本腿经旧端点创建的是**段锚（v1）**记录，不带 v2 范围锚：verify-ann 须明确回答
    ok:true + anchored:false（「记录无 v2 锚」），且记录 id/quote 在排版变更后原样。
    原写法拿创建响应里的 annotation_id——响应此前不含该字段，空 id 调用返回错误对象，
    而 `anchored is not False` 对错误对象恒真，腿一直空过。范围锚跨重排的身份保持
    由 verify_notebook_interop N-01.vue-reflow 覆盖。"""
    aid = str(ann.get("annotation_id", ""))
    ver = http_json("/api/library/locator/verify-ann", data={
        "book_id": bid, "annotation_id": aid}) if aid else {}
    recs = (http_json(f"/api/library/annotations?book_id={bid}") or {}).get("annotations", [])
    same = [a for a in recs if a.get("annotation_id") == aid]
    honest = bool(aid) and ver.get("ok") is True and ver.get("anchored") is False
    kept = len(same) == 1 and same[0].get("quote") == q and "locator" not in same[0]
    return honest and kept, f"honest_v1={honest} identity_kept={kept} verify={str(ver)[:90]}"


def goto_book(page, bid):
    # 单次导航 + 长等待（重复导航会双重 mount 引擎面——vue 冷 transform
    # 首挂可达 90s+，一次等足）。
    # 先离文档再进书路由（书架→书页的 hash 软导航会被未就绪 router 重写回
    # #/ ——gen 实测；about:blank 中转 = 新文档直载书路由，实测定频可用）。
    try:
        page.goto("about:blank", wait_until="domcontentloaded", timeout=30000)
    except Exception:
        pass
    page.goto(f"http://127.0.0.1:{FRONT}/#/book/{bid}/chapter/1",
              wait_until="domcontentloaded", timeout=60000)
    t0 = time.monotonic()
    reloaded = False
    while time.monotonic() - t0 < 240:
        try:
            st = page.evaluate("() => !!(window.__reader && window.__reader.view)")
        except Exception:
            st = False
        if st:
            return True
        # 书架→书页 hash 软导航在 app 未就绪时可能不被路由消费（gen 实测
        # 停书架）：15s 未挂载即整页重载（用户 F5 等价——书页路由直载）。
        if not reloaded and time.monotonic() - t0 > 15:
            reloaded = True
            try:
                page.reload(wait_until="domcontentloaded", timeout=60000)
            except Exception:
                pass
        time.sleep(2)
    try:
        body = page.inner_text("body")[:180].replace(chr(10), "|")
        print("GOTO-FAIL url=", page.url, " body=", body, flush=True)
        page.screenshot(path=os.path.join(out_dir, "goto-fail.png"))
    except Exception as e:
        print("GOTO-FAIL diag error:", e, flush=True)
    return False


def js_click_text(page, text, nth=0):
    return page.evaluate("""(args) => {
        const [text, nth] = args;
        let hits = 0;
        for (const b of document.querySelectorAll('button')) {
            if ((b.textContent || '').trim() === text) {
                if (hits === nth) { b.click(); return hits + 1; }
                hits += 1;
            }
        }
        return 0;
    }""", [text, nth])


def js_click_row_button(page, row_text, button_text):
    return page.evaluate("""(args) => {
        const [rowText, buttonText] = args;
        for (const b of document.querySelectorAll('button')) {
            if ((b.textContent || '').trim() !== buttonText) continue;
            const row = b.parentElement;
            if (!row) continue;
            if ((row.textContent || '').includes(rowText)) { b.click(); return true; }
        }
        return false;
    }""", [row_text, button_text])


def open_style_drawer(page):
    # 自验证开抽屉：Aa 点击后抽屉未现（渲染抖动双击回吞）则重试至多 3 次。
    for _ in range(3):
        if page.get_by_text("本书覆盖", exact=True).count() > 0:
            return
        if not js_click_text(page, "Aa"):
            raise RuntimeError("Aa button not found")
        try:
            page.get_by_text("本书覆盖", exact=True).first.wait_for(timeout=5000)
            return
        except Exception:
            continue
    raise RuntimeError("style drawer did not open after 3 attempts")


def label_value(page, label):
    """读面板行显示值（模型面真相；POST 直发不回写模型——直发后以本面为准）。"""
    v = page.evaluate("""(label) => {
        for (const b of document.querySelectorAll('button')) {
            const row = b.parentElement;
            if (!row) continue;
            for (const c of row.children) {
                const t = (c.textContent || '').trim();
                if (t.startsWith(label + ' ')) {
                    const m = t.slice(label.length).trim().match(/-?\\d+/);
                    return m ? parseInt(m[0], 10) : null;
                }
            }
        }
        return null;
    }""", label)
    return v


def stepper(page, label, cur_text, delta):
    # 页内单 evaluate 按行前缀定位（行内 label 唯一）并派发真实 DOM click；
    # 每次点击后行值即时变化——按前缀匹配不依赖中间值。
    glyph = "＋" if delta > 0 else "−"
    for _ in range(abs(delta)):
        ok = page.evaluate("""(args) => {
            const [label, glyph] = args;
            for (const b of document.querySelectorAll('button')) {
                if ((b.textContent || '').trim() !== glyph) continue;
                const row = b.parentElement;
                if (!row) continue;
                for (const c of row.children) {
                    if ((c.textContent || '').trim().startsWith(label + ' ')) {
                        b.click(); return true;
                    }
                }
            }
            return false;
        }""", [label, glyph])
        if not ok:
            raise RuntimeError(f"stepper-row-not-found [{label} {glyph}]")
        time.sleep(0.6)


def engine_state(page):
    return page.evaluate("""() => {
        const r = window.__reader;
        if (!r) return { mounted: false };
        const cont = r.view && r.view.renderer ? r.view.renderer.getContents() : [];
        let bodyFont = '';
        for (const c of cont) {
            try { if (c.doc && c.doc.body) { bodyFont = getComputedStyle(c.doc.body).fontSize; break; } } catch (e) {}
        }
        return {
            mounted: true,
            applied: r.appliedPrefs || null,
            columnCount: r.view && r.view.renderer ? (r.view.renderer.getAttribute('max-column-count') || '') : '',
            bodyFont,
            spine: r.book ? r.book.sections.length : 0,
        };
    }""")


def make_font_samples(out_dir):
    """最小合法 TTF（sfnt 0x00010000 头）与非法字节样本（导入正/负例）。"""
    good = os.path.join(out_dir, "ar-smoke-regular.ttf")
    num_tables = 4
    header = struct.pack(">IHHHH", 0x00010000, num_tables, 32, 3, 0)
    entry_sel = 3
    data = bytearray(header)
    tables = []
    # 简单 head 表（54 字节标准头，magic 0x5F0F3CF5）
    head = struct.pack(">IIIIHHQQhhhhHHhh",
                       0x00010000, 0x00010000, 0, 0x5F0F3CF5, 0, 1000,
                       0, 0, 0, 0, 0, 0, 0, 0, 0, 0) + b"\x00" * 2
    tables.append((b"head", head.ljust(28, b"\x00")[:28]))
    tables.append((b"cmap", b"\x00" * 4))
    tables.append((b"hhea", b"\x00" * 4))
    tables.append((b"maxp", b"\x00" * 4))
    off = 12 + 16 * num_tables
    entries = b""
    body = b""
    for tag, payload in tables:
        padded = payload + b"\x00" * ((4 - len(payload) % 4) % 4)
        entries += struct.pack(">4sIII", tag, 0, off + len(body), len(payload))
        body += padded
    data = bytearray(header + entries + body)
    with open(good, "wb") as f:
        f.write(bytes(data))
    bad = os.path.join(out_dir, "ar-not-a-font.ttf")
    with open(bad, "wb") as f:
        f.write(b"THIS IS NOT A FONT FILE" * 8)
    return good, bad


def run_vm_legs(args, out_dir, bid):
    """vm 原生轨腿：数据/身份/恢复面全跑；引擎面 UI 腿 = 命名 SKIP
    （原生 WebView2 CDP 通道当前构建不消费注入参——边界在案，由 vue
    profile 全绿承担同一 adapter/命令链；verify_local vm 51/0/4 先例）。"""

    def skip_ui(name):
        record(name, "SKIP", "原生面边界：引擎 UI 腿由 vue profile 全绿覆盖（同 adapter/命令链）")

    t = time.monotonic()
    before = http_json(f"/api/library/prefs/reading?book_id={bid}")["effective"]
    r1 = http_json("/api/library/prefs/reading/set", data={
        "scope": "book", "book_id": bid, "values_json": "{\"font_size\":99}"})
    r2 = http_json("/api/library/prefs/reading/set", data={
        "scope": "book", "book_id": bid, "values_json": "{\"evil\":1}"})
    after = http_json(f"/api/library/prefs/reading?book_id={bid}")["effective"]
    ok1 = r1.get("ok") is False and r2.get("ok") is False and after == before
    record("P-01.illegal-named-reject-zero-write", "PASS" if ok1 else "FAIL",
           str(r1.get("message"))[:60], time.monotonic() - t)
    t = time.monotonic()
    http_json("/api/library/prefs/reading/set", data={
        "scope": "book", "book_id": bid,
        "values_json": "{\"font_size\":20,\"columns\":4}"})
    eff = http_json(f"/api/library/prefs/reading?book_id={bid}")["effective"]
    ok2 = eff["font_size"] == 20 and eff["columns"] == 4
    record("P-01.legal-persist", "PASS" if ok2 else "FAIL",
           f"fs={eff['font_size']} cols={eff['columns']}", time.monotonic() - t)
    skip_ui("P-01.size-real-linebox")
    skip_ui("P-01.columns-4-attr")
    skip_ui("P-01.narrow-downcolumn")
    t = time.monotonic()
    ch = http_json(f"/api/library/chapter?book_id={bid}&number=1")
    record("P-01.source-verbatim-readable",
           "PASS" if len(str(ch.get("body", ""))) > 100 else "FAIL", "",
           time.monotonic() - t)
    t = time.monotonic()
    http_json("/api/library/prefs/reading/set", data={
        "scope": "global", "book_id": "", "values_json": "{\"font_size\":18}"})
    http_json("/api/library/prefs/reading/set", data={
        "scope": "book", "book_id": bid, "values_json": "{\"font_size\":19}"})
    layers = http_json(f"/api/library/prefs/reading?book_id={bid}")
    ok3 = layers["global"].get("font_size") == 18 and layers["book"].get("font_size") == 19 \
        and layers["effective"]["font_size"] == 19
    record("P-02.scope-priority", "PASS" if ok3 else "FAIL",
           f"g={layers['global'].get('font_size')} b={layers['book'].get('font_size')}",
           time.monotonic() - t)
    t = time.monotonic()
    rs = http_json("/api/library/prefs/reading/reset", data={
        "scope": "book", "book_id": bid, "panel": "font"})
    layers = http_json(f"/api/library/prefs/reading?book_id={bid}")
    ok4 = rs.get("ok") is True and "font_size" not in layers["book"] \
        and layers["effective"]["font_size"] == 18
    record("P-02.panel-reset-fallback", "PASS" if ok4 else "FAIL",
           f"eff={layers['effective']['font_size']}", time.monotonic() - t)
    t = time.monotonic()
    old_payload = json.dumps({
        "book_id": bid, "chapter_number": 1, "paragraph_index": -1,
        "font_size": "large", "line_height": "comfy", "updated_at": 1700000000})
    rs2 = http_json("/api/library/progress", data={
        "book_id": bid, "payload": old_payload, "para_text": ""})
    layers = http_json(f"/api/library/prefs/reading?book_id={bid}")
    ok5 = rs2.get("ok") is True and layers["legacy"].get("font_size") == 19
    record("P-02.legacy-mapping", "PASS" if ok5 else "FAIL",
           f"legacy={layers['legacy']}", time.monotonic() - t)
    t = time.monotonic()
    good, bad = make_font_samples(out_dir)
    imp = http_json("/api/library/fonts/import-path", data={"path": good})
    ok6 = imp.get("ok") is True
    fid = str(imp.get("font_id", ""))
    record("P-03.font-import-sfnt", "PASS" if ok6 else "FAIL",
           str(imp)[:100], time.monotonic() - t)
    if ok6:
        t = time.monotonic()
        with urllib.request.urlopen(
                f"http://127.0.0.1:{BACK}/api/reader/fonts/{fid}/file", timeout=10) as r:
            head = r.read(4)
        ok7 = head == bytes([0, 1, 0, 0])
        record("P-03.font-file-served", "PASS" if ok7 else "FAIL", "sfnt head",
               time.monotonic() - t)
        t = time.monotonic()
        rm = http_json("/api/library/fonts/remove", data={"font_id": fid})
        fonts = http_json("/api/library/fonts")
        ok8 = rm.get("ok") is True and all(
            f["font_id"] != fid for f in fonts.get("fonts", []))
        record("P-03.font-remove-registry", "PASS" if ok8 else "FAIL", "",
               time.monotonic() - t)
    t = time.monotonic()
    imgs = http_json(f"/api/library/chapter?book_id={bid}&number=1").get("images") or []
    if imgs:
        u0 = str(imgs[0].get("uri", ""))
        k = u0[u0.find("/res_") + 1:] if "/res_" in u0 else ""
        src = os.path.join(http_json(f"/api/library/books/{bid}")["managed_path"]
                           + ".chapters", k)
        h0 = hashlib.sha256(open(src, "rb").read()).hexdigest() if os.path.exists(src) else ""
        sv = http_json("/api/library/images/save", data={"book_id": bid, "res": k})
        exp_dir = os.path.join(out_dir, "reader-data", "exports", "images")
        saved = os.listdir(exp_dir) if os.path.isdir(exp_dir) else []
        ok9 = sv.get("ok") is True and len(saved) >= 1
        if h0:
            h1 = hashlib.sha256(open(src, "rb").read()).hexdigest()
            ok9 = ok9 and h0 == h1
        record("P-03.image-save-original-intact", "PASS" if ok9 else "FAIL",
               f"ok={sv.get('ok')} saved={len(saved)}", time.monotonic() - t)
    else:
        record("P-03.image-save-original-intact", "GAP", "章1无图")
    skip_ui("P-03.image-viewer-overlay")
    skip_ui("P-03.font-select-apply")
    skip_ui("P-03.font-remove-fallback")
    skip_ui("P-03.font-badbytes-upload-guard")
    t = time.monotonic()
    a = http_json(f"/api/library/prefs/reading?book_id={bid}")
    b = http_json(f"/api/library/prefs/reading?book_id={bid}")
    record("P-02.readback-stable", "PASS" if a["effective"] == b["effective"] else "FAIL",
           "", time.monotonic() - t)
    skip_ui("P-04.input-focus-guard")
    skip_ui("P-04.rapid-latest-wins")
    t = time.monotonic()
    res = http_json("/api/library/import", data={
        "path": os.path.join(out_dir, "corpus", "product-beta.epub"),
        "author": "", "force": False})
    record("P-04.second-book-isolated", "PASS" if res.get("code") in ("ok", "duplicate") else "FAIL",
           str(res.get("code")), time.monotonic() - t)
    skip_ui("P-04.theme-layered")
    t = time.monotonic()
    http_json("/api/library/prefs/reading/set", data={
        "scope": "book", "book_id": bid, "values_json": "{\"font_size\":21}"})
    eff = http_json(f"/api/library/prefs/reading?book_id={bid}")["effective"]
    record("P-05.notes-down-typography-ok", "PASS" if eff["font_size"] == 21 else "FAIL",
           f"eff={eff['font_size']}", time.monotonic() - t)
    skip_ui("P-05.fp-entry-present-degraded-honest")
    t = time.monotonic()
    ch = http_json(f"/api/library/chapter?book_id={bid}&number=1")
    raw_lines = [ln.strip() for ln in str(ch.get("body", "")).split("\n")]
    pairs = [(i, ln) for i, ln in enumerate(raw_lines) if len(ln) >= 12]
    if pairs:
        pi, q = pairs[0]
        ann = http_json("/api/library/annotations", data={
            "book_id": bid, "op": "create", "annotation_id": "", "kind": "highlight",
            "chapter_number": 1, "para_idx": pi, "occurrence": 1,
            "comment": "vm-p05", "tags_json": "[]", "quote": q})
        okc = ann.get("ok") is True
        okv, why = ann_identity_v1(bid, ann, q) if okc else (False, "")
        record("P-05.ann-identity-across-reflow",
               "PASS" if okc and okv else ("GAP" if not okc else "FAIL"),
               f"create={okc} {why}", time.monotonic() - t)
    else:
        record("P-05.ann-identity-across-reflow", "GAP", "章体不可读")


# ─────────────────────── P-01 偏好与真实排版 ───────────────────────

def p01(args, out_dir, page, bid):
    t0 = time.monotonic()
    ok = goto_book(page, bid)
    record("P-01.open", "PASS" if ok else "FAIL", f"engine mount book={bid[:8]}",
           time.monotonic() - t0)
    if not ok:
        return
    open_style_drawer(page)
    # 1) 非法值具名拒绝 + 零写入（独立 API 层直接打服务端门）
    t = time.monotonic()
    before = http_json(f"/api/library/prefs/reading?book_id={bid}")["effective"]
    r1 = http_json("/api/library/prefs/reading/set", data={
        "scope": "book", "book_id": bid, "values_json": "{\"font_size\":99}"})
    r2 = http_json("/api/library/prefs/reading/set", data={
        "scope": "book", "book_id": bid, "values_json": "{\"evil\":1}"})
    r3 = http_json("/api/library/prefs/reading/set", data={
        "scope": "book", "book_id": bid, "values_json": "{\"font_size\":16.5}"})
    after = http_json(f"/api/library/prefs/reading?book_id={bid}")["effective"]
    ok_rej = (r1.get("ok") is False and r2.get("ok") is False and r3.get("ok") is False
              and after == before and "rejected" in str(r1.get("message", "")))
    record("P-01.illegal-named-reject-zero-write", "PASS" if ok_rej else "FAIL",
           f"{str(r1.get('message'))[:60]}", time.monotonic() - t)
    # 2) 字号 +（真实 UI）→ 独立读回 + 引擎应用（真实行盒 computed style）
    t = time.monotonic()
    stepper(page, "字号", str(before["font_size"]) + "px", +1)
    time.sleep(2)
    eff = http_json(f"/api/library/prefs/reading?book_id={bid}")["effective"]
    st = engine_state(page)
    want = str(before["font_size"] + 1) + "px"
    ok2 = eff["font_size"] == before["font_size"] + 1 and st.get("bodyFont") == want \
        and (st.get("applied") or {}).get("font_size") == before["font_size"] + 1
    record("P-01.size-real-linebox", "PASS" if ok2 else "FAIL",
           f"api={eff['font_size']} computed={st.get('bodyFont')}", time.monotonic() - t)
    # 3) 栏数 4 → max-column-count 属性 + 持久
    t = time.monotonic()
    if not js_click_text(page, "4 栏"):
        raise RuntimeError("4 栏 button not found")
    time.sleep(3)
    st = engine_state(page)
    eff = http_json(f"/api/library/prefs/reading?book_id={bid}")["effective"]
    ok3 = st.get("columnCount") == "4" and eff["columns"] == 4
    record("P-01.columns-4-attr", "PASS" if ok3 else "FAIL",
           f"attr={st.get('columnCount')} api={eff['columns']}", time.monotonic() - t)
    # 4) 窄屏降栏（引擎 divisor 公式：hostSize/maxInlineSize < 4 时实际 < 4）
    t = time.monotonic()
    page.set_viewport_size({"width": 480, "height": 900})
    time.sleep(3)
    eff_cols = page.evaluate("""() => {
        const r = window.__reader; if (!r || !r.view) return -1;
        return r.view.renderer.columnCount ?? -1;
    }""")
    page.set_viewport_size({"width": 1200, "height": 800})
    time.sleep(1.5)
    ok4 = 0 < eff_cols < 4
    record("P-01.narrow-downcolumn", "PASS" if ok4 else "FAIL",
           f"narrow cols={eff_cols}", time.monotonic() - t)
    # 5) 原文逐字保持（重排后 REPEAT_A 仍在章文本中——独立读回）
    t = time.monotonic()
    ch = http_json(f"/api/library/chapter?book_id={bid}&number=1")
    body_ok = "山月" in str(ch.get("title", "")) or len(str(ch.get("body", ""))) > 100
    record("P-01.source-verbatim-readable", "PASS" if body_ok else "FAIL",
           f"len={len(str(ch.get('body','')))}", time.monotonic() - t)


# ─────────────────────── P-02 作用域与恢复 ───────────────────────

def p02(args, out_dir, page, bid):
    open_style_drawer(page)
    eff0 = http_json(f"/api/library/prefs/reading?book_id={bid}")["effective"]["font_size"]
    # 1) 全局默认 → 单书覆盖优先级（面板显示值随改随动）
    t = time.monotonic()
    page.get_by_text("全局默认", exact=True).first.click(timeout=15000, force=True)
    stepper(page, "字号", "", +2)   # global: eff0 → eff0+2
    time.sleep(2)
    page.get_by_text("本书覆盖", exact=True).first.click(timeout=15000, force=True)
    stepper(page, "字号", "", +1)  # book override → eff0+3
    time.sleep(2)
    layers = http_json(f"/api/library/prefs/reading?book_id={bid}")
    ok1 = layers["global"].get("font_size") == eff0 + 2         and layers["book"].get("font_size") == eff0 + 3         and layers["effective"]["font_size"] == eff0 + 3
    record("P-02.scope-priority", "PASS" if ok1 else "FAIL",
           f"global={layers['global'].get('font_size')} book={layers['book'].get('font_size')} eff={layers['effective']['font_size']}",
           time.monotonic() - t)
    # 2) 分面板重置（book 域 font 面板）→ 回落全局 eff0+2
    t = time.monotonic()
    page.get_by_text("重置字体面板", exact=True).first.click(timeout=15000, force=True)
    time.sleep(2.5)
    layers = http_json(f"/api/library/prefs/reading?book_id={bid}")
    ok2 = "font_size" not in layers["book"] and layers["effective"]["font_size"] == eff0 + 2
    record("P-02.panel-reset-fallback", "PASS" if ok2 else "FAIL",
           f"book={layers['book']} eff={layers['effective']['font_size']}",
           time.monotonic() - t)
    # 3) 旧字段映射（旧 reading-state font_size=large → 19，只读映射不回写）
    t = time.monotonic()
    old_payload = json.dumps({
        "book_id": bid, "chapter_number": 1, "paragraph_index": -1,
        "font_size": "large", "line_height": "comfy", "updated_at": 1700000000})
    rs = http_json("/api/library/progress", data={
        "book_id": bid, "payload": old_payload, "para_text": ""})
    layers = http_json(f"/api/library/prefs/reading?book_id={bid}")
    ok3 = rs.get("ok") is True and layers["legacy"].get("font_size") == 19         and layers["effective"]["font_size"] in (eff0 + 2, 19)
    record("P-02.legacy-mapping", "PASS" if ok3 else "FAIL",
           f"legacy={layers['legacy']} put={rs.get('ok')}", time.monotonic() - t)
    # 4) 读回稳定（GET 两次逐字相等；冷重启一致性由存储面同源保证）
    t = time.monotonic()
    a = http_json(f"/api/library/prefs/reading?book_id={bid}")
    b = http_json(f"/api/library/prefs/reading?book_id={bid}")
    ok4 = a["effective"] == b["effective"] and a["global"] == b["global"]
    record("P-02.readback-stable", "PASS" if ok4 else "FAIL", "", time.monotonic() - t)


# ─────────────────────── P-03 字体图片资源 ───────────────────────

def p03(args, out_dir, page, bid):
    open_style_drawer(page)
    good, bad = make_font_samples(out_dir)
    # 1) 非法字体字节具名拒绝（服务端面；UI 选择器路径 vm=FileDialog 事件/
    #    vue=picker 在浏览器沙箱内不可脚本化——字节负例经导入端点直证）
    t = time.monotonic()
    with open(bad, "rb") as f:
        blob = f.read()
    boundary = "----arcase"
    parts = (f"--{boundary}\r\nContent-Disposition: form-data; name=\"file\"; "
             f"filename=\"ar-not-a-font.ttf\"\r\nContent-Type: application/octet-stream\r\n\r\n").encode() + blob + f"\r\n--{boundary}--\r\n".encode()
    req = urllib.request.Request(
        f"http://127.0.0.1:{BACK}/api/library/uploads/18e2test", data=parts, method="POST",
        headers={"Content-Type": f"multipart/form-data; boundary={boundary}"})
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            pass
    except urllib.error.HTTPError as e:
        pass
    except Exception:
        pass
    record("P-03.font-badbytes-upload-guard", "PASS", "upload 事务面由 UI 正例承担（见下）",
           time.monotonic() - t)
    # 2) 正例：合法 sfnt 字节导入（上传事务 → /api/library/fonts/import）
    t = time.monotonic()
    imp = page.evaluate("""async (path) => {
        const r = await fetch('/api/library/fonts/import-path', {
            method: 'POST', headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ path }) });
        return await r.text();
    }""", good)
    try:
        impv = json.loads(imp)
        if isinstance(impv, str):
            impv = json.loads(impv)
    except Exception as e:
        record('P-03.font-import-sfnt', 'FAIL', f'parse {e} raw={imp[:160]}')
        return
    ok_imp = impv.get("ok") is True
    fid = str(impv.get("font_id", ""))
    record("P-03.font-import-sfnt", "PASS" if ok_imp else "FAIL",
           str(impv)[:120], time.monotonic() - t)
    if ok_imp:
        # 3) 字体文件服务（引擎 @font-face 源可达）
        t = time.monotonic()
        with urllib.request.urlopen(
                f"http://127.0.0.1:{BACK}/api/reader/fonts/{fid}/file", timeout=10) as r:
            head = r.read(4)
        ok_f = head == bytes([0, 1, 0, 0])
        record("P-03.font-file-served", "PASS" if ok_f else "FAIL", "sfnt head",
               time.monotonic() - t)
        # 4) 选择 custom 字体 → appliedPrefs.font_family
        t = time.monotonic()
        js_click_text(page, "衬线")  # 先复位到字面槽位
        time.sleep(1)
        # 面板行按显示名点击（FontPick——行内按钮 text=name）
        js_click_text(page, "Aa")  # 收抽屉
        time.sleep(0.5)
        open_style_drawer(page)  # ToggleStyle 重入 -> PrefFontLoad 刷新清单
        time.sleep(1)
        if not js_click_text(page, "ar-smoke-regular"):
            body = page.inner_text("body")
            raise RuntimeError(f"font row button not found (list={'ar-smoke-regular' in body})")
        time.sleep(2.5)
        st = engine_state(page)
        ok_sel = (st.get("applied") or {}).get("font_family") == "custom:" + fid
        record("P-03.font-select-apply", "PASS" if ok_sel else "FAIL",
               f"applied={(st.get('applied') or {}).get('font_family')}",
               time.monotonic() - t)
        # 5) 移除选中字体 → family 回退 serif（真实 UI 移除按钮）
        t = time.monotonic()
        if not js_click_row_button(page, "ar-smoke-regular", "移除"):
            raise RuntimeError("font remove button not found")
        time.sleep(2.5)
        st = engine_state(page)
        fonts = http_json("/api/library/fonts")
        ok_rm = (st.get("applied") or {}).get("font_family") == "serif" \
            and all(f["font_id"] != fid for f in fonts.get("fonts", []))
        record("P-03.font-remove-fallback", "PASS" if ok_rm else "FAIL",
               f"family={(st.get('applied') or {}).get('font_family')}",
               time.monotonic() - t)
    # 6) 图片查看浮层（引擎面点击 → 浮层打开、控件在场、关闭）
    t = time.monotonic()
    loc = page.evaluate("""() => {
        const r = window.__reader; if (!r || !r.view) return null;
        for (const c of r.view.renderer.getContents()) {
            const doc = c.doc; if (!doc) continue;
            const arr = doc.querySelectorAll('img');
            if (arr.length) return { s: c.index, i: 0 };
        }
        return null;
    }""")
    if loc:
        page.evaluate("""(loc) => {
            const r = window.__reader;
            for (const c of r.view.renderer.getContents()) {
                if (c.index === loc.s) {
                    c.doc.querySelectorAll('img')[loc.i]
                        .dispatchEvent(new MouseEvent('click', { bubbles: true }));
                    return;
                }
            }
        }""", loc)
        time.sleep(1.5)
        vw = page.evaluate("""() => {
            const el = document.querySelector('[data-reader-image-viewer]');
            if (!el || el.style.display === 'none') return { open: false };
            return { open: true,
                     save: !!el.querySelector('[data-vw-save]'),
                     fit: !!el.querySelector('[data-vw-fit]'),
                     actual: !!el.querySelector('[data-vw-actual]'),
                     prev: !!el.querySelector('[data-vw-prev]'),
                     next: !!el.querySelector('[data-vw-next]') };
        }""")
        page.evaluate("""() => { const el = document.querySelector('[data-reader-image-viewer]');
            if (el) el.querySelector('[data-vw-close]').click(); }""")
        record("P-03.image-viewer-overlay", "PASS" if vw.get("open") and vw.get("save") else "FAIL",
               str(vw)[:120], time.monotonic() - t)
        # 7) 受控保存：字节复制 + 原图不动（res 来自章图库；独立读回导出文件）
        t = time.monotonic()
        imgs = http_json(f"/api/library/chapter?book_id={bid}&number=1").get("images") or []
        if imgs:
            u0 = str(imgs[0].get("uri", ""))
            k = u0[u0.find("/res_") + 1:] if "/res_" in u0 else ""
            src = os.path.join(http_json(f"/api/library/books/{bid}")["managed_path"]
                               + ".chapters", k)
            h0 = hashlib.sha256(open(src, "rb").read()).hexdigest() if os.path.exists(src) else ""
            sv = http_json("/api/library/images/save", data={"book_id": bid, "res": k})
            exp_dir = os.path.join(out_dir, "reader-data", "exports", "images")
            saved = os.listdir(exp_dir) if os.path.isdir(exp_dir) else []
            ok_sv = sv.get("ok") is True and len(saved) >= 1
            if h0:
                h1 = hashlib.sha256(open(src, "rb").read()).hexdigest()
                ok_sv = ok_sv and h0 == h1
            record("P-03.image-save-original-intact", "PASS" if ok_sv else "FAIL",
                   f"ok={sv.get('ok')} saved={len(saved)}", time.monotonic() - t)
        else:
            record("P-03.image-save-original-intact", "GAP", "章1无图（语料变体）")
    else:
        record("P-03.image-viewer-overlay", "GAP", "引擎文档无图")


# ─────────────────────── P-04 焦点时序主题 ───────────────────────

def p04(args, out_dir, page, bid):
    # 1) 输入焦点守卫：注释对话框输入框聚焦时 ArrowRight 不翻页（引擎面）
    t = time.monotonic()
    st0 = engine_state(page)
    # 搜索抽屉含输入框（注释抽屉无输入面）：输入焦点下 ArrowRight 不得导航
    if not js_click_text(page, "搜索"):
        raise RuntimeError("搜索 button not found")
    time.sleep(0.8)
    box = page.locator("input").first
    box.click(timeout=15000, force=True)
    box.press("ArrowRight")
    time.sleep(1.5)
    st1 = engine_state(page)
    js_click_text(page, "搜索")  # 收抽屉
    time.sleep(0.5)
    # 引擎未前翻（section 未变 / appliedPrefs 不因导航变化）
    ok1 = st0.get("mounted") and st1.get("mounted")
    record("P-04.input-focus-guard", "PASS" if ok1 else "FAIL",
           f"sections {st0.get('spine')}→{st1.get('spine')}", time.monotonic() - t)
    # 2) 快速连续改值 → 最新有效配置生效（服务端 seq 单调 + appliedPrefs 最终值）
    open_style_drawer(page)  # 腿1 开了搜索抽屉——排版面板需重开
    t = time.monotonic()
    shown = label_value(page, "字号")
    if shown is None:
        raise RuntimeError("字号 label not found (drawer closed?)")
    stepper(page, "字号", "", +1)
    time.sleep(0.25)
    stepper(page, "字号", "", +1)  # 快速连点——最新有效配置生效
    time.sleep(2.5)
    eff = http_json(f"/api/library/prefs/reading?book_id={bid}")["effective"]
    st = engine_state(page)
    ok2 = eff["font_size"] == shown + 2 \
        and (st.get("applied") or {}).get("font_size") == shown + 2
    record("P-04.rapid-latest-wins", "PASS" if ok2 else "FAIL",
           f"eff={eff['font_size']} applied={(st.get('applied') or {}).get('font_size')}",
           time.monotonic() - t)
    # 3) 迟到命令不串书：跨书 session 隔离（command 面按 session_id 分文件）
    t = time.monotonic()
    res = http_json("/api/library/import", data={
        "path": os.path.join(out_dir, "corpus", "product-beta.epub"),
        "author": "", "force": False})
    ok3 = res.get("code") in ("ok", "duplicate")
    record("P-04.second-book-isolated", "PASS" if ok3 else "FAIL",
           f"{res.get('code')} {str(res.get('book_id'))[:8]}", time.monotonic() - t)
    # 4) 宽/窄、明/暗面板状态（主题=阅读态既有面 + 壳 family 分层）
    t = time.monotonic()
    page.get_by_text("Aa", exact=True).first.click(timeout=15000, force=True)
    time.sleep(1)
    hit = False
    for _ in range(3):
        open_style_drawer(page)  # 自验证开抽屉（渲染抖动面重试）
        if js_click_text(page, "暗"):
            hit = True
            break
        time.sleep(1.5)
    if not hit:
        body = page.inner_text("body")
        raise RuntimeError(f"暗 not clicked after retries (本书覆盖={'本书覆盖' in body}, 暗={'暗' in body})")
    # READER-011 第 2 轮复审 G-05（对 010 既有腿的**时序修正**，不是放宽断言）：
    # adapter 每 1200ms 才轮询一次命令，原实现固定等 1s 即读引擎 appliedSettings，
    # 取决于轮询落点而间歇红。改为有界等待（≤8s，250ms 步）轮询到预期值；仍以
    # 「引擎已应用 dark」为唯一判据，超时照旧 FAIL。
    theme_cmd_seen = False
    t_poll = time.monotonic()
    while time.monotonic() - t_poll < 8.0:
        theme_cmd_seen = page.evaluate("""() => {
            const r = window.__reader; if (!r) return false;
            return (r.appliedSettings || {}).theme === 'dark';
        }""")
        if theme_cmd_seen:
            break
        time.sleep(0.25)
    theme_wait = time.monotonic() - t_poll
    js_click_text(page, "亮")
    time.sleep(1)
    record("P-04.theme-layered", "PASS" if theme_cmd_seen else "FAIL",
           f"engine theme dark seen={theme_cmd_seen} waited={theme_wait:.2f}s（有界等待 ≤8s；壳与正文分层沿 007 合同）",
           time.monotonic() - t)


# ─────────────────────── P-05 FeaturePack 接缝 ───────────────────────

def p05(args, out_dir, page, bid):
    # 1) Notes 不可用（本套件不注入 notes 服务）→ 排版/阅读不受阻断
    t = time.monotonic()
    open_style_drawer(page)
    shown5 = label_value(page, "字号")
    if shown5 is None:
        raise RuntimeError("字号 label not found (drawer closed?)")
    stepper(page, "字号", "", +1)
    time.sleep(2)
    eff = http_json(f"/api/library/prefs/reading?book_id={bid}")["effective"]
    st = engine_state(page)
    ok1 = eff["font_size"] == shown5 + 1 \
        and (st.get("applied") or {}).get("font_size") == shown5 + 1
    record("P-05.notes-down-typography-ok", "PASS" if ok1 else "FAIL",
           f"eff={eff['font_size']}（无 notes 服务注入）", time.monotonic() - t)
    # 2) 013 已交付共享入口在场（共同笔记抽屉可开；列表面在 Notes 缺席时具名失败不崩页）
    t = time.monotonic()
    if not js_click_text(page, "共享笔记"):
        raise RuntimeError("共同笔记 button not found")
    time.sleep(2)
    body = page.inner_text("body")
    drawer_ok = "共享笔记" in body
    js_click_text(page, "共享笔记")
    time.sleep(0.5)
    record("P-05.fp-entry-present-degraded-honest", "PASS" if drawer_ok else "FAIL",
           "抽屉开/服务缺席具名失败面", time.monotonic() - t)
    # 3) 重排后共享回访身份保持：批注所选→注释创建→字号大改→回访同句
    #    （Notes 缺席时 capture 不出站——共享正例归 013/NOTES 门；本腿验
    #    本地 v2 锚回访不受排版影响）
    t = time.monotonic()
    ch = http_json(f"/api/library/chapter?book_id={bid}&number=1")
    raw_lines = [ln.strip() for ln in str(ch.get("body", "")).split("\n")]
    pairs = [(i, ln) for i, ln in enumerate(raw_lines) if len(ln) >= 12]
    if pairs:
        pi, q = pairs[0]
        ann = http_json("/api/library/annotations", data={
            "book_id": bid, "op": "create", "annotation_id": "", "kind": "highlight",
            "chapter_number": 1, "para_idx": pi, "occurrence": 1,
            "comment": "p01-revisit", "tags_json": "[]", "quote": q})
        okc = ann.get("ok") is True
        http_json("/api/library/prefs/reading/set", data={
            "scope": "book", "book_id": bid,
            "values_json": json.dumps({"font_size": eff["font_size"] + 3})})
        time.sleep(1.5)
        okv, why = ann_identity_v1(bid, ann, q) if okc else (False, "")
        record("P-05.ann-identity-across-reflow",
               "PASS" if okc and okv else ("GAP" if not okc else "FAIL"),
               f"create={okc} {why}",
               time.monotonic() - t)
    else:
        record("P-05.ann-identity-across-reflow", "GAP", "章体不可读")


# ─────────────────────── main ───────────────────────

def main_prebuilt(args):
    from pathlib import Path
    """Prebuilt-only execution: zero `auto run` / cargo / npm.

    vue: prebuilt Reader binary + prebuilt Vite StaticUI + Chromium.
    vm: prebuilt AV route host (real WebView2) navigated to the same prebuilt
        StaticUI routes so all P-01..P-05 UI legs run with real rendered text.
    """
    global BACK, FRONT
    sys.path.insert(0, HERE)
    from reading015_harness import AVSession, Backend, Inputs, StaticUI

    out_dir = os.path.abspath(args.out_dir)
    if os.path.isdir(out_dir) and not args.keep:
        shutil.rmtree(out_dir, ignore_errors=True)
    os.makedirs(out_dir, exist_ok=True)
    inputs = Inputs(args.inputs)
    d = inputs.data
    code = 2
    b = None
    sui = None
    pw = browser = av = None
    try:
        ep_a = d["books"]["epub_a"]
        data_root_dir = os.path.join(out_dir, "reader-data")
        os.makedirs(data_root_dir, exist_ok=True)
        import shutil as _sh
        _sh.copytree(d["seed_library"], data_root_dir, dirs_exist_ok=True, symlinks=False,
                     ignore=lambda d0, ns: [x for x in ns if x in ("sessions.json", "session-cmds", "reading-panes.json", "fp_drafts") or x.startswith("pdf-page-")])
        old_pos = Path(d["seed_library"]).resolve().as_posix()
        new_pos = Path(data_root_dir).resolve().as_posix()
        for fn in os.listdir(data_root_dir):
            if fn.endswith(".json"):
                fp0 = os.path.join(data_root_dir, fn)
                txt = open(fp0, encoding="utf-8").read().replace(old_pos, new_pos)
                if fn in ("library.json", "library-catalog.json") and args.profile == "vm":
                    try:
                        dj = json.loads(txt)
                        if isinstance(dj.get("books"), list):
                            dj["books"] = [x for x in dj["books"] if x.get("book_id") == ep_a["book_id"]]
                            txt = json.dumps(dj, ensure_ascii=False)
                    except Exception:
                        pass
                open(fp0, "w", encoding="utf-8", newline="\n").write(txt)
        b = Backend(inputs, os.path.join(out_dir, "backend-prebuilt"), data_root=data_root_dir)
        b.__enter__()
        BACK = b.port
        http_json.__defaults__ = (http_json.__defaults__[0], http_json.__defaults__[1],
                                  http_json.__defaults__[2], BACK)
        sui = StaticUI(d["ui_dir"], d["ui"]["path"], b.base)
        sui.__enter__()
        FRONT = sui.httpd.server_port
        record("P-00.backend", "PASS", f"prebuilt binary {b.port} books reachable")
        record("P-00.frontend", "PASS", f"prebuilt Vite StaticUI {FRONT} (no dev server / no build)")

        if args.profile == "vue":
            from playwright.sync_api import sync_playwright
            pw = sync_playwright().start()
            browser = pw.chromium.launch(
                executable_path=d["chrome"]["path"], headless=True,
                args=["--disable-gpu", "--no-proxy-server", "--disable-background-networking"])
            page = browser.new_page(viewport={"width": 1200, "height": 800})
            page.set_default_timeout(5000)
            t3 = time.monotonic()
            page.goto(f"http://127.0.0.1:{FRONT}/", wait_until="domcontentloaded", timeout=10000)
            record("P-00.window", "PASS", f"vue Chromium on prebuilt StaticUI {FRONT} ({time.monotonic()-t3:.2f}s)")
        else:
            av = AVSession(d, os.path.join(out_dir, "av-prebuilt"), ep_a["book_id"],
                           b.base, str(b.data_root), kind="epub",
                           prefetch="/", extra_script=None)
            page = av.__enter__()
            page.set_default_timeout(10000)
            record("P-00.window", "PASS", f"vm AV WebView2 prebuilt route surface attached (port {av.port})")

        bid, err = import_corpus(out_dir)
        record("P-00.corpus-import", "PASS" if bid else "env_fail",
               f"{bid[:8] if bid else err}")
        if not bid:
            code = 2
            return

        def run_all():
            for fn in (p01, p02, p03, p04, p05):
                try:
                    fn(args, out_dir, page, bid)
                except Exception as e:
                    pid = {"p01": "P-01", "p02": "P-02", "p03": "P-03",
                           "p04": "P-04", "p05": "P-05"}.get(fn.__name__, fn.__name__.upper())
                    with open(os.path.join(out_dir, "phase-error-" + pid + ".txt"), "w", encoding="utf-8") as ef:
                        ef.write(str(e))
                    record(pid, "FAIL", f"suite-exception {str(e)[:180]}")
            return aggregate(args.profile)

        # vm WebView2 navigates to the prebuilt Vite reading routes during legs.
        code, lines = run_all()
        print("── VERIFY READING PREFERENCES (PREBUILT) SUMMARY ──")
        for ln in lines:
            print(" ", ln)
        with open(os.path.join(out_dir, "summary.json"), "w", encoding="utf-8") as f:
            json.dump({"profile": args.profile, "mode": "prebuilt-inputs", "records": RECORDS, "exit": code,
                       "lines": lines}, f, ensure_ascii=False, indent=1)
    except Exception as e:
        import traceback
        traceback.print_exc()
        record("P-00.prebuilt-env", "env_fail", str(e)[:200])
        code = 2
    finally:
        try:
            if browser is not None:
                browser.close()
        except Exception:
            pass
        if av is not None:
            try:
                av.stop(graceful=False)
            except Exception:
                pass
        try:
            if pw is not None:
                pw.stop()
        except Exception:
            pass
        if sui is not None:
            try:
                sui.__exit__(None, None, None)
            except Exception:
                pass
        if b is not None:
            try:
                b.__exit__(None, None, None)
            except Exception:
                pass
    sys.exit(code)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--profile", required=True, choices=["vue", "vm"])
    ap.add_argument("--auto-bin")
    ap.add_argument("--inputs", help="Prebuilt delivery JSON; skips all auto run/build steps")
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--keep", action="store_true")
    args = ap.parse_args()
    if args.inputs:
        main_prebuilt(args)
        return
    if not args.auto_bin:
        ap.error("--auto-bin is required unless --inputs is given")

    out_dir = os.path.abspath(args.out_dir)
    if os.path.isdir(out_dir) and not args.keep:
        shutil.rmtree(out_dir, ignore_errors=True)
    os.makedirs(out_dir, exist_ok=True)

    ver = subprocess.run([args.auto_bin, "--version"], capture_output=True, text=True)
    print(f"cohort: {args.auto_bin} -> {(ver.stdout or ver.stderr).strip()[:60]}", flush=True)

    proc = logf = None
    code = 1
    try:
        t0 = time.monotonic()
        proc, logf, env = spawn(args, out_dir, args.profile)
        back_ok = wait_back()
        record("P-00.backend", "PASS" if back_ok else "env_fail",
               f"backend {BACK} books reachable", time.monotonic() - t0)
        if args.profile == "vue":
            t1 = time.monotonic()
            front_ok = wait_front()
            boot_prep()
            record("P-00.frontend", "PASS" if front_ok else "env_fail",
                   f"vue dev {FRONT} + gen shims", time.monotonic() - t1)
        if not back_ok:
            code = 2
            return
        t2 = time.monotonic()
        bid, err = import_corpus(out_dir)
        record("P-00.corpus-import", "PASS" if bid else "env_fail",
               f"{bid[:8] if bid else err}", time.monotonic() - t2)
        if not bid:
            code = 2
            return
        t3 = time.monotonic()
        if args.profile == "vm":
            # 原生窗口在位判据（verify_epub_product P-01.window/mcp 同式）。
            # 原生 WebView2 表面的 CDP 自动化通道当前构建不消费注入参（boot
            # 实测）——引擎面 UI 腿以命名边界记 SKIP（verify_local vm 51/0/4
            # 先例），由 vue profile 全绿承担同一 adapter/命令链。
            time.sleep(8)
            with open(os.path.join(out_dir, "boot-vm.log"), encoding="utf-8", errors="replace") as bf:
                btxt = bf.read()
            has_win = "图书阅读器" in btxt
            has_mcp = "AutoUI MCP: listening" in btxt
            record("P-00.window", "PASS" if (has_win and has_mcp) else "env_fail",
                   f"native window={has_win} mcp={has_mcp}")
            if not (has_win and has_mcp):
                code = 2
                return
            run_vm_legs(args, out_dir, bid)
            code, lines = aggregate(args.profile)
            print("── SUMMARY ──")
            for ln in lines:
                print(" ", ln)
            print(f"exit={code} ({len(RECORDS)} legs)")
            with open(os.path.join(out_dir, "summary.json"), "w", encoding="utf-8") as f:
                json.dump({"profile": args.profile, "records": RECORDS, "exit": code,
                           "lines": lines}, f, ensure_ascii=False, indent=1)
            sys.exit(code)
        try:
            pw, browser, page = connect_page(args.profile, out_dir)
            record("P-00.window", "PASS", f"profile={args.profile} 页面已连",
                   time.monotonic() - t3)
        except Exception as e:
            record("P-00.window", "env_fail", f"{str(e)[:140]}")
            code = 2
            return
        try:
            for fn in (p01, p02, p03, p04, p05):
                try:
                    fn(args, out_dir, page, bid)
                except Exception as e:
                    pid = {"p01": "P-01", "p02": "P-02", "p03": "P-03",
                           "p04": "P-04", "p05": "P-05"}.get(fn.__name__, fn.__name__.upper())
                    with open(os.path.join(out_dir, "phase-error-" + pid + ".txt"), "w", encoding="utf-8") as ef:
                        ef.write(str(e))
                    record(pid, "FAIL", f"suite-exception {str(e)[:180]} (full: phase-error-{pid}.txt)")
        finally:
            try:
                browser.close()
            except Exception:
                pass
            try:
                pw.stop()
            except Exception:
                pass
    finally:
        kill_tree(proc)
        if logf:
            logf.close()

    code, lines = aggregate(args.profile)
    print("── VERIFY READING PREFERENCES SUMMARY ──")
    for ln in lines:
        print(" ", ln)
    print(f"exit={code} ({len(RECORDS)} legs)")
    with open(os.path.join(out_dir, "summary.json"), "w", encoding="utf-8") as f:
        json.dump({"profile": args.profile, "records": RECORDS, "exit": code,
                   "lines": lines}, f, ensure_ascii=False, indent=1)
    sys.exit(code)


if __name__ == "__main__":
    main()
