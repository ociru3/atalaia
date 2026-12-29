@echo off
cd /d "%~dp0"
if not exist registos\frases.csv echo Ainda nao ha contas: aparecem com o primeiro jogo da live. & pause & exit /b 1
start "" registos\frases.csv
