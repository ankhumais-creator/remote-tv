@echo off
title Remote TV
cd /d "%~dp0"
rem Bahasa teks: culture id-* atau region Indonesia (GeoId 111), selain itu Inggris.
set "BHS=en"
reg query "HKCU\Control Panel\International" /v LocaleName 2>nul | findstr /i /c:" id-" >nul && set "BHS=id"
reg query "HKCU\Control Panel\International\Geo" /v Nation 2>nul | findstr /r /c:" 111$" >nul && set "BHS=id"
if not exist ".venv\Scripts\python.exe" (
  if "%BHS%"=="id" (echo Nyiapin Python dulu, sekali ini aja...) else (echo Setting up Python. Only needed once...)
  python -m venv .venv || goto gagal
  ".venv\Scripts\python.exe" -m pip install --disable-pip-version-check -r requirements.txt || goto gagal
)
".venv\Scripts\python.exe" server.py
pause
exit /b

:gagal
echo.
if "%BHS%"=="en" goto gagal_en
echo Gagal nyiapin. Pasang Python 3.10 atau lebih baru dari python.org,
echo centang "Add python.exe to PATH", lalu jalankan file ini lagi.
pause
exit /b

:gagal_en
echo Setup failed. Install Python 3.10 or newer from python.org,
echo check "Add python.exe to PATH", then run this file again.
pause
