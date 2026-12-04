@echo off
setlocal
cd /d "%~dp0"
where uv >nul 2>nul
if not errorlevel 1 (
  uv run --no-project --with langgraph==1.2.25 --with google-cloud-bigquery==3.47.1 --with sqlglot==30.37.0 python preview.py
) else if exist "%USERPROFILE%\.local\bin\uv.exe" (
  "%USERPROFILE%\.local\bin\uv.exe" run --no-project --with langgraph==1.2.25 --with google-cloud-bigquery==3.47.1 --with sqlglot==30.37.0 python preview.py
) else (
  echo uv is required to run the LangGraph preview.
  echo Install uv, then open this file again.
)
pause
