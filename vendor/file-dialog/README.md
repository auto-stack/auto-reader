# Official FileDialog vendor package

Unmodified AutoUI package from PLAN-082, UI commit 4e025c30528be67775824184922e6744e6d60476.
Source: packages/file-dialog/{file_dialog.at,package.at,pac.at}.
file_dialog.at SHA256: 0b1b2375c684c2a2f0ee7b4a6a0ef7ab21eda7f7dc1c67262cf4be2e82059729.

Reader declares this path dependency in pac.at so native VM loads the official widget and Vue generates its SFC. Native filesystem capability remains in AutoUI runtime; browser imports retain File/byte authorization. Update the three upstream files together; do not fork selection logic here.
