"""Funkey Tools in the launcher: the games of the player kept through several servers, iFunk, the changes for Ruffle.   py launcher/test_tools.py"""
import os, shutil, sys, tempfile, time
import xml.etree.ElementTree as ET
HERE = os.path.dirname(os.path.abspath(__file__)); tmp = tempfile.mkdtemp(); G = os.path.join(tmp, 'game'); os.makedirs(os.path.join(G, 'data', 'Leo')); os.makedirs(os.path.join(G, 'data', 'Big%20Leo'))
sys.argv = ['launcher.py', G, '--no-window', '--no-hub']; sys.path.insert(0, HERE)
import launcher as La
import abcpatch, ifunk, mpnet, mpserver
bad = []
def check(name, ok): print(('  ok    ' if ok else '  FAILED ') + name); (ok or bad.append(name))
JPG = b'\xff\xd8\xff\xe0' + b'x' * 40
D = '<level_data><scene><id>%s</id></scene></level_data>'
send = lambda x: ''.join(La.host('SendMsg', x)[0])
net_ = lambda x: ET.fromstring(send('<netcommands name="Leo">%s</netcommands>' % x))[0]
def levels(): return list(ET.fromstring(send('<commands><load section="uglevels" name="Leo/RECYCLE"/></commands>'))[0][0])
def keep(ls): send('<commands><save section="uglevels" name="Leo/RECYCLE"><game>%s<level n=""><level_data/></level></game></save></commands>' % ''.join(ET.tostring(l, encoding='unicode') for l in ls if l.get('n')))
try:
    La.HUB = La.make_hub(); s = La.HUB.new_session(lambda b: None, 'x'); s.ip = 'local'; s.feed(b'<a_lru n="Leo" p="local"/>1|0|1|#\0')
    check('no game yet: the game is told so', 'result="1"' in send('<commands><load section="uglevels" name="Leo/RECYCLE"/></commands>'))
    import base64; b64 = base64.b64encode(JPG).decode()
    La.host('SendMsg', '<commands><save_jpeg idfrom="1" str="%s" name="data/Leo/RECYCLE/Jump.jpg"/></commands>' % b64); P = os.path.join(G, 'data', 'Leo', 'RECYCLE', 'Jump.jpg')
    check('the picture is in the folder of the player', os.path.exists(P))
    La.host('SendMsg', '<commands><save_jpeg str="%s" name="data/Big%%20Leo/RECYCLE/A.jpg"/></commands>' % b64); check('a name with a space', os.path.exists(os.path.join(G, 'data', 'Big%20Leo', 'RECYCLE', 'A.jpg')) and La.own_path('data/Big Leo/RECYCLE/A.jpg').endswith(os.path.join('Big%20Leo', 'RECYCLE', 'A.jpg')))
    for p in ('data/../RECYCLE/a.jpg', 'data/Leo/RECYCLE/../a.jpg', 'data/Leo/a.jpg', 'data/Leo/RECYCLE/a.exe', 'misc/tmp/a.jpg'):
        try: La.own_path(p); ok = False
        except ValueError: ok = True
        check('refused path ' + p, ok)
    l = ET.fromstring('<level n="Jump" tnurl="data/Leo/RECYCLE/Jump.jpg">%s</level>' % (D % 1)); keep([l])
    share = lambda l: net_('<save_level uid="1" gn="RECYCLE" id="%s" tnurl="%s" n="%s">%s</save_level>' % (l.get('id', '0'), l.get('tnurl'), l.get('n'), ET.tostring(l.find('level_data'), encoding='unicode')))
    def shared(l): r = share(l); check('shared on ' + La.level_server(), r.get('r') == '0'); l.set('id', r.get('id')); l.set('ver', r.get('ver')); l.set('sh', '1'); keep([l]); return r
    shared(levels()[0]); a = levels()[0]; check('known as shared', (a.get('id'), a.get('ver'), a.get('sh')) == ('1', '1', '1'))
    check('its picture was sent', La.HUB.levels.picture('1') == JPG and La.level_picture('1', '1') == JPG)

    # another server, where number 1 is somebody else's game
    hub = mpserver.Hub(os.path.join(tmp, 'other'), log=lambda *a: None); cfg = mpnet.ServerConfig(os.path.join(tmp, 'server.json')); cfg['port'] = 17878; cfg['lan_discovery'] = False
    srv = mpnet.NetServer(hub, cfg, log=lambda *a: None, bind='127.0.0.1').start()
    hub.levels.handle(ET.fromstring('<save_level gn="RECYCLE" id="0" n="Other">%s</save_level>' % (D % 9)), 'uX', 'Ann', JPG)
    La.MPS.update(mode='join', join=('127.0.0.1', srv.port, '')); sk, _ = mpnet.connect('127.0.0.1', srv.port, ident=La.LAUNCHER_ID); sk.sendall(b'<a_lru n="Leo" p="local"/>1|0|1|#\0'); sk.recv(4096)
    b = levels()[0]; check('other server: my game is not taken for the game number 1 of somebody else', b.get('n') == 'Jump' and b.get('id') is None)
    check('nothing of mine there, so the game deletes nothing', len(net_('<get_sh_levels gn="RECYCLE" tnpath="data/Leo/RECYCLE" save="1"/>')) == 0)
    check('the games of the others', [x.get('n') for x in net_('<get_top gn="RECYCLE" t="b" c="9"/>')] == ['Other'])
    r = shared(b); check('shared there too, with its own number', r.get('id') == '2' and levels()[0].get('id') == '2')
    La.MPS.update(mode='single', join=None); c = levels()[0]; check('back home: the first number again', (c.get('id'), c.get('sh')) == ('1', '1'))
    c.find('level_data')[0][0].text = 'changed'; c.set('sh', '0'); keep([c]); shared(levels()[0]); check('changed at home: version 2', levels()[0].get('ver') == '2')
    La.MPS.update(mode='join', join=('127.0.0.1', srv.port, '')); d = levels()[0]; check('there it has to be shared again', (d.get('id'), d.get('sh')) == ('2', '0'))
    hub.levels.remove('2'); check('removed there by the admin: still mine', levels()[0].get('n') == 'Jump' and levels()[0].get('id') is None)
    srv.stop(); sk.close(); check('server gone: an error, and the game is still there', net_('<get_top gn="RECYCLE" t="b" c="9"/>').get('r') == '5' and levels()[0].get('n') == 'Jump')
    La.MPS.update(mode='single', join=None); os.remove(P); r = net_('<get_sh_levels gn="RECYCLE" tnpath="data/Leo/RECYCLE" save="1"/>'); check('lost picture: comes back from the server', len(r) == 1 and os.path.exists(P) and r[0].get('tnurl') == 'data/Leo/RECYCLE/Jump.jpg')
    La.host('SendMsg', '<commands><del_file path="data/Leo/RECYCLE/Jump.jpg"/></commands>'); La.host('SendMsg', '<commands><del_file path="data/Leo/profile.rdf"/></commands>'); check('delete a picture, and nothing else', not os.path.exists(P))

    x = La.with_cancelled('<a/><!-- Goals --><!-- Cancelled Funkeys: <object><label>Goya</label><tags>funkey</tags></object> --><!-- cancelled <background id="1"/> --><object><tags>funkey</tags></object>')
    check('cancelled objects are back, other comments stay', x == '<a/><!-- Goals --><object><label>Goya</label><tags>hazard</tags></object><!-- cancelled <background id="1"/> --><object><tags>funkey</tags></object>')

    # ---- iFunk
    os.makedirs(os.path.join(G, 'Music')); os.makedirs(os.path.join(G, 'games', 'ugassets')); mp3 = b'\xff\xfb\x90\x00' + b'\0' * 400
    for n in ('City Song.mp3', 'x.wav'): open(os.path.join(G, 'Music', n), 'wb').write(mp3)
    open(os.path.join(G, 'games', 'ugassets', 'recycle-music.mp3'), 'wb').write(mp3)
    i = ifunk.IFunk(G); check('only the MP3 files of the game', [x['name'] for x in i.state()['game']] == ['City Song'])
    check('what is not MP3 is refused', (i.add('a.mp3', b'RIFFxxxxWAVE' + b'\0' * 300), i.add('b', b''), i.add('c', b'<html>' * 99)) == ('mp3',) * 3 and i.add('d', b'\0' * (ifunk.MAX_SONG + 1)) == 'size')
    check('a song', i.add('My=So|ng;<b>.mp3', b'ID3\x03\0\0\0\0\0\x05hello' + mp3) == ''); st = i.state(); sid = st['songs'][0]['id']; gid = st['game'][0]['id']
    check('its name cannot break the list sent to the game', not set('=|;<>') & set(st['songs'][0]['name'])); check('in the playlist of everybody', st['lists'] == {'*': [sid]})
    i.change({'on': True, 'key': 'Scratch', 'list': [gid, 'nope', '../x']}); i.change({'key': 'bad|key', 'list': [sid]}); i.change({'on': 'yes', 'list': 3})
    j = ifunk.IFunk(G).state(); check('playlists, after a restart', j['on'] is True and j['lists'] == {'*': [sid], 'Scratch': [gid]})
    check('song unknown here: the usual music of the game maker', i.path('s000', 'recycle').endswith('recycle-music.mp3') and i.path('s000') is None and i.path(gid).endswith('City Song.mp3'))
    i.remove(sid); check('removed', i.state()['songs'] == [] and i.state()['lists']['*'] == [] and not os.path.exists(os.path.join(G, 'data', 'ifunk', sid + '.mp3')))

    # ---- code for Ruffle (needs the files of the game: FK_GAME)
    real = os.environ.get('FK_GAME'); n = 0
    for m, f in (('recycle', 'RecycleGamekitApp'), ('recycle', 'RecycleGamePlayer'), ('bomber', 'BomberGamekitApp'), ('bomber', 'BomberGamePlayer')):
        p = real and os.path.join(real, 'games', m, f + '.swf')
        if not p or not os.path.exists(p): continue
        raw = open(p, 'rb').read(); w = abcpatch.Swf(raw); check(f + ': read and written without a change', all(w.code[k][0] + w.abc(k).save() == w.tags[k][1] for k in w.abcs() if w.abc(k)))
        o = abcpatch.Swf(abcpatch.patch_gamekit(raw, m)); check(f + ': changed, still readable', b'gameRender' in o.find('com.mockingbirdgames.engine.SceneManager').strings); n += 1
    if not n: print('  (game files not here: the changes for Ruffle were not checked)')
finally:
    La.LOG.close(); shutil.rmtree(tmp, ignore_errors=True)
print('ALL OK' if not bad else '%d FAILED: %s' % (len(bad), bad)); os._exit(bool(bad))
