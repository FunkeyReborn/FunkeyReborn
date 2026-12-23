# The real USB hub

Got a U.B. Funkeys hub and the toys? Plug it in: the Funkey you put on it becomes your Funkey in the game, in the menus and in the worlds. Take it off and you are U.B. again.

**Status: works with a real hub on Windows** (tried with four toys of 2007). Linux and macOS were only tested with a simulated hub. If you own a hub, please run the test below and send us what it prints.

Contents: [Windows](#windows) · [Linux](#linux) · [macOS](#macos) · [Test](#test) · [Link a toy](#link-a-toy-to-another-funkey) · [How it works](#how-it-works)

## Windows

The driver of 2007 does not load on today's Windows, and it is not needed any more. The hub only needs Microsoft's own WinUSB driver, set once with [Zadig](https://zadig.akeo.ie):

1. Plug the hub in and start Zadig.
2. *Options* › *List All Devices*.
3. Choose **Mega Byte** (or the device whose USB ID is `0E4C 7288`). Check that ID: changing the driver of another device stops it from working.
4. Choose **WinUSB** on the right, then *Install Driver* (or *Replace Driver*).
5. Start the game.

If the old driver works on your PC with OpenFK, step 4 replaces it. To go back: Device Manager › the hub › *Uninstall device* (tick "delete the driver"), then install the old driver again.

## Linux

Nothing to install, but your user must be allowed to open the hub:

```
echo 'SUBSYSTEM=="usb", ATTR{idVendor}=="0e4c", ATTR{idProduct}=="7288", MODE="0666", TAG+="uaccess"' | sudo tee /etc/udev/rules.d/70-funkey-hub.rules
sudo udevadm control --reload
```

Then unplug the hub and plug it in again.

## macOS

`brew install libusb`, then start the game.

## Test

Close the game, then run `Test_hub.bat` (Windows) or `python3 FunkeyReborn/launcher/hub.py`. Put a Funkey on the hub, take it off, try a second one. Everything is also written to `launcher/hub_test.txt`. For each one it prints the number of the toy and the raw values:

```
Funkey number 71 = 00000047
  raw fe 2b 8b 6c cc 14 00   ohms [30429, 373113, 13461, 582312]   reference 20   -> 71
```

`unreadable` for a moment while you put the toy down is normal. If it stays, clean the contacts under the toy and on the hub: a cotton bud and a little alcohol, hub unplugged, then let it dry. The test says which of the four contacts does not touch. With one bad contact the toy is still recognised (the check digit gives the missing one), with two it is not.

## Link a toy to another Funkey

F8 › **Actions** › **USB hub** shows what is on the hub. To make a toy stand for another Funkey, for instance one you made in the Studio: put the toy on, choose the Funkey in F8 › Funkeys, then press **Link**. **Undo** makes the toy itself again. The links are in `data/hub.json`.

Notes: during a mini-game the change waits until the end, like in the original. An empty hub at the start does not replace the Funkey you chose in the menu. `--no-hub` turns the hub off.

## How it works

* USB `0E4C:7288`, vendor specific. Control request `bmRequestType A0, bRequest 0` (8 bytes in) starts the hub, `bRequest 2` stops it. Its first IN endpoint then sends reports of 7 bytes, only when a measure changes: silence means nothing moved.
* Bytes 0-3: low 8 bits of four 10 bit measures. Byte 4: their high bits, 2 each. Bytes 5-6: reference, little endian. A reference under 10 means nothing is on the hub.
* A toy is four resistors: `ohms = (measure - reference) × 100000 / (1023 - measure)`. Each one stands for a digit:

| Digit | From (Ω) | To (Ω) | | Digit | From (Ω) | To (Ω) |
|---|---|---|---|---|---|---|
| 0 | 7 820 | 19 180 | | 5 | 154 100 | 190 900 |
| 1 | 23 460 | 37 540 | | 6 | 227 700 | 277 300 |
| 2 | 42 780 | 60 220 | | 7 | 338 100 | 406 900 |
| 3 | 69 460 | 91 540 | | 8 | 522 100 | 642 900 |
| 4 | 108 100 | 136 900 | | 9 | 844 100 | 1 035 900 |

* With the digits a, b, c, d: the number is `a + 10b + 100c`, and d must be the last digit of `a + b + c`. In hexadecimal that number is the `id` of `funkeys.rdf`: Scratch is 71, `00000047`.
* So a home-made toy only needs four resistors. The numbers 295 to 999 are not used by the original toys; link them to your own Funkeys.

Code: `launcher/hub.py` (reading), `launcher/host.as` (the game side, `_global.FKHub`, events `hub` and `hubunknown`).
