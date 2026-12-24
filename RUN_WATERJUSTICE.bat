@echo off
setlocal
cd /d "%~dp0"
echo ==========================================
echo WATERJUSTICE - SETUP AND LAUNCH
echo ==========================================
where py >nul 2>nul
if errorlevel 1 (
  echo Python launcher not found. Install Python 3.11 64-bit.
  pause
  exit /b 1
)
if not exist ".venv\Scripts\python.exe" py -3.11 -m venv .venv
call ".venv\Scripts\activate.bat"
python -m pip install --upgrade pip
pip install -r requirements.txt
if errorlevel 1 (echo Dependency installation failed.& pause & exit /b 1)
if not exist "data\raw\stations.csv" (
  echo Downloading CWC-derived public data. This may take several minutes.
  python scripts\download_data.py
  if errorlevel 1 echo WARNING: CWC download failed. You can still inspect the named Tamil Nadu scheme registry and use the rest of the app.
)
streamlit run app\dashboard.py
pause
