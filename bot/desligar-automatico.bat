@echo off
rem Desliga o modo automatico.
schtasks /delete /tn "Maquina de videos Mormaii" /f
echo Modo automatico DESLIGADO.
pause
