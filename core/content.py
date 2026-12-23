"""content.json: content without code.

Packs (made with the Studio of the SDK) live in FunkeyReborn/content/<pack>/: content.json, files/ (copied into the game), src/.

    py core/content.py <game folder> list | install <pack.zip or folder> | remove <pack>

Every row a pack adds to the data files of the game carries mod="<pack>": removing it gives back the same files.

A mod folder may also hold a content.json next to its .as file:

    {"codes": [ {"code": "HELLO", "coins": 50, "items": ["61d", "78c:2"]} ]}

`validate` returns a list of problems (empty = fine), `to_as` returns the ActionScript appended to the mod at build time.
"""
import json, os, re, shutil, sys, zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
CODE_RE = re.compile(r'^[A-Za-z0-9_.!? -]{1,40}$')
KNOWN = {'codes'}


def item_ids():
    return set(open(os.path.join(HERE, 'src', 'item_ids.txt'), encoding='utf-8').read().strip().split(','))


def find(mod_src):
    """content.json belonging to a mod source file: <folder>/content.json or <name>.content.json next to it"""
    d, f = os.path.split(mod_src)
    for c in (os.path.join(d, 'content.json'), os.path.join(d, os.path.splitext(f)[0] + '.content.json')):
        if os.path.exists(c): return c
    return None


def load(path):
    with open(path, encoding='utf-8') as f: return json.load(f)


def validate(data, ids=None):
    ids = ids if ids is not None else item_ids()
    out = []
    if not isinstance(data, dict): return ['content.json must be a JSON object']
    for k in data:
        if k not in KNOWN: out.append('unknown key "%s" (known: %s)' % (k, ', '.join(sorted(KNOWN))))
    seen = set()
    codes = data.get('codes', [])
    if not isinstance(codes, list): return out + ['"codes" must be a list']
    for i, c in enumerate(codes):
        w = 'codes[%d]' % i
        if not isinstance(c, dict): out.append(w + ' must be an object'); continue
        code = c.get('code')
        if not isinstance(code, str) or not CODE_RE.match(code):
            out.append(w + ': "code" must be 1-40 characters: letters, digits, space and _ . ! ? -'); continue
        w = 'code "%s"' % code
        if code.lower() in seen: out.append(w + ' is defined twice (codes are not case sensitive)')
        seen.add(code.lower())
        coins = c.get('coins', 0); items = c.get('items', [])
        if not isinstance(coins, int) or isinstance(coins, bool) or not 0 <= coins <= 100000: out.append(w + ': "coins" must be a whole number 0-100000')
        if not isinstance(items, list): out.append(w + ': "items" must be a list'); continue
        if not coins and not items: out.append(w + ' gives nothing (coins or items needed)')
        for it in items:
            m = re.match(r'^([0-9]+[a-z]|P[0-9]+)(?::([0-9]+))?$', str(it))
            if not m: out.append('%s: bad item "%s" (use "61d" or "61d:2")' % (w, it)); continue
            if m.group(1) not in ids: out.append('%s: unknown item id "%s" (see core/src/item_ids.txt)' % (w, m.group(1)))
            if m.group(2) and not 1 <= int(m.group(2)) <= 99: out.append('%s: count of "%s" must be 1-99' % (w, it))
        extra = set(c) - {'code', 'coins', 'items'}
        if extra: out.append('%s: unknown field(s) %s' % (w, ', '.join(sorted(extra))))
    return out


def to_as(data):
    lines = ['', '// ---- generated from content.json']
    for c in data.get('codes', []):
        items = '[' + ', '.join('"%s"' % i for i in c.get('items', [])) + ']'
        lines.append('ModAPI.addCode("%s", %d, %s);' % (c['code'], c.get('coins', 0), items))
    return '\n'.join(lines) + '\n'


# ---------------------------------------------------------------- packs (same rules as studio/src/20_pack.js in the SDK)
DATA = ('funkeys', 'items', 'messages', 'zones', 'games', 'gamerooms', 'marts')
ACCESS = ('zones', 'games', 'gamerooms', 'marts')
FILE_OK = re.compile(r'^(funkeys|items|zones|misc/codex)/[\w.-]+\.(swf|png|jpg)$')


class PackError(Exception): pass


def esc(s): return re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f]', '', str(s).replace('&', '&amp;').replace('"', '&quot;').replace('<', '&lt;').replace('>', '&gt;'))
def ids_of(item): return [item['id'] + chr(97 + k) for k in range(len(item['variants']))]


def check_pack(p):
    """raises PackError when a content.json is not a sound pack"""
    def need(ok, what):
        if not ok: raise PackError('damaged pack: ' + what)
    need(isinstance(p, dict) and re.fullmatch(r'[a-z][a-z0-9_]{0,30}', str(p.get('id', ''))), 'id')
    for k in ('funkeys', 'items', 'decor'): p.setdefault(k, []); need(isinstance(p[k], list) and all(isinstance(x, dict) for x in p[k]), k)
    for f in p['funkeys']:
        need(re.fullmatch(r'[0-9A-F]{8}', str(f.get('id'))) and re.fullmatch(r'[\w.-]+\.swf', str(f.get('url'))) and isinstance(f.get('name'), str) and re.fullmatch(r'([0-9A-F]{8})?', f.get('like') or ''), 'funkeys')
    for i in p['items']:
        need(re.fullmatch(r'\d{1,5}', str(i.get('id'))) and int(i['id']) < 70000 and all(re.fullmatch(r'[\w. -]+\.swf', str(i.get(k))) for k in ('file', 'icon')) and i.get('loc') in ('floor', 'wall', 'all', 'air')
             and isinstance(i.get('variants'), list) and 1 <= len(i['variants']) <= 26 and all(re.fullmatch(r'\d+', str(s)) for s in i.get('shops') or []), 'items')
    s = p.get('shop'); need(not s or (isinstance(s, dict) and re.fullmatch(r'\d+', str(s.get('id'))) and isinstance(s.get('look'), str)
         and isinstance(s.get('sells', []), list) and all(re.fullmatch(r'\d{1,5}[a-z]{1,2}', str(x)) for x in s.get('sells', []))), 'shop')        # sells: items the game already has
    return p


def own_file(p, f):
    """a pack may only bring files under its own names: it never replaces a file of the game"""
    if not FILE_OK.match(f): return False
    return f.split('/')[-1].lower().startswith(p['id'] + '_') or any(f == 'items/' + n for i in p['items'] for n, w in ((i['file'], i['id'] + '.swf'), (i['icon'], i['id'] + '_i.swf')) if n == w) or any(f == 'misc/codex/auto_%s.png' % k['id'] for k in p['funkeys'])


def drop_rows(xml, pid): return re.sub(r'\s*<(funkey|item|mart|message)\b[^>]*?\bmod="%s"[^>]*?(?:/>|>[\s\S]*?</\1>)' % pid, '', xml)


def in_end(xml, tag, rows):
    i = xml.rfind('</%s>' % tag)
    if i < 0 or not rows: return xml
    j = len(xml[:i].rstrip()); return xml[:j] + ''.join('\n  ' + r for r in rows) + xml[j:]


def fix_shops(xml):
    """show-items (how many things a shop shows) grows with what the packs add to it"""
    def one(m):
        at, body = m.group(1), m.group(2)
        if re.search(r'\bmod="', at): return m.group(0)
        o = dict(re.findall(r'([\w-]+)="([^"]*)"', at)); n = len(re.findall(r'<item\b[^>]*\bmod="', body)); base = o.get('mod_show') or o.get('show-items')
        if not n and not o.get('mod_show'): return m.group(0)
        if n: o['mod_show'] = base; o['show-items'] = str(int(base) + n)
        else: o['show-items'] = base; del o['mod_show']
        return '<mart ' + ' '.join('%s="%s"' % kv for kv in o.items()) + '>' + body + '</mart>'
    return re.sub(r'<mart\b([^>]*)>([\s\S]*?)</mart>', one, xml)


def add_rows(d, p):
    pid = p['id']; fk = []; it = []
    for f in p['funkeys']: fk.append('<funkey series="%s" id="%s" url="%s" rarity="%d" name="%s"%s mod="%s"><txt>%s</txt></funkey>' % (esc(f.get('series', '1')), f['id'], esc(f['url']), int(f.get('rarity') or 0), esc(f['name']), '' if f.get('rarity') else ' codex="auto_%s"' % f['id'], pid, esc(f.get('text') or '')))
    for i in p['items']:
        for k, v in enumerate(i['variants']):
            o = [('id', i['id'] + chr(97 + k)), ('name', v), ('type', i['type']), ('cat', '0'), ('loc', i['loc']), ('cost', i['cost']), ('r', i['rarity']), ('f', i['file']), ('i', i['icon']), ('ox', i['ox']), ('oy', i['oy']), ('busy', i['busy'])]
            if not i['busy']: o.append(('no_busy', '1'))
            if not i.get('on_items'): o.append(('p1', '1'))
            if i.get('area'): o += [('p2', '1'), ('pa', i['area'])]
            it.append('<item ' + ' '.join('%s="%s"' % (a, esc(b)) for a, b in o + [('mod', pid)]) + '/>')
    d['funkeys'] = in_end(d['funkeys'], 'funkeys', fk); d['items'] = in_end(d['items'], 'items', it)
    for f in p['funkeys']:                      # goes where the Funkey it is "like" goes
        if f.get('like'):
            for n in ACCESS: d[n] = re.sub(r'<funkey\s+id="%s"\s*/>' % f['like'], lambda m: m.group(0) + '<funkey id="%s" mod="%s"/>' % (f['id'], pid), d[n])
    for i in p['items']:
        for s in i.get('shops') or []: d['marts'] = re.sub(r'(<mart\b[^>]*\bid="%s"[^>]*>[\s\S]*?<items>)' % s, lambda m: m.group(0) + ''.join('<item id="%s" mod="%s"/>' % (x, pid) for x in ids_of(i)), d['marts'], count=1)
    if p.get('shop') and (p['items'] or p['shop'].get('sells')):
        s = p['shop']; ids = [x for i in p['items'] for x in ids_of(i)] + s.get('sells', []); acc = list(dict.fromkeys(re.findall(r'<funkey\b[^>]*\bid="([^"]+)"', d['funkeys'])))
        d['marts'] = in_end(d['marts'], 'marts', ['<mart id="%s" url="%s" show-items="%d" currency="coins" mod="%s"><access>%s</access><items>%s</items></mart>' % (s['id'], esc(s['look']), len(ids), pid, ''.join('<funkey id="%s"/>' % a for a in acc), ''.join('<item id="%s"/>' % x for x in ids))])
        d['messages'] = in_end(d['messages'], 'messages', ['<message id="mart_%s" txt="%s" mod="%s"/>' % (s['id'], esc(s['name']), pid)])


def _sync(game, pid, add=None):
    import rdf
    path = lambda n: os.path.join(game, 'data', 'system', n + '.rdf'); d = {}; before = {}
    for n in DATA:
        with open(path(n), 'rb') as f: before[n] = rdf.decode(f.read())
        d[n] = drop_rows(before[n], pid)
    if add:
        for f in add['funkeys']:
            if re.search(r'<funkey\b[^>]*\bid="%s"[^>]*\burl=' % f['id'], d['funkeys']): raise PackError('the id of "%s" is already used in this game' % f['name'])
        for i in add['items']:
            if re.search(r'<item\b[^>]*\bid="%s[a-z]"' % i['id'], d['items']): raise PackError('the id of "%s" is already used in this game' % i['name'])
        add_rows(d, add)
    d['marts'] = fix_shops(d['marts'])
    for n in DATA:
        if d[n] == before[n]: continue
        if not os.path.exists(path(n) + '.bak'): shutil.copy2(path(n), path(n) + '.bak')
        data = rdf.encode(d[n].encode('latin-1', 'replace').decode('latin-1'))
        with open(path(n) + '.new', 'wb') as f: f.write(data)
        os.replace(path(n) + '.new', path(n))


def packs_dir(game): return os.path.join(game, 'FunkeyReborn', 'content')


def read_source(src):
    """folder or zip of a pack -> (content.json, {path: bytes})"""
    files = {}
    if os.path.isdir(src):
        for a, _, fs in os.walk(src):
            for f in fs:
                q = os.path.join(a, f)
                with open(q, 'rb') as h: files[os.path.relpath(q, src).replace(os.sep, '/')] = h.read()
    else:
        try: z = zipfile.ZipFile(src)
        except (OSError, zipfile.BadZipFile): raise PackError('not a zip: ' + src)
        with z:
            root = next((n for n in z.namelist() if re.fullmatch(r'([^/]+/)?content\.json', n)), None)
            if not root: raise PackError('no content.json in this zip: it is not a pack')
            if sum(i.file_size for i in z.infolist()) > 400 << 20: raise PackError('this pack is too large')
            pre = root[:-len('content.json')]; files = {i.filename[len(pre):]: z.read(i) for i in z.infolist() if i.filename.startswith(pre) and not i.is_dir()}
    if 'content.json' not in files: raise PackError('no content.json in ' + src)
    try: p = json.loads(files['content.json'].decode('utf-8'))
    except ValueError: raise PackError('content.json is not valid JSON')
    return check_pack(p), files


def install_pack(game, src):
    p, files = read_source(src); _sync(game, p['id'], p); dst = os.path.join(packs_dir(game), p['id'])
    if os.path.abspath(src) != os.path.abspath(dst): shutil.rmtree(dst, ignore_errors=True)
    for f, data in files.items():
        inner = f[6:] if f.startswith('files/') else None
        if not (f == 'content.json' or (inner and own_file(p, inner)) or re.fullmatch(r'src/[\w.-]+\.json', f)): continue
        for q in [os.path.join(dst, *f.split('/'))] + ([os.path.join(game, *inner.split('/'))] if inner else []):
            os.makedirs(os.path.dirname(q), exist_ok=True)
            with open(q, 'wb') as h: h.write(data)
    return p


def remove_pack(game, pid):
    dst = os.path.join(packs_dir(game), pid)
    if not re.fullmatch(r'[a-z][a-z0-9_]{0,30}', pid) or not os.path.isdir(dst): raise PackError('no such pack: ' + pid)
    p, files = read_source(dst); _sync(game, pid)
    for f in files:
        if f.startswith('files/') and own_file(p, f[6:]) and os.path.exists(os.path.join(game, *f[6:].split('/'))): os.remove(os.path.join(game, *f[6:].split('/')))
    shutil.rmtree(dst); return p


def list_packs(game):
    out = []
    for n in sorted(os.listdir(packs_dir(game))) if os.path.isdir(packs_dir(game)) else []:
        try: out.append(read_source(os.path.join(packs_dir(game), n))[0])
        except PackError: pass
    return out


if __name__ == '__main__':
    a = sys.argv[1:]; sys.path.insert(0, HERE)
    if len(a) < 2 or a[1] not in ('list', 'install', 'remove') or (a[1] != 'list' and len(a) != 3): sys.exit(__doc__)
    if not os.path.exists(os.path.join(a[0], 'data', 'system', 'funkeys.rdf')): sys.exit('not the game folder: ' + a[0])
    try:
        if a[1] == 'list':
            for p in list_packs(a[0]): print('%-24s %s %s: %d Funkeys, %d items' % (p['id'], p.get('name', ''), p.get('version', ''), len(p['funkeys']), len(p['items'])))
        else: p = install_pack(a[0], a[2]) if a[1] == 'install' else remove_pack(a[0], a[2]); print(('installed ' if a[1] == 'install' else 'removed ') + p['id'] + '. Restart the game.')
    except PackError as e: sys.exit(str(e))
