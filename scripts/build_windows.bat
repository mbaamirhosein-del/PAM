@echo off
setlocal
cd /d %~dp0\..
echo Creating virtual environment...
python -m venv .venv
call .venv\Scripts\activate.bat
echo Installing requirements...
pip install --upgrade pip
pip install -r requirements.txt
pip install pyinstaller
echo Building FlocAnalyzer.exe ...
pyinstaller --onefile --name FlocAnalyzer ^
  --add-data "app\templates;app\templates" ^
  --add-data "app\static;app\static" ^
  --hidden-import "scipy.signal" ^
  --hidden-import "matplotlib.backends.backend_agg" ^
  run_local.py
echo Done. EXE at .\dist\FlocAnalyzer.exe
endlocal
