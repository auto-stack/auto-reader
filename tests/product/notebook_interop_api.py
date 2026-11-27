"""READER-011 后端断言集（verify_notebook_interop 的 api-* 腿；vue/vm 两 profile 共用——
后端同为 VM 服务，断言只经 HTTP 与隔离数据目录读回）。

腿前缀由调用方给定（N-01 / N-03 / N-04）；每条断言经 `record(case, outcome, detail)` 成账。
用法：run_api_legs(http_json, data_dir, record)
  http_json(path, data=None) -> dict（已解双层编码；失败回 None / {"__status": ...}）
  data_dir = AUTO_READER_DATA（用于直接读边车文件做 hash/红绿证明）
"""
import hashlib
import json
import os

BOOK = ("第一章 起\nSpring comes, the river warms.\n\n桥边的老树开花了，桥边的老树开花了，年年如此。\n"
        "第四段。山里的夜来得早。\n\n第二章 承\n尾段：灯火可亲，step by step。\n")
PRESET = {"red", "yellow", "green", "blue", "violet"}


def run_api_legs(http_json, data_dir, record, parent_prefix=""):
    """返回失败腿数。三组：N-01 样式/版本/身份，N-03 检索 v2，N-04 导出/回导。"""
    fails = []

    def rec(parent, name, cond, detail=""):
        case = f"{parent_prefix}{parent}.api-{name}"
        record(case, "PASS" if cond else "FAIL", "" if cond else str(detail)[:300])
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
