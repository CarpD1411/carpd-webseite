#!/bin/zsh
# Gewässer-Seiten (Ordner /gewaesser/, gebaut von werkzeug/gewaesser/seiten.py) auf den IONOS-Webspace hochladen.
# Der Ordner ist nicht in Git (er wird bei jedem Bauen neu erzeugt) – deshalb nimmt werkzeug/hochladen.sh ihn nicht mit.
# Passwort wie dort aus dem macOS-Schlüsselbund (Eintrag „CarpD IONOS SFTP“, Konto su1205975): Es steht in keiner Datei
# und geht nur als Umgebungsvariable an expect (nicht in der Befehlszeile, also auch nicht in der Prozessliste).
# Reihenfolge: erst alle Ordner (von oben nach unten), dann CSS/JS, dann die Seiten, die Sitemap ganz zuletzt
# (damit Google keine Adressen aus der Sitemap holt, die noch nicht oben sind).
# Achtung: Seiten, die es hier nicht mehr gibt, bleiben auf dem Server liegen – bisher kommen nur Seiten dazu.
# Aufruf: werkzeug/gewaesser/hochladen.sh            → alles hochladen
#         werkzeug/gewaesser/hochladen.sh --trocken  → nur zeigen, was hochgeladen würde (keine Verbindung)
set -e
cd "$(dirname "$0")/../.."
[ -f gewaesser/sitemap.xml ] || { echo "Erst bauen: python3 -I werkzeug/gewaesser/seiten.py welle 1"; exit 1; }
HOST=access-5021898027.webspace-host.com
BENUTZER=su1205975
# Eltern-Ordner stehen beim Sortieren immer vor ihren Unterordnern („gewaesser“ < „gewaesser/kreis“ < „gewaesser/kreis/x“)
ORDNER=(${(f)"$(find gewaesser -type d | LC_ALL=C sort)"})
TECHNIK=(${(f)"$(find gewaesser -maxdepth 1 -type f \( -name '*.css' -o -name '*.js' \) | LC_ALL=C sort)"})
SEITEN=(${(f)"$(find gewaesser -type f -name '*.html' | LC_ALL=C sort)"})
BATCH=$(mktemp)
{ echo "cd public"
  for d in $ORDNER; do echo "-mkdir $d"; done
  for f in $TECHNIK $SEITEN gewaesser/sitemap.xml; do echo "put \"$PWD/$f\" \"$f\""; done; } > $BATCH
if [ "$1" = "--trocken" ]; then
  echo "Würde hochladen: ${#ORDNER} Ordner, ${#TECHNIK} CSS/JS, ${#SEITEN} Seiten, 1 Sitemap ($(du -sh gewaesser | cut -f1))"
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
