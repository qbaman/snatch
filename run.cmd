@echo off
cd /d "%~dp0"
where ffmpeg >nul && where ffprobe >nul || goto missing
if not exist .venv\Scripts\python.exe (
  py -3 -m venv .venv || goto fail
)
if not exist .venv\Scripts\yt-dlp.exe (
  .venv\Scripts\python -m pip install -r requirements.txt || goto fail
)
.venv\Scripts\python app.py || goto fail
exit /b
:missing
echo Install FFmpeg including ffprobe and reopen this window.
:fail
pause
