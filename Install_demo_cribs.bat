@echo off
rem The cribs of the free demo of 2009: docs\DEMO_CRIBS.md. Drop the Setup.exe of the demo on this file
set DEMO=%~1
cd /d "%~dp0"
if "%DEMO%"=="" echo Drop the Setup.exe of the demo on this file.
if "%DEMO%"=="" pause
if "%DEMO%"=="" exit /b
set PY=py
if exist "runtime\windows-x64\python\python.exe" set PY="runtime\windows-x64\python\python.exe"
if exist "runtime\python\python.exe" set PY="runtime\python\python.exe"
%PY% core\demo_cribs.py ".." "%DEMO%"
pause
