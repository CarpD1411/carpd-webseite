# CarpD-Gewässerseiten, Schritt C: aus seen.json (+ wikidata.json) die HTML-Seiten bauen (05.12.2026).
# Eine Seite pro See: ~/CarpD-Webseite/gewaesser/<adresse>/index.html – dazu Übersichtsseiten für Deutschland
# (/gewaesser/), jedes Bundesland (/gewaesser/bundesland/<land>/) und jeden Landkreis (/gewaesser/kreis/<kreis>/)
# sowie /gewaesser/sitemap.xml (steht in robots.txt).
# Gemeinsame Dateien (einmal für alle Seiten, im Browser zwischengespeichert): /seite.css, /gewaesser/see.css,
# /gewaesser/see.js, /gewaesser/suncalc.js, /gewaesser/aufruf.js. Live-Werte (Wetter, Luftdruck, Beißindex, Mond)
# lädt see.js beim Öffnen über unsere Funktion „wetter“ (braucht das Open-Meteo-Abo, Geheimnis OPEN_METEO_KEY).
# Bearbeitet werden die Dateien in werkzeug/gewaesser/vorlage/ – seiten.py kopiert sie nach /gewaesser/.
# Der Ordner /gewaesser/ ist nur gebaut (steht in .gitignore); hoch lädt ihn werkzeug/gewaesser/hochladen.sh.
# Aufruf: python3 -I seiten.py welle 1      → alle Seen bis Welle 1 + Übersichten + Sitemap (baut /gewaesser/ ganz neu)
#         python3 -I seiten.py               → nur die 3 Beispielseiten (zum Ausprobieren)
#         python3 -I seiten.py r2334933 …    → bestimmte Seen (OSM-Kennung) oder Adressen

import datetime, html, json, math, os, re, shutil, sys, unicodedata

DATEN = os.path.expanduser('~/CarpD-Gewaesserdaten/seiten')
WEB = os.path.expanduser('~/CarpD-Webseite')
ZIEL = os.path.join(WEB, 'gewaesser')
VORLAGE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'vorlage')
DATEIEN = ('see.css', 'see.js', 'karte.js', 'suncalc.js', 'aufruf.js', 'suche.js', 'suche.css')
DOMAIN = 'https://carpd.de'
BEISPIELE = ['r2334933', 'r1348735', 'r387679']   # Max-Eyth-See, Großer Brombachsee, Pleidelsheimer Baggersee

# Aufruf-Knopf in drei Stufen, wie auf der Startseite (gruender.js). aufruf.js schaltet im Browser um, ohne neues Hochladen:
#   jetzt: „Testangler werden“ → Startseite #test
#   Testangler voll ODER ab 01.01.2027: „Gründerpreis sichern“ → Startseite #gruender   (data-vorn…)
#   ab 01.03.2027: „App laden“ → Startseite                                            (data-nach-start…)
# utm_source=gewaesser: So zählen Besucherzähler und Anmeldungen, wer über die Seen kam.
AUFRUF_TEXT, AUFRUF_LINK = 'Testangler werden', '/?utm_source=gewaesser#test'
VORN_TEXT, VORN_LINK = 'Gründerpreis sichern', '/?utm_source=gewaesser#gruender'
VORN_TEXT_KOPF = 'Gründerpreis'   # im Kopf kürzer, sonst stößt der Knopf auf 360 breiten Handys an den Mond-Knopf
NACH_START_TEXT, NACH_START_LINK = 'App laden', '/?utm_source=gewaesser'
APP_TEXT = 'CarpD kommt am 01.03.2027 für iPhone und Android. Werde jetzt Testangler und teste vorab – als Dankeschön bekommst du 1 Jahr CarpD Pro kostenlos.'
APP_TEXT_VORN = 'CarpD kommt am 01.03.2027 für iPhone und Android. Trag dich jetzt ein und sichere dir den Gründerpreis zum Start.'
APP_TEXT_NACH_START = 'CarpD gibt es für iPhone und Android. Die Grundfunktionen sind kostenlos.'
# Nur auf Seen-Seiten, unter „Angaben ohne Gewähr“: Vereine und Pächter dürfen sich melden.
VEREIN_TEXT = ('Ihr seid der Angelverein oder Pächter an diesem Gewässer? Schreibt uns an '
               '<a href="mailto:info@carpd.de">info@carpd.de</a> – gern nennen wir hier, wo es Erlaubnisscheine gibt, '
               'und berichtigen falsche Angaben.')

e = lambda t: html.escape(str(t), quote=True)


# ---------- Welche Seen, wann ----------

def welle(s):
    """Wann ein See online geht: 1 = Baden-Württemberg und alle ab 50 ha, 2 = alle ab 10 ha, 3 = der Rest."""
    if s['bundesland'] == 'Baden-Württemberg' or s['ha'] >= 50:
        return 1
    return 2 if s['ha'] >= 10 else 3


# Gewässer, an denen man nicht angelt (Klär- und Löschteiche, Bäder, Trinkwasser, Pumpspeicher-Oberbecken, Polder …)
NICHT_ZUM_ANGELN = re.compile(
    r'kl[äa]r(teich|becken|anlage|schlamm)|absetz|schlamm|abwasser|regenr[üu]ckhalte|regenbecken|\brrb\b|'
    r'l[öo]sch(teich|weiher|wasser|becken)|feuerl[öo]sch|oberbecken|trinkwasser|polder|freibad|schwimmbad|naturbad|'
    r'strandbad|\bhafen|hafen\b|vern[äa]ssung|flutung|deponie|sp[üu]lfeld|sicker|industrie', re.I)


def zum_angeln(s):
    return not NICHT_ZUM_ANGELN.search(s['name'])


# Allgemeine Namen bekommen den Ort dazu: „Baggersee bei Philippsburg“
ALLGEMEIN = {'see', 'teich', 'weiher', 'baggersee', 'waldsee', 'mühlteich', 'kiesgrube', 'kiessee', 'fischteich',
             'dorfteich', 'altwasser', 'speicherbecken', 'badesee', 'stauweiher', 'speichersee', 'sandgrube',
             'kiesweiher', 'tongrube', 'stausee', 'teiche', 'baggerteich', 'baggerloch', 'altarm', 'lehmgrube', 'grube',
             'kolk', 'tümpel', 'mühlweiher', 'feuerteich', 'eisweiher', 'eisteich', 'staubecken', 'rückhaltebecken',
             'hochwasserrückhaltebecken', 'unterbecken', 'vorbecken', 'vorsperre', 'restsee', 'tagebausee',
             'fischweiher', 'karpfenteich', 'schlossteich', 'schlossweiher', 'parksee', 'parkteich', 'stadtsee',
             'stadtteich', 'kiesteich', 'angelteich', 'angelsee', 'restloch', 'stauteich', 'speicher'}


def ort_von(s):
    """Gemeinde – in Berlin und Hamburg (keine Gemeinden in OSM) die Stadt selbst."""
    return s['gemeinde'] or (s['bundesland'] if s['bundesland'] in ('Berlin', 'Hamburg') else '')


def anzeige(s):
    """Name für Überschrift, Titel und Listen."""
    if s['name'].strip().lower() in ALLGEMEIN and ort_von(s):
        return f"{s['name']} bei {ort_von(s)}"
    return s['name']


def gleichnamige_ordnen(seen):
    """Gleicher Name im selben Ort: Liegen die Teile nah beieinander, ist es ein See in mehreren Stücken (OSM) –
    dann bekommt nur das größte Stück eine Seite. Sonst sind es verschiedene Seen – die bekommen die Größe in den Titel.
    Gibt (teil_von: Adresse → Adresse des größten Stücks, mehrdeutig: Adressen, die die Größe im Titel brauchen) zurück."""
    gruppen = {}
    for s in seen:
        if zum_angeln(s):
            gruppen.setdefault((anzeige(s), ort_von(s)), []).append(s)
    teil_von, mehrdeutig = {}, set()
    for gruppe in gruppen.values():
        if len(gruppe) < 2:
            continue
        behalten = []
        for s in sorted(gruppe, key=lambda s: -s['ha']):
            nah = next((b for b in behalten
                        if abstand_km(b, s) < max(2.0, b['laenge_m'] / 1000 + 0.5)), None)
            if nah:
                teil_von[s['slug']] = nah['slug']
            else:
                behalten.append(s)
        if len(behalten) > 1:
            mehrdeutig.update(b['slug'] for b in behalten)
    return teil_von, mehrdeutig


def abstand_km(a, b):
    import math
    return math.hypot((a['lat'] - b['lat']) * 111.2, (a['lon'] - b['lon']) * 111.2 * math.cos(math.radians(a['lat'])))


# „Gemeinden“ aus OSM, die keine Orte sind (Küstengewässer, gemeindefreie Gebiete): Der See bekommt dann keinen Ort,
# den Landkreis nimmt er vom nächsten See im selben Land (höchstens 15 km).
KEIN_ORT = re.compile(r'küstengewässer|festlandsockel|gemeindefrei', re.I)

# Namen mit Firmennamen aus OSM – gekürzt (OSM-Kennung → Name)
NAMEN_KORREKTUR = {
    'w27675681': 'Steinbruchsee Steinbruch Süd',   # „… Heidelberg Materials AG“ (Hannover)
}


def daten_korrigieren(seen):
    """Korrigiert Orte, die keine sind, und Namen mit Firmennamen. Adresse (slug) wird wie in daten.py neu gebildet,
    die Verweise der Nachbarseen ziehen mit."""
    vergeben = {s['slug'] for s in seen}
    neu = {}
    for s in seen:
        geaendert = False
        if s['osm'] in NAMEN_KORREKTUR:
            s['name'] = NAMEN_KORREKTUR[s['osm']]
            geaendert = True
        if KEIN_ORT.search(s['gemeinde'] or ''):
            s['gemeinde'] = ''
            if not s['kreis']:
                nah = min((t for t in seen if t is not s and t['kreis'] and t['bundesland'] == s['bundesland']),
                          key=lambda t: abstand_km(s, t), default=None)
                if nah and abstand_km(s, nah) <= 15:
                    s['kreis'] = nah['kreis']
            geaendert = True
        if not geaendert:
            continue
        alt = s['slug']
        basis = slug_einfach(s['name'])
        ort = slug_einfach(s['gemeinde']) if s['gemeinde'] else ''
        if ort and ort[:max(5, len(ort) - 2)] not in basis:
            basis = f'{basis}-{ort}'
        kandidat, nr = basis, 2
        while kandidat in vergeben and kandidat != alt:
            kandidat, nr = f'{basis}-{nr}', nr + 1
        vergeben.discard(alt)
        vergeben.add(kandidat)
        s['slug'] = kandidat
        neu[alt] = (kandidat, s['name'])
    for s in seen:
        for n in s.get('nachbarn', []):
            if n['slug'] in neu:
                n['slug'], n['name'] = neu[n['slug']]
    return neu


# ---------- Zahlen auf Deutsch ----------

def zahl(x, stellen=0):
    s = f'{x:,.{stellen}f}'
    return s.replace(',', ' ').replace('.', ',').replace(' ', '.')


def hektar(ha):
    return f'{zahl(ha, 0)} ha' if ha >= 100 else f'{zahl(ha, 1)} ha'


def strecke(m):
    if m >= 1000:
        return f'{zahl(m / 1000, 1)} km'
    return f'{zahl(round(m / 10) * 10)} m' if m >= 100 else f'{zahl(round(m / 5) * 5)} m'


def anzahl_seen(n):
    return f'{zahl(n)} See' if n == 1 else f'{zahl(n)} Seen'


# ---------- Sprache: Gewässerart, Artikel, Fälle ----------

def gewaesserart(s):
    n = s['name'].lower()
    for muster, wort in ((r'bagger|kiessee|kiesgrube|kiesweiher', 'Baggersee'), (r'talsperre', 'Talsperre'),
                         (r'stausee|staubecken|speicher|rückhaltebecken|stauweiher', 'Stausee'),
                         (r'tagebau|restsee|grubensee|restloch', 'Tagebausee'), (r'altarm|altwasser|altrhein', 'Altarm'),
                         (r'weiher', 'Weiher'), (r'teich', 'Teich'), (r'see\b|see$|meer\b', 'See')):
        if re.search(muster, n):
            return wort
    return {'reservoir': 'Stausee', 'pond': 'Teich', 'oxbow': 'Altarm'}.get(s['typ'], 'See')


VORNE = {'baggersee', 'stausee', 'talsperre', 'kiesgrube', 'kiessee', 'teich', 'weiher', 'see', 'speicher', 'speichersee',
         'speicherbecken', 'rückhaltebecken', 'hochwasserrückhaltebecken', 'tagebausee', 'restsee', 'altarm', 'altwasser',
         'kolk', 'grube', 'badesee', 'fischteich', 'mühlteich', 'dorfteich', 'baggerloch', 'staubecken', 'stauweiher',
         'vorsperre', 'vorbecken', 'sandgrube', 'tongrube', 'lehmgrube', 'kiesweiher', 'waldsee', 'teiche', 'baggerteich'}
ENDUNGEN = [('sperre', 'f'), ('grube', 'f'), ('kuhle', 'f'), ('lache', 'f'), ('senke', 'f'), ('mulde', 'f'),
            ('lagune', 'f'), ('gumpe', 'f'), ('blänke', 'f'), ('tränke', 'f'), ('schwemme', 'f'),
            ('becken', 'n'), ('meer', 'n'), ('wasser', 'n'), ('loch', 'n'), ('moor', 'n'), ('auge', 'n'),
            ('see', 'm'), ('teich', 'm'), ('weiher', 'm'), ('speicher', 'm'), ('kolk', 'm'), ('altarm', 'm'),
            ('rhein', 'm'), ('pfuhl', 'm'), ('tümpel', 'm'), ('weiherl', 'm'), ('kanal', 'm'), ('arm', 'm'),
            ('stich', 'm'), ('bruch', 'm')]
# Bekannte Gewässer ohne typische Endung („an der Müritz“, „am Dümmer“)
NAMEN = {'müritz': 'f', 'schlei': 'f', 'havel': 'f', 'dümmer': 'm', 'lieps': 'f', 'breitling': 'm', 'spree': 'f',
         'elbe': 'f', 'peene': 'f', 'warnow': 'f', 'unterwarnow': 'f', 'außenalster': 'f', 'binnenalster': 'f',
         'alster': 'f', 'luzin': 'm', 'hieve': 'f', 'lauch': 'm', 'seegat': 'n', 'süderaue': 'f', 'nebel': 'f',
         'zansen': 'm', 'dahme': 'f', 'oder': 'f', 'saale': 'f', 'trebel': 'f', 'recknitz': 'f', 'uecker': 'f',
         'randow': 'f', 'ryck': 'm'}
EIGENSCHAFT = ['groß', 'gross', 'klein', 'ober', 'unter', 'mittler', 'hinter', 'vorder', 'äußer', 'inner', 'alt', 'neu',
               'lang', 'krumm', 'tief', 'schwarz', 'weiß', 'weiss', 'rot', 'grün', 'blau', 'hoh', 'breit', 'schmal',
               'tot', 'heilig', 'still', 'faul', 'flach', 'kalt', 'warm', 'rund', 'gelb', 'braun', 'hell', 'dunkl',
               'schön', 'wild', 'kurz', 'klar', 'trüb', 'eng', 'weit', 'kahl']
NOM_ENDUNG = {'m': 'er', 'f': 'e', 'n': 'es'}


def geschlecht_von(wort):
    w = wort.lower()
    return NAMEN.get(w) or next((g for endung, g in ENDUNGEN if w.endswith(endung)), None)


def faelle(name):
    """{'nom': 'der Große Brombachsee', 'dat': 'am Großen Brombachsee', 'akk': 'den …'} oder None, wenn unklar.
    Zweisprachige Namen („Scheibesee - Šibojski jězor“) werden mit dem deutschen Teil gebeugt."""
    for teil in [name] + [name.split(t)[0].strip() for t in (' - ', ' / ') if t in name]:
        f = _faelle(teil)
        if f:
            return f
    return None


def _faelle(name):
    teile = name.split()
    rest = list(teile)
    while rest and re.fullmatch(r'[IVX]+|\d+[a-z]?|\(.*\)|[A-Z]', rest[-1]):
        rest.pop()
    if not rest or any('(' in t or ')' in t for t in rest):
        return None
    if len(rest) > 1 and rest[0].lower() in VORNE:
        kopf_i = 0
    else:
        # Das Hauptwort ist das letzte Wort mit bekannter Endung („Langer See Zippelsförde“ → See)
        kopf_i = next((i for i in range(len(rest) - 1, -1, -1) if geschlecht_von(rest[i])), None)
        if kopf_i is None:
            return None
    geschlecht = geschlecht_von(rest[kopf_i])
    if not geschlecht:
        return None

    def gebeugt(endung_neu):
        neu = []
        for i, t in enumerate(teile):
            if i < kopf_i:   # Eigenschaftswörter vor dem Hauptwort: „Großer“ → „Großen“
                tief = t.lower()
                alt = NOM_ENDUNG[geschlecht]
                if tief.endswith(alt) and tief[:-len(alt)] in EIGENSCHAFT:
                    t = t[:-len(alt)] + endung_neu
            neu.append(t)
        return ' '.join(neu)
    art = {'m': ('der', 'dem', 'den'), 'f': ('die', 'der', 'die'), 'n': ('das', 'dem', 'das')}[geschlecht]
    dativ = gebeugt('en')
    return {
        'nom': f'{art[0]} {gebeugt("e")}',
        'dat': (f'am {dativ}' if geschlecht != 'f' else f'an der {dativ}'),
        'akk': f'{art[2]} {gebeugt("en" if geschlecht == "m" else "e")}',
    }


def faelle_see(s):
    """Wie faelle(), aber mit dem Ort bei allgemeinen Namen: „am Baggersee bei Philippsburg“."""
    f = faelle(s['name'])
    zusatz = anzeige(s)[len(s['name']):]
    return {k: v + zusatz for k, v in f.items()} if f else None


def in_land(land):
    return f'im {land}' if land == 'Saarland' else f'in {land}'


def im_kreis(kreis):
    if kreis.startswith(('Landkreis ', 'Kreis ', 'Regionalverband ')) or kreis.split()[0].lower().endswith('kreis') \
            or kreis.lower().endswith('kreis'):
        return f'im {kreis}'
    if kreis.startswith(('Region ', 'Städteregion ')):
        return f'in der {kreis}'
    return f'in {kreis}'


def slug_einfach(text):
    t = (text or '').lower()
    for a, b in (('ä', 'ae'), ('ö', 'oe'), ('ü', 'ue'), ('ß', 'ss')):
        t = t.replace(a, b)
    t = unicodedata.normalize('NFKD', t).encode('ascii', 'ignore').decode()
    return re.sub(r'[^a-z0-9]+', '-', t).strip('-')


def url_land(land):
    return f'/gewaesser/bundesland/{slug_einfach(land)}/'


def url_kreis(kreis):
    return f'/gewaesser/kreis/{slug_einfach(kreis)}/'


def url_see(s):
    return f"/gewaesser/{s['slug']}/"


# ---------- Bild: Umriss mit Maßstab und weitester Stelle ----------

def karten_rahmen(s):
    """Ausschnitt für die Satellitenkarte (vorlage/karte.js) als „Süd,West,Nord,Ost“ in Grad: Umriss plus Rand.
    Der Umriss steht in Metern um die weiteste Stelle (= lat/lon der Seite), wie in daten.py (Projektion)."""
    aussen = [poly[0] for poly in s['umriss']]
    xs = [p[0] for r in aussen for p in r]
    ys = [p[1] for r in aussen for p in r]
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    rand = max(x1 - x0, y1 - y0, 250) * 0.12   # mind. 250 m Ausschnitt, damit kleine Teiche nicht nur Pixel zeigen
    kx, ky = 111320.0 * math.cos(math.radians(s['lat'])), 110574.0
    return ','.join(f'{v:.5f}' for v in (s['lat'] + (y0 - rand) / ky, s['lon'] + (x0 - rand) / kx,
                                          s['lat'] + (y1 + rand) / ky, s['lon'] + (x1 + rand) / kx))


def umriss_svg(s):
    ringe = [r for poly in s['umriss'] for r in poly]
    aussen = [poly[0] for poly in s['umriss']]
    xs = [p[0] for r in aussen for p in r]
    ys = [p[1] for r in aussen for p in r]
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    w, h = max(x1 - x0, 1), max(y1 - y0, 1)
    rand = max(w, h) * 0.08
    vb = (x0 - rand, -(y1 + rand), w + 2 * rand, h + 2 * rand + max(w, h) * 0.10)   # unten Platz für den Maßstab
    pfad = ' '.join('M' + ' '.join(f'{p[0]},{-p[1]}' for p in r) + 'Z' for r in ringe)
    # Maßstab: runde Länge, etwa ein Viertel der Breite
    ziel = (w + 2 * rand) / 4
    laenge = max([L for L in (10, 20, 50, 100, 200, 250, 500, 1000, 2000, 2500, 5000, 10000, 20000, 50000) if L <= ziel] or [10])
    text_m = f'{zahl(laenge // 1000)} km' if laenge >= 1000 else f'{laenge} m'
    mx, my = x0, -(y0) + rand * 1.2
    schrift = max(w, h) * 0.045
    r = s['weiteste_m']
    return f'''<svg class="umriss" viewBox="{zahl_svg(vb[0])} {zahl_svg(vb[1])} {zahl_svg(vb[2])} {zahl_svg(vb[3])}" role="img" aria-labelledby="umriss-titel">
        <title id="umriss-titel">Umriss: {e(anzeige(s))}, {e(hektar(s['ha']))}, mit Maßstab {e(text_m)}</title>
        <path class="wasser" d="{pfad}"/>
        <circle class="weit" cx="0" cy="0" r="{r}"/>
        <circle class="punkt" cx="0" cy="0" r="{max(w, h) * 0.012:.1f}"/>
        <g class="massstab"><line x1="{mx}" y1="{my:.0f}" x2="{mx + laenge}" y2="{my:.0f}"/><text x="{mx}" y="{my + schrift * 1.4:.0f}" font-size="{schrift:.0f}">{e(text_m)}</text></g>
        <text class="nord" x="{x1 + rand * 0.4:.0f}" y="{-(y1) - rand * 0.1:.0f}" font-size="{schrift * 1.2:.0f}" text-anchor="middle">N</text>
      </svg>'''


def zahl_svg(v):
    return f'{v:.0f}'


# ---------- Rahmen: Kopf, Fuß, Aufruf (gleich für Seen- und Übersichtsseiten) ----------

def knopf(klasse):
    vorn = VORN_TEXT_KOPF if 'klein' in klasse else VORN_TEXT
    return (f'<a class="{klasse}" href="{AUFRUF_LINK}" data-vorn="{e(vorn)}" data-vorn-link="{VORN_LINK}" '
            f'data-nach-start="{e(NACH_START_TEXT)}" data-nach-start-link="{NACH_START_LINK}">{e(AUFRUF_TEXT)}</a>')


# Suchfeld: auf der Gewässer-Übersicht und (von Hand eingefügt, gleicher Aufbau) auf der Startseite index.html.
# Die Suche läuft im Browser über /gewaesser/suche.json (siehe vorlage/suche.js) – nichts geht an fremde Dienste.
SUCHE_ABSCHNITT = '''    <section class="suche-abschnitt">
      <div class="breite schmal">
        <form class="see-suche" role="search" action="/gewaesser/" data-suche>
          <label for="see-suche-feld">Finde deinen See</label>
          <div class="feld-rahmen">
            <svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="10.5" cy="10.5" r="6.5"/><path d="M15.5 15.5 21 21"/></svg>
            <input id="see-suche-feld" type="search" name="see" placeholder="z. B. Steinhuder Meer oder Stuttgart" autocomplete="off" autocapitalize="off" spellcheck="false" enterkeyhint="go" aria-describedby="see-suche-status">
          </div>
          <p class="suche-status" id="see-suche-status" aria-live="polite"></p>
          <ul class="treffer" aria-label="Gefundene Seen"></ul>
        </form>
      </div>
    </section>
'''

LAND_KUERZEL = {'Baden-Württemberg': 'BW', 'Bayern': 'BY', 'Berlin': 'BE', 'Brandenburg': 'BB', 'Bremen': 'HB', 'Hamburg': 'HH',
                'Hessen': 'HE', 'Mecklenburg-Vorpommern': 'MV', 'Niedersachsen': 'NI', 'Nordrhein-Westfalen': 'NW',
                'Rheinland-Pfalz': 'RP', 'Saarland': 'SL', 'Sachsen': 'SN', 'Sachsen-Anhalt': 'ST', 'Schleswig-Holstein': 'SH',
                'Thüringen': 'TH'}


def suche_schreiben(auswahl):
    """/gewaesser/suche.json: [Name, Adresse, Ort, Land-Kürzel, Hektar] für jeden veröffentlichten See, größte zuerst."""
    liste = [[anzeige(s), s['slug'], re.sub(r'\s*\(([^)]*)\)', r'/\1', ort_von(s) or s['kreis']),   # „Waren (Müritz)“ → „Waren/Müritz“
              LAND_KUERZEL.get(s['bundesland'], ''), round(s['ha'], 1)]
             for s in sorted(auswahl, key=lambda s: -s['ha'])]
    schreiben(os.path.join(ZIEL, 'suche.json'), json.dumps(liste, ensure_ascii=False, separators=(',', ':')))


MEHR_KASTEN = f'''    <section class="mehr" id="mehr">
      <div class="breite schmal">
        <div class="aufruf">
          <h2>Mehr in der App</h2>
          <p class="neben">Mit CarpD trägst du am Wasser Bisse und Fänge in Sekunden ein, Wetter und Luftdruck speichert die App automatisch dazu. Das und die Live-Werte sind kostenlos. Mit Pro siehst du für jeden See außerdem:</p>
          <ul class="schloss">
            <li>Luftdruck-Kurve über 3 Tage und die Vorhersage</li>
            <li>Die beste Beißzeit der nächsten Tage</li>
            <li>Wassertemperatur (geschätzt) und ob der Wind auf dein Ufer drückt</li>
            <li>Wasser vom Satelliten: Trübung und Algen</li>
            <li>Wetter für 14 Tage</li>
          </ul>
          <p class="neben" data-vorn="{e(APP_TEXT_VORN)}" data-nach-start="{e(APP_TEXT_NACH_START)}">{e(APP_TEXT)}</p>
          {knopf('knopf')}
        </div>
      </div>
    </section>'''

# Kleiner Hinweis unter dem App-Kasten: das Fangfoto (carpd.de/fangfoto/, Wasserzeichen der App im Browser)
FANGFOTO_KASTEN = '''    <section class="fangfoto-tipp">
      <div class="breite schmal">
        <a class="fangfoto-karte" href="/fangfoto/">
          <span><b>Fang gemacht?</b> Setz deinen Namen, das Gewicht und die Fischart aufs Fangfoto. Kostenlos und ohne Anmeldung.</span>
          <span class="fangfoto-los">Fangfoto erstellen</span>
        </a>
      </div>
    </section>'''


def quellen(mit_wikidata=False, mit_wetter=True, mit_verein=False):
    verein = f'\n        <p class="hinweis verein">{VEREIN_TEXT}</p>' if mit_verein else ''
    wetter = ' Wetter: <a href="https://open-meteo.com/">Open-Meteo.com</a>.' if mit_wetter else ''
    wiki = ' Weitere Angaben: <a href="https://www.wikidata.org/">Wikidata</a>.' if mit_wikidata else ''
    return f'''    <section class="quellen">
      <div class="breite schmal">
        <p class="hinweis">Angaben ohne Gewähr – es gilt der Erlaubnisschein. Ob und wo du angeln darfst, regeln Verein, Pächter oder Behörde vor Ort.</p>{verein}
        <p class="klein">Gewässerdaten © <a href="https://www.openstreetmap.org/copyright">OpenStreetMap-Mitwirkende</a>.{wetter}{wiki}{' Sonne und Mond: berechnet.' if mit_wetter else ''}</p>
      </div>
    </section>'''


def brotkrumen(pfad_teile):
    """pfad_teile: [(Name, URL ohne Domain), …] – das letzte ist die Seite selbst (ohne Link)."""
    html_teile = ' <span aria-hidden="true">›</span> '.join(f'<a href="{e(u)}">{e(n)}</a>' for n, u in pfad_teile[:-1])
    ld = {'@type': 'BreadcrumbList', 'itemListElement': [
        {'@type': 'ListItem', 'position': i + 1, 'name': n, 'item': DOMAIN + u} for i, (n, u) in enumerate(pfad_teile)]}
    return html_teile, ld


def rahmen(titel, beschreibung, url, ld, hauptteil, og_titel, see_seite, mit_suche=False):
    skript_see = ('\n  <script type="module" src="/gewaesser/see.js"></script>'
                  '\n  <script src="/gewaesser/karte.js" defer></script>') if see_seite else ''
    skript_see += '\n  <script src="/gewaesser/suche.js" defer></script>' if mit_suche else ''
    css_suche = '\n  <link rel="stylesheet" href="/gewaesser/suche.css">' if mit_suche else ''
    return f'''<!DOCTYPE html>
<html lang="de">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{e(titel)}</title>
  <meta name="description" content="{e(beschreibung)}">
  <link rel="canonical" href="{url}">
  <meta property="og:title" content="{e(og_titel)}">
  <meta property="og:description" content="{e(beschreibung)}">
  <meta property="og:image" content="https://carpd.de/vorschau.png?v=2">
  <meta property="og:url" content="{url}">
  <meta property="og:type" content="website">
  <meta property="og:locale" content="de_DE">
  <meta property="og:site_name" content="CarpD">
  <meta name="theme-color" content="#0B0B0B">
  <link rel="icon" href="/icon.svg" type="image/svg+xml">
  <link rel="apple-touch-icon" href="/apple-touch-icon.png">
  <link rel="stylesheet" href="/seite.css">
  <link rel="stylesheet" href="/gewaesser/see.css">{css_suche}
  <script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>
</head>
<body>
  <header class="leiste">
    <div class="breite">
      <a class="marke" href="/"><img src="/logo.svg" alt="" width="34" height="34"><span>Carp<span class="d">D</span></span></a>
      <nav>
        <a href="/funktionen.html">Funktionen</a>
        <a href="/preise.html">Kostenlos &amp; Pro</a>
        <a class="aktiv" href="/gewaesser/">Gewässer</a>
        <a href="/hilfe/">Hilfe &amp; FAQ</a>
        <button class="mond" type="button" data-rotlicht aria-pressed="false" title="Rotlicht-Modus"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M21 12.8A9 9 0 1 1 11.2 3a7 7 0 0 0 9.8 9.8z"/></svg><span>Rotlicht</span></button>
        {knopf('knopf klein')}
      </nav>
    </div>
  </header>

{hauptteil}

  <footer>
    <div class="breite">
      <span><strong style="color:var(--text)">Tight Lines!</strong> · <a href="/">Startseite</a> · <a href="/gewaesser/">Gewässer</a> · <a href="/funktionen.html">Funktionen</a> · <a href="/preise.html">Kostenlos &amp; Pro</a></span>
      <span><a href="/hilfe/">Hilfe &amp; FAQ</a> · <a href="/impressum.html">Impressum</a> · <a href="/datenschutz.html">Datenschutz</a> · <a href="/nutzungsbedingungen.html">Nutzungsbedingungen</a></span>
    </div>
  </footer>
  <script src="/rotlicht.js"></script>
  <script src="/gewaesser/aufruf.js" defer></script>{skript_see}
  <script src="/zaehler.js" defer></script>
</body>
</html>
'''


# ---------- Fischereirecht der Bundesländer ----------
# Daten: werkzeug/gewaesser/regeln/<land>.json (aus den Gesetzestexten gesammelt, mit Paragraf und Quelle).
# Gezeigt wird ein Land erst, wenn die Datei "freigegeben": true hat – das setze ich erst nach eigener Prüfung.

REGELN_ORDNER = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'regeln')
# Nie etwas, das nach „Fisch wieder freilassen“ klingt (Catch & Release ist in Deutschland heikel)
NICHT_SCHREIBEN = re.compile(r'zur[üu]ck\s*(zu)?setz|zur[üu]ckgesetzt|zur[üu]ck ins wasser|catch|release|freilass|wieder einsetz', re.I)
_regeln = {}


def regeln_fehler(d):
    fehler = []
    quellen_kurz = {q.get('kurz') for q in d.get('quellen', [])}
    if not d.get('quellen') or not all(q.get('url', '').startswith('https://') for q in d['quellen']):
        fehler.append('Quellen fehlen oder ohne https-Adresse')
    texte = list(d.get('kurz', [])) + [r.get('text', '') for r in d.get('regeln', [])] + \
        [' '.join(str(f.get(k, '')) for k in ('mindestmass', 'schonzeit', 'hinweis')) for f in d.get('fische', [])]
    fehler += [f'verbotene Formulierung: „{t[:60]}“' for t in texte if NICHT_SCHREIBEN.search(t)]
    fehler += [f'Quelle „{r["quelle"]}“ nicht in quellen' for r in d.get('regeln', []) + d.get('fische', [])
               if r.get('quelle') and r['quelle'] not in quellen_kurz]
    fehler += [f'Kurzpunkt zu lang: „{k[:40]}…“' for k in d.get('kurz', []) if len(k) > 100]
    # Kurzwerte für die Karpfen-Seite (Vergleich aller Länder)
    t = d.get('tabelle') or {}
    fehler += [f'tabelle.{k} fehlt' for k in ('ruten', 'nacht', 'schein') if not t.get(k)]
    fehler += [f'tabelle.{k} zu lang' for k, v in t.items() if len(v) > 70]
    fehler += [f'verbotene Formulierung in tabelle.{k}' for k, v in t.items() if NICHT_SCHREIBEN.search(v)]
    # Seen mit eigener Verordnung (Schlüssel = OSM-Kennung wie "r1156846")
    for osm, eigen in (d.get('eigene_regeln') or {}).items():
        if not re.fullmatch(r'[rwn]\d+', osm) or not eigen.get('name') or not eigen.get('kurz'):
            fehler.append(f'eigene_regeln {osm}: Kennung, name oder kurz fehlt')
        fehler += [f'eigene_regeln {osm}: Punkt zu lang oder verboten: „{k[:40]}…“' for k in eigen.get('kurz', [])
                   if len(k) > 100 or NICHT_SCHREIBEN.search(k)]
    if not re.fullmatch(r'\d{4}-\d{2}-\d{2}', d.get('geprueft_am', '')):
        fehler.append('geprueft_am fehlt')
    return fehler


def regeln_von(land):
    """Geprüftes Fischereirecht eines Bundeslands – oder None (noch nicht da oder noch nicht freigegeben)."""
    if land not in _regeln:
        pfad = os.path.join(REGELN_ORDNER, slug_einfach(land) + '.json')
        d = json.load(open(pfad)) if os.path.exists(pfad) else None
        if d and d.get('freigegeben') is True:
            fehler = regeln_fehler(d)
            if fehler:
                sys.exit(f'Fischereirecht {land}: ' + ' · '.join(fehler))
        else:
            d = None
        _regeln[land] = d
    return _regeln[land]


def datum_de(iso):
    j, m, t = iso.split('-')
    return f'{t}.{m}.{j}'


def recht_kurz(land, see_seite=True, see=None):
    """Kasten auf Seen- und Landkreis-Seiten: die wichtigsten Punkte und der Weg zu allen Regeln.
    Seen mit eigener Verordnung (z. B. Bodensee) stehen unter "eigene_regeln" und bekommen ihre eigenen Punkte."""
    d = regeln_von(land)
    if not d:
        return ''
    eigen = (d.get('eigene_regeln') or {}).get(see['osm']) if see else None
    punkte = '\n'.join(f'          <li>{e(p)}</li>' for p in (eigen['kurz'] if eigen else d['kurz']))
    wo = 'an diesem See' if see_seite else 'an einem See'
    # "titel" nur nötig, wenn "am …" nicht passt (z. B. „an der Schlei“)
    titel = (eigen.get('titel') or f'Fischereirecht am {eigen["name"]}') if eigen else f'Fischereirecht {in_land(land)}'
    return f'''
    <section class="recht">
      <div class="breite schmal">
        <h2>{e(titel)}</h2>
        <ul class="paragraf">
{punkte}
        </ul>
        <p class="klein">Landesrecht, geprüft am {datum_de(d['geprueft_am'])}, ohne Gewähr. Was {wo} gilt, steht in deinem Erlaubnisschein – Verein oder Pächter können strengere Regeln haben.</p>
        <p class="recht-link"><a href="{e(url_land(land))}#fischereirecht">Alle Regeln, Schonzeiten und Mindestmaße {e(in_land(land))}</a></p>
        <p class="recht-link"><a href="{KARPFEN_SEITE}">Ruten, Nachtangeln und Schein: alle Bundesländer im Vergleich</a></p>
      </div>
    </section>
'''


def recht_voll(land):
    """Abschnitt auf der Bundesland-Seite: Tabelle mit Mindestmaßen/Schonzeiten, alle Regeln mit Paragraf, Quellen."""
    d = regeln_von(land)
    if not d:
        return ''
    zeilen = '\n'.join(f'              <tr><th scope="row">{e(f["art"])}</th><td>{e(f["mindestmass"])}</td><td>{e(f["schonzeit"])}</td></tr>'
                       for f in d['fische'])
    hinweise = ''.join(f'\n          <li><b>{e(f["art"])}:</b> {e(f["hinweis"])}</li>' for f in d['fische'] if f.get('hinweis'))
    hinweise_html = f'\n        <ul class="hinweise klein">{hinweise}\n        </ul>' if hinweise else ''
    # „keine Regelung in …“ zeigt die Tabelle schon mit „keins/keine“ – unter der Tabelle nur echte Fundstellen
    belege = list(dict.fromkeys(f['beleg'] for f in d['fische']
                                if f.get('beleg') and not f['beleg'].lower().startswith('keine')))
    grundlage = f'\n        <p class="klein">Grundlage: {e(", ".join(belege))}</p>' if belege else ''
    regeln_html = '\n'.join(
        f'          <div><dt>{e(r["thema"])}</dt><dd>{e(r["text"])}'
        + (f' <span class="klein">({e(r["beleg"])})</span>' if r.get('beleg') else '') + '</dd></div>' for r in d['regeln'])
    quellen_html = '; '.join(f'<a href="{e(q["url"])}" rel="nofollow">{e(q["titel"])}</a>' + (f' ({e(q["kurz"])})' if q.get('kurz') else '')
                             for q in d['quellen'])
    return f'''
    <section class="recht" id="fischereirecht">
      <div class="breite schmal">
        <h2>Fischereirecht {e(in_land(land))}</h2>
        <p class="neben">So regelt das Landesrecht das Angeln {e(in_land(land))}. Was an einem See gilt, steht in deinem Erlaubnisschein – Verein oder Pächter können strengere Regeln haben.</p>
        <h3>Mindestmaße und Schonzeiten</h3>
        <div class="fischtabelle-rahmen">
          <table class="fischtabelle">
            <thead><tr><th scope="col">Fisch</th><th scope="col">Mindestmaß</th><th scope="col">Schonzeit</th></tr></thead>
            <tbody>
{zeilen}
            </tbody>
          </table>
        </div>{hinweise_html}{grundlage}
        <h3>Weitere Regeln</h3>
        <dl class="steckbrief regeln">
{regeln_html}
        </dl>
        <p class="klein">Quellen: {quellen_html}. Geprüft am {datum_de(d['geprueft_am'])}. Angaben ohne Gewähr – maßgeblich sind der aktuelle Gesetzestext und dein Erlaubnisschein.</p>
        <p class="recht-link"><a href="{KARPFEN_SEITE}">Ruten, Nachtangeln und Schein: alle Bundesländer im Vergleich</a></p>
      </div>
    </section>
'''


# ---------- Karpfen-Seite: Landesrecht aller Bundesländer im Vergleich ----------
# Davide 05.12.: keine Schonzeiten-Seite für alle Fische, sondern eine Seite mit dem, was beim Karpfenangeln zählt.
# Werte aus "tabelle" der geprüften Regeldateien; Länder ohne Freigabe stehen als „prüfen wir gerade“ in der Liste.

KARPFEN_SEITE = '/gewaesser/karpfenangeln-regeln/'


def karpfen_kurz(d):
    """Karpfen-Zeile der Fischtabelle als kurzer Satz, z. B. „Mindestmaß 35 cm, keine Schonzeit“."""
    if d.get('tabelle', {}).get('karpfen'):
        return d['tabelle']['karpfen']
    f = next((f for f in d.get('fische', []) if f['art'] == 'Karpfen'), None)
    if not f:
        return 'keine Regel im Landesrecht'
    mm, sz = f.get('mindestmass', ''), f.get('schonzeit', '')
    teil_mm = 'kein Mindestmaß' if mm in ('keins', 'keine', '', '–') else f'Mindestmaß {mm}'
    teil_sz = 'keine Schonzeit' if sz in ('keine', 'keins', '', '–') else f'Schonzeit {sz}'
    return f'{teil_mm}, {teil_sz}'


def karpfen_seite():
    pfad_teile = [('Gewässer', '/gewaesser/'), ('Regeln fürs Karpfenangeln', KARPFEN_SEITE)]
    pfad_html, pfad_ld = brotkrumen(pfad_teile)
    zeilen, daten, offen, futterboot_geregelt = [], [], [], []
    for land in sorted(LAND_KUERZEL):
        d = regeln_von(land)
        if not d:
            offen.append(land)
            zeilen.append(f'''            <tr class="offen">
              <th scope="row">{e(land)}</th>
              <td colspan="5">Prüfen wir gerade am Gesetzestext – kommt in Kürze.</td>
            </tr>''')
            continue
        t = d['tabelle']
        daten.append(d['geprueft_am'])
        if t.get('futterboot') and not t['futterboot'].startswith('nicht geregelt'):
            futterboot_geregelt.append(f'{land}: {t["futterboot"]}')
        extra = e(t.get('extra', ''))
        zeilen.append(f'''            <tr>
              <th scope="row"><a href="{e(url_land(land))}#fischereirecht">{e(land)}</a></th>
              <td data-titel="Ruten">{e(t["ruten"])}</td>
              <td data-titel="Nachtangeln">{e(t["nacht"])}</td>
              <td data-titel="Fischereischein">{e(t["schein"])}</td>
              <td data-titel="Karpfen">{e(karpfen_kurz(d))}</td>
              <td data-titel="Gut zu wissen"{'' if extra else ' class="leer"'}>{extra or '–'}</td>
            </tr>''')
    stand = datum_de(max(daten)) if daten else ''
    futterboot = ('Echolot und Futterboot regelt keines der geprüften Landesgesetze – ob du sie nutzen darfst, steht im Erlaubnisschein.'
                  if not futterboot_geregelt else
                  'Echolot und Futterboot: ' + '; '.join(futterboot_geregelt) + '. In den anderen Ländern regelt das der Erlaubnisschein.')
    noch_offen = (f' Noch in Prüfung: {", ".join(offen)}.' if offen else '')
    titel = 'Karpfenangeln: Regeln in allen 16 Bundesländern | CarpD'
    beschreibung = ('Wie viele Ruten, Nachtangeln, Fischereischein und Mindestmaß für Karpfen: das Landesrecht aller 16 '
                    'Bundesländer im Vergleich – geprüft am Gesetzestext.')
    h1 = 'Karpfenangeln: Was gilt in welchem Bundesland?'
    url = DOMAIN + KARPFEN_SEITE
    ld = {'@context': 'https://schema.org', '@graph': [
        {'@type': 'WebPage', 'url': url, 'name': titel, 'description': beschreibung, 'inLanguage': 'de',
         'isPartOf': {'@type': 'WebSite', 'name': 'CarpD', 'url': DOMAIN + '/'}},
        pfad_ld]}
    hauptteil = f'''  <main>
    <div class="kopf see-kopf">
      <div class="breite">
        <nav class="pfad" aria-label="Brotkrumen">{pfad_html}</nav>
        <span class="plakette"><i></i> Landesrecht im Vergleich</span>
        <h1>{e(h1)}</h1>
        <p>Wie viele Ruten darfst du auslegen? Ist Nachtangeln erlaubt? Brauchst du einen Fischereischein? Hier steht, was das Landesrecht dazu sagt – für jedes Bundesland, geprüft am Gesetzestext.</p>
      </div>
    </div>

    <section class="recht vergleich-abschnitt">
      <div class="breite">
        <table class="vergleich">
          <caption>Landesrecht zum Karpfenangeln, Stand {stand}</caption>
          <thead><tr><th scope="col">Bundesland</th><th scope="col">Ruten</th><th scope="col">Nachtangeln</th><th scope="col">Fischereischein</th><th scope="col">Karpfen</th><th scope="col">Gut zu wissen</th></tr></thead>
          <tbody>
{chr(10).join(zeilen)}
          </tbody>
        </table>
      </div>
    </section>

    <section class="recht">
      <div class="breite schmal">
        <h2>So liest du die Tabelle</h2>
        <ul class="paragraf">
          <li>„Nicht verboten“ heißt: Das Landesgesetz verbietet es nicht. Verein, Pächter oder Behörde können es trotzdem verbieten – was an deinem See gilt, steht in deinem Erlaubnisschein.</li>
          <li>{e(futterboot)}</li>
          <li>Alle Regeln mit Paragraf, die Mindestmaße und Schonzeiten der anderen Fische und die Quellen findest du beim jeweiligen Bundesland.</li>
        </ul>
        <p class="klein">Geprüft am {stand} am amtlichen Gesetzestext, ohne Gewähr. Maßgeblich sind der aktuelle Gesetzestext und dein Erlaubnisschein.{e(noch_offen)}</p>
      </div>
    </section>
{SUCHE_ABSCHNITT}
{MEHR_KASTEN}
{FANGFOTO_KASTEN}

{quellen(mit_wetter=False)}
  </main>'''
    schreiben(os.path.join(ZIEL, KARPFEN_SEITE.strip('/').split('/', 1)[1], 'index.html'),
              rahmen(titel, beschreibung, url, ld, hauptteil, h1, False, True))
    return KARPFEN_SEITE


# ---------- Seite eines Sees ----------

def nachbar_html(n, nach_slug, online):
    t = nach_slug.get(n['slug'])
    name = anzeige(t) if t else n['name']
    info = f"{zahl(n['km'], 1)} km {n['richtung']}, {hektar(n['ha'])}"
    if n['slug'] in online:
        return f'          <li><a href="/gewaesser/{e(n["slug"])}/">{e(name)}</a><span>{e(info)}</span></li>'
    return f'          <li><b>{e(name)}</b><span>{e(info)}</span></li>'   # Seite kommt in einer späteren Welle


def nachbarn_von(s, nach_slug, teil_von):
    """Bis zu 8 Nachbarseen: ohne Klärteiche & Co., Teile desselben Sees nur einmal, nie der See selbst."""
    eigen = teil_von.get(s['slug'], s['slug'])
    gesehen, ergebnis = {eigen}, []
    for n in s['nachbarn']:
        t = nach_slug.get(n['slug'])
        if t is not None and not zum_angeln(t):
            continue
        ziel = teil_von.get(n['slug'], n['slug'])
        if ziel in gesehen:
            continue
        gesehen.add(ziel)
        ergebnis.append(dict(n, slug=ziel))
    return ergebnis[:8]


def seite(s, wd, nach_slug, online, teil_von=None, mehrdeutig=frozenset()):
    teil_von = teil_von or {}
    name, ort, kreis, land = s['name'], ort_von(s), s['kreis'], s['bundesland']
    name_h1 = anzeige(s)
    f = faelle_see(s)
    art = gewaesserart(s)
    url = DOMAIN + url_see(s)
    ort_kurz = re.sub(r'\s*\(([^)]*)\)', r'/\1', ort)   # „Werder (Havel)“ → „Werder/Havel“ (keine Klammer in der Klammer)
    ort_klammer = '' if name_h1 != name else (f' ({ort_kurz})' if ort and ort.lower()[:5] not in name.lower() else '')
    if s['slug'] in mehrdeutig:   # gleichnamiger See im selben Ort: Größe dazu, damit die Titel verschieden sind
        ort_klammer = f' ({ort_kurz}, {hektar(s["ha"])})' if ort and name_h1 == name else f' ({hektar(s["ha"])})'
    titel_name = f'{name_h1}{ort_klammer}'
    if name_h1.endswith(')') and ort_klammer.startswith(' ('):   # „See (Unterbecken) (Edertal)“ → „See (Unterbecken, Edertal)“
        titel_name = f'{name_h1[:-1]}, {ort_klammer[2:]}'
    # Titel: so viel wie in ~60 Zeichen passt
    for t in (f'{titel_name}: Karpfenangeln, Luftdruck & Beißindex | CarpD',
              f'{titel_name}: Karpfenangeln, Luftdruck & Beißindex',
              f'{titel_name}: Karpfenangeln & Luftdruck', f'{titel_name} – Karpfenangeln',
              titel_name):
        if len(t) <= 62:
            break
    titel = t
    lage = ', '.join(x for x in (ort, kreis if kreis and kreis != ort else '', land) if x)
    wo = f'in {ort}' if ort else in_land(land)
    wo_text = '' if name_h1 != name else f' {wo}'   # „bei <Ort>“ steht schon im Namen
    beschreibung = (f"Karpfenangeln {f['dat']}{wo_text}" if f else f'{name_h1}{wo_text}') + \
        f": Luftdruck mit Trend, Wind, Mond und Beißindex – live und kostenlos. {hektar(s['ha'])}, {strecke(s['ufer_m'])} Ufer, Seen in der Nähe."
    w = wd.get(s['tags'].get('wikidata', ''), {})
    hoehe = w.get('hoehe_m') or (float(s['tags']['ele']) if re.fullmatch(r'\d+(\.\d+)?', s['tags'].get('ele', '')) else None)

    fakten = [('Fläche', hektar(s['ha'])), ('Ufer', f"ca. {strecke(s['ufer_m'])}"),
              ('Länge und Breite', f"ca. {strecke(s['laenge_m'])} lang, {strecke(s['breite_m'])} breit"),
              ('Weiteste Stelle vom Ufer', f"ca. {strecke(s['weiteste_m'])}")]
    if s['inseln']:
        fakten.append(('Inseln', zahl(s['inseln'])))
    if w.get('tiefe_m'):
        fakten.append(('Tiefe (größte)', f"{zahl(w['tiefe_m'], 1 if w['tiefe_m'] < 10 else 0)} m"))
    if hoehe:
        fakten.append(('Höhe', f'{zahl(hoehe)} m über dem Meer'))
    if w.get('zufluesse'):
        fakten.append(('Zuflüsse', ', '.join(w['zufluesse'][:5])))
    if w.get('abfluss'):
        fakten.append(('Abfluss', ', '.join(w['abfluss'][:3])))
    if w.get('entstanden'):
        fakten.append(('Entstanden', w['entstanden']))
    if w.get('benannt_nach'):
        fakten.append(('Benannt nach', ', '.join(w['benannt_nach'][:2])))
    mit_wikidata = any(w.get(k) for k in ('tiefe_m', 'hoehe_m', 'zufluesse', 'abfluss', 'entstanden', 'benannt_nach'))
    fakten.append(('Lage', lage))
    karten = (f'<a href="https://maps.apple.com/?ll={s["lat"]},{s["lon"]}&amp;q={e(name)}" rel="nofollow">Apple Karten</a> oder '
              f'<a href="https://www.google.com/maps/search/?api=1&amp;query={s["lat"]},{s["lon"]}" rel="nofollow">Google Maps</a>')
    fakten.append(('Koordinaten', f'{s["lat"]:.5f}, {s["lon"]:.5f}<br><span class="klein">Öffnen in {karten}</span>'))
    wiki = s['tags'].get('wikipedia', '')
    if wiki.startswith('de:'):
        artikel = wiki[3:]
        fakten.append(('Wikipedia', f'<a href="https://de.wikipedia.org/wiki/{e(artikel.replace(" ", "_"))}">{e(artikel)}</a>'))
    fakten_html = '\n'.join(f'          <div><dt>{e(k)}</dt><dd>{v if k in ("Koordinaten", "Wikipedia") else e(v)}</dd></div>' for k, v in fakten)

    nachbarn = nachbarn_von(s, nach_slug, teil_von)
    nachbarn_html = '\n'.join(nachbar_html(n, nach_slug, online) for n in nachbarn)
    nachbarn_abschnitt = f'''
    <section class="nachbarn">
      <div class="breite schmal">
        <h2>Seen in der Nähe</h2>
        <ul class="liste">
{nachbarn_html}
        </ul>
      </div>
    </section>
''' if nachbarn else ''

    typ_schema = {'Stausee': 'Reservoir', 'Talsperre': 'Reservoir', 'Teich': 'Pond', 'Weiher': 'Pond'}.get(art, 'LakeBodyOfWater')
    gleich = [f"https://www.wikidata.org/wiki/{s['tags']['wikidata']}"] if s['tags'].get('wikidata') else []
    if wiki.startswith('de:'):
        gleich.append('https://de.wikipedia.org/wiki/' + wiki[3:].replace(' ', '_'))
    pfad_teile = [('Gewässer', '/gewaesser/'), (land, url_land(land))]
    if kreis:
        pfad_teile.append((kreis, url_kreis(kreis)))
    pfad_teile.append((name_h1, url_see(s)))
    pfad_html, pfad_ld = brotkrumen(pfad_teile)
    ld = {'@context': 'https://schema.org', '@graph': [
        {'@type': typ_schema, '@id': url + '#see', 'name': name, 'url': url,
         'geo': {'@type': 'GeoCoordinates', 'latitude': s['lat'], 'longitude': s['lon']},
         'containedInPlace': {'@type': 'AdministrativeArea', 'name': lage},
         **({'sameAs': gleich} if gleich else {})},
        {'@type': 'WebPage', 'url': url, 'name': titel, 'inLanguage': 'de', 'about': {'@id': url + '#see'},
         'isPartOf': {'@type': 'WebSite', 'name': 'CarpD', 'url': DOMAIN + '/'}},
        pfad_ld,
    ]}

    jetzt_titel = f"Jetzt {f['dat']}" if f else 'Jetzt am Wasser'
    hauptteil = f'''  <main id="see" data-lat="{s['lat']}" data-lon="{s['lon']}" data-ha="{s['ha']}" data-name="{e(name)}">
    <div class="kopf see-kopf">
      <div class="breite">
        <nav class="pfad" aria-label="Brotkrumen">{pfad_html}</nav>
        <span class="plakette"><i></i> Karpfenangeln {e(wo)}</span>
        <h1>{e(name_h1)}</h1>
        <p>{e(art)} {e('in ' + lage)}. {e(hektar(s['ha']))} Wasser, {e(strecke(s['ufer_m']))} Ufer. Hier siehst du, wie Luftdruck, Wind und Mond gerade stehen – kostenlos und ohne Anmeldung.</p>
      </div>
    </div>

    <section class="lage">
      <div class="breite lage-raster">
        <figure class="bild" id="see-bild" data-karte="{karten_rahmen(s)}">
          {umriss_svg(s)}
          <div class="satkarte" id="satkarte"></div>
          <figcaption id="bild-text">Der gestrichelte Kreis zeigt die Stelle, die am weitesten vom Ufer weg ist: ca. {e(strecke(s['weiteste_m']))}.</figcaption>
          <div class="sat-wahl" id="sat-wahl" hidden>
            <button type="button" class="knopf leer klein" id="sat-knopf" aria-controls="satkarte">Satellitenkarte anzeigen</button>
            <p class="sat-hinweis" id="sat-hinweis" aria-live="polite">Beim Tippen lädt die Karte von Apple. Apple erhält dabei deine IP-Adresse (mehr im <a href="/datenschutz.html#satellitenkarte">Datenschutz</a>).</p>
          </div>
        </figure>

        <div class="jetzt" aria-live="polite">
          <h2>{e(jetzt_titel)}</h2>
          <p class="stand klein" id="stand">Wetter wird geladen …</p>
          <div class="kacheln">
            <article class="kachel" id="k-druck"><h3>Luftdruck</h3><p class="wert">–</p><p class="unter"></p></article>
            <article class="kachel" id="k-wind"><h3>Wind</h3><p class="wert">–</p><p class="unter"></p></article>
            <article class="kachel" id="k-beiss"><h3>Beißindex jetzt</h3><p class="wert">–</p><p class="unter"></p></article>
            <article class="kachel" id="k-wetter"><h3>Wetter</h3><p class="wert">–</p><p class="unter"></p></article>
            <article class="kachel" id="k-sonne"><h3>Sonne</h3><p class="wert">–</p><p class="unter"></p></article>
            <article class="kachel" id="k-mond"><h3>Mond</h3><p class="wert">–</p><p class="unter"></p></article>
          </div>
          <p class="klein erklaerung">Der Beißindex (0 bis 100) schätzt, wie gut Karpfen gerade fressen: aus Luftdruck, Wassertemperatur, Tageszeit, Wind, Wolken und Mond. Eine Faustregel, keine Garantie.</p>
          <p class="pro-hinweis"><a href="#mehr">Mehr in der App mit Pro: Luftdruck-Kurve, beste Beißzeit, Wassertemperatur und Satellitendaten</a></p>
          <noscript><p class="klein">Für die Live-Werte bitte JavaScript einschalten.</p></noscript>
        </div>
      </div>
    </section>

    <section class="fakten">
      <div class="breite schmal">
        <h2>Steckbrief</h2>
        <dl class="steckbrief">
{fakten_html}
        </dl>
      </div>
    </section>
{recht_kurz(land, see=s)}
    <section class="statistik">
      <div class="breite schmal">
        <h2>Fangstatistik aus CarpD</h2>
        <p class="neben">Hier zeigen wir bald, bei welchem Luftdruck, zu welcher Uhrzeit und mit welchem Köder an diesem Gewässer gefangen wurde. Anonym und erst, wenn mindestens 5 verschiedene CarpD-Angler hier Fänge eingetragen haben. Namen und Angelplätze zeigen wir nie.</p>
      </div>
    </section>

{MEHR_KASTEN}
{FANGFOTO_KASTEN}
{nachbarn_abschnitt}
{quellen(mit_wikidata, mit_verein=True)}
  </main>'''
    return rahmen(titel, beschreibung, url, ld, hauptteil, f'{titel_name}: Luftdruck, Wind, Mond und Beißindex', True)


# ---------- Übersichtsseiten: Deutschland, Bundesland, Landkreis ----------

def titel_passend(*kandidaten):
    return next((t for t in kandidaten if len(t) <= 62), kandidaten[-1])


def liste(eintraege):
    return '\n'.join(f'          <li><a href="{e(u)}">{e(n)}</a><span>{e(i)}</span></li>' for n, u, i in eintraege)


def abschnitt(ueberschrift, eintraege):
    return f'''    <section class="nachbarn">
      <div class="breite schmal">
        <h2>{e(ueberschrift)}</h2>
        <ul class="liste">
{liste(eintraege)}
        </ul>
      </div>
    </section>
'''


def see_eintrag(s, mit_land=False):
    wo = s['gemeinde'] or s['kreis'] or s['bundesland']
    if mit_land and s['bundesland'] not in (wo,):
        wo = f"{wo}, {s['bundesland']}"
    return anzeige(s), url_see(s), f"{wo}, {hektar(s['ha'])}"


def uebersicht(titel, beschreibung, pfad_teile, h1, einleitung, abschnitte, zusatz='', suche=False):
    url = DOMAIN + pfad_teile[-1][1]
    pfad_html, pfad_ld = brotkrumen(pfad_teile)
    ld = {'@context': 'https://schema.org', '@graph': [
        {'@type': 'CollectionPage', 'url': url, 'name': titel, 'inLanguage': 'de',
         'isPartOf': {'@type': 'WebSite', 'name': 'CarpD', 'url': DOMAIN + '/'}},
        pfad_ld]}
    pfad_nav = f'<nav class="pfad" aria-label="Brotkrumen">{pfad_html}</nav>' if pfad_html else ''
    hauptteil = f'''  <main>
    <div class="kopf see-kopf">
      <div class="breite">
        {pfad_nav}
        <span class="plakette"><i></i> Seen mit Live-Wetter</span>
        <h1>{e(h1)}</h1>
        <p>{e(einleitung)}</p>
      </div>
    </div>
{SUCHE_ABSCHNITT if suche else ''}
{''.join(abschnitt(u, ein) for u, ein in abschnitte if ein)}{zusatz}
{MEHR_KASTEN}
{FANGFOTO_KASTEN}

{quellen(mit_wetter=False)}
  </main>'''
    return rahmen(titel, beschreibung, url, ld, hauptteil, h1, False, suche)


def kreis_sortierung(kreis):
    return re.sub(r'^(Landkreis|Kreis|Region|Städteregion|Regionalverband) ', '', kreis).lower()


def uebersichten_bauen(auswahl, alle):
    """Schreibt /gewaesser/index.html, …/bundesland/<land>/ und …/kreis/<kreis>/. Gibt die Adressen zurück."""
    adressen = []
    gesamt_land = {}
    for s in alle:
        if zum_angeln(s):
            gesamt_land[s['bundesland']] = gesamt_land.get(s['bundesland'], 0) + 1
    nach_land = {}
    for s in auswahl:
        nach_land.setdefault(s['bundesland'], []).append(s)
    gross = lambda seen, n: sorted(seen, key=lambda s: -s['ha'])[:n]
    spaeter = ' Weitere Seen kommen nach und nach dazu.'

    # Deutschland
    n = len(auswahl)
    laender = [(land, url_land(land), anzahl_seen(len(seen))) for land, seen in sorted(nach_land.items())]
    schreiben(os.path.join(ZIEL, 'index.html'), uebersicht(
        'Karpfenangeln in Deutschland: Seen mit Live-Wetter | CarpD',
        f'{zahl(n)} Seen in Deutschland zum Karpfenangeln: Luftdruck mit Trend, Wind, Mond und Beißindex für jeden See – live und kostenlos. Nach Bundesland und Landkreis sortiert.',
        [('Gewässer', '/gewaesser/')], 'Karpfenangeln in Deutschland',
        f'Für {zahl(n)} Seen zeigen wir, wie Luftdruck, Wind und Mond gerade stehen, dazu den Beißindex für Karpfen und einen '
        f'Steckbrief mit Größe, Ufer und Seen in der Nähe. Kostenlos und ohne Anmeldung. Wähle dein Bundesland oder einen der großen Seen.'
        + (spaeter if n < sum(gesamt_land.values()) else ''),
        [('Bundesländer', laender), ('Die größten Seen', [see_eintrag(s, True) for s in gross(auswahl, 15)])],
        zusatz=f'''
    <section class="recht">
      <div class="breite schmal">
        <h2>Regeln fürs Karpfenangeln</h2>
        <p class="neben">Wie viele Ruten, Nachtangeln, Fischereischein und Mindestmaß für Karpfen: das Landesrecht aller 16 Bundesländer auf einen Blick.</p>
        <p class="recht-link"><a href="{KARPFEN_SEITE}">Alle Bundesländer im Vergleich</a></p>
      </div>
    </section>
''', suche=True))
    adressen.append('/gewaesser/')

    # Bundesländer
    for land, seen in sorted(nach_land.items()):
        nach_kreis = {}
        ohne_kreis = []
        for s in seen:
            (nach_kreis.setdefault(s['kreis'], []) if s['kreis'] else ohne_kreis).append(s)
        kreise = [(k, url_kreis(k), anzahl_seen(len(v))) for k, v in sorted(nach_kreis.items(), key=lambda kv: kreis_sortierung(kv[0]))]
        abschnitte = [('Landkreise und Städte', kreise),
                      (f'Die größten Seen {in_land(land)}', [see_eintrag(s) for s in gross(seen, 15)] if kreise else [])]
        if ohne_kreis:
            abschnitte.append(('Seen' if not kreise else 'Weitere Seen', [see_eintrag(s) for s in gross(ohne_kreis, 500)]))
        mehr_kommt = spaeter if len(seen) < gesamt_land.get(land, 0) else ''
        schreiben(os.path.join(ZIEL, url_land(land).strip('/').split('/', 1)[1], 'index.html'), uebersicht(
            titel_passend(f'Karpfenangeln {in_land(land)}: {anzahl_seen(len(seen))} mit Live-Wetter | CarpD',
                          f'Karpfenangeln {in_land(land)}: {anzahl_seen(len(seen))} mit Live-Wetter',
                          f'Karpfenangeln {in_land(land)}: {anzahl_seen(len(seen))}'),
            f'{anzahl_seen(len(seen))} {in_land(land)} zum Karpfenangeln: Luftdruck mit Trend, Wind, Mond und Beißindex für jeden See – live und kostenlos.'
            + (' Nach Landkreis sortiert.' if kreise else ''),
            [('Gewässer', '/gewaesser/'), (land, url_land(land))], f'Karpfenangeln {in_land(land)}',
            f'{anzahl_seen(len(seen))} {in_land(land)} mit Live-Wetter, Luftdruck-Trend und Beißindex für Karpfen. '
            + ('Wähle deinen Landkreis oder einen der größten Seen.' if kreise else 'Sortiert nach Größe.')
            + (' Weiter unten: Schonzeiten, Mindestmaße und die wichtigsten Regeln aus dem Fischereigesetz.' if regeln_von(land) else '')
            + mehr_kommt,
            abschnitte, recht_voll(land)))
        adressen.append(url_land(land))

        # Landkreise
        for kreis, kseen in nach_kreis.items():
            schreiben(os.path.join(ZIEL, url_kreis(kreis).strip('/').split('/', 1)[1], 'index.html'), uebersicht(
                titel_passend(f'Karpfenangeln {im_kreis(kreis)}: {anzahl_seen(len(kseen))} | CarpD',
                              f'Karpfenangeln {im_kreis(kreis)}: {anzahl_seen(len(kseen))}', f'Karpfenangeln {im_kreis(kreis)}'),
                f'{anzahl_seen(len(kseen))} {im_kreis(kreis)} ({land}) zum Karpfenangeln: Luftdruck mit Trend, Wind, Mond und Beißindex – live und kostenlos.',
                [('Gewässer', '/gewaesser/'), (land, url_land(land)), (kreis, url_kreis(kreis))], f'Karpfenangeln {im_kreis(kreis)}',
                f'{anzahl_seen(len(kseen))} {im_kreis(kreis)} ({land}), sortiert nach Größe. Für jeden See siehst du Live-Wetter, '
                f'Luftdruck-Trend und Beißindex für Karpfen.' + mehr_kommt,
                [(f'Seen {im_kreis(kreis)}', [see_eintrag(s) for s in gross(kseen, 1000)])], recht_kurz(land, see_seite=False)))
            adressen.append(url_kreis(kreis))
    return adressen


def sitemap_schreiben(adressen):
    heute = datetime.date.today().isoformat()
    zeilen = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    zeilen += [f'  <url><loc>{e(DOMAIN + u)}</loc><lastmod>{heute}</lastmod></url>' for u in adressen]
    zeilen.append('</urlset>')
    schreiben(os.path.join(ZIEL, 'sitemap.xml'), '\n'.join(zeilen) + '\n')


# ---------- Bauen ----------

def schreiben(pfad, text):
    os.makedirs(os.path.dirname(pfad), exist_ok=True)
    with open(pfad, 'w') as f:
        f.write(text)


def dateien_kopieren():
    os.makedirs(ZIEL, exist_ok=True)
    for datei in DATEIEN:
        shutil.copy(os.path.join(VORLAGE, datei), os.path.join(ZIEL, datei))


if __name__ == '__main__':
    seen = json.load(open(os.path.join(DATEN, 'seen.json')))
    daten_korrigieren(seen)
    wd_datei = os.path.join(DATEN, 'wikidata.json')
    wd = json.load(open(wd_datei)) if os.path.exists(wd_datei) else {}
    nach_slug = {s['slug']: s for s in seen}

    teil_von, mehrdeutig = gleichnamige_ordnen(seen)

    if sys.argv[1:2] == ['welle']:
        bis = int(sys.argv[2])
        auswahl = [s for s in seen if zum_angeln(s) and welle(s) <= bis and s['slug'] not in teil_von]
        online = {s['slug'] for s in auswahl}
        # /gewaesser/ enthält nur Gebautes (siehe .gitignore) – ganz neu bauen, damit nichts Altes mit hochgeht
        assert ZIEL.endswith('/CarpD-Webseite/gewaesser')
        if os.path.isdir(ZIEL):
            shutil.rmtree(ZIEL)
        dateien_kopieren()
        for s in auswahl:
            schreiben(os.path.join(ZIEL, s['slug'], 'index.html'), seite(s, wd, nach_slug, online, teil_von, mehrdeutig))
        hubs = uebersichten_bauen(auswahl, [s for s in seen if s['slug'] not in teil_von])
        hubs.append(karpfen_seite())
        sitemap_schreiben(hubs + [url_see(s) for s in sorted(auswahl, key=lambda s: s['slug'])])
        suche_schreiben(auswahl)
        print(f'Welle bis {bis}: {len(auswahl)} Seen, {len(hubs)} Übersichtsseiten, Sitemap mit {len(hubs) + len(auswahl)} Adressen')
    else:
        wahl = set(sys.argv[1:] or BEISPIELE)
        dateien_kopieren()
        online = {s['slug'] for s in seen if zum_angeln(s) and s['slug'] not in teil_von}
        fertig = 0
        for s in seen:
            if s['osm'] in wahl or s['slug'] in wahl:
                schreiben(os.path.join(ZIEL, s['slug'], 'index.html'), seite(s, wd, nach_slug, online, teil_von, mehrdeutig))
                fertig += 1
                print('→', url_see(s), '|', faelle_see(s))
        print(fertig, 'Seite(n) gebaut')
