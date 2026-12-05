@echo off
cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" (
  ".venv\Scripts\python.exe" iniciar.py
  goto fim
)
py -3 --version >nul 2>&1
if not errorlevel 1 (
  py -3 iniciar.py
  goto fim
)
python --version >nul 2>&1
if not errorlevel 1 (
  python iniciar.py
  goto fim
)
echo Python nao encontrado. Abrindo demonstracao independente.
start "" "%~dp0Vigia-da-Mare-Demonstracao.html"
:fim
pause
