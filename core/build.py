r"""Build + install the mod layer into a U.B. Funkeys folder.

    python build.py [<game folder>] [--mods <folder> ...] [--fps=60]

 default game folder: the folder that contains FunkeyReborn\ (or %FK_GAME%).
 --mods adds folders of mod sources (*.as or <name>\<name>.as) on top of FunkeyReborn\mods.

 - backs up Main.swf to Main.swf.orig (once) and always patches from that backup
 - compiles every mods/*.as to <game>/mods/*.swf and writes <game>/mods/mods.txt
"""
import os, sys, shutil, glob
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import modc, content
here = os.path.dirname(os.path.abspath(__file__)); root = here          # core/ (src/ lives next to this file)
DEFAULT_MODS = os.path.join(os.path.dirname(here), 'mods')                  # FunkeyReborn/mods (essential mods)

def main(game, fps=None, mod_dirs=None):
    main_swf = os.path.join(game, 'Main.swf'); orig = main_swf + '.orig'
    if not os.path.exists(orig): shutil.copy(main_swf, orig)
    boots = [modc.compile_source(open(os.path.join(root, 'src', f), encoding='utf-8').read()) for f in ('core.as', 'ui_base.as', 'ui_widgets.as')]
    out, idx = modc.patch_main(open(orig, 'rb').read(), boots, fps)
    # name the top bar drawing of the toolbar (shapes 643/703 in sprite 712) for the widescreen mod
    out = modc.name_shapes(out, 712, {643: '__bar_mc', 703: '__bar2_mc'})
    open(main_swf, 'wb').write(out)
    print('Main.swf patched (bootstrap at tag %d, fps %s)' % (idx, fps or 'unchanged'))
    mods_out = os.path.join(game, 'mods'); os.makedirs(mods_out, exist_ok=True)
    ids = open(os.path.join(root, 'src', 'item_ids.txt')).read().strip()
    fk = open(os.path.join(root, 'src', 'funkey_ids.txt'), encoding='utf-8').read().strip()
    fkg = open(os.path.join(root, 'src', 'funkey_groups.txt'), encoding='utf-8').read().strip()
    zacc = open(os.path.join(root, 'src', 'zone_access.txt'), encoding='utf-8').read().strip()
    marts = open(os.path.join(root, 'src', 'marts.txt'), encoding='utf-8').read().strip()
    i18n = open(os.path.join(root, 'src', 'i18n.txt'), encoding='utf-8').read().strip()
    names = []
    found = {}
    for d in (mod_dirs or [DEFAULT_MODS]):          # later folders override earlier ones with the same mod name
        for src in glob.glob(os.path.join(d, '*.as')) + glob.glob(os.path.join(d, '*', '*.as')):
            found[os.path.splitext(os.path.basename(src))[0]] = src
    for src in [found[k] for k in sorted(found)]:
        name = os.path.splitext(os.path.basename(src))[0]
        code = open(src, encoding='utf-8').read().replace('@IDS@', ids).replace('@FUNKEYS@', fk).replace('@FKG@', fkg).replace('@ZACC@', zacc).replace('@MARTS@', marts).replace('@I18N@', i18n)
        cj = content.find(src)
        if cj:
            data = content.load(cj); bad = content.validate(data)
            if bad: sys.exit('%s: %s' % (cj, '; '.join(bad)))
            code += content.to_as(data)
        open(os.path.join(mods_out, name + '.swf'), 'wb').write(modc.make_swf(modc.compile_source(code)))
        names.append(name + '.swf'); print('mod compiled:', name)
    lst = os.path.join(mods_out, 'mods.txt')
    have = open(lst).read() if os.path.exists(lst) else '# one mod swf per line (relative to the game folder: mods/xxx.swf)\n'
    for n in names:
        if ('mods/%s' % n) not in have: have += ('' if have.endswith('\n') else '\n') + 'mods/%s\n' % n
    open(lst, 'w').write(have); print('mods.txt:', ', '.join(names))

if __name__ == '__main__':
    argv = sys.argv[1:]
    fps = next((int(a.split('=')[1]) for a in argv if a.startswith('--fps=')), None)
    mods = [os.path.abspath(argv[i + 1]) for i, a in enumerate(argv) if a == '--mods' and i + 1 < len(argv)]
    skip = {i for i, a in enumerate(argv) if a == '--mods'} | {i + 1 for i, a in enumerate(argv) if a == '--mods'}
    args = [a for i, a in enumerate(argv) if i not in skip and not a.startswith('--fps')]
    game = args[0] if args else os.environ.get('FK_GAME') or os.path.abspath(os.path.join(root, '..', '..'))
    if not os.path.exists(os.path.join(game, 'Main.swf')): sys.exit('Main.swf not found in ' + game + '  (pass the game folder, or set FK_GAME)')
    main(game, fps, ([DEFAULT_MODS] + mods) if mods else None)
