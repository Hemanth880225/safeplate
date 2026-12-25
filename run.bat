@echo off
rem Double-click to set up and start SafePlate. Use "run.bat nobrowser" to skip the browser.
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
    echo Creating the Python environment...
    python -m venv .venv || goto :failed
)

echo Checking packages...
".venv\Scripts\python.exe" -m pip install -q --disable-pip-version-check -r backend\requirements.txt || goto :failed

where npm >nul 2>nul
if errorlevel 1 (
    echo Node.js is not installed, so the web pages are not built. The API still works.
) else (
    echo Building the web pages...
    pushd frontend
    if not exist node_modules call npm ci || goto :failed
    call npm run build || goto :failed
    popd
)

cd backend
echo Loading the food data...
"..\.venv\Scripts\python.exe" -m app.seed || goto :failed

if /i not "%~1"=="nobrowser" (
    start "" /min powershell -NoProfile -Command "Start-Sleep 4; Start-Process 'http://127.0.0.1:8000/'"
)

echo.
echo App: http://127.0.0.1:8000/   API docs: /docs    Press Ctrl+C to stop.
echo.
"..\.venv\Scripts\python.exe" -m uvicorn app.main:app --port 8000 || goto :failed
goto :eof

:failed
echo.
echo Something went wrong. Copy the message above.
pause
