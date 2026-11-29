$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $PSScriptRoot
$pythonPath = Join-Path $projectRoot '.venv\Scripts\python.exe'
$startedApi = $false
$apiProcess = $null

if (-not (Test-Path -LiteralPath $pythonPath)) {
  throw 'Project Python environment is missing. Create it with: py -3 -m venv .venv; then install dependencies with: .\.venv\Scripts\python.exe -m pip install -r requirements.txt'
}

$apiReady = $false
try {
  $null = Invoke-RestMethod -Uri 'http://127.0.0.1:8000/health' -TimeoutSec 2
  $apiReady = $true
} catch {
  $apiProcess = Start-Process -FilePath $pythonPath -ArgumentList @('-m', 'uvicorn', 'backend.app.main:app', '--host', '127.0.0.1', '--port', '8000') -WorkingDirectory $projectRoot -WindowStyle Hidden -PassThru
  $startedApi = $true
  for ($attempt = 0; $attempt -lt 30; $attempt++) {
    Start-Sleep -Milliseconds 500
    try {
      $null = Invoke-RestMethod -Uri 'http://127.0.0.1:8000/health' -TimeoutSec 2
      $apiReady = $true
      break
    } catch {
      if ($apiProcess.HasExited) { break }
    }
  }
}

if (-not $apiReady) {
  if ($startedApi -and $apiProcess -and -not $apiProcess.HasExited) { Stop-Process -Id $apiProcess.Id -Force }
  throw 'The study API did not become healthy on port 8000. Check backend dependencies and backend/.env.'
}

Write-Host 'Study API is ready at http://127.0.0.1:8000. Starting the website at http://localhost:5173.'
try {
  Push-Location $projectRoot
  npm.cmd run dev -- --host=127.0.0.1
} finally {
  Pop-Location
  if ($startedApi -and $apiProcess -and -not $apiProcess.HasExited) {
    Stop-Process -Id $apiProcess.Id -Force
  }
}
