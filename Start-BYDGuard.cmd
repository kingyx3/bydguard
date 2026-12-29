@echo off
setlocal
where py >nul 2>&1
if not errorlevel 1 (
    py -3 "%~dp0installer\quickstart.py"
) else (
    where python >nul 2>&1
    if errorlevel 1 (
        echo Python 3.10 or newer is required. See HOW-TO.md.
    ) else (
        python "%~dp0installer\quickstart.py"
    )
)
pause
