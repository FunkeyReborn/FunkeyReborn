# Install

## What you need
- A working copy of **U.B. Funkeys** (the *game folder* contains `Main.swf`, `data\`, `zones\`...).
- **Windows**, **Python 3** with the `py` launcher (`py --version` must work), **Edge or Chrome**.

## Steps
1. Download the release zip and extract it **into the game folder**:
   ```
   <game folder>\
     Main.swf
     data\  zones\  ...
     FunkeyReborn\          <- new
       core\  mods\  launcher\  server\  Play_FunkeyReborn.bat  Rebuild_mods.bat ...
   ```
2. Run **`FunkeyReborn\Rebuild_mods.bat`**. It saves your original `Main.swf` as `Main.swf.orig` (once), patches `Main.swf` so it loads the mod API, compiles the mods into `<game folder>\mods\` and writes `mods.txt`.
3. Run **`FunkeyReborn\Play_FunkeyReborn.bat`**. A window opens with the game on Ruffle. Press **F8** for the mod menu.

## Use it with OpenFK instead of Ruffle
Steps 1-2 are the same, then start `OpenFK.exe` as usual: the mods live in `Main.swf` and work in both.

## Add mods
- Drop the mod's `.as` file (or its folder) in `FunkeyReborn\mods`, run `Rebuild_mods.bat`.
- Or put the [Mods repository](https://github.com/FunkeyReborn/Mods) as a folder named `Mods` **next to** `FunkeyReborn` (inside the game folder): `Rebuild_mods.bat` picks it up automatically. Another location: `Rebuild_mods.bat --mods C:\path\to\Mods`.
- Disable a mod: put `#` in front of its line in `<game folder>\mods\mods.txt`.

## Uninstall
Run `Disable_mods.bat` (puts the original `Main.swf` back), then delete the `FunkeyReborn` folder.

## Your data
Profiles are the same as OpenFK's (`<game folder>\data\<name>\`); before the first save of a session the previous version is copied to `profile.rdf.bak`.
