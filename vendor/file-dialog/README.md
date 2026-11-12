# Official FileDialog vendor package

Unmodified AutoUI package from PLAN-082, UI package commit a1bb69178b864a0b24afdbfa320977ee20b47545.
Source: packages/file-dialog/{file_dialog.at,package.at,pac.at}.
file_dialog.at SHA256: 26bd598e3242ecd0aedbe7aba535d50395b8a5f9f91704a541dc47b1cad05276.
Minimum tested native host commit: dad0514fcba24452d6f19217b12e29189698f772 (AutoUI).

Reader declares this path dependency in pac.at so native VM loads the official widget and Vue generates its SFC. Native filesystem capability remains in AutoUI runtime; browser imports retain File/byte authorization. Update the three upstream files together; do not fork selection logic here.

## Reader-009 delivery handoff

The Reader-009 owner must advance its AutoUI runtime/tool to the exact host pin above before using the native consumer. Its older sibling checkout/tool is not upgraded by this change. Build `cargo build -p auto-ui-tools --bin auto-ui-tool --locked` in that pinned UI cohort; point `AUTO_UI_TOOL_BIN` to the resulting tool. Set all five source roots (`AUTO_UI_ROOT`, `AUTO_LANG_ROOT`, `AUTO_WEB_ROOT`, `AUTO_DOWN_ROOT`, `AUTO_MAN_ROOT`) explicitly when invoking the CLI, then generate/build or run Reader. A copied tool alone does not pin source discovery.

The verified cohort uses auto-lang f9fb3854beb3886338156cfa61d16f7f84893cc9, auto-web 8b1742a0f84c24173768265cb999a648039d1e2b, auto-down 58ea33f699efa5cb1194473a2d45dcec51006842, and auto-man source 54fe4070bdbd06015ea4521074479ae2e2f8b14f. The exercised Windows CLI binary is separately identified by SHA256 e762cec894a52f94ebb16da3499b7889ed8861ff8df4633418c31034d1022385; it is not claimed to equal that auto-man source revision.

PLAN-082 hands this scoped consumer and library-workspace Spec delta to the existing Reader-009 branch. Its full regression is still red outside the eight picker leaves; this package does not declare Reader-009 delivered.

The recorded package hash uses the canonical LF bytes, matching the Git blob; CRLF checkout conversion does not change the package implementation.
