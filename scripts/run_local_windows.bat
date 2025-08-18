@echo off
setlocal
cd /d %~dp0\..
if not exist data mkdir data
if not exist data\uploads mkdir data\uploads
if not exist data\outputs mkdir data\outputs
echo Creating Python virtual environment and starting the website...
python -m venv .venv
call .venv\Scripts\activate.bat
pip install --upgrade pip
pip install -r requirements.txt
set APP_PASSWORD=changeme
set SECRET_KEY=replace-this-secret
python run_local.py
endlocal
