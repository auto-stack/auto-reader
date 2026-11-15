#!/usr/bin/env python3
# verify_featurepack_host.py — READER-013 T-03：FeaturePack 宿主链生产输入验证
# （R-02/03/04 故障对照；隔离资源；服务级直启仅作开发证据——本脚本以生产形态
# 输入驱动：OS 供给脚本受管凭据 + 发布件 notes-service.exe + 仅生产键注入）。
#
# 覆盖（READER-013 T-03；R 定义 = auto-os PLAN-067 §5）：
#   R-2 客户端地址键：015_NOTES_DAEMON 注入 → Reader 后端 fp 基址跟随；
#       非默认端口 + 17819 零监听 → 硬编码回退被排除。
#   R-3 每宿主凭据/授权：合法 cred + 授予 scope → capture ok；
#       未授予书 → permission_denied（零写入）；撤销 → 拒；再授予 → 恢复。
#   R-4 故障对照：服务被杀 → Reader 可继续读（服务不可达可继续读——r2 合同）
#       且 capture 诚实传输失败；错版 interface 占用 → 诚实失败、占用者存活。
#   R-5 消费（G5 同构）：发布件重启后同 operation 重试 → replayed:true
#       （committed 回执跨杀/重启持久——OS committed n-13 回执的 Reader 侧消费）。
#
# 生产输入形态（缺一即具名 SKIP 非零）：
#   1. OS 供给脚本 fp_provision_policy（受管 policy/凭据面；默认 auto-os 主检出
#      scripts/，OS_FP_PROVISION 可覆盖——OS 065 旧脚本未合入前指 067 树）。
#   2. 发布件 notes-service.exe（build_notes_service 产物；默认
#      <auto-notes>/target/release/notes-service.exe，NOTES_SERVICE_EXE 可覆盖）。
#   3. Reader 后端仅注入生产键（015_NOTES_DAEMON + NOTES_FP_CRED）；
#      NOTES_DAEMON 不注入——回退键不得掩盖生产键缺失。
#
# 凭据卫生：cred 只经内存/env 传递，日志仅指纹（脚本输出不归档 cred）。
# 前置：python3；`auto` CLI（PATH 或 AUTO_EXE）；端口 17845/17921/17819 空闲。
import argparse
import json
import os
import shutil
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
PASS, FAIL, SKIP = [], [], []
BPORT = "17845"          # Reader back（VM 服务）
NPORT = "17921"          # Notes 发布件（非默认——R-2 回退排除）
DEFPORT = "17819"        # 生产缺省端口——本测试必须零监听
RB = "http://127.0.0.1:" + BPORT


def check(cond, name):
    (PASS if cond else FAIL).append(name)
    print(("PASS " if cond else "FAIL ") + name)


def skip(name, reason):
    SKIP.append(name)
    print("SKIP", name, "-", reason)


def http(method, path, body=None, base=RB, timeout=30):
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


def port_free(port):
    import socket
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


BASH_EXE = None  # 模块级解析一次（见 main 前置）


def msys_path(p):
    """subprocess 直启 bash 无 MSYS 参数转换——Windows 盘符路径转 /x/ 形态。"""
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


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--keep", action="store_true")
    args = ap.parse_args()

    global BASH_EXE
    # 显式解析 bash：裸 "bash" 在子进程 PATH 搜索下可能命中 WSL 的
    # System32ash.exe（/d/ 与 D:/ 路径全域不可见 → 127，t03 实测）。
    BASH_EXE = shutil.which("bash")
    if BASH_EXE and "system32" in BASH_EXE.lower():
        skip("P-0 bash resolution", "PATH resolved to WSL bash: " + BASH_EXE)
        print("T03 HOST DONE fails=0 skip-prereq")
        sys.exit(3)
    exe = os.environ.get("AUTO_EXE", "auto")
    prov = os.environ.get("OS_FP_PROVISION",
                          r"D:/autostack/auto-os/scripts/fp_provision_policy.sh")
    svc_exe = os.environ.get("NOTES_SERVICE_EXE",
                             r"D:/autostack/auto-notes/target/release/notes-service.exe")
    epub = os.environ.get("T03_EPUB", os.path.join(
        os.environ.get("TEMP", "/tmp"), "plan897", "book1.epub"))

    run = tempfile.mkdtemp(prefix="t03fp-")
    notes_data = os.path.join(run, "notes-data")
    reader_data = os.path.join(run, "reader-data")
    os.makedirs(notes_data)
    os.makedirs(reader_data)
    policy_path = os.path.join(notes_data, "fp-policy.json")

    notes_proc = None
    reader_proc = None
    occupier = None

    try:
        # ── 前置（缺一具名 SKIP 非零）──
        pre = True
        if not os.path.isfile(svc_exe):
            skip("P-0 published notes-service.exe", "missing: " + svc_exe +
                 "（先跑 auto-os scripts/build_notes_service.sh）")
            pre = False
        else:
            import hashlib
            fp = hashlib.sha256(open(svc_exe, "rb").read()).hexdigest()[:12]
            print("REC published-service sha256:" + fp)
        if not os.path.isfile(prov):
            skip("P-0 provision script", "missing: " + prov +
                 "（OS_FP_PROVISION 覆盖，OS 067 树 scripts/）")
            pre = False
        for p in (BPORT, NPORT, DEFPORT):
            if not port_free(p):
                skip("P-0 port " + p + " free", "port occupied——拒跑（C-04 同律）")
                pre = False
        if not os.path.isfile(epub):
            skip("P-0 EPUB fixture", "missing: " + epub + "（先跑 tests/spec/plan897_make_epub.py）")
            pre = False
        if not pre:
            print("T03 HOST DONE fails=0 skip-prereq")
            sys.exit(3)

        env = dict(os.environ)
        env["NOTES_DATA_DIR"] = notes_data
        env["NOTES_FP_POLICY"] = policy_path

        # ── P-1 受管供给（ensure → cred；私有传递窗）──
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

        # ── P-2 发布件 Notes 服务（manifest bin 语义同构：直启发布件）──
        nenv = dict(env)
        nenv["AUTO_HTTP_PORT"] = NPORT
        notes_proc = subprocess.Popen([svc_exe], env=nenv, cwd=notes_data,
                                      stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                      creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        check(wait_ready("http://127.0.0.1:" + NPORT + "/api/health", 60), "P-2 published notes ready")
        h = http("GET", "/api/health", base="http://127.0.0.1:" + NPORT)
        check(h.get("interface") == "notes.fpack/1", "P-2b strict health interface")

        # ── P-3 Reader 后端（仅生产键；无 NOTES_DAEMON）──
        renv = dict(os.environ)
        renv["AUTO_READER_DATA"] = reader_data
        renv["015_NOTES_DAEMON"] = "http://127.0.0.1:" + NPORT
        renv["NOTES_FP_CRED"] = cred
        renv.pop("NOTES_DAEMON", None)
        reader_proc = subprocess.Popen(
            [exe, "service", "--server", "vm", "-B", BPORT], cwd=ROOT, env=renv,
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        check(wait_ready(RB + "/api/library/books", 90), "P-3 reader back ready (prod keys only)")

        # ── P-4 夹具书 + 授予 ──
        r = http("POST", "/api/library/import", {"path": epub, "author": "", "force": False})
        bid1 = r.get("book_id") or r.get("existing_id")
        check(bool(bid1), "P-4a fixture book imported")
        md = os.path.join(run, "book2.md")
        with open(md, "w", encoding="utf-8") as f:
            f.write("## 一\n第二本书的正文段落。\n")
        r = http("POST", "/api/library/import", {"path": md, "author": "乙", "force": False})
        bid2 = r.get("book_id") or r.get("existing_id")
        check(bool(bid2), "P-4b second book imported (scope contrast)")
        if not bid2:
            print("REC import response:", json.dumps(r, ensure_ascii=False)[:200])
        pr = subprocess.run([BASH_EXE, msys_path(prov), "add-book", bid1], capture_output=True,
                            text=True, env=env, timeout=60, cwd=run)
        check(pr.returncode == 0, "P-4c provision add-book granted")

        Q = "山月不知心底事。"
        OP_R2 = "t03-op-r2-1"

        # ── R-2：生产键消费（17819 零监听 → 注入键 17921 唯一路径）──
        check(port_free(DEFPORT), "R2-0 default port 17819 has NO listener")
        r = http("POST", "/api/fp/note/capture", {"attempt_id": "a-r2", "operation_id": OP_R2,
                 "book_id": "book:" + bid1, "quote": Q, "chapter": 1, "locator": "",
                 "para_ch": 1, "para_pi": 0, "text": "T-03 R2 生产键注入正文"})
        check(r.get("ok") is True, "R2-1 capture via injected 015_NOTES_DAEMON (non-default port)")
        g = http("POST", "/api/fp/note/get", {"note_id": (r.get("note") or {}).get("note_id", "")})
        src = (g.get("note") or {}).get("source") or {}
        check((src.get("source_hash") or "").startswith("sha256:") and src.get("title") == "山月小说",
              "R2-2 real 7-key source through production chain")

        # ── R-3：凭据/授权故障对照 ──
        if not bid2:
            skip("R3-1 ungranted book contrast", "second book import failed")
        else:
            r = http("POST", "/api/fp/note/capture", {"attempt_id": "a-r3a", "operation_id": "t03-op-r3-a",
                 "book_id": "book:" + bid2, "quote": "第二本书的正文段落。", "chapter": 1,
                 "locator": "", "para_ch": 1, "para_pi": 0, "text": "未授予书"})
            check(r.get("err_code") == "permission_denied", "R3-1 ungranted book → permission_denied")
        pr = subprocess.run([BASH_EXE, msys_path(prov), "revoke-book", bid1], capture_output=True,
                            text=True, env=env, timeout=60, cwd=run)
        check(pr.returncode == 0, "R3-2a revoke-book ok")
        r = http("POST", "/api/fp/note/capture", {"attempt_id": "a-r3b", "operation_id": "t03-op-r3-b",
                 "book_id": "book:" + bid1, "quote": Q, "chapter": 1, "locator": "",
                 "para_ch": 1, "para_pi": 0, "text": "撤销后"})
        check(r.get("err_code") == "permission_denied", "R3-2b revoked → permission_denied")
        pr = subprocess.run([BASH_EXE, msys_path(prov), "add-book", bid1], capture_output=True,
                            text=True, env=env, timeout=60, cwd=run)
        r = http("POST", "/api/fp/note/capture", {"attempt_id": "a-r3c", "operation_id": "t03-op-r3-c",
                 "book_id": "book:" + bid1, "quote": Q, "chapter": 1, "locator": "",
                 "para_ch": 1, "para_pi": 0, "text": "再授予后恢复"})
        check(r.get("ok") is True, "R3-3 re-grant → capture ok")

        # ── R-4：故障对照（服务被杀 / 错版占用）──
        kill_pid(notes_proc.pid)
        notes_proc = None
        time.sleep(1.5)
        r = http("GET", "/api/library/books")
        check(r.get("books") is not None or isinstance(r.get("books"), list),
              "R4-1a reader keeps serving with Notes down (可继续读)")
        r = http("POST", "/api/fp/note/capture", {"attempt_id": "a-r4", "operation_id": "t03-op-r4-1",
                 "book_id": "book:" + bid1, "quote": Q, "chapter": 1, "locator": "",
                 "para_ch": 1, "para_pi": 0, "text": "服务被杀后尝试"})
        check(r.get("ok") is not True, "R4-1b capture honest failure (transport)")

        occupier = ThreadingHTTPServer(("127.0.0.1", int(NPORT)), Occupier)
        threading.Thread(target=occupier.serve_forever, daemon=True).start()
        r = http("POST", "/api/fp/note/capture", {"attempt_id": "a-r4b", "operation_id": "t03-op-r4-2",
                 "book_id": "book:" + bid1, "quote": Q, "chapter": 1, "locator": "",
                 "para_ch": 1, "para_pi": 0, "text": "错版占用后尝试"})
        check(r.get("ok") is not True, "R4-2a wrong-interface occupier → honest failure")
        h = http("GET", "/api/health", base="http://127.0.0.1:" + NPORT)
        check(h.get("interface") == "other.svc/9", "R4-2b occupier alive (零误杀)")
        r = http("GET", "/api/library/books")
        check(r.get("books") is not None, "R4-2c reader still serving")
        occupier.shutdown()
        occupier = None
        time.sleep(1.0)

        # ── R-5：发布件重启 → 同 operation 回执持久（G5 消费）──
        notes_proc = subprocess.Popen([svc_exe], env=nenv, cwd=notes_data,
                                      stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                      creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        check(wait_ready("http://127.0.0.1:" + NPORT + "/api/health", 60), "R5-1 published notes restarted")
        r = http("POST", "/api/fp/note/capture", {"attempt_id": "a-r5", "operation_id": OP_R2,
                 "book_id": "book:" + bid1, "quote": Q, "chapter": 1, "locator": "",
                 "para_ch": 1, "para_pi": 0, "text": "T-03 R2 生产键注入正文"})
        check(r.get("ok") is True and r.get("replayed") is True,
              "R5-2 same-op retry after kill/restart → replayed (receipt persisted)")
        rec = http("POST", "/api/fp/v1/receipt", {"interface_version": "notes.fpack/1",
                   "cred": cred, "operation_id": OP_R2}, base="http://127.0.0.1:" + NPORT)
        check(rec.get("status") == "committed" or (rec.get("receipt") or {}).get("status") == "committed",
              "R5-3 receipt committed persisted (n-13 同构消费)")

        # ── 草稿检查点跨重启（Reader 本地面，Notes 无关）──
        DK = "fpdraft|local|reader|create|main"
        http("POST", "/api/fp/draft/put", {"draft_key": DK, "text": "T-03 检查点", "state": "saving",
             "op": "t03-op-x", "base_rev": 0, "input_ver": 1})
        g = http("POST", "/api/fp/draft/get", {"draft_key": DK})
        check(g.get("found") is True and g.get("text") == "T-03 检查点",
              "R5-4 draft checkpoint persists (restore arm)")

    finally:
        if occupier:
            try:
                occupier.shutdown()
            except Exception:
                pass
        if notes_proc and notes_proc.poll() is None:
            kill_pid(notes_proc.pid)
        if reader_proc and reader_proc.poll() is None:
            kill_pid(reader_proc.pid)
        time.sleep(1.0)
        if not args.keep:
            shutil.rmtree(run, ignore_errors=True)
        else:
            print("DATA KEPT:", run)

    print("")
    print("TOTAL PASS=%d FAIL=%d SKIP=%d" % (len(PASS), len(FAIL), len(SKIP)))
    if FAIL:
        for f in FAIL:
            print("  FAILED:", f)
    sys.exit(1 if FAIL else 0)


if __name__ == "__main__":
    main()
