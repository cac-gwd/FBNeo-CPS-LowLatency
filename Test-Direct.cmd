@echo off
setlocal
cd /d "%~dp0"
if exist "runtime\python.exe" (
  set "PATH=%SystemRoot%\System32;%SystemRoot%"
  "runtime\python.exe" -I -B -X utf8 loopback_check.py
) else (
  if not defined RB_ROM_DIR for /d %%D in ("..\cps2-*") do if exist "%%~fD\dist\HSF2-baseline\roms\hsf2j.zip" set "RB_ROM_DIR=%%~fD\dist\HSF2-baseline\roms"
  python -B -X utf8 loopback_check.py
)
set "rc=%errorlevel%"
if /I not "%~1"=="--batch" pause
exit /b %rc%
