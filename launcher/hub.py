"""The real U.B. Funkeys hub (the USB portal the toys stand on), without its 2007 driver.

    py launcher/hub.py            shows what the hub says (leave it running and put a Funkey on)

What the hub is, worked out from the original MegaByte.exe:
  USB 0E4C:7288.  Control request A0 00 (8 bytes in) starts it, A0 02 stops it; then its first IN endpoint sends reports of 7 bytes:
  b0..b3 = low 8 bits of four 10 bit measures, b4 = their high bits (2 each), b5 b6 = reference (little endian; under 10 = nothing on the hub).
  A toy holds four resistors.  ohms = (measure - reference) * 100000 / (1023 - measure), and each one stands for a digit 0-9 (LOW/HIGH).
  digits a b c d: toy number = a + 10b + 100c, and d must be (a + b + c) mod 10.  Scratch is 71 = 00000047, its id in funkeys.rdf.

Access: Windows = WinUSB (the hub needs that driver once, see docs/HUB.md), Linux = usbfs, macOS = libusb.  Standard library only.
"""
import ctypes, ctypes.util, glob, json, os, struct, sys, threading, time

VID, PID = 0x0E4C, 0x7288
LOW = (7820, 23460, 42780, 69460, 108100, 154100, 227700, 338100, 522100, 844100)
HIGH = (19180, 37540, 60220, 91540, 136900, 190900, 277300, 406900, 642900, 1035900)
NONE, BAD = -1, -2                 # nothing on the hub; something that cannot be read (being put down, dirty contacts)


class HubError(Exception):
    """str(e) is one of: driver | denied | gone | io"""


def ohms(r):
    v = [r[i] + 256 * (r[4] >> 2 * i & 3) for i in range(4)]; ref = r[5] | r[6] << 8
    return [0 if x == 1023 else (x - ref) * 100000 // (1023 - x) for x in v], ref


def decode(r):
    """report of 7 bytes -> toy number, NONE or BAD"""
    if len(r) < 7: return BAD
    v, ref = ohms(r)
    if ref < 10: return NONE
    d = [next((n for n in range(10) if LOW[n] <= x <= HIGH[n]), None) for x in v]
    if None in d or (d[0] + d[1] + d[2]) % 10 != d[3]: return BAD
    return d[0] + 10 * d[1] + 100 * d[2]


def digits(r):
    """the four digits of a report; None = this contact does not touch, -1 = a value that is no digit"""
    return [None if x == 0 or x > HIGH[9] else next((n for n in range(10) if LOW[n] <= x <= HIGH[n]), -1) for x in ohms(r)[0]]


def repair(r):
    """like decode, but when just one of the four contacts does not touch, the check digit gives the missing one"""
    t = decode(r)
    if t != BAD or len(r) < 7: return t
    d = digits(r)
    if d.count(None) != 1 or -1 in d: return BAD
    i = d.index(None); d[i] = 0; d[i] = sum(d[:3]) % 10 if i == 3 else (d[3] - sum(d[:3])) % 10
    return d[0] + 10 * d[1] + 100 * d[2]


def encode(number, ref=20):
    """toy number -> the report a hub would send (tests)"""
    if number == NONE: return bytes(7)
    a, b, c = number % 10, number // 10 % 10, number // 100 % 10; v = []
    for n in (a, b, c, (a + b + c) % 10):
        o = (LOW[n] + HIGH[n]) / 2; v.append(round((1023 * o + 100000 * ref) / (100000 + o)))
    return bytes([x & 255 for x in v] + [sum((x >> 8) << 2 * i for i, x in enumerate(v)), ref & 255, ref >> 8])


# ---------------------------------------------------------------- Windows: WinUSB
class WinHub:
    @staticmethod
    def entries():
        """[(instance, driver service, interface guids)] of every hub this PC has seen"""
        import winreg as w
        out = []; base = r'SYSTEM\CurrentControlSet\Enum\USB\VID_%04X&PID_%04X' % (VID, PID)
        def val(k, n):
            try: return w.QueryValueEx(k, n)[0]
            except OSError: return None
        try: root = w.OpenKey(w.HKEY_LOCAL_MACHINE, base)
        except OSError: return out
        with root:
            for i in range(w.QueryInfoKey(root)[0]):
                inst = w.EnumKey(root, i); g = []
                try:
                    with w.OpenKey(root, inst) as k: srv = val(k, 'Service') or ''
                    with w.OpenKey(root, inst + r'\Device Parameters') as k:
                        g = val(k, 'DeviceInterfaceGUIDs') or val(k, 'DeviceInterfaceGUID') or []
                        g = [g] if isinstance(g, str) else list(g)
                except OSError: pass
                out.append((inst, srv, g + ['{a5dcbf10-6530-11d2-901f-00c04fb951ed}']))
        return out

    @staticmethod
    def present(inst):
        """is this hub plugged in now? Works without any driver (Windows calls it an unknown device then)"""
        try: node = ctypes.c_uint32(); return ctypes.WinDLL('cfgmgr32').CM_Locate_DevNodeW(ctypes.byref(node), ctypes.c_wchar_p('USB\\VID_%04X&PID_%04X\\%s' % (VID, PID, inst)), 0) == 0
        except (OSError, AttributeError): return False

    @classmethod
    def find(cls):
        """-> opened hub, None when there is none"""
        k32 = ctypes.WinDLL('kernel32', use_last_error=True); k32.CreateFileW.restype = ctypes.c_void_p
        k32.CreateFileW.argtypes = [ctypes.c_wchar_p, ctypes.c_uint32, ctypes.c_uint32, ctypes.c_void_p, ctypes.c_uint32, ctypes.c_uint32, ctypes.c_void_p]
        k32.CloseHandle.argtypes = [ctypes.c_void_p]; plugged = None
        for inst, srv, guids in cls.entries():
            if srv.lower() != 'winusb' and cls.present(inst): plugged = 'driver'
            for g in guids:
                path = '\\\\?\\usb#vid_%04x&pid_%04x#%s#%s' % (VID, PID, inst.lower(), g.lower())
                h = k32.CreateFileW(path, 0xC0000000, 3, None, 3, 0x40000080, None)
                if h in (None, ctypes.c_void_p(-1).value):
                    if ctypes.get_last_error() not in (2, 3): plugged = 'denied' if srv.lower() == 'winusb' else 'driver'          # there, but another program holds it, or another driver
                    continue
                if srv.lower() != 'winusb': k32.CloseHandle(h); plugged = 'driver'; continue
                try: return cls(k32, h)
                except HubError as e: k32.CloseHandle(h); plugged = str(e)
        if plugged: raise HubError(plugged)
        return None

    def __init__(s, k32, h):
        s.k32, s.h = k32, h; s.lib = u = ctypes.WinDLL('winusb', use_last_error=True); P = ctypes.c_void_p
        class Pipe(ctypes.Structure): _fields_ = [('type', ctypes.c_int), ('id', ctypes.c_ubyte), ('size', ctypes.c_ushort), ('interval', ctypes.c_ubyte)]
        class Setup(ctypes.Structure): _pack_ = 1; _fields_ = [('rt', ctypes.c_ubyte), ('rq', ctypes.c_ubyte), ('value', ctypes.c_ushort), ('index', ctypes.c_ushort), ('length', ctypes.c_ushort)]
        s.Setup = Setup
        u.WinUsb_Initialize.argtypes = [P, P]; u.WinUsb_Free.argtypes = [P]
        u.WinUsb_QueryPipe.argtypes = [P, ctypes.c_ubyte, ctypes.c_ubyte, P]
        u.WinUsb_SetPipePolicy.argtypes = [P, ctypes.c_ubyte, ctypes.c_ulong, ctypes.c_ulong, P]
        u.WinUsb_ControlTransfer.argtypes = [P, Setup, P, ctypes.c_ulong, P, P]; u.WinUsb_ReadPipe.argtypes = [P, ctypes.c_ubyte, P, ctypes.c_ulong, P, P]
        w = P()
        if not u.WinUsb_Initialize(h, ctypes.byref(w)): raise HubError('driver')
        s.w = w; s.ep = None; s.pipes = []
        for i in range(8):
            p = Pipe()
            if not u.WinUsb_QueryPipe(w, 0, i, ctypes.byref(p)): break
            s.pipes.append('%02x type %d size %d every %d' % (p.id, p.type, p.size, p.interval))
            if p.id & 0x80 and s.ep is None: s.ep, s.size = p.id, p.size
        if s.ep is None: u.WinUsb_Free(w); raise HubError('io')
        t = ctypes.c_ulong(1000)
        for ep in (s.ep, 0): u.WinUsb_SetPipePolicy(w, ep, 3, 4, ctypes.byref(t))          # PIPE_TRANSFER_TIMEOUT

    def control(s, request):
        b = ctypes.create_string_buffer(8); n = ctypes.c_ulong()
        ok = bool(s.lib.WinUsb_ControlTransfer(s.w, s.Setup(0xA0, request, 0, 0, 8), b, 8, ctypes.byref(n), None))
        s.answer = 'ok, %d bytes %s' % (n.value, b.raw[:n.value].hex(' ')) if ok else 'refused, error %d' % ctypes.get_last_error()
        return ok

    def read(s):
        """-> bytes, b'' when the hub had nothing to say"""
        b = ctypes.create_string_buffer(s.size); n = ctypes.c_ulong()
        if s.lib.WinUsb_ReadPipe(s.w, s.ep, b, s.size, ctypes.byref(n), None): return b.raw[:n.value]
        if ctypes.get_last_error() in (121, 1460): return b''
        raise HubError('gone')

    def close(s): s.lib.WinUsb_Free(s.w); s.k32.CloseHandle(s.h)


# ---------------------------------------------------------------- Linux: usbfs
class LinuxHub:
    @classmethod
    def find(cls):
        for d in glob.glob('/sys/bus/usb/devices/*'):
            try:
                rd = lambda n: open(os.path.join(d, n)).read().strip()
                if int(rd('idVendor'), 16) != VID or int(rd('idProduct'), 16) != PID: continue
                ep = min(int(os.path.basename(e)[3:], 16) for e in glob.glob(d + '/*:*/ep_8*'))
                size = int(open(glob.glob(d + '/*:*/ep_%02x/wMaxPacketSize' % ep)[0]).read(), 16) & 0x7FF
                node = '/dev/bus/usb/%03d/%03d' % (int(rd('busnum')), int(rd('devnum')))
            except (OSError, ValueError, IndexError): continue
            try: return cls(os.open(node, os.O_RDWR), ep, size)
            except PermissionError: raise HubError('denied')
            except OSError: raise HubError('io')
        return None

    def __init__(s, fd, ep, size):
        import fcntl
        s.fd, s.ep, s.size = fd, ep, size; s.ioctl = lambda f, n, b: fcntl.ioctl(f, n, bytearray(b))      # bytearray: the answer is the return value
        try: s.ioctl(fd, 0x8004550F, struct.pack('I', 0))                                 # CLAIMINTERFACE
        except OSError:
            try: s.ioctl(fd, s._no(0xC0000000, 18, struct.calcsize('iiP')), struct.pack('iiP', 0, 0x5516, 0)); s.ioctl(fd, 0x8004550F, struct.pack('I', 0))   # detach the kernel driver first
            except OSError: os.close(fd); raise HubError('denied')

    @staticmethod
    def _no(dir_, nr, size): return dir_ | size << 16 | 0x5500 | nr

    def control(s, request):
        b = ctypes.create_string_buffer(8)
        try: s.ioctl(s.fd, s._no(0xC0000000, 0, struct.calcsize('BBHHHIP')), struct.pack('BBHHHIP', 0xA0, request, 0, 0, 8, 1000, ctypes.addressof(b))); return True
        except OSError: return False

    def read(s):
        import errno
        b = ctypes.create_string_buffer(s.size)
        try: n = s.ioctl(s.fd, s._no(0xC0000000, 2, struct.calcsize('IIIP')), struct.pack('IIIP', s.ep, s.size, 1000, ctypes.addressof(b))); return b.raw[:n]
        except OSError as e:
            if e.errno == errno.ETIMEDOUT: return b''
            raise HubError('gone')

    def close(s): os.close(s.fd)


# ---------------------------------------------------------------- macOS: libusb (brew install libusb, or libusb-1.0.dylib next to this file)
class LibusbHub:
    lib = ctx = None
    @classmethod
    def load(cls):
        if cls.lib: return cls.lib
        here = os.path.dirname(os.path.abspath(__file__))
        for p in (os.path.join(here, 'libusb-1.0.dylib'), '/opt/homebrew/lib/libusb-1.0.dylib', '/usr/local/lib/libusb-1.0.dylib', ctypes.util.find_library('usb-1.0')):
            if not p or (os.sep in p and not os.path.exists(p)): continue
            try: u = ctypes.CDLL(p)
            except OSError: continue
            P = ctypes.c_void_p; u.libusb_open_device_with_vid_pid.restype = P; u.libusb_open_device_with_vid_pid.argtypes = [P, ctypes.c_uint16, ctypes.c_uint16]
            u.libusb_claim_interface.argtypes = [P, ctypes.c_int]; u.libusb_close.argtypes = [P]
            u.libusb_control_transfer.argtypes = [P, ctypes.c_uint8, ctypes.c_uint8, ctypes.c_uint16, ctypes.c_uint16, P, ctypes.c_uint16, ctypes.c_uint]
            u.libusb_interrupt_transfer.argtypes = [P, ctypes.c_ubyte, P, ctypes.c_int, P, ctypes.c_uint]
            ctx = P(); u.libusb_init.argtypes = [P]
            if u.libusb_init(ctypes.byref(ctx)): continue
            cls.lib, cls.ctx = u, ctx; return u
        raise HubError('driver')

    @classmethod
    def find(cls):
        u = cls.load(); h = u.libusb_open_device_with_vid_pid(cls.ctx, VID, PID)
        if not h: return None
        if u.libusb_claim_interface(h, 0): u.libusb_close(h); raise HubError('denied')
        s = cls(); s.h = h; s.ep, s.size = s.endpoint(); return s

    def endpoint(s):
        """first IN endpoint, from the configuration descriptor"""
        b = ctypes.create_string_buffer(255); n = s.lib.libusb_control_transfer(s.h, 0x80, 6, 0x0200, 0, b, 255, 1000); d = b.raw[:max(0, n)]; i = 0
        while i + 6 < len(d) and d[i]:
            if d[i + 1] == 5 and d[i + 2] & 0x80: return d[i + 2], (d[i + 4] | d[i + 5] << 8) & 0x7FF
            i += d[i]
        return 0x81, 8

    def control(s, request): return s.lib.libusb_control_transfer(s.h, 0xA0, request, 0, 0, ctypes.create_string_buffer(8), 8, 1000) >= 0
    def read(s):
        b = ctypes.create_string_buffer(s.size); n = ctypes.c_int(); r = s.lib.libusb_interrupt_transfer(s.h, s.ep, b, s.size, ctypes.byref(n), 1000)
        if r in (0, -7): return b.raw[:n.value]
        raise HubError('gone')
    def close(s): s.lib.libusb_close(s.h)


class FakeHub:
    """tests without a hub: FK_HUB_FAKE=<file> holding a toy number, "none", "bad"; no file = unplugged"""
    @classmethod
    def find(cls): return cls() if os.path.exists(os.environ['FK_HUB_FAKE']) else None
    def control(s, request): return True
    def read(s):
        time.sleep(0.05)
        try: t = open(os.environ['FK_HUB_FAKE']).read().strip()
        except OSError: raise HubError('gone')
        return b'' if not t else encode(NONE) if t == 'none' else encode(int(t)) if t.isdigit() else b'\1\2\3\4\5\xff\0'
    def close(s): pass


def backend():
    if os.environ.get('FK_HUB_FAKE'): return FakeHub
    return WinHub if os.name == 'nt' else LinuxHub if sys.platform.startswith('linux') else LibusbHub


# ---------------------------------------------------------------- watcher
class Hub(threading.Thread):
    """watches the hub in the background.  state: off | driver | denied | on;  toy: number, NONE or None (not known yet).
    `seq` goes up at every change; wait(seq) blocks until then.  links: {toy number: Funkey id} (toys given to another Funkey)"""
    def __init__(s, links_file=None, log=print):
        super().__init__(daemon=True, name='fk-hub'); s.log = log; s.file = links_file; s.state = 'off'; s.toy = None; s.seq = 1; s.cv = threading.Condition(); s.links = {}; s.quit = False; s.raw = None; s.count = s.starts = 0; s.hub = None
        try:
            with open(links_file, encoding='utf-8') as f: s.links = {int(k): v for k, v in json.load(f).items() if isinstance(v, str)}
        except (OSError, ValueError, TypeError, AttributeError): pass

    def set(s, state, toy):
        with s.cv:
            if (state, toy) == (s.state, s.toy): return
            s.state, s.toy = state, toy; s.seq += 1; s.cv.notify_all()
        s.log('hub: ' + (state if state != 'on' or toy is None else 'nothing on it' if toy == NONE else 'Funkey %d (%s)' % (toy, s.funkey())))

    def funkey(s):
        """id in the game of what stands on the hub; FFFFFFF0 = U.B. alone"""
        if s.toy is None: return ''
        return 'FFFFFFF0' if s.toy < 0 else s.links.get(s.toy, '%08X' % s.toy)

    def info(s):
        with s.cv: return {'n': s.seq, 'state': s.state, 'toy': '' if s.toy is None or s.toy < 0 else str(s.toy), 'id': s.funkey() if s.state == 'on' else '', 'linked': s.toy in s.links}

    def wait(s, seq, timeout=20):
        with s.cv: s.cv.wait_for(lambda: s.seq != seq, timeout)
        return s.info()

    def link(s, fid):
        """the toy on the hub becomes this Funkey ('' = itself again)"""
        with s.cv:
            if s.toy is None or s.toy < 0: return False
            if fid: s.links[s.toy] = fid
            else: s.links.pop(s.toy, None)
            s.seq += 1; s.cv.notify_all()
            if s.file:
                os.makedirs(os.path.dirname(s.file), exist_ok=True)
                with open(s.file, 'w', encoding='utf-8') as f: json.dump({str(k): v for k, v in s.links.items()}, f, indent=1)
        return True

    def run(s):
        B = backend()
        while not s.quit:
            h = None
            try: h = B.find()
            except HubError as e: s.set(str(e) if str(e) in ('driver', 'denied') else 'off', None)
            except Exception as e: s.log('hub: cannot look for it: %r' % e); s.set('off', None); return
            else:
                if not h: s.set('off', None)
            if h:
                try: s.follow(h)
                except HubError: pass
                except Exception as e: s.log('hub: %r' % e)
                try: h.close()
                except Exception: pass
                s.set('off', None)
            for _ in range(20):
                if s.quit: return
                time.sleep(0.1)

    def follow(s, h):
        s.hub = h; h.control(0); s.starts += 1; s.set('on', None); last = None; same = whole = 0; since = heard = time.time()
        while not s.quit:
            r = h.read()
            if not r:                                        # silent: ask it to start again, it then says what stands on it
                if time.time() - heard > 2: h.control(0); s.starts += 1; heard = time.time()
                continue
            heard = time.time(); s.count += 1
            s.raw = r; t = repair(r); exact = decode(r) == t; now = time.time()
            if t != last: last = t; since = now; same = whole = 0
            same += 1; whole += exact
            if t == BAD: continue
            # Old contacts flicker, and a toy being put down gives odd values for a moment.  A complete reading is trusted after 3 reports,
            # one with a worked out digit has to stay longer, and a toy is only gone when the hub stays empty for half a second.
            wait = (0.5 if s.toy is not None and s.toy >= 0 else 0) if t == NONE else 0 if whole >= 3 else 1 if s.toy is not None and s.toy >= 0 else 0.3
            if same >= 3 and now - since >= wait: s.set('on', t)
        h.control(2)

    def stop(s): s.quit = True


if __name__ == '__main__':
    B = backend(); print('U.B. Funkeys hub test (Ctrl+C to stop)\nsystem: %s, Python %s' % (sys.platform, sys.version.split()[0]))
    if B is WinHub:
        e = WinHub.entries()
        for inst, srv, g in e: print('seen: %s   plugged in: %s   driver: %s   interfaces: %d' % (inst, 'yes' if WinHub.present(inst) else 'no', srv or '(none)', len(g) - 1))
        if not e: print('This PC has never seen the hub (USB %04X:%04X).' % (VID, PID))
    HELP = {'off': 'No hub found. Plug it in.', 'driver': 'The hub is plugged in, but it needs the WinUSB driver. Install it once with Zadig (https://zadig.akeo.ie): see docs/HUB.md.' if sys.platform == 'win32' else 'libusb is missing: see docs/HUB.md.', 'denied': 'The hub is there but this program may not open it: close the other game, or see docs/HUB.md (Linux).', 'on': 'Hub connected. Put a Funkey on it.'}
    def verdict(r):
        t = repair(r); d = digits(r) if len(r) > 6 else []; open_ = [str(i + 1) for i, x in enumerate(d) if x is None]
        if t == NONE: return 'nothing'
        return ('unreadable' if t == BAD else str(t)) + ('   contact %s does not touch' % ' and '.join(open_) if open_ else '')
    out = None
    try: out = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'hub_test.txt'), 'w', encoding='utf-8')
    except OSError: pass
    def say(x, keep=True):
        print('\r' + x.ljust(110), end='\n' if keep else '', flush=True)
        if out: out.write(time.strftime('%H:%M:%S ') + x + '\n'); out.flush()
    if B is WinHub: [say('seen: %s  plugged in: %s  driver: %s' % (i, WinHub.present(i), d)) for i, d, _ in WinHub.entries()]
    s = Hub(log=lambda *a: None); s.start(); n = 0; raw = None; told = None; t0 = time.time(); c0 = 0
    try:
        while True:
            i = s.info()
            if i['n'] != n: n = i['n']; say(HELP.get(i['state'], i['state']) if not i['id'] else 'Nothing on the hub (U.B. alone)' if i['id'] == 'FFFFFFF0' else 'FUNKEY NUMBER %s = %s' % (i['toy'], i['id']))
            if s.hub and told is not s.hub: told = s.hub; say('  start: %s   pipes: %s' % (getattr(told, 'answer', '?'), ' | '.join(getattr(told, 'pipes', [])) or '%02x' % getattr(told, 'ep', 0)))
            if s.raw and s.raw != raw: raw = s.raw; o, ref = ohms(raw) if len(raw) > 6 else ([], 0); say('  raw %s   ohms %s   reference %d   -> %s' % (raw.hex(' '), o, ref, verdict(raw)))
            if s.state == 'on' and time.time() - t0 >= 2: say('  listening: %d messages in 2 s, %d in all, started %d times, last %s' % (s.count - c0, s.count, s.starts, raw.hex(' ') if raw else '-'), False); t0 = time.time(); c0 = s.count
            time.sleep(0.1)
    except KeyboardInterrupt: s.stop()
