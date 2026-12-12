//! Offline fixture driver for the same engine used by Reader.
#[path = "../../../../src/back/reader_pdf/engine.rs"]
#[allow(dead_code)]
mod engine;
use std::{
    env,
    io::{self, Read},
    process::ExitCode,
};

fn run() -> Result<(), &'static str> {
    let mut args = env::args_os().skip(1);
    let mode = args.next().ok_or("mode")?;
    let file = args.next().ok_or("fixture_path")?;
    let book = args.next().ok_or("book")?;
    let hash = args.next().ok_or("source")?;
    let bytes = engine::read_original(file.as_ref())?;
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
        println!("{}", engine::resolve(bytes, book, hash, &proposal)?);
    } else if mode == "verify" {
        engine::verify(bytes, book, hash, &proposal)?;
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
