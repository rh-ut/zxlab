@echo off
rem zxlab for Windows - finds Python 3 for the other .cmd files: sets PY, or leaves it empty.
rem Each candidate is started once: the "python" that Windows ships is only a pointer to
rem the Microsoft Store and does not run anything.
set "PY="
py -3 -c "import sys; sys.exit(sys.version_info < (3, 8))" >nul 2>nul && set "PY=py -3"
if not defined PY python -c "import sys; sys.exit(sys.version_info < (3, 8))" >nul 2>nul && set "PY=python"
if not defined PY python3 -c "import sys; sys.exit(sys.version_info < (3, 8))" >nul 2>nul && set "PY=python3"
if defined PY exit /b 0
exit /b 1
