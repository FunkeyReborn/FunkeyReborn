# Architecture

```
                        FunkeyReborn (this repo, installed in <game>\FunkeyReborn)
 ┌────────────────────────────────────────────────────────────────────────────────┐
 │ core/        build.py ─ patches Main.swf (from Main.swf.orig), compiles mods    │
 │              modc.py (AS2-subset compiler)  rdf.py  swfkit.py  make_zone.py     │
 │              src/ core.as = ModAPI, ui_*.as = UI, *.txt = game data              │
 │ mods/        essential mods (menu F8, widescreen, language)                      │
 │ launcher/    launcher.py: serves the game to Ruffle, plays the OpenFK host,      │
 │              AS3 bridge (second hidden player), web page                         │
 │ server/      mpserver.py: local multiplayer server (WebSocket from the launcher) │
 │ testbench/   headless Ruffle driver used to test everything                      │
 └────────────────────────────────────────────────────────────────────────────────┘
        ▲ depends on                          ▲ depends on
   SDK  (CLI, docs, studio, hd)           Mods (extra mods, worlds)
```

**Dependency rule: nothing in this repository depends on the SDK or on Mods.** The SDK and Mods find the core through `FK_CORE`, `FK_GAME` (`<game>\FunkeyReborn\core`) or a sibling clone.

## Runtime
1. `build.py` copies `Main.swf` to `Main.swf.orig` once, injects a bootstrap (ModAPI + UI) into a copy and writes `mods\mods.txt`.
2. At start the game loads every SWF listed in `mods.txt`; each mod registers itself with `ModAPI`.
3. The launcher (or OpenFK) is the *host*: it answers the game's `fscommand`s (load/save profiles, updates...).

## Versioning (planned)
- Each repository is tagged on its own (`v0.1.0`...).
- The **mod API** carries its own number (`api`: 1). Mods declare the API they target in `mod.json`; the loader will warn when it does not match.
- Compatibility table (kept here):

| FunkeyReborn | Mod API | SDK | Mods |
|---|---|---|---|
| 0.1 | 1 | 0.1 | 0.1 |

## Not yet there
- The loader still reads `mods.txt`; folder auto-discovery and `mod.json` checks (dependencies, API version) are next.
- Documentation of the API is written by hand in the SDK repo; it should be generated from `core/src/*.as` comments.
