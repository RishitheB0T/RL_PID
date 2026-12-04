@echo off
rem start_demo.bat : one double-click for the viva demo.
rem Starts the board bridge (it also serves the browser showcase) in its own window,
rem then opens the browser showcase and the live board page.
rem Plug the board into its ST-LINK USB port and close STM32CubeIDE first.
cd /d "%~dp0"

set "PY="
for %%V in ("%~dp0rlpid-env" "%~dp0..\rlpid-env" "%USERPROFILE%\OneDrive\Desktop\rlpid\rlpid-env" "%USERPROFILE%\Desktop\rlpid\rlpid-env") do (
    if not defined PY if exist "%%~V\Scripts\python.exe" set "PY=%%~V\Scripts\python.exe"
)
if not defined PY set "PY=python"
echo Using %PY%

start "RL-PID bridge (close this window to stop)" "%PY%" stm32\multi\bridge\bridge.py %*

echo Waiting for the board ...
timeout /t 8 /nobreak >nul
start "" http://localhost:8000/
start "" http://localhost:8000/live/
echo.
echo Two browser tabs opened: the showcase and the live board page.
echo If the live page says "board disconnected", look at the bridge window (see showcase\DEMO_SCRIPT.md, section 5).
timeout /t 5 >nul
