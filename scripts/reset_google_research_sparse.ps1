param(
    [string]$RepoDir = "data/open/raw/google-research",
    [string]$SubDir = "android_in_the_wild"
)

$ErrorActionPreference = "Stop"

function Invoke-Git {
    param([string[]]$GitArgs)
    & git @GitArgs
    if ($LASTEXITCODE -ne 0) {
        throw "git command failed: git $($GitArgs -join ' ')"
    }
}

function Remove-RepoDir {
    param([string]$PathValue)

    if (-not (Test-Path $PathValue)) {
        return
    }

    $maxAttempts = 5
    for ($attempt = 1; $attempt -le $maxAttempts; $attempt++) {
        Write-Host "[INFO] Removing existing repo dir (attempt $attempt/$maxAttempts): $PathValue"
        try {
            Remove-Item -Recurse -Force $PathValue -ErrorAction Stop
        }
        catch {
            Write-Host "[WARN] Remove-Item failed, trying cmd rmdir fallback"
            cmd /c rmdir /s /q "$PathValue" | Out-Null
        }

        if (-not (Test-Path $PathValue)) {
            return
        }

        Start-Sleep -Seconds 2
    }

    throw "Failed to remove directory after retries (likely file lock): $PathValue`nClose apps/processes using this repo and re-run."
}

if (-not (Get-Command git -ErrorAction SilentlyContinue)) {
    throw "git not found in PATH"
}

$target = Resolve-Path "." | ForEach-Object { Join-Path $_ $RepoDir }

Remove-RepoDir -PathValue $target

Write-Host "[INFO] Cloning sparse google-research to: $target"
Invoke-Git -GitArgs @("clone", "--depth", "1", "--filter=blob:none", "--no-checkout", "https://github.com/google-research/google-research.git", "$target")
Invoke-Git -GitArgs @("-C", "$target", "sparse-checkout", "init", "--cone")
Invoke-Git -GitArgs @("-C", "$target", "sparse-checkout", "set", "$SubDir")
Invoke-Git -GitArgs @("-C", "$target", "checkout", "HEAD")

Write-Host "[INFO] Sparse checkout ready: $SubDir"
Write-Host "[INFO] Next: python scripts/check_datasets.py"
