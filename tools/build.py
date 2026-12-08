import json, re, sys, os, html
S = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, S)
from wtclean import clean, infobox, section
from es import es
import openpyxl
D = S + '/dl/'
OUT = sys.argv[1]
exec(open(S + '/tables.py').read().split("if __name__")[0])
cl = lambda s: re.sub(r'\s+', ' ', (s or '').replace('\xad', '')).strip()

pages = json.load(open(D + 'wp_pages.json'))
extra = json.load(open(D + 'wp_extra.json'))
wpmap = json.load(open(D + 'wpmap.json'))

NUTS1 = {'08': 'DE1', '09': 'DE2', '11': 'DE3', '12': 'DE4', '04': 'DE5', '02': 'DE6', '06': 'DE7', '13': 'DE8',
         '03': 'DE9', '05': 'DEA', '07': 'DEB', '10': 'DEC', '14': 'DED', '15': 'DEE', '01': 'DEF', '16': 'DEG'}
WPTITLE = {'04': 'Freie Hansestadt Bremen'}
ABBR = {'01': 'SH', '02': 'HH', '03': 'NI', '04': 'HB', '05': 'NW', '06': 'HE', '07': 'RP', '08': 'BW', '09': 'BY',
        '10': 'SL', '11': 'BE', '12': 'BB', '13': 'MV', '14': 'SN', '15': 'ST', '16': 'TH'}

# Wappen, die in der Infobox fehlen (Dateiname aus Wikidata P94)
COA_FIX = {'09761': 'DEU Augsburg COA 1811.svg', '16052': 'Wappen Gera.svg', '08222': 'Wappen Mannheim.svg'}

def trim(t, n):
    t = re.sub(r'\s*\(\s*[;,]?\s*\)', '', t or '')
    t = re.sub(r'\s+', ' ', t).strip()
    if len(t) <= n: return t
    cut = t[:n]
    k = cut.rfind('. ')
    return cut[:k + 1] if k > n * 0.4 else cut.rsplit(' ', 1)[0] + ' …'

def num(s):
    if s is None: return None
    s = str(s).replace('.', '').replace(',', '.')
    m = re.search(r'-?\d+(?:\.\d+)?', s)
    return float(m.group()) if m else None

def seats(raw):
    """parse Farblegende entries grouped into Regierung/Opposition."""
    res = []; grp = None
    for line in raw.split('\n'):
        h = re.search(r"'''\s*\[\[[^\]|]*\|([^\]]*)\]\]\s*\((\d+)\)\s*'''", line) or re.search(r"'''\s*([^'\[]+?)\s*\((\d+)\)\s*'''", line)
        if h:
            grp = 'gov' if 'Regierung' in h.group(1) else 'opp'
        if line.lstrip().startswith(':'): continue
        for m in re.finditer(r'\{\{Farblegende\|#\{\{Wahldiagramm/Partei\|([^|}]+)\|[^}]*\}\}\|(.+?)\s+(\d+)\s*\}\}', line):
            res.append({'k': m.group(1).strip(), 'n': clean(m.group(2)), 'v': int(m.group(3)), 'g': grp})
    return res

# ---------- Eurostat ----------
_, gdp3 = es(D + 'gdp3.json', fix='unit'); y_gdp, gdp1 = es(D + 'gdp1.json', fix='unit'); _, gdp0 = es(D + 'gdp0.json', fix='unit')
y_age, age3 = es(D + 'age3.json'); _, age1 = es(D + 'age01.json'); _, age0 = es(D + 'age0.json')
y_une, une1 = es(D + 'une1.json'); _, une0 = es(D + 'une0.json')
y_life, life1 = es(D + 'life1.json'); _, life0 = es(D + 'life0.json')

# ---------- Destatis ----------
wb = openpyxl.load_workbook(D + 'laender.xlsx', data_only=True); ws = wb.worksheets[1]
rows = list(ws.iter_rows(values_only=True))
dl = {}
for i, r in enumerate(rows):
    if r[0] and re.match(r'^\d\d ', str(r[0])):
        k = str(r[0])[:2]; c = rows[i + 1]
        dl[k] = dict(name=str(r[0])[3:].strip(), area=r[1], pop=r[2], m=r[3], f=r[4], dens=r[5],
                     cap=re.sub(r',.*', '', c[0]), capPop=c[2], capArea=c[1])
wb = openpyxl.load_workbook(D + 'kreise.xlsx', data_only=True); ws = wb.worksheets[1]
dk = {str(r[0]): r for r in ws.iter_rows(values_only=True) if r[0] and len(str(r[0])) == 5 and r[3]}

# ---------- Wikipedia tables: Länder ----------
T = tables(D + 'h_Land_Deutschland.html')
land_t0 = {cl(r[1]['t']): [cl(c['t']) for c in r] for r in T[0][1:] if len(r) > 10}
land_t1 = {cl(r[1]['t']): [cl(c['t']) for c in r] for r in T[1][1:] if len(r) > 5}
mp = {}
for r in tables(D + 'h_Liste_der_Ministerpräsidenten_der_deutschen_Länder.html')[0][1:]:
    c = [cl(x['t']) for x in r]
    name = c[0].split(' ')[0] if c[0].count(' ') else c[0]
    nm = c[0][:len(c[0]) // 2].strip()
    mp[nm] = c

def tablebox(wt):
    d = {}
    for m in re.finditer(r'\n\|\s*((?:\[\[[^\]]*\]\]|[^|\n])+?):\s*\|\|\s*([^\n]*)', wt):
        d[clean(m.group(1))] = m.group(2)
    return d

def files(wt):
    return re.findall(r'\[\[(?:Datei|File|Bild):([^|\]]+)', wt)

laender = {}
images = {}  # out filename -> wiki file name
for k in sorted(dl):
    L = dl[k]; nm = L['name']; title = WPTITLE.get(k, nm)
    wt = pages[title]['wt']
    ib = infobox(wt, 'Infobox Bundesland')
    tb = {} if ib else tablebox(wt)
    t0 = land_t0.get(nm) or land_t0.get('Bremen' if k == '04' else nm) or []
    t1 = land_t1.get(ABBR[k]) or []
    m = mp.get(nm) or mp.get('Bremen' if k == '04' else nm) or []
    n1 = NUTS1[k]
    nw = ''; gov = ''
    if ib:
        wap = clean(ib.get('BILD-WAPPEN', '')); flag = clean(ib.get('BILD-FLAGGE', ''))
        st = seats(ib.get('SITZLANDTAG', ''))
        gr = clean(ib.get('GRÜNDUNG', '')); hymn = clean(ib.get('LANDESHYMNE', ''))
        debt = clean(ib.get('SCHULDEN', '')); lw = clean(ib.get('LWAHL', '')); www = clean(ib.get('WWW', ''))
        prs = clean(ib.get('LANDTAGSPRÄSIDENTIN') or ib.get('LANDTAGSPRÄSIDENT') or '')
        motto = clean(ib.get('WAHLSPRUCH', '')); lang = clean(ib.get('SPRACHE', ''))
    else:
        fl = files(wt[:6000])
        flag = next((f for f in fl if 'Flag' in f), ''); wap = next((f for f in fl if 'Flag' not in f), '')
        parl = {'11': 'Abgeordnetenhaus von Berlin', '02': 'Hamburgische Bürgerschaft'}[k]
        st = seats(infobox(extra[parl]['wt'], 'Infobox Parlament') .get('Sitzverteilung', '') or extra[parl]['wt'])
        pib = infobox(extra[parl]['wt'], 'Infobox Parlament')
        g = lambda key: clean(next((v for kk, v in tb.items() if kk.startswith(key)), ''))
        gr = ''; hymn = g('Landeshymne'); debt = g('Schulden'); lw = g('Letzte'); www = g('Website')
        nw = clean(pib.get('Nächste Wahl', '')) or g('Nächste')
        lw = lw or clean(pib.get('Letzte Wahl', ''))
        gov = g('Regierende')
        prs = g('Präsident') or g('Erste Präsident'); motto = ''; lang = g('Sprache')
    landtag = t1[2] if len(t1) > 2 else ''
    if m and m[1].startswith('Präsident des Senats'):
        m = list(m); m[1] = m[1].replace('Präsident des Senats und ', '')
    rec = dict(
        id=k, abbr=ABBR[k], nuts=n1, name=nm, wp=pages[title]['final'],
        area=L['area'], pop=L['pop'], m=L['m'], f=L['f'], dens=L['dens'],
        cap=L['cap'], capPop=L['capPop'],
        bigCity=(t0[4] if len(t0) > 4 and t0[4] not in ('—', '–', '-') else L['cap']), verfassung=t0[5] if len(t0) > 5 else '', beitritt=t0[6] if len(t0) > 6 else '',
        auslaender=num(t0[12]) if len(t0) > 12 else None,
        langs=lang or (t0[13] if len(t0) > 13 else ''),
        head=re.sub(r'^(Erste[rn]? Bürgermeister(in)?|Regierende[rn]? Bürgermeister(in)?|Bürgermeister(in)?|Ministerpräsident(in)?)\s+', '', m[1]) if m else '',
        headTitle=re.match(r'^(Erste[rn]? Bürgermeister(in)?|Regierende[rn]? Bürgermeister(in)?|Präsident des Senats|Bürgermeister(in)?|Ministerpräsident(in)?)', m[1]).group(0) if m and re.match(r'^(Erste|Regierende|Bürgermeister|Ministerpräsident)', m[1]) else 'Regierungschef',
        headBorn=m[3] if m else '', party=m[4] if m else '', since=m[6] if m else '', nextElection=(nw if not ib and nw else (m[8] if m else '')),
        cabinet=(m[9] if m else '') + (' (geschäftsführend)' if 'geschäftsführend' in gov else ''), coalition=(m[10] if m else '').strip('()'),
        landtag=landtag, bundesrat=int(t1[6]) if len(t1) > 6 and t1[6].isdigit() else None,
        seats=st, lastElection=lw, parlPres=prs,
        founded=trim(gr, 260), hymn=hymn, motto=motto, debt=debt, web=www,
        gdp=gdp1.get((n1, 'MIO_EUR')), gdpHab=gdp1.get((n1, 'EUR_HAB')), medAge=age1.get(n1),
        unemp=une1.get(n1), life=life1.get(n1),
        intro=trim(pages[title]['intro'].split('\n')[0] + ' ' + (pages[title]['intro'].split('\n')[1] if '\n' in pages[title]['intro'] else ''), 900),
        hist=trim(section(wt, 'Geschichte', 3, 1100), 1100),
        coa='L' + k if wap else None, flag='F' + k if flag else None,
    )
    if wap: images['L' + k] = wap
    if flag: images['F' + k] = flag
    laender[k] = rec

# ---------- Kreise ----------
wd = {}
for b in json.load(open(D + 'wd_kreise.json'))['results']['bindings']:
    key = b['key']['value']
    if 'inception' in b and key not in wd: wd[key] = b['inception']['value'][:10]

kreise = {}
for key, r in dk.items():
    w = wpmap[key]; title = w['title']; p = pages[title]; wt = p['wt']
    ib = infobox(wt, 'Infobox Landkreis') or infobox(wt, 'Infobox Kommunalverband'); city = False
    if ib.get('Organwalter'): ib['Landrat'] = ib['Organwalter']; ib['Landrattitel'] = ib.get('Organwaltertitel', '')
    if not ib:
        ib = infobox(wt, 'Infobox Gemeinde in Deutschland'); city = True
    land = key[:2]
    if key in ('11000', '02000'):
        L = laender[land]
        leader = L['head']; ltitle = L['headTitle']; lparty = L['party']; wap = None; web = L['web']
    else:
        leader = clean(ib.get('Bürgermeister') or ib.get('Landrat') or ib.get('Landrätin') or '')
        ltitle = clean(ib.get('Bürgermeistertitel') or ib.get('Landrattitel') or ('Landrätin' if ib.get('Landrätin') else ('Oberbürgermeister' if city else 'Landrat')))
        lparty = clean(ib.get('Partei', '')); wap = clean(ib.get('Wappen', '')); web = clean(ib.get('Website', ''))
    typ = r[1]
    intro = p['intro'].split('\n')
    rec = dict(
        id=key, nuts=r[3], land=land, name=r[2], short=re.sub(r',\s*(Stadt|Landeshauptstadt|Hansestadt|Universitätsstadt|Wissenschaftsstadt|Klingenstadt|documenta-Stadt|Freie und Hansestadt|kreisfreie Stadt|Stadt der FernUniversität|Kreisfreie Stadt|Große Kreisstadt).*$', '', r[2]),
        typ='Kreisfreie Stadt' if 'Stadt' in typ and 'kreis' not in typ.lower().replace('kreisfreie', '') else ('Stadtkreis' if typ == 'Stadtkreis' else typ),
        typRaw=typ,
        area=r[4], pop=r[5], m=r[6], f=r[7], dens=r[8],
        kfz=w['kfz'], seat=w['sitz'] or clean(ib.get('Verwaltungssitz', '')) or None,
        rb=(lambda v: v if re.search('[A-Za-zÄÖÜäöü]', v or '') else None)(clean(ib.get('Regierungsbezirk', '')) or w.get('rb')),
        gem=num(clean(ib.get('Gliederung', ''))) if not city else None,
        gliederung=clean(ib.get('Gliederung', '')) if city else None,
        hoehe=clean(ib.get('Höhe', '')) or None, plz=clean(ib.get('PLZ', '')) or None, vorwahl=clean(ib.get('Vorwahl', '')) or None,
        leader=leader, leaderTitle=ltitle, leaderParty=lparty,
        founded=clean(ib.get('Gegründet', '')) or wd.get(key) or None,
        web=web or None, wp=p['final'],
        gdp=gdp3.get((r[3], 'MIO_EUR')), gdpHab=gdp3.get((r[3], 'EUR_HAB')), medAge=age3.get(r[3]),
        intro=trim(' '.join(intro[:2]), 700), hist=trim(section(wt, 'Geschichte', 2, 800), 800),
        coa=('K' + key) if (wap := wap or COA_FIX.get(key)) else (laender[land]['coa'] if key in ('11000', '02000') else None),
    )
    rec['leader'] = re.sub(r'^[^()]*\([^()]*\)(?=[A-ZÄÖÜ])', '', rec['leader'] or '')
    mm = re.match(r'^(.*?)\s*\(([^()]+)\)\s*$', rec['leader'] or '')
    if mm and (not rec['leaderParty'] or rec['leaderParty'] in ('–',)):
        rec['leader'], rec['leaderParty'] = mm.group(1), mm.group(2)
    elif mm:
        rec['leader'] = mm.group(1)
    PN = {'Bündnis 90/Die Grünen': 'Grüne', 'DIE LINKE': 'Die Linke', 'FW': 'Freie Wähler', '': '–'}
    rec['leaderParty'] = PN.get(rec['leaderParty'], rec['leaderParty'])
    if '#statements' in (ib.get('Bürgermeister') or '') or (key == '03101' and not rec['leader']):
        rec['leader'] = {'03101': 'Thorsten Kornblum'}.get(key, '')
    if key == '06435':
        rec['note'] = 'Hanau ist seit 1. Januar 2026 kreisfrei; die amtlichen Zahlen (Stand 31.12.2024) und die Karte enthalten Hanau noch im Main-Kinzig-Kreis.'
    if wap: images['K' + key] = wap
    kreise[key] = rec

# ---------- Deutschland ----------
T = tables(D + 'h_Deutschland.html')
info = {}
for row in T[1]:
    if len(row) == 2: info[cl(row[0]['t'])] = cl(row[1]['t'])
dwt = pages['Deutschland']['wt']
dfiles = files(dwt[:8000])
de_flag = next((f for f in dfiles if 'Flag' in f), 'Flag of Germany.svg')
de_coa = next((f for f in dfiles if 'Wappen' in f or 'oat of arms' in f or 'Bundesadler' in f), None)
images['DEF'] = de_flag
if de_coa: images['DEW'] = de_coa
bt = infobox(extra['Deutscher Bundestag']['wt'], 'Infobox Parlament')
bt_seats = seats(bt.get('Sitzverteilung', '') if bt else extra['Deutscher Bundestag']['wt'])
if not bt_seats:
    raw = extra['Deutscher Bundestag']['wt']; i = raw.find('|Sitzverteilung       =')
    bt_seats = seats(raw[i:i + 3000])

cabinet = [
    ['Bundeskanzler', 'Friedrich Merz', 'CDU'],
    ['Vizekanzler, Finanzen', 'Lars Klingbeil', 'SPD'],
    ['Inneres', 'Alexander Dobrindt', 'CSU'],
    ['Auswärtiges', 'Johann Wadephul', 'CDU'],
    ['Verteidigung', 'Boris Pistorius', 'SPD'],
    ['Wirtschaft und Energie', 'Katherina Reiche', 'CDU'],
    ['Forschung, Technologie und Raumfahrt', 'Dorothee Bär', 'CSU'],
    ['Justiz und Verbraucherschutz', 'Stefanie Hubig', 'SPD'],
    ['Bildung, Familie, Senioren, Frauen und Jugend', 'Karin Prien', 'CDU'],
    ['Arbeit und Soziales', 'Alexander Schweitzer', 'SPD'],
    ['Digitales und Staatsmodernisierung', 'Karsten Wildberger', 'CDU'],
    ['Verkehr', 'Steffen Bilger', 'CDU'],
    ['Umwelt, Klimaschutz, Naturschutz und nukleare Sicherheit', 'Carsten Schneider', 'SPD'],
    ['Gesundheit', 'Carsten Linnemann', 'CDU'],
    ['Landwirtschaft, Ernährung und Heimat', 'Alois Rainer', 'CSU'],
    ['Wirtschaftliche Zusammenarbeit und Entwicklung', 'Reem Alabali Radovan', 'SPD'],
    ['Wohnen, Stadtentwicklung und Bauwesen', 'Verena Hubertz', 'SPD'],
    ['Chefin des Bundeskanzleramts', 'Nina Warken', 'CDU'],
]
timeline = [
    ['um 800', 'Karl der Große', 'Weite Teile des heutigen Deutschlands werden erstmals in einem Herrschaftsgebiet zusammengefasst.'],
    ['9. Jh.', 'Ostfrankenreich', 'Aus den Teilungen des Fränkischen Reichs entsteht das Ostfrankenreich, Keimzelle des Heiligen Römischen Reichs.'],
    ['962', 'Heiliges Römisches Reich', 'Die Ottonen erlangen die Kaiserwürde; das Reich besteht bis 1806.'],
    ['1517', 'Reformation', 'Martin Luthers Thesenanschlag leitet die Reformation ein.'],
    ['1648', 'Westfälischer Friede', 'Ende des Dreißigjährigen Krieges.'],
    ['1806', 'Ende des Alten Reichs', 'Das Heilige Römische Reich Deutscher Nation geht in den Koalitionskriegen unter.'],
    ['1815', 'Deutscher Bund', 'Der Wiener Kongress fasst die Territorialstaaten in einem Staatenbund zusammen.'],
    ['1848', 'Märzrevolution', 'Ein erster Einigungsversuch unter demokratischen Vorzeichen scheitert.'],
    ['1866', 'Norddeutscher Bund', 'Gründung unter Führung Preußens nach dem Deutschen Krieg.'],
    ['18.1.1871', 'Deutsches Kaiserreich', 'Reichsgründung in Versailles; Otto von Bismarck wird erster Reichskanzler.'],
    ['1918/19', 'Weimarer Republik', 'Novemberrevolution, Ende der Monarchie; Weimarer Verfassung tritt am 14. August 1919 in Kraft.'],
    ['1933', 'NS-Diktatur', 'Verfolgung und Ermordung von sechs Millionen Juden sowie weiterer Minderheiten.'],
    ['1939–1945', 'Zweiter Weltkrieg', 'Endet 1945 mit der Niederlage; Besatzung und Aufteilung in vier Zonen.'],
    ['23.5.1949', 'Grundgesetz', 'Gründung der Bundesrepublik Deutschland; am 7. Oktober 1949 folgt die DDR.'],
    ['1957', 'Römische Verträge', 'Die Bundesrepublik ist Gründungsmitglied der europäischen Integration.'],
    ['13.8.1961', 'Mauerbau', 'Die innerdeutsche Grenze wird abgeriegelt.'],
    ['9.11.1989', 'Mauerfall', 'Nach der friedlichen Revolution öffnet die DDR die Grenzübergänge.'],
    ['3.10.1990', 'Wiedervereinigung', 'Beitritt der fünf ostdeutschen Länder; seitdem 16 Bundesländer.'],
    ['1991', 'Hauptstadt Berlin', 'Berlin wird Parlaments- und Regierungssitz.'],
    ['2002', 'Euro', 'Der Euro löst als Zahlungsmittel die Deutsche Mark ab.'],
    ['6.5.2025', 'Kabinett Merz', 'Friedrich Merz wird im zweiten Wahlgang zum Bundeskanzler gewählt.'],
]
de = dict(
    info=info, pop=sum(L['pop'] for L in dl.values()), area=round(sum(L['area'] for L in dl.values()), 2),
    gdp=gdp0.get(('DE', 'MIO_EUR')), gdpHab=gdp0.get(('DE', 'EUR_HAB')), medAge=age0.get('DE'), unemp=une0.get('DE'), life=life0.get('DE'),
    years=dict(gdpK='2023', gdp=y_gdp, age=y_age, une=y_une, life=y_life),
    intro=trim(pages['Deutschland']['intro'].split('\n')[0] + ' ' + pages['Deutschland']['intro'].split('\n')[1], 900),
    bundestag=bt_seats, cabinet=cabinet, timeline=timeline,
    borders=[['Dänemark', 68], ['Polen', 469], ['Tschechien', 817], ['Österreich', 817], ['Schweiz', 333], ['Frankreich', 455], ['Luxemburg', 136], ['Belgien', 204], ['Niederlande', 576]],
    borderTotal=3876,
    geo=[['Höchster Berg', 'Zugspitze, 2962 m'], ['Höchster Mittelgebirgsgipfel', 'Feldberg (Schwarzwald), 1493 m'],
         ['Rhein in/an Deutschland', '865 km'], ['Größter See mit dt. Anteil', 'Bodensee'], ['Größter See ganz in Deutschland', 'Müritz'],
         ['Nördlichster Punkt', 'Ellenbogen, List auf Sylt'], ['Südlichster Punkt', 'Haldenwanger Eck bei Oberstdorf'],
         ['Westlichster Punkt', 'Isenbruch (Selfkant)'], ['Östlichster Punkt', 'Neißebogen bei Deschka'],
         ['Nord–Süd-Ausdehnung', 'ca. 874 km Luftlinie'], ['Breitengrade', '47°16′ bis 55°03′ N'], ['Waldanteil', 'rund 30 % der Landfläche']],
    coa="DEW", flag="DEF",
)
data = dict(de=de, laender=laender, kreise=kreise, stand=dict(destatis=json.load(open(S + '/dl2/meta.json'))['stichtag'] + ' (Bevölkerung auf Grundlage Zensus 2022)', abruf=__import__('datetime').date.today().strftime('%d.%m.%Y')))
os.makedirs(OUT + '/data', exist_ok=True)
open(OUT + '/data/data.js', 'w').write('window.DATA=' + json.dumps(data, ensure_ascii=False, separators=(',', ':')) + ';')
g1 = open(S + '/geo/de1.json').read(); g3 = open(S + '/geo/de3.json').read()
open(OUT + '/data/geo.js', 'w').write('window.GEO={l:' + g1 + ',k:' + g3 + '};')
json.dump(images, open(S + '/images.json', 'w'), ensure_ascii=False, indent=0)
print('laender', len(laender), 'kreise', len(kreise), 'images', len(images))
