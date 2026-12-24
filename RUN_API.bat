@echo off
cd /d "%~dp0"
call ".venv\Scripts\activate.bat"
uvicorn waterjustice.api:app --reload
pause
