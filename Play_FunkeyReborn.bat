@echo off
rem Starts U.B. Funkeys on Ruffle with all mods (press F8 in game). Same as FunkeyReborn.exe.
cd /d "%~dp0launcher"
title U.B. Funkeys - FunkeyReborn
set PYTHONNOUSERSITE=1
if exist "%~dp0runtime\python\python.exe" (
  "%~dp0runtime\python\python.exe" launcher.py %*
) else (
  py launcher.py %*
)
if errorlevel 1 (echo. & echo Something went wrong - see launcher\launcher.log & pause)
