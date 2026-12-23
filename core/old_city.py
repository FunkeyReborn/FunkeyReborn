"""Funkeystown as it was in the first versions of the game (2007), as one more world: F8 > Worlds.

    py core/old_city.py "<game folder>" install | remove

The town of today was redrawn over the old one: 11 buildings and benches made room for new Funkeys, portals and cleaning stations.  Every picture of the old
town is still in the game; only the list of what stands where changed.  packs/funkeystown_2007/city.json holds those positions.  The new world "city07" is made
from the city.rdf of your game: Funkeystown itself is not changed.
"""
import json, os, re, shutil, sys

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import rdf
ID, NAME = 'city07', 'Funkeystown 2007'
PLAN = os.path.join(HERE, '..', 'packs', 'funkeystown_2007', 'city.json')


def attrs(s): return dict(re.findall(r'([\w-]+)="([^"]*)"', s))
def tag(name, a): return '<%s %s/>' % (name, ' '.join('%s="%s"' % x for x in a.items()))


def make(city, plan):
    """data of the zone: the floor, the shops and the portals of the game's own Funkeystown, everything at its place of 2007"""
    have = [attrs(m) for m in re.findall(r'<object\b([^>]*?)/?>', city)]; objs = []
    for o in plan['objects']:
        if 'new' in o: objs.append({'kind_1': '', **o['new']}); continue
        url, x, y = o['from']
        a = next((h for h in have if h['url'] == url and h['x'] == x and h['y'] == y), None) or next((h for h in have if h['url'] == url), None)
        if a is None: raise ValueError('not the Funkeystown of version 5: %s is missing' % url)
        objs.append({**a, **{k: v for k, v in o.items() if k != 'from'}})
    lay = re.search(r'<layout\b.*?(?=<objects>)', city, re.S).group(0)
    grid = re.search(r'<busy>([^<]*)</busy>', lay); cells = set(re.sub(r'\s', '', grid.group(1)).split(','))
    cells = (cells | set(plan['walk_remove'])) - set(plan['walk_add'])
    lay = lay.replace(grid.group(0), '<busy>' + ','.join(sorted(cells, key=lambda c: tuple(map(int, c.split(':'))))) + '</busy>')
    bots = ''.join(tag('bot', {'id': i, 'nx': x, 'ny': y, **({'walk': w} if w else {})}) for i, x, y, w in plan['bots'])
    hench = re.search(r'<henchman\b[^>]*/>', city)
    return '<zone id="%s" name="%s" url="Zone.swf" version="5.0.01"><ms id="1"/><bitty-start x="%d" y="%d"/>%s<talisman location=""/><bots>%s</bots>%s<objects>%s</objects></zone>' % (
        ID, NAME, plan['start'][0], plan['start'][1], hench.group(0) if hench else '', bots, lay, ''.join(tag('object', a) for a in objs))


def edit(game, remove=False):
    sysd = os.path.join(game, 'data', 'system'); path = lambda n: os.path.join(sysd, n + '.rdf')
    def read(n):
        with open(path(n), 'rb') as f: return rdf.decode(f.read())
    def write(n, t):
        if os.path.exists(path(n)) and not os.path.exists(path(n) + '.bak'): shutil.copy2(path(n), path(n) + '.bak')
        with open(path(n) + '.new', 'wb') as f: f.write(rdf.encode(t))
        os.replace(path(n) + '.new', path(n))
    zones = old_z = read('zones'); sounds = old_s = read('sounds'); texts = old_t = read('messages')
    zones = re.sub(r'\s*<zone id="%s"[\s\S]*?</zone>' % ID, '', zones); sounds = re.sub(r'\s*<(?:music|sound) id="(?:env_)?%s"[^>]*/>' % ID, '', sounds)
    texts = re.sub(r'\s*<message id="zn_%s"[^>]*/>' % ID, '', texts)
    if not remove:
        with open(PLAN, encoding='utf-8') as f: zone = make(read('city'), json.load(f))
        z = re.search(r'<zone id="city"[^>]*>([\s\S]*?</zone>)', zones)          # open to the same Funkeys as Funkeystown
        zones = re.sub(r'\s*</zones>', lambda m: '\n  <zone id="%s" name="%s" acr="F7" series="1">%s\n</zones>' % (ID, NAME, z.group(1)), zones, count=1)
        for kind, i in (('music', 'city'), ('sound', 'env_city')):
            sounds = re.sub(r'(<%s id="%s"( [^>]*/>))' % (kind, i), lambda m: m.group(1) + '\n    <%s id="%s"%s' % (kind, i.replace('city', ID), m.group(2)), sounds, count=1)
        texts = re.sub(r'(<message id="zn_city" [^>]*/>)', lambda m: m.group(1) + '\n    <message id="zn_%s" txt="%s"/>' % (ID, NAME), texts, count=1)       # "Welcome to ...!"
        write(ID, zone)
    if zones != old_z: write('zones', zones)
    if sounds != old_s: write('sounds', sounds)
    if texts != old_t: write('messages', texts)
    if remove:
        for e in ('', '.bak'):
            if os.path.exists(path(ID) + e): os.remove(path(ID) + e)


def main():
    a = sys.argv[1:]
    if len(a) != 2 or a[1] not in ('install', 'remove'): sys.exit(__doc__)
    if not os.path.exists(os.path.join(a[0], 'data', 'system', 'city.rdf')): sys.exit('not the game folder: ' + a[0])
    try: edit(a[0], a[1] == 'remove')
    except (OSError, ValueError, AttributeError) as e: sys.exit('not done: %s' % e)
    print('Funkeystown 2007 ' + ('is in F8 > Worlds.' if a[1] == 'install' else 'removed.') + ' Restart the game.')


if __name__ == '__main__': main()
