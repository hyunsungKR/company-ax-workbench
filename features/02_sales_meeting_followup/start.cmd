@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo Project environment missing. Run uv sync --locked first.
  pause
  exit /b 1
)
for /f "usebackq delims=" %%I in (`powershell -NoProfile -Command "Join-Path (Get-AppxPackage OpenAI.Codex).InstallLocation 'app\resources\codex.exe'"`) do set "SALES_CODEX=%%I"
".venv\Scripts\python.exe" -m sales_followup.workshop
pause
