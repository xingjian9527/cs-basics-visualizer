@echo off
chcp 65001 >nul
setlocal

set "PY=python"
if exist "%~dp0.venv\Scripts\python.exe" set "PY=%~dp0.venv\Scripts\python.exe"

"%PY%" -c "import tkinter" >nul 2>&1
if errorlevel 1 (
    echo.
    echo   没找到可用的 Python 3.10+（需要自带 tkinter）。
    echo   装一个：https://www.python.org/downloads/
    echo   安装时记得勾上 "Add python.exe to PATH"。
    echo.
    pause
    exit /b 1
)

"%PY%" "%~dp0src\main.py"
if errorlevel 1 pause
