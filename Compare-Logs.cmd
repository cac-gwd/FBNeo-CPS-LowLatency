@echo off
setlocal
cd /d "%~dp0"
set "PATH=%SystemRoot%\System32;%SystemRoot%"
if not exist 04-Logs mkdir 04-Logs
if not exist "runtime\python.exe" (
  echo First run Setup-Python.cmd - see README-ja.md or README.md.
  pause
  exit /b 1
)
".\runtime\python.exe" -I -B -X utf8 compare.py
pause
