@echo off
rem zxlab for Windows - server: starts the page and opens it in the browser.
rem Needs Python 3. The simplest way in is start.cmd.
setlocal
cd /d "%~dp0"
call tools\findpy.cmd
if not defined PY (
  echo Python 3 was not found. Start start.cmd, which offers to install it, or get it
  echo from https://www.python.org/downloads/ or the Microsoft Store and try again.
  pause
  exit /b 1
)
%PY% tools\serve.py --open %*
set "RC=%errorlevel%"
if not "%RC%"=="0" pause
exit /b %RC%
