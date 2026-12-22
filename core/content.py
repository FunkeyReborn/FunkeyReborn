"""content.json: mod content without code.  A mod folder may hold a content.json next to its .as file:

    {"codes": [ {"code": "HELLO", "coins": 50, "items": ["61d", "78c:2"]} ]}

`validate` returns a list of problems (empty = fine), `to_as` returns the ActionScript appended to the mod at build time.
"""
import json, os, re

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
