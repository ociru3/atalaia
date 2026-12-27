@echo off
cd /d "%~dp0"
where py >nul 2>nul && (set PY=py -3) || (set PY=python)
%PY% -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
echo.
echo Agora inicie sessao no aoe2recs.com na janela do Chrome que vai abrir.
.venv\Scripts\python atalaia\autostream.py entrar
pause
