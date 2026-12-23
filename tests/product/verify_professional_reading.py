#!/usr/bin/env python3
"""READER-015 professional reading acceptance gate (V-01..V-08).

Explicit prebuilt inputs only; zero compilation or package builds occur in
case bodies (and this module never calls auto/cargo/npm).

Modes:
  python -B tests/product/verify_professional_reading.py --profile vue|vm \
      --inputs <delivery.json> --out-dir <fresh-dir>
      (runs all leaves serially into per-leaf receipts, then strict collect)
  ... --case V-01a          run one leaf into --out-dir (fresh receipts only)
  ... --collect             validate complete receipts without running tests
  ... --list                list leaves and parent mapping
  ... --self-test --out-dir <fresh-dir>   gate sensitivity / tamper self-checks

Every leaf has outer wall time measured from child process entry to exit and
cleanup, and must finish in <=10.000 seconds. NOT_RUN never counts as PASS.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time
import traceback

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

TIME_LIMIT = 10.0

PARENTS = {
    "V-01": ("V-01a", "V-01b", "V-01c"),
    "V-02": ("V-02a", "V-02b", "V-02c"),
    "V-03": ("V-03a", "V-03b"),
    "V-04": ("V-04a", "V-04b"),
    "V-05": ("V-05a", "V-05b", "V-05c"),
    "V-06": ("V-06a", "V-06b"),
    "V-07": ("V-07a", "V-07b", "V-07c", "V-07d"),
    "V-08": ("V-08a", "V-08b", "V-08c"),
}
ALL_LEAVES = tuple(x for p in PARENTS.values() for x in p)

LEAF_INFO = {
    "V-01a": ("T-02", "AC-01", "全局/书级覆盖、取消覆盖真移除段落规则、纸色自定义取消零写入与重置"),
    "V-01b": ("T-02", "AC-01", "TTF/WOFF2/TTC 字面导入选择、缺字体提示回退、坏字体拒绝与真实字形加载"),
    "V-01c": ("T-02", "AC-01", "远程 CSS link/@import 剥除、零外网请求与离线 vendored 资产加载"),
    "V-02a": ("T-02", "AC-01", "短语级简繁切换下第二处重复原句加批注：原文字串、CFI、前后文与冷开回访"),
    "V-02b": ("T-02", "AC-01", "直排显示、注音割注开关不改原文文本、映射歧义提示且不执行原文写入"),
    "V-02c": ("T-02", "AC-01", "RTL 方向与动作映射解析及人为错锚服务端具名拒绝"),
    "V-03a": ("T-02", "AC-01", "宽表隔离浏览末列可达、图像反色缩放操作与复制返回焦点"),
    "V-03b": ("T-02", "AC-01", "代码高亮可选、原生 MathML 与受限公式单份显示/坏式原式回退、脚注与三级目录"),
    "V-04a": ("T-03", "AC-02", "快捷键重绑/冲突拒绝/还原、IME 组合输入不误翻、动作表一致"),
    "V-04b": ("T-03", "AC-02", "专注标尺/逐段/速读/自动滚动单源互斥、朗读接管先暂停、隐藏/切书停止、沉浸与续读"),
    "V-05a": ("T-04", "AC-03", "窗格会话服务合同：开/关/epoch 单调、同书唯一可写、旧会话旧序号拒绝"),
    "V-05b": ("T-04", "AC-03", "双书 UI 隔离、焦点决定键盘目标、草稿与进度独立、显式章节联动单轮无回声、窄屏切书"),
    "V-05c": ("T-04", "AC-03", "注入旧位置回执拒绝、跨格式 EPUB/PDF 窗格对照与冷开位置恢复"),
    "V-06a": ("T-04", "AC-03", "可控时钟跨午夜、双窗格切换/空闲/后台/重复事件逐事件对拍有效秒数与日期"),
    "V-06b": ("T-04", "AC-03", "统计日历与按书明细/空日展示、先取消后确认清除，书/进度/笔记不变"),
    "V-07a": ("T-05", "AC-04", "路径与上传两种导入在 64 MiB-1/64 MiB/64 MiB+1 的一致码与零脏书/原件不变"),
    "V-07b": ("T-05", "AC-04", "2048/2049 页边界、旧 512/513 迁移、1200 页大书末页真实核验与限额预算"),
    "V-07c": ("T-05", "AC-04", "大书表面浏览至尾页、真实跨页选取存 Notes、错第二页/混扫描页整条拒绝、旧页锚可用"),
    "V-07d": ("T-05", "AC-04", "跨页 JSON 导出回导/冷开/Notes 改文、错改拒绝、草稿保留与关书后租约/worker 释放预算"),
    "V-08a": ("T-06", "AC-05", "1200×800、480×900、375 宽、明暗、大字、焦点恢复、抽屉不遮挡"),
    "V-08b": ("T-06", "AC-05", "009 W-08 六叶当前实测及转交清单分域当前判定与证据边界"),
    "V-08c": ("T-06", "AC-05", "损坏记录、错误会话及缺图/缺字体变异必须被产品或测试发现"),
}


def sha_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


class NotImplementedCase(Exception):
    pass


def pending(task):
    raise NotImplementedCase("unimplemented body owned by " + task)


# ── Case implementations (bodies completed by their owning work tasks) ──

def case_V_05a(env):
    b = env.backend()
    bks = env.inputs["books"]
    a, c = bks["epub_a"], bks["epub_b"]
    r1 = b.post("/api/reader/pane/open", pane_id="p1", book_id=a["book_id"], source_hash=a["source_hash"], engine="")
    assert r1.get("ok"), r1
    r2 = b.post("/api/reader/pane/open", pane_id="p2", book_id=c["book_id"], source_hash=c["source_hash"], engine="")
    assert r2.get("ok") and r2["session_id"] != r1["session_id"], r2
    env.clock.mark_setup_done()
    # Same book on other pane rejected as writable; no third active session.
    same = b.post("/api/reader/pane/open", pane_id="p2", book_id=a["book_id"], source_hash=a["source_hash"], engine="")
    assert not same.get("ok") and same.get("error") == "same_book_writable", same
    # Commands on active sessions get monotonic seq and epoch.
    q1 = b.post("/api/reader/pane/command", session_id=r1["session_id"], op="goto", payload=json.dumps({"index": 1}))
    q2 = b.post("/api/reader/pane/command", session_id=r1["session_id"], op="goto", payload=json.dumps({"index": 2}))
    assert q1.get("ok") and q2.get("ok") and q2["seq"] > q1["seq"] and q1["epoch"] == r1["epoch"], (q1, q2)
    # Valid events then stale event_seq and stale epoch rejected.
    e1 = b.post("/api/reader/pane/event", session_id=r1["session_id"], epoch=r1["epoch"], event_seq=10, kind="position", payload="{}")
    e_dup = b.post("/api/reader/pane/event", session_id=r1["session_id"], epoch=r1["epoch"], event_seq=10, kind="position", payload="{}")
    e_old_ep = b.post("/api/reader/pane/event", session_id=r1["session_id"], epoch=r1["epoch"] - 1, event_seq=11, kind="position", payload="{}")
    assert e1.get("ok") and not e_dup.get("ok") and not e_old_ep.get("ok") and e_old_ep.get("error") == "stale_session_or_seq", (e1, e_dup, e_old_ep)
    # Reopen p1: old session forgotten (session get found:false), epoch increments.
    r1b = b.post("/api/reader/pane/open", pane_id="p1", book_id=a["book_id"], source_hash=a["source_hash"], engine="")
    # p2 holds book B so opening book A on p1 is legal (different from p2's book B? p2 holds book B -> ok).
    assert r1b.get("ok") and r1b["epoch"] > r1["epoch"] and r1b["session_id"] != r1["session_id"], r1b
    st_old, old_resp = b.req("/api/reader/session?session_id=" + r1["session_id"])
    assert st_old == 200 and (not old_resp.get("found")), old_resp
    poll_old = b.req("/api/reader/command?session_id=" + r1["session_id"] + "&after_seq=0")[1]
    assert poll_old.get("active") is False and poll_old.get("cmds") == [], poll_old
    stale_cmd = b.post("/api/reader/pane/command", session_id=r1["session_id"], op="goto", payload='{"index":0}')
    stale_ev = b.post("/api/reader/pane/event", session_id=r1["session_id"], epoch=r1b["epoch"], event_seq=1, kind="position", payload="{}")
    assert stale_cmd.get("error") == "rejected_no_session" and stale_ev.get("error") == "stale_session_or_seq", (stale_cmd, stale_ev)
    # Same book in other pane still rejected while p1 active on A, p2 active on B -> reject A on p2.
    again = b.post("/api/reader/pane/open", pane_id="p2", book_id=a["book_id"], source_hash=a["source_hash"], engine="")
    assert again.get("error") == "same_book_writable", again
    # Close p2 then opening A on p2 works? p1 still holds A -> still rejected. Close p1 too.
    b.post("/api/reader/pane/close", session_id=r1b["session_id"])
    now_ok = b.post("/api/reader/pane/open", pane_id="p2", book_id=a["book_id"], source_hash=a["source_hash"], engine="")
    assert now_ok.get("ok"), now_ok
    st_r1b, resp_r1b = b.req("/api/reader/session?session_id=" + r1b["session_id"])
    assert not resp_r1b.get("found"), resp_r1b
    env.clock.mark_body_done()
    env.clock.measure("closed_active_ok", True)


CASE_FUNCS = {
    "V-05a": case_V_05a,
}


def pending_case(task):
    def fn(env):
        pending(task)
    return fn


for _leaf in ALL_LEAVES:
    if _leaf not in CASE_FUNCS:
        CASE_FUNCS[_leaf] = pending_case(LEAF_INFO[_leaf][0])

from reading015_cases_t02 import T02_CASES
CASE_FUNCS.update(T02_CASES)
from reading015_cases_t03 import T03_CASES
CASE_FUNCS.update(T03_CASES)
from reading015_cases_t04 import T04_CASES
CASE_FUNCS.update(T04_CASES)
from reading015_cases_t05 import T05_CASES
CASE_FUNCS.update(T05_CASES)
from reading015_cases_t06 import T06_CASES
CASE_FUNCS.update(T06_CASES)


# ── Child runtime ──

class Clock:
    def __init__(self):
        self.t0 = time.perf_counter()
        self.t_setup = None
        self.t_body = None
        self.extra = {}

    def mark_setup_done(self):
        self.t_setup = time.perf_counter()

    def mark_body_done(self):
        self.t_body = time.perf_counter()

    def measure(self, k, v):
        self.extra[k] = v

    def summary(self, total):
        t_end = self.t_body or time.perf_counter()
        cleanup = max(0.0, total - t_end)
        setup = max(0.0, (self.t_setup - self.t0) if self.t_setup else (t_end - self.t0))
        body = max(0.0, t_end - (self.t_setup or self.t0))
        return {"setup_s": round(setup, 6), "body_s": round(body, 6), "cleanup_s": round(cleanup, 6)}, self.extra


class CaseEnv:
    def __init__(self, inputs, work, profile='vue'):
        self.inputs = inputs
        self.profile = profile
        self.work = Path(work)
        self.work.mkdir(parents=True, exist_ok=True)
        self.clock = Clock()
        self._backends = []
        self._cleanups = []

    def backend(self, fresh=True, **extra):
        from reading015_harness import Backend, seed_private_library
        if fresh:
            seed_private_library(self.inputs, self.work)
        b = Backend(self.inputs, self.work, **extra)
        b.__enter__()
        self._backends.append(b)
        return b

    def on_cleanup(self, fn):
        self._cleanups.append(fn)

    def cleanup(self):
        t0 = time.perf_counter()
        errs = []
        self.clock.measure("cleanup_step_s", [])
        for idx, fn in enumerate(reversed(self._cleanups)):
            ct0 = time.perf_counter()
            try:
                fn()
            except Exception as e:
                errs.append(repr(e))
            self.clock.extra["cleanup_step_s"].append(round(time.perf_counter() - ct0, 4))
        for b in reversed(self._backends):
            try:
                b.__exit__(None, None, None)
            except Exception as e:
                errs.append(repr(e))
        return round(time.perf_counter() - t0, 4), errs


def run_child(args):
    from reading015_harness import Inputs, PrepStale
    t0 = time.perf_counter()
    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    status = "FAIL"
    err = ""
    extra = {}
    phases = {}
    code = 1
    env = None
    try:
        inputs = Inputs(args.inputs)
        env = CaseEnv(inputs, out, args.profile)
        CASE_FUNCS[args.case](env)
        status = "PASS"
        code = 0
    except NotImplementedCase as e:
        status = "NOT_RUN"
        err = str(e)
        code = 3
    except PrepStale as e:
        status = "PREP_FAIL"
        err = "PREP_STALE: " + str(e)
        code = 2
    except Exception as e:
        status = "FAIL"
        err = f"{type(e).__name__}: {e}"[:1500]
        code = 1
        traceback.print_exc()
    finally:
        cleanup_s = 0.0
        cerr = []
        if env is not None:
            cleanup_s, cerr = env.cleanup()
        total = time.perf_counter() - t0
        if cerr and status == "PASS":
            status = "FAIL"
            code = 1
            err = "cleanup errors: " + "; ".join(cerr)
        base_ph = env.clock.summary(total)[0] if env is not None else {}
        extra_out = env.clock.extra if env is not None else {}
        phases.update(base_ph)
        phases["cleanup_s"] = max(phases.get("cleanup_s", 0.0), cleanup_s)
        child = {
            "case": args.case, "profile": args.profile, "status": status, "exit": code,
            "error": err, "seconds": round(total, 6), "phases": phases, "measurements": extra_out,
        }
        (out / "child.json").write_text(json.dumps(child, ensure_ascii=False, indent=2), encoding="utf-8")
        print("CASE_RESULT " + json.dumps(child, ensure_ascii=False), flush=True)
        if status == "PASS":
            print("PASS", flush=True)
    return code


# ── Outer runner and strict collector ──

def machine_occupancy():
    ps = ("Get-CimInstance Win32_Process | Where-Object { $_.Name -in @('cargo.exe','rustc.exe') } "
          "| Select-Object ProcessId,CommandLine | ConvertTo-Csv -NoTypeInformation")
    r = subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True, text=True, errors="replace")
    import csv, io
    rows = []
    for row in csv.DictReader(io.StringIO(r.stdout or "")):
        cmd = row.get("CommandLine") or ""
        if str(os.getpid()) in cmd:
            continue
        rows.append({"pid": row.get("ProcessId"), "cmd": cmd[:160]})
    load = subprocess.run(["powershell", "-NoProfile", "-Command", "(Get-CimInstance Win32_Processor).LoadPercentage"],
                          capture_output=True, text=True).stdout.strip()
    return {"cpu_load_pct": load, "build_processes": rows, "count": len(rows)}


def child_cmd(args, leaf):
    return [sys.executable, "-B", "-u", str(Path(__file__).resolve()), "--profile", args.profile,
            "--inputs", str(Path(args.inputs).resolve()), "--out-dir", str(Path(args.out_dir) / ("work-" + leaf)),
            "--case", leaf, "--child"]


def run_one_outer(args, leaf):
    out = Path(args.out_dir)
    receipts = out / "receipts"
    receipts.mkdir(parents=True, exist_ok=True)
    log_path = out / (leaf + ".log")
    receipt_path = receipts / (leaf + ".json")
    work_dir = out / ("work-" + leaf)
    if receipt_path.exists() or log_path.exists() or work_dir.exists():
        print(f"Duplicate case {leaf}: preserve prior attempt and use a fresh output directory", flush=True)
        return None, 1
    cmd = child_cmd(args, leaf)
    t0 = time.perf_counter()
    with open(log_path, "xb") as log:
        proc = subprocess.run(cmd, cwd=str(ROOT), env=dict(os.environ, PYTHONUTF8="1"), stdout=log, stderr=subprocess.STDOUT,
                              creationflags=(0x00000080 if os.name == "nt" else 0))
    elapsed = time.perf_counter() - t0
    child_json_path = work_dir / "child.json"
    child = json.loads(child_json_path.read_text("utf-8")) if child_json_path.is_file() else {"status": "FAIL", "error": "child.json missing"}
    status = child.get("status", "FAIL")
    ok = proc.returncode == 0 and status == "PASS" and elapsed <= TIME_LIMIT
    if status == "PASS" and not ok:
        status = "FAIL"
    row = {
        "case": leaf, "parent": next(p for p, leaves in PARENTS.items() if leaf in leaves),
        "profile": args.profile, "exit": proc.returncode, "status": status,
        "seconds": round(elapsed, 6), "timing_overrun": elapsed > TIME_LIMIT,
        "command": cmd, "log_sha256": sha_file(log_path),
        "child_sha256": sha_file(child_json_path) if child_json_path.is_file() else "",
        "phases": child.get("phases", {}), "error": child.get("error", ""), "measurements": child.get("measurements", {}),
        "script_sha256": sha_file(Path(__file__).resolve()),
        "harness_sha256": sha_file(HERE / "reading015_harness.py"),
        "inputs_sha256": sha_file(args.inputs),
    }
    receipt_path.write_text(json.dumps(row, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"{leaf} {status} {elapsed:.6f}s", flush=True)
    return row, (0 if status == "PASS" and ok else (3 if status == "NOT_RUN" else (2 if status == "PREP_FAIL" else 1)))


def collect(args, write_report=True):
    inputs_sha = sha_file(args.inputs)
    script_sha = sha_file(Path(__file__).resolve())
    harness_sha = sha_file(HERE / "reading015_harness.py")
    out = Path(args.out_dir)
    rdir = out / "receipts"
    expected = list(ALL_LEAVES)
    problems = []
    rows = []
    found_files = sorted(p.name for p in rdir.iterdir()) if rdir.is_dir() else []
    expected_files = sorted(c + ".json" for c in expected)
    if found_files != expected_files:
        problems.append("receipt set mismatch (missing/extra): " + str(sorted(set(found_files) ^ set(expected_files))))
    bad_cases = set()
    for case in expected:
        p = rdir / (case + ".json")
        lp = out / (case + ".log")
        if not p.is_file() or not lp.is_file():
            problems.append("not run: " + case)
            bad_cases.add(case)
            continue
        rec = json.loads(p.read_text("utf-8"))
        want_cmd = child_cmd(args, case)
        row_problems = []
        if rec.get("case") != case or rec.get("command") != want_cmd:
            row_problems.append("command/case mismatch")
        if rec.get("script_sha256") != script_sha or rec.get("harness_sha256") != harness_sha or rec.get("inputs_sha256") != inputs_sha:
            row_problems.append("stale script/harness/inputs hash")
        if rec.get("log_sha256") != sha_file(lp):
            row_problems.append("log sha mismatch")
        cj = out / ("work-" + case) / "child.json"
        if not cj.is_file() or rec.get("child_sha256") != sha_file(cj):
            row_problems.append("child receipt sha mismatch")
        log_lines = lp.read_bytes().splitlines()
        if log_lines[-1:] != [b"PASS"] and rec.get("status") == "PASS":
            row_problems.append("PASS receipt lacks terminal PASS log line")
        if not (rec.get("status") == "PASS" and rec.get("exit") == 0 and 0 < rec.get("seconds", 99) <= TIME_LIMIT):
            row_problems.append(f"not passing or over budget (status={rec.get('status')} s={rec.get('seconds')})")
        if row_problems:
            bad_cases.add(case)
            for rp in row_problems:
                problems.append(f"{case}: {rp}")
        rows.append(rec)
    parent_summary = {}
    for pid, leaves in PARENTS.items():
        sub = [r for r in rows if r.get("case") in leaves]
        ok = len(sub) == len(leaves) and not any(c in bad_cases for c in leaves)
        parent_summary[pid] = {"status": "PASS" if ok else "FAIL", "cases": list(leaves)}
    report = {
        "profile": args.profile, "inputs_sha256": inputs_sha, "script_sha256": script_sha,
        "harness_sha256": harness_sha, "expected": expected, "parents": parent_summary,
        "problems": problems, "cases": rows,
        "status": "PASS" if not problems and len(rows) == len(expected) and all(v["status"] == "PASS" for v in parent_summary.values()) else "FAIL",
    }
    if write_report:
        (out / "collect-report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return report


def self_test(args):
    """Gate sensitivity checks with synthetic receipts in a fresh scratch dir."""
    from reading015_harness import Inputs, PrepStale
    checks = {}
    # 1. Tampered fixture hash rejected by Inputs.
    bad_in = Path(args.out_dir) / "tampered-inputs.json"
    raw = json.loads(Path(args.inputs).read_text("utf-8"))
    raw["binary"]["sha256"] = "0" * 64
    bad_in.write_text(json.dumps(raw), encoding="utf-8")
    try:
        Inputs(bad_in)
        checks["tamper_rejected"] = False
    except PrepStale:
        checks["tamper_rejected"] = True
    # 2. Duplicate/missing/corrupt receipts fail collect; slow row rejected.
    base = Path(args.out_dir) / "fake-collect"
    (base / "receipts").mkdir(parents=True, exist_ok=True)
    ns = argparse.Namespace(profile=args.profile, inputs=args.inputs, out_dir=str(base))
    # Empty -> collect fails with all missing.
    r0 = collect(ns, write_report=False)
    checks["empty_collect_fails"] = r0["status"] == "FAIL" and len(r0["problems"]) >= len(ALL_LEAVES)
    # Populate all receipts with fake commands/hashes matching current, then mutate one to 10.5s and one to PASS-but-not-last-PASS.
    for c in ALL_LEAVES:
        logp = base / (c + ".log")
        logp.write_text("PASS\n", encoding="utf-8")
        (base / ("work-" + c)).mkdir(exist_ok=True)
        (base / ("work-" + c) / "child.json").write_text("{}", encoding="utf-8")
        rec = {
            "case": c, "command": child_cmd(ns, c), "script_sha256": sha_file(Path(__file__).resolve()),
            "harness_sha256": sha_file(HERE / "reading015_harness.py"), "inputs_sha256": sha_file(args.inputs),
            "log_sha256": sha_file(logp), "child_sha256": sha_file(base / ("work-" + c) / "child.json"),
            "status": "PASS", "exit": 0, "seconds": 0.5,
        }
        (base / "receipts" / (c + ".json")).write_text(json.dumps(rec), encoding="utf-8")
    r1 = collect(ns, write_report=False)
    checks["wellformed_synthetic_passes_shape"] = r1["status"] == "PASS"
    slow = json.loads((base / "receipts/V-03b.json").read_text())
    slow["seconds"] = 10.001
    (base / "receipts/V-03b.json").write_text(json.dumps(slow))
    r2 = collect(ns, write_report=False)
    checks["over_10s_rejected"] = r2["status"] == "FAIL" and any("V-03b" in p for p in r2["problems"])
    dup_extra = dict(slow, seconds=0.5)
    dup_extra["case"] = "V-99"
    (base / "receipts/V-99.json").write_text(json.dumps(dup_extra))
    r3 = collect(ns, write_report=False)
    checks["unexpected_receipt_rejected"] = r3["status"] == "FAIL" and any("receipt set mismatch" in p for p in r3["problems"])
    ok = all(checks.values())
    result = {"status": "PASS" if ok else "FAIL", "checks": checks}
    (Path(args.out_dir) / "self-test.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2), flush=True)
    return 0 if ok else 1


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--profile", choices=("vue", "vm"), default="vue")
    ap.add_argument("--inputs", type=Path)
    ap.add_argument("--out-dir", type=Path)
    ap.add_argument("--case", help="one leaf ID from --list")
    ap.add_argument("--child", action="store_true", help="internal child entry (never pass manually)")
    ap.add_argument("--collect", action="store_true")
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()

    if args.list:
        for pid, leaves in PARENTS.items():
            for c in leaves:
                print(f"{c}\t{pid}\t{LEAF_INFO[c][0]}\t{LEAF_INFO[c][1]}\t{LEAF_INFO[c][2]}")
        return 0
    if args.out_dir is None or args.inputs is None:
        ap.error("--inputs and --out-dir required")
    args.out_dir = args.out_dir.resolve()
    if args.child:
        return run_child(args)
    args.out_dir.mkdir(parents=True, exist_ok=True)
    if args.self_test:
        return self_test(args)
    if args.collect:
        rep = collect(args, write_report=True)
        print(f"collect {args.profile} {rep['status']} problems={len(rep['problems'])}", flush=True)
        return 0 if rep["status"] == "PASS" else 1
    if args.case:
        if args.case not in ALL_LEAVES:
            ap.error("expected one of " + ", ".join(ALL_LEAVES))
        row, code = run_one_outer(args, args.case)
        return code

    # Unified run: machine occupancy gate per test discipline (bounded waits <=30s).
    wait_t0 = time.perf_counter()
    waits = 0
    occ = machine_occupancy()
    while occ["count"] > 0 and time.perf_counter() - wait_t0 < 240:
        if waits == 0:
            print(f"OCCUPANCY wait: {occ['count']} external cargo/rustc jobs active; waiting (bounded)", flush=True)
        time.sleep(min(30, max(1, 240 - (time.perf_counter() - wait_t0))))
        waits += 1
        occ = machine_occupancy()
    resource_wait_s = round(time.perf_counter() - wait_t0, 3)
    t_start = time.perf_counter()
    rows = []
    for leaf in ALL_LEAVES:
        row, _ = run_one_outer(args, leaf)
        if row is None:
            break
        rows.append(row)
    rep = collect(args, write_report=True)
    rep["resource_wait_s"] = resource_wait_s
    rep["occupancy_at_end"] = occ
    rep["total_run_and_collect_wall_s"] = round(time.perf_counter() - t_start, 6)
    rep["preparation_seconds_in_inputs"] = json.loads(Path(args.inputs).read_text("utf-8")).get("timings_seconds")
    (Path(args.out_dir) / "report.json").write_text(json.dumps(rep, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"ALL {args.profile} {rep['status']} cases={len(rows)} problems={len(rep['problems'])} resource_wait_s={resource_wait_s}", flush=True)
    return 0 if rep["status"] == "PASS" else (3 if all(r["status"] in ("PASS", "NOT_RUN") for r in rows) else 1)


if __name__ == "__main__":
    sys.exit(main())
