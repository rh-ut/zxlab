@echo off
rem zxlab for Windows - server: starts the page and opens it in the browser.
rem Needs Python 3 (python.org or the Microsoft Store).
setlocal
cd /d "%~dp0"
set "PY="
where py >nul 2>nul && set "PY=py -3"
if not defined PY where python >nul 2>nul && set "PY=python"
if not defined PY (
  echo Python 3 was not found. Install it from https://www.python.org/downloads/
  echo or from the Microsoft Store, then start this file again.
  exit /b 1
)
%PY% tools\serve.py --open %*
set "RC=%errorlevel%"
if not "%RC%"=="0" pause
exit /b %RC%
