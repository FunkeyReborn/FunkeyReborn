# The game in your language

F8 › **Graphics** › *Language of the game*. The game starts again in the language you choose. English is always one click away: the files of the game are never changed, the launcher answers with other texts.

French and Spanish are complete: items, messages, story, library, quests, trunk, chat phrases, what the Funkeys say.

Spanish is ours from start to end (no official one is known here): everyday words, *tú*, the names of the worlds and of the Funkeys as they are.

## What stays in English

- The menus and labels that are drawn inside the game's own files (title screen, buttons, some windows).
- The texts inside the mini-games, and the parts lists of the game makers (Ace, Mulch).
- The voices.

## Got the French CD of 2007?

It holds an official translation of the first version of the game. Those texts belong to Mattel, so they are not here, but you can take them from your own CD:

```
py core/old_cd.py "<game folder>" "<the .iso, Setup.exe or an extracted game>"
```

They go to `data/lang/fr.txt` in the game folder and are used first; ours fill the rest.

## Add or fix a translation

`lang/<code>.txt` (`fr`, `es`, `de`, `it`, `pt`, `nl`), one text per line: `<key>` TAB `<text>`. A new file appears in the F8 menu by itself.

- The key is the first 10 digits of the SHA-1 of the English text, in lower case, with single spaces (`lang.key()` in `launcher/lang.py`). No text of the game is kept in this repository.
- `¶` is a new paragraph. Keep `%1`, `\n` and `<br>` where they are.
- A text that starts with `!` is used even when the official translation has one.
- `py launcher/test_lang.py` checks the file.
