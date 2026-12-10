# One-click installer for Windows (Antigravity / Claude Code / Codex)
$ErrorActionPreference = "Stop"

$RepoDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$TargetRoot = Join-Path $HOME ".agents\skills"

if (-not (Test-Path $TargetRoot)) {
    New-Item -ItemType Directory -Path $TargetRoot -Force | Out-Null
}

$Skills = @("academic-revision-sync", "academic-docx-publish-audit")

foreach ($Skill in $Skills) {
    $Src = Join-Path $RepoDir $Skill
    $Dst = Join-Path $TargetRoot $Skill
    if (-not (Test-Path $Src)) {
        throw "Source skill folder not found: $Src"
    }
    if (Test-Path $Dst) {
        Remove-Item -Path $Dst -Recurse -Force
    }
    Copy-Item -Path $Src -Destination $Dst -Recurse -Force
    Write-Host "[OK] Installed $Skill -> $Dst" -ForegroundColor Green
}

Write-Host "`nDone! Restart or open a new chat in your AI assistant to use both skills." -ForegroundColor Cyan
Write-Host "Optional Python deps for Word export: pip install python-docx pillow"
