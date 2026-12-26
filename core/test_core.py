"""Checks of the core that need no game files: py core/test_core.py"""
import glob, json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import modc, content, swfcheck

ok = fail = 0
def check(name, cond, extra=''):
    global ok, fail
    if cond: ok += 1; print('  ok  ', name)
    else: fail += 1; print('  FAIL', name, str(extra)[:300])

print('core sources compile')
for f in ('core.as', 'ui_base.as', 'ui_widgets.as'):
    try: b = modc.compile_source(open(os.path.join(HERE, 'src', f), encoding='utf-8').read()); err = ''
    except Exception as e: b = None; err = e
    check(f, b, err)
core = open(os.path.join(HERE, 'src', 'core.as'), encoding='utf-8').read()
print('ModAPI.net and promo codes')
for name in ('net.send', 'net.on', 'net.online', 'net.incoming', 'net.tick', 'addCode', 'hasCode', 'codeUsed', 'redeem'):
    check('ModAPI.%s is defined' % name, re.search(r'ModAPI\.%s\s*=' % re.escape(name), core) is not None)
check('the net hook runs every frame until it is installed', 'ModAPI.net.tick();' in core)
check('core emits the "net" event', 'ModAPI.emit("net")' in core)
check('the player is logged in automatically with the profile name', 'ModAPI.net.autoLogin();' in core and '_level0.User.sName, password: ModAPI.net.key(), guest: 0' in core)
check('the profile stays a local save during an automatic session', 'ModAPI.net.localSave(cu, "checkProfileUser")' in core and 'ModAPI.net.localSave(_level0, "userLogout")' in core)
check('the unique name question is skipped at login', 'type == "web_registration" && ce.method == "localLogin"' in core)
check('every familiar brings its keystone in Angus Manor', 'u.setArtefact("keystone", id' in core and 'ModAPI.keystones.tick();' in core)
print('content.json')
ids = content.item_ids()
check('item ids load', '61d' in ids and len(ids) > 500)
check('good file passes', content.validate({'codes': [{'code': 'A b', 'coins': 5, 'items': ['61d:2']}]}) == [])
check('unknown item fails', content.validate({'codes': [{'code': 'a', 'items': ['9999z']}]}) != [])
check('generated code compiles', modc.compile_source('ModAPI.register({ name: "x", version: "1.0.0" });' + content.to_as({'codes': [{'code': 'A b', 'coins': 5, 'items': ['61d:2']}]})))
print('files')
for f in sorted(glob.glob(os.path.join(HERE, '*.py'))):
    if os.path.basename(f) == 'test_core.py': continue
    t = open(f, encoding='utf-8').read()
    check('%s: plain script (no interpreter line, no environment setup)' % os.path.basename(f), not t.startswith('#' + '!') and ('ve' + 'nv') not in t.lower())

print('packs (content.py)')
import json as _j, tempfile as _t, zipfile as _z
import rdf as _r
g = _t.mkdtemp(); sysd = os.path.join(g, 'data', 'system'); os.makedirs(sysd)
BASE = {'funkeys': '<funkeys>\r\n  <funkey series="1" id="00000047" url="scratch.swf" rarity="0" name="Scratch"/>\r\n</funkeys>', 'items': '<items>\r\n  <item id="1a" type="0"/>\r\n</items>', 'messages': '<messages><message id="x" txt="y"/></messages>',
        'zones': '<zones><zone id="city"><access><funkey id="00000047"/></access></zone></zones>', 'games': '<games><game id="1"><access><funkey id="00000047"/></access></game></games>', 'gamerooms': '<gamerooms/>',
        'marts': '<marts>\r\n  <mart id="2" url="scratch.swf" show-items="19" currency="coins"><access><funkey id="00000047"/></access><items><item id="1a"/></items></mart>\r\n</marts>'}
for n in BASE: open(os.path.join(sysd, n + '.rdf'), 'wb').write(_r.encode(BASE[n]))
R = lambda n: _r.decode(open(os.path.join(sysd, n + '.rdf'), 'rb').read())
PK = {'id': 'tp', 'name': 'T', 'version': '1.0.0', 'funkeys': [{'id': '0F000001', 'name': 'A "b" <c>', 'url': 'tp_a.swf', 'series': '1', 'rarity': 0, 'like': '00000047'}],
      'items': [{'id': '12345', 'name': 'Lamp', 'type': '8', 'loc': 'floor', 'cost': 5, 'rarity': 0, 'file': '12345.swf', 'icon': '12345_i.swf', 'ox': 0, 'oy': 0, 'busy': '', 'on_items': False, 'area': '0:0', 'variants': ['x', 'y'], 'shops': ['2']}], 'shop': {'id': '300', 'name': 'S', 'look': 'bluemart.swf'}}
def zpack(p, extra=()):
    f = os.path.join(g, 'p.zip')
    with _z.ZipFile(f, 'w') as z:
        z.writestr('tp/content.json', _j.dumps(p))
        for n in ('funkeys/tp_a.swf', 'items/12345.swf', 'items/12345_i.swf') + tuple(extra): z.writestr('tp/files/' + n, 'data')
    return f
content.install_pack(g, zpack(PK, ('funkeys/scratch.swf', '../../evil.swf', 'zones/tp_x.exe')))
check('rows added, names escaped', R('funkeys').count('mod="tp"') == 1 and '&quot;b&quot; &lt;c&gt;' in R('funkeys') and R('items').count('mod="tp"') == 2 and 'no_busy="1"' in R('items'))
check('same access as the model, more things in the shop, own shop', all('0F000001' in R(n) for n in ('zones', 'games', 'marts')) and 'show-items="21"' in R('marts') and 'id="300"' in R('marts') and 'mart_300' in R('messages'))
check('files copied, none outside the names of the pack', os.path.exists(os.path.join(g, 'funkeys', 'tp_a.swf')) and not os.path.exists(os.path.join(g, 'funkeys', 'scratch.swf')) and not any('evil' in f or f.endswith('.exe') for _, _, fs in os.walk(g) for f in fs))
one = {n: R(n) for n in BASE}; content.install_pack(g, zpack(PK)); check('installing twice changes nothing', one == {n: R(n) for n in BASE})
other = _j.loads(_j.dumps(PK)); other['id'] = 'zz'
try: content.install_pack(g, zpack(other)); good = False
except content.PackError: good = one == {n: R(n) for n in BASE}
check('an id already used is refused, nothing written', good)
for k, v in (('id', '../x'), ('funkeys', [{'id': 'zz'}]), ('items', 5)):
    try: content.check_pack({**PK, k: v}); good = False
    except content.PackError: good = True
    check('damaged pack refused: ' + k, good)
cr = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(content.__file__))), 'packs', 'cutting_room'); keep = {n: R(n) for n in BASE}; q = content.install_pack(g, cr); sells = q['shop']['sells']
check('cutting room: Bandit, the trees, a shop that sells items the game already has', R('funkeys').count('mod="cutting_room"') == 3 and R('items').count('mod="cutting_room"') == 2 and all('<item id="%s"/>' % x in R('marts') for x in sells) and all(os.path.splitext(f)[1] == '.json' for f in os.listdir(cr)))
content.remove_pack(g, 'cutting_room'); check('and back', keep == {n: R(n) for n in BASE})
content.remove_pack(g, 'tp'); check('removing gives back the same data', {n: R(n) for n in BASE} == BASE and not os.path.exists(os.path.join(g, 'items', '12345.swf')))

print('cribs of the demo')
import random, zlib, demo_cribs
def deflate(b, *a): z = zlib.compressobj(9, zlib.DEFLATED, -15, *a); return z.compress(b) + z.flush()
rnd = random.Random(1); text = b''.join(rnd.choice([b'funkey ', b'crib ', b'town, ', bytes([rnd.randrange(256)])]) for _ in range(9000))
check('inflate: own and fixed codes', demo_cribs.nsis_inflate(deflate(text)) == text and demo_cribs.nsis_inflate(deflate(text, 9, zlib.Z_FIXED)) == text)
raw = bytes(range(256)); check('inflate: stored block without its check', demo_cribs.nsis_inflate(b'\0' + (256).to_bytes(2, 'little') + raw + deflate(text)) == raw + text)
jpg = b'\xff\xd8' + b'\xff\xe0\0\4ab' + b'\xff\xda\0\2data'; check('notes added to a picture are ignored', demo_cribs.plain(jpg[:8] + b'\xff\xeb\0\5abc' + jpg[8:]) == jpg == demo_cribs.plain(jpg))
try: demo_cribs.edit(g, os.path.join(HERE, 'src')); good = False
except (ValueError, OSError): good = True
check('another folder is refused', good)

print('\n%d passed, %d failed' % (ok, fail)); sys.exit(1 if fail else 0)
