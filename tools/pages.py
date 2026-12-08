"""Statische Einstiegsseiten je Land und Kreis (r/l-09.html, r/k-09162.html) mit eigenem Titel,
Beschreibung und Vorschau-Tags, dazu sitemap.xml und robots.txt.
Link-Vorschauen (Messenger, soziale Netzwerke) und Suchmaschinen führen kein JavaScript aus;
diese Seiten geben ihnen den Inhalt und leiten Menschen sofort zur Karte weiter.
    python3 pages.py <Projektordner>"""
import html, json, os, sys
from collections import Counter

BASE = 'https://pmoscode.github.io/deutschland-in-zahlen/'
OUT = sys.argv[1]
D = json.loads(open(OUT + '/data/data.js').read().split('=', 1)[1].rstrip().rstrip(';'))
e = lambda s: html.escape(str(s), quote=True)
de_num = lambda v, nd=0: f'{v:,.{nd}f}'.replace(',', ' ').replace('.', ',').replace(' ', '.')

dup = Counter(k['short'] for k in D['kreise'].values())
def kname(k):
    if dup[k['short']] < 2: return k['short']
    return k['short'] + (' (Landkreis)' if k['typ'] == 'Landkreis' else ' (Stadt)')

stand = D['stand']['years2']['gem']
def page(rid, title, desc, facts, img):
    url = f'{BASE}r/{rid}.html'
    rows = ''.join(f'<tr><th>{e(a)}</th><td>{e(b)}</td></tr>' for a, b in facts if b not in (None, ''))
    return f'''<!DOCTYPE html>
<html lang="de">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)} – Deutschland in Zahlen</title>
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="{url}">
<link rel="icon" href="../favicon.svg" type="image/svg+xml">
<meta property="og:type" content="website">
<meta property="og:locale" content="de_DE">
<meta property="og:site_name" content="Deutschland in Zahlen">
<meta property="og:title" content="{e(title)} – Deutschland in Zahlen">
<meta property="og:description" content="{e(desc)}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{BASE}{img}">
<meta name="twitter:card" content="summary">
<meta http-equiv="refresh" content="0; url=../#{rid}">
<script>location.replace('../#{rid}')</script>
<style>body{{font:16px/1.5 system-ui,sans-serif;max-width:40rem;margin:3rem auto;padding:0 1rem;color:#1d2127}}th{{text-align:left;padding-right:1rem;font-weight:600}}img{{float:right;max-width:96px}}</style>
</head>
<body>
<img src="../{img}" alt="">
<h1>{e(title)}</h1>
<p>{e(desc)}</p>
<table>{rows}</table>
<p><a href="../#{rid}">Zur interaktiven Karte</a></p>
</body>
</html>
'''

os.makedirs(OUT + '/r', exist_ok=True)
for fn in os.listdir(OUT + '/r'): os.remove(OUT + '/r/' + fn)
urls = [BASE]
for lid, l in D['laender'].items():
    rid = 'l-' + lid
    desc = f"{l['name']} in Zahlen: {de_num(l['pop'])} Einwohner auf {de_num(l['area'])} km². Karte mit allen Kreisen und Gemeinden, Bevölkerung, Wirtschaft, Wahlen, Geschichte und Geografie."
    facts = [('Einwohner', f"{de_num(l['pop'])} ({stand})"), ('Fläche', de_num(l['area']) + ' km²'), ('Einwohner je km²', de_num(l['pop'] / l['area'])),
             ('Kreise', sum(k['land'] == lid for k in D['kreise'].values()))]
    open(f'{OUT}/r/{rid}.html', 'w').write(page(rid, l['name'], desc, facts, f"wappen/{l.get('coa') or 'DEW'}.png")); urls.append(f'{BASE}r/{rid}.html')
for kid, k in D['kreise'].items():
    rid = 'k-' + kid; l = D['laender'][k['land']]; n = kname(k)
    art = 'Kreisfreie Stadt' if k['typ'] != 'Landkreis' else 'Landkreis'
    desc = f"{n} in {l['name']}:" if n != k['short'] else f"{n} – {art} in {l['name']}:"
    desc += f" {de_num(k['pop'])} Einwohner auf {de_num(k['area'], 1)} km². Gemeinden, Bevölkerung, Wirtschaft, Wahlen und Geschichte auf einer interaktiven Karte."
    facts = [('Art', k.get('typ')), ('Land', l['name']), ('Einwohner', f"{de_num(k['pop'])} ({stand})"), ('Fläche', de_num(k['area'], 1) + ' km²'),
             ('Einwohner je km²', de_num(k['pop'] / k['area'])), ('Kreissitz', k.get('seat')), ('Kfz-Kennzeichen', k.get('kfz'))]
    open(f'{OUT}/r/{rid}.html', 'w').write(page(rid, n, desc, facts, f"wappen/{k.get('coa') or l.get('coa') or 'DEW'}.png")); urls.append(f'{BASE}r/{rid}.html')

open(OUT + '/sitemap.xml', 'w').write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
                                      + ''.join(f'<url><loc>{u}</loc></url>\n' for u in urls) + '</urlset>\n')
open(OUT + '/robots.txt', 'w').write(f'User-agent: *\nAllow: /\nSitemap: {BASE}sitemap.xml\n')
print('Seiten', len(urls) - 1)
