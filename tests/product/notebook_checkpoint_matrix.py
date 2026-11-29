"""READER-011 第 4 轮（R3-02）：编辑检查点状态矩阵（参数化，非散写用例）。

维度（全部可达组合）：
  槽位   slot   ∈ {saving, saving_more}（在途；dirty 为对照）
  离开   leave  ∈ {close 关抽屉, switch 切到另一条笔记, reload 整页重载}
  迟到事件 late ∈ {success 成功回执, conflict 冲突回执, transport 传输失败}（dirty 无在途）
  外部修改 ext  ∈ {no, yes}（离开期间服务端正文被他人改掉；conflict 必然伴随外部修改）
每格独立判三件事：① 草稿全文仍在编辑器；② 服务端外部修改仍在（未被静默覆盖）；
③ 界面状态与事实一致（Saved ✓ 当且仅当服务端正文 == 草稿全文；服务端有他人修改 → Conflict）。
离开动作/等迟到事件/重载均为夹具 setup；断言段 ≤10s。
"""
import glob
import json
import os
import re
import time

import verify_notebook_interop as V
import notebook_interop_ui as U

SLOTS = ("saving", "saving_more")
LEAVES = ("close", "switch", "reload")
EXT_TEXT = "外部改动：矩阵"
# 笔记标题 = 摘录（须是书内逐字原文；product-alpha 第 1 章长句的滑窗，每格一条独立笔记）。
_SEG_A = "琥珀色的狐狸跃过懒狗时携带三枚星形饼干，并轻声数到十七"
_SEG_B = "随后沿对角线穿过整段跨度以便在窄栏里真实换行"
_SEG_C = "山月不知心底事，水风空落眼前花。这是全书的第一段正文，用来承载书架导入后的首屏与目录跳转目标"
TITLE_POOL = ([_SEG_A[i:i + 6] for i in range(len(_SEG_A) - 5)] + [_SEG_B[i:i + 6] for i in range(len(_SEG_B) - 5)]
              + [_SEG_C[i:i + 6] for i in range(len(_SEG_C) - 5)])
TITLE_B = TITLE_POOL[-1]


def _slot_doc(out_dir, nid):
    """读该笔记的编辑检查点槽（data/fp_drafts/*.json 里 draft_key 含 note:<nid>|edit）。"""
    key = "note:" + nid
    for p in glob.glob(os.path.join(out_dir, "reader-data", "fp_drafts", "*.json")):
        try:
            with open(p, encoding="utf-8") as f:
                d = json.load(f)
        except Exception:
            continue
        if key in str(d.get("draft_key", "")) and str(d.get("draft_key", "")).endswith("|edit"):
            return d
    return {}


def slot_state(out_dir, nid, want=None, timeout=1.5):
    t0 = time.monotonic()
    d = {}
    while True:
        d = _slot_doc(out_dir, nid)
        if d and (want is None or d.get("state") in want):
            break
        if time.monotonic() - t0 >= timeout:
            break
        time.sleep(0.1)
    return d


def ensure_drawer(page):
    if not page.get_by_text("共享笔记（Notes FeaturePack）", exact=True).first.is_visible():
        page.get_by_role("button", name="共同笔记", exact=True).click()
        page.wait_for_selector("text=共享笔记（Notes FeaturePack）", timeout=20000)
        page.wait_for_timeout(600)


def fast_open(page, title, body):
    """打开笔记且不额外等待（dirty 对照要在自动保存前沿节流窗内完成键入+离开）。"""
    page.locator("button", has_text=re.compile("^" + re.escape(title) + "$")).first.click()
    U.wait_until(lambda: U.edit_text(page) == body or None, 6.0)


def all_cells():
    """矩阵全部可达格（顺序即执行顺序；vm 轨据此逐格具名 SKIP）。"""
    cells = []
    for slot in SLOTS:
        for leave in LEAVES:
            for late in ("success", "transport"):
                for ext in (False, True):
                    cells.append((slot, leave, late, ext))
            cells.append((slot, leave, "conflict", True))
    for leave in LEAVES:
        for ext in (False, True):
            cells.append(("dirty", leave, "none", ext))
    return cells


def run_matrix(page, bid, out_dir, only=None):
    """返回失败格数。only：可选集合，仅跑这些格（调试用；门不传）。"""
    body_b = "B-矩阵底稿"
    nid_b = U.capture(bid, TITLE_B, body_b, "mxb")
    ensure_drawer(page)
    U.refresh_list(page)
    cells = all_cells()
    fails = 0
    n = 0
    for slot, leave, late, ext in cells:
        name = f"N-02.vue-ckpt-{slot}-{leave}-{late}" + ("-ext" if ext else "")
        if only and name not in only:
            continue
        n += 1
        try:
            attempts = 0
            while True:
                attempts += 1
                try:
                    ok, detail, dt = _cell(page, bid, out_dir, slot, leave, late, ext, n, nid_b, body_b)
                    break
                except SetupMiss:
                    if attempts >= 4 or n + attempts > len(TITLE_POOL):
                        raise
                    ensure_drawer(page)
                    n += 1   # 每次重试用下一条新笔记
        except Exception as ex:
            import traceback
            ok, detail, dt = False, "harness: " + traceback.format_exc().strip().splitlines()[-1][:200], 0.0
            try:
                page.screenshot(path=os.path.join(out_dir, f"mx-fail-{slot}-{leave}-{late}.png"))
                drawer = page.evaluate("() => [...document.querySelectorAll('button')].map(b => b.textContent.trim()).filter(t => t.length > 3 && t.length < 40).slice(0, 30)")
                detail += f" buttons={drawer}"
            except Exception:
                pass
            ensure_drawer(page)
        V.set_shim()
        V.record(name, "PASS" if ok else "FAIL", detail, dt)
        fails += 0 if ok else 1
    return fails


class SetupMiss(Exception):
    """夹具没有把编辑槽带到目标状态（如机器负载下自动保存抢在离开之前落盘）——换新笔记重做，不放宽断言。"""


def _cell(page, bid, out_dir, slot, leave, late, ext, n, nid_b, body_b):
    body0 = f"底稿{n:02d}"
    title = TITLE_POOL[n - 1]
    text = f"稿{n:02d}"
    full = text + ("XYZ" if slot == "saving_more" else "")
    t_setup = time.monotonic()
    nid = U.capture(bid, title, body0, f"mx{n:02d}")
    ensure_drawer(page)
    U.refresh_list(page)
    rev0 = U.note_get(nid).get("revision", 0)
    shim = {}
    if late == "success":
        shim["delay"] = {"/api/fp/v1/update": 3.0}
    elif late == "conflict":
        shim["delay_before"] = {"/api/fp/v1/update": 3.0}
    elif late == "transport":
        shim["drop"] = ["/api/fp/v1/update"]
    V.set_shim(**shim)
    if slot == "dirty":
        # dirty 对照槽 = 从未出站的稿：按页面自己的检查点口径经 /api/fp/draft/put 落盘（机器负载下
        # 「打开即键入并在自动保存前沿节流窗内离开」不可靠——自动保存常抢先落盘）。稿的 UI 产生
        # 路径由既有腿 N-02.vue-draft-on-close 覆盖；本矩阵关心的是**重开**对它的结算（三种
        # 「回来」路径：关着抽屉后打开 / 从另一条笔记切回 / 整页重载后打开）。
        U.http_json("/api/fp/draft/put", {"draft_key": "fpdraft|local|reader|note:" + nid + "|edit",
                                          "text": full, "state": "dirty", "op": "", "base_rev": rev0, "input_ver": 1})
        t_send = time.monotonic()
    else:
        U.open_note(page, title)
        page.wait_for_timeout(1700)   # 自动保存前沿节流以打开笔记为计时起点（setup）
        U.ta(page).fill(text)
        saw = U.wait_status(page, "Saving…", 3.0)
        t_send = time.monotonic()
        if not saw:
            raise RuntimeError("autosave did not start (no Saving…)")
        if slot == "saving_more":
            U.ta(page).press_sequentially("XYZ", delay=25)
    ext_ok = None
    b_txt = None

    def external():
        nonlocal ext_ok
        t_e = time.monotonic()
        r_now = U.note_get(nid).get("revision", 0)
        xr = U.notes_direct("/api/fp/v1/update", {"attempt_id": f"mxext{n}", "note_id": nid, "expected_revision": r_now,
                                                   "text": EXT_TEXT, "operation_id": f"mx.ext.{n}"}) or {}
        ext_ok = xr.get("ok") is True
        V.setup("mx-external", time.monotonic() - t_e)

    if late == "conflict":
        time.sleep(0.4)
        external()
    if leave == "reload":
        page.reload(wait_until="domcontentloaded", timeout=60000)
        if ext and late == "success":
            # 在途那次已在服务端落盘（垫片只延迟回执）→ 他人在其上改一笔
            U.wait_until(lambda: U.note_get(nid).get("body", "") == text or None, 5.0)
            external()
        elif ext and late in ("transport", "none"):
            time.sleep(0.4)
            external()
        page.wait_for_timeout(4000)
        ensure_drawer(page)
        U.wait_until(lambda: bool(U.note_get(nid)) or None, 1.0)
        if slot == "dirty":
            slot_want = ("dirty",)
        elif slot == "saving_more":
            slot_want = ("saving_more",)
        else:
            slot_want = ("saving", "dirty")
        sd = slot_state(out_dir, nid, slot_want, 1.0)
        if not sd.get("state"):
            raise SetupMiss("slot not on disk after reload")
        V.setup("mx-reload", time.monotonic() - t_send)
        t0 = time.monotonic()
        U.open_note(page, title)
    else:
        if slot == "dirty":
            slot_want = ("dirty",)
        elif slot == "saving_more":
            slot_want = ("saving_more",)
        else:
            slot_want = ("saving", "dirty")
        if leave == "close":
            page.get_by_role("button", name="×", exact=True).first.click()
            time.sleep(0.6)
            sd = slot_state(out_dir, nid, slot_want, 1.0)
            if not sd.get("state"):
                raise SetupMiss("slot not on disk after close")
            if ext and late == "success":
                U.wait_until(lambda: U.note_get(nid).get("body", "") == text or None, 4.0)
                external()
            if ext and late in ("transport", "none"):
                external()
            if late in ("success", "conflict"):
                time.sleep(max(0.0, t_send + 3.0 - time.monotonic()) + 1.2)
            else:
                time.sleep(0.8)
            V.setup("mx-away", time.monotonic() - t_send)
            t0 = time.monotonic()
            ensure_drawer(page)
            U.open_note(page, title)
        else:   # switch
            U.open_note(page, TITLE_B)
            b_txt = U.edit_text(page)
            sd = slot_state(out_dir, nid, slot_want, 1.0)
            if not sd.get("state"):
                raise SetupMiss("slot not on disk after switch")
            if ext and late == "success":
                U.wait_until(lambda: U.note_get(nid).get("body", "") == text or None, 4.0)
                external()
            if ext and late in ("transport", "none"):
                external()
            if late in ("success", "conflict"):
                time.sleep(max(0.0, t_send + 3.0 - time.monotonic()) + 1.2)
            else:
                time.sleep(0.6)
            V.setup("mx-away", time.monotonic() - t_send)
            t0 = time.monotonic()
            U.open_note(page, title)
    # ── 断言段（≤10s）
    budget = 10.0
    draft_ok, _, _ = U.wait_until(lambda: U.edit_text(page) == full or None, 6.0)
    at = U.edit_text(page)
    # 无他人修改：稿已全部落盘 → Saved ✓（迟到成功回执在离开期间已清槽时，重开即干净稿 → idle 同样真实）
    want_status = ("Conflict",) if ext else (("Saved ✓", "idle") if late in ("success", "none") else ("Save failed", "Pending…", "Conflict"))
    st = U.edit_status(page)
    while st not in want_status and time.monotonic() - t0 < budget - 1.0:
        time.sleep(0.15)
        st = U.edit_status(page)
    srv = U.note_get(nid).get("body", "")
    st_end = U.edit_status(page)
    dt = time.monotonic() - t0
    # 传输失败（无他人修改）：服务端仍是底稿；重开后同 op 幂等重试成功也算如实（Saved 且服务端=稿）
    if ext:
        srv_ok = srv == EXT_TEXT
    elif late in ("success", "none"):
        srv_ok = srv == full
    else:
        srv_ok = srv in (body0, full)
    truthful = (st_end != "Saved ✓") or (srv == U.edit_text(page))
    truthful = truthful or (srv == full)
    ok = (draft_ok and srv_ok and st_end in want_status and truthful and dt <= budget
          and (not ext or ext_ok) and bool(sd.get("state")) and b_txt in (None, body_b))
    detail = (f"slot_file={sd.get('state')!r}/base={sd.get('base_rev')} draft={at!r} status={st_end!r} "
              f"server={srv!r} rev {rev0}->{U.note_get(nid).get('revision')} ext_applied={ext_ok} B_text={b_txt!r} "
              f"setup={time.monotonic() - t_setup - dt:.1f}s")
    V.setup("mx-total-" + name_of(slot, leave, late, ext), time.monotonic() - t_setup - dt)
    if ext:
        page.wait_for_timeout(1500)   # 迟到的自动重存若发生，服务端外部修改会在此时被盖掉
        srv2 = U.note_get(nid).get("body", "")
        if srv2 != EXT_TEXT:
            ok = False
            detail += f" LATER_OVERWRITTEN={srv2!r} status_later={U.edit_status(page)!r}"
    return ok, detail, dt


def name_of(slot, leave, late, ext):
    return f"{slot}-{leave}-{late}" + ("-ext" if ext else "")
