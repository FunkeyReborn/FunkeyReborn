"""Small, careful changes to ActionScript 3 code inside a SWF (the 2009 game makers), without any Flash tool.

    swf = Swf(open(path, 'rb').read());  abc = swf.abc(0)
    abc.prepend('FunkeysGamekitApp', 'onGameWindowDragDrop', code)      # code added at the start of a method
    abc.replace('FunkeysGamekitApp', 'name', code)                      # a whole new method body
    open(out, 'wb').write(swf.save())

`code` is a list of (instruction, operands...): see OPS. Only what the patches need is supported.
"""
import struct, zlib


def u30(n):
    out = bytearray()
    while True:
        b = n & 127; n >>= 7
        out.append(b | (128 if n else 0))
        if not n: return bytes(out)


class Reader:
    def __init__(s, b, p=0): s.b = b; s.p = p
    def u8(s): s.p += 1; return s.b[s.p - 1]
    def u16(s): s.p += 2; return struct.unpack_from('<H', s.b, s.p - 2)[0]
    def u30(s):
        r = i = 0
        while True:
            c = s.u8(); r |= (c & 127) << i; i += 7
            if not c & 128 or i >= 35: return r & 0xFFFFFFFF
    def raw(s, n): s.p += n; return s.b[s.p - n:s.p]


# instruction -> (opcode, kinds of operands):  s string  n name  i integer (pool)  u number  b signed byte  j label
OPS = {'getlocal0': (0xD0, ''), 'getlocal1': (0xD1, ''), 'getlocal2': (0xD2, ''), 'getlocal3': (0xD3, ''), 'setlocal1': (0xD5, ''), 'setlocal2': (0xD6, ''), 'setlocal3': (0xD7, ''),
       'getlocal': (0x62, 'u'), 'setlocal': (0x63, 'u'), 'pushscope': (0x30, ''), 'pushstring': (0x2C, 's'), 'pushbyte': (0x24, 'b'), 'pushshort': (0x25, 'u'), 'pushnull': (0x20, ''), 'pushtrue': (0x26, ''),
       'pushfalse': (0x27, ''), 'pop': (0x29, ''), 'dup': (0x2A, ''), 'getlex': (0x60, 'n'), 'findpropstrict': (0x5D, 'n'), 'getproperty': (0x66, 'n'), 'setproperty': (0x61, 'n'), 'initproperty': (0x68, 'n'),
       'callproperty': (0x46, 'nu'), 'callpropvoid': (0x4F, 'nu'), 'constructprop': (0x4A, 'nu'), 'constructsuper': (0x49, 'u'), 'returnvoid': (0x47, ''), 'returnvalue': (0x48, ''), 'jump': (0x10, 'j'),
       'iftrue': (0x11, 'j'), 'iffalse': (0x12, 'j'), 'add': (0xA0, ''), 'convert_s': (0x70, ''), 'coerce_a': (0x82, ''), 'not': (0x96, ''), 'label': (0x09, ''), 'equals': (0xAB, ''), 'istypelate': (0xB3, '')}


class Abc:
    """one DoABC tag"""
    def __init__(s, data):
        r = Reader(data); s.version = r.raw(4)
        def pool(read): n = r.u30(); return [None] + [read() for _ in range(max(0, n - 1))]
        s.ints = pool(r.u30); s.uints = pool(r.u30); s.doubles = pool(lambda: r.raw(8)); s.strings = pool(lambda: r.raw(r.u30()))
        s.ns = pool(lambda: (r.u8(), r.u30())); s.nssets = pool(lambda: [r.u30() for _ in range(r.u30())])
        def mn():
            k = r.u8()
            if k in (0x07, 0x0D): return (k, r.u30(), r.u30())
            if k in (0x0F, 0x10): return (k, r.u30())
            if k in (0x11, 0x12): return (k,)
            if k in (0x09, 0x0E): return (k, r.u30(), r.u30())
            if k in (0x1B, 0x1C): return (k, r.u30())
            if k == 0x1D: t = r.u30(); return (k, t, tuple(r.u30() for _ in range(r.u30())))
            raise ValueError('multiname kind %#x' % k)
        s.names = pool(mn); a = r.p
        def traits():
            out = []
            for _ in range(r.u30()):
                n = r.u30(); k = r.u8(); t = {'name': n, 'kind': k & 15}
                if k & 15 in (0, 6):
                    r.u30(); r.u30(); t['at'] = r.p - a; v = r.u30(); t['end'] = r.p - a
                    if v: r.u8()
                else: r.u30(); t['index'] = r.u30()
                if k & 0x40: [r.u30() for _ in range(r.u30())]
                out.append(t)
            return out
        for _ in range(r.u30()):                                   # method_info
            n = r.u30(); r.u30(); [r.u30() for _ in range(n)]; r.u30(); f = r.u8()
            if f & 8: [(r.u30(), r.u8()) for _ in range(r.u30())]
            if f & 0x80: [r.u30() for _ in range(n)]
        for _ in range(r.u30()): r.u30(); n = r.u30(); [r.u30() for _ in range(2 * n)]
        nc = r.u30(); s.classes = {}; inst = []
        for _ in range(nc):
            n = r.u30(); r.u30(); f = r.u8()
            if f & 8: r.u30()
            [r.u30() for _ in range(r.u30())]; it = r.u30(); inst.append((n, it, traits()))
        for i in range(nc): ct = r.u30(); s.classes[s.full(inst[i][0])] = (inst[i][1], inst[i][2], traits(), ct)
        for _ in range(r.u30()): r.u30(); traits()
        s.middle = data[a:r.p]; s.edits = []; s.bodies = []
        for _ in range(r.u30()):
            m = r.u30(); st = [r.u30() for _ in range(4)]; code = r.raw(r.u30()); ex = [[r.u30() for _ in range(5)] for _ in range(r.u30())]; t0 = r.p; traits()
            s.bodies.append({'m': m, 'st': st, 'code': code, 'ex': ex, 'traits': data[t0:r.p]})
        s.rest = data[r.p:]

    def full(s, n):
        m = s.names[n]
        if m[0] not in (7, 13): return '?'
        ns = s.ns[m[1]][1]; pkg = s.strings[ns].decode() if ns else ''; return (pkg + '.' if pkg else '') + s.strings[m[2]].decode()

    # ---- constants: found, or added at the end of their pool (numbers already in use do not move)
    def string(s, t):
        b = t.encode()
        if b not in s.strings[1:]: s.strings.append(b)
        return s.strings.index(b, 1)
    def _add(s, lst, v):
        if v not in lst[1:]: lst.append(v)
        return lst.index(v, 1)
    def name(s, t):
        """'flash.net.URLRequest' or 'trace': a public name"""
        pkg, _, n = t.rpartition('.'); ns = s._add(s.ns, (0x16, s.string(pkg))); return s._add(s.names, (7, ns, s.string(n)))

    def method(s, cls, name):
        it, inst, stat, ct = s.classes[cls]
        if name == '<init>': m = it
        else:
            hit = [t for t in inst + stat if t['kind'] in (1, 2, 3) and s.strings[s.names[t['name']][2]].decode() == name]
            if len(hit) != 1: raise KeyError('%s.%s' % (cls, name))
            m = hit[0]['index']
        return next(b for b in s.bodies if b['m'] == m)
    def member(s, cls, name):
        """name (with its namespace) of a member of a class, private or not"""
        return next(t['name'] for t in s.classes[cls][1] + s.classes[cls][2] if s.strings[s.names[t['name']][2]].decode() == name)

    def constant(s, cls, name, text):
        """new value of a public static const String"""
        t = next(t for t in s.classes[cls][2] if s.strings[s.names[t['name']][2]].decode() == name); new = u30(s.string(text)); s.edits.append((t['at'], t['end'], new))
        b = next(b for b in s.bodies if b['m'] == s.classes[cls][3]); setter = b'\x68' + u30(t['name'])                  # the class sets it again when it starts
        old = b'\x2c' + s.middle[t['at']:t['end']] + setter; b['code'] = b['code'].replace(old, b'\x2c' + new + setter)

    def assemble(s, code):
        out = bytearray(); labels = {}; fix = []
        for ins in code:
            if ins[0] == ':': labels[ins[1]] = len(out); continue
            op, kinds = OPS[ins[0]]; out.append(op)
            for k, v in zip(kinds, ins[1:]):
                if k == 's': out += u30(s.string(v))
                elif k == 'n': out += u30(v if isinstance(v, int) else s.name(v))
                elif k == 'u': out += u30(v)
                elif k == 'b': out += struct.pack('b', v)
                elif k == 'j': fix.append((len(out), v)); out += b'\0\0\0'
        for p, l in fix: out[p:p + 3] = struct.pack('<i', labels[l] - p - 3)[:3]
        return bytes(out)

    def prepend(s, cls, name, code, stack=4, locals_=0):
        b = s.method(cls, name); new = s.assemble(code); at = 2 if b['code'][:2] == b'\xd0\x30' else 0       # after getlocal0, pushscope
        b['code'] = b['code'][:at] + new + b['code'][at:]; n = len(new)
        for e in b['ex']: e[0] += n; e[1] += n; e[2] += n
        b['st'][0] = max(b['st'][0], stack); b['st'][1] += locals_
    def replace(s, cls, name, code, stack=8, locals_=8):
        b = s.method(cls, name); b.update(code=s.assemble([('getlocal0',), ('pushscope',)] + code), ex=[], traits=u30(0))
        b['st'] = [max(stack, b['st'][0]), max(locals_, b['st'][1]), b['st'][2], max(b['st'][3], b['st'][2] + 2)]

    def save(s):
        mid = s.middle
        for x, y, v in sorted(s.edits, reverse=True): mid = mid[:x] + v + mid[y:]
        def pool(l, w): return (u30(len(l)) if len(l) > 1 else b'\0') + b''.join(w(x) for x in l[1:])
        def mn(m): return bytes([m[0]]) + (u30(m[1]) + u30(len(m[2])) + b''.join(map(u30, m[2])) if m[0] == 0x1D else b''.join(map(u30, m[1:])))
        out = s.version + pool(s.ints, u30) + pool(s.uints, u30) + pool(s.doubles, bytes) + pool(s.strings, lambda x: u30(len(x)) + x) + pool(s.ns, lambda n: bytes([n[0]]) + u30(n[1]))
        out += pool(s.nssets, lambda n: u30(len(n)) + b''.join(map(u30, n))) + pool(s.names, mn) + mid + u30(len(s.bodies))
        for b in s.bodies: out += u30(b['m']) + b''.join(map(u30, b['st'])) + u30(len(b['code'])) + b['code'] + u30(len(b['ex'])) + b''.join(u30(x) for e in b['ex'] for x in e) + b['traits']
        return out + s.rest


def patch_gamekit(data, maker='recycle'):
    """the game makers of Ace and Mulch (games\\recycle, games\\bomber: ...GamekitApp.swf, ...GamePlayer.swf) in Ruffle"""
    s = Swf(data); d = 'mx.managers.dragClasses.DragProxy'; abc = s.find('com.mockingbirdgames.events.RenderEvent')
    # Things dragged from the box could not be dropped on the map: in Ruffle, hitTestPoint() with shapes never finds an object that has a mask,
    # and the map has one. For these objects the rectangle of the mask answers:
    #     if (param1.visible && param1.mask) { if (param1.mask.hitTestPoint(param2.x, param2.y, false)) param3.push(param1); return; }
    if any(d in a.classes for a in map(s.abc, s.abcs())):
        s.find(d).prepend(d, 'getObjectsUnderPoint', [
            ('getlocal1',), ('getproperty', 'visible'), ('iffalse', 'go'), ('getlocal1',), ('getproperty', 'mask'), ('iffalse', 'go'),
            ('getlocal1',), ('getproperty', 'mask'), ('getlocal2',), ('getproperty', 'x'), ('getlocal2',), ('getproperty', 'y'), ('pushfalse',), ('callproperty', 'hitTestPoint', 3), ('iffalse', 'end'),
            ('getlocal3',), ('getlocal1',), ('callpropvoid', 'push', 1), (':', 'end'), ('returnvoid',), (':', 'go')], stack=6)
    # Their own event has the name of a Flash event, which then reached code that does not expect it: an error for each object and each frame.
    abc.constant('com.mockingbirdgames.events.RenderEvent', 'RENDER', 'gameRender')
    # iFunk: a game may have the song "ifunk-<id>" instead of the usual one; the launcher serves it. In SceneManager.playMusic(id):
    #     if (id && id.indexOf("ifunk-") == 0) { if (muteSounds || muteMusic) return; stopMusic();
    #         musicChannel = new Sound(new URLRequest("__ifunk/recycle/" + id + ".mp3")).play(0, 9999, new SoundTransform(musicVolume)); return; }
    m = 'com.mockingbirdgames.engine.SceneManager'; abc = s.find(m); ch = abc.member(m, 'musicChannel')
    abc.prepend(m, 'playMusic', [
        ('getlocal1',), ('iffalse', 'go'), ('getlocal1',), ('pushstring', 'ifunk-'), ('callproperty', 'indexOf', 1), ('pushbyte', 0), ('equals',), ('iffalse', 'go'),
        ('getlocal0',), ('getproperty', 'muteSounds'), ('iftrue', 'end'), ('getlocal0',), ('getproperty', 'muteMusic'), ('iftrue', 'end'), ('getlocal0',), ('callpropvoid', abc.member(m, 'stopMusic'), 0),
        ('getlocal0',), ('findpropstrict', 'flash.media.Sound'), ('findpropstrict', 'flash.net.URLRequest'), ('pushstring', '__ifunk/%s/' % maker), ('getlocal1',), ('add',), ('pushstring', '.mp3'), ('add',),
        ('constructprop', 'flash.net.URLRequest', 1), ('constructprop', 'flash.media.Sound', 1), ('pushbyte', 0), ('pushshort', 9999), ('findpropstrict', 'flash.media.SoundTransform'), ('getlocal0',), ('getproperty', 'musicVolume'),
        ('constructprop', 'flash.media.SoundTransform', 1), ('callproperty', 'play', 3), ('setproperty', ch), (':', 'end'), ('returnvoid',), (':', 'go')], stack=9)
    return s.save()


class Swf:
    def __init__(s, data):
        s.sig = data[:3]; s.ver = data[3]; body = zlib.decompress(data[8:]) if s.sig == b'CWS' else data[8:]
        n = (5 + (body[0] >> 3) * 4 + 7) // 8 + 4; s.head = body[:n]; s.tags = []; r = Reader(body, n)
        while r.p < len(body):
            h = r.u16(); ln = h & 63
            if ln == 63: ln = struct.unpack('<I', r.raw(4))[0]
            s.tags.append([h >> 6, r.raw(ln)])
            if h >> 6 == 0: break
        s.code = {}
    def abcs(s): return [i for i, t in enumerate(s.tags) if t[0] in (72, 82)]
    def abc(s, i):
        """the parsed code of tag number i; changes to it are written by save()"""
        if i not in s.code:
            c, b = s.tags[i]; at = b.index(b'\0', 4) + 1 if c == 82 else 0; s.code[i] = (b[:at], Abc(b[at:]))
        return s.code[i][1]
    def find(s, cls): return next(a for a in map(s.abc, s.abcs()) if cls in a.classes)
    def save(s):
        out = bytearray(s.head)
        for i, (c, b) in enumerate(s.tags):
            if i in s.code: b = s.code[i][0] + s.code[i][1].save()
            out += struct.pack('<HI', c << 6 | 63, len(b)) + b
        return b'CWS' + bytes([s.ver]) + struct.pack('<I', len(out) + 8) + zlib.compress(bytes(out), 9)
