# CarpD-Gewässerseiten, Schritt B: Zusatzangaben aus Wikidata (frei nutzbar, CC0) für Seen mit wikidata-Tag.
# Tiefe, Höhe, Zu- und Abflüsse, Volumen, Namensgeber, Entstehung. Fair: Abfragen in Paketen mit Pause.
# Aufruf: python3 -I wikidata.py            → alle Seen aus seen.json
#         python3 -I wikidata.py Q1 Q2 …    → nur diese (zum Testen)
# Ergebnis: ~/CarpD-Gewaesserdaten/seiten/wikidata.json  {QID: {...}}

import json, os, sys, time, urllib.parse, urllib.request

DATEN = os.path.expanduser('~/CarpD-Gewaesserdaten/seiten')
ZIEL = os.path.join(DATEN, 'wikidata.json')
KENNUNG = 'CarpD-Gewaesserseiten/1.0 (https://carpd.de)'

ABFRAGE = """
SELECT ?see ?tiefe ?hoehe ?volumen ?entstanden ?zuflussLabel ?abflussLabel ?benanntLabel WHERE {
  VALUES ?see { %s }
  OPTIONAL { ?see p:P4511/psn:P4511/wikibase:quantityAmount ?tiefe. }
  OPTIONAL { ?see p:P2044/psn:P2044/wikibase:quantityAmount ?hoehe. }
  OPTIONAL { ?see p:P2234/psn:P2234/wikibase:quantityAmount ?volumen. }
  OPTIONAL { ?see wdt:P571 ?entstanden. }
  OPTIONAL { ?see wdt:P200 ?zufluss. }
  OPTIONAL { ?see wdt:P201 ?abfluss. }
  OPTIONAL { ?see wdt:P138 ?benannt. }
  SERVICE wikibase:label { bd:serviceParam wikibase:language "de,en". }
}"""


def abfragen(qids):
    q = ABFRAGE % ' '.join('wd:' + x for x in qids)
    url = 'https://query.wikidata.org/sparql?' + urllib.parse.urlencode({'query': q, 'format': 'json'})
    req = urllib.request.Request(url, headers={'User-Agent': KENNUNG, 'Accept': 'application/sparql-results+json'})
    with urllib.request.urlopen(req, timeout=90) as r:
        return json.load(r)['results']['bindings']


def zahl(b, k):
    return float(b[k]['value']) if k in b else None


def sammeln(zeilen, ergebnis):
    for b in zeilen:
        qid = b['see']['value'].rsplit('/', 1)[-1]
        e = ergebnis.setdefault(qid, {'zufluesse': [], 'abfluss': [], 'benannt_nach': []})
        for k, ziel in (('tiefe', 'tiefe_m'), ('hoehe', 'hoehe_m'), ('volumen', 'volumen_m3')):
            v = zahl(b, k)
            if v is not None:
                e[ziel] = max(e.get(ziel) or v, v) if k == 'tiefe' else e.get(ziel, v)
        if 'entstanden' in b and 'entstanden' not in e:
            e['entstanden'] = b['entstanden']['value'][:4].lstrip('+')
        for k, ziel in (('zuflussLabel', 'zufluesse'), ('abflussLabel', 'abfluss'), ('benanntLabel', 'benannt_nach')):
            if k in b:
                v = b[k]['value']
                # Ohne Bezeichnung liefert Wikidata nur die Nummer (Q…) – die zeigen wir nicht
                if not (v.startswith('Q') and v[1:].isdigit()) and v not in e[ziel]:
                    e[ziel].append(v)


if __name__ == '__main__':
    if len(sys.argv) > 1:
        qids = sys.argv[1:]
    else:
        seen = json.load(open(os.path.join(DATEN, 'seen.json')))
        qids = sorted({s['tags']['wikidata'] for s in seen if s['tags'].get('wikidata', '').startswith('Q')})
    ergebnis = json.load(open(ZIEL)) if os.path.exists(ZIEL) else {}
    for i in range(0, len(qids), 150):
        teil = qids[i:i + 150]
        for versuch in range(3):
            try:
                sammeln(abfragen(teil), ergebnis)
                break
            except Exception as fehler:
                print('Fehler, nochmal in 10 s:', fehler, flush=True)
                time.sleep(10)
        print(min(i + 150, len(qids)), 'von', len(qids), flush=True)
        time.sleep(1.5)
    with open(ZIEL, 'w') as f:
        json.dump(ergebnis, f, ensure_ascii=False, indent=0)
    print(len(ergebnis), 'Einträge →', ZIEL)
