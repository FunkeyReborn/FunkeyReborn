@echo off
cd /d "%~dp0.."
if exist Main.swf.mods copy /y Main.swf.mods Main.swf >nul
echo Modded Main.swf restored.
pause
