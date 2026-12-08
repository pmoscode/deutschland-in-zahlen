"""Lädt alle Rohdaten für den Build nach tools/dl, dl2, dl3 und geo.

    python3 fetch.py stat   Statistik: Destatis, Eurostat, Regionalatlas, Bundeswahlleiterin
    python3 fetch.py wiki   Redaktionelles: Wikipedia, Wikidata
    python3 fetch.py geo    Kartengeometrie (Eurostat GISCO, vereinfacht mit mapshaper; braucht Node/npx)
    python3 fetch.py all    stat + wiki (Standard)

Jahrgänge werden, wo möglich, automatisch bestimmt (neuester vollständiger Stand).
Nach einer Wahl oder bei neuen Wikipedia-Lemmata die Listen WAHLEN und EXTRA unten anpassen.
"""
import datetime, json, os, re, subprocess, sys, time, urllib.error, urllib.parse, urllib.request

S = os.path.dirname(os.path.abspath(__file__)) + '/'
D, D2, D3, G = S + 'dl/', S + 'dl2/', S + 'dl3/', S + 'geo/'
for d in (D, D2, D3, G): os.makedirs(d, exist_ok=True)
UA = {'User-Agent': 'DeutschlandInteraktivBuilder/1.0 (open data map project; python-urllib)'}
PY = sys.executable
YEAR = datetime.date.today().year


def get(url, data=None, tries=6, timeout=180):
    for a in range(tries):
        try:
            return urllib.request.urlopen(urllib.request.Request(url, data=data, headers=UA), timeout=timeout).read()
        except urllib.error.HTTPError as e:
            if e.code == 404: raise
            wait = int(e.headers.get('Retry-After') or 0) or 5 * (a + 1)
        except Exception as e:
            wait = 5 * (a + 1)
        print('  erneuter Versuch in', wait, 's:', url[:90], flush=True); time.sleep(wait)
    raise SystemExit('Download fehlgeschlagen: ' + url)


def save(path, url, **kw):
    b = get(url, **kw); open(path, 'wb').write(b); print(' ', os.path.basename(path), len(b) // 1024, 'KB', flush=True); return b


def meta(**kw):
    p = D2 + 'meta.json'; m = json.load(open(p)) if os.path.exists(p) else {}
    m.update(kw); json.dump(m, open(p, 'w'), ensure_ascii=False)


def run(script, *args):
    print('>', script, *args, flush=True)
    subprocess.run([PY, '-I', S + script, *args], check=True, cwd=S)


# ---------------------------------------------------------------- Statistik
def destatis():
    base = 'https://www.destatis.de/DE/Themen/Laender-Regionen/Regionales/Gemeindeverzeichnis/Administrativ/'
    save(D + 'kreise.xlsx', base + '04-kreise.xlsx?__blob=publicationFile')
    save(D + 'laender.xlsx', base + '02-bundeslaender.xlsx?__blob=publicationFile')
    # Stichtag der Kreistabelle; das Gemeindeverzeichnis muss denselben Stichtag haben,
    # sonst passen Gemeinde- und Kreissummen nicht zusammen.
    import openpyxl
    title = ' '.join(str(c) for c in next(openpyxl.load_workbook(D + 'kreise.xlsx', read_only=True).worksheets[1].iter_rows(max_row=1, values_only=True)) if c)
    st = re.search(r'(\d\d\.\d\d\.(\d{4}))', title)
    if not st: raise SystemExit('Stichtag in kreise.xlsx nicht gefunden: ' + title[:120])
    save(D2 + 'gv.xlsx', base + f'Archiv/GVAuszugJ/{st.group(1).replace(".", "")}_Auszug_GV.xlsx?__blob=publicationFile')
    meta(stichtag=st.group(1))
    print('  Stichtag', st.group(1))


def eurostat():
    B = 'https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/'
    # BIP der Kreise: neuestes Jahr, für das (fast) alle 400 Kreise Werte haben
    d = json.loads(get(B + f'nama_10r_3gdp?unit=MIO_EUR&sinceTimePeriod={YEAR - 6}&geoLevel=nuts3'))
    geo, t, size = d['dimension']['geo']['category']['index'], d['dimension']['time']['category']['index'], d['size']
    de = [i for g, i in geo.items() if g.startswith('DE')]
    full = [y for y, ti in t.items() if sum(str(gi * size[-1] + ti) in d['value'] for gi in de) >= 0.95 * len(de)]
    gy = max(full); print('  BIP Kreise: Jahr', gy)
    files = {
        D + 'gdp3.json': f'nama_10r_3gdp?unit=EUR_HAB&unit=MIO_EUR&time={gy}&geoLevel=nuts3',
        D + 'gdp1.json': 'nama_10r_3gdp?unit=EUR_HAB&unit=MIO_EUR&lastTimePeriod=1&geoLevel=nuts1',
        D + 'gdp0.json': 'nama_10r_3gdp?unit=EUR_HAB&unit=MIO_EUR&lastTimePeriod=1&geo=DE',
        D + 'age3.json': 'demo_r_pjanind3?indic_de=MEDAGEPOP&lastTimePeriod=1&geoLevel=nuts3',
        D + 'age01.json': 'demo_r_pjanind3?indic_de=MEDAGEPOP&unit=YR&lastTimePeriod=1&geoLevel=nuts1',
        D + 'age0.json': 'demo_r_pjanind3?indic_de=MEDAGEPOP&unit=YR&lastTimePeriod=1&geo=DE',
        D + 'une1.json': 'lfst_r_lfu3rt?sex=T&age=Y15-74&isced11=TOTAL&unit=PC&lastTimePeriod=1&geoLevel=nuts1',
        D + 'une0.json': 'lfst_r_lfu3rt?sex=T&age=Y15-74&isced11=TOTAL&unit=PC&lastTimePeriod=1&geo=DE',
        D + 'life1.json': 'demo_r_mlifexp?sex=T&age=Y_LT1&unit=YR&lastTimePeriod=1&geoLevel=nuts1',
        D + 'life0.json': 'demo_r_mlifexp?sex=T&age=Y_LT1&unit=YR&lastTimePeriod=1&geo=DE',
        D2 + 'gdpts_0.json': 'nama_10r_3gdp?unit=MIO_EUR&unit=EUR_HAB&sinceTimePeriod=2000&geo=DE',
        D2 + 'gdpts_1.json': 'nama_10r_3gdp?unit=MIO_EUR&unit=EUR_HAB&sinceTimePeriod=2000&geoLevel=nuts1',
        D2 + 'gdpts_3.json': 'nama_10r_3gdp?unit=EUR_HAB&sinceTimePeriod=2010&geoLevel=nuts3',
        D2 + 'popts_0.json': 'demo_r_pjangrp3?sex=T&age=TOTAL&unit=NR&sinceTimePeriod=2014&geo=DE',
        D2 + 'pyr_0.json': 'demo_r_pjangrp3?sex=M&sex=F&unit=NR&lastTimePeriod=1&geo=DE',
    }
    for L in ('nuts1', 'nuts3'):
        files[D2 + f'popts_{L}.json'] = f'demo_r_pjangrp3?sex=T&age=TOTAL&unit=NR&sinceTimePeriod=2014&geoLevel={L}'
        files[D2 + f'pyr_{L}.json'] = f'demo_r_pjangrp3?sex=M&sex=F&unit=NR&lastTimePeriod=1&geoLevel={L}'
    for path, q in files.items():
        b = save(path, B + q)
        if b'"error"' in b[:300]: raise SystemExit('Eurostat-Fehler: ' + q)


def wahlen():
    # Endgültiges Ergebnis der Bundestagswahl 2025 nach Kreisen (Die Bundeswahlleiterin)
    save(D2 + 'btw2025kreis.csv', 'https://www.bundeswahlleiterin.de/dam/jcr/0d625aaf-1a64-4503-a141-1f54f5c35bae/btw2025kreis.csv')


def stat():
    destatis(); eurostat(); wahlen()
    run('fetchra.py'); run('fetchts.py'); run('fetchra2.py'); run('fetchgem.py')


# ---------------------------------------------------------------- Wikipedia / Wikidata
WP = 'https://de.wikipedia.org/w/api.php'
LAENDER = 'Baden-Württemberg|Bayern|Berlin|Brandenburg|Freie Hansestadt Bremen|Hamburg|Hessen|Mecklenburg-Vorpommern|Niedersachsen|Nordrhein-Westfalen|Rheinland-Pfalz|Saarland|Sachsen|Sachsen-Anhalt|Schleswig-Holstein|Thüringen|Deutschland'
# Gerenderte Seiten, aus denen Tabellen gelesen werden: Lemma -> Datei
HTML = {
    'Liste der Landkreise in Deutschland': D + 'h_Liste_der_Landkreise_in_Deutschland.html',
    'Liste der kreisfreien Städte in Deutschland': D + 'h_Liste_der_kreisfreien_Städte_in_Deutschland.html',
    'Land (Deutschland)': D + 'h_Land_Deutschland.html',
    'Deutschland': D + 'h_Deutschland.html',
    'Liste der Ministerpräsidenten der deutschen Länder': D + 'h_Liste_der_Ministerpräsidenten_der_deutschen_Länder.html',
    'Feiertag (Deutschland)': D2 + 'h_Feiertag_Deutschland.html',
    'Nationalparks in Deutschland': D2 + 'h_Nationalparks_in_Deutschland.html',
    'Liste der höchsten Berge der deutschen Länder': D2 + 'h_Liste_der_höchsten_Berge_der_deutschen_Länder.html',
    'Welterbe in Deutschland': D2 + 'h_welterbe.html',
}
EXTRA = ['Deutscher Bundestag', 'Bundesregierung Merz', 'Abgeordnetenhaus von Berlin', 'Hamburgische Bürgerschaft', 'Bundesrat (Deutschland)', 'Geschichte Deutschlands']
# Letzte Landtagswahl je Land (Landesschlüssel -> Wikipedia-Lemma). Nach jeder Wahl hier anpassen.
WAHLEN = {'01': 'Landtagswahl in Schleswig-Holstein 2022', '02': 'Bürgerschaftswahl in Hamburg 2025', '03': 'Landtagswahl in Niedersachsen 2022',
          '04': 'Bürgerschaftswahl in Bremen 2023', '05': 'Landtagswahl in Nordrhein-Westfalen 2022', '06': 'Landtagswahl in Hessen 2023',
          '07': 'Landtagswahl in Rheinland-Pfalz 2026', '08': 'Landtagswahl in Baden-Württemberg 2026', '09': 'Landtagswahl in Bayern 2023',
          '10': 'Landtagswahl im Saarland 2022', '11': 'Wahl zum Abgeordnetenhaus von Berlin 2026', '12': 'Landtagswahl in Brandenburg 2024',
          '13': 'Landtagswahl in Mecklenburg-Vorpommern 2026', '14': 'Landtagswahl in Sachsen 2024', '15': 'Landtagswahl in Sachsen-Anhalt 2026',
          '16': 'Landtagswahl in Thüringen 2024'}
BUND = ['Bundestagswahl 2025', 'Gesetzliche Feiertage in Deutschland', 'Liste der Nationalparks in Deutschland', 'Liste des UNESCO-Welterbes in Deutschland',
        'Liste der höchsten Berge der deutschen Länder']

WD_QUERY = '''SELECT ?item ?key ?itemLabel ?coa ?head ?headLabel ?party ?partyLabel ?headStart ?inception ?web ?article WHERE {
  ?item wdt:P440 ?key . FILTER(STRLEN(?key)=5)
  ?item wdt:P31/wdt:P279* wd:Q106658 .
  FILTER NOT EXISTS { ?item wdt:P576 ?dis }
  OPTIONAL { ?item wdt:P94 ?coa }
  OPTIONAL { ?item p:P6 ?hs . ?hs ps:P6 ?head . FILTER NOT EXISTS { ?hs pq:P582 ?e } OPTIONAL { ?hs pq:P580 ?headStart } OPTIONAL { ?head wdt:P102 ?party } }
  OPTIONAL { ?item wdt:P571 ?inception }
  OPTIONAL { ?item wdt:P856 ?web }
  OPTIONAL { ?article schema:about ?item ; schema:isPartOf <https://de.wikipedia.org/> }
  SERVICE wikibase:label { bd:serviceParam wikibase:language "de" }
}'''


def wiki():
    for title, path in HTML.items():
        q = urllib.parse.urlencode({'action': 'parse', 'format': 'json', 'prop': 'text', 'formatversion': 2, 'redirects': 1, 'page': title})
        d = json.loads(get(WP + '?' + q))
        if 'parse' not in d: raise SystemExit('Wikipedia: ' + title + ' ' + str(d)[:200])
        open(path, 'w').write(d['parse']['text']); print(' ', os.path.basename(path)); time.sleep(1)
    # Zuordnung Kreisschlüssel -> Wikipedia-Artikel aus den beiden Kreislisten
    exec(open(S + 'tables.py').read().split("if __name__")[0], globals())
    cl = lambda s: re.sub(r'\s+', ' ', s.replace('\xad', '')).strip()
    m = {}
    for r in tables(HTML['Liste der kreisfreien Städte in Deutschland'])[1][1:]:
        if len(r) < 6: continue
        m[cl(r[2]['t'])[:5]] = {'title': urllib.parse.unquote(r[1]['href'][6:]).replace('_', ' '), 'kfz': cl(r[5]['t']), 'sitz': None, 'typ': 'Kreisfreie Stadt', 'rb': cl(r[4]['t'])}
    for r in tables(HTML['Liste der Landkreise in Deutschland'])[0][1:]:
        m[cl(r[0]['t'])] = {'title': urllib.parse.unquote(r[1]['href'][6:]).replace('_', ' '), 'kfz': cl(r[3]['t']), 'sitz': cl(r[5]['t']), 'typ': 'Landkreis'}
    if len(m) < 395: raise SystemExit(f'Wikipedia-Kreislisten: nur {len(m)} Kreise erkannt – Tabellenaufbau geändert?')
    json.dump(m, open(D + 'wpmap.json', 'w'), ensure_ascii=False)
    run('fetchwp.py', D + 'wpmap.json', D + 'wp_pages.json', LAENDER)
    json.dump({str(i): {'title': t} for i, t in enumerate(EXTRA)}, open(D + 'wpextra.json', 'w'), ensure_ascii=False)
    run('fetchwp.py', D + 'wpextra.json', D + 'wp_extra.json', 'Bundespräsident (Deutschland)')
    json.dump(WAHLEN, open(D2 + 'wahlen.json', 'w'), ensure_ascii=False)
    json.dump({str(i): {'title': t} for i, t in enumerate(list(WAHLEN.values()) + BUND)}, open(D2 + 'wp2map.json', 'w'), ensure_ascii=False)
    run('fetchwp.py', D2 + 'wp2map.json', D2 + 'wp2.json', 'Liste der höchsten Erhebungen der deutschen Länder')
    b = get('https://query.wikidata.org/sparql', data=urllib.parse.urlencode({'query': WD_QUERY, 'format': 'json'}).encode())
    open(D + 'wd_kreise.json', 'wb').write(b); print('  wd_kreise.json', len(json.loads(b)['results']['bindings']), 'Zeilen')


# ---------------------------------------------------------------- Geometrie
def geo():
    for L in (1, 3):
        d = json.loads(get(f'https://gisco-services.ec.europa.eu/distribution/v2/nuts/geojson/NUTS_RG_03M_2024_4326_LEVL_{L}.geojson'))
        d['features'] = [{'type': 'Feature', 'properties': {'id': f['properties']['NUTS_ID']}, 'geometry': f['geometry']} for f in d['features'] if f['properties']['CNTR_CODE'] == 'DE']
        raw = G + f'raw{L}.json'; json.dump(d, open(raw, 'w'))
        subprocess.run(['npx', '-y', 'mapshaper@0.6', raw, '-simplify', '35%', 'keep-shapes', '-o', 'precision=0.0005', 'force', G + f'de{L}.json'], check=True)
        os.remove(raw)


if __name__ == '__main__':
    what = sys.argv[1] if len(sys.argv) > 1 else 'all'  # 'all' = stat + wiki; Geometrie nur auf Wunsch (liegt im Repo)
    if what in ('stat', 'all'): stat()
    if what in ('wiki', 'all'): wiki()
    if what == 'geo': geo()
