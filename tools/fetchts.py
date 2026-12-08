"""Zeitreihen aus dem Regionalatlas (alle Jahrgänge) für Länder (typ 1) und Kreise (typ 3) -> dl2/ra_ts.json"""
import sys, os, json
S = os.path.dirname(os.path.abspath(__file__)) + '/'
exec(open(S + 'ra.py').read().split("if __name__")[0])
T = {'alq': ('ai008_1_5', 'ai0801'), 'avgAge': ('ai002_4_5', 'ai0218'), 'income': ('ai016_1', 'ai1601'), 'pkw': ('ai013_1', 'ai1301'), 'a65': ('ai002_2_5', 'ai0207')}
out = {}
for key, (t, c) in T.items():
    for typ in (1, 3):
        d = q(t, typ)
        if d.get('exceededTransferLimit'): print('LIMIT', t, typ)
        n = 0
        for f in d['features']:
            a = f['attributes']; v = a.get(c)
            if v is None or abs(v) > 1e8: continue
            out.setdefault(key, {}).setdefault(a['ags'], {})[a['jahr']] = v; n += 1
        print(key, typ, len(d['features']), n)
os.makedirs(S + 'dl2', exist_ok=True)
json.dump(out, open(S + 'dl2/ra_ts.json', 'w'))
