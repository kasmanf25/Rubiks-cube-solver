@echo off
setlocal
cd /d "%~dp0"
py -3 --version >nul 2>&1
if errorlevel 1 (
  echo Install Python 3.11 or newer from python.org with the Python launcher enabled.
  pause
  exit /b 1
)
if not exist .build-venv\Scripts\python.exe py -3 -m venv .build-venv
if errorlevel 1 goto :fail
.build-venv\Scripts\python.exe -m pip install --upgrade pip
if errorlevel 1 goto :fail
.build-venv\Scripts\python.exe -m pip install -r requirements.txt pyinstaller==6.17.0
if errorlevel 1 goto :fail
.build-venv\Scripts\python.exe -m PyInstaller --noconfirm --clean --onefile --windowed --name RubiksCubeSolver --collect-all rubik --add-data "solver_data.bin;." --add-data "solver2_data.bin;." app.py
if errorlevel 1 goto :fail
echo Built successfully: %CD%\dist\RubiksCubeSolver.exe
pause
exit /b 0
:fail
echo Build failed. Read the error above.
pause
exit /b 1
