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
check('the player is logged in automatically with the profile name', 'ModAPI.net.autoLogin();' in core and '_level0.User.sName, password: "local", guest: 0' in core)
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
print('\n%d passed, %d failed' % (ok, fail)); sys.exit(1 if fail else 0)
