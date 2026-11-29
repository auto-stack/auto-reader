#!/usr/bin/env python3
"""READER-011 T-05 永久门：精确标注 / 笔记本 / 本地互操作（N-01～N-05）。

用法：
  python tests/product/verify_notebook_interop.py --profile vue|vm --auto-bin <auto.exe>
         --out-dir <隔离目录> [--only N-01,...] [--keep]

纪律（计划 §6）：
  - 真实输入 → 产品动作 → 独立 API/文件/引擎 DOM 读回；不预写数据、不以 JS 设
    Range 冒充选区（选区一律真实鼠标拖选）。
  - 必需 case 缺失/零选择/GAP/not_run/环境失败均非零；全体真实 PASS 才 0。
  - 每个 case 的断言段 ≤10s；挂载/提案回传等待计 setup，单列。
  - 破坏性变异只进隔离数据目录，证明红→还原绿。
"""
import argparse
import re
import hashlib
import io as _io
import json
import os
import shutil
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
# 本目录的兄弟模块（notebook_interop_api）须可导入——`python -I` 不把脚本
# 目录放进 sys.path（隔离执行下显式补齐，避免只在普通 python 下可跑）。
if HERE not in sys.path:
    sys.path.insert(0, HERE)
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
PARENT = os.path.dirname(ROOT)
def _main_root():
    """主检出根：从仓库根上溯到名为 autostack 的目录；找不到则取组目录的上两级。"""
    d = ROOT
    while d and d != os.path.dirname(d):
        if os.path.basename(d) == "autostack":
            return d
        d = os.path.dirname(d)
    return os.path.dirname(PARENT)


MAIN = _main_root()
BACK = 17881
FRONT = 17882
CDP = int(os.environ.get("AUTO_CDP_PORT", "9347"))
# NOTES-008 前置（N-02/N-05）：兄弟树只读运行 + 服务侧策略文件。policy 每次
# 请求重读，故先起服务（空 scope）再按真实 book_id 回填（Reader 导入后才有 id）。
NOTES_ROOT = os.path.join(PARENT, "auto-notes")
NOTES_PORT = 17883
NOTES_CRED = hashlib.sha256(b"reader-011-n02-cred").hexdigest()
NOTES_EXTRA = {}
NOTES_PROC = [None]
# 当前 profile（vm 轨经 CDP 驱动原生 WebView2；界面腿与 vue 轨同一套函数，
# case 名按 profile 落账：N-xx.vue-* / N-xx.vm-*）。
PROFILE = {"name": "vue"}
NOTES_OPS = ["capture", "read", "list_by_book", "update", "receipt",
             "tags", "search", "import", "delete", "restore"]

# Readest v0.12.16 五预设色（services/constants.ts:304-310）
PRESET = {"red": "#f87171", "yellow": "#facc15", "green": "#4ade80", "blue": "#60a5fa", "violet": "#a78bfa"}
STYLE_BTN = {"highlight": "高亮底色", "underline": "下划线", "squiggly": "波浪线"}
COLOR_BTN = {"red": "红", "yellow": "黄", "green": "绿", "blue": "蓝", "violet": "紫"}

REQUIRED = {
    "N-01": {"vm": True, "vue": True, "task": "T-02", "ac": "AC-02/03",
             "desc": "范围样式与身份：三式五色/自定义色真实 overlay、相交、跨段、重排、重启、删后不复活；坏样式红→还原绿"},
    "N-02": {"vm": True, "vue": True, "task": "T-03", "ac": "AC-04",
             "desc": "笔记保存与回链：自动保存、切书/迟到写/写失败、revision 冲突、来源删除"},
    "N-03": {"vm": True, "vue": True, "task": "T-04", "ac": "AC-05",
             "desc": "检索与筛选：大小写/整词/章域/同句多处/分页；跨书"},
    "N-04": {"vm": True, "vue": True, "task": "T-04", "ac": "AC-02/05/06",
             "desc": "导出回导及拒绝：三格式导出、合法 JSON 回导、重复/冲突/错书/伪 CFI/截断文件"},
    "N-05": {"vm": True, "vue": True, "task": "T-03/T-04", "ac": "AC-02/04/05/06",
             "desc": "新共享/旧本地/纯书签分域；Notes 主 UI 修改→Reader 重读与样式回访"},
}

RECORDS = []
SETUPS = []


def record(case, outcome, detail="", secs=None):
    if PROFILE["name"] == "vm" and ".vue-" in case:
        case = case.replace(".vue-", ".vm-")
    t = f" [{secs:.1f}s]" if secs is not None else ""
    RECORDS.append({"case": case, "outcome": outcome, "detail": str(detail)[:400],
                    "secs": round(secs, 2) if secs is not None else None})
    print(f"{outcome:8s} {case}{t}" + (f" :: {str(detail)[:220]}" if detail else ""), flush=True)


def setup(tag, secs):
    SETUPS.append({"tag": tag, "secs": round(secs, 2)})


def parent_of(case):
    return case.split(".")[0]


def aggregate(only):
    """父 case 取最差腿；exit 0 仅当全部声明父 case PASS。"""
    rank = {"PASS": 0, "SKIP": 1, "GAP": 2, "env_fail": 2, "not_run": 3, "FAIL": 4}
    worst = {}
    for r in RECORDS:
        p = parent_of(r["case"])
        if p not in worst or rank[r["outcome"]] > rank[worst[p]]:
            worst[p] = r["outcome"]
    exit_code = 0
    for p in REQUIRED:
        o = worst.get(p, "not_run")
        print(f"  {p}: {o}")
        # SKIP 仅为具名边界（须带理由，同 010 门 vm 轨先例）；GAP/not_run/env_fail/FAIL 非零。
        if o not in ("PASS", "SKIP") and (not only or p in only):
            exit_code = max(exit_code, {"FAIL": 1, "GAP": 2, "env_fail": 2}.get(o, 3))
    return exit_code


# ───────── 环境与进程 ─────────

def run_env(out_dir):
    """隔离数据目录 + VM 步进预算 + 依赖根。

    解析序同 010 门 run_env：组内兄弟树优先；缺失时 ui 优先主检出（auto-ui-tool
    需已构建），其余回主检出。"""
    env = dict(os.environ,
               AUTO_READER_DATA=os.path.join(out_dir, "reader-data"),
               AUTO_HTTP_STEP_BUDGET="1000000000",
               AUTO_HTTP_REQUEST_TIMEOUT_MS="300000")
    env.update(NOTES_EXTRA)
    for n in ("man", "down", "lang", "ui", "web"):
        sibling = os.path.join(PARENT, f"auto-{n}")
        main_cand = os.path.join(MAIN, f"auto-{n}")
        if os.path.isdir(main_cand) and (n == "ui" or not os.path.isdir(sibling)):
            cand = main_cand
        else:
            cand = sibling
        env[f"AUTO_{n.upper()}_ROOT"] = cand
    return env


def boot_prep():
    """dev 树 FileDialog shim（READER-010/013 先例；codegen 缺口 owner 在案）。"""
    comp = os.path.join(ROOT, "gen", "front", "vue", "src", "components")
    fd = os.path.join(comp, "FileDialog.vue")
    if not os.path.exists(fd):
        os.makedirs(comp, exist_ok=True)
        with open(fd, "w", encoding="utf-8", newline="") as f:
            f.write('<template>\n  <span v-if="false" data-filedialog-shim="1"></span>\n</template>\n'
                    '<script setup>\ndefineProps({ open: Boolean, title: String, selectionMode: String, filters: Array })\n'
                    "const emit = defineEmits(['accepted', 'cancelled', 'error'])\n</script>\n")


def spawn(args, out_dir, profile, tag, attempts=3):
    """启动正式产品（vm 分离窗口 / vue 前端+后端）。后端与前端均就绪才返回。

    启动期工具宿主断流（run_ui/build_ui: tool host closed the control stream）
    是在案的机器相位抖动——进程早退时有界重试，不放宽任何断言。"""
    last = None
    for attempt in range(attempts):
        proc = _spawn_once(args, out_dir, profile, tag, attempt)
        last = proc
        if proc is not None:
            return proc
        time.sleep(5)
    return last


def _spawn_once(args, out_dir, profile, tag, attempt):
    env = run_env(out_dir)
    logf = open(os.path.join(out_dir, f"boot-{profile}-{tag}-{attempt}.log"), "w", encoding="utf-8", errors="replace")
    if profile == "vm":
        env["AUTO_VM_WINDOW"] = "1200x800"
        env["AUTO_CDP_PORT"] = str(CDP)
        env["WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS"] = f"--remote-debugging-port={CDP}"
        with socket.socket() as _s:
            _s.bind(("127.0.0.1", 0))
            front = _s.getsockname()[1]
        cmd = [args.auto_bin, "run", "-r", "vm", "--server", "vm", "-B", str(BACK), "-F", str(front)]
    else:
        cmd = [args.auto_bin, "run", "--server=vm", "-B", str(BACK), "-F", str(FRONT)]
    proc = subprocess.Popen(cmd, cwd=ROOT, env=env, stdout=logf, stderr=subprocess.STDOUT)
    t0 = time.monotonic()
    shimmed = False
    while time.monotonic() - t0 < 420:
        if proc.poll() is not None:
            print(f"  [boot {tag}#{attempt}] exited rc={proc.returncode} after {time.monotonic() - t0:.0f}s", flush=True)
            return None
        if not shimmed and os.path.isdir(os.path.join(ROOT, "gen", "front", "vue", "src", "pages")):
            time.sleep(3)
            boot_prep()
            shimmed = True
        back_up = http_json("/api/library/books") is not None
        front_up = True
        if profile == "vue" and back_up:
            try:
                urllib.request.urlopen(f"http://127.0.0.1:{FRONT}/", timeout=3)
            except Exception:
                front_up = False
        if back_up and front_up:
            setup("boot-" + tag, time.monotonic() - t0)
            return proc
        time.sleep(3)
    return proc


def kill_tree(proc):
    if proc and proc.poll() is None:
        subprocess.run(["taskkill", "/PID", str(proc.pid), "/T", "/F"], capture_output=True)
        try:
            proc.wait(timeout=20)
        except Exception:
            pass
    for _ in range(30):
        with socket.socket() as s:
            if s.connect_ex(("127.0.0.1", BACK)) != 0 and s.connect_ex(("127.0.0.1", FRONT)) != 0:
                return
        time.sleep(1)


def http_json(path, data=None):
    url = f"http://127.0.0.1:{BACK}{path}"
    if data is None:
        req = urllib.request.Request(url)
    else:
        req = urllib.request.Request(url, data=json.dumps(data).encode(), method="POST")
        req.add_header("Content-Type", "application/json")
    out = None
    for _ in range(50):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                out = json.load(r)
            break
        except urllib.error.HTTPError:
            return None
        except Exception:
            time.sleep(0.4)
    for _ in range(2):
        if isinstance(out, str):
            try:
                out = json.loads(out)
            except Exception:
                break
    return out


def sha256_file(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


# ───────── 引擎 overlay 读回 ─────────

DEEP_GROUPS = """() => {
  const roots = [document]
  const walk = r => { for (const el of r.querySelectorAll('*')) { if (el.shadowRoot) { roots.push(el.shadowRoot); walk(el.shadowRoot) } } }
  walk(document)
  const out = []
  for (const r of roots) for (const g of r.querySelectorAll('svg g')) {
    const fill = g.getAttribute('fill') || '', stroke = g.getAttribute('stroke') || ''
    if ((fill === 'none' && !stroke) || (!fill && !stroke)) continue
    const k = g.firstElementChild
    out.push({fill, stroke, kids: g.children.length, kid: k ? k.tagName : '',
              geom: k ? [k.getAttribute('x'), k.getAttribute('y'), k.getAttribute('width'), k.getAttribute('height'), (k.getAttribute('d') || '').slice(0, 48)].join(',') : ''})
  }
  return out
}"""


def groups(page):
    try:
        return page.evaluate(DEEP_GROUPS)
    except Exception:
        return []


def count_groups(gs, kind, color):
    """三式签名：underline = g[fill=色]>rect；highlight = g[fill=色]（半透明块）；
    squiggly = g[fill=none,stroke=色]>path。"""
    n = 0
    for g in gs:
        if kind == "underline" and g["fill"] == color and g["stroke"] == "" and g["kid"] == "rect":
            n += 1
        elif kind == "squiggly" and g["stroke"] == color and g["kid"] == "path":
            n += 1
        elif kind == "highlight" and g["fill"] == color and g["stroke"] == "" and g["kids"] >= 1:
            n += 1
    return n


def pixel_hits(png_bytes, rgb, tol=6):
    """截图内精确色像素数（下划线/波浪线为实色；高亮为 30% 混合色，调用方给混合值）。"""
    from PIL import Image
    im = Image.open(_io.BytesIO(png_bytes)).convert("RGB")
    w, h = im.size
    px = im.load()
    tr, tg, tb = rgb
    n = 0
    for y in range(h):
        for x in range(w):
            p = px[x, y]
            if abs(p[0] - tr) <= tol and abs(p[1] - tg) <= tol and abs(p[2] - tb) <= tol:
                n += 1
    return n


def font_pref(page):
    """引擎已应用的排版偏好（adapter applyPrefs 写入 __reader.appliedPrefs）。"""
    try:
        return page.evaluate("() => JSON.stringify(window.__reader.appliedPrefs || null)")
    except Exception:
        return None


def hex_rgb(h):
    return int(h[1:3], 16), int(h[3:5], 16), int(h[5:7], 16)


# ───────── 页面驱动 ─────────

def stepper(page, label, delta):
    """排版抽屉步进器（010 门同式通道）：行内 label 唯一，按前缀定位行内＋/−。"""
    glyph = "＋" if delta > 0 else "−"
    for _ in range(abs(delta)):
        ok = page.evaluate("""(args) => {
            const [label, glyph] = args;
            for (const b of document.querySelectorAll('button')) {
                if ((b.textContent || '').trim() !== glyph) continue;
                const row = b.parentElement;
                if (!row) continue;
                for (const c of row.children) {
                    if ((c.textContent || '').trim().startsWith(label + ' ')) { b.click(); return true; }
                }
            }
            return false;
        }""", [label, glyph])
        if not ok:
            raise RuntimeError(f"stepper-row-not-found [{label} {glyph}]")
        time.sleep(0.6)


class UI:
    def __init__(self, page, bid, data_dir):
        self.page, self.bid, self.data_dir = page, bid, data_dir

    def open_book(self):
        """010 门 goto_book 同式：about:blank 中转直载书路由；15s 未挂载整页重载。"""
        t0 = time.monotonic()
        page = self.page
        try:
            page.goto("about:blank", wait_until="domcontentloaded", timeout=30000)
        except Exception:
            pass
        page.goto(f"http://127.0.0.1:{FRONT}/#/book/{self.bid}/chapter/1", wait_until="domcontentloaded", timeout=60000)
        reloaded = False
        while time.monotonic() - t0 < 200:
            if self.mounted():
                setup("open-book", time.monotonic() - t0)
                return True
            if not reloaded and time.monotonic() - t0 > 15:
                reloaded = True
                try:
                    page.reload(wait_until="domcontentloaded", timeout=60000)
                except Exception:
                    pass
            time.sleep(0.5)
        return False

    def mounted(self):
        try:
            return self.page.evaluate("() => !!(window.__reader && window.__reader.view) && !!document.getElementById('epub-engine-host')")
        except Exception:
            return False

    def frame_offset(self, frame):
        """frame → 顶层页面坐标偏移（沿 frameElement 链累加）。"""
        off = [0.0, 0.0]
        f = frame
        while f is not None and f.parent_frame is not None:
            r = f.evaluate("() => { const r = window.frameElement.getBoundingClientRect(); return [r.left, r.top] }")
            off[0] += r[0]
            off[1] += r[1]
            f = f.parent_frame
        return off

    def engine_frame(self):
        """可见正文 frame：分栏并排装载相邻章节（contents [0,1,2]），只取落在
        顶层视口内、含长段落的那个——屏外分栏不可拖选。"""
        vw = self.page.viewport_size["width"]
        vh = self.page.viewport_size["height"]
        for f in self.page.frames:
            if f == self.page.main_frame or f.parent_frame is None:
                continue
            try:
                if not f.evaluate("() => [...document.querySelectorAll('p')].filter(p => p.textContent.trim().length > 30).length >= 3"):
                    continue
                off = self.frame_offset(f)
                if 0 <= off[0] < vw - 200 and 0 <= off[1] < vh - 200:
                    return f
            except Exception:
                continue
        return None

    def select(self, p_i, a, p_j, b):
        """真实鼠标拖选：可见段落 p_i 的第 a 字 → 段落 p_j 的第 b 字（p_j ≥ p_i）。返回选中文本。"""
        # 正文 frame 就绪（section 装载）——setup 等待
        t_ready = time.monotonic()
        ef = self.engine_frame()
        while ef is None and time.monotonic() - t_ready < 60:
            time.sleep(0.5)
            ef = self.engine_frame()
        if ef is None:
            info = []
            for f in self.page.frames:
                try:
                    info.append((f.url[:24], len(f.evaluate("() => [...document.querySelectorAll('p')].filter(p => p.textContent.trim().length > 30)")),
                                 [round(v) for v in self.frame_offset(f)]))
                except Exception as e:
                    info.append((f.url[:24], "ERR " + str(e)[:60]))
            self.diag = f"no engine frame; frames={len(self.page.frames)} {info}"
            return None
        t0 = time.monotonic()
        rect = ef.evaluate("""([i, a, j, b]) => {
          const ps = [...document.querySelectorAll('p')].filter(p => p.textContent.trim().length > 30)
          const tn = p => [...p.childNodes].find(n => n.nodeType === 3 && n.textContent.trim().length > 10)
          const r1 = document.createRange(), r2 = document.createRange()
          const t1 = tn(ps[i]), t2 = tn(ps[j])
          r1.setStart(t1, a); r1.setEnd(t1, a + 1)
          r2.setStart(t2, b - 1); r2.setEnd(t2, b)
          const b1 = r1.getBoundingClientRect(), b2 = r2.getBoundingClientRect()
          return {x1: b1.left, y1: b1.top + b1.height / 2, x2: b2.right, y2: b2.top + b2.height / 2,
                  want: (i === j ? t1.data.slice(a, b) : 'CROSS:' + t1.data.slice(a) + '…' + t2.data.slice(0, b))}
        }""", [p_i, a, p_j, b])
        off = self.frame_offset(ef)
        x1, y1 = rect["x1"] + off[0], rect["y1"] + off[1]
        x2, y2 = rect["x2"] + off[0], rect["y2"] + off[1]
        self.page.mouse.move(x1, y1)
        self.page.mouse.down()
        self.page.mouse.move(x2, y2, steps=16)
        self.page.mouse.up()
        got = ef.evaluate("() => window.getSelection().toString()")
        setup("mouse-select", time.monotonic() - t0)
        self.diag = f"want={rect['want']!r} got={got!r} drag=({x1:.0f},{y1:.0f})->({x2:.0f},{y2:.0f}) off={off}"
        return got or None

    def frame_with(self, needle, timeout=60):
        """含 needle 文本的可见正文 frame（结构丰富语料的章未必有 3 个长段落）。"""
        t0 = time.monotonic()
        while time.monotonic() - t0 < timeout:
            for f in self.page.frames:
                if f == self.page.main_frame or f.parent_frame is None:
                    continue
                try:
                    if f.evaluate("(s) => !!(document.body && document.body.innerText && document.body.innerText.includes(s))", needle):
                        off = self.frame_offset(f)
                        vw = self.page.viewport_size["width"]
                        vh = self.page.viewport_size["height"]
                        if -400 <= off[0] < vw - 100 and -400 <= off[1] < vh - 60:
                            return f
                except Exception:
                    continue
            time.sleep(0.5)
        return None

    def goto_chapter(self, bid, chapter, needle):
        """把引擎移到第 chapter 章（与页面目录点击同一条命令：/api/reader/command goto），
        等到含 needle 的正文 frame 落在视口内（夹具 setup）。直载章路由只改地址、不移引擎。
        注：短章并排渲染时 goto 不滚动已在视口边缘的章——语料须把样本放在首屏两列内。"""
        page = self.page
        t0 = time.monotonic()
        if self.frame_with(needle, timeout=1) is None:
            sid = ""
            try:
                with open(os.path.join(self.data_dir, "sessions.json"), encoding="utf-8") as f:
                    sid = json.load(f)["sessions"][-1]["session_id"]
            except Exception:
                sid = ""
            if sid:
                http_json("/api/reader/command", {"session_id": sid, "op": "goto", "index": chapter - 1,
                                                  "font_size": "", "layout": "", "theme": "", "flow_mode": ""})
            page.wait_for_timeout(1500)
            while self.frame_with(needle, timeout=1) is None and time.monotonic() - t0 < 60:
                time.sleep(0.3)
        setup("goto-chapter", time.monotonic() - t0)
        self._last_frame = self.frame_with(needle, timeout=2)
        return self._last_frame

    def select_text(self, selector, elem_idx, node_idx, needle, variant=0):
        """真实鼠标拖选：`selector` 第 elem_idx 个元素的第 node_idx 个子节点里 `needle`
        这一段（UTF-16 偏移由节点文本现算）。返回选中文本。目标元素在哪个可见正文 frame
        里就在哪里选（同一文本可能出现在并排的多章里——按元素定位，不按文本猜 frame）。"""
        page = self.page
        t_ready = time.monotonic()
        rect = None
        ef = None
        while ef is None and time.monotonic() - t_ready < 60:
            vw = page.viewport_size["width"]
            vh = page.viewport_size["height"]
            for f in page.frames:
                if f == page.main_frame or f.parent_frame is None:
                    continue
                try:
                    off = self.frame_offset(f)
                    if not (-400 <= off[0] < vw - 100 and -400 <= off[1] < vh - 60):
                        continue
                    r = f.evaluate("""([sel, ei, ni, needle]) => {
                      const el = [...document.querySelectorAll(sel)][ei]
                      if (!el) return null
                      const tn = el.childNodes[ni]
                      if (!tn || typeof tn.data !== 'string') return null
                      const a = tn.data.indexOf(needle)
                      if (a < 0) return null
                      const b = a + needle.length
                      const r1 = document.createRange(), r2 = document.createRange()
                      r1.setStart(tn, a); r1.setEnd(tn, a + 1)
                      r2.setStart(tn, b - 1); r2.setEnd(tn, b)
                      const b1 = r1.getBoundingClientRect(), b2 = r2.getBoundingClientRect()
                      return {x1: b1.left, y1: b1.top + b1.height / 2, x2: b2.right, y2: b2.top + b2.height / 2,
                              want: tn.data.slice(a, b), a, b, nodes: el.childNodes.length}
                    }""", [selector, elem_idx, node_idx, needle])
                    if r:
                        rect = r
                        ef = f
                        off_used = off
                        break
                except Exception:
                    continue
            if ef is None:
                time.sleep(0.3)
        if ef is None:
            self.diag = "target element not found in any visible engine frame"
            return None
        t0 = time.monotonic()
        off = off_used
        x1, y1 = rect["x1"] + off[0], rect["y1"] + off[1]
        x2, y2 = rect["x2"] + off[0], rect["y2"] + off[1]
        if variant == 1:       # 终点向右多探 3px（末字右缘取整到半像素时拖选可能少一字）
            x2 = x2 + 3
        if variant == 2:       # 反向拖选（终点 → 起点）
            x1, y1, x2, y2 = x2, y2, x1, y1
        page.mouse.move(x1, y1)
        page.mouse.down()
        page.mouse.move(x2, y2, steps=16)
        page.mouse.up()
        got = ef.evaluate("() => window.getSelection().toString()")
        setup("mouse-select", time.monotonic() - t0)
        self.diag = f"want={rect['want']!r} got={got!r} nodes={rect['nodes']}"
        return got or None

    def wait_proposal(self, expect):
        """选区提案回传（引擎→/api/reader/locator；全书出现序计算，实测数秒）。"""
        t0 = time.monotonic()
        path = os.path.join(self.data_dir, "sessions.json")
        while time.monotonic() - t0 < 60:
            try:
                with open(path, encoding="utf-8") as f:
                    sid = json.load(f)["sessions"][-1]["session_id"]
                w = http_json("/api/reader/locator?session_id=" + sid)
                if w and w.get("found") and expect and expect in json.dumps(w, ensure_ascii=False):
                    setup("locator-proposal", time.monotonic() - t0)
                    return True
            except Exception:
                pass
            time.sleep(0.5)
        return False

    def annotate(self, style, color, comment=""):
        """对话框：三式 + 预设/自定义色 + 保存；返回最新落盘记录。"""
        page = self.page
        page.get_by_role("button", name="批注所选", exact=True).click()
        try:
            page.wait_for_selector("text=批注所选（引擎选区）", timeout=10000)
        except Exception:
            # 页面偶发重复挂载会产生第二个引擎会话（主干既有路由行为），选区提案
            # 落在另一会话时对话框不开——调用方可有界重选，不放宽断言。
            raise RuntimeError("annotate-dialog-not-opened")
        # 对话框内的样式/颜色按钮（排除引擎选区浮条上的同名按钮）。
        page.locator("button:not([data-sb-style]):not([data-sb-color])", has_text=re.compile("^" + re.escape(STYLE_BTN[style]) + "$")).first.click()
        if color in PRESET:
            page.locator("button:not([data-sb-style]):not([data-sb-color])", has_text=re.compile("^" + re.escape(COLOR_BTN[color]) + "$")).first.click()
        else:
            page.get_by_placeholder("自定义 #rrggbb").fill(color)
        if comment:
            page.get_by_placeholder("写点什么（可空）").fill(comment)
        page.locator("button:not([data-sb-style])", has_text=re.compile("^保存注释$")).first.click()
        page.wait_for_selector("text=已保存", timeout=20000)
        return self.records()[-1]

    def records(self):
        return http_json("/api/library/annotations?book_id=" + self.bid)["annotations"]

    def wait_groups(self, pred, timeout=10.0):
        """断言段：≤timeout 内谓词成立。返回 (groups, 用时, 成立)。"""
        t0 = time.monotonic()
        gs = []
        ok = False
        while True:
            gs = groups(self.page)
            ok = pred(gs)
            if ok or time.monotonic() - t0 >= timeout:
                break
            time.sleep(0.5)
        return gs, time.monotonic() - t0, ok

    def reload(self):
        """整页重载并等待引擎挂载（F5 等价；setup）。"""
        t0 = time.monotonic()
        try:
            self.page.reload(wait_until="domcontentloaded", timeout=60000)
        except Exception:
            pass
        while time.monotonic() - t0 < 200:
            if self.mounted():
                break
            time.sleep(0.5)
        return self.mounted()

    def registry_size(self):
        try:
            return self.page.evaluate("() => window.__reader.fpHighlights.size")
        except Exception:
            return -1


def n01_vue(args, out_dir, proc_ref, connect):
    """N-01（vue 轨）：三式 overlay 全链——真实鼠标拖选 → 对话框样式 → 保存 →
    引擎 shadow DOM 组签名 + 像素 → 相交 → 跨段 → 重排 → 冷重启 → 删除不复活 →
    坏样式红→还原绿。"""
    data_dir = os.path.join(out_dir, "reader-data")
    corpus = os.path.join(out_dir, "corpus")
    subprocess.run([sys.executable, os.path.join(HERE, "gen_product_corpus.py"), "--out-dir", corpus],
                   check=True, capture_output=True, timeout=300)
    r = http_json("/api/library/import", {"path": os.path.join(corpus, "product-alpha.epub"), "author": "", "force": False})
    if not r or r.get("code") not in ("ok", "duplicate"):
        record("N-01.vue-create", "env_fail", f"import {r}")
        return
    bid = r.get("book_id") or r.get("existing_id")
    ann_file = os.path.join(data_dir, "annotations", bid + ".json")
    page = connect()
    ui = UI(page, bid, data_dir)
    if not ui.open_book():
        record("N-01.vue-create", "env_fail", "engine not mounted")
        return
    page.wait_for_timeout(2000)
    host_box = page.evaluate("() => { const r = document.getElementById('epub-engine-host').getBoundingClientRect(); return {x: r.left, y: r.top, width: r.width, height: r.height} }")

    def shot(name):
        png = page.screenshot(clip=host_box)
        with open(os.path.join(out_dir, f"n01-{name}.png"), "wb") as f:
            f.write(png)
        return png

    # ── N-01.vue-create：三式各一（下划线/蓝、高亮/黄、波浪线/自定义色）
    plan = [(0, 2, 0, 9, "underline", "blue", "ul-blue"), (1, 2, 1, 9, "highlight", "yellow", "hl-yellow"),
            (3, 2, 3, 9, "squiggly", "#abcdef", "sq-custom")]
    made = []
    t_assert = 0.0
    for p_i, a, p_j, b, style, color, tag in plan:
        rec = None
        for attempt in range(3):
            sel = ui.select(p_i, a, p_j, b)
            if not sel or not ui.wait_proposal(sel):
                continue
            try:
                rec = ui.annotate(style, color, tag)
                break
            except RuntimeError as e:
                if str(e) != "annotate-dialog-not-opened":
                    raise
                setup("reselect-after-remount", 0.0)
        if not rec:
            record("N-01.vue-create", "FAIL", f"selection/proposal missing for {tag}: {sel!r} :: {getattr(ui, 'diag', '')}")
            return
        if not rec or rec.get("style") != {"kind": style, "color": color} or "locator" not in rec or rec.get("quote") != sel:
            record("N-01.vue-create", "FAIL", f"record mismatch for {tag}: {json.dumps(rec, ensure_ascii=False)[:300]} want quote {sel!r}")
            return
        made.append((tag, style, color, rec["annotation_id"]))
    t0 = time.monotonic()
    want = {c: sum(1 for m in made if m[2] == c) for c in ("blue", "yellow", "#abcdef")}

    def all_drawn(gs):
        return (count_groups(gs, "underline", PRESET["blue"]) >= 1
                and count_groups(gs, "highlight", PRESET["yellow"]) >= 1
                and count_groups(gs, "squiggly", "#abcdef") >= 1)
    gs, dt, ok = ui.wait_groups(all_drawn)
    png = shot("create")
    px_blue = pixel_hits(png, hex_rgb(PRESET["blue"]))
    px_squig = pixel_hits(png, hex_rgb("#abcdef"))
    px_yellow = pixel_hits(png, (253, 240, 185), tol=30)   # #facc15 @30% 叠白
    good = ok and px_blue >= 20 and px_squig >= 20 and px_yellow >= 150 and ui.registry_size() == 3
    record("N-01.vue-create", "PASS" if good else "FAIL",
           f"groups={len(gs)} px blue={px_blue} squig={px_squig} yellow={px_yellow} registry={ui.registry_size()} want={want}",
           time.monotonic() - t0)

    # ── N-01.vue-intersect：与蓝色下划线相交的红色下划线
    sel = ui.select(0, 4, 0, 8)
    if not sel or not ui.wait_proposal(sel):
        record("N-01.vue-intersect", "FAIL", f"selection/proposal missing: {sel!r}")
        return
    rec = ui.annotate("underline", "red", "ul-red-overlap")
    t0 = time.monotonic()
    gs, dt, ok = ui.wait_groups(lambda g: count_groups(g, "underline", PRESET["red"]) >= 1
                                and count_groups(g, "underline", PRESET["blue"]) >= 1)
    shot("intersect")
    record("N-01.vue-intersect", "PASS" if ok and rec.get("quote") == sel else "FAIL",
           f"quote={rec.get('quote')!r} sel={sel!r} groups={len(gs)} red={count_groups(gs, 'underline', PRESET['red'])} blue={count_groups(gs, 'underline', PRESET['blue'])}",
           time.monotonic() - t0)

    # ── N-01.vue-crosspara：相邻两段之间的跨段拖选
    sel = ui.select(0, 12, 1, 6)
    if not sel or not ui.wait_proposal(sel[:6]):
        record("N-01.vue-crosspara", "FAIL", f"selection/proposal missing: {sel!r}")
        return
    rec = ui.annotate("squiggly", "green", "sq-cross")
    t0 = time.monotonic()
    gs, dt, ok = ui.wait_groups(lambda g: count_groups(g, "squiggly", PRESET["green"]) >= 1)
    shot("crosspara")
    record("N-01.vue-crosspara", "PASS" if ok and "\n" in rec.get("quote", "") and "locator" in rec else "FAIL",
           f"quote={rec.get('quote')!r} groups={len(gs)}", time.monotonic() - t0)

    total = len(made) + 2   # 三式 + 相交 + 跨段 = 5 组

    # ── N-01.vue-reflow：改字号重排后 overlay 重绘
    t0 = time.monotonic()
    page.get_by_text("Aa", exact=True).first.click()
    page.wait_for_timeout(800)
    pref_before = font_pref(page)
    geom_before = sorted(g["geom"] for g in groups(page))
    stepper(page, "字号", 2)   # 字号 +2 → 引擎重排（重排等待计 setup）
    t_pref = time.monotonic()
    while time.monotonic() - t_pref < 20 and font_pref(page) == pref_before:
        page.wait_for_timeout(250)
    setup("reflow-apply", time.monotonic() - t_pref)
    t0 = time.monotonic()
    gs, dt, ok = ui.wait_groups(lambda g: len(g) >= total)
    geom_after = sorted(g["geom"] for g in gs)
    moved = geom_after != geom_before
    shot("reflow")
    record("N-01.vue-reflow", "PASS" if ok and moved else "FAIL",
           f"groups={len(gs)} want>={total} pref_changed={font_pref(page) != pref_before} geometry_changed={moved}",
           time.monotonic() - t0)

    # ── N-01.vue-cold：杀进程重启后重放
    # 计时纪律（复审 F-10）：断言段 ≤10s；重启/挂载为夹具 setup 单列，但 detail 同时
    # 写明「含 setup 的入口到结束耗时」，让真实成本可见（不因记账口径被隐藏）。
    t_entry = time.monotonic()
    page.close()
    kill_tree(proc_ref[0])
    proc_ref[0] = spawn(args, out_dir, PROFILE["name"], "cold")
    page = connect()
    ui.page = page
    if not ui.open_book():
        record("N-01.vue-cold", "env_fail", "engine not mounted after restart")
        return
    t0 = time.monotonic()
    gs, dt, ok = ui.wait_groups(lambda g: len(g) >= total)
    png = shot("cold")
    px_blue = pixel_hits(png, hex_rgb(PRESET["blue"]))
    record("N-01.vue-cold", "PASS" if ok and px_blue >= 20 else "FAIL",
           f"groups={len(gs)} registry={ui.registry_size()} px blue={px_blue} total_incl_setup={time.monotonic() - t_entry:.1f}s",
           time.monotonic() - t0)

    # ── N-01.vue-delete：抽屉真实点击删除高亮 → overlay 消失
    t0 = time.monotonic()
    page.get_by_text("✎ 注释", exact=True).first.click()
    page.wait_for_timeout(800)
    card = page.locator("div.rounded-lg.border", has_text="hl-yellow")
    if card.count() == 0:
        record("N-01.vue-delete", "FAIL", "drawer card for hl-yellow not found")
        return
    card.first.get_by_role("button", name="删除", exact=True).click()
    page.wait_for_selector("text=已删除", timeout=10000)
    gs, dt, ok = ui.wait_groups(lambda g: count_groups(g, "highlight", PRESET["yellow"]) == 0 and len(g) == total - 1)
    left = ui.records()
    shot("delete")
    record("N-01.vue-delete", "PASS" if ok and len(left) == total - 1 and all(r["comment"] != "hl-yellow" for r in left) else "FAIL",
           f"groups={len(gs)} records={len(left)} yellow={count_groups(gs, 'highlight', PRESET['yellow'])}", time.monotonic() - t0)

    # ── N-01.vue-noresurrect：再冷重启，已删条目不复活
    t_entry = time.monotonic()
    page.close()
    kill_tree(proc_ref[0])
    proc_ref[0] = spawn(args, out_dir, PROFILE["name"], "nores")
    page = connect()
    ui.page = page
    if not ui.open_book():
        record("N-01.vue-noresurrect", "env_fail", "engine not mounted after restart")
        return
    t0 = time.monotonic()
    gs, dt, ok = ui.wait_groups(lambda g: len(g) == total - 1)
    record("N-01.vue-noresurrect", "PASS" if ok and count_groups(gs, "highlight", PRESET["yellow"]) == 0 else "FAIL",
           f"groups={len(gs)} want={total - 1} registry={ui.registry_size()} total_incl_setup={time.monotonic() - t_entry:.1f}s",
           time.monotonic() - t0)

    # ── N-01.vue-negcontrol：坏样式 → 具名拒绝不绘制 → 还原绿
    # 计时纪律：变异后的 API 读回为断言段；整页重载/挂载为 setup，单列。
    good = open(ann_file, "rb").read()
    bad = good.replace(b'"tags":', b'"style":{"kind":"blink","color":"red"},"tags":', 1)
    if bad == good:
        record("N-01.vue-negcontrol", "FAIL", "mutation did not change file")
        return
    with open(ann_file, "wb") as f:
        f.write(bad)
    h_bad = sha256_file(ann_file)
    t0 = time.monotonic()
    api = http_json("/api/library/annotations?book_id=" + bid)
    refused = bool(api) and api.get("ok") is False and "style kind invalid" in api.get("message", "")
    untouched = sha256_file(ann_file) == h_bad
    dt_refuse = time.monotonic() - t0
    t_reload = time.monotonic()
    ui.reload()
    setup("reload-bad", time.monotonic() - t_reload)
    t0 = time.monotonic()
    page.wait_for_timeout(4000)   # 命令轮询 1200ms ×3 的否定观察窗
    gs_bad = groups(page)
    reg_bad = ui.registry_size()
    dt_nodraw = time.monotonic() - t0
    with open(ann_file, "wb") as f:
        f.write(good)
    t0 = time.monotonic()
    api2 = http_json("/api/library/annotations?book_id=" + bid)
    restored_api = bool(api2) and api2.get("ok") is True and len(api2.get("annotations", [])) == total - 1
    dt_restore = time.monotonic() - t0
    t_reload = time.monotonic()
    ui.reload()
    setup("reload-restored", time.monotonic() - t_reload)
    t0 = time.monotonic()
    gs, dt, ok = ui.wait_groups(lambda g: len(g) == total - 1)
    shot("restored")
    dt_redraw = time.monotonic() - t0
    good_all = refused and untouched and not gs_bad and reg_bad == 0 and restored_api and ok
    record("N-01.vue-negcontrol", "PASS" if good_all else "FAIL",
           f"refused={refused} untouched={untouched} groups_bad={len(gs_bad)} registry_bad={reg_bad} "
           f"restored_api={restored_api} restored_groups={len(gs)}",
           max(dt_refuse, dt_nodraw, dt_restore, dt_redraw))


    # ── N-01.vue-selbar：选区浮条（Readest HighlightOptions 同构子集）
    # 真实拖选 → 浮条浮现于选区上方 →「复制」读回剪贴板 = 选中文本 →
    # 选「紫」+「下划线」→ 记录落盘（style=underline/violet、quote=选区、带 v2 锚）
    # → 引擎立即落墨（紫下划线组）。
    t_sel0 = time.monotonic()
    sel = ui.select(3, 12, 3, 18)
    bar = page.locator("[data-reader-selbar]")
    shown = False
    if sel and ui.wait_proposal(sel):
        try:
            bar.wait_for(state="visible", timeout=10000)
            shown = True
        except Exception:
            shown = False
    sel_setup = time.monotonic() - t_sel0
    setup("selbar-wait", sel_setup)
    clip = None
    if shown:
        page.evaluate("() => navigator.clipboard.writeText('')")
        bar.locator("[data-sb-act='copy']").click()
        page.wait_for_timeout(400)
        clip = page.evaluate("() => navigator.clipboard.readText()")
    t0 = time.monotonic()
    made_ok = False
    note = ""
    if shown:
        n_before = len(ui.records())
        bar.locator("[data-sb-color='violet']").click()
        bar.locator("[data-sb-style='underline']").click()
        rec = None
        while time.monotonic() - t0 < 90:
            rs = ui.records()
            if len(rs) > n_before:
                rec = rs[-1]
                break
            time.sleep(0.5)
        if rec is not None:
            made_ok = rec.get("style") == {"kind": "underline", "color": "violet"} and rec.get("quote") == sel and "locator" in rec
            note = f"quote={rec.get('quote')!r} style={rec.get('style')}"
        else:
            note = "no record created: " + str(page.evaluate("() => { const b = document.querySelector('[data-sb-selbar], [data-reader-selbar]'); return b ? (b.querySelector('[data-sb-note]') || {}).textContent : 'no-bar' }"))
        gs, dt, drew = ui.wait_groups(lambda g: count_groups(g, "underline", PRESET["violet"]) >= 1)
    else:
        drew = False
        dt = 0.0
    dt_create = time.monotonic() - t0
    # 计时覆盖创建动作（复审 F-10：此前记 0.0s，1.9s 的创建等待只在 detail 里）。
    record("N-01.vue-selbar", "PASS" if shown and clip == sel and made_ok and drew else "FAIL",
           f"bar={shown} clipboard={clip!r} sel={sel!r} created={made_ok} {note} drawn={drew} create_took={dt_create:.1f}s "
           f"selbar_wait_setup={sel_setup:.1f}s",
           dt_create)
    # 浮条创建的记录并入登记面（后续腿的计数以 API 为准）。
    page.get_by_text("✎ 注释", exact=True).first.click()
    page.wait_for_timeout(800)
    page.get_by_text("✎ 注释", exact=True).first.click()
    page.wait_for_timeout(300)

    # ── N-03 / N-04 / N-02（vue 轨）：复用同一本书与已装载页面。各自的夹具/驱动异常
    # 记在各自父 case 名下（不污染 N-01）。N-02 之后跑新增界面腿（复审 F-11），
    # 最后才跑 N-05（其停机腿会重启应用并停 Notes，必须在全部界面腿之后）。
    n02_ctx = {}

    def n02_wrapper():
        n02_vue(ui, [page], bid, out_dir, args, proc_ref, connect,
                os.path.join(out_dir, "fp-policy.json"), n02_ctx)

    def n11_wrapper():
        import notebook_interop_ui as n11
        # 以本门模块（__main__）为准注入：垫片控制面/成账/计时用的是门进程内的全局态，
        # 另行 import 会得到第二份副本（set_shim 会变成空操作）。
        n11.V = sys.modules[__name__]
        n11.n11_vue(ui, bid, out_dir, os.path.join(out_dir, "fp-policy.json"),
                    n02_ctx.get("nid", ""), n02_ctx.get("title", ""))

    for parent, fn in (("N-03", lambda: n03_vue(ui, page, bid, out_dir)),
                       ("N-04", lambda: n04_vue(ui, page, bid, out_dir, ann_file)),
                       ("N-02", n02_wrapper)):
        try:
            fn()
        except Exception:
            import traceback
            traceback.print_exc()
            record(parent + ".vue-harness", "FAIL", "harness exception: " + traceback.format_exc().strip().splitlines()[-1][:200])
    # 新增界面腿按父 case 分别成账（夹具异常归 N-02-harness）。
    try:
        n11_wrapper()
    except Exception:
        import traceback
        traceback.print_exc()
        record("N-02.vue-harness", "FAIL", "n11 harness exception: " + traceback.format_exc().strip().splitlines()[-1][:200])
    # READER-011 第 4 轮 R3-01：CFI 核验真实引擎正样本全链（cfi-rich 语料：行内元素/字符引用/
    # [id] 断言/无 head 有 header/表格/脚注）→ 真实拖选 → 提案 → 保存 → 回访 → 本地回导 → 共享回导。
    try:
        import notebook_cfi_rich as cr
        # N-02.vue-cold 之后 ui.page 已是重启后的新页面（外层 page 是已关闭的旧页）
        page = ui.page
        try:
            # 关共享笔记抽屉（只在它开着时关；其它「×」是别的控件）
            if page.get_by_text("共享笔记（Notes FeaturePack）", exact=True).first.is_visible():
                page.get_by_role("button", name="×", exact=True).first.click(timeout=5000)
                page.wait_for_timeout(600)
        except Exception:
            pass
        import gen_product_corpus as _gg
        scopes = ["book:" + bid]
        for _v in range(_gg.CFI_RICH_BOOKS):
            _rb = http_json("/api/library/import", {"path": _gg.cfi_rich_path(os.path.join(out_dir, "corpus"), _v), "author": "", "force": False}) or {}
            _b = _rb.get("book_id") or _rb.get("existing_id") or ""
            if _b:
                scopes.append("book:" + _b)
        write_notes_policy(os.path.join(out_dir, "fp-policy.json"), NOTES_CRED, scopes)
        cr.run_vue(page, out_dir, record, setup, http_json, sys.modules[__name__])
    except Exception:
        import traceback
        traceback.print_exc()
        record("N-01.vue-harness", "FAIL", "cfirich harness exception: " + traceback.format_exc().strip().splitlines()[-1][:200])
    # READER-011 第 4 轮 R3-02：编辑检查点状态矩阵（参数化 36 格）。
    try:
        import notebook_checkpoint_matrix as mx
        page = ui.page
        try:
            # 上一腿停在另一本书上；抽屉若开着，其清单仍是那本书的——先关掉再切书
            if page.get_by_text("共享笔记（Notes FeaturePack）", exact=True).first.is_visible():
                page.get_by_role("button", name="×", exact=True).first.click(timeout=5000)
                page.wait_for_timeout(600)
        except Exception:
            pass
        mx.V = sys.modules[__name__]
        import notebook_interop_ui as _n11m
        _n11m.V = sys.modules[__name__]
        mx.U = _n11m
        # 同路由形态的 hash 跳转不会换书（页面仍是上一本书）——按 open_book 同式 about:blank 中转直载
        if not ui.open_book():
            raise RuntimeError("engine not mounted (product-alpha, before ckpt matrix)")
        page = ui.page
        page.wait_for_timeout(2500)
        write_notes_policy(os.path.join(out_dir, "fp-policy.json"), NOTES_CRED, ["book:" + bid])
        mx.run_matrix(page, bid, out_dir)
    except Exception:
        import traceback
        traceback.print_exc()
        record("N-02.vue-harness", "FAIL", "ckpt-matrix harness exception: " + traceback.format_exc().strip().splitlines()[-1][:200])
    try:
        n05_api(ui, bid, out_dir, os.path.join(out_dir, "fp-policy.json"), args, proc_ref)
    except Exception:
        import traceback
        traceback.print_exc()
        record("N-05.vue-harness", "FAIL", "harness exception: " + traceback.format_exc().strip().splitlines()[-1][:200])



def ui_total(page):
    """抽屉「共 N 处」文本 → N；无则 -1。"""
    txt = page.evaluate("() => [...document.querySelectorAll('span')].map(e => e.textContent.trim()).filter(t => t.startsWith('共 ') && t.includes(' 处'))")
    if not txt:
        return -1
    m = re.match(r"共 (\d+) 处", txt[0])
    if m:
        return int(m.group(1))
    return -1


def ui_total_or_zero(page):
    """「共 N 处」→ N；「无结果」→ 0；都没有 → -1。"""
    t = ui_total(page)
    if t < 0 and page.evaluate("() => [...document.querySelectorAll('span')].some(s => s.textContent.trim() === '无结果')"):
        return 0
    return t


def wait_note(page, prefixes, timeout=20.0):
    """等界面出现以 prefixes 之一开头的提示；超时不抛——返回当前相关提示供失败详情。"""
    js = "(ps) => [...document.querySelectorAll('span')].map(s => s.textContent.trim()).some(t => ps.some(p => t.indexOf(p) === 0))"
    try:
        page.wait_for_function(js, arg=prefixes, timeout=timeout * 1000)
        return True
    except Exception:
        return False


def notes_now(page, keys=("导入", "导出")):
    return page.evaluate("""(ks) => [...document.querySelectorAll('span')].map(s => s.textContent.trim()).filter(t => t.length < 140 && ks.some(k => t.includes(k)))""", list(keys))


def ui_text(page, prefix):
    return page.evaluate("""(p) => [...document.querySelectorAll('span')].map(e => e.textContent.trim()).filter(t => t.startsWith(p))""", prefix)


def sr(api_fn, **kw):
    b = {"book_id": None, "query": "", "match_case": 0, "whole_words": 0, "ch_from": 0, "ch_to": 0, "offset": 0, "limit": 0}
    b.update(kw)
    return api_fn("/api/library/search-v2", b)


def write_notes_policy(path, cred, scopes, extra_entries=None):
    """授权策略：十名操作 + 精确 book scope（服务无通配——收窄规则在案）。
    extra_entries：追加的授权条目（跨书检索腿用另一凭据持有越权书的笔记）。"""
    entry = {"cred": cred, "principal": "reader-011",
             "operations": NOTES_OPS, "book_scopes": list(scopes)}
    with open(path, "w", encoding="utf-8") as f:
        json.dump({"entries": [entry] + list(extra_entries or [])}, f, ensure_ascii=False)


def resolve_notes_exe(auto_bin):
    """预置的 Notes 后端 exe（READER-011 复审 F-10：日测不得在测试内做代码生成 +
    `cargo run --release`）。解析序同 auto-notes 的 resolve_service_exe：
      1. 环境变量 READER_TEST_NOTES_EXE（显式）；
      2. 兄弟树 <group>/auto-notes/rust-workspace/.cargo/config.toml 的 target-dir
         下 debug/<member>.exe（dev profile，与源码绑定）。
    缺失 → 抛 PrepFailed（具名准备失败：回构建阶段 `cargo build -p <member>`，
    测试绝不自行构建）。"""
    explicit = os.environ.get("READER_TEST_NOTES_EXE", "")
    ws = os.path.join(NOTES_ROOT, "rust-workspace")
    members = sorted(d for d in (os.listdir(ws) if os.path.isdir(ws) else [])
                     if d.startswith("auto-notes-") and d.endswith("-back")
                     and os.path.isfile(os.path.join(ws, d, "Cargo.toml")))
    if explicit:
        if not os.path.isfile(explicit):
            raise PrepFailed("PREP_MISSING: READER_TEST_NOTES_EXE not found: %s" % explicit)
        return explicit, "env READER_TEST_NOTES_EXE"
    if len(members) != 1:
        raise PrepFailed("PREP_MISSING: expected one generated member under %s (found %d)" % (ws, len(members)))
    member = members[0]
    cfg = os.path.join(ws, ".cargo", "config.toml")
    target = None
    if os.path.isfile(cfg):
        m = re.search(r'^\s*target-dir\s*=\s*"([^"]+)"', open(cfg, encoding="utf-8").read(), re.M)
        if m:
            target = os.path.normpath(os.path.join(ws, m.group(1)))
    if target is None:
        raise PrepFailed("PREP_MISSING: cannot resolve target-dir from %s" % cfg)
    exe = os.path.join(target, "debug", member + ".exe")
    if not os.path.isfile(exe):
        raise PrepFailed("PREP_MISSING: %s not built; run `cd %s && cargo build -p %s` (pre-test build stage)"
                         % (exe, ws, member))
    gen_dir = os.path.join(ws, member, "src")
    gens = [os.path.join(gen_dir, f) for f in os.listdir(gen_dir) if f.endswith(".rs")] if os.path.isdir(gen_dir) else []
    if not gens:
        raise PrepFailed("PREP_STALE: no generated Rust under %s" % gen_dir)
    if os.path.getmtime(exe) < max(os.path.getmtime(g) for g in gens):
        raise PrepFailed("PREP_STALE: %s is older than the generated Rust; rebuild" % exe)
    return exe, "prepared debug binary of the sibling auto-notes tree"


class PrepFailed(Exception):
    """具名准备失败（test-discipline：缺/陈旧前置回构建阶段，测试不自行构建）。"""


def start_notes_service(auto_bin, out_dir):
    """起预置的 NOTES 后端 exe（dev/debug 构建；**不在测试内构建**）。健康串=notes.fpack/1 才算就绪。
    抛 PrepFailed = 具名准备失败（调用方成账 env_fail 并非零退出）。"""
    exe, exe_src = resolve_notes_exe(auto_bin)
    print(f"  [prep] notes service exe ({exe_src}): {exe}", flush=True)
    data = os.path.join(out_dir, "notes-data")
    os.makedirs(data, exist_ok=True)
    policy = os.path.join(out_dir, "fp-policy.json")
    write_notes_policy(policy, NOTES_CRED, [])
    logf = open(os.path.join(out_dir, "notes-service.log"), "w", encoding="utf-8", errors="replace")
    env = dict(os.environ,
               NOTES_DATA_DIR=data,
               NOTES_TEST_MODE="1",
               AUTO_ALLOW_PARTIAL_DB="1",
               NOTES_FP_POLICY=policy,
               AUTO_HTTP_PORT=str(NOTES_PORT))
    proc = subprocess.Popen([exe],
                            cwd=NOTES_ROOT, env=env, stdout=logf, stderr=subprocess.STDOUT,
                            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    t0 = time.monotonic()
    while time.monotonic() - t0 < 120:
        if proc.poll() is not None:
            break
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{NOTES_PORT}/api/health", timeout=3) as r:
                got = json.loads(r.read().decode())
                # 框架对 str 端点再包一层 JSON（双层编码）——解到对象为止。
                for _ in range(2):
                    if isinstance(got, str):
                        got = json.loads(got)
                if isinstance(got, dict) and got.get("interface") == "notes.fpack/1":
                    setup("notes-service", time.monotonic() - t0)
                    return proc, logf, policy
        except Exception:
            pass
        time.sleep(0.5)
    return proc, logf, policy


SHIM_PORT = 17884          # Reader → shim → Notes（只做延迟/断连的传输垫片）
SHIM_PROC = [None]
SHIM_CTL = [None]          # ctl.json 路径


def start_shim(out_dir):
    """起传输垫片：Reader 的 NOTES_DAEMON 指向它；默认纯透传。"""
    ctl = os.path.join(out_dir, "shim-ctl.json")
    SHIM_CTL[0] = ctl
    set_shim()
    trace = os.path.join(out_dir, "shim-trace.log")
    logf = open(os.path.join(out_dir, "shim.log"), "w", encoding="utf-8", errors="replace")
    SHIM_PROC[0] = subprocess.Popen([sys.executable, os.path.join(HERE, "notes_shim.py"),
                                     str(SHIM_PORT), str(NOTES_PORT), ctl, trace],
                                    stdout=logf, stderr=subprocess.STDOUT,
                                    creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    t0 = time.monotonic()
    while time.monotonic() - t0 < 30:
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{SHIM_PORT}/api/health", timeout=3) as r:
                r.read()
            setup("notes-shim", time.monotonic() - t0)
            return True
        except Exception:
            time.sleep(0.3)
    return False


def set_shim(delay=None, drop=None, down=False, delay_before=None):
    """垫片控制面：delay={路径前缀: 秒}（回执迟到）、delay_before={路径前缀: 秒}（请求先被
    扣住再转给 Notes——用于确定性的冲突回执）、drop=[路径前缀]、down=True。无参 = 纯透传。"""
    if SHIM_CTL[0] is None:
        return
    doc = {}
    if delay:
        doc["delay"] = {k: float(v) for k, v in delay.items()}
    if delay_before:
        doc["delay_before"] = {k: float(v) for k, v in delay_before.items()}
    if drop:
        doc["drop"] = list(drop)
    if down:
        doc["down"] = True
    tmp = SHIM_CTL[0] + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(doc, f)
    os.replace(tmp, SHIM_CTL[0])


def stop_shim():
    if SHIM_PROC[0] is not None and SHIM_PROC[0].poll() is None:
        SHIM_PROC[0].kill()
        try:
            SHIM_PROC[0].wait(timeout=10)
        except Exception:
            pass


def notes_list(bid):
    r = http_json("/api/fp/note/list", {"book_id": "book:" + bid, "cursor": 0, "limit": 100}) or {}
    return r.get("items", [])


def note_get(nid):
    r = http_json("/api/fp/note/get", {"note_id": nid}) or {}
    return r.get("note") or {}


def wait_note_body(nid, want, timeout=12.0):
    t0 = time.monotonic()
    while time.monotonic() - t0 < timeout:
        n = note_get(nid)
        if n.get("body") == want:
            return True, time.monotonic() - t0
        time.sleep(0.4)
    return False, time.monotonic() - t0


def n02_vue(ui, page_ref, bid, out_dir, args, proc_ref, connect, policy_path, ctx=None):
    """N-02（vue 轨，AC-04）：保存/自动保存/冲突/预览/关抽屉草稿/来源删除/冷读回。
    ctx：可选字典——回传 {nid, title} 供其后的新增界面腿（notebook_interop_ui）复用。"""
    write_notes_policy(policy_path, NOTES_CRED, ["book:" + bid])
    page = page_ref[0]

    # ── 来源批注（真实拖选→对话框；与 N-01 同式，有界重选）
    src = None
    for attempt in range(3):
        # 选一段 N-01 未用过的范围：避免同范围仍有别的标注时「来源已删」被
        # 判成在架（同摘录多处标注的歧义由 CFI 再核，但同 CFI 仍会命中）。
        sel = ui.select(2, 2, 2, 9) if attempt == 0 else ui.select(3, 2, 3, 9)
        if not sel or not ui.wait_proposal(sel):
            continue
        try:
            src = ui.annotate("highlight", "green")
            break
        except Exception:
            continue
    if src is None:
        record("N-02.vue-save", "env_fail", "source annotation not created")
        return

    # ── N-02.vue-save：抽屉内用当前选区建共享笔记（显式 Submit）
    t0 = time.monotonic()
    page.get_by_role("button", name="共同笔记", exact=True).click()
    page.wait_for_selector("text=共享笔记（Notes FeaturePack）", timeout=15000)
    page.get_by_role("button", name="用当前选区", exact=True).click()
    page.wait_for_timeout(1200)
    body1 = "第一版：自动保存基线"
    page.get_by_placeholder("FP body").first.fill(body1)
    page.locator("button", has_text=re.compile("^Submit$")).first.click()
    try:
        page.wait_for_selector("text=Saved ✓", timeout=25000)
        saved = True
    except Exception:
        saved = False
    items = notes_list(bid)
    nid = items[0]["note_id"] if items else ""
    if ctx is not None:
        ctx["nid"] = nid
        ctx["title"] = items[0]["title"] if items else ""
    nb = note_get(nid) if nid else {}
    record("N-02.vue-save", "PASS" if saved and nid and nb.get("body") == body1 else "FAIL",
           f"saved_ui={saved} note={nid} server_body={nb.get('body')!r}", time.monotonic() - t0)

    def open_note(title):
        page.locator("button", has_text=re.compile("^" + re.escape(title) + "$")).first.click()
        page.wait_for_timeout(1500)

    if nid:
        open_note(items[0]["title"])

    # ── N-02.vue-autosave：不点 Submit，输入后服务器正文更新（1.5s 节流）
    t0 = time.monotonic()
    body2 = "第二版：自动保存已生效"
    ta = page.get_by_placeholder("FP body").last
    page.wait_for_timeout(1600)
    ta.fill(body2)
    ok2, dt2 = wait_note_body(nid, body2) if nid else (False, 0.0)
    record("N-02.vue-autosave", "PASS" if ok2 else "FAIL",
           f"server_body={note_get(nid).get('body')!r}", time.monotonic() - t0)

    # ── N-02.vue-conflict：外部修订推进 → UI 自动保存撞 revision → 保输入不覆盖
    t0 = time.monotonic()
    rev = note_get(nid).get("revision", 0) if nid else 0
    ext_body = "外部修改：服务端单据"
    http_json("/api/fp/note/update", {"attempt_id": "ext1", "note_id": nid,
                                      "expected_revision": rev, "text": ext_body,
                                      "operation_id": "n02.external.1"})
    body3 = "本地第三版：冲突时应保留"
    ta = page.get_by_placeholder("FP body").last
    page.wait_for_timeout(1600)
    ta.fill(body3)
    try:
        page.wait_for_selector("text=Conflict", timeout=15000)
        conflict_shown = True
    except Exception:
        conflict_shown = False
    server_kept = note_get(nid).get("body") == ext_body
    draft_kept = body3 in (page.get_by_placeholder("FP body").last.input_value() or "")
    record("N-02.vue-conflict", "PASS" if conflict_shown and server_kept and draft_kept else "FAIL",
           f"conflict_ui={conflict_shown} server={note_get(nid).get('body')!r} draft_kept={draft_kept}",
           time.monotonic() - t0)
    # Rebase + 再提交 = 显式认领服务端修订后写入
    try:
        page.get_by_role("button", name="Rebase", exact=True).first.click()
        page.wait_for_timeout(500)
        page.locator("button", has_text=re.compile("^Submit$")).last.click()
        okr, dtr = wait_note_body(nid, body3)
    except Exception:
        okr = False
        dtr = 0.0
    # Rebase 后提交 = 认领服务端修订后写入（成账并计时；此前该结果未被断言）。
    record("N-02.vue-rebase-submit", "PASS" if okr and note_get(nid).get("body") == body3 else "FAIL",
           f"server={note_get(nid).get('body')!r} want={body3!r}", dtr)
    t0 = time.monotonic()
    page.get_by_role("button", name="Preview", exact=True).last.click()
    page.wait_for_timeout(600)
    prev = page.locator("text=本地第三版：冲突时应保留").count()
    record("N-02.vue-preview", "PASS" if prev > 0 else "FAIL", f"preview_node={prev}", time.monotonic() - t0)
    page.get_by_role("button", name="Edit", exact=True).last.click()
    page.wait_for_timeout(400)

    # ── N-02.vue-draft-on-close：未达节流阈值即关抽屉 → 检查点 → 重开恢复
    t0 = time.monotonic()
    body4 = "第四版：未提交即关闭"
    page.get_by_placeholder("FP body").last.fill(body4)
    page.get_by_role("button", name="×", exact=True).first.click()   # 关抽屉（落检查点）
    page.wait_for_timeout(700)
    page.get_by_role("button", name="共同笔记", exact=True).click()
    page.wait_for_selector("text=共享笔记（Notes FeaturePack）", timeout=10000)
    page.wait_for_timeout(800)
    open_note(items[0]["title"])
    draft_val = page.get_by_placeholder("FP body").last.input_value()
    record("N-02.vue-draft-on-close", "PASS" if draft_val == body4 else "FAIL",
           f"restored={draft_val!r}", time.monotonic() - t0)
    # 恢复出的草稿显式提交（冷读回腿以服务单源为准，不把本地检查点当持久面）
    try:
        page.locator("button", has_text=re.compile("^Submit$")).last.click()
        wait_note_body(nid, body4)
    except Exception:
        pass

    # ── N-02.vue-source-deleted：删来源批注 → 笔记保留且界面明示
    t0 = time.monotonic()
    delr = http_json("/api/library/annotations", {"book_id": bid, "op": "delete",
                                                  "annotation_id": src.get("annotation_id", ""),
                                                  "kind": "", "chapter_number": 0, "para_idx": 0,
                                                  "occurrence": 0, "comment": "", "tags_json": "[]", "quote": ""}) or {}
    del_ok = delr.get("ok") is True
    open_note(items[0]["title"])
    try:
        page.wait_for_selector("text=来源批注已删除（笔记保留）", timeout=10000)
        src_ui = True
    except Exception:
        src_ui = False
    kept = note_get(nid).get("body") == body4
    state_txt = page.evaluate("() => [...document.querySelectorAll('span')].map(e => e.textContent.trim()).filter(t => t.indexOf('来源') === 0).join('|')")
    record("N-02.vue-source-deleted", "PASS" if src_ui and kept and del_ok else "FAIL",
           f"ui={src_ui} deleted={del_ok} note_kept={kept} labels={state_txt!r}", time.monotonic() - t0)

    # ── N-02.vue-cold：重启应用后笔记仍在（服务单源，不依赖内存态）
    # 应用重启/引擎挂载是夹具 setup（同 N-01 冷腿口径），不计入用例断言段；
    # detail 另记「含 setup 的入口到结束耗时」（复审 F-10：成本须可见）。
    t_entry = time.monotonic()
    t_setup = time.monotonic()
    page.close()
    kill_tree(proc_ref[0])
    proc_ref[0] = spawn(args, out_dir, PROFILE["name"], "n02cold")
    setup("n02-restart", time.monotonic() - t_setup)
    t_setup = time.monotonic()
    page = connect()
    ui.page = page
    if not ui.open_book():
        record("N-02.vue-cold", "env_fail", "engine not mounted after restart")
        return
    setup("n02-reopen", time.monotonic() - t_setup)
    t0 = time.monotonic()
    page.wait_for_timeout(1500)
    page.get_by_role("button", name="共同笔记", exact=True).click()
    page.wait_for_selector("text=共享笔记（Notes FeaturePack）", timeout=15000)
    page.wait_for_timeout(800)
    items2 = notes_list(bid)
    cold_ok = bool(items2) and items2[0]["note_id"] == nid
    if items2:
        open_note(items2[0]["title"])
    cold_body = page.get_by_placeholder("FP body").last.input_value() if items2 else ""
    record("N-02.vue-cold", "PASS" if cold_ok and cold_body == body4 else "FAIL",
           f"note={nid} body={cold_body!r} total_incl_setup={time.monotonic() - t_entry:.1f}s", time.monotonic() - t0)


def n05_api(ui, bid, out_dir, policy_path, args=None, proc_ref=None):
    """N-05（API 腿，两 profile 同跑）：新共享/旧本地/纯书签分域；Notes 主 UI 侧
    修改后 Reader 重读；共享导出回导保留 note_id；Notes 服务故障具名且本地零写。"""
    write_notes_policy(policy_path, NOTES_CRED, ["book:" + bid])
    ann0 = http_json("/api/library/annotations?book_id=" + bid)["annotations"]
    n0 = len(ann0)
    # 旧域并存：纯书签（与共享笔记互不干扰）
    # 旧端点参数集（与界面新建同形；不带 locator_json/style 扩展键）
    bm = http_json("/api/library/annotations", {"book_id": bid, "op": "create", "annotation_id": "",
                                                "kind": "bookmark", "chapter_number": 1,
                                                "para_idx": 0, "occurrence": 1,
                                                "comment": "n05-bookmark", "tags_json": "[]",
                                                "quote": ""})
    items = notes_list(bid)
    if not items:
        # vm 轨跳过 N-02 界面腿：用真实代理捕获一条共享笔记作前件（来源核验同链）。
        http_json("/api/fp/note/capture", {"attempt_id": "n05c", "operation_id": "n05.cap.1",
                                           "book_id": bid, "quote": "山月", "chapter": 1,
                                           "locator": "", "text": "n05 seed", "para_ch": 1, "para_pi": 0})
        items = notes_list(bid)
    if not items:
        record("N-05.api-domain-separation", "env_fail", "shared note prerequisite unavailable")
        return
    nid = items[0]["note_id"]
    rev = items[0]["revision"]

    # ── 主 UI 侧修改（Notes 端点）→ Reader 重读得新 revision/正文
    t0 = time.monotonic()
    mainui = "主 UI 修改后的正文"
    http_json("/api/fp/note/update", {"attempt_id": "n05a", "note_id": nid,
                                      "expected_revision": rev, "text": mainui,
                                      "operation_id": "n05.mainui.1"})
    n1 = note_get(nid)
    ok_main = n1.get("body") == mainui and n1.get("revision") == rev + 1

    # ── 共享软删 → 旧本地标注/书签不变；恢复
    http_json("/api/fp/note/delete", {"attempt_id": "n05d", "note_id": nid,
                                      "expected_revision": n1.get("revision"),
                                      "operation_id": "n05.del.1"})
    ann1 = http_json("/api/library/annotations?book_id=" + bid)["annotations"]
    ok_sep = len(ann1) == n0 + 1 and any(a.get("comment") == "n05-bookmark" for a in ann1)
    http_json("/api/fp/note/restore", {"attempt_id": "n05r", "note_id": nid,
                                       "expected_revision": n1.get("revision", 0) + 1,
                                       "operation_id": "n05.res.1"})
    n_after = note_get(nid)
    record("N-05.api-domain-separation", "PASS" if ok_main and ok_sep and n_after.get("state") == "active" else "FAIL",
           f"mainui={ok_main} rev={n1.get('revision')} local={len(ann1)}(want {n0 + 1}) "
           f"bookmark={any(a.get('comment') == 'n05-bookmark' for a in ann1)} "
           f"restored={n_after.get('state')}", time.monotonic() - t0)

    # ── 导出 JSON 含 shared_notes：来源快照/标签为**可解析 JSON**且与服务端 get
    # 逐字段相等（READER-011 复审 F-03：此前断言只查「source 为真值」，句柄数字串
    # 也为真值 → 空过）。
    t0 = time.monotonic()
    e = http_json("/api/library/export-v2", {"book_id": bid, "format": "json"}) or {}
    path = e.get("path", "")
    doc = {}
    try:
        with open(path, encoding="utf-8") as f:
            doc = json.load(f)
    except Exception:
        doc = {}
    sh = doc.get("shared_notes")
    srv = note_get(nid)
    srv_src = srv.get("source") or {}
    if isinstance(srv_src, str):
        srv_src = json.loads(srv_src)
    got = next((x for x in (sh or []) if x.get("note_id") == nid), None) if isinstance(sh, list) else None
    ok_exp = False
    exp_detail = ""
    if got is not None:
        try:
            src = json.loads(got["source"]) if isinstance(got["source"], str) else got["source"]
            tags = json.loads(got["tags_json"]) if isinstance(got["tags_json"], str) else got["tags_json"]
            same = (isinstance(src, dict) and isinstance(tags, list)
                    and all(src.get(k) == srv_src.get(k) for k in ("book_id", "source_hash", "title", "author", "quote", "chapter"))
                    and src.get("locator", {}).get("kind") == srv_src.get("locator", {}).get("kind")
                    and json.loads(src["locator"]["value"]) == json.loads(srv_src["locator"]["value"])
                    and tags == (srv.get("tags") or []))
            ok_exp = (same and e.get("shared_notes_status") == "ok" and doc.get("shared_notes_status") == "ok"
                      and got.get("body") == srv.get("body") and got.get("revision") == srv.get("revision"))
            exp_detail = f"src_quote={src.get('quote')!r} tags={tags!r}"
        except Exception as ex:
            exp_detail = f"unparseable source/tags_json: {ex!r} source={str(got.get('source'))[:40]!r}"
    record("N-05.api-export-shared", "PASS" if ok_exp else "FAIL",
           f"path={os.path.basename(path) if path else ''} shared={len(sh or [])} {exp_detail}",
           time.monotonic() - t0)

    # ── 同一 payload 回导：保留 note_id；逐条回执须为 duplicate（同内容重导）或
    # committed，服务端 note_id/正文/来源未变（复审 F-04：此前只接受 ok:true）。
    t0 = time.monotonic()
    if ok_exp:
        with open(path, encoding="utf-8") as f:
            payload = f.read()
        before = note_get(nid)
        ir = http_json("/api/library/import-shared", {"book_id": bid, "payload": payload,
                                                      "on_conflict": "skip",
                                                      "operation_id": "n05.imp.1",
                                                      "attempt_id": "a1"}) or {}
        n2 = note_get(nid)
        items = ir.get("items") or []
        statuses_ok = bool(items) and all(x.get("status") in ("duplicate", "committed") for x in items) \
            and sorted(x.get("note_id") for x in items) == sorted(x.get("note_id") for x in sh)
        same_note = (n2.get("note_id") == nid and n2.get("body") == before.get("body") == mainui
                     and n2.get("revision") == before.get("revision")
                     and json.dumps(n2.get("source"), sort_keys=True, ensure_ascii=False) == json.dumps(before.get("source"), sort_keys=True, ensure_ascii=False))
        # 同 operation_id + 同载荷再调一次 = Notes 幂等重放：仍须如实汇总（非 notes_unreachable）。
        ir2 = http_json("/api/library/import-shared", {"book_id": bid, "payload": payload,
                                                       "on_conflict": "skip",
                                                       "operation_id": "n05.imp.1",
                                                       "attempt_id": "a1"}) or {}
        replay_ok = ir2.get("ok") is True and (ir2.get("duplicate"), ir2.get("committed")) == (ir.get("duplicate"), ir.get("committed"))
        ok_imp = ir.get("ok") is True and statuses_ok and same_note and replay_ok
        detail = (f"receipts={[(x.get('note_id'), x.get('status')) for x in items]} rev={n2.get('revision')} "
                  f"body_same={n2.get('body') == before.get('body')} replay_ok={replay_ok} replay={ {k: ir2.get(k) for k in ('ok', 'err_code', 'duplicate', 'committed')} }")
    else:
        ok_imp = False
        detail = "export missing/invalid shared_notes"
    record("N-05.api-import-shared-preserves-id", "PASS" if ok_imp else "FAIL", detail,
           time.monotonic() - t0)

    payload = payload if ok_exp else "{}"
    def reject_legs():
        # ── 共享回导拒绝面（复审 F-04/F-09；永久化复审探针的反例）：每条须具名拒绝、
        #    零写（服务端清单逐字不变）。
        def notes_state():
            return sorted((str(x.get("note_id")), x.get("revision"), x.get("body"), tuple(x.get("tags") or []), x.get("state"))
                          for x in notes_list(bid))

        def imp_raw(doc_in, on_conflict="skip", op="x"):
            return http_json("/api/library/import-shared", {"book_id": bid, "payload": json.dumps(doc_in, ensure_ascii=False),
                                                            "on_conflict": on_conflict, "operation_id": "n05." + op + "." + str(time.time_ns()),
                                                            "attempt_id": "a1"}) or {}

        def src_of(d):
            s = d["shared_notes"][0]["source"]
            return json.loads(s) if isinstance(s, str) else s

        def set_src(d, s):
            d["shared_notes"][0]["source"] = json.dumps(s, ensure_ascii=False)

        base_doc = json.loads(payload) if ok_exp else None
        t0 = time.monotonic()
        st0 = notes_state()
        rej = []
        d = json.loads(payload)
        s = src_of(d)
        s["quote"] = "伪造摘录：这句话在书里并不存在"
        set_src(d, s)
        z = imp_raw(d, op="forgedquote")
        zj = json.dumps(z, ensure_ascii=False)
        rej.append(("forged-source-quote", z.get("ok") is False and "quote" in zj and z.get("err_code") == "shared_import_incomplete", z))
        d = json.loads(payload)
        # 非法 note_id（用户裁定 2026-11-28 后的口径：合法外部键可新建；非法 = 非字符串、
        # n- 非数字、含非法字符、含 ".."）→ 该条具名 invalid、零写。
        for bad in ("n-1e3", "n-", "bad id", "a/b", "..x", 12, None):
            d = json.loads(payload)
            d["shared_notes"][0]["note_id"] = bad
            z = imp_raw(d, op="badid")
            rej.append((f"bad-note-id-{bad!r}", z.get("ok") is False and z.get("invalid") == 1, z))
        d = json.loads(payload)
        d["shared_notes"][0].pop("source")
        z = imp_raw(d, op="nosrc")
        rej.append(("missing-source", z.get("ok") is False and "source missing" in json.dumps(z, ensure_ascii=False), z))
        d = json.loads(payload)
        d["shared_notes"][0].pop("body")
        z = imp_raw(d, op="nobody")
        rej.append(("missing-body", z.get("ok") is False and "body missing" in json.dumps(z, ensure_ascii=False), z))
        d = json.loads(payload)
        d["shared_notes"][0]["tags_json"] = json.dumps([f"t{i}" for i in range(11)])
        z = imp_raw(d, op="tags11")
        rej.append(("tags-over-limit", z.get("ok") is False and "tags invalid" in json.dumps(z, ensure_ascii=False), z))
        z = http_json("/api/fp/note/import", {"attempt_id": "px", "entries_json": "[]", "on_conflict": "skip", "operation_id": "n05.proxy"})
        rej.append(("bare-proxy-removed", z is None, z))
        st1 = notes_state()
        zero = st0 == st1
        record("N-05.api-import-shared-rejects", "PASS" if zero and all(r[1] for r in rej) else "FAIL",
               f"zero_write={zero} " + " ".join(f"{n}={'ok' if c else 'FAIL'}" for n, c, _ in rej)
               + ("" if all(r[1] for r in rej) else " :: " + str([r[2] for r in rej if not r[1]][:2])[:260]),
               time.monotonic() - t0)

        # ── 条数上限：>200 条在 Reader 侧核验之前具名拒绝（复审 F-09：此前 300 条逐条
        #    核验 17s 后才被 Notes 拒绝，期间服务整体不可用）。
        t0 = time.monotonic()
        d = json.loads(payload)
        one = d["shared_notes"][0]
        d["shared_notes"] = [dict(one, note_id=f"n-{900000 + i}") for i in range(300)]
        z = imp_raw(d, op="many")
        dt_many = time.monotonic() - t0
        record("N-05.api-import-shared-entry-limit", "PASS" if z.get("ok") is False and "too_many_entries" in json.dumps(z) and dt_many < 3.0 else "FAIL",
               f"code={z.get('err_code')} t={dt_many:.2f}s", dt_many)

    if ok_exp and isinstance(sh, list) and sh:
        reject_legs()
    else:
        # 导出里没有可解析的 shared_notes：拒绝面不可达，如实成账（不以跳过充数）。
        record("N-05.api-import-shared-rejects", "FAIL", "export has no parseable shared_notes -> reject面不可达")
        record("N-05.api-import-shared-entry-limit", "FAIL", "export has no parseable shared_notes")

    # ── 零本地标注 + 有共享笔记 → 仍产出含 shared_notes 的文件；故障语义如实
    #    （复审 F-07：此前零本地标注不产文件，Notes 不可达/未授权时静默缺键且回 ok）。
    t0 = time.monotonic()
    corpus_beta = os.path.join(out_dir, "corpus", "product-beta.epub")
    rb = http_json("/api/library/import", {"path": corpus_beta, "author": "", "force": False}) or {}
    bid2 = rb.get("book_id") or rb.get("existing_id") or ""
    ok_zero = False
    zinfo = ""
    if bid2:
        write_notes_policy(policy_path, NOTES_CRED, ["book:" + bid, "book:" + bid2])
        cb = http_json("/api/fp/note/capture", {"attempt_id": "n05b", "operation_id": "n05.cap.beta." + str(time.time_ns()),
                                                 "book_id": bid2, "quote": "变体书", "chapter": 1,
                                                 "locator": "", "text": "beta shared", "para_ch": 1, "para_pi": 0}) or {}
        if cb.get("ok") is True:
            z0 = http_json("/api/library/export-v2", {"book_id": bid2, "format": "json"}) or {}
            dz = {}
            if z0.get("path"):
                try:
                    dz = json.load(open(z0["path"], encoding="utf-8"))
                except Exception:
                    dz = {}
            ok_zero = (z0.get("ok") is True and z0.get("count") == 0 and z0.get("shared_notes_status") == "ok"
                       and z0.get("shared_count", 0) >= 1 and dz.get("annotations") == [] and len(dz.get("shared_notes") or []) >= 1)
            zinfo = f"zero_local: count={z0.get('count')} status={z0.get('shared_notes_status')} shared={z0.get('shared_count')}"
        else:
            zinfo = f"beta capture failed: {cb}"
        write_notes_policy(policy_path, NOTES_CRED, ["book:" + bid])
    zu = http_json("/api/library/export-v2", {"book_id": bid, "format": "json"}) or {}
    write_notes_policy(policy_path, NOTES_CRED, ["book:some-other-book"])
    zu = http_json("/api/library/export-v2", {"book_id": bid, "format": "json"}) or {}
    docu = json.load(open(zu["path"], encoding="utf-8")) if zu.get("path") else {}
    ok_unauth = zu.get("ok") is True and zu.get("shared_notes_status") == "unauthorized" \
        and docu.get("shared_notes_status") == "unauthorized" and "shared_notes" not in docu
    write_notes_policy(policy_path, NOTES_CRED, ["book:" + bid])
    record("N-05.api-export-shared-failure-semantics", "PASS" if ok_zero and ok_unauth else "FAIL",
           f"{zinfo} | unauthorized_status={zu.get('shared_notes_status')} has_key={'shared_notes' in docu}",
           time.monotonic() - t0)

    # ── 共享回导保留「新建」能力（用户裁定 2026-11-28；API 腿，两 profile 同跑）：
    #    ① 已软删的 ID → 具名 trashed 回执、不经回导覆盖、不算错误；
    #    ② 空 Notes 库 + 合法备份 → 逐条 committed 且 note_id/正文/来源保留；
    #    ③ 备份里混入非法 ID → 该条具名拒绝、其余照常（ok=false + invalid 计数）。
    def imp_doc(doc_in, oc="skip", tag="x"):
        return http_json("/api/library/import-shared", {"book_id": bid, "payload": json.dumps(doc_in, ensure_ascii=False),
                                                        "on_conflict": oc, "operation_id": "n05." + tag + "." + str(time.time_ns()),
                                                        "attempt_id": "a1"}) or {}

    bk = json.loads(payload) if ok_exp else {}
    bk_items = bk.get("shared_notes") or []
    if bk_items and proc_ref is not None and NOTES_PROC[0] is not None:
        # ① 软删最旧一条
        victim = bk_items[-1]
        vnid = victim["note_id"]
        cur = note_get(vnid)
        http_json("/api/fp/note/delete", {"attempt_id": "n05td", "note_id": vnid, "expected_revision": cur.get("revision"),
                                          "operation_id": "n05.trash." + str(time.time_ns())})
        t0 = time.monotonic()
        z = imp_doc(bk, "skip", "trash")
        rec = next((x for x in (z.get("items") or []) if x.get("note_id") == vnid), {})
        v_after = note_get(vnid)
        others = [x for x in (z.get("items") or []) if x.get("note_id") != vnid]
        ok_tr = (z.get("ok") is True and z.get("trashed") == 1 and rec.get("status") == "trashed"
                 and v_after.get("state") == "trashed" and v_after.get("body") == cur.get("body")
                 and all(x.get("status") in ("duplicate", "committed") for x in others))
        record("N-05.api-import-shared-trashed-named", "PASS" if ok_tr else "FAIL",
               f"receipt={rec.get('status')} state_after={v_after.get('state')} body_kept={v_after.get('body') == cur.get('body')} others={[x.get('status') for x in others]}",
               time.monotonic() - t0)
        # ② 空 Notes 库恢复（换新数据目录重启 Notes 服务 = 夹具 setup）
        t_s = time.monotonic()
        kill_tree(NOTES_PROC[0])
        NOTES_PROC[0] = None
        old_data = os.path.join(out_dir, "notes-data")
        if os.path.isdir(old_data):
            os.replace(old_data, os.path.join(out_dir, "notes-data-before-restore"))
        NOTES_PROC[0], _lf2, _p2 = start_notes_service(args.auto_bin, out_dir)
        write_notes_policy(policy_path, NOTES_CRED, ["book:" + bid])
        setup("n05-notes-fresh-library", time.monotonic() - t_s)
        t0 = time.monotonic()
        z = imp_doc(bk, "skip", "restore")
        ok_restore = z.get("ok") is True and z.get("committed") == len(bk_items) and bool(bk_items)
        detail = []
        for it in bk_items:
            n = note_get(it["note_id"])
            src_bk = json.loads(it["source"]) if isinstance(it["source"], str) else it["source"]
            src_n = n.get("source") or {}
            if isinstance(src_n, str):
                src_n = json.loads(src_n)
            same = (n.get("note_id") == it["note_id"] and n.get("body") == it["body"] and n.get("state") == "active"
                    and all(src_n.get(k) == src_bk.get(k) for k in ("book_id", "quote", "title"))
                    and json.loads(src_n["locator"]["value"]) == json.loads(src_bk["locator"]["value"]))
            if not same:
                detail.append(it["note_id"])
            ok_restore = ok_restore and same
        record("N-05.api-import-shared-creates-missing", "PASS" if ok_restore else "FAIL",
               f"committed={z.get('committed')} of {len(bk_items)} ids_kept={not detail} mismatched={detail}", time.monotonic() - t0)
        # ③ 混入非法 ID
        t0 = time.monotonic()
        good = json.loads(json.dumps(bk_items[0], ensure_ascii=False))
        good["note_id"] = "ext-restore-0001"
        good["body"] = "外部键：备份里合法的新笔记"
        bad = json.loads(json.dumps(bk_items[0], ensure_ascii=False))
        bad["note_id"] = "n-1e3"
        bad["body"] = "非法形态"
        mx = json.loads(json.dumps(bk, ensure_ascii=False))
        mx["shared_notes"] = [good, bad]
        z = imp_doc(mx, "skip", "mixed")
        st = {x.get("note_id"): x.get("status") for x in (z.get("items") or [])}
        ext = note_get("ext-restore-0001")
        ok_mixed = (z.get("ok") is False and z.get("invalid") == 1 and st.get("n-1e3") == "invalid" and st.get("ext-restore-0001") == "committed"
                    and ext.get("body") == "外部键：备份里合法的新笔记"
                    and (note_get("n-1e3").get("note_id") in (None, "")))
        record("N-05.api-import-shared-mixed-ids", "PASS" if ok_mixed else "FAIL",
               f"receipts={st} invalid={z.get('invalid')} ext_body={ext.get('body')!r} bad_exists={bool(note_get('n-1e3').get('note_id'))}",
               time.monotonic() - t0)
    else:
        record("N-05.api-import-shared-trashed-named", "FAIL", "no shared backup available")
        record("N-05.api-import-shared-creates-missing", "FAIL", "no shared backup available")
        record("N-05.api-import-shared-mixed-ids", "FAIL", "no shared backup available")

    # ── 导出读回校验能抓住句柄数字串（复审 G-04）：故障注入 READER_TEST_EXPORT_FAULT=handle
    #    （测试专用钩子，默认不设）→ 导出必须具名失败且不留坏文件。应用带故障环境重启
    #    为夹具 setup。
    t_setup = time.monotonic()
    z_bad = {}
    if proc_ref is not None:
        kill_tree(proc_ref[0])
        NOTES_EXTRA["READER_TEST_EXPORT_FAULT"] = "handle"
        proc_ref[0] = spawn(args, out_dir, PROFILE["name"], "n05fault")
        NOTES_EXTRA.pop("READER_TEST_EXPORT_FAULT", None)
    setup("n05-fault-restart", time.monotonic() - t_setup)
    t0 = time.monotonic()
    z_bad = http_json("/api/library/export-v2", {"book_id": bid, "format": "json"}) or {}
    left = bool(z_bad.get("path")) and os.path.exists(z_bad["path"])
    ok_rb = z_bad.get("ok") is False and "read-back mismatch" in str(z_bad.get("message", "")) and not left
    record("N-05.api-export-readback-guard", "PASS" if ok_rb else "FAIL",
           f"ok={z_bad.get('ok')} msg={str(z_bad.get('message'))[:80]!r} bad_file_left={left}", time.monotonic() - t0)

    # ── Notes 服务故障：具名失败 + 本地边车零写。故障形态 = 应用启动时 Notes 即
    # 不可达（Notes 进程已停 + 指向未监听端口）：以该配置重启应用属夹具 setup，
    # 用例只计一次调用的断言段（实测刚被杀的端口上连接要 ~30s 才失败、从未监听
    # 的端口 ~2s——前者记为产品观察项，见计划）。
    t_entry = time.monotonic()
    t_setup = time.monotonic()
    ann_file = os.path.join(out_dir, "reader-data", "annotations", bid + ".json")
    h0 = sha256_file(ann_file)
    kill_tree(NOTES_PROC[0])
    NOTES_PROC[0] = None
    if proc_ref is not None:
        kill_tree(proc_ref[0])
        saved_daemon = NOTES_EXTRA.get("NOTES_DAEMON", "")
        NOTES_EXTRA["NOTES_DAEMON"] = "http://127.0.0.1:1"
        proc_ref[0] = spawn(args, out_dir, PROFILE["name"], "n05down")
        NOTES_EXTRA["NOTES_DAEMON"] = saved_daemon
    setup("n05-down-restart", time.monotonic() - t_setup)
    t0 = time.monotonic()
    cap = http_json("/api/fp/note/capture", {"attempt_id": "n05x", "operation_id": "n05.down.1",
                                             "book_id": bid, "quote": "山月", "chapter": 1,
                                             "locator": "", "text": "down", "para_ch": 1, "para_pi": 0}) or {}
    h1 = sha256_file(ann_file)
    ok_down = cap.get("ok") is False and "notes_unreachable" in json.dumps(cap) and h0 == h1
    record("N-05.api-notes-down-named", "PASS" if ok_down else "FAIL",
           f"code={cap.get('err_code')} hash_same={h0 == h1} total_incl_setup={time.monotonic() - t_entry:.1f}s",
           time.monotonic() - t0)

    # ── Notes 不可达时的导出/回导如实具名（复审 F-07）：导出 ok 但 shared_notes_status
    #    =unavailable 且文件不带 shared_notes 键；回导 notes_unreachable、零写。
    t0 = time.monotonic()
    zd = http_json("/api/library/export-v2", {"book_id": bid, "format": "json"}) or {}
    dd = {}
    if zd.get("path"):
        try:
            dd = json.load(open(zd["path"], encoding="utf-8"))
        except Exception:
            dd = {}
    idn = http_json("/api/library/import-shared", {"book_id": bid, "payload": payload, "on_conflict": "skip",
                                                   "operation_id": "n05.imp.down", "attempt_id": "a1"}) or {}
    h2 = sha256_file(ann_file)
    ok_down2 = (zd.get("ok") is True and zd.get("shared_notes_status") == "unavailable"
                and dd.get("shared_notes_status") == "unavailable" and "shared_notes" not in dd
                and idn.get("ok") is False and idn.get("err_code") == "notes_unreachable" and h2 == h0)
    record("N-05.api-export-import-down-named", "PASS" if ok_down2 else "FAIL",
           f"export_status={zd.get('shared_notes_status')} has_key={'shared_notes' in dd} import_code={idn.get('err_code')} hash_same={h2 == h0}",
           time.monotonic() - t0)


    # ── 界面（vue 轨）：Notes 不可达时回导**含共享条目**的备份 → 抽屉如实写明
    #    「Notes 服务不可达」，不显示「完成」（复审第 2 轮观察项；vm 轨具名 SKIP）。
    if PROFILE["name"] == "vue" and ui is not None and proc_ref is not None and ok_exp:
        page = ui.page
        bpath = os.path.join(out_dir, "backup-with-shared.json")
        with open(bpath, "w", encoding="utf-8") as f:
            f.write(payload)
        try:
            if not page.get_by_role("button", name="导出", exact=True).first.is_visible():
                page.get_by_text("✎ 注释", exact=True).first.click()
                page.wait_for_timeout(800)
        except Exception:
            pass
        t0 = time.monotonic()
        shown = False
        try:
            page.get_by_placeholder("导出文件路径").fill(bpath)
            page.get_by_role("button", name="导入（冲突跳过）", exact=True).click()
            page.wait_for_function("() => [...document.querySelectorAll('span')].some(s => s.textContent.trim().indexOf('共享回导') >= 0)", timeout=20000)
            shown = True
        except Exception:
            shown = False
        txt = [t for t in page.evaluate("() => [...document.querySelectorAll('span')].map(s => s.textContent.trim())") if "共享回导" in t]
        note_txt = txt[0] if txt else ""
        h3 = sha256_file(ann_file)
        ok_ui_down = shown and "Notes 服务不可达" in note_txt and "完成" not in note_txt and h3 == h0
        record("N-04.vue-import-down-note", "PASS" if ok_ui_down else "FAIL",
               f"shown={shown} note={note_txt[:120]!r} hash_same={h3 == h0}", time.monotonic() - t0)
    elif PROFILE["name"] == "vm":
        record("N-04.vm-import-down-note", "SKIP",
               "平台边界：-r vm 为 iced 原生窗口、无浏览器引擎（doc-surface 默认不编译，无 CDP 通道）——同 adapter/命令链由 vue profile 覆盖")
    else:
        record("N-04.vue-import-down-note", "FAIL", "no shared backup / page unavailable")


def n03_vue(ui, page, bid, out_dir):
    """N-03（vue 轨）：检索选项——界面真实输入 → 「共 N 处」↔ 独立 search-v2 API。"""
    page.get_by_text("🔍 搜索", exact=True).first.click()
    box = page.locator("input[placeholder*='关键词']")
    box.wait_for(state="visible", timeout=10000)

    PRESSED = "(name) => { const b = [...document.querySelectorAll('button')].filter(x => x.textContent.trim() === name)[0]; return !!b && !b.classList.contains('bg-muted') }"
    NOTE = "(() => { const t = [...document.querySelectorAll('span')].map(s => s.textContent.trim()); if (t.includes('搜索中…')) return 'busy'; return t.find(x => x.indexOf('共 ') === 0) || (t.includes('无结果') ? '无结果' : '') })()"

    def ui_search(q, case=None, word=None, ch_from=None, ch_to=None):
        """真实输入 → 搜索 → 等到新一次结果：先确认离开 busy，再读计数。"""
        box.fill("")
        box.fill(q)
        if case is not None and page.evaluate(PRESSED, "Aa 区分大小写") != bool(case):
            page.get_by_role("button", name="Aa 区分大小写", exact=True).click()
        if word is not None and page.evaluate(PRESSED, "整词") != bool(word):
            page.get_by_role("button", name="整词", exact=True).click()
        page.wait_for_timeout(200)
        if ch_from is not None:
            page.get_by_placeholder("起", exact=True).fill(str(ch_from))
            page.get_by_placeholder("止", exact=True).fill(str(ch_to))
        else:
            page.get_by_placeholder("起", exact=True).fill("")
            page.get_by_placeholder("止", exact=True).fill("")
        page.get_by_role("button", name="搜索", exact=True).click()
        page.wait_for_function("(expr) => eval(expr) === 'busy'", arg=NOTE, timeout=10000)
        page.wait_for_function("(expr) => { const v = eval(expr); return v !== '' && v !== 'busy' }", arg=NOTE, timeout=60000)
        return ui_total_or_zero(page)

    api = lambda path, body: http_json(path, body)
    t_w = time.monotonic()
    for ch in range(1, 11):
        http_json("/api/library/search-v2", {"book_id": bid, "query": "山月", "match_case": 0, "whole_words": 0,
                                             "ch_from": ch, "ch_to": ch, "offset": 0, "limit": 1})
    setup("search-warmup", time.monotonic() - t_w)
    # contains（第 1 章）：界面计数 = API 全量 = 结果行数
    t0 = time.monotonic()
    got = ui_search("重复句", word=0, case=0, ch_from=1, ch_to=1)
    want = sr(lambda path, body: http_json(path, body), book_id=bid, query="重复句", ch_from=1, ch_to=1)["total"]
    hit_rows = page.evaluate("() => [...document.querySelectorAll('span')].filter(s => /^第 \\d+ 章 · ¶\\d+/.test(s.textContent.trim())).length")
    record("N-03.vue-contains", "PASS" if got == want and hit_rows == want else "FAIL", f"ui={got} api={want} rows={hit_rows}", time.monotonic() - t0)
    # 整词：汉字连续串内部命中不计（无分词，T-01 冻结）；标点/空白界定的词仍命中
    t0 = time.monotonic()
    got = ui_search("重复句", word=1, ch_from=1, ch_to=1)
    want = sr(lambda path, body: http_json(path, body), book_id=bid, query="重复句", whole_words=1, ch_from=1, ch_to=1)["total"]
    # 正例：标题行「第一章 山月」——前为空格、后为行尾，计整词
    got2 = ui_search("山月", word=1, ch_from=1, ch_to=1)
    want2 = sr(lambda path, body: http_json(path, body), book_id=bid, query="山月", whole_words=1, ch_from=1, ch_to=1)["total"]
    record("N-03.vue-wholeword", "PASS" if got == want == 0 and got2 == want2 and want2 >= 1 else "FAIL",
           f"重复句 ui={got} api={want} (expect 0 inside Han run) | 山月 ui={got2} api={want2} (expect >=1, space/line-end bounded)", time.monotonic() - t0)
    # 大小写开关：界面结果随开关变化并与 API 一致
    t0 = time.monotonic()
    lo = ui_search("const", case=0, ch_from=1, ch_to=1)
    hi = ui_search("CONST", case=0, ch_from=1, ch_to=1)
    cs = ui_search("CONST", case=1, ch_from=1, ch_to=1)
    want_lo = sr(lambda path, body: http_json(path, body), book_id=bid, query="const", ch_from=1, ch_to=1)["total"]
    record("N-03.vue-matchcase", "PASS" if lo == hi == want_lo and lo >= 1 and cs == 0 else "FAIL",
           f"const={lo} CONST(fold)={hi} CONST(exact)={cs} api={want_lo}", time.monotonic() - t0)
    # 章域：第 1 章 + 第 2 章 = 1..2 全域
    t0 = time.monotonic()
    a1 = ui_search("山月", ch_from=1, ch_to=1)
    a2 = ui_search("山月", ch_from=2, ch_to=2)
    a12 = ui_search("山月", ch_from=1, ch_to=2)
    record("N-03.vue-chapter-range", "PASS" if min(a1, a2, a12) >= 0 and a1 + a2 == a12 and a12 > 0 else "FAIL", f"ch1={a1} ch2={a2} ch1-2={a12}", time.monotonic() - t0)
    # 跳转命中：点第 2 章的命中 → 路由到第 2 章（语料第 2 章含"潮声"与否由 API 预检）
    t0 = time.monotonic()
    jump_q = None
    for cand in ("潮声", "山月", "第二章", "的"):
        if sr(lambda path, body: http_json(path, body), book_id=bid, query=cand, ch_from=2, ch_to=2)["total"] > 0:
            jump_q = cand
            break
    jumped = False
    if jump_q:
        ui_search(jump_q, ch_from=2, ch_to=2)
        row = page.locator("span", has_text=re.compile(r"^第 2 章 · ¶\d+")).first
        if row.count() > 0:
            row.click()
            page.wait_for_timeout(2500)
            jumped = "/chapter/2" in page.url
    record("N-03.vue-jump", "PASS" if jumped else "FAIL", f"q={jump_q} url=...{page.url[-24:]}", time.monotonic() - t0)
    # 分页/逐命中次序（独立 API oracle；界面固定 50/页，语料不足一页——如实以 API 腿覆盖分页语义）
    t0 = time.monotonic()
    rng = dict(ch_from=1, ch_to=1)
    q_all = sr(lambda path, body: http_json(path, body), book_id=bid, query="的", **rng)
    p1 = sr(lambda path, body: http_json(path, body), book_id=bid, query="的", limit=3, **rng)
    p2 = sr(lambda path, body: http_json(path, body), book_id=bid, query="的", limit=3, offset=3, **rng)
    keys = lambda r: [(x["chapter_number"], x["para_idx"], x["start"]) for x in r["results"]]
    ok = (q_all["total"] >= 6 and keys(p1) == keys(q_all)[:3] and keys(p2) == keys(q_all)[3:6]
          and p1["next_offset"] == 3 and p2["total"] == q_all["total"])
    record("N-03.vue-paging-api", "PASS" if ok else "FAIL", f"total={q_all['total']} p1={keys(p1)} p2={keys(p2)} next={p1['next_offset']}", time.monotonic() - t0)
    page.get_by_text("🔍 搜索", exact=True).first.click()   # 收起检索抽屉
    page.wait_for_timeout(400)


def n04_vue(ui, page, bid, out_dir, ann_file):
    """N-04（vue 轨）：三格式导出 + 回导（界面真实输入 → 文件/API 读回）。"""
    page.get_by_text("✎ 注释", exact=True).first.click()
    page.wait_for_timeout(800)
    before = http_json("/api/library/annotations?book_id=" + bid)["annotations"]
    n0 = len(before)

    def export_as(fmt_btn):
        page.get_by_role("button", name=fmt_btn, exact=True).click()
        page.get_by_role("button", name="导出", exact=True).click()
        wait_note(page, ["已导出 "])
        txt = ui_text(page, "已导出 ")[0]
        return txt.split(" → ")[-1].strip(), txt

    # TXT
    t0 = time.monotonic()
    path_txt, note = export_as("TXT")
    body_txt = open(path_txt, encoding="utf-8").read() if path_txt and os.path.exists(path_txt) else ""
    ok = path_txt.endswith(".txt") and all(a["annotation_id"] in body_txt and a["quote"].split("\n")[0][:8] in body_txt for a in before)
    record("N-04.vue-export-txt", "PASS" if ok else "FAIL", f"{note[:80]} bytes={len(body_txt)}", time.monotonic() - t0)
    # JSON
    t0 = time.monotonic()
    path_json, note = export_as("JSON")
    doc = json.load(open(path_json, encoding="utf-8")) if path_json and os.path.exists(path_json) else {}
    ids_doc = [a["annotation_id"] for a in doc.get("annotations", [])]
    ok = (doc.get("schema") == "reader-annotations-export" and doc.get("version") == 1 and doc.get("book", {}).get("book_id") == bid
          and ids_doc == [a["annotation_id"] for a in before])
    record("N-04.vue-export-json", "PASS" if ok else "FAIL", f"{note[:80]} schema={doc.get('schema')} n={len(ids_doc)}", time.monotonic() - t0)
    # MD（形态同旧导出：标题/书目 ID/来源指纹/annotation_id）
    t0 = time.monotonic()
    path_md, note = export_as("MD")
    md = open(path_md, encoding="utf-8").read() if path_md and os.path.exists(path_md) else ""
    ok = path_md.endswith(".md") and ("# " in md) and ("书目 ID：" + bid) in md and "来源指纹：" in md and all(("annotation_id: " + a["annotation_id"]) in md for a in before)
    record("N-04.vue-export-md", "PASS" if ok else "FAIL", f"{note[:80]}", time.monotonic() - t0)

    # 回导：界面删除一条 → 回导（冲突跳过）→ 该 ID 恢复
    # 计时口径：仅「点击导入 → 出现结果提示」；删除与填路径为 setup。
    victim = before[-1]
    card = page.locator("div.rounded-lg.border", has_text=victim["comment"] or "zz-none")
    if card.count() == 0:
        card = page.locator("div.rounded-lg.border", has_text=victim["quote"][:6]).first
    card.get_by_role("button", name="删除", exact=True).click()
    page.wait_for_selector("text=已删除", timeout=10000)
    left = http_json("/api/library/annotations?book_id=" + bid)["annotations"]
    page.get_by_placeholder("导出文件路径").fill(path_json)

    def do_import(label):
        """点击导入 → 见「导入中…」→ 等其消失 → 读提示文本（同一元素复用，标记法无效）。"""
        page.get_by_role("button", name=label, exact=True).click()
        t = time.monotonic()
        try:
            page.wait_for_function("() => [...document.querySelectorAll('span')].some(s => s.textContent.trim() === '导入中…')", timeout=10000)
        except Exception:
            pass
        page.wait_for_function("() => { const t = [...document.querySelectorAll('span')].map(s => s.textContent.trim()); return !t.includes('导入中…') && t.some(x => x.indexOf('已导入 ') === 0 || x.indexOf('导入被拒绝') === 0 || x.indexOf('导入失败') === 0) }", timeout=60000)
        dt = time.monotonic() - t
        notes = page.evaluate("() => [...document.querySelectorAll('span')].map(s => s.textContent.trim()).filter(t => t.indexOf('已导入 ') === 0 || t.indexOf('导入被拒绝') === 0 || t.indexOf('导入失败') === 0)")
        return bool(notes), dt, (notes or ["?"])[0]

    ok, dt, note = do_import("导入（冲突跳过）")
    after = http_json("/api/library/annotations?book_id=" + bid)["annotations"]
    back = [a for a in after if a["annotation_id"] == victim["annotation_id"]]
    good = ok and len(left) == n0 - 1 and len(back) == 1 and back[0]["quote"] == victim["quote"] and back[0].get("style") == victim.get("style") and len(after) == n0
    record("N-04.vue-import-restore", "PASS" if good else "FAIL", f"{note[:90]} n={len(after)}", dt)
    # 冲突：同 ID 改评论 → 跳过（不变）→ 覆盖（评论变、ID/锚不变）
    d2 = json.loads(open(path_json, encoding="utf-8").read())
    tgt = next(a for a in after if a["annotation_id"] != victim["annotation_id"])
    for a in d2["annotations"]:
        if a["annotation_id"] == tgt["annotation_id"]:
            a["comment"] = "界面覆盖后的评论"
    p2 = os.path.join(out_dir, "conflict.json")
    with open(p2, "w", encoding="utf-8") as f:
        json.dump(d2, f, ensure_ascii=False)
    page.get_by_placeholder("导出文件路径").fill(p2)
    ok1, dt1, note1 = do_import("导入（冲突跳过）")
    kept = [a for a in http_json("/api/library/annotations?book_id=" + bid)["annotations"] if a["annotation_id"] == tgt["annotation_id"]][0]
    ok2, dt2, note2 = do_import("导入（冲突覆盖）")
    rep_ = [a for a in http_json("/api/library/annotations?book_id=" + bid)["annotations"] if a["annotation_id"] == tgt["annotation_id"]][0]
    good = (ok1 and ok2 and kept["comment"] == tgt["comment"] and "冲突 1 条" in note1
            and rep_["comment"] == "界面覆盖后的评论" and rep_["quote"] == tgt["quote"] and "已导入 1 条" in note2)
    record("N-04.vue-import-conflict", "PASS" if good else "FAIL", f"skip: {note1[:60]} | replace: {note2[:60]}", max(dt1, dt2))
    # 拒绝：伪造 quote 的文件 → 界面具名拒绝 → 计数与文件 hash 不变
    h0 = sha256_file(ann_file)
    d3 = json.loads(open(path_json, encoding="utf-8").read())
    d3["annotations"][0]["quote"] = "这句原文里并不存在"
    p3 = os.path.join(out_dir, "forged.json")
    with open(p3, "w", encoding="utf-8") as f:
        json.dump(d3, f, ensure_ascii=False)
    n_before = len(http_json("/api/library/annotations?book_id=" + bid)["annotations"])
    page.get_by_placeholder("导出文件路径").fill(p3)
    ok3, dt3, note3 = do_import("导入（冲突跳过）")
    h1 = sha256_file(ann_file)
    n_after = len(http_json("/api/library/annotations?book_id=" + bid)["annotations"])
    record("N-04.vue-import-reject", "PASS" if ok3 and "未写入" in note3 and h1 == h0 and n_after == n_before else "FAIL",
           f"{note3[:100]} hash_same={h1 == h0} n={n_before}->{n_after}", dt3)

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--profile", choices=["vue", "vm"], required=True)
    ap.add_argument("--auto-bin", required=True)
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--only", default="")
    ap.add_argument("--keep", action="store_true")
    args = ap.parse_args()
    only = {x.strip() for x in args.only.split(",") if x.strip()}
    out_dir = os.path.abspath(args.out_dir)
    if os.path.isdir(out_dir) and not args.keep:
        shutil.rmtree(out_dir, ignore_errors=True)
    os.makedirs(os.path.join(out_dir, "reader-data"), exist_ok=True)
    ver = subprocess.run([args.auto_bin, "--version"], capture_output=True, text=True).stdout.strip()

    proc_ref = [None]
    notes_proc = [None]
    pw = None
    try:
        # NOTES-008 前置：起**预置的** Notes 后端 exe（debug 构建；缺失=具名准备失败，
        # 不在测试内构建——复审 F-10）与传输垫片；注入 daemon（经垫片）/cred。
        try:
            notes_proc[0], _notes_logf, _policy = start_notes_service(args.auto_bin, out_dir)
        except PrepFailed as e:
            record("N-05.prep-notes-exe", "env_fail", str(e))
            raise
        NOTES_PROC[0] = notes_proc[0]
        if not start_shim(out_dir):
            record("N-05.prep-notes-shim", "env_fail", "transport shim did not come up on %d" % SHIM_PORT)
            raise PrepFailed("PREP_MISSING: notes transport shim")
        NOTES_EXTRA["NOTES_DAEMON"] = f"http://127.0.0.1:{SHIM_PORT}"
        NOTES_EXTRA["NOTES_FP_CRED"] = NOTES_CRED
        proc_ref[0] = spawn(args, out_dir, args.profile, "main")
        # 后端断言集（样式/版本/身份、检索 v2、导出/回导）——vue/vm 同跑（后端同为 VM 服务）。
        from notebook_interop_api import run_api_legs
        t_api = time.monotonic()
        run_api_legs(http_json, os.path.join(out_dir, "reader-data"), record)
        setup("api-legs", time.monotonic() - t_api)
        # 语料（product-alpha.epub）与锚核验对照腿
        corpus = os.path.join(out_dir, "corpus")
        subprocess.run([sys.executable, os.path.join(HERE, "gen_product_corpus.py"), "--out-dir", corpus],
                       check=True, capture_output=True, timeout=300)
        from notebook_interop_api import run_anchor_legs
        t_anchor = time.monotonic()
        run_anchor_legs(http_json, record, os.path.join(corpus, "product-alpha.epub"))
        # READER-011 第 4 轮 R3-01：引擎形态 CFI（[id] 断言/文本断言/行内/字符引用/无 head）
        # 的正样本与「断言不符」反例——两 profile 同跑。
        from notebook_cfi_rich import run_api_legs as run_cfirich_api
        run_cfirich_api(http_json, record, os.path.join(corpus, "cfi-rich.epub"))
        setup("anchor-legs", time.monotonic() - t_anchor)
        PROFILE["name"] = args.profile
        if args.profile == "vm":
            # vm 轨（`-r vm`）= iced 原生窗口，**不含浏览器**：auto-ui-runtime 的
            # doc-surface（wry/WebView2）模块由 `doc-surface` 特性门控，默认构建不
            # 编译（全仓无启用方），因此不存在 CDP 通道；EPUB 引擎（foliate）只能在
            # 浏览器里运行，引擎面界面腿在原生窗口内无对应能力。这是平台边界，
            # 非调试口问题——界面腿具名 SKIP，后端断言两 profile 同跑，界面由 vue
            # 轨覆盖同一 adapter/命令链。
            reason = ("平台边界：-r vm 为 iced 原生窗口、无浏览器引擎（doc-surface 默认不编译，"
                      "无 CDP 通道）——同 adapter/命令链由 vue profile 覆盖")
            for leg in ("create", "intersect", "crosspara", "reflow", "cold", "delete", "noresurrect", "negcontrol", "selbar",
                        "style-edit-overlay"):
                record(f"N-01.vm-{leg}", "SKIP", reason)
            # 第 4 轮 R3-01 的 cfi-rich 界面腿逐条具名 SKIP（14 例真实拖选 + 每本书的回访/本地回导/
            # 共享回导 + 全书汇总；后端断言 N-01.api-cfirich-* 在 vm 轨同跑）
            import gen_product_corpus as _gv
            import notebook_cfi_rich as _cv
            for _leg in _cv.vue_leg_names(_gv):
                record(f"N-01.vm-cfirich-{_leg}", "SKIP", reason + "；cfi-rich 界面腿")
            for leg in ("save", "autosave", "conflict", "preview", "draft-on-close", "source-deleted", "cold",
                        "rebase-submit", "inflight-typing", "inflight-reopen", "inflight-reload", "inflight-switch-back", "late-ack-switch", "late-conflict-receipt", "late-conflict-recovery", "transport-fail", "conflict-reopen", "tags", "delete-restore", "ckpt-matrix"):
                record(f"N-02.vm-{leg}", "SKIP", reason)
            # R3-02 状态矩阵的具名边界：36 格 = 槽位{saving,saving_more,dirty} × 离开{close,switch,reload}
            # × 迟到{success,conflict,transport} × 外部修改{yes,no} 的全部可达组合（vue 轨逐格成账）。
            import notebook_checkpoint_matrix as _mx
            for _slot, _leave, _late, _ext in _mx.all_cells():
                record(f"N-02.vm-ckpt-{_slot}-{_leave}-{_late}" + ("-ext" if _ext else ""), "SKIP", reason + "；矩阵格")
            for leg in ("contains", "wholeword", "matchcase", "chapter-range", "jump", "paging-api", "crossbook-search"):
                record(f"N-03.vm-{leg}", "SKIP", reason)
            for leg in ("export-txt", "export-json", "export-md", "import-restore", "import-conflict", "import-reject",
                        "import-shared-summary"):
                record(f"N-04.vm-{leg}", "SKIP", reason)
            # N-05 是 API 腿（两 profile 同跑）：导入语料取 book_id，前件由代理捕获。
            vm_corpus = os.path.join(out_dir, "corpus")
            subprocess.run([sys.executable, os.path.join(HERE, "gen_product_corpus.py"),
                            "--out-dir", vm_corpus], check=True, capture_output=True, timeout=300)
            vr = http_json("/api/library/import", {"path": os.path.join(vm_corpus, "product-alpha.epub"),
                                                   "author": "", "force": False}) or {}
            vbid = vr.get("book_id") or vr.get("existing_id") or ""
            if vbid:
                n05_api(None, vbid, out_dir, os.path.join(out_dir, "fp-policy.json"), args, proc_ref)
            else:
                record("N-05.vm-import", "env_fail", f"corpus import failed: {vr}")
        else:
            from playwright.sync_api import sync_playwright
            pw = sync_playwright().start()

            def connect():
                browser = pw.chromium.launch(headless=True)
                # 剪贴板读写授权（选区浮条「复制」腿读回；headless 默认拒绝）。
                ctx = browser.new_context(viewport={"width": 1200, "height": 800},
                                          permissions=["clipboard-read", "clipboard-write"])
                page = ctx.new_page()
                return page
            n01_vue(args, out_dir, proc_ref, connect)
    except Exception:
        # 夹具/驱动异常必须显式成账——不得被收尾的 sys.exit 吞掉。
        import traceback
        traceback.print_exc()
        record("N-01.vue-harness", "FAIL", "harness exception: " + traceback.format_exc().strip().splitlines()[-1][:200])
    finally:
        set_shim()
        stop_shim()
        if notes_proc[0] is not None:
            kill_tree(notes_proc[0])
        if pw is not None:
            try:
                pw.stop()
            except Exception:
                pass
        kill_tree(proc_ref[0])
        code = max(aggregate(only), 1 if any(r["case"].endswith("-harness") and r["outcome"] == "FAIL" for r in RECORDS) else 0)
        with open(os.path.join(out_dir, "summary.json"), "w", encoding="utf-8") as f:
            json.dump({"profile": args.profile, "auto_version": ver, "records": RECORDS, "setups": SETUPS,
                       "exit": code}, f, ensure_ascii=False, indent=2)
        print(f"EXIT {code}")
        sys.exit(code)


if __name__ == "__main__":
    main()
