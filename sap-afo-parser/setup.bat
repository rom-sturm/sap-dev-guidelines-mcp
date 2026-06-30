@echo off
setlocal

where python >nul 2>&1
if errorlevel 1 (
    echo Error: python not found in PATH.
    exit /b 1
)

echo Setting up SAP AFO Parser...
python -m venv .venv
.venv\Scripts\pip install --upgrade pip --quiet
.venv\Scripts\pip install -r requirements.txt --quiet

echo.
echo Setup complete. Run:
echo   .venv\Scripts\python parse_afo.py ^<folder-with-xlsx-files^>
echo.
echo Run tests:
echo   .venv\Scripts\python -m pytest tests\ -v
endlocal
