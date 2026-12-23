"""The 11 decorated cribs of the free demo of the game (version 3.1.08, March 2009) at the Grand Funkey Station.

    py core/demo_cribs.py "<game folder>" "<Setup.exe of the demo, or its folder once extracted>"
    py core/demo_cribs.py "<game folder>" remove

Those pictures belong to Mattel, so they are not in this repository: they come from your own copy of the demo. Nothing in it is run.
In the game: the tram of the station > Surprise Me (mods/demo_cribs.as).
"""
import hashlib, os, re, shutil, sys, zlib

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import rdf
FILES = {                                                       # sha-1 of the file in the demo -> name in misc/, in the order of the demo
    '28c79d37f733feceb7b2e0e5c24f06b62d39b371': 'crib_vlurplair.jpg',
    '5573de95d8ee4027ff0a155f2a4a3522ba8c06ee': 'crib_pinkpurpleroom.jpg',
    '85fe34e0bb20aa33548f7ffa1defe7ddd86ed11a': 'crib_goldtreasureroom.jpg',
    '87133b3ab1a4a9826c05f16960f3f7281905f7cc': 'crib_mybugroom.jpg',
    '0f560f69d93934be494d650155574f1138a0a18d': 'crib_carlotroom.jpg',
    'ffb76a9f921760496b5e4442da479d7ad964beab': 'crib_cowroom.jpg',
    '8b396435fab9ecde73f74305d9e1685453333c5c': 'crib_grossroom.jpg',
    '6bb357e31f7b2955c62b04f60e1871dd5056e48b': 'crib_rainbowforest.jpg',
    '021b09d67c58d3311b8a1d26b1144c7905ad41b4': 'crib_snowyplace.jpg',
    'ad772f8a081b05d4b220da5e50a6740d707a3141': 'crib_spacealienroom.jpg',
    '171ecdde0b6a7d4910da399d5679e936707d9d87': 'crib_sunnybeachroom.jpg',
    '91123a7e0f1040b72f2a5c6f421c3dcfe1a53d85': 'DemoCribViewer.swf',
}
NAMES = list(FILES.values()); ROOMS = [n for n in NAMES if n.endswith('.jpg')]
SIZES = 174131, 274560, 235398, 255021, 266490, 204511, 186280, 223595, 193471, 180499, 204182, 63069
STATION = '<message id="label_vm_station" txt="Back to Station"/>'


def tree(lens):
    """canonical Huffman code: {(length, code): symbol}"""
    t = {}; code = 0
    for n in range(1, 16):
        for sym, l in enumerate(lens):
            if l == n: t[n, code] = sym; code += 1
        code <<= 1
    return t


FIXED = tree([8] * 144 + [9] * 112 + [7] * 24 + [8] * 8), tree([5] * 30)
ORDER = 16, 17, 18, 0, 8, 7, 9, 6, 10, 5, 11, 4, 12, 3, 13, 2, 14, 1, 15


def nsis_inflate(d):
    """deflate as NSIS writes it: a stored block has no complement of its length, which zlib refuses"""
    pos = 0; out = bytearray(); end = len(d) * 8

    def bits(n):
        nonlocal pos
        v = 0
        for i in range(n): v |= (d[pos >> 3] >> (pos & 7) & 1) << i; pos += 1
        return v

    def sym(t):
        nonlocal pos
        c = n = 0
        while True:
            c = c << 1 | (d[pos >> 3] >> (pos & 7) & 1); pos += 1; n += 1
            r = t.get((n, c))
            if r is not None: return r
            if n > 15: raise zlib.error('bad code')

    last = 0
    while not last and pos < end:
        last = bits(1); kind = bits(2)
        if kind == 0:
            pos = (pos + 7) & ~7; n = bits(16); out += d[pos >> 3:(pos >> 3) + n]; pos += n * 8; continue
        if kind == 3: raise zlib.error('bad block')
        lit, dist = FIXED
        if kind == 2:
            nl, nd, nc = bits(5) + 257, bits(5) + 1, bits(4) + 4; l = [0] * 19
            for i in range(nc): l[ORDER[i]] = bits(3)
            t = tree(l); l = []
            while len(l) < nl + nd:
                c = sym(t)
                if c < 16: l.append(c)
                elif c == 16: l += [l[-1]] * (3 + bits(2))
                else: l += [0] * (3 + bits(3) if c == 17 else 11 + bits(7))
            lit, dist = tree(l[:nl]), tree(l[nl:])
        while True:
            c = sym(lit)
            if c < 256: out.append(c); continue
            if c == 256: break
            c -= 257; e = 0 if c < 8 or c == 28 else (c - 4) >> 2
            n = 258 if c == 28 else c + 3 if c < 8 else ((4 + (c & 3)) << e) + 3 + bits(e)
            c = sym(dist); e = 0 if c < 4 else (c - 2) >> 1
            far = c + 1 if c < 4 else ((2 + (c & 1)) << e) + 1 + bits(e)
            for _ in range(n): out.append(out[-far])
    return bytes(out)


def plain(b):
    """a jpeg without the notes (APP11) that some programs add when they copy a picture"""
    i = 2; out = b[:2]
    if b[:3] != b'\xff\xd8\xff': return b
    while b[i:i + 1] == b'\xff' and b[i + 1:i + 2] != b'\xda' and i + 4 < len(b):
        n = int.from_bytes(b[i + 2:i + 4], 'big') + 2
        if b[i + 1] != 0xeb: out += b[i:i + n]
        i += n
    return out + b[i:]


def blobs(src):
    """the files of the demo: of its folder, or of its installer (NSIS, each file deflated on its own)"""
    if os.path.isdir(src):
        for d, _, fs in os.walk(src):
            for f in fs:
                if f.lower().endswith(('.jpg', '.swf')):
                    with open(os.path.join(d, f), 'rb') as h: yield h.read()
        return
    with open(src, 'rb') as f: b = f.read()
    i = b.find(b'\xef\xbe\xad\xdeNullsoftInst')
    if i < 0: raise ValueError('no installer of the game in this file')
    p = i + 24
    while p + 4 < len(b):
        n = int.from_bytes(b[p:p + 4], 'little'); size = n & 0x7FFFFFFF; d = b[p + 4:p + 4 + size]; p += 4 + size
        if not size or size > len(b): break
        try: yield zlib.decompressobj(-15).decompress(d) if n >> 31 else d
        except zlib.error:
            if any(.85 * z < size < 1.01 * z for z in SIZES):               # slow: only what can be one of ours
                try: yield nsis_inflate(d)
                except (zlib.error, IndexError): pass


def edit(game, src=None):
    path = os.path.join(game, 'data', 'system', 'messages.rdf'); misc = os.path.join(game, 'misc')
    with open(path, 'rb') as f: old = rdf.decode(f.read())
    text = re.sub(r'\s*<message id="(?:cribviewer_img\d+|label_vm_station)"[^>]*/>', '', old)
    if src:
        found = {}
        for b in blobs(src):
            b = plain(b); n = FILES.get(hashlib.sha1(b).hexdigest())
            if n: found[n] = b
        if len(found) != len(NAMES): raise ValueError('this is not the demo of March 2009: %d of its %d files found' % (len(found), len(NAMES)))
        os.makedirs(misc, exist_ok=True)
        for n, b in found.items():
            with open(os.path.join(misc, n), 'wb') as f: f.write(b)
        rows = [STATION] + ['<message id="cribviewer_img%d" txt="misc/%s"/>' % x for x in enumerate(ROOMS)]
        text, k = re.subn(r'(<message id="label_vm_surp"[^>]*/>)', lambda m: '\n    '.join([m.group(1)] + rows), text, count=1)
        if not k: raise ValueError('messages.rdf is not the one of version 5')
    if text != old:
        if not os.path.exists(path + '.bak'): shutil.copy2(path, path + '.bak')
        with open(path + '.new', 'wb') as f: f.write(rdf.encode(text))
        os.replace(path + '.new', path)
    if not src:
        for n in NAMES:
            if os.path.exists(os.path.join(misc, n)): os.remove(os.path.join(misc, n))


def main():
    a = sys.argv[1:]
    if len(a) != 2: sys.exit(__doc__)
    if not os.path.exists(os.path.join(a[0], 'data', 'system', 'messages.rdf')): sys.exit('not the game folder: ' + a[0])
    try: edit(a[0], None if a[1] == 'remove' else a[1])
    except (OSError, ValueError) as e: sys.exit('not done: %s' % e)
    print('The cribs of the demo are ' + ('removed.' if a[1] == 'remove' else 'at the Grand Funkey Station: Surprise Me.') + ' Restart the game.')


if __name__ == '__main__': main()
