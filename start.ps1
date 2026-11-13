# Starts both local AmanLink services. Safe to run again when already running.
param([switch]$EnableAccountCleanup, [switch]$SkipAccountCleanup)
$ErrorActionPreference = 'Stop'
$projectRoot = $PSScriptRoot
$engineRoot = Join-Path $projectRoot 'engine'
$laravelRoot = Join-Path $projectRoot 'laravel'
$pythonPath = Join-Path $engineRoot 'venv\Scripts\python.exe'
$logRoot = Join-Path $projectRoot '.run'
$cleanupConfigured = -not $SkipAccountCleanup -and (Select-String -LiteralPath (Join-Path $laravelRoot '.env') -Pattern '^ACCOUNT_PURGE_ENABLED=(true|1)$' -Quiet)

if (-not (Test-Path -LiteralPath $pythonPath)) {
    throw 'Python environment missing. Follow the engine setup in README.md first.'
}
$phpPath = (Get-Command php -ErrorAction Stop).Source
# PHP_INI_SCAN_DIR is inherited by artisan's PHP server child. -d on artisan is not.
$previousIniScan = [Environment]::GetEnvironmentVariable('PHP_INI_SCAN_DIR', 'Process')
$uploadIni = Join-Path $projectRoot 'docker\php\conf.d'
$separator = [IO.Path]::PathSeparator
$env:PHP_INI_SCAN_DIR = $previousIniScan + $separator + $uploadIni

New-Item -ItemType Directory -Path $logRoot -Force | Out-Null
Add-Type -AssemblyName System.Net.Http
$handler = [System.Net.Http.HttpClientHandler]::new()
$handler.UseProxy = $false
$client = [System.Net.Http.HttpClient]::new($handler)
$client.Timeout = [TimeSpan]::FromSeconds(2)

function Test-AmanLinkService([string]$Url, [string]$Kind) {
    try {
        $response = $client.GetAsync($Url).GetAwaiter().GetResult()
        try {
            if (-not $response.IsSuccessStatusCode) { return $false }
            $body = $response.Content.ReadAsStringAsync().GetAwaiter().GetResult()
            if ($Kind -eq 'engine') {
                $health = $body | ConvertFrom-Json
                return $health.status -eq 'ok' -and $health.engine -like 'AmanLink*'
            }
            return $body.Contains('AmanLink') -and $body.Contains('csrf-token')
        } finally { $response.Dispose() }
    } catch { return $false }
}

function Wait-AmanLinkService([string]$Url, [string]$Kind, $Process, [string]$LogPath) {
    for ($attempt = 0; $attempt -lt 20; $attempt++) {
        if (Test-AmanLinkService $Url $Kind) { return }
        $Process.Refresh()
        if ($Process.HasExited) { throw "The $Kind service stopped. See $LogPath" }
        Start-Sleep -Milliseconds 400
    }
    throw "The $Kind service did not become ready. Check port availability and $LogPath"
}

try {
    if (-not (Test-AmanLinkService 'http://127.0.0.1:8000/health' 'engine')) {
        $engineLog = Join-Path $logRoot 'engine-error.log'
        $engineProcess = Start-Process -FilePath $pythonPath -ArgumentList @('-m', 'uvicorn', 'main:app', '--host=127.0.0.1', '--port=8000','--no-access-log','--no-proxy-headers') -WorkingDirectory $engineRoot -WindowStyle Hidden -PassThru -RedirectStandardOutput (Join-Path $logRoot 'engine.log') -RedirectStandardError $engineLog
        Wait-AmanLinkService 'http://127.0.0.1:8000/health' 'engine' $engineProcess $engineLog
    }
    Write-Host 'Scanning engine ready: http://127.0.0.1:8000' -ForegroundColor Green

    if (-not (Test-AmanLinkService 'http://127.0.0.1:8080/' 'web')) {
        $webLog = Join-Path $logRoot 'web-error.log'
        $webProcess = Start-Process -FilePath $phpPath -ArgumentList @('artisan', 'serve', '--host=127.0.0.1', '--port=8080') -WorkingDirectory $laravelRoot -WindowStyle Hidden -PassThru -RedirectStandardOutput (Join-Path $logRoot 'web.log') -RedirectStandardError $webLog
        Wait-AmanLinkService 'http://127.0.0.1:8080/' 'web' $webProcess $webLog
    }
    Write-Host 'AmanLink ready: http://localhost:8080' -ForegroundColor Green
    if (-not $SkipAccountCleanup -and ($EnableAccountCleanup -or $cleanupConfigured)) {
    $schedulerPidFile = Join-Path $logRoot 'scheduler.pid'
    $schedulerRunning = $false
    $artisanPath = Join-Path $laravelRoot 'artisan'
    if (Test-Path -LiteralPath $schedulerPidFile) {
        $schedulerId = 0
        if ([int]::TryParse((Get-Content -LiteralPath $schedulerPidFile -Raw).Trim(), [ref]$schedulerId)) {
            $schedulerInfo = Get-CimInstance Win32_Process -Filter "ProcessId=$schedulerId" -ErrorAction SilentlyContinue
            $schedulerRunning = $schedulerInfo -and $schedulerInfo.ExecutablePath -eq $phpPath -and $schedulerInfo.CommandLine.Contains($artisanPath) -and $schedulerInfo.CommandLine.Contains('schedule:work')
        }
    }
    if (-not $schedulerRunning) {
        if (Test-Path -LiteralPath (Join-Path $laravelRoot 'bootstrap\cache\config.php')) {
            & $phpPath $artisanPath config:clear
            if ($LASTEXITCODE -ne 0) { throw 'Could not refresh configuration before starting the cleanup scheduler.' }
        }
        $previousPurgeFlag = [Environment]::GetEnvironmentVariable('ACCOUNT_PURGE_ENABLED', 'Process')
        try {
        $env:ACCOUNT_PURGE_ENABLED = 'true'
        $schedulerProcess = Start-Process -FilePath $phpPath -ArgumentList @(('"' + $artisanPath + '"'), 'schedule:work') -WorkingDirectory $laravelRoot -WindowStyle Hidden -PassThru -RedirectStandardOutput (Join-Path $logRoot 'scheduler.log') -RedirectStandardError (Join-Path $logRoot 'scheduler-error.log')
        $schedulerProcess.Id | Set-Content -LiteralPath $schedulerPidFile
        } finally {
            [Environment]::SetEnvironmentVariable('ACCOUNT_PURGE_ENABLED', $previousPurgeFlag, 'Process')
        }
    }
    Write-Host 'Local cleanup scheduler ready (14-day account deletion requests).' -ForegroundColor Green
    } else {
        Write-Host 'Automatic account purge is disabled. Explicit opt-in: .\start.ps1 -EnableAccountCleanup'
    }
    Write-Host "Service logs: $logRoot"
} finally {
    $client.Dispose()
    $handler.Dispose()
    [Environment]::SetEnvironmentVariable('PHP_INI_SCAN_DIR', $previousIniScan, 'Process')
}
