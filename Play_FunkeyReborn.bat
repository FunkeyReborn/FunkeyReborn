@echo off
rem Starts U.B. Funkeys on Ruffle with all mods (press F8 in game).
cd /d "%~dp0launcher"
title U.B. Funkeys - FunkeyReborn
py launcher.py %*
if errorlevel 1 (echo. & echo Something went wrong - see launcher\launcher.log & pause)
