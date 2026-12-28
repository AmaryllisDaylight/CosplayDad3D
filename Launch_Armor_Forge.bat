@echo off
if "%FORGE_PORT%"=="" set FORGE_PORT=5056
title @CosplayDad3D Forge — RTX 3090 CAD Engine (:%FORGE_PORT%)
echo ====================================================================
echo   @CosplayDad3D Forge — Local RTX 3090 CAD Engine
echo   Live PWA: https://cosplaydad3d.web.app/forge.html
echo   Local API: http://127.0.0.1:%FORGE_PORT%/api/health
echo ====================================================================
echo.
echo [1] Start Local Desktop Forge Engine (default — works in desktop browser)
echo [2] Start Forge Engine + HTTPS Cloudflare Quick-Tunnel (for mobile phone!)
echo.
choice /c 12 /t 5 /d 1 /m "Select mode"
set MODE=%errorlevel%

cd /d "%~dp0"

if "%MODE%"=="2" (
    if exist "C:\Program Files (x86)\cloudflared\cloudflared.exe" (
        echo.
        echo Starting Cloudflare HTTPS quick-tunnel in second window...
        echo Copy the https://*.trycloudflare.com URL into Forge Settings gear icon!
        start "Forge HTTPS Tunnel" "C:\Program Files (x86)\cloudflared\cloudflared.exe" tunnel --url http://127.0.0.1:%FORGE_PORT%
    ) else (
        echo [WARN] cloudflared.exe not found; continuing local-only.
    )
)

echo.
echo Starting FastAPI Forge Server on http://127.0.0.1:%FORGE_PORT% ...
".venv\Scripts\python.exe" -m uvicorn forge_studio.server:app --host 127.0.0.1 --port %FORGE_PORT%
pause
