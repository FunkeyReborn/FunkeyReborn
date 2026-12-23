"""py launcher/test_lang.py   (no game needed)"""
import json, os, re, shutil, sys, tempfile
import xml.etree.ElementTree as ET
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, '..', 'core')]
import lang, rdf, old_city
bad = 0
def ok(c, t):
    global bad
    print('  ok  ' if c else '  FAILED', t); bad += not c

g = tempfile.mkdtemp()
try:
    os.makedirs(os.path.join(g, 'data', 'lang')); L = lang.Lang(g, lambda *a: None)
    src = '<m><message id="a" txt="Red  Rug"/><message id="b" txt="50 &amp; &lt;b&gt;x"/><message id="c" kind="Red Rug" txt="nothing"/></m>'
    ok(L.code == 'en' and L.apply('messages', src) == src, 'English: the data is not touched')
    k = lang.key
    with open(os.path.join(g, 'data', 'lang', 'fr.txt'), 'w', encoding='utf-8') as f: f.write('%s\tTapis "é" & <b>\n%s\tun¶deux\nnot a line\n' % (k('RED RUG'), k('50 & <b>x')))
    ok(L.choose('fr') and not L.choose('zz') and not L.choose('../x'), 'only languages that are there')
    out = L.apply('messages', src); x = ET.fromstring(out)
    ok([m.get('txt') for m in x] == ['Tapis "é" & <b>', x[1].get('txt'), 'nothing'] and '\r\n' in out and 'kind="Red Rug"' in out, 'texts replaced and escaped, ids kept, the rest in English')
    ok(lang.Lang(g, lambda *a: None).code == 'fr' and json.load(open(os.path.join(g, 'data', 'lang.json')))['lang'] == 'fr', 'the choice is kept')
    ok(L.apply('games', '<games><game name="Red Rug"><txt>Red Rug</txt><url>Red Rug</url></game></games>').count('Tapis') == 2, 'names and descriptions, not the files')
finally: shutil.rmtree(g)

for p in sorted(os.listdir(os.path.join(HERE, '..', 'lang'))):
    if not re.fullmatch(r'[a-z]{2}\.txt', p): continue
    lines = open(os.path.join(HERE, '..', 'lang', p), encoding='utf-8').read().splitlines(); keys = [l.split('\t')[0] for l in lines]
    ok(all(re.fullmatch(r'[0-9a-f]{10}\t\S.*', l) for l in lines) and len(set(keys)) == len(keys), '%s: %d texts, no key twice' % (p, len(lines)))
    try: ''.join(lines).encode('cp1252'); ok(True, p + ': the font of the game has every letter')
    except UnicodeEncodeError as e: print(repr(e.object[e.start:e.end])); ok(False, p + ': the font of the game has every letter')

plan = json.load(open(old_city.PLAN, encoding='utf-8'))
city = '<zone id="city"><henchman id="h"/><layout path="city_map/"><grid><busy>1:1,2:2</busy></grid></layout><objects>' + ''.join(
    '<object type="decor" url="%s" x="%s" y="%s" offsetx="0" offsety="0" busy="0:0"/>' % tuple(o['from']) for o in plan['objects'] if 'from' in o) + '</objects></zone>'
z = ET.fromstring(old_city.make(city, plan))
ok(z.get('id') == 'city07' and len(z.find('objects')) == len(plan['objects']) and '1:1' in z.find('layout/grid/busy').text, 'old Funkeystown: %d objects' % len(plan['objects']))
print('ALL OK' if not bad else '%d FAILED' % bad); sys.exit(bool(bad))
