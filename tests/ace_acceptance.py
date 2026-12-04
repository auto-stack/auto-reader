"""ACE acceptance tests for `auto-reader` (`D:/autostack/auto-reader`).

Exercises the real `auto-ui-tool --internal-vm-exec-ace` package lane
(merged in-process backend, zero TCP):
- seeded `AUTO_READER_DATA` cold boot with a real library book + catalog group
  and preferences (`GET /api/books`, `GET /api/library/books`,
  `GET /api/library/catalog`), verifying `st_initialized`, `st_cache_ready`,
  `st_lib_total`, `st_visible_n`, and `st_view_mode`
- negative `AUTO_UI_ENGINE=vm` refusal
"""

from __future__ import annotations

import json
import os
import pathlib
import shutil
import subprocess
import tempfile
import unittest

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
APP_ENTRY = REPO_ROOT / "src" / "front" / "app.at"
DEFAULT_TOOL = pathlib.Path(
    r"D:\autostack\plan-artifacts\plan-064\auto-os\build\debug\auto-ui-tool.exe"
)


def resolve_tool_bin() -> pathlib.Path:
    env_bin = os.environ.get("AUTO_UI_ACE_BIN") or os.environ.get("AUTO_UI_TOOL_BIN")
    if env_bin:
        p = pathlib.Path(env_bin)
        if not p.is_file():
            raise FileNotFoundError(f"AUTO_UI_TOOL_BIN not found: {p}")
        return p
    if DEFAULT_TOOL.is_file():
        return DEFAULT_TOOL
    raise FileNotFoundError(
        f"auto-ui-tool.exe not found at {DEFAULT_TOOL}; set AUTO_UI_TOOL_BIN"
    )


def package_states(ev: dict, instance: int = 0) -> dict:
    sessions = ev.get("sessions") or []
    if not sessions:
        raise AssertionError("evidence missing sessions")
    st = sessions[0].get("package_states") or sessions[0].get("states") or []
    if instance >= len(st):
        raise AssertionError(f"missing states[{instance}] (len={len(st)})")
    return dict(st[instance])


def seed_reader_data(root: pathlib.Path) -> None:
    book_id = "11111111-1111-4111-8111-111111111111"
    group_id = "22222222-2222-4222-8222-222222222222"
    book_dir = root / "books" / "sha256-test"
    book_dir.mkdir(parents=True, exist_ok=True)
    book_file = book_dir / "original.txt"
    book_file.write_text("Chapter 1\nHello AutoReader ACE\n", encoding="utf-8")

    library = {
        "version": 1,
        "books": [
            {
                "book_id": book_id,
                "source_hash": "sha256:test",
                "title": "ACE Sample Book",
                "author": "Test Author",
                "format": "txt",
                "original_path": str(book_file),
                "managed_path": book_file.as_posix(),
                "size": book_file.stat().st_size,
                "chapter_count": 1,
                "import_version": 1,
                "created_at": 1700000000,
            }
        ],
    }
    catalog = {
        "version": 1,
        "groups": [
            {
                "group_id": group_id,
                "name": "ACE Group",
                "created_at": 1700000100,
            }
        ],
        "books": [
            {
                "book_id": book_id,
                "cover": "",
                "cover_source": "",
                "title_override": "",
                "author_override": "",
                "tags": ["ace"],
                "group_ids": [group_id],
                "status": "reading",
                "last_opened_at": 0,
                "added_order": 1,
            }
        ],
        "prefs": {
            "view_mode": "list",
            "sort_by": "title",
            "sort_asc": True,
            "filter_status": "all",
            "filter_format": "all",
            "filter_group": "",
            "query": "",
        },
    }
    (root / "library.json").write_text(
        json.dumps(library, separators=(",", ":")), encoding="utf-8"
    )
    (root / "library-catalog.json").write_text(
        json.dumps(catalog, separators=(",", ":")), encoding="utf-8"
    )


def run_ace_reader(
    *,
    hold_ms: int = 8000,
    min_frames: int = 1,
    tick_ms: int = 100,
    instances: int = 1,
    engine: str = "ace",
    expect_ok: bool = True,
) -> tuple[subprocess.CompletedProcess[str], dict | None]:
    tool = resolve_tool_bin()
    tmp_dir = pathlib.Path(tempfile.mkdtemp(prefix="auto-reader-ace-"))
    data_dir = tmp_dir / "data"
    seed_reader_data(data_dir)
    ev_path = tmp_dir / "evidence.json"
    try:
        env = os.environ.copy()
        env["AUTO_UI_ENGINE"] = engine
        env["AUTO_UI_EVIDENCE_PATH"] = str(ev_path)
        env["AUTO_UI_HOLD_MS"] = str(hold_ms)
        env["AUTO_UI_MIN_FRAMES"] = str(min_frames)
        env["AUTO_UI_TICK_INTERVAL_MS"] = str(tick_ms)
        env["AUTO_UI_INSTANCES"] = str(instances)
        env["AUTO_READER_DATA"] = str(data_dir)
        env.pop("AUTO_UI_SCRIPT", None)

        res = subprocess.run(
            [str(tool), "--internal-vm-exec-ace", str(APP_ENTRY)],
            cwd=str(REPO_ROOT),
            env=env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=120,
        )
        if expect_ok and res.returncode != 0:
            raise AssertionError(
                f"auto-ui-tool failed (rc={res.returncode})\n"
                f"STDOUT:\n{res.stdout}\nSTDERR:\n{res.stderr}"
            )
        ev = (
            json.loads(ev_path.read_text(encoding="utf-8"))
            if ev_path.is_file()
            else None
        )
        return res, ev
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)


class AutoReaderAceAcceptanceTests(unittest.TestCase):
    def test_01_seeded_library_boot_and_catalog_cache(self) -> None:
        res, ev = run_ace_reader(hold_ms=8000, min_frames=1, tick_ms=100)
        self.assertIsNotNone(ev)
        combined = f"{res.stdout}\n{res.stderr}"
        self.assertNotIn("VM_SESSION_FATAL", combined)
        self.assertIn("GET /api/books", combined)
        self.assertIn("GET /api/library/books", combined)
        self.assertIn("GET /api/library/catalog", combined)
        frames = ev.get("frames") or []
        self.assertGreaterEqual(len(frames), 1)
        states = dict(frames[-1].get("states") or [])
        self.assertEqual(states.get("st_initialized"), "true")
        self.assertEqual(states.get("st_preferences_loaded"), "true")
        self.assertEqual(states.get("st_cache_ready"), "true")
        self.assertEqual(states.get("st_lib_total"), "1")
        self.assertEqual(states.get("st_visible_n"), "1")
        self.assertEqual(states.get("st_catalog_err"), "")
        self.assertEqual(states.get("st_view_mode"), "list")
        self.assertIn("ACE Sample Book", states.get("st_cached_rows", ""))

    def test_02_negative_vm_engine_refusal(self) -> None:
        res, _ = run_ace_reader(
            hold_ms=2000,
            min_frames=1,
            engine="vm",
            expect_ok=False,
        )
        self.assertNotEqual(res.returncode, 0)


if __name__ == "__main__":
    unittest.main()
