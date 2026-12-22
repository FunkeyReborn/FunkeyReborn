@echo off
rem Patches Main.swf (once, from Main.swf.orig) and recompiles every mod in FunkeyReborn\mods.
rem Extra mods: a folder named Mods next to FunkeyReborn (the Mods repository) is picked up automatically,
rem or pass one:  Rebuild_mods.bat --mods C:\path\to\Mods
cd /d "%~dp0"
if exist "%~dp0..\Mods" (
  py core\build.py --mods "%~dp0..\Mods" %*
) else (
  py core\build.py %*
)
if errorlevel 1 (pause & exit /b 1)
rem optional: world cards for the F8 menu (needs Pillow: py -m pip install pillow)
py core\make_world_art.py "%~dp0.." 2>nul
pause
