@echo off
cd /d D:\Curious-Model
echo Starting FastAPI server...
uvicorn suvichaar_api.main:app --reload --host 0.0.0.0 --port 8000
pause
