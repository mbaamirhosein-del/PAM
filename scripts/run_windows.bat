@echo off
setlocal
cd /d %~dp0\..
if not exist dist\FlocAnalyzer.exe (
  echo Missing dist\FlocAnalyzer.exe. Run scripts\build_windows.bat first.
  pause
  exit /b 1
)
if not exist data mkdir data
if not exist data\uploads mkdir data\uploads
if not exist data\outputs mkdir data\outputs
echo Launching FlocAnalyzer...
start "FlocAnalyzer" .\dist\FlocAnalyzer.exe
endlocal
