"""READER-011 永久门新增界面腿（复审 F-11：此前门内对切笔记/迟到写/传输失败、标签、
删除/恢复界面、跨书检索、在途键入、改样式 overlay、冲突态重开的覆盖为零）。

由 verify_notebook_interop.n01_vue 在 N-02 之后调用（同一本书、同一页面、共享笔记抽屉
已打开且 N-02 的笔记已打开）。每条腿的**断言段 ≤10s**；夹具动作（建笔记、改授权、
选区与落盘等待）计 setup，单列。需要「慢/断」Notes 的腿经传输垫片 notes_shim.py。
"""
import json
import os
import re
import time

import verify_notebook_interop as V

LABELS = ["Saving…", "Saved ✓", "Pending…", "Save failed", "Conflict"]
EDIT_STATUS = """(ls) => {
  const tas = [...document.querySelectorAll('textarea')].filter(t => t.placeholder === 'FP body')
  if (!tas.length) return 'no-editor'
  const root = tas[tas.length - 1].closest('.rounded-md.border')
  const t = root ? [...root.querySelectorAll('span')].map(s => s.textContent.trim()).filter(x => ls.includes(x)) : []
  return t.length ? t[t.length - 1] : 'idle'
}"""
SEARCH_ROWS = """() => {
  const inp = [...document.querySelectorAll('input')].find(i => i.placeholder === '检索全部笔记…')
  if (!inp) return null
  const d = inp.closest('.w-96')
  if (!d) return null
  const out = []
  for (const r of d.children) {
    const b = r.querySelector(':scope > button')
    if (!b) continue
    const spans = [...r.children].filter(c => c.tagName === 'SPAN').map(s => s.textContent.trim())
    if (spans.some(s => s.startsWith('book:'))) out.push([b.textContent.trim(), ...spans])
  }
  return out
}"""
MSG_PREFIX = "命中 "


def edit_status(page):
    try:
        return page.evaluate(EDIT_STATUS, LABELS)
    except Exception:
        return "eval-error"


def edit_text(page):
    return page.get_by_placeholder("FP body").last.input_value()


def ta(page):
    return page.get_by_placeholder("FP body").last


def wait_until(pred, timeout, step=0.15):
    """轮询到 pred() 为真；返回 (值, 用时, 成立)。"""
    t0 = time.monotonic()
    val = None
    while True:
        val = pred()
        if val or time.monotonic() - t0 >= timeout:
            break
        time.sleep(step)
    return val, time.monotonic() - t0, bool(val)


def wait_status(page, want, timeout):
    return wait_until(lambda: edit_status(page) == want, timeout)[2]


def note_get(nid):
    return V.note_get(nid)


def http_json(path, data=None):
    return V.http_json(path, data)


def notes_direct(path, body):
    """直连 Notes 服务（绕过 Reader 与传输垫片），用 Reader 同一凭据。"""
    import urllib.request
    b = dict(body)
    b["interface_version"] = "notes.fpack/1"
    b["cred"] = V.NOTES_CRED
    req = urllib.request.Request(f"http://127.0.0.1:{V.NOTES_PORT}{path}", data=json.dumps(b).encode(), method="POST")
    req.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            out = json.loads(r.read().decode())
        for _ in range(2):
            if isinstance(out, str):
                out = json.loads(out)
        return out
    except Exception:
        return {}


def note_state(nid):
    return note_get(nid).get("state", "")


def capture(bid, quote, text, tag):
    """经 Reader 代理捕获一条共享笔记（段锚：第 1 章第 0 段；quote 由 Reader 核验在章内）。"""
    r = V.http_json("/api/fp/note/capture", {"attempt_id": "a-" + tag, "operation_id": "n11.cap." + tag,
                                             "book_id": bid, "quote": quote, "chapter": 1,
                                             "locator": "", "text": text, "para_ch": 1, "para_pi": 0}) or {}
    return (r.get("note") or {}).get("note_id", "")


def open_note(page, title):
    """在「本书共享笔记」清单里按标题点开（标题 = 摘录，腿内摘录互不相同）。"""
    page.locator("button", has_text=re.compile("^" + re.escape(title) + "$")).first.click()
    page.wait_for_timeout(1200)


def refresh_list(page):
    """抽屉清单是打开/显式刷新时重拉的——经 API 新建笔记后须点「刷新列表」。"""
    page.get_by_role("button", name="刷新列表", exact=True).click()
    page.wait_for_timeout(1200)


def close_open_drawer(page):
    page.get_by_role("button", name="×", exact=True).first.click()
    page.wait_for_timeout(700)
    page.get_by_role("button", name="共同笔记", exact=True).click()
    page.wait_for_selector("text=共享笔记（Notes FeaturePack）", timeout=10000)
    page.wait_for_timeout(800)


def nb_msg(page, prefix):
    return page.evaluate("(p) => [...document.querySelectorAll('span')].map(s => s.textContent.trim()).find(t => t.indexOf(p) === 0) || ''", prefix)


def n11_vue(ui, bid, out_dir, policy_path, nid_a, title_a):
    """新增界面腿。参数：当前书 bid、N-02 建的笔记 nid_a 及其标题 title_a（抽屉已开、该笔记已打开）。"""
    page = ui.page
    PRESET = V.PRESET

    # ══ N-02.vue-inflight-typing（复审 F-01）：自动保存在途时继续键入 → 服务端最终含
    #    全部输入，且在全部落盘前界面不显示 Saved。
    # 夹具：自动保存的前沿节流以「打开笔记」为计时起点（≥1.5s 才发第一次）——上一腿
    # 刚打开该笔记，先等过阈值（setup，不计入断言段；否则首个输入不触发保存）。
    t_w = time.monotonic()
    page.wait_for_timeout(1700)
    V.setup("n11-autosave-throttle-wait", time.monotonic() - t_w)
    V.set_shim(delay={"/api/fp/v1/update": 2.5})
    t0 = time.monotonic()
    ta(page).fill("x")
    saw_saving = wait_status(page, "Saving…", 3.0)
    ta(page).press_sequentially("ABCDEFG", delay=25)
    want = "xABCDEFG"
    early_saved = False
    saved_at = None
    while True:
        srv = note_get(nid_a).get("body", "")
        st = edit_status(page)
        if st == "Saved ✓":
            if srv != want:
                early_saved = True
            else:
                saved_at = time.monotonic() - t0
                break
        if time.monotonic() - t0 >= 10.0:
            break
        time.sleep(0.12)
    page.wait_for_timeout(300)
    srv_end = note_get(nid_a).get("body", "")
    ui_end = edit_text(page)
    st_end = edit_status(page)
    dt = time.monotonic() - t0
    V.set_shim()
    # 关抽屉重开：编辑框即服务端全文（无未落盘草稿可丢）。
    close_open_drawer(page)
    open_note(page, title_a)
    reopened = edit_text(page)
    V.record("N-02.vue-inflight-typing", "PASS" if (saw_saving and not early_saved and srv_end == want and ui_end == want
                                                   and st_end == "Saved ✓" and saved_at is not None and reopened == want) else "FAIL",
             f"saving_seen={saw_saving} early_saved={early_saved} server={srv_end!r} ui={ui_end!r} status_end={st_end} "
             f"reopened={reopened!r} saved_at={saved_at if saved_at is None else round(saved_at, 2)}s", dt)

    # ══ 夹具：第二条共享笔记 B（迟到写/传输失败/冲突/标签/删除恢复腿用）。
    t_s = time.monotonic()
    title_b = "水风空落眼前花"
    nid_b = capture(bid, title_b, "B0", "b")
    if nid_b:
        refresh_list(page)
    V.setup("n11-note-b", time.monotonic() - t_s)

    # ══ N-02.vue-late-ack-switch（复审 F-06）：A 的保存在途时切到 B；A 的回执到达后
    #    B 的编辑器不得被标成已保存；随后保存 B 不得假冲突。
    V.set_shim(delay={"/api/fp/v1/update": 2.0})
    t0 = time.monotonic()
    ta(page).fill("A-")
    saw_saving_a = wait_status(page, "Saving…", 3.0)
    t_send = time.monotonic()
    open_t = time.monotonic()
    open_note(page, title_b)
    b_text0 = edit_text(page)
    # 观察窗覆盖「A 的回执必然已到达」的时刻（发送 + 垫片延迟 + 余量）：窗内 B 的
    # 编辑器一旦显示 Saved ✓ 即为把另一条标成已保存；窗末再核一次。
    marked_early = False
    while time.monotonic() - t_send < 2.0 + 0.8:
        if edit_status(page) == "Saved ✓":
            marked_early = True
        time.sleep(0.1)
    st_after = edit_status(page)
    b_text1 = edit_text(page)
    a_ok = note_get(nid_a).get("body", "") == "A-"
    not_marked = (not marked_early) and st_after != "Saved ✓" and b_text1 == "B0"
    # 继续在 B 里键入并保存：expected_revision 必须是 B 自己的（无假冲突）。
    time.sleep(max(0.0, 1.6 - (time.monotonic() - open_t)))
    ta(page).fill("B-")
    conflict_seen = False
    b_saved = None
    while True:
        if edit_status(page) == "Conflict":
            conflict_seen = True
        if note_get(nid_b).get("body", "") == "B-":
            b_saved = True
            break
        if conflict_seen or time.monotonic() - t0 >= 10.0:
            break
        time.sleep(0.15)
    page.wait_for_timeout(300)
    # 回执经垫片延迟才回到界面：服务端已有正文后，再等界面按该回执落到 Saved。
    saved_ui = wait_status(page, "Saved ✓", 4.0)
    st_b = edit_status(page)
    dt = time.monotonic() - t0
    V.set_shim()
    V.record("N-02.vue-late-ack-switch", "PASS" if (saw_saving_a and a_ok and not_marked and b_saved and not conflict_seen
                                                  and saved_ui and st_b == "Saved ✓" and dt <= 10.0) else "FAIL",
             f"saving_seen={saw_saving_a} A_saved={a_ok} marked_early={marked_early} B_status_after_late_ack={st_after!r} B_text={b_text1!r} "
             f"B_saved={b_saved} conflict_seen={conflict_seen} status_end={st_b}", dt)

    # ══ N-02.vue-inflight-reopen（第 2 轮复审 G-01）：自动保存在途时关抽屉再打开——
    #    回执前键入的文本必须保留、状态不得是 Saved；随后全部落盘。
    V.set_shim(delay={"/api/fp/v1/update": 4.0})
    open_note(page, title_a)
    page.wait_for_timeout(1700)   # 自动保存前沿节流以打开笔记为计时起点（setup）
    t0 = time.monotonic()
    ta(page).fill("g2-")
    saw1 = wait_status(page, "Saving…", 3.0)
    ta(page).press_sequentially("ABCDEF", delay=25)
    want = "g2-ABCDEF"
    close_open_drawer(page)
    open_note(page, title_a)
    # 打开笔记要经数次 HTTP（读正文/读标注/读检查点）；机器慢时检查点恢复晚于
    # open_note 的固定等待——以「草稿全文出现」为到达条件（≤6s），再读状态。
    reopened, _, _ = wait_until(lambda: edit_text(page) == want or None, 6.0)
    at_reopen = edit_text(page)
    st_reopen = edit_status(page)
    truth_ok = reopened and at_reopen == want and st_reopen != "Saved ✓"
    srv_ok, dt_srv, _ = wait_until(lambda: note_get(nid_a).get("body", "") == want or None, 10.0)
    saved_ui = wait_status(page, "Saved ✓", 5.0)
    st_end = edit_status(page)
    dt = time.monotonic() - t0
    V.set_shim()
    V.record("N-02.vue-inflight-reopen", "PASS" if (saw1 and truth_ok and srv_ok and saved_ui and st_end == "Saved ✓") else "FAIL",
             f"saving_seen={saw1} at_reopen={at_reopen!r} status_at_reopen={st_reopen!r} server={note_get(nid_a).get('body')!r} status_end={st_end}", dt)

    # ══ N-02.vue-inflight-switch-back（G-01）：在途时切到另一条再切回——全文保留、
    #    状态真实；随后全部落盘。
    open_note(page, title_a)
    page.wait_for_timeout(1700)   # 节流（setup）
    V.set_shim(delay={"/api/fp/v1/update": 4.0})
    t0 = time.monotonic()
    ta(page).fill("g3-")
    saw2 = wait_status(page, "Saving…", 3.0)
    ta(page).press_sequentially("ABCDEF", delay=25)
    want3 = "g3-ABCDEF"
    open_note(page, title_b)          # 切到 B（回执未到）
    b_txt = edit_text(page)
    open_note(page, title_a)          # 切回 A
    back_ok, _, _ = wait_until(lambda: edit_text(page) == want3 or None, 6.0)
    at_back = edit_text(page)
    st_back = edit_status(page)
    truth3 = back_ok and at_back == want3 and st_back != "Saved ✓" and b_txt == "B-"
    srv3, _, _ = wait_until(lambda: note_get(nid_a).get("body", "") == want3 or None, 10.0)
    saved3 = wait_status(page, "Saved ✓", 6.0)
    dt = time.monotonic() - t0
    V.set_shim()
    V.record("N-02.vue-inflight-switch-back", "PASS" if (saw2 and truth3 and srv3 and saved3) else "FAIL",
             f"saving_seen={saw2} at_back={at_back!r} status_at_back={st_back!r} server={note_get(nid_a).get('body')!r} saved={saved3}", dt)

    # ══ N-02.vue-inflight-reload（第 3 轮复审 T4）：保存在途时**整页重载**——重载前
    #    键入的文本必须保留（检查点随键入落盘，整页重载没有「离开」钩子）；重开后
    #    如实结算：在途那次在服务端落定后，检查点里的新稿按新意图重存，不得反复
    #    显示 Save failed。重载与等在途落定为夹具 setup，不计入断言段。
    V.set_shim(delay={"/api/fp/v1/update": 4.0})
    open_note(page, title_a)
    page.wait_for_timeout(1700)   # 自动保存节流以打开笔记为计时起点（setup）
    ta(page).fill("g5-")
    saw5 = wait_status(page, "Saving…", 3.0)
    ta(page).press_sequentially("ABCDEF", delay=25)
    want5 = "g5-ABCDEF"
    t_setup5 = time.monotonic()
    page.reload()
    page.wait_for_timeout(5500)   # 被重载打断的那次在途保存在服务端落定（setup）
    page.get_by_role("button", name="共同笔记", exact=True).click()
    page.wait_for_selector("text=共享笔记（Notes FeaturePack）", timeout=20000)
    page.wait_for_timeout(800)
    setup5 = time.monotonic() - t_setup5
    t0 = time.monotonic()
    open_note(page, title_a)
    kept5, _, _ = wait_until(lambda: edit_text(page) == want5 or None, 8.0)
    at5 = edit_text(page)
    failed_seen5 = False
    srv5, _, _ = wait_until(lambda: note_get(nid_a).get("body", "") == want5 or None, 10.0)
    if edit_status(page) == "Save failed":
        failed_seen5 = True
    saved5 = wait_status(page, "Saved ✓", 6.0)
    st5 = edit_status(page)
    dt = time.monotonic() - t0
    V.set_shim()
    V.record("N-02.vue-inflight-reload", "PASS" if (saw5 and kept5 and srv5 and saved5 and not failed_seen5) else "FAIL",
             f"saving_seen={saw5} at_reopen={at5!r} server={note_get(nid_a).get('body')!r} "
             f"save_failed_seen={failed_seen5} status_end={st5} total_incl_setup={dt + setup5:.1f}s", dt)

    # ══ N-02.vue-late-conflict-receipt（第 2 轮复审 G-02）：A 的一次保存在途时，服务端
    #    正文被外部改掉（回执尚未回来），随即切到 B；迟到的**成功**回执不得把草稿
    #    无痕清掉——回到 A 应看到 Conflict + 全文，服务端保持外部正文。
    #    （复审时间线 ui2b.log 的清槽支：成功回执按「检查点=已提交版」清槽，而服务端
    #    正文其实已被外部覆盖 → 重开只剩服务端正文、状态 idle。）
    open_note(page, title_a)
    page.wait_for_timeout(1700)   # 节流（setup）
    V.set_shim(delay={"/api/fp/v1/update": 3.0})
    t0 = time.monotonic()
    want4 = "g4-A"
    ta(page).fill(want4)
    saw4 = wait_status(page, "Saving…", 3.0)
    time.sleep(0.3)               # 服务端已落盘（垫片只延迟回执）
    rev_now = note_get(nid_a).get("revision", 0)
    ext = "外部改动：迟到回执"
    # 外部写入**直连 Notes**（不经垫片——垫片只延迟 Reader 自己的那次在途请求的回执）。
    xr = notes_direct("/api/fp/v1/update", {"attempt_id": "n11ext2", "note_id": nid_a, "expected_revision": rev_now,
                                            "text": ext, "operation_id": "n11.ext.2"}) or {}
    ext_ok = xr.get("ok") is True
    open_note(page, title_b)      # 回执到达前切到 B
    b_txt2 = edit_text(page)
    time.sleep(3.4)               # 在途回执到达（setup 性等待，计入本腿总时长）
    open_note(page, title_a)      # 回到 A
    conflict4, dt_c, _ = wait_until(lambda: edit_status(page) == "Conflict" or None, 6.0)
    at_a = edit_text(page)
    st_a = edit_status(page)
    srv_a = note_get(nid_a).get("body", "")
    dt = time.monotonic() - t0
    V.set_shim()
    V.record("N-02.vue-late-conflict-receipt", "PASS" if (saw4 and ext_ok and conflict4 and at_a == want4 and st_a == "Conflict"
                                                        and srv_a == ext and b_txt2 == "B-") else "FAIL",
             f"saving_seen={saw4} external_applied={ext_ok} conflict_ui={conflict4} after={at_a!r} status={st_a!r} server={srv_a!r} B_text={b_txt2!r}",
             dt)
    # 收尾并追加断言（复审探针 ui2 的后续步骤）：冲突态下直接 Submit **不得是
    # Save failed**（此前检查点带着已提交过的旧 op，复用会让 Notes 回
    # request_conflict）——重开时基底已是服务器修订，直接 Submit 即写入；若仍
    # Conflict 则 Rebase + Submit 一次写入。
    page.locator("button", has_text=re.compile("^Submit$")).last.click()
    page.wait_for_timeout(2500)
    st_direct = edit_status(page)
    if st_direct == "Conflict":
        page.get_by_role("button", name="Rebase", exact=True).last.click()
        page.wait_for_timeout(400)
        page.locator("button", has_text=re.compile("^Submit$")).last.click()
    saved_rb, dt_rb, _ = wait_until(lambda: note_get(nid_a).get("body", "") == want4 or None, 6.0)
    saved_rb_ui = wait_status(page, "Saved ✓", 4.0)
    V.set_shim()
    V.record("N-02.vue-late-conflict-recovery", "PASS" if (st_direct in ("Conflict", "Saving…", "Saved ✓") and saved_rb and saved_rb_ui) else "FAIL",
             f"submit_without_rebase={st_direct!r} rebase_submit_saved={saved_rb} ui_saved={saved_rb_ui} server={note_get(nid_a).get('body')!r}",
             time.monotonic() - t0 - dt)
    # ══ N-02.vue-transport-fail（写失败保稿）：传输被断 → 不显示 Saved、稿留编辑器、
    #    关抽屉重开仍在；恢复传输后显式 Submit 重试成功。
    open_note(page, title_b)      # 上一腿结束在 A 上；本腿在 B 上做
    page.wait_for_timeout(1700)   # 节流（setup）
    V.set_shim(drop=["/api/fp/v1/update"])
    t0 = time.monotonic()
    ta(page).fill("B-K")
    failed = wait_status(page, "Save failed", 6.0)
    srv_fail = note_get(nid_b).get("body", "")
    close_open_drawer(page)
    open_note(page, title_b)
    kept = edit_text(page)
    V.set_shim()
    page.locator("button", has_text=re.compile("^Submit$")).last.click()
    retried, dt_r, ok_r = wait_until(lambda: note_get(nid_b).get("body", "") == "B-K" or None, 6.0)
    # 服务端先于回执落盘：再等界面按回执落到 Saved（有界 ≤4s）。
    saved_r = wait_status(page, "Saved ✓", 4.0)
    st_r = edit_status(page)
    dt = time.monotonic() - t0
    V.record("N-02.vue-transport-fail", "PASS" if (failed and srv_fail == "B-" and kept == "B-K" and ok_r and saved_r and st_r == "Saved ✓") else "FAIL",
             f"save_failed_ui={failed} server_on_fail={srv_fail!r} kept_after_reopen={kept!r} retry_saved={ok_r} status_end={st_r}", dt)

    # ══ N-02.vue-conflict-reopen（复审 F-13）：外部修订 → 本地保存撞 Conflict → 关抽屉
    #    重开（草稿与 Conflict 都在）→ **一次** Rebase+Submit 即写入。
    rev_ext = note_get(nid_b).get("revision", 0)
    ext = "外部修订：服务端单据"
    V.http_json("/api/fp/note/update", {"attempt_id": "n11ext", "note_id": nid_b, "expected_revision": rev_ext,
                                        "text": ext, "operation_id": "n11.ext.1"})
    page.wait_for_timeout(1600)
    t0 = time.monotonic()
    mine = "本地冲突稿：一次 Rebase 应写入"
    ta(page).fill(mine)
    conflicted = wait_status(page, "Conflict", 6.0)
    server_kept = note_get(nid_b).get("body", "") == ext
    close_open_drawer(page)
    open_note(page, title_b)
    # 打开笔记要经数次 HTTP（读正文/读标注/读检查点）：机器慢时检查点恢复晚于
    # open_note 的固定等待——以「冲突稿全文出现」为到达条件（≤6s），再读状态。
    arrived, _, _ = wait_until(lambda: edit_text(page) == mine or None, 6.0)
    draft = edit_text(page)
    st_open = edit_status(page)
    page.get_by_role("button", name="Rebase", exact=True).last.click()
    page.wait_for_timeout(400)
    page.locator("button", has_text=re.compile("^Submit$")).last.click()
    first_ok, _, _ = wait_until(lambda: note_get(nid_b).get("body", "") == mine or None, 6.0)
    page.wait_for_timeout(400)
    st_end = edit_status(page)
    rev_end = note_get(nid_b).get("revision", 0)
    dt = time.monotonic() - t0
    V.record("N-02.vue-conflict-reopen", "PASS" if (conflicted and server_kept and draft == mine and st_open == "Conflict"
                                                 and first_ok and st_end == "Saved ✓" and rev_end == rev_ext + 2) else "FAIL",
             f"conflict_ui={conflicted} server_kept={server_kept} reopened={draft!r} status_open={st_open!r} "
             f"first_try_saved={first_ok} status_end={st_end} rev {rev_ext}->{rev_end} (want +2)", dt)

    # ══ N-02.vue-tags（复审 F-02）：服务端置 ["t1","t2"] → 打开后输入框显示「t1, t2」→
    #    原样点「保存标签」→ 服务端仍为 ["t1","t2"]（零写）；改动后保存 → 新标签回填。
    rev_t = note_get(nid_b).get("revision", 0)
    V.http_json("/api/fp/note/tags", {"attempt_id": "n11tag", "note_id": nid_b, "expected_revision": rev_t,
                                      "tags_json": json.dumps(["t1", "t2"]), "operation_id": "n11.tags.1"})
    t0 = time.monotonic()
    open_note(page, title_b)
    box = page.get_by_placeholder("标签（逗号分隔，最多 10 个）")
    shown = box.input_value()
    rev_before = note_get(nid_b).get("revision", 0)
    page.get_by_role("button", name="保存标签", exact=True).click()
    msg1, _, got1 = wait_until(lambda: nb_msg(page, "标签") or None, 5.0)
    after_untouched = note_get(nid_b).get("tags")
    rev_after = note_get(nid_b).get("revision", 0)
    box.fill("t1, t2, t3")
    page.get_by_role("button", name="保存标签", exact=True).click()
    msg2, _, _ = wait_until(lambda: (note_get(nid_b).get("tags") or []) == ["t1", "t2", "t3"] or None, 5.0)
    box_after = box.input_value()
    dt = time.monotonic() - t0
    V.record("N-02.vue-tags", "PASS" if (shown == "t1, t2" and after_untouched == ["t1", "t2"] and rev_after == rev_before
                                      and (note_get(nid_b).get("tags") or []) == ["t1", "t2", "t3"] and box_after == "t1, t2, t3") else "FAIL",
             f"shown={shown!r} untouched_save_tags={after_untouched!r} rev {rev_before}->{rev_after} msg={msg1!r} "
             f"after_edit={note_get(nid_b).get('tags')!r} box_after={box_after!r}", dt)

    # ══ N-02.vue-delete-restore：界面删除 → 服务端 trashed（正文保留）→ 界面恢复 → active。
    t0 = time.monotonic()
    page.get_by_role("button", name="删除笔记", exact=True).click()
    _, _, del_msg = wait_until(lambda: nb_msg(page, "已软删除") or None, 6.0)
    state_del = note_state(nid_b)
    body_del = note_get(nid_b).get("body", "")
    page.get_by_role("button", name="恢复笔记", exact=True).click()
    _, _, res_msg = wait_until(lambda: nb_msg(page, "已恢复") or None, 6.0)
    state_res = note_state(nid_b)
    dt = time.monotonic() - t0
    V.record("N-02.vue-delete-restore", "PASS" if (del_msg and res_msg and state_del == "trashed" and body_del == mine
                                                and state_res == "active") else "FAIL",
             f"ui_delete={del_msg!r} ui_restore={res_msg!r} state_after_delete={state_del} state_after_restore={state_res} body_kept={body_del == mine}", dt)

    # ══ N-03.vue-crossbook-search（跨书检索：两本书各有笔记时按关键词检索，结果与独立
    #    oracle 一致；越权书不出现）。夹具：第二本书（product-beta）与关键词笔记、第三本
    #    书（越权，另一凭据持有）。oracle = 同一凭据直接问 Notes 的 search。
    t_s = time.monotonic()
    KW = "跨书检索琥珀"
    cred2 = "n11-second-cred"
    rb = V.http_json("/api/library/import", {"path": os.path.join(out_dir, "corpus", "product-beta.epub"),
                                             "author": "", "force": False}) or {}
    bid2 = rb.get("book_id") or rb.get("existing_id") or ""
    txt_c = os.path.join(out_dir, "n11-book-c.txt")
    with open(txt_c, "w", encoding="utf-8") as f:
        f.write("第一章 丙书\n潮声之外丙书独有的一句。\n")
    rc = V.http_json("/api/library/import", {"path": txt_c, "author": "丙", "force": False}) or {}
    bidc = rc.get("book_id") or rc.get("existing_id") or ""
    V.write_notes_policy(policy_path, V.NOTES_CRED, ["book:" + bid, "book:" + bid2, "book:" + bidc])
    kw_a = capture(bid, "风空落眼前花", KW + " 甲书正文", "kwa")
    kw_b = capture(bid2, "变体书", KW + " 乙书正文", "kwb")
    kw_c = capture(bidc, "潮声之外", KW + " 丙书正文", "kwc")
    V.write_notes_policy(policy_path, V.NOTES_CRED, ["book:" + bid, "book:" + bid2],
                         extra_entries=[{"cred": cred2, "principal": "n11-other",
                                         "operations": V.NOTES_OPS, "book_scopes": ["book:" + bidc]}])
    V.setup("n11-crossbook-fixtures", time.monotonic() - t_s)
    t0 = time.monotonic()
    box = page.get_by_placeholder("检索全部笔记…")
    box.fill(KW)
    page.get_by_role("button", name="检索", exact=True).click()
    msg, _, got = wait_until(lambda: nb_msg(page, MSG_PREFIX) or None, 8.0)
    page.wait_for_timeout(200)
    rows = page.evaluate(SEARCH_ROWS) or []
    oracle = V.http_json("/api/fp/note/search", {"query": KW, "book_ids_json": "", "cursor": 0, "limit": 50}) or {}
    oracle_rows = [(x.get("title"), "book:" + str(x.get("book_id", "")).replace("book:", ""), str(x.get("revision"))) for x in oracle.get("items", [])]
    # 独立旁证：丙书的笔记确实存在（另一凭据可见），只是本凭据的授权范围不含它。
    import urllib.request
    req = urllib.request.Request(f"http://127.0.0.1:{V.NOTES_PORT}/api/fp/v1/search",
                                 data=json.dumps({"interface_version": "notes.fpack/1", "cred": cred2, "query": KW,
                                                  "book_ids_json": "", "cursor": 0, "limit": 50}).encode(), method="POST")
    req.add_header("Content-Type", "application/json")
    with urllib.request.urlopen(req, timeout=10) as r:
        other = json.loads(r.read().decode())
    for _ in range(2):
        if isinstance(other, str):
            other = json.loads(other)
    other_ids = [x.get("note_id") for x in (other.get("items") or [])]
    dt = time.monotonic() - t0
    ui_books = [row[1] if len(row) > 1 else "" for row in rows]
    ok_rows = bool(rows) and ui_books == [o[1] for o in oracle_rows] and msg.startswith("命中 %d 条" % oracle.get("total", -1))
    ok_scope = ("book:" + bidc) not in ui_books and kw_c in other_ids and bool(kw_a and kw_b and kw_c) \
        and set(i for i in other_ids) == {kw_c}
    V.record("N-03.vue-crossbook-search", "PASS" if ok_rows and ok_scope else "FAIL",
             f"msg={msg!r} ui_books={ui_books} oracle={[o[1][-6:] for o in oracle_rows]} total={oracle.get('total')} "
             f"unauthorized_book_absent={('book:' + bidc) not in ui_books} other_cred_sees={other_ids}", dt)

    # ══ N-04.vue-import-shared-summary（复审 F-07）：Notes 在线时回导产品自身导出的
    #    JSON，界面按逐条回执如实汇总（不再恒显示「失败」或恒显示「完成」）。
    page.get_by_role("button", name="×", exact=True).first.click()      # 关共享笔记抽屉
    page.wait_for_timeout(600)
    if not page.get_by_role("button", name="导出", exact=True).first.is_visible():
        page.get_by_text("✎ 注释", exact=True).first.click()
        page.wait_for_timeout(800)
    t_s = time.monotonic()
    page.get_by_role("button", name="JSON", exact=True).click()
    page.get_by_role("button", name="导出", exact=True).click()
    V.wait_note(page, ["已导出 "], timeout=30.0)
    exp_txt = V.ui_text(page, "已导出 ")[0]
    exp_path = exp_txt.split(" → ")[-1].strip()
    page.get_by_placeholder("导出文件路径").fill(exp_path)
    V.setup("n11-export-json", time.monotonic() - t_s)
    t0 = time.monotonic()
    page.get_by_role("button", name="导入（冲突跳过）", exact=True).click()
    try:
        page.wait_for_function("() => [...document.querySelectorAll('span')].some(s => s.textContent.trim() === '导入中…')", timeout=8000)
    except Exception:
        pass
    page.wait_for_function("() => { const t = [...document.querySelectorAll('span')].map(s => s.textContent.trim()); return !t.includes('导入中…') && t.some(x => x.indexOf('共享回导') >= 0) }", timeout=30000)
    dt = time.monotonic() - t0
    note_txt = [t for t in page.evaluate("() => [...document.querySelectorAll('span')].map(s => s.textContent.trim())") if "共享回导" in t][0]
    ok = ("共享回导：写入" in note_txt and "重复" in note_txt and "失败" not in note_txt
          and "未完成" not in note_txt and "含共享笔记" in exp_txt)
    V.record("N-04.vue-import-shared-summary", "PASS" if ok and dt <= 10.0 else "FAIL",
             f"{note_txt[:110]!r} export_note_has_shared={'含共享笔记' in exp_txt} t={dt:.1f}s", dt)

    # ══ N-01.vue-style-edit-overlay（复审 F-05）：抽屉里改样式后引擎 overlay 变为新样式，
    #    无需整页重载（此前 AnnRedraw 只在首次登记时发 annotate）。
    t_s = time.monotonic()
    sel = None
    rec = None
    for p_i, a, p_j, b in ((2, 4, 2, 9), (3, 4, 3, 9), (0, 20, 0, 26)):
        sel = ui.select(p_i, a, p_j, b)
        if sel and ui.wait_proposal(sel):
            try:
                rec = ui.annotate("highlight", "yellow", "f05-base")
                break
            except RuntimeError:
                rec = None
    page.wait_for_timeout(700)
    before = V.groups(page)
    y_before = V.count_groups(before, "highlight", PRESET["yellow"])
    r_before = V.count_groups(before, "underline", PRESET["red"])
    V.setup("n11-style-edit-fixture", time.monotonic() - t_s)
    t0 = time.monotonic()
    good = False
    detail = "no fixture"
    if rec is not None and rec.get("style") == {"kind": "highlight", "color": "yellow"}:
        card = page.locator("div.rounded-lg.border", has_text="f05-base").first
        card.get_by_role("button", name="编辑", exact=True).click()
        page.wait_for_timeout(500)
        page.locator("button:not([data-sb-style])", has_text=re.compile("^下划线$")).first.click()
        page.locator("button:not([data-sb-color])", has_text=re.compile("^红$")).first.click()
        page.locator("button:not([data-sb-style])", has_text=re.compile("^保存注释$")).first.click()
        page.wait_for_selector("text=已保存", timeout=10000)
        gs, _, ok = ui.wait_groups(lambda g: V.count_groups(g, "underline", PRESET["red"]) >= r_before + 1
                                   and V.count_groups(g, "highlight", PRESET["yellow"]) == y_before - 1, timeout=8.0)
        after = [x for x in ui.records() if x["comment"] == "f05-base"]
        good = ok and bool(after) and after[0].get("style") == {"kind": "underline", "color": "red"}
        detail = f"yellow {y_before}->{V.count_groups(gs, 'highlight', PRESET['yellow'])} red_ul {r_before}->{V.count_groups(gs, 'underline', PRESET['red'])} record_style={(after[0].get('style') if after else None)}"
    V.record("N-01.vue-style-edit-overlay", "PASS" if good else "FAIL", detail, time.monotonic() - t0)
