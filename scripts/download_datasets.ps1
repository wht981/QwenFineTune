param(
    [switch]$UpdateOnly,
    [switch]$SkipGoogleResearch
)

$ErrorActionPreference = 'Stop'
$env:GIT_TERMINAL_PROMPT = "0"

function Invoke-Git {
    param(
        [Parameter(Mandatory=$true)][string[]]$GitArgs
    )
    & git @GitArgs
    if ($LASTEXITCODE -ne 0) {
        throw "git command failed: git $($GitArgs -join ' ')"
    }
}

$rootDir = Resolve-Path (Join-Path $PSScriptRoot "..")
$rawDir = Join-Path $rootDir "data/open/raw"
$metaDir = Join-Path $rootDir "data/open/meta"

New-Item -ItemType Directory -Force -Path $rawDir | Out-Null
New-Item -ItemType Directory -Force -Path $metaDir | Out-Null

Write-Host "[INFO] Download target: $rawDir"

function Clone-With-Fallback {
    param(
        [Parameter(Mandatory=$true)][string]$TargetDir,
        [Parameter(Mandatory=$true)][string[]]$RepoUrls
    )

    $gitDir = Join-Path $TargetDir ".git"
    if (Test-Path $gitDir) {
        Write-Host "[INFO] Updating existing repo: $TargetDir"
        Invoke-Git -GitArgs @("-C", $TargetDir, "pull", "--ff-only")
        return
    }

    if ($UpdateOnly) {
        Write-Host "[INFO] Skip clone in -UpdateOnly mode: $TargetDir"
        return
    }

    foreach ($url in $RepoUrls) {
        Write-Host "[INFO] Trying clone: $url"
        if (Test-Path $TargetDir) {
            Remove-Item -Recurse -Force $TargetDir
        }
        try {
            Invoke-Git -GitArgs @("clone", "--depth", "1", $url, $TargetDir)
            return
        }
        catch {
            Write-Host "[WARN] Clone failed: $url"
        }
    }

    throw "All fallback clone URLs failed for $TargetDir"
}

function Ensure-GoogleResearch-Sparse {
    param(
        [Parameter(Mandatory=$true)][string]$TargetDir,
        [Parameter(Mandatory=$true)][string]$SubDir
    )

    $repoUrl = "https://github.com/google-research/google-research.git"
    $gitDir = Join-Path $TargetDir ".git"

    if (-not (Test-Path $gitDir)) {
        Write-Host "[INFO] Cloning google-research with sparse checkout: $SubDir"
        if (Test-Path $TargetDir) {
            Remove-Item -Recurse -Force $TargetDir
        }
        Invoke-Git -GitArgs @("clone", "--depth", "1", "--filter=blob:none", "--no-checkout", $repoUrl, $TargetDir)
        Invoke-Git -GitArgs @("-C", $TargetDir, "sparse-checkout", "init", "--cone")
        Invoke-Git -GitArgs @("-C", $TargetDir, "sparse-checkout", "set", $SubDir)
        Invoke-Git -GitArgs @("-C", $TargetDir, "checkout", "HEAD")
        return
    }

    Write-Host "[INFO] Updating existing google-research repo with sparse checkout: $SubDir"
    $lockPath = Join-Path $TargetDir ".git/info/sparse-checkout.lock"
    if (Test-Path $lockPath) {
        Write-Host "[WARN] Removing stale lock: $lockPath"
        Remove-Item -Force $lockPath
    }

    try {
        Invoke-Git -GitArgs @("-C", $TargetDir, "sparse-checkout", "init", "--cone")
        Invoke-Git -GitArgs @("-C", $TargetDir, "sparse-checkout", "set", $SubDir)
        Invoke-Git -GitArgs @("-C", $TargetDir, "pull", "--ff-only")
    }
    catch {
        Write-Host "[WARN] Sparse update failed on existing repo, recreating clean sparse clone"
        Remove-Item -Recurse -Force $TargetDir
        Invoke-Git -GitArgs @("clone", "--depth", "1", "--filter=blob:none", "--no-checkout", $repoUrl, $TargetDir)
        Invoke-Git -GitArgs @("-C", $TargetDir, "sparse-checkout", "init", "--cone")
        Invoke-Git -GitArgs @("-C", $TargetDir, "sparse-checkout", "set", $SubDir)
        Invoke-Git -GitArgs @("-C", $TargetDir, "checkout", "HEAD")
    }
}

Clone-With-Fallback -TargetDir (Join-Path $rawDir "screenspot") -RepoUrls @(
    "https://huggingface.co/datasets/rootsautomation/ScreenSpot",
    "https://github.com/likaixin2000/ScreenSpot-Pro-GUI-Grounding.git"
)

if (Test-Path (Join-Path $rawDir "screenspot/.git")) {
    try {
        & git lfs version | Out-Null
        if ($LASTEXITCODE -ne 0) {
            throw "git lfs version failed"
        }
        Write-Host "[INFO] Running git lfs pull for ScreenSpot"
        & git -C (Join-Path $rawDir "screenspot") lfs pull
        if ($LASTEXITCODE -ne 0) {
            throw "git lfs pull failed"
        }
    }
    catch {
        Write-Host "[WARN] git-lfs not found; ScreenSpot large files may remain as LFS pointers"
    }
}

$googleResearchDir = Join-Path $rawDir "google-research"
if (-not $SkipGoogleResearch) {
    Ensure-GoogleResearch-Sparse -TargetDir $googleResearchDir -SubDir "android_in_the_wild"
}
else {
    Write-Host "[INFO] Skip google-research sync (--SkipGoogleResearch enabled)"
}

$timestamp = (Get-Date).ToUniversalTime().ToString("yyyy-MM-ddTHH:mm:ssZ")
$logPath = Join-Path $metaDir "download_log.md"

@"
# Dataset Download Log

- Timestamp: $timestamp
- ScreenSpot source dir: $(Join-Path $rawDir "screenspot")
- Google Research source dir: $googleResearchDir
- Google Research sparse subtree: android_in_the_wild
- Google Research synced: $(-not $SkipGoogleResearch)

Notes:
- Rico is not auto-downloaded here because upstream distribution may require manual steps.
- See docs/dataset_download_guide.md for Rico instructions and license checks.
"@ | Set-Content -Path $logPath -Encoding UTF8

Write-Host "[INFO] Done."
Write-Host "[INFO] Next: inspect licenses and run conversion pipeline."
