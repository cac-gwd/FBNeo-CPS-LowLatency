@echo off
setlocal
cd /d "%~dp0"
set "PATH=%SystemRoot%\System32;%SystemRoot%"
if not exist 04-Logs mkdir 04-Logs
".\runtime\python.exe" -I -B -X utf8 compare.py
pause
