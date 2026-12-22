"""swfkit - build animated SWF assets from pre-rendered bitmaps, with no ActionScript.

Each picture becomes a DefineBitsLossless2 + a DefineShape3 filled with it (the shape follows the
picture's opaque area in 8 px bands, so clicks on transparent corners don't hit it).
The animation is a plain timeline: every frame lists what is drawn, at which depth, with an
affine matrix and an alpha. The same description is rendered by preview() in Python, so what
you see in the preview GIF is what the Flash player draws.

    m = Movie(460, 600)
    wheel = m.bitmap(img, pivot=(230, 230))      # PIL RGBA image, pivot = its local origin
    for f in range(90):
        m.frame([(10, wheel, mat(rot=f * 0.33, tx=230, ty=230), 1.0), ...])
    open('ferris.swf', 'wb').write(m.swf())
"""
import struct, zlib, math
from PIL import Image

# ------------------------------------------------------------------ bit writer
class Bits:
    def __init__(self): self.v = []
    def u(self, n, x):
        for i in range(n - 1, -1, -1): self.v.append((x >> i) & 1)
    def s(self, n, x):
        if x < 0: x += 1 << n
        self.u(n, x)
    def bytes(self):
        v = self.v + [0] * (-len(self.v) % 8)
        return bytes(int(''.join(map(str, v[i:i + 8])), 2) for i in range(0, len(v), 8))

def sbits(*vals):
    n = 1
    for x in vals:
        x = int(x)
        while not (-(1 << (n - 1)) <= x < (1 << (n - 1))): n += 1
    return n

def rect(x0, x1, y0, y1):
    vals = [int(round(v * 20)) for v in (x0, x1, y0, y1)]
    n = sbits(*vals); b = Bits(); b.u(5, n)
    for v in vals: b.s(n, v)
    return b.bytes()

def mat(rot=0.0, sx=1.0, sy=1.0, tx=0.0, ty=0.0, skx=0.0):
    """affine matrix (a, b, c, d, tx, ty): x' = a*x + c*y + tx ; y' = b*x + d*y + ty. rot in degrees."""
    r = math.radians(rot); co, si = math.cos(r), math.sin(r)
    a, b, c, d = co * sx, si * sx, -si * sy + skx * co * sy, co * sy + skx * si * sy
    return (a, b, c, d, tx, ty)

def matrix_bytes(m):
    a, b, c, d, tx, ty = m
    bb = Bits()
    if abs(a - 1) > 1e-6 or abs(d - 1) > 1e-6:
        A, D = int(round(a * 65536)), int(round(d * 65536)); n = sbits(A, D)
        bb.u(1, 1); bb.u(5, n); bb.s(n, A); bb.s(n, D)
    else: bb.u(1, 0)
    if abs(b) > 1e-6 or abs(c) > 1e-6:
        B, C = int(round(b * 65536)), int(round(c * 65536)); n = sbits(B, C)
        bb.u(1, 1); bb.u(5, n); bb.s(n, B); bb.s(n, C)
    else: bb.u(1, 0)
    TX, TY = int(round(tx * 20)), int(round(ty * 20)); n = sbits(TX, TY)
    if TX == 0 and TY == 0: n = 0
    bb.u(5, n)
    if n: bb.s(n, TX); bb.s(n, TY)
    return bb.bytes()

def cxform_bytes(alpha):
    A = int(round(max(0.0, min(1.0, alpha)) * 256)); n = sbits(256, A)
    b = Bits(); b.u(1, 0); b.u(1, 1); b.u(4, n)
    for v in (256, 256, 256, A): b.s(n, v)
    return b.bytes()

def tag(code, body=b''):
    return struct.pack('<H', (code << 6) | 63) + struct.pack('<I', len(body)) + body if len(body) >= 63 or code in (36, 20) \
        else struct.pack('<H', (code << 6) | len(body)) + body

# ------------------------------------------------------------------ movie
class Pic:
    def __init__(self, sid, img, pivot):
        self.id, self.img, self.pivot = sid, img, pivot

class Movie:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.defs = []          # definition tags (bytes)
        self.frames = []        # list of [(depth, pic, matrix, alpha)]
        self.nid = 1
        self.pics = []

    def bitmap(self, img, pivot=(0, 0), band=8):
        img = img.convert('RGBA')
        bb = img.getbbox()
        if not bb: bb = (0, 0, 1, 1)
        img = img.crop(bb); pivot = (pivot[0] - bb[0], pivot[1] - bb[1])
        w, h = img.size
        bid = self.nid; sid = self.nid + 1; self.nid += 2
        # premultiplied ARGB
        import numpy as np
        arr = np.asarray(img).astype(np.uint16)
        al = arr[:, :, 3:4]
        argb = np.concatenate([al, arr[:, :, :3] * al // 255], axis=2).astype(np.uint8)
        out = argb.tobytes()
        self.defs.append(tag(36, struct.pack('<HBHH', bid, 5, w, h) + zlib.compress(bytes(out), 9)))
        # shape: union of horizontal bands covering opaque pixels
        alpha = img.getchannel('A')
        spans = []
        for y0 in range(0, h, band):
            y1 = min(h, y0 + band)
            box = alpha.crop((0, y0, w, y1)).point(lambda v: 255 if v > 8 else 0).getbbox()
            if box: spans.append((box[0], y0, box[2], y1))
        ox, oy = pivot
        body = struct.pack('<H', sid) + rect(-ox, w - ox, -oy, h - oy)
        fs = bytes([1, 0x41]) + struct.pack('<H', bid) + matrix_bytes((20.0, 0, 0, 20.0, -ox, -oy))
        body += fs + bytes([0])           # 1 fill style, 0 line styles
        b = Bits(); b.u(4, 1); b.u(4, 0)  # NumFillBits, NumLineBits
        first = True
        for (x0, y0, x1, y1) in spans:
            X0, Y0, X1, Y1 = [int(round(v * 20)) for v in (x0 - ox, y0 - oy, x1 - ox, y1 - oy)]
            # style change + moveTo
            b.u(1, 0); b.u(1, 0); b.u(1, 0); b.u(1, 1 if first else 0); b.u(1, 0); b.u(1, 1)
            n = sbits(X0, Y0); b.u(5, n); b.s(n, X0); b.s(n, Y0)
            if first: b.u(1, 1)           # FillStyle1 = 1 (inside on the right when going clockwise)
            first = False
            for dx, dy in ((X1 - X0, 0), (0, Y1 - Y0), (X0 - X1, 0), (0, Y0 - Y1)):
                v = dx if dx else dy
                n = max(2, sbits(v)); b.u(1, 1); b.u(1, 1); b.u(4, n - 2); b.u(1, 0)
                b.u(1, 1 if dy else 0); b.s(n, v)
        b.u(1, 0); b.u(5, 0)
        body += b.bytes()
        self.defs.append(tag(32, body))
        p = Pic(sid, img, pivot); self.pics.append(p)
        return p

    def frame(self, items):
        """items: (depth, pic, matrix, alpha) ; matrix maps the pic's pivot space to movie space."""
        self.frames.append(sorted(items, key=lambda t: t[0]))

    def swf(self, fps=30):
        tags = list(self.defs)
        cur = {}
        for items in self.frames:
            now = {d: (p, m, a) for d, p, m, a in items}
            for d in sorted(set(cur) - set(now)):
                tags.append(tag(28, struct.pack('<H', d)))
            for d, (p, m, a) in sorted(now.items()):
                old = cur.get(d)
                if old and old[0] is p:
                    if old[1] == m and abs(old[2] - a) < 1e-4: continue
                    flags = 0x01 | 0x04 | 0x08
                    tags.append(tag(26, bytes([flags]) + struct.pack('<H', d) + matrix_bytes(m) + cxform_bytes(a)))
                else:
                    flags = 0x02 | 0x04 | 0x08 | (0x01 if old else 0)
                    tags.append(tag(26, bytes([flags]) + struct.pack('<HH', d, p.id) + matrix_bytes(m) + cxform_bytes(a)))
            tags.append(tag(1))
            cur = now
        tags.append(tag(0))
        body = rect(0, self.w, 0, self.h) + struct.pack('<HH', fps << 8, len(self.frames)) + b''.join(tags)
        full = b'FWS' + bytes([8]) + struct.pack('<I', 8 + len(body)) + body
        return b'CWS' + full[3:8] + zlib.compress(full[8:], 9)

    # ---------------------------------------------------------- preview (same maths as the player)
    def render(self, i, bg=None):
        canvas = Image.new('RGBA', (self.w, self.h), bg or (0, 0, 0, 0))
        for d, p, m, a in self.frames[i]:
            canvas = compose(canvas, p, m, a)
        return canvas

    def gif(self, path, step=2, bg=(225, 215, 190, 255), scale=0.5):
        fr = [self.render(i, bg).resize((int(self.w * scale), int(self.h * scale))).convert('P', palette=Image.ADAPTIVE)
              for i in range(0, len(self.frames), step)]
        fr[0].save(path, save_all=True, append_images=fr[1:], duration=int(1000 / 30 * step), loop=0)

def compose(canvas, p, m, alpha):
    a, b, c, d, tx, ty = m
    ox, oy = p.pivot
    # movie point (X,Y) = M * (u - ox, v - oy); PIL wants the inverse: image point for each canvas point
    det = a * d - b * c
    ia, ib, ic, id_ = d / det, -b / det, -c / det, a / det
    # u = ia*(X-tx) + ic*(Y-ty) + ox ; v = ib*(X-tx) + id*(Y-ty) + oy
    coeffs = (ia, ic, -ia * tx - ic * ty + ox, ib, id_, -ib * tx - id_ * ty + oy)
    layer = p.img.transform(canvas.size, Image.AFFINE, coeffs, resample=Image.BILINEAR)
    if alpha < 0.999:
        layer.putalpha(layer.getchannel('A').point(lambda v: int(v * alpha)))
    canvas.alpha_composite(layer)
    return canvas
