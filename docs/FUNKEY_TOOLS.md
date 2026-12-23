# Funkey Tools

In 2009 Mattel announced a "Game Factory Tool": players make their own Funkeys games, put them online and vote for the best ones. Two figures came out, Ace and Mulch. A third one, iFunk, for music, was shown as a prototype and never released, and the web service behind the shared games closed in January 2011.

FunkeyReborn brings the three back. Everything is in the mod menu: **F8 › Funkey Tools** (no need to own Ace, Mulch or the Paradox Green zone).

## Make a game

| | |
|---|---|
| **Organic Creations** (Mulch) | platform games |
| **Operation: Fightplan!** (Ace) | plane games |

*Forge new game* opens the original editor: Map, Goal, Build (drag things onto the map), Test, Save. *My workshop* keeps the games: play, edit, delete, share. *Play games* shows the shared games: top, latest, random, search. After a game, give it 1 to 5 stars.

- On the local server, the shared games are those of the profiles of this computer. On a FunkeyServer, everybody sees them.
- 10 games per player in each maker. The author gets 10 coins for each new player of his games (the big star in the workshop). The original amount is not known.
- The games are in `data\<player>\RECYCLE` and `BOMBER`. The file remembers the number of each game on each server, so changing server never mixes or deletes them.

## iFunk

- **Your music in the game**: add MP3 files, choose a playlist for all Funkeys or one for a Funkey. It replaces the music of the worlds, the crib and the shops; mini-games keep theirs.
- **Music for your games**: in *My workshop*, the "Music" button on the picture of a game. The songs of the game (its `Music` folder) are heard by everybody. Your own MP3 files stay on your computer (`data\ifunk`): the other players hear the usual music.

The iFunk *character* is not in the game: no file of it is known, and the project does not make up drawings. An artist can add one with the Studio of the SDK.

## How it works

| Part | Where |
|---|---|
| shared games: requests `add_level`, `save_level`, `del_level`, `get_level`, `get_level_info`, `end_level`, `get_coins`, `get_sh_levels`, `get_top`, `search` | `server/levels.py` |
| the same through the network (`"levels": true` in the FKR1 handshake) | `server/mpnet.py` |
| files of the player, pictures, numbers per server | `launcher/launcher.py` |
| songs and playlists | `launcher/ifunk.py`, `launcher/web/ifunk.html` |
| menu, music of the worlds, button of the workshop | `mods/funkeytools.as` |
| changes to the AS3 editors for Ruffle, made in memory when they are loaded | `core/abcpatch.py` |

Fixed on the way: things could not be dropped on the map (Ruffle's `hitTestPoint` and masks), an error for each object and each frame, a "Loading" window that stayed open when the answer came too fast, and a double click that opened the game twice.

Tests: `py server/test_levels.py`, `py launcher/test_tools.py` (with `FK_GAME=<game folder>` it also checks the editors).
