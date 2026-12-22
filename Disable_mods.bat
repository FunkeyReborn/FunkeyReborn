@echo off
rem Puts the original Main.swf back (your modded one is kept as Main.swf.mods). Undo: Enable_mods.bat
cd /d "%~dp0.."
if not exist Main.swf.mods copy /y Main.swf Main.swf.mods >nul
copy /y Main.swf.orig Main.swf >nul
echo Vanilla game restored. Run Enable_mods.bat to get the mods back.
pause
