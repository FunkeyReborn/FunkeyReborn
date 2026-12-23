"""The USB hub, without a hub: py launcher/test_hub.py"""
import os, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
d = tempfile.mkdtemp(); F = os.path.join(d, 'hub'); os.environ['FK_HUB_FAKE'] = F
import hub
bad = 0
def check(what, ok, info=''):
    global bad
    print(('  ok   ' if ok else '  FAIL ') + what + ('' if ok else '   ' + repr(info))); bad += not ok
def put(v):
    with open(F + '.new', 'w') as f: f.write(v)
    os.replace(F + '.new', F)
def until(h, **want):
    end = time.time() + 6
    while time.time() < end:
        i = h.info()
        if all(i[k] == v for k, v in want.items()): return True
        time.sleep(0.05)
    print(h.info()); return False

check('every number, several references', all(hub.decode(hub.encode(n, r)) == n for n in range(1000) for r in (10, 25, 60)))
check('nothing on the hub', hub.decode(bytes(7)) == hub.NONE and hub.decode(bytes([255, 255, 255, 255, 255, 9, 0])) == hub.NONE)
r = bytearray(hub.encode(71)); r[3], x = hub.encode(72)[3], r[3]
check('wrong check digit', hub.decode(bytes(r)) == hub.BAD); check('short report, open contacts', hub.decode(b'\1\2') == hub.BAD and hub.decode(bytes([255, 255, 255, 255, 255, 20, 0])) in (hub.BAD, 0))
check('no measure crosses into another digit', all(hub.HIGH[i] < hub.LOW[i + 1] for i in range(9)))
links = os.path.join(d, 'data', 'hub.json'); h = hub.Hub(links, lambda *a: None); h.start()
check('no hub', until(h, state='off', id='')); put('none'); check('plugged in, empty', until(h, state='on', id='FFFFFFF0', toy=''))
put('71'); check('Scratch', until(h, id='00000047', toy='71')); n = h.info()['n']; put('bad'); time.sleep(0.6); check('unreadable values change nothing', h.info()['n'] == n)
t = time.time(); check('waiting for a change comes back in time', h.wait(n, 0.4)['n'] == n and 0.3 < time.time() - t < 2)
put('700'); until(h, toy='700'); check('link', h.link('0F56BFC8') and until(h, id='0F56BFC8', linked=True)); check('the link is kept', hub.Hub(links, print).links == {700: '0F56BFC8'})
check('unlink', h.link('') and until(h, id='000002BC', linked=False)); put('none'); until(h, id='FFFFFFF0'); check('nothing to link', not h.link('00000047'))
os.remove(F); check('unplugged', until(h, state='off', id='')); put('74'); check('plugged in again with a toy on', until(h, id='0000004A')); h.stop(); h.join(4); check('stops', not h.is_alive())
# Linux backend against a pretend kernel: numbers of the requests, layout of the structures, answers
if sys.platform.startswith('linux'):
    import ctypes, errno, fcntl, struct
    seen = []; real = fcntl.ioctl
    def kernel(fd, n, b):
        assert isinstance(b, bytearray) and (n >> 16 & 0x3FFF) == len(b); seen.append(n)
        if n == 0xC0185502:
            ep, size, ms, p = struct.unpack('IIIP', b)
            if len(seen) > 4: raise OSError(errno.ETIMEDOUT, '')
            data = hub.encode(71); ctypes.memmove(p, data, 7); return 7
        if n == 0xC0185500: assert struct.unpack('BBHHHIP', b)[:5] == (0xA0, 0, 0, 0, 8); return 8
        return 0
    fcntl.ioctl = kernel
    l = hub.LinuxHub(99, 0x81, 8); ok = l.control(0); r = l.read(); l.read(); t = l.read()
    fcntl.ioctl = real; check('usbfs requests', ok and hub.decode(r) == 71 and len(r) == 7 and t == b'' and seen[0] == 0x8004550F, (seen, r))
print('ALL OK' if not bad else '%d FAILED' % bad); sys.exit(bool(bad))
