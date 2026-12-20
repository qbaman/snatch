@echo off
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (
  echo Start run.cmd once before updating.
) else (
  .venv\Scripts\python -m pip install --upgrade "yt-dlp[default]"
)
pause
