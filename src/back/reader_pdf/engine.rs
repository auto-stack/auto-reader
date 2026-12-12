//! Reader PDF engine boundary. File names, book and source are supplied by
//! the Reader catalog, never decoded from a locator or request path.
use hayro_interpret::{
    font::Glyph,
    hayro_cmap::BfString,
    hayro_syntax::{page::Rotation, LoadPdfError, Pdf},
    interpret_page, BlendMode, ClipPath, Context, Device, GlyphDrawMode, Image, InterpreterCache,
    InterpreterSettings, Paint, PathDrawMode, SoftMask, TransformExt,
};
use kurbo::{Affine, BezPath, Point, Rect};
use serde::{Deserialize, Serialize};
use sha2::{Digest, Sha256};
use std::{fs::File, io::Read};
// Probe bounds, not the eventual product limits.
pub const MAX_BYTES: u64 = 1024 * 1024;
const MAX_TEXT: usize = 64 * 1024;
const VERSION: &str = "hayro-0.7.0/t00.1";

#[derive(Deserialize, Serialize, PartialEq, Debug)]
#[serde(deny_unknown_fields)]
struct Selection {
    version: String,
    book_id: String,
    source_hash: String,
    page_index: usize,
    rotation: u16,
    // Half-open UTF-8 offsets in the concatenated PDF glyph stream.
    start: usize,
    end: usize,
    quote: String,
    prefix: String,
    suffix: String,
    occurrence: usize,
}

#[derive(Deserialize, Serialize, PartialEq, Debug)]
#[serde(deny_unknown_fields)]
struct Geometry {
    // First and last glyph baselines, in millionths of the rotated page.
    first: [u32; 2],
    last: [u32; 2],
}

#[derive(Default)]
struct Glyphs {
    text: String,
    origins: Vec<Point>,
    error: Option<&'static str>,
}

impl Device<'_> for Glyphs {
    fn set_soft_mask(&mut self, _: Option<SoftMask<'_>>) {}
    fn set_blend_mode(&mut self, _: BlendMode) {}
    fn draw_path(&mut self, _: &BezPath, _: Affine, _: &Paint<'_>, _: &PathDrawMode) {}
    fn push_clip_path(&mut self, _: &ClipPath) {}
    fn push_transparency_group(&mut self, _: f32, _: Option<SoftMask<'_>>, _: BlendMode) {}
    fn pop_clip_path(&mut self) {}
    fn pop_transparency_group(&mut self) {}
    fn draw_image(&mut self, _: Image<'_, '_>, _: Affine) {}

    fn draw_glyph(
        &mut self,
        glyph: &Glyph<'_>,
        transform: Affine,
        glyph_transform: Affine,
        _: &Paint<'_>,
        mode: &GlyphDrawMode,
    ) {
        if self.error.is_some() {
            return;
        }
        // Do not quietly concatenate across an unrepresentable glyph.
        let Some(value) = glyph.as_unicode() else {
            self.error = Some("unmapped_glyph");
            return;
        };
        let text = match value {
            BfString::Char(ch) => ch.to_string(),
            BfString::String(text) => text,
        };
        if text.chars().count() != 1 || !matches!(mode, GlyphDrawMode::Fill) {
            self.error = Some("unsupported_glyph");
            return;
        }
        if self.text.len() + text.len() > MAX_TEXT {
            self.error = Some("text_limit");
            return;
        }
        let origin = transform * glyph_transform * Point::ORIGIN;
        self.origins.extend(std::iter::repeat_n(origin, text.len()));
        self.text.push_str(&text);
    }
}

fn derive(
    bytes: Vec<u8>,
    book: &str,
    source: &str,
    a: &Selection,
) -> Result<Geometry, &'static str> {
    if a.version != VERSION {
        return Err("locator_version");
    }
    if book.is_empty() || a.book_id != book {
        return Err("wrong_book");
    }
    if a.source_hash != source || source != format!("sha256:{:x}", Sha256::digest(&bytes)) {
        return Err("wrong_source");
    }
    if bytes.len() > MAX_BYTES as usize {
        return Err("file_limit");
    }
    let pdf = load(bytes)?;
    let page = pdf.pages().get(a.page_index).ok_or("wrong_page")?;
    check_range(&pdf, page, a)
}

fn load(bytes: Vec<u8>) -> Result<Pdf, &'static str> {
    if bytes.len() > MAX_BYTES as usize {
        return Err("file_limit");
    }
    if !bytes.starts_with(b"%PDF-") {
        return Err("invalid_pdf");
    }
    let pdf = Pdf::new(bytes).map_err(|err| match err {
        LoadPdfError::Decryption(_) => "encrypted",
        LoadPdfError::Invalid => "invalid_pdf",
    })?;
    if pdf.pages().len() > 5 {
        return Err("page_limit");
    }
    if pdf.pages().is_empty() {
        return Err("invalid_pdf");
    }
    for page in pdf.pages().iter() {
        let (w, h) = page.render_dimensions();
        if !(0.0 < w && w <= 4096.0 && 0.0 < h && h <= 4096.0) {
            return Err("page_size");
        }
    }
    Ok(pdf)
}

fn check_range(
    pdf: &Pdf,
    page: &hayro_interpret::hayro_syntax::page::Page<'_>,
    a: &Selection,
) -> Result<Geometry, &'static str> {
    let rotation = match page.rotation() {
        Rotation::None => 0,
        Rotation::Horizontal => 90,
        Rotation::Flipped => 180,
        Rotation::FlippedHorizontal => 270,
    };
    if rotation != a.rotation {
        return Err("rotation");
    }
    let (w, h) = page.render_dimensions();
    let (w, h) = (f64::from(w), f64::from(h));
    let cache = InterpreterCache::new();
    let mut interpreter = Context::new(
        page.initial_transform(true).to_kurbo(),
        Rect::new(0.0, 0.0, w, h),
        &cache,
        pdf.xref(),
        InterpreterSettings::default(),
    );
    let mut glyphs = Glyphs::default();
    interpret_page(page, &mut interpreter, &mut glyphs);
    if let Some(error) = glyphs.error {
        return Err(error);
    }
    let text = &glyphs.text;
    if text.is_empty() {
        return Err("no_text");
    }
    if a.quote.trim().is_empty()
        || a.quote.len() > 256
        || text.get(a.start..a.end) != Some(a.quote.as_str())
    {
        return Err("quote_range");
    }
    let before = &text[..a.start];
    let after = &text[a.end..];
    let context_start = before.char_indices().rev().nth(11).map_or(0, |(i, _)| i);
    if before[context_start..] != a.prefix || after.chars().take(12).ne(a.suffix.chars()) {
        return Err("context");
    }
    // Count overlapping matches too.
    let ordinal = before
        .char_indices()
        .filter(|(i, _)| text[*i..].starts_with(&a.quote))
        .count()
        + 1;
    if a.occurrence != ordinal {
        return Err("occurrence");
    }
    let position = |p: Point| {
        if !(0.0..=w).contains(&p.x) || !(0.0..=h).contains(&p.y) {
            return Err("outside_page");
        }
        Ok([
            (p.x / w * 1e6).round() as u32,
            (p.y / h * 1e6).round() as u32,
        ])
    };
    Ok(Geometry {
        first: position(glyphs.origins[a.start])?,
        last: position(glyphs.origins[a.end - 1])?,
    })
}

#[derive(Deserialize, Serialize, Debug)]
#[serde(deny_unknown_fields)]
struct Locator {
    selection: Selection,
    geometry: Geometry,
}

pub fn read_original(path: &std::path::Path) -> Result<Vec<u8>, &'static str> {
    let mut bytes = Vec::new();
    File::open(path)
        .and_then(|file| file.take(MAX_BYTES + 1).read_to_end(&mut bytes))
        .map_err(|_| "read_pdf")?;
    if bytes.len() > MAX_BYTES as usize {
        return Err("file_limit");
    }
    Ok(bytes)
}

pub fn resolve(
    bytes: Vec<u8>,
    book: &str,
    hash: &str,
    input: &[u8],
) -> Result<String, &'static str> {
    if input.len() > 1024 {
        return Err("locator_limit");
    }
    let selection: Selection = serde_json::from_slice(input).map_err(|_| "invalid_selection")?;
    let geometry = derive(bytes, book, hash, &selection)?;
    let value = serde_json::to_string(&Locator {
        selection,
        geometry,
    })
    .map_err(|_| "serialize")?;
    if value.len() > 1024 {
        return Err("locator_limit");
    }
    Ok(value)
}

pub fn verify(bytes: Vec<u8>, book: &str, hash: &str, input: &[u8]) -> Result<(), &'static str> {
    if input.len() > 1024 {
        return Err("locator_limit");
    }
    let locator: Locator = serde_json::from_slice(input).map_err(|_| "invalid_locator")?;
    if derive(bytes, book, hash, &locator.selection)? != locator.geometry {
        return Err("geometry");
    }
    Ok(())
}

// The typed envelope is specific to Reader. Notes stores it opaquely.
#[derive(Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
struct TextAnchor {
    kind: String,
    version: u8,
    range: Locator,
}

fn inspect(
    path: &str,
    book: &str,
    hash: &str,
    op: &str,
    input: &str,
) -> Result<serde_json::Value, &'static str> {
    let bytes = read_original(path.as_ref())?;
    if op == "inspect" {
        let source_hash = format!("sha256:{:x}", Sha256::digest(&bytes));
        let pdf = load(bytes)?;
        return Ok(
            serde_json::json!({"ok":true,"pages":pdf.pages().len(),"source_hash":source_hash}),
        );
    }
    if input.len() > 1024 {
        return Err("locator_limit");
    }
    let anchor = match op {
        "resolve" => {
            let raw = resolve(bytes, book, hash, input.as_bytes())?;
            TextAnchor {
                kind: "pdf_text".into(),
                version: 1,
                range: serde_json::from_str(&raw).map_err(|_| "serialize")?,
            }
        }
        "verify" => {
            let anchor: TextAnchor = serde_json::from_str(input).map_err(|_| "invalid_locator")?;
            if anchor.version != 1 || anchor.kind != "pdf_text" {
                return Err("locator_version");
            }
            let raw = serde_json::to_vec(&anchor.range).map_err(|_| "serialize")?;
            verify(bytes, book, hash, &raw)?;
            anchor
        }
        _ => return Err("mode"),
    };
    let value = serde_json::to_string(&anchor).map_err(|_| "serialize")?;
    if value.len() > 1024 {
        return Err("locator_limit");
    }
    Ok(
        serde_json::json!({"ok":true,"value":value,"quote":anchor.range.selection.quote,"chapter":anchor.range.selection.page_index+1}),
    )
}

pub fn pdf_engine(path: &str, book: &str, source: &str, op: &str, input: &str) -> String {
    match std::panic::catch_unwind(|| inspect(path, book, source, op, input))
        .unwrap_or(Err("invalid_pdf"))
    {
        Ok(result) => result.to_string(),
        Err(code) => serde_json::json!({"ok":false,"error":code}).to_string(),
    }
}
