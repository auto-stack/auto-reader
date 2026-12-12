//! READER-012 T-00 only. Input is a trusted fixture path plus a proposed
//! single-page text range on stdin. No catalog writes or network access.
use hayro_interpret::{
    BlendMode, ClipPath, Context, Device, GlyphDrawMode, Image, InterpreterCache,
    InterpreterSettings, Paint, PathDrawMode, SoftMask, TransformExt,
    font::Glyph,
    hayro_cmap::BfString,
    hayro_syntax::{LoadPdfError, Pdf, page::Rotation},
    interpret_page,
};
use kurbo::{Affine, BezPath, Point, Rect};
use serde::{Deserialize, Serialize};
use sha2::{Digest, Sha256};
use std::{
    env,
    fs::File,
    io::{self, Read},
    process::ExitCode,
};

// Probe bounds, not the eventual product limits.
const MAX_BYTES: u64 = 1024 * 1024;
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
    let page = pdf.pages().get(a.page_index).ok_or("wrong_page")?;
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
    if !(0.0 < w && w <= 4096.0 && 0.0 < h && h <= 4096.0) {
        return Err("page_size");
    }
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

fn run() -> Result<(), &'static str> {
    let mut args = env::args_os().skip(1);
    let mode = args.next().ok_or("mode")?;
    let file = args.next().ok_or("fixture_path")?;
    let book = args.next().ok_or("book")?;
    let hash = args.next().ok_or("source")?;
    let mut bytes = Vec::new();
    File::open(file)
        .and_then(|f| f.take(MAX_BYTES + 1).read_to_end(&mut bytes))
        .map_err(|_| "read_pdf")?;
    let mut proposal = Vec::new();
    io::stdin()
        .take(1025)
        .read_to_end(&mut proposal)
        .map_err(|_| "read_locator")?;
    if proposal.len() > 1024 {
        return Err("locator_limit");
    }
    let book = book.to_str().ok_or("book")?;
    let hash = hash.to_str().ok_or("source")?;
    if mode == "resolve" {
        // Capture accepts text only. Geometry can only come from the original.
        let selection: Selection =
            serde_json::from_slice(&proposal).map_err(|_| "invalid_selection")?;
        let geometry = derive(bytes, book, hash, &selection)?;
        let value = serde_json::to_string(&Locator {
            selection,
            geometry,
        })
        .map_err(|_| "serialize")?;
        if value.len() > 1024 {
            return Err("locator_limit");
        }
        println!("{value}");
    } else if mode == "verify" {
        let locator: Locator = serde_json::from_slice(&proposal).map_err(|_| "invalid_locator")?;
        if derive(bytes, book, hash, &locator.selection)? != locator.geometry {
            return Err("geometry");
        }
        println!("verified");
    } else {
        return Err("mode");
    }
    Ok(())
}

fn main() -> ExitCode {
    match run() {
        Ok(()) => ExitCode::SUCCESS,
        Err(error) => {
            eprintln!("{error}");
            ExitCode::FAILURE
        }
    }
}
