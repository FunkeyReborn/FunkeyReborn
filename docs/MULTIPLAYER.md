# Multiplayer

FunkeyReborn always plays on its **own local server**, built in and started for you: accounts, Funkey names, friends, FunkeyBot and
your saved profile live on your PC, nothing to set up. You can also **join somebody else's server**. **Hosting a server for friends is not done from
FunkeyReborn**: use [FunkeyServer](https://github.com/FunkeyReborn/FunkeyServer) (standalone, one command, same protocol).

## Quick start

Just start the game (`FunkeyReborn.exe`) and pick your profile: you are logged in on the local server automatically, with your profile name.
There is nothing to register, and the "unique Funkey name" question is skipped.

In game, the **globe button** on the left (its dot is green when you are connected) or **F8 > Online** shows the server and the connection, and opens
Angus' Lab. **Join** there, the button on the title screen, or **F9** open the server panel:

| Tab | What it does |
|---|---|
| **Local server** | the default |
| **Join a server** | pick a server found on your network, or type `IP:port` and the password |

The choice is saved in `data/mp/connect.json` and used at the next start. If the saved server cannot be reached the game falls back to
the local server (the title screen button turns red) and keeps your choice.

Command line (optional): `--join IP[:port]` and `--password PW` join straight away, `--menu` opens the panel first.

## Angus' Lab and the other online screens

The original game only tests the server with a guest login and disconnects at once; Angus' Lab, chat and friends then ask to register. FunkeyReborn
logs the player in once the profile is loaded (`ModAPI.net.autoLogin` in `core/src/core.as`). The built-in server creates the account from the profile name.
Your save stays a local file: it is not synchronised with the server copy in this mode.

On somebody else's server, the first login **registers your profile name** if it is free, with a random key kept on your PC: next time you come back to the
same account and the same friends. If the name is taken, or too short (3 characters at least) or too long (16 at most), you play as a guest, and friends
last for the session only. The key is not a password you can type: another PC, or a browser profile that was wiped, cannot use that account
(the server owner can set a new password in the panel).
A Funkey name registered in the game's own options keeps working as before.

### Angus Manor and its elevator

The elevator door needs a **keystone**. The original game gives one when you use a familiar together with its matching normal Funkey, and never tells you.
FunkeyReborn gives one keystone per familiar you own when you enter the manor; without any familiar a message says that you need one (they are sold
in Angus' Lab). Each keystone lights a button of the elevator and unlocks one of the 8 rooms. Three rooms open once a day, as in the original.

### Admin panel of the local server

F8 › **Online** › **Admin panel**, or F9 › **Local server** › **Admin panel**: **Give** (coins, coconuts, items, familiars, a message), accounts (new password, delete), settings of the mini-games, shared games, who is
connected and the log. It is in English, French, Spanish or German (menu at the top right). It opens in its own window, only from the game and only on this PC, so there is no password. A server for friends has its own panel
with more in it (bans, whitelist, settings): see FunkeyServer.

**Give** works for anyone who is connected, you included, with or without an account. A gift for an account that is not connected waits for the next time.
The game applies it and saves by itself, so the player needs a FunkeyReborn of December 2026 or later.

## Hosting for friends: FunkeyServer

```
git clone https://github.com/FunkeyReborn/FunkeyServer
py FunkeyServer/funkeyserver.py --name "My world" --password secret
```
Friends join it from the panel above. Settings, admin console, plugins and Docker are documented in the FunkeyServer README.
Playing outside your home network: forward TCP **7777**, or put everyone on a VPN such as Tailscale or ZeroTier. Set a password if the port is
reachable from the internet; the connection is not encrypted, so do not reuse a real password.

## Playing with other clients

Tested on one FunkeyServer with three games at once (December 2026).

| | OpenFK | OpenFK patched with FunkeyReborn | FunkeyReborn |
|---|---|---|---|
| Accounts, friends, private messages | yes | yes | yes |
| Crib invitations | yes, with a house phone bought in a shop | yes | yes |
| Gifts of the admin panel | no | yes | yes |
| See each other in the worlds | no | yes | yes |
| Newest chat message shown at once | no | yes | yes |

An invitation: from your crib, with a house phone placed in it, select a friend who is online and not busy, then press the phone button.
The cell phone is only for chat. The shops show a random part of their stock: come back if the house phone is not there.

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
| 13 Gifts (admin panel), 14 World presence (`server/world.py`) | yes, FunkeyReborn games only |
| 2 Chat: lobbies, crib visits, presence, messages, world sync (`server/chat.py`) | yes, from the Terra protocol notes; rooms, messages, movement and crib visits checked with two real games |
| 3-6, 8, 9, 11, 12 Multiplayer games (`server/mpgames.py`) | yes, all eight, see below |

### Multiplayer games

All eight multiplayer games of the game ([UB Funkeys DB](https://ubfunkeys-db.vercel.app/games)) can be played by two players on the same server,
against a random opponent or a friend: **Sushi Showdown**, **Rock 'Em Sock 'Em Sprocket**, **Rainbow Shootout**, **Jongg Challenge**,
**Bombastic Billiards**, **Funkey Fighters**, **Rasteroids** and **Lillytadd Tiles**. "Play again", chat bubbles, leaving and lost connections are handled.
Both players need to be on the same server: one runs [FunkeyServer](https://github.com/FunkeyReborn/FunkeyServer), the others join it (F9).

`FunkeyBot` only plays Lillytadd Tiles; it declines the others, which have their own computer opponent in "single player".

| Game | Who decides |
|---|---|
| Sushi Showdown | server: turns (20 s), three missed turns lose |
| Jongg Challenge | server: tiles (a new layout every game), legal pairs, points, bonuses, lives |
| Lillytadd Tiles | server: tiles, legal moves, drawing, passing, three rounds; the clients count the points |
| Rock 'Em Sock 'Em Sprocket | server: health, lives, points; the client of the attacker says whether a blow lands |
| Rainbow Shootout | server: roles, five shots each, points; the client of the keeper says whether the ball is in |
| Bombastic Billiards | server: 8-ball rules; the balls are simulated by both clients from the same shot |
| Funkey Fighters | server: rounds and time; each client counts the damage its own character takes |
| Rasteroids | server: turns and levels; the client of the player whose turn it is sends the state |

The original server is gone, so its settings (delays, points, some rules) are guesses based on the code of each game and its single-player mode.
The server trusts the clients for what only they can know: play with people you trust. The other 41 games are single-player and never talk to the server
(only the score is saved in the profile). Tests: `py server/test_games.py`.

The messages were read from the code of the games; [XmlMessageDoc](https://github.com/bluisblu/XmlMessageDoc) by bluisblu helped to confirm several of them.

Chat rooms in the game: Rom Nexus (Laputta Station), U.F.U.N.K. Studios and Gabby Abbey (Funkeystown), Rewind Roost (Funkiki Island).
