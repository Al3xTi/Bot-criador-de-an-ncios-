@echo off
rem Liga o modo automatico: roda a cada hora enquanto o computador estiver ligado.
set DIR=%~dp0
schtasks /create /tn "Maquina de videos Mormaii" /tr "\"%DIR%rodar-automatico.bat\"" /sc hourly /mo 1 /f
if %errorlevel%==0 (echo. & echo Modo automatico LIGADO. O bot roda a cada hora. & echo Videos prontos: pasta saida\AAAA-MM-DD) else (echo Nao foi possivel criar a tarefa.)
pause
