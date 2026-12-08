import sys, json, time, urllib.request, urllib.parse
import os
S = os.path.dirname(os.path.abspath(__file__)) + '/'
exec(open(S + 'ra.py').read().split("if __name__")[0])
OUT = S + 'dl3/'; os.makedirs(OUT, exist_ok=True)
att = {}
sys.path.insert(0, S); from fetchra import latest  # -I nimmt das Skriptverzeichnis nicht in sys.path auf
years = {t: latest(t, 5, 10000) for t in ('ai002_1_5', 'ai002_2_5', 'ai002_4_5')}
GEOY = years['ai002_1_5']  # Gebietsstand der Grenzen = Jahrgang der Einwohnerzahlen
print('Jahrgänge', years)
_p = S + 'dl2/meta.json'; _m = json.load(open(_p)) if os.path.exists(_p) else {}; _m['geoGem'] = GEOY; json.dump(_m, open(_p, 'w'))
for t, j in years.items():
    att[t] = {f['attributes']['ags']: f['attributes'] for f in q(t, 5, j)['features']}
    print(t, len(att[t]))
json.dump(att, open(OUT + 'gem_attr.json', 'w'))
for l in ['%02d' % i for i in range(1, 17)]:
    sql = f"SELECT * FROM verwaltungsgrenzen_gesamt WHERE typ = 5 AND jahr = {GEOY} AND ags LIKE '{l}%'"
    layer = {"source": {"type": "dataLayer", "dataSource": {"type": "queryTable", "workspaceId": "gdb", "query": sql, "oidFields": "id", "geometryType": "esriGeometryPolygon", "spatialReference": {"wkid": 25832}}}}
    p = {'layer': json.dumps(layer), 'where': '1=1', 'outFields': 'ags,gen', 'returnGeometry': 'true', 'outSR': 4326, 'maxAllowableOffset': 0.0012, 'geometryPrecision': 4, 'f': 'json'}
    for a in range(4):
        try:
            r = urllib.request.urlopen(urllib.request.Request('https://www.gis-idmz.nrw.de/arcgis/rest/services/stba/regionalatlas/MapServer/dynamicLayer/query', data=urllib.parse.urlencode(p).encode(), headers={'User-Agent': 'DeutschlandInteraktivBuilder/1.0'}), timeout=300).read(); break
        except Exception as e: print('retry', l, e); time.sleep(5)
    d = json.loads(r); open(OUT + f'geo_{l}.json', 'wb').write(r)
    print(l, len(d.get('features', [])), d.get('exceededTransferLimit'), len(r) // 1024, 'KB', d.get('error'))
