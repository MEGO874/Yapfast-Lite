@echo off
setlocal
if not exist "%~dp0YapfastLite.exe" exit /b 1
start "" "%~dp0YapfastLite.exe" --preview --data-dir "%LOCALAPPDATA%\YapfastLiteDemo"
