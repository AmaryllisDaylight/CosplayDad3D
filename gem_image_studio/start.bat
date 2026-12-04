@echo off
cd /d "%~dp0"
set "REPO_ROOT=%~dp0.."

echo ========================================================
echo   CosplayDad3D Glass Studio - Image ^& Tripo 3D Hub
echo   URL: http://127.0.0.1:5050
echo ========================================================

if not exist "%REPO_ROOT%\.venv\Scripts\python.exe" (
    echo [First-Time Setup] Creating shared Python virtual environment ^(.venv^)...
    python -m venv --system-site-packages "%REPO_ROOT%\.venv"
    "%REPO_ROOT%\.venv\Scripts\python.exe" -m pip install -r "%~dp0requirements.txt"
)

netstat -aon | findstr "127.0.0.1:5050" | findstr "LISTENING" >nul 2>&1
if %ERRORLEVEL% EQU 0 (
    echo Server is already running on http://127.0.0.1:5050
    start "" "http://127.0.0.1:5050"
    goto :eof
)

echo Starting server and opening browser...
"%REPO_ROOT%\.venv\Scripts\python.exe" "%~dp0app.py"
if %ERRORLEVEL% NEQ 0 (
    echo.
    echo Server stopped with error code %ERRORLEVEL%.
    pause
)
