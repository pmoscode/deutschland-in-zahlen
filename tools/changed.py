"""Vergleicht die gebauten Daten mit dem letzten Commit (inhaltlich, ohne Abrufdatum).
Exit-Code 0 = keine Änderungen, 1 = Änderungen; schreibt eine Markdown-Zusammenfassung nach stdout."""
import glob, json, os, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)


def head(path):
    r = subprocess.run(['git', 'show', 'HEAD:' + path], capture_output=True, text=True)
    return r.stdout if r.returncode == 0 else None


def load(text, js):
    return json.loads(text[text.index('=') + 1:].rstrip().rstrip(';')) if js else json.loads(text)


def diff(a, b, path, out):
    if isinstance(a, dict) and isinstance(b, dict):
        for k in sorted(set(a) | set(b), key=str): diff(a.get(k), b.get(k), f'{path}.{k}', out)
    elif isinstance(a, list) and isinstance(b, list) and len(a) == len(b):
        for i, (x, y) in enumerate(zip(a, b)): diff(x, y, f'{path}[{i}]', out)
    elif a != b:
        out.append((path, a, b))


changes = {}
files = ['data/data.js', 'data/gemidx.json'] + sorted(glob.glob('data/kd/*.json')) + sorted(glob.glob('data/gem/*.json'))
for f in files:
    old = head(f)
    if old is None: changes[f] = [('(neu)', None, None)]; continue
    out = []
    diff(load(old, f.endswith('.js')), load(open(f).read(), f.endswith('.js')), '', out)
    out = [x for x in out if x[0] != '.stand.abruf']
    if out: changes[f] = out
new_imgs = subprocess.run(['git', 'status', '--porcelain', 'wappen'], capture_output=True, text=True).stdout.split('\n')
new_imgs = [l[3:] for l in new_imgs if l.strip()]

if not changes and not new_imgs:
    print('Keine inhaltlichen Änderungen (nur das Abrufdatum).'); sys.exit(0)
total = sum(len(v) for v in changes.values())
print(f'**{total} geänderte Werte in {len(changes)} Dateien**' + (f', {len(new_imgs)} neue/geänderte Bilder' if new_imgs else '') + '\n')
print('| Datei | Werte | Beispiele |\n|---|---:|---|')
for f, v in changes.items():
    ex = '; '.join(f'`{p.lstrip(".")}`: {str(a)[:30]} → {str(b)[:30]}' for p, a, b in v[:3]).replace('|', '/')
    print(f'| {f} | {len(v)} | {ex} |')
sys.exit(1)
