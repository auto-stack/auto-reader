"""READER-011 第 4 轮（R3-01）：CFI 深度核验的真实引擎正样本——全链永久腿。

语料 cfi-rich.epub（gen_product_corpus.build_cfi_rich）：行内元素之后的文本 / 数字字符引用 /
增补平面字符 / 预定义实体 / 带 id 的元素（引擎写 `[id]` 断言）/ 无 <head> 且有 <header> 的章 /
表格单元格 / 脚注引用与脚注容器 / 列表项。

- vue 轨（run_vue）：每例**真实鼠标拖选 → 选区提案 → 保存 → verify-ann 回访**；断言引擎真实
  产出的 CFI 与语料手推值逐字相同、记录落盘、回访 match:true。随后整页重载回访、本地回导
  往返、共享回导往返（记录型 locator 经 capture 入 Notes → 导出 → import-shared）。
- 两 profile 同跑（run_api_legs）：引擎形态 CFI（无断言 / `[id]` 断言 / 文本断言）经提案环
  建锚 → 核验 match:true；`[id]` 断言与元素不符 → 具名 rejected_bad_cfi 且零写入。
"""
import glob
import json
import os
import re
import time

import gen_product_corpus as G

TAG_PREFIX = "cfirich-"
ENGINE = "foliate-js@3d794195"


def _chapter_text(http_json, bid, n):
    r = http_json(f"/api/library/chapter?book_id={bid}&number={n}") or {}
    for k in ("body", "text", "html", "content", "xhtml"):
        if isinstance(r.get(k), str):
            return r[k]
    return json.dumps(r, ensure_ascii=False)


def _occurrence(http_json, bid, chapter, quote):
    occ = 1
    for n in range(1, chapter):
        occ += _chapter_text(http_json, bid, n).count(quote)
    return occ


def _strip_id_assertion(cfi):
    """去掉步进上的 `[…]`（元素 id 断言）——保留其余形态。"""
    return re.sub(r"/(\d+)\[[^\]]*\]", r"/\1", cfi)


def _with_text_assertion(cfi, text):
    """在 range 形态的终点位置步进后追加文本断言 `[text]`（foliate: /N:off[text]）。"""
    assert cfi.startswith("epubcfi(") and cfi.endswith(")")
    return cfi[:-1] + "[" + text + "])"


def propose(http_json, bid, sh, chapter, cfi, quote, resource_index, seq):
    """经提案环生成 canonical locator（产品自己的答案，不手写 locator）。"""
    sid = "cr-" + str(time.time_ns())
    http_json("/api/reader/session", {"session_id": sid, "book_id": bid, "source_hash": sh, "engine": ENGINE})
    http_json("/api/reader/locator", {"session_id": sid, "kind": "locator_select", "book_id": bid, "source_hash": sh,
                                      "engine": ENGINE, "resource_index": resource_index, "cfi": cfi, "range_cfi": "",
                                      "text_quote": quote, "occurrence": _occurrence(http_json, bid, chapter, quote),
                                      "img_index": 0, "alt": "", "natural_width": 0, "natural_height": 0, "seq": seq})
    g = http_json("/api/reader/locator?session_id=" + sid) or {}
    lj = g.get("locator_json")
    return json.loads(lj) if isinstance(lj, str) and lj.startswith("{") else None


def run_api_legs(http_json, record, epub_path):
    """返回失败腿数。两 profile 同跑（N-01.api-cfirich-*）。"""
    import copy
    fails = 0

    def rec(name, cond, detail="", secs=None):
        nonlocal fails
        case = "N-01.api-cfirich-" + name
        record(case, "PASS" if cond else "FAIL", "" if cond else str(detail)[:300], secs)
        fails += 0 if cond else 1

    r = http_json("/api/library/import", {"path": epub_path, "author": "", "force": False}) or {}
    if r.get("code") not in ("ok", "duplicate"):
        rec("import", False, f"import {r}")
        return 1
    bid = r.get("book_id") or r.get("existing_id")
    book = http_json(f"/api/library/books/{bid}") or {}
    sh = book.get("source_hash", "")

    def create(loc, quote, chapter, comment):
        return http_json("/api/library/annotations-styled", {
            "book_id": bid, "op": "create", "annotation_id": "", "kind": "highlight", "chapter_number": chapter,
            "para_idx": -1, "occurrence": 1, "comment": comment, "tags_json": "[]", "quote": quote,
            "locator_json": json.dumps(loc, ensure_ascii=False), "style": "underline", "color": "blue"}) or {}

    def ann_file_sha():
        p = glob.glob(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(epub_path))), "reader-data", "annotations", bid + ".json"))
        import hashlib
        return hashlib.sha256(open(p[0], "rb").read()).hexdigest() if p else ""

    seq = 1
    for cid, chapter, _sel, _ei, _ni, needle, _start, _desc, _local, cfi in G.CFI_RICH_CASES:
        t0 = time.monotonic()
        loc = propose(http_json, bid, sh, chapter, cfi, needle, chapter - 1, seq)
        seq += 1
        if loc is None:
            rec(f"engine-cfi-{cid}", False, "no proposal")
            continue
        # 提案环落下的 range 即引擎 CFI（范围形态整体在 start；end 为 0/空）
        got_cfi = (loc.get("range") or {}).get("start", {}).get("cfi", "")
        out = http_json("/api/library/locator/verify", {"book_id": bid, "locator": json.dumps(loc, ensure_ascii=False)}) or {}
        d = time.monotonic() - t0
        ok = out.get("ok") is True and out.get("match") is True and d < 2.0
        detail = f"{d:.2f}s cfi={got_cfi} reason={str(out.get('reason'))[:80]!r}"
        if not ok:
            rec(f"engine-cfi-{cid}", False, detail)
            continue
        t1 = time.monotonic()
        cr = create(loc, needle, chapter, "api-" + TAG_PREFIX + cid)
        t2 = time.monotonic() - t1
        rec(f"engine-cfi-{cid}", cr.get("ok") is True and t2 < 10.0, f"create {t2:.2f}s {str(cr)[:120]}")
        if cid == "with-id":
            # 同一位置：无断言形态 / 终点带文本断言形态——引擎三种写法都须可判定且通过。
            for nm, cf in (("no-assertion", _strip_id_assertion(cfi)), ("text-assertion", _with_text_assertion(cfi, needle))):
                t1 = time.monotonic()
                loc2 = propose(http_json, bid, sh, chapter, cf, needle, chapter - 1, seq)
                seq += 1
                out2 = http_json("/api/library/locator/verify", {"book_id": bid, "locator": json.dumps(loc2, ensure_ascii=False)}) if loc2 else {}
                d2 = time.monotonic() - t1
                rec(f"engine-cfi-{nm}", bool(loc2) and out2.get("ok") is True and out2.get("match") is True and d2 < 2.0,
                    f"{d2:.2f}s cfi={cf} reason={str((out2 or {}).get('reason'))[:80]!r}")
            # `[id]` 断言与元素不符（pa 段的步却断言成另一条笔记元素的 id「pb」——引擎按 id
            # 会取到别的元素）→ 具名拒绝、零写入。
            bad = cfi.replace("[pa]", "[pb]")
            assert bad != cfi
            loc3 = propose(http_json, bid, sh, chapter, bad, needle, chapter - 1, seq)
            seq += 1
            out3 = http_json("/api/library/locator/verify", {"book_id": bid, "locator": json.dumps(loc3, ensure_ascii=False)}) if loc3 else {}
            h0 = ann_file_sha()
            cr3 = create(loc3, needle, chapter, "api-badid") if loc3 else {}
            rec("wrong-id-assertion-rejected-zero-write",
                bool(loc3) and out3.get("ok") is True and out3.get("match") is False and str(out3.get("reason", "")).startswith("rejected_bad_cfi")
                and cr3.get("ok") is not True and ann_file_sha() == h0,
                f"verify={str(out3)[:140]} create_ok={cr3.get('ok')} sha_same={ann_file_sha() == h0}")
    return fails


# ── vue 轨 ──────────────────────────────────────────────────────────────────

def _latest_locator(ui):
    page = ui.page
    path = os.path.join(ui.data_dir, "sessions.json")
    with open(path, encoding="utf-8") as f:
        sid = json.load(f)["sessions"][-1]["session_id"]
    w = ui_http(ui, "/api/reader/locator?session_id=" + sid) or {}
    lj = w.get("locator_json")
    return json.loads(lj) if isinstance(lj, str) and lj.startswith("{") else None


def ui_http(ui, path, data=None):
    import verify_notebook_interop as V
    return V.http_json(path, data)


def _range_cfi(loc):
    """记录的 locator（{kind,value} 或内嵌对象）→ range.start.cfi。"""
    try:
        lv = loc.get("value") if isinstance(loc, dict) else ""
        ldoc = json.loads(lv) if isinstance(lv, str) else (loc if isinstance(loc, dict) else {})
        return (ldoc.get("range") or {}).get("start", {}).get("cfi", "")
    except Exception:
        return ""


DIALOG_STATE = """() => {
  const heads = [...document.querySelectorAll('span')].filter(s => s.textContent.trim() === '批注所选（引擎选区）')
  const open = heads.length > 0
  let msg = ''
  for (const h of heads) {
    let c = h
    for (let i = 0; i < 8 && c; i++) {
      c = c.parentElement
      if (!c) break
      const all = [...c.querySelectorAll('span')].map(s => s.textContent.trim()).filter(x => x.length < 400)
      const t = all.find(x => /^(locator rejected|保存失败|定位)/.test(x)) || all.find(x => /^已保存/.test(x))
      if (t) { msg = t; break }
    }
  }
  return {open, msg}
}"""


def _save(page, tag):
    """对话框：批注（写 tag）→ 黄高亮 → 保存注释。返回 (对话框仍在?, 对话框内的结果提示)。
    成功 = 对话框关闭；锚被拒 = 对话框停留并显示「locator rejected: …」。"""
    page.get_by_role("button", name="批注所选", exact=True).click()
    page.wait_for_selector("text=批注所选（引擎选区）", timeout=10000)
    page.get_by_placeholder("写点什么（可空）").fill(tag)
    import verify_notebook_interop as V
    page.locator("button:not([data-sb-style]):not([data-sb-color])", has_text=re.compile("^" + re.escape(V.STYLE_BTN["highlight"]) + "$")).first.click()
    page.locator("button:not([data-sb-style]):not([data-sb-color])", has_text=re.compile("^" + re.escape(V.COLOR_BTN["yellow"]) + "$")).first.click()
    t_save0 = time.monotonic()
    page.locator("button:not([data-sb-style])", has_text=re.compile("^保存注释$")).first.click()
    t0 = time.monotonic()
    st = {"open": True, "msg": ""}
    while time.monotonic() - t0 < 12.0:
        st = page.evaluate(DIALOG_STATE)
        if not st["open"] or st["msg"]:
            break
        time.sleep(0.1)
    st["t_dialog"] = round(time.monotonic() - t_save0, 2)
    if st["open"]:
        page.screenshot(path=os.path.join(_OUT[0], "cfirich-rejected-" + tag + ".png")) if _OUT[0] else None
        try:
            page.locator("button", has_text=re.compile("^✕$")).last.click(timeout=3000)
        except Exception:
            pass
        page.wait_for_timeout(400)
    return st


_OUT = [""]


def vue_leg_names(G_):
    """vue 轨会成账的全部用例名（vm 轨据此逐条具名 SKIP）。"""
    names = [c[0] for c in G_.CFI_RICH_CASES]
    for idx in sorted(set(G_.CFI_RICH_BOOK_OF.values())):
        suffix = "" if idx == 0 else "-b%d" % (idx + 1)
        names += ["revisit" + suffix, "local-import-roundtrip" + suffix, "shared-import-roundtrip" + suffix,
                  "shared-import-forged-cfi-rejected-zero-write" + suffix]
    names.append("all-books-saved")
    return names


def run_vue(page, out_dir, record, setup, http_json, V):
    """vue 轨：page = 当前阅读页（ui.page）。14 例分到 4 本同构的 cfi-rich 书（每本 ≤4 条），
    每本：真实拖选 → 提案 → 保存 → verify-ann 回访 → 整页重载回访 → 本地回导往返 →
    共享回导往返（+ 伪造 CFI 具名拒绝零写）。返回失败腿数。"""
    fails = 0
    _OUT[0] = out_dir
    data_dir = os.path.join(out_dir, "reader-data")
    corpus = os.path.join(out_dir, "corpus")

    def rec(name, cond, detail="", secs=None):
        nonlocal fails
        case = "N-01.vue-cfirich-" + name
        record(case, "PASS" if bool(cond) else "FAIL", str(detail)[:300], secs)
        fails += 0 if cond else 1

    books = {}
    for case in G.CFI_RICH_CASES:
        books.setdefault(G.CFI_RICH_BOOK_OF[case[0]], []).append(case)
    bids = []
    all_saved = {}
    for idx in sorted(books):
        cases = books[idx]
        rb = http_json("/api/library/import", {"path": G.cfi_rich_path(corpus, idx), "author": "", "force": False}) or {}
        bid = rb.get("book_id") or rb.get("existing_id") or ""
        suffix = "" if idx == 0 else "-b%d" % (idx + 1)
        if not bid:
            rec("book%d-import" % (idx + 1), False, "import %s" % rb)
            continue
        bids.append(bid)
        rui = V.UI(page, bid, data_dir)
        if not rui.open_book():
            rec("book%d-open" % (idx + 1), False, "engine not mounted")
            continue
        page = rui.page
        page.wait_for_timeout(1500)
        saved = {}
        for cid, chapter, sel, ei, ni, needle, _start, _desc, _local, cfi in cases:
            tag = TAG_PREFIX + cid
            t_c = time.monotonic()
            try:
                got = None
                prop = False
                for _attempt in range(3):
                    # 选区文本 != needle 时换一种拖法重试（不放宽断言：选中即须逐字等于 needle）
                    got = rui.select_text(sel, ei, ni, needle, variant=_attempt)
                    if got != needle:
                        page.keyboard.press("Escape")
                        page.wait_for_timeout(200)
                        continue
                    if rui.wait_proposal(got):
                        prop = True
                        break
                setup("cfirich-select-" + cid, time.monotonic() - t_c)
                t0 = time.monotonic()
                if not (got and got == needle and prop):
                    rec(cid, False, "sel=%r diag=%r (no proposal)" % (got, getattr(rui, "diag", "")))
                    continue
                st = _save(page, tag)
                t_r0 = time.monotonic()
                recs = [a for a in rui.records() if a.get("comment") == tag]
                t_rec = round(time.monotonic() - t_r0, 2)
                t_v0 = time.monotonic()
                saved_ok = len(recs) == 1
                engine_cfi = ""
                vok = False
                if saved_ok:
                    engine_cfi = _range_cfi(recs[0].get("locator"))
                    vf = http_json("/api/library/locator/verify-ann", {"book_id": bid, "annotation_id": recs[0]["annotation_id"]}) or {}
                    vok = vf.get("ok") is True and vf.get("anchored") is True and vf.get("match") is True
                cfi_ok = engine_cfi == cfi
                dt = time.monotonic() - t0
                rec(cid, saved_ok and vok and cfi_ok and dt <= 10.0,
                    "saved=%s t_dialog=%ss t_records=%ss t_verify=%ss verify_ann_ok=%s engine_cfi_ok=%s t=%.1fs"
                    % (saved_ok, st.get("t_dialog"), t_rec, round(time.monotonic() - t_v0, 2), vok, cfi_ok, dt)
                    + ("" if cfi_ok else " engine_cfi=%r want=%r" % (engine_cfi, cfi)), dt)
                if saved_ok:
                    saved[cid] = recs[0]
            except Exception:
                import traceback
                rec(cid, False, "harness: " + traceback.format_exc().strip().splitlines()[-1][:200])
        all_saved.update(saved)
        # ── 回访（整页重载后冷回访）：每条记录 verify-ann 仍 match 且锚在场（逐条计时 ≤10s；整段耗时另记）。
        t_s = time.monotonic()
        page.reload(wait_until="domcontentloaded", timeout=60000)
        t_w = time.monotonic()
        while not rui.mounted() and time.monotonic() - t_w < 120:
            time.sleep(0.5)
        page.wait_for_timeout(2500)
        setup("cfirich-reload", time.monotonic() - t_s)
        t0 = time.monotonic()
        bad = []
        slow = []
        for cid, a in saved.items():
            tv = time.monotonic()
            vf = http_json("/api/library/locator/verify-ann", {"book_id": bid, "annotation_id": a["annotation_id"]}) or {}
            dv = time.monotonic() - tv
            if dv > 10.0:      # 逐条 ≤10s（本轮新用例的统一次口径）；实际耗时逐条写在 slow 之外的 detail 里不必要，整段另记
                slow.append((cid, round(dv, 2)))
            if not (vf.get("ok") is True and vf.get("anchored") is True and vf.get("match") is True):
                bad.append((cid, str(vf)[:100]))
        rec("revisit" + suffix, len(saved) == len(cases) and not bad and not slow,
            "saved=%d/%d bad=%s slow=%s total=%.1fs" % (len(saved), len(cases), bad[:4], slow, time.monotonic() - t0), time.monotonic() - t0)
        # ── 本地回导往返：导出 → 全删 → 分批回导（每批 ≤4 条，单批 ≤10s）→ 逐条回访 match。
        ex = http_json("/api/library/export-v2", {"book_id": bid, "format": "json"}) or {}
        doc = {}
        if ex.get("path"):
            with open(ex["path"], encoding="utf-8") as f:
                doc = json.load(f)
        anns = [a for a in doc.get("annotations", []) if str(a.get("comment", "")).startswith(TAG_PREFIX)]
        n_doc = len(anns)
        for cid, a in saved.items():
            http_json("/api/library/annotations", {"book_id": bid, "op": "delete", "annotation_id": a["annotation_id"],
                                                  "kind": "", "chapter_number": 0, "para_idx": 0, "occurrence": 0,
                                                  "comment": "", "tags_json": "[]", "quote": ""})
        left0 = [a for a in rui.records() if str(a.get("comment", "")).startswith(TAG_PREFIX)]
        setup("cfirich-local-export-delete", time.monotonic() - t_s)
        t0 = time.monotonic()
        imp = {"ok": True}
        batch_max = 0.0
        for k in range(0, len(anns), 4):
            tb = time.monotonic()
            sub = dict(doc)
            sub["annotations"] = anns[k:k + 4]
            r = http_json("/api/library/import-annotations", {"book_id": bid, "payload": json.dumps(sub, ensure_ascii=False), "on_conflict": "skip"}) or {}
            batch_max = max(batch_max, time.monotonic() - tb)
            if r.get("ok") is not True:
                imp = r
                break
        back = [a for a in rui.records() if str(a.get("comment", "")).startswith(TAG_PREFIX)]
        bad = []
        for a in back:
            vf = http_json("/api/library/locator/verify-ann", {"book_id": bid, "annotation_id": a["annotation_id"]}) or {}
            if not (vf.get("ok") is True and vf.get("anchored") is True and vf.get("match") is True):
                bad.append((a.get("comment"), str(vf)[:100]))
        unanchored = [a.get("comment") for a in back if not _range_cfi(a.get("locator"))]
        rec("local-import-roundtrip" + suffix, bool(saved) and n_doc == len(saved) and not left0 and imp.get("ok") is True
            and len(back) == len(saved) and not bad and not unanchored and batch_max <= 10.0,
            "exported=%d left_after_delete=%d import=%s back=%d unanchored=%s bad=%s batch_max=%.1fs"
            % (n_doc, len(left0), str(imp)[:100], len(back), unanchored[:4], bad[:3], batch_max), batch_max)
        # ── 共享回导往返：记录型 locator 经 capture 入 Notes → 导出（含 shared_notes）→ 原样回导全为
        #    duplicate；伪造其中一条的 CFI（改起点步）→ 具名拒绝、零写。
        t_s = time.monotonic()
        shared = []
        bkey = bid[-6:]
        for cid, a in saved.items():
            loc = a.get("locator") or {}
            lv = loc["value"] if isinstance(loc.get("value"), str) else (json.dumps(loc, ensure_ascii=False) if loc else "")
            r = http_json("/api/fp/note/capture", {"attempt_id": "a-cr-" + bkey + "-" + cid, "operation_id": "cr.cap." + bkey + "." + cid,
                                                   "book_id": "book:" + bid, "quote": a.get("quote", ""),
                                                   "chapter": int(a.get("chapter_number") or 0) or 1, "locator": lv,
                                                   "text": "共享-" + cid, "para_ch": int(a.get("chapter_number") or 0) or 1, "para_pi": 0}) or {}
            if (r.get("note") or {}).get("note_id"):
                shared.append((cid, r["note"]["note_id"]))
        ex2 = http_json("/api/library/export-v2", {"book_id": bid, "format": "json"}) or {}
        doc2 = {}
        if ex2.get("path"):
            with open(ex2["path"], encoding="utf-8") as f:
                doc2 = json.load(f)
        setup("cfirich-shared-capture-export", time.monotonic() - t_s)

        def notes_state():
            return sorted((str(x.get("note_id")), x.get("revision"), x.get("body")) for x in V.notes_list(bid))

        t0 = time.monotonic()
        st0 = notes_state()
        ir = http_json("/api/library/import-shared", {"book_id": bid, "payload": json.dumps(doc2, ensure_ascii=False), "on_conflict": "skip",
                                                      "operation_id": "cr.imp." + bkey, "attempt_id": "a1"}) or {}
        items = ir.get("items") or []
        st1 = notes_state()
        ok_rt = ir.get("ok") is True and bool(items) and all(x.get("status") in ("duplicate", "committed") for x in items) \
            and sorted(x.get("note_id") for x in items) == sorted(n for _c, n in shared) and st0 == st1
        forged = json.loads(json.dumps(doc2, ensure_ascii=False))
        target = None
        for e in forged.get("shared_notes", []):
            src_ = e.get("source")
            src_ = json.loads(src_) if isinstance(src_, str) else src_
            lv = (src_ or {}).get("locator", {}).get("value", "")
            if "[pa]" in lv or "[pb]" in lv or "[wrap]" in lv or "[pd]" in lv or "[fnr1]" in lv:
                target = (e, src_, lv)
                break
        if target is None and forged.get("shared_notes"):
            e = forged["shared_notes"][0]
            src_ = e.get("source")
            src_ = json.loads(src_) if isinstance(src_, str) else src_
            target = (e, src_, (src_ or {}).get("locator", {}).get("value", ""))
        rej_ok = False
        rej_detail = "no shared note"
        if target is not None:
            e, src_, lv = target
            ld = json.loads(lv)
            old = ld["range"]["start"]["cfi"]
            m = re.match(r"(epubcfi\(/6/\d+!/4)(/\d+)(.*)", old)
            new = (m.group(1) + "/10" + m.group(3)) if m else old.replace("!/4/", "!/4/10/", 1)
            ld["range"]["start"]["cfi"] = new
            src_["locator"]["value"] = json.dumps(ld, ensure_ascii=False)
            e["source"] = json.dumps(src_, ensure_ascii=False)
            h0 = st1
            ir2 = http_json("/api/library/import-shared", {"book_id": bid, "payload": json.dumps(forged, ensure_ascii=False), "on_conflict": "skip",
                                                           "operation_id": "cr.imp2." + bkey, "attempt_id": "a2"}) or {}
            zj = json.dumps(ir2, ensure_ascii=False)
            rej_ok = ir2.get("ok") is False and "rejected_bad_cfi" in zj and notes_state() == h0
            rej_detail = "old=%s new=%s resp=%s" % (old, new, zj[:160])
        dt = time.monotonic() - t0
        rec("shared-import-roundtrip" + suffix, ok_rt and len(shared) == len(saved) and dt <= 10.0,
            "captured=%d/%d items=%s t=%.1fs" % (len(shared), len(saved), [x.get("status") for x in items], dt), dt)
        rec("shared-import-forged-cfi-rejected-zero-write" + suffix, rej_ok, rej_detail)
    rec("all-books-saved", len(all_saved) == len(G.CFI_RICH_CASES), "saved=%d/%d books=%d" % (len(all_saved), len(G.CFI_RICH_CASES), len(bids)))
    return fails
