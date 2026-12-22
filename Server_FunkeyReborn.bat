@echo off
rem Dedicated server: no game window, players join with your address. Settings: data\mp\server.json
rem Examples:  Server_FunkeyReborn.bat --name "My world" --password secret --max-players 6 --mp-port 7777
cd /d "%~dp0launcher"
title FunkeyReborn server
set PYTHONNOUSERSITE=1
if exist "%~dp0runtime\python\python.exe" (
  "%~dp0runtime\python\python.exe" launcher.py --server %*
) else (
  py launcher.py --server %*
)
pause
