"""Ruffle test bench server: serves the game files over HTTP and plays the role of the OpenFK host.

 roots (first match wins): overlay (harness mod, test mods.txt), the patched Game, the original install.
 POST /__host  {cmd, args}  ->  {msg}   (what OpenFK answers with SetVariable("msg", ...))
"""
import http.server, os, sys, json, re, tempfile
from urllib.parse import unquote
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'core'))
import rdf
TMP = os.environ.get('BENCH_TMP', os.path.join(tempfile.gettempdir(), 'fk-bench')); os.makedirs(TMP, exist_ok=True)
GAME = os.environ.get('FK_GAME', os.path.abspath(os.path.join(HERE, '..', '..')))
# roots (first match wins), separated by os.pathsep: overlay (harness mod, test mods.txt), then the game
ROOTS = [r for r in os.environ.get('BENCH_ROOTS', os.pathsep.join([os.path.join(TMP, 'overlay'), GAME])).split(os.pathsep) if r]
SITE = os.environ.get('BENCH_SITE', os.path.join(TMP, 'site'))   # index.html + ruffle/ (see README)
SAVE = os.environ.get('BENCH_SAVE', os.path.join(TMP, 'save'))
MISSING = set(); HOSTLOG = open(os.path.join(TMP, 'host.log'), 'a')

def ifind(root, rel):
    """case-insensitive lookup (the game was made for Windows)"""
    p = root
    for part in rel.split('/'):
        if not part: continue
        q = os.path.join(p, part)
        if not os.path.exists(q):
            try: names = os.listdir(p)
            except OSError: return None
            hit = [n for n in names if n.lower() == part.lower()]
            if not hit: return None
            q = os.path.join(p, hit[0])
        p = q
    return p if os.path.isfile(p) else None

def find(rel):
    for r in ROOTS:
        p = ifind(r, rel)
        if p: return p
    return None

def load(section, name):
    p = find('data/%s/%s.rdf' % (name, section))
    if not p:
        MISSING.add('data/%s/%s.rdf' % (name, section))
        return '<commands><load section="%s" name="%s" result="1" reason="Error loading file!" /></commands>' % (section, name)
    d = rdf.decode(open(p, 'rb').read())
    return '<commands><load section="%s" name="%s" result="0" reason="">%s</load></commands>' % (section, name, d)

def host(cmd, args):
    """returns the string OpenFK would put into _level0.msg (or '')"""
    out = []
    try:
        m = re.findall(r'<(\w+)([^>]*?)/?>', args)
    except Exception:
        m = []
    root = re.match(r'\s*(?:<\?xml[^>]*\?>)?\s*<(\w+)', args)
    names = []
    if root and root.group(1) == 'commands':
        for tag, attrs in re.findall(r'<(\w+)((?:\s+[\w\-]+="[^"]*")*)\s*/?>', args)[1:]:
            names.append((tag, dict(re.findall(r'([\w\-]+)="([^"]*)"', attrs))))
    elif root:
        names.append((root.group(1), {}))
    for tag, a in names:
        HOSTLOG.write('%s %s\n' % (tag, a)); HOSTLOG.flush()
        if tag == 'load': out.append(load(a.get('section', ''), a.get('name', '')))
        elif tag == 'loaded': out.append('<bitybyte id="FFFFFFF000000000" />')
        elif tag == 'checkupdate': out.append('<checkupdate result="0" reason="Everything is up to date." />')
        elif tag == 'loadupdate': out.append('<loadupdate result="0" reason="good" />')
        elif tag == 'checktrunkupdate': out.append('<checktrunkupdate result="0" reason="Everything is up to date." />')
        elif tag == 'save':
            body = re.search(r'<save[^>]*>(.*)</save>', args, re.S)
            os.makedirs(os.path.join(SAVE, a.get('name', 'x')), exist_ok=True)
            open(os.path.join(SAVE, a.get('name', 'x'), a.get('section', 'x') + '.xml'), 'w', encoding='latin-1', errors='replace').write(body.group(1) if body else '')
    return out[-1] if out else ''

class H(http.server.SimpleHTTPRequestHandler):
    def translate_path(s, path):
        path = unquote(path.split('?')[0].split('#')[0])
        if path in ('/', '/index.html') or path.startswith('/ruffle/'):
            return os.path.join(SITE, path.lstrip('/') or 'index.html')
        rel = path.lstrip('/')
        p = find(rel)
        if p: return p
        MISSING.add(rel)
        if os.environ.get('BENCH_PLACEHOLDERS', '1') == '1':
            low = rel.lower(); ph = HERE + os.sep
            if re.match(r'.*_map/\d+_\d+\.jpg$', low): return ph + 'tile.jpg'
            if low.endswith('.png'): return ph + 'ph.png'
            if low.endswith(('.jpg', '.jpeg')): return ph + 'ph.jpg'
            if low.endswith('.swf'): return ph + 'ph.swf'
        return os.path.join('/nonexistent', rel)
    def end_headers(s):
        s.send_header('Access-Control-Allow-Origin', '*'); s.send_header('Cache-Control', 'no-store'); super().end_headers()
    def do_POST(s):
        n = int(s.headers.get('Content-Length', 0)); b = json.loads(s.rfile.read(n) or b'{}')
        if s.path == '/__missing':
            r = json.dumps(sorted(MISSING)).encode()
        else:
            r = json.dumps({'msg': host(b.get('cmd', ''), b.get('args', ''))}).encode()
        s.send_response(200); s.send_header('Content-Type', 'application/json'); s.end_headers(); s.wfile.write(r)
    def log_message(s, *a):
        if os.environ.get("BENCH_LOG"): sys.stderr.write((a[0] % a[1:] if len(a) > 1 else str(a[0])) + "\n")
if __name__ == '__main__':
    http.server.ThreadingHTTPServer(('127.0.0.1', int(os.environ.get('BENCH_PORT', '8770'))), H).serve_forever()
