@echo off
setlocal
cd /d "%~dp0"
where uv >nul 2>nul
if errorlevel 1 goto python
uv run --locked --no-dev --python 3.15.2 python tools\install_hospital.py gui
goto done
:python
where py >nul 2>nul
if errorlevel 1 goto missing
py -3.15 -c "from cryptography.hazmat.primitives.ciphers.aead import AESGCM" >nul 2>nul
if errorlevel 1 goto missingcrypto
py -3.15 tools\install_hospital.py gui
goto done
:missingcrypto
echo Install uv, or install the cryptography package for Python 3.15, then reopen the installer.
pause
exit /b 1
:missing
echo Install uv or Python 3.15 with the Python launcher, then open this file again.
pause
exit /b 1
:done
if not errorlevel 1 exit /b 0
pause
exit /b 1
