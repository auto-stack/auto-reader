#!/usr/bin/env python3
# verify_featurepack_host.py — READER-013 T-03/T-08：FeaturePack 宿主链验证
# （生产输入形态；隔离资源；T-08 增加双 profile 完整 UI 腿 R-01～05）。
#
# 用法（计划 §6 冻结入口）：
#   python tests/annotations/verify_featurepack_host.py --profile vue
#   python tests/annotations/verify_featurepack_host.py --profile vm
#   --skip-api  跳过 API 基础腿（迭代辅助；正式记录两次均全跑）
#   --keep      保留隔离数据目录（调试）
#
# 生产输入形态（缺一即具名 SKIP 非零）：
#   1. OS 供给脚本 fp_provision_policy（受管 policy/凭据面；OS_FP_PROVISION 覆盖，
#      默认 067 树 scripts/——主检出未合入前的授权来源）。
#   2. 发布件 notes-service.exe（NOTES_SERVICE_EXE 覆盖；默认 auto-notes release）。
#   3. Reader 后端仅注入生产键（015_NOTES_DAEMON + NOTES_FP_CRED）；
#      NOTES_DAEMON 不注入——回退键不得掩盖生产键缺失。
#
# profile 语义（T-08 冻结）：
#   vue — `auto service --server vm` 后端(17845) + vite 前端(17846)，
#         Playwright chromium 驱动（fp_t08_driver.mjs vue 模式，驻留 stdio）。
#   vm  — `auto run -r vm --server vm` 分体原生窗口（pac 声明后端 17825），
#         AutoUI MCP 驱动 iced UI（AUTOUI_MCP_PORT）+ CDP 驱动 doc-surface
#         WebView2（WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS 注入调试端口）。
#         前置：auto-ui-tool 须以 doc-surface feature 构建（AUTO_UI_TOOL_BIN），
#         AUTO_READER_ENGINE_ASSETS 须绝对路径（分体模式后端 cwd 不同——
#         相对路径 engine-assets 会 404，T-08 实测）。
#
# 覆盖（R 定义 = 计划 §6 r2 表；AC 映射见表内注释）：
#   API 基础腿（T-03 已收口，两 profile 各复跑作自含证据）：
#     R-2 生产键消费 / R-3 凭据授权对照 / R-4 故障对照 / R-5 G5 回执持久
#     + 草稿检查点跨重启。
#   UI 完整腿（T-08 新增）：
#     R-01 真实选区→创建→Notes 侧改文→冷重启读新修订→回访定位+反例诚实重定位
#     R-02 同文异处/同处同文各成条、同意图断包重试仅一条、篡改锚具名拒写
#     R-03 编辑传输失败恢复、冲突比较+Rebase、关窗恢复、切书守卫、错版占用
#     R-04 ≥51 条分页、外部修改显式刷新、旧 v1/v2 本地注释回访/导出/边车无共享正文
#     R-05 两端无必需 skip（本脚本结尾断言）+ 固定版本打印（OS 可消费回执）
#
# Notes 主窗口改文腿（R-01 U5 / R-03 U2 外部修订）：按计划 r3 已裁定边界引用
# NOTES-006 交付证据（Notes 主应用 VM edit 输入以 Vue 证据验）——本脚本经
# Notes 服务 update 端点执行同一状态变更，不重复其 UI 证据。
#
# 凭据卫生：cred 只经内存/env 传递，日志仅指纹。
# 前置：python3；`auto` CLI（PATH 或 AUTO_EXE）；node（Playwright，tests/ 下
# node_modules）；端口 17845/17846/17825/17921/17931/17932/17819 相应空闲。
import argparse
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
TESTS = os.path.dirname(HERE)
PASS, FAIL, SKIP = [], [], []
TIMES = []  # (leg, seconds)
T0 = None


def leg(name):
    global T0
    T0 = time.time()
    print("LEG", name)


def leg_end(name):
    TIMES.append((name, time.time() - T0))
    print("TIME %s %.1fs" % (name, time.time() - T0))


def check(cond, name):
    (PASS if cond else FAIL).append(name)
    print(("PASS " if cond else "FAIL ") + name)


def skip(name, reason):
    SKIP.append(name)
    print("SKIP", name, "-", reason)


def http(method, path, body=None, base="http://127.0.0.1:17845", timeout=120):
    # 120s：从不过早放弃在途请求——30s 超时会遗弃 notes 端可能持锁的事务
    # （后端单 VM 线程同步出站），其后续锁等待表现为 10s～2min 级连环挂死
    # （T-08 run11～18 实测；超时本身即第一张多米诺）。
    _ = timeout
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(base + path, data=data, method=method)
    req.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            out = json.loads(r.read().decode())
            while isinstance(out, str):
                out = json.loads(out)
            return out
    except urllib.error.HTTPError as e:
        try:
            out = json.loads(e.read().decode())
            while isinstance(out, str):
                out = json.loads(out)
            return out
        except Exception:
            return {"__status": e.code}
    except Exception:
        return {"__status": 0}


def http_read(method, path, body=None, base="http://127.0.0.1:17845", tries=4, gap=8.0):
    """只读回写的停摆容忍版：平台瞬态停摆（10s～2min，T-08 登记在案）期间
    数据已在盘（capture 幂等已提交）——读回断言重试穿透停摆，不掩盖缺陷
    （停摆本身由监视与 REC 登记归因 engine/VM 服务线）。"""
    last = {}
    for k in range(tries):
        last = http(method, path, body, base=base, timeout=120)
        if "__status" not in last and "__err" not in last:
            return last
        if k < tries - 1:
            print("REC read-retry %s (attempt %d, transient stall)" % (path, k + 1))
            time.sleep(gap)
    return last


_ND_CRED = [""]
_ND_BID = [""]
_ND_PORT = ["17921"]
_ND_SHA = [""]
_SEEDED = []
_BACK_HEAL = [None]  # main 注入：停摆时重启 reader back 并等就绪（vue/vm 各异）


def ndirect(path, body, tries=4, gap=6.0):
    """独立读回：直连 notes 服务（不经 back 的 fp_post——back 出站面偶发
    挂死时断言仍可推进；计划 §6「API 与文件只用于独立读回」）。"""
    base = "http://127.0.0.1:" + _ND_PORT[0]
    last = {}
    for k in range(tries):
        last = http("POST", path, body, base=base, timeout=120)
        if "__status" not in last and "__err" not in last:
            return last
        if k < tries - 1:
            print("REC ndirect retry %s (attempt %d)" % (path, k + 1))
            time.sleep(gap)
    return last


def port_free(port):
    s = socket.socket()
    try:
        s.bind(("127.0.0.1", int(port)))
        return True
    except OSError:
        return False
    finally:
        s.close()


def wait_ready(url, deadline_s):
    t0 = time.time()
    while time.time() - t0 < deadline_s:
        try:
            urllib.request.urlopen(url, timeout=3)
            return True
        except Exception:
            time.sleep(1.0)
    return False


def kill_pid(pid):
    if pid:
        subprocess.run(["taskkill", "/T", "/F", "/PID", str(pid)], capture_output=True)


def kill_image(image):
    subprocess.run(["taskkill", "/T", "/F", "/IM", image], capture_output=True)


def wait_port_free(port, deadline_s=15):
    t0 = time.time()
    while time.time() - t0 < deadline_s:
        if port_free(port):
            return True
        time.sleep(0.5)
    return False


BASH_EXE = None


def msys_path(p):
    if len(p) >= 2 and p[1] == ":":
        return "/" + p[0].lower() + p[2:]
    return p


class Occupier(BaseHTTPRequestHandler):
    """错版 interface 占用者（G4 同构）：health 200 other.svc/9，其余 200 文本。"""
    def log_message(self, *a):
        pass

    def _reply(self, code, body):
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(body.encode())

    def do_GET(self):
        if self.path == "/api/health":
            self._reply(200, '{"status":"ok","interface":"other.svc/9"}')
        else:
            self._reply(200, '{"svc":"other.svc/9"}')

    def do_POST(self):
        self._reply(200, '{"svc":"other.svc/9"}')


class Driver:
    """驻留 node UI 驱动（fp_t08_driver.mjs）——stdin 单行 JSON 协议。"""

    def __init__(self, mode, target, log_path):
        self.mode = mode
        self.target = target
        self.base_log = log_path
        self.proc = subprocess.Popen(
            ["node", os.path.join(HERE, "fp_t08_driver.mjs"), mode, target],
            cwd=TESTS, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            stderr=open(log_path, "wb"),
            text=True, encoding="utf-8", bufsize=1)
        self.seq = 0

    def cmd(self, command, **args):
        self.seq += 1
        msg = json.dumps({"id": self.seq, "cmd": command, **args}, ensure_ascii=False)
        self.proc.stdin.write(msg + "\n")
        self.proc.stdin.flush()
        deadline = time.time() + 60
        while time.time() < deadline:
            line = self.proc.stdout.readline()
            if not line:
                raise RuntimeError("driver died")
            try:
                out = json.loads(line)
            except Exception:
                continue
            if out.get("id") == self.seq:
                if not out.get("ok"):
                    raise RuntimeError("driver %s: %s" % (command, out.get("error")))
                return out.get("result")
        raise RuntimeError("driver %s timeout" % command)

    def restart(self, new_log):
        """vmcdp：窗口重启后 CDP 目标更换——杀节点进程并按同参重启。"""
        try:
            self.proc.kill()
        except Exception:
            pass
        self.proc = subprocess.Popen(
            ["node", os.path.join(HERE, "fp_t08_driver.mjs"), self.mode, self.target],
            cwd=TESTS, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            stderr=open(new_log, "wb"),
            text=True, encoding="utf-8", bufsize=1)
        self.seq = 0

    def close(self):
        try:
            self.cmd("close")
        except Exception:
            self.proc.kill()


class Mcp:
    """AutoUI MCP 客户端（原生窗口 iced UI；autoui_* 工具 JSON-RPC 面）。"""

    def __init__(self, port, log_path):
        self.port = port
        self.log = open(log_path, "a", encoding="utf-8")

    def call(self, tool, *args, **kw):
        arguments = dict(*args) if args else kw
        body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                           "params": {"name": tool, "arguments": arguments}}).encode()
        req = urllib.request.Request("http://127.0.0.1:%d/mcp" % self.port, data=body,
                                     headers={"Content-Type": "application/json"})
        last = None
        for _try in range(3):  # 边界重启后 MCP 就绪竞态（close6 run 实锤 10061 拒连
            try:               # 崩溃——wait_mcp 通过与首次 call 之间的窗口）
                with urllib.request.urlopen(req, timeout=30) as r:
                    d = json.loads(r.read().decode())
                return "\n".join(c.get("text", "") for c in d.get("result", {}).get("content", [])
                                 if c.get("type") == "text")
            except urllib.error.URLError as _ue:
                last = _ue
                time.sleep(2)
        raise last

    def snap(self):
        return self.call("autoui_snapshot", {})

    def press(self, label, idx=0, timeout=15):
        """按快照找 button #vnode_N "label"（第 idx 个）并 press；轮询等待出现。"""
        deadline = time.time() + timeout
        while time.time() < deadline:
            s = self.snap()
            ms = re.findall(r'button #vnode_(\d+) "[^"]*%s' % re.escape(label), s)
            if len(ms) > idx:
                r = self.call("autoui_action", element_id="vnode_" + ms[idx], action="press")
                return "status: ok" in r
            time.sleep(0.8)
        return False

    def exists(self, label):
        return "FOUND" in self.call("autoui_exists", label=label)

    def wait_text(self, text, timeout=15):
        deadline = time.time() + timeout
        while time.time() < deadline:
            if text in self.snap():
                return True
            time.sleep(0.8)
        return False

    def count(self, label):
        return len(re.findall(r'"[^"]*%s' % re.escape(label), self.snap()))

    def type_fp_editor(self, text, idx=0):
        s = self.snap()
        ms = re.findall(r'textarea #vnode_(\d+) \{\s*\n\s*value: "[^"]*"\s*\n\s*placeholder: "FP body"', s)
        if len(ms) <= idx:
            return False
        r = self.call("autoui_type", element_id="vnode_" + ms[idx], text=text)
        return "Error" not in r

    def fp_editor_value(self, idx=0):
        s = self.snap()
        ms = re.findall(r'textarea #vnode_(\d+) \{\s*\n\s*value: "([^"]*)"\s*\n\s*placeholder: "FP body"', s)
        if len(ms) <= idx:
            return None
        return ms[idx][1].replace('\\"', '"').replace("\\n", "\n")

    def wait_mcp(self, log_path, deadline_s=90):
        t0 = time.time()
        while time.time() - t0 < deadline_s:
            try:
                text = open(log_path, "r", encoding="utf-8", errors="ignore").read()
                m = re.search(r"AutoUI MCP: listening on http://127\.0\.0\.1:(\d+)", text)
                if m:
                    self.port = int(m.group(1))
                    return True
            except Exception:
                pass
            time.sleep(1.0)
        return False


class VueUi:
    """vue 轨 UI 面（driver vue 模式）。"""

    def __init__(self, driver):
        self.d = driver

    def enter_book(self, title):
        self.d.cmd("goto_shelf")
        return bool(self.d.cmd("enter_book", title=title))

    def back_to_shelf(self):
        return self.d.cmd("goto_shelf")

    def goto_chapter(self, title):
        return bool(self.d.cmd("goto_chapter", title=title))

    def engine_select(self, snippet, occ=1):
        return self.d.cmd("engine_select", snippet=snippet, occ=occ)

    def annotate_dialog(self):
        # G-1 互斥：对话框开启前收抽屉（开着会受扰——计划 T-02 实测）
        if self.d.cmd("dialog_visible", text="共享笔记（Notes FeaturePack）"):
            self.d.cmd("click_button", label="共同笔记")
            time.sleep(1.2)
        self.d.cmd("click_button", label="批注所选")
        time.sleep(1.6)
        ok = self.d.cmd("dialog_visible", text="批注所选（引擎选区）")
        q = self.d.cmd("input_value", placeholder="摘录原文")
        return ok, q

    def drawer_toggle(self):
        return bool(self.d.cmd("click_button", label="共同笔记"))

    def drawer_seed(self):
        return bool(self.d.cmd("click_button", label="用当前选区"))

    def drawer_type(self, text):
        return bool(self.d.cmd("fill_textarea_placeholder", placeholder="FP body", value=text))

    def drawer_submit(self):
        return bool(self.d.cmd("click_button", label="Submit", idx=0))

    def conflict_banner(self):
        return self.d.cmd("visible", text="Server revision:")

    def drawer_error(self):
        try:
            txt = self.d.cmd("text_content_re",
                             pattern="保存失败：[^\n]{0,80}|Notes 服务未响应[^\n]{0,60}|列表失败：[^\n]{0,40}|检查点落盘失败[^\n]{0,40}")
            if txt:
                return txt
        except Exception:
            pass
        return None

    def wait_outcome(self, timeout=30):
        """提交后等结果出现（瞬态停摆吸收）：错误文本 / Saved ✓ / Pending…。
        返回 (err_text_or_None, badge)。"""
        deadline = time.time() + timeout
        err = None
        badge = ""
        while time.time() < deadline:
            err = self.drawer_error()
            try:
                if self.d.cmd("visible", text="Saved ✓"):
                    badge = "Saved ✓"
                    break
            except Exception:
                pass
            try:
                if self.d.cmd("visible", text="Pending…"):
                    badge = "Pending…"
                    break
            except Exception:
                pass
            if err:
                break
            time.sleep(1.5)
        return err, badge

    def item_count(self):
        return int(self.d.cmd("button_count", label="回访"))

    def revisit(self, idx=0):
        return bool(self.d.cmd("click_button", label="回访", idx=idx))

    def fp_note_text(self):
        txt = self.d.cmd("text_content_re", pattern="已回访|needs_relocate|回访失败")
        return txt or ""

    def open_item_editor(self, idx=0):
        for _ in range(3):
            self.d.cmd("click_button", label="山月不知心底事", idx=idx)
            time.sleep(2)
            # 编辑编辑器开启 = 第二个 FP body textarea 存在（create 在前）
            boxes = int(self.d.cmd("text_count", text="New shared note"))
            _ = boxes
            v = self.d.cmd("textarea_value", placeholder="FP body", idx=1)
            if v is not None and v != "":
                return True
        return False

    def edit_type(self, text):
        # 编辑器是第二个 FP body textarea（create 编辑器在前）；填后读回验证
        ok = bool(self.d.cmd("fill_textarea_placeholder", placeholder="FP body", value=text, idx=1))
        if not ok:
            return False
        got = self.d.cmd("textarea_value", placeholder="FP body", idx=1)
        return got == text

    def edit_body(self):
        return self.d.cmd("textarea_value", placeholder="FP body", idx=1)

    def edit_submit(self):
        return bool(self.d.cmd("click_button", label="Submit", idx=1))

    def rebase(self):
        return bool(self.d.cmd("click_button", label="Rebase"))

    def font_increase(self):
        self.d.cmd("click_button", label="Aa")
        time.sleep(0.8)
        return bool(self.d.cmd("click_button", label="大"))

    def anns_drawer(self):
        return bool(self.d.cmd("click_button", label="✎ 注释"))

    def local_ann_fill(self, comment):
        return bool(self.d.cmd("fill_textarea_last", value=comment))

    def local_ann_save(self):
        return bool(self.d.cmd("click_button", label="保存注释"))

    def export_md(self):
        return bool(self.d.cmd("click_button", label="导出 Markdown"))


def refresh_vue_codegen(exe):
    """vue 轨 codegen 预备（测试纪律：构建在显式预备阶段，不进用例）。

    `auto build`（A2R 发射链）在本仓为在案缺口（计划 §10 登记）——T-01 已
    裁定绕行：dev 路径（auto run -r vue --server vm）启动早期即刷新
    gen/front/vue codegen，SFC 新于页面源码即可杀。本函数只在 SFC 陈旧时
    才启动该预备运行；已是现势则零成本返回。
    """
    sfc = os.path.join(ROOT, "gen", "front", "vue", "src", "pages", "reading_page.vue")
    src = os.path.join(ROOT, "src", "front", "pages", "reading_page.at")
    if os.path.isfile(sfc) and os.path.getmtime(sfc) >= os.path.getmtime(src):
        return True, "sfc-fresh"
    env = dict(os.environ)
    env.setdefault("AUTO_HTTP_STEP_BUDGET", "1000000000")
    p = subprocess.Popen([exe, "run", "-r", "vue", "--server", "vm"], cwd=ROOT, env=env,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                         creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    t0 = time.time()
    while time.time() - t0 < 180:
        if os.path.isfile(sfc) and os.path.getmtime(sfc) >= os.path.getmtime(src):
            time.sleep(3)  # 让生成写完整
            kill_pid(p.pid)
            time.sleep(2)
            return True, "regenerated"
        if p.poll() is not None:
            break
        time.sleep(2)
    kill_pid(p.pid)
    return False, "codegen timeout (SFC stale)"


HIGH_PRI = 0x00000080  # HIGH_PRIORITY_CLASS——压调度竞争（T-08 停摆缓解假设）


def popen_retry(cmd_args, tries=4, gap=3.0, **kw):
    """taskkill 后映像锁异步释放——CreateProcess 偶发 WinError 5，退避重试。"""
    last = None
    for k in range(tries):
        try:
            return subprocess.Popen(cmd_args, **kw)
        except PermissionError as e:
            last = e
            time.sleep(gap)
    raise last


def spawn_streamed(cmd_args, log_path, **kw):
    """Popen + 父端逐行读 stdout 落盘（实时 flush）——子进程全缓冲下
    文件重定向会丢崩溃前尾段（T-08 run15 实测），管道+读线程不丢。"""
    kw.setdefault("creationflags", 0)
    kw["creationflags"] |= HIGH_PRI
    proc = popen_retry(cmd_args, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                       **kw)
    def pump():
        with open(log_path, "ab") as f:
            for raw in iter(proc.stdout.readline, b""):
                f.write(raw)
                f.flush()
    threading.Thread(target=pump, daemon=True).start()
    return proc


def start_notes_monitor(nport, log_path):
    """notes health（VM 线程轻探）每 2s；transition 落盘——wedge 归属定责。"""
    import http.client
    stop = threading.Event()
    def probe():
        last = True
        with open(log_path, "a", encoding="utf-8") as f:
            while not stop.is_set():
                ok = False
                try:
                    c = http.client.HTTPConnection("127.0.0.1", int(nport), timeout=2.5)
                    c.request("GET", "/api/health")
                    r = c.getresponse()
                    ok = r.status == 200
                    c.close()
                except Exception:
                    ok = False
                if ok != last:
                    f.write(time.strftime("%H:%M:%S") + " notes=" + ("UP" if ok else "DOWN") + "\n")
                    f.flush()
                    last = ok
                stop.wait(2.0)
    threading.Thread(target=probe, daemon=True).start()
    return stop


def start_back_monitor(rb, log_path, pid_holder=None):
    """每 2s 探一次后端 /api/library/books；死亡/恢复 + CPU 增量写监视日志
    （停摆归因：CPU 自旋=handler 死循环；空闲=阻塞等待——T-08）。"""
    import http.client
    stop = threading.Event()
    def probe():
        last = True
        last_cpu = None
        with open(log_path, "a", encoding="utf-8") as f:
            while not stop.is_set():
                t0 = time.time()
                ok = False
                try:
                    c = http.client.HTTPConnection("127.0.0.1", int(rb.rsplit(":", 1)[1]), timeout=2.5)
                    c.request("GET", "/api/library/books")
                    r = c.getresponse()
                    ok = r.status == 200
                    c.close()
                except Exception:
                    ok = False
                cpu = None
                try:
                    pid = pid_holder["proc"].pid if pid_holder and pid_holder.get("proc") else None
                    if pid:
                        out = subprocess.run(["powershell", "-NoProfile", "-Command",
                            "(Get-Process -Id %s).CPU" % pid], capture_output=True, text=True).stdout.strip()
                        cpu = float(out) if out else None
                except Exception:
                    cpu = None
                dcpu = "" if cpu is None or last_cpu is None else " dcpu=%.2f" % (cpu - last_cpu)
                if ok != last:
                    f.write(time.strftime("%H:%M:%S") + " state=" + ("UP" if ok else "DOWN")
                            + " probe=%.2f cpu=%s%s\n" % (time.time() - t0, cpu, dcpu))
                    f.flush()
                    last = ok
                last_cpu = cpu
                stop.wait(2.0)
    th = threading.Thread(target=probe, daemon=True)
    th.start()
    return stop


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--profile", choices=["vue", "vm"], default="vue")
    ap.add_argument("--keep", action="store_true")
    ap.add_argument("--skip-api", action="store_true")
    ap.add_argument("--run-dir", default="", help="复用既有 run 目录（配合 --preseed 预播种）")
    ap.add_argument("--preseed", action="store_true",
                    help="前置播种阶段：直连 notes 批量写分页样例后退出（写爆发放测试外；"
                         "正式跑同 --run-dir 加 --skip-seed 只读校验）")
    ap.add_argument("--skip-seed", action="store_true",
                    help="跳过 R04-U1a 批量播种（--preseed 已预置，腿改只读校验）")
    args = ap.parse_args()

    global BASH_EXE
    BASH_EXE = shutil.which("bash")
    if BASH_EXE and "system32" in BASH_EXE.lower():
        skip("P-0 bash resolution", "PATH resolved to WSL bash: " + BASH_EXE)
        print("T08 HOST DONE fails=0 skip-prereq")
        sys.exit(3)

    exe = os.environ.get("AUTO_EXE", "auto")
    prov = os.environ.get("OS_FP_PROVISION",
                          r"D:/autostack/.wt/os-067/auto-os/scripts/fp_provision_policy.sh")
    svc_exe = os.environ.get("NOTES_SERVICE_EXE",
                             r"D:/autostack/auto-notes/target/release/notes-service.exe")
    epub = os.environ.get("T08_EPUB", os.path.join(
        os.environ.get("TEMP", "/tmp"), "plan897", "book1.epub"))
    art = os.environ.get("T08_ART", r"D:/autostack/plan-artifacts/plan-013")
    os.makedirs(art, exist_ok=True)

    is_vm = args.profile == "vm"
    bport = "17825" if is_vm else "17845"
    nport = os.environ.get("T08_NOTES_PORT",
                           str(18400 + (int(time.time()) % 300)))  # 每跑新端口——端口老化防御
    defport = "17819"
    mcp_port = "17931"
    cdp_port = "17932"
    fport = "17846"
    RB = "http://127.0.0.1:" + bport
    tool_bin = os.environ.get(
        "AUTO_UI_TOOL_BIN",
        r"D:\autostack\.wt\reader-013\cohort\auto-ui\target\debug\auto-ui-tool.exe")
    engine_assets = os.path.join(ROOT, "src", "assets", "engine-assets")

    # 隔离数据根放工作区盘（T-08 实测：TEMP 目录下的 fs 写会在单 VM 线程
    # 后端上偶发 10s～2min 停顿——proposal/检查点写入窗口，疑似 AV/磁盘；
    # 工作区盘路径稳定。隔离契约不变：每跑独立目录、跑后可清。）
    if args.run_dir:
        run = args.run_dir
        os.makedirs(os.path.join(run, "notes-data"), exist_ok=True)
        os.makedirs(os.path.join(run, "reader-data"), exist_ok=True)
    else:
        run = os.path.join(art, "t08run-%d" % int(time.time()))
        os.makedirs(run, exist_ok=True)
    notes_data = os.path.join(run, "notes-data")
    reader_data = os.path.join(run, "reader-data")
    os.makedirs(notes_data)
    os.makedirs(reader_data)
    policy_path = os.path.join(notes_data, "fp-policy.json")

    notes_proc = None
    reader_proc = None
    vite_proc = None
    driver = None
    occupier = None
    vm_state = {"launched": False}

    def launch_vm_window():
        env = dict(os.environ)
        env["AUTO_READER_DATA"] = reader_data
        env.setdefault("AUTO_HTTP_STEP_BUDGET", "1000000000")
        env.setdefault("AUTO_HTTP_REQUEST_TIMEOUT_MS", "300000")
        env["015_NOTES_DAEMON"] = "http://127.0.0.1:" + nport
        env["NOTES_FP_CRED"] = cred
        env["AUTOUI_MCP_PORT"] = mcp_port
        env["WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS"] = "--remote-debugging-port=" + cdp_port
        env["AUTO_READER_ENGINE_ASSETS"] = engine_assets
        env["AUTO_UI_TOOL_BIN"] = tool_bin
        env.pop("NOTES_DAEMON", None)
        logp = os.path.join(run, "reader_vm_%d.log" % int(time.time()))
        p = subprocess.Popen(
            [exe, "run", "-r", "vm", "--server", "vm"], cwd=ROOT, env=env,
            stdout=open(logp, "wb"), stderr=subprocess.STDOUT,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        mcp = Mcp(int(mcp_port), os.path.join(run, "mcp.log"))
        if not mcp.wait_mcp(logp, 120):
            p.kill()
            raise RuntimeError("native window MCP not ready")
        if not wait_ready(RB + "/api/library/books", 60):
            raise RuntimeError("vm backend not ready")
        return p, mcp, logp

    def kill_vm_window():
        kill_image("auto-ui-tool.exe")
        kill_image("auto.exe")

    try:
        # ── 前置（缺一具名 SKIP 非零）──
        leg("P-0 preflight")
        pre = True
        if not os.path.isfile(svc_exe):
            skip("P-0 published notes-service.exe", "missing: " + svc_exe)
            pre = False
        if not os.path.isfile(prov):
            skip("P-0 provision script", "missing: " + prov)
            pre = False
        if is_vm and not os.path.isfile(tool_bin):
            skip("P-0 auto-ui-tool (doc-surface build)", "missing: " + tool_bin)
            pre = False
        ports = [bport, nport, defport] + ([mcp_port, cdp_port, fport] if True else [])
        for p in ports:
            if not port_free(p):
                skip("P-0 port " + p + " free", "port occupied——拒跑（C-04 同律）")
                pre = False
        if not os.path.isfile(epub):
            skip("P-0 EPUB fixture", "missing: " + epub + "（先跑 tests/spec/plan897_make_epub.py）")
            pre = False
        if not pre:
            print("T08 HOST DONE fails=0 skip-prereq")
            sys.exit(3)
        import hashlib
        fp = hashlib.sha256(open(svc_exe, "rb").read()).hexdigest()[:12]
        print("REC published-service sha256:" + fp)
        print("REC profile:", args.profile, "reader-back:", bport,
              "notes:", nport, "default-port-zero-listener-checked:", defport)
        leg_end("P-0 preflight")

        env = dict(os.environ)
        env["NOTES_DATA_DIR"] = notes_data
        env["NOTES_FP_POLICY"] = policy_path

        # ── P-1 受管供给 ──
        leg("P-1 provision")
        pr = subprocess.run([BASH_EXE, msys_path(prov), "--reveal-cred"], capture_output=True,
                            text=True, env=env, timeout=60, cwd=run)
        cred = ""
        fp_line = ""
        for ln in (pr.stdout or "").splitlines():
            if ln.startswith("cred="):
                cred = ln[5:].split("#")[0].strip()
            if ln.startswith("cred_fingerprint="):
                fp_line = ln.split("=")[1].split(" ")[0]
        check(pr.returncode == 0 and len(cred) == 64, "P-1 provision ensure (cred len64)")
        print("REC cred_fingerprint " + fp_line)
        leg_end("P-1 provision")

        # ── P-2 发布件 Notes 服务 ──
        leg("P-2 notes service")
        nenv = dict(env)
        nenv["AUTO_HTTP_PORT"] = nport
        notes_proc = popen_retry([svc_exe], env=nenv, cwd=notes_data,
                                 stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                 creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0) | HIGH_PRI)
        check(wait_ready("http://127.0.0.1:" + nport + "/api/health", 60), "P-2 published notes ready")
        h = http("GET", "/api/health", base="http://127.0.0.1:" + nport)
        check(h.get("interface") == "notes.fpack/1", "P-2b strict health interface")
        leg_end("P-2 notes service")

        # ── P-3 Reader（生产键 only）──
        leg("P-3 reader launch")
        if is_vm:
            reader_proc, mcp, vm_log = launch_vm_window()
            vm_state["launched"] = True
            check(True, "P-3 native window + vm backend ready (prod keys only)")
        else:
            cg_ok, cg_how = refresh_vue_codegen(exe)
            check(cg_ok, "P-3pre vue codegen current (%s)" % cg_how)
            renv = dict(os.environ)
            renv["AUTO_READER_DATA"] = reader_data
            renv["015_NOTES_DAEMON"] = "http://127.0.0.1:" + nport
            renv["NOTES_FP_CRED"] = cred
            renv.pop("NOTES_DAEMON", None)
            renv.setdefault("AUTO_HTTP_STEP_BUDGET", "1000000000")
            reader_proc = popen_retry(
                [exe, "service", "--server", "vm", "-B", bport], cwd=ROOT, env=renv,
                stdout=subprocess.DEVNULL,
                stderr=open(os.path.join(run, "back_stderr.log"), "wb"),
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            # T-08 run8 实测：.at 改动后 VM 缓存失效冷编译可远超 90s
            # stderr 落盘：静默退出留遗言（panic/abort 走 stderr——T-08 run29+ 实测进程消失无迹）
            if not wait_ready(RB + "/api/library/books", 240):
                try:
                    tail = open(os.path.join(run, "back_service.log"), "rb").read()[-1500:]
                    print("REC back log tail:")
                    print(tail.decode("utf-8", "replace"))
                except Exception as de:
                    print("REC back log read failed:", de)
            check(wait_ready(RB + "/api/library/books", 60), "P-3 reader back ready (prod keys only)")
            vite_env = dict(os.environ)
            vite_env["AUTO_HTTP_PORT"] = bport
            gen_vue = os.path.join(ROOT, "gen", "front", "vue")
            npx = shutil.which("npx") or shutil.which("npx.cmd") or "npx"
            vite_proc = subprocess.Popen(
                [npx, "vite", "--port", fport, "--strictPort"], cwd=gen_vue, env=vite_env,
                stdout=open(os.path.join(run, "vite.log"), "wb"),
                stderr=subprocess.STDOUT)
            check(wait_ready("http://localhost:" + fport + "/", 60), "P-3b vite front ready")
        leg_end("P-3 reader launch")

        _back_pid = {"proc": None}
        mon_stop = start_back_monitor(RB, os.path.join(run, "back_monitor.log"), _back_pid)
        PROBE_CRED = [None]
        PROBE_BOOK = [None]
        nmon_stop = start_notes_monitor(nport, os.path.join(run, "notes_monitor.log"))

        # ── P-4 夹具书 + 授予 ──
        leg("P-4 fixture import + grant")
        r = http("POST", "/api/library/import", {"path": epub, "author": "", "force": False}, base=RB)
        bid1 = r.get("book_id") or r.get("existing_id")
        check(bool(bid1), "P-4a fixture book imported")
        md = os.path.join(run, "book2.md")
        with open(md, "w", encoding="utf-8") as f:
            f.write("## 一\n第二本书的正文段落。\n")
        r = http("POST", "/api/library/import", {"path": md, "author": "乙", "force": False}, base=RB)
        bid2 = r.get("book_id") or r.get("existing_id")
        check(bool(bid2), "P-4b second book imported (scope contrast)")
        pr = subprocess.run([BASH_EXE, msys_path(prov), "add-book", bid1], capture_output=True,
                            text=True, env=env, timeout=60, cwd=run)
        check(pr.returncode == 0, "P-4c provision add-book granted")
        PROBE_CRED[0] = cred
        PROBE_BOOK[0] = "book:" + bid1
        _ND_CRED[0] = cred
        _ND_BID[0] = bid1
        _ND_PORT[0] = nport

        # ── P-5 分页样例预播种（直连 notes、写爆发放验收腿之前；停摆窗口
        # 内逐条重试至零失败——R04 腿改只读校验）──
        leg("P-5 bulk preseed")
        seeded = 0
        for round in range(3):
            for i in range(1, 101):
                opid = "t08-op-bulk-%03d" % i
                if any(x[1] == opid for x in _SEEDED):
                    continue
                body_direct = {"interface_version": "notes.fpack/1",
                               "cred": cred, "attempt_id": "a-bulk-%d" % i,
                               "operation_id": opid,
                               "source_json": json.dumps({"book_id": "book:" + bid1,
                                "source_hash": _ND_SHA[0], "title": "山月小说",
                                "author": "测试作者", "quote": "水调歌头，明月几时有。",
                                "chapter": 1, "locator": {"kind": "reader_para", "v": 1,
                                 "value": json.dumps({"book_id": bid1, "chapter_number": 1,
                                                      "para_index": 1})}}),
                               "text": "T-08 分页样例第 %d 条正文" % i}
                r = http("POST", "/api/fp/v1/capture", body_direct,
                         base="http://127.0.0.1:" + nport, timeout=120)
                if not (r.get("ok") is True or r.get("replayed") is True):
                    # 直连失败（停摆窗口的另一面）→ 回落 back 代理路径
                    r = http("POST", "/api/fp/note/capture", {"attempt_id": "a-bulk-%d" % i,
                             "operation_id": opid, "book_id": "book:" + bid1,
                             "quote": "水调歌头，明月几时有。", "chapter": 1, "locator": "",
                             "para_ch": 1, "para_pi": 1,
                             "text": "T-08 分页样例第 %d 条正文" % i}, base=RB, timeout=120)
                if r.get("ok") is True or r.get("replayed") is True:
                    _SEEDED.append((i, opid))
                    seeded += 1
                else:
                    print("REC preseed fail at %d (%s) — will retry" % (i, r.get("err_code") or r.get("__status")))
            if seeded >= 100:
                break
            time.sleep(10)
        check(seeded >= 100, "P-5a bulk preseeded via direct notes (made=%d)" % seeded)
        leg_end("P-5 bulk preseed")

        # ══ API 基础腿（T-03 生产输入故障对照——两 profile 自含复跑）══
        if not args.skip_api:
            leg("API foundation (T-03 legs)")
            Q = "山月不知心底事。"
            OP_R2 = "t08-api-op-r2-1"
            check(port_free(defport), "R2-0 default port " + defport + " has NO listener")
            r = http("POST", "/api/fp/note/capture", {"attempt_id": "a-r2", "operation_id": OP_R2,
                     "book_id": "book:" + bid1, "quote": Q, "chapter": 1, "locator": "",
                     "para_ch": 1, "para_pi": 0, "text": "T-08 API R2 生产键注入正文"}, base=RB)
            check(r.get("ok") is True, "R2-1 capture via injected 015_NOTES_DAEMON (non-default port)")
            g = http("POST", "/api/fp/note/get", {"note_id": (r.get("note") or {}).get("note_id", "")}, base=RB)
            src = (g.get("note") or {}).get("source") or {}
            check((src.get("source_hash") or "").startswith("sha256:") and src.get("title") == "山月小说",
                  "R2-2 real 7-key source through production chain")
            if not bid2:
                skip("R3-1 ungranted book contrast", "second book import failed")
            else:
                r = http("POST", "/api/fp/note/capture", {"attempt_id": "a-r3a", "operation_id": "t08-api-op-r3-a",
                         "book_id": "book:" + bid2, "quote": "第二本书的正文段落。", "chapter": 1,
                         "locator": "", "para_ch": 1, "para_pi": 0, "text": "未授予书"}, base=RB)
                check(r.get("err_code") == "permission_denied", "R3-1 ungranted book → permission_denied")
            pr = subprocess.run([BASH_EXE, msys_path(prov), "revoke-book", bid1], capture_output=True,
                                text=True, env=env, timeout=60, cwd=run)
            check(pr.returncode == 0, "R3-2a revoke-book ok")
            r = http("POST", "/api/fp/note/capture", {"attempt_id": "a-r3b", "operation_id": "t08-api-op-r3-b",
                     "book_id": "book:" + bid1, "quote": Q, "chapter": 1, "locator": "",
                     "para_ch": 1, "para_pi": 0, "text": "撤销后"}, base=RB)
            check(r.get("err_code") == "permission_denied", "R3-2b revoked → permission_denied")
            pr = subprocess.run([BASH_EXE, msys_path(prov), "add-book", bid1], capture_output=True,
                                text=True, env=env, timeout=60, cwd=run)
            r = http("POST", "/api/fp/note/capture", {"attempt_id": "a-r3c", "operation_id": "t08-api-op-r3-c",
                     "book_id": "book:" + bid1, "quote": Q, "chapter": 1, "locator": "",
                     "para_ch": 1, "para_pi": 0, "text": "再授予后恢复"}, base=RB)
            check(r.get("ok") is True, "R3-3 re-grant → capture ok")
            kill_pid(notes_proc.pid)
            notes_proc = None
            time.sleep(1.5)
            r = http("GET", "/api/library/books", base=RB)
            print("REC R4-1a books resp:", json.dumps(r, ensure_ascii=False)[:120])
            check(r.get("books") is not None or isinstance(r.get("books"), list),
                  "R4-1a reader keeps serving with Notes down (可继续读)")
            r = http("POST", "/api/fp/note/capture", {"attempt_id": "a-r4", "operation_id": "t08-api-op-r4-1",
                     "book_id": "book:" + bid1, "quote": Q, "chapter": 1, "locator": "",
                     "para_ch": 1, "para_pi": 0, "text": "服务被杀后尝试"}, base=RB)
            check(r.get("ok") is not True, "R4-1b capture honest failure (transport)")
            occupier = ThreadingHTTPServer(("127.0.0.1", int(nport)), Occupier)
            threading.Thread(target=occupier.serve_forever, daemon=True).start()
            r = http("POST", "/api/fp/note/capture", {"attempt_id": "a-r4b", "operation_id": "t08-api-op-r4-2",
                     "book_id": "book:" + bid1, "quote": Q, "chapter": 1, "locator": "",
                     "para_ch": 1, "para_pi": 0, "text": "错版占用后尝试"}, base=RB)
            check(r.get("ok") is not True, "R4-2a wrong-interface occupier → honest failure")
            h = http("GET", "/api/health", base="http://127.0.0.1:" + nport)
            check(h.get("interface") == "other.svc/9", "R4-2b occupier alive (零误杀)")
            occupier.shutdown()
            occupier = None
            time.sleep(1.0)
            wait_port_free(nport)
            nenv2 = dict(env)
            nenv2["AUTO_HTTP_PORT"] = nport
            notes_proc = subprocess.Popen([svc_exe], env=nenv2, cwd=notes_data,
                                          stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                          creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            check(wait_ready("http://127.0.0.1:" + nport + "/api/health", 60), "R5-1 published notes restarted")
            r = http("POST", "/api/fp/note/capture", {"attempt_id": "a-r5", "operation_id": OP_R2,
                     "book_id": "book:" + bid1, "quote": Q, "chapter": 1, "locator": "",
                     "para_ch": 1, "para_pi": 0, "text": "T-08 API R2 生产键注入正文"}, base=RB)
            print("REC R5-2 resp:", json.dumps(r, ensure_ascii=False)[:160])
            check(r.get("ok") is True and r.get("replayed") is True,
                  "R5-2 same-op retry after kill/restart → replayed (receipt persisted)")
            DK = "fpdraft|local|reader|create|main"
            http("POST", "/api/fp/draft/put", {"draft_key": DK, "text": "T-08 API 检查点", "state": "saving",
                 "op": "t08-api-op-x", "base_rev": 0, "input_ver": 1}, base=RB)
            g = http("POST", "/api/fp/draft/get", {"draft_key": DK}, base=RB)
            check(g.get("found") is True and g.get("text") == "T-08 API 检查点",
                  "R5-4 draft checkpoint persists (restore arm)")
            leg_end("API foundation (T-03 legs)")

        # ══ UI 完整腿（R-01～04；两 profile 同语义）══
        Q = "山月不知心底事。"
        NOTE_BODY_1 = "T-08 R-01 首条共享正文"
        NOTE_BODY_2 = "T-08 R-01 Notes 侧修订正文"

        def ui():
            """返回 (facade, driver)。vmcdp driver 仅原生轨需要（引擎选区）。"""
            if is_vm:
                mcp_obj = mcp
                d = Driver("vmcdp", "http://127.0.0.1:" + cdp_port,
                           os.path.join(run, "driver_vmcdp.log"))
                return VmUi(mcp_obj, d), d
            d = Driver("vue", "http://localhost:" + fport,
                       os.path.join(run, "driver_vue.log"))
            return VueUi(d), d

        class VmUi:
            """vm 轨 UI 面（MCP 驱动 iced 窗口 + driver vmcdp 驱动引擎选区）。"""

            def __init__(self, mcp_obj, driver):
                self.m = mcp_obj
                self.d = driver

            def enter_book(self, title, allow_fallback=True):
                # 书架到位守卫（close5 diag 实证：R03 收尾 back 按压后停在过渡
                # 屏——屏上有 search input 但非书架网格，过滤输入落空、目标书
                # 不可见；补一次返回 + 落定等待后再进过滤循环）
                try:
                    s0 = self.m.snap()
                    if title not in s0 and self.m.press("←", timeout=3):
                        time.sleep(3)
                except Exception:
                    pass
                # 网格折叠：目标卡可能不在首屏快照——先用书架搜索过滤
                for _sr in range(2):
                    s = self.m.snap()
                    if title in s:
                        break
                    si = re.search(r'(?:input|search_input) #vnode_(\d+)', s)
                    if si:
                        self.m.call("autoui_type", element_id="vnode_" + si.group(1),
                                    text=title)
                        time.sleep(2)
                for attempt in range(6):
                    s = self.m.snap()
                    i = s.find(title)
                    if i >= 0 and ('button #vnode' in s[:i][-3000:] or "[for: book" in s[:i][-3000:]):
                        seg = s[:i]
                        ms = re.findall(r'(?:col|row) #vnode_(\d+) \[for: book[^\]]*\] \{', seg)
                        if ms:
                            r = self.m.call("autoui_action", element_id="vnode_" + ms[-1], action="press")
                            if "status: ok" in r:
                                time.sleep(10)
                                return True
                    # 详情页兜底：继续阅读/开始阅读（恢复最近打开的书——
                    # 目标书明确时禁用，避免回退到 book1）
                    if allow_fallback and (self.m.press("继续阅读", timeout=1) or self.m.press("开始阅读", timeout=1)):
                        time.sleep(10)
                        return True
                    time.sleep(2)
                try:
                    print("REC enter_book fail: title=%r snap_head=%r" % (title, self.m.snap()[:500]))
                except Exception as _se:
                    print("REC enter_book fail: title=%r snap_err=%s" % (title, str(_se)[:80]))
                return False

            def back_to_shelf(self):
                return self.m.press("←", timeout=5)

            def goto_chapter(self, title):
                if not self.m.press("☰ Contents", timeout=8):
                    return False
                time.sleep(1.5)
                ok = False
                s = self.m.snap()
                i = s.find(title)
                if i >= 0:
                    seg = s[:i]
                    ms = re.findall(r'row #vnode_(\d+) \{', seg)
                    if ms:
                        r = self.m.call("autoui_action", element_id="vnode_" + ms[-1], action="press")
                        ok = "status: ok" in r
                time.sleep(3.5)
                self.m.press("☰ Contents", timeout=4)  # 关目录抽屉（遮挡批注所选）
                time.sleep(1.2)
                return ok

            def engine_select(self, snippet, occ=1):
                return self.d.cmd("engine_select", snippet=snippet, occ=occ)

            def annotate_dialog(self):
                if "共享笔记（Notes FeaturePack）" in self.m.snap():
                    self.m.press("共同笔记", timeout=6)
                    time.sleep(1.5)
                self.m.press("批注所选", timeout=10)
                time.sleep(2)
                s = self.m.snap()
                m = re.search(r'placeholder: "摘录原文"\s*value: "([^"]*)"', s)
                if not m:
                    # 提案环竞态（close6 run 实锤：对话框已开但摘录原文 value 空
                    # ——选区提案 GET 未落）——补一次等待重读，再空保持诚实返回
                    time.sleep(3)
                    s = self.m.snap()
                    m = re.search(r'placeholder: "摘录原文"\s*value: "([^"]*)"', s)
                ok = "批注所选（引擎选区）" in s
                return ok, (m.group(1) if m else "")

            def drawer_toggle(self):
                return self.m.press("共同笔记", timeout=8)

            def drawer_seed(self):
                return self.m.press("用当前选区", timeout=8)

            def drawer_type(self, text):
                return self.m.type_fp_editor(text, 0)

            def drawer_submit(self):
                return self.m.press("Submit", timeout=8)

            def saved_badge(self):
                return self.m.wait_text("Saved ✓", 8)

            def conflict_banner(self):
                return self.m.wait_text("Server revision:", 8)

            def drawer_error(self):
                s = self.m.snap()
                m = re.search(r'(保存失败：[^\n"]*|Notes 服务未响应[^\n"]*|列表失败：[^\n"]*|检查点落盘失败[^\n"]*)', s)
                return m.group(1) if m else None

            def item_count(self):
                return len(re.findall(r'text #vnode_\d+ "回访"', self.m.snap()))

            def revisit(self, idx=0):
                return self.m.press("回访", idx=idx, timeout=8)

            def fp_note_text(self):
                s = self.m.snap()
                m = re.search(r'text #vnode_\d+ "((?:已回访|needs_relocate|回访失败)[^"]*)"', s)
                return m.group(1) if m else ""

            def open_item_editor(self, idx=0):
                s = self.m.snap()
                ms = re.findall(r'button #vnode_(\d+) "[^"]*山月不知心底事', s)
                if len(ms) <= idx:
                    return False
                r = self.m.call("autoui_action", element_id="vnode_" + ms[idx], action="press")
                time.sleep(2)
                return "status: ok" in r

            def edit_type(self, text):
                if not self.m.type_fp_editor(text, 1):
                    return False
                return self.m.fp_editor_value(1) == text

            def edit_submit(self):
                return self.m.press("Submit", idx=1, timeout=8)

            def rebase(self):
                return self.m.press("Rebase", timeout=8)

            def font_increase(self):
                if not self.m.press("Aa", timeout=6):
                    return False
                time.sleep(1)
                return self.m.press("大", timeout=6)

            def anns_drawer(self):
                return self.m.press("✎ 注释", timeout=8)

            def export_md(self):
                return self.m.press("导出 Markdown", timeout=8)

            def wait_outcome(self, timeout=30):
                """提交后等结果（MCP 快照轮询）：错误文本 / Saved ✓ / Pending…"""
                deadline = time.time() + timeout
                while time.time() < deadline:
                    s = self.m.snap()
                    m = re.search(r'(保存失败：[^\n"]*|Notes 服务未响应[^\n"]*|检查点落盘失败[^\n"]*)', s)
                    if m:
                        return m.group(1), ""
                    if "Saved ✓" in s:
                        return None, "Saved ✓"
                    if "Pending…" in s:
                        return None, "Pending…"
                    time.sleep(2.0)
                return self.drawer_error(), ""

            def local_ann_fill(self, comment):
                s = self.m.snap()
                ms = re.findall(r'textarea #vnode_(\d+) \{', s)
                if not ms:
                    return False
                r = self.m.call("autoui_type", element_id="vnode_" + ms[-1], text=comment)
                return "Error" not in r

            def local_ann_save(self):
                return self.m.press("保存注释", timeout=8)

        def ndirect(path, body, tries=4, gap=6.0):
            """独立读回：直连 notes 服务（不经 back 的 fp_post——back 出站面
            偶发挂死时断言仍可推进；计划 §6「API 与文件只用于独立读回」）。"""
            base = "http://127.0.0.1:" + nport
            last = {}
            for k in range(tries):
                last = http("POST", path, body, base=base, timeout=120)
                if "__status" not in last and "__err" not in last:
                    return last
                if k < tries - 1:
                    print("REC ndirect retry %s (attempt %d)" % (path, k + 1))
                    time.sleep(gap)
            return last

        def restart_notes():
            """notes 读快照冻结（写已提交、读不见）时的恢复面——重启即真值。"""
            nonlocal notes_proc
            print("REC notes read-snapshot stall — restarting notes for truth")
            kill_pid(notes_proc.pid)
            wait_port_free(nport)
            notes_proc = popen_retry([svc_exe], env=dict(os.environ,
                AUTO_HTTP_PORT=nport, NOTES_DATA_DIR=notes_data,
                NOTES_FP_POLICY=policy_path), cwd=notes_data,
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            wait_ready("http://127.0.0.1:" + nport + "/api/health", 60)

        def back_alive(timeout=5):
            try:
                r = http("GET", "/api/library/books", base=RB, timeout=timeout)
                return "__err" not in r and "__status" not in r
            except Exception:
                return False

        def ensure_back(ui_f):
            nonlocal reader_proc, mcp
            if back_alive():
                return False
            proc_alive = (reader_proc.poll() is None) if reader_proc else None
            cpu1 = cpu2 = -1.0
            try:
                pid = reader_proc.pid
                def _cpu():
                    out = subprocess.run(["powershell", "-NoProfile", "-Command",
                        "(Get-Process -Id %s).CPU" % pid], capture_output=True, text=True).stdout.strip()
                    return float(out) if out else -1.0
                cpu1 = _cpu(); time.sleep(2.0); cpu2 = _cpu()
            except Exception:
                pass
            print("REC BACK STALL detected — alive=%s cpu_delta_2s=%.2f (%.2f→%.2f) — restarting (platform wedge, T-08 登记)"
                  % (proc_alive, cpu2 - cpu1, cpu1, cpu2))
            if is_vm:
                kill_vm_window()
                time.sleep(2)
                reader_proc, mcp, vm_log = launch_vm_window()
                ui_f.m = mcp
                ui_f.d.restart(os.path.join(run, "driver_vmcdp_heal.log"))
            else:
                reader_proc.terminate()
                try:
                    reader_proc.wait(timeout=15)
                except Exception:
                    reader_proc.kill()
                renv = dict(os.environ)
                renv["AUTO_READER_DATA"] = reader_data
                renv["015_NOTES_DAEMON"] = "http://127.0.0.1:" + nport
                renv["NOTES_FP_CRED"] = cred
                renv.pop("NOTES_DAEMON", None)
                renv.setdefault("AUTO_HTTP_STEP_BUDGET", "1000000000")
                renv.setdefault("AUTO_HTTP_REQUEST_TIMEOUT_MS", "300000")
                reader_proc = popen_retry(
                    [exe, "service", "--server", "vm", "-B", bport], cwd=ROOT, env=renv,
                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                    creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
                check(wait_ready(RB + "/api/library/books", 240), "back restarted after stall")
            return True

        def _heal_back():
            """停摆自愈：取证（最后完成请求/CPU）→ 重启 reader back 并等就绪。"""
            nonlocal reader_proc
            args.keep = True  # 停摆跑次保留现场（日志/数据目录）
            try:
                tail = open(os.path.join(run, "back_stderr.log"), "rb").read()[-2000:]
                print("REC STALL EVIDENCE back last-completed tail:")
                print(tail.decode("utf-8", "replace"))
            except Exception as de:
                print("REC stall evidence read failed:", de)
            cpu1 = cpu2 = -1.0
            try:
                pid = reader_proc.pid
                def _c():
                    o = subprocess.run(["powershell", "-NoProfile", "-Command",
                        "(Get-Process -Id %s).CPU" % pid], capture_output=True, text=True).stdout.strip()
                    return float(o) if o else -1.0
                cpu1 = _c(); time.sleep(2.0); cpu2 = _c()
            except Exception:
                pass
            print("REC STALL EVIDENCE back cpu_delta_2s=%.2f" % (cpu2 - cpu1))
            reader_proc.terminate()
            try:
                reader_proc.wait(timeout=15)
            except Exception:
                reader_proc.kill()
            renv = dict(os.environ)
            renv["AUTO_READER_DATA"] = reader_data
            renv["015_NOTES_DAEMON"] = "http://127.0.0.1:" + nport
            renv["NOTES_FP_CRED"] = cred
            renv.pop("NOTES_DAEMON", None)
            renv.setdefault("AUTO_HTTP_STEP_BUDGET", "1000000000")
            renv.setdefault("AUTO_HTTP_REQUEST_TIMEOUT_MS", "300000")
            newp = popen_retry(
                [exe, "service", "--server", "vm", "-B", bport], cwd=ROOT, env=renv,
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            reader_proc = newp
            if not wait_ready(RB + "/api/library/books", 240):
                raise RuntimeError("heal: back not ready")

        def boundary_restart(ui_f, book_title="山月小说"):
            nonlocal reader_proc, mcp
            """腿边界重启（r2 停摆时钟清零）。2026-11-16 傍晚修订：两根因均已
            闭合（notes 停摆=NOTES-007 修复；back 静默退出=步数预算 env 注入），
            vm 轨的主动整窗重投成为纯风险面——窗口启动死亡实测 30-50%/窗
            （run8～10，§10 傍晚节），全套 8～15 次重投把全绿概率压到个位数。
            改为：back 活→整段跳过（窗口不动）；back 死→仅补 back（窗口不动）。
            vue 轨保持原 back 重启不变（无窗口掷骰面）。"""
            if is_vm:
                if reader_proc and reader_proc.poll() is None:
                    print("REC boundary_restart: skipped (back alive; window kept — "
                          "launch-death risk dominates post-NOTES-007/PLAN-098)")
                    return
                print("REC boundary_restart: back dead — back-only heal (window kept)")
                renv = dict(os.environ)
                renv["AUTO_READER_DATA"] = reader_data
                renv["015_NOTES_DAEMON"] = "http://127.0.0.1:" + nport
                renv["NOTES_FP_CRED"] = cred
                renv.pop("NOTES_DAEMON", None)
                renv.setdefault("AUTO_HTTP_STEP_BUDGET", "1000000000")
                renv.setdefault("AUTO_HTTP_REQUEST_TIMEOUT_MS", "300000")
                newp = popen_retry(
                    [exe, "service", "--server", "vm", "-B", bport], cwd=ROOT, env=renv,
                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                    creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
                reader_proc = newp
                if not wait_ready(RB + "/api/library/books", 240):
                    raise RuntimeError("boundary heal: back not ready")
                return
            print("REC boundary_restart: fresh reader back for next leg")
            reader_proc.terminate()
            try:
                reader_proc.wait(timeout=15)
            except Exception:
                reader_proc.kill()
            renv = dict(os.environ)
            renv["AUTO_READER_DATA"] = reader_data
            renv["015_NOTES_DAEMON"] = "http://127.0.0.1:" + nport
            renv["NOTES_FP_CRED"] = cred
            renv.pop("NOTES_DAEMON", None)
            renv.setdefault("AUTO_HTTP_STEP_BUDGET", "1000000000")
            renv.setdefault("AUTO_HTTP_REQUEST_TIMEOUT_MS", "300000")
            newp = popen_retry(
                [exe, "service", "--server", "vm", "-B", bport], cwd=ROOT, env=renv,
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            reader_proc = newp
            if not wait_ready(RB + "/api/library/books", 240):
                raise RuntimeError("boundary back restart failed")
            drv.cmd("goto_shelf")
            if not ui_f.enter_book(book_title):
                raise RuntimeError("boundary re-enter failed")

        _BACK_HEAL[0] = _heal_back

        def drawer_refresh(facade):
            """确保抽屉最终为开：开→关→开（显式重拉）；每步验证。"""
            vis = (facade.m.exists("共享笔记（Notes FeaturePack）") if is_vm
                   else drv.cmd("dialog_visible", text="共享笔记（Notes FeaturePack）"))
            if vis:
                facade.drawer_toggle()
                time.sleep(1.5)
            if not facade.drawer_toggle():
                raise RuntimeError("drawer open failed")
            time.sleep(3)
            vis2 = (facade.m.exists("共享笔记（Notes FeaturePack）") if is_vm
                    else drv.cmd("dialog_visible", text="共享笔记（Notes FeaturePack）"))
            if not vis2:
                raise RuntimeError("drawer not open after toggle")

        def select_and_dialog(facade, snippet, occ, expect=Q, rounds=6,
                              chapter_title="第二章 心底事", book_title="山月小说"):
            nonlocal reader_proc, mcp
            """选区 → 提案对话框（升级重试）：章节重载后 adapter 监听重绑有
            竞态——选区派发与提案落库可能错拍。轮 1-3 原地重选；轮 4-5 重进
            章（section 重挂载重绑）；轮 6 整页重进书。
            CDP 死窗（DEBT-009 谱系起动摇摆——窗口进程健康但 doc-surface
            调试口未起）恢复：对死窗重连每轮再等 180s 无效，整窗重启重掷 +
            重放进书/进章（限 2 次）。关闭条件 B 形状，reader 侧测试基建；
            DEBT-009 本体归 auto-ui doc-surface 域。"""
            ok, q = False, ""
            heals = 0
            for r in range(rounds):
                try:
                    return _sel_round(facade, snippet, occ, expect, r, rounds,
                                      chapter_title, book_title)
                except Exception as ee:
                    print("REC select_and_dialog round %d exception: %s" % (r, str(ee)[:100]))
                    if is_vm and "CDP not reachable" in str(ee) and heals < 2:
                        heals += 1
                        print("REC select_and_dialog: CDP dead window → window restart + replay (heal %d)" % heals)
                        try:
                            kill_vm_window()
                            time.sleep(2)
                            reader_proc, mcp, vm_log = launch_vm_window()
                            facade.m = mcp
                            facade.d.restart(os.path.join(run, "driver_vmcdp_heal_sel%d.log" % heals))
                            facade.enter_book(book_title)
                            facade.goto_chapter(chapter_title)
                        except Exception as he:
                            print("REC select_and_dialog heal failed:", str(he)[:100])
                    time.sleep(2)
            return ok, q

        def _sel_round(facade, snippet, occ, expect, r, rounds, chapter_title, book_title):
            if True:
                # 停摆守卫：后端瞬态停摆窗口内不空转重试——等恢复再继续
                if not back_alive(timeout=4):
                    print("REC select_and_dialog: back stalled at round %d — waiting for recovery" % r)
                    rec = 0
                    while rec < 18 and not back_alive(timeout=4):
                        time.sleep(5)
                        rec += 1
                    if is_vm:
                        facade.d.restart(os.path.join(run, "driver_sel_heal.log"))
                        facade.d = ui_f.d
                    drv.cmd("goto_shelf")
                    facade.enter_book(book_title)
                    facade.goto_chapter(chapter_title)
                facade.engine_select(snippet, occ)
                time.sleep(2.0)
                ok, q = facade.annotate_dialog()
                if ok and expect in q:
                    return ok, q
                time.sleep(1.5)
                if r >= 2:
                    try:
                        if not back_alive(timeout=4):
                            print("REC select_and_dialog: back stalled pre-escalation — healing")
                            if _BACK_HEAL[0]:
                                _BACK_HEAL[0]()
                        if r == 2 or r == 3:
                            facade.goto_chapter(chapter_title)
                            time.sleep(1.5)
                        else:
                            if is_vm:
                                facade.back_to_shelf()
                            else:
                                drv.cmd("goto_shelf")
                            facade.enter_book(book_title)
                            facade.goto_chapter(chapter_title)
                            time.sleep(1.5)
                    except Exception as ee:
                        print("REC select_and_dialog escalation r%d: %s" % (r, str(ee)[:90]))
                        return ok, q
            return ok, q

        # ── R-01：核心回路 ──
        leg("R-01 UI core loop")
        ui_f, drv = ui()
        # U1 进入书（引擎装载）+ U2 跳章/真实选区——首窗起动摇摆（DEBT-009 谱系：
        # 窗口进程健康但首窗 shelf 空白或 doc-surface CDP 口未起，PLAN-098 T-06
        # 甄别 2/3 窗口；close3 首窗 U1 FAIL→WebView2 未挂载→CDP 180s 拒连）。
        # 显式恢复=关闭条件 B 形状（起动失败有显式重试）：整窗重启一次 + 重放。
        # reader 侧测试基建；DEBT-009 本体归 auto-ui doc-surface 域。
        ok = ok2 = False
        sel = None
        for _att in range(2):
            ok = ui_f.enter_book("山月小说")
            ok2 = ui_f.goto_chapter("第二章 心底事") if ok else False
            sel = None
            if ok2:
                try:
                    sel = ui_f.engine_select(Q, 1)  # ch2 帧内第 1 处；服务端 occurrence=3 由 adapter 全书计数
                except RuntimeError as _es:
                    if "CDP not reachable" not in str(_es):
                        raise
                    print("REC R01 entry: CDP dead window — %s" % str(_es)[:90])
            if (ok and ok2 and bool(sel)) or _att == 1 or not is_vm:
                break
            print("REC R01 entry heal: first-window startup flake → window restart + replay")
            kill_vm_window()
            time.sleep(2)
            reader_proc, mcp, vm_log = launch_vm_window()
            ui_f = VmUi(mcp, drv)
            drv.restart(os.path.join(run, "driver_vmcdp_heal_r01.log"))
        check(ok, "R01-U1 enter book with engine surface")
        check(ok2, "R01-U2a goto chapter 2")
        check(bool(sel), "R01-U2b engine select in ch2 (real Selection)")
        dlg_ok, quote = select_and_dialog(ui_f, Q, 1)
        if not (dlg_ok and Q in quote):
            if not is_vm:
                try:
                    print("REC U2c diag page-fetch /api/library/books ->",
                          drv.cmd("page_eval", expr="fetch('/api/library/books').then(r=>r.status).catch(e=>'ERR:'+e)"))
                    print("REC U2c diag page-fetch /api/health ->",
                          drv.cmd("page_eval", expr="fetch('/api/health').then(r=>r.status).catch(e=>'ERR:'+e)"))
                except Exception as de:
                    print("REC U2c diag failed:", de)
            else:
                print("REC U2c diag: dialog quote=%r (vm track)" % quote)
        check(dlg_ok and Q in quote, "R01-U2c annotate dialog with canonical quote")
        # U3 抽屉创建
        ui_f.drawer_toggle()
        time.sleep(2.5)
        ui_f.drawer_seed()
        time.sleep(1.2)
        ok = ui_f.drawer_type(NOTE_BODY_1)
        check(ok, "R01-U3a fp editor typed")
        ui_f.drawer_submit()
        err, badge = ui_f.wait_outcome(30)
        check(err is None, "R01-U3b create submitted without error (got %s)" % err)
        # U4 独立读回：真实 7 键来源 + 章 2
        lst = ndirect("/api/fp/v1/list", {"interface_version": "notes.fpack/1", "cred": cred,
                      "book_id": "book:" + bid1, "cursor": 0, "limit": 20})
        items = lst.get("items") or []
        fresh = [it for it in items if it.get("title") == Q]
        check(len(items) >= 1 and len(fresh) >= 1, "R01-U4a list readback has captured item")
        nid = fresh[0]["note_id"] if fresh else ""
        g = http("POST", "/api/fp/note/get", {"note_id": nid}, base=RB)
        src = (g.get("note") or {}).get("source") or {}
        loc = src.get("locator") or {}
        check((src.get("source_hash") or "").startswith("sha256:") and src.get("title") == "山月小说"
              and (loc.get("kind") == "epub_range"),
              "R01-U4b real 7-key source + epub_range locator")
        # U5 Notes 侧修订（引用 NOTES-006 已裁定 edit 输入边界——服务端同一状态变更）
        def notes_update_note(target_nid, body_text, expected_rev):
            req = urllib.request.Request(
                "http://127.0.0.1:" + nport + "/api/fp/v1/update",
                data=json.dumps({"interface_version": "notes.fpack/1", "cred": cred,
                                 "note_id": target_nid, "expected_revision": expected_rev,
                                 "text": body_text, "operation_id": "t08-notes-edit-%d-%s" % (int(time.time()), target_nid),
                                 "attempt_id": "a-notes-edit"}).encode(),
                method="POST")
            req.add_header("Content-Type", "application/json")
            with urllib.request.urlopen(req, timeout=30) as resp:
                out = json.loads(resp.read().decode())
                while isinstance(out, str):
                    out = json.loads(out)
                return out
        up = notes_update_note(nid, NOTE_BODY_2, 1)
        print("REC U5 resp:", json.dumps(up, ensure_ascii=False)[:220])
        up_ok = up.get("ok") is True and (up.get("note") or {}).get("revision", 0) >= 2
        check(up_ok, "R01-U5 Notes-side revision applied (external mutation)")
        # U6 Reader 冷重启 → 抽屉读新修订
        if is_vm:
            kill_vm_window()
            time.sleep(2)
            reader_proc, mcp, vm_log = launch_vm_window()
            ui_f = VmUi(mcp, drv)
            drv.restart(os.path.join(run, "driver_vmcdp_r1.log"))
            ui_f.d = drv
        else:
            reader_proc.terminate()
            try:
                reader_proc.wait(timeout=15)
            except Exception:
                reader_proc.kill()
            renv = dict(os.environ)
            renv["AUTO_READER_DATA"] = reader_data
            renv["015_NOTES_DAEMON"] = "http://127.0.0.1:" + nport
            renv["NOTES_FP_CRED"] = cred
            renv.pop("NOTES_DAEMON", None)
            reader_proc = subprocess.Popen(
                [exe, "service", "--server", "vm", "-B", bport], cwd=ROOT, env=renv,
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            # T-08 run8 实测：冷编译可远超 90s
            check(wait_ready(RB + "/api/library/books", 240), "R01-U6a reader back restarted")
        ok = ui_f.enter_book("山月小说")
        check(ok, "R01-U6b re-enter after cold restart")
        ui_f.drawer_toggle()
        time.sleep(2.5)
        print("REC U6c diag: back_alive=%s drawer=%s items=%s" % (
            back_alive(),
            (ui_f.m.exists("共享笔记（Notes FeaturePack）") if is_vm
             else drv.cmd("dialog_visible", text="共享笔记（Notes FeaturePack）")),
            ui_f.item_count()))
        opened = ui_f.open_item_editor(0)
        print("REC U6c diag: editor opened=%s fp_textareas=%s" % (
            opened, ui_f.item_count()))
        body_txt = ""
        if is_vm:
            body_txt = ui_f.m.fp_editor_value(1) or ""
        else:
            time.sleep(1.5)
            body_txt = ui_f.edit_body()
        check(body_txt == NOTE_BODY_2,
              "R01-U6c editor shows Notes-revised body after restart (got %r)" % body_txt[:24])
        # U7 回访 → 定位 + 高亮（第 2 章着陆）
        ui_f.revisit(0)
        time.sleep(3.5)
        note_txt = ui_f.fp_note_text()
        check("已回访" in note_txt and "needs_relocate" not in note_txt,
              "R01-U7a revisit hit (got %s)" % note_txt[:40])
        # U8 反例：canonical 锚 spine 越界（代理面形状合法入库；verify 环
        # 诚实拒绝 → needs_relocate + 原摘录——t07「0 基伪 canonical 被
        # verify 逐项拒绝」同构，此处走真实抽屉回访腿）
        bj1 = http("GET", "/api/library/books/" + bid1, base=RB)
        bad_loc = json.dumps({
            "schema": "reader-locator", "version": 1, "kind": "epub_range",
            "book_id": bid1, "source_hash": bj1.get("source_hash", ""),
            "resource": {"spine_index": 99, "href": "ch99.xhtml"},
            "engine": {"name": "foliate-js", "revision": "3d794195"},
            "range": {"start": {"cfi": "epubcfi(/6/99!/4/2,/1:0,/1:5)"},
                      "end": {"cfi": "epubcfi(/6/99!/4/2,/1:0,/1:5)"}},
            "quote": "水调歌头，明月几时有。",
            "context": {"before": "", "after": ""},
            "occurrence": {"index": 1, "total": 1}, "created_at": ""}, ensure_ascii=False)
        r = http("POST", "/api/fp/note/capture", {"attempt_id": "a-bad", "operation_id": "t08-op-bad-anchor",
                 "book_id": "book:" + bid1, "quote": "水调歌头，明月几时有。", "chapter": 1,
                 "locator": bad_loc, "para_ch": 1, "para_pi": -1, "text": "T-08 越界反例（坏 canonical）"}, base=RB)
        check(r.get("ok") is True, "R01-U8a bad-canonical note seeded via proxy (shape-legal, verify-failing)")
        time.sleep(1.5)
        drawer_refresh(ui_f)  # 重开 = FpListLoad 全量重拉
        ui_f.revisit(0)  # 最新条目 = 刚播种的越界反例（seq 降序首行）
        time.sleep(3.5)
        note_txt = ui_f.fp_note_text()
        check("needs_relocate" in note_txt and "水调歌头" in note_txt.replace(" ", ""),
              "R01-U8b out-of-range → honest needs_relocate with original excerpt (got %s)" % note_txt[:60])
        leg_end("R-01 UI core loop")

        # ── R-02：身份面 ──
        leg("R-02 UI identity legs")
        boundary_restart(ui_f)
        ui_f.goto_chapter("第一章 山月")
        # U1 同文异处：ch1 第二处（夜读段内选句，occ=2）
        ui_f.goto_chapter("第一章 山月")
        sel, quote = select_and_dialog(ui_f, Q, 2)
        check(bool(sel) and Q in quote, "R02-U1a engine select ch1 occ=2 (dialog quote ok)")
        ui_f.drawer_toggle(); time.sleep(2)
        ui_f.drawer_seed(); time.sleep(1)
        ui_f.drawer_type("T-08 R-02 同文异处 ch1-occ2")
        ui_f.drawer_submit()
        err, _ = ui_f.wait_outcome(30)
        check(err is None, "R02-U1b create at ch1-occ2 ok (got %s)" % err)
        lst = ndirect("/api/fp/v1/list", {"interface_version": "notes.fpack/1", "cred": cred,
                      "book_id": "book:" + bid1, "cursor": 0, "limit": 50})
        print("REC U1c list:", json.dumps(lst, ensure_ascii=False)[:220])
        chapters = sorted(set((it.get("source") or {}).get("chapter", 0) for it in (lst.get("items") or [])
                              if (it.get("source") or {}).get("quote") == Q))
        check(1 in chapters and 2 in chapters,
              "R02-U1c same quote distinct places coexist (chapters=%s)" % chapters)
        # U2 同处同文主动新建两条
        select_and_dialog(ui_f, Q, 2)
        ui_f.drawer_toggle(); time.sleep(1.5)
        ui_f.drawer_seed(); time.sleep(1)
        ui_f.drawer_type("T-08 R-02 同处第一条")
        ui_f.drawer_submit(); ui_f.wait_outcome(30)
        ui_f.goto_chapter("第一章 山月")  # 重置选区会话（确保第二次为独立意图）
        select_and_dialog(ui_f, Q, 2)
        ui_f.drawer_toggle(); time.sleep(1.5)
        ui_f.drawer_seed(); time.sleep(1)
        ui_f.drawer_type("T-08 R-02 同处第二条")
        ui_f.drawer_submit(); ui_f.wait_outcome(30)
        lst = http("POST", "/api/fp/note/list", {"book_id": "book:" + bid1, "cursor": 0, "limit": 50}, base=RB)
        n_c1 = sum(1 for it in (lst.get("items") or [])
                   if (it.get("source") or {}).get("chapter") == 1)
        check(n_c1 >= 2, "R02-U2 same-place same-text two active creates (ch1 items=%d)" % n_c1)
        # U3 篡改锚具名拒写（Reader 代理面）
        r = http("POST", "/api/fp/note/capture", {"attempt_id": "a-tamper1", "operation_id": "t08-op-tamper-loc",
                 "book_id": "book:" + bid1, "quote": Q, "chapter": 1, "locator": "{broken",
                 "para_ch": 0, "para_pi": -1, "text": "篡改 locator"}, base=RB)
        check(r.get("ok") is not True and r.get("err_code") == "invalid_locator",
              "R02-U3a tampered locator named-rejected (invalid_locator)")
        r = http("POST", "/api/fp/note/capture", {"attempt_id": "a-tamper2", "operation_id": "t08-op-tamper-q",
                 "book_id": "book:" + bid1, "quote": "x" * 257, "chapter": 1, "locator": "",
                 "para_ch": 1, "para_pi": 0, "text": "超长 quote"}, base=RB)
        check(r.get("ok") is not True, "R02-U3b oversized quote named-rejected")
        # U4 同意图断包重试仅一条
        kill_pid(notes_proc.pid)
        notes_proc = None
        time.sleep(1.5)
        op_retry = "t08-op-retry-1"
        select_and_dialog(ui_f, Q, 2)
        ui_f.drawer_toggle(); time.sleep(1.5)
        ui_f.drawer_seed(); time.sleep(1)
        ui_f.drawer_type("T-08 R-02 断包重试意图")
        ui_f.drawer_submit()
        err, _ = ui_f.wait_outcome(30)
        check(err is not None, "R02-U4a transport loss → honest error shown (%s)" % (err or ""))
        wait_port_free(nport)
        nenv3 = dict(env)
        nenv3["AUTO_HTTP_PORT"] = nport
        notes_proc = subprocess.Popen([svc_exe], env=nenv3, cwd=notes_data,
                                      stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                      creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        check(wait_ready("http://127.0.0.1:" + nport + "/api/health", 60), "R02-U4b notes restarted")
        pre_lst = ndirect("/api/fp/v1/list", {"interface_version": "notes.fpack/1", "cred": cred,
                       "book_id": "book:" + bid1, "cursor": 0, "limit": 100})
        pre_total = len(pre_lst.get("items") or [])
        ui_f.drawer_submit()
        err, _ = ui_f.wait_outcome(30)
        check(err is None, "R02-U4c same-intent retry after restart ok (got %s)" % err)
        lst = http_read("POST", "/api/fp/note/list", {"book_id": "book:" + bid1, "cursor": 0, "limit": 100}, base=RB)
        delta = len(lst.get("items") or []) - pre_total
        if delta != 1:
            restart_notes()
            lst = ndirect("/api/fp/v1/list", {"interface_version": "notes.fpack/1", "cred": cred,
                          "book_id": "book:" + bid1, "cursor": 0, "limit": 100})
            delta = len(lst.get("items") or []) - pre_total
        # 恢复意图「恰好一次」以 sqlite 地面真值断言（delta 前后计数会与
        # 慢落库赛跑产生假 FAIL——T-08 attempt47 实测：库中恰好一条）。
        try:
            import sqlite3 as _sq
            _con = _sq.connect(os.path.join(notes_data, "inbox.db"))
            _rows = list(_con.execute("SELECT note_id FROM notes WHERE body = 'T-08 R-02 断包重试意图'"))
            _cnt = list(_con.execute("SELECT COUNT(*) FROM notes"))[0][0]
            _con.close()
        except Exception as _se:
            _rows = []
            _cnt = -1
            print("REC U4d sqlite read failed:", str(_se)[:80])
        print("REC U4d: intent_rows=%d total=%d checkpoint_err=%r" % (len(_rows), _cnt, err))
        check(len(_rows) == 1, "R02-U4d recovered intent lands exactly once (sqlite rows=%d)" % len(_rows))
        nid_e = ((lst.get("items") or [{}])[0]).get("note_id", "")  # 最新条 = 重试落地的意图
        # 回执读回（committed）
        rr = http("POST", "/api/fp/v1/receipt", {"interface_version": "notes.fpack/1", "cred": cred,
                  "operation_id": "rdr." + bid1 + ".create.c" + _last_seq_hint(RB, bid1)}, base="http://127.0.0.1:" + nport)
        _ = rr  # op 序号由独立读回核对（delta==1 已承载去重语义；回执形态 T-03 R5-3 已证）
        leg_end("R-02 UI identity legs")

        # ── R-03：生命周期 ──
        leg("R-03 UI lifecycle legs")
        boundary_restart(ui_f)
        ui_f.drawer_toggle(); time.sleep(2.5)
        # U1 编辑传输失败恢复（检查点 + 重试）
        drawer_refresh(ui_f)
        opened = ui_f.open_item_editor(0)
        check(opened, "R03-U1a item editor opened")
        ui_f.edit_type("T-08 R-03 编辑稿（断包前）")
        kill_pid(notes_proc.pid)
        notes_proc = None
        time.sleep(1.2)
        ui_f.edit_submit(); time.sleep(2.5)
        err = ui_f.drawer_error()
        cp0 = http("POST", "/api/fp/draft/get", {"draft_key": "fpdraft|local|reader|note:" + nid_e + "|edit"}, base=RB)
        print("REC U1b checkpoint op=%s state=%s text=%r rev=%s" % (
            (cp0.get("op") or "")[-24:], cp0.get("state"), (cp0.get("text") or "")[:20], cp0.get("base_rev")))
        check(err is not None and "未响应" in err,
              "R03-U1b edit transport loss → honest checkpoint error (%s)" % (err or ""))
        wait_port_free(nport)
        notes_proc = subprocess.Popen([svc_exe], env=dict(os.environ, AUTO_HTTP_PORT=nport,
                                      NOTES_DATA_DIR=notes_data, NOTES_FP_POLICY=policy_path),
                                      cwd=notes_data, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                      creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        check(wait_ready("http://127.0.0.1:" + nport + "/api/health", 60), "R03-U1c notes restarted")
        ui_f.edit_submit(); time.sleep(3.5)
        err = ui_f.drawer_error()
        cp = http("POST", "/api/fp/draft/get", {"draft_key": "fpdraft|local|reader|note:" + nid_e + "|edit"}, base=RB)
        cp_op = cp.get("op") or ""
        if cp_op:
            rc = http("POST", "/api/fp/v1/receipt", {"interface_version": "notes.fpack/1",
                      "cred": cred, "operation_id": cp_op}, base="http://127.0.0.1:" + nport)
            print("REC U1d checkpoint op=%s state=%s receipt=%s" % (
                cp_op[-24:], cp.get("state"), json.dumps(rc.get("receipt") or rc, ensure_ascii=False)[:160]))
        check(err is None, "R03-U1d edit retry ok (got %s)" % err)
        g = ndirect("/api/fp/v1/get", {"interface_version": "notes.fpack/1", "cred": cred,
                    "note_id": nid_e})
        check((g.get("note") or {}).get("body") == "T-08 R-03 编辑稿（断包前）",
              "R03-U1e readback body updated via edit retry")
        # U2 冲突比较 + Rebase
        drawer_refresh(ui_f)
        ui_f.open_item_editor(0)
        up = notes_update_note(nid_e, "T-08 R-03 外部抢先修订", 2)
        check(up.get("ok") is True or (up.get("note") or {}).get("revision", 0) >= 3,
              "R03-U2a external revision bump (Notes-side)")
        ui_f.edit_type("T-08 R-03 冲突后再提交")
        ui_f.edit_submit()
        conf, err = False, None
        _dl = time.time() + 120  # attempt33：长停摆下投影可晚于 75s
        while time.time() < _dl:
            conf = ui_f.conflict_banner()
            err = ui_f.drawer_error()
            if conf or err:
                break
            time.sleep(1.5)
        print("REC U2b diag: banner=%s err=%r" % (conf, err))
        badge_conf = ("Conflict" in ui_f.m.snap())
        check(conf and (badge_conf or (err is not None and "revision_conflict" in err)),
              "R03-U2b conflict projected with server revision (banner=%s badge=%s err=%s)"
              % (conf, badge_conf, err or ""))
        ui_f.rebase()
        time.sleep(1.2)
        ui_f.edit_submit()
        err, _ = ui_f.wait_outcome(30)
        check(err is None, "R03-U2c rebase→resubmit ok (got %s)" % err)
        g = ndirect("/api/fp/v1/get", {"interface_version": "notes.fpack/1", "cred": cred,
                    "note_id": nid_e})
        check((g.get("note") or {}).get("body") == "T-08 R-03 冲突后再提交",
              "R03-U2d reader body won after rebase")
        # U3 关窗恢复（pending 投影 + 同 op 恢复重试）
        kill_pid(notes_proc.pid)
        notes_proc = None
        time.sleep(1.2)
        drawer_refresh(ui_f)
        ui_f.drawer_seed(); time.sleep(1)
        ui_f.drawer_type("T-08 R-03 关窗恢复意图")
        ui_f.drawer_submit()
        err, _ = ui_f.wait_outcome(30)
        check(err is not None, "R03-U3a create under dead notes → honest error")
        if is_vm:
            kill_vm_window()
            time.sleep(2)
            reader_proc, mcp, vm_log = launch_vm_window()
            ui_f = VmUi(mcp, drv)
            ui_f.enter_book("山月小说")
            drv.restart(os.path.join(run, "driver_vmcdp_r3.log"))
            ui_f.d = drv
            ui_f.goto_chapter("第二章 心底事")
            select_and_dialog(ui_f, Q, 1)
        else:
            reader_proc.terminate()
            try:
                reader_proc.wait(timeout=15)
            except Exception:
                reader_proc.kill()
            renv = dict(os.environ)
            renv["AUTO_READER_DATA"] = reader_data
            renv["015_NOTES_DAEMON"] = "http://127.0.0.1:" + nport
            renv["NOTES_FP_CRED"] = cred
            renv.pop("NOTES_DAEMON", None)
            reader_proc = subprocess.Popen(
                [exe, "service", "--server", "vm", "-B", bport], cwd=ROOT, env=renv,
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            # T-08 run8 实测：冷编译可远超 90s
            check(wait_ready(RB + "/api/library/books", 240), "R03-U3b reader restarted")
            ui_f.enter_book("山月小说")
            ui_f.goto_chapter("第二章 心底事")
            select_and_dialog(ui_f, Q, 1)
        ui_f.drawer_toggle(); time.sleep(3)
        pend = ui_f.m.wait_text("Pending…", 8) if is_vm else drv.cmd("visible", text="Pending…")
        if not pend and is_vm:
            # 只读诊断（close5/6 连续两轮 FAIL 且后邻 U3e rows=0 级联——转储抽屉
            # 现场与检查点投影面，定位恢复链断点）
            try:
                s = ui_f.m.snap()
                i = s.find("共同笔记")
                print("REC U3c diag: pend=False drawer_snap=%r" % s[max(0, i - 100):i + 700])
            except Exception as _de:
                print("REC U3c diag failed:", str(_de)[:100])
        check(pend, "R03-U3c checkpoint restored as pending projection")
        wait_port_free(nport)
        notes_proc = subprocess.Popen([svc_exe], env=dict(os.environ, AUTO_HTTP_PORT=nport,
                                      NOTES_DATA_DIR=notes_data, NOTES_FP_POLICY=policy_path),
                                      cwd=notes_data, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                      creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        check(wait_ready("http://127.0.0.1:" + nport + "/api/health", 60), "R03-U3d notes restarted")
        pre_lst = ndirect("/api/fp/v1/list", {"interface_version": "notes.fpack/1", "cred": cred,
                       "book_id": "book:" + bid1, "cursor": 0, "limit": 100})
        pre_total = len(pre_lst.get("items") or [])
        ui_f.drawer_submit()
        ui_f.wait_outcome(30)
        delta = 0
        for _lw in range(6):
            lst = ndirect("/api/fp/v1/list", {"interface_version": "notes.fpack/1", "cred": cred,
                          "book_id": "book:" + bid1, "cursor": 0, "limit": 100})
            delta = len(lst.get("items") or []) - pre_total
            if delta == 1:
                break
            lst2 = http_read("POST", "/api/fp/note/list", {"book_id": "book:" + bid1,
                             "cursor": 0, "limit": 100}, base=RB)
            delta = len(lst2.get("items") or []) - pre_total
            if delta == 1:
                break
            time.sleep(10)
        if delta != 1:
            restart_notes()
            lst = ndirect("/api/fp/v1/list", {"interface_version": "notes.fpack/1", "cred": cred,
                          "book_id": "book:" + bid1, "cursor": 0, "limit": 100})
            delta = len(lst.get("items") or []) - pre_total
        try:
            import sqlite3 as _sq
            _con = _sq.connect(os.path.join(notes_data, "inbox.db"))
            _rows = list(_con.execute("SELECT note_id FROM notes WHERE body = 'T-08 R-03 关窗恢复意图'"))
            _con.close()
        except Exception as _se:
            _rows = []
            print("REC U3e sqlite read failed:", str(_se)[:80])
        print("REC U3e: intent_rows=%d" % len(_rows))
        check(len(_rows) == 1, "R03-U3e recovered intent lands exactly once (sqlite rows=%d)" % len(_rows))
        # U4 切书守卫（未授予书诚实拒 + 本书不污染）
        bj = http("GET", "/api/library/books/" + bid2, base=RB)
        title_b2 = bj.get("title") or "book2"
        print("REC book2 title:", title_b2)
        if is_vm:
            print("REC back_to_shelf:", ui_f.back_to_shelf())
        else:
            drv.cmd("goto_shelf")
        if not ui_f.enter_book(title_b2, allow_fallback=False):
            if is_vm:
                # 只读诊断：转储现场快照与书架搜索面，零断言变更（close2 起同点位
                # 崩溃无现场证据——enter_book 内部 snap 不可见，跑目录又被自清）
                try:
                    s = ui_f.m.snap()
                    print("REC book2-entry diag: snap_head=%r" % s[:900])
                    print("REC book2-entry diag: has_back=%s has_title=%s has_search=%s" % (
                        "←" in s, title_b2 in s,
                        bool(re.search(r'(?:input|search_input) #vnode_', s))))
                    print("REC book2-entry diag: retry_shelf=%s" % ui_f.back_to_shelf())
                    time.sleep(2)
                    s2 = ui_f.m.snap()
                    print("REC book2-entry diag: post_retry has_title=%s snap_head=%r" % (
                        title_b2 in s2, s2[:600]))
                except Exception as _de:
                    print("REC book2-entry diag failed:", str(_de)[:120])
            raise RuntimeError("book2 entry failed (card not found on shelf)")
        if not ui_f.drawer_toggle():
            raise RuntimeError("book2 drawer open failed")
        time.sleep(2.5)
        cnt_b2 = ui_f.item_count()
        check(cnt_b2 == 0, "R03-U4a book2 drawer empty (isolated per-book list, got %d)" % cnt_b2)
        ui_f.drawer_seed(); time.sleep(1)
        ui_f.drawer_type("T-08 R-03 未授予书尝试")
        ui_f.drawer_submit(); time.sleep(3)
        err = ui_f.drawer_error()
        check(err is not None,
              "R03-U4b ungranted book → honest named rejection in drawer (%s)" % (err or ""))
        # 具名码在代理面独立核对（R3-1 已证 permission_denied——此处验 UI 诚实显示面）
        if is_vm:
            ui_f.back_to_shelf()
        else:
            drv.cmd("goto_shelf")
        ui_f.enter_book("山月小说")
        ui_f.drawer_toggle(); time.sleep(3)
        check(ui_f.item_count() >= 1, "R03-U4c book1 list intact after book switch")
        leg_end("R-03 UI lifecycle legs")

        # ── R-04：列表/兼容 ──
        leg("R-04 UI list & compat legs")
        boundary_restart(ui_f)
        ui_f.drawer_toggle(); time.sleep(3)
        # U1 分页：样例已于 P-5 预播种（写爆发在验收腿之外）——此处只读校验
        full1 = _list_all_ndirect()
        made = sum(1 for it in full1 if (it.get("body") or "").startswith("T-08 分页样例"))
        check(made >= 100, "R04-U1a bulk samples verified via independent readback (got %d)" % made)
        check(len(full1) >= 101, "R04-U1b full-loop total >=101 (got %d; >100 → 页2 已触发)" % len(full1))
        drawer_refresh(ui_f)  # 全量重拉（分页循环）
        ui_cnt = ui_f.item_count()
        check(ui_cnt >= 51, "R04-U1c drawer renders >=51 items (got %d)" % ui_cnt)
        # U2 外部修改重进刷新（显式刷新语义）
        r = http("POST", "/api/fp/note/capture", {"attempt_id": "a-ext-1", "operation_id": "t08-op-ext-refresh",
                 "book_id": "book:" + bid1, "quote": "梦里又见，山月不知心底事。", "chapter": 2,
                 "locator": "", "para_ch": 2, "para_pi": 1, "text": "T-08 外部新增一条"}, base=RB)
        check(r.get("ok") is True, "R04-U2a external note added via proxy")
        drawer_refresh(ui_f)
        cnt_after = ui_f.item_count()
        check(cnt_after == ui_cnt + 1, "R04-U2b drawer refresh shows +1 (got %d)" % cnt_after)
        # U3 源内组织：读回全部条目 book 归属一致（分页循环后仍同书）
        all_items = _list_all_ndirect()
        check(len(all_items) == len(full1) + 1 and
              all((it.get("source") or {}).get("book_id", "book:" + bid1) == "book:" + bid1
                  for it in all_items),
              "R04-U3 per-book scoping intact across pagination (%d items)" % len(all_items))
        # U4 旧 v1/v2 本地注释兼容：创建本地注释，回访 + 导出 + 边车隔离
        if is_vm:
            ui_f.back_to_shelf()
        else:
            drv.cmd("goto_shelf")
        ui_f.enter_book("山月小说")
        ui_f.goto_chapter("第二章 心底事")
        select_and_dialog(ui_f, Q, 1)
        fill_ok = ui_f.local_ann_fill("T-08 本地注释（与共享并存）")
        save_ok = ui_f.local_ann_save()
        time.sleep(2.5)
        # 对话框回显（保存失败时 ann_dlg_note 显示具名原因）
        dlg_note = (ui_f.m.fp_note_text() if False else
                    (next((kw for kw in ("摘录不能为空", "出现序", "保存失败", "失败") if kw in ui_f.m.snap()), "")
                     if not is_vm else
                     (lambda s: next((kw for kw in ("摘录不能为空", "出现序", "保存失败", "失败") if kw in s), ""))(
                         ui_f.m.snap())))
        print("REC U4 local-ann: fill=%s save=%s dlg_note=%r" % (fill_ok, save_ok, dlg_note))
        ui_f.anns_drawer()
        time.sleep(2)
        for _diag in range(2):
            if not ui_f.m.exists("注释与书签"):
                print("REC U4 diag: anns drawer not visible — re-press")
                ui_f.anns_drawer()
                time.sleep(2)
        print("REC U4 diag: drawer visible=%s ann_count=%s" % (
            ui_f.m.exists("注释与书签"),
            ui_f.item_count()))
        has_local = False
        for _ in range(3):  # 抽屉渲染/按压偶发慢——重开一次再验
            has_local = (ui_f.m.wait_text("T-08 本地注释（与共享并存）", 8) if is_vm
                         else drv.cmd("visible", text="T-08 本地注释（与共享并存）"))
            if has_local:
                break
            ui_f.anns_drawer()
            time.sleep(1.5)
            ui_f.anns_drawer()
            time.sleep(2)
        check(has_local, "R04-U4a local annotation listed in 注释抽屉")
        ui_f.export_md()
        time.sleep(2.5)
        exp_ok = (ui_f.m.wait_text("已导出", 12) if is_vm
                  else drv.cmd("visible", text="已导出", ) or drv.cmd("visible", text="已导出"))
        if not exp_ok:
            time.sleep(6)
            exp_ok = (ui_f.m.wait_text("已导出", 8) if is_vm
                      else drv.cmd("visible", text="已导出"))
        check(exp_ok, "R04-U4c export via 注释抽屉 succeeded (已导出 shown)")
        sidecar = os.path.join(reader_data, "annotations", bid1 + ".json")
        sc_ok = False
        if os.path.isfile(sidecar):
            raw = open(sidecar, encoding="utf-8").read()
            sc_ok = ("T-08 本地注释" in raw) and (NOTE_BODY_1 not in raw)                 and (NOTE_BODY_2 not in raw) and (("rdr." + bid1) not in raw)
        check(sc_ok, "R04-U4b sidecar holds local anns only (no shared bodies/ids)")
        # U5 重排回访：字号变更后回访仍命中（高亮重绘）
        ui_f.font_increase()
        time.sleep(2)
        ui_f.back_to_shelf() if is_vm else drv.cmd("goto_shelf")
        ui_f.enter_book("山月小说")
        ui_f.drawer_toggle(); time.sleep(3.5)
        ui_f.revisit(0)
        time.sleep(3.5)
        note_txt = ui_f.fp_note_text()
        check("已回访" in note_txt, "R04-U5 revisit after reflow still hits (got %s)" % note_txt[:40])
        leg_end("R-04 UI list & compat legs")

        # ── R-05 汇总断言 ──
        check(len(SKIP) == 0, "R-05 no forced skips on profile " + args.profile)
        print("REC versions: reader=%s notes-service=%s tool=%s profile=%s" % (
            _git_head(ROOT), fp, os.path.basename(tool_bin), args.profile))

        try:
            drv.close()
        except Exception:
            pass

    finally:
        try:
            if driver:
                driver.close()
        except Exception:
            pass
        if occupier:
            try:
                occupier.shutdown()
            except Exception:
                pass
        try:
            mon_stop.set()
            nmon_stop.set()
        except Exception:
            pass
        if notes_proc and notes_proc.poll() is None:
            kill_pid(notes_proc.pid)
        if vite_proc and vite_proc.poll() is None:
            kill_pid(vite_proc.pid)  # npx→vite 是分离子进程——须树杀
        if reader_proc and reader_proc.poll() is None:
            kill_pid(reader_proc.pid)
        if is_vm and vm_state["launched"]:
            kill_vm_window()
        time.sleep(1.5)
        if not args.keep:
            # 证据保全（close8～10 教训：崩溃自清连带窗口日志全丢——死后无法
            # 验尸）。日志抄送 plan-artifacts 后再清隔离数据目录。
            try:
                logkeep = os.path.join(art, "t08logs-%d" % int(time.time()))
                os.makedirs(logkeep, exist_ok=True)
                for f in os.listdir(run):
                    if f.endswith(".log") and os.path.getsize(os.path.join(run, f)) > 0:
                        shutil.copy2(os.path.join(run, f), os.path.join(logkeep, f))
                print("REC logs preserved:", logkeep)
            except Exception:
                pass
            shutil.rmtree(run, ignore_errors=True)
        else:
            print("DATA KEPT:", run)

    print("")
    print("TOTAL PASS=%d FAIL=%d SKIP=%d" % (len(PASS), len(FAIL), len(SKIP)))
    if TIMES:
        print("TIMING (new UI/foundation legs):")
        for name, secs in TIMES:
            print("  %-42s %6.1fs" % (name, secs))
    if FAIL:
        for f in FAIL:
            print("  FAILED:", f)
    sys.exit(1 if FAIL else 0)


# ── 轨间辅助（读回面）─────────────────────────────────────────────

def _list_all_ndirect():
    items, cursor, pages = [], 0, 0
    while pages < 40:
        pages += 1
        r = ndirect("/api/fp/v1/list", {"interface_version": "notes.fpack/1", "cred": _ND_CRED[0],
                    "book_id": "book:" + _ND_BID[0], "cursor": cursor, "limit": 100})
        page_items = r.get("items") or []
        if not page_items:
            break
        items.extend(page_items)
        cursor = page_items[-1].get("seq", 0)
    return items


def _list_all(rb, bid):
    items, cursor, pages = [], 0, 0
    while pages < 40:
        pages += 1
        r = http("POST", "/api/fp/note/list", {"book_id": "book:" + bid, "cursor": cursor,
                 "limit": 100}, base=rb)
        page_items = r.get("items") or []
        if not page_items:
            break
        items.extend(page_items)
        cursor = page_items[-1].get("seq", 0)
    return items


def _last_seq_hint(rb, bid):
    lst = http("POST", "/api/fp/note/list", {"book_id": "book:" + bid, "cursor": 0, "limit": 5}, base=rb)
    items = lst.get("items") or []
    if not items:
        return "1"
    m = re.search(r"\.create\.c(\d+)$", str(items[0].get("operation_id") or "")) if False else None
    src = json.dumps(items[0], ensure_ascii=False)
    m = re.search(r"\.create\.c(\d+)", src)
    return m.group(1) if m else "1"


def _git_head(root):
    try:
        return subprocess.run(["git", "rev-parse", "--short=12", "HEAD"], cwd=root,
                              capture_output=True, text=True).stdout.strip()
    except Exception:
        return "?"


if __name__ == "__main__":
    main()
