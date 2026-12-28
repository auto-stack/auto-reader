#!/usr/bin/env python3
"""ACS-15 Pilot Group 1 consumer verification for `auto-reader` (`notesfp` -> `notes-brick`).

Verifies:
  NR-01: `pac.at` declares `dep notes-brick`, `reading_page.at` imports
         `notes-brick.note_editor: NoteEditor` & `notes-brick.note_host: note_state_next, note_draft_key`,
         zero `.brick/1` wire leaks, and `notes.fpack/1` + `/api/fp/` preserved.
  NR-02: `auto-ui-tool gen-vue` succeeds cleanly on `auto-reader` against
         sibling `../auto-notes/src/front/components` (`notes-brick`), generating
         `reading_page.vue` importing `NoteEditor.vue` and inlining `note_state_next`
         + `note_draft_key` (with `"fpdraft|"` preserved).
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def find_auto_ui_tool() -> Path:
    env_bin = os.environ.get("AUTO_UI_TOOL")
    if env_bin:
        p = Path(env_bin)
        if p.is_file():
            return p
        raise FileNotFoundError(f"AUTO_UI_TOOL not found: {p}")
    for candidate in (
        ROOT.parent / "auto-ui" / "target" / "debug" / "auto-ui-tool",
        Path("/home/zpm/autostack/auto-ui/target/debug/auto-ui-tool"),
        Path("/home/zpm/autostack/auto-ui/target/release/auto-ui-tool"),
    ):
        if candidate.is_file():
            return candidate
    found = shutil.which("auto-ui-tool")
    if found:
        return Path(found)
    raise FileNotFoundError("auto-ui-tool not found; set AUTO_UI_TOOL")


def check_nr01_sources_and_wire_compat() -> None:
    pac = (ROOT / "pac.at").read_text(encoding="utf-8")
    rp = (ROOT / "src" / "front" / "pages" / "reading_page.at").read_text(encoding="utf-8")
    api = (ROOT / "src" / "back" / "api.at").read_text(encoding="utf-8")

    assert "dep notes-brick {" in pac, "pac.at must declare dep notes-brick"
    assert "dep notesfp {" not in pac, "pac.at must not declare legacy dep notesfp"
    assert 'daemon: "015-notes"' in pac, "daemon: 015-notes must remain intact"
    assert "use notes-brick.note_editor: NoteEditor" in rp
    assert "use notes-brick.note_host: note_state_next, note_draft_key" in rp
    assert "use notesfp." not in rp
    assert "FpNoteEditor" not in rp
    assert "NoteEditor (" in rp
    assert "/api/fp/" in rp and "/api/fp/" in api, "/api/fp/ routes must remain preserved"
    assert "notes.fpack/1" in api, "notes.fpack/1 wire protocol must remain preserved"

    bad_hits = []
    for p in [ROOT / "pac.at", *ROOT.joinpath("src").rglob("*.at")]:
        txt = p.read_text(encoding="utf-8")
        for m in re.finditer(r"[a-zA-Z0-9_.-]+\.brick/1\b", txt):
            bad_hits.append(f"{p.relative_to(ROOT)}:{m.group(0)}")
    assert not bad_hits, f"forbidden .brick/1 wire protocol found: {bad_hits}"
    print("PASS NR-01 auto-reader sources migrated to notes-brick with wire protocol compat")


def check_nr02_gen_vue(tool: Path) -> None:
    proc = subprocess.run([str(tool), "gen-vue", str(ROOT)], capture_output=True, text=True, timeout=360)
    if proc.returncode != 0:
        raise AssertionError(f"gen-vue failed on auto-reader (rc={proc.returncode}):\n{proc.stderr[-1200:]}")
    base = ROOT / "gen" / "front" / "vue" / "src"
    rp_vue = (base / "pages" / "reading_page.vue").read_text(encoding="utf-8")
    ne_vue = (base / "components" / "NoteEditor.vue").read_text(encoding="utf-8")

    assert "import NoteEditor from '@/components/NoteEditor.vue'" in rp_vue
    assert "<NoteEditor " in rp_vue
    assert "import FpNoteEditor" not in rp_vue
    assert "function note_state_next(" in rp_vue
    assert "function note_draft_key(" in rp_vue
    assert "'fpdraft|'" in rp_vue or '"fpdraft|"' in rp_vue
    assert "function note_preview_text(" in ne_vue
    print("PASS NR-02 auto-reader gen-vue cleanly wires NoteEditor + note_state_next + note_draft_key")


def main() -> int:
    tool = find_auto_ui_tool()
    check_nr01_sources_and_wire_compat()
    check_nr02_gen_vue(tool)
    print("ALL PASS: verify_notes_brick_consumer (NR-01..NR-02)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
