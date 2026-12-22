//! Reader PDF engine boundary. File names, book and source are supplied by
//! the Reader catalog, never decoded from a locator or request path.
use hayro_interpret::{
    BlendMode, ClipPath, Context, Device, GlyphDrawMode, Image, InterpreterCache,
    InterpreterSettings, Paint, PathDrawMode, SoftMask, TransformExt,
    font::Glyph,
    hayro_cmap::BfString,
    hayro_syntax::{
        LoadPdfError, Pdf,
        object::{Array, MaybeRef, Name, Object, Stream},
        page::Rotation,
    },
    interpret_page,
};
use kurbo::{Affine, BezPath, Point, Rect};
use serde::{Deserialize, Serialize};
use sha2::{Digest, Sha256};
use std::{
    collections::HashMap,
    fs::File,
    io::Read,
    sync::{Arc, LazyLock, Mutex},
    time::{Duration, Instant},
};

pub const MAX_BYTES: u64 = 64 * 1024 * 1024;
const MAX_PAGES: usize = 2048;
const MAX_PAGE_STREAM: usize = 8 * 1024 * 1024;
const MAX_STREAM_TOTAL: usize = 128 * 1024 * 1024;
const MAX_TEXT: usize = 64 * 1024;
const VERSION: &str = "hayro-0.7.0/t00.1";

// A closed window cannot always deliver pagehide (WebView2 process kill).
// Keep only the caller's opaque metadata, never a file, worker or PDF bytes.
// The store disappears on service exit; an orphan cannot survive a restart.
type Leases = HashMap<String, (Instant, String)>;
static LEASES: LazyLock<Mutex<Leases>> = LazyLock::new(Default::default);
// A full set of document sessions must still be able to save bookmarks.
// The per-book critical sections have an independent, equally bounded pool.
static STATE_LOCKS: LazyLock<Mutex<Leases>> = LazyLock::new(Default::default);
pub fn pdf_lease(sid: impl AsRef<str>, op: &str, record: impl AsRef<str>) -> String {
    // The sidecar ABI passes local strings by value and parameters by borrow.
    let (sid, record) = (sid.as_ref(), record.as_ref());
    let pool = if sid.starts_with("state-") {
        &STATE_LOCKS
    } else {
        &LEASES
    };
    let Ok(mut leases) = pool.lock() else {
        return String::new();
    };
    let now = Instant::now();
    leases.retain(|_, (last, _)| now.duration_since(*last) < Duration::from_secs(180));
    match op {
        "open" if leases.len() < 32 && !leases.contains_key(sid) && !record.is_empty() => {
            leases.insert(sid.to_owned(), (now, record.to_owned()));
            record.to_string()
        }
        "get" => leases
            .get_mut(sid)
            .map(|(last, data)| {
                *last = now;
                data.clone()
            })
            .unwrap_or_default(),
        "close" => leases.remove(sid).map(|(_, data)| data).unwrap_or_default(),
        _ => String::new(),
    }
}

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

fn derive_doc(pdf: &Pdf, source: &str, book: &str, a: &Selection) -> Result<Geometry, &'static str> {
    if a.version != VERSION {
        return Err("locator_version");
    }
    if book.is_empty() || a.book_id != book {
        return Err("wrong_book");
    }
    if source.is_empty() || a.source_hash != source {
        return Err("wrong_source");
    }
    let page = pdf.pages().get(a.page_index).ok_or("wrong_page")?;
    check_range(pdf, page, a)
}

fn load(bytes: Vec<u8>) -> Result<Pdf, &'static str> {
    if bytes.len() > MAX_BYTES as usize {
        return Err("file_limit");
    }
    // The syntax library can repair incomplete xrefs. Reader only registers a
    // complete publication, so a truncation must fail before that fallback.
    if !bytes.starts_with(b"%PDF-") || !bytes.trim_ascii_end().ends_with(b"%%EOF") {
        return Err("invalid_pdf");
    }
    // Even owner-protected documents may decrypt with an empty user password.
    // Reject an encryption dictionary before accepting such a document.
    if bytes.windows(9).any(|s| {
        s.starts_with(b"/Encrypt") && (s[8].is_ascii_whitespace() || matches!(s[8], b'<' | b'/'))
    }) {
        return Err("encrypted");
    }
    let pdf = Pdf::new(bytes).map_err(|err| match err {
        LoadPdfError::Decryption(_) => "encrypted",
        LoadPdfError::Invalid => "invalid_pdf",
    })?;
    if pdf.pages().len() > MAX_PAGES {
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

// Visit each indirect object once via the xref. Walk inline dictionaries and
// arrays as well: a catalog OpenAction or a link action need not have an ID.
// Never follow parent references back into the page tree.
fn check_object(item: Object<'_>, depth: usize, budget: &mut usize) -> Result<(), &'static str> {
    if depth > 32 || *budget == 0 {
        return Err("object_limit");
    }
    *budget -= 1;
    let dict = match &item {
        Object::Dict(dict) => dict,
        Object::Stream(stream) => stream.dict(),
        Object::Array(array) => {
            for child in array.raw_iter() {
                if let MaybeRef::NotRef(value) = child {
                    check_object(value, depth + 1, budget)?;
                }
            }
            return Ok(());
        }
        _ => return Ok(()),
    };
    if dict.contains_key(b"JS")
        || dict.contains_key(b"JavaScript")
        || dict.contains_key(b"AA")
        || dict.contains_key(b"EmbeddedFiles")
        || dict.get::<Name>(b"S").is_some_and(|name| {
            matches!(
                name.as_str(),
                "JavaScript"
                    | "Launch"
                    | "SubmitForm"
                    | "ImportData"
                    | "GoToR"
                    | "GoToE"
                    | "Rendition"
            )
        })
    {
        return Err("active_content");
    }
    if dict
        .get::<Name>(b"Subtype")
        .is_some_and(|n| n.as_str() == "Image")
    {
        let w = dict.get::<u32>(b"Width").ok_or("invalid_image")?;
        let h = dict.get::<u32>(b"Height").ok_or("invalid_image")?;
        if w == 0 || h == 0 || u64::from(w) * u64::from(h) > 16_777_216 {
            return Err("image_limit");
        }
    }
    for (_, child) in dict.entries() {
        if let MaybeRef::NotRef(value) = child {
            check_object(value, depth + 1, budget)?;
        }
    }
    Ok(())
}

// Called before the managed copy or the catalog entry is created. The host
// never mounts an annotation layer or executes an action from the document.
fn check_document(pdf: &Pdf) -> Result<(), &'static str> {
    if pdf.len() > 100_000 {
        return Err("object_limit");
    }
    let mut budget = 500_000;
    for item in pdf.objects() {
        check_object(item, 0, &mut budget)?;
    }
    let mut total = 0usize;
    for page in pdf.pages().iter() {
        // An intentional blank page omits Contents. Never silently discard a
        // malformed or missing member of a multi-stream page.
        let mut on_page = 0usize;
        let mut read = |stream: Stream<'_>| {
            let size = stream.decoded().map_err(|_| "invalid_page")?.len();
            total += size;
            on_page += size;
            if on_page > MAX_PAGE_STREAM || total > MAX_STREAM_TOTAL {
                return Err("stream_limit");
            }
            Ok(())
        };
        if let Some(stream) = page.raw().get::<Stream>(b"Contents") {
            read(stream)?;
        } else if let Some(array) = page.raw().get::<Array>(b"Contents") {
            let mut count = 0;
            for stream in array.iter::<Stream>() {
                read(stream)?;
                count += 1;
            }
            if count != array.raw_iter().count() {
                return Err("invalid_page");
            }
        } else if page.raw().contains_key(b"Contents") {
            return Err("invalid_page");
        }
    }
    Ok(())
}

fn degrees(rotation: Rotation) -> u16 {
    match rotation {
        Rotation::None => 0,
        Rotation::Horizontal => 90,
        Rotation::Flipped => 180,
        Rotation::FlippedHorizontal => 270,
    }
}

fn check_range(
    pdf: &Pdf,
    page: &hayro_interpret::hayro_syntax::page::Page<'_>,
    a: &Selection,
) -> Result<Geometry, &'static str> {
    if degrees(page.rotation()) != a.rotation {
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

// Bounded process-local caches keyed by (path, size, mtime). Managed originals
// are immutable per content hash; changed size/mtime forces re-read/re-hash.
struct DocEntry {
    path: String,
    size: u64,
    mtime: Option<std::time::SystemTime>,
    sha: String,
    pdf: Arc<Pdf>,
}
static DOC_CACHE: LazyLock<Mutex<Vec<DocEntry>>> = LazyLock::new(|| Mutex::new(Vec::new()));
static FILE_HASH_CACHE: LazyLock<Mutex<Vec<(String, u64, Option<std::time::SystemTime>, String)>>> =
    LazyLock::new(|| Mutex::new(Vec::new()));

fn open_doc_cached(path: &str) -> Result<(Arc<Pdf>, String), &'static str> {
    let meta = std::fs::metadata(path).map_err(|_| "read_pdf")?;
    if meta.is_dir() || meta.len() > MAX_BYTES {
        return Err("file_limit");
    }
    let size = meta.len();
    let mtime = meta.modified().ok();
    if let Ok(mut cache) = DOC_CACHE.lock() {
        if let Some(pos) = cache.iter().position(|e| e.path == path && e.size == size && e.mtime == mtime) {
            let entry = cache.remove(pos);
            let out = (entry.pdf.clone(), entry.sha.clone());
            cache.push(entry);
            return Ok(out);
        }
    }
    let bytes = read_original(std::path::Path::new(path))?;
    let sha = format!("sha256:{:x}", Sha256::digest(&bytes));
    let pdf = Arc::new(load(bytes)?);
    if let Ok(mut cache) = DOC_CACHE.lock() {
        cache.retain(|e| !(e.path == path && e.size == size));
        cache.push(DocEntry { path: path.to_string(), size, mtime, sha: sha.clone(), pdf: pdf.clone() });
        while cache.len() > 2 {
            cache.remove(0);
        }
    }
    Ok((pdf, sha))
}

pub fn pdf_file_verified(path: impl AsRef<str>, source: impl AsRef<str>) -> bool {
    let path = path.as_ref();
    let source = source.as_ref();
    if source.len() != 71 || !source.starts_with("sha256:") {
        return false;
    }
    let Ok(meta) = std::fs::metadata(path) else { return false };
    if meta.is_dir() || meta.len() > MAX_BYTES {
        return false;
    }
    let size = meta.len();
    let mtime = meta.modified().ok();
    if let Ok(cache) = FILE_HASH_CACHE.lock() {
        for (cp, cs, cm, sh) in cache.iter() {
            if cp == path && *cs == size && *cm == mtime {
                return sh == source;
            }
        }
    }
    let Ok(bytes) = read_original(std::path::Path::new(path)) else { return false };
    let digest = format!("sha256:{:x}", Sha256::digest(&bytes));
    let ok = digest == source;
    if let Ok(mut cache) = FILE_HASH_CACHE.lock() {
        cache.retain(|(cp, cs, _, _)| !(cp == path && *cs == size));
        cache.push((path.to_string(), size, mtime, digest));
        while cache.len() > 64 {
            cache.remove(0);
        }
    }
    ok
}

pub fn pdf_limits_json() -> String {
    format!("{{\"max_bytes\":{},\"max_pages\":{},\"range_chunk\":{}}}", MAX_BYTES, MAX_PAGES, 1024 * 1024)
}

pub fn resolve(
    pdf: &Pdf,
    book: &str,
    hash: &str,
    input: &[u8],
) -> Result<String, &'static str> {
    if input.len() > 1024 {
        return Err("locator_limit");
    }
    let selection: Selection = serde_json::from_slice(input).map_err(|_| "invalid_selection")?;
    let geometry = derive_doc(pdf, hash, book, &selection)?;
    let value = serde_json::to_string(&Locator { selection, geometry }).map_err(|_| "serialize")?;
    if value.len() > 1024 {
        return Err("locator_limit");
    }
    Ok(value)
}

pub fn verify(
    pdf: &Pdf,
    book: &str,
    hash: &str,
    input: &[u8],
) -> Result<(), &'static str> {
    if input.len() > 1024 {
        return Err("locator_limit");
    }
    let locator: Locator = serde_json::from_slice(input).map_err(|_| "invalid_locator")?;
    if derive_doc(pdf, hash, book, &locator.selection)? != locator.geometry {
        return Err("geometry");
    }
    Ok(())
}

#[derive(Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
struct TextAnchor {
    kind: String,
    version: u8,
    range: Locator,
}

// Compact v2 cross-page segments. Combined wrapper JSON <=1024 UTF-8 bytes so
// Notes locator.value stays within its frozen 1..=1024 constraint.
#[derive(Clone, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
struct SegStored {
    p: usize,
    r: u16,
    s: usize,
    e: usize,
    q: String,
    o: usize,
    x: String,
    y: String,
    f: [u32; 2],
    l: [u32; 2],
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct SegIn {
    p: usize,
    r: u16,
    s: usize,
    e: usize,
    q: String,
    o: usize,
    x: String,
    y: String,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct SegReq {
    kind: String,
    version: u8,
    pages: Vec<SegIn>,
}

#[derive(Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
struct SegmentsDoc {
    kind: String,
    version: u8,
    b: String,
    h: String,
    pages: Vec<SegStored>,
}

fn seg_to_selection(seg_p: usize, seg_r: u16, seg_s: usize, seg_e: usize, seg_q: &str, seg_o: usize, seg_x: &str, seg_y: &str, book: &str, hash: &str) -> Selection {
    Selection {
        version: VERSION.to_string(),
        book_id: book.to_string(),
        source_hash: hash.to_string(),
        page_index: seg_p,
        rotation: seg_r,
        start: seg_s,
        end: seg_e,
        quote: seg_q.to_string(),
        prefix: seg_x.to_string(),
        suffix: seg_y.to_string(),
        occurrence: seg_o,
    }
}

fn check_segment_order(ps: &[usize]) -> Result<(), &'static str> {
    if ps.len() < 2 || ps.len() > 16 {
        return Err("locator_limit");
    }
    for w in ps.windows(2) {
        if w[0] >= w[1] {
            return Err("page_order");
        }
    }
    Ok(())
}

fn join_seg_quotes<'a>(qs: impl Iterator<Item = &'a str>) -> Result<String, &'static str> {
    let joined = qs.collect::<Vec<&str>>().join("\n");
    if joined.trim().is_empty() || joined.len() > 256 {
        return Err("quote_limit");
    }
    Ok(joined)
}

fn resolve_segments_v2(pdf: &Pdf, book: &str, hash: &str, input: &str) -> Result<serde_json::Value, &'static str> {
    if input.len() > 2048 {
        return Err("locator_limit");
    }
    let req: SegReq = serde_json::from_str(input).map_err(|_| "invalid_segments")?;
    if req.kind != "pdf_segments" || req.version != 2 {
        return Err("locator_version");
    }
    let idxs: Vec<usize> = req.pages.iter().map(|s| s.p).collect();
    check_segment_order(&idxs)?;
    let mut stored = Vec::with_capacity(req.pages.len());
    for s in &req.pages {
        let sel = seg_to_selection(s.p, s.r, s.s, s.e, &s.q, s.o, &s.x, &s.y, book, hash);
        let page = pdf.pages().get(s.p).ok_or("wrong_page")?;
        let g = check_range(pdf, page, &sel)?;
        stored.push(SegStored { p: s.p, r: s.r, s: s.s, e: s.e, q: s.q.clone(), o: s.o, x: s.x.clone(), y: s.y.clone(), f: g.first, l: g.last });
    }
    let combined = join_seg_quotes(stored.iter().map(|s| s.q.as_str()))?;
    let doc = SegmentsDoc { kind: "pdf_segments".into(), version: 2, b: book.to_string(), h: hash.to_string(), pages: stored };
    let value = serde_json::to_string(&doc).map_err(|_| "serialize")?;
    if value.len() > 1024 {
        return Err("locator_limit");
    }
    let chapter = doc.pages[0].p + 1;
    Ok(serde_json::json!({"ok":true,"value":value,"quote":combined,"chapter":chapter}))
}

fn verify_segments_v2(pdf: &Pdf, book: &str, hash: &str, actual_sha: &str, input: &str) -> Result<serde_json::Value, &'static str> {
    if input.len() > 1024 {
        return Err("locator_limit");
    }
    let doc: SegmentsDoc = serde_json::from_str(input).map_err(|_| "invalid_segments")?;
    if doc.kind != "pdf_segments" || doc.version != 2 {
        return Err("locator_version");
    }
    if doc.b != book || book.is_empty() {
        return Err("wrong_book");
    }
    if doc.h != hash || doc.h != actual_sha || hash != actual_sha {
        return Err("wrong_source");
    }
    let idxs: Vec<usize> = doc.pages.iter().map(|s| s.p).collect();
    check_segment_order(&idxs)?;
    for seg in &doc.pages {
        let sel = seg_to_selection(seg.p, seg.r, seg.s, seg.e, &seg.q, seg.o, &seg.x, &seg.y, book, hash);
        let page = pdf.pages().get(seg.p).ok_or("wrong_page")?;
        let g = check_range(pdf, page, &sel)?;
        if g.first != seg.f || g.last != seg.l {
            return Err("geometry");
        }
    }
    let combined = join_seg_quotes(doc.pages.iter().map(|s| s.q.as_str()))?;
    let value = serde_json::to_string(&doc).map_err(|_| "serialize")?;
    if value.len() > 1024 {
        return Err("locator_limit");
    }
    let chapter = doc.pages[0].p + 1;
    Ok(serde_json::json!({"ok":true,"value":value,"quote":combined,"chapter":chapter}))
}

#[derive(Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
struct PageAnchor {
    kind: String,
    version: u8,
    engine: String,
    book_id: String,
    source_hash: String,
    page_index: usize,
    rotation: u16,
    zoom: String,
    spread: bool,
    bookmarks: Vec<usize>,
    revision: i32,
}

fn page_anchor(
    pdf: &Pdf,
    book: &str,
    hash: &str,
    actual_sha: &str,
    input: &str,
) -> Result<serde_json::Value, &'static str> {
    if input.len() > 4096 {
        return Err("locator_limit");
    }
    let a: PageAnchor = serde_json::from_str(input).map_err(|_| "invalid_locator")?;
    if a.version != 1 || a.kind != "pdf_page" || a.engine != "pdfjs@6.2.108" {
        return Err("locator_version");
    }
    if a.book_id != book || book.is_empty() {
        return Err("wrong_book");
    }
    if a.source_hash != hash || hash != actual_sha {
        return Err("wrong_source");
    }
    let page = pdf.pages().get(a.page_index).ok_or("wrong_page")?;
    if degrees(page.rotation()) != a.rotation {
        return Err("rotation");
    }
    if a.revision < 1
        || !matches!(
            a.zoom.as_str(),
            "fit" | "width" | "0.5" | "0.75" | "1" | "1.25" | "1.5" | "2" | "3"
        )
        || a.bookmarks.iter().any(|&n| n >= pdf.pages().len())
        || a.bookmarks.windows(2).any(|pair| pair[0] >= pair[1])
    {
        return Err("invalid_page_state");
    }
    Ok(serde_json::json!({"ok":true,"found":true,"revision":a.revision,
        "value":serde_json::to_string(&a).map_err(|_|"serialize")?}))
}

fn inspect(
    path: &str,
    book: &str,
    hash: &str,
    op: &str,
    input: &str,
) -> Result<serde_json::Value, &'static str> {
    let (pdf, actual_sha) = open_doc_cached(path)?;
    if op == "inspect" {
        check_document(&pdf)?;
        return Ok(serde_json::json!({"ok":true,"pages":pdf.pages().len(),"source_hash":actual_sha}));
    }
    if op == "page" {
        return page_anchor(&pdf, book, hash, &actual_sha, input);
    }
    if op == "resolve" && input.contains("\"pdf_segments\"") {
        if book.is_empty() || hash != actual_sha {
            return Err("wrong_source");
        }
        return resolve_segments_v2(&pdf, book, &actual_sha, input);
    }
    if op == "verify" && input.contains("\"pdf_segments\"") {
        return verify_segments_v2(&pdf, book, hash, &actual_sha, input);
    }
    if input.len() > 1024 {
        return Err("locator_limit");
    }
    let anchor = match op {
        "resolve" => {
            let raw = resolve(&pdf, book, &actual_sha, input.as_bytes())?;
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
            verify(&pdf, book, &actual_sha, &raw)?;
            anchor
        }
        _ => return Err("mode"),
    };
    let value = serde_json::to_string(&anchor).map_err(|_| "serialize")?;
    if value.len() > 1024 {
        return Err("locator_limit");
    }
    Ok(serde_json::json!({"ok":true,"value":value,"quote":anchor.range.selection.quote,"chapter":anchor.range.selection.page_index+1}))
}

pub fn pdf_engine(path: &str, book: &str, source: &str, op: &str, input: &str) -> String {
    match std::panic::catch_unwind(|| inspect(path, book, source, op, input))
        .unwrap_or(Err("invalid_pdf"))
    {
        Ok(result) => result.to_string(),
        Err(code) => serde_json::json!({"ok":false,"error":code}).to_string(),
    }
}

// ── READER-015 font container boundary (TTC face selection / WOFF2 header) ──
// TTC files are extracted to standalone sfnt files with rebuilt table directory
// offsets and OpenType checksums so browser OTS never receives a ttcf collection.

fn be_u16(b: &[u8], at: usize) -> Option<u16> {
    let s = b.get(at..at + 2)?;
    Some(u16::from_be_bytes([s[0], s[1]]))
}

fn be_u32(b: &[u8], at: usize) -> Option<u32> {
    let s = b.get(at..at + 4)?;
    Some(u32::from_be_bytes([s[0], s[1], s[2], s[3]]))
}

fn sfnt_table_record(b: &[u8], face: usize, tag: &[u8; 4]) -> Option<(usize, usize, u32)> {
    let n = be_u16(b, face + 4)? as usize;
    if face + 12 + 16 * n > b.len() {
        return None;
    }
    for i in 0..n {
        let rec = face + 12 + 16 * i;
        if b.get(rec..rec + 4)? == tag {
            let cs = be_u32(b, rec + 4)?;
            let off = be_u32(b, rec + 8)? as usize;
            let len = be_u32(b, rec + 12)? as usize;
            return Some((off, len, cs));
        }
    }
    None
}

fn name_table_family(b: &[u8], face: usize) -> String {
    let Some((off, len, _)) = sfnt_table_record(b, face, b"name") else {
        return String::new();
    };
    if off.checked_add(len).map_or(true, |end| end > b.len()) || len < 6 {
        return String::new();
    }
    let count = be_u16(b, off + 2).unwrap_or(0) as usize;
    let str_base = off + be_u16(b, off + 4).unwrap_or(0) as usize;
    let mut best: Option<(u8, String)> = None;
    for i in 0..count {
        let r = off + 6 + 12 * i;
        if r + 12 > off + len || r + 12 > b.len() {
            break;
        }
        let platform = be_u16(b, r).unwrap_or(0);
        let nid = be_u16(b, r + 6).unwrap_or(0);
        let slen = be_u16(b, r + 8).unwrap_or(0) as usize;
        let soff = be_u16(b, r + 10).unwrap_or(0) as usize;
        if nid != 1 && nid != 16 {
            continue;
        }
        let pri = (if nid == 16 { 0u8 } else { 2u8 }) + (if platform == 3 { 0 } else { 1 });
        if best.as_ref().is_some_and(|(p, _)| *p <= pri) {
            continue;
        }
        let start = str_base.checked_add(soff);
        let Some(slice) = start.and_then(|s| s.checked_add(slen).and_then(|end| b.get(s..end))) else {
            continue;
        };
        let text = if platform == 3 || platform == 0 {
            let units: Vec<u16> = slice
                .chunks_exact(2)
                .map(|c| u16::from_be_bytes([c[0], c[1]]))
                .collect();
            String::from_utf16_lossy(&units)
        } else {
            String::from_utf8_lossy(slice).into_owned()
        };
        if !text.trim().is_empty() {
            best = Some((pri, text));
        }
    }
    best.map(|(_, s)| s).unwrap_or_default()
}

fn checksum_words(data: &[u8]) -> u32 {
    let mut sum: u32 = 0;
    for chunk in data.chunks(4) {
        let mut w = [0u8; 4];
        for (i, v) in chunk.iter().enumerate() {
            w[i] = *v;
        }
        sum = sum.wrapping_add(u32::from_be_bytes(w));
    }
    sum
}

fn extract_ttc_face(bytes: &[u8], face_idx: usize, out_path: &str) -> Result<usize, &'static str> {
    if &bytes[0..4] != b"ttcf" {
        return Err("not_ttc");
    }
    let count = be_u32(bytes, 8).ok_or("bad_ttc")? as usize;
    if count < 1 || count > 64 {
        return Err("ttc_count");
    }
    if face_idx >= count {
        return Err("face_index_out_of_range");
    }
    let face = be_u32(bytes, 12 + 4 * face_idx).ok_or("bad_ttc")? as usize;
    if face + 12 > bytes.len() {
        return Err("bad_face_offset");
    }
    let num_tables = be_u16(bytes, face + 4).ok_or("bad_ttc")? as usize;
    if num_tables == 0 || num_tables > 512 || face + 12 + 16 * num_tables > bytes.len() {
        return Err("bad_tables");
    }
    let dir_len = 12 + 16 * num_tables;
    let mut cur = (dir_len + 3) & !3;
    let mut records = Vec::with_capacity(num_tables);
    for i in 0..num_tables {
        let rec = face + 12 + 16 * i;
        let tag: [u8; 4] = bytes[rec..rec + 4].try_into().map_err(|_| "bad_tag")?;
        let src_off = be_u32(bytes, rec + 8).ok_or("bad_rec")? as usize;
        let len = be_u32(bytes, rec + 12).ok_or("bad_rec")? as usize;
        if src_off.checked_add(len).map_or(true, |end| end > bytes.len()) || len > 32 * 1024 * 1024 {
            return Err("table_bounds");
        }
        records.push((tag, src_off, len, cur));
        cur += (len + 3) & !3;
    }
    let head_new_off = records
        .iter()
        .find(|(tag, _, _, _)| tag == b"head")
        .map(|(_, _, _, dst)| *dst)
        .ok_or("missing_head")?;
    if cur > 64 * 1024 * 1024 {
        return Err("font_size_limit");
    }
    let mut out = vec![0u8; cur];
    out[0..12].copy_from_slice(&bytes[face..face + 12]);
    for (i, (tag, src_off, len, dst)) in records.iter().enumerate() {
        let mut cs = be_u32(bytes, face + 12 + 16 * i + 4).unwrap_or(0);
        if tag == b"head" {
            let mut head_copy = bytes[*src_off..*src_off + *len].to_vec();
            if head_copy.len() < 12 {
                return Err("short_head");
            }
            head_copy[8..12].fill(0);
            cs = checksum_words(&head_copy);
        }
        let ro = 12 + 16 * i;
        out[ro..ro + 4].copy_from_slice(tag);
        out[ro + 4..ro + 8].copy_from_slice(&cs.to_be_bytes());
        out[ro + 8..ro + 12].copy_from_slice(&(*dst as u32).to_be_bytes());
        out[ro + 12..ro + 16].copy_from_slice(&(*len as u32).to_be_bytes());
        out[*dst..*dst + *len].copy_from_slice(&bytes[*src_off..*src_off + *len]);
        if tag == b"head" {
            out[*dst + 8..*dst + 12].fill(0);
        }
    }
    let sum = checksum_words(&out);
    let adj = 0xB1B0AFBAu32.wrapping_sub(sum);
    out[head_new_off + 8..head_new_off + 12].copy_from_slice(&adj.to_be_bytes());
    std::fs::write(out_path, &out).map_err(|_| "write_font")?;
    Ok(out.len())
}

pub fn font_engine(path: impl AsRef<str>, out_path: impl AsRef<str>, op: impl AsRef<str>) -> String {
    let (path, out_path, op) = (path.as_ref(), out_path.as_ref(), op.as_ref());
    let result: Result<serde_json::Value, &'static str> = (|| {
        let meta = std::fs::metadata(path).map_err(|_| "font_not_found")?;
        if meta.is_dir() || meta.len() == 0 || meta.len() > 32 * 1024 * 1024 {
            return Err("font_file_limit");
        }
        let bytes = std::fs::read(path).map_err(|_| "font_read")?;
        if op == "inspect" {
            if bytes.starts_with(b"wOF2") {
                if bytes.len() < 48 {
                    return Err("bad_woff2");
                }
                let declared = be_u32(&bytes, 8).ok_or("bad_woff2")? as usize;
                if declared < 48 || declared > bytes.len() {
                    return Err("bad_woff2");
                }
                return Ok(serde_json::json!({"ok": true, "kind": "woff2", "count": 1, "faces": []}));
            }
            if bytes.starts_with(b"ttcf") {
                let count = be_u32(&bytes, 8).ok_or("bad_ttc")? as usize;
                if count < 1 || count > 64 {
                    return Err("ttc_count");
                }
                let mut faces = Vec::with_capacity(count);
                for i in 0..count {
                    let foff = be_u32(&bytes, 12 + 4 * i).ok_or("bad_ttc")? as usize;
                    if foff + 12 > bytes.len() {
                        return Err("bad_face_offset");
                    }
                    let fam = name_table_family(&bytes, foff);
                    faces.push(if fam.is_empty() { format!("Face {}", i + 1) } else { fam });
                }
                return Ok(serde_json::json!({"ok": true, "kind": "ttc", "count": count, "faces": faces}));
            }
            let magic_ok = bytes.starts_with(&[0, 1, 0, 0]) || bytes.starts_with(b"OTTO") || bytes.starts_with(b"true");
            if magic_ok {
                let fam = name_table_family(&bytes, 0);
                return Ok(serde_json::json!({"ok": true, "kind": "sfnt", "count": 1, "faces": [fam]}));
            }
            return Err("bad_font_magic");
        }
        if let Some(rest) = op.strip_prefix("extract:") {
            let face_idx: usize = rest.parse().map_err(|_| "bad_face_index")?;
            let written = extract_ttc_face(&bytes, face_idx, out_path)?;
            return Ok(serde_json::json!({"ok": true, "bytes": written}));
        }
        Err("mode")
    })();
    match result {
        Ok(v) => v.to_string(),
        Err(code) => serde_json::json!({"ok": false, "error": code}).to_string(),
    }
}
