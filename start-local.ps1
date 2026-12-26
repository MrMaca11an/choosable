$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
if (!(Test-Path .env)) { Copy-Item .env.example .env }
if (!(Test-Path .venv\Scripts\python.exe)) { python -m venv .venv; if ($LASTEXITCODE) { throw 'Python venv failed' } }
$py = (Resolve-Path .venv\Scripts\python.exe).Path
& $py -m pip install -r requirements.txt
if ($LASTEXITCODE) { throw 'Dependency installation failed' }
Get-Content .env | ForEach-Object {
  if ($_ -match '^\s*([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.*)$') {
    [Environment]::SetEnvironmentVariable($Matches[1], $Matches[2].Trim().Trim('"').Trim("'"), 'Process')
  }
}
& $py -m unittest discover -s tests -v
if ($LASTEXITCODE) { throw 'Tests failed; server not started' }
$api = Start-Process -FilePath $py -ArgumentList 'app.py' -PassThru -NoNewWindow
$bot = $null
try {
  $ready = $false
  for ($i=0; $i -lt 30; $i++) {
    if ($api.HasExited) { throw 'API exited' }
    try { Invoke-WebRequest http://127.0.0.1:8000/health -UseBasicParsing -TimeoutSec 2 | Out-Null; $ready=$true; break } catch { Start-Sleep 1 }
  }
  if (!$ready) { throw 'API health check failed' }
  Start-Process 'http://127.0.0.1:8000'
  if ($env:TELEGRAM_BOT_TOKEN) { $bot = Start-Process -FilePath $py -ArgumentList 'telegram_bot.py' -PassThru -NoNewWindow }
  Write-Host 'Choosable running. Press Enter to stop.'
  Read-Host | Out-Null
} finally {
  if ($bot -and !$bot.HasExited) { Stop-Process -Id $bot.Id }
  if (!$api.HasExited) { Stop-Process -Id $api.Id }
}
