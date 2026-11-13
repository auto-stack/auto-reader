# Official FileDialog vendor package

Unmodified AutoUI package, including the 2026-11-13 UI polish.
UI package commit: 3219e7bcc6fe10029cfb4a14d92db21f5d9de869.
Source: packages/file-dialog/{file_dialog.at,package.at,pac.at}.
file_dialog.at SHA256: 642511953247ed6b2a0400377492d99c349ce228fba40cc3eb6d2ff92adc0556.
Minimum tested native host commit for this UI: 3219e7bcc6fe10029cfb4a14d92db21f5d9de869 (AutoUI).
The updated runtime supplies content sizing, readable file sizes and square
checkbox cells with preserved semantic names; copying the widget alone is insufficient.

Reader declares this path dependency in pac.at so native VM loads the official widget and Vue generates its SFC. Native filesystem capability remains in AutoUI runtime; browser imports retain File/byte authorization. Update the three upstream files together; do not fork selection logic here.

## Reader-009 delivery handoff

The Reader-009 owner must advance its AutoUI runtime/tool to the exact host pin above before using the native consumer. Its older sibling checkout/tool is not upgraded by this change. Build `cargo build -p auto-ui-tools --bin auto-ui-tool --locked` in that pinned UI cohort; point `AUTO_UI_TOOL_BIN` to the resulting tool. Set all five source roots (`AUTO_UI_ROOT`, `AUTO_LANG_ROOT`, `AUTO_WEB_ROOT`, `AUTO_DOWN_ROOT`, `AUTO_MAN_ROOT`) explicitly when invoking the CLI, then generate/build or run Reader. A copied tool alone does not pin source discovery.

The 2026-11-13 verified source-discovery cohort uses auto-lang 598fa1847878661e5636cbbd34769859a66d8017, auto-web 8b1742a0f84c24173768265cb999a648039d1e2b, auto-down 58ea33f699efa5cb1194473a2d45dcec51006842, and auto-man source 54fe4070bdbd06015ea4521074479ae2e2f8b14f. The exercised Windows CLI binary is separately identified by SHA256 e762cec894a52f94ebb16da3499b7889ed8861ff8df4633418c31034d1022385; it is not claimed to equal that auto-man source revision.
The rebuilt AutoUI tool SHA256 is ac2405b5489a4c714549d3949422c391974e9d5dd597da576987ca3910f26b97.

All eight existing unattended native picker leaves passed with this package
and tool. Mixed TXT/MD/EPUB import completed in 7.27 seconds against the
unchanged 240-second budget. Managed source/cover bytes, duplicate and bad
input handling, cancellation and visible PNG/JPEG/WebP decoding were verified.
See `docs/reviews/file-dialog-ui-sync-2026-11-13/README.md` for the receipt.
Visual inspection still observed partial missing label/filename glyphs in
native Reader screenshots, including after waiting and repainting. Functional
8/8 is not a full visual-rendering pass; the receipt preserves this open finding.

Original PLAN-082 history: package a1bb69178b864a0b24afdbfa320977ee20b47545,
native host dad0514fcba24452d6f19217b12e29189698f772. The original language
source-discovery pin was f9fb3854beb3886338156cfa61d16f7f84893cc9.

PLAN-082 hands this scoped consumer and library-workspace Spec delta to the existing Reader-009 branch. Its full regression is still red outside the eight picker leaves; this package does not declare Reader-009 delivered.

The recorded package hash uses the canonical LF bytes, matching the Git blob; CRLF checkout conversion does not change the package implementation.
