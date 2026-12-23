//! READER-016 unified format sidecar. Self-contained single file because
//! rust_sidecar copies only this file into the generated back crate.
//! Content-based format recognition, ZIP/RAR budgets and page extraction,
//! MOBI6/KF8/FB2/HTML/MHTML server projections, audio metadata and EPUB SMIL.
use base64::Engine as _;
use encoding_rs::{Encoding, GBK, UTF_8, WINDOWS_1252};
use html5ever::{parse_document, ParseOpts};
use html5ever::tendril::TendrilSink;
use markup5ever_rcdom::{Handle, NodeData, RcDom};
use png::Decoder as PngDecoder;
use roxmltree::{Document as XmlDoc, ParsingOptions as XmlParseOpts};
use sha2::{Digest, Sha256};
use std::cmp::Ordering;
use std::collections::{HashMap, HashSet};
use std::fs::File;
use std::io::{BufReader, Cursor, Read, Seek, SeekFrom, Write};
use std::path::{Path, PathBuf};
use std::sync::{Arc, Mutex, OnceLock};
use zune_jpeg::JpegDecoder;

pub const PARSER_VERSION: &str = "reader016-fmt-1";
pub const MAX_BOOK_BYTES: u64 = 31_457_280; // 30 MiB outer non-PDF book limit
pub const MAX_ZIP_ENTRIES: usize = 4096;
pub const MAX_ZIP_TOTAL_UNP: u64 = 134_217_728; // 128 MiB
pub const MAX_ENTRY_UNP: u64 = 25_165_824; // 24 MiB single book member
pub const MAX_IMAGE_UNP: u64 = 16_777_216; // 16 MiB single image entry
pub const MAX_IMAGE_PIXELS: u64 = 40_000_000; // 40 MP per decoded page
pub const MAX_COMIC_PAGES: usize = 10_000;
pub const MAX_ZIP_RATIO: u64 = 200;
const UNRAR_SHA256_EXPECTED: &str = "82c85d0c099e3db20bae426f9476fba0b328296013d15c347ea63b6ee0893735";

fn esc(s: &str) -> String {
    let mut out = String::with_capacity(s.len() + 8);
    for c in s.chars() {
        match c {
            '"' => out.push_str("\\\""),
            '\\' => out.push_str("\\\\"),
            '\n' => out.push_str("\\n"),
            '\r' => out.push_str("\\r"),
            '\t' => out.push_str("\\t"),
            c if (c as u32) < 0x20 => out.push_str(&format!("\\u{:04x}", c as u32)),
            c => out.push(c),
        }
    }
    out
}

fn jstr(s: &str) -> String {
    format!("\"{}\"", esc(s))
}

fn err_json(code: &str, msg: &str) -> String {
    format!(
        "{{\"ok\":false,\"code\":{},\"message\":{},\"book_id\":\"\",\"existing_id\":\"\"}}",
        jstr(code),
        jstr(msg)
    )
}

fn sha256_bytes(b: &[u8]) -> String {
    let mut h = Sha256::new();
    h.update(b);
    hex_lower(&h.finalize())
}

fn hex_lower(b: &[u8]) -> String {
    const HEX: &[u8; 16] = b"0123456789abcdef";
    let mut s = String::with_capacity(b.len() * 2);
    for &v in b {
        s.push(HEX[(v >> 4) as usize] as char);
        s.push(HEX[(v & 0xf) as usize] as char);
    }
    s
}

fn sha256_file(path: &Path) -> std::io::Result<String> {
    let mut f = File::open(path)?;
    let mut h = Sha256::new();
    let mut buf = vec![0u8; 1 << 20];
    loop {
        let n = f.read(&mut buf)?;
        if n == 0 {
            break;
        }
        h.update(&buf[..n]);
    }
    Ok(hex_lower(&h.finalize()))
}

fn sha256_file_info(path: &Path) -> (String, u64, u64) {
    // (sha256, size, mtime_secs); empty sha on read failure
    let mut f = match File::open(path) {
        Ok(v) => v,
        Err(_) => return (String::new(), 0, 0),
    };
    let meta = f.metadata().ok();
    let size = meta.as_ref().map(|m| m.len()).unwrap_or(0);
    let mtime = meta
        .and_then(|m| m.modified().ok())
        .and_then(|t| t.duration_since(std::time::UNIX_EPOCH).ok())
        .map(|d| d.as_secs())
        .unwrap_or(0);
    let mut h = Sha256::new();
    let mut buf = vec![0u8; 1 << 20];
    loop {
        match f.read(&mut buf) {
            Ok(0) | Err(_) => break,
            Ok(n) => h.update(&buf[..n]),
        }
    }
    (hex_lower(&h.finalize()), size, mtime)
}

fn u16be(b: &[u8], o: usize) -> Option<u16> {
    if o + 2 > b.len() {
        None
    } else {
        Some(u16::from_be_bytes([b[o], b[o + 1]]))
    }
}
fn u32be(b: &[u8], o: usize) -> Option<u32> {
    if o + 4 > b.len() {
        None
    } else {
        Some(u32::from_be_bytes([b[o], b[o + 1], b[o + 2], b[o + 3]]))
    }
}
fn u64be(b: &[u8], o: usize) -> Option<u64> {
    if o + 8 > b.len() {
        None
    } else {
        Some(u64::from_be_bytes([
            b[o], b[o + 1], b[o + 2], b[o + 3], b[o + 4], b[o + 5], b[o + 6], b[o + 7],
        ]))
    }
}
fn u16le(b: &[u8], o: usize) -> Option<u16> {
    if o + 2 > b.len() {
        None
    } else {
        Some(u16::from_le_bytes([b[o], b[o + 1]]))
    }
}
fn u32le(b: &[u8], o: usize) -> Option<u32> {
    if o + 4 > b.len() {
        None
    } else {
        Some(u32::from_le_bytes([b[o], b[o + 1], b[o + 2], b[o + 3]]))
    }
}

fn ext_lower(name: &str) -> String {
    let base = name.replace('\\', "/");
    let bname = base.rsplit('/').next().unwrap_or("");
    match bname.rfind('.') {
        Some(i) => bname[i..].to_ascii_lowercase(),
        None => String::new(),
    }
}

fn natural_cmp_str(a: &str, b: &str) -> Ordering {
    let a_seg: Vec<&str> = a.split('/').collect();
    let b_seg: Vec<&str> = b.split('/').collect();
    for (x, y) in a_seg.iter().zip(b_seg.iter()) {
        let o = natural_seg(x, y);
        if o != Ordering::Equal {
            return o;
        }
    }
    a_seg.len().cmp(&b_seg.len())
}

fn natural_seg(a: &str, b: &str) -> Ordering {
    let mut ai = a.chars().peekable();
    let mut bi = b.chars().peekable();
    loop {
        match (ai.peek(), bi.peek()) {
            (None, None) => return Ordering::Equal,
            (None, Some(_)) => return Ordering::Less,
            (Some(_), None) => return Ordering::Greater,
            (Some(&ac), Some(&bc)) => {
                if ac.is_ascii_digit() && bc.is_ascii_digit() {
                    let mut ad = String::new();
                    let mut bd = String::new();
                    while let Some(&c) = ai.peek() {
                        if c.is_ascii_digit() {
                            ad.push(c);
                            ai.next();
                        } else {
                            break;
                        }
                    }
                    while let Some(&c) = bi.peek() {
                        if c.is_ascii_digit() {
                            bd.push(c);
                            bi.next();
                        } else {
                            break;
                        }
                    }
                    let at = ad.trim_start_matches('0');
                    let bt = bd.trim_start_matches('0');
                    let ord = at.len().cmp(&bt.len()).then_with(|| at.cmp(bt));
                    if ord != Ordering::Equal {
                        return ord;
                    }
                } else {
                    ai.next();
                    bi.next();
                    let ord = ac.cmp(&bc);
                    if ord != Ordering::Equal {
                        return ord;
                    }
                }
            }
        }
    }
}

fn zip_name_safe(name: &str) -> bool {
    if name.is_empty() || name.len() > 1024 || name.contains('\\') || name.contains('\0') || name.contains(':') {
        return false;
    }
    if name.starts_with('/') {
        return false;
    }
    for seg in name.split('/') {
        if seg == ".." || seg == "." {
            return false;
        }
    }
    true
}

fn is_rar_file(p: &Path) -> bool {
    if let Ok(mut f) = File::open(p) {
        let mut b = [0u8; 8];
        if f.read_exact(&mut b).is_ok() {
            return b.starts_with(b"Rar!");
        }
    }
    false
}

fn is_image_name(name: &str) -> bool {
    matches!(
        ext_lower(name).as_str(),
        ".jpg" | ".jpeg" | ".png" | ".gif" | ".bmp" | ".webp"
    )
}

fn image_mime(name: &str) -> &'static str {
    match ext_lower(name).as_str() {
        ".jpg" | ".jpeg" => "image/jpeg",
        ".png" => "image/png",
        ".gif" => "image/gif",
        ".webp" => "image/webp",
        ".bmp" => "image/bmp",
        ".svg" => "image/svg+xml",
        _ => "application/octet-stream",
    }
}

fn is_book_member_name(name: &str) -> bool {
    matches!(
        ext_lower(name).as_str(),
        ".epub" | ".fb2" | ".mobi" | ".azw" | ".azw3" | ".cbz" | ".fbz"
    )
}

// Full pixel decode for PNG and JPEG; dimension/header validation for GIF/BMP/WEBP.
fn verify_image(data: &[u8], name: &str) -> Result<(u32, u32), String> {
    let ext = ext_lower(name);
    if ext == ".png" || data.starts_with(b"\x89PNG\r\n\x1a\n") {
        if data.len() < 24 {
            return Err("png_header_short".into());
        }
        let w = u32be(data, 16).unwrap_or(0) as u64;
        let h = u32be(data, 20).unwrap_or(0) as u64;
        if w == 0 || h == 0 || w * h > MAX_IMAGE_PIXELS {
            return Err("pixel_limit".into());
        }
        let mut dec = PngDecoder::new(Cursor::new(data));
        dec.set_transformations(png::Transformations::EXPAND);
        let mut reader = dec.read_info().map_err(|e| format!("png_decode:{}", e))?;
        let size = reader.output_buffer_size().ok_or("png_buffer_overflow")?;
        if size > 256 * 1024 * 1024 {
            return Err("pixel_limit".into());
        }
        let mut buf = vec![0u8; size];
        let info = reader.next_frame(&mut buf).map_err(|e| format!("png_frame:{}", e))?;
        return Ok((info.width, info.height));
    }
    if ext == ".jpg" || ext == ".jpeg" || data.starts_with(&[0xFF, 0xD8]) {
        if let Some((w, h)) = jpeg_sof_dims(data) {
            if w == 0 || h == 0 || (w as u64) * (h as u64) > MAX_IMAGE_PIXELS {
                return Err("pixel_limit".into());
            }
        }
        let br = BufReader::new(Cursor::new(data));
        let mut dec = JpegDecoder::new(br);
        let px = dec.decode().map_err(|e| format!("jpeg_decode:{}", format!("{:?}", e)))?;
        let info = dec.info().ok_or("jpeg_no_info")?;
        let _ = px.len();
        return Ok((info.width as u32, info.height as u32));
    }
    if data.starts_with(b"GIF87a") || data.starts_with(b"GIF89a") {
        if data.len() < 13 || data[data.len() - 1] != 0x3B {
            return Err("gif_truncated".into());
        }
        let w = u16le(data, 6).unwrap_or(0) as u64;
        let h = u16le(data, 8).unwrap_or(0) as u64;
        if w == 0 || h == 0 || w * h > MAX_IMAGE_PIXELS {
            return Err("pixel_limit".into());
        }
        return Ok((w as u32, h as u32));
    }
    if data.starts_with(b"BM") && data.len() >= 54 {
        let w = u32le(data, 18).unwrap_or(0) as u64;
        let h = u32le(data, 22).unwrap_or(0) as u64;
        if w == 0 || h == 0 || w * h > MAX_IMAGE_PIXELS {
            return Err("pixel_limit".into());
        }
        return Ok((w as u32, h as u32));
    }
    if data.len() >= 30 && &data[0..4] == b"RIFF" && &data[8..12] == b"WEBP" {
        return verify_webp_dims(data);
    }
    Err("unsupported_image".into())
}

fn verify_webp_dims(data: &[u8]) -> Result<(u32, u32), String> {
    let chunk = &data[12..16];
    if chunk == b"VP8X" && data.len() >= 30 {
        let w = 1 + u32::from_le_bytes([data[24], data[25], data[26], 0]);
        let h = 1 + u32::from_le_bytes([data[27], data[28], data[29], 0]);
        return Ok((w, h));
    }
    if chunk == b"VP8 " && data.len() >= 30 {
        let w = (u16::from_le_bytes([data[26], data[27]]) & 0x3fff) as u32;
        let h = (u16::from_le_bytes([data[28], data[29]]) & 0x3fff) as u32;
        return Ok((w.max(1), h.max(1)));
    }
    if chunk == b"VP8L" && data.len() >= 25 {
        let b0 = data[21] as u32;
        let b1 = data[22] as u32;
        let b2 = data[23] as u32;
        let b3 = data[24] as u32;
        let w = 1 + (((b1 & 0x3f) << 8) | b0);
        let h = 1 + (((b3 & 0xf) << 10) | (b2 << 2) | ((b1 & 0xc0) >> 6));
        return Ok((w, h));
    }
    Err("webp_header".into())
}

fn jpeg_sof_dims(data: &[u8]) -> Option<(u32, u32)> {
    let mut i = 2usize;
    while i + 4 <= data.len() {
        if data[i] != 0xFF {
            i += 1;
            continue;
        }
        while i < data.len() && data[i] == 0xFF {
            i += 1;
        }
        if i >= data.len() {
            break;
        }
        let marker = data[i];
        i += 1;
        if marker == 0xD8 || marker == 0x01 || (0xD0..=0xD7).contains(&marker) {
            continue;
        }
        let len = u16be(data, i)? as usize;
        if len < 2 || i + len > data.len() {
            return None;
        }
        if (0xC0..=0xCF).contains(&marker) && marker != 0xC4 && marker != 0xC8 && marker != 0xCC {
            let h = u16be(data, i + 3)? as u32;
            let w = u16be(data, i + 5)? as u32;
            return Some((w, h));
        }
        i += len;
    }
    None
}

// ── UnRAR C ABI (unrar.h from official unrarsrc 6.2.4, pack(1), RAR_DLL_VERSION=8) ──
#[cfg(windows)]
mod rar {
    use super::*;
    use libloading::Library;

    pub type HandleRar = *mut std::ffi::c_void;

    #[repr(C, packed(1))]
    #[derive(Clone, Copy)]
    pub struct OpenEx {
        pub arc_name: *mut std::ffi::c_char,
        pub arc_name_w: *mut u16,
        pub open_mode: u32,
        pub open_result: u32,
        pub cmt_buf: *mut std::ffi::c_char,
        pub cmt_buf_size: u32,
        pub cmt_size: u32,
        pub cmt_state: u32,
        pub flags: u32,
        pub callback: usize,
        pub user_data: isize,
        pub op_flags: u32,
        pub cmt_buf_w: *mut u16,
        pub reserved: [u32; 25],
    }

    #[repr(C, packed(1))]
    #[derive(Clone, Copy)]
    pub struct HeaderEx {
        pub arc_name: [u8; 1024],
        pub arc_name_w: [u16; 1024],
        pub file_name: [u8; 1024],
        pub file_name_w: [u16; 1024],
        pub flags: u32,
        pub pack_size: u32,
        pub pack_size_high: u32,
        pub unp_size: u32,
        pub unp_size_high: u32,
        pub host_os: u32,
        pub file_crc: u32,
        pub file_time: u32,
        pub unp_ver: u32,
        pub method: u32,
        pub file_attr: u32,
        pub cmt_buf: *mut std::ffi::c_char,
        pub cmt_buf_size: u32,
        pub cmt_size: u32,
        pub cmt_state: u32,
        pub dict_size: u32,
        pub hash_type: u32,
        pub hash: [u8; 32],
        pub redir_type: u32,
        pub redir_name: *mut u16,
        pub redir_name_size: u32,
        pub dir_target: u32,
        pub mtime_low: u32,
        pub mtime_high: u32,
        pub ctime_low: u32,
        pub ctime_high: u32,
        pub atime_low: u32,
        pub atime_high: u32,
        pub reserved: [u32; 988],
    }

    type FnOpenEx = unsafe extern "system" fn(*mut OpenEx) -> HandleRar;
    type FnClose = unsafe extern "system" fn(HandleRar) -> std::ffi::c_int;
    type FnReadEx = unsafe extern "system" fn(HandleRar, *mut HeaderEx) -> std::ffi::c_int;
    type FnProcess = unsafe extern "system" fn(HandleRar, std::ffi::c_int, *mut std::ffi::c_void, *mut std::ffi::c_void) -> std::ffi::c_int;
    type FnSetCb = unsafe extern "system" fn(HandleRar, extern "system" fn(u32, isize, isize, isize) -> std::ffi::c_int, isize);
    type FnVer = unsafe extern "system" fn() -> std::ffi::c_int;

    struct RarApi {
        _lib: Arc<Library>,
        open_ex: FnOpenEx,
        close: FnClose,
        read_ex: FnReadEx,
        process: FnProcess,
        set_cb: FnSetCb,
        ver: FnVer,
    }
    unsafe impl Send for RarApi {}
    unsafe impl Sync for RarApi {}

    static LIBS: OnceLock<Mutex<HashMap<String, Arc<RarApi>>>> = OnceLock::new();

    fn cb_reset(limit: usize) {
        UNRAR_TLS.with(|t| {
            let mut s = t.borrow_mut();
            s.0.clear();
            s.1 = limit;
            s.2 = false;
        });
    }

    thread_local! {
        static UNRAR_TLS: std::cell::RefCell<(Vec<u8>, usize, bool)> =
            std::cell::RefCell::new((Vec::new(), 0, false));
    }

    extern "system" fn cb_trampoline(msg: u32, ud: isize, p1: isize, p2: isize) -> std::ffi::c_int {
        let _ = ud;
        if msg != 1 || p1 == 0 || p2 <= 0 {
            return 0;
        }
        UNRAR_TLS.with(|t| {
            let mut s = t.borrow_mut();
            if s.2 {
                return -1;
            }
            let len = p2 as usize;
            if s.0.len().saturating_add(len) > s.1 {
                s.2 = true;
                return -1;
            }
            let slice = unsafe { std::slice::from_raw_parts(p1 as *const u8, len) };
            s.0.extend_from_slice(slice);
            0
        })
    }

    fn api(dll_path: &str) -> Result<Arc<RarApi>, String> {
        let map = LIBS.get_or_init(|| Mutex::new(HashMap::new()));
        if let Some(v) = map.lock().map_err(|_| "mutex")?.get(dll_path).cloned() {
            return Ok(v);
        }
        let lib = unsafe { Library::new(dll_path) }.map_err(|e| format!("unrar_load_failed: {}", e))?;
        let arc_lib = Arc::new(lib);
        let loaded = unsafe {
            let open_ex: FnOpenEx = *arc_lib.get::<FnOpenEx>(b"RAROpenArchiveEx\0").map_err(|e| e.to_string())?;
            let close: FnClose = *arc_lib.get::<FnClose>(b"RARCloseArchive\0").map_err(|e| e.to_string())?;
            let read_ex: FnReadEx = *arc_lib.get::<FnReadEx>(b"RARReadHeaderEx\0").map_err(|e| e.to_string())?;
            let process: FnProcess = *arc_lib.get::<FnProcess>(b"RARProcessFile\0").map_err(|e| e.to_string())?;
            let set_cb: FnSetCb = *arc_lib.get::<FnSetCb>(b"RARSetCallback\0").map_err(|e| e.to_string())?;
            let ver: FnVer = *arc_lib.get::<FnVer>(b"RARGetDllVersion\0").map_err(|e| e.to_string())?;
            RarApi {
                _lib: arc_lib.clone(),
                open_ex,
                close,
                read_ex,
                process,
                set_cb,
                ver,
            }
        };
        let a = Arc::new(loaded);
        map.lock().map_err(|_| "mutex")?.insert(dll_path.to_string(), a.clone());
        Ok(a)
    }

    pub fn dll_version(dll_path: &str) -> i64 {
        match api(dll_path) {
            Ok(a) => unsafe { (a.ver)() as i64 },
            Err(_) => -1,
        }
    }

    pub struct OpenedRar {
        api: Arc<RarApi>,
        h: HandleRar,
    }

    impl Drop for OpenedRar {
        fn drop(&mut self) {
            unsafe {
                (self.api.close)(self.h);
            }
        }
    }

    pub struct RarEntry {
        pub name: String,
        pub flags: u32,
        pub pack_size: u64,
        pub unp_size: u64,
        pub method: u32,
        pub redir_type: u32,
        pub is_dir: bool,
        pub is_encrypted: bool,
        pub host_os: u32,
        pub file_attr: u32,
    }

    fn open_rar(path: &str, dll_path: &str) -> Result<OpenedRar, String> {
        let a = api(dll_path)?;
        // Wide UTF-16 path avoids ANSI/OEM loss for non-ASCII paths.
        use std::os::windows::ffi::OsStrExt;
        let wide: Vec<u16> = std::ffi::OsStr::new(path).encode_wide().chain(std::iter::once(0)).collect();
        let ansi = std::ffi::CString::new(path.replace('\\', "/")).unwrap_or_default();
        let mut o = OpenEx {
            arc_name: ansi.as_ptr() as *mut _,
            arc_name_w: wide.as_ptr() as *mut _,
            open_mode: 1,
            open_result: 0,
            cmt_buf: std::ptr::null_mut(),
            cmt_buf_size: 0,
            cmt_size: 0,
            cmt_state: 0,
            flags: 0,
            callback: 0,
            user_data: 0,
            op_flags: 0,
            cmt_buf_w: std::ptr::null_mut(),
            reserved: [0u32; 25],
        };
        let h = unsafe { (a.open_ex)(&mut o) };
        if h.is_null() {
            let rc = o.open_result;
            if rc == 22 || rc == 24 {
                return Err("password_protected".into());
            }
            return Err(format!("rar_open_failed:{}", rc));
        }
        unsafe { (a.set_cb)(h, cb_trampoline, 0) };
        Ok(OpenedRar { api: a, h })
    }

    fn hdr_name(hd: &HeaderEx) -> String {
        let w = hd.file_name_w;
        let end = w.iter().position(|&c| c == 0).unwrap_or(w.len());
        let s = String::from_utf16_lossy(&w[..end]);
        if s.is_empty() {
            let b = hd.file_name;
            let bend = b.iter().position(|&c| c == 0).unwrap_or(b.len());
            String::from_utf8_lossy(&b[..bend]).into_owned()
        } else {
            s
        }
    }

    // Single-pass walk: closure receives each header and its extracted bytes (if any),
    // returning true to stop early. Callback abort via limit maps to entry_limit.
    pub fn rar_walk<F>(path: &str, dll_path: &str, mut visit: F) -> Result<(), String>
    where
        F: FnMut(&RarEntry, bool, &[u8]) -> Result<(bool, usize, bool), String>,
    {
        let r = open_rar(path, dll_path)?;
        let mut loop_guard = 0usize;
        loop {
            loop_guard += 1;
            if loop_guard > 200_000 {
                return Err("rar_entry_guard".into());
            }
            let mut hd: HeaderEx = unsafe { std::mem::zeroed() };
            let rc = unsafe { (r.api.read_ex)(r.h, &mut hd) };
            if rc == 10 {
                break;
            }
            if rc != 0 {
                return Err(format!("rar_read_header_error:{}", rc));
            }
            let pack_size = (hd.pack_size_high as u64) << 32 | hd.pack_size as u64;
            let unp_size = (hd.unp_size_high as u64) << 32 | hd.unp_size as u64;
            let flags = hd.flags;
            let redir = hd.redir_type;
            let attr = hd.file_attr;
            let host_os = hd.host_os;
            let method = hd.method;
            let name = hdr_name(&hd).replace('\\', "/");
            let is_dir = (flags & 0x20) != 0 || name.ends_with('/');
            let is_enc = (flags & 0x04) != 0;
            let e = RarEntry {
                name,
                flags,
                pack_size,
                unp_size,
                method,
                redir_type: redir,
                is_dir,
                is_encrypted: is_enc,
                host_os,
                file_attr: attr,
            };
            let (do_extract, limit, stop) = visit(&e, false, &[])?;
            if do_extract {
                cb_reset(limit);
                let prc = unsafe {
                    (r.api.process)(r.h, 2, std::ptr::null_mut(), std::ptr::null_mut())
                };
                let (bytes, overflow) = UNRAR_TLS.with(|t| {
                    let mut s = t.borrow_mut();
                    (std::mem::take(&mut s.0), s.2)
                });
                if overflow || prc != 0 {
                    return Err(if overflow { "entry_limit".into() } else { format!("rar_extract_error:{}", prc) });
                }
                visit(&e, true, &bytes)?;
            } else {
                let prc = unsafe {
                    (r.api.process)(r.h, 0, std::ptr::null_mut(), std::ptr::null_mut())
                };
                if prc != 0 {
                    return Err(format!("rar_skip_error:{}", prc));
                }
            }
            if stop {
                break;
            }
        }
        Ok(())
    }

    pub fn rar_probe_entries(path: &str, dll_path: &str) -> Result<Vec<RarEntry>, String> {
        let mut out = Vec::new();
        rar_walk(path, dll_path, |e, done, _| {
            if !done {
                out.push(RarEntry {
                    name: e.name.clone(),
                    flags: e.flags,
                    pack_size: e.pack_size,
                    unp_size: e.unp_size,
                    method: e.method,
                    redir_type: e.redir_type,
                    is_dir: e.is_dir,
                    is_encrypted: e.is_encrypted,
                    host_os: e.host_os,
                    file_attr: e.file_attr,
                });
            }
            Ok((false, 0, false))
        })?;
        Ok(out)
    }

    pub fn rar_extract_to_vec(path: &str, dll_path: &str, target: &str, max_bytes: usize) -> Result<Vec<u8>, String> {
        let mut found: Option<Vec<u8>> = None;
        rar_walk(path, dll_path, |e, done, data| {
            if done {
                if e.name == target {
                    found = Some(data.to_vec());
                }
                return Ok((false, 0, true));
            }
            if e.name == target {
                Ok((true, max_bytes, true))
            } else {
                Ok((false, 0, false))
            }
        })?;
        found.ok_or_else(|| "member_not_found".to_string())
    }

    pub fn unrar_sha_matches(dll_path: &str) -> bool {
        sha256_file(Path::new(dll_path))
            .map(|s| s == UNRAR_SHA256_EXPECTED)
            .unwrap_or(false)
    }
}

pub fn format_dll_version(dll_path: impl AsRef<str>) -> String {
    let dll_path = dll_path.as_ref();
    #[cfg(windows)]
    {
        let ver = rar::dll_version(dll_path);
        let sha_ok = rar::unrar_sha_matches(dll_path);
        format!(
            "{{\"ok\":{},\"version\":{},\"sha256_match\":{}}}",
            if ver > 0 { "true" } else { "false" },
            ver,
            if sha_ok { "true" } else { "false" }
        )
    }
    #[cfg(not(windows))]
    {
        let _ = dll_path;
        "{\"ok\":false,\"version\":0,\"sha256_match\":false}".to_string()
    }
}

pub fn format_engine(op: impl AsRef<str>, path: impl AsRef<str>, input: impl AsRef<str>) -> String {
    let (op, path, input) = (op.as_ref(), path.as_ref(), input.as_ref());
    match op {
        "probe" => op_probe(path, input),
        "extract_member" => op_extract_member(path, input),
        "comic_project" => op_comic_project(path, input),
        "comic_page_retry" => op_comic_page_retry(path, input),
        "reflow_project" => op_reflow_project(path, input),
        "reflow_chapter" => op_reflow_chapter(path, input),
        "audio_probe" => op_audio_probe(path, input),
        "epub_narration" => op_epub_narration(path, input),
        _ => err_json("bad_op", "未知格式引擎操作"),
    }
}

fn input_val(input: &str) -> serde_json::Value {
    serde_json::from_str(input).unwrap_or(serde_json::Value::Null)
}

fn vstr<'a>(v: &'a serde_json::Value, k: &str) -> &'a str {
    v.get(k).and_then(|x| x.as_str()).unwrap_or("")
}

fn dll_path_from(input: &serde_json::Value) -> String {
    vstr(input, "dll_path").to_string()
}

// ZIP entry summary with budget checks performed before any extraction.
struct ZipInfoEntry {
    name: String,
    size: u64,
    comp_size: u64,
    is_dir: bool,
    is_symlink: bool,
}

fn raw_central_dir_check(path: &str) -> Result<(), String> {
    let f = File::open(path).map_err(|e| format!("zip_open:{}", e))?;
    let flen = f.metadata().map_err(|_| "zip_stat")?.len();
    drop(f);
    if flen < 22 {
        return Err("archive_corrupt".into());
    }
    let tail_len = flen.min(65_557);
    let mut tf = File::open(path).map_err(|_| "zip_open")?;
    let tail = read_at_exact(&mut tf, flen - tail_len, tail_len as usize).ok_or("zip_tail_read")?;
    let mut eocd_pos: Option<usize> = None;
    for i in (0..=tail.len().saturating_sub(22)).rev() {
        if &tail[i..i + 4] == [0x50, 0x4b, 0x05, 0x06] {
            let cl = u16le(&tail, i + 20).unwrap_or(0) as usize;
            if i + 22 + cl == tail.len() {
                eocd_pos = Some(i);
                break;
            }
        }
    }
    let ep = eocd_pos.ok_or("archive_corrupt")?;
    let cd_total = u16le(&tail, ep + 10).unwrap_or(0) as usize;
    let cd_size = u32le(&tail, ep + 12).unwrap_or(0) as u64;
    let cd_off = u32le(&tail, ep + 16).unwrap_or(0) as u64;
    if cd_total == 0xFFFF || cd_size == 0xFFFFFFFF || cd_off == 0xFFFFFFFF {
        return Ok(());
    }
    if cd_total > MAX_ZIP_ENTRIES {
        return Err("entry_count".into());
    }
    if cd_off.saturating_add(cd_size) > flen {
        return Err("archive_corrupt".into());
    }
    let mut tf2 = File::open(path).map_err(|_| "zip_open")?;
    let cd_bytes = read_at_exact(&mut tf2, cd_off, cd_size as usize).ok_or("cd_read")?;
    let mut pos = 0usize;
    let mut count = 0usize;
    let mut seen = HashSet::new();
    while pos < cd_bytes.len() {
        if pos + 46 > cd_bytes.len() || &cd_bytes[pos..pos + 4] != [0x50, 0x4b, 0x01, 0x02] {
            return Err("archive_corrupt".into());
        }
        let nl = u16le(&cd_bytes, pos + 28).unwrap_or(0) as usize;
        let el = u16le(&cd_bytes, pos + 30).unwrap_or(0) as usize;
        let cl = u16le(&cd_bytes, pos + 32).unwrap_or(0) as usize;
        if pos + 46 + nl + el + cl > cd_bytes.len() {
            return Err("archive_corrupt".into());
        }
        let name = String::from_utf8_lossy(&cd_bytes[pos + 46..pos + 46 + nl]).into_owned();
        let is_dir = name.ends_with('/');
        if !is_dir {
            if !zip_name_safe(&name) {
                return Err("unsafe_member".into());
            }
            if !seen.insert(name.to_ascii_lowercase()) {
                return Err("duplicate_member".into());
            }
        }
        count += 1;
        pos += 46 + nl + el + cl;
    }
    if count != cd_total {
        return Err("archive_corrupt".into());
    }
    Ok(())
}

fn zip_entries_checked(path: &str) -> Result<Vec<ZipInfoEntry>, String> {
    raw_central_dir_check(path)?;
    let f = File::open(path).map_err(|e| format!("zip_open:{}", e))?;
    let mut archive = zip::ZipArchive::new(f).map_err(|e| format!("archive_corrupt:{}", e))?;
    if archive.len() > MAX_ZIP_ENTRIES {
        return Err("entry_count".into());
    }
    let mut out = Vec::with_capacity(archive.len());
    let mut seen_lower = HashSet::new();
    let mut total: u64 = 0;
    for i in 0..archive.len() {
        let e = archive.by_index(i).map_err(|e| format!("archive_corrupt:{}", e))?;
        let name = e.name().to_string();
        let is_dir = e.is_dir();
        let is_symlink = e.is_symlink();
        let size = e.size();
        let comp_size = e.compressed_size();
        if !is_dir {
            if !zip_name_safe(&name) {
                return Err("unsafe_member".into());
            }
            if is_symlink {
                return Err("unsafe_member".into());
            }
            let low = name.to_ascii_lowercase();
            if !seen_lower.insert(low) {
                return Err("duplicate_member".into());
            }
            if size > MAX_ENTRY_UNP {
                return Err("entry_limit".into());
            }
            if is_image_name(&name) && size > MAX_IMAGE_UNP {
                return Err("image_limit".into());
            }
            total = total.checked_add(size).ok_or("archive_total_limit")?;
            if total > MAX_ZIP_TOTAL_UNP {
                return Err("archive_total_limit".into());
            }
            if size > 1_048_576 && (comp_size == 0 || size / comp_size > MAX_ZIP_RATIO) {
                return Err("ratio_limit".into());
            }
        }
        out.push(ZipInfoEntry {
            name,
            size,
            comp_size,
            is_dir,
            is_symlink,
        });
    }
    let _ = archive;
    Ok(out)
}

fn zip_read_entry(path: &str, member: &str, max_bytes: u64) -> Result<Vec<u8>, String> {
    let f = File::open(path).map_err(|e| format!("zip_open:{}", e))?;
    let mut archive = zip::ZipArchive::new(f).map_err(|e| format!("archive_corrupt:{}", e))?;
    let mut e = archive.by_name(member).map_err(|_| "member_not_found")?;
    if e.size() > max_bytes {
        return Err("entry_limit".into());
    }
    let mut out = Vec::with_capacity((e.size() as usize).min(4 << 20));
    let mut limited = (&mut e).take(max_bytes.saturating_add(1));
    limited.read_to_end(&mut out).map_err(|_| "zip_entry_read")?;
    if out.len() as u64 > max_bytes {
        return Err("entry_limit".into());
    }
    Ok(out)
}

fn zip_member_sha256(path: &str, member: &str, max_bytes: u64) -> Result<String, String> {
    Ok(sha256_bytes(&zip_read_entry(path, member, max_bytes)?))
}

// ── Format recognition and container probing ──

fn is_fbz_name(name: &str) -> bool {
    let l = name.to_ascii_lowercase();
    l.ends_with(".fbz") || l.ends_with(".fb2.zip") || l.ends_with(".fb.zip")
}

fn ext_mismatch(detected: &str, name: &str) -> Option<String> {
    let ext = ext_lower(name);
    let ok = match detected {
        "epub" => ext == ".epub",
        "cbz" => ext == ".cbz",
        "cbr" => ext == ".cbr" || ext == ".rar",
        "mobi" => ext == ".mobi" || ext == ".azw" || ext == ".azw3",
        "fb2" => ext == ".fb2" || is_fbz_name(name),
        "html" => ext == ".html" || ext == ".htm",
        "mhtml" => ext == ".mhtml" || ext == ".mht" || ext == ".html" || ext == ".htm",
        "zip" => ext == ".zip",
        _ => true,
    };
    if ok {
        None
    } else {
        Some(format!("扩展名 {} 与内容识别格式 {} 不一致", ext, detected))
    }
}

fn fb2_root_ok(xml_text: &str) -> bool {
    if xml_text.contains("<!DOCTYPE") || xml_text.contains("<!ENTITY") {
        return false;
    }
    match XmlDoc::parse_with_options(xml_text, XmlParseOpts { allow_dtd: false, nodes_limit: 1_000_000 }) {
        Ok(doc) => doc.root_element().tag_name().name() == "FictionBook",
        Err(_) => false,
    }
}

fn xml_title_of_fb2(text: &str) -> (String, String) {
    if let Ok(doc) = XmlDoc::parse_with_options(text, XmlParseOpts { allow_dtd: false, nodes_limit: 2_000_000 }) {
        let root = doc.root_element();
        let mut title = String::new();
        let mut author = String::new();
        for n in root.descendants().filter(|n| n.is_element()) {
            let tag = n.tag_name().name();
            if tag == "book-title" && title.is_empty() {
                title = n.text().unwrap_or("").trim().to_string();
            }
            if tag == "author" && author.is_empty() {
                let mut parts = Vec::new();
                for ch in n.children().filter(|c| c.is_element()) {
                    let t = ch.tag_name().name();
                    if t == "first-name" || t == "last-name" {
                        let v = ch.text().unwrap_or("").trim();
                        if !v.is_empty() {
                            parts.push(v.to_string());
                        }
                    }
                }
                author = parts.join(" ");
            }
        }
        return (title, author);
    }
    (String::new(), String::new())
}

fn probe_zip_kind(path: &str, name: &str) -> Result<serde_json::Value, String> {
    let entries = zip_entries_checked(path)?;
    let lower_names: HashSet<String> = entries.iter().map(|e| e.name.to_ascii_lowercase()).collect();
    if entries.is_empty() {
        if is_fbz_name(name) {
            return Err("fbz_member_missing".into());
        }
        return Err("empty_archive".into());
    }
    if lower_names.contains("meta-inf/container.xml") {
        return Ok(serde_json::json!({"kind": "epub_zip", "format": "epub"}));
    }
    let is_fbz_ext = is_fbz_name(name);
    // Find real FB2 members (case-insensitive suffix AND FictionBook root)
    let mut fb2_members = Vec::new();
    for e in &entries {
        if e.is_dir {
            continue;
        }
        if ext_lower(&e.name) == ".fb2" {
            if let Ok(raw) = zip_read_entry(path, &e.name, MAX_ENTRY_UNP) {
                let txt = decode_xml_bytes(&raw).unwrap_or_default();
                if fb2_root_ok(&txt) {
                    fb2_members.push((e.name.clone(), e.size, sha256_bytes(&raw), txt));
                }
            }
        }
    }
    if is_fbz_ext {
        if fb2_members.is_empty() {
            return Err("fbz_member_missing".into());
        }
        let mut arr = Vec::new();
        for (mn, sz, sha, txt) in &fb2_members {
            let (t, a) = xml_title_of_fb2(txt);
            arr.push(serde_json::json!({
                "name": mn, "size": sz, "sha256": sha, "format": "fb2", "title": t, "author": a
            }));
        }
        let first = fb2_members[0].clone();
        return Ok(serde_json::json!({
            "kind": "fbz", "format": "fbz", "family": "reflow", "auto_select": fb2_members.len() == 1,
            "member": first.0, "members": arr
        }));
    }
    // CBZ or generic zip
    let ext = ext_lower(name);
    if ext == ".cbz" {
        let imgs: Vec<_> = entries.iter().filter(|e| !e.is_dir && is_image_name(&e.name)).collect();
        if imgs.is_empty() {
            return Err("no_images".into());
        }
        return Ok(serde_json::json!({"kind": "comic", "format": "cbz", "family": "comic"}));
    }
    // Generic .zip: list book members (content-checked for fb2/mobi/epub) and image-only fallback.
    let mut books = Vec::new();
    for e in &entries {
        if e.is_dir || !is_book_member_name(&e.name) {
            continue;
        }
        let raw = zip_read_entry(path, &e.name, MAX_ENTRY_UNP)?;
        let sha = sha256_bytes(&raw);
        let fmt = detect_bytes_format(&raw, &e.name);
        if let Some(f) = fmt {
            books.push(serde_json::json!({
                "name": e.name, "size": e.size, "sha256": sha, "format": f
            }));
        }
    }
    if !books.is_empty() {
        return Ok(serde_json::json!({
            "kind": "zip_books", "format": "zip", "auto_select": books.len() == 1, "members": books
        }));
    }
    let imgs: Vec<_> = entries.iter().filter(|e| !e.is_dir && is_image_name(&e.name)).collect();
    if !imgs.is_empty() {
        return Ok(serde_json::json!({"kind": "comic", "format": "cbz", "family": "comic", "from_zip": true}));
    }
    Err("zip_no_books".into())
}

fn detect_bytes_format(b: &[u8], name: &str) -> Option<String> {
    if b.starts_with(b"PK\x03\x04") || b.starts_with(b"PK\x05\x06") {
        let tmp_ext = ext_lower(name);
        if tmp_ext == ".epub" {
            return Some("epub".into());
        }
        return Some("zip".into());
    }
    if b.starts_with(b"Rar!\x1a\x07") {
        return Some("cbr".into());
    }
    if b.len() >= 68 && &b[60..68] == b"BOOKMOBI" {
        return Some("mobi".into());
    }
    let t = decode_xml_or_text(b);
    let tr = t.trim_start_matches('\u{feff}').trim_start();
    if tr.starts_with("<") && fb2_root_ok(tr) {
        return Some("fb2".into());
    }
    None
}

fn probe_cbr(path: &str, dll_path: &str) -> Result<serde_json::Value, String> {
    #[cfg(windows)]
    {
        if !rar::unrar_sha_matches(dll_path) {
            return Err("unrar_digest_mismatch".into());
        }
        let entries = rar::rar_probe_entries(path, dll_path).map_err(|e| e.to_string())?;
        if entries.len() > MAX_ZIP_ENTRIES {
            return Err("entry_count".into());
        }
        let mut seen = HashSet::new();
        let mut total: u64 = 0;
        let mut imgs = 0usize;
        for e in &entries {
            if e.is_encrypted {
                return Err("password_protected".into());
            }
            if e.is_dir {
                continue;
            }
            if !zip_name_safe(&e.name) || e.redir_type != 0 || ((e.file_attr & 0xF000) == 0xA000 && e.host_os == 3) {
                return Err("unsafe_member".into());
            }
            if !seen.insert(e.name.to_ascii_lowercase()) {
                return Err("duplicate_member".into());
            }
            total = total.checked_add(e.unp_size).ok_or("archive_total_limit")?;
            if total > MAX_ZIP_TOTAL_UNP {
                return Err("archive_total_limit".into());
            }
            if is_image_name(&e.name) {
                if e.unp_size > MAX_IMAGE_UNP {
                    return Err("image_limit".into());
                }
                imgs += 1;
            }
        }
        if imgs == 0 {
            return Err("no_images".into());
        }
        if imgs > MAX_COMIC_PAGES {
            return Err("page_limit".into());
        }
        Ok(serde_json::json!({"kind": "comic", "format": "cbr", "family": "comic", "page_images": imgs}))
    }
    #[cfg(not(windows))]
    {
        let _ = (path, dll_path);
        Err("cbr_unsupported_platform".into())
    }
}

fn op_probe(path: &str, input: &str) -> String {
    let iv = input_val(input);
    let orig_name = if vstr(&iv, "name").is_empty() { path } else { vstr(&iv, "name") };
    let dll_path = dll_path_from(&iv);
    let size = match std::fs::metadata(path) {
        Ok(m) => m.len(),
        Err(e) => return err_json("invalid_path", &format!("无法读取文件: {}", e)),
    };
    if size == 0 {
        return err_json("empty_file", "文件为空");
    }
    if size > MAX_BOOK_BYTES {
        return err_json("too_large", "出版物超过 30 MiB 上限");
    }
    let sha = match sha256_file(Path::new(path)) {
        Ok(s) => s,
        Err(e) => return err_json("io_error", &format!("摘要读取失败: {}", e)),
    };
    let head = match std::fs::read(path) {
        Ok(b) => b,
        Err(e) => return err_json("io_error", &format!("文件读取失败: {}", e)),
    };
    // Non-ZIP/RAR binary executable guard.
    if head.starts_with(b"MZ") || head.starts_with(b"\x7fELF") {
        return err_json("unsupported", "可执行文件不是出版物");
    }
    if head.starts_with(b"Rar!\x1a\x07") {
        match probe_cbr(path, &dll_path) {
            Ok(mut v) => {
                v["ok"] = serde_json::json!(true);
                v["source_sha256"] = serde_json::json!(sha);
                v["size"] = serde_json::json!(size);
                v["parser_version"] = serde_json::json!(PARSER_VERSION);
                return v.to_string();
            }
            Err(c) => return rar_err_to_json(&c),
        }
    }
    if head.starts_with(b"PK\x03\x04") || head.starts_with(b"PK\x05\x06") {
        return match probe_zip_kind(path, orig_name) {
            Ok(mut v) => {
                if v.get("kind").and_then(|x| x.as_str()) == Some("epub_zip") {
                    if let Some(mm) = ext_mismatch("epub", orig_name) {
                        return err_json("format_mismatch", &mm);
                    }
                    return serde_json::json!({
                        "ok": true, "kind": "delegate_epub", "format": "epub", "source_sha256": sha, "size": size
                    }).to_string();
                }
                if v.get("kind").and_then(|x| x.as_str()) == Some("comic") {
                    if let Some(mm) = ext_mismatch("cbz", orig_name) {
                        return err_json("format_mismatch", &mm);
                    }
                }
                if v.get("kind").and_then(|x| x.as_str()) == Some("zip_books") {
                    if let Some(mm) = ext_mismatch("zip", orig_name) {
                        return err_json("format_mismatch", &mm);
                    }
                }
                v["ok"] = serde_json::json!(true);
                v["source_sha256"] = serde_json::json!(sha);
                v["size"] = serde_json::json!(size);
                v["parser_version"] = serde_json::json!(PARSER_VERSION);
                v.to_string()
            }
            Err(c) => rar_err_to_json(&c),
        };
    }
    // PalmDB MOBI / KF8
    if head.len() >= 68 && &head[60..68] == b"BOOKMOBI" {
        if let Some(mm) = ext_mismatch("mobi", orig_name) {
            return err_json("format_mismatch", &mm);
        }
        let m = mobi_metadata_only(&head);
        let enc = m.get("encryption").and_then(|x| x.as_u64()).unwrap_or(0);
        if enc != 0 {
            return err_json("drm_protected", "MOBI/AZW 文件受 DRM 保护，不支持无 DRM 以外的内容");
        }
        if m.get("ok").and_then(|x| x.as_bool()) != Some(true) {
            let code = m.get("code").and_then(|x| x.as_str()).unwrap_or("mobi_invalid");
            return err_json(code, "MOBI 文件头损坏或不支持");
        }
        let ext = ext_lower(orig_name);
        let fmt = match ext.as_str() {
            ".azw" => "azw",
            ".azw3" => "azw3",
            _ => "mobi",
        };
        return serde_json::json!({
            "ok": true, "kind": "mobi", "format": fmt, "family": "mobi",
            "mobi_version": m["version"], "kf8": m["kf8"], "title": m["title"], "author": m["author"],
            "source_sha256": sha, "size": size, "parser_version": PARSER_VERSION
        }).to_string();
    }
    // MP3 / MP4 audio probed via audio_probe; classify here for formats.at routing.
    if head.starts_with(b"ID3") || (head.len() > 2 && head[0] == 0xFF && (head[1] & 0xE0) == 0xE0) {
        let ext = ext_lower(orig_name);
        if ext != ".mp3" {
            return err_json("format_mismatch", "MP3 内容与扩展名不一致");
        }
        return match audio_probe_mp3(path) {
            Ok(v) => {
                let mut out = v;
                out["ok"] = serde_json::json!(true);
                out["format"] = serde_json::json!("mp3");
                out["source_sha256"] = serde_json::json!(sha);
                out["size"] = serde_json::json!(size);
                out.to_string()
            }
            Err(e) => err_json("audio_invalid", &e),
        };
    }
    if head.len() >= 12 && &head[4..8] == b"ftyp" {
        let ext = ext_lower(orig_name);
        if ext != ".m4a" && ext != ".m4b" {
            return err_json("format_mismatch", "M4A/M4B 内容与扩展名不一致");
        }
        let fmt = if ext == ".m4b" { "m4b" } else { "m4a" };
        return match audio_probe_mp4(path) {
            Ok(mut v) => {
                v["ok"] = serde_json::json!(true);
                v["format"] = serde_json::json!(fmt);
                v["source_sha256"] = serde_json::json!(sha);
                v["size"] = serde_json::json!(size);
                v.to_string()
            }
            Err(e) => err_json("audio_invalid", &e),
        };
    }
    // XML / text formats
    if head.starts_with(b"%PDF-") {
        return err_json("delegate_pdf", "PDF 由 PDF 入口处理");
    }
    let text = decode_xml_or_text(&head);
    let trimmed = text.trim_start_matches('\u{feff}').trim_start();
    if trimmed.starts_with("<") {
        let ext = ext_lower(orig_name);
        if trimmed.contains("<FictionBook") || trimmed.contains(":FictionBook") {
            if ext != ".fb2" {
                return err_json("format_mismatch", &format!("FB2 内容不能作为 {} 导入", ext));
            }
            if !fb2_root_ok(trimmed) {
                return err_json("unsafe_xml", "FB2 含外部实体/DTD 或 XML 结构非法");
            }
            let (t, a) = xml_title_of_fb2(trimmed);
            return serde_json::json!({
                "ok": true, "kind": "fb2", "format": "fb2", "family": "reflow", "title": t, "author": a,
                "source_sha256": sha, "size": size, "parser_version": PARSER_VERSION
            }).to_string();
        }
        let low_start = trimmed[..trimmed.len().min(64)].to_ascii_lowercase();
        let is_mhtml = orig_name.to_ascii_lowercase().ends_with(".mhtml") || orig_name.to_ascii_lowercase().ends_with(".mht");
        if is_mhtml || low_start.starts_with("<!doctype") || low_start.starts_with("<html") || low_start.starts_with("<head") || low_start.starts_with("<body") || ext == ".html" || ext == ".htm" {
            let fmt = if ext == ".htm" { "htm" } else { "html" };
            return serde_json::json!({
                "ok": true, "kind": "html", "format": fmt, "family": "web",
                "source_sha256": sha, "size": size, "parser_version": PARSER_VERSION
            }).to_string();
        }
        return err_json("unsupported", "XML 内容不是支持的 FB2 或 HTML 文档");
    }
    // MIME multipart MHTML starts with From:/MIME-Version:/Subject: headers before boundary.
    if orig_name.to_ascii_lowercase().ends_with(".mhtml") || orig_name.to_ascii_lowercase().ends_with(".mht") {
        let head_txt = String::from_utf8_lossy(&head[..head.len().min(4096)]);
        if head_txt.contains("MIME-Version:") || head_txt.contains("Content-Type: multipart/") {
            let fmt = if ext_lower(orig_name) == ".mht" { "mht" } else { "mhtml" };
            return serde_json::json!({
                "ok": true, "kind": "mhtml", "format": fmt, "family": "web",
                "source_sha256": sha, "size": size, "parser_version": PARSER_VERSION
            }).to_string();
        }
        return err_json("mhtml_invalid", "MHTML 文件缺少 MIME 头");
    }
    // Plain text fallback only for known legacy extensions (delegated to legacy importer).
    let ext = ext_lower(orig_name);
    if ext == ".txt" || ext == ".md" || ext == ".markdown" {
        return serde_json::json!({"ok": true, "kind": "delegate_text", "format": if ext == ".txt" { "txt" } else { "md" }, "source_sha256": sha, "size": size}).to_string();
    }
    err_json("unsupported", "无法识别或不受支持的文件格式")
}

fn rar_err_to_json(code_msg: &str) -> String {
    let (code, msg) = if let Some((a, b)) = code_msg.split_once(':') {
        (a, format!("{} ({})", code_label_zh(a), b))
    } else {
        (code_msg, code_label_zh(code_msg).to_string())
    };
    err_json(code, &msg)
}

fn code_label_zh(code: &str) -> &str {
    match code {
        "entry_count" => "压缩包条目数超过预算上限",
        "entry_limit" => "压缩包成员解压字节超过单项上限",
        "image_limit" => "图片成员超过单项大小上限",
        "archive_total_limit" => "压缩包总解压字节超过预算上限",
        "ratio_limit" => "压缩包压缩比超过预算上限",
        "unsafe_member" => "压缩包含越界路径、链接或重名条目",
        "duplicate_member" => "压缩包含重复或大小写冲突成员名",
        "empty_archive" => "空压缩包无可导入书籍",
        "zip_no_books" => "压缩包内没有可识别的书籍成员",
        "no_images" => "漫画压缩包内没有支持的图片页",
        "page_limit" => "漫画页数超过上限",
        "fbz_member_missing" => "压缩 FB2 中未找到真实 FB2 成员",
        "password_protected" => "压缩包加密受密码保护，不支持导入",
        "unrar_digest_mismatch" => "内置 CBR 解压库摘要校验失败",
        "archive_corrupt" => "ZIP 容器损坏",
        "unsupported" => "格式不受支持",
        other => other,
    }
}

fn op_extract_member(path: &str, input: &str) -> String {
    let iv = input_val(input);
    let member = vstr(&iv, "member");
    let dest = vstr(&iv, "dest");
    let dll_path = dll_path_from(&iv);
    let max_bytes = iv.get("max_bytes").and_then(|x| x.as_u64()).unwrap_or(MAX_ENTRY_UNP);
    if member.is_empty() || !zip_name_safe(member) || dest.is_empty() {
        return err_json("unsafe_member", "成员名或目标路径不合法");
    }
    let dest_p = PathBuf::from(dest);
    if let Some(parent) = dest_p.parent() {
        if let Err(e) = std::fs::create_dir_all(parent) {
            return err_json("io_error", &format!("暂存目录不可写: {}", e));
        }
    }
    let raw = if path.starts_with("") && std::fs::read(path).map(|b| b.starts_with(b"Rar!\x1a\x07")).unwrap_or(false) {
        #[cfg(windows)]
        {
            if !rar::unrar_sha_matches(&dll_path) {
                return err_json("unrar_digest_mismatch", "内置 CBR 解压库摘要不符");
            }
            match rar::rar_extract_to_vec(path, &dll_path, member, max_bytes as usize) {
                Ok(v) => v,
                Err(e) => return rar_err_to_json(&e),
            }
        }
        #[cfg(not(windows))]
        {
            return err_json("unsupported", "平台不支持 RAR");
        }
    } else {
        match zip_read_entry(path, member, max_bytes) {
            Ok(v) => v,
            Err(e) => return rar_err_to_json(&e),
        }
    };
    if let Err(e) = std::fs::write(&dest_p, &raw) {
        return err_json("io_error", &format!("成员写出失败: {}", e));
    }
    let sha = sha256_bytes(&raw);
    if let Some(expect) = iv.get("expected_sha256").and_then(|x| x.as_str()) {
        if !expect.is_empty() && expect != sha {
            let _ = std::fs::remove_file(&dest_p);
            return err_json("digest_mismatch", "解压成员摘要与清单不符");
        }
    }
    serde_json::json!({"ok": true, "sha256": sha, "size": raw.len(), "dest": dest_p.to_string_lossy()}).to_string()
}

fn comic_info_xml(bytes: &[u8]) -> (String, String) {
    let txt = String::from_utf8_lossy(bytes).into_owned();
    if let Ok(doc) = XmlDoc::parse_with_options(&txt, XmlParseOpts { allow_dtd: false, nodes_limit: 100_000 }) {
        let mut title = String::new();
        let mut writer = String::new();
        for n in doc.descendants().filter(|n| n.is_element()) {
            let t = n.tag_name().name();
            if t == "Title" && title.is_empty() {
                title = n.text().unwrap_or("").trim().to_string();
            } else if t == "Writer" && writer.is_empty() {
                writer = n.text().unwrap_or("").trim().to_string();
            }
        }
        return (title, writer);
    }
    (String::new(), String::new())
}

struct RawComicItem {
    name: String,
    data: Result<Vec<u8>, String>,
}

fn collect_cbz_pages(path: &str) -> Result<(Vec<RawComicItem>, (String, String)), String> {
    let entries = zip_entries_checked(path)?;
    let mut names: Vec<String> = entries.iter().filter(|e| !e.is_dir && is_image_name(&e.name)).map(|e| e.name.clone()).collect();
    names.sort_by(|a, b| natural_cmp_str(a, b));
    if names.is_empty() {
        return Err("no_images".into());
    }
    if names.len() > MAX_COMIC_PAGES {
        return Err("page_limit".into());
    }
    let mut comic_info = Vec::new();
    for e in &entries {
        if !e.is_dir && e.name.eq_ignore_ascii_case("comicinfo.xml") {
            comic_info = zip_read_entry(path, &e.name, 1_048_576).unwrap_or_default();
            break;
        }
    }
    let mut items = Vec::new();
    for n in names {
        let data = zip_read_entry(path, &n, MAX_IMAGE_UNP);
        items.push(RawComicItem { name: n, data });
    }
    Ok((items, comic_info_xml(&comic_info)))
}

#[cfg(windows)]
fn collect_cbr_pages(path: &str, dll_path: &str) -> Result<(Vec<RawComicItem>, (String, String)), String> {
    if !rar::unrar_sha_matches(dll_path) {
        return Err("unrar_digest_mismatch".into());
    }
    // Single pass: first list image names, then walk and extract matching names one by one.
    let entries = rar::rar_probe_entries(path, dll_path)?;
    if entries.len() > MAX_ZIP_ENTRIES {
        return Err("entry_count".into());
    }
    let mut seen = HashSet::new();
    let mut total = 0u64;
    for e in &entries {
        if e.is_encrypted {
            return Err("password_protected".into());
        }
        if e.is_dir {
            continue;
        }
        if !zip_name_safe(&e.name) || e.redir_type != 0 || ((e.file_attr & 0xF000) == 0xA000 && e.host_os == 3) {
            return Err("unsafe_member".into());
        }
        if !seen.insert(e.name.to_ascii_lowercase()) {
            return Err("duplicate_member".into());
        }
        total = total.checked_add(e.unp_size).ok_or("archive_total_limit")?;
        if total > MAX_ZIP_TOTAL_UNP {
            return Err("archive_total_limit".into());
        }
        if is_image_name(&e.name) && e.unp_size > MAX_IMAGE_UNP {
            return Err("image_limit".into());
        }
    }
    let mut names: Vec<String> = entries.iter().filter(|e| !e.is_dir && is_image_name(&e.name)).map(|e| e.name.clone()).collect();
    names.sort_by(|a, b| natural_cmp_str(a, b));
    if names.is_empty() {
        return Err("no_images".into());
    }
    if names.len() > MAX_COMIC_PAGES {
        return Err("page_limit".into());
    }
    let wanted: HashSet<&str> = names.iter().map(|s| s.as_str()).collect();
    let mut map: HashMap<String, Result<Vec<u8>, String>> = HashMap::new();
    let mut ci = Vec::new();
    rar::rar_walk(path, dll_path, |e, done, data| {
        if done {
            if wanted.contains(e.name.as_str()) {
                map.insert(e.name.clone(), Ok(data.to_vec()));
            } else if e.name.eq_ignore_ascii_case("comicinfo.xml") {
                ci = data.to_vec();
            }
            return Ok((false, 0, false));
        }
        if wanted.contains(e.name.as_str()) || e.name.eq_ignore_ascii_case("comicinfo.xml") {
            let lim = if e.name.eq_ignore_ascii_case("comicinfo.xml") { 1_048_576 } else { MAX_IMAGE_UNP as usize };
            Ok((true, lim, false))
        } else {
            Ok((false, 0, false))
        }
    })?;
    let mut items = Vec::new();
    for n in names {
        let data = map.remove(&n).unwrap_or(Err("member_not_found".into()));
        items.push(RawComicItem { name: n, data });
    }
    Ok((items, comic_info_xml(&ci)))
}

fn write_comic_pages(items: Vec<RawComicItem>, dest_dir: &Path) -> serde_json::Value {
    let mut pages = Vec::new();
    let mut good = 0usize;
    for (idx, item) in items.into_iter().enumerate() {
        match item.data {
            Ok(bytes) => match verify_image(&bytes, &item.name) {
                Ok((w, h)) => {
                    let ext = ext_lower(&item.name).trim_start_matches('.').to_string();
                    let ext_clean = if ext.is_empty() { "bin" } else { ext.as_str() };
                    let fname = format!("page_{}.{}", idx, ext_clean);
                    let dst = dest_dir.join(&fname);
                    if std::fs::write(&dst, &bytes).is_ok() {
                        good += 1;
                        pages.push(serde_json::json!({
                            "index": idx, "page_number": idx + 1, "name": item.name, "file": fname,
                            "width": w, "height": h, "size": bytes.len(), "sha256": sha256_bytes(&bytes),
                            "ok": true, "error": ""
                        }));
                    } else {
                        pages.push(serde_json::json!({
                            "index": idx, "page_number": idx + 1, "name": item.name, "file": "",
                            "width": 0, "height": 0, "size": 0, "ok": false, "error": "io_write"
                        }));
                    }
                }
                Err(e) => pages.push(serde_json::json!({
                    "index": idx, "page_number": idx + 1, "name": item.name, "file": "",
                    "width": 0, "height": 0, "size": bytes.len(), "ok": false, "error": e
                })),
            },
            Err(e) => pages.push(serde_json::json!({
                "index": idx, "page_number": idx + 1, "name": item.name, "file": "",
                "width": 0, "height": 0, "size": 0, "ok": false, "error": e
            })),
        }
    }
    serde_json::json!({"pages": pages, "valid_pages": good, "page_count": pages.len()})
}

fn op_comic_project(path: &str, input: &str) -> String {
    let iv = input_val(input);
    let dest_dir = PathBuf::from(vstr(&iv, "dest_dir"));
    if dest_dir.as_os_str().is_empty() {
        return err_json("io_error", "缺少投影目标目录");
    }
    if let Err(e) = std::fs::create_dir_all(&dest_dir) {
        return err_json("io_error", &format!("无法创建漫画投影目录: {}", e));
    }
    let dll_path = dll_path_from(&iv);
    let is_rar = std::fs::read(path).map(|b| b.starts_with(b"Rar!\x1a\x07")).unwrap_or(false);
    let collected = if is_rar {
        #[cfg(windows)]
        {
            collect_cbr_pages(path, &dll_path)
        }
        #[cfg(not(windows))]
        {
            Err("cbr_unsupported_platform".into())
        }
    } else {
        collect_cbz_pages(path)
    };
    match collected {
        Ok((items, (title, author))) => {
            let mut res = write_comic_pages(items, &dest_dir);
            if res["valid_pages"].as_u64().unwrap_or(0) == 0 {
                return err_json("no_valid_images", "漫画内所有图片均损坏，无法阅读");
            }
            res["ok"] = serde_json::json!(true);
            res["title"] = serde_json::json!(title);
            res["author"] = serde_json::json!(author);
            res["format"] = serde_json::json!(if is_rar { "cbr" } else { "cbz" });
            res["family"] = serde_json::json!("comic");
            res["parser_version"] = serde_json::json!(PARSER_VERSION);
            res["cover_file"] = serde_json::json!(res["pages"].get(0).and_then(|p| p.get("file")).and_then(|f| f.as_str()).unwrap_or(""));
            let toc_arr: Vec<serde_json::Value> = res["pages"].as_array().map(|arr| arr.iter().map(|pg| serde_json::json!({"number": pg["page_number"], "title": pg["name"], "level": 1})).collect()).unwrap_or_default();
            let toc_s = serde_json::to_string(&toc_arr).unwrap_or_else(|_| "[]".into());
            let pages_s = serde_json::to_string(&res["pages"]).unwrap_or_else(|_| "[]".into());
            res["toc_s"] = serde_json::json!(toc_s);
            res["pages_s"] = serde_json::json!(pages_s);
            res["chapter_count"] = serde_json::json!(res["page_count"]);
            let mut hrefs_s = String::from("|");
            for i in 0..res["page_count"].as_u64().unwrap_or(0) {
                hrefs_s.push_str(&format!("page-{}|", i));
            }
            res["hrefs"] = serde_json::json!(hrefs_s);
            res.to_string()
        }
        Err(e) => rar_err_to_json(&e),
    }
}

fn op_comic_page_retry(path: &str, input: &str) -> String {
    let iv = input_val(input);
    let member = vstr(&iv, "name");
    let dest_dir = PathBuf::from(vstr(&iv, "dest_dir"));
    let idx = iv.get("index").and_then(|x| x.as_u64()).unwrap_or(0);
    let dll_path = dll_path_from(&iv);
    let is_rar = std::fs::read(path).map(|b| b.starts_with(b"Rar!\x1a\x07")).unwrap_or(false);
    let raw: Result<Vec<u8>, String> = if is_rar {
        #[cfg(windows)]
        {
            if !rar::unrar_sha_matches(&dll_path) {
                Err("unrar_digest_mismatch".into())
            } else {
                rar::rar_extract_to_vec(path, &dll_path, member, MAX_IMAGE_UNP as usize)
            }
        }
        #[cfg(not(windows))]
        {
            Err("unsupported".into())
        }
    } else {
        zip_read_entry(path, member, MAX_IMAGE_UNP)
    };
    match raw.and_then(|b| verify_image(&b, member).map(|d| (b, d))) {
        Ok((bytes, (w, h))) => {
            let ext = ext_lower(member).trim_start_matches('.').to_string();
            let fname = format!("page_{}.{}", idx, if ext.is_empty() { "bin".into() } else { ext });
            let dst = dest_dir.join(&fname);
            if let Err(e) = std::fs::write(&dst, &bytes) {
                return err_json("io_error", &format!("页重试写出失败: {}", e));
            }
            serde_json::json!({"ok": true, "index": idx, "file": fname, "width": w, "height": h, "sha256": sha256_bytes(&bytes)}).to_string()
        }
        Err(e) => err_json("bad_page", &format!("页仍无法解码: {}", e)),
    }
}

// ── Character set decoding ──

fn encoding_from_label(label: &str) -> &'static Encoding {
    let l = label.trim().trim_matches('"').trim_matches('\'').to_ascii_lowercase();
    if l == "utf-8" || l == "utf8" {
        return UTF_8;
    }
    if l == "gb2312" || l == "gbk" {
        return GBK;
    }
    Encoding::for_label(l.as_bytes()).unwrap_or(WINDOWS_1252)
}

fn decode_xml_bytes(b: &[u8]) -> Result<String, String> {
    if b.starts_with(&[0xEF, 0xBB, 0xBF]) {
        return std::str::from_utf8(&b[3..]).map(|s| s.to_string()).map_err(|_| "decode_error".into());
    }
    if b.starts_with(&[0xFF, 0xFE]) {
        let (s, _, bad) = encoding_rs::UTF_16LE.decode(&b[2..]);
        return if bad { Err("decode_error".into()) } else { Ok(s.into_owned()) };
    }
    if b.starts_with(&[0xFE, 0xFF]) {
        let (s, _, bad) = encoding_rs::UTF_16BE.decode(&b[2..]);
        return if bad { Err("decode_error".into()) } else { Ok(s.into_owned()) };
    }
    let head_len = b.len().min(512);
    let head_ascii: String = b[..head_len].iter().map(|&c| if c.is_ascii() { c as char } else { ' ' }).collect();
    let low = head_ascii.to_ascii_lowercase();
    if let Some(ep) = low.find("<?xml") {
        if let Some(enc_pos) = low[ep..].find("encoding") {
            let after = &head_ascii[ep + enc_pos + 8..];
            if let Some(eq) = after.find('=') {
                let tail = after[eq + 1..].trim_start();
                if let Some(q) = tail.chars().next() {
                    if q == '"' || q == '\'' {
                        if let Some(qe) = tail[1..].find(q) {
                            let label = &tail[1..1 + qe];
                            let enc = encoding_from_label(label);
                            if enc == UTF_8 {
                                return std::str::from_utf8(b).map(|s| s.to_string()).map_err(|_| "decode_error".into());
                            }
                            let (s, _, bad) = enc.decode(b);
                            return if bad { Err("decode_error".into()) } else { Ok(s.into_owned()) };
                        }
                    }
                }
            }
        }
    }
    std::str::from_utf8(b).map(|s| s.to_string()).map_err(|_| "decode_error".into())
}

fn decode_xml_or_text(b: &[u8]) -> String {
    match decode_xml_bytes(b) {
        Ok(s) => s,
        Err(_) => String::from_utf8_lossy(b).into_owned(),
    }
}

fn decode_html_bytes(b: &[u8]) -> String {
    if b.starts_with(&[0xEF, 0xBB, 0xBF]) {
        return UTF_8.decode(&b[3..]).0.into_owned();
    }
    let head_len = b.len().min(8192);
    let head_lower = String::from_utf8_lossy(&b[..head_len]).to_ascii_lowercase();
    if let Some(pos) = head_lower.find("charset") {
        let after = &head_lower[pos + 7..];
        if let Some(eq) = after.find('=') {
            let tail0 = after[eq + 1..].trim_start();
            let tail = tail0.trim_start_matches(|c| c == '"' || c == '\'');
            let label: String = tail.chars().take(32).take_while(|c| *c != '"' && *c != '\'' && *c != ';' && *c != ' ' && *c != '>' && *c != '/').collect();
            let enc = encoding_from_label(&label);
            return enc.decode(b).0.into_owned();
        }
    }
    UTF_8.decode(b).0.into_owned()
}

// ── MOBI6 / KF8 parser (aligned with foliate-mobi.js semantics) ──

#[derive(Clone)]
struct MobiHdr {
    compression: u16,
    num_text: u16,
    encryption: u16,
    encoding: u32,
    version: u32,
    resource_start: u32,
    huffcdic: u32,
    num_huffcdic: u32,
    trailing_flags: u32,
    indx: u32,
    fdst: u32,
    frag: u32,
    skel: u32,
    guide: u32,
    title_off: u32,
    title_len: u32,
    exth: HashMap<u32, Vec<Vec<u8>>>,
}

fn pdb_record_ranges(b: &[u8]) -> Result<Vec<(usize, usize)>, String> {
    if b.len() < 78 || &b[60..68] != b"BOOKMOBI" {
        return Err("mobi_invalid".into());
    }
    let n = u16be(b, 76).unwrap_or(0) as usize;
    if n == 0 || 78 + n * 8 > b.len() {
        return Err("mobi_invalid_records".into());
    }
    let mut offs = Vec::with_capacity(n + 1);
    for i in 0..n {
        let o = u32be(b, 78 + i * 8).unwrap_or(0) as usize;
        offs.push(o);
    }
    offs.push(b.len());
    for i in 0..n {
        if offs[i] >= offs[i + 1] || offs[i + 1] > b.len() {
            return Err("mobi_invalid_offsets".into());
        }
    }
    Ok((0..n).map(|i| (offs[i], offs[i + 1])).collect())
}

fn parse_exth(b: &[u8]) -> HashMap<u32, Vec<Vec<u8>>> {
    let mut out: HashMap<u32, Vec<Vec<u8>>> = HashMap::new();
    if b.len() < 12 || &b[0..4] != b"EXTH" {
        return out;
    }
    let len = u32be(b, 4).unwrap_or(0) as usize;
    let cnt = u32be(b, 8).unwrap_or(0) as usize;
    if len < 12 || len > b.len() {
        return out;
    }
    let mut o = 12usize;
    let mut guard = 0;
    while o + 8 <= len && guard < cnt.max(1024) && guard < 8192 {
        guard += 1;
        let t = u32be(b, o).unwrap_or(0);
        let l = u32be(b, o + 4).unwrap_or(0) as usize;
        if l < 8 || o + l > len {
            break;
        }
        out.entry(t).or_default().push(b[o + 8..o + l].to_vec());
        o += l;
    }
    out
}

fn parse_mobi_hdr(rec0: &[u8]) -> Result<MobiHdr, String> {
    if rec0.len() < 248 || u32be(rec0, 16).is_none() || &rec0[16..20] != b"MOBI" {
        return Err("mobi_missing_header".into());
    }
    let mlen = u32be(rec0, 20).unwrap_or(0) as usize;
    let mut exth = HashMap::new();
    if rec0.len() >= 16 + mlen + 12 {
        let exth_flag = u32be(rec0, 128).unwrap_or(0);
        if exth_flag & 0x40 != 0 {
            exth = parse_exth(&rec0[16 + mlen..]);
        }
    }
    Ok(MobiHdr {
        compression: u16be(rec0, 0).unwrap_or(0),
        num_text: u16be(rec0, 8).unwrap_or(0),
        encryption: u16be(rec0, 12).unwrap_or(0),
        encoding: u32be(rec0, 28).unwrap_or(1252),
        version: u32be(rec0, 36).unwrap_or(0),
        resource_start: u32be(rec0, 108).unwrap_or(0),
        huffcdic: u32be(rec0, 112).unwrap_or(0xFFFFFFFF),
        num_huffcdic: u32be(rec0, 116).unwrap_or(0),
        trailing_flags: u32be(rec0, 240).unwrap_or(0),
        indx: u32be(rec0, 244).unwrap_or(0xFFFFFFFF),
        fdst: u32be(rec0, 192).unwrap_or(0xFFFFFFFF),
        frag: u32be(rec0, 248).unwrap_or(0xFFFFFFFF),
        skel: u32be(rec0, 252).unwrap_or(0xFFFFFFFF),
        guide: u32be(rec0, 260).unwrap_or(0xFFFFFFFF),
        title_off: u32be(rec0, 84).unwrap_or(0),
        title_len: u32be(rec0, 88).unwrap_or(0),
        exth,
    })
}

fn decode_mobi_str(b: &[u8], encoding: u32) -> String {
    if encoding == 65001 {
        UTF_8.decode(b).0.into_owned()
    } else {
        WINDOWS_1252.decode(b).0.into_owned()
    }
}

fn exth_str_first(h: &MobiHdr, key: u32, encoding: u32) -> String {
    h.exth.get(&key).and_then(|v| v.first()).map(|b| decode_mobi_str(b, encoding)).unwrap_or_default()
}

fn exth_u32_first(h: &MobiHdr, key: u32) -> Option<u32> {
    h.exth.get(&key).and_then(|v| v.first()).and_then(|b| u32be(b, 0))
}

fn mobi_metadata_only(b: &[u8]) -> serde_json::Value {
    let ranges = match pdb_record_ranges(b) {
        Ok(r) => r,
        Err(e) => return serde_json::json!({"ok": false, "code": e}),
    };
    let (s, e) = ranges[0];
    let hdr = match parse_mobi_hdr(&b[s..e]) {
        Ok(h) => h,
        Err(c) => return serde_json::json!({"ok": false, "code": c}),
    };
    let is_kf8 = hdr.version >= 8 || (exth_u32_first(&hdr, 121).map(|v| v != 0xFFFFFFFF).unwrap_or(false));
    let t_off = hdr.title_off as usize;
    let t_end = (hdr.title_off + hdr.title_len) as usize;
    let title = if !exth_str_first(&hdr, 503, hdr.encoding).is_empty() {
        exth_str_first(&hdr, 503, hdr.encoding)
    } else if t_end <= e - s && t_end > t_off {
        decode_mobi_str(&b[s + t_off..s + t_end], hdr.encoding)
    } else {
        "未命名 MOBI".to_string()
    };
    let author = exth_str_first(&hdr, 100, hdr.encoding);
    serde_json::json!({
        "ok": true, "encryption": hdr.encryption, "version": hdr.version, "kf8": is_kf8,
        "title": title, "author": author, "compression": hdr.compression
    })
}

fn get_var_len(b: &[u8], pos: usize) -> (usize, usize) {
    let mut value: u32 = 0;
    let mut length = 0usize;
    for i in pos..(pos + 4).min(b.len()) {
        let byte = b[i];
        value = (value << 7) | ((byte & 0x7f) as u32);
        length += 1;
        if byte & 0x80 != 0 {
            break;
        }
    }
    (value as usize, length)
}

fn var_len_from_end(b: &[u8]) -> usize {
    if b.is_empty() {
        return 0;
    }
    let start = b.len().saturating_sub(4);
    let mut value: usize = 0;
    for &byte in &b[start..] {
        if byte & 0x80 != 0 {
            value = 0;
        }
        value = (value << 7) | ((byte & 0x7f) as usize);
    }
    value
}

fn count_bits_set(mut x: u32) -> u32 {
    let mut n = 0;
    while x > 0 {
        if x & 1 != 0 {
            n += 1;
        }
        x >>= 1;
    }
    n
}

fn count_unset_end(mut x: u32) -> u32 {
    let mut n = 0;
    while x & 1 == 0 && x != 0 {
        x >>= 1;
        n += 1;
    }
    n
}

fn palmdoc_decompress(input: &[u8], cap: usize) -> Result<Vec<u8>, String> {
    let mut out = Vec::with_capacity(input.len() * 2);
    let mut i = 0usize;
    while i < input.len() {
        let byte = input[i];
        if byte == 0 {
            out.push(0);
        } else if byte <= 8 {
            let end = (i + 1 + byte as usize).min(input.len());
            for &x in &input[i + 1..end] {
                out.push(x);
            }
            i = end;
            continue;
        } else if byte <= 0x7f {
            out.push(byte);
        } else if byte <= 0xbf {
            if i + 1 >= input.len() {
                return Err("palmdoc_truncated".into());
            }
            let word = ((byte as usize) << 8) | input[i + 1] as usize;
            let distance = (word & 0x3fff) >> 3;
            let length = (word & 7) + 3;
            i += 1;
            if distance == 0 || distance > out.len() {
                return Err("palmdoc_bad_distance".into());
            }
            for _ in 0..length {
                let v = out[out.len() - distance];
                out.push(v);
            }
        } else {
            out.push(32);
            out.push(byte ^ 0x80);
        }
        if out.len() > cap {
            return Err("record_output_limit".into());
        }
        i += 1;
    }
    Ok(out)
}

struct HuffCdic {
    table1: Vec<(bool, u32, u32)>,
    table2: Vec<(u32, u32)>,
    dict: Vec<(Vec<u8>, bool)>,
}

fn read32_bits(data: &[u8], from_bit: usize) -> u32 {
    let start_byte = from_bit >> 3;
    let end = from_bit + 32;
    let end_byte = end >> 3;
    let mut bits: u64 = 0;
    for i in start_byte..=end_byte {
        let v = data.get(i).copied().unwrap_or(0) as u64;
        bits = (bits << 8) | v;
    }
    let shift = 8 - (end & 7);
    ((bits >> shift) & 0xffff_ffff) as u32
}

impl HuffCdic {
    fn new(records: &HashMap<usize, &[u8]>, base: u32, num: u32) -> Result<Self, String> {
        let hrec = *records.get(&(base as usize)).ok_or("huff_missing")?;
        if hrec.len() < 16 || &hrec[0..4] != b"HUFF" {
            return Err("huff_invalid".into());
        }
        let off1 = u32be(hrec, 8).unwrap_or(0) as usize;
        let off2 = u32be(hrec, 12).unwrap_or(0) as usize;
        let mut table1 = Vec::with_capacity(256);
        for i in 0..256 {
            let x = u32be(hrec, off1 + i * 4).ok_or("huff_table1_oob")?;
            table1.push((x & 0x80 != 0, x & 0x1f, x >> 8));
        }
        let mut table2 = vec![(0u32, 0u32)];
        for i in 0..32 {
            let a = u32be(hrec, off2 + i * 8).ok_or("huff_table2_oob")?;
            let b = u32be(hrec, off2 + i * 8 + 4).ok_or("huff_table2_oob")?;
            table2.push((a, b));
        }
        let mut dict = Vec::new();
        for i in 1..num {
            let rec = *records.get(&((base + i) as usize)).ok_or("cdic_missing")?;
            if rec.len() < 16 || &rec[0..4] != b"CDIC" {
                return Err("cdic_invalid".into());
            }
            let len = u32be(rec, 4).unwrap_or(0) as usize;
            let total_entries = u32be(rec, 8).unwrap_or(0) as usize;
            let code_len = u32be(rec, 12).unwrap_or(0);
            if code_len > 16 {
                return Err("cdic_bad_codelen".into());
            }
            let n = (1usize << code_len).min(total_entries.saturating_sub(dict.len()));
            if len >= rec.len() {
                return Err("cdic_bad_offset".into());
            }
            let buf = &rec[len..];
            for j in 0..n {
                let o = u16be(buf, j * 2).ok_or("cdic_entry_oob")? as usize;
                let x = u16be(buf, o).ok_or("cdic_entry_oob")?;
                let length = (x & 0x7fff) as usize;
                let decomp = (x & 0x8000) != 0;
                if o + 2 + length > buf.len() {
                    return Err("cdic_slice_oob".into());
                }
                dict.push((buf[o + 2..o + 2 + length].to_vec(), decomp));
            }
        }
        Ok(Self { table1, table2, dict })
    }

    fn decompress(&mut self, data: &[u8], depth: usize, out_cap: usize) -> Result<Vec<u8>, String> {
        if depth > 16 {
            return Err("huff_recursion".into());
        }
        let mut out = Vec::new();
        let bit_len = data.len() * 8;
        let mut i = 0usize;
        while i < bit_len {
            let bits = read32_bits(data, i);
            let (found, cl0, v0) = self.table1[(bits >> 24) as usize];
            let mut code_len = cl0;
            let value;
            if !found {
                while code_len < 32 {
                    let shift = if code_len >= 32 { 0 } else { 32 - code_len } as u32;
                    let prefix = if shift >= 32 { bits } else { (bits as u32).wrapping_shr(shift) };
                    if prefix < self.table2[code_len as usize].0 {
                        code_len += 1;
                    } else {
                        break;
                    }
                }
                if code_len == 0 || code_len > 32 {
                    return Err("huff_bad_code".into());
                }
                value = self.table2[code_len as usize].1;
            } else {
                if code_len == 0 || code_len > 32 {
                    return Err("huff_bad_codelen".into());
                }
                value = v0;
            }
            let code = value.wrapping_sub(bits >> (32 - code_len));
            if i + code_len as usize > bit_len {
                break;
            }
            i += code_len as usize;
            let idx = code as usize;
            if idx >= self.dict.len() {
                return Err("huff_code_oob".into());
            }
            let (val, is_dec) = self.dict[idx].clone();
            let piece = if is_dec {
                val
            } else {
                let r = self.decompress(&val, depth + 1, out_cap)?;
                self.dict[idx] = (r.clone(), true);
                r
            };
            if out.len().saturating_add(piece.len()) > out_cap {
                return Err("record_output_limit".into());
            }
            out.extend_from_slice(&piece);
        }
        Ok(out)
    }
}

struct MobiBook<'a> {
    b: &'a [u8],
    ranges: Vec<(usize, usize)>,
    start: usize,
    hdr: MobiHdr,
    huff: Option<HuffCdic>,
}

impl<'a> MobiBook<'a> {
    fn new(b: &'a [u8]) -> Result<Self, String> {
        let ranges = pdb_record_ranges(b)?;
        let (s0, e0) = ranges[0];
        let h0 = parse_mobi_hdr(&b[s0..e0])?;
        let mut start = 0usize;
        let mut hdr = h0;
        if hdr.version < 8 {
            if let Some(boundary) = exth_u32_first(&hdr, 121) {
                if boundary != 0xFFFFFFFF && (boundary as usize) < ranges.len() {
                    let bs = boundary as usize;
                    let (bs_o, be_o) = ranges[bs];
                    if let Ok(hk) = parse_mobi_hdr(&b[bs_o..be_o]) {
                        if hk.version >= 8 {
                            start = bs;
                            hdr = hk;
                        }
                    }
                }
            }
        }
        if hdr.encryption != 0 {
            return Err("drm_protected".into());
        }
        let mut book = Self { b, ranges, start, hdr, huff: None };
        if book.hdr.compression == 17480 {
            let mut map: HashMap<usize, &'a [u8]> = HashMap::new();
            for i in 0..book.ranges.len() {
                let (s, e) = book.ranges[i];
                map.insert(i, &b[s..e]);
            }
            // build_huff relative to book.start? Foliate loadRecord(index) adds this.#start!
            // So base = start + huffcdic; num_huffcdic relative to start.
            let mut rel: HashMap<usize, &'a [u8]> = HashMap::new();
            for i in 0..book.ranges.len().saturating_sub(book.start) {
                let (s, e) = book.ranges[book.start + i];
                rel.insert(i, &b[s..e]);
            }
            let h = HuffCdic::new(&rel, book.hdr.huffcdic, book.hdr.num_huffcdic)?;
            book.huff = Some(h);
        }
        Ok(book)
    }

    fn record(&self, rel_idx: usize) -> Result<&'a [u8], String> {
        let abs = self.start.checked_add(rel_idx).ok_or("mobi_rec_oob")?;
        if abs >= self.ranges.len() {
            return Err("mobi_rec_oob".into());
        }
        let (s, e) = self.ranges[abs];
        Ok(&self.b[s..e])
    }

    fn decode(&self, bytes: &[u8]) -> String {
        decode_mobi_str(bytes, self.hdr.encoding)
    }

    fn remove_trailing(&self, mut data: Vec<u8>) -> Vec<u8> {
        let tf = self.hdr.trailing_flags;
        let multibyte = (tf & 1) != 0;
        let ntrail = count_bits_set(tf >> 1);
        for _ in 0..ntrail {
            if data.is_empty() {
                break;
            }
            let l = var_len_from_end(&data);
            if l == 0 || l > data.len() {
                break;
            }
            data.truncate(data.len() - l);
        }
        if multibyte && !data.is_empty() {
            let l = ((data[data.len() - 1] & 3) as usize) + 1;
            if l <= data.len() {
                data.truncate(data.len() - l);
            }
        }
        data
    }

    fn load_text(&mut self, i: usize) -> Result<Vec<u8>, String> {
        let raw = self.record(i + 1)?;
        let clean = self.remove_trailing(raw.to_vec());
        match self.hdr.compression {
            1 => Ok(clean),
            2 => palmdoc_decompress(&clean, 4 * 1024 * 1024),
            17480 => {
                let mut h = self.huff.take().ok_or("huff_not_init")?;
                let r = h.decompress(&clean, 0, 4 * 1024 * 1024);
                self.huff = Some(h);
                r
            }
            _ => Err(format!("mobi_unknown_compression:{}", self.hdr.compression)),
        }
    }

    fn load_all_text(&mut self, max_total: usize) -> Result<Vec<u8>, String> {
        let mut all = Vec::new();
        let n = self.hdr.num_text as usize;
        for i in 0..n {
            let chunk = self.load_text(i)?;
            if all.len().saturating_add(chunk.len()) > max_total {
                return Err("mobi_text_too_large".into());
            }
            all.extend_from_slice(&chunk);
        }
        Ok(all)
    }
}

// INDX / TAGX / CNCX index parser (ported from foliate-mobi.js getIndexData).
type TagMap = HashMap<u32, Vec<u32>>;

fn mobi_index_data(m: &MobiBook, indx_idx: u32) -> Result<(Vec<(String, TagMap)>, HashMap<u32, String>), String> {
    if indx_idx == 0xFFFFFFFF {
        return Ok((Vec::new(), HashMap::new()));
    }
    let idx_rec = m.record(indx_idx as usize)?;
    if idx_rec.len() < 56 || &idx_rec[0..4] != b"INDX" {
        return Err("indx_invalid".into());
    }
    let idx_len = u32be(idx_rec, 4).unwrap_or(0) as usize;
    let num_records = u32be(idx_rec, 24).unwrap_or(0) as usize;
    let encoding = u32be(idx_rec, 28).unwrap_or(65001);
    let num_cncx = u32be(idx_rec, 52).unwrap_or(0) as usize;
    if idx_len >= idx_rec.len() || num_records > 65536 || num_cncx > 4096 {
        return Err("indx_budget".into());
    }
    let tagx = &idx_rec[idx_len..];
    if tagx.len() < 12 || &tagx[0..4] != b"TAGX" {
        return Err("tagx_invalid".into());
    }
    let tagx_len = u32be(tagx, 4).unwrap_or(0) as usize;
    let nctrl = u32be(tagx, 8).unwrap_or(0) as usize;
    if tagx_len < 12 || tagx_len > tagx.len() || (tagx_len - 12) % 4 != 0 {
        return Err("tagx_length".into());
    }
    let mut tag_table: Vec<[u8; 4]> = Vec::new();
    for i in 0..((tagx_len - 12) / 4) {
        let p = 12 + i * 4;
        tag_table.push([tagx[p], tagx[p + 1], tagx[p + 2], tagx[p + 3]]);
    }
    let mut cncx: HashMap<u32, String> = HashMap::new();
    let mut cncx_off: u32 = 0;
    for i in 0..num_cncx {
        let r = m.record((indx_idx as usize) + num_records + i + 1)?;
        let mut pos = 0usize;
        while pos < r.len() {
            let index = pos;
            let (value, length) = get_var_len(r, pos);
            pos += length;
            if length == 0 || pos + value > r.len() {
                break;
            }
            cncx.insert(cncx_off.wrapping_add(index as u32), decode_mobi_str(&r[pos..pos + value], encoding));
            pos += value;
        }
        cncx_off = cncx_off.wrapping_add(0x10000);
    }
    let mut table = Vec::new();
    for i in 0..num_records {
        let rec = m.record((indx_idx as usize) + 1 + i)?;
        if rec.len() < 40 || &rec[0..4] != b"INDX" {
            continue;
        }
        let idxt = u32be(rec, 20).unwrap_or(0) as usize;
        let cnt = u32be(rec, 24).unwrap_or(0) as usize;
        for j in 0..cnt {
            let off_off = idxt + 4 + 2 * j;
            let offset = u16be(rec, off_off).ok_or("indx_idxt_oob")? as usize;
            let nlen = *rec.get(offset).ok_or("indx_name_oob")? as usize;
            if offset + 1 + nlen > rec.len() {
                return Err("indx_name_trunc".into());
            }
            let name = decode_mobi_str(&rec[offset + 1..offset + 1 + nlen], encoding);
            let start_pos = offset + 1 + nlen;
            let mut tags: Vec<(u32, Option<u32>, Option<u32>, u32)> = Vec::new();
            let mut ctrl_idx = 0usize;
            let mut pos = start_pos + nctrl;
            for [tag, num_values, mask, end] in &tag_table {
                if end & 1 != 0 {
                    ctrl_idx += 1;
                    continue;
                }
                let cpos = start_pos + ctrl_idx;
                let byte_v = rec.get(cpos).copied().unwrap_or(0) & mask;
                if byte_v as u32 == *mask as u32 {
                    if count_bits_set(*mask as u32) > 1 {
                        let (v, l) = get_var_len(rec, pos);
                        tags.push((*tag as u32, None, Some(v as u32), *num_values as u32));
                        pos += l;
                    } else {
                        tags.push((*tag as u32, Some(1), None, *num_values as u32));
                    }
                } else {
                    let shift = count_unset_end(*mask as u32);
                    tags.push((*tag as u32, Some((byte_v >> shift) as u32), None, *num_values as u32));
                }
            }
            let mut tm: TagMap = HashMap::new();
            for (tag, vc, vb, nv) in tags {
                let mut vals = Vec::new();
                if let Some(count) = vc {
                    let total = (count as usize).saturating_mul(nv as usize);
                    if total > 100_000 {
                        return Err("indx_tag_budget".into());
                    }
                    for _ in 0..total {
                        let (v, l) = get_var_len(rec, pos);
                        if l == 0 {
                            break;
                        }
                        vals.push(v as u32);
                        pos += l;
                    }
                } else if let Some(vbytes) = vb {
                    let mut count = 0usize;
                    let mut guard = 0;
                    while count < vbytes as usize && guard < 10_000 {
                        guard += 1;
                        let (v, l) = get_var_len(rec, pos);
                        if l == 0 {
                            break;
                        }
                        vals.push(v as u32);
                        pos += l;
                        count += l;
                    }
                }
                tm.insert(tag, vals);
            }
            table.push((name, tm));
        }
    }
    Ok((table, cncx))
}

fn tm0(tm: &TagMap, tag: u32) -> u32 {
    tm.get(&tag).and_then(|v| v.first()).copied().unwrap_or(0)
}

fn strip_pagebreak_tags(s: &str) -> String {
    // Remove <mbp:pagebreak...> or <pagebreak...> ASCII case-insensitively.
    let bytes = s.as_bytes();
    let lower: Vec<u8> = bytes.iter().map(|b| b.to_ascii_lowercase()).collect();
    let mut out = String::with_capacity(s.len());
    let mut i = 0usize;
    while i < s.len() {
        if bytes[i] == b'<' {
            let mut j = i + 1;
            while j < lower.len() && (lower[j] == b' ' || lower[j] == b'\t' || lower[j] == b'\n' || lower[j] == b'\r') {
                j += 1;
            }
            if lower[j..].starts_with(b"mbp:pagebreak") {
                j += b"mbp:pagebreak".len();
            } else if lower[j..].starts_with(b"pagebreak") {
                j += b"pagebreak".len();
            } else {
                out.push(bytes[i] as char);
                i += 1;
                continue;
            }
            while j < lower.len() && lower[j] != b'>' {
                j += 1;
            }
            if j < lower.len() {
                i = j + 1;
                continue;
            }
        }
        // Advance one char (UTF-8 safe) — decode via next char boundary.
        let ch_len = s[i..].chars().next().map(|c| c.len_utf8()).unwrap_or(1);
        out.push_str(&s[i..(i + ch_len).min(s.len())]);
        i += ch_len;
    }
    out
}

fn find_pagebreak_offsets(raw: &[u8]) -> Vec<usize> {
    let mut out = Vec::new();
    let lower: Vec<u8> = raw.iter().map(|b| b.to_ascii_lowercase()).collect();
    let mut i = 0usize;
    while i + 4 < lower.len() {
        if lower[i] == b'<' {
            let mut j = i + 1;
            while j < lower.len() && (lower[j] == b' ' || lower[j] == b'\t' || lower[j] == b'\n' || lower[j] == b'\r') {
                j += 1;
            }
            let rest = &lower[j..(j + 20).min(lower.len())];
            if rest.starts_with(b"mbp:pagebreak") || rest.starts_with(b"pagebreak") {
                out.push(i);
                if let Some(gt) = lower[j..].iter().position(|&c| c == b'>') {
                    i = j + gt + 1;
                    continue;
                }
            }
        }
        i += 1;
    }
    out
}

struct MobiProjection {
    title: String,
    author: String,
    // One entry per Foliate section (same count and order)
    sections_html: Vec<String>,
    toc: Vec<serde_json::Value>, // {label, chapter (1-based), level, href}
    page_progression_rtl: bool,
    pre_paginated: bool,
}

fn project_mobi(b: &[u8], fallback_title: &str) -> Result<MobiProjection, String> {
    let mut m = MobiBook::new(b)?;
    let raw_all = m.load_all_text(128 * 1024 * 1024)?;
    let title0 = exth_str_first(&m.hdr, 503, m.hdr.encoding);
    let title = if !title0.is_empty() {
        title0
    } else {
        let t_off = m.hdr.title_off as usize;
        let t_end = t_off + m.hdr.title_len as usize;
        let (s0, _) = m.ranges[0];
        if t_end > t_off && s0 + t_end <= m.b.len() {
            let t = decode_mobi_str(&m.b[s0 + t_off..s0 + t_end], m.hdr.encoding);
            if t.trim().is_empty() { fallback_title.to_string() } else { t }
        } else {
            fallback_title.to_string()
        }
    };
    let author = exth_str_first(&m.hdr, 100, m.hdr.encoding);
    let pdir = exth_str_first(&m.hdr, 527, m.hdr.encoding);
    let fixed_layout = exth_str_first(&m.hdr, 122, m.hdr.encoding) == "true";
    if m.hdr.version < 8 && m.start == 0 {
        // MOBI6
        let mut starts = vec![0usize];
        for off in find_pagebreak_offsets(&raw_all) {
            starts.push(off);
        }
        starts.sort_unstable();
        starts.dedup();
        let mut sections_html = Vec::new();
        for (i, st) in starts.iter().enumerate() {
            let en = starts.get(i + 1).copied().unwrap_or(raw_all.len());
            let slice = &raw_all[(*st).min(raw_all.len())..en.min(raw_all.len())];
            let txt = strip_pagebreak_tags(&decode_mobi_str(slice, m.hdr.encoding));
            sections_html.push(txt);
        }
        // TOC: prefer NCX (mobi.indx) when available; else guide TOC page filepos links; else section headings.
        let mut toc = Vec::new();
        if m.hdr.indx != 0xFFFFFFFF {
            if let Ok((table, cncx)) = mobi_index_data(&m, m.hdr.indx) {
                for (idx, (_name, tm)) in table.iter().enumerate() {
                    if tm.get(&4).map(|v| v.first() == Some(&0)).unwrap_or(true) || !tm.contains_key(&4) {
                        let label_key = tm.get(&3).and_then(|v| v.first()).copied();
                        let label = label_key.and_then(|k| cncx.get(&k)).cloned().unwrap_or_default();
                        if !label.is_empty() {
                            toc.push(serde_json::json!({"label": label, "chapter": idx + 1, "level": 1}));
                        }
                    }
                }
            }
        }
        if toc.is_empty() {
            // Extract <a filepos="N">label</a> from all sections in order.
            let full_html = sections_html.join("\n");
            for (label, pos) in scan_filepos_links(&full_html) {
                let mut sec = 0usize;
                for (i, st) in starts.iter().enumerate() {
                    if *st <= pos {
                        sec = i;
                    }
                }
                toc.push(serde_json::json!({"label": label, "chapter": sec + 1, "level": 1}));
            }
        }
        if toc.is_empty() {
            for (i, h) in sections_html.iter().enumerate() {
                let first = first_heading_text(h).unwrap_or_else(|| format!("第 {} 节", i + 1));
                toc.push(serde_json::json!({"label": first, "chapter": i + 1, "level": 1}));
            }
        }
        Ok(MobiProjection {
            title,
            author,
            sections_html,
            toc,
            page_progression_rtl: pdir == "rtl",
            pre_paginated: fixed_layout,
        })
    } else {
        // KF8 branch (also used when combo boundary selected)
        let full_raw = if !raw_all.is_empty() { raw_all } else { Vec::new() };
        let mut fdst_table: Vec<(usize, usize)> = Vec::new();
        if m.hdr.fdst != 0xFFFFFFFF {
            if let Ok(rec) = m.record(m.hdr.fdst as usize) {
                if rec.len() >= 12 && &rec[0..4] == b"FDST" {
                    let cnt = u32be(rec, 8).unwrap_or(0) as usize;
                    for i in 0..cnt.min(1_000_000) {
                        let o = 12 + i * 8;
                        let a = u32be(rec, o).unwrap_or(0) as usize;
                        let z = u32be(rec, o + 4).unwrap_or(0) as usize;
                        fdst_table.push((a, z));
                    }
                }
            }
        }
        let full_len = fdst_table.last().map(|x| x.1).unwrap_or(full_raw.len()).min(full_raw.len());
        let raw_use = &full_raw[..full_len.min(full_raw.len())];
        let (skel_raw, _) = mobi_index_data(&m, m.hdr.skel)?;
        let (frag_raw, cncx) = mobi_index_data(&m, m.hdr.frag)?;
        struct Skel { name: String, num_frag: usize, offset: usize, length: usize }
        struct Frag { insert_offset: usize, index: u32, offset: usize, length: usize, frag_index: usize }
        let skels: Vec<Skel> = skel_raw.iter().enumerate().map(|(i, (name, tm))| Skel {
            name: if name.is_empty() { format!("skel{}", i) } else { name.clone() },
            num_frag: tm0(tm, 1) as usize,
            offset: tm0(tm, 6) as usize,
            length: tm.get(&6).and_then(|v| v.get(1)).copied().unwrap_or(0) as usize,
        }).collect();
        let frags: Vec<Frag> = frag_raw.iter().enumerate().map(|(idx, (name, tm))| {
            let ioff = name.parse::<usize>().unwrap_or(0);
            Frag {
                insert_offset: ioff,
                index: tm0(tm, 4),
                offset: tm.get(&6).map(|v| v.first().copied().unwrap_or(0)).unwrap_or(0) as usize,
                length: tm.get(&6).and_then(|v| v.get(1)).copied().unwrap_or(0) as usize,
                frag_index: idx,
            }
        }).collect();
        let _ = cncx;
        struct SecPlan { skel_idx: usize, frags: Vec<usize>, start_in_raw: usize, length: usize, skel_len: usize, frag_ids: Vec<u32> }
        let mut plans: Vec<SecPlan> = Vec::new();
        let mut frag_cursor = 0usize;
        for (si, sk) in skels.iter().enumerate() {
            let fstart = frag_cursor;
            let fend = (fstart + sk.num_frag).min(frags.len());
            frag_cursor = fend;
            let slice: Vec<usize> = if fstart < fend { (fstart..fend).collect() } else { Vec::new() };
            let sum_fl: usize = slice.iter().map(|&fi| frags[fi].length).sum();
            let fids: Vec<u32> = slice.iter().map(|&fi| frags[fi].index).collect();
            plans.push(SecPlan {
                skel_idx: si,
                frags: slice,
                start_in_raw: sk.offset,
                length: sk.length + sum_fl,
                skel_len: sk.length,
                frag_ids: fids,
            });
        }
        let mut sections_html: Vec<String> = Vec::new();
        let mut fid_to_sec: HashMap<u32, usize> = HashMap::new();
        for (si, p) in plans.iter().enumerate() {
            if p.frags.is_empty() {
                sections_html.push(String::new());
                continue;
            }
            let start = p.start_in_raw.min(raw_use.len());
            let end = (start + p.length).min(raw_use.len());
            if start >= end {
                sections_html.push(String::new());
                continue;
            }
            let raw = &raw_use[start..end];
            let sk_len = p.skel_len.min(raw.len());
            let mut skeleton = raw[..sk_len].to_vec();
            for &fi in &p.frags {
                let frag = &frags[fi];
                let ins = frag.insert_offset.saturating_sub(p.start_in_raw).min(skeleton.len());
                let f_off = p.skel_len.saturating_add(frag.offset).min(raw.len());
                let f_end = (f_off + frag.length).min(raw.len());
                if f_off >= f_end {
                    continue;
                }
                let fbytes = &raw[f_off..f_end];
                let mut merged = Vec::with_capacity(skeleton.len() + fbytes.len());
                merged.extend_from_slice(&skeleton[..ins]);
                merged.extend_from_slice(fbytes);
                merged.extend_from_slice(&skeleton[ins..]);
                skeleton = merged;
            }
            for &fid in &p.frag_ids {
                fid_to_sec.entry(fid).or_insert(si);
            }
            sections_html.push(m.decode(&skeleton));
        }
        // NCX TOC
        let mut toc = Vec::new();
        if m.hdr.indx != 0xFFFFFFFF {
            if let Ok((table, cncx)) = mobi_index_data(&m, m.hdr.indx) {
                // Build flat list with parent chain to compute nesting level.
                let mut raw_items: Vec<(String, u32, u32, u32)> = Vec::new(); // (label, level, fid, off)
                for (idx, (_name, tm)) in table.iter().enumerate() {
                    let label_key = tm.get(&3).and_then(|v| v.first()).copied();
                    let label = label_key.and_then(|k| cncx.get(&k)).cloned().unwrap_or_default();
                    let pos = tm.get(&6).cloned().unwrap_or_default();
                    let fid = pos.get(0).copied().unwrap_or(0);
                    let off = pos.get(1).copied().unwrap_or(0);
                    // level: parent chain via tag 21 (index into table)
                    let mut level = 1u32;
                    let mut parent = tm.get(&21).and_then(|v| v.first()).copied();
                    let mut guard = 0;
                    while let Some(pidx) = parent {
                        if guard > 64 || (pidx as usize) >= table.len() {
                            break;
                        }
                        guard += 1;
                        level += 1;
                        parent = table[pidx as usize].1.get(&21).and_then(|v| v.first()).copied();
                    }
                    let _ = idx;
                    if !label.is_empty() {
                        raw_items.push((label, level, fid, off));
                    }
                }
                for (label, level, fid, _off) in raw_items {
                    let ch = fid_to_sec.get(&fid).map(|s| s + 1).unwrap_or(1);
                    toc.push(serde_json::json!({"label": label, "chapter": ch, "level": level as usize}));
                }
            }
        }
        if toc.is_empty() {
            for (i, h) in sections_html.iter().enumerate() {
                if let Some(t) = first_heading_text(h) {
                    toc.push(serde_json::json!({"label": t, "chapter": i + 1, "level": 1}));
                }
            }
        }
        Ok(MobiProjection {
            title,
            author,
            sections_html,
            toc,
            page_progression_rtl: pdir == "rtl",
            pre_paginated: fixed_layout,
        })
    }
}

fn scan_filepos_links(html: &str) -> Vec<(String, usize)> {
    let mut out = Vec::new();
    let lower = html.to_ascii_lowercase();
    let mut from = 0usize;
    while let Some(rel) = lower[from..].find("<a ") {
        let start = from + rel;
        let gt = match lower[start..].find('>') {
            Some(g) => start + g,
            None => break,
        };
        let endtag = match lower[gt..].find("</a>") {
            Some(e) => gt + e,
            None => break,
        };
        let tagpart = &html[start..gt];
        let tlow = &lower[start..gt];
        if let Some(fp) = tlow.find("filepos=") {
            let after = &tagpart[fp + 8..];
            let digits: String = after.chars().skip_while(|c| *c == '"' || *c == '\'').take_while(|c| c.is_ascii_digit()).collect();
            if let Ok(n) = digits.parse::<usize>() {
                let label = strip_tags_simple(&html[gt + 1..endtag]);
                if !label.is_empty() {
                    out.push((label, n));
                }
            }
        }
        from = endtag + 4;
    }
    out
}

fn strip_tags_simple(s: &str) -> String {
    let mut out = String::new();
    let mut in_tag = false;
    for c in s.chars() {
        if c == '<' {
            in_tag = true;
        } else if c == '>' {
            in_tag = false;
        } else if !in_tag {
            out.push(c);
        }
    }
    out.replace("&nbsp;", " ").replace("&amp;", "&").replace("&lt;", "<").replace("&gt;", ">").split_whitespace().collect::<Vec<_>>().join(" ")
}

fn first_heading_text(html: &str) -> Option<String> {
    let low = html.to_ascii_lowercase();
    for tag in ["h1", "h2", "title", "p"] {
        let open = format!("<{}", tag);
        if let Some(i) = low.find(&open) {
            if let Some(gt) = low[i..].find('>') {
                let close = format!("</{}>", tag);
                if let Some(end) = low[i + gt..].find(&close) {
                    let t = strip_tags_simple(&html[i + gt + 1..i + gt + end]);
                    if !t.is_empty() {
                        return Some(t);
                    }
                }
            }
        }
    }
    None
}

// ── Sanitized owned tree (XNode), XHTML serializer and canonical block model ──

#[derive(Clone, Debug)]
struct XNode {
    tag: String,
    attrs: Vec<(String, String)>,
    text: String,
    children: Vec<XNode>,
}

impl XNode {
    fn elem(tag: &str, attrs: Vec<(String, String)>) -> Self {
        Self { tag: tag.to_string(), attrs, text: String::new(), children: Vec::new() }
    }
    fn text_node(t: &str) -> Self {
        Self { tag: "#text".into(), attrs: Vec::new(), text: t.to_string(), children: Vec::new() }
    }
    fn frag(children: Vec<XNode>) -> Self {
        Self { tag: "__frag".into(), attrs: Vec::new(), text: String::new(), children }
    }
}

#[derive(Default, Clone, Debug)]
struct SanStats {
    script: usize,
    event_handler: usize,
    external_resource: usize,
    javascript_url: usize,
    active_embed: usize,
    form: usize,
    external_stylesheet: usize,
    style_attr: usize,
    external_link: usize,
    duplicate_resources: usize,
    external_entities: usize,
}

impl SanStats {
    fn to_json(&self, extraction: &str, fallback_body: bool) -> serde_json::Value {
        serde_json::json!({
            "script": self.script, "event_handler": self.event_handler,
            "external_resource": self.external_resource, "javascript_url": self.javascript_url,
            "active_embed": self.active_embed, "form": self.form,
            "external_stylesheet": self.external_stylesheet, "style_attr": self.style_attr,
            "external_link": self.external_link, "duplicate_resources": self.duplicate_resources,
            "external_entities": self.external_entities,
            "extraction": extraction, "fallback_body": fallback_body
        })
    }
}

const DROP_SUBTREE: &[&str] = &[
    "script", "style", "iframe", "frame", "frameset", "object", "embed", "applet", "link", "meta", "base",
    "noscript", "svg", "canvas", "template",
];

const BLOCK_TAGS: &[&str] = &[
    "p", "h1", "h2", "h3", "h4", "h5", "h6", "li", "div", "br", "tr", "pre", "blockquote",
];

fn rc_tag(h: &Handle) -> String {
    match &h.data {
        NodeData::Element { name, .. } => name.local.as_ref().to_ascii_lowercase(),
        _ => String::new(),
    }
}

fn rc_children(h: &Handle) -> Vec<Handle> {
    h.children.borrow().iter().cloned().collect()
}

fn rc_text(h: &Handle) -> String {
    match &h.data {
        NodeData::Text { contents } => contents.borrow().to_string(),
        _ => rc_children(h).iter().map(rc_text).collect::<Vec<_>>().join(""),
    }
}

fn rc_count_tag(h: &Handle, tag: &str) -> usize {
    let mut n = if rc_tag(h) == tag { 1 } else { 0 };
    for c in rc_children(h) {
        n += rc_count_tag(&c, tag);
    }
    n
}

fn rc_find_all(h: &Handle, tag: &str, out: &mut Vec<Handle>) {
    if rc_tag(h) == tag {
        out.push(h.clone());
    }
    for c in rc_children(h) {
        rc_find_all(&c, tag, out);
    }
}

fn attr_local(attrs: &[(String, String)], key: &str) -> Option<String> {
    attrs.iter().find(|(k, _)| k == key).map(|(_, v)| v.clone())
}

// Media resolver maps an original img src to an internal fmtres:<file> reference.
// Returns None for external/disallowed images.
fn sanitize_rc_node(h: &Handle, stats: &mut SanStats, media_map: &mut dyn FnMut(&str) -> Option<String>) -> Option<XNode> {
    match &h.data {
        NodeData::Text { contents } => {
            let t = contents.borrow().to_string();
            if t.is_empty() { None } else { Some(XNode::text_node(&t)) }
        }
        NodeData::Comment { .. } | NodeData::Doctype { .. } | NodeData::ProcessingInstruction { .. } => None,
        NodeData::Element { name, attrs: raw_attrs, .. } => {
            let tag = name.local.as_ref().to_ascii_lowercase();
            if tag == "head" || DROP_SUBTREE.contains(&tag.as_str()) {
                stats.script += rc_count_tag(h, "script");
                stats.active_embed += rc_count_tag(h, "iframe") + rc_count_tag(h, "object") + rc_count_tag(h, "embed") + rc_count_tag(h, "frameset");
                stats.external_stylesheet += rc_count_tag(h, "link") + rc_count_tag(h, "style");
                return None;
            }
            if tag == "input" {
                stats.form += 1;
                return None;
            }
            let raw: Vec<(String, String)> = raw_attrs.borrow().iter().map(|a| (a.name.local.as_ref().to_ascii_lowercase(), a.value.to_string())).collect();
            let mut out_attrs: Vec<(String, String)> = Vec::new();
            let mut src_val: Option<String> = None;
            let mut drop_element = false;
            for (k, v) in &raw {
                if k.starts_with("on") {
                    stats.event_handler += 1;
                    continue;
                }
                if k == "style" || k == "srcset" || k == "srcdoc" || k == "formaction" || k == "action" {
                    if k == "style" {
                        stats.style_attr += 1;
                    }
                    continue;
                }
                if matches!(k.as_str(), "id" | "title" | "alt" | "colspan" | "rowspan" | "align" | "class" | "width" | "height") {
                    if k == "width" || k == "height" {
                        // Avoid fixed pixel widths overflowing narrow screens; keep only numeric non-huge
                        if v.chars().all(|c| c.is_ascii_digit()) && v.parse::<u32>().unwrap_or(0) <= 4096 {
                            out_attrs.push((k.clone(), v.clone()));
                        }
                    } else {
                        out_attrs.push((k.clone(), v.clone()));
                    }
                    continue;
                }
                if tag == "img" && k == "src" {
                    src_val = Some(v.clone());
                    continue;
                }
                if tag == "a" && k == "href" {
                    let lv = v.trim().to_ascii_lowercase();
                    if lv.starts_with("javascript:") || lv.starts_with("vbscript:") || lv.starts_with("data:") {
                        stats.javascript_url += 1;
                        continue;
                    }
                    if lv.starts_with("http://") || lv.starts_with("https://") || lv.starts_with("//") {
                        stats.external_link += 1;
                        continue;
                    }
                    out_attrs.push(("href".into(), v.clone()));
                    continue;
                }
                if k == "epub:type" || k == "type" {
                    if k == "type" && tag != "a" {
                        continue;
                    }
                    out_attrs.push((k.clone(), v.clone()));
                }
            }
            if tag == "img" {
                if let Some(src) = src_val {
                    if let Some(mapped) = media_map(&src) {
                        out_attrs.push(("src".into(), mapped));
                    } else {
                        stats.external_resource += 1;
                        drop_element = true;
                    }
                } else {
                    drop_element = true;
                }
            }
            if drop_element {
                return None;
            }
            let mut children = Vec::new();
            for ch in rc_children(h) {
                if let Some(cn) = sanitize_rc_node(&ch, stats, media_map) {
                    children.push(cn);
                }
            }
            if tag == "form" || tag == "label" || tag == "select" || tag == "textarea" || tag == "button" {
                if tag == "form" {
                    stats.form += 1;
                }
                return Some(XNode::frag(children));
            }
            Some(XNode { tag, attrs: out_attrs, text: String::new(), children })
        }
        _ => None,
    }
}

fn xml_escape_text(s: &str) -> String {
    let mut out = String::with_capacity(s.len());
    for c in s.chars() {
        match c {
            '&' => out.push_str("&amp;"),
            '<' => out.push_str("&lt;"),
            '>' => out.push_str("&gt;"),
            '\u{0}' => {}
            c if (c as u32) < 0x20 && c != '\n' && c != '\r' && c != '\t' => out.push(' '),
            c => out.push(c),
        }
    }
    out
}

fn xml_escape_attr(s: &str) -> String {
    xml_escape_text(s).replace('"', "&quot;")
}

fn write_xnode_xml(node: &XNode, out: &mut String) {
    if node.tag == "#text" {
        out.push_str(&xml_escape_text(&node.text));
        return;
    }
    if node.tag == "__frag" {
        for c in &node.children {
            write_xnode_xml(c, out);
        }
        return;
    }
    out.push('<');
    out.push_str(&node.tag);
    for (k, v) in &node.attrs {
        if k.contains(':') || k == "xmlns" {
            continue;
        }
        out.push(' ');
        out.push_str(k);
        out.push_str("=\"");
        out.push_str(&xml_escape_attr(v));
        out.push('"');
    }
    let is_void = matches!(node.tag.as_str(), "br" | "hr" | "img" | "input" | "meta" | "link");
    if is_void {
        out.push_str("/>");
    } else {
        out.push('>');
        for c in &node.children {
            write_xnode_xml(c, out);
        }
        out.push_str("</");
        out.push_str(&node.tag);
        out.push('>');
    }
}

fn xnode_to_full_xhtml(body_children: &[XNode]) -> String {
    let mut inner = String::new();
    for c in body_children {
        write_xnode_xml(c, &mut inner);
    }
    format!(
        "<?xml version=\"1.0\" encoding=\"utf-8\"?>\n<html xmlns=\"http://www.w3.org/1999/xhtml\" xmlns:epub=\"http://www.idpf.org/2007/ops\"><head><meta charset=\"utf-8\"/></head><body>{}</body></html>",
        inner
    )
}

fn xnode_text(n: &XNode) -> String {
    if n.tag == "#text" {
        return n.text.clone();
    }
    let mut s = String::new();
    for c in &n.children {
        s.push_str(&xnode_text(c));
    }
    s
}

fn is_block_tag(tag: &str) -> bool {
    BLOCK_TAGS.contains(&tag)
}

fn has_block_descendant(n: &XNode) -> bool {
    for c in &n.children {
        if c.tag == "#text" || c.tag == "__frag" {
            if has_block_descendant(c) {
                return true;
            }
            continue;
        }
        if is_block_tag(&c.tag) || has_block_descendant(c) {
            return true;
        }
    }
    false
}

fn is_block_leaf(n: &XNode) -> bool {
    is_block_tag(&n.tag) && !has_block_descendant(n)
}

fn canonical_walk(n: &XNode, lines: &mut Vec<String>) {
    for c in &n.children {
        if c.tag == "#text" {
            continue;
        }
        if c.tag == "__frag" {
            canonical_walk(c, lines);
        } else if is_block_leaf(c) {
            let t = xnode_text(c).trim().to_string();
            if !t.is_empty() {
                lines.push(t);
            }
        } else {
            canonical_walk(c, lines);
        }
    }
}

fn canonical_lines_of_container(container: &XNode) -> Vec<String> {
    let mut lines = Vec::new();
    canonical_walk(container, &mut lines);
    lines
}

fn normalize_ws(s: &str) -> String {
    s.split_whitespace().collect::<Vec<_>>().join(" ")
}

fn parse_html_rcdom(html: &str) -> RcDom {
    parse_document(RcDom::default(), ParseOpts::default()).one(html.to_string())
}

fn find_body_rcdom(dom: &RcDom) -> Option<Handle> {
    let mut bodies = Vec::new();
    rc_find_all(&dom.document, "body", &mut bodies);
    bodies.into_iter().next()
}

// ═══════════════════════════════════════════════════════════
// MHTML multipart/related parser
// ═══════════════════════════════════════════════════════════

struct MimePart {
    headers: Vec<(String, String)>,
    body: Vec<u8>,
}

fn parse_mime_headers(raw: &[u8]) -> Vec<(String, String)> {
    let txt = String::from_utf8_lossy(raw).replace("\r\n", "\n");
    let mut out: Vec<(String, String)> = Vec::new();
    for line in txt.split('\n') {
        if line.starts_with(' ') || line.starts_with('\t') {
            if let Some(last) = out.last_mut() {
                last.1.push(' ');
                last.1.push_str(line.trim());
                continue;
            }
        }
        if let Some(colon) = line.find(':') {
            let k = line[..colon].trim().to_ascii_lowercase();
            let v = line[colon + 1..].trim().to_string();
            out.push((k, v));
        }
    }
    out
}

fn decode_qp(input: &[u8]) -> Vec<u8> {
    let mut out = Vec::with_capacity(input.len());
    let mut i = 0usize;
    while i < input.len() {
        if input[i] == b'=' {
            if i + 1 < input.len() && input[i + 1] == b'\n' {
                i += 2;
                continue;
            }
            if i + 2 < input.len() && input[i + 1] == b'\r' && input[i + 2] == b'\n' {
                i += 3;
                continue;
            }
            if i + 2 < input.len() {
                let hexs = std::str::from_utf8(&input[i + 1..i + 3]).unwrap_or("");
                if let Ok(v) = u8::from_str_radix(hexs, 16) {
                    out.push(v);
                    i += 3;
                    continue;
                }
            }
        }
        out.push(input[i]);
        i += 1;
    }
    out
}

fn find_subslice(hay: &[u8], needle: &[u8], from: usize) -> Option<usize> {
    if needle.is_empty() || from > hay.len() || hay.len() - from < needle.len() {
        return None;
    }
    hay[from..].windows(needle.len()).position(|w| w == needle).map(|p| p + from)
}

fn parse_mhtml(raw: &[u8]) -> Result<(MimePart, Vec<MimePart>, usize), String> {
    let hdr_end = find_subslice(raw, b"\r\n\r\n", 0)
        .map(|i| (i, 4))
        .or_else(|| find_subslice(raw, b"\n\n", 0).map(|i| (i, 2)))
        .ok_or("mhtml_invalid")?;
    let headers = parse_mime_headers(&raw[..hdr_end.0]);
    let ct = headers.iter().find(|(k, _)| k == "content-type").map(|(_, v)| v.clone()).unwrap_or_default();
    if !ct.to_ascii_lowercase().contains("multipart/related") {
        return Err("mhtml_invalid: not multipart/related".into());
    }
    // Extract boundary parameter
    let low = ct.to_ascii_lowercase();
    let bp = low.find("boundary").ok_or("mhtml_no_boundary")?;
    let after = &ct[bp + 8..];
    let eq = after.find('=').ok_or("mhtml_no_boundary")?;
    let mut bval = after[eq + 1..].trim_start().to_string();
    if let Some(strip) = bval.strip_prefix('"') {
        bval = strip.split('"').next().unwrap_or("").to_string();
    } else {
        bval = bval.split(';').next().unwrap_or("").trim().to_string();
    }
    if bval.is_empty() || bval.len() > 200 {
        return Err("mhtml_bad_boundary".into());
    }
    let delim = format!("--{}", bval).into_bytes();
    let body_start = hdr_end.0 + hdr_end.1;
    let mut parts: Vec<MimePart> = Vec::new();
    let mut cur = find_subslice(raw, &delim, body_start).map(|p| p + delim.len()).ok_or("mhtml_empty")?;
    let mut dup_loc: usize = 0;
    let mut guard = 0;
    while guard < 2048 {
        guard += 1;
        // Skip optional transport padding until CRLF/LF
        let content_begin = if raw.get(cur..cur + 2) == Some(b"\r\n") {
            cur + 2
        } else if raw.get(cur..cur + 1) == Some(b"\n") {
            cur + 1
        } else {
            cur
        };
        // Check closing '--'
        if raw.get(cur..cur + 2) == Some(b"--") {
            break;
        }
        let next_delim = find_subslice(raw, &delim, content_begin).ok_or("mhtml_truncated")?;
        let mut part_end = next_delim;
        // Strip trailing CRLF immediately before boundary
        if part_end >= 2 && &raw[part_end - 2..part_end] == b"\r\n" {
            part_end -= 2;
        } else if part_end >= 1 && raw[part_end - 1] == b'\n' {
            part_end -= 1;
        }
        if part_end > content_begin && parts.len() < 2048 {
            let seg = &raw[content_begin..part_end];
            let ph_end = find_subslice(seg, b"\r\n\r\n", 0)
                .map(|i| (i, 4))
                .or_else(|| find_subslice(seg, b"\n\n", 0).map(|i| (i, 2)));
            if let Some((pe, skip)) = ph_end {
                let ph = parse_mime_headers(&seg[..pe]);
                let cte = ph.iter().find(|(k, _)| k == "content-transfer-encoding").map(|(_, v)| v.to_ascii_lowercase()).unwrap_or_default();
                let mut pdata = seg[pe + skip..].to_vec();
                if cte.contains("base64") {
                    let clean: Vec<u8> = pdata.iter().copied().filter(|c| !c.is_ascii_whitespace()).collect();
                    pdata = base64::engine::general_purpose::STANDARD.decode(&clean).unwrap_or_default();
                } else if cte.contains("quoted-printable") {
                    pdata = decode_qp(&pdata);
                }
                if pdata.len() > 32 * 1024 * 1024 {
                    return Err("part_limit".into());
                }
                parts.push(MimePart { headers: ph, body: pdata });
            }
        }
        cur = next_delim + delim.len();
    }
    if parts.is_empty() {
        return Err("mhtml_empty".into());
    }
    // Prefer part referenced by start= param, else first text/html part.
    let start_param = {
        let l = ct.to_ascii_lowercase();
        l.find("start=").and_then(|sp| {
            let mut t = ct[sp + 6..].trim_start().to_string();
            if t.starts_with('"') { t = t[1..].split('"').next().unwrap_or("").into(); } else { t = t.split(';').next().unwrap_or("").into(); }
            Some(t)
        })
    };
    let is_html_part = |p: &MimePart| {
        p.headers.iter().find(|(k, _)| k == "content-type").map(|(_, v)| v.to_ascii_lowercase().starts_with("text/html")).unwrap_or(false)
    };
    let main_idx = if let Some(sp) = start_param {
        parts.iter().position(|p| {
            let loc = p.headers.iter().find(|(k, _)| k == "content-location").map(|(_, v)| v.as_str()).unwrap_or("");
            let cid = p.headers.iter().find(|(k, _)| k == "content-id").map(|(_, v)| v.trim_matches(['<', '>']).to_string()).unwrap_or_default();
            loc == sp || cid == sp || format!("cid:{}", cid) == sp
        }).or_else(|| parts.iter().position(|p| is_html_part(p)))
    } else {
        parts.iter().position(|p| is_html_part(p))
    }.ok_or("mhtml_no_html")?;
    let main = parts.swap_remove(main_idx);
    // Resource dedup by lowercase location / cid: first wins; count later duplicates.
    let mut seen = HashSet::new();
    let mut dedup = Vec::new();
    for p in parts {
        let loc = p.headers.iter().find(|(k, _)| k == "content-location").map(|(_, v)| v.to_ascii_lowercase());
        let cid = p.headers.iter().find(|(k, _)| k == "content-id").map(|(_, v)| format!("cid:{}", v.trim_matches(['<', '>']).to_ascii_lowercase()));
        let k1 = loc.clone().unwrap_or_default();
        let k2 = cid.clone().unwrap_or_default();
        if (!k1.is_empty() && seen.contains(&k1)) || (!k2.is_empty() && seen.contains(&k2)) {
            dup_loc += 1;
            continue;
        }
        if !k1.is_empty() { seen.insert(k1); }
        if !k2.is_empty() { seen.insert(k2); }
        dedup.push(p);
    }
    Ok((main, dedup, dup_loc))
}

fn norm_url_join(base_loc: &str, rel: &str) -> String {
    let r = rel.trim();
    if r.starts_with("cid:") || r.contains("://") || r.starts_with('/') {
        return r.to_string();
    }
    let bdir = base_loc.replace('\\', "/");
    let dir = bdir.rfind('/').map(|i| &bdir[..=i]).unwrap_or("");
    let joined = format!("{}{}", dir, r);
    // Resolve ./ and ../ segments
    let mut segs: Vec<&str> = Vec::new();
    for s in joined.split('/') {
        if s == "." || s.is_empty() {
            continue;
        }
        if s == ".." {
            segs.pop();
        } else {
            segs.push(s);
        }
    }
    segs.join("/")
}

// ── Unified reflow computation ──

struct ReflowChapter {
    title: String,
    body: String,
    xhtml: String,
    href: String,
    resource_id: String,
}

struct ReflowOut {
    format: String,
    family: String,
    title: String,
    author: String,
    chapters: Vec<ReflowChapter>,
    toc: Vec<serde_json::Value>,
    rtl: bool,
    fixed_layout: bool,
    sanitize: serde_json::Value,
    selected_member: String,
}

fn container_from_rc_dom(dom: &RcDom, extraction: &mut String) -> (Handle, Vec<Handle>) {
    // Returns (root_handle, body_handles_or_content_root_wrapper)
    let mut bodies = Vec::new();
    rc_find_all(&dom.document, "body", &mut bodies);
    let body = bodies.into_iter().next();
    if let Some(b) = &body {
        let mut arts = Vec::new();
        rc_find_all(b, "article", &mut arts);
        for a in arts {
            if normalize_ws(&rc_text(&a)).chars().count() >= 40 {
                *extraction = "article".into();
                return (a, Vec::new());
            }
        }
        let mut mains = Vec::new();
        rc_find_all(b, "main", &mut mains);
        for m in mains {
            if normalize_ws(&rc_text(&m)).chars().count() >= 40 {
                *extraction = "main".into();
                return (m, Vec::new());
            }
        }
    }
    if let Some(b) = body {
        *extraction = "body".into();
        (b, Vec::new())
    } else {
        *extraction = "document".into();
        (dom.document.clone(), Vec::new())
    }
}

fn chapter_title_from_lines(lines: &[String], fallback: &str, idx: usize) -> String {
    if let Some(first) = lines.iter().find(|l| l.chars().count() >= 2) {
        let s: String = first.chars().take(60).collect();
        if !s.is_empty() {
            return s;
        }
    }
    format!("{} · {}", fallback, idx + 1)
}

fn unwrap_top_children(children: &[XNode]) -> Vec<XNode> {
    let mut out = Vec::new();
    for c in children {
        if c.tag == "__frag" {
            out.extend(unwrap_top_children(&c.children));
        } else if c.tag != "#text" {
            out.push(c.clone());
        }
    }
    out
}

fn build_toc_from_groups(groups: &[Vec<XNode>], chapter_nums: &[usize]) -> Vec<serde_json::Value> {
    // Flat TOC entries {number (owning chapter), title, level} from h1..h3 inside groups.
    let mut out = Vec::new();
    for (gi, group) in groups.iter().enumerate() {
        let ch = chapter_nums.get(gi).copied().unwrap_or(gi + 1);
        for node in group {
            collect_toc_headings(node, ch, 1, &mut out);
        }
    }
    out
}

fn collect_toc_headings(n: &XNode, ch: usize, depth: usize, out: &mut Vec<serde_json::Value>) {
    if n.tag == "#text" {
        return;
    }
    if n.tag == "__frag" {
        for c in &n.children {
            collect_toc_headings(c, ch, depth, out);
        }
        return;
    }
    let head_level = match n.tag.as_str() {
        "h1" => Some(1),
        "h2" => Some(2),
        "h3" => Some(3),
        _ => None,
    };
    if let Some(hl) = head_level {
        let t = normalize_ws(&xnode_text(n));
        if !t.is_empty() {
            out.push(serde_json::json!({"number": ch, "title": t, "level": hl.min(4)}));
        }
        // Do not recurse deeper inside heading
        return;
    }
    let next_d = if depth > 0 { depth } else { 1 };
    for c in &n.children {
        collect_toc_headings(c, ch, next_d, out);
    }
}

fn fb2_attr(n: &roxmltree::Node<'_, '_>, local: &str) -> Option<String> {
    n.attributes().find(|a| a.name() == local).map(|a| a.value().to_string())
}

fn fb2_elem_to_xnode(
    n: &roxmltree::Node<'_, '_>,
    bins: &HashMap<String, String>,
    stats: &mut SanStats,
    in_title: bool,
    child_mode_body: bool,
) -> Option<XNode> {
    if n.is_text() {
        let t = n.text().unwrap_or("");
        return if t.is_empty() { None } else { Some(XNode::text_node(t)) };
    }
    if !n.is_element() {
        return None;
    }
    let tag = n.tag_name().name().to_string();
    let mut attrs: Vec<(String, String)> = Vec::new();
    if let Some(id) = fb2_attr(n, "id") {
        attrs.push(("id".into(), id));
    }
    let conv_children = |n: &roxmltree::Node<'_, '_>, st: &mut SanStats| -> Vec<XNode> {
        let mut v = Vec::new();
        for ch in n.children() {
            if let Some(x) = fb2_elem_to_xnode(&ch, bins, st, false, false) {
                v.push(x);
            }
        }
        v
    };
    let map_tag = match tag.as_str() {
        "p" => if in_title { "h1" } else { "p" },
        "title" => "header",
        "subtitle" => "h2",
        "epigraph" | "cite" | "poem" => "blockquote",
        "annotation" => "aside",
        "section" => "section",
        "empty-line" => "br",
        "strong" => "strong",
        "emphasis" => "em",
        "style" | "span" => "span",
        "strikethrough" => "s",
        "sub" => "sub",
        "sup" => "sup",
        "code" => "code",
        "stanza" | "v" => "div",
        "text-author" | "date" => "p",
        "table" => "table",
        "tr" => "tr",
        "th" => "th",
        "td" => "td",
        "div" => "div",
        "image" => "img",
        "a" => "a",
        "body" => "body",
        _ => "__frag",
    };
    if tag == "image" {
        let href = fb2_attr(n, "href").unwrap_or_default();
        let key = href.trim_start_matches('#').to_string();
        if let Some(fname) = bins.get(&key) {
            attrs.push(("src".into(), format!("fmtres:{}", fname)));
            if let Some(alt) = fb2_attr(n, "alt") {
                attrs.push(("alt".into(), alt));
            }
            return Some(XNode { tag: "img".into(), attrs, text: String::new(), children: Vec::new() });
        }
        stats.external_resource += 1;
        return None;
    }
    if tag == "a" {
        let href = fb2_attr(n, "href").unwrap_or_default();
        if href.starts_with('#') {
            attrs.push(("href".into(), href));
            if fb2_attr(n, "type").unwrap_or_default() == "note" {
                attrs.push(("epub:type".into(), "noteref".into()));
            }
        } else if !href.is_empty() {
            stats.external_link += 1;
        }
        let kids = conv_children(n, stats);
        return Some(XNode { tag: "a".into(), attrs, text: String::new(), children: kids });
    }
    let is_body_root = tag == "body";
    let kids = if map_tag == "__frag" || is_body_root || child_mode_body {
        conv_children(n, stats)
    } else {
        let mut v = Vec::new();
        for ch in n.children() {
            let in_t = tag == "title";
            if let Some(x) = fb2_elem_to_xnode(&ch, bins, stats, in_t, false) {
                v.push(x);
            }
        }
        v
    };
    if map_tag == "__frag" {
        return Some(XNode::frag(kids));
    }
    if map_tag == "br" {
        return Some(XNode::elem("br", attrs));
    }
    Some(XNode { tag: map_tag.into(), attrs, text: String::new(), children: kids })
}

fn reflow_compute(path: &str, fmt: &str, member: &str, out_dir: Option<&Path>) -> Result<ReflowOut, String> {
    if let Some(d) = out_dir {
        std::fs::create_dir_all(d).map_err(|e| format!("io_dir:{}", e))?;
    }
    if fmt == "mobi" || fmt == "azw" || fmt == "azw3" {
        let bytes = std::fs::read(path).map_err(|e| format!("io_read:{}", e))?;
        let fallback = path.file_stem_name();
        let mp = project_mobi(&bytes, &fallback).map_err(|e| format!("mobi_err:{}", e))?;
        let mut chapters = Vec::new();
        for (i, sh) in mp.sections_html.iter().enumerate() {
            let dom = parse_html_rcdom(sh);
            let body_h = find_body_rcdom(&dom);
            let mut st = SanStats::default();
            let mut media_noop = |_: &str| Some("data:,".to_string());
            let children: Vec<XNode> = match &body_h {
                Some(bh) => rc_children(bh).into_iter().filter_map(|c| sanitize_rc_node(&c, &mut st, &mut media_noop)).collect(),
                None => sanitize_rc_node(&dom.document, &mut st, &mut media_noop).map(|x| x.children).unwrap_or_default(),
            };
            let container = XNode::elem("body", vec![]);
            let mut container = container;
            container.children = children;
            let lines = canonical_lines_of_container(&container);
            let title = mp.toc.iter().find(|t| t.get("chapter").and_then(|c| c.as_u64()) == Some((i + 1) as u64)).and_then(|t| t["label"].as_str()).map(|s| s.to_string())
                .unwrap_or_else(|| chapter_title_from_lines(&lines, &mp.title, i));
            let body = lines.join("\n");
            let xhtml = xnode_to_full_xhtml(&container.children);
            let n = i + 1;
            chapters.push(ReflowChapter {
                title,
                body,
                xhtml,
                href: format!("sec-{}", n),
                resource_id: format!("sec-{}", n),
            });
        }
        let toc: Vec<serde_json::Value> = mp.toc.iter().map(|t| serde_json::json!({
            "number": t.get("chapter").and_then(|c| c.as_u64()).unwrap_or(1) as usize,
            "title": t.get("label").and_then(|s| s.as_str()).unwrap_or(""),
            "level": t.get("level").and_then(|s| s.as_u64()).unwrap_or(1) as usize
        })).collect();
        return Ok(ReflowOut {
            format: fmt.into(),
            family: "mobi".into(),
            title: mp.title,
            author: mp.author,
            chapters,
            toc,
            rtl: mp.page_progression_rtl,
            fixed_layout: mp.pre_paginated,
            sanitize: serde_json::json!({"extraction": "mobi-native", "script": 0}),
            selected_member: String::new(),
        });
    }
    if fmt == "fb2" || fmt == "fbz" {
        let (raw_bytes, sel_member) = if !member.is_empty() && (path.to_ascii_lowercase().ends_with(".fbz") || path.to_ascii_lowercase().ends_with(".zip")) {
            (zip_read_entry(path, member, MAX_ENTRY_UNP)?, member.to_string())
        } else {
            let raw = std::fs::read(path).map_err(|e| format!("io_read:{}", e))?;
            (raw, String::new())
        };
        let xml = decode_xml_bytes(&raw_bytes).map_err(|e| format!("decode_error:{}", e))?;
        if xml.contains("<!DOCTYPE") || xml.contains("<!ENTITY") {
            return Err("unsafe_xml".into());
        }
        let doc = XmlDoc::parse_with_options(&xml, XmlParseOpts { allow_dtd: false, nodes_limit: 4_000_000 })
            .map_err(|e| format!("fb2_xml_invalid:{}", e))?;
        let root = doc.root_element();
        if root.tag_name().name() != "FictionBook" {
            return Err("fb2_invalid_root".into());
        }
        let (meta_title, meta_author) = xml_title_of_fb2(&xml);
        // Binary resources
        let mut bins: HashMap<String, String> = HashMap::new();
        let mut written_bins: HashMap<String, Vec<u8>> = HashMap::new();
        let mut bin_counter = 0usize;
        for bnode in root.descendants().filter(|n| n.is_element() && n.tag_name().name() == "binary") {
            let id = fb2_attr(&bnode, "id").unwrap_or_default();
            if id.is_empty() || bins.contains_key(&id) {
                continue;
            }
            let ct = fb2_attr(&bnode, "content-type").unwrap_or_else(|| "image/png".into()).to_ascii_lowercase();
            let b64: String = bnode.text().unwrap_or("").chars().filter(|c| !c.is_whitespace()).collect();
            if b64.len() as u64 * 2 > MAX_IMAGE_UNP * 3 {
                return Err("image_limit".into());
            }
            let decoded = base64::engine::general_purpose::STANDARD.decode(&b64).unwrap_or_default();
            if decoded.len() as u64 > MAX_IMAGE_UNP {
                return Err("image_limit".into());
            }
            let ext = match ct.as_str() {
                "image/jpeg" | "image/jpg" => "jpg",
                "image/gif" => "gif",
                "image/webp" => "webp",
                _ => "png",
            };
            bin_counter += 1;
            let fname = format!("media_fb2_{}.{}", bin_counter, ext);
            bins.insert(id, fname.clone());
            written_bins.insert(fname, decoded);
        }
        let mut stats = SanStats::default();
        let mut stats_clone = SanStats::default();
        let _ = &mut stats_clone;
        // Convert bodies: main body = first body without name="notes"/"comments"; Foliate bodyData[0] is first <body> in doc order.
        let bodies: Vec<roxmltree::Node<'_, '_>> = root.children().filter(|n| n.is_element() && n.tag_name().name() == "body").collect();
        if bodies.is_empty() {
            return Err("fb2_no_body".into());
        }
        let mut chapters = Vec::new();
        let mut groups_meta: Vec<Vec<XNode>> = Vec::new();
        let mut chapter_nums = Vec::new();
        for (bi, bnode) in bodies.iter().enumerate() {
            let converted = fb2_elem_to_xnode(bnode, &bins, &mut stats, false, true).unwrap_or_else(|| XNode::elem("body", vec![]));
            if bi == 0 {
                let top = unwrap_top_children(&converted.children);
                if top.is_empty() {
                    return Err("fb2_empty_body".into());
                }
                for (ci, child) in top.into_iter().enumerate() {
                    let mut cont = XNode::elem("body", vec![]);
                    cont.children = vec![child];
                    let lines = canonical_lines_of_container(&cont);
                    let title = chapter_title_from_lines(&lines, &meta_title, ci);
                    let n = chapters.len() + 1;
                    let xhtml = xnode_to_full_xhtml(&cont.children);
                    chapters.push(ReflowChapter { title: title.clone(), body: lines.join("\n"), xhtml, href: format!("sec-{}", n), resource_id: format!("sec-{}", n) });
                    groups_meta.push(cont.children.clone());
                    chapter_nums.push(n);
                }
            } else {
                let kids = converted.children;
                let cont = XNode { tag: "body".into(), attrs: Vec::new(), text: String::new(), children: kids };
                let lines = canonical_lines_of_container(&cont);
                let title = if lines.is_empty() { format!("注释 {}", bi) } else { chapter_title_from_lines(&lines, "注释", bi - 1) };
                let n = chapters.len() + 1;
                let xhtml = xnode_to_full_xhtml(&cont.children);
                chapters.push(ReflowChapter { title, body: lines.join("\n"), xhtml, href: format!("sec-{}", n), resource_id: format!("sec-{}", n) });
            }
        }
        let toc = build_toc_from_groups(&groups_meta, &chapter_nums);
        // Write FB2 binary media if out_dir
        if let Some(dir) = out_dir {
            for (fname, bytes) in &written_bins {
                if let Err(e) = std::fs::write(dir.join(fname), bytes) {
                    return Err(format!("io_media:{}", e));
                }
            }
        }
        return Ok(ReflowOut {
            format: fmt.into(),
            family: "reflow".into(),
            title: if meta_title.is_empty() { path.file_stem_name() } else { meta_title },
            author: meta_author,
            chapters,
            toc,
            rtl: false,
            fixed_layout: false,
            sanitize: stats.to_json("fb2-body", false),
            selected_member: sel_member,
        });
    }
    // HTML / HTM / MHTML / MHT
    let mut stats = SanStats::default();
    use std::cell::RefCell;
    let mut mhtml_parts_vec: Vec<MimePart> = Vec::new();
    let mut mhtml_main_loc = String::new();
    let html_text = if fmt == "mhtml" || fmt == "mht" {
        let raw = std::fs::read(path).map_err(|e| format!("io_read:{}", e))?;
        let (main, others, dups) = parse_mhtml(&raw).map_err(|e| format!("mhtml_invalid:{}", e))?;
        stats.duplicate_resources = dups;
        mhtml_main_loc = main.headers.iter().find(|(k, _)| k == "content-location").map(|(_, v)| v.clone()).unwrap_or_default();
        mhtml_parts_vec = others;
        let main_ct = main.headers.iter().find(|(k, _)| k == "content-type").map(|(_, v)| v.as_str()).unwrap_or("");
        let charset_hint = main_ct.to_ascii_lowercase();
        if charset_hint.contains("charset=") {
            let lbl = charset_hint.split("charset=").nth(1).unwrap_or("utf-8").trim().trim_matches('"');
            encoding_from_label(lbl).decode(&main.body).0.into_owned()
        } else {
            decode_html_bytes(&main.body)
        }
    } else {
        let raw = std::fs::read(path).map_err(|e| format!("io_read:{}", e))?;
        decode_html_bytes(&raw)
    };
    let html_text = html_text.replace("<!ENTITY", "");
    let written_counter = RefCell::new(0usize);
    let mhtml_parts = RefCell::new(mhtml_parts_vec);
    let mhtml_loc = RefCell::new(mhtml_main_loc);
    let out_dir_owned = out_dir.map(|p| p.to_path_buf());
    let mut media_map = |src: &str| -> Option<String> {
        let s = src.trim();
        if s.is_empty() {
            return None;
        }
        let low = s.to_ascii_lowercase();
        if low.starts_with("http://") || low.starts_with("https://") || low.starts_with("//") {
            return None;
        }
        if low.starts_with("data:image/") {
            let comma = s.find(',')?;
            let header = &low[..comma];
            if !header.contains(";base64") {
                return None;
            }
            let b = base64::engine::general_purpose::STANDARD.decode(s[comma + 1..].trim()).ok()?;
            if b.len() as u64 > MAX_IMAGE_UNP {
                return None;
            }
            let ext = if header.contains("jpeg") || header.contains("jpg") { "jpg" } else if header.contains("gif") { "gif" } else { "png" };
            if let Some(dir) = &out_dir_owned {
                let mut c = written_counter.borrow_mut();
                *c += 1;
                let fname = format!("media_img_{}.{}", *c, ext);
                std::fs::write(dir.join(&fname), &b).ok()?;
                return Some(format!("fmtres:{}", fname));
            }
            return Some("fmtres:data".into());
        }
        // MHTML part lookup by cid or Content-Location relative to main HTML part
        let parts_ref = mhtml_parts.borrow();
        if parts_ref.is_empty() {
            return None;
        }
        let base = mhtml_loc.borrow().clone();
        let want_full = norm_url_join(&base, s).to_ascii_lowercase();
        let want_cid = if let Some(cid) = s.strip_prefix("cid:") { Some(format!("cid:{}", cid.to_ascii_lowercase())) } else { None };
        for p in parts_ref.iter() {
            let loc = p.headers.iter().find(|(k, _)| k == "content-location").map(|(_, v)| v.clone()).unwrap_or_default();
            let cidh = p.headers.iter().find(|(k, _)| k == "content-id").map(|(_, v)| format!("cid:{}", v.trim_matches(['<', '>']).to_ascii_lowercase())).unwrap_or_default();
            let match_it = if let Some(wc) = &want_cid {
                !cidh.is_empty() && cidh == *wc || loc.to_ascii_lowercase() == want_full
            } else {
                loc.to_ascii_lowercase() == want_full || norm_url_join(&base, &loc).to_ascii_lowercase() == want_full
            };
            if match_it {
                let ct = p.headers.iter().find(|(k, _)| k == "content-type").map(|(_, v)| v.as_str()).unwrap_or("image/png");
                let ext = if ct.contains("jpeg") || ct.contains("jpg") { "jpg" } else if ct.contains("gif") { "gif" } else { "png" };
                if let Some(dir) = &out_dir_owned {
                    let mut c = written_counter.borrow_mut();
                    *c += 1;
                    let fname = format!("media_part_{}.{}", *c, ext);
                    if std::fs::write(dir.join(&fname), &p.body).is_err() {
                        return None;
                    }
                    return Some(format!("fmtres:{}", fname));
                }
                return Some("fmtres:part".into());
            }
        }
        None
    };
    let dom = parse_html_rcdom(&html_text);
    let mut extraction = String::new();
    let (root_handle, _) = container_from_rc_dom(&dom, &mut extraction);
    let sanitized_root = sanitize_rc_node(&root_handle, &mut stats, &mut media_map);
    let content_children = match sanitized_root {
        Some(mut sr) => {
            if sr.tag == "#text" {
                vec![sr]
            } else if sr.tag == "article" || sr.tag == "main" || sr.tag == "body" || sr.tag == "__frag" {
                std::mem::take(&mut sr.children)
            } else {
                vec![sr]
            }
        }
        None => Vec::new(),
    };
    let flat_children = unwrap_top_children(&content_children);
    if flat_children.is_empty() {
        return Err("html_empty_content".into());
    }
    // Check non-whitespace text exists
    let total_text: String = flat_children.iter().map(xnode_text).collect();
    if total_text.trim().is_empty() {
        return Err("html_empty_content".into());
    }
    let has_direct_head = flat_children.iter().any(|n| n.tag == "h1" || n.tag == "h2");
    let has_sections = flat_children.iter().any(|n| n.tag == "section");
    let mut groups: Vec<Vec<XNode>> = Vec::new();
    if has_direct_head {
        let mut cur: Vec<XNode> = Vec::new();
        for n in flat_children {
            if (n.tag == "h1" || n.tag == "h2") && !cur.is_empty() {
                groups.push(std::mem::take(&mut cur));
            }
            cur.push(n);
        }
        if !cur.is_empty() {
            groups.push(cur);
        }
    } else if has_sections && flat_children.len() > 1 {
        for n in flat_children {
            groups.push(vec![n]);
        }
    } else {
        groups.push(flat_children);
    }
    if groups.len() > 4096 {
        return Err("too_many_chapters".into());
    }
    let fallback_title = {
        let mut titles = Vec::new();
        rc_find_all(&dom.document, "title", &mut titles);
        titles.first().map(|t| normalize_ws(&rc_text(t))).unwrap_or_default()
    };
    let title = if fallback_title.is_empty() { path.file_stem_name() } else { fallback_title };
    let fallback_body = extraction != "article" && extraction != "main";
    let mut chapters = Vec::new();
    for (i, g) in groups.iter().enumerate() {
        let mut cont = XNode::elem("body", vec![]);
        cont.children = g.clone();
        let lines = canonical_lines_of_container(&cont);
        let ctitle = chapter_title_from_lines(&lines, &title, i);
        let n = i + 1;
        let xhtml = xnode_to_full_xhtml(&cont.children);
        chapters.push(ReflowChapter { title: ctitle, body: lines.join("\n"), xhtml, href: format!("sec-{}", n), resource_id: format!("sec-{}", n) });
    }
    let chapter_nums: Vec<usize> = (1..=chapters.len()).collect();
    let toc = build_toc_from_groups(&groups, &chapter_nums);
    let fmt_clean = if fmt == "htm" { "htm" } else if fmt == "html" { "html" } else if fmt == "mht" { "mht" } else { "mhtml" };
    Ok(ReflowOut {
        format: fmt_clean.into(),
        family: "web".into(),
        title,
        author: String::new(),
        chapters,
        toc,
        rtl: false,
        fixed_layout: false,
        sanitize: stats.to_json(&extraction, fallback_body),
        selected_member: String::new(),
    })
}

fn hrefs_join(chapters: &[ReflowChapter]) -> String {
    let mut s = String::from("|");
    for c in chapters {
        s.push_str(&c.href);
        s.push('|');
    }
    s
}

fn op_reflow_project(path: &str, input: &str) -> String {
    let iv = input_val(input);
    let fmt = vstr(&iv, "format");
    let member = vstr(&iv, "member");
    let dest_dir = PathBuf::from(vstr(&iv, "dest_dir"));
    if fmt.is_empty() || dest_dir.as_os_str().is_empty() {
        return err_json("bad_input", "缺少 format 或 dest_dir");
    }
    match reflow_compute(path, fmt, member, Some(&dest_dir)) {
        Ok(r) => {
            for (i, ch) in r.chapters.iter().enumerate() {
                let p = dest_dir.join(format!("ch_{}.xhtml", i + 1));
                if let Err(e) = std::fs::write(&p, ch.xhtml.as_bytes()) {
                    return err_json("io_error", &format!("章 XHTML 写入失败: {}", e));
                }
            }
            if fmt == "fbz" && !r.selected_member.is_empty() {
                if let Ok(raw_fb2) = zip_read_entry(path, &r.selected_member, MAX_ENTRY_UNP) {
                    let _ = std::fs::write(dest_dir.join("fbz_member.fb2"), raw_fb2);
                }
            }
            let toc_s = serde_json::to_string(&r.toc).unwrap_or_else(|_| "[]".into());
            serde_json::json!({
                "toc_s": toc_s,
                "pages_s": "[]",
                "ok": true,
                "format": r.format,
                "family": r.family,
                "title": r.title,
                "author": r.author,
                "chapter_count": r.chapters.len(),
                "hrefs": hrefs_join(&r.chapters),
                "toc": r.toc,
                "titles": r.chapters.iter().map(|c| &c.title).collect::<Vec<_>>(),
                "rtl": r.rtl,
                "pre_paginated": r.fixed_layout,
                "sanitize": r.sanitize,
                "member": r.selected_member,
                "parser_version": PARSER_VERSION
            }).to_string()
        }
        Err(e) => {
            let code = e.split(':').next().unwrap_or("format_invalid");
            let label = if code_label_zh(code) == code { e.as_str() } else { code_label_zh(code) };
            err_json(code, label)
        }
    }
}

fn op_reflow_chapter(path: &str, input: &str) -> String {
    let iv = input_val(input);
    let fmt = vstr(&iv, "format");
    let member = vstr(&iv, "member");
    let ch = iv.get("chapter").and_then(|x| x.as_u64()).unwrap_or(0) as usize;
    if ch == 0 {
        return err_json("bad_chapter", "章号必须从 1 开始");
    }
    match reflow_compute(path, fmt, member, None) {
        Ok(r) => {
            if ch > r.chapters.len() {
                return err_json("chapter_out_of_range", "章节超出范围");
            }
            let c = &r.chapters[ch - 1];
            let wc = c.body.split_whitespace().count();
            serde_json::json!({
                "ok": true, "number": ch, "title": c.title, "body": c.body, "word_count": wc,
                "href": c.href, "resource_id": c.resource_id
            }).to_string()
        }
        Err(e) => err_json("reflow_failed", &e),
    }
}

// ── Audio metadata: MP3 frames and MP4 boxes (streamed, never whole-file buffer) ──

fn mp3_frame_info(h: &[u8]) -> Option<(u32, u32, usize, u32)> {
    // (bitrate_bps, sample_rate_hz, frame_len, samples_per_frame)
    if h.len() < 4 || h[0] != 0xFF || (h[1] & 0xE0) != 0xE0 {
        return None;
    }
    let ver = (h[1] >> 3) & 3; // 3=MPEG1, 2=MPEG2, 0=MPEG2.5
    let layer = (h[1] >> 1) & 3; // 1=III, 2=II, 3=I
    if ver == 1 || layer == 0 {
        return None;
    }
    let br_idx = (h[2] >> 4) as usize;
    let sr_idx = ((h[2] >> 2) & 3) as usize;
    if br_idx == 0 || br_idx >= 15 || sr_idx >= 3 {
        return None;
    }
    let pad = (h[2] >> 1) & 1;
    let sr_base = [44100u32, 48000, 32000][sr_idx];
    let sample_rate = if ver == 3 { sr_base } else if ver == 2 { sr_base / 2 } else { sr_base / 4 };
    let (br_kbps, flen, spf): (u32, usize, u32) = if layer == 1 {
        // Layer III
        let t1 = [0, 32, 40, 48, 56, 64, 80, 96, 112, 128, 160, 192, 224, 256, 320];
        let t2 = [0, 8, 16, 24, 32, 40, 48, 56, 64, 80, 96, 112, 128, 144, 160];
        let br = if ver == 3 { t1[br_idx] } else { t2[br_idx] };
        if ver == 3 {
            (br * 1000, (144 * br * 1000 / sample_rate + pad as u32) as usize, 1152)
        } else {
            (br * 1000, (72 * br * 1000 / sample_rate + pad as u32) as usize, 576)
        }
    } else if layer == 2 {
        let t1 = [0, 32, 48, 56, 64, 80, 96, 112, 128, 160, 192, 224, 256, 320, 384];
        let br = t1[br_idx];
        (br * 1000, (144 * br * 1000 / sample_rate + pad as u32) as usize, 1152)
    } else {
        let t1 = [0, 32, 64, 96, 128, 160, 192, 224, 256, 288, 320, 352, 384, 416, 448];
        let br = t1[br_idx];
        (br * 1000, ((12 * br * 1000 / sample_rate + pad as u32) as usize) * 4, 384)
    };
    if flen < 4 {
        return None;
    }
    Some((br_kbps, sample_rate, flen, spf))
}

fn read_at_exact(f: &mut File, pos: u64, len: usize) -> Option<Vec<u8>> {
    f.seek(SeekFrom::Start(pos)).ok()?;
    let mut buf = vec![0u8; len];
    f.read_exact(&mut buf).ok()?;
    Some(buf)
}

fn audio_probe_mp3(path: &str) -> Result<serde_json::Value, String> {
    let mut f = File::open(path).map_err(|e| format!("open:{}", e))?;
    let file_len = f.metadata().map_err(|e| e.to_string())?.len();
    if file_len < 64 {
        return Err("mp3_too_short".into());
    }
    let p = Path::new(path);
    let sha = sha256_file(p).map_err(|e| format!("sha:{}", e))?;
    let first = read_at_exact(&mut f, 0, 10.min(file_len as usize)).ok_or("read")?;
    let mut off = 0u64;
    let mut id3_title = String::new();
    if first.len() >= 10 && &first[0..3] == b"ID3" {
        let sz = (((first[6] & 0x7f) as u64) << 21) | (((first[7] & 0x7f) as u64) << 14) | (((first[8] & 0x7f) as u64) << 7) | (first[9] & 0x7f) as u64;
        off = 10 + sz;
        // Scan ID3 frames for TIT2 (bounded 10 KB)
        let tag_read = (sz.min(65536)) as usize;
        if let Some(tagbytes) = read_at_exact(&mut f, 10, tag_read) {
            let mut tp = 0usize;
            while tp + 10 <= tagbytes.len() {
                let fid = &tagbytes[tp..tp + 4];
                if fid[0] == 0 { break; }
                let fl = u32be(&tagbytes, tp + 4).unwrap_or(0) as usize;
                if fl == 0 || tp + 10 + fl > tagbytes.len() { break; }
                if fid == b"TIT2" {
                    let body = &tagbytes[tp + 10..tp + 10 + fl];
                    if body.len() > 1 {
                        let enc = body[0];
                        let s = if enc == 1 || enc == 2 {
                            encoding_rs::UTF_16LE.decode(&body[1..]).0.trim_matches('\u{feff}').to_string()
                        } else {
                            String::from_utf8_lossy(&body[1..]).trim_end_matches('\0').to_string()
                        };
                        id3_title = s.trim().to_string();
                    }
                }
                tp += 10 + fl;
            }
        }
    }
    // Find first valid sync (scan window 512 KB from off)
    let scan_len = ((file_len - off).min(512 * 1024)) as usize;
    let window = read_at_exact(&mut f, off, scan_len).ok_or("scan")?;
    let mut first_pos = None;
    let mut first_hdr = None;
    for i in 0..window.len().saturating_sub(4) {
        if let Some(info) = mp3_frame_info(&window[i..i + 4]) {
            // Verify next frame sync if within window to avoid false positive
            if i + info.2 + 4 <= window.len() && mp3_frame_info(&window[i + info.2..i + info.2 + 4]).is_some() {
                first_pos = Some(off + i as u64);
                first_hdr = Some(info);
                break;
            }
        }
    }
    let pos0 = first_pos.ok_or("no_mp3_frame")?;
    let (br0, sr0, fl0, spf0) = first_hdr.unwrap();
    // Try Xing/Info header
    let probe_frame = read_at_exact(&mut f, pos0, fl0.min(1024)).unwrap_or_default();
    let mono = (probe_frame.get(3).copied().unwrap_or(0) >> 6) == 3;
    let ver_byte = (probe_frame[1] >> 3) & 3;
    let side_info = if ver_byte == 3 { if mono { 17 } else { 32 } } else { if mono { 9 } else { 17 } };
    let xoff = side_info + 4;
    let mut duration_ms: u64 = 0;
    if probe_frame.len() >= xoff + 12 && (&probe_frame[xoff..xoff + 4] == b"Xing" || &probe_frame[xoff..xoff + 4] == b"Info") {
        let flags = u32be(&probe_frame, xoff + 4).unwrap_or(0);
        if flags & 1 != 0 {
            let frames = u32be(&probe_frame, xoff + 8).unwrap_or(0) as u64;
            if frames > 0 {
                duration_ms = frames * spf0 as u64 * 1000 / sr0 as u64;
            }
        }
    }
    if duration_ms == 0 {
        // Sequential CBR walk via seeks
        let mut pcur = pos0;
        let mut total_samples: u64 = 0;
        let mut last_sr = sr0 as u64;
        while pcur + 4 <= file_len && total_samples < 10_000_000_000 {
            let hb = match read_at_exact(&mut f, pcur, 4) {
                Some(b) => b,
                None => break,
            };
            if let Some((_, sr, fl, spf)) = mp3_frame_info(&hb) {
                total_samples += spf as u64;
                last_sr = sr as u64;
                pcur += fl as u64;
            } else {
                pcur += 1;
            }
        }
        if total_samples > 0 && last_sr > 0 {
            duration_ms = total_samples * 1000 / last_sr;
        } else if br0 > 0 {
            duration_ms = (file_len - pos0) * 8 * 1000 / br0 as u64;
        }
    }
    if duration_ms == 0 || duration_ms > 24 * 3600 * 1000 {
        return Err("duration_invalid".into());
    }
    if id3_title.is_empty() {
        if file_len >= 128 {
            if let Some(tail) = read_at_exact(&mut f, file_len - 128, 128) {
                if &tail[0..3] == b"TAG" {
                    let raw = &tail[3..33];
                    let end = raw.iter().position(|&c| c == 0).unwrap_or(raw.len());
                    id3_title = String::from_utf8_lossy(&raw[..end]).trim().to_string();
                }
            }
        }
    }
    let stem = p.file_stem().map(|s| s.to_string_lossy().into_owned()).unwrap_or_else(|| "音轨".into());
    let label = if id3_title.is_empty() { stem } else { id3_title };
    Ok(serde_json::json!({
        "duration_ms": duration_ms,
        "track_sha256": sha,
        "size": file_len,
        "title": label,
        "chapters": [{"index": 0, "title": label, "start_ms": 0, "end_ms": duration_ms}]
    }))
}

fn mp4_children(f: &mut File, start: u64, end: u64) -> Vec<(String, u64, u64)> {
    // (fourcc, payload_off, payload_len)
    let mut out = Vec::new();
    let mut pos = start;
    let mut guard = 0;
    while pos + 8 <= end && guard < 100_000 {
        guard += 1;
        let hdr = match read_at_exact(f, pos, 16) {
            Some(h) if h.len() >= 8 => h,
            _ => break,
        };
        let mut size = u32be(&hdr, 0).unwrap_or(0) as u64;
        let typ = String::from_utf8_lossy(&hdr[4..8]).into_owned();
        let mut hsize = 8u64;
        if size == 1 && hdr.len() >= 16 {
            size = u64be(&hdr, 8).unwrap_or(0);
            hsize = 16;
        } else if size == 0 {
            size = end.saturating_sub(pos);
        }
        if size < hsize || pos.saturating_add(size) > end {
            break;
        }
        out.push((typ, pos + hsize, size - hsize));
        pos += size;
    }
    out
}

fn audio_probe_mp4(path: &str) -> Result<serde_json::Value, String> {
    let mut f = File::open(path).map_err(|e| format!("open:{}", e))?;
    let size = f.metadata().map_err(|e| e.to_string())?.len();
    if size < 32 {
        return Err("mp4_too_short".into());
    }
    let sha = sha256_file(Path::new(path)).map_err(|e| e.to_string())?;
    let top = mp4_children(&mut f, 0, size);
    let moov = top.iter().find(|(t, _, _)| t == "moov").ok_or("mp4_no_moov")?;
    let moov_kids = mp4_children(&mut f, moov.1, moov.1 + moov.2);
    // mvhd duration
    let mut timescale = 0u32;
    let mut duration_units = 0u64;
    for (t, off, len) in &moov_kids {
        if t == "mvhd" && *len >= 32 {
            let b = read_at_exact(&mut f, *off, (*len).min(256) as usize).unwrap_or_default();
            if b.first() == Some(&1) {
                timescale = u32be(&b, 20).unwrap_or(0);
                duration_units = u64be(&b, 24).unwrap_or(0);
            } else {
                timescale = u32be(&b, 12).unwrap_or(0);
                duration_units = u32be(&b, 16).unwrap_or(0) as u64;
            }
            break;
        }
    }
    if timescale == 0 || duration_units == 0 {
        // fallback mdhd inside trak
        for (t, off, len) in &moov_kids {
            if t == "trak" {
                let tk = mp4_children(&mut f, *off, *off + *len);
                if let Some((_, mdia_o, mdia_l)) = tk.iter().find(|(n, _, _)| n == "mdia") {
                    let md = mp4_children(&mut f, *mdia_o, *mdia_o + *mdia_l);
                    for (n2, o2, l2) in md {
                        if n2 == "mdhd" {
                            let b = read_at_exact(&mut f, o2, l2.min(128) as usize).unwrap_or_default();
                            let (ts, du) = if b.first() == Some(&1) { (u32be(&b, 20).unwrap_or(0), u64be(&b, 24).unwrap_or(0)) } else { (u32be(&b, 12).unwrap_or(0), u32be(&b, 16).unwrap_or(0) as u64) };
                            if ts > 0 && du > 0 {
                                timescale = ts;
                                duration_units = du;
                            }
                        }
                    }
                }
            }
        }
    }
    if timescale == 0 || duration_units == 0 {
        return Err("mp4_no_duration".into());
    }
    let duration_ms = (duration_units as u128 * 1000 / timescale as u128) as u64;
    // udta/chpl chapters
    let mut chapters: Vec<serde_json::Value> = Vec::new();
    let mut title = String::new();
    let mut artist = String::new();
    for (t, off, len) in &moov_kids {
        if t == "udta" {
            let ud = mp4_children(&mut f, *off, *off + *len);
            for (n, o, l) in ud {
                if n == "chpl" && l >= 9 {
                    let b = read_at_exact(&mut f, o, l.min(16 * 1024 * 1024) as usize).unwrap_or_default();
                    // Try u32 BE count at offset 4 (ffmpeg style), fallback u8 count at 4.
                    let mut parsed: Vec<(u64, String)> = Vec::new();
                    for (mode_u32, hdr_off, cur0) in [(true, 4usize, 8usize), (true, 5, 9), (true, 8, 12), (false, 8, 9), (false, 4, 5)] {
                        let mut cand: Vec<(u64, String)> = Vec::new();
                        let (cnt, mut cur) = if mode_u32 {
                            (u32be(&b, hdr_off).unwrap_or(0) as usize, cur0)
                        } else {
                            (b.get(hdr_off).copied().unwrap_or(0) as usize, cur0)
                        };
                        if cnt == 0 || cnt > 10_000 { continue; }
                        let mut ok = true;
                        for _ in 0..cnt {
                            if cur + 9 > b.len() { ok = false; break; }
                            let start_100ns = u64be(&b, cur).unwrap_or(0);
                            let tl = b[cur + 8] as usize;
                            if cur + 9 + tl > b.len() { ok = false; break; }
                            let title_s = String::from_utf8_lossy(&b[cur + 9..cur + 9 + tl]).into_owned();
                            cand.push(((start_100ns + 5000) / 10_000, title_s));
                            cur += 9 + tl;
                        }
                        if ok && cand.len() == cnt {
                            parsed = cand;
                            break;
                        }
                    }
                    for (idx, (st, lbl)) in parsed.iter().enumerate() {
                        let en = parsed.get(idx + 1).map(|x| x.0).unwrap_or(duration_ms).min(duration_ms);
                        if en > *st {
                            chapters.push(serde_json::json!({"index": idx, "title": if lbl.trim().is_empty() { format!("Chapter {}", idx + 1) } else { lbl.clone() }, "start_ms": st, "end_ms": en}));
                        }
                    }
                }
            }
            // meta title/artist
            for (n, o, l) in mp4_children(&mut f, *off, *off + *len) {
                if n == "meta" && l > 8 {
                    let ilst = mp4_children(&mut f, o + 4, o + l);
                    for (inm, io, il) in ilst {
                        if inm == "©nam" || inm == "aART" || inm == "©ART" {
                            for (dn, doff, dlen) in mp4_children(&mut f, io, io + il) {
                                if dn == "data" && dlen > 16 {
                                    let txt = read_at_exact(&mut f, doff + 16, (dlen - 16).min(4096) as usize).unwrap_or_default();
                                    let s = String::from_utf8_lossy(&txt).trim_matches('\0').to_string();
                                    if inm == "©nam" && title.is_empty() { title = s.clone(); }
                                    if inm == "aART" || inm == "©ART" { artist = s.clone(); }
                                }
                            }
                        }
                    }
                }
            }
        }
    }
    if chapters.is_empty() {
        chapters.push(serde_json::json!({"index": 0, "title": "完整音轨", "start_ms": 0, "end_ms": duration_ms}));
    }
    let _ = artist;
    Ok(serde_json::json!({
        "duration_ms": duration_ms, "track_sha256": sha, "size": size, "title": title, "chapters": chapters
    }))
}

fn op_audio_probe(path: &str, input: &str) -> String {
    let _ = input;
    let ext = ext_lower(path);
    let r = if ext == ".mp3" { audio_probe_mp3(path) } else { audio_probe_mp4(path) };
    match r {
        Ok(mut v) => {
            v["ok"] = serde_json::json!(true);
            v["format"] = serde_json::json!(ext.trim_start_matches('.'));
            v.to_string()
        }
        Err(e) => err_json("audio_invalid", &e),
    }
}

// ── EPUB Media Overlays (SMIL) extraction for 017 ──

fn xml_attr_local(node: &roxmltree::Node<'_, '_>, key: &str) -> String {
    node.attributes().find(|a| a.name() == key).map(|a| a.value().to_string()).unwrap_or_default()
}

fn rel_join_zip(base_dir: &str, href: &str) -> Option<String> {
    if href.is_empty() || href.contains("://") || href.starts_with("data:") || href.starts_with('/') {
        return None;
    }
    let clean = href.split('#').next().unwrap_or(href);
    let joined = format!("{}{}", base_dir, clean);
    let mut segs: Vec<&str> = Vec::new();
    for s in joined.split('/') {
        if s.is_empty() || s == "." { continue; }
        if s == ".." {
            if segs.is_empty() { return None; }
            segs.pop();
        } else {
            segs.push(s);
        }
    }
    Some(segs.join("/"))
}

fn rel_dir(path: &str) -> String {
    match path.rfind('/') {
        Some(i) => path[..=i].to_string(),
        None => String::new(),
    }
}

fn parse_smil_time_ms(s: &str) -> u64 {
    let t = s.trim();
    let (num, mult) = if let Some(v) = t.strip_suffix("ms") { (v, 1.0) }
        else if let Some(v) = t.strip_suffix("min") { (v, 60000.0) }
        else if let Some(v) = t.strip_suffix("s") { (v, 1000.0) }
        else { (t, 1000.0) };
    num.trim().parse::<f64>().map(|v| (v * mult).round() as u64).unwrap_or(0)
}

fn op_epub_narration(path: &str, _input: &str) -> String {
    let f = match File::open(path) {
        Ok(f) => f,
        Err(e) => return err_json("io_error", &format!("EPUB 打开失败: {}", e)),
    };
    let mut zip = match zip::ZipArchive::new(f) {
        Ok(z) => z,
        Err(e) => return err_json("epub_invalid", &format!("EPUB ZIP 损坏: {}", e)),
    };
    let names: HashSet<String> = (0..zip.len()).filter_map(|i| zip.by_index(i).ok().map(|e| e.name().to_string())).collect();
    drop(zip);
    let container = zip_read_entry(path, "META-INF/container.xml", 4 << 20).unwrap_or_default();
    let container_txt = String::from_utf8_lossy(&container).into_owned();
    let cdoc = match XmlDoc::parse_with_options(&container_txt, XmlParseOpts { allow_dtd: false, nodes_limit: 100_000 }) {
        Ok(d) => d,
        Err(_) => return err_json("epub_invalid", "container.xml 解析失败"),
    };
    let opf_path = cdoc.descendants().filter(|n| n.is_element() && n.tag_name().name() == "rootfile").map(|n| xml_attr_local(&n, "full-path")).find(|s| !s.is_empty()).unwrap_or_default();
    if opf_path.is_empty() || !zip_name_safe(&opf_path) {
        return err_json("epub_invalid", "OPF 路径无效");
    }
    let opf_dir = rel_dir(&opf_path);
    let opf_raw = match zip_read_entry(path, &opf_path, 8 << 20) {
        Ok(b) => String::from_utf8_lossy(&b).into_owned(),
        Err(_) => return err_json("epub_invalid", "OPF 读取失败"),
    };
    let odoc = match XmlDoc::parse_with_options(&opf_raw, XmlParseOpts { allow_dtd: false, nodes_limit: 500_000 }) {
        Ok(d) => d,
        Err(_) => return err_json("epub_invalid", "OPF XML 损坏"),
    };
    let mut manifest: HashMap<String, (String, String, String)> = HashMap::new(); // id -> (href, media_type, properties)
    for n in odoc.descendants().filter(|n| n.is_element() && n.tag_name().name() == "item") {
        let id = xml_attr_local(&n, "id");
        if id.is_empty() { continue; }
        manifest.insert(id, (xml_attr_local(&n, "href"), xml_attr_local(&n, "media-type"), xml_attr_local(&n, "properties")));
    }
    let mut tracks: Vec<serde_json::Value> = Vec::new();
    let mut segments: Vec<serde_json::Value> = Vec::new();
    let mut track_index_by_path: HashMap<String, usize> = HashMap::new();
    let mut chapter_order = 0usize;
    for itemref in odoc.descendants().filter(|n| n.is_element() && n.tag_name().name() == "itemref") {
        let mo_id = xml_attr_local(&itemref, "media-overlay");
        if mo_id.is_empty() { continue; }
        let content_idref = xml_attr_local(&itemref, "idref");
        let chapter_index = chapter_order;
        chapter_order += 1;
        let (smil_href, _, _) = match manifest.get(&mo_id) {
            Some(v) => v.clone(),
            None => continue,
        };
        let smil_zip = match rel_join_zip(&opf_dir, &smil_href) {
            Some(p) => p,
            None => continue,
        };
        let smil_raw = match zip_read_entry(path, &smil_zip, 8 << 20) {
            Ok(b) => String::from_utf8_lossy(&b).into_owned(),
            Err(_) => continue,
        };
        let sdoc = match XmlDoc::parse_with_options(&smil_raw, XmlParseOpts { allow_dtd: false, nodes_limit: 500_000 }) {
            Ok(d) => d,
            Err(_) => continue,
        };
        let smil_dir = rel_dir(&smil_zip);
        for par in sdoc.descendants().filter(|n| n.is_element() && n.tag_name().name() == "par") {
            let mut text_src = String::new();
            let mut audio_src = String::new();
            let mut cb = String::new();
            let mut ce = String::new();
            for ch in par.children().filter(|n| n.is_element()) {
                if ch.tag_name().name() == "text" {
                    text_src = xml_attr_local(&ch, "src");
                } else if ch.tag_name().name() == "audio" {
                    audio_src = xml_attr_local(&ch, "src");
                    cb = xml_attr_local(&ch, "clipBegin");
                    ce = xml_attr_local(&ch, "clipEnd");
                }
            }
            if audio_src.is_empty() { continue; }
            let audio_zip = match rel_join_zip(&smil_dir, &audio_src) {
                Some(p) => p,
                None => continue,
            };
            if !names.contains(&audio_zip) { continue; }
            let tidx = if let Some(&ti) = track_index_by_path.get(&audio_zip) {
                ti
            } else {
                let bytes = zip_read_entry(path, &audio_zip, MAX_IMAGE_UNP).unwrap_or_default();
                let ti = tracks.len();
                tracks.push(serde_json::json!({
                    "track_index": ti, "resource_id": audio_zip, "format": if audio_zip.to_ascii_lowercase().ends_with(".mp3") { "mp3" } else { "m4a" },
                    "track_sha256": sha256_bytes(&bytes), "size": bytes.len(), "origin": "embedded_media_overlay"
                }));
                track_index_by_path.insert(audio_zip.clone(), ti);
                ti
            };
            let start_ms = parse_smil_time_ms(&cb);
            let end_ms = parse_smil_time_ms(&ce);
            let (text_href, text_frag) = match text_src.split_once('#') {
                Some((a, b)) => (a.to_string(), b.to_string()),
                None => (text_src.clone(), String::new()),
            };
            segments.push(serde_json::json!({
                "chapter_index": chapter_index,
                "spine_item_idref": content_idref,
                "text_href": text_href,
                "text_id": text_frag,
                "text_src": text_src,
                "track_index": tidx,
                "audio_href": audio_zip,
                "start_ms": start_ms,
                "end_ms": end_ms
            }));
        }
    }
    serde_json::json!({
        "ok": true, "tracks": tracks, "segments": segments, "parser_version": PARSER_VERSION
    }).to_string()
}

// Helper for file stem from &str path.
trait StemName {
    fn file_stem_name(&self) -> String;
}
impl StemName for str {
    fn file_stem_name(&self) -> String {
        Path::new(self).file_stem().map(|s| s.to_string_lossy().into_owned()).unwrap_or_else(|| "未命名".into())
    }
}
