@echo off
chcp 65001 >nul
title YT Descargador
cd /d "%~dp0"

where python >nul 2>nul
if errorlevel 1 (
    echo.
    echo  [!] No se encontro Python.
    echo      Instalalo desde https://www.python.org/downloads/
    echo      y marca la casilla "Add python.exe to PATH".
    echo.
    pause
    exit /b 1
)

if not exist ".venv\Scripts\python.exe" (
    echo.
    echo  Primera vez: instalando YT Descargador, espera un momento...
    echo.
    python -m venv .venv
    ".venv\Scripts\python.exe" -m pip install -q --upgrade pip
    ".venv\Scripts\python.exe" -m pip install -q -r requirements.txt
)

rem Mantiene yt-dlp al dia (YouTube cambia seguido)
".venv\Scripts\python.exe" -m pip install -q -U "yt-dlp[default,deno]"

".venv\Scripts\python.exe" app.py
pause
