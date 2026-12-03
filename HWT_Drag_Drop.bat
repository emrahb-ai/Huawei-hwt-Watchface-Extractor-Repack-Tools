@echo off
setlocal
cd /d "%~dp0"
where py >nul 2>&1
if not errorlevel 1 (
    py -3 "%~dp0HWT_ThemeStudio_Converter.py" %*
) else (
    python "%~dp0HWT_ThemeStudio_Converter.py" %*
)
echo.
pause
