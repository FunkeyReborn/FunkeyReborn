# Multiplayer (host / join, Terraria style)

One player **hosts**, friends **join** with the host's address. Accounts, Funkey names, friends and saved profiles live on the host.
Everything is offline-friendly and uses only the standard library.

## Quick start

| I want to... | Do this |
|---|---|
| Open the menu (join / host / play alone) | `Play_Multiplayer.bat` (Windows), `./Play_Multiplayer.sh` (macOS / Linux) |
| Host and play at once | Menu -> **Host a game**. The window shows the address to give your friends. |
| Join a friend | Menu -> **Join a game**. Games on your local network appear automatically, otherwise type `IP:port`. |
| Run a server without playing | `Server_FunkeyReborn.bat` / `./Server_FunkeyReborn.sh` |

Command line (all optional, `FunkeyReborn.exe` / `Play_FunkeyReborn` accept them too):

```
--menu                 open the multiplayer menu first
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
