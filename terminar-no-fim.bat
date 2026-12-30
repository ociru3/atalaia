@echo off
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe echo Falta instalar: corra primeiro o instalar.bat. & pause & exit /b 1
.venv\Scripts\python atalaia\autostream.py terminar-no-fim
timeout /t 8 >nul
