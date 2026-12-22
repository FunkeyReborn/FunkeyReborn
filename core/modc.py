"""modc - mini ActionScript compiler for U.B. Funkeys mods.

Compiles a small JavaScript/AS2-like language to Flash 5 style AS actions
(runs on Flash Player 8+). Supported:
  var, function (anonymous or named), if/else, while, for(;;), return, blocks,
  = += -= *= /= ++ --  (as statements), member/index/call/new, object and array
  literals, ternary, && || ! - typeof, + - * / %, == != === !== < > <= >=,
  strings, numbers, true/false/null/undefined, this, // and /* */ comments.
Not supported: break/continue, try/catch, for-in, switch, classes (use prototypes).
"""
import re, struct, sys, zlib

# ---------------------------------------------------------------- lexer
TOK = re.compile(r'''
   (?P<ws>\s+|//[^\n]*|/\*.*?\*/)
 | (?P<num>0x[0-9a-fA-F]+|\d+\.?\d*(?:[eE][+-]?\d+)?|\.\d+)
 | (?P<str>"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*')
 | (?P<id>[A-Za-z_$][A-Za-z_0-9$]*)
 | (?P<op>===|!==|==|!=|<=|>=|&&|\|\||\+\+|--|\+=|-=|\*=|/=|[{}()\[\];,.:?<>=+\-*/%!])
''', re.X | re.S)
ESC = {'n': '\n', 'r': '\r', 't': '\t', '\\': '\\', '"': '"', "'": "'", '0': '\0'}

def lex(src):
    out = []; p = 0
    while p < len(src):
        m = TOK.match(src, p)
        if not m: raise SyntaxError('bad character %r at line %d' % (src[p], src.count('\n', 0, p) + 1))
        p = m.end(); k = m.lastgroup
        if k == 'ws': continue
        v = m.group(k)
        if k == 'str':
            v = re.sub(r'\\(.)', lambda mm: ESC.get(mm.group(1), mm.group(1)), v[1:-1])
        elif k == 'num':
            v = int(v, 16) if v.startswith('0x') else (float(v) if re.search(r'[.eE]', v) else int(v))
        out.append((k, v, src.count('\n', 0, m.start()) + 1))
    out.append(('eof', None, 0)); return out

# ---------------------------------------------------------------- parser (AST = tuples)
class Parser:
    def __init__(self, src): self.t = lex(src); self.i = 0
    def peek(self): return self.t[self.i]
    def nxt(self): x = self.t[self.i]; self.i += 1; return x
    def is_(self, v):
        k, x, _ = self.peek(); return k in ('op', 'id') and x == v
    def eat(self, v):
        if self.is_(v): self.i += 1; return True
        return False
    def need(self, v):
        if not self.eat(v):
            raise SyntaxError('line %d: expected %r, got %r' % (self.peek()[2], v, self.peek()[1]))
    def ident(self):
        k, v, l = self.nxt()
        if k != 'id': raise SyntaxError('line %d: identifier expected' % l)
        return v
    def program(self):
        s = []
        while self.peek()[0] != 'eof': s.append(self.stmt())
        return s
    def block(self):
        self.need('{'); s = []
        while not self.is_('}'): s.append(self.stmt())
        self.need('}'); return ('block', s)
    def stmt(self):
        if self.is_('{'): return self.block()
        if self.eat(';'): return ('block', [])
        if self.eat('var'):
            ds = []
            while True:
                n = self.ident(); e = self.expr() if self.eat('=') else None
                ds.append(('var', n, e))
                if not self.eat(','): break
            self.eat(';'); return ('block', ds)
        if self.is_('function') and self.t[self.i + 1][0] == 'id':
            self.i += 1; n = self.ident(); f = self.func_rest()
            return ('var', n, f)
        if self.eat('if'):
            self.need('('); c = self.expr(); self.need(')'); a = self.stmt()
            b = self.stmt() if self.eat('else') else None
            return ('if', c, a, b)
        if self.eat('while'):
            self.need('('); c = self.expr(); self.need(')'); return ('while', c, self.stmt())
        if self.eat('for'):
            self.need('(')
            _v = 1 if self.is_('var') else 0
            if self.t[self.i + _v][0] == 'id' and self.t[self.i + _v + 1][1] == 'in':
                self.i += _v; _n = self.ident(); self.i += 1
                _o = self.expr(); self.need(')'); return ('forin', _n, bool(_v), _o, self.stmt())
            init = None if self.is_(';') else self.simple()
            self.need(';'); c = ('lit', True) if self.is_(';') else self.expr(); self.need(';')
            step = None if self.is_(')') else self.simple()
            self.need(')'); body = self.stmt()
            return ('block', ([init] if init else []) + [('while', c, ('block', [body] + ([step] if step else [])))])
        if self.eat('return'):
            e = None if (self.is_(';') or self.is_('}')) else self.expr()
            self.eat(';'); return ('return', e)
        if self.is_('break') or self.is_('continue'):
            raise SyntaxError('line %d: break/continue are not supported' % self.peek()[2])
        s = self.simple(); self.eat(';'); return s
    def simple(self):
        if self.eat('var'):
            n = self.ident(); e = self.expr() if self.eat('=') else None
            return ('var', n, e)
        e = self.expr()
        for op in ('=', '+=', '-=', '*=', '/='):
            if self.eat(op):
                v = self.expr()
                if op != '=': v = ('bin', op[0], e, v)
                return ('assign', e, v)
        if self.eat('++'): return ('assign', e, ('bin', '+', e, ('lit', 1)))
        if self.eat('--'): return ('assign', e, ('bin', '-', e, ('lit', 1)))
        return ('expr', e)
    def func_rest(self):
        self.need('('); ps = []
        while not self.is_(')'):
            ps.append(self.ident())
            if not self.eat(','): break
        self.need(')'); b = self.block(); return ('func', ps, b)
    def expr(self): return self.ternary()
    def ternary(self):
        c = self.binary(0)
        if self.eat('?'):
            a = self.expr(); self.need(':'); b = self.expr(); return ('cond', c, a, b)
        return c
    LEVELS = [['||'], ['&&'], ['==', '!=', '===', '!=='], ['<', '>', '<=', '>='], ['+', '-'], ['*', '/', '%']]
    def binary(self, lv):
        if lv == len(self.LEVELS): return self.unary()
        l = self.binary(lv + 1)
        while self.peek()[0] == 'op' and self.peek()[1] in self.LEVELS[lv]:
            op = self.nxt()[1]; r = self.binary(lv + 1); l = ('bin', op, l, r)
        return l
    def unary(self):
        if self.eat('!'): return ('not', self.unary())
        if self.eat('-'): return ('neg', self.unary())
        if self.eat('typeof'): return ('typeof', self.unary())
        if self.eat('new'):
            if self.peek()[0] != 'id': raise SyntaxError('line %d: bad new' % self.peek()[2])
            target = ('id', self.ident())
            while self.eat('.'): target = ('mem', target, ('lit', self.ident()))
            args = self.args() if self.is_('(') else []
            return self.postfix(('new', target, args))
        return self.postfix(self.primary())
    def args(self):
        self.need('('); a = []
        while not self.is_(')'):
            a.append(self.expr())
            if not self.eat(','): break
        self.need(')'); return a
    def postfix(self, e):
        while True:
            if self.eat('.'): e = ('mem', e, ('lit', self.ident()))
            elif self.eat('['):
                i = self.expr(); self.need(']'); e = ('mem', e, i)
            elif self.is_('('): e = ('call', e, self.args())
            else: return e
    def primary(self):
        k, v, l = self.nxt()
        if k == 'num' or k == 'str': return ('lit', v)
        if k == 'id':
            if v in ('true', 'false'): return ('lit', v == 'true')
            if v == 'null': return ('lit', None)
            if v == 'undefined': return ('undef',)
            if v == 'function': return self.func_rest()
            return ('id', v)
        if k == 'op':
            if v == '(':
                e = self.expr(); self.need(')'); return e
            if v == '[':
                els = []
                while not self.is_(']'):
                    els.append(self.expr())
                    if not self.eat(','): break
                self.need(']'); return ('array', els)
            if v == '{':
                ps = []
                while not self.is_('}'):
                    kk, kv, _ = self.nxt(); ps.append((str(kv), self.need(':') or self.expr()))
                    if not self.eat(','): break
                self.need('}'); return ('object', ps)
        raise SyntaxError('line %d: unexpected %r' % (l, v))

# ---------------------------------------------------------------- code generator
def action(op, body=b''): return bytes([op]) + (struct.pack('<H', len(body)) + body if op >= 0x80 else b'')
def cstr(s): return s.encode('utf-8') + b'\0'
def push(v):
    if v is None: b = b'\x02'
    elif v is True: b = b'\x05\x01'
    elif v is False: b = b'\x05\x00'
    elif isinstance(v, str): b = b'\x00' + cstr(v)
    elif isinstance(v, int) and -2**31 <= v < 2**31: b = b'\x07' + struct.pack('<i', v)
    else:
        d = struct.pack('<d', float(v)); b = b'\x06' + d[4:] + d[:4]
    return action(0x96, b)
PUSH_UNDEF = action(0x96, b'\x03')
A = dict(Pop=0x17, GetVariable=0x1C, SetVariable=0x1D, Add2=0x47, Sub=0x0B, Mul=0x0C, Div=0x0D, Mod=0x3F,
         Eq2=0x49, SEq=0x66, Less2=0x48, Greater=0x67, Not=0x12, TypeOf=0x44, Dup=0x4C, Ret=0x3E,
         GetMember=0x4E, SetMember=0x4F, CallFunc=0x3D, CallMethod=0x52, NewObject=0x40, NewMethod=0x53,
         InitObject=0x43, InitArray=0x42, DefLocal=0x3C, DefLocal2=0x41)
def op(n): return action(A[n])
def jump(o): return action(0x99, struct.pack('<h', o))
def jif(o): return action(0x9D, struct.pack('<h', o))
BIN = {'+': 'Add2', '-': 'Sub', '*': 'Mul', '/': 'Div', '%': 'Mod', '==': 'Eq2', '===': 'SEq', '<': 'Less2', '>': 'Greater'}

def gen_expr(e):
    t = e[0]
    if t == 'lit': return push(e[1])
    if t == 'undef': return PUSH_UNDEF
    if t == 'id':
        return push('this') + op('GetVariable') if e[1] == 'this' else push(e[1]) + op('GetVariable')
    if t == 'mem': return gen_expr(e[1]) + gen_expr(e[2]) + op('GetMember')
    if t == 'not': return gen_expr(e[1]) + op('Not')
    if t == 'neg': return push(0) + gen_expr(e[1]) + op('Sub')
    if t == 'typeof': return gen_expr(e[1]) + op('TypeOf')
    if t == 'bin':
        o = e[1]
        if o == '&&':
            r = gen_expr(e[3]); return gen_expr(e[2]) + op('Dup') + op('Not') + jif(len(op('Pop')) + len(r)) + op('Pop') + r
        if o == '||':
            r = gen_expr(e[3]); return gen_expr(e[2]) + op('Dup') + jif(len(op('Pop')) + len(r)) + op('Pop') + r
        l, r = gen_expr(e[2]), gen_expr(e[3])
        if o in BIN: return l + r + op(BIN[o])
        if o == '!=': return l + r + op('Eq2') + op('Not')
        if o == '!==': return l + r + op('SEq') + op('Not')
        if o == '<=': return l + r + op('Greater') + op('Not')
        if o == '>=': return l + r + op('Less2') + op('Not')
        raise SyntaxError('operator ' + o)
    if t == 'cond':
        a, b = gen_expr(e[2]), gen_expr(e[3])
        return gen_expr(e[1]) + op('Not') + jif(len(a) + 5) + a + jump(len(b)) + b
    if t == 'array':
        c = b''.join(gen_expr(x) for x in reversed(e[1]))
        return c + push(len(e[1])) + op('InitArray')
    if t == 'object':
        c = b''.join(push(k) + gen_expr(v) for k, v in e[1])
        return c + push(len(e[1])) + op('InitObject')
    if t == 'func':
        body = gen_block(e[2][1])
        hdr = cstr('') + struct.pack('<H', len(e[1])) + b''.join(cstr(p) for p in e[1]) + struct.pack('<H', len(body))
        return action(0x9B, hdr) + body
    if t == 'call':
        c = b''.join(gen_expr(x) for x in reversed(e[2])) + push(len(e[2]))
        f = e[1]
        if f[0] == 'mem': return c + gen_expr(f[1]) + gen_expr(f[2]) + op('CallMethod')
        if f[0] == 'id' and f[1] != 'this': return c + push(f[1]) + op('CallFunc')
        raise SyntaxError('unsupported call target')
    if t == 'new':
        c = b''.join(gen_expr(x) for x in reversed(e[2])) + push(len(e[2]))
        f = e[1]
        if f[0] == 'id': return c + push(f[1]) + op('NewObject')
        return c + gen_expr(f[1]) + gen_expr(f[2]) + op('NewMethod')
    raise SyntaxError('expr ' + t)

def gen_stmt(s):
    t = s[0]
    if t == 'block': return gen_block(s[1])
    if t == 'var':
        if s[2] is None: return push(s[1]) + op('DefLocal2')
        return push(s[1]) + gen_expr(s[2]) + op('DefLocal')
    if t == 'expr': return gen_expr(s[1]) + op('Pop')
    if t == 'assign':
        tg = s[1]
        if tg[0] == 'id': return push(tg[1]) + gen_expr(s[2]) + op('SetVariable')
        if tg[0] == 'mem': return gen_expr(tg[1]) + gen_expr(tg[2]) + gen_expr(s[2]) + op('SetMember')
        raise SyntaxError('bad assignment target')
    if t == 'return': return (gen_expr(s[1]) if s[1] else PUSH_UNDEF) + op('Ret')
    if t == 'if':
        a = gen_stmt(s[2]); c = gen_expr(s[1]) + op('Not')
        if s[3] is None: return c + jif(len(a)) + a
        b = gen_stmt(s[3]); return c + jif(len(a) + 5) + a + jump(len(b)) + b
    if t == 'forin':
        # enumerate2 pushes every key then a null terminator; register 0 holds the current key
        body = push(s[1]) + action(0x96, b'\x04\x00') + (op('DefLocal') if s[2] else op('SetVariable')) + gen_stmt(s[4])
        head = action(0x87, b'\x00') + push(None) + op('Eq2')
        return gen_expr(s[3]) + action(0x55) + head + jif(len(body) + 5) + body + jump(-(len(head) + 5 + len(body) + 5))
    if t == 'while':
        c = gen_expr(s[1]) + op('Not'); b = gen_stmt(s[2])
        return c + jif(len(b) + 5) + b + jump(-(len(c) + 5 + len(b) + 5))
    raise SyntaxError('stmt ' + t)

def gen_block(stmts): return b''.join(gen_stmt(s) for s in stmts)
def compile_source(src): return gen_block(Parser(src).program())

# ---------------------------------------------------------------- SWF writer
def rect(w, h):
    nb = max(w, h).bit_length() + 1
    bits = '{:05b}'.format(nb) + ''.join(format(v & ((1 << nb) - 1), '0%db' % nb) for v in (0, w, 0, h))
    bits += '0' * (-len(bits) % 8); return int(bits, 2).to_bytes(len(bits) // 8, 'big')
def tag(code, body=b''):
    if len(body) < 63: return struct.pack('<H', (code << 6) | len(body)) + body
    return struct.pack('<HI', (code << 6) | 63, len(body)) + body
def make_swf(code, version=8, w=11000, h=8000):
    body = rect(w, h) + struct.pack('<HH', 12 << 8, 1)
    body += tag(9, b'\xff\xff\xff') + tag(12, code + b'\0') + tag(1) + tag(0)
    full = b'FWS' + bytes([version]) + struct.pack('<I', 8 + len(body)) + body
    return b'CWS' + full[3:8] + zlib.compress(full[8:], 9)

# ---------------------------------------------------------------- SWF patcher
def read_swf(data):
    sig, ver = data[:3], data[3]
    d = zlib.decompress(data[8:]) if sig == b'CWS' else data[8:]
    nb = d[0] >> 3; pos = (5 + 4 * nb + 7) // 8 + 4; hdr = d[:pos]; tags = []
    while pos < len(d):
        h = struct.unpack_from('<H', d, pos)[0]; pos += 2; code, ln = h >> 6, h & 63
        if ln == 63: ln = struct.unpack_from('<I', d, pos)[0]; pos += 4
        tags.append((code, d[pos:pos + ln])); pos += ln
    return sig, ver, hdr, tags
def write_swf(sig, ver, hdr, tags):
    body = hdr + b''.join(tag(c, b) for c, b in tags)
    full = b'FWS' + bytes([ver]) + struct.pack('<I', 8 + len(body)) + body
    return (b'CWS' + full[3:8] + zlib.compress(full[8:], 9)) if sig == b'CWS' else full

MARK = b'ModSDK-bootstrap'
def patch_main(swf_bytes, boot_codes, fps=None):
    """Insert one bootstrap DoAction per code block, in order, after the last root DoAction of frame 1 (idempotent)."""
    if isinstance(boot_codes, bytes): boot_codes = [boot_codes]
    sig, ver, hdr, tags = read_swf(swf_bytes)
    tags = [t for t in tags if not (t[0] == 12 and MARK in t[1])]
    first_show = next(i for i, t in enumerate(tags) if t[0] == 1)
    last_do = max([i for i, t in enumerate(tags[:first_show]) if t[0] == 12] or [first_show - 1])
    for n, code in enumerate(boot_codes):
        boot = push(MARK.decode() + str(n)) + op('Pop') + code + b'\0'
        tags.insert(last_do + 1 + n, (12, boot))
    if fps: hdr = hdr[:-4] + struct.pack('<H', int(fps) * 256) + hdr[-2:]
    return write_swf(sig, ver, hdr, tags), last_do + 1

def name_shapes(swf_bytes, sprite_id, shapes):
    """Give unnamed shapes inside a sprite an instance name, so AS can hide/move them.
    shapes = {shape_id: name}. Each shape is wrapped in a new one-frame sprite placed with that name."""
    sig, ver, hdr, tags = read_swf(swf_bytes)
    used = set()
    for c, b in tags:
        if c in (2, 22, 32, 83, 34, 7, 39, 10, 48, 75, 11, 33, 37, 6, 21, 35, 36, 20, 14, 18, 46, 84, 60):
            used.add(struct.unpack_from('<H', b, 0)[0])
    nid = max(used) + 1
    wrap = {}
    for sid in shapes: wrap[sid] = nid; nid += 1
    out = []
    for c, b in tags:
        if c == 39 and struct.unpack_from('<H', b, 0)[0] == sprite_id:
            for sid, wid in wrap.items():
                inner = tag(26, bytes([0x02]) + struct.pack('<HH', 1, sid)) + tag(1) + tag(0)
                out.append((39, struct.pack('<HH', wid, 1) + inner))
            head, body = b[:4], b[4:]
            pos = 0; nb = b''
            while pos < len(body):
                h = struct.unpack_from('<H', body, pos)[0]; p0 = pos; pos += 2
                code, ln = h >> 6, h & 63
                if ln == 63: ln = struct.unpack_from('<I', body, pos)[0]; pos += 4
                t = body[pos:pos + ln]; pos += ln
                if code == 26 and t[0] & 0x02 and not t[0] & 0xF8 & ~0x04:
                    cid = struct.unpack_from('<H', t, 3)[0]
                    if cid in wrap:
                        t = bytes([t[0] | 0x20]) + t[1:3] + struct.pack('<H', wrap[cid]) + t[5:] + shapes[cid].encode() + b'\0'
                nb += tag(code, t)
            out.append((39, head + nb))
        else:
            out.append((c, b))
    return write_swf(sig, ver, hdr, out)

if __name__ == '__main__':
    import argparse
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True)
    c = sub.add_parser('mod', help='compile script.mod -> mod.swf'); c.add_argument('src'); c.add_argument('out')
    p = sub.add_parser('patch', help='patch Main.swf with the mod loader'); p.add_argument('main_swf'); p.add_argument('core', nargs='+'); p.add_argument('out')
    a = ap.parse_args()
    if a.cmd == 'mod':
        open(a.out, 'wb').write(make_swf(compile_source(open(a.src, encoding='utf-8').read())))
    else:
        out, idx = patch_main(open(a.main_swf, 'rb').read(), [compile_source(open(f, encoding='utf-8').read()) for f in a.core])
        open(a.out, 'wb').write(out); print('patched; bootstrap inserted at tag', idx)
