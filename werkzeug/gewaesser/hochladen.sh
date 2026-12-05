#!/bin/zsh
# Gewässer-Seiten (Ordner /gewaesser/, gebaut von werkzeug/gewaesser/seiten.py) auf den IONOS-Webspace hochladen.
# Der Ordner ist nicht in Git (er wird bei jedem Bauen neu erzeugt) – deshalb nimmt werkzeug/hochladen.sh ihn nicht mit.
# Passwort wie dort aus dem macOS-Schlüsselbund (Eintrag „CarpD IONOS SFTP“, Konto su1205975): Es steht in keiner Datei
# und geht nur als Umgebungsvariable an expect (nicht in der Befehlszeile, also auch nicht in der Prozessliste).
# Reihenfolge: erst alle Ordner (von oben nach unten), dann CSS/JS, dann die Seiten, die Sitemap ganz zuletzt
# (damit Google keine Adressen aus der Sitemap holt, die noch nicht oben sind).
# Achtung: Seiten, die es hier nicht mehr gibt, bleiben auf dem Server liegen – bisher kommen nur Seiten dazu.
# Aufruf: werkzeug/gewaesser/hochladen.sh welle 2            → Welle 2 (= alle Seen der Wellen 1 und 2) neu bauen,
#                                                               prüfen (pruefen.py) und hochladen
#         werkzeug/gewaesser/hochladen.sh welle 2 --trocken  → bauen und prüfen, nur zeigen, was hochgeladen würde
#         werkzeug/gewaesser/hochladen.sh                    → den schon gebauten Ordner hochladen (ohne Bauen)
#         werkzeug/gewaesser/hochladen.sh --trocken          → nur zeigen, was hochgeladen würde (keine Verbindung)
# Wann welche Welle: Welle 2 frühestens 4 Wochen nach Welle 1, nur bei grüner Google-Ampel (Search Console:
# die meisten Seiten gecrawlt, mehr als die Hälfte indexiert); Welle 3 genauso nach Welle 2.
set -e
cd "$(dirname "$0")/../.."
if [ "$1" = "welle" ]; then
  case "$2" in 1|2|3) ;; *) echo "Bitte Welle 1, 2 oder 3 angeben, z. B.: werkzeug/gewaesser/hochladen.sh welle 1"; exit 1;; esac
  python3 -I werkzeug/gewaesser/seiten.py welle "$2"
  python3 -I werkzeug/gewaesser/pruefen.py || { echo "Nichts hochgeladen."; exit 1; }
  shift 2
fi
[ -f gewaesser/sitemap.xml ] || { echo "Erst bauen: python3 -I werkzeug/gewaesser/seiten.py welle 1"; exit 1; }
HOST=access-5021898027.webspace-host.com
BENUTZER=su1205975
# Eltern-Ordner stehen beim Sortieren immer vor ihren Unterordnern („gewaesser“ < „gewaesser/kreis“ < „gewaesser/kreis/x“)
ORDNER=(${(f)"$(find gewaesser -type d | LC_ALL=C sort)"})
# Technik oben im Ordner: CSS, JS und suche.json (Liste für die Seen-Suche auf /gewaesser/ und der Startseite)
TECHNIK=(${(f)"$(find gewaesser -maxdepth 1 -type f \( -name '*.css' -o -name '*.js' -o -name '*.json' \) | LC_ALL=C sort)"})
SEITEN=(${(f)"$(find gewaesser -type f -name '*.html' | LC_ALL=C sort)"})
BATCH=$(mktemp)
{ echo "cd public"
  for d in $ORDNER; do echo "-mkdir $d"; done
  for f in $TECHNIK $SEITEN gewaesser/sitemap.xml; do echo "put \"$PWD/$f\" \"$f\""; done; } > $BATCH
if [ "$1" = "--trocken" ]; then
  echo "Würde hochladen: ${#ORDNER} Ordner, ${#TECHNIK} CSS/JS/JSON, ${#SEITEN} Seiten, 1 Sitemap ($(du -sh gewaesser | cut -f1))"
  head -4 $BATCH; echo "…"; tail -2 $BATCH; rm -f $BATCH; exit 0
fi
PW=$(security find-generic-password -a $BENUTZER -s "CarpD IONOS SFTP" -w)
echo "Lade ${#SEITEN} Seiten hoch – das dauert einige Minuten …"
PW=$PW BATCH=$BATCH ZIEL=$BENUTZER@$HOST expect -c '
  set timeout 1800; log_user 0
  spawn sftp -oBatchMode=no -oStrictHostKeyChecking=accept-new -oPubkeyAuthentication=no -b $env(BATCH) $env(ZIEL)
  expect -re {(?i)password:} { send -- "$env(PW)\r" }
  expect eof; catch wait r; exit [lindex $r 3]'
rm -f $BATCH
echo "Hochgeladen: ${#SEITEN} Seiten + Sitemap → https://carpd.de/gewaesser/"
