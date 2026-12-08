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
| `data/gem/*.json` | Gemeinden je Regierungsbezirk bzw. Land: Grenzen und Kennzahlen, werden beim Hineinzoomen geladen |
| `data/kd/*.json` | Detaildaten der Kreise je Land (Texte, Zeitreihen, Alterspyramiden, Wahlen) |
| `data/gemidx.json` | Suchindex aller Gemeinden |
| `wappen/` | Wappen und Flaggen (Wikimedia Commons) |
| `tools/` | Python-Skripte, mit denen die Daten abgerufen und aufbereitet wurden |

Jeder Push auf `main` veröffentlicht die Seite über GitHub Actions auf GitHub Pages.

## Daten aktualisieren

Die Skripte in `tools/` legen Rohdaten in `tools/dl*/` ab (nicht im Repo). Benötigt wird Python 3 mit `openpyxl`.

1. `build.py` – Grunddaten (Destatis, Eurostat, Wikipedia, Wikidata), Grenzen, Wappenliste
2. `fetchts.py`, `fetchra2.py` und `build2.py` – Regionalatlas inkl. Zeitreihen und weiterer Themen, Alterspyramiden, Wahlen, Geografie
3. `split.py` – lagert Texte, Zeitreihen und Wahldaten der Kreise nach `data/kd/` aus (werden beim Öffnen eines Kreises nachgeladen)
4. `fetchgem.py` und `build3.py` – Gemeindegrenzen und -kennzahlen

Stand der Daten: 08.12.2026. Personen und Mehrheiten können sich seitdem geändert haben.

## Quellen und Lizenzen

- Statistisches Bundesamt (Destatis), Gemeindeverzeichnis – Datenlizenz Deutschland 2.0
- Regionalatlas Deutschland der Statistischen Ämter des Bundes und der Länder; Gemeindegrenzen © GeoBasis-DE / BKG – dl-de/by-2-0
- Eurostat (Regionalstatistik, GISCO NUTS 2024, © EuroGeographics)
- Wikipedia (CC BY-SA 4.0) und Wikidata (CC0)
- Wappen und Flaggen: Wikimedia Commons; Hoheitszeichen sind amtliche Werke bzw. unterliegen den jeweiligen Lizenzangaben auf Commons
