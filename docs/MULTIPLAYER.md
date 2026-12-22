# Multiplayer

FunkeyReborn always plays on its **own local server**, built in and started for you: accounts, Funkey names, friends, FunkeyBot and
your saved profile live on your PC, nothing to set up. You can also **join somebody else's server**. **Hosting a server for friends is not done from
FunkeyReborn**: use [FunkeyServer](https://github.com/FunkeyReborn/FunkeyServer) (standalone, one command, same protocol).

## Quick start

Just start the game (`FunkeyReborn.exe`). To join a server, click the small globe button in the top-right corner of the game window (or press **F9**):

| Tab | What it does |
|---|---|
| **Local server** | the default |
| **Join a server** | pick a server found on your network, or type `IP:port` and the password |

The choice is saved in `data/mp/connect.json` and used at the next start. If the saved server cannot be reached the game falls back to
the local server (the globe turns red) and keeps your choice.

Command line (optional): `--join IP[:port]` and `--password PW` join straight away, `--menu` opens the panel first.

## Angus' Lab and the other online screens

The original game opens Angus' Lab only for a registered, logged-in player. FunkeyReborn treats your session on the server as a registered
player once the login succeeds, so the lab works without creating an account. Guest purchases are kept for the session only; with an account
(created in the game's own registration screen) they are saved.

## Hosting for friends: FunkeyServer

```
git clone https://github.com/FunkeyReborn/FunkeyServer
py FunkeyServer/funkeyserver.py --name "My world" --password secret
```
Friends join it from the panel above. Settings, admin console, plugins and Docker are documented in the FunkeyServer README.
Playing outside your home network: forward TCP **7777**, or put everyone on a VPN such as Tailscale or ZeroTier. Set a password if the port is
reachable from the internet; the connection is not encrypted, so do not reuse a real password.

## How it works

The game (Ruffle in the browser) cannot open raw sockets, so it talks to its own launcher over a local websocket. In join mode the launcher
forwards that stream to the server over TCP; otherwise it is served by the built-in local server. Handshake and rules are in
`server/mpnet.py`, the game protocol in `server/mpserver.py`.

## Tests

```
py server/selftest.py          # protocol level: password, full, ban, whitelist, kick, discovery
py server/test_launcher_mp.py  # join through the launcher, saved choices, fallback to local
```

## data/mp/connect.json

```json
{ "server": "local", "password": "" }
```
`server`: `local` or `IP:port`.

## Funkey Trunk shop (Angus' Lab)

The built-in server also answers the Trunk plugin (`server/trunk.py`): the **Angus' Lab** shop (familiars, moods, portal jammers,
cleaning stations and ~490 furniture items), the loot balance, owned assets and the transaction list. **Everything is free**
(the balance stays at 99999). Owned familiars and moods are read from your saved profile; jammers and transactions are stored in
`data/mp/profiles/<name>/trunk.json`. Crib rooms for sale are not available (the list is empty). Guests keep their purchases for the session only.
Angus Manor itself (Funkeystown) still needs a Keystone, as in the original game.

## Server plugins

The built-in server loads plugins written in Python: `FunkeyReborn\server_plugins\*.py`, and the `server\` folder of each mod
(`FunkeyReborn\mods\<id>\server\*.py`, `Mods\<id>\server\*.py`). A mod talks to its plugin with `ModAPI.net`. Plugin ids 30-99 are free
to use. Details and examples: the SDK chapter *Server plugins* and the [FunkeyServer](https://github.com/FunkeyReborn/FunkeyServer) repository.
Install only plugins you have read: they run with your rights.

## Protocol coverage

Checked against the community servers: [UBFunkeysServer](https://github.com/Lautha1/UBFunkeysServer) (Java), [A1Emu](https://github.com/GittyMac/A1Emu) (C#) and [Terra](https://github.com/kleineluka/terra) (Node, MIT). The code here is written again for FunkeyReborn.

| Plugin | Status |
|---|---|
| 0 Core, 1 Users, 7 Galaxy (profile save/load, leaderboards) | yes |
| 10 Trunk (Angus' Lab shop) | yes, everything free |
| 2 Chat: lobbies, crib visits, presence, messages, world sync (`server/chat.py`) | yes, from the Terra protocol notes; not yet checked in the real game |
| 12 Dominoes (Lillytadd Tiles) | yes, against FunkeyBot |
| Other multiplayer games | not implemented, see below |

The game has 8 multiplayer games in all ([UB Funkeys DB](https://ubfunkeys-db.vercel.app/games)): Lillytadd Tiles (done), **Rock 'Em Sock 'Em Sprocket**, **Bombastic Billiards**, **Jongg Challenge**, **Rainbow Shootout**, **Funkey Fighters**, **Sushi Showdown** and **Rasteroids**. The other 41 games are single-player and never talk to the server (only the score is saved in the profile). Nobody has documented the board setup of the remaining seven; run the launcher with `--mp-debug` to log what the game sends.

Chat rooms in the game: Rom Nexus (Laputta Station), U.F.U.N.K. Studios and Gabby Abbey (Funkeystown), Rewind Roost (Funkiki Island).
