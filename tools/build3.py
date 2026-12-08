"""Gemeindeebene: data/gem/<Kreis-AGS>.json (Grenzen + Kennzahlen) und data/gemidx.json (Suchindex)."""
import json, os, sys, re, openpyxl
S = os.path.dirname(os.path.abspath(__file__)) + '/'; OUT = sys.argv[1]
att = json.load(open(S + 'dl3/gem_attr.json'))
ok = lambda v: None if v is None or abs(v) > 1e8 else v
wb = openpyxl.load_workbook(S + 'dl2/gv.xlsx', read_only=True, data_only=True); ws = wb.worksheets[1]
vb, gem = {}, {}
TYP = {'61': 'Kreisfreie Stadt', '62': 'Stadtkreis', '63': 'Stadt', '64': 'Gemeinde', '65': 'Gemeindefreies Gebiet', '66': 'Gemeindefreies Gebiet', '67': 'Stadt'}
num = lambda s: float(str(s).replace(',', '.')) if s not in (None, '') else None
for r in ws.iter_rows(min_row=7, values_only=True):
    if r[0] == '50' and r[1] != '50': vb[r[2] + r[3] + r[4] + r[5]] = r[7]
    if r[0] != '60': continue
    ags = r[2] + r[3] + r[4] + r[6]
    name, _, title = r[7].partition(', ')
    title = re.sub(r'\s+', ' ', {'M': 'Markt', 'St': 'Stadt', 'GKSt': 'Große Kreisstadt'}.get(title, title))
    if re.match(r'gemfr|gemeindefrei', title): title = ''
    unbew = r[1] == '66'
    typ = TYP.get(r[1], 'Gemeinde')
    if typ == 'Gemeinde' and 'stadt' in (title or '').lower(): typ = 'Stadt'
    gem[ags] = dict(id=ags, n=name, x=title or None, t=typ, vb=vb.get(r[2] + r[3] + r[4] + r[5]),
                    area=r[8], pop=None if unbew else r[9], m=None if unbew else r[10], f=None if unbew else r[11],
                    plz=(r[13] if not unbew else r[9]) or None, lon=num(r[14]), lat=num(r[15]), reise=r[17], urb=r[19])
A1, A2, A4 = att['ai002_1_5'], att['ai002_2_5'], att['ai002_4_5']
GTS = json.load(open(S + 'dl3/gem_ts.json')) if os.path.exists(S + 'dl3/gem_ts.json') else {}
RA2 = json.load(open(S + 'dl2/ra_data2.json')); GEMF = [k for k, v in RA2.items() if '5' in v]
for ags, g in gem.items():
    a2 = A2.get(ags, {}); a4 = A4.get(ags, {})
    for k, c in [('a0_17', 'ai0203'), ('a18_24', 'ai0204'), ('a25_44', 'ai0205'), ('a45_64', 'ai0206'), ('a65', 'ai0207')]: g[k] = ok(a2.get(c))
    g['avgAge'] = ok(a4.get('ai0218'))
    for key in GEMF: g[key] = RA2[key]['5'].get(ags)
    ser = GTS.get(ags)  # Dichte-Reihe kompakt: [Startjahr, Wert, Wert, …]
    if ser and len(ser) >= 3:
        ys = sorted(int(y) for y in ser); g['dTS'] = [ys[0]] + [ser.get(str(y), ser.get(y)) for y in range(ys[0], ys[-1] + 1)]
    if g['pop'] and g['area']: g['dens'] = round(g['pop'] / g['area'], 1)
    if g['pop'] and g['f']: g['fem'] = round(g['f'] / g['pop'] * 100, 1)
geo = {}
for l in range(1, 17):
    d = json.load(open(S + f'dl3/geo_{l:02d}.json'))
    for f in d['features']:
        rings = []
        for ring in f['geometry']['rings']:
            pts = []
            for x, y in ring:
                p = [round(x, 3), round(y, 3)]
                if not pts or p != pts[-1]: pts.append(p)
            if len(pts) >= 4: rings.append(pts)
        if rings: geo[f['attributes']['ags']] = [rings]
miss = [a for a in gem if a not in geo]; extra = [a for a in geo if a not in gem]
print('gem', len(gem), 'geo', len(geo), 'ohne Geometrie', len(miss), miss[:5], 'nur Geometrie', len(extra), extra[:5])
os.makedirs(OUT + '/data/gem', exist_ok=True)
for fn in os.listdir(OUT + '/data/gem'): os.remove(OUT + '/data/gem/' + fn)
byK = {}
for ags, g in gem.items(): byK.setdefault(ags[:5], []).append(g)
def delta(poly):
    """Ring als flache Ganzzahlliste in Tausendstel Grad: erster Punkt absolut, danach Differenzen (kleiner nach gzip)."""
    out = []
    for ring in poly:
        flat, px, py = [], 0, 0
        for x, y in ring:
            X, Y = round(x * 1000), round(y * 1000); flat += [X - px, Y - py]; px, py = X, Y
        out.append(flat)
    return out
tot = nfiles = 0
for kid, lst in byK.items():  # eine Datei je Kreis: beim Hineinzoomen wird nur dieser Kreis geladen
    if len(lst) < 2: continue
    lst.sort(key=lambda g: -(g['pop'] or 0))
    for g in lst:
        if g['id'] in geo: g['p'] = [delta(poly) for poly in geo[g['id']]]
    s = json.dumps([{a: b for a, b in g.items() if b is not None} for g in lst], ensure_ascii=False, separators=(',', ':'))
    open(OUT + f'/data/gem/{kid}.json', 'w').write(s); tot += len(s); nfiles += 1
idx = [[g['id'], g['n'], g['pop'] or 0, 'S' if 'Stadt' in g['t'] else 'G'] for ags, g in gem.items() if len(byK[ags[:5]]) > 1 and g['t'] not in ('Gemeindefreies Gebiet',)]
open(OUT + '/data/gemidx.json', 'w').write(json.dumps(idx, ensure_ascii=False, separators=(',', ':')))
print('files', nfiles, 'total', tot // 1024, 'KB', 'max', max(os.path.getsize(OUT + '/data/gem/' + f) for f in os.listdir(OUT + '/data/gem')) // 1024, 'KB', 'idx', os.path.getsize(OUT + '/data/gemidx.json') // 1024, 'KB')
