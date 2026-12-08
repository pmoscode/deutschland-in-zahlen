"""Erweitert data/data.js um Regionalatlas-, Eurostat-Zeitreihen-, Gemeinde-, Wahl- und Geografiedaten."""
import json, re, sys, os, html as H
S = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, S)
from es import es
from wtclean import clean, infobox
import openpyxl
D2 = S + '/dl2/'; OUT = sys.argv[1]
exec(open(S + '/tables.py').read().split("if __name__")[0])
cl = lambda s: re.sub(r'\s+', ' ', (s or '').replace('\xad', '').replace('﻿', '')).strip()

src = open(OUT + '/data/data.js').read()
DATA = json.loads(src[len('window.DATA='):-1])
LA, KR = DATA['laender'], DATA['kreise']
ABBR2ID = {l['abbr']: k for k, l in LA.items()}
NUTS1 = {l['nuts']: k for k, l in LA.items()}
NUTS3 = {k['nuts']: kid for kid, k in KR.items()}

def ok(v):
    return None if v is None or (isinstance(v, (int, float)) and abs(v) > 1e8) else v

# ---------- Regionalatlas ----------
ra = json.load(open(D2 + 'ra_data.json'))
RAF = {  # key: (table, code)
    'popDev': ('ai002_1_5', 'ai0202'), 'ausl': ('ai002_1_5', 'ai0208'), 'birth': ('ai002_1_5', 'ai0209'), 'death': ('ai002_1_5', 'ai0210'),
    'natSaldo': ('ai002_1_5', 'ai0211'), 'migSaldo': ('ai002_1_5', 'ai0212'),
    'a0_17': ('ai002_2_5', 'ai0203'), 'a18_24': ('ai002_2_5', 'ai0204'), 'a25_44': ('ai002_2_5', 'ai0205'), 'a45_64': ('ai002_2_5', 'ai0206'), 'a65': ('ai002_2_5', 'ai0207'),
    'avgAge': ('ai002_4_5', 'ai0218'), 'oldQ': ('ai_n_04', 'ai0215'),
    'alq': ('ai008_1_5', 'ai0801'), 'ltu': ('ai008_1_5', 'ai0808'),
    'et': ('ai007_1', 'ai0701'), 'sAgr': ('ai007_1', 'ai0702'), 'sProd': ('ai007_1', 'ai0703'), 'sTrade': ('ai007_1', 'ai0707'), 'sFin': ('ai007_1', 'ai0708'), 'sPub': ('ai007_1', 'ai0709'),
    'pkw': ('ai013_1', 'ai1301'), 'beds': ('ai014_1', 'ai1401'), 'income': ('ai016_1', 'ai1601'),
    'btwCDU': ('ai005', 'ai0501'), 'btwSPD': ('ai005', 'ai0502'), 'btwFDP': ('ai005', 'ai0503'), 'btwGRUENE': ('ai005', 'ai0504'),
    'btwLINKE': ('ai005', 'ai0505'), 'btwAfD': ('ai005', 'ai0507'), 'btwTurnout': ('ai005', 'ai0506'),
    'poverty': ('ai_s_02', 'ai2301'),
}
years = {k: ra[t]['year'] for k, (t, c) in RAF.items()}
for kid, k in KR.items():
    for f, (t, c) in RAF.items():
        k[f] = ok(ra[t]['3'].get(kid, {}).get(c))
for lid, l in LA.items():
    for f, (t, c) in RAF.items():
        l[f] = ok(ra[t]['1'].get(lid, {}).get(c))

# Weitere Themen (Flächennutzung, Bildung, Betreuung, Wohnen, Tourismus, Unfälle, Pflege)
ra2 = json.load(open(D2 + 'ra_data2.json'))
for key, rec in ra2.items():
    years[key] = rec['year']
    for lid, l in LA.items(): l[key] = rec['1'].get(lid)
    for kid, k in KR.items(): k[key] = rec['3'].get(kid)

BTWP = [('btwCDU', 'CDU/CSU'), ('btwAfD', 'AfD'), ('btwSPD', 'SPD'), ('btwGRUENE', 'Grüne'), ('btwLINKE', 'Die Linke'), ('btwFDP', 'FDP')]
def btw(o):
    vals = [(n, o.get(f)) for f, n in BTWP if o.get(f) is not None]
    if not vals: return
    o['btw'] = [[n, v] for n, v in sorted(vals, key=lambda x: -x[1])]
    o['btw'].append(['Sonstige', round(100 - sum(v for _, v in vals), 1)])
    o['btwWin'] = o['btw'][0][0]
    for f, _ in BTWP: o.pop(f, None)
for o in list(KR.values()) + list(LA.values()): btw(o)

# Bundestagswahl 2025 nach Kreisen von der Bundeswahlleiterin (alle Parteien; ersetzt die Regionalatlas-Werte)
# Quelle: https://www.bundeswahlleiterin.de/bundestagswahlen/2025/ergebnisse/weitere-ergebnisse.html (btw2025kreis.csv)
import csv
BWL = {'CDU': 'CDU/CSU', 'CSU': 'CDU/CSU', 'AfD': 'AfD', 'SPD': 'SPD', 'GRÜNE': 'Grüne', 'Die Linke': 'Die Linke', 'BSW': 'BSW', 'FDP': 'FDP', 'FREIE WÄHLER': 'Freie Wähler'}
rows = list(csv.reader(open(D2 + 'btw2025kreis.csv', encoding='utf-8-sig'), delimiter=';'))
hd = rows[4]; zs = [i for i, x in enumerate(hd) if x.endswith(' - Zweitstimmen')]
iv = hd.index('Gültige - Zweitstimmen'); iA, iB = 3, 4
ZK = {'CDU/CSU': 'CDU', 'AfD': 'AfD', 'SPD': 'SPD', 'Grüne': 'GRUENE', 'Die Linke': 'LINKE', 'BSW': 'BSW', 'FDP': 'FDP', 'Freie Wähler': 'FW'}
agg = {}
def add(key, r):
    a = agg.setdefault(key, {'A': 0, 'B': 0, 'V': 0, 'P': {}})
    a['A'] += int(r[iA] or 0); a['B'] += int(r[iB] or 0); a['V'] += int(r[iv] or 0)
    for i in zs:
        n = hd[i].split(' - ')[0]
        if n in BWL: a['P'][BWL[n]] = a['P'].get(BWL[n], 0) + int(r[i] or 0)
for r in rows[5:]:
    if len(r) < 10 or not r[1].strip(): continue
    kid = '11000' if r[1].startswith('11') else r[1]
    add(kid, r); add(kid[:2], r)
for key, a in agg.items():
    o = LA.get(key) if len(key) == 2 else KR.get(key)
    if o is None: print('BTW: unbekannt', key); continue
    res = sorted(([n, round(100 * v / a['V'], 1)] for n, v in a['P'].items()), key=lambda x: -x[1])
    res.append(['Sonstige', round(100 - sum(v for _, v in res), 1)])
    o['btw'] = res; o['btwWin'] = res[0][0]; o['btwTurnout'] = round(100 * a['B'] / a['A'], 1)
    for n, v in res: o['z' + ZK.get(n, '')] = v if n in ZK else None
    o.pop('z', None)
print('BTW BWL', sum(len(k) == 5 for k in agg), 'Kreise')

# ---------- Eurostat Zeitreihen + Pyramiden ----------
def series(path, unit=None):
    d = json.load(open(path)); ids = d['id']; size = d['size']
    rev = {k: {i: v for v, i in d['dimension'][k]['category']['index'].items()} for k in ids}
    out = {}
    for flat, val in d['value'].items():
        flat = int(flat); c = {}
        for k, s in zip(reversed(ids), reversed(size)): c[k] = rev[k][flat % s]; flat //= s
        if not c['geo'].startswith('DE'): continue
        if unit and c.get('unit') != unit: continue
        out.setdefault(c['geo'], {})[c['time']] = val
    return out
def ts(m):
    return [[int(y), v] for y, v in sorted(m.items())]
pop3 = series(D2 + 'popts_nuts3.json'); pop1 = series(D2 + 'popts_nuts1.json'); pop0 = series(D2 + 'popts_0.json')
g1 = series(D2 + 'gdpts_1.json', 'MIO_EUR'); g1h = series(D2 + 'gdpts_1.json', 'EUR_HAB')
g0 = series(D2 + 'gdpts_0.json', 'MIO_EUR'); g0h = series(D2 + 'gdpts_0.json', 'EUR_HAB')
g3h = series(D2 + 'gdpts_3.json', 'EUR_HAB')
for kid, k in KR.items():
    k['popTS'] = ts(pop3.get(k['nuts'], {})); k['gdpTS'] = ts(g3h.get(k['nuts'], {}))
for lid, l in LA.items():
    l['popTS'] = ts(pop1.get(l['nuts'], {})); l['gdpTS'] = ts(g1h.get(l['nuts'], {})); l['gdpAbsTS'] = ts(g1.get(l['nuts'], {}))
DE = DATA['de']
DE['popTS'] = ts(pop0.get('DE', {})); DE['gdpTS'] = ts(g0h.get('DE', {})); DE['gdpAbsTS'] = ts(g0.get('DE', {}))

AG = ['Y_LT5', 'Y5-9', 'Y10-14', 'Y15-19', 'Y20-24', 'Y25-29', 'Y30-34', 'Y35-39', 'Y40-44', 'Y45-49', 'Y50-54', 'Y55-59', 'Y60-64', 'Y65-69', 'Y70-74', 'Y75-79', 'Y80-84', 'Y_GE85']
def pyr(path):
    d = json.load(open(path)); ids = d['id']; size = d['size']
    rev = {k: {i: v for v, i in d['dimension'][k]['category']['index'].items()} for k in ids}
    yr = list(d['dimension']['time']['category']['index'])[0]
    out = {}
    for flat, val in d['value'].items():
        flat = int(flat); c = {}
        for k, s in zip(reversed(ids), reversed(size)): c[k] = rev[k][flat % s]; flat //= s
        if c['geo'].startswith('DE') and c['age'] in AG:
            out.setdefault(c['geo'], {}).setdefault(c['sex'], {})[c['age']] = val
    res = {g: [[v['M'].get(a), v['F'].get(a)] for a in AG] for g, v in out.items() if 'M' in v and 'F' in v}
    return yr, res
yp, p3 = pyr(D2 + 'pyr_nuts3.json'); _, p1 = pyr(D2 + 'pyr_nuts1.json'); _, p0 = pyr(D2 + 'pyr_0.json')
for k in KR.values(): k['pyr'] = p3.get(k['nuts'])
for l in LA.values(): l['pyr'] = p1.get(l['nuts'])
DE['pyr'] = p0.get('DE')

# ---------- Gemeinden ----------
wb = openpyxl.load_workbook(D2 + 'gv.xlsx', read_only=True, data_only=True); ws = wb.worksheets[1]
gem = {}
for r in ws.iter_rows(min_row=7, values_only=True):
    if r[0] != '60' or r[9] is None or r[1] in ('65', '66'): continue
    kid = r[2] + r[3] + r[4]
    gem.setdefault(kid, []).append([re.sub(r',\s*(Stadt|Hansestadt|Landeshauptstadt|Universitätsstadt|GKSt|Große Kreisstadt|Mittelstadt|Kreisstadt|Markt|Flecken|Bergstadt|Wissenschaftsstadt|Klingenstadt|documenta-Stadt|Stadt der FernUniversität|Freie und Hansestadt|kreisfreie Stadt).*$', '', r[7]), int(r[9]), float(r[8]), r[1] in ('61', '62', '63', '67')])
for kid, k in KR.items():
    g = sorted(gem.get(kid, []), key=lambda x: -x[1])
    k['nGem'] = len(g); k['nStadt'] = sum(1 for x in g if x[3]); k['topGem'] = [x[:3] for x in g[:6]]
for lid, l in LA.items():
    g = sorted([x + [kid] for kid, v in gem.items() if kid.startswith(lid) for x in v], key=lambda x: -x[1])
    l['nGem'] = len(g); l['topGem'] = [[x[0], x[1], x[2], x[4]] for x in g[:10]]
DE['nGem'] = sum(len(v) for v in gem.values())
DE['topGem'] = [[x[0], x[1], x[2], x[4]] for x in sorted([x + [kid] for kid, v in gem.items() for x in v], key=lambda x: -x[1])[:15]]

# ---------- Wahlen ----------
wp2 = json.load(open(D2 + 'wp2.json'))
ELEC = {'08': 'Landtagswahl in Baden-Württemberg 2026', '09': 'Landtagswahl in Bayern 2023', '12': 'Landtagswahl in Brandenburg 2024', '04': 'Bürgerschaftswahl in Bremen 2023',
        '06': 'Landtagswahl in Hessen 2023', '13': 'Landtagswahl in Mecklenburg-Vorpommern 2026', '03': 'Landtagswahl in Niedersachsen 2022', '05': 'Landtagswahl in Nordrhein-Westfalen 2022',
        '07': 'Landtagswahl in Rheinland-Pfalz 2026', '10': 'Landtagswahl im Saarland 2022', '14': 'Landtagswahl in Sachsen 2024', '15': 'Landtagswahl in Sachsen-Anhalt 2026',
        '01': 'Landtagswahl in Schleswig-Holstein 2022', '16': 'Landtagswahl in Thüringen 2024', '11': 'Wahl zum Abgeordnetenhaus von Berlin 2026', '02': 'Bürgerschaftswahl in Hamburg 2025'}
PNAME = {'FW(BY)': 'Freie Wähler', 'FW(BV)': 'Freie Wähler', 'FW': 'Freie Wähler', 'Sonst.': 'Sonstige', 'Union': 'CDU/CSU', 'Linke': 'Die Linke', 'LINKE': 'Die Linke', 'GRÜNE': 'Grüne'}
def wahl(title):
    ib = infobox(wp2[title]['wt'], 'Wahldiagramm')
    res = []
    for i in range(1, 25):
        p = clean(ib.get('PARTEI%d' % i, '')); e = ib.get('ERGEBNIS%d' % i)
        if not p or e is None: continue
        num = lambda s: float(re.sub(r'<!--.*?-->', '', s).strip().replace(',', '.')) if s and re.search(r'\d', s) else None
        res.append([PNAME.get(p, p), num(e), num(ib.get('ERGEBNISALT%d' % i))])
    t2 = clean(ib.get('TITEL2', ''))
    m = re.search(r'(\d+[,.]\d+)\s*%', t2)
    return dict(title=title, res=res, turnout=float(m.group(1).replace(',', '.')) if m else None, prev=clean(ib.get('JAHRALT', '')))
def wahl_listen(title):
    w = wp2[title]['wt']; i = w.find('{{Wahl Listen Zwei'); body = w[i:w.find('\n}}', i)]
    rows = []
    for line in body.split('\n')[1:]:
        cells = [c.strip() for c in re.split(r'\|(?![^\[]*\]\])', line)[1:]]
        if len(cells) < 4: continue
        name = clean(cells[0]); z = cells[3].replace('.', '')
        if not z.isdigit(): continue
        dm = re.search(r'DSZ\d+=([^|]*)', line); d = None
        if dm and re.search(r'\d', dm.group(1)):
            d = float(re.search(r'(\d+,\d+)', dm.group(1).replace('{{0}}', '')).group(1).replace(',', '.')) * (-1 if 'Gefallen' in dm.group(1) else 1)
        rows.append([PNAME.get(name, name), int(z), d])
    tot = sum(r[1] for r in rows); res = []
    for n, z, d in rows:
        sh = round(z / tot * 100, 1); res.append([n, sh, round(sh - d, 1) if d is not None else (0.0 if n == 'BSW' else None)])
    big = res[:7]; rest = res[7:]
    big.append(['Sonstige', round(sum(r[1] for r in rest), 1), None])
    m = re.search(r'Wahlbeteiligung erreichte mit (\d+,\d) %', w)
    return dict(title=title, res=big, turnout=float(m.group(1).replace(',', '.')) if m else None, prev='2023')
for lid, t in ELEC.items(): LA[lid]['ltw'] = wahl(t)
LA['11']['ltw'] = wahl_listen(ELEC['11'])
DE['btw'] = wahl('Bundestagswahl 2025')
DE['btw']['turnout'] = None
bt = wp2['Bundestagswahl 2025']['wt']; m = re.search(r'Wahlbeteiligung[^\d]{0,40}(\d{2}[,.]\d)\s*', bt)
if m: DE['btw']['turnout'] = float(m.group(1).replace(',', '.'))

# ---------- Geografie der Länder ----------
T = tables(D2 + 'h_Liste_der_höchsten_Berge_der_deutschen_Länder.html')
berg = next(t for t in T if t and len(t[0]) > 5 and cl(t[0][0]['t']) == 'Land')
NAME2ID = {l['name']: k for k, l in LA.items()}; NAME2ID['Bremen'] = '04'
for r in berg[1:]:
    c = [cl(x['t']) for x in r]; nm = re.sub(r'\s*\(Liste\)', '', c[0])
    if nm in NAME2ID: LA[NAME2ID[nm]]['peak'] = [c[1], c[2].replace(' m', ''), c[4]]
T = tables(D2 + 'h_Nationalparks_in_Deutschland.html')
np_t = next(t for t in T if t and cl(t[0][0]['t']) == 'Name' and len(t) > 10)
DE['nationalparks'] = []
for r in np_t[1:]:
    c = [cl(x['t']) for x in r]
    if len(c) < 4: continue
    lands = [ABBR2ID[a] for a in dict.fromkeys(re.findall(r'\b([A-Z]{2})\b', c[1])) if a in ABBR2ID]
    rec = [c[0], c[2], c[3], lands]
    DE['nationalparks'].append(rec)
    for lid in lands: LA[lid].setdefault('nps', []).append(rec[:3])
T = tables(D2 + 'h_Feiertag_Deutschland.html')[0]
head = [cl(x['t'])[:2] for x in T[0]]
for r in T[2:]:
    c = [cl(x['t']) for x in r]
    if len(c) != len(head) or not re.match(r'^\d|^[A-ZÄÖÜ(]', c[0]) or c[0].startswith(('Gesamt', 'davon')): continue
    name = c[0]
    for i, a in enumerate(head[1:], 1):
        v = c[i]
        if v == 'ja' or v.startswith('seit'):
            LA[ABBR2ID[a]].setdefault('feiertage', []).append(name + (' (' + v + ')' if v.startswith('seit') else ''))
for r in T:
    c = [cl(x['t']) for x in r]
    if c and c[0].startswith('Gesamtzahl'):
        for i, a in enumerate(head[1:], 1): LA[ABBR2ID[a]]['nFeiertage'] = int(c[i])

# Welterbe: Region-Code + Koordinate je Eintrag (Tabelle 0 = eingetragene Stätten)
h = open(D2 + 'h_welterbe.html').read()
first = h[:h.find('</table>')]
rows = re.split(r'<tr[ >]', first)[2:]
geoK = json.loads(open(OUT + '/data/geo.js').read()[len('window.GEO='):-1].replace('{l:', '{"l":').replace(',k:', ',"k":'))['k']
def inpoly(x, y, ring):
    c = False; j = len(ring) - 1
    for i in range(len(ring)):
        xi, yi = ring[i]; xj, yj = ring[j]
        if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi) + xi: c = not c
        j = i
    return c
def kreis_at(lon, lat):
    for f in geoK:
        for poly in f['p']:
            if inpoly(lon, lat, poly[0]) and not any(inpoly(lon, lat, hole) for hole in poly[1:]): return NUTS3.get(f['id'])
DE['welterbe'] = []; pending = []
for r in rows:
    tds = re.findall(r'<td[^>]*>(.*?)</td>', r, flags=re.S)
    if len(tds) < 5: continue
    txt = lambda s: cl(H.unescape(re.sub(r'<[^>]+>', ' ', re.sub(r'<sup.*?</sup>', '', s, flags=re.S))))
    name = re.sub(r'\s*\(\s*Lage\s*\)\s*$', '', txt(tds[1])); yr = txt(tds[2]); typ = txt(tds[3])
    regs = list(dict.fromkeys(re.findall(r'region:DE-([A-Z]{2})', r)))
    coords = re.findall(r'params=([\d.]+)_N_([\d.]+)_E', r)
    lands = [ABBR2ID[a] for a in regs if a in ABBR2ID]
    kreis = None
    if coords:
        lat, lon = map(float, coords[0]); kreis = kreis_at(lon, lat)
        if kreis and not lands: lands = [kreis[:2]]
    if not kreis:
        art = re.search(r'<a href="/wiki/([^"#]+)"', tds[1])
        if art: pending.append((art.group(1), len(DE['welterbe'])))
    rec = dict(n=name, y=yr, t={'K': 'Kultur', 'N': 'Natur', 'K/N': 'Kultur/Natur'}.get(typ.split(' ')[0], typ.split(' ')[0]), l=lands, k=kreis)
    DE['welterbe'].append(rec)
    for lid in lands: LA[lid].setdefault('welterbe', []).append([name, yr, rec['t']])
    if kreis: KR[kreis].setdefault('welterbe', []).append([name, yr, rec['t']])

# Koordinaten der Artikel für Stätten ohne Lage-Angabe
import urllib.request, urllib.parse
if pending:
    titles = [urllib.parse.unquote(t).replace('_', ' ') for t, _ in pending]
    q = urllib.parse.urlencode({'action': 'query', 'prop': 'coordinates', 'titles': '|'.join(titles), 'redirects': 1, 'format': 'json', 'formatversion': 2})
    r = json.load(urllib.request.urlopen(urllib.request.Request('https://de.wikipedia.org/w/api.php?' + q, headers={'User-Agent': 'DeutschlandInteraktivBuilder/1.0'})))
    red = {x['from']: x['to'] for x in r['query'].get('redirects', [])}
    co = {p['title']: p['coordinates'][0] for p in r['query']['pages'] if p.get('coordinates')}
    for (t, idx), tt in zip(pending, titles):
        c = co.get(red.get(tt, tt))
        if not c: continue
        k = kreis_at(c['lon'], c['lat']); rec = DE['welterbe'][idx]
        if not k: continue
        rec['k'] = k
        if not rec['l']: rec['l'] = [k[:2]]
        for lid in rec['l']:
            if [rec['n'], rec['y'], rec['t']] not in LA[lid].get('welterbe', []): LA[lid].setdefault('welterbe', []).append([rec['n'], rec['y'], rec['t']])
        KR[k].setdefault('welterbe', []).append([rec['n'], rec['y'], rec['t']])
for kid in ('11000', '02000'):
    for f in RAF:
        if KR[kid].get(f) is None: KR[kid][f] = LA[kid[:2]].get(f)
    if not KR[kid].get('btw'): KR[kid]['btw'] = LA[kid[:2]].get('btw'); KR[kid]['btwWin'] = LA[kid[:2]].get('btwWin')
# Zeitreihen aus dem Regionalatlas (Gebietsstand des jeweiligen Jahres)
rts = json.load(open(D2 + 'ra_ts.json'))
for key, by in rts.items():
    for ags, ser in by.items():
        o = LA.get(ags) if len(ags) == 2 else KR.get(ags)
        if o is not None: o[key + 'TS'] = [[int(y), round(v, 1)] for y, v in sorted(ser.items(), key=lambda x: int(x[0]))]
DATA['stand']['years2'] = dict(ra=years, pyr=yp, popTS='2014–2025', gem='31.12.2024')
open(OUT + '/data/data.js', 'w').write('window.DATA=' + json.dumps(DATA, ensure_ascii=False, separators=(',', ':')) + ';')
print('ok', len(DE['welterbe']), 'welterbe', len(DE['nationalparks']), 'NP', os.path.getsize(OUT + '/data/data.js') // 1024, 'KB')
