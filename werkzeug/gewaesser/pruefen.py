# Prüft den gebauten Ordner /gewaesser/ vor dem Hochladen (aufgerufen von hochladen.sh welle N, geht auch allein):
#   python3 -I werkzeug/gewaesser/pruefen.py
# Fehler (Ende mit Code 1, dann wird nichts hochgeladen): kaputte Links/Dateien, doppelte Titel, Reste wie „None“ oder „{“.
# Nur zur Info: Titel über 62 Zeichen und Seen-Seiten ohne Artikel im Titel „Jetzt am Wasser“.
import collections, html, os, re, sys

WEB = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
ORDNER = os.path.join(WEB, 'gewaesser')

dateien = [os.path.join(d, f) for d, _, fs in os.walk(ORDNER) for f in fs if f == 'index.html']
if not dateien:
    sys.exit('Keine Seiten gefunden – erst bauen: python3 -I werkzeug/gewaesser/seiten.py welle 1')
kaputt, titel, reste, lang, ohne_artikel = collections.Counter(), collections.defaultdict(list), [], [], 0
for pfad in dateien:
    text = open(pfad, encoding='utf-8').read()
    for ziel in re.findall(r'href="(/[^"#?]*)', text):
        if not os.path.exists(WEB + ziel + ('index.html' if ziel.endswith('/') else '')):
            kaputt[ziel] += 1
    for ziel in re.findall(r'src="(/[^"?]*)', text):
        if not os.path.exists(WEB + ziel):
            kaputt[ziel] += 1
    treffer = re.search(r'<title>(.*?)</title>', text)
    t = html.unescape(treffer.group(1)) if treffer else ''
    titel[t].append(pfad)
    if len(t) > 62:
        lang.append(t)
    koerper = text.split('</head>', 1)[-1].replace('{ ', '').replace('function ()', '')
    for muster in ('None', 'nan ', '{', '}}'):
        if muster in koerper:
            reste.append((pfad.replace(ORDNER, ''), muster))
    if 'Jetzt am Wasser' in text:
        ohne_artikel += 1

doppelt = {k: v for k, v in titel.items() if len(v) > 1}
print(f'{len(dateien)} Seiten geprüft')
print(f'Kaputte Links: {len(kaputt)}', list(kaputt.items())[:15])
print(f'Doppelte Titel: {len(doppelt)}')
for k, v in list(doppelt.items())[:10]:
    print('  ', k, '→', [x.replace(ORDNER, '') for x in v])
print(f'Reste im Text (None, {{ …): {len(reste)}', reste[:5])
print(f'Info – Titel über 62 Zeichen: {len(lang)}', lang[:5])
print(f'Info – Seen-Seiten mit „Jetzt am Wasser“: {ohne_artikel}')
if kaputt or doppelt or reste:
    sys.exit('PRÜFUNG NICHT BESTANDEN')
print('Prüfung bestanden')
