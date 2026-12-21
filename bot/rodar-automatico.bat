@echo off
rem Roda o bot no modo automatico (usado pelo Agendador de Tarefas).
cd /d "%~dp0"
if not exist saida mkdir saida
set PY=python
if exist ".venv\Scripts\python.exe" set PY=".venv\Scripts\python.exe"
%PY% bot.py automatico %* >> "saida\automatico-console.log" 2>&1
