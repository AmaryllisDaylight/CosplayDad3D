@echo off
setlocal
title CosplayDad3D - 2.5mm Non-Destructive Bracer Slimmer & Strap-Slot Builder
color 0B

echo ============================================================================
echo   CosplayDad3D Forearm Bracer Slimmer (2.5mm) + 1-Inch Strap Slots Builder
echo ============================================================================
echo   - Zero Gemini Credits Used (100%% Local Headless Blender 5.2)
echo   - Locked Approved Bracers Skipped Automatically: MW_37 and MW_39
echo   - Pauldrons Skipped Automatically: MW_47 and MW_53
echo   - Non-Destructive Lock: Every starting *_v1.stl is locked Read-Only
echo     during processing and SHA-256 verified byte-for-byte afterward!
echo ============================================================================
echo.

cd /d "%~dp0"
python "%~dp0scripts\batch_slim_all_bracers.py" --wall-mm 2.5

echo.
echo ============================================================================
echo   Finished! Opening the 20-Bracer 2.5mm Verification Contact Sheet...
echo ============================================================================
if exist "G:\My Drive\!cosplaydad3d\04_MakerWorld_Models\_All_20_Bracers_Slim2p5mm_StrapSlots_Verify_Sheet.jpg" (
    start "" "G:\My Drive\!cosplaydad3d\04_MakerWorld_Models\_All_20_Bracers_Slim2p5mm_StrapSlots_Verify_Sheet.jpg"
)
pause
