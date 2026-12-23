"""U.B. Funkeys on Ruffle: a small local server that plays the role of OpenFK, plus an app window.

    py launcher.py [<Game folder>] [--size 1600x900 | --maximized] [--port N] [--no-window] [--browser <exe>]

 - serves the game files (Game\\ with your mods and HD images) and Ruffle (downloaded once into .\\ruffle)
 - answers the game's FSCommands like OpenFK does: load / save (real files in Game\\data, RDF format), createuser,
   loaded, checkupdate, ... Saves keep a <file>.rdf.bak of the version before the first save of the session.
 - reads the real U.B. Funkeys USB hub when one is plugged in (hub.py, docs/HUB.md; --no-hub turns it off)
 - opens Edge/Chrome in "app" mode (own profile in .\\profile) and stops when the window is closed.
AS3 part (Paradox Green mini games, user levels): handled by a second hidden player + LocalConnection relay (docs/07-as3-bridge.md); --no-as3 turns it off.
"""
import os, sys, json, re, time, threading, http.server, subprocess, tarfile, io, urllib.request, shutil, mimetypes, socket, base64, hashlib, struct
import xml.etree.ElementTree as ET
from urllib.parse import unquote

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'core'))      # rdf codec
sys.path.insert(0, os.path.join(HERE, '..', 'server'))    # local multiplayer server
import rdf
import mpserver, mpnet, fkplugins
import hub

RUFFLE_URL = 'https://registry.npmjs.org/@ruffle-rs/ruffle/-/ruffle-0.8.0.tgz'
args = [a for a in sys.argv[1:]]
def opt(name, default=None, flag=False):
    if name in args:
        i = args.index(name); args.pop(i)
        if flag: return True
        return args.pop(i)
    return False if flag else default
NO_WINDOW = opt('--no-window', flag=True); MAXIMIZED = opt('--maximized', flag=True)
opt('--as3', flag=True); AS3 = not opt('--no-as3', flag=True); MP = not opt('--no-mp', flag=True); MPDEBUG = opt('--mp-debug', flag=True)     # the AS3 bridge is on by default
MPHOST = opt('--host', flag=True); MPJOIN = opt('--join', None); MPPW = opt('--password', None); MPNAME = opt('--name', None); MPMAX = opt('--max-players', None)
MPPORT = opt('--mp-port', None); DEDICATED = opt('--server', flag=True); USBHUB = not opt('--no-hub', flag=True); MENU = opt('--menu', flag=True)
RENDERER = opt('--renderer', None); QUALITY = opt('--quality', None); SIZE = opt('--size', None); PORT = int(opt('--port', '8765')); BROWSER = opt('--browser', None)
LAUNCHER_ID = os.urandom(8).hex()        # a server recognizes the connections of one player by it
GAME = os.path.abspath(args[0] if args else os.environ.get('FK_GAME') or os.path.join(HERE, '..', '..'))   # FunkeyReborn\launcher -> game folder
RUF = os.path.join(HERE, 'ruffle'); WEB = os.path.join(HERE, 'web')
LOG = open(os.path.join(HERE, 'launcher.log'), 'a', encoding='utf-8', errors='replace')
LOCK = threading.Lock(); BACKED = set(); STATE = {'ping': 0.0, 'seen': False, 'stop': False}
MPS = {'mode': 'single', 'net': None, 'join': None, 'cfg': None, 'error': ''}      # multiplayer: single | host | join

def log(*a):
    LOG.write(time.strftime('%H:%M:%S ') + ' '.join(str(x) for x in a) + '\n'); LOG.flush()

# ------------------------------------------------------------------ files
def ifind(root, rel):
    """case-insensitive lookup that never leaves `root`"""
    p = root
    for part in rel.replace('\\', '/').split('/'):
        if part in ('', '.'): continue
        if part == '..': return None
        q = os.path.join(p, part)
        if not os.path.exists(q):
            try: names = os.listdir(p)
            except OSError: return None
            hit = [n for n in names if n.lower() == part.lower()]
            if not hit: return None
            q = os.path.join(p, hit[0])
        p = q
    return p if os.path.isfile(p) else None

def ensure_ruffle():
    if os.path.exists(os.path.join(RUF, 'ruffle.js')): return
    print('Downloading Ruffle (10 MB, one time)...', flush=True)
    data = urllib.request.urlopen(RUFFLE_URL, timeout=120).read()
    os.makedirs(RUF, exist_ok=True)
    with tarfile.open(fileobj=io.BytesIO(data), mode='r:gz') as t:
        for m in t.getmembers():
            if m.isfile() and m.name.startswith('package/'):
                rel = m.name[len('package/'):]
                if '..' in rel: continue
                dst = os.path.join(RUF, rel); os.makedirs(os.path.dirname(dst), exist_ok=True)
                with open(dst, 'wb') as f: f.write(t.extractfile(m).read())
    if not os.path.exists(os.path.join(RUF, 'ruffle.js')): sys.exit('Ruffle not found after download')

# ------------------------------------------------------------------ host protocol (what OpenFK does)
def safe(part):
    part = str(part)
    if not part or '..' in part or '/' in part or '\\' in part or ':' in part: raise ValueError('bad name ' + part)
    return part

def data_path(name, section, ext):
    return os.path.join(GAME, 'data', safe(name), safe(section) + ext)

def read_rdf(path):
    b = open(path, 'rb').read()
    return rdf.decode(b)

def load_cmd(section, name):
    try:
        p = data_path(name, section, '.rdf')
        if os.path.exists(p): data = read_rdf(p)
        else:
            px = data_path(name, section, '.xml'); data = open(px, 'r', encoding='latin-1').read()
        data = re.sub(r'^\s*<\?xml[^>]*\?>', '', data)
        return '<commands><load section="%s" name="%s" result="0" reason="">%s</load></commands>' % (section, name, data)
    except Exception as e:
        log('load failed', name, section, repr(e))
        return '<commands><load section="%s" name="%s" result="1" reason="Error loading file!" /></commands>' % (section, name)

def write_rdf(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with LOCK:
        if os.path.exists(path) and path not in BACKED:
            shutil.copy2(path, path + '.bak'); BACKED.add(path)
        tmp = path + '.tmp'
        open(tmp, 'wb').write(rdf.encode(text.encode('latin-1', 'replace').decode('latin-1')))
        os.replace(tmp, path)

def save_cmd(section, name, raw):
    root = ET.fromstring(raw)
    kids = list(root)
    if not kids: raise ValueError('empty save')
    write_rdf(data_path(name, section, '.rdf'), ET.tostring(kids[0], encoding='unicode'))
    log('saved', name, section)

def create_user(hinta, hintq, savepassword, password, name):
    p = data_path('system', 'users', '.rdf')
    cur = read_rdf(p) if os.path.exists(p) else '<users></users>'
    cur = re.sub(r'^\s*<\?xml[^>]*\?>', '', cur)
    def q(s): return str(s).replace('&', '&amp;').replace('"', '&quot;').replace('<', '&lt;')
    new = cur.replace('</users>', '') + '<user gname="%s" hinta="%s" hintq="%s" savepassword="%s" password="%s" name="%s" /></users>' % (q(name), q(hinta), q(hintq), q(savepassword), q(password), q(name))
    write_rdf(p, new); log('user added', name)

def save_snapshot(b64):
    """last picture of an AS3 mini-game, shown behind its result (the wrapper waits for the answer before it shows the result)"""
    try:
        d = base64.b64decode(b64)
        if d[:2] != b'\xff\xd8': return False
        p = os.path.join(GAME, 'misc', 'tmp', 'gosnapshot.jpg'); os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, 'wb') as f: f.write(d)
        return True
    except (OSError, ValueError) as e:
        log('snapshot not saved', repr(e)); return False

def host(cmd, argstr):
    """-> (messages for _level0.msg, js action)"""
    out = []; js = None
    argstr = argstr.replace('\0', '')
    try: root = ET.fromstring(argstr)
    except Exception as e:
        log('unparsable message', repr(e), argstr[:200]); return out, js
    cmds = list(root) if root.tag == 'commands' else [root]
    for c in cmds:
        params = list(c.attrib.values())
        for d in c.iter():
            if d is not c: params += list(d.attrib.values())
        tag = c.tag
        if tag not in ('log', 'staticstorage'): log('cmd', tag, ' '.join(params)[:120])
        try:
            if tag == 'load': out.append(load_cmd(params[0], params[1]))
            elif tag == 'save': save_cmd(params[0], params[1], ET.tostring(c, encoding='unicode'))
            elif tag == 'createuser': create_user(*params[:5])
            elif tag == 'loaded': out.append('<bitybyte id="FFFFFFF000000000" />')
            elif tag == 'checkupdate': out.append('<checkupdate result="0" reason="Everything is up to date." />')
            elif tag == 'loadupdate': out.append('<loadupdate result="0" reason="good" />')
            elif tag == 'checktrunkupdate': out.append('<checktrunkupdate result="0" reason="Everything is up to date." />')
            elif tag == 'fullscreen': js = 'fullscreen' if params and params[0] == '1' else 'windowed'
            elif tag == 'radicaclose': js = 'close'; STATE['stop'] = True
            elif tag == 'as3_load' and not AS3: out.append('<leavegame />'); log('AS3 part is off (--no-as3): sent <leavegame />')
            elif tag == 'as3_load': out += ['<getstaticdata />', '<getgamedata />', '<getugsettings />']; js = 'as3_show'     # same answers as OpenFK
            elif tag == 'as3_close': js = 'as3_close'          # the game leaves by itself; no <leavegame /> as in OpenFK, it would also cancel "play again"
            elif tag == 'as3_setcurrentid': js = 'as3_hide'
            elif tag == 'save_jpeg': js = 'as3_jpeg_ok' if save_snapshot(c.get('str', '')) else 'as3_jpeg_failed'
            elif tag == 'as3_transit': out += [ET.tostring(x, encoding='unicode') for x in c]                 # AS3 wrapper -> game
            elif tag == 'log' and MPDEBUG: log('game', ' '.join(params)[:300])
            elif tag in ('log', 'staticstorage', 'netcommands', 'readytorecieve', 'readytoreceive'): pass
            else: log('unhandled command', tag)
        except Exception as e:
            log('command failed', tag, repr(e))
    return out, js

# ------------------------------------------------------------------ http
mimetypes.add_type('application/wasm', '.wasm'); mimetypes.add_type('application/javascript', '.js')
mimetypes.add_type('application/x-shockwave-flash', '.swf')


# ------------------------------------------------------------------ multiplayer (websocket <-> Arkone session)
HUB = None
# ------------------------------------------------------------------ multiplayer: host / join
def start_hosting(over=None, bind='0.0.0.0'):
    """open this game to other players on the network; `over` overrides server.json values for this run"""
    if MPS['net']: return MPS['net']
    cfg = mpnet.ServerConfig(os.path.join(HUB.dir, 'server.json'))
    for k, v in (over or {}).items():
        if v not in (None, ''): cfg[k] = v
    MPS['cfg'] = cfg
    net = mpnet.NetServer(HUB, cfg, log=log, bind=bind).start()
    MPS['net'] = net; MPS['mode'] = 'host'; return net

def conn_path(): return os.path.join(GAME, 'data', 'mp', 'connect.json')
def load_conn():
    """where the game connects: {"server": "local" | "ip:port", "password": ""}"""
    try:
        with open(conn_path(), encoding='utf-8') as f: d = json.load(f)
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError): return {}
def save_conn(**kw):
    d = load_conn(); d.update(kw)
    try:
        os.makedirs(os.path.dirname(conn_path()), exist_ok=True)
        with open(conn_path(), 'w', encoding='utf-8') as f: json.dump(d, f, indent=1)
    except OSError: pass
    return d

def apply_conn():
    """startup: use the saved destination; an unreachable server falls back to the local one (the saved choice is kept)"""
    c = load_conn(); srv = c.get('server') or 'local'
    if srv != 'local':
        try:
            h_, p_ = mpnet.parse_address(srv); sk, _ = mpnet.connect(h_, p_, c.get('password', ''), timeout=4, ident=LAUNCHER_ID); sk.close()
            MPS.update(mode='join', join=(h_, p_, c.get('password', '')), error=''); print('Online server: %s:%d' % (h_, p_), flush=True)
        except (mpnet.JoinError, ValueError) as e:
            MPS['error'] = getattr(e, 'reason', 'bad'); print('Server %s not available (%s): using the local server instead.' % (srv, MPS['error']), flush=True); log('mp: fallback to local', srv, MPS['error'])

def mp_status():
    net = MPS['net']
    d = {'mode': MPS['mode'], 'error': MPS['error'], 'ips': mpnet.local_ips()}
    if net: d.update({'server': net.info(), 'players': net.players()})
    if MPS['join']: d['join'] = {'host': MPS['join'][0], 'port': MPS['join'][1]}
    return d

def stop_hosting():
    if MPS['net']: MPS['net'].stop(); MPS['net'] = None
    if MPS['mode'] == 'host': MPS['mode'] = 'single'

def mp_action(act, b):
    """POST /__mp/<act>: the multiplayer panel (state, single, query, join); every choice is saved in data/mp/connect.json.
    Hosting for friends is FunkeyServer's job; --host / --server stay as undocumented developer flags (tests)."""
    try:
        if act == 'state':
            d = mp_status(); c = load_conn(); d['saved'] = {k: v for k, v in c.items() if k not in ('password', 'host_password')}; d['ok'] = True; return d
        if act == 'single':
            MPS.update(mode='host' if MPS['net'] else 'single', join=None, error=''); save_conn(server='local', password=''); return {'ok': True}
        if act == 'query':
            host, port = mpnet.parse_address(b.get('address', ''))
            _, info = mpnet.connect(host, port, '', query=True, timeout=4); return {'ok': True, 'info': info}
        if act == 'join':
            host, port = mpnet.parse_address(b.get('address', ''))
            sk, info = mpnet.connect(host, port, b.get('password', ''), timeout=5, ident=LAUNCHER_ID)       # a real handshake: wrong password / full / banned show up here
            sk.close(); stop_hosting()
            MPS.update(mode='join', join=(host, port, b.get('password', '')), error='')
            save_conn(server='%s:%d' % (host, port), password=b.get('password', '')); return {'ok': True, 'info': info}
        return {'ok': False, 'error': 'unknown'}
    except mpnet.JoinError as e: return {'ok': False, 'error': e.reason}
    except (ValueError, OSError) as e: return {'ok': False, 'error': 'bad' if isinstance(e, ValueError) else 'port', 'detail': str(e)}

def console_loop(net):
    """dedicated server: admin commands on stdin"""
    print('Type "help" for the admin commands, "stop" to shut the server down.', flush=True)
    try:
        for line in sys.stdin:
            if not line.strip(): continue
            r = net.command(line)
            if r == 'STOP': STATE['stop'] = True; break
            print(r, flush=True)
    except (EOFError, OSError, KeyboardInterrupt): pass

def make_hub():
    """the multiplayer hub + the server plugins: FunkeyReborn\\server_plugins, FunkeyReborn\\mods\\*\\server and Mods\\*\\server"""
    hub = mpserver.Hub(os.path.join(GAME, 'data', 'mp'), log=log, debug=MPDEBUG)
    hub.auto_register = not (DEDICATED or MPHOST)     # the built-in local server never asks for a registration
    fk = os.path.join(HERE, '..'); folders = [os.path.join(fk, 'server_plugins')]
    for base in (os.path.join(fk, 'mods'), os.path.join(GAME, 'Mods')):
        if os.path.isdir(base): folders += [os.path.join(base, d, 'server') for d in sorted(os.listdir(base))]
    fkplugins.load_plugins(hub, [os.path.abspath(f) for f in folders], os.path.join(GAME, 'data', 'mp', 'plugin_data'))
    return hub

def run_dedicated():
    global HUB
    os.makedirs(os.path.join(GAME, 'data', 'mp'), exist_ok=True)
    HUB = make_hub()
    net = start_hosting({'name': MPNAME, 'password': MPPW, 'max_players': int(MPMAX) if MPMAX else None, 'port': int(MPPORT) if MPPORT else None})
    i = net.info(); print('FunkeyReborn server "%s" is running.' % i['name'], flush=True)
    print('  Players join with:  ' + '   '.join('%s:%d' % (ip, net.port) for ip in mpnet.local_ips()), flush=True)
    print('  Password: ' + ('yes' if i['password'] else 'none') + '   Max players: %d   LAN discovery: %s' % (i['max'], 'on' if net.udp else 'off'), flush=True)
    print('  Settings file: ' + MPS['cfg'].path, flush=True)
    threading.Thread(target=console_loop, args=(net,), daemon=True).start()
    try:
        while not STATE['stop']: time.sleep(0.5)
    except KeyboardInterrupt: pass
    net.stop(); print('Server stopped.', flush=True)

def ws_serve(h):
    """Ruffle opens ws://<launcher>/ws for the game's XMLSocket (a1.mattel.com:80); bytes are the raw Arkone stream."""
    key = h.headers.get('Sec-WebSocket-Key', '')
    acc = base64.b64encode(hashlib.sha1((key + '258EAFA5-E914-47DA-95CA-C5AB0DC85B11').encode()).digest()).decode()
    h.send_response(101); h.send_header('Upgrade', 'websocket'); h.send_header('Connection', 'Upgrade'); h.send_header('Sec-WebSocket-Accept', acc); h.end_headers()
    sock = h.connection; sock.settimeout(None); lock = threading.Lock()
    def send_frame(op, data):
        n = len(data); hd = bytes([0x80 | op])
        hd += bytes([n]) if n < 126 else (b'\x7e' + struct.pack('>H', n) if n < 65536 else b'\x7f' + struct.pack('>Q', n))
        with lock: sock.sendall(hd + data)
    def out(b):
        try: send_frame(2, b)
        except Exception: pass
    remote = None; sess = None
    if MPS['mode'] == 'join':
        host, port, pw = MPS['join']
        try: remote, _ = mpnet.connect(host, port, pw, ident=LAUNCHER_ID); MPS['error'] = ''
        except mpnet.JoinError as e:
            MPS['error'] = e.reason; log('mp: join failed', host, port, e.reason)
            try: send_frame(8, struct.pack('>H', 1011) + e.reason.encode())
            except Exception: pass
            h.close_connection = True; return
        log('mp: joined', host, port)
        def pump():
            try:
                while True:
                    d = remote.recv(8192)
                    if not d: break
                    send_frame(2, d)
            except Exception: pass
            try: send_frame(8, struct.pack('>H', 1001))        # server went away: the game shows its disconnect screen
            except Exception: pass
        threading.Thread(target=pump, daemon=True).start()
        feed = remote.sendall
    else:
        sess = HUB.new_session(out, '%s:%s' % h.client_address[:2]); sess.ip = 'local'; log('mp: connection', sess.peer)
        feed = sess.feed
    def rd(n):
        b = b''
        while len(b) < n:
            c = sock.recv(n - len(b))
            if not c: raise EOFError
            b += c
        return b
    try:
        msg = b''
        while True:
            b1, b2 = rd(2); op = b1 & 15; n = b2 & 127
            if n == 126: n = struct.unpack('>H', rd(2))[0]
            elif n == 127: n = struct.unpack('>Q', rd(8))[0]
            mask = rd(4) if b2 & 128 else None
            d = rd(n)
            if mask: d = bytes(c ^ mask[i & 3] for i, c in enumerate(d))
            if op == 8: break
            if op == 9: send_frame(10, d); continue
            if op in (1, 2, 0):
                msg += d
                if b1 & 0x80: feed(msg); msg = b''
    except Exception as e:
        if MPDEBUG: log('mp: ws ended', repr(e))
    if remote is not None:
        try: remote.close()
        except OSError: pass
    if sess is not None: HUB.drop(sess)
    h.close_connection = True

class Handler(http.server.SimpleHTTPRequestHandler):
    def translate_path(s, path):
        rel = unquote(path.split('?')[0].split('#')[0])
        if rel in ('/', '/index.html'): return os.path.join(WEB, 'index.html')
        if rel in ('/as3shell.swf', '/lcrelay.swf', '/icon.png'): return os.path.join(WEB, rel[1:])
        if rel.startswith('/__ruffle/'): return ifind(RUF, rel[len('/__ruffle/'):]) or os.path.join(RUF, '_missing_')
        r = rel.lstrip('/')
        if r.lower() == 'mods/rufflehost.swf': return os.path.join(WEB, 'rufflehost.swf')
        hit = ifind(GAME, r)
        if hit: return hit
        ph = os.environ.get('FK_PLACEHOLDERS')          # test benches only: stand-ins for assets missing in a partial copy
        if ph:
            low = r.lower()
            if re.match(r'.*_map/\d+_\d+\.jpg$', low): return os.path.join(ph, 'tile.jpg')
            if low.endswith('.png'): return os.path.join(ph, 'ph.png')
            if low.endswith(('.jpg', '.jpeg')): return os.path.join(ph, 'ph.jpg')
            if low.endswith('.swf'): return os.path.join(ph, 'ph.swf')
        return os.path.join(GAME, '_missing_', r.replace('..', ''))
    def do_GET(s):
        p0 = s.path.split('?')[0]
        if p0 in ('/menu', '/menu.html'): return s.send_file(os.path.join(WEB, 'multiplayer.html'), 'text/html; charset=utf-8')
        if p0 == '/__hub':                                 # the page waits here for the next change on the USB hub
            m = re.search(r'n=(\d+)', s.path); d = MPS.get('usb')
            return s.json(d.wait(int(m.group(1)) if m else 0) if d else {'n': 0, 'state': 'disabled', 'toy': '', 'id': '', 'linked': False})
        if p0 == '/__mp/discover': return s.json({'servers': mpnet.discover(1.2), 'ips': mpnet.local_ips(), 'mode': MPS['mode']})
        if p0 == '/__mp/status': return s.json(mp_status())
        if p0 == '/__mp/state': return s.json(mp_action('state', {}))
        if p0 in ('/', '/index.html') and MENU and MPS['mode'] == 'single' and not MPS.get('chosen') and not MPS['net']:
            s.send_response(302); s.send_header('Location', '/menu'); s.end_headers(); return
        if MP and s.path.split('?')[0] == '/ws' and s.headers.get('Upgrade', '').lower() == 'websocket': return ws_serve(s)
        if s.path.split('?')[0] in ('/', '/index.html'):
            b = open(os.path.join(WEB, 'index.html'), encoding='utf-8').read().replace('__AS3__', 'true' if AS3 else 'false').replace('__MP__', 'true' if MP else 'false').encode('utf-8')
            s.send_response(200); s.send_header('Content-Type', 'text/html; charset=utf-8'); s.send_header('Content-Length', str(len(b))); s.end_headers(); s.wfile.write(b); return
        if s.path.split('?')[0].lower() == '/mods/mods.txt':
            p = ifind(GAME, 'mods/mods.txt'); txt = open(p, encoding='utf-8', errors='replace').read() if p else '# mods\n'
            if 'rufflehost.swf' not in txt: txt += ('' if txt.endswith('\n') else '\n') + 'mods/rufflehost.swf\n'
            b = txt.encode('utf-8'); s.send_response(200); s.send_header('Content-Type', 'text/plain'); s.send_header('Content-Length', str(len(b))); s.end_headers(); s.wfile.write(b); return
        super().do_GET()
    def end_headers(s):
        s.send_header('Cache-Control', 'no-store'); super().end_headers()
    def send_file(s, path, ctype):
        b = open(path, 'rb').read(); s.send_response(200); s.send_header('Content-Type', ctype); s.send_header('Content-Length', str(len(b))); s.end_headers(); s.wfile.write(b)
    def json(s, o, code=200):
        b = json.dumps(o).encode(); s.send_response(code); s.send_header('Content-Type', 'application/json'); s.send_header('Content-Length', str(len(b))); s.end_headers(); s.wfile.write(b)
    def do_POST(s):
        n = int(s.headers.get('Content-Length', 0)); body = s.rfile.read(min(n, 16 << 20)) or b'{}'       # profiles and pictures can be large
        if s.path.startswith('/__mp/'):
            try: b = json.loads(body)
            except Exception: b = {}
            return s.json(mp_action(s.path[6:], b))
        if s.path == '/__hub':
            try: f = json.loads(body).get('id', '')
            except Exception: f = None
            ok = MPS.get('usb') and isinstance(f, str) and re.fullmatch(r'([0-9A-Fa-f]{8})?', f) and MPS['usb'].link(f.upper()); return s.json({'ok': bool(ok)})
        if s.path == '/__ping':
            STATE['ping'] = time.time(); STATE['seen'] = True; r = b'{}'
        else:
            try: b = json.loads(body)
            except Exception: b = {}
            if b.get('cmd') == 'perf': log('perf', b.get('args', '')); msgs, js = [], None
            else: msgs, js = host(b.get('cmd', ''), b.get('args', ''))
            r = json.dumps({'msgs': msgs, 'js': js}).encode()
        s.send_response(200); s.send_header('Content-Type', 'application/json'); s.send_header('Content-Length', str(len(r))); s.end_headers(); s.wfile.write(r)
    def log_message(s, *a): pass

# ------------------------------------------------------------------ window
def find_browser():
    """a Chromium-based browser (Edge, Chrome, Chromium, Brave) on Windows, macOS or Linux; None = use the default browser"""
    if BROWSER: return BROWSER
    c = []
    if os.name == 'nt':
        for b in [os.environ.get(k, '') for k in ('ProgramFiles(x86)', 'ProgramFiles', 'LocalAppData')]:
            c += [os.path.join(b, r'Microsoft\Edge\Application\msedge.exe'), os.path.join(b, r'Google\Chrome\Application\chrome.exe'),
                  os.path.join(b, r'BraveSoftware\Brave-Browser\Application\brave.exe')]
    elif sys.platform == 'darwin':
        for base in ('/Applications', os.path.expanduser('~/Applications')):
            for app, exe in (('Google Chrome', 'Google Chrome'), ('Microsoft Edge', 'Microsoft Edge'), ('Chromium', 'Chromium'), ('Brave Browser', 'Brave Browser')):
                c.append('%s/%s.app/Contents/MacOS/%s' % (base, app, exe))
    for x in c:
        if x and os.path.exists(x): return x
    for n in ('msedge', 'microsoft-edge', 'chrome', 'google-chrome', 'google-chrome-stable', 'chromium', 'chromium-browser', 'brave-browser'):
        p = shutil.which(n)
        if p: return p
    return None

def prefer_gpu(exe):
    """Windows: ask for the high-performance GPU for this browser (same as Settings > Graphics > High performance)"""
    if os.name != 'nt': return
    try:
        import winreg
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, r'Software\Microsoft\DirectX\UserGpuPreferences') as k:
            winreg.SetValueEx(k, os.path.abspath(exe), 0, winreg.REG_SZ, 'GpuPreference=2;')
        log('GPU preference: high performance for', exe)
    except Exception as e: log('GPU preference failed', repr(e))

def ensure_built():
    """first run: patch Main.swf and compile the mods (what Rebuild_mods.bat does)"""
    if os.path.exists(os.path.join(GAME, 'mods', 'mods.txt')) and os.path.exists(os.path.join(GAME, 'Main.swf.orig')): return
    b = os.path.join(HERE, '..', 'core', 'build.py')
    if not os.path.exists(b): return
    print('First start: preparing the mods (one time)...', flush=True); log('first run build')
    cmd = [sys.executable, b, GAME]
    extra = os.path.join(HERE, '..', '..', 'Mods')
    if os.path.isdir(extra): cmd += ['--mods', extra]
    r = subprocess.run(cmd, capture_output=True, text=True); log('build', r.returncode, (r.stdout + r.stderr)[-400:])
    if r.returncode: print('Mod build failed (see launcher.log). The game starts without mods.', flush=True)

def main():
    if DEDICATED: return run_dedicated()
    if not os.path.exists(os.path.join(GAME, 'Main.swf')): sys.exit('Main.swf not found in ' + GAME + ' (FunkeyReborn must sit inside the game folder)')
    ensure_built()
    ensure_ruffle()
    # The port must stay the same between launches: the browser keys the saved mod settings (SharedObjects) on the address.
    try: srv = http.server.ThreadingHTTPServer(('127.0.0.1', PORT), Handler)
    except OSError:
        print('WARNING: port %d is already in use (is another game window open?). Mod settings will not be saved this time.' % PORT, flush=True)
        srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Handler)
    port = srv.server_address[1]; url = 'http://127.0.0.1:%d/' % port
    global HUB
    if MP: HUB = make_hub()
    if MP and MPJOIN:
        try: h_, p_ = mpnet.parse_address(MPJOIN, int(MPPORT) if MPPORT else mpnet.DEFAULT_PORT)
        except ValueError: sys.exit('Bad --join address: ' + MPJOIN)
        MPS.update(mode='join', join=(h_, p_, MPPW or ''), chosen=True); print('Joining %s:%d ...' % (h_, p_), flush=True)
    elif MP and not MPHOST and not DEDICATED: apply_conn()
    elif MP and MPHOST:
        net = start_hosting({'name': MPNAME, 'password': MPPW, 'max_players': int(MPMAX) if MPMAX else None, 'port': int(MPPORT) if MPPORT else None}); MPS['chosen'] = True
        print('Hosting "%s": friends join with %s' % (net.info()['name'], '  '.join('%s:%d' % (ip, net.port) for ip in mpnet.local_ips())), flush=True)
    if USBHUB: MPS['usb'] = hub.Hub(os.path.join(GAME, 'data', 'hub.json'), log); MPS['usb'].start()        # the real USB hub, when there is one
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    print('Server: ' + url + '   (game: ' + GAME + ')', flush=True); log('start', url, GAME)
    proc = None
    if not NO_WINDOW:
        exe = find_browser()
        if not exe:
            import webbrowser
            print('No Chromium-based browser found (Edge, Chrome, Chromium, Brave): opening your default browser. Chrome or Edge works best; --browser <path> picks one.', flush=True)
            log('default browser'); webbrowser.open(url)
            exe = None
        else: prefer_gpu(exe)
        if exe:
            prof = os.path.join(HERE, 'profile'); os.makedirs(prof, exist_ok=True)
            cmd = [exe, '--app=' + url + ('?' + '&'.join(x for x in (('q=' + QUALITY) if QUALITY else '', ('r=' + RENDERER) if RENDERER else '') if x) if (QUALITY or RENDERER) else ''), '--user-data-dir=' + prof, '--no-first-run', '--no-default-browser-check',
                   '--autoplay-policy=no-user-gesture-required', '--ignore-gpu-blocklist', '--force_high_performance_gpu', '--enable-gpu-rasterization', '--enable-zero-copy', '--disable-features=Translate,msEdgeFirstRunExperience']
            cmd.append('--window-size=%s' % SIZE.replace('x', ',') if SIZE else '--start-maximized' if MAXIMIZED or not SIZE else '')
            proc = subprocess.Popen([c for c in cmd if c]); log('browser', exe)
    started = time.time()
    try:
        while not STATE['stop']:
            time.sleep(0.5)
            if STATE['seen'] and time.time() - STATE['ping'] > 12: log('window closed'); break
            if not STATE['seen'] and time.time() - started > 120 and not NO_WINDOW: log('no page after 120 s'); break
    except KeyboardInterrupt: pass
    if STATE['stop']: time.sleep(1)
    if proc and proc.poll() is None:
        if os.name == 'nt': subprocess.run(['taskkill', '/F', '/T', '/PID', str(proc.pid)], capture_output=True)
        else: proc.terminate()
    if MPS['net']: MPS['net'].stop()
    if MPS.get('usb'): MPS['usb'].stop(); MPS['usb'].join(2.5)
    srv.shutdown(); log('stop')

if __name__ == '__main__': main()
