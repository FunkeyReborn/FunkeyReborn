# Multiplayer (host / join, Terraria style)

One player **hosts**, friends **join** with the host's address. Accounts, Funkey names, friends and saved profiles live on the host.
Everything is offline-friendly and uses only the standard library.

## Quick start

Just start the game (`FunkeyReborn.exe`). By default it uses its **built-in local server**: accounts, unique Funkey names, friends,
FunkeyBot and the saved profile all live on your PC, nothing to set up.

To change the destination, click the small globe button in the top-right corner of the game window (or press **F9**):

| Tab | What it does |
|---|---|
| **Local server** | the default |
| **Join a game** | connect to a friend's game: pick it in the list (same network) or type `IP:port` + password |
| **Host a game** | let friends join you; the panel shows the address to give them (stop it any time) |

The choice is saved in `data/mp/connect.json` and used at the next start. If the saved server cannot be reached the game falls back to
the local server (the globe turns red) and keeps your choice. Without the game window: `Server_FunkeyReborn.bat` / `./Server_FunkeyReborn.sh`.

Command line (all optional, `FunkeyReborn.exe` / `Play_FunkeyReborn` accept them too):

```
--menu                 open the multiplayer panel page first
--host                 host straight away (settings from data/mp/server.json)
--join IP[:port]       join straight away
--password PW          server password (host/dedicated) or the password to join with
--name "My world"      server name
--max-players N        player limit (1-64)
--mp-port N            multiplayer port (default 7777)
--server               dedicated server, no game window
```

## Server settings

`data/mp/server.json` is created on first start:

| key | meaning |
|---|---|
| `name`, `motd` | shown in the server list |
| `port` | TCP port, default 7777 (LAN discovery uses UDP 7778) |
| `password` | empty = open |
| `max_players` | remote players allowed |
| `allow_guests` | allow the guest login |
| `whitelist`, `allowed` | only the listed Funkey names may log in |
| `banned_names`, `banned_ips` | refused |
| `lan_discovery` | answer "who is there?" broadcasts |

## Admin console (dedicated server)

`list`, `kick <name>`, `ban <name|ip>`, `unban <name|ip>`, `banlist`, `motd <text>`, `name <text>`, `password <pw|off>`,
`max <n>`, `guests on|off`, `whitelist on|off|add|remove|list`, `info`, `stop`.
Changes are saved to `server.json`. The host who plays at the same time cannot be kicked.

## Playing outside your home network

* Same Wi-Fi / LAN: nothing to configure; allow the game through the firewall the first time.
* Internet: forward TCP **7777** on your router to the host PC, or (easier, safer) put everyone on a VPN such as Tailscale or ZeroTier and use the VPN address.
* Set a password if the port is reachable from the internet. The connection is not encrypted: do not reuse a real password for your Funkey account.

## How it works

The game (Ruffle in the browser) cannot open raw sockets, so it talks to its own launcher over a local websocket. In join mode the launcher
forwards that stream to the host over TCP; in host mode the same stream also arrives from remote launchers. Handshake and rules are in
`server/mpnet.py`, the game protocol in `server/mpserver.py`.

## Tests

```
py server/selftest.py          # protocol level: password, full, ban, whitelist, kick, discovery
py server/test_launcher_mp.py  # host + join + dedicated server through the launcher
```

## data/mp/connect.json

```json
{ "server": "local", "password": "", "host": false, "host_name": "My world", "host_password": "", "host_max": 8, "host_port": 7777 }
```
`server`: `local` or `IP:port`. `host: true` opens the game to friends at every start.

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
