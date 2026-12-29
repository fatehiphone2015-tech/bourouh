@echo off
cd /d "%~dp0"
start "" msedge --app=http://localhost:8000
python server.py
pause
