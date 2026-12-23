@echo off
title Remote TV
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo Menyiapkan Python untuk pertama kali...
  python -m venv .venv || goto gagal
  ".venv\Scripts\python.exe" -m pip install --disable-pip-version-check -r requirements.txt || goto gagal
)
".venv\Scripts\python.exe" server.py
pause
exit /b

:gagal
echo.
echo Gagal menyiapkan. Pasang Python 3.10 atau lebih baru dari python.org,
echo centang "Add python.exe to PATH", lalu jalankan file ini lagi.
pause
