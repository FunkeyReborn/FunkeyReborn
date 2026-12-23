@echo off
rem Bandit and the things left in the files of the game: docs\CUTTING_ROOM.md. To undo: the same command with "remove cutting_room"
cd /d "%~dp0"
set PY=py
if exist "runtime\windows-x64\python\python.exe" set PY="runtime\windows-x64\python\python.exe"
if exist "runtime\python\python.exe" set PY="runtime\python\python.exe"
%PY% core\content.py ".." install packs\cutting_room
pause
