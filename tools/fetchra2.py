"""Weitere Regionalatlas-Themen (neuester Jahrgang): Flächennutzung, Bildung, Betreuung, Wohnen,
Tourismus, Verkehrsunfälle, Pflege -> dl2/ra_data2.json  {key: {year, field, 1:{ags:v}, 3:{...}, 5:{...}}}"""
import os, json
S = os.path.dirname(os.path.abspath(__file__)) + '/'
exec(open(S + 'ra.py').read().split("if __name__")[0])
F = {  # key: (Tabelle, Feld, Gemeindeebene?)
    'fSied': ('ai001_2_5', 'ai0106', 1), 'fVerk': ('ai001_2_5', 'ai0107', 1), 'fLand': ('ai001_2_5', 'ai0108', 1), 'fWald': ('ai001_2_5', 'ai0109', 1), 'svProEw': ('ai001_2_5', 'ai0113', 1),
    'abi': ('ai003_2', 'ai0304', 0), 'ohneHs': ('ai003_2', 'ai0305', 0),
    'kita02': ('ai003_3', 'ai0306', 0), 'kita35': ('ai003_3', 'ai0307', 0),
    'efh': ('ai011_5', 'ai1101', 1),
    'stay': ('ai012_5', 'ai1201', 0), 'nights': ('ai012_5', 'ai1202', 0),
    'unf': ('ai013_2', 'ai1302', 0), 'tote': ('ai013_2', 'ai1304', 0),
    'pflege': ('ai014_2', 'ai1402', 0), 'heim': ('ai014_2', 'ai1405', 0),
}
ok = lambda v: v is not None and abs(v) < 1e8
out = {}; cache = {}
for key, (t, c, gem) in F.items():
    if t not in cache:  # neuester Jahrgang mit Werten auf Kreisebene
        rows = q(t, 3)['features']
        yrs = {}
        for f in rows:
            a = f['attributes']
            for k, v in a.items():
                if k.startswith('ai') and k[2].isdigit() and ok(v): yrs.setdefault(k, set()).add(a['jahr'])
        cache[t] = {k: max(v) for k, v in yrs.items()}
    y = cache[t].get(c)
    if not y: print('keine Daten', key); continue
    rec = {'year': y, 'field': c}
    for typ in ((1, 3, 5) if gem else (1, 3)):
        rec[str(typ)] = {f['attributes']['ags']: round(f['attributes'][c], 1) for f in q(t, typ, y)['features'] if ok(f['attributes'].get(c))}
    out[key] = rec
    print(key, y, {k: len(v) for k, v in rec.items() if isinstance(v, dict)})
json.dump(out, open(S + 'dl2/ra_data2.json', 'w'))
