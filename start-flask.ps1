param([switch]$Restart, [switch]$LocalOnly, [switch]$OpenBrowser, [string]$PresentationOrigin,
      [ValidateRange(1, 72)][int]$PresentationHours = 72)

# Starts Flask and the existing FastAPI engine on loopback.
$ErrorActionPreference = 'Stop'
if ($PresentationOrigin) {
    $presentationUri = [Uri]$PresentationOrigin
    if (-not $presentationUri.IsAbsoluteUri -or $PresentationOrigin -cne "https://$($presentationUri.Host)") {
        throw 'PresentationOrigin must be one HTTPS origin with no path or port.'
    }
    $env:AMANLINK_PRESENTATION_ORIGIN = $PresentationOrigin
    $env:AMANLINK_PRESENTATION_UNTIL = [DateTimeOffset]::UtcNow.AddHours($PresentationHours).ToUnixTimeSeconds().ToString()
}
$projectRoot = $PSScriptRoot
$pythonPath = Join-Path $projectRoot 'engine\venv\Scripts\python.exe'
$logRoot = Join-Path $projectRoot '.run'
if (-not (Test-Path -LiteralPath $pythonPath)) { throw 'Python environment missing.' }
New-Item -ItemType Directory -Path $logRoot -Force | Out-Null

$enginePortFile = Join-Path $logRoot 'flask-engine-port.txt'
$webEnginePortFile = Join-Path $logRoot 'flask-web-engine-port.txt'

function Test-LocalService([string]$url, [string]$kind) {
    try {
        $response = Invoke-WebRequest -Uri $url -UseBasicParsing -TimeoutSec 2
        if ($response.StatusCode -ne 200) { return $false }
        if ($kind -eq 'web') { return $response.Headers['X-AmanLink-Web'] -eq 'Flask' }
        $health = $response.Content | ConvertFrom-Json
        return $health.status -eq 'ok' -and $health.engine -like 'AmanLink*'
    } catch { return $false }
}

function Get-PortListeners([int]$port) {
    return @(Get-NetTCPConnection -State Listen -LocalPort $port -ErrorAction SilentlyContinue | Sort-Object OwningProcess -Unique)
}

function Test-LoopbackPortBindable([int]$port) {
    $listener = [System.Net.Sockets.TcpListener]::new([System.Net.IPAddress]::Loopback, $port)
    try {
        $listener.Start()
        return $true
    } catch {
        return $false
    } finally {
        try { $listener.Stop() } catch {}
    }
}

function Get-RecordedPort([string]$filePath) {
    if (-not (Test-Path -LiteralPath $filePath -PathType Leaf)) { return $null }
    $raw = Get-Content -LiteralPath $filePath -Raw -ErrorAction SilentlyContinue
    if (-not $raw) { return $null }
    $parsed = 0
    if ([int]::TryParse($raw.Trim(), [ref]$parsed) -and $parsed -ge 1024 -and $parsed -le 65535) {
        return $parsed
    }
    return $null
}

function Stop-VerifiedWorkspaceListeners([int]$port, [string]$kind) {
    $url = if ($kind -eq 'web') { "http://127.0.0.1:$port/" } else { "http://127.0.0.1:$port/health" }
    $listeners = Get-PortListeners $port
    if ($listeners.Count -eq 0) { return }
    $verifiedListeners = @()
    foreach ($listener in $listeners) {
        $owned = Get-CimInstance Win32_Process -Filter "ProcessId=$($listener.OwningProcess)"
        $knownModule = $owned.CommandLine -match '(-m\s+(flask_web\.server|uvicorn\s+main:app|waitress))'
        $knownLegacyFlask = $owned.CommandLine -match '[\\/]engine[\\/]venv[\\/]Scripts[\\/]waitress-serve(\.exe)?' -and
            $owned.CommandLine -match 'flask_web:create_app'
        if (-not (Test-LocalService $url $kind) -or $owned.CommandLine -notlike "*$projectRoot*" -or
            -not ($knownModule -or $knownLegacyFlask)) {
            throw "Port $port is not a verified workspace-owned AmanLink process."
        }
        $verifiedListeners += $owned.ProcessId
    }
    foreach ($verifiedId in $verifiedListeners) {
        Stop-Process -Id $verifiedId -ErrorAction Stop
        Wait-Process -Id $verifiedId -Timeout 15 -ErrorAction SilentlyContinue
    }
}

$engineCandidates = @()
$configuredEngineUrl = [Environment]::GetEnvironmentVariable('ENGINE_URL', 'Process')
if ($configuredEngineUrl -and $configuredEngineUrl -match '^http://(?:127\.0\.0\.1|localhost):(\d+)/?$') {
    $engineCandidates += [int]$Matches[1]
}
foreach ($defaultCandidate in @(8000, 8100, 8101, 8102, 8103, 8104, 8105, 8110, 8120)) {
    if ($engineCandidates -notcontains $defaultCandidate) { $engineCandidates += $defaultCandidate }
}
$recordedEnginePort = Get-RecordedPort $enginePortFile

if ($Restart) {
    Stop-VerifiedWorkspaceListeners 8080 'web'
    $restartEnginePorts = @()
    foreach ($candidate in (@($recordedEnginePort) + $engineCandidates)) {
        if ($candidate -and ($restartEnginePorts -notcontains $candidate)) { $restartEnginePorts += $candidate }
    }
    foreach ($candidate in $restartEnginePorts) {
        if ((Get-PortListeners $candidate).Count -gt 0) {
            Stop-VerifiedWorkspaceListeners $candidate 'engine'
        }
    }
}

$enginePort = $null
$checkExisting = @()
foreach ($candidate in (@($recordedEnginePort) + $engineCandidates)) {
    if ($candidate -and ($checkExisting -notcontains $candidate)) { $checkExisting += $candidate }
}
foreach ($candidate in $checkExisting) {
    if ((Get-PortListeners $candidate).Count -gt 0 -and (Test-LocalService "http://127.0.0.1:$candidate/health" 'engine')) {
        $enginePort = $candidate
        break
    }
}

if ($null -eq $enginePort) {
    foreach ($candidate in $engineCandidates) {
        if ((Get-PortListeners $candidate).Count -eq 0 -and (Test-LoopbackPortBindable $candidate)) {
            $enginePort = $candidate
            break
        }
    }
    if ($null -eq $enginePort) {
        throw 'No bindable loopback port was found for the scanning engine. Check Windows excluded port ranges (netsh interface ipv4 show excludedportrange protocol=tcp).'
    }
    if ($enginePort -ne 8000) {
        Write-Host "Port 8000 is unavailable on this host; starting scanning engine on loopback port $enginePort." -ForegroundColor Yellow
    }
    $engineProcess = Start-Process -FilePath $pythonPath -ArgumentList @('-m','uvicorn','main:app','--host','127.0.0.1','--port',$enginePort.ToString(),'--no-access-log','--no-proxy-headers') -WorkingDirectory (Join-Path $projectRoot 'engine') -WindowStyle Hidden -PassThru -RedirectStandardOutput (Join-Path $logRoot 'flask-engine.log') -RedirectStandardError (Join-Path $logRoot 'flask-engine-error.log')
    for ($attempt = 0; $attempt -lt 150 -and -not (Test-LocalService "http://127.0.0.1:$enginePort/health" 'engine'); $attempt++) {
        if ($engineProcess.HasExited) { throw 'Scanning engine stopped during startup.' }
        Start-Sleep -Milliseconds 400
    }
    if (-not (Test-LocalService "http://127.0.0.1:$enginePort/health" 'engine')) { throw 'Scanning engine did not become ready.' }
}
Set-Content -LiteralPath $enginePortFile -Value $enginePort.ToString() -Encoding Ascii
$engineUrl = "http://127.0.0.1:$enginePort"

if ((Get-PortListeners 8080).Count -gt 0 -and (Test-LocalService 'http://127.0.0.1:8080/' 'web')) {
    $webEnginePort = Get-RecordedPort $webEnginePortFile
    if ($webEnginePort -ne $enginePort) {
        Stop-VerifiedWorkspaceListeners 8080 'web'
    }
}

if (-not (Test-LocalService 'http://127.0.0.1:8080/' 'web')) {
    $otherWebsite = $false
    try {
        $other = Invoke-WebRequest 'http://127.0.0.1:8080/' -UseBasicParsing -TimeoutSec 2
        $otherWebsite = $other.StatusCode -eq 200
    } catch {}
    if ($otherWebsite) { throw 'Port 8080 already serves a different website. Stop it before starting Flask.' }
    if ((Get-PortListeners 8080).Count -gt 0 -or -not (Test-LoopbackPortBindable 8080)) {
        throw 'Port 8080 cannot be bound by Flask (either in use or reserved by Windows). Check: netsh interface ipv4 show excludedportrange protocol=tcp'
    }
    $googleFile = Join-Path $logRoot 'flask-google.dpapi.json'
    $sessionKeyFile = Join-Path $logRoot 'flask-session.dpapi'
    $restored = @{}
    $previousEngineUrl = [Environment]::GetEnvironmentVariable('ENGINE_URL', 'Process')
    try {
        [Environment]::SetEnvironmentVariable('ENGINE_URL', $engineUrl, 'Process')
        if (-not [Environment]::GetEnvironmentVariable('FLASK_SECRET_KEY', 'Process')) {
            if (-not (Test-Path -LiteralPath $sessionKeyFile -PathType Leaf)) {
                $key = [Convert]::ToBase64String([Security.Cryptography.RandomNumberGenerator]::GetBytes(32))
                ConvertTo-SecureString $key -AsPlainText -Force | ConvertFrom-SecureString |
                    Set-Content -LiteralPath $sessionKeyFile -Encoding Ascii
                $key = $null
            }
            $protected = (Get-Content -LiteralPath $sessionKeyFile -Raw).Trim()
            $secret = ConvertTo-SecureString $protected
            $restored['FLASK_SECRET_KEY'] = $true
            [Environment]::SetEnvironmentVariable('FLASK_SECRET_KEY', [Net.NetworkCredential]::new('', $secret).Password, 'Process')
        }
        if (Test-Path -LiteralPath $googleFile) {
            $encrypted = Get-Content -LiteralPath $googleFile -Raw | ConvertFrom-Json
            foreach ($name in @('GOOGLE_CLIENT_ID','GOOGLE_CLIENT_SECRET','GOOGLE_REDIRECT_URI','ADMIN_EMAIL')) {
                if ([Environment]::GetEnvironmentVariable($name, 'Process') -or -not $encrypted.$name) { continue }
                $secret = ConvertTo-SecureString $encrypted.$name
                $restored[$name] = $true
                [Environment]::SetEnvironmentVariable($name, [Net.NetworkCredential]::new('', $secret).Password, 'Process')
            }
        }
        $webProcess = Start-Process -FilePath $pythonPath -ArgumentList @('-m','flask_web.server') -WorkingDirectory $projectRoot -WindowStyle Hidden -PassThru -RedirectStandardOutput (Join-Path $logRoot 'flask-web.log') -RedirectStandardError (Join-Path $logRoot 'flask-web-error.log')
    } finally {
        [Environment]::SetEnvironmentVariable('ENGINE_URL', $previousEngineUrl, 'Process')
        foreach ($name in $restored.Keys) {
            [Environment]::SetEnvironmentVariable($name, $null, 'Process')
        }
    }
    for ($attempt = 0; $attempt -lt 150 -and -not (Test-LocalService 'http://127.0.0.1:8080/' 'web'); $attempt++) {
        if ($webProcess.HasExited) { throw 'Flask web server stopped during startup.' }
        Start-Sleep -Milliseconds 400
    }
    if (-not (Test-LocalService 'http://127.0.0.1:8080/' 'web')) { throw 'Flask web server did not become ready.' }
    Set-Content -LiteralPath $webEnginePortFile -Value $enginePort.ToString() -Encoding Ascii
}

Write-Host "Engine service: $engineUrl" -ForegroundColor Green
Write-Host 'Flask site: http://127.0.0.1:8080/' -ForegroundColor Green

$tunnel = $null
if (-not $LocalOnly) {
    $ngrokCommand = Get-Command ngrok -ErrorAction SilentlyContinue
    if ($ngrokCommand) {
        function Get-FlaskTunnel {
            try {
                $state = Invoke-RestMethod 'http://127.0.0.1:4040/api/tunnels' -TimeoutSec 2
                return @($state.tunnels | Where-Object { $_.public_url -like 'https://*' -and $_.config.addr -match '^(?:http://)?(?:localhost|127\.0\.0\.1):8080/?$' } | Select-Object -First 1)[0]
            } catch { return $null }
        }
        $tunnel = Get-FlaskTunnel
        if (-not $tunnel) {
            $tunnelProcess = Start-Process -FilePath $ngrokCommand.Source -ArgumentList @('http','8080','--inspect=false','--log=stdout') -WorkingDirectory $projectRoot -WindowStyle Hidden -PassThru -RedirectStandardOutput (Join-Path $logRoot 'ngrok-flask.log') -RedirectStandardError (Join-Path $logRoot 'ngrok-flask-error.log')
            for ($attempt = 0; $attempt -lt 75 -and -not $tunnel; $attempt++) {
                if ($tunnelProcess.HasExited) { throw 'Public tunnel stopped during startup. Check .run/ngrok-flask.log and .run/ngrok-flask-error.log.' }
                Start-Sleep -Milliseconds 400
                $tunnel = Get-FlaskTunnel
            }
        }
        if (-not $tunnel) { throw 'Public tunnel did not become ready. Check .run/ngrok-flask.log and .run/ngrok-flask-error.log.' }
        Write-Host "Flask public link: $($tunnel.public_url)" -ForegroundColor Green
    } else {
        Write-Host 'ngrok is unavailable; only the local Flask link is ready.'
    }
}

if ($OpenBrowser) {
    $openUrl = if (-not $LocalOnly -and $tunnel -and $tunnel.public_url) { $tunnel.public_url } else { 'http://127.0.0.1:8080/' }
    Write-Host "Opening browser: $openUrl" -ForegroundColor Cyan
    Start-Process $openUrl | Out-Null
}
