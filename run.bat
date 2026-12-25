@echo off
rem Double-click to set up and start SafePlate. Use "run.bat nobrowser" to skip the browser.
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
    echo Creating the Python environment...
    python -m venv .venv || goto :failed
)

echo Checking packages...
".venv\Scripts\python.exe" -m pip install -q --disable-pip-version-check -r backend\requirements.txt || goto :failed

cd backend
echo Loading the food data...
"..\.venv\Scripts\python.exe" -m app.seed || goto :failed

if /i not "%~1"=="nobrowser" (
    start "" /min powershell -NoProfile -Command "Start-Sleep 4; Start-Process 'http://127.0.0.1:8000/docs'"
)

echo.
echo Server: http://127.0.0.1:8000/docs     Press Ctrl+C to stop.
echo.
"..\.venv\Scripts\python.exe" -m uvicorn app.main:app --port 8000 || goto :failed
goto :eof

:failed
echo.
echo Something went wrong. Copy the message above.
pause
