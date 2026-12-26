#!/usr/bin/env node
// Cross-platform portable packager for AutoReader via AutoPacs.
//
// Usage:
//   node scripts/package-portable.mjs --output-dir <dir> --commit <40-hex> --tag <vX.Y.Z>
//     [--os <windows|linux>] [--arch <x86_64|aarch64>] [--version <X.Y.Z>]
//     [--launcher <path>] [--backend <path>] [--web-dist <dir>] [--engine-assets <dir>]
//     [--packager <pacs-packager>] [--pacs-root <path>] [--release-notes <text>]
//
// Outputs in <output-dir>:
//   - <id>-<ver>-<os>-<arch>-<sha12>.zip
//   - <id>-<ver>-<os>-<arch>-<sha12>.zip.sha256
//   - <id>-<ver>-<os>-<arch>-<sha12>.zip.filemap.json
//   - artifact.json
//   - <id>-<ver>-<os>-<arch>-<sha12>.zip.artifact.json

import { cpSync, existsSync, lstatSync, mkdirSync, mkdtempSync, readdirSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";
import { parseArgs } from "node:util";

const repoRoot = resolve(dirname(fileURLToPath(import.meta.url)), "..");
const defaultOs = process.platform === "win32" ? "windows" : "linux";
const defaultArch = process.arch === "arm64" ? "aarch64" : process.arch === "x64" ? "x86_64" : process.arch;

function copyTreeNoSymlinks(srcDir, dstDir) {
  if (!existsSync(srcDir)) throw new Error(`missing directory: ${srcDir}`);
  mkdirSync(dstDir, { recursive: true });
  for (const name of readdirSync(srcDir)) {
    const src = join(srcDir, name);
    const dst = join(dstDir, name);
    const stat = lstatSync(src);
    if (stat.isSymbolicLink()) {
      throw new Error(`symlink is not allowed in bundle input: ${src}`);
    }
    if (stat.isDirectory()) {
      copyTreeNoSymlinks(src, dst);
    } else if (stat.isFile()) {
      cpSync(src, dst);
    }
  }
}

async function main() {
  const { values } = parseArgs({
    options: {
      "output-dir": { type: "string" },
      commit: { type: "string" },
      tag: { type: "string" },
      version: { type: "string" },
      os: { type: "string" },
      arch: { type: "string" },
      launcher: { type: "string" },
      backend: { type: "string" },
      "web-dist": { type: "string" },
      "engine-assets": { type: "string" },
      packager: { type: "string" },
      "pacs-root": { type: "string" },
      products: { type: "string" },
      approvals: { type: "string" },
      "release-notes": { type: "string" },
    },
  });

  const outputDir = values["output-dir"];
  const commit = values.commit;
  const tag = values.tag;
  const osName = values.os || defaultOs;
  const arch = values.arch || defaultArch;
  const pacsRoot = resolve(values["pacs-root"] || join(repoRoot, "..", "auto-pacs"));

  if (!outputDir) throw new Error("--output-dir is required");
  if (!commit || !/^[0-9a-f]{40}$/u.test(commit)) throw new Error("--commit must be 40 lowercase hex chars");
  if (!tag) throw new Error("--tag is required");

  const { packagePayload, verifyPayload } = await import(pathToFileURL(join(pacsRoot, "scripts", "package-payload.mjs")).href);

  const ext = osName === "windows" ? ".exe" : "";
  const launcherBin = resolve(values.launcher || join(repoRoot, "launcher", "target", "release", `auto-reader${ext}`));
  const backendBin = resolve(values.backend || "");
  const webDistDir = resolve(values["web-dist"] || "");
  const engineAssetsDir = resolve(values["engine-assets"] || join(repoRoot, "src", "assets", "engine-assets"));

  if (!existsSync(launcherBin)) throw new Error(`missing launcher binary: ${launcherBin}`);
  if (!values.backend || !existsSync(backendBin)) throw new Error(`missing backend binary: ${backendBin}`);
  if (!values["web-dist"] || !existsSync(join(webDistDir, "index.html"))) {
    throw new Error(`missing built Vue production bundle: ${join(webDistDir, "index.html")}`);
  }
  if (!existsSync(join(engineAssetsDir, "manifest.json"))) {
    throw new Error(`missing engine-assets/manifest.json: ${engineAssetsDir}`);
  }

  const stage = mkdtempSync(join(tmpdir(), "auto-reader-pkg-"));
  try {
    // AutoReader ships ~400 files (web/ + engine-assets/); raise A2R's default 2^24 WU budget.
    if (!process.env.A2X_RT_BUDGET) {
      process.env.A2X_RT_BUDGET = "536870912";
    }
    const inputDir = join(stage, "input");
    mkdirSync(inputDir, { recursive: true });

    const pacRaw = readFileSync(join(repoRoot, "pac.at"), "utf8");
    const verMatch = /version:\s*"([^"]+)"/u.exec(pacRaw);
    const effectiveVersion = values.version || verMatch?.[1] || "0.1.0";
    const effectivePac = join(stage, "pac.at");
    writeFileSync(
      effectivePac,
      pacRaw.replace(/version:\s*"[^"]+"/u, `version: "${effectiveVersion}"`),
      "utf8",
    );

    cpSync(launcherBin, join(inputDir, `auto-reader${ext}`));
    cpSync(backendBin, join(inputDir, `auto-reader-back${ext}`));
    copyTreeNoSymlinks(webDistDir, join(inputDir, "web"));
    copyTreeNoSymlinks(engineAssetsDir, join(inputDir, "engine-assets"));
    cpSync(effectivePac, join(inputDir, "pac.at"));

    const products = resolve(values.products || join(pacsRoot, "catalog", "products.at"));
    const approvals = resolve(values.approvals || join(pacsRoot, "catalog", "approved-repositories.json"));
    const packager = values.packager || process.env.PACS_PACKAGER;

    const resolvedOut = resolve(outputDir);
    if (existsSync(resolvedOut)) {
      rmSync(resolvedOut, { recursive: true, force: true });
    }

    const pkg = packagePayload({
      inputDir,
      pac: effectivePac,
      outputDir: resolvedOut,
      emitFilemap: true,
      os: osName,
      arch,
      commit,
      tag,
      entrypoint: `auto-reader${ext}`,
      releaseNotes: values["release-notes"],
      products,
      approvals,
      packager,
    });

    const verified = verifyPayload({
      pac: effectivePac,
      outputDir: resolvedOut,
      os: osName,
      arch,
      commit,
      tag,
      entrypoint: `auto-reader${ext}`,
      releaseNotes: values["release-notes"],
      products,
      approvals,
      packager,
    });
    if (!verified.verified) {
      throw new Error("packagePayload verify-only failed");
    }

    const uniqueArtifactPath = join(resolvedOut, `${pkg.zip}.artifact.json`);
    cpSync(join(resolvedOut, "artifact.json"), uniqueArtifactPath);

    process.stdout.write(
      `${JSON.stringify(
        {
          verified: true,
          zip: pkg.zip,
          sha256: verified.sha256,
          bytes: verified.bytes,
          upload_assets: [
            pkg.zip,
            `${pkg.zip}.sha256`,
            `${pkg.zip}.filemap.json`,
            `${pkg.zip}.artifact.json`,
          ],
        },
        null,
        2,
      )}\n`,
    );
  } finally {
    rmSync(stage, { recursive: true, force: true });
  }
}

main().catch((error) => {
  process.stderr.write(`package-portable failed: ${error.message}\n`);
  process.exitCode = 1;
});
