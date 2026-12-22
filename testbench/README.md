# Test bench

Drives `Main.swf` in headless Chrome with Ruffle: clicks, key presses, reading and writing ActionScript variables, screenshots.

- `harness.as` / `harness.swf`: hook mod (add it to a test `mods.txt` **only for tests**). Exposes `_global.H` and `ExternalInterface` callbacks `h_msg h_get h_set h_list h_info h_call h_key`.
- `server.py`: serves the game + Ruffle and emulates the OpenFK host. Missing png/jpg/swf are replaced by placeholders.
- `bench.py`: `Bench` class (`start wait shot get set list call key click drag login ...`).

## Setup
```
pip install playwright            # and a Chrome/Chromium
set FK_GAME=C:\path\to\game       # game folder (patched with Rebuild_mods.bat)
set BENCH_SITE=C:\bench\site       # folder with index.html (see ../launcher/web) and ruffle\ (a Ruffle package)
set BENCH_CHROME=C:\...\chrome.exe # optional
py server.py                       # port 8770 (BENCH_PORT)
py -c "import bench; b=bench.Bench(); b.start(); b.wait(8); b.shot('shot.png'); b.close()"
```
Other variables: `BENCH_TMP` (scratch folder), `BENCH_ROOTS` (extra overlay folders, first match wins), `BENCH_PLACEHOLDERS=0`, `BENCH_URL`.
For a test, put a `mods\mods.txt` that lists `mods/harness.swf` in an overlay folder placed first in `BENCH_ROOTS`.
Mouse events are sent straight to the canvas (Playwright's own do not reach Ruffle).
