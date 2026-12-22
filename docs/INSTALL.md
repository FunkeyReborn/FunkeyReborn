# Install

## What you need
- A working copy of **U.B. Funkeys** (the *game folder* contains `Main.swf`, `data/`, `zones/`...).
- **Windows 10+, Linux x64 or macOS 10.13+**, and **Edge, Chrome, Brave or Chromium** (another browser works in a normal tab, without the app-style window).
- Nothing else: the release zips embed Python 3.12 (`FunkeyReborn/runtime`, from python-build-standalone).

## Steps
1. Download the release zip (all systems in one) and extract it **into the game folder**:
   ```
   <game folder>/
     Main.swf
     data/  zones/  ...
     FunkeyReborn.exe  Play_FunkeyReborn  FunkeyReborn.app     <- the starters (Windows / Linux / macOS)
     FunkeyReborn/          <- new
       core/  mods/  launcher/  server/  runtime/<platform>/python
   ```
2. Start it. The first time it saves your original `Main.swf` as `Main.swf.orig`, patches `Main.swf` so it loads the mod API, compiles the mods into `<game folder>/mods/` and writes `mods.txt`; then a window opens with the game on Ruffle. Press **F8** for the mod menu.
3. After changing a mod, recompile with `FunkeyReborn.exe --rebuild` (`./Play_FunkeyReborn --rebuild`) or `Rebuild_mods.bat`.

Starter options (all platforms): `--no-as3 --no-mp --size WxH --maximized --browser PATH --port N --renderer R`.

### macOS
The app is not signed. Once, in Terminal: `xattr -dr com.apple.quarantine "<game folder>"`, then right-click `FunkeyReborn.app` > Open.
### Linux
`chmod +x Play_FunkeyReborn FunkeyReborn/runtime/linux-x64/python/bin/*` if your unzip dropped the permissions.
### From a git clone (no runtime)
Clone into the game folder; the starter falls back to the `python3` / `py` found on the PATH. The `.bat` files also work.

## OpenFK
FunkeyReborn does not ship or need OpenFK or the FunkeySelector GUI any more. Mods are plain patches of `Main.swf`, so they still load in OpenFK if you use it yourself.

## Add mods
- Drop the mod's `.as` file (or its folder) in `FunkeyReborn\mods`, run `Rebuild_mods.bat`.
- Or put the [Mods repository](https://github.com/FunkeyReborn/Mods) as a folder named `Mods` **next to** `FunkeyReborn` (inside the game folder): `Rebuild_mods.bat` picks it up automatically. Another location: `Rebuild_mods.bat --mods C:\path\to\Mods`.
- Disable a mod: put `#` in front of its line in `<game folder>\mods\mods.txt`.

## Uninstall
Run `Disable_mods.bat` (puts the original `Main.swf` back), then delete the `FunkeyReborn` folder.

## Your data
Profiles keep the original layout (`<game folder>\data\<name>\`); before the first save of a session the previous version is copied to `profile.rdf.bak`.
