# Cutting room: what was left in the game

Things that are in the files of U.B. Funkeys 5.0 (2009) but that a player could not reach. Method: every file of the game was compared with every name written in the data files (`.rdf`, comments included) and in the code of the `.swf` files, then each candidate was looked at. File dates are those of the files themselves. Checked on one copy of the game; other versions may differ. The names in *italics* are ours.

## Characters

| What | Where | Proof |
|---|---|---|
| **Bandit**, a raccoon, in his 3 colours (grey, orange, green), complete: 112 frames, walk, face, idle | `funkeys/bandit.swf`, `banditR.swf`, `banditV.swf`, dated 10 April 2007 | not in `funkeys.rdf`; still named 13 times in the chat phrases, and in the code `whoisBandit8854`. Known as unplayable for a long time |
| **Goya, Dali and a third one** as parts of the game makers (Ace and Mulch) | `bomber.rdf`, `recycle.rdf`: whole objects in comments, *"These Funkeys were cancelled from the current series"*, *"Cancelled Funkeys"* | their drawings and 5 backgrounds are in `games/ugassets`: `nightmare-gloom`, `nightmare-mist`, `daydream-haze`, `daydream-bliss`, `cautionspace`. The third one only has a "Caution Wall" and a construction site background: its name is not written anywhere |
| A 2nd henchman with purple lights | `funkeys/henchman2.swf` (6 April 2007) | the henchman of Magma Gorge in the game of 2007; the data of 5.0 only has henchmen 1, 3 and 4 |

## Things for the crib

| What | Where |
|---|---|
| *Fruit tree* and *Solar tree* | `items/fruit_tree.swf`, `solar_tree.swf` (May 2009), with their icons; no line in `items.rdf`, so no name and no price |
| Togokahn street car (Taejo's; Racer X and Hydracell cars can be had) | item 242a |
| Jumbo Rastrover, Mission Control Rastrover | 468a, 468b |
| Dusky Flyerfie, Sunset Flyerfie | 467a, 467b |
| Royalton slot machines, 7 colours | 218a-g |
| Drawing tables with blueprints, 7 colours | 245a-g |
| Dressers, 7 colours | 21a-g |
| Rain clouds, red tire tracks, red chair, lounger and desk, 2 rocks, 4 paints | 337e, 243b, 9a, 8a, 12a, 30a, 31a, 1bb, 1cc, 1dd, 1ee |

These have a name and most have a price, but no shop, room, prize, code or distraction of the game gives them. Mattel may have planned to give some of them on the web site.

## Music, pictures, texts

- First versions of three songs: `paradox_v1_sound.mp3.mp3`, `hiddenrealm_v1.mp3`, `funkeyfight_v1.mp3` (the game plays the v2).
- Two empty backgrounds for the game makers: `craters.jpg`, `spring-meadow-tall.jpg`.
- Older game rooms (April 2007): `lava_bones_bg.jpg`, `space_trieyes_bg.jpg`, `underwater_goldfish_bg.jpg`; six small views of an empty grey crib, `crib/gc_lr_0_p.jpg` to `5`.
- Older windows: Sphinx, fortune teller, web registration, henchman fight.
- `AS3 games integration.txt`: notes of the developers for whoever makes a mini-game.
- A line never filled in: *"... King Sidd message -before- gem is earned ..."*.
- The code still asks at many places if it runs inside Mattel's own level editor (`IS_EDITOR`). The editor itself is not in the files.

## What is NOT cut content

Looks unused, but is not: `underwater_cloud_city.png` (it is in Kelpy Basin), the bugs, flowers and fish (items 190-192, 400-409, given by distractions), the fighters of `games/fight` and the numbered pictures (their names are built by the code).

## Get them back

    py FunkeyReborn\core\content.py "<game folder>" install FunkeyReborn\packs\cutting_room

or run `Install_cutting_room.bat`. Then in the mod menu (F8): Bandit is first in **Funkeys**, the things are in **Shops › Cutting Room**. The pack contains no file of Mattel, only lines that point to yours. `remove cutting_room` gives back the original data.

Goya and Dali are in *Hazards* of both game makers, the Caution Wall in *Obstacles* of Operation: Fightplan!, without installing anything. Bandit's two rarer colours and everything here use the original drawings; his number, his text and the prices of the trees are ours.
