@echo off
title CosplayDad3D - Octagonal 4-in-1 Chainmail Studio
cd /d "%~dp0"
set "REPO_ROOT=%~dp0..\.."

if not exist "%REPO_ROOT%\.venv\Scripts\python.exe" (
    echo ========================================================
    echo   CosplayDad3D - Dwarven Octagonal 4-in-1 Maille Studio
    echo ========================================================
    echo [First-Time Setup] Creating shared Python virtual environment ^(.venv^)...
    python -m venv --system-site-packages "%REPO_ROOT%\.venv"
    "%REPO_ROOT%\.venv\Scripts\python.exe" -m pip install -r "%~dp0requirements.txt"
)

start "" "%REPO_ROOT%\.venv\Scripts\pythonw.exe" "%~dp0chainmail_gen.py" --gui
