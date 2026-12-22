"""Build a custom zone ("Zone Test") on top of the Funkeystown map.

    python make_zone.py <decoded data dir> <out dir> [--preview map.jpg tiles_dir]

Keeps the city floor, portals and painted shop huts, drops the city decor, and packs real
buildings (NPC game rooms + mega stores) from every world onto free, walkable cells.
Grid maths are the game's own (Zone.swf getCrdForNode / getNodeAtCrd):
  map x = gx + (nx - ny + X) * nw/2 ;  map y = gy + (nx + ny - X + 1) * nh/2   (X = floor(w/nw))
"""
import re, json, sys, os, math

def attrs(s): return dict(re.findall(r'([\w_-]+)="([^"]*)"', s))

class Grid:
    def __init__(self, g):
        self.gx, self.gy = float(g['x']), float(g['y'])
        self.nw, self.nh = float(g['nw']), float(g['nh'])
        self.X = int(float(g['w']) // self.nw)
    def crd(self, nx, ny):
        return (self.gx + (nx - ny + self.X) * self.nw / 2, self.gy + (nx + ny - self.X + 1) * self.nh / 2)
    def node(self, x, y):
        lx, ly = x - self.gx, y - self.gy
        return (math.floor((2 * ly + lx) / self.nw), math.floor((ly - lx / 2) / self.nh) + self.X)

def cells_of(o):
    out = []
    for p in (o.get('busy') or '0:0').split(','):
        if ':' in p:
            a, b = p.split(':'); out.append((int(a), int(b)))
    return out or [(0, 0)]

def rect_of(o, x, y):
    return (x + float(o['offsetx']), y + float(o['offsety']), float(o['width']), float(o['height']))

def overlap(a, b, pad=6):
    # only the lower 65 % of each picture counts: roofs may overlap what stands behind
    a = (a[0], a[1] + a[3] * 0.25, a[2], a[3] * 0.75)
    b = (b[0], b[1] + b[3] * 0.25, b[2], b[3] * 0.75)
    return not (a[0] + a[2] + pad <= b[0] or b[0] + b[2] + pad <= a[0] or a[1] + a[3] + pad <= b[1] or b[1] + b[3] + pad <= a[1])

def build(src_dir, cands, keep_types=('portal', 'mart', 'station', 'game-room', 'hall')):
    city = open(os.path.join(src_dir, 'city.dec.xml'), encoding='latin1').read()
    G = Grid(attrs(re.search(r'<grid [^>]*>', city).group(0)))
    terrain = set(tuple(map(int, p.split(':'))) for p in re.search(r'<grid[^>]*><busy>([^<]*)', city).group(1).split(',') if p)
    st = attrs(re.search(r'<bitty-start[^>]*>', city).group(0)); start = (int(st['x']), int(st['y']))
    def flood(seed, passable):
        seen, todo = {seed}, [seed]
        while todo:
            a, b = todo.pop()
            for n in ((a + 1, b), (a - 1, b), (a, b + 1), (a, b - 1)):
                if n not in seen and -5 <= n[0] <= 260 and -5 <= n[1] <= 260 and passable(n):
                    seen.add(n); todo.append(n)
        return seen
    floor0 = flood(start, lambda n: n not in terrain)
    outside = flood((-5, -5), lambda n: n not in floor0)      # everything around the island
    # the city grid also blocks the cells under its decor: free the ones inside the island
    for o in re.findall(r'<object [^>]*/>', city):
        a = attrs(o)
        if a.get('type') in keep_types and a.get('url') != 'portal.swf': continue
        n0 = G.node(float(a['x']), float(a['y']))
        for d in cells_of(a):
            c = (n0[0] + d[0], n0[1] + d[1])
            if c not in outside: terrain.discard(c)
    # walkable floor = flood fill from the start cell over non-blocked cells
    floor = flood(start, lambda n: n not in terrain)
    kept, rects, used = [], [], set()
    for o in re.findall(r'<object [^>]*/>', city):
        a = attrs(o)
        if a.get('type') not in keep_types or a.get('url') == 'portal.swf': continue
        if a.get('type') == 'portal': a['enabled'] = '1'
        kept.append(a)
        x, y = float(a['x']), float(a['y']); n0 = G.node(x, y)
        for d in cells_of(a): used.add((n0[0] + d[0], n0[1] + d[1]))
        if a.get('width'):
            r = rect_of(a, x, y)
            rects.append((r[0], r[1] - r[3] / 3, r[2], r[3] * 4 / 3))   # kept buildings: whole picture
    # the shop huts are painted in the map: keep their square clear
    rects.append((2780, 1000, 1330, 470))
    # keep the area around the arrival point and the wizard free
    for a in range(-6, 7):
        for b in range(-6, 7): used.add((start[0] + a, start[1] + b))
    placed, skipped = [], []
    order = sorted(cands, key=lambda o: -float(o['width']) * float(o['height']))
    nodes = sorted(floor, key=lambda n: (abs(n[0] - start[0]) + abs(n[1] - start[1])))
    for o in order:
        cs = cells_of(o)
        ok = None
        for n in nodes:
            fp = [(n[0] + d[0], n[1] + d[1]) for d in cs]
            if any(c not in floor or c in used for c in fp): continue
            x, y = G.crd(*n)
            r = rect_of(o, x, y)
            if r[0] < 20 or r[1] < 160 or r[0] + r[2] > 4980 or r[1] + r[3] > 3650: continue
            # the base of the picture must stand on walkable floor (not over water / cliffs)
            base = [G.node(r[0] + r[2] * fx, r[1] + r[3] * fy) for fx in (0.2, 0.5, 0.8) for fy in (0.75, 0.95)]
            if any(c not in floor or c in used for c in base): continue
            if any(overlap(r, q) for q in rects): continue
            ok = (n, x, y, r, fp, base); break
        if not ok: skipped.append(o); continue
        n, x, y, r, fp, base = ok
        o = dict(o); o['x'] = '%g' % x; o['y'] = '%g' % y; o['enabled'] = '1'
        placed.append(o); rects.append(r)
        for c in fp + base: used.add(c)
        # small ring around the footprint so buildings don't touch
        for c in fp:
            for a in (-1, 0, 1):
                for b in (-1, 0, 1): used.add((c[0] + a, c[1] + b))
    return city, G, kept, placed, skipped, floor, terrain

FIELDS = ('kind_1', 'height', 'width', 'type', 'url', 'name', 'kind', 'enabled', 'x', 'y', 'offsetx', 'offsety', 'busy')
def obj_xml(a):
    return '<object ' + ' '.join('%s="%s"' % (k, a.get(k, '')) for k in FIELDS) + '/>'

def zone_xml(city, kept, placed, used_nodes, G, terrain, zid='testzone', name='Zone Test'):
    z = city
    busy = set(terrain)
    for a in placed:
        n0 = G.node(float(a['x']), float(a['y']))
        for d in cells_of(a): busy.add((n0[0] + d[0], n0[1] + d[1]))
    z = re.sub(r'(<grid[^>]*>\s*<busy>)[^<]*', lambda m: m.group(1) + ','.join('%d:%d' % c for c in sorted(busy)), z, count=1)
    z = re.sub(r'<zone id="city" name="[^"]*"', '<zone id="%s" name="%s"' % (zid, name), z, count=1)
    z = re.sub(r'<henchman [^>]*/>', '', z, count=1)
    z = re.sub(r'<talisman [^>]*/>', '<talisman location=""/>', z, count=1)
    # bots standing inside a new building are dropped
    def bot(m):
        a = attrs(m.group(0))
        if 'nx' in a and (int(a['nx']), int(a['ny'])) in used_nodes: return ''
        return m.group(0)
    z = re.sub(r'<bot [^>]*/>', bot, z)
    objs = ''.join(obj_xml(a) for a in kept + placed)
    z = re.sub(r'<objects>.*</objects>', '<objects>' + objs + '</objects>', z, count=1, flags=re.S)
    return z

if __name__ == '__main__':
    src, out = sys.argv[1], sys.argv[2]
    cands = json.load(open(os.path.join(src, 'cands.json')))
    city, G, kept, placed, skipped, floor, terrain = build(src, cands)
    used = set()
    for a in kept + placed:
        n0 = G.node(float(a['x']), float(a['y']))
        for d in cells_of(a): used.add((n0[0] + d[0], n0[1] + d[1]))
    open(os.path.join(out, 'testzone.xml'), 'w', encoding='latin1').write(zone_xml(city, kept, placed, used, G, terrain))
    json.dump({'placed': [p['url'] for p in placed], 'skipped': [s['url'] for s in skipped]}, open(os.path.join(out, 'testzone_report.json'), 'w'), indent=1)
    print('floor cells', len(floor), 'kept', len(kept), 'placed', len(placed), 'skipped', len(skipped))
    print('skipped:', [s['url'] for s in skipped])
