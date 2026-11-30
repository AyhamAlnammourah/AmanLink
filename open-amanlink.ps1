param([switch]$Restart, [switch]$LocalOnly)

# One-click launcher: ensures FastAPI + Flask + ngrok are ready, then opens the site automatically.
$ErrorActionPreference = 'Stop'
$forward = @{ OpenBrowser = $true }
if ($Restart) { $forward.Restart = $true }
if ($LocalOnly) { $forward.LocalOnly = $true }

Write-Host 'Starting AmanLink (Flask + FastAPI + ngrok)...' -ForegroundColor Cyan
& (Join-Path $PSScriptRoot 'start-flask.ps1') @forward
