@echo off
setlocal
title CosplayDad3D - Custom Thickness Re-Run (MW_38..MW_58)
color 0B

echo ============================================================================
echo   CosplayDad3D Custom Wall-Thickness Re-Run (9 Selected Models)
echo ============================================================================
echo   - MW_38: 3.5 mm     - MW_40: 4.0 mm     - MW_43: 4.0 mm
echo   - MW_49: 3.5 mm     - MW_51: 3.5 mm     - MW_55: 3.0 mm
echo   - MW_56: 3.5 mm     - MW_57: 3.5 mm     - MW_58: 3.5 mm (Top Z Fixed!)
echo   --------------------------------------------------------------------------
echo   - Approved MW_XXA folders & all starting *_v1.stl files locked untouched!
echo   - Zero Gemini Credits Used (100%% Local Headless Blender 5.2)
echo ============================================================================
echo.

cd /d "%~dp0"
python "%~dp0scripts\rerun_custom_bracers.py"

echo.
echo ============================================================================
echo   Finished! Opening the 9-Model Verification Contact Sheet...
echo ============================================================================
if exist "G:\My Drive\!cosplaydad3d\04_MakerWorld_Models\_Custom_Rerun_9_Bracers_Verify_Sheet.jpg" (
    start "" "G:\My Drive\!cosplaydad3d\04_MakerWorld_Models\_Custom_Rerun_9_Bracers_Verify_Sheet.jpg"
)
pause
