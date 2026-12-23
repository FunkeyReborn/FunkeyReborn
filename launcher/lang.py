"""The language of the game itself (items, messages, story, library, quests ...).

The game only knows English.  When it asks for its data files, the launcher answers with the texts of the chosen language; the files on the disk are never
changed, so English is always one click away.  Texts are found by a key made from the English one (key()), so no text of the game is kept here:

    lang/<code>.txt            our translations: one per line, <key> TAB <text>          (community, part of this repository)
    data/lang/<code>.txt       next to the game: official translations taken from a CD by core/old_cd.py; they win over ours,
                               except where ours starts with "!" (a text that is wrong once the game puts it together)
    data/lang.json             the choice: {"lang": "fr"}
"""
import glob, hashlib, json, os, re

HERE = os.path.dirname(os.path.abspath(__file__))
NAMES = {'en': 'English', 'fr': 'Français', 'es': 'Español', 'de': 'Deutsch', 'it': 'Italiano', 'pt': 'Português', 'nl': 'Nederlands'}

# what can be translated: data file -> the tags and attributes that hold a text for the player.  Everything else (ids, kinds, file names ...) stays as it is.
ATTRS = {
    'items': {'item': 'name'}, 'messages': {'message': 'txt'}, 'games': {'game': 'name'}, 'trunk': {'message': 'txt', 'item': 'name', 'familiar': 'name', 'mood': 'name', 'cleaning': 'name', 'jammer': 'name', 'info': 'txt'},
    'trunk_main': {'message': 'txt', 'category': 'name', 'loot': 'name'}, 'ss_rooms': {'message': 'txt'}, 'guide': {'category': 'name', 'postcard': 'name'}, 'milestones': {'slide': 'name'},
    'sphinx': {x: 'txt' for x in ('start', 'end', 'wrong', 'timeout', 'question', 'answer')}, 'hippy': {x: 'txt' for x in ('start', 'end', 'wrong', 'timeout', 'question', 'answer')},
    'fteller': {'prediction': 'txt'}, 'chat': {'phrase': 'txt', 'cat': 'txt'}, 'quests': {'quest': 'name'},
}
TEXTS = {
    'games': ('txt',), 'helps': ('txt',), 'milestones': ('txt',), 'funkeys': ('txt', 'phrase'), 'trunk': ('txt', 'info'), 'ss_rooms': ('txt',),
    'quests': ('name', 'assign', 'reminder', 'fail', 'complete', 'show', 'txt'),
}
ENT = {'&amp;': '&', '&lt;': '<', '&gt;': '>', '&quot;': '"', '&apos;': "'"}


def plain(s): return re.sub(r'&(?:amp|lt|gt|quot|apos);', lambda m: ENT[m.group(0)], s)
def norm(s): return re.sub(r'\s+', ' ', s).strip().lower()
def key(s):
    """the same for "RED RUG" and "Red  Rug": the capitals changed between versions of the game"""
    return hashlib.sha1(norm(s).encode('utf-8', 'replace')).hexdigest()[:10]
def esc(s): return s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;').replace('"', '&quot;')


def read_table(path):
    out = {}
    try: f = open(path, encoding='utf-8')
    except OSError: return out
    with f:
        for line in f:
            k, tab, v = line.rstrip('\r\n').partition('\t')
            if tab and re.fullmatch(r'[0-9a-f]{10}', k) and v: out[k] = v.replace('¶', '\r\n')
    return out


class Lang:
    def __init__(s, game, log=print):
        s.game = game; s.log = log; s.file = os.path.join(game, 'data', 'lang.json'); s.code = 'en'; s.tables = {}
        try:
            with open(s.file, encoding='utf-8') as f: c = json.load(f).get('lang')
            if c in s.codes(): s.code = c
        except (OSError, ValueError, AttributeError): pass

    def dirs(s): return [os.path.join(HERE, '..', 'lang'), os.path.join(s.game, 'data', 'lang')]
    def codes(s): return ['en'] + sorted({os.path.basename(p)[:2] for d in s.dirs() for p in glob.glob(os.path.join(d, '??.txt'))} & set(NAMES) - {'en'})
    def table(s):
        if s.code not in s.tables:
            t = {}
            for d in s.dirs(): t.update(read_table(os.path.join(d, s.code + '.txt')))
            t.update({k: v[1:] for k, v in read_table(os.path.join(s.dirs()[0], s.code + '.txt')).items() if v[0] == '!'})     # ours wins
            s.tables = {s.code: t}; s.log('language', s.code, len(t), 'texts')
        return s.tables[s.code]

    def choose(s, code):
        if code not in s.codes(): return False
        s.code = code; s.tables = {}
        try:
            os.makedirs(os.path.dirname(s.file), exist_ok=True)
            with open(s.file, 'w', encoding='utf-8') as f: json.dump({'lang': code}, f)
        except OSError as e: s.log('language not saved', repr(e))
        return True

    def info(s): return {'lang': s.code, 'all': [{'code': c, 'name': NAMES[c]} for c in s.codes()]}

    def apply(s, section, xml, missing=None):
        """the data file with the texts of the language; a text without translation stays in English"""
        if s.code == 'en' and missing is None: return xml
        section = section.lower(); t = s.table()
        def tr(raw):
            p = plain(raw)
            if not re.search(r'[A-Za-z]', p): return None
            v = t.get(key(p))
            if v is None and missing is not None: missing.append(p)
            return v
        for tag, attr in ATTRS.get(section, {}).items():
            def one(m):
                v = tr(m.group(2)); return m.group(0) if v is None else m.group(1) + esc(v) + '"'
            xml = re.sub(r'(<%s\b(?:\s+[\w:-]+="[^"]*")*?\s+%s=")([^"]*)"' % (tag, attr), one, xml)
        for tag in TEXTS.get(section, ()):
            def two(m):
                v = tr(m.group(2)); return m.group(0) if v is None else m.group(1) + esc(v) + m.group(3)
            xml = re.sub(r'(<%s(?:\s[^>]*[^/>])?>)([^<]+)(</%s>)' % (tag, tag), two, xml)
        return xml
