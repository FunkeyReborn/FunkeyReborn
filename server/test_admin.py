"""The admin panel of the local server (no password, a key that works once): py server/test_admin.py"""
import http.client, json, os, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import adminpanel, mpnet, mpserver
bad = 0
def check(what, ok, info=''):
    global bad
    print(('  ok   ' if ok else '  FAIL ') + what + ('' if ok else '   ' + repr(info)[:300])); bad += not ok

d = tempfile.mkdtemp(); hub = mpserver.Hub(d, log=lambda *a: None); hub.auto_register = True
cfg = mpnet.ServerConfig(os.path.join(d, 'server.json')); p = adminpanel.Panel(hub, adminpanel.LocalNet(hub, cfg), adminpanel.RingLog(lambda *a: None), port=0, local=True).start()
def call(method, path, body=None, cookie='', host=None):
    c = http.client.HTTPConnection('127.0.0.1', p.port, timeout=5); h = {'Cookie': cookie, 'X-Funkey-Admin': '1'}
    if host: h['Host'] = host
    c.request(method, path, json.dumps(body) if body is not None else None, h); r = c.getresponse(); b = r.read(); k = (r.getheader('Set-Cookie') or '').split(';')[0]; c.close()
    try: return r.status, json.loads(b), k
    except ValueError: return r.status, b.decode(), k
s = hub.new_session(lambda b: None, 'test'); s.feed(b'<a_lru n="Leo" p="local"/>\0')
check('nothing without a key', call('GET', '/api/state')[0] == 401 and call('GET', '/?k=nope')[2] == '')
check('no password login', call('POST', '/api/login', {'password': ''})[0] == 400)
key = p.key(); st, _, cookie = call('GET', '/?k=' + key); check('the key opens the panel', st == 302 and cookie.startswith('fklocal='))
check('only once', call('GET', '/?k=' + key)[2] == ''); check('another host name is refused', call('GET', '/', host='evil.example')[0] == 403)
st, x, _ = call('GET', '/api/state', cookie=cookie); check('state', st == 200 and x['local'] and [q['name'] for q in x['players']] == ['Leo'] and not x['addresses'], x)
check('the page knows', 'LOCAL="1"' in call('GET', '/')[1])
check('actions of a public server are not there', all(call('POST', '/api/' + a, {}, cookie)[0] == 404 for a in ('stop', 'ban', 'kick', 'settings', 'admin_password')))
uid = x['players'][0]['id']; check('an account that plays is kept', x['players'][0]['guest'] or call('POST', '/api/account_delete', {'id': uid}, cookie)[0] == 400)
hub.drop(s); g = x['games'][0]; v = g['values'][0]
check('mini-game', call('POST', '/api/game', {'id': g['id'], 'values': {v['key']: v['max']}}, cookie)[0] == 200 and getattr(hub.games[g['id']], v['key']) == v['max'])
check('kept', mpnet.ServerConfig(cfg.path)['games'] == {g['id']: {v['key']: v['max']}})
p.stop(); print('ALL OK' if not bad else '%d FAILED' % bad); sys.exit(bool(bad))
