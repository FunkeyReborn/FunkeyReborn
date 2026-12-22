"""End-to-end test of host / join / dedicated server through the launcher: py test_launcher_mp.py (no game needed)"""
import os,subprocess,sys,time,json,urllib.request,tempfile,shutil,socket
R=os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..'))
sys.path.insert(0,R+'/server'); import mpnet
def mk():
    d=tempfile.mkdtemp(); open(d+'/Main.swf','wb').write(b'x'); os.makedirs(d+'/mods',exist_ok=True); open(d+'/mods/mods.txt','w').write('#\n'); open(d+'/Main.swf.orig','wb').write(b'x'); return d
def free():
    s=socket.socket(); s.bind(('',0)); p=s.getsockname()[1]; s.close(); return p
def get(u,data=None):
    return json.loads(urllib.request.urlopen(urllib.request.Request(u,data=json.dumps(data).encode() if data is not None else None),timeout=5).read())
env=dict(os.environ,PYTHONIOENCODING='utf-8')
ok=True
def chk(n,c): 
    global ok; print(('ok  ' if c else 'FAIL'),n); ok&=bool(c)
# dedicated server
g1=mk(); mp=free()
srv=subprocess.Popen([sys.executable,R+'/launcher/launcher.py',g1,'--server','--mp-port',str(mp),'--password','pw1','--name','Dedie'],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True,env=env)
time.sleep(1.5)
_,i=mpnet.connect('127.0.0.1',mp,query=True); chk('dedicated answers',i['name']=='Dedie' and i['password'])
srv.stdin.write('info\nstop\n'); srv.stdin.flush(); out=srv.communicate(timeout=10)[0]; chk('console + stop',srv.returncode==0 and 'Dedie' in out)
# host + join through launchers (HTTP side)
g2=mk(); g3=mk(); hp,jp,mp2=free(),free(),free()
H=subprocess.Popen([sys.executable,R+'/launcher/launcher.py',g2,'--no-window','--no-as3','--host','--mp-port',str(mp2),'--password','x','--port',str(hp)],stdout=subprocess.PIPE,text=True,env=env)
J=subprocess.Popen([sys.executable,R+'/launcher/launcher.py',g3,'--no-window','--no-as3','--menu','--port',str(jp)],stdout=subprocess.PIPE,text=True,env=env)
time.sleep(2.5)
try:
    st=get('http://127.0.0.1:%d/__mp/status'%hp); chk('host status',st['mode']=='host' and st['server']['port']==mp2)
    r=get('http://127.0.0.1:%d/__mp/join'%jp,{'address':'127.0.0.1:%d'%mp2,'password':'bad'}) 
    chk('menu join: wrong password refused', (not r['ok']) and r['error']=='password')
    r=get('http://127.0.0.1:%d/__mp/query'%jp,{'address':'127.0.0.1:%d'%mp2}); chk('menu query',r['ok'] and r['info']['password'])
    r=get('http://127.0.0.1:%d/__mp/join'%jp,{'address':'127.0.0.1:%d'%mp2,'password':'x'}); chk('menu join',r['ok'])
    r=get('http://127.0.0.1:%d/__mp/join'%jp,{'address':'127.0.0.1:1','password':''}); chk('unreachable reported',not r['ok'] and r['error']=='unreachable')
    # websocket client against the joiner's /ws -> must reach the host's hub (re-select valid join)
    get('http://127.0.0.1:%d/__mp/join'%jp,{'address':'127.0.0.1:%d'%mp2,'password':'x'})
    import base64,struct
    s=socket.create_connection(('127.0.0.1',jp)); s.sendall(b'GET /ws HTTP/1.1\r\nHost: x\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Key: dGhlIHNhbXBsZSBub25jZQ==\r\nSec-WebSocket-Version: 13\r\n\r\n')
    time.sleep(0.5); s.recv(1024)
    def frame(b):
        m=os.urandom(4); return bytes([0x82,0x80|len(b)])+m+bytes(c^m[i&3] for i,c in enumerate(b))
    s.sendall(frame(b'<u_reg l="Zed" p="pw" sq="q" a="a"/>\0')); s.settimeout(3); d=s.recv(1024)
    chk('game traffic reaches the host through the joiner',b'u_reg' in d and b'r="0"' in d)
    time.sleep(0.3); pl=get('http://127.0.0.1:%d/__mp/status'%hp)
    s.sendall(frame(b'<a_lru n="Zed" p="pw"/>\0')); s.recv(1024); time.sleep(0.3)
    pl=get('http://127.0.0.1:%d/__mp/status'%hp); chk('host sees remote player',[p['name'] for p in pl['players']]==['Zed'] and pl['players'][0]['remote'])
    # redirect to menu
    class NR(urllib.request.HTTPRedirectHandler):
        def redirect_request(*a,**k): return None
    try: urllib.request.build_opener(NR).open('http://127.0.0.1:%d/'%jp)
    except Exception as e: pass
    chk('menu page serves',b'FunkeyReborn' in urllib.request.urlopen('http://127.0.0.1:%d/menu'%jp).read())
finally:
    for p in (H,J): p.terminate()
    for d in (g1,g2,g3): shutil.rmtree(d,ignore_errors=True)

# ---- default destination saved in data/mp/connect.json (no menu needed)
ok2 = True
def chk2(n, c):
    global ok2; print(('ok  ' if c else 'FAIL'), n); ok2 &= bool(c)
gh = mk(); gj = mk(); gf = mk(); p_h, p_j, p_f, mp3 = free(), free(), free(), free()
os.makedirs(gh + '/data/mp'); os.makedirs(gj + '/data/mp'); os.makedirs(gf + '/data/mp')
gold = mk(); os.makedirs(gold + '/data/mp'); p_o = free()
json.dump({'host': True, 'host_name': 'Old', 'host_port': free()}, open(gold + '/data/mp/connect.json', 'w'))      # an old saved "host" must be ignored
json.dump({'server': '127.0.0.1:%d' % mp3, 'password': ''}, open(gj + '/data/mp/connect.json', 'w'))
json.dump({'server': '127.0.0.1:1', 'password': ''}, open(gf + '/data/mp/connect.json', 'w'))
def _launch(g, p, *extra): return subprocess.Popen([sys.executable, R + '/launcher/launcher.py', g, '--no-window', '--no-as3', '--port', str(p)] + list(extra), stdout=subprocess.PIPE, text=True, env=env)
def _wait(p):
    for _ in range(150):
        try: get('http://127.0.0.1:%d/__mp/status' % p); return
        except Exception: time.sleep(0.2)
A = [_launch(gh, p_h, '--host', '--mp-port', str(mp3), '--name', 'Saved')]; _wait(p_h)               # the host first: the other launchers join it as they start
A += [_launch(gj, p_j), _launch(gf, p_f), _launch(gold, p_o)]; _wait(p_j); _wait(p_f); _wait(p_o)
time.sleep(1)
try:
    chk2('--host (developer flag) starts hosting', get('http://127.0.0.1:%d/__mp/status' % p_h)['server']['name'] == 'Saved')
    chk2('saved server -> joins it', get('http://127.0.0.1:%d/__mp/status' % p_j)['mode'] == 'join')
    f = get('http://127.0.0.1:%d/__mp/status' % p_f); chk2('unreachable saved server -> local fallback + error', f['mode'] == 'single' and f['error'] == 'unreachable')
    chk2('switch back to local is saved', get('http://127.0.0.1:%d/__mp/single' % p_j, {})['ok'] and json.load(open(gj + '/data/mp/connect.json'))['server'] == 'local')
    chk2('an old saved "host" in connect.json is ignored: always the local server', get('http://127.0.0.1:%d/__mp/status' % p_o)['mode'] == 'single' and 'server' not in get('http://127.0.0.1:%d/__mp/status' % p_o))
    chk2('the panel cannot start hosting any more', get('http://127.0.0.1:%d/__mp/host' % p_j, {'name': 'x'}).get('ok') is False)
finally:
    for p in A: p.terminate()
    for d in (gh, gj, gf, gold): shutil.rmtree(d, ignore_errors=True)
print('ALL OK' if ok2 else 'FAILURES'); sys.exit(0 if ok and ok2 else 1)
