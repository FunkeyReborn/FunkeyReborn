"""Independent decoder for swfkit output: re-reads every tag and checks it against the spec."""
import zlib, struct, sys
class R:
    def __init__(s, b): s.b, s.p = b, 0
    def u(s, n):
        v = 0
        for _ in range(n):
            v = (v << 1) | ((s.b[s.p >> 3] >> (7 - (s.p & 7))) & 1); s.p += 1
        return v
    def s(s, n):
        v = s.u(n)
        return v - (1 << n) if n and v >> (n - 1) else v
    def align(s): s.p = (s.p + 7) & ~7
    def byte(s): s.align(); v = s.b[s.p >> 3]; s.p += 8; return v
    def u16(s): return s.byte() | (s.byte() << 8)
def rd_rect(r):
    n = r.u(5); v = [r.s(n) / 20 for _ in range(4)]; r.align(); return v
def rd_matrix(r):
    a = d = 1.0; b = c = 0.0
    if r.u(1): n = r.u(5); a = r.s(n) / 65536; d = r.s(n) / 65536
    if r.u(1): n = r.u(5); b = r.s(n) / 65536; c = r.s(n) / 65536
    n = r.u(5); tx = r.s(n) / 20; ty = r.s(n) / 20; r.align(); return (a, b, c, d, tx, ty)
def rd_cx(r):
    add, mul, n = r.u(1), r.u(1), r.u(4); m = [r.s(n) for _ in range(4)] if mul else None
    if add: [r.s(n) for _ in range(4)]
    r.align(); return m
def check(path, verbose=False):
    b = open(path, 'rb').read(); assert b[:3] == b'CWS'
    d = zlib.decompress(b[8:]); assert struct.unpack('<I', b[4:8])[0] == len(d) + 8, 'length'
    r = R(d); frame = rd_rect(r); fps = d[(r.p >> 3) + 1]; count = struct.unpack_from('<H', d, (r.p >> 3) + 2)[0]
    pos = (r.p >> 3) + 4; chars = {}; shows = 0; depths = {}; problems = []
    while pos < len(d):
        h = struct.unpack_from('<H', d, pos)[0]; pos += 2; code, ln = h >> 6, h & 63
        if ln == 63: ln = struct.unpack_from('<I', d, pos)[0]; pos += 4
        t = d[pos:pos + ln]; pos += ln
        if code == 36:
            cid, fmt, w, hh = struct.unpack_from('<HBHH', t); raw = zlib.decompress(t[7:])
            if fmt != 5 or len(raw) != w * hh * 4: problems.append('bitmap %d size' % cid)
            chars[cid] = ('bmp', w, hh)
        elif code == 32:
            r = R(t); sid = r.u16(); bounds = rd_rect(r); nf = r.byte(); ft = r.byte(); bid = r.u16(); bm = rd_matrix(r)
            nl = r.byte(); nfb = r.u(4); nlb = r.u(4); subpaths = 0; x = y = 0; closed = True; sx = sy = 0
            if bid not in chars: problems.append('shape %d: unknown bitmap %d' % (sid, bid))
            while True:
                if r.u(1) == 0:
                    f = r.u(5)
                    if f == 0: break
                    if f & 1:
                        if (x, y) != (sx, sy): closed = False
                        n = r.u(5); x = r.s(n); y = r.s(n); sx, sy = x, y; subpaths += 1
                    if f & 2: r.u(nfb)
                    if f & 4: r.u(nfb)
                    if f & 8: r.u(nlb)
                else:
                    if r.u(1) == 0: problems.append('curve?'); break
                    n = r.u(4) + 2
                    if r.u(1): x += r.s(n); y += r.s(n)
                    elif r.u(1): y += r.s(n)
                    else: x += r.s(n)
            if (x, y) != (sx, sy): closed = False
            if not closed: problems.append('shape %d not closed' % sid)
            if r.p > len(t) * 8: problems.append('shape %d overrun' % sid)
            chars[sid] = ('shape', bounds, subpaths, ft, bm)
            if verbose: print('shape', sid, bounds, 'paths', subpaths, 'fill %#x' % ft, bm)
        elif code == 26:
            r = R(t); fl = r.byte(); dep = r.u16(); cid = r.u16() if fl & 2 else None
            m = rd_matrix(r) if fl & 4 else None; cx = rd_cx(r) if fl & 8 else None
            if cid is not None and cid not in chars: problems.append('place unknown %d' % cid)
            if not fl & 1 and depths.get(dep): problems.append('place on used depth %d' % dep)
            if fl & 1 and not depths.get(dep): problems.append('move on empty depth %d' % dep)
            depths[dep] = True
            if r.p != len(t) * 8: problems.append('placeobject length %d/%d' % (r.p, len(t) * 8))
        elif code == 28: depths[struct.unpack_from('<H', t)[0]] = False
        elif code == 1: shows += 1
        elif code == 0: break
    if shows != count: problems.append('frames %d vs header %d' % (shows, count))
    return {'frame': frame, 'fps': fps, 'frames': count, 'chars': len(chars), 'problems': problems}
if __name__ == '__main__':
    for p in sys.argv[1:]: print(p, check(p, '-v' in sys.argv))
