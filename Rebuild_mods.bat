@echo off
rem Patches Main.swf (once, from Main.swf.orig) and recompiles every mod in FunkeyReborn\mods.
rem Extra mods: a folder named Mods next to FunkeyReborn (the Mods repository) is picked up automatically,
rem or pass one:  Rebuild_mods.bat --mods C:\path\to\Mods
cd /d "%~dp0"
set PY=py
if exist "%~dp0runtime\python\python.exe" set PY="%~dp0runtime\python\python.exe"
if exist "%~dp0..\Mods" (
  %PY% core\build.py --mods "%~dp0..\Mods" %*
) else (
  %PY% core\build.py %*
)
if errorlevel 1 (pause & exit /b 1)
rem optional: world cards for the F8 menu (needs Pillow: py -m pip install pillow)
%PY% core\make_world_art.py "%~dp0.." 2>nul
pause
