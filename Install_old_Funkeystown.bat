@echo off
rem Funkeystown as it was in 2007, one more world: docs\OLD_FUNKEYSTOWN.md. To undo: the same command with "remove"
cd /d "%~dp0"
set PY=py
if exist "runtime\windows-x64\python\python.exe" set PY="runtime\windows-x64\python\python.exe"
if exist "runtime\python\python.exe" set PY="runtime\python\python.exe"
%PY% core\old_city.py ".." install
pause
