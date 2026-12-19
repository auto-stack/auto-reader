//! Reader's binding to the same AutoDown chapter model used by both UIs.
//! Do not infer cards from headings, blank lines or the Markdown mirror.
use autodown_core::{book_reading::parseBookChapter, markdown_parser::plainInlineText};
use serde_json::{json, Value};
use std::path::Path;

pub fn ad_confined(root: impl AsRef<str>, path: impl AsRef<str>) -> bool {
    let (root, path) = (root.as_ref(), path.as_ref());
    let base = if root.is_empty() { "." } else { root };
    let (Ok(base), Ok(file)) = (
        Path::new(base).canonicalize(),
        Path::new(path).canonicalize(),
    ) else {
        return false;
    };
    file.starts_with(base) && file.is_file()
}

pub fn ad_index(
    source: impl AsRef<str>,
    chapter: impl AsRef<str>,
    profile: impl AsRef<str>,
) -> String {
    let (source, chapter, profile) = (source.as_ref(), chapter.as_ref(), profile.as_ref());
    if profile == "markdown" {
        return json!({
            "body": source, "first": chapter, "cards": [],
            "targets": [{"id":chapter,"paragraph":chapter,"row":0,"text":source}]
        })
        .to_string();
    }
    let Ok(doc) = std::panic::catch_unwind(|| parseBookChapter(source, chapter, true)) else {
        return "!无法解析 AutoDown 章节".into();
    };
    if let Some(d) = doc.diagnostics.first() {
        return format!("!{} · 第 {} 行 · {}", d.code, d.line, d.targetId);
    }
    let Some(first) = doc
        .targets
        .iter()
        .find(|t| t.kind == "paragraph")
        .or_else(|| doc.targets.first())
    else {
        return "!本章没有可定位的段落".into();
    };

    // Import and first read must accept exactly the same chapters. Admission
    // skips JSON materialization only, including for cards after the first.
    let validating = profile == "validate";

    // AutoDown offsets are UTF-16 on both targets. Decode each target once,
    // preserving supplementary characters without rescanning a long chapter.
    let units: Vec<u16> = doc.markdown.encode_utf16().collect();
    let mut targets = Vec::with_capacity(doc.targets.len());
    for t in &doc.targets {
        let Some(slice) = units.get(t.start as usize..t.end as usize) else {
            return "!正文锚点范围无效".into();
        };
        let Ok(text) = String::from_utf16(slice) else {
            return "!正文锚点截断字符".into();
        };
        if validating {
            continue;
        }
        let row = doc.blocks.partition_point(|b| b.end <= t.start);
        let pid = if t.paragraphId.is_empty() {
            &t.id
        } else {
            &t.paragraphId
        };
        targets.push(json!({
            "id": t.id, "paragraph": pid, "row": row,
            "start":t.start,"end":t.end, "text":text
        }));
    }
    let mut cards: Vec<Value> = Vec::with_capacity(doc.cards.len());
    for card in &doc.cards {
        let lo = doc.blocks.partition_point(|b| b.end <= card.start);
        let hi = doc.blocks.partition_point(|b| b.start < card.end);
        let Some(blocks) = doc.blocks.get(lo..hi) else {
            return "!学习卡范围无效".into();
        };
        let mut first_id = card.firstId.as_str();
        let mut last_id = card.lastId.as_str();
        if first_id.is_empty() {
            let mut anchors = blocks.iter().filter(|b| !b.id.is_empty());
            let Some(head) = anchors.next() else {
                return format!("!学习卡 {} 缺少正文锚点", card.id);
            };
            first_id = &head.id;
            last_id = anchors
                .next_back()
                .map(|b| b.id.as_str())
                .unwrap_or(first_id);
        }
        if validating {
            continue;
        }
        cards.push(json!({
            "id":card.id, "title":card.title, "first":first_id, "last":last_id,
            "lo":lo, "hi":hi.saturating_sub(1), "start":card.start, "end":card.end
        }));
    }
    if validating {
        return String::new();
    }
    json!({"body": doc.markdown,"first":first.id,"cards":cards,"targets":targets}).to_string()
}

// Preserve the immediate context inside reader-locator's 512-byte wire
// limit, without cutting into a UTF-8 sequence or a supplementary character.
pub fn ad_context(text: impl AsRef<str>, before: bool) -> String {
    let text = text.as_ref();
    if before {
        let end: Vec<char> = text.chars().rev().take(64).collect();
        end.into_iter().rev().collect()
    } else {
        text.chars().take(64).collect()
    }
}

// Only the selected paragraph needs the renderer's exact inline projection.
pub fn ad_plain(markdown: impl AsRef<str>) -> String {
    plainInlineText(markdown.as_ref())
}
