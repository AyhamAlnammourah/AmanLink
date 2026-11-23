# One-time migration of the three existing Google OAuth settings to a
# Windows-user-encrypted runtime file. No credential is printed.
$ErrorActionPreference = 'Stop'
$root = $PSScriptRoot
$legacy = Join-Path $root 'laravel\.env'
$python = Join-Path $root 'engine\venv\Scripts\python.exe'
$runtime = Join-Path $root '.run'
$target = Join-Path $runtime 'flask-google.dpapi.json'
if (Test-Path -LiteralPath $target) { throw 'Flask Google settings already exist.' }
$keys = @('GOOGLE_CLIENT_ID', 'GOOGLE_CLIENT_SECRET', 'GOOGLE_REDIRECT_URI')
$json = & $python -c 'import json,sys; from dotenv import dotenv_values; keys=("GOOGLE_CLIENT_ID","GOOGLE_CLIENT_SECRET","GOOGLE_REDIRECT_URI"); values=dotenv_values(sys.argv[1]); print(json.dumps({key:values.get(key) for key in keys}))' $legacy
if ($LASTEXITCODE -ne 0) { throw 'Could not read the previous Google settings.' }
$values = $json | ConvertFrom-Json -AsHashtable
$protected = [ordered]@{}
foreach ($key in $keys) {
    if ([string]::IsNullOrWhiteSpace($values[$key])) { throw "Missing Google setting: $key" }
    $protected[$key] = ConvertTo-SecureString $values[$key] -AsPlainText -Force | ConvertFrom-SecureString
}
New-Item -ItemType Directory -Path $runtime -Force | Out-Null
$protected | ConvertTo-Json -Compress | Set-Content -LiteralPath $target -Encoding utf8NoBOM
Write-Host 'Flask Google settings imported and encrypted for this Windows user.'
