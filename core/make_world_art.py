"""Generates the world cards of the mod menu: <Game>/mods/icons/world_<id>.png (240x170).
    python make_world_art.py <Game folder>
Uses the game's own gems (misc/gem_*.png) when they exist, draws the rest."""
import os, sys, math, random
from PIL import Image, ImageDraw, ImageFilter
W, H, S = 240, 170, 2
random.seed(7); FORCE = '--force' in sys.argv
if FORCE: sys.argv.remove('--force')

def grad(top, bot, w=W*S, h=H*S):
    im = Image.new('RGB', (w, h)); px = im.load()
    for y in range(h):
        t = y / (h - 1); c = tuple(int(top[i] + (bot[i] - top[i]) * t) for i in range(3))
        for x in range(w): px[x, y] = c
    return im.convert('RGBA')

def glow(im, cx, cy, r, col, a=120):
    g = Image.new('RGBA', im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(g)
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=col + (a,))
    g = g.filter(ImageFilter.GaussianBlur(r / 2)); im.alpha_composite(g)

def stars(im, n, ymax=None):
    d = ImageDraw.Draw(im)
    for _ in range(n):
        x = random.randint(0, im.width - 1); y = random.randint(0, (ymax or im.height) - 1); r = random.choice([1, 1, 2, 3])
        d.ellipse((x - r, y - r, x + r, y + r), fill=(255, 255, 255, random.randint(120, 255)))

def gem(im, path, cx, cy, size):
    if not os.path.exists(path): return
    g = Image.open(path).convert('RGBA'); k = size / max(g.size); g = g.resize((max(1, int(g.width * k)), max(1, int(g.height * k))), Image.LANCZOS)
    glow(im, cx, cy, size * 0.8, (255, 255, 255), 70)
    sh = Image.new('RGBA', im.size, (0, 0, 0, 0)); sh.paste((0, 0, 0, 190), (cx - g.width // 2 + 6, cy - g.height // 2 + 12), g.getchannel('A'))
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(8)))
    im.alpha_composite(g, (cx - g.width // 2, cy - g.height // 2))

def hills(im, y0, col, amp=26, ph=0.0, period=140):
    d = ImageDraw.Draw(im); pts = [(0, im.height)]
    for x in range(0, im.width + 8, 8): pts.append((x, y0 + math.sin(x / period + ph) * amp))
    pts.append((im.width, im.height)); d.polygon(pts, fill=col)

def finish(im, path):
    if os.path.exists(path) and not FORCE: return            # better pictures (real screenshots of the game) are never replaced; --force does it
    im = im.resize((W, H), Image.LANCZOS)
    m = Image.new('L', (W, H), 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, W - 1, H - 1), 14, fill=255)
    out = Image.new('RGBA', (W, H), (0, 0, 0, 0)); out.paste(im, (0, 0), m); out.save(path)

def room(game, folder, tile, box, path):
    """a piece of a room of the game: zones/<folder>/<row>_<column>.jpg"""
    im = Image.new('RGBA', (box[2] - box[0], box[3] - box[1])); d = os.path.join(game, 'zones', folder)
    if not os.path.isdir(d): return
    for f in os.listdir(d):
        r, _, c = f[:-4].partition('_')
        if f.endswith('.jpg') and r.isdigit() and c.isdigit():
            with Image.open(os.path.join(d, f)) as t: im.paste(t.convert('RGBA'), (int(c) * tile[0] - box[0], int(r) * tile[1] - box[1]))
    finish(im, path)

def make(game, out):
    room(game, 'ssl_map', (500, 367), (517, 0, 1438, 652), os.path.join(out, 'world_ssl.png'))
    room(game, 'royalton_map', (500, 350), (527, 1096, 2275, 2334), os.path.join(out, 'world_rib.png'))
    g = lambda n: os.path.join(game, 'misc', n)
    cx, cy = W * S // 2, int(H * S * 0.5)
    # city
    im = grad((120, 170, 255), (255, 190, 220)); glow(im, cx, cy, 120, (255, 255, 255), 90)
    d = ImageDraw.Draw(im)
    for i in range(9):
        bw = random.randint(30, 52); bx = i * 56 - 10; bh = random.randint(90, 190)
        d.rectangle((bx, H * S - bh, bx + bw, H * S), fill=(90, 80, 150, 255))
        for wy in range(H * S - bh + 12, H * S - 10, 22):
            for wx in range(bx + 7, bx + bw - 8, 14): d.rectangle((wx, wy, wx + 6, wy + 9), fill=(255, 230, 150, 230))
    gem(im, g('gem_city.png'), cx, cy - 10, 190); finish(im, os.path.join(out, 'world_city.png'))
    # lava
    im = grad((60, 10, 10), (255, 120, 20)); glow(im, cx, H * S, 220, (255, 160, 40), 160)
    hills(im, 300, (40, 12, 12, 255), 30, 0.0); hills(im, 330, (255, 110, 20, 255), 14, 1.5, 60); hills(im, 350, (255, 200, 60, 255), 8, 3, 40)
    gem(im, g('gem_lava.png'), cx, cy - 20, 190); finish(im, os.path.join(out, 'world_lava.png'))
    # underwater
    im = grad((10, 60, 140), (10, 200, 220)); glow(im, cx, 0, 200, (200, 255, 255), 120); d = ImageDraw.Draw(im)
    for _ in range(26):
        x = random.randint(0, W * S); y = random.randint(0, H * S); r = random.randint(4, 14)
        d.ellipse((x - r, y - r, x + r, y + r), outline=(220, 255, 255, 160), width=3)
    for i in range(8):
        x = 20 + i * 62; hh = random.randint(70, 210)
        pts = [(x + math.sin(k / 18) * 14, H * S - k) for k in range(0, hh, 6)]
        d.line(pts, fill=(40, 170, 90, 255), width=9)
    gem(im, g('gem_water.png'), cx, cy - 10, 190); finish(im, os.path.join(out, 'world_underwater.png'))
    # space
    im = grad((8, 8, 40), (60, 30, 190)); stars(im, 90); d = ImageDraw.Draw(im)
    d.ellipse((330, 200, 450, 320), fill=(120, 90, 200, 255)); d.arc((290, 235, 490, 285), 0, 360, fill=(220, 200, 255, 255), width=6)
    d.rectangle((30, 330, 160, 345), fill=(150, 160, 190, 255)); d.rectangle((60, 300, 130, 330), fill=(110, 120, 160, 255))
    gem(im, g('gem_space.png'), cx - 40, cy - 10, 190); finish(im, os.path.join(out, 'world_space.png'))
    # island
    im = grad((70, 190, 255), (140, 235, 235)); glow(im, 400, 60, 110, (255, 240, 160), 200); d = ImageDraw.Draw(im)
    d.rectangle((0, 250, W * S, H * S), fill=(20, 150, 190, 255)); d.ellipse((60, 260, 420, 400), fill=(240, 215, 150, 255))
    d.line([(330, 280), (345, 160)], fill=(120, 80, 40, 255), width=10)
    for a in range(-70, 90, 35):
        ex = 345 + math.cos(math.radians(a - 90 + 180)) * 70; ey = 160 + math.sin(math.radians(a - 90 + 180)) * 40
        d.line([(345, 160), (ex, ey)], fill=(30, 150, 60, 255), width=9)
    gem(im, g('gem_island.png'), 150, 170, 190); finish(im, os.path.join(out, 'world_island.png'))
    # racer
    im = grad((50, 50, 60), (20, 20, 26)); d = ImageDraw.Draw(im); s = 34
    for yy in range(0, 4):
        for xx in range(0, W * S // s + 1):
            if (xx + yy) % 2 == 0: d.rectangle((xx * s, yy * s, xx * s + s, yy * s + s), fill=(235, 235, 240, 255))
    d.polygon([(0, H * S), (W * S, H * S), (W * S * 0.62, 200), (W * S * 0.38, 200)], fill=(70, 70, 80, 255))
    for k in range(5): d.polygon([(cx - 5 + 0, 210 + k * 50), (cx + 5, 210 + k * 50), (cx + 10 + k * 3, 230 + k * 50), (cx - 10 - k * 3, 230 + k * 50)], fill=(255, 200, 40, 255))
    d.ellipse((cx - 70, cy - 70, cx + 70, cy + 70), fill=(255, 80, 60, 255)); d.ellipse((cx - 45, cy - 45, cx + 45, cy + 45), fill=(30, 30, 36, 255)); d.ellipse((cx - 14, cy - 14, cx + 14, cy + 14), fill=(210, 210, 220, 255))
    for a in range(0, 360, 60): d.line([(cx, cy), (cx + math.cos(math.radians(a)) * 45, cy + math.sin(math.radians(a)) * 45)], fill=(210, 210, 220, 255), width=6)
    finish(im, os.path.join(out, 'world_racer.png'))
    # night
    im = grad((10, 5, 30), (70, 20, 90)); stars(im, 70); glow(im, 330, 130, 130, (200, 170, 255), 120); d = ImageDraw.Draw(im)
    d.ellipse((260, 60, 400, 200), fill=(235, 230, 255, 255)); d.ellipse((290, 50, 430, 190), fill=(26, 12, 52, 255))
    hills(im, 300, (14, 6, 30, 255), 25, 0.5, 90)
    for x in (60, 210): d.polygon([(x, 300), (x + 10, 230), (x + 20, 300)], fill=(14, 6, 30, 255))
    finish(im, os.path.join(out, 'world_night.png'))
    # day
    im = grad((255, 170, 90), (255, 235, 170)); glow(im, cx, 150, 190, (255, 255, 200), 200); d = ImageDraw.Draw(im)
    d.ellipse((cx - 70, 80, cx + 70, 220), fill=(255, 245, 190, 255))
    for a in range(0, 360, 30): d.line([(cx + math.cos(math.radians(a)) * 85, 150 + math.sin(math.radians(a)) * 85), (cx + math.cos(math.radians(a)) * 115, 150 + math.sin(math.radians(a)) * 115)], fill=(255, 245, 190, 255), width=7)
    for (x, y, r) in ((70, 120, 34), (110, 110, 44), (150, 125, 32), (380, 90, 30), (415, 100, 38)): d.ellipse((x - r, y - r * .6, x + r, y + r * .6), fill=(255, 255, 255, 230))
    hills(im, 300, (80, 170, 110, 255), 18, 0.2, 190); hills(im, 320, (50, 140, 90, 255), 14, 2, 70)
    finish(im, os.path.join(out, 'world_day.png'))
    # realm
    im = grad((14, 70, 80), (200, 170, 70)); glow(im, cx, cy, 170, (255, 240, 170), 140)
    gem(im, g('realm_gem.png'), cx, cy, 210); finish(im, os.path.join(out, 'world_realm.png'))
    # green
    im = grad((30, 120, 60), (170, 230, 120)); glow(im, cx, cy, 170, (255, 255, 200), 190)
    gem(im, g('gem_green.png'), cx, cy, 210); finish(im, os.path.join(out, 'world_green.png'))
    # crib
    im = grad((255, 215, 170), (200, 130, 190)); d = ImageDraw.Draw(im)
    d.rectangle((0, 300, W * S, H * S), fill=(150, 90, 80, 255)); d.rectangle((140, 100, 340, 300), fill=(250, 235, 210, 255))
    d.polygon([(120, 190), (240, 20), (360, 190)], fill=(190, 70, 70, 255)); d.rectangle((215, 200, 265, 300), fill=(120, 80, 60, 255)); d.rectangle((160, 140, 200, 180), fill=(140, 200, 235, 255)); d.rectangle((280, 140, 320, 180), fill=(140, 200, 235, 255))
    finish(im, os.path.join(out, 'world_crib.png'))

if __name__ == '__main__':
    game = sys.argv[1]; src = sys.argv[2] if len(sys.argv) > 2 else game
    out = os.path.join(game, 'mods', 'icons'); os.makedirs(out, exist_ok=True); make(src, out); print('ok', out)
