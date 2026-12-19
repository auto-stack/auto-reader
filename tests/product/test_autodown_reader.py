"""READER-014 tests, using only the prepared Rust API and a temporary library.

Set READER_TEST_API to the freshly generated debug server and READER_BOOKS
to the auto-reader-books checkout. One pytest parameter is one edition.
"""
from __future__ import annotations

import hashlib
import http.client
import json
import os
import socket
import subprocess
import time
from contextlib import contextmanager
from pathlib import Path

import pytest


def encode(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":")).encode()


_connections = {}


def request(base, endpoint, data=None):
    conn = _connections[base]
    conn.request("GET" if data is None else "POST", f"/api/library/{endpoint}",
                 body=None if data is None else encode(data),
                 headers={"Content-Type": "application/json"})
    with conn.getresponse() as reply:
        assert reply.status == 200, (endpoint, reply.status, reply.read()[:300])
        value = json.load(reply)
    if isinstance(value, str) and value:
        return json.loads(value)
    return value


@contextmanager
def service(data):
    executable = Path(os.environ["READER_TEST_API"]).resolve(strict=True)
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]
    base = f"http://127.0.0.1:{port}"
    env = dict(os.environ, AUTO_READER_DATA=str(data), AUTO_HTTP_PORT=str(port))
    env.pop("AUTO_HTTP_SERVICE_CONFIG", None)
    child = subprocess.Popen([str(executable)], env=env, stdout=subprocess.DEVNULL,
                             creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    try:
        until = time.monotonic() + 2
        while True:
            assert child.poll() is None, "Reader API exited before startup"
            try:
                with socket.create_connection(("127.0.0.1", port), timeout=0.15):
                    break
            except OSError:
                if time.monotonic() > until:
                    raise
                time.sleep(0.02)
        _connections[base] = http.client.HTTPConnection("127.0.0.1", port, timeout=8)
        try:
            yield base
        finally:
            _connections.pop(base).close()
    finally:
        child.terminate()
        child.wait(timeout=2)


def add(base, path):
    return request(base, "import", dict(path=str(path), author="", force=False))


def chapter(base, book, n):
    return request(base, f"chapter?book_id={book}&number={n}")


def pack(path, *, edition="r1", text="# 开卷 ^c1\n\n::card red 起点\n\n山河入画。 ^p1\n",
         relative="story.ad", bad_digest=False, legacy=False):
    path.mkdir(exist_ok=True)
    raw = text.encode()
    (path / relative).write_bytes(raw)
    digest = "0" * 64 if bad_digest else hashlib.sha256(raw).hexdigest()
    item = dict(id="c1", title="开卷", group="卷一", role="reading")
    manifest = dict(work="reader-test", title="山河", edition=edition, chapters=[item])
    if legacy:
        item.update(file=relative, fileSha256=digest)
    else:
        manifest.update(sourceFormat="autodown-reading/1")
        item.update(sourceFile=relative, sourceFileSha256=digest)
    (path / "book.json").write_bytes(encode(manifest))
    return path


def locate(base, bid, n, target, card="", quote="", before="", after=""):
    return request(base, "autodown/locate", dict(book_id=bid, number=n, target=target,
                   card=card, quote=quote, before=before, after=after))


def annotate(base, bid, locator, kind="highlight"):
    data = dict(book_id=bid, op="create", annotation_id="", kind=kind,
                chapter_number=locator["resource"]["spine_index"], para_idx=-1,
                occurrence=1, comment="重读", tags_json="[]", quote=locator["quote"],
                locator_json=encode(locator).decode(), style="highlight", color="yellow")
    if kind == "bookmark":
        data.update(style="", color="")
    result = request(base, "annotations-styled", data)
    assert result["ok"], result
    return result["annotation_id"]


def progress(base, bid, locator):
    payload = dict(book_id=bid, chapter_number=locator["resource"]["spine_index"],
                   paragraph_index=-1, para_hash="", font_size="medium",
                   line_height="comfy", layout="medium", theme="light", updated_at=0)
    return request(base, "progress-v2", dict(book_id=bid, payload=encode(payload).decode(),
                                             para_text="", locator=encode(locator).decode()))


def test_restart_and_anchors(tmp_path):
    data = tmp_path / "data"
    with service(data) as base:
        original = pack(tmp_path / "book")
        result = add(base, original / "book.json")
        assert result["code"] == "ok", result
        bid = result["book_id"]
        assert add(base, original)["existing_id"] == bid
        (original / "story.ad").unlink()
        ch = chapter(base, bid, 1)
        assert ch["cards"][0]["first"] == "p1"
        assert ch["work"] == "reader-test" and ch["edition"] == "r1"
        assert ch["chapter_id"] == "c1" and "::card" not in ch["body"]
        loc = locate(base, bid, 1, "p1", "red", "入画", "山河", "。")
        assert loc["kind"] == "autodown_anchor"
        assert not locate(base, bid, 1, "p1", "red", "入画", "错误", "。")
        assert not locate(base, bid, 1, "p1", "blue")
        assert not locate(base, bid, 1, "missing")
        assert progress(base, bid, loc)["ok"]
        aid = annotate(base, bid, loc)
        bookmark = annotate(base, bid, locate(base, bid, 1, "p1"), "bookmark")
    with service(data) as base:
        assert request(base, f"progress?book_id={bid}")["locator"] == loc
        assert request(base, f"books/{bid}/toc")[0]["group"] == "卷一"
        for item in (aid, bookmark):
            verified = request(base, "locator/verify-ann", dict(book_id=bid, annotation_id=item))
            assert verified["match"] and verified["target_id"] == "p1", verified
        changed = dict(loc, source_hash="sha256:" + "0" * 64)
        assert not progress(base, bid, changed)["ok"]
        assert request(base, f"progress?book_id={bid}")["locator"] == loc


def test_invalid_packages_and_old_formats(tmp_path):
    with service(tmp_path / "data") as base:
        for variant in ("digest", "missing", "escape", "duplicate", "ref"):
            text = "# 章 ^h\n\n原文 ^para\n"
            if variant == "duplicate":
                text += "\n再读 ^para\n"
            if variant == "ref":
                text += "\n::card ^bad ^nowhere 失效\n"
            directory = pack(tmp_path / variant, text=text, bad_digest=variant == "digest",
                             relative="../outside.ad" if variant == "escape" else "story.ad")
            if variant == "missing":
                (directory / "story.ad").unlink()
            result = add(base, directory)
            assert result["code"] == "invalid_chapter", (variant, result)
        assert request(base, "books")["books"] == []
        old = pack(tmp_path / "legacy", text="# 旧版\n\n原文", relative="old.md", legacy=True)
        result = add(base, old)
        assert result["code"] == "ok", result
        assert chapter(base, result["book_id"], 1)["body"] == "# 旧版\n\n原文"
        for ext in ("ad", "md", "txt"):
            file = tmp_path / f"chapter.{ext}"
            file.write_text(f"{ext} 单章 ^p1\n", encoding="utf-8")
            result = add(base, file)
            assert result["code"] == "ok", result
            bid = result["book_id"]
            assert request(base, f"books/{bid}")["format"] == ext
            assert "单章" in chapter(base, bid, 1)["body"]


@pytest.mark.parametrize("work", ["lunyu", "mengzi", "zhuangzi", "shijing", "shishuo",
                                  "shiji", "zuozhuan", "tangshi", "honglou", "sanguo",
                                  "shuihu", "xiyou"])
def test_pilot(tmp_path, work):
    root = Path(os.environ["READER_BOOKS"]) / "books" / work
    manifest = json.loads((root / "book.json").read_bytes())
    rows = ([manifest["frontmatter"]] if manifest.get("frontmatter") else []) + manifest["chapters"]
    with service(tmp_path / "data") as base:
        result = add(base, root)
        assert result["code"] == "ok", result
        bid = result["book_id"]
        toc = request(base, f"books/{bid}/toc")
        assert [c["id"] for c in toc] == [c["id"] for c in rows]
        assert [c["digest"] for c in toc] == [c["sourceFileSha256"] for c in rows]
        card_count = 0
        for i, row in enumerate(rows):
            actual = chapter(base, bid, i + 1)
            assert actual["source"].encode() == (root / row["sourceFile"]).read_bytes()
            assert actual["body"].encode() == (root / row["file"]).read_bytes()
            expected = [s for s in row.get("sections", []) if s["learn"]]
            assert [(c["id"], c["title"]) for c in actual["cards"]] == [
                (s["id"], s["title"]) for s in expected]
            card_count += len(actual["cards"])
            md_bytes = actual["body"].encode()
            md_units = actual["body"].encode("utf-16-le")
            for card, expected_card in zip(actual["cards"], expected):
                a, b = expected_card["markdownRange"]
                sample = md_bytes[a:b]
                projected = md_units[card["start"] * 2:card["end"] * 2]
                assert projected.decode("utf-16-le").strip() == sample.decode().strip()
            if row["id"] == "lunyu-001":
                assert [c["first"] for c in actual["cards"][:5]] == [f"xy-u00{j}" for j in range(1, 6)]
                assert locate(base, bid, 2, "xy-u003", "lunyu-001-s003", "巧言令色")
                assert not locate(base, bid, 2, "xy-u003", "lunyu-001-s002")
            if row["id"] == "shiji-062":
                assert actual["cards"][0]["hi"] > actual["cards"][0]["lo"]
        expected_book = next(b for b in json.loads((root.parent / "index.json").read_bytes())["books"] if b["book"] == work)
        assert card_count == expected_book["cards"]



def test_new_revision_does_not_rewrite_old_marks(tmp_path):
    with service(tmp_path / "data") as base:
        src = add(base, pack(tmp_path / "r1"))["book_id"]
        loc = locate(base, src, 1, "p1", "red", "入画", "山河", "。")
        note = annotate(base, src, loc)
        bookmark = annotate(base, src, locate(base, src, 1, "p1"), "bookmark")
        newer = "# 开卷 ^c1\n\n序言。 ^preface\n\n::card red 换了标题\n\n山河入画。 ^p1\n"
        dest = add(base, pack(tmp_path / "r2", edition="r2", text=newer))["book_id"]
        related = request(base, f"autodown/related?book_id={dest}")
        assert {a["annotation"] for a in related} == {note, bookmark}
        for aid in (note, bookmark):
            new = request(base, "autodown/relocate", dict(book_id=dest, original=src, annotation=aid))
            assert new["resource"]["edition"] == "r2"
            assert new["range"]["start"]["target_id"] == "p1"
            assert new["book_id"] == dest and progress(base, dest, new)["ok"]
        split = newer.replace("山河入画。 ^p1", "山河 ^p2\n\n入画。 ^p3")
        changed = add(base, pack(tmp_path / "r3", edition="r3", text=split))["book_id"]
        assert not request(base, "autodown/relocate", dict(book_id=changed, original=src, annotation=note))
        kept = request(base, "autodown/relocate", dict(book_id=src, original=src, annotation=note))
        assert kept["quote"] == "入画" and kept["resource"]["edition"] == "r1"
        assert request(base, f"annotations?book_id={src}")["annotations"][0]["locator"] == loc


def test_all_contiguous_cards_are_checked_before_publication(tmp_path):
    """F-02. Valid SHA-256 and ASCII distinguish an unanchored card from a parse error."""
    data = tmp_path / "data"
    good = "# Story ^c1\n\n::card red Begin\n\nspring ^p1\n"
    cases = {"red": good.replace(" ^p1", ""),
             "blue": good + "\n::card blue More\n\nsummer\n"}
    with service(data) as api:
        valid = pack(tmp_path / "valid", text=good)
        ids = []
        for path in (valid, valid / "story.ad"):
            admitted = add(api, path)
            assert admitted["code"] == "ok", admitted
            ids.append(admitted["book_id"])
            ch = chapter(api, ids[-1], 1)
            assert ch["cards"][0]["first"] == ch["cards"][0]["last"] == "p1"
        original = request(api, "books")
        for card, source in cases.items():
            folder = pack(tmp_path / card, text=source, edition=card)
            for path in (folder, folder / "book.json", folder / "story.ad"):
                rejected = add(api, path)
                assert rejected["code"] == "invalid_chapter", rejected
                assert f"学习卡 {card} 缺少正文锚点" in rejected["message"], rejected
                assert rejected["book_id"] == rejected["existing_id"] == ""
                assert request(api, "books") == original
    with service(data) as api:
        assert request(api, "books") == original
        for bid in ids:
            assert chapter(api, bid, 1)["source"] == good
