@echo off
setlocal
pushd "%~dp0"
if not exist "roms" mkdir "roms"
if not exist "config\games" mkdir "config\games"
set "FBNEO_D3D11_SAME_RUN_PRESENT=1"
set "FBNEO_D3D11_CPS1_SAME_RUN_PRESENT=1"
set "FBNEO_D3D11_CPS3_SAME_RUN_PRESENT=1"
set "FBNEO_D3D11_ALLOW_TEARING=0"
set "FBNEO_LATENCY_CSV="
"%~dp0fbneo64.exe" %*
set "result=%errorlevel%"
popd
exit /b %result%
