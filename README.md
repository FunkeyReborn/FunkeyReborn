<p align="center"><img src="docs/banner.png" alt="FunkeyReborn" width="720"></p>

# FunkeyReborn

**A mod framework and a Ruffle launcher for U.B. Funkeys.** Mods run inside the game's own Flash movie; the game itself can run on [Ruffle](https://ruffle.rs), no Flash Player needed.

> Fan project. Not affiliated with, endorsed by, or sponsored by Mattel / Radica. **No game files are included**: you need your own copy of U.B. Funkeys.

> **Status:** working and tested on a real PC, multiplayer included (FunkeyReborn and OpenFK connected to the same server). AS3 mini-games and multiplayer are still young, feedback is welcome. See [Known limits](#known-limits).

## Protocol documentation

The full server protocol of the game is written down in [FunkeyServer: docs/PROTOCOL.md](https://github.com/FunkeyReborn/FunkeyServer/blob/main/docs/PROTOCOL.md), for anybody who wants to write or finish a server.

## Install (3 steps)

1. **Install U.B. Funkeys** the usual way. You should have a folder with `Main.swf` in it (the *game folder*).
2. **Download the release for your system** (`windows`, `macos` or `linux` zip in [Releases](../../releases)) and **extract it into the game folder**. You must end up with `<game folder>/FunkeyReborn/` next to `Main.swf`.
3. **Start it**: `FunkeyReborn.exe` (Windows), `./Play_FunkeyReborn` (Linux) or `FunkeyReborn.app` (macOS). In game, press **F8**.

Python is **included** (`FunkeyReborn/runtime`), nothing to install. The first start prepares the mods (a few seconds) and downloads Ruffle (10 MB). You need Edge, Chrome, Brave or Chromium (any other browser works too, in a normal tab).
macOS: the app is unsigned, run `xattr -dr com.apple.quarantine <game folder>` once in Terminal, then right-click > Open.
Running from a git clone works too (clone into the game folder, system Python 3 is used when `runtime/` is absent).

More: [docs/INSTALL.md](docs/INSTALL.md) (details) · [docs/TROUBLESHOOTING.md](docs/TROUBLESHOOTING.md) · [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)

**In French and Spanish too:** items, story, quests and chat, F8 › Graphics › Language of the game. Add yours: [docs/LANGUAGE.md](docs/LANGUAGE.md). **Funkeystown of 2007** is one more world: [docs/OLD_FUNKEYSTOWN.md](docs/OLD_FUNKEYSTOWN.md). **The 11 cribs of the free demo of 2009** can be visited from the station: [docs/DEMO_CRIBS.md](docs/DEMO_CRIBS.md).

**Got the real USB hub and toys?** They work here too, without the driver of 2007: [docs/HUB.md](docs/HUB.md).

**Funkey Tools:** make your own platform and plane games with the original editors of Ace and Mulch, share and rate them again, and play your own music with iFunk, the figure Mattel never released: [docs/FUNKEY_TOOLS.md](docs/FUNKEY_TOOLS.md).

**Cut content:** Bandit, two trees, Taejo's car and more were left in the files of the game. The list, with proofs, and how to get them back: [docs/CUTTING_ROOM.md](docs/CUTTING_ROOM.md).

## How the pieces fit

```
 U.B. Funkeys (yours)  ──►  FunkeyReborn  ──►  Mods
                             core, launcher       FunkeyReborn-Mods (extras)  ·  your own mods
                                   ▲
                       SDK: tools to make mods and content
```

| Repository | What it is |
|---|---|
| **FunkeyReborn** (this one) | The core: patcher, mod API + UI, compiler, essential mods (F8 menu, widescreen, language), Ruffle launcher, AS3 bridge, local server, test bench |
| [SDK](https://github.com/FunkeyReborn/SDK) | For mod authors: CLI, docs, examples, Studio (worlds, Funkeys, items), HD pipeline |
| [Mods](https://github.com/FunkeyReborn/Mods) | Extra mods and worlds: day/night, weather, seasons, cribs, comfort, HD loader, Funky Park, Ashen Hollow |

## What's in this repository

```
core/       build.py (patches Main.swf, compiles mods)  modc.py  rdf.py  swfkit.py  src/ (ModAPI + UI)
mods/       essential mods: cheatmenu (F8), funkeytools, widescreen, i18n, demo_cribs, worldplayers, chatfix
launcher/   launcher.py (Ruffle host), AS3 bridge, web page
server/     mpserver.py: local "Arkone" server (accounts, friends, chat, games, gifts, players in the worlds)
testbench/  headless test bench (Ruffle + Playwright)
docs/       install guide, troubleshooting, architecture
```

Commands: `Play_FunkeyReborn.bat` (play) · `Rebuild_mods.bat` (patch + compile mods, run it after adding or changing a mod) · `Disable_mods.bat` / `Enable_mods.bat` (vanilla game and back).
Add a mod: put its folder or `.as` file in `FunkeyReborn\mods` (or run `Rebuild_mods.bat --mods <folder>`), rebuild, restart.

Launcher options: `--no-as3` (no AS3 bridge) · `--no-mp` (no local server, 100% offline) · `--no-hub` (ignore the USB hub) · `--mp-debug` (log server traffic) · `--size 1600x900` · `--maximized` · `--browser <path>` · `--port 8780` · `--renderer webgl|canvas|wgpu-webgl`.

## Known limits

- **AS3 support is rough.** Paradox Green games (Lillytadd Tiles, Rasteroids) and user levels run on a hidden second Ruffle player through a LocalConnection bridge. They work but expect glitches. Some games need the right Funkey (Tadd for Lillytadd, Rastro for Rasteroids).
- **Multiplayer:** the game always runs on its own built-in local server and logs you in automatically with your profile name, nothing to type (friends, chat, Angus' Lab). On somebody else's server, a free name is registered for you, so your friends are kept; F8 > Online, the globe button or F9 joins somebody else's server instead (see [docs/MULTIPLAYER.md](docs/MULTIPLAYER.md)). To host a server for friends, use [FunkeyServer](https://github.com/FunkeyReborn/FunkeyServer). All eight multiplayer games can be played by two players on the same server; `FunkeyBot`, the always-online friend, plays Lillytadd Tiles. Players see each other in the worlds. It is still young: tell us what goes wrong.
- Mods are AS2 and live in the main movie, so the overlay is hidden while an AS3 minigame is on top.
- The mod compiler supports a **subset** of ActionScript 2 (no `break`, `continue`, `try`, `switch`, classes). See the SDK docs.
- Launcher messages are partly in French for now.

## Credits

- **OpenFK** by **Lako**, maintained by **GittyMac**: <https://github.com/GittyMac/OpenFK> (MIT). This project started from it.
- **UBFunkeysRDF** by **Daleth**: <https://github.com/WeNeedCoffee/UBFunkeysRDF> (RDF format).
- **Ruffle**: <https://ruffle.rs>. **Terra** (Node server) inspired the local server.
- U.B. Funkeys is a property of Mattel / Radica.

This project was built almost entirely by an AI (Claude, by Anthropic), directed, tested and decided by a human developer. The code is open so anyone can review and improve it.

## License

[MIT](LICENSE). Parts derived from OpenFK keep its copyright notice.
