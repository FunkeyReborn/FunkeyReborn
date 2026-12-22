# Troubleshooting

| Problem | What to do |
|---|---|
| "Python was not found" | The `FunkeyReborn/runtime` folder is missing: extract the full release zip again. (From a git clone: install Python 3.) |
| `Main.swf not found` | `FunkeyReborn` must sit **inside** the game folder (next to `Main.swf`). Or set `FK_GAME=<game folder>`. |
| The window opens but the game stays black | Look at `FunkeyReborn\launcher\launcher.log`. Try `Play_FunkeyReborn.bat --renderer canvas`. |
| F8 does nothing | Run `Rebuild_mods.bat` once; check `<game folder>\mods\mods.txt` lists `mods/cheatmenu.swf`. |
| My settings are lost | The launcher must keep its port (8765): browser storage is filed per address. Close other programs using 8765, avoid `--port`. |
| A popup asks for a "unique Funkey name" | That is the local server. Create one, or choose not to; `--no-mp` turns the server off. |
| A mini-game (Lillytadd, Rasteroids) does not open | You need the matching Funkey (Tadd / Rastro). AS3 is still rough; `launcher.log` has the traffic (`?log=info` in the page address). |
| Something is broken after a mod change | `Disable_mods.bat` restores the original game; `Rebuild_mods.bat` after fixing the mod. |
| Windows blocks the files | Right-click the zip > Properties > **Unblock**, then extract again. |

If it still fails, open an issue with `launcher.log` attached.
