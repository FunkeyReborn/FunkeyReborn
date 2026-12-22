# Builds web/as3shell.swf: a tiny ActionScript 3 movie that loads the LocalConnection relay (lcrelay.swf) and the AS3 wrapper
# (MainAS3.swf) in the second Ruffle player, the one that runs the AS3 mini-games.
# The bytecode is assembled by hand (no Flash compiler needed).   py as3shell.py [out.swf]
import struct, sys, zlib, os

def u30(n):
    o = bytearray()
    while True:
        b = n & 0x7f; n >>= 7
        if n: o.append(b | 0x80)
        else: o.append(b); return bytes(o)
def s24(n): return struct.pack('<i', n)[:3]

class Pool:
    def __init__(s): s.strings = ['']; s.ns = []; s.mn = []
    def st(s, x):
        if x not in s.strings: s.strings.append(x)
        return s.strings.index(x)
    def pkg(s, name):
        k = (0x16, s.st(name))
        if k not in s.ns: s.ns.append(k)
        return s.ns.index(k) + 1
    def q(s, pkg, name):
        k = (s.pkg(pkg), s.st(name))
        if k not in s.mn: s.mn.append(k)
        return s.mn.index(k) + 1

P = Pool()
SHELL = P.q('', 'Shell'); SPRITE = P.q('flash.display', 'Sprite'); LOADER = P.q('flash.display', 'Loader')
REQ = P.q('flash.net', 'URLRequest'); LOAD = P.q('', 'load'); ADD = P.q('', 'addChild'); OBJ = P.q('', 'Object')
EI = P.q('flash.external', 'ExternalInterface')

def code(*parts): return b''.join(parts)
OP = dict(getlocal0=b'\xd0', getlocal1=b'\xd1', setlocal1=b'\xd5', pushscope=b'\x30', popscope=b'\x1d', returnvoid=b'\x47')
def getlex(m): return b'\x60' + u30(m)
def fps(m): return b'\x5d' + u30(m)                    # findpropstrict
def ctorprop(m, n): return b'\x4a' + u30(m) + u30(n)
def callvoid(m, n): return b'\x4f' + u30(m) + u30(n)
def pushstr(x): return b'\x2c' + u30(P.st(x))
def ctorsuper(n): return b'\x49' + u30(n)

def loader_for(url): return code(fps(LOADER), ctorprop(LOADER, 0), OP['setlocal1'],
    OP['getlocal1'], fps(REQ), pushstr(url), ctorprop(REQ, 1), callvoid(LOAD, 1),
    OP['getlocal0'], OP['getlocal1'], callvoid(ADD, 1))

def build_abc(urls):
    iinit = code(OP['getlocal0'], OP['pushscope'], OP['getlocal0'], ctorsuper(0),
                 *[loader_for(u) for u in urls], OP['returnvoid'])
    cinit = code(OP['getlocal0'], OP['pushscope'], OP['returnvoid'])
    sinit = code(OP['getlocal0'], OP['pushscope'], fps(SHELL), getlex(OBJ), OP['pushscope'], getlex(SPRITE), OP['pushscope'],
                 getlex(SPRITE), b'\x58' + u30(0), OP['popscope'], OP['popscope'], b'\x68' + u30(SHELL), OP['returnvoid'])
    a = bytearray(struct.pack('<HH', 16, 46))
    a += u30(1); a += u30(1); a += u30(1)                       # ints, uints, doubles: only the default entry
    a += u30(len(P.strings))
    for x in P.strings[1:]: b = x.encode(); a += u30(len(b)) + b
    a += u30(len(P.ns) + 1)
    for k, n in P.ns: a += bytes([k]) + u30(n)
    a += u30(1)                                                    # no ns_sets
    a += u30(len(P.mn) + 1)
    for ns, nm in P.mn: a += b'\x07' + u30(ns) + u30(nm)
    a += u30(3)                                                    # 3 methods: iinit, cinit, script init
    for _ in range(3): a += u30(0) + u30(0) + u30(0) + b'\x00'
    a += u30(0)                                                    # metadata
    a += u30(1)                                                    # 1 class
    a += u30(SHELL) + u30(SPRITE) + b'\x00' + u30(0) + u30(0) + u30(0)   # instance: name, super, flags, (no protectedNs) iinit=0, traits 0
    a += u30(1) + u30(0)                                           # class: cinit=1, traits 0
    a += u30(1) + u30(2) + u30(1) + u30(SHELL) + b'\x04' + u30(0) + u30(0)   # script: init=2, 1 trait (class Shell, slot 0, class 0)
    a += u30(3)
    for mi, c, ms, loc in ((0, iinit, 6, 2), (1, cinit, 2, 1), (2, sinit, 4, 1)):
        a += u30(mi) + u30(ms) + u30(loc) + u30(0) + u30(8) + u30(len(c)) + c + u30(0) + u30(0)
    return bytes(a)

def tag(code_, body):
    if len(body) < 63: return struct.pack('<H', code_ << 6 | len(body)) + body
    return struct.pack('<HI', code_ << 6 | 63, len(body)) + body

def build(urls, out):
    abc = build_abc(urls)
    body = struct.pack('<I', 0) + b'Shell\0' + abc
    rect = bytes.fromhex('780007d00000177000')                                # 0..800 x 0..600 px in twips
    tags = tag(69, struct.pack('<I', 0x09)) + tag(82, body) + tag(76, struct.pack('<H', 1) + struct.pack('<H', 0) + b'Shell\0') + tag(1, b'') + tag(0, b'')
    hdr = rect + struct.pack('<HH', 30 << 8, 1)
    raw = hdr + tags
    swf = b'FWS' + bytes([10]) + struct.pack('<I', 8 + len(raw)) + raw
    open(out, 'wb').write(swf)

if __name__ == '__main__':
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), 'web', 'as3shell.swf')
    build(['lcrelay.swf', 'MainAS3.swf'], out); print('wrote', out)
