# PowerShell script to start FastAPI server
Set-Location D:\Curious-Model
Write-Host "Starting FastAPI server on http://localhost:8000" -ForegroundColor Green
Write-Host "Swagger docs available at: http://localhost:8000/docs" -ForegroundColor Cyan
uvicorn suvichaar_api.main:app --reload --host 0.0.0.0 --port 8000
