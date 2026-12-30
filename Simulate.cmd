@echo off
setlocal
cd /d "%~dp0"
set "PATH=%SystemRoot%\System32;%SystemRoot%"
set "RB_ROM_DIR=%~dp0roms"

set "RB_P1_PROFILE="
set "RB_LAB="
set "CPS3_STATE=fast"
set "RB_VOLUME="
set "FBNEO_CPS2_TEST_PLAN="
set "FBNEO_CPS2_QUIET="
set "FBNEO_TEST_AUDIO_CHECK="
set "RB_CHECK_LAUNCH="
set "RB_MEASURE_STATE="
set "RA_DISPLAY_TRACE="
set "RA_HIDE_BOT="
set "RB_GAME="
if not exist "runtime\python.exe" (
  echo First run Setup-Python.cmd - see README-ja.md or README.md.
  pause
  exit /b 1
)
".\runtime\python.exe" -I -B -X utf8 lobby.py --local
if errorlevel 1 (
  echo Launch failed. See README.md / README-ja.md and check the Microsoft VC++ x64 runtime.
  pause
  exit /b 1
)
