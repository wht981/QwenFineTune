param(
    [switch]$SkipResetGoogleResearch,
    [switch]$SkipHealthCheck,
    [switch]$IncludeGoogleResearch
)

$ErrorActionPreference = 'Stop'
$scriptRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$repoRoot = Resolve-Path (Join-Path $scriptRoot "..")

function Invoke-PSFile {
    param(
        [Parameter(Mandatory=$true)][string]$FilePath,
        [string[]]$Args = @()
    )
    & powershell -ExecutionPolicy Bypass -File $FilePath @Args
    if ($LASTEXITCODE -ne 0) {
        throw "Child script failed: $FilePath"
    }
}

function Invoke-Cmd {
    param(
        [Parameter(Mandatory=$true)][string[]]$CmdArgs
    )
    if ($CmdArgs.Count -eq 0) {
        throw "Invoke-Cmd requires at least one argument"
    }
    $exe = $CmdArgs[0]
    $args = @()
    if ($CmdArgs.Count -gt 1) {
        $args = $CmdArgs[1..($CmdArgs.Count - 1)]
    }
    & $exe @args
    if ($LASTEXITCODE -ne 0) {
        throw "Command failed: $($CmdArgs -join ' ')"
    }
}

if (-not (Get-Command git -ErrorAction SilentlyContinue)) {
    throw "git not found in PATH"
}

try {
    git lfs version | Out-Null
}
catch {
    throw "git lfs is required. Install Git LFS, then run: git lfs install"
}

if ($IncludeGoogleResearch -and -not $SkipResetGoogleResearch) {
    Write-Host "[STEP] Reset google-research to sparse checkout"
    Invoke-PSFile -FilePath (Join-Path $scriptRoot "reset_google_research_sparse.ps1")
}

Write-Host "[STEP] Update datasets (ScreenSpot + logs + sparse refresh)"
$dlArgs = @("-UpdateOnly")
if (-not $IncludeGoogleResearch) {
    $dlArgs += "-SkipGoogleResearch"
}
Invoke-PSFile -FilePath (Join-Path $scriptRoot "download_datasets.ps1") -Args $dlArgs

if (-not $SkipHealthCheck) {
    Write-Host "[STEP] Run dataset health checks"
    Push-Location $repoRoot
    try {
        Invoke-Cmd -CmdArgs @("python", "scripts/check_datasets.py")
    }
    finally {
        Pop-Location
    }
}

Write-Host "[DONE] Dataset one-click bootstrap complete"
