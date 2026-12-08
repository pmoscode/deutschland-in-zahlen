#!/usr/bin/env bash
# Daten komplett neu laden und bauen.  ./update.sh [stat|wiki|all]   (SKIP_FETCH=1 baut nur aus vorhandenen Rohdaten)
set -euo pipefail
cd "$(dirname "$0")"
ROOT="$(cd .. && pwd)"
PY="${PYTHON:-python3}"
[ -n "${SKIP_FETCH:-}" ] || "$PY" fetch.py "${1:-all}"
"$PY" build.py "$ROOT"
"$PY" dlimg.py images.json "$ROOT/wappen"   # lädt nur fehlende Wappen und Flaggen
"$PY" build2.py "$ROOT"
"$PY" split.py "$ROOT"
"$PY" build3.py "$ROOT"
"$PY" pages.py "$ROOT"     # Einstiegsseiten je Land/Kreis, sitemap.xml
echo "fertig"
