# Starts the Flask migration preview and the existing FastAPI engine on loopback.
$ErrorActionPreference = 'Stop'
$projectRoot = $PSScriptRoot
$pythonPath = Join-Path $projectRoot 'engine\venv\Scripts\python.exe'
$waitressPath = Join-Path $projectRoot 'engine\venv\Scripts\waitress-serve.exe'
$logRoot = Join-Path $projectRoot '.run'
if (-not (Test-Path -LiteralPath $pythonPath)) { throw 'Python environment missing.' }
if (-not (Test-Path -LiteralPath $waitressPath)) { throw 'Waitress missing. Install flask_web/requirements.txt first.' }
New-Item -ItemType Directory -Path $logRoot -Force | Out-Null

function Test-LocalService([string]$url, [string]$kind) {
    try {
        $response = Invoke-WebRequest -Uri $url -UseBasicParsing -TimeoutSec 2
        if ($response.StatusCode -ne 200) { return $false }
        if ($kind -eq 'web') { return $response.Headers['X-AmanLink-Web'] -eq 'Flask' }
        $health = $response.Content | ConvertFrom-Json
        return $health.status -eq 'ok' -and $health.engine -like 'AmanLink*'
    } catch { return $false }
}

if (-not (Test-LocalService 'http://127.0.0.1:8000/health' 'engine')) {
    $engineProcess = Start-Process -FilePath $pythonPath -ArgumentList @('-m','uvicorn','main:app','--host','127.0.0.1','--port','8000','--no-access-log','--no-proxy-headers') -WorkingDirectory (Join-Path $projectRoot 'engine') -WindowStyle Hidden -PassThru -RedirectStandardOutput (Join-Path $logRoot 'flask-engine.log') -RedirectStandardError (Join-Path $logRoot 'flask-engine-error.log')
    for ($attempt = 0; $attempt -lt 150 -and -not (Test-LocalService 'http://127.0.0.1:8000/health' 'engine'); $attempt++) {
        if ($engineProcess.HasExited) { throw 'Scanning engine stopped during startup.' }
        Start-Sleep -Milliseconds 400
    }
    if (-not (Test-LocalService 'http://127.0.0.1:8000/health' 'engine')) { throw 'Scanning engine did not become ready.' }
}

if (-not (Test-LocalService 'http://127.0.0.1:8080/' 'web')) {
    $otherWebsite = $false
    try {
        $other = Invoke-WebRequest 'http://127.0.0.1:8080/' -UseBasicParsing -TimeoutSec 2
        $otherWebsite = $other.StatusCode -eq 200
    } catch {}
    if ($otherWebsite) { throw 'Port 8080 already serves a different website. Stop it before starting Flask.' }
    $googleFile = Join-Path $logRoot 'flask-google.dpapi.json'
    $sessionKeyFile = Join-Path $logRoot 'flask-session.dpapi'
    $restored = @{}
    try {
        if (-not [Environment]::GetEnvironmentVariable('FLASK_SECRET_KEY', 'Process')) {
            if (-not (Test-Path -LiteralPath $sessionKeyFile -PathType Leaf)) {
                $key = [Convert]::ToBase64String([Security.Cryptography.RandomNumberGenerator]::GetBytes(32))
                ConvertTo-SecureString $key -AsPlainText -Force | ConvertFrom-SecureString |
                    Set-Content -LiteralPath $sessionKeyFile -Encoding utf8NoBOM
                $key = $null
            }
            $protected = (Get-Content -LiteralPath $sessionKeyFile -Raw).Trim()
            $secret = ConvertTo-SecureString $protected
            $restored['FLASK_SECRET_KEY'] = $true
            [Environment]::SetEnvironmentVariable('FLASK_SECRET_KEY', [Net.NetworkCredential]::new('', $secret).Password, 'Process')
        }
        if (Test-Path -LiteralPath $googleFile) {
            $encrypted = Get-Content -LiteralPath $googleFile -Raw | ConvertFrom-Json -AsHashtable
            foreach ($name in @('GOOGLE_CLIENT_ID','GOOGLE_CLIENT_SECRET','GOOGLE_REDIRECT_URI')) {
                if ([Environment]::GetEnvironmentVariable($name, 'Process')) { continue }
                $secret = ConvertTo-SecureString $encrypted[$name]
                $restored[$name] = $true
                [Environment]::SetEnvironmentVariable($name, [Net.NetworkCredential]::new('', $secret).Password, 'Process')
            }
        }
        $webProcess = Start-Process -FilePath $waitressPath -ArgumentList @('--host=127.0.0.1','--port=8080','--threads=4','--connection-limit=32','--cleanup-interval=10','--channel-timeout=60','--max-request-body-size=105906176','--call','flask_web:create_app') -WorkingDirectory $projectRoot -WindowStyle Hidden -PassThru -RedirectStandardOutput (Join-Path $logRoot 'flask-web.log') -RedirectStandardError (Join-Path $logRoot 'flask-web-error.log')
    } finally {
        foreach ($name in $restored.Keys) {
            [Environment]::SetEnvironmentVariable($name, $null, 'Process')
        }
    }
    for ($attempt = 0; $attempt -lt 150 -and -not (Test-LocalService 'http://127.0.0.1:8080/' 'web'); $attempt++) {
        if ($webProcess.HasExited) { throw 'Flask web server stopped during startup.' }
        Start-Sleep -Milliseconds 400
    }
    if (-not (Test-LocalService 'http://127.0.0.1:8080/' 'web')) { throw 'Flask web server did not become ready.' }
}
Write-Host 'Flask site: http://127.0.0.1:8080/' -ForegroundColor Green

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
            if ($tunnelProcess.HasExited) { throw 'Public tunnel stopped during startup. Check .run/ngrok-flask-error.log.' }
            Start-Sleep -Milliseconds 400
            $tunnel = Get-FlaskTunnel
        }
    }
    if (-not $tunnel) { throw 'Public tunnel did not become ready. Check .run/ngrok-flask-error.log.' }
    Write-Host "Flask public link: $($tunnel.public_url)" -ForegroundColor Green
} else {
    Write-Host 'ngrok is unavailable; only the local Flask link is ready.'
}
