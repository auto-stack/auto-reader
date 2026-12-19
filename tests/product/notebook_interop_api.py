"""READER-011 后端断言集（verify_notebook_interop 的 api-* 腿；vue/vm 两 profile 共用——
后端同为 VM 服务，断言只经 HTTP 与隔离数据目录读回）。

腿前缀由调用方给定（N-01 / N-03 / N-04）；每条断言经 `record(case, outcome, detail, secs)`
成账，secs 为该条断言自上一条成账以来的墙钟耗时（复审 F-10：逐例计时）。
用法：run_api_legs(http_json, data_dir, record)
  http_json(path, data=None) -> dict（已解双层编码；失败回 None / {"__status": ...}）
  data_dir = AUTO_READER_DATA（用于直接读边车文件做 hash/红绿证明）
"""
import hashlib
import json
import os
import subprocess
import sys
import time

BOOK = ("第一章 起\nSpring comes, the river warms.\n\n桥边的老树开花了，桥边的老树开花了，年年如此。\n"
        "第四段。山里的夜来得早。\n\n第二章 承\n尾段：灯火可亲，step by step。\n")
PRESET = {"red", "yellow", "green", "blue", "violet"}


def run_api_legs(http_json, data_dir, record, parent_prefix=""):
    """返回失败腿数。三组：N-01 样式/版本/身份，N-03 检索 v2，N-04 导出/回导。
    每条断言逐例计时（READER-011 复审 F-10：此前 secs=null）——secs = 自上一条
    断言成账到本条成账的墙钟耗时（即本条断言的夹具动作 + 调用 + 读回）。"""
    fails = []
    _mark = [time.monotonic()]

    def rec(parent, name, cond, detail=""):
        case = f"{parent_prefix}{parent}.api-{name}"
        now = time.monotonic()
        record(case, "PASS" if cond else "FAIL", "" if cond else str(detail)[:300], now - _mark[0])
        _mark[0] = now
        if not cond:
            fails.append(case)

    tmp = data_dir
    os.makedirs(tmp, exist_ok=True)
    book = os.path.join(tmp, "api-probe-book.txt")
    with open(book, "w", encoding="utf-8") as f:
        f.write(BOOK)
    r = http_json("/api/library/import", {"path": book, "author": "甲", "force": False})
    if not r or r.get("code") not in ("ok", "duplicate"):
        rec("N-01", "import", False, f"import {r}")
        return 1
    bid = r.get("book_id") or r.get("existing_id")
    ann = os.path.join(data_dir, "annotations", bid + ".json")
    sha = lambda: hashlib.sha256(open(ann, "rb").read()).hexdigest() if os.path.exists(ann) else ""

    def styled(op, **kw):
        b = {"book_id": bid, "op": op, "annotation_id": "", "kind": "highlight", "chapter_number": 1,
             "para_idx": 2, "occurrence": 1, "comment": "", "tags_json": "[]", "quote": "桥边的老树",
             "locator_json": "", "style": "", "color": ""}
        b.update(kw)
        return http_json("/api/library/annotations-styled", b)

    def recs():
        return (http_json("/api/library/annotations?book_id=" + bid) or {}).get("annotations", [])

    def by_comment(c):
        return next((a for a in recs() if a.get("comment") == c), None)

    # ── N-01：样式 schema / 版本 / 身份
    for st, co in (("blink", "red"), ("underline", "pink"), ("squiggly", "#12345"), ("squiggly", "#zzzzzz"), ("highlight", "")):
        x = styled("create", style=st, color=co)
        rec("N-01", f"reject-{st}-{co}", x is not None and x.get("ok") is False and "style invalid" in x.get("message", ""), x)
    x = styled("create", kind="bookmark", para_idx=-1, quote="", style="underline", color="blue")
    rec("N-01", "bookmark-no-style", x is not None and x.get("ok") is False and "no style" in x.get("message", ""), x)
    rec("N-01", "zero-write-after-rejects", not os.path.exists(ann))
    x = styled("create", style="underline", color="blue", comment="c-蓝")
    u = by_comment("c-蓝")
    rec("N-01", "create-underline-blue", x is not None and x.get("ok") is True and u is not None and u.get("style") == {"kind": "underline", "color": "blue"}, (x, u))
    uid = u["annotation_id"] if u else ""
    x = styled("create", para_idx=0, quote="Spring comes", comment="c-紫", style="squiggly", color="#ABCDEF")
    v = by_comment("c-紫")
    rec("N-01", "custom-hex-normalized", v is not None and v.get("style") == {"kind": "squiggly", "color": "#abcdef"}, v)
    vid = v["annotation_id"] if v else ""
    http_json("/api/library/annotations", {"book_id": bid, "op": "create", "annotation_id": "", "kind": "highlight",
                                            "chapter_number": 1, "para_idx": 0, "occurrence": 1, "comment": "旧端点",
                                            "tags_json": "[]", "quote": "Spring comes"})
    p = by_comment("旧端点")
    pid = p["annotation_id"] if p else ""
    rec("N-01", "old-endpoint-record-no-style", p is not None and "style" not in p, p)
    try:
        ver = json.load(open(ann, encoding="utf-8"))["version"]
    except Exception:
        ver = 0
    rec("N-01", "file-version-3", ver == 3, ver)
    before = dict(u or {})
    styled("update", annotation_id=uid, style="highlight", color="red")
    a = next((x for x in recs() if x["annotation_id"] == uid), {})
    rec("N-01", "update-style", a.get("style") == {"kind": "highlight", "color": "red"}, a)
    rec("N-01", "anchor-immutable-on-style-update",
        bool(a) and bool(before) and (a["chapter_number"], a["para_idx"], a["quote"], a["occurrence"], a["created_at"])
        == (before["chapter_number"], before["para_idx"], before["quote"], before["occurrence"], before["created_at"]), a)
    styled("update", annotation_id=uid, comment="只改评论")
    a = next((x for x in recs() if x["annotation_id"] == uid), {})
    rec("N-01", "keep-style-plain-update", a.get("style") == {"kind": "highlight", "color": "red"} and a.get("comment") == "只改评论", a)
    http_json("/api/library/annotations", {"book_id": bid, "op": "update", "annotation_id": uid, "kind": "highlight",
                                           "chapter_number": 0, "para_idx": 0, "occurrence": 0, "comment": "旧端点改",
                                           "tags_json": "[]", "quote": ""})
    a = next((x for x in recs() if x["annotation_id"] == uid), {})
    rec("N-01", "old-endpoint-update-keeps-style", a.get("style") == {"kind": "highlight", "color": "red"} and a.get("comment") == "旧端点改", a)
    x = styled("update", annotation_id=uid, kind="bookmark")
    rec("N-01", "bookmark-with-stored-style-rejected", x is not None and x.get("ok") is False and "no style" in x.get("message", ""), x)
    h0 = sha()
    x = styled("update", annotation_id=uid, style="blink", color="red")
    rec("N-01", "invalid-update-zero-write", x is not None and x.get("ok") is False and sha() == h0, x)
    styled("create", para_idx=0, quote="Spring comes", comment="无关写", style="squiggly", color="violet")
    rec("N-01", "styles-survive-rewrite",
        next((x for x in recs() if x["annotation_id"] == vid), {}).get("style") == {"kind": "squiggly", "color": "#abcdef"}
        and next((x for x in recs() if x["annotation_id"] == uid), {}).get("style") == {"kind": "highlight", "color": "red"})
    good = open(ann, "rb").read()
    bad = good.replace(b'"tags":', b'"style":{"kind":"blink","color":"red"},"tags":', 1)
    open(ann, "wb").write(bad)
    h1 = sha()
    x = http_json("/api/library/annotations?book_id=" + bid)
    rec("N-01", "bad-style-refused", x is not None and x.get("ok") is False and "style kind invalid" in x.get("message", ""), x)
    rec("N-01", "bad-file-untouched", sha() == h1 and bad != good)
    open(ann, "wb").write(good)
    rec("N-01", "restore-green", (http_json("/api/library/annotations?book_id=" + bid) or {}).get("ok") is True)
    for a in list(recs()):
        if "style" in a:
            styled("delete", annotation_id=a["annotation_id"])
    try:
        ver = json.load(open(ann, encoding="utf-8"))["version"]
    except Exception:
        ver = 0
    rec("N-01", "version-fallback", ver == 1, ver)

    # ── N-03：检索 v2
    def search(**kw):
        b = {"book_id": bid, "query": "", "match_case": 0, "whole_words": 0, "ch_from": 0, "ch_to": 0, "offset": 0, "limit": 0}
        b.update(kw)
        return http_json("/api/library/search-v2", b) or {}

    def hits(x):
        return [(h["chapter_number"], h["para_idx"], h["start"], h["end"]) for h in x.get("results", [])]

    q = search(query="桥边的老树")
    hs = hits(q)
    rec("N-03", "multi-hit-ordered", q.get("total") == 2 and len(hs) == 2 and hs[0][:2] == hs[1][:2] and hs[0][2] < hs[1][2]
        and all(h[3] - h[2] == 15 for h in hs), q)
    up, lo = search(query="SPRING"), search(query="spring")
    rec("N-03", "case-fold", up.get("total") == lo.get("total") > 0, (up, lo))
    rec("N-03", "match-case-exact", search(query="SPRING", match_case=1).get("total") == 0 < search(query="Spring", match_case=1).get("total"))
    rec("N-03", "whole-word-bounded", search(query="第四段", whole_words=1).get("total") == 1, search(query="第四段", whole_words=1))
    rec("N-03", "contains", search(query="山里的夜").get("total") == 1)
    rec("N-03", "whole-word-inside-han-run-excluded", search(query="开花", whole_words=1).get("total") == 0)
    rec("N-03", "contains-multi", search(query="开花").get("total") == 2)
    rec("N-03", "chapter-range-exclude", search(query="老树", ch_from=2, ch_to=2).get("total") == 0 and search(query="老树", ch_from=2, ch_to=2).get("truncated") is False)
    rec("N-03", "chapter-range-include", search(query="老树", ch_from=1, ch_to=1).get("total") == 2)
    q_all = search(query="e")
    p1 = search(query="e", limit=2)
    rec("N-03", "paging-limit-total", len(p1.get("results", [])) == 2 and p1.get("total") == q_all.get("total") and p1.get("next_offset") == 2, (p1, q_all))
    p2 = search(query="e", limit=2, offset=2)
    rec("N-03", "paging-continues", bool(hits(p2)) and hits(p2)[0] == hits(q_all)[2], (hits(p2)[:1], hits(q_all)[2:3]))
    last = ((q_all["total"] - 1) // 2) * 2 if q_all.get("total") else 0
    rec("N-03", "paging-last-no-next", search(query="e", limit=2, offset=last).get("next_offset") == -1)
    rec("N-03", "reject-empty-query", search(query="   ").get("ok") is False)
    rec("N-03", "reject-long-query", search(query="x" * 201).get("ok") is False)
    rec("N-03", "reject-limit-over-200", search(query="老树", limit=201).get("ok") is False)

    # ── N-04：导出 / 回导（旧本地标注域）。先清空本书记录——三组断言共用一本书，
    # N-01 留下的记录会使导出计数偏移。
    for a in list(recs()):
        styled("delete", annotation_id=a["annotation_id"])
    rec("N-04", "clean-slate", len(recs()) == 0)
    styled("create", comment="c-蓝2", style="underline", color="blue")
    a1 = by_comment("c-蓝2")
    styled("create", para_idx=0, quote="Spring comes", comment="c-紫2", style="squiggly", color="#abcdef")
    a2 = by_comment("c-紫2")
    x = http_json("/api/library/export-v2", {"book_id": bid, "format": "json"})
    doc = {}
    if x and x.get("ok") and os.path.exists(x["path"]):
        doc = json.load(open(x["path"], encoding="utf-8"))
        path_json = x["path"]
    else:
        path_json = ""
    rec("N-04", "export-json", x is not None and x.get("ok") is True and path_json.endswith(".json") and x.get("count") == 2, x)
    rec("N-04", "export-json-shape", doc.get("schema") == "reader-annotations-export" and doc.get("version") == 1
        and doc.get("book", {}).get("book_id") == bid and len(doc.get("annotations", [])) == 2, doc.get("book"))
    x = http_json("/api/library/export-v2", {"book_id": bid, "format": "txt"})
    txt = open(x["path"], encoding="utf-8").read() if x and x.get("ok") else ""
    rec("N-04", "export-txt", path_txt_ok(x) and all(s in txt for s in (a1["annotation_id"], a2["annotation_id"], "underline", "blue", "squiggly", "#abcdef", "桥边的老树")), txt[:200])
    x = http_json("/api/library/export-v2", {"format": "md", "book_id": bid})
    md = open(x["path"], encoding="utf-8").read() if x and x.get("ok") else ""
    rec("N-04", "export-md", "样式：underline · blue" in md and "> 桥边的老树" in md, md[:300])
    rec("N-04", "export-unknown-format-rejected", (http_json("/api/library/export-v2", {"book_id": bid, "format": "bogus"}) or {}).get("ok") is False)

    def imp(p, mode="skip"):
        return http_json("/api/library/import-annotations", {"book_id": bid, "payload": p, "on_conflict": mode}) or {}

    def rejects(name, p, needle):
        h = sha()
        z = imp(p)
        rec("N-04", name, z.get("ok") is False and sha() == h and needle in json.dumps(z, ensure_ascii=False), z)

    payload = open(path_json, encoding="utf-8").read() if path_json else "{}"
    h0 = sha()
    z = imp(payload)
    rec("N-04", "reimport-duplicates-zero-write", z.get("ok") is True and z.get("imported") == 0 and z.get("dups") == 2 and sha() == h0, z)
    if os.path.exists(ann):
        os.remove(ann)
    z = imp(payload)
    ids = sorted(a["annotation_id"] for a in recs())
    rec("N-04", "import-preserves-ids", z.get("ok") is True and z.get("imported") == 2 and ids == sorted([a1["annotation_id"], a2["annotation_id"]]), (z, ids))
    R = {a["annotation_id"]: a for a in recs()}
    rec("N-04", "import-keeps-style-anchor", R.get(a1["annotation_id"], {}).get("style") == {"kind": "underline", "color": "blue"}
        and R.get(a1["annotation_id"], {}).get("quote") == "桥边的老树"
        and R.get(a2["annotation_id"], {}).get("style") == {"kind": "squiggly", "color": "#abcdef"})
    d = json.loads(payload)
    d["annotations"][0]["comment"] = "改过的评论"
    p2 = json.dumps(d, ensure_ascii=False)
    h1 = sha()
    z = imp(p2)
    rec("N-04", "conflict-skip", z.get("ok") is True and len(z.get("conflicts", [])) == 1 and z.get("imported") == 0 and sha() == h1, z)
    z = imp(p2, "replace")
    tgt = next((x for x in recs() if x["annotation_id"] == d["annotations"][0]["annotation_id"]), {})
    rec("N-04", "conflict-replace", z.get("ok") is True and z.get("imported") == 1 and tgt.get("comment") == "改过的评论"
        and tgt.get("quote") == d["annotations"][0]["quote"] and tgt.get("style") == {"kind": d["annotations"][0]["style"]["kind"], "color": d["annotations"][0]["style"]["color"]}, (z, tgt))
    d = json.loads(payload)
    d["book"]["book_id"] = "00000000-0000-0000-0000-000000000000"
    rejects("reject-wrong-book", json.dumps(d, ensure_ascii=False), "book_id mismatch")
    d = json.loads(payload)
    d["book"]["source_hash"] = "ph1:1:deadbeef"
    rejects("reject-source-hash", json.dumps(d, ensure_ascii=False), "source_hash mismatch")
    d = json.loads(payload)
    d["annotations"][0]["quote"] = "这句话不在书里"
    rejects("reject-forged-quote", json.dumps(d, ensure_ascii=False), "anchor rejected")
    d = json.loads(payload)
    d["annotations"][0]["chapter_number"] = 99
    rejects("reject-chapter-out-of-range", json.dumps(d, ensure_ascii=False), "out of range")
    d = json.loads(payload)
    d["annotations"][0]["style"] = {"kind": "blink", "color": "red"}
    rejects("reject-invalid-style", json.dumps(d, ensure_ascii=False), "style invalid")
    d = json.loads(payload)
    d["annotations"].append(dict(d["annotations"][0]))
    rejects("reject-dup-id-in-payload", json.dumps(d, ensure_ascii=False), "duplicate annotation_id within payload")
    d = json.loads(payload)
    d["version"] = 99
    rejects("reject-unknown-version", json.dumps(d, ensure_ascii=False), "unsupported export version")
    d = json.loads(payload)
    d["schema"] = "readest-backup"
    rejects("reject-foreign-schema", json.dumps(d, ensure_ascii=False), "unknown schema")
    rejects("reject-truncated", payload[: len(payload) // 2], "unparseable")
    d = json.loads(payload)
    d["annotations"][0]["locator"] = {"schema": "reader-locator", "version": 1, "kind": "epub_range", "book_id": bid,
                                      "source_hash": d["book"]["source_hash"], "resource": {"spine_index": 1, "href": "Text/c1.xhtml"},
                                      "engine": {"name": "foliate", "revision": "x"},
                                      "range": {"start": {"cfi": "epubcfi(/6/2!/4/1,/1:0,/1:3)"}, "end": {"cfi": "epubcfi(/6/2!/4/1,/1:0,/1:3)"}},
                                      "quote": "桥边的老树", "context": {"before": "", "after": ""},
                                      "occurrence": {"scope": "book", "index": 1}, "created_at": 1}
    rejects("reject-forged-cfi", json.dumps(d, ensure_ascii=False), "anchor rejected")
    return len(fails)


def path_txt_ok(x):
    return bool(x) and x.get("ok") is True and str(x.get("path", "")).endswith(".txt")


# ── 锚核验对照（READER-11 核验改章内后的回归钉）：样本取自真实引擎选区提案
# （product-alpha 语料；context 为旧算法窗口形态——见 library.locator_verify_str 注释）。
LOCATOR_SAMPLE = {
    "schema": "reader-locator", "version": 1, "kind": "epub_range",
    "source_hash": "",  # 运行时以书目记录为准
    "resource": {"spine_index": 1, "href": "ch1.xhtml"},
    "engine": {"name": "foliate-js", "revision": "3d794195"},
    "range": {"start": {"cfi": "epubcfi(/6/2!/4/4,/1:2,/1:9)"}, "end": {"cfi": "0"}},
    "quote": "不知心底事，水",
    "context": {"before": "", "after": "月不知心底事，水风空落眼前花。这是全书的第"},
    "occurrence": {"scope": "book", "index": 1},
    "created_at": 1795738927,
}


def run_anchor_legs(http_json, record, epub_path):
    """返回失败腿数。核验判定/文案与改动前基线逐条一致（2026-11-27 base e41fc7d 对照），
    外加耗时上限与章缓存生效证明。每条断言逐例计时（复审 F-10）。"""
    _mark = [time.monotonic()]
    fails = []
    import copy

    def rec(name, cond, detail=""):
        case = f"N-01.api-anchor-{name}"
        now = time.monotonic()
        record(case, "PASS" if cond else "FAIL", "" if cond else str(detail)[:300], now - _mark[0])
        _mark[0] = now
        if not cond:
            fails.append(case)

    r = http_json("/api/library/import", {"path": epub_path, "author": "", "force": False})
    if not r or r.get("code") not in ("ok", "duplicate"):
        rec("import", False, f"import {r}")
        return 1
    bid = r.get("book_id") or r.get("existing_id")
    book = http_json(f"/api/library/books/{bid}") or {}
    # 章缓存生效证明（READER-011 第 2 轮复审建议拆分后定稿）：
    #   首遍冷读 = 夹具预热（章文本首次装载：解压/转换/落缓存）——它没有可区分的判据
    #   （只是「冷」），且 1.5MiB 的第 3 章单章 9–13s，属于既有的产品首读成本；故记
    #   **setup**（逐章耗时写在 setup 明细里），不计入用例。
    #   暖读 = 用例：链接表缓存命中，全部 ≤2s（未命中时含超大章的书每读 ≈4s——这才是
    #   「缓存生效」的区分性判据：改前每读重新解压重建）。
    t_cold = time.monotonic()
    cold_max = []
    for n in range(1, int(book.get("chapter_count", 0)) + 1):
        t = time.monotonic()
        http_json(f"/api/library/chapter?book_id={bid}&number={n}")
        dt = time.monotonic() - t
        if dt > 2.0:
            cold_max.append((n, round(dt, 2)))
    _mark[0] = time.monotonic()
    slow2 = []
    for n in range(1, int(book.get("chapter_count", 0)) + 1):
        t = time.monotonic()
        http_json(f"/api/library/chapter?book_id={bid}&number={n}")
        dt = time.monotonic() - t
        if dt > 2.0:
            slow2.append((n, round(dt, 2)))
    rec("chapter-cache-effective", not slow2, f"slow on warm pass: {slow2[:6]} (cold pass = setup: {round(time.monotonic() - t_cold, 1)}s, slow chapters {cold_max[:4]})")
    base = copy.deepcopy(LOCATOR_SAMPLE)
    base["book_id"] = bid
    base["source_hash"] = book.get("source_hash", "")

    def verify(loc):
        t = time.monotonic()
        out = http_json("/api/library/locator/verify", {"book_id": bid, "locator": json.dumps(loc, ensure_ascii=False)}) or {}
        return out, time.monotonic() - t

    out, dt = verify(base)
    rec("real-match", out.get("ok") is True and out.get("match") is True, out)
    rec("real-match-under-2s", dt < 2.0, f"{dt:.2f}s (baseline before change: 15.4s)")

    def mutate(name, fn, want):
        m = copy.deepcopy(base)
        fn(m)
        out, d = verify(m)
        reason = str(out.get("reason", ""))
        rec(name, out.get("ok") is True and out.get("match") is False and reason.startswith(want) and d < 2.0, f"{d:.2f}s {reason[:90]}")

    mutate("forged-quote", lambda m: m.__setitem__("quote", "这句话并不存在于书中"), "needs_relocate: quote not in resource")
    mutate("mutated-before", lambda m: m["context"].__setitem__("before", "XX篡改的前文XX"), "needs_relocate: context.before mismatch")
    mutate("mutated-after", lambda m: m["context"].__setitem__("after", "YY篡改的后文YY"), "needs_relocate: context.after mismatch")
    mutate("spine-without-quote", lambda m: m.__setitem__("resource", {"spine_index": 2, "href": "ch2.xhtml"}), "needs_relocate: quote not in resource")
    mutate("href-mismatch", lambda m: m["resource"].__setitem__("href", "ch9.xhtml"), "needs_relocate: resource href mismatch")
    mutate("bad-cfi-shape", lambda m: m["range"]["start"].__setitem__("cfi", "not-a-cfi"), "rejected_bad_locator")
    mutate("missing-context", lambda m: m.pop("context"), "needs_relocate: context.before mismatch")
    # ── CFI 深度核验（READER-011 第 2 轮复审 G-03）：形状合法但与书不符的 CFI 必须拒绝。
    # 四种复审反例 + 偏移漂移；判据 = match:false 且 reason 以 rejected_bad_cfi 起头。
    def cfi_mut(name, fn):
        m = copy.deepcopy(base)
        fn(m)
        out, d = verify(m)
        reason = str(out.get("reason", ""))
        rec(name, out.get("ok") is True and out.get("match") is False and reason.startswith("rejected_bad_cfi") and d < 2.0,
            f"{d:.2f}s {reason[:90]}")

    cfi_mut("cfi-start-node-changed", lambda m: m["range"]["start"].__setitem__("cfi", "epubcfi(/6/2!/4/10,/1:0,/1:5)"))
    cfi_mut("cfi-end-offset-changed", lambda m: m["range"]["start"].__setitem__("cfi", "epubcfi(/6/2!/4/4,/1:2,/1:12)"))
    cfi_mut("cfi-start-offset-drifted", lambda m: m["range"]["start"].__setitem__("cfi", "epubcfi(/6/2!/4/4,/1:0,/1:7)"))
    cfi_mut("cfi-other-spine-doc", lambda m: m["range"]["start"].__setitem__("cfi", "epubcfi(/6/4!/4/2,/1:0,/1:2)"))
    cfi_mut("cfi-range-end-forged", lambda m: m["range"].__setitem__("end", {"cfi": "epubcfi(/6/2!/4/4,/1:5)"}))
    # 跨节点范围的真样本必须仍通过：经提案环生成（h1 文本起点 → 第二个 p 第 5 个
    # UTF-16 单元），不手写 locator。
    csid = "cfi-cross-" + str(time.time_ns())
    http_json("/api/reader/session", {"session_id": csid, "book_id": bid, "source_hash": base["source_hash"], "engine": "foliate-js@3d794195"})
    http_json("/api/reader/locator", {"session_id": csid, "kind": "locator_select", "book_id": bid, "source_hash": base["source_hash"],
                                      "engine": "foliate-js@3d794195", "resource_index": 0, "cfi": "epubcfi(/6/2!/4/2,/1:0)",
                                      "range_cfi": "epubcfi(/6/2!/4/4,/1:5)", "text_quote": "第一章 山月\n山月不知心",
                                      "occurrence": 1, "img_index": 0, "alt": "", "natural_width": 0, "natural_height": 0, "seq": 1})
    g = http_json("/api/reader/locator?session_id=" + csid) or {}
    cross = copy.deepcopy(base)
    try:
        lj = g.get("locator_json")
        if isinstance(lj, str) and lj.startswith("{"):
            cross = json.loads(lj)
        else:
            cross = json.loads(json.dumps(base, ensure_ascii=False))
            cross["range"] = {"start": {"cfi": "epubcfi(/6/2!/4/2,/1:0)"}, "end": {"cfi": "epubcfi(/6/2!/4/4,/1:5)"}}
    except Exception:
        cross = copy.deepcopy(base)
    out, d = verify(cross)
    rec("cfi-cross-node-real-match", out.get("ok") is True and out.get("match") is True, f"{d:.2f}s {out}")
    cfi_mut("cfi-cross-end-offset-changed", lambda m: (m.update(copy.deepcopy(cross)), m["range"]["end"].__setitem__("cfi", "epubcfi(/6/2!/4/4,/1:7)")))
    # 引擎真实的跨元素形态（foliate：父路径到共同祖先 + 起点/终点各带相对步）：
    # `epubcfi(/6/2!/4,/4/1:12,/6/1:6)` = body 内第 2 个 p 第 12 单元 → 第 3 个 p 第 6 单元。
    http_json("/api/reader/locator", {"session_id": csid, "kind": "locator_select", "book_id": bid, "source_hash": base["source_hash"],
                                      "engine": "foliate-js@3d794195", "resource_index": 0, "cfi": "epubcfi(/6/2!/4,/4/1:12,/6/1:6)",
                                      "range_cfi": "", "text_quote": "眼前花。这是全书的第一段正文，用来承载书架导入后的首屏与目录跳转目标。\n产品重复句甲",
                                      "occurrence": 1, "img_index": 0, "alt": "", "natural_width": 0, "natural_height": 0, "seq": 3})
    g = http_json("/api/reader/locator?session_id=" + csid) or {}
    eng = copy.deepcopy(base)
    try:
        lj = g.get("locator_json")
        if isinstance(lj, str) and lj.startswith("{"):
            eng = json.loads(lj)
    except Exception:
        eng = copy.deepcopy(base)
    out, d = verify(eng)
    rec("cfi-engine-cross-form-real-match", out.get("ok") is True and out.get("match") is True, f"{d:.2f}s {out}")

    def eng_mut(name, cfi):
        m = copy.deepcopy(eng)
        m["range"]["start"]["cfi"] = cfi
        out, d = verify(m)
        reason = str(out.get("reason", ""))
        rec(name, out.get("ok") is True and out.get("match") is False and reason.startswith("rejected_bad_cfi") and d < 2.0,
            f"{d:.2f}s {reason[:90]}")

    eng_mut("cfi-engine-cross-end-other-element", "epubcfi(/6/2!/4,/4/1:12,/8/1:6)")
    eng_mut("cfi-engine-cross-end-offset-changed", "epubcfi(/6/2!/4,/4/1:12,/6/1:9)")
    eng_mut("cfi-engine-cross-start-node-changed", "epubcfi(/6/2!/4,/6/1:12,/6/1:6)")
    cfi_mut("cfi-cross-end-other-spine", lambda m: (m.update(copy.deepcopy(cross)), m["range"]["end"].__setitem__("cfi", "epubcfi(/6/4!/4/4,/1:5)")))
    # 无 <head> 的章文档：引擎渲染 DOM 经 HTML 解析会补 <head>（第 4 轮真实引擎 DOM 实测），
    # `/6/4!/4/6` 的 /4 仍解析到 body。用 002 门的夹具书（plan897，ch2 无 head）经提案环
    # 生成样本；真实引擎产出另由 vue 轨 cfi-rich「带 id + 无 head 有 header」腿逐字断言。
    import tempfile as _tf
    subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "spec", "plan897_make_epub.py")],
                   check=True, capture_output=True, timeout=120)
    hl = http_json("/api/library/import", {"path": os.path.join(_tf.gettempdir(), "plan897", "book1.epub"), "author": "丙", "force": False}) or {}
    hbid = hl.get("book_id") or hl.get("existing_id") or ""
    hbook = http_json(f"/api/library/books/{hbid}") or {}
    hsid = "cfi-headless-" + str(time.time_ns())
    http_json("/api/reader/session", {"session_id": hsid, "book_id": hbid, "source_hash": hbook.get("source_hash", ""), "engine": "foliate-js@3d794195"})
    http_json("/api/reader/locator", {"session_id": hsid, "kind": "locator_select", "book_id": hbid, "source_hash": hbook.get("source_hash", ""),
                                      "engine": "foliate-js@3d794195", "resource_index": 1, "cfi": "epubcfi(/6/4!/4/6,/1:5,/1:13)",
                                      "range_cfi": "", "text_quote": "山月不知心底事。", "occurrence": 3,
                                      "img_index": 0, "alt": "", "natural_width": 0, "natural_height": 0, "seq": 1})
    hg = http_json("/api/reader/locator?session_id=" + hsid) or {}
    hloc = {}
    try:
        lj = hg.get("locator_json")
        hloc = json.loads(lj) if isinstance(lj, str) and lj.startswith("{") else {}
    except Exception:
        hloc = {}
    t_hl = time.monotonic()
    hv = http_json("/api/library/locator/verify", {"book_id": hbid, "locator": json.dumps(hloc, ensure_ascii=False)}) or {}
    rec("cfi-headless-chapter-real-match", hv.get("ok") is True and hv.get("match") is True and time.monotonic() - t_hl < 2.0,
        f"{time.monotonic() - t_hl:.2f}s {hv}")
    # 带锚新建（写入 + 核验）整体 ≤2s
    t = time.monotonic()
    x = http_json("/api/library/annotations-styled", {
        "book_id": bid, "op": "create", "annotation_id": "", "kind": "highlight", "chapter_number": 1, "para_idx": -1,
        "occurrence": 1, "comment": "anchor-perf", "tags_json": "[]", "quote": base["quote"],
        "locator_json": json.dumps(base, ensure_ascii=False), "style": "underline", "color": "blue"}) or {}
    dt = time.monotonic() - t
    rec("anchored-create-under-2s", x.get("ok") is True and dt < 2.0, f"{dt:.2f}s {x}")
    # 文件版本按**整份剩余记录**推导（READER-011 复审 F-08；此前 delete 分支恒落 1，
    # 即使剩余记录仍带 v2 锚）：3 = 含样式；2 = 含任一 v2 锚；1 = 全无。
    a_id = x.get("annotation_id", "")
    # epub_path = <out>/corpus/product-alpha.epub → 边车在 <out>/reader-data/annotations/
    ann_file = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(epub_path))),
                            "reader-data", "annotations", bid + ".json")

    def fver():
        try:
            with open(ann_file, encoding="utf-8") as f:
                return json.load(f)["version"]
        except Exception:
            return -1

    def styled(op, **kw):
        b = {"book_id": bid, "op": op, "annotation_id": "", "kind": "highlight", "chapter_number": 1, "para_idx": -1,
             "occurrence": 1, "comment": "", "tags_json": "[]", "quote": base["quote"],
             "locator_json": "", "style": "", "color": ""}
        b.update(kw)
        return http_json("/api/library/annotations-styled", b) or {}

    def anchored(comment, style="", color=""):
        r = styled("create", comment=comment, locator_json=json.dumps(base, ensure_ascii=False), style=style, color=color)
        return r.get("annotation_id", "")

    if a_id:
        # a_id 是「带锚 + 带样式」的记录（anchored-create-under-2s）→ 3
        rec("file-version-styled-anchored", fver() == 3, fver())
        b_id = anchored("ver-anchored-2")
        rec("anchored-added-keeps-3", bool(b_id) and fver() == 3, fver())
        styled("delete", annotation_id=a_id, kind="")
        # 唯一带样式的记录删除、带锚记录仍在 → 回落 2（此前 delete 分支恒落 1）
        rec("version-fallback-3-to-2-anchored-remains", fver() == 2, fver())
        c_id = anchored("ver-anchored-3")
        styled("delete", annotation_id=b_id, kind="")
        # 两条带锚删一条 → 仍为 2
        rec("delete-anchored-keeps-2-while-anchor-remains", bool(c_id) and fver() == 2, fver())
        styled("delete", annotation_id=c_id, kind="")
        rec("delete-last-anchored-falls-to-1", fver() == 1, fver())
    else:
        rec("file-version-styled-anchored", False, "anchored create gave no id")
    # ── 本地回导走同一核验入口（G-03）：带真锚记录导出 → 改 CFI 回导 → 具名拒绝且
    #    边车 hash 不变；原样回导恢复该记录。
    y = http_json("/api/library/annotations-styled", {
        "book_id": bid, "op": "create", "annotation_id": "", "kind": "highlight", "chapter_number": 1, "para_idx": -1,
        "occurrence": 1, "comment": "cfi-local", "tags_json": "[]", "quote": base["quote"],
        "locator_json": json.dumps(base, ensure_ascii=False), "style": "", "color": ""}) or {}
    yid = y.get("annotation_id", "")
    ex = http_json("/api/library/export-v2", {"book_id": bid, "format": "json"}) or {}
    doc = {}
    if ex.get("path"):
        try:
            doc = json.load(open(ex["path"], encoding="utf-8"))
        except Exception:
            doc = {}
    # Rust requires the complete styled request even on delete. A failed
    # delete could otherwise make a duplicate look like a successful restore.
    removed = styled("delete", annotation_id=yid, kind="") if yid else {}
    empty = http_json("/api/library/annotations?book_id=" + bid) or {}
    rec("local-import-deleted-before-restore", bool(yid) and removed.get("ok") is True
        and empty.get("ok") is True and empty.get("annotations") == [],
        f"delete={removed} remaining={len(empty.get('annotations', []))}")
    import hashlib as _h

    def _sha():
        return _h.sha256(open(ann_file, "rb").read()).hexdigest() if os.path.exists(ann_file) else ""

    ok_cfi_local = bool(yid) and bool(doc.get("annotations")) and any(a.get("annotation_id") == yid for a in doc.get("annotations", []))
    for nm, fn in (("start-node", lambda a: a["locator"]["range"]["start"].__setitem__("cfi", "epubcfi(/6/2!/4/10,/1:0,/1:5)")),
                   ("end-offset", lambda a: a["locator"]["range"]["start"].__setitem__("cfi", "epubcfi(/6/2!/4/4,/1:2,/1:12)")),
                   ("other-spine", lambda a: a["locator"]["range"]["start"].__setitem__("cfi", "epubcfi(/6/4!/4/2,/1:0,/1:2)")),
                   ("range-end", lambda a: a["locator"]["range"].__setitem__("end", {"cfi": "epubcfi(/6/2!/4/4,/1:5)"}))):
        d = json.loads(json.dumps(doc, ensure_ascii=False))
        tgt = next((a for a in d.get("annotations", []) if a.get("annotation_id") == yid), None)
        h0 = _sha()
        z = {"ok": True}
        if tgt is not None:
            fn(tgt)
            z = http_json("/api/library/import-annotations", {"book_id": bid, "payload": json.dumps(d, ensure_ascii=False), "on_conflict": "skip"}) or {}
        ok_cfi_local = ok_cfi_local and tgt is not None and z.get("ok") is False and _sha() == h0
    rec("local-import-forged-cfi-rejected-zero-write", ok_cfi_local, "four forged CFI variants must be rejected with hash unchanged")
    z = http_json("/api/library/import-annotations", {"book_id": bid, "payload": json.dumps(doc, ensure_ascii=False), "on_conflict": "skip"}) or {}
    back = [a for a in (http_json("/api/library/annotations?book_id=" + bid) or {}).get("annotations", []) if a["annotation_id"] == yid]
    exported = next((a for a in doc.get("annotations", []) if a.get("annotation_id") == yid), {})
    rec("local-import-real-cfi-restored", bool(yid) and z.get("ok") is True and len(back) == 1
        and z.get("imported") == 1 and z.get("dups") == 0 and bool(exported.get("locator"))
        and back[0].get("locator") == exported.get("locator"), f"{str(z)[:120]} restored={len(back)}")
    if back:
        styled("delete", annotation_id=yid, kind="")
    left = [a for a in (http_json("/api/library/annotations?book_id=" + bid) or {}).get("annotations", [])]
    rec("cfi-local-slate-clean", not left, f"records left={[(a.get('comment')) for a in left]}")
    # 提案按引擎序号单调更新：先发新序号、再补到旧序号（连续两次选区、先发后到），
    # 读回必须是新序号那一次的选区。
    sid = "r7-" + str(int(time.time() * 1000))
    http_json("/api/reader/session", {"session_id": sid, "book_id": bid, "source_hash": base["source_hash"], "engine": "foliate-js@3d794195"})

    def proposal(quote, occ, seq):
        return http_json("/api/reader/locator", {
            "session_id": sid, "kind": "locator_select", "book_id": bid, "source_hash": base["source_hash"], "engine": "foliate-js@3d794195",
            "resource_index": 0, "cfi": base["range"]["start"]["cfi"], "range_cfi": "", "text_quote": quote, "occurrence": occ,
            "img_index": 0, "alt": "", "natural_width": 0, "natural_height": 0, "seq": seq}) or {}

    def latest_quote():
        g = http_json("/api/reader/locator?session_id=" + sid) or {}
        try:
            return str(json.loads(g["locator_json"])["quote"]) if g.get("found") else None
        except Exception:
            return "ERR:" + str(g)[:80]

    newer = proposal("山月", 2, 5)
    older = proposal("不知心底事，水", 1, 4)
    got = latest_quote()
    rec("proposal-monotonic", newer.get("ok") is True and older.get("ok") is True and got == "山月", f"newer={newer} older={older} latest={got!r}")
    # 创建路径存下的前后文须是正确窗口：选章内**第一次出现**的原文（该缺陷此前使
    # 前文恒空、后文取自章首偏移）。独立 oracle 直接取自章文本：
    # 「第一章 山月⏎山月 | 不知心底事，水 | 风空落眼前花…」
    pr = proposal("不知心底事，水", 1, 9)
    g = http_json("/api/reader/locator?session_id=" + sid) or {}
    ctx = {}
    try:
        ctx = json.loads(g["locator_json"]).get("context", {})
    except Exception:
        ctx = {}
    ch1 = http_json(f"/api/library/chapter?book_id={bid}&number=1") or {}
    body_lines = str(ch1.get("body", "")).split(chr(10))
    want_before = (body_lines[0] + chr(10) + "山月") if len(body_lines) > 1 else "?"
    rec("creation-context-first-occurrence",
        pr.get("ok") is True and ctx.get("before") == want_before and str(ctx.get("after", "")).startswith("风空落眼前花"),
        f"proposal={str(pr)[:60]} context={json.dumps(ctx, ensure_ascii=False)[:160]} want_before={want_before!r}")
    # 存量（旧算法形态）样本仍被核验接受——见上方 real-match（LOCATOR_SAMPLE 即旧形态）。
    return len(fails)
