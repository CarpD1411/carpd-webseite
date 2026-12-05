# CarpD-Gewässerseiten, Schritt C: aus seen.json (+ wikidata.json) die HTML-Seiten bauen (05.12.2026).
# Eine Seite pro See: ~/CarpD-Webseite/gewaesser/<adresse>/index.html
# Gemeinsame Dateien (einmal für alle Seiten, im Browser zwischengespeichert): /seite.css, /gewaesser/see.css,
# /gewaesser/see.js, /gewaesser/suncalc.js. Live-Werte (Wetter, Luftdruck, Beißindex, Mond) lädt see.js beim Öffnen.
# Bearbeitet werden see.css/see.js in werkzeug/gewaesser/vorlage/ – seiten.py kopiert sie nach /gewaesser/.
# Der Ordner /gewaesser/ ist nur gebaut (steht in .gitignore), damit hochladen.sh ihn nicht aus Versehen hochlädt.
# Aufruf: python3 -I seiten.py                 → die 3 Beispielseiten
#         python3 -I seiten.py r2334933 …      → bestimmte Seen (OSM-Kennung) oder Adressen

import html, json, math, os, re, sys

DATEN = os.path.expanduser('~/CarpD-Gewaesserdaten/seiten')
WEB = os.path.expanduser('~/CarpD-Webseite')
DOMAIN = 'https://carpd.de'
BEISPIELE = ['r2334933', 'r1348735', 'r387679']   # Max-Eyth-See, Großer Brombachsee, Pleidelsheimer Baggersee

e = lambda t: html.escape(str(t), quote=True)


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
            ('rhein', 'm'), ('pfuhl', 'm'), ('tümpel', 'm'), ('weiherl', 'm')]
EIGENSCHAFT = ['groß', 'gross', 'klein', 'ober', 'unter', 'mittler', 'hinter', 'vorder', 'äußer', 'inner', 'alt', 'neu',
               'lang', 'krumm', 'tief', 'schwarz', 'weiß', 'weiss', 'rot', 'grün', 'blau', 'hoh', 'breit', 'schmal',
               'tot', 'heilig', 'still', 'faul', 'flach', 'kalt', 'warm', 'rund', 'gelb', 'braun', 'hell', 'dunkl',
               'schön', 'wild', 'kurz', 'klar', 'trüb', 'eng', 'weit', 'kahl']
NOM_ENDUNG = {'m': 'er', 'f': 'e', 'n': 'es'}


def faelle(name):
    """{'nom': 'der Große Brombachsee', 'dat': 'am Großen Brombachsee', 'akk': 'den …'} oder None, wenn unklar."""
    teile = name.split()
    rest = list(teile)
    while rest and re.fullmatch(r'[IVX]+|\d+[a-z]?|\(.*\)|[A-Z]', rest[-1]):
        rest.pop()
    if not rest or any('(' in t or ')' in t for t in rest):
        return None
    if len(rest) > 1 and rest[0].lower() in VORNE:
        kopf, adj = rest[0].lower(), []
    else:
        kopf, adj = rest[-1].lower(), rest[:-1]
    geschlecht = next((g for endung, g in ENDUNGEN if kopf.endswith(endung)), None)
    if not geschlecht:
        return None

    def gebeugt(endung_neu):
        neu = []
        for i, t in enumerate(teile):
            if i < len(adj):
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


# ---------- Bild: Umriss mit Maßstab und weitester Stelle ----------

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
        <title id="umriss-titel">Umriss: {e(s['name'])}, {e(hektar(s['ha']))}, mit Maßstab {e(text_m)}</title>
        <path class="wasser" d="{pfad}"/>
        <circle class="weit" cx="0" cy="0" r="{r}"/>
        <circle class="punkt" cx="0" cy="0" r="{max(w, h) * 0.012:.1f}"/>
        <g class="massstab"><line x1="{mx}" y1="{my:.0f}" x2="{mx + laenge}" y2="{my:.0f}"/><text x="{mx}" y="{my + schrift * 1.4:.0f}" font-size="{schrift:.0f}">{e(text_m)}</text></g>
        <text class="nord" x="{x1 + rand * 0.4:.0f}" y="{-(y1) - rand * 0.1:.0f}" font-size="{schrift * 1.2:.0f}" text-anchor="middle">N</text>
      </svg>'''


def zahl_svg(v):
    return f'{v:.0f}'


# ---------- Seite ----------

def seite(s, wd):
    name, ort, kreis, land = s['name'], s['gemeinde'], s['kreis'], s['bundesland']
    f = faelle(name)
    art = gewaesserart(s)
    url = f"{DOMAIN}/gewaesser/{s['slug']}/"
    ort_klammer = f' ({ort})' if ort and ort.lower()[:5] not in name.lower() else ''
    # Titel: so viel wie in ~60 Zeichen passt
    for t in (f'{name}{ort_klammer}: Karpfenangeln, Luftdruck & Beißindex | CarpD',
              f'{name}{ort_klammer}: Karpfenangeln, Luftdruck & Beißindex',
              f'{name}{ort_klammer}: Karpfenangeln & Luftdruck', f'{name}{ort_klammer} – Karpfenangeln', f'{name}{ort_klammer}'):
        if len(t) <= 62:
            break
    titel = t
    lage = ', '.join(x for x in (ort, kreis if kreis and kreis != ort else '', land) if x)
    wo = f'in {ort}' if ort else f'in {land}'
    beschreibung = (f"Karpfenangeln {f['dat']} {wo}" if f else f'{name} {wo}') + \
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

    nachbarn_html = '\n'.join(
        f'          <li><a href="/gewaesser/{e(n["slug"])}/">{e(n["name"])}</a><span>{e(zahl(n["km"], 1))} km {e(n["richtung"])}, {e(hektar(n["ha"]))}</span></li>'
        for n in s['nachbarn'][:8])
    bl_slug, kr_slug = slug_einfach(land), slug_einfach(kreis)

    typ_schema = {'Stausee': 'Reservoir', 'Talsperre': 'Reservoir', 'Teich': 'Pond', 'Weiher': 'Pond'}.get(art, 'LakeBodyOfWater')
    gleich = [f"https://www.wikidata.org/wiki/{s['tags']['wikidata']}"] if s['tags'].get('wikidata') else []
    if wiki.startswith('de:'):
        gleich.append('https://de.wikipedia.org/wiki/' + wiki[3:].replace(' ', '_'))
    pfad_teile = [('Gewässer', f'{DOMAIN}/gewaesser/'), (land, f'{DOMAIN}/gewaesser/bundesland/{bl_slug}/')]
    if kreis:
        pfad_teile.append((kreis, f'{DOMAIN}/gewaesser/kreis/{kr_slug}/'))
    pfad_teile.append((name, url))
    ld = {'@context': 'https://schema.org', '@graph': [
        {'@type': typ_schema, '@id': url + '#see', 'name': name, 'url': url,
         'geo': {'@type': 'GeoCoordinates', 'latitude': s['lat'], 'longitude': s['lon']},
         'containedInPlace': {'@type': 'AdministrativeArea', 'name': lage},
         **({'sameAs': gleich} if gleich else {})},
        {'@type': 'WebPage', 'url': url, 'name': titel, 'inLanguage': 'de', 'about': {'@id': url + '#see'},
         'isPartOf': {'@type': 'WebSite', 'name': 'CarpD', 'url': DOMAIN + '/'}},
        {'@type': 'BreadcrumbList', 'itemListElement': [
            {'@type': 'ListItem', 'position': i + 1, 'name': n, 'item': u} for i, (n, u) in enumerate(pfad_teile)]},
    ]}
    pfad_html = ' <span aria-hidden="true">›</span> '.join(
        f'<a href="{e(u.replace(DOMAIN, ""))}">{e(n)}</a>' for n, u in pfad_teile[:-1])

    jetzt_titel = f"Jetzt {f['dat']}" if f else 'Jetzt am Wasser'
    return f'''<!DOCTYPE html>
<html lang="de">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{e(titel)}</title>
  <meta name="description" content="{e(beschreibung)}">
  <link rel="canonical" href="{url}">
  <meta property="og:title" content="{e(name)}{e(ort_klammer)}: Luftdruck, Wind, Mond und Beißindex">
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
  <link rel="stylesheet" href="/gewaesser/see.css">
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
        <a class="knopf klein" href="/?kanal=gewaesser#test">Testangler werden</a>
      </nav>
    </div>
  </header>

  <main id="see" data-lat="{s['lat']}" data-lon="{s['lon']}" data-ha="{s['ha']}" data-name="{e(name)}">
    <div class="kopf see-kopf">
      <div class="breite">
        <nav class="pfad" aria-label="Brotkrumen">{pfad_html}</nav>
        <span class="plakette"><i></i> Karpfenangeln {e(wo)}</span>
        <h1>{e(name)}</h1>
        <p>{e(art)} {e('in ' + lage)}. {e(hektar(s['ha']))} Wasser, {e(strecke(s['ufer_m']))} Ufer. Hier siehst du, wie Luftdruck, Wind und Mond gerade stehen – kostenlos und ohne Anmeldung.</p>
      </div>
    </div>

    <section class="lage">
      <div class="breite lage-raster">
        <figure class="bild">
          {umriss_svg(s)}
          <figcaption>Der gestrichelte Kreis zeigt die Stelle, die am weitesten vom Ufer weg ist: ca. {e(strecke(s['weiteste_m']))}.</figcaption>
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
          <p class="pro-hinweis"><a href="#mehr">Mehr in der App mit Pro: Luftdruck-Kurve, beste Beißzeit, Wassertemperatur und Satellit</a></p>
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

    <section class="statistik">
      <div class="breite schmal">
        <h2>Fangstatistik aus CarpD</h2>
        <p class="neben">Hier zeigen wir bald, bei welchem Luftdruck, zu welcher Uhrzeit und mit welchem Köder an diesem Gewässer gefangen wurde. Anonym und erst, wenn mindestens 5 verschiedene CarpD-Angler hier Fänge eingetragen haben. Namen und Angelplätze zeigen wir nie.</p>
      </div>
    </section>

    <section class="mehr" id="mehr">
      <div class="breite schmal">
        <div class="aufruf">
          <h2>Mehr in der App</h2>
          <p class="neben">Mit CarpD trägst du am Wasser Bisse und Fänge in Sekunden ein, Wetter und Luftdruck speichert die App automatisch dazu. Das und die Werte oben sind kostenlos. Mit Pro siehst du für jeden See außerdem:</p>
          <ul class="schloss">
            <li>Luftdruck-Kurve über 3 Tage und die Vorhersage</li>
            <li>Die beste Beißzeit der nächsten Tage</li>
            <li>Wassertemperatur (geschätzt) und ob der Wind auf dein Ufer drückt</li>
            <li>Wasser vom Satelliten: Trübung und Algen</li>
            <li>Wetter für 14 Tage</li>
          </ul>
          <p class="neben">CarpD kommt am 01.03.2027 für iPhone und Android. Als Testangler nutzt du schon jetzt alles kostenlos.</p>
          <a class="knopf" href="/?kanal=gewaesser#test">Testangler werden</a>
        </div>
      </div>
    </section>

    <section class="nachbarn">
      <div class="breite schmal">
        <h2>Seen in der Nähe</h2>
        <ul class="liste">
{nachbarn_html}
        </ul>
      </div>
    </section>

    <section class="quellen">
      <div class="breite schmal">
        <p class="hinweis">Angaben ohne Gewähr – es gilt der Erlaubnisschein. Ob und wo du hier angeln darfst, regeln Verein, Pächter oder Behörde vor Ort.</p>
        <p class="klein">Gewässerdaten © <a href="https://www.openstreetmap.org/copyright">OpenStreetMap-Mitwirkende</a>. Wetter: <a href="https://open-meteo.com/">Open-Meteo.com</a>.{' Weitere Angaben: <a href="https://www.wikidata.org/">Wikidata</a>.' if mit_wikidata else ''} Sonne und Mond: berechnet.</p>
      </div>
    </section>
  </main>

  <footer>
    <div class="breite">
      <span><strong style="color:var(--text)">Tight Lines!</strong> · <a href="/">Startseite</a> · <a href="/funktionen.html">Funktionen</a> · <a href="/preise.html">Kostenlos &amp; Pro</a></span>
      <span><a href="/hilfe/">Hilfe &amp; FAQ</a> · <a href="/impressum.html">Impressum</a> · <a href="/datenschutz.html">Datenschutz</a> · <a href="/nutzungsbedingungen.html">Nutzungsbedingungen</a></span>
    </div>
  </footer>
  <script src="/rotlicht.js"></script>
  <script type="module" src="/gewaesser/see.js"></script>
  <script src="/zaehler.js" defer></script>
</body>
</html>
'''


def slug_einfach(text):
    import unicodedata
    t = (text or '').lower()
    for a, b in (('ä', 'ae'), ('ö', 'oe'), ('ü', 'ue'), ('ß', 'ss')):
        t = t.replace(a, b)
    t = unicodedata.normalize('NFKD', t).encode('ascii', 'ignore').decode()
    return re.sub(r'[^a-z0-9]+', '-', t).strip('-')


if __name__ == '__main__':
    seen = json.load(open(os.path.join(DATEN, 'seen.json')))
    wd_datei = os.path.join(DATEN, 'wikidata.json')
    wd = json.load(open(wd_datei)) if os.path.exists(wd_datei) else {}
    wahl = set(sys.argv[1:] or BEISPIELE)
    # Gemeinsame Dateien aus werkzeug/gewaesser/vorlage/ dazulegen (dort wird an ihnen gearbeitet)
    import shutil
    os.makedirs(os.path.join(WEB, 'gewaesser'), exist_ok=True)
    for datei in ('see.css', 'see.js', 'suncalc.js'):
        shutil.copy(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'vorlage', datei), os.path.join(WEB, 'gewaesser', datei))
    fertig = 0
    for s in seen:
        if s['osm'] in wahl or s['slug'] in wahl:
            ordner = os.path.join(WEB, 'gewaesser', s['slug'])
            os.makedirs(ordner, exist_ok=True)
            with open(os.path.join(ordner, 'index.html'), 'w') as f:
                f.write(seite(s, wd))
            fertig += 1
            print('→', f"/gewaesser/{s['slug']}/", '|', faelle(s['name']))
    print(fertig, 'Seite(n) gebaut')
