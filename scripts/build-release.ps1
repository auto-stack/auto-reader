# AutoReader Windows x64 release build hook for AutoPacs (PLAN-011 / Plan A).
# Invoked by auto-pacs/scripts/release-dual-platform.ps1 with double-dash flags.
Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

# Parse both --flag value (PLAN-011 hook contract) and -flag value cleanly.
$opt = @{}
for ($i = 0; $i -lt $args.Count; $i++) {
    $a = [string]$args[$i]
    if ($a -match '^--?([A-Za-z][A-Za-z0-9_-]*)$' -and ($i + 1) -lt $args.Count) {
        $opt[$Matches[1].ToLowerInvariant()] = [string]$args[$i + 1]
        $i++
    }
}
function Require-Opt([string]$Key) {
    if (-not $opt.ContainsKey($Key) -or [string]::IsNullOrWhiteSpace($opt[$Key])) {
        throw "Missing required option: --$Key"
    }
    return $opt[$Key]
}
function Get-Opt([string]$Key, [string]$Default) {
    if ($opt.ContainsKey($Key) -and -not [string]::IsNullOrWhiteSpace($opt[$Key])) {
        return $opt[$Key]
    }
    return $Default
}

$Tag = Require-Opt "tag"
$Commit = Require-Opt "commit"
$OutputDir = Require-Opt "output-dir"
$Packager = Require-Opt "packager"
$PacsRoot = Require-Opt "pacs-root"
$Os = Get-Opt "os" "windows"
$Arch = Get-Opt "arch" "x86_64"
$AutostackRoot = Get-Opt "autostack-root" "D:/autostack"
$ReleaseTargetDir = Get-Opt "release-target-dir" "C:/Users/zhaop/.cache/pacs-reader-win-release-target"
$Jobs = Get-Opt "jobs" "2"

$repoRoot = (Resolve-Path -LiteralPath (Split-Path -Parent $PSScriptRoot)).Path
$autoRootFwd = ($AutostackRoot -replace "\\", "/").TrimEnd("/")

function Invoke-Checked {
    param([string]$Program, [string[]]$NativeArgs, [string]$ErrMsg)
    & $Program @NativeArgs
    if ($LASTEXITCODE -ne 0) {
        throw "$ErrMsg (exit $LASTEXITCODE)"
    }
}

Write-Host "[reader-release] repo=$repoRoot tag=$Tag commit=$Commit os=$Os arch=$Arch"

# 1. Build portable zero-dependency launcher (deterministic output path)
Write-Host "[reader-release] 1/5 building release launcher..."
$prevTarget = $env:CARGO_TARGET_DIR
$env:CARGO_TARGET_DIR = $null
try {
    Invoke-Checked "cargo" @("build", "--release", "--manifest-path", (Join-Path $repoRoot "launcher/Cargo.toml")) "Launcher release build failed"
} finally {
    $env:CARGO_TARGET_DIR = $prevTarget
}
$launcherBin = Join-Path $repoRoot "launcher/target/release/auto-reader.exe"
if (-not (Test-Path -LiteralPath $launcherBin)) {
    throw "Missing launcher binary: $launcherBin"
}

# 2. Prepare temp workspace with absolute sibling dependency paths
$sharedNodeModules = "D:/autostack/plan-artifacts/reader-023/build/ws/node_modules"
if (Test-Path -LiteralPath $sharedNodeModules) {
    # Place workspace directly under ws/ so Node ESM resolves ../node_modules with zero symlinks.
    $tempWs = Join-Path (Split-Path -Parent $sharedNodeModules) "rel-auto-reader"
} else {
    $tempWs = Join-Path ([System.IO.Path]::GetTempPath()) ("auto-reader-rel-" + [guid]::NewGuid().ToString("N").Substring(0, 10))
}
if (Test-Path -LiteralPath $tempWs) {
    Remove-Item -LiteralPath $tempWs -Recurse -Force
}
New-Item -ItemType Directory -Force -Path $tempWs | Out-Null
try {
    Write-Host "[reader-release] 2/5 preparing isolated build workspace: $tempWs"
    foreach ($dirName in @("src", "vendor")) {
        $src = Join-Path $repoRoot $dirName
        $dst = Join-Path $tempWs $dirName
        Copy-Item -LiteralPath $src -Destination $dst -Recurse -Force
    }

    $pacText = [System.IO.File]::ReadAllText((Join-Path $repoRoot "pac.at"), [System.Text.Encoding]::UTF8)
    $pacText = $pacText -replace 'file:\.\./auto-down/', "file:$autoRootFwd/auto-down/"
    $pacText = $pacText -replace 'path:\s*"\.\./auto-notes/', "path: `"$autoRootFwd/auto-notes/"
    $pacText = $pacText -replace 'autodown-core:path:\.\./\.\./\.\./auto-down/', "autodown-core:path:$autoRootFwd/auto-down/"
    [System.IO.File]::WriteAllText((Join-Path $tempWs "pac.at"), $pacText, [System.Text.UTF8Encoding]::new($false))

    # Resolve pinned gen-vue toolchain (matches READER-015..023 verified baseline)
    $pinnedTool = "C:/Users/zhaop/.codex/worktrees/reader-216/plan-216-artifacts/landing/tool-94fe5f566.exe"
    $pinnedLang = "C:/Users/zhaop/.codex/ui216-land/auto-lang"
    $pinnedWeb = "C:/Users/zhaop/.codex/ui216-land/auto-web"
    $pinnedLock = "D:/autostack/plan-artifacts/plan-012/reader-check-fp021/joint14/rust-workspace/Cargo.lock"

    if (Test-Path -LiteralPath $pinnedTool) {
        $toolBin = $pinnedTool
        $env:AUTO_LANG_ROOT = $pinnedLang
        $env:AUTO_WEB_ROOT = $pinnedWeb
    } elseif ($env:AUTO_UI_TOOL_BIN -and (Test-Path -LiteralPath $env:AUTO_UI_TOOL_BIN)) {
        $toolBin = $env:AUTO_UI_TOOL_BIN
    } else {
        throw "No auto-ui-tool.exe found for gen-vue"
    }
    $env:AUTO_UI_ACE_VUE = "1"
    $env:RUSTC_WRAPPER = ""
    $env:AUTO_HTTP_STEP_BUDGET = "1000000000"
    $env:AUTO_HTTP_REQUEST_TIMEOUT_MS = "300000"

    Write-Host "[reader-release] 3/5 running gen-vue via $toolBin..."
    Invoke-Checked $toolBin @("gen-vue", ($tempWs -replace "\\", "/")) "gen-vue failed"

    $rustWs = Join-Path $tempWs "rust-workspace"
    $backTomls = @(Get-ChildItem -Path $rustWs -Recurse -Filter "Cargo.toml" | Where-Object { $_.Directory.Name -like "*-back" })
    if ($backTomls.Count -ne 1) {
        throw "Expected exactly 1 generated *-back/Cargo.toml under $rustWs, found $($backTomls.Count)"
    }
    $backToml = $backTomls[0].FullName
    $backCrateName = $backTomls[0].Directory.Name

    # Normalize any .wt/<group>/auto-* relative paths in generated Cargo.toml
    $wsCargoToml = Join-Path $rustWs "Cargo.toml"
    $wsOrig = [System.IO.File]::ReadAllText($wsCargoToml, [System.Text.Encoding]::UTF8)
    $wsFixed = [Regex]::Replace($wsOrig, 'path\s*=\s*"[^"]*?[\\/]\.wt[\\/][^\\/]+[\\/](auto-[^"]+)"', {
        param($m)
        $rest = $m.Groups[1].Value -replace "\\", "/"
        return "path = `"$autoRootFwd/$rest`""
    })
    if ($wsFixed -ne $wsOrig) {
        [System.IO.File]::WriteAllText($wsCargoToml, $wsFixed, [System.Text.UTF8Encoding]::new($false))
    }

    if (Test-Path -LiteralPath $pinnedLock) {
        Copy-Item -LiteralPath $pinnedLock -Destination (Join-Path $rustWs "Cargo.lock") -Force
    }
    & cargo metadata --offline --format-version 1 --manifest-path $backToml | Out-Null
    if ($LASTEXITCODE -ne 0) {
        throw "cargo metadata --offline failed (exit $LASTEXITCODE)"
    }
    Write-Host "[reader-release] 4/5 building release Rust backend ($backCrateName)..."
    New-Item -ItemType Directory -Force -Path $ReleaseTargetDir | Out-Null
    Invoke-Checked "cargo" @("build", "--release", "--offline", "-j", $Jobs, "--manifest-path", $backToml, "--target-dir", $ReleaseTargetDir) "cargo build --release failed"
    $backendBin = Join-Path $ReleaseTargetDir "release/$backCrateName.exe"
    if (-not (Test-Path -LiteralPath $backendBin)) {
        throw "Missing built backend binary: $backendBin"
    }

    # 5. Build minified production Vue bundle via Vite
    Write-Host "[reader-release] 5/5 building production Vue bundle..."
    $vueDir = Join-Path $tempWs "gen/front/vue"
    $webDist = Join-Path $tempWs "web-dist"
    if (Test-Path -LiteralPath $sharedNodeModules) {
        $viteScript = @'
import { resolve } from 'node:path';
import { pathToFileURL } from 'node:url';
const [vueDir, outDir, modulesDir] = process.argv.slice(2);
const { build } = await import(pathToFileURL(resolve(modulesDir, 'vite/dist/node/index.js')).href);
process.chdir(vueDir);
await build({
  root: vueDir,
  mode: 'production',
  base: './',
  cacheDir: outDir + '-cache',
  build: { minify: 'esbuild', outDir, emptyOutDir: true, sourcemap: false, reportCompressedSize: false },
});
'@
        $viteDriver = Join-Path $tempWs "build-prod-ui.mjs"
        [System.IO.File]::WriteAllText($viteDriver, $viteScript, [System.Text.UTF8Encoding]::new($false))
        $env:NODE_ENV = "production"
        Invoke-Checked "node" @($viteDriver, $vueDir, $webDist, $sharedNodeModules) "Vite production build failed"
    } else {
        Push-Location $vueDir
        try {
            Invoke-Checked "pnpm.cmd" @("install", "--prefer-offline", "--no-frozen-lockfile") "pnpm install failed"
            Invoke-Checked "pnpm.cmd" @("exec", "vite", "build", "--base", "./", "--outDir", $webDist) "pnpm vite build failed"
        } finally {
            Pop-Location
        }
    }

    # Package portable bundle via AutoPacs
    $env:A2X_RT_BUDGET = "536870912"
    $pkgScript = Join-Path $repoRoot "scripts/package-portable.mjs"
    Invoke-Checked "node" @(
        $pkgScript,
        "--output-dir", $OutputDir,
        "--commit", $Commit,
        "--tag", $Tag,
        "--os", $Os,
        "--arch", $Arch,
        "--launcher", $launcherBin,
        "--backend", $backendBin,
        "--web-dist", $webDist,
        "--engine-assets", (Join-Path $repoRoot "src/assets/engine-assets"),
        "--packager", $Packager,
        "--pacs-root", $PacsRoot
    ) "package-portable.mjs failed"
} finally {
    if (Test-Path -LiteralPath $tempWs) {
        Remove-Item -LiteralPath $tempWs -Recurse -Force -ErrorAction SilentlyContinue
    }
}
