@echo off
setlocal
cd /d "%~dp0"
where uv >nul 2>nul
if errorlevel 1 goto python
uv run --no-project --python 3.15.2 python tools\install_hospital.py gui
goto done
:python
where py >nul 2>nul
if errorlevel 1 goto missing
py -3.15 tools\install_hospital.py gui
goto done
:missing
echo Install uv or Python 3.15 with the Python launcher, then open this file again.
pause
exit /b 1
:done
if not errorlevel 1 exit /b 0
pause
exit /b 1
