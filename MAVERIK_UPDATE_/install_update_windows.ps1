param(
  [string]$Target = "C:\MAVERIK"
)

Write-Host "Applying MAVERIK Iron Man-level update to $Target"
python .\apply_update.py --target $Target

Set-Location $Target
if (Test-Path ".\.venv\Scripts\Activate.ps1") {
  Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass -Force
  .\.venv\Scripts\Activate.ps1
}

python -m pip install --upgrade pip
pip install -r requirements.txt

Write-Host ""
Write-Host "Update installed. Start the server with:"
Write-Host "cd $Target"
Write-Host ".\.venv\Scripts\Activate.ps1"
Write-Host "python -m uvicorn server.server_app:app --host 0.0.0.0 --port 8080"
Write-Host "Then open http://localhost:8080/docs and run GET /ironman/health"
