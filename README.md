# Deutschland in Zahlen

Interaktiver Atlas Deutschlands: 16 Länder, 400 Kreise und kreisfreie Städte, 10.752 Gemeinden.
Karte zum Hineinzoomen (Bund → Land → Kreis → Gemeinde) mit Kennzahlen zu Bevölkerung, Altersaufbau,
Wirtschaft, Arbeitsmarkt, Wahlen, Geschichte und Geografie sowie Wappen, Tooltips und Vergleichen.

**Live:** https://pmoscode.github.io/deutschland-in-zahlen/

Die Seite ist reines HTML/JavaScript ohne Build-Schritt. Lokal starten:

```sh
python3 -m http.server 8000
# dann http://localhost:8000 öffnen
```

## Aufbau

| Pfad | Inhalt |
|---|---|
| `index.html` | die komplette Anwendung |
| `data/data.js` | Kennzahlen für Deutschland, Länder und Kreise |
| `data/geo.js` | Grenzen der Länder und Kreise (Eurostat GISCO, NUTS 2024) |
| `data/gem/<Kreis>.json` | Gemeinden eines Kreises: Grenzen (delta-kodiert) und Kennzahlen, werden beim Hineinzoomen geladen |
| `data/kd/*.json` | Detaildaten der Kreise je Land (Texte, Zeitreihen, Alterspyramiden, Wahlen) |
| `r/*.html` | Einstiegsseiten je Land und Kreis für Link-Vorschauen und Suchmaschinen; leiten zur Karte weiter |
| `data/gemidx.json` | Suchindex aller Gemeinden |
| `wappen/` | Wappen und Flaggen (Wikimedia Commons) |
| `tools/` | Skripte zum Abrufen und Aufbereiten der Daten, Smoke-Test |

Jeder Push auf `main` wird zuerst per Smoke-Test im Browser geprüft und dann über GitHub Actions auf GitHub Pages veröffentlicht.

## Daten aktualisieren

**Automatisch:** Der Workflow *Daten aktualisieren* lädt am 3. jedes Monats alle Quellen neu, baut die Daten, testet die Seite und schiebt das Ergebnis in den Branch `daten-update` mit einem Pull Request. Nach Prüfung des Diffs mergen, dann geht die Seite live. Manuell startbar unter *Actions → Daten aktualisieren → Run workflow*.

**Lokal:**

```sh
cd tools
python3 -m venv venv && venv/bin/pip install -r requirements.txt
PYTHON=venv/bin/python ./update.sh          # alles laden und bauen
PYTHON=venv/bin/python ./update.sh stat     # nur Statistik neu laden (schneller), dann bauen
SKIP_FETCH=1 PYTHON=venv/bin/python ./update.sh   # nur bauen

npm install && npx playwright install chromium && node smoke.mjs   # Smoke-Test
```

Was die Schritte tun:

| Skript | Aufgabe |
|---|---|
| `fetch.py` | lädt alle Rohdaten nach `tools/dl*/` (nicht im Repo); Jahrgänge werden automatisch bestimmt |
| `fetchra.py`, `fetchts.py`, `fetchra2.py`, `fetchgem.py` | Regionalatlas: Kennzahlen, Zeitreihen (auch Dichte je Gemeinde seit 2011), weitere Themen, Gemeinden (von `fetch.py` aufgerufen) |
| `build.py` | Grunddaten (Destatis, Eurostat, Wikipedia, Wikidata), Grenzen, Wappenliste |
| `dlimg.py` | lädt fehlende Wappen und Flaggen |
| `build2.py` | Regionalatlas, Zeitreihen, Alterspyramiden, Wahlen, Geografie |
| `split.py` | lagert Kreisdetails nach `data/kd/` aus |
| `build3.py` | Gemeindegrenzen und -kennzahlen |
| `changed.py` | vergleicht die gebauten Daten inhaltlich mit dem letzten Commit (ohne Abrufdatum) |
| `pages.py` | Einstiegsseiten `r/l-…html` und `r/k-…html` mit eigener Link-Vorschau, `sitemap.xml`, `robots.txt` |
| `og.mjs` | erzeugt das Vorschaubild `og.png` (bei Bedarf von Hand) |
| `smoke.mjs` | klickt alle Länder, Stichproben-Kreise und -Gemeinden, alle Reiter und Kennzahlen durch |

**Von Hand zu pflegen** (in `tools/fetch.py`): nach einer Landtagswahl das Lemma in `WAHLEN`, nach einem Regierungswechsel im Bund `EXTRA`. Die Kartengrenzen (`tools/geo/`, NUTS 2024) liegen im Repo; neu erzeugen mit `python3 fetch.py geo` (braucht Node).

## Quellen und Lizenzen

- Statistisches Bundesamt (Destatis), Gemeindeverzeichnis – Datenlizenz Deutschland 2.0
- Regionalatlas Deutschland der Statistischen Ämter des Bundes und der Länder; Gemeindegrenzen © GeoBasis-DE / BKG – dl-de/by-2-0
- Eurostat (Regionalstatistik, GISCO NUTS 2024, © EuroGeographics)
- Die Bundeswahlleiterin, Ergebnisse der Bundestagswahl 2025 nach Kreisen
- Wikipedia (CC BY-SA 4.0) und Wikidata (CC0)
- Wappen und Flaggen: Wikimedia Commons; Hoheitszeichen sind amtliche Werke bzw. unterliegen den jeweiligen Lizenzangaben auf Commons
