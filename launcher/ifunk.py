"""iFunk: the player's own music in the game (the "Funkey Tools" figure Mattel showed in 2009 and never released).

    <game>/data/ifunk/ifunk.json      on / off, the names of the songs, one playlist for each Funkey ("*" = all of them)
    <game>/data/ifunk/<id>.mp3        the songs of the player: they stay on this computer, they are never sent to a server

The songs of the game (its Music folder) can be used too. A game made with Ace or Mulch may have one of these songs: every player
has them. When it has a song of its author, the other players hear the usual music.
"""
import hashlib, json, os, re, threading

MAX_SONG = 30 << 20
MAX_SONGS = 300
OWN, GAME = 's', 'g'                  # first letter of an id


def is_mp3(b):
    """what Flash can play: MPEG audio layer 3, with or without an ID3 header"""
    if b[:3] == b'ID3' and len(b) > 10:
        p = 10 + (b[6] << 21 | b[7] << 14 | b[8] << 7 | b[9]); b = b[p:p + 4096].lstrip(b'\0')
    for i in range(min(len(b) - 1, 2048)):
        if b[i] == 0xFF and b[i + 1] & 0xE6 == 0xE2: return True
    return False


class IFunk:
    def __init__(s, game, log=print):
        s.dir = os.path.join(game, 'data', 'ifunk'); s.music = os.path.join(game, 'Music'); s.assets = os.path.join(game, 'games', 'ugassets')
        s.log = log; s.lock = threading.RLock(); s.d = {'on': False, 'songs': {}, 'lists': {}}
        try:
            with open(os.path.join(s.dir, 'ifunk.json'), encoding='utf-8') as f: d = json.load(f)
            if isinstance(d, dict): s.d.update({k: d[k] for k in s.d if isinstance(d.get(k), type(s.d[k]))})
        except (OSError, ValueError): pass

    def _save(s):
        os.makedirs(s.dir, exist_ok=True); p = os.path.join(s.dir, 'ifunk.json')
        with open(p + '.tmp', 'w', encoding='utf-8') as f: json.dump(s.d, f, indent=1, ensure_ascii=False)
        os.replace(p + '.tmp', p)

    def game_songs(s):
        """{id: file name}; the id comes from the name, so it is the same for every player"""
        try: names = sorted(n for n in os.listdir(s.music) if n.lower().endswith('.mp3'))
        except OSError: return {}
        return {GAME + hashlib.sha1(n.lower().encode('utf-8')).hexdigest()[:10]: n for n in names}

    @staticmethod
    def title(n):
        t = re.sub(r'(\.mp3)+$', '', n, flags=re.I); t = re.sub(r'[_\s]+', ' ', t)
        t = re.sub(r'(?i)\b(bgMus|music|sound|extend|v\d+)\b', lambda m: m.group() if m.group().lower()[0] == 'v' and m.group()[1:] != '1' else '', t)
        t = re.sub(r'\s+', ' ', t).strip(); return (t[:1].upper() + t[1:]) or n

    def state(s):
        with s.lock:
            g = s.game_songs()
            return {'on': s.d['on'], 'songs': [{'id': i, 'name': n} for i, n in s.d['songs'].items()], 'game': [{'id': i, 'name': s.title(n)} for i, n in g.items()],
                    'lists': {k: [i for i in v if i in s.d['songs'] or i in g] for k, v in s.d['lists'].items()}}

    def add(s, name, data):
        """-> '' or the reason: size | mp3 | many"""
        if len(data) > MAX_SONG: return 'size'
        if not is_mp3(data): return 'mp3'
        with s.lock:
            i = OWN + hashlib.sha1(data).hexdigest()[:10]
            if i not in s.d['songs'] and len(s.d['songs']) >= MAX_SONGS: return 'many'
            os.makedirs(s.dir, exist_ok=True)
            with open(os.path.join(s.dir, i + '.mp3'), 'wb') as f: f.write(data)
            n = re.sub(r'\.mp3$', '', re.sub(r'[\x00-\x1f|=;<>"]', ' ', str(name)), flags=re.I).strip()[:60]
            s.d['songs'][i] = n or 'Song'; s.d['lists'].setdefault('*', []); s.d['lists']['*'] += [i] if i not in s.d['lists']['*'] else []; s._save(); return ''

    def remove(s, i):
        with s.lock:
            if s.d['songs'].pop(i, None) is None: return False
            for l in s.d['lists'].values():
                if i in l: l.remove(i)
            s._save()
            try: os.remove(os.path.join(s.dir, i + '.mp3'))
            except OSError: pass
            return True

    def change(s, d):
        with s.lock:
            if isinstance(d.get('on'), bool): s.d['on'] = d['on']
            k, l = d.get('key'), d.get('list')
            if isinstance(k, str) and re.fullmatch(r'[^|=;<>"\x00-\x1f]{1,40}', k) and isinstance(l, list):
                known = set(s.d['songs']) | set(s.game_songs()); l = [i for i in l if i in known]
                if l or k == '*': s.d['lists'][k] = l
                else: s.d['lists'].pop(k, None)                       # an empty playlist: this Funkey uses the one of everybody
            s._save()

    def path(s, i, maker=''):
        """file of a song; for a game made with Ace / Mulch, a song this player does not have gives the usual music"""
        if i in s.d['songs']:
            p = os.path.join(s.dir, i + '.mp3')
            if os.path.exists(p): return p
        n = s.game_songs().get(i)
        if n: return os.path.join(s.music, n)
        p = os.path.join(s.assets, '%s-music.mp3' % maker); return p if maker in ('recycle', 'bomber') and os.path.exists(p) else None
