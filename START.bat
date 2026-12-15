@echo off
setlocal
cd /d "%~dp0"
set HF_HOME=%~dp0.cache\huggingface
set HF_HUB_OFFLINE=1
set TRANSFORMERS_OFFLINE=1
set HF_HUB_DISABLE_TELEMETRY=1
set PIP_CACHE_DIR=%~dp0.cache\pip
if not exist ".venv\Scripts\python.exe" (
  echo Missing project environment. See README.md.
  pause
  exit /b 1
)
echo Screenshot Rescue - http://127.0.0.1:8765
echo First start loads the local model. Keep this window open.
start "" "http://127.0.0.1:8765"
".venv\Scripts\python.exe" app.py
pause
