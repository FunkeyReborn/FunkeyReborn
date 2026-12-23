# The cribs of the demo

In 2009 a free demo of the game (version 3.1.08) let you look at 11 decorated cribs from the Grand Funkey Station: a garage, a treasure room, a beach, the lair of a Vlurp... The full game never had them: there, *Surprise Me* asks Mattel's server for the crib of another player.

With the demo's files in your game, *Surprise Me* works again: **Grand Funkey Station › the tram › Surprise Me**. The green arrow opens the menu for another crib (all 11 are shown before one comes back) or the way back to the station.

The pictures belong to Mattel and are not in this repository. Take them from your own copy of the demo; nothing in it is run or installed:

```
py core/demo_cribs.py "<game folder>" "<Setup.exe of the demo>"
```

or drop the Setup.exe on `Install_demo_cribs.bat`. To undo: the same command with `remove`. The mod is `mods/demo_cribs.as`; without the files it does nothing. *My Friend's Crib* is unchanged.
