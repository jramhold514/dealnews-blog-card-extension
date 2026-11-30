r"""Copies the extension's runtime files into a folder Chrome loads unpacked, so updating is one command and a reload:

    python -I scripts/sync_live.py "C:\path\to\live-folder"

The folder is a mirror: it ends up holding exactly the files the extension needs (not docs/, index.html, CHANGELOG.md, the icon
generator or anything else in the repo), and a file removed from the repo is removed there too.
It is only emptied when it is new, empty, or already a copy of this extension (its manifest.json names "DealNews Blog Card Editor");
any other non-empty folder, or a folder inside the repo, is refused.
After a refresh, press the reload arrow on the extension at chrome://extensions, then close and reopen the sidebar.
"""
import json, os, re, shutil, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
NAME = 'DealNews Blog Card Editor'

FILES = ['manifest.json', 'background.js', 'bridge.js', 'content.js', 'magic-link.js',
         'sidebar.html', 'sidebar.css', 'sidebar.js',
         'icons/icon16.png', 'icons/icon32.png', 'icons/icon48.png', 'icons/icon128.png']

# the list above must cover everything the manifest, the service worker and the sidebar page load
manifest = json.load(open(os.path.join(ROOT, 'manifest.json'), encoding='utf-8'))
assert manifest['name'] == NAME, 'manifest.json is not the %s extension' % NAME
needed = {manifest['background']['service_worker'], manifest['side_panel']['default_path']}
for cs in manifest.get('content_scripts', []):
    needed.update(cs.get('js', [])); needed.update(cs.get('css', []))
needed.update(manifest.get('icons', {}).values()); needed.update(manifest.get('action', {}).get('default_icon', {}).values())
read = lambda f: open(os.path.join(ROOT, f), encoding='utf-8').read()
needed.update(re.findall(r"importScripts\('([^']+)'\)", read('background.js')))
needed.update(r for r in re.findall(r'(?:src|href)="([^"#]+)"', read('sidebar.html')) if not re.match(r'[a-z]+:', r))
missing = sorted(n for n in needed if n not in FILES)
assert not missing, 'the extension loads %s, which is not in FILES' % ', '.join(missing)
for f in FILES:
    assert os.path.exists(os.path.join(ROOT, f)), 'missing ' + f

args = [a for a in sys.argv[1:] if not a.startswith('-')]
assert len(args) == 1, 'usage: python -I scripts/sync_live.py "<live folder>"'
live = os.path.abspath(args[0])
assert not (live + os.sep).startswith(ROOT + os.sep), 'the live folder must be outside the repo folder'
if os.path.isdir(live) and os.listdir(live):
    try:
        ours = json.load(open(os.path.join(live, 'manifest.json'), encoding='utf-8')).get('name') == NAME
    except Exception:
        ours = False
    assert ours, '%s is not empty and is not a copy of this extension, so it was left alone' % live

for f in FILES:
    dest = os.path.join(live, f)
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    shutil.copyfile(os.path.join(ROOT, f), dest)
for base, dirs, names in os.walk(live, topdown=False):   # files no longer in the extension
    for n in names:
        rel = os.path.relpath(os.path.join(base, n), live).replace(os.sep, '/')
        if rel not in FILES:
            os.remove(os.path.join(base, n)); print('removed', rel)
    if base != live and not os.listdir(base):
        os.rmdir(base)
print('live folder', live, 'is now version', manifest['version'], '(%d files)' % len(FILES))
