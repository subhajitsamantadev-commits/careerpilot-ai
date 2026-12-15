@echo off
cd /d "%~dp0backend"
call venv\Scripts\activate.bat
echo.
echo CareerPilot AI is starting. Open http://127.0.0.1:8000/app/
echo Press Ctrl+C to stop the server.
echo.
start "" cmd /c "timeout /t 6 >nul & start http://127.0.0.1:8000/app/"
uvicorn app.main:app --reload
pause