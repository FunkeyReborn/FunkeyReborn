"""U.B. Funkeys on Ruffle: a small local server that plays the role of OpenFK, plus an app window.

    py launcher.py [<Game folder>] [--size 1600x900 | --maximized] [--port N] [--no-window] [--browser <exe>]

 - serves the game files (Game\\ with your mods and HD images) and Ruffle (downloaded once into .\\ruffle)
 - answers the game's FSCommands like OpenFK does: load / save (real files in Game\\data, RDF format), createuser,
   loaded, checkupdate, ... Saves keep a <file>.rdf.bak of the version before the first save of the session.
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
import mpserver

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
RENDERER = opt('--renderer', None); QUALITY = opt('--quality', None); SIZE = opt('--size', None); PORT = int(opt('--port', '8765')); BROWSER = opt('--browser', None)
GAME = os.path.abspath(args[0] if args else os.environ.get('FK_GAME') or os.path.join(HERE, '..', '..'))   # FunkeyReborn\launcher -> game folder
RUF = os.path.join(HERE, 'ruffle'); WEB = os.path.join(HERE, 'web')
LOG = open(os.path.join(HERE, 'launcher.log'), 'a', encoding='utf-8', errors='replace')
LOCK = threading.Lock(); BACKED = set(); STATE = {'ping': 0.0, 'seen': False, 'stop': False}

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
            elif tag == 'as3_close': out.append('<leavegame />'); js = 'as3_hide'
            elif tag == 'as3_setcurrentid': js = 'as3_hide'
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
    sess = HUB.new_session(out, '%s:%s' % h.client_address[:2]); log('mp: connection', sess.peer)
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
                if b1 & 0x80: sess.feed(msg); msg = b''
    except Exception as e:
        if MPDEBUG: log('mp: ws ended', repr(e))
    HUB.drop(sess)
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
    def do_POST(s):
        n = int(s.headers.get('Content-Length', 0)); body = s.rfile.read(n) or b'{}'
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
    if MP: HUB = mpserver.Hub(os.path.join(GAME, 'data', 'mp'), log=log, debug=MPDEBUG)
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
    srv.shutdown(); log('stop')

if __name__ == '__main__': main()
