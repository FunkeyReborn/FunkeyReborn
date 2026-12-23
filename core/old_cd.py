"""Takes the official French out of the first French CD of the game (version 1.5, December 2007) and gives it to the language of the game.

    py core/old_cd.py "<game folder>" "<the CD: .iso, Setup.exe, or the folder of an extracted game>"

Writes data/lang/fr.txt in the game folder: 910 items, the messages, the story, the first mini-games and Funkeys, translated by Radica at the time.
Those texts belong to Mattel, so they are not in this repository: they come from your own CD.  Nothing is installed and nothing on the CD is run.
"""
import glob, os, re, sys, zlib
import xml.etree.ElementTree as ET
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, '..', 'launcher')]
import rdf, lang

MAGIC = bytes(rdf.START)


def from_setup(b):
    """every data file of the installer (NSIS, each file deflated on its own), found by its first bytes"""
    i = b.find(b'\xef\xbe\xad\xdeNullsoftInst')
    if i < 0: raise SystemExit('no installer of the game in this file')
    p = i + 24; out = []
    while p + 4 < len(b):
        n = int.from_bytes(b[p:p + 4], 'little'); size = n & 0x7FFFFFFF; d = b[p + 4:p + 4 + size]; p += 4 + size
        if not size or size > len(b): break
        try:
            if n >> 31:
                z = zlib.decompressobj(-15); head = z.decompress(d, 8)
                if head == MAGIC: out.append(zlib.decompressobj(-15).decompress(d))
            elif d[:8] == MAGIC: out.append(d)
        except zlib.error: pass
    return out


def read(src):
    if os.path.isdir(src):
        return [open(p, 'rb').read() for p in glob.glob(os.path.join(src, '**', 'guide*.rdf'), recursive=True)]
    with open(src, 'rb') as f: return from_setup(f.read())


def tree(s): return ET.fromstring(re.sub(r'&(?!(amp|lt|gt|quot|apos|#\d+);)', '&amp;', re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f]', '', s)))


def pairs(en, fr):
    """[(English, French)] of the two files, matched by the ids"""
    out = []
    for part in fr:
        old = {e.get('id'): e for e in en.find(part.tag)} if en.find(part.tag) is not None else {}
        for f in part:
            e = old.get(f.get('id'))
            if e is None: continue
            for a in ('name', 'txt'):
                if e.get(a) and f.get(a) and not (part.tag == 'bitties'): out.append((e.get(a), f.get(a)))
            x, y = e.findtext('txt'), f.findtext('txt')
            if x and y and x.strip() and y.strip(): out.append((x, y))
    return out


def clean(s): return '¶'.join(x for x in (re.sub(r'\s+', ' ', l).strip() for l in s.strip().splitlines()) if x)


def main(game, src):
    en = fr = None
    for b in read(src):
        s = rdf.decode(b)
        if '<game-data-loc' in s[:200]: fr = tree(bytes(ord(c) ^ 0x40 if ord(c) > 127 else ord(c) for c in s).decode('utf-8', 'replace'))      # UTF-8 under the code of the game
        elif '<game-data ' in s[:200] and '<staff' in s: en = tree(s)
    if en is None or fr is None: raise SystemExit('this is not the French CD (version 1.5): no French texts inside')
    t = {}
    for a, b in pairs(en, fr): t.setdefault(lang.key(a), clean(b))
    d = os.path.join(game, 'data', 'lang'); os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, 'fr.txt'), 'w', encoding='utf-8', newline='\n') as f: f.write(''.join('%s\t%s\n' % kv for kv in t.items()))
    print('%d official French texts -> %s' % (len(t), os.path.join(d, 'fr.txt'))); return t


if __name__ == '__main__':
    if len(sys.argv) != 3: sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2])
