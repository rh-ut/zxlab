@echo off
rem zxlab for Windows - the one file to start: double-click it.
rem It looks for Python 3 (and offers to install it), fetches the emulator and the
rem assembler the first time, builds the tapes, then starts the server and opens the page.
setlocal
cd /d "%~dp0"
title zxlab
call tools\findpy.cmd
if not defined PY call :install_python
if not defined PY (
  echo.
  echo zxlab needs Python 3, and it could not be found or installed.
  echo Please install it from https://www.python.org/downloads/ or from the
  echo Microsoft Store, then start this file again.
  pause
  exit /b 1
)
set "READY=1"
if not exist web\jsspeccy\jsspeccy.js set "READY="
if not exist tools\bin\sjasmplus.exe set "READY="
if not exist web\tapes\index.json set "READY="
if defined READY goto build
echo First start: fetching the emulator and the assembler. This takes a moment
echo and needs the internet.
%PY% tools\setup.py
if errorlevel 1 (
  echo.
  echo The setup did not finish. The lines above say why.
  pause
  exit /b 1
)
goto serve
:build
rem The sources may be newer than the tapes (after an update): build before the page opens.
rem A program that does not build must not keep the page from starting.
%PY% tools\build.py
if errorlevel 1 (
  echo.
  echo Not every program could be built. The lines above say why.
  echo The page starts anyway.
)
:serve
echo.
echo zxlab is running. Leave this window open while you use the page,
echo and close it when you are done.
echo.
%PY% tools\serve.py --open
set "RC=%errorlevel%"
if not "%RC%"=="0" pause
exit /b %RC%

:install_python
echo zxlab needs Python 3, which is not installed on this computer.
where winget >nul 2>nul || exit /b 1
choice /c YN /m "Install Python 3 now (from python.org, through winget)"
if errorlevel 2 exit /b 1
winget install --exact --id Python.Python.3.13 --scope user
if errorlevel 1 exit /b 1
rem This window does not know the new program yet: look where the installer puts it
call tools\findpy.cmd
if not defined PY if exist "%LOCALAPPDATA%\Programs\Python\Python313\python.exe" set "PY="%LOCALAPPDATA%\Programs\Python\Python313\python.exe""
exit /b 0
