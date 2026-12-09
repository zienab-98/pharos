@echo off
cd /d "%~dp0"
set PY=python
where py >nul 2>&1 && set PY=py -3
%PY% --version
if errorlevel 1 (
  echo Python was not found. Install it from python.org/downloads and tick "Add python.exe to PATH".
  pause
  exit /b
)
%PY% -m pip install -r requirements.txt
%PY% -m streamlit run app.py
pause
