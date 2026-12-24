//! PLAN-087 / AutoOS PLAN-087: launch ql-broker open for Reader selections.
//! Self-contained single file copied by rust_sidecar. Uses only std + serde_json.
use serde_json::Value;
use std::path::{Path, PathBuf};
use std::process::{Command, Stdio};

fn esc(s: &str) -> String {
    serde_json::to_string(s).unwrap_or_else(|_| "\"\"".to_string())
}

fn ok_json(req_id: &str) -> String {
    format!("{{\"ok\":true,\"err_code\":\"\",\"req_id\":{}}}", esc(req_id))
}

fn err_json(code: &str) -> String {
    format!("{{\"ok\":false,\"err_code\":{}}}", esc(code))
}

fn safe_id(s: &str) -> bool {
    let n = s.len();
    (1..=64).contains(&n) && s.bytes().all(|b| b.is_ascii_alphanumeric() || b == b'_' || b == b'-')
}

fn digits(s: &str) -> bool {
    !s.is_empty() && s.len() <= 20 && s.bytes().all(|b| b.is_ascii_digit())
}

fn vstr<'a>(v: &'a Value, k: &str) -> &'a str {
    v.get(k).and_then(|x| x.as_str()).unwrap_or("")
}

pub fn ql_bridge_open(input: impl AsRef<str>) -> String {
    let v: Value = match serde_json::from_str(input.as_ref()) {
        Ok(v) => v,
        Err(_) => return err_json("bad_request"),
    };
    let req_id = vstr(&v, "req_id");
    let text = vstr(&v, "text");
    if !safe_id(req_id) {
        return err_json("invalid_request_id");
    }
    if text.trim().is_empty() {
        return err_json("empty_selection");
    }
    if text.len() > 512 {
        return err_json("text_too_long");
    }
    let mut install_path = PathBuf::from(vstr(&v, "install_env"));
    if vstr(&v, "install_env").is_empty() {
        if let Ok(appdata) = std::env::var("APPDATA") {
            install_path = PathBuf::from(appdata).join("auto-lookup").join("install.json");
        }
    }
    if install_path.as_os_str().is_empty() || !install_path.is_file() {
        return err_json("lookup_install_missing");
    }
    let broker_exe = if !vstr(&v, "broker_env").is_empty() {
        PathBuf::from(vstr(&v, "broker_env"))
    } else {
        install_path
            .parent()
            .unwrap_or_else(|| Path::new(""))
            .join("bin")
            .join("ql-broker.exe")
    };
    if !broker_exe.is_file() {
        return err_json("broker_missing");
    }
    let inst_raw = match std::fs::read_to_string(&install_path) {
        Ok(s) => s,
        Err(_) => return err_json("install_invalid"),
    };
    let inst_val: Value = match serde_json::from_str(&inst_raw) {
        Ok(v) => v,
        Err(_) => return err_json("install_invalid"),
    };
    let state_dir = vstr(&inst_val, "state_dir");
    if state_dir.is_empty() {
        return err_json("install_invalid");
    }
    let in_dir = PathBuf::from(state_dir).join("ql-in");
    if std::fs::create_dir_all(&in_dir).is_err() {
        return err_json("write_failed");
    }
    let infile = in_dir.join(format!("{}.txt", req_id));
    if std::fs::write(&infile, text.as_bytes()).is_err() {
        return err_json("write_failed");
    }

    let mut cmd = Command::new(&broker_exe);
    cmd.arg("open")
        .arg("--caller")
        .arg("auto-reader")
        .arg("--in")
        .arg(&infile)
        .arg("--install")
        .arg(&install_path)
        .stdin(Stdio::null())
        .stdout(Stdio::null())
        .stderr(Stdio::null());
    let origin_hwnd = vstr(&v, "origin_hwnd");
    if digits(origin_hwnd) {
        cmd.arg("--origin-hwnd").arg(origin_hwnd);
    }
    let t0_ms = vstr(&v, "t0_ms");
    if digits(t0_ms) {
        cmd.arg("--t0-ms").arg(t0_ms);
    }
    let source = vstr(&v, "source");
    if source == "en-zh" || source == "zh-reference" {
        cmd.arg("--source").arg(source);
    }
    #[cfg(windows)]
    {
        use std::os::windows::process::CommandExt;
        const CREATE_NO_WINDOW: u32 = 0x0800_0000;
        cmd.creation_flags(CREATE_NO_WINDOW);
    }
    match cmd.spawn() {
        Ok(child) => {
            drop(child);
            ok_json(req_id)
        }
        Err(_) => {
            let _ = std::fs::remove_file(&infile);
            err_json("spawn_failed")
        }
    }
}
