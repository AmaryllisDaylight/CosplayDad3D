@echo off
title @CosplayDad3D Desktop Command Center (http://127.0.0.1:5055)
cd /d "%~dp0"

netstat -aon | findstr "127.0.0.1:5055" | findstr "LISTENING" >nul 2>&1
if %ERRORLEVEL% EQU 0 (
    start "" "http://127.0.0.1:5055"
    goto :eof
)

start "" cmd /c "timeout /t 1 /nobreak >nul && start http://127.0.0.1:5055"
if exist "%~dp0.venv\Scripts\python.exe" (
    "%~dp0.venv\Scripts\python.exe" "%~dp0scripts\command_center.py"
) else (
    python "%~dp0scripts\command_center.py"
)
