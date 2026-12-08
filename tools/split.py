"""Lagert Detaildaten der Kreise aus data/data.js in data/kd/<Land>.json aus (Nachladen beim Öffnen eines Kreises)."""
import json, os, sys
OUT = sys.argv[1]
DETAIL = ['hist', 'intro', 'pyr', 'gdpTS', 'popTS', 'topGem', 'btw', 'alqTS', 'avgAgeTS', 'incomeTS', 'pkwTS', 'a65TS', 'densTS']
src = open(OUT + '/data/data.js').read()
D = json.loads(src[len('window.DATA='):-1])
os.makedirs(OUT + '/data/kd', exist_ok=True)
per = {}
for kid, k in D['kreise'].items():
    per.setdefault(k['land'], {})[kid] = {f: k.pop(f) for f in DETAIL if f in k}
for lid, d in per.items():
    open(OUT + f'/data/kd/{lid}.json', 'w').write(json.dumps(d, ensure_ascii=False, separators=(',', ':')))
open(OUT + '/data/data.js', 'w').write('window.DATA=' + json.dumps(D, ensure_ascii=False, separators=(',', ':')) + ';')
print('data.js', os.path.getsize(OUT + '/data/data.js') // 1024, 'KB; kd max', max(os.path.getsize(OUT + '/data/kd/' + f) for f in os.listdir(OUT + '/data/kd')) // 1024, 'KB')
