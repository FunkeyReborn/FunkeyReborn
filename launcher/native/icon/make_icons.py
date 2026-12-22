"""Builds the icons of the native starters from source_logo.png (needs Pillow, no other tool):
   icon.png (256), FunkeyReborn.ico, FunkeyReborn.icns, ../rsrc_windows_amd64.syso (the icon embedded in FunkeyReborn.exe).
   Run it after changing source_logo.png, then rebuild with ../build.sh."""
import os, io, struct, sys
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__))

def load():
    im = Image.open(os.path.join(HERE, 'source_logo.png')).convert('RGBA')
    # the source has a white background: make the outside transparent (flood fill from the border, so white letters stay)
    w, h = im.size; mask = Image.new('L', im.size, 0); px = im.load()
    seen = bytearray(w * h); stack = [(x, y) for x in range(w) for y in (0, h - 1)] + [(x, y) for y in range(h) for x in (0, w - 1)]
    while stack:
        x, y = stack.pop()
        if x < 0 or y < 0 or x >= w or y >= h or seen[y * w + x]: continue
        r, g, b, a = px[x, y]
        if min(r, g, b) < 232: continue
        seen[y * w + x] = 1; stack += [(x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)]
    out = Image.new('L', im.size, 255); op = out.load()
    for i in range(w * h):
        if seen[i]: op[i % w, i // w] = 0
    from PIL import ImageFilter
    out = out.filter(ImageFilter.GaussianBlur(0.8))          # soft edge
    im.putalpha(out)
    bb = im.getchannel('A').point(lambda v: 255 if v > 20 else 0).getbbox(); im = im.crop(bb)
    s = max(im.size) + 24; sq = Image.new('RGBA', (s, s), (0, 0, 0, 0)); sq.alpha_composite(im, ((s - im.width) // 2, (s - im.height) // 2))
    return sq

def png_bytes(im, n):
    b = io.BytesIO(); im.resize((n, n), Image.LANCZOS).save(b, 'PNG', optimize=True); return b.getvalue()

def make_syso(sizes, imgs):
    # COFF object (AMD64) with one .rsrc section: RT_ICON x n + RT_GROUP_ICON
    n = len(sizes)
    # layout: root dir, type dirs (ICON, GROUP), name dirs, lang dirs, data entries, data
    def dir_(entries, nid=0):  # entries: list of (id, offset, is_dir)
        b = struct.pack('<IIHHHH', 0, 0, 0, 0, 0, len(entries))
        for i, off, isd in entries: b += struct.pack('<II', i, off | (0x80000000 if isd else 0))
        return b
    # 3 levels: type -> name -> language -> data entry
    root_sz = 16 + 8 * 2
    icon_dir_sz = 16 + 8 * n; grp_dir_sz = 16 + 8; lang_sz = 16 + 8
    off_icon = root_sz; off_grp = off_icon + icon_dir_sz
    off_langs = off_grp + grp_dir_sz                    # n+1 language dirs
    off_entries = off_langs + (n + 1) * lang_sz         # n+1 data entries of 16 bytes
    off_data = off_entries + (n + 1) * 16
    # group icon data
    grp = struct.pack('<HHH', 0, 1, n)
    for i, (sz, d) in enumerate(zip(sizes, imgs)):
        grp += struct.pack('<BBBBHHIH', 0 if sz >= 256 else sz, 0 if sz >= 256 else sz, 0, 0, 1, 32, len(d), i + 1)
    datas = list(imgs) + [grp]
    pos = off_data; offs = []
    for d in datas:
        pos = (pos + 3) & ~3; offs.append(pos); pos += len(d)
    sec = bytearray()
    sec += dir_([(3, off_icon, True), (14, off_grp, True)])
    sec += dir_([(i + 1, off_langs + i * lang_sz, True) for i in range(n)])
    sec += dir_([(1, off_langs + n * lang_sz, True)])
    for i in range(n + 1): sec += dir_([(0x409, off_entries + i * 16, False)])
    assert len(sec) == off_entries, (len(sec), off_entries)
    relocs = []
    for i, d in enumerate(datas):
        relocs.append(len(sec)); sec += struct.pack('<IIII', offs[i], len(d), 0, 0)
    for i, d in enumerate(datas):
        sec += b'\0' * (offs[i] - len(sec)); sec += d
    raw = bytes(sec); raw += b'\0' * (-len(raw) % 4)
    nrel = len(relocs)
    ptr_raw = 20 + 40; ptr_rel = ptr_raw + len(raw); ptr_sym = ptr_rel + nrel * 10
    hdr = struct.pack('<HHIIIHH', 0x8664, 1, 0, ptr_sym, 1, 0, 0)
    sh = struct.pack('<8sIIIIIIHHI', b'.rsrc\0\0\0', 0, 0, len(raw), ptr_raw, ptr_rel, 0, nrel, 0, 0x40000040)
    rel = b''.join(struct.pack('<IIH', r, 0, 3) for r in relocs)
    sym = struct.pack('<8sIhHBB', b'.rsrc\0\0\0', 0, 1, 0, 3, 0)
    return hdr + sh + raw + rel + sym + struct.pack('<I', 4)

def main():
    im = load(); im.resize((256, 256), Image.LANCZOS).save(os.path.join(HERE, 'icon.png'), optimize=True)
    sizes = [256, 128, 64, 48, 32, 16]; imgs = [png_bytes(im, s) for s in sizes]
    im.save(os.path.join(HERE, 'FunkeyReborn.ico'), sizes=[(s, s) for s in sizes])
    im.resize((1024, 1024), Image.LANCZOS).save(os.path.join(HERE, 'FunkeyReborn.icns'))
    open(os.path.join(HERE, '..', 'rsrc_windows_amd64.syso'), 'wb').write(make_syso(sizes, imgs))
    print('icons written')
main()
