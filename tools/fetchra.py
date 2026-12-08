"""Regionalatlas-Kennzahlen (neuester weitgehend vollständiger Jahrgang je Tabelle) für Bund, Länder und Kreise -> dl2/ra_data.json"""
import os, json
S = os.path.dirname(os.path.abspath(__file__)) + '/'
exec(open(S + 'ra.py').read().split("if __name__")[0])
ok = lambda v: v is not None and abs(v) < 1e8


def latest(table, typ=3, need=380):
    """Neuestes Jahr, in dem mindestens `need` Gebiete der Ebene `typ` Werte haben."""
    n = {}
    for f in q(table, typ)['features']:
        a = f['attributes']
        if any(ok(v) for k, v in a.items() if k.startswith('ai') and k[2:3].isdigit()): n[a['jahr']] = n.get(a['jahr'], 0) + 1
    good = [y for y, c in n.items() if c >= need]
    if not good: raise SystemExit(f'{table}: kein vollständiger Jahrgang ({n})')
    return max(good)


if __name__ == '__main__':
    T = ['ai002_1_5', 'ai002_2_5', 'ai002_4_5', 'ai005', 'ai007_1', 'ai008_1_5', 'ai013_1', 'ai014_1', 'ai016_1', 'ai_n_04', 'ai_s_02']
    LEVEL = {'ai_s_02': (1, 16)}  # Armutsgefährdung gibt es nur für Länder
    out = {}
    for t in T:
        y = latest(t, *LEVEL.get(t, (3, 380))); out[t] = {'year': y}
        for typ in (0, 1, 3):
            d = q(t, typ, y)
            out[t][typ] = {} if 'error' in d else {f['attributes']['ags']: {k: v for k, v in f['attributes'].items() if k.startswith('ai')} for f in d['features']}
        print(t, y, {k: len(v) for k, v in out[t].items() if k != 'year'}, flush=True)
    json.dump(out, open(S + 'dl2/ra_data.json', 'w'))
