@echo off
rem Shows what the real U.B. Funkeys USB hub says. Close the game first. See docs\HUB.md
cd /d "%~dp0"
if exist "runtime\windows-x64\python\python.exe" ("runtime\windows-x64\python\python.exe" launcher\hub.py) else if exist "runtime\python\python.exe" ("runtime\python\python.exe" launcher\hub.py) else (py launcher\hub.py)
pause
