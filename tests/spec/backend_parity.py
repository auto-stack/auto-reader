#!/usr/bin/env python3
"""Real Reader HTTP parity gate (PLAN-956).

Launch commands are JSON arrays, e.g. --rust-command '[".../reader.exe"]'.
Both children receive AUTO_HTTP_PORT and separate AUTO_READER_DATA roots.
No retries of application operations, fallback backend, or generated Rust edits.
Only generated IDs, clock fields and isolation-root prefixes are normalized.
"""
import argparse
import difflib
import json
import os
from pathlib import Path
import re
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request


ROOT = Path(__file__).resolve().parents[2]
CLOCKS = {"created_at", "updated_at", "imported_at", "removed_at", "last_opened_at"}


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


class Backend:
    def __init__(self, name, command, scope):
        self.name, self.command = name, command
        self.scope, self.data = scope, scope / name / "data"
        self.data.mkdir(parents=True, exist_ok=False)
        self.port, self.ids, self.records = free_port(), {}, []
        self.process = None
        self.logs = []

    def start(self):
        env = dict(os.environ, AUTO_HTTP_PORT=str(self.port),
                   AUTO_READER_DATA=self.data.as_posix(),
                   AUTO_HTTP_STEP_BUDGET="1000000000",
                   AUTO_HTTP_REQUEST_TIMEOUT_MS="300000")
        env.pop("AUTO_HTTP_SERVICE_JSON", None)
        log = open(self.data.parent / f"server-{len(self.logs)}.log", "wb")
        self.logs.append(log)
        self.process = subprocess.Popen(self.command, cwd=ROOT, env=env,
                                        stdout=log, stderr=subprocess.STDOUT)
        deadline = time.monotonic() + 180
        while time.monotonic() < deadline:
            if self.process.poll() is not None:
                raise AssertionError(f"{self.name} exited {self.process.returncode}; see {log.name}")
            try:
                with urllib.request.urlopen(self.url + "/api/library/books", timeout=2):
                    return
            except (OSError, urllib.error.URLError):
                time.sleep(.2)
        raise AssertionError(f"{self.name} startup timeout; see {log.name}")

    @property
    def url(self):
        return f"http://127.0.0.1:{self.port}"

    def stop(self):
        if self.process and self.process.poll() is None:
            self.process.terminate()
            self.process.wait(timeout=30)
        for log in self.logs:
            log.flush()

    def request(self, label, method, path, body=None):
        wire = None if body is None else json.dumps(body, ensure_ascii=False).encode()
        req = urllib.request.Request(self.url + path, wire,
                                     {"Content-Type": "application/json"}, method=method)
        try:
            response = urllib.request.urlopen(req, timeout=300)
        except urllib.error.HTTPError as error:
            response = error
        raw = response.read()
        try:
            value = json.loads(raw)
            # Reader str-return endpoints carry JSON text as a JSON string.
            if isinstance(value, str):
                try:
                    value = json.loads(value)
                except ValueError:
                    pass
        except ValueError:
            value = {"bytes_hex": raw.hex()}
        self.records.append({"case": label, "status": response.status, "value": value})
        (self.data.parent / "responses.json").write_text(
            json.dumps(self.records, ensure_ascii=False, indent=2), encoding="utf-8")
        return value

    def normalize_text(self, text):
        for value, token in sorted(self.ids.items(), key=lambda p: -len(p[0])):
            text = text.replace(value, token)
        for prefix in [str(self.data), self.data.as_posix(), str(self.data).replace("\\", "\\\\")]:
            text = text.replace(prefix, "$DATA")
        return text

    def remember_id(self, value, token):
        assert re.fullmatch(r'[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}', value), value
        self.ids[value] = token

    def normalize(self, value):
        if isinstance(value, dict):
            for key in CLOCKS & value.keys():
                assert type(value[key]) is int and value[key] >= 0, (key, value[key])
                if key == "created_at":
                    assert value[key] > 0, "fresh fixtures must have real creation timestamps"
            return {k: "$CLOCK" if k in CLOCKS else self.normalize(v) for k, v in value.items()}
        if isinstance(value, list):
            return [self.normalize(v) for v in value]
        return self.normalize_text(value) if isinstance(value, str) else value

    def files(self):
        result = {}
        for path in sorted(self.data.rglob("*")):
            if not path.is_file():
                continue
            raw = path.read_bytes()
            try:
                text = self.normalize_text(raw.decode("utf-8"))
                # Preserve whitespace/key ordering: normalize only numeric clock values.
                for key in CLOCKS:
                    text = re.sub(r'("' + key + r'"\s*:\s*)-?\d+(?:\.\d+)?',
                                  r'\1"$CLOCK"', text)
                text = re.sub(r'(?m)^- 导出时间（epoch 秒）：\d+$',
                              '- 导出时间（epoch 秒）：$CLOCK', text)
                raw = text.encode("utf-8")
            except UnicodeDecodeError:
                pass
            result[self.normalize_text(path.relative_to(self.data).as_posix())] = raw.hex()
        return result


def exercise(b):
    r = b.request
    fix = ROOT / "tests/fixtures/library"
    r("empty library", "GET", "/api/library/books")
    imported = r("Chinese TXT import", "POST", "/api/library/import",
                 {"path": (fix / "xiaoshuo.txt").as_posix(), "author": "作者😀", "force": False})
    assert imported.get("code") == "ok", imported
    bid = imported["book_id"]
    b.remember_id(bid, "$BOOK1")
    r("duplicate", "POST", "/api/library/import",
      {"path": (fix / "xiaoshuo.txt").as_posix(), "author": "", "force": False})
    for fixture, token in [("notes.md", "$BOOK2"), ("plain.txt", "$BOOK3")]:
        out = r(f"import {fixture}", "POST", "/api/library/import",
                {"path": (fix / fixture).as_posix(), "author": "", "force": False})
        assert out.get("code") == "ok", out
        b.remember_id(out["book_id"], token)
    epub_path = b.scope / "fixtures/plan897/book1.epub"
    if not epub_path.exists():
        subprocess.run([sys.executable, str(ROOT / "tests/spec/plan897_make_epub.py")],
                       env=dict(os.environ, TEMP=str(b.scope / "fixtures")),
                       check=True, capture_output=True)
    out = r("EPUB import", "POST", "/api/library/import",
            {"path": epub_path.as_posix(), "author": "", "force": False})
    assert out.get("code") == "ok", out
    epub_id = out["book_id"]
    b.remember_id(epub_id, "$EPUB1")
    r("EPUB toc", "GET", f"/api/library/books/{epub_id}/toc")
    epub_chapter = r("EPUB chapter", "GET", f"/api/library/chapter?book_id={epub_id}&number=1")
    assert "山月不知心底事" in epub_chapter["body"], epub_chapter
    media = re.search(r'/api/reader/media/[^\s"<>]+', json.dumps(epub_chapter, ensure_ascii=False))
    assert media, epub_chapter
    image = r("EPUB image two captures", "GET", media.group(0).rstrip("\\"))
    assert image.get("bytes_hex", "").startswith("89504e47"), image
    book = r("book", "GET", f"/api/library/books/{bid}")
    # Independent signed-32-bit oracle, preserving already-persisted ph1 identities.
    assert book["source_hash"] == "ph1:194:579665286", book
    assert type(book["created_at"]) is int and book["created_at"] > 0, book
    toc = r("toc", "GET", f"/api/library/books/{bid}/toc")
    assert len(toc) == 3 and toc[0]["title"] == "第一章 山月", toc
    chapter = r("Chinese chapter", "GET", f"/api/library/chapter?book_id={bid}&number=1")
    assert chapter["body"] == "山月不知心底事，水风空落眼前花。", chapter
    anchored = {"book_id": bid, "chapter_number": 1, "paragraph_index": 0,
                "para_hash": f"sig1:{len(chapter['body'])}:1", "font_size": "large",
                "line_height": "comfy", "updated_at": 0}
    saved = r("save paragraph anchor", "POST", "/api/library/progress",
              {"book_id": bid, "payload": json.dumps(anchored, ensure_ascii=False),
               "para_text": chapter["body"]})
    assert saved.get("ok") is True, saved
    restored = r("read paragraph anchor", "GET", f"/api/library/progress?book_id={bid}")
    assert restored["paragraph_index"] == 0 and restored["para_text"] == chapter["body"], restored
    astral = b.scope / "fixtures/astral.txt"
    astral.write_bytes("第一章 星河\r\nA😀中\r\n".encode("utf-8"))
    out = r("import emoji CRLF", "POST", "/api/library/import",
            {"path": astral.as_posix(), "author": "", "force": False})
    assert out.get("code") == "ok", out
    astral_id = out["book_id"]
    b.remember_id(astral_id, "$BOOK4")
    astral_chapter = r("emoji chapter", "GET", f"/api/library/chapter?book_id={astral_id}&number=1")
    assert astral_chapter["body"] == "A😀中", astral_chapter
    astral_state = dict(anchored, book_id=astral_id, para_hash="sig1:4:1")
    saved = r("save emoji UTF16 anchor", "POST", "/api/library/progress",
              {"book_id": astral_id, "payload": json.dumps(astral_state, ensure_ascii=False), "para_text": "A😀中"})
    assert saved.get("ok") is True, saved
    restored = r("read emoji anchor", "GET", f"/api/library/progress?book_id={astral_id}")
    assert restored["para_text"] == "A😀中", restored
    state = {"book_id": bid, "chapter_number": 1, "paragraph_index": -1,
             "para_hash": "sig1:0:1", "font_size": "large", "line_height": "comfy", "updated_at": 0}
    saved = r("save progress", "POST", "/api/library/progress",
              {"book_id": bid, "payload": json.dumps(state, ensure_ascii=False), "para_text": ""})
    assert saved.get("ok") is True, saved
    r("read progress", "GET", f"/api/library/progress?book_id={bid}")
    for label, payload in [("nonobject", "[]"), ("bad JSON", "{"),
                           ("float int", json.dumps(dict(state, chapter_number=1.0))),
                           ("negative index", json.dumps(dict(state, paragraph_index=-2))),
                           ("nested locator rejection", json.dumps(dict(state, locator={})))]:
        out = r(label, "POST", "/api/library/progress",
                {"book_id": bid, "payload": payload, "para_text": ""})
        assert out.get("ok") is False, out
    ann = {"book_id": bid, "op": "create", "annotation_id": "", "kind": "comment",
           "chapter_number": 1, "para_idx": 0, "occurrence": 1,
           "comment": '中文😀 "批注"', "tags_json": '["中文","tag"]',
           "quote": "山月不知心底事"}
    out = r("create annotation", "POST", "/api/library/annotations", ann)
    assert out.get("ok") is True, out
    annotations = r("read annotations", "GET", f"/api/library/annotations?book_id={bid}")
    # API replies use annotation_id in records, independent of create reply shape.
    def remember(value):
        if isinstance(value, dict):
            if value.get("annotation_id"):
                b.remember_id(value["annotation_id"], "$ANN1")
            for child in value.values(): remember(child)
        elif isinstance(value, list):
            for child in value: remember(child)
    remember(out)
    remember(annotations)
    r("search Chinese", "POST", "/api/library/search", {"book_id": bid, "query": "山月"})
    exported = r("export", "POST", "/api/library/export", {"book_id": bid})
    assert exported.get("ok") is True, exported
    assert re.fullmatch(re.escape(bid) + r'-annotations-[0-9a-f]{8}\.md', Path(exported["path"]).name), exported
    b.ids[Path(exported["path"]).name] = "$EXPORT1.md"
    out = r("metadata", "POST", "/api/library/catalog/metadata",
            {"book_id": bid, "title": "新标题😀", "author": "作者乙"})
    assert out.get("ok") is True, out
    group = r("group create", "POST", "/api/library/catalog/groups",
              {"op": "create", "group_id": "", "name": "中文分组"})
    remember_group = group.get("group_id", "")
    assert group.get("ok") is True and remember_group, group
    b.remember_id(remember_group, "$GROUP1")
    out = r("assign group", "POST", "/api/library/catalog/books",
            {"op": "add_groups", "book_ids_json": json.dumps([bid]), "arg": json.dumps([remember_group])})
    assert out.get("ok") is True, out
    out = r("add tags", "POST", "/api/library/catalog/books",
            {"op": "add_tags", "book_ids_json": json.dumps([bid]), "arg": '["中文","tag"]'})
    assert out.get("ok") is True, out
    out = r("catalog prefs", "POST", "/api/library/catalog/prefs",
      {"view_mode": "list", "sort_by": "title", "asc": True, "filter_status": "",
       "filter_format": "all", "filter_group": "", "query": "山月"} | {"filter_status": "all"})
    assert out.get("ok") is True, out
    r("catalog", "GET", "/api/library/catalog")
    for fixture, expected in [("missing.txt", "invalid_path"), ("empty.txt", "empty_file"),
                               ("gbk.txt", "decode_error")]:
        out = r(f"reject {fixture}", "POST", "/api/library/import",
                {"path": (fix / fixture).as_posix(), "author": "", "force": False})
        assert out.get("code") == expected, out
    r("remove", "DELETE", f"/api/library/books/{bid}")
    r("removed list", "GET", "/api/library/books")
    r("restore", "POST", f"/api/library/books/{bid}/restore", {})
    r("restored list", "GET", "/api/library/books")
    b.stop()
    b.start()
    r("restart books", "GET", "/api/library/books")
    r("restart progress", "GET", f"/api/library/progress?book_id={bid}")
    r("restart annotations", "GET", f"/api/library/annotations?book_id={bid}")
    r("restart catalog", "GET", "/api/library/catalog")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rust-command", required=True, type=json.loads)
    parser.add_argument("--vm-command", required=True, type=json.loads)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--generated-main", required=True, type=Path)
    args = parser.parse_args()
    declared = re.findall(r'#\[api\(method\s*=\s*"([A-Z]+)",\s*path\s*=\s*"([^"]+)"\)\]\s*pub fn (\w+)',
                          (ROOT / "src/back/api.at").read_text(encoding="utf-8"))
    generated = args.generated_main.read_text(encoding="utf-8")
    assert len(declared) == 42, f"route contract changed: {len(declared)}"
    for method, path, name in declared:
        assert f'.route("{path}", axum::routing::{method.lower()}(api::{name})' in generated, (method, path, name)
    args.output.mkdir(parents=True, exist_ok=True)
    backends = [Backend("rust", args.rust_command, args.output),
                Backend("vm", args.vm_command, args.output)]
    try:
        for backend in backends:
            backend.start()
            exercise(backend)
            backend.stop()
        results = [{"responses": b.normalize(b.records), "files": b.files()} for b in backends]
        for backend, result in zip(backends, results):
            (args.output / f"{backend.name}-normalized.json").write_text(
                json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
        if results[0] != results[1]:
            diff = "\n".join(difflib.unified_diff(
                json.dumps(results[0], ensure_ascii=False, indent=2).splitlines(),
                json.dumps(results[1], ensure_ascii=False, indent=2).splitlines(),
                fromfile="rust", tofile="vm"))
            (args.output / "difference.diff").write_text(diff, encoding="utf-8")
            raise AssertionError(f"backend mismatch; {args.output / 'difference.diff'}")
        print(f"PASS {len(backends[0].records)} HTTP cases + restart + {len(results[0]['files'])} persisted files")
    finally:
        for backend in backends:
            backend.stop()


if __name__ == "__main__":
    main()
