@echo off
cd /d "%~dp0"
echo [myAISky] Starting backend server...
uvicorn backend.main:app --reload --port 8000
pause
