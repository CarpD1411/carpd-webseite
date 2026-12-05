# CarpD-Gewässerseiten, Schritt A: Daten für jede Seite berechnen (05.12.2026).
#
# Liest unsere OpenStreetMap-Auszüge (~/CarpD-Gewaesserdaten, kein Overpass) und schreibt
# ~/CarpD-Gewaesserdaten/seiten/seen.json mit allen benannten stehenden Gewässern in Deutschland ab 2 ha:
#   Name, Typ, Fläche, Uferlänge, Länge × Breite, weiteste Stelle vom Ufer, Inseln, Umriss (vereinfacht),
#   Gemeinde / Landkreis / Bundesland, Nachbarseen, Adresse (slug) der Seite.
#
# Vorher einmal die Verwaltungsgrenzen ausschneiden (dauert ca. 20 s):
#   osmium tags-filter ~/CarpD-Gewaesserdaten/germany.osm.pbf r/boundary=administrative -o admin1.osm.pbf
#   osmium tags-filter admin1.osm.pbf r/admin_level=4,6,8 -o admin.osm.pbf
#   osmium export admin.osm.pbf -f geojsonseq --geometry-types=polygon -a type,id -o admin.geojsonseq
# Aufruf: python3 -I daten.py <pfad/zu/admin.geojsonseq>

import json, math, os, re, sys, unicodedata, collections

DATEN = os.path.expanduser('~/CarpD-Gewaesserdaten')
QUELLE = os.path.join(DATEN, 'germany.geojsonseq')
ZIEL = os.path.join(DATEN, 'seiten', 'seen.json')
MIN_HA = 2.0
# Keine stehenden Gewässer (Flüsse, Kanäle, Gräben, Klärbecken, Häfen, Schleusen …)
OHNE_TYP = {'river', 'canal', 'stream', 'ditch', 'drain', 'wastewater', 'basin', 'moat', 'fountain',
            'harbour', 'lock', 'fish_pass', 'stream_pool', 'lagoon', 'tidal'}
KUESTE = re.compile(r'bodden|küstengewässer|\bhaff\b|förde|\bwiek\b|\bnoor\b|\bbucht\b|\bmeerbusen', re.I)
BUNDESLAENDER = {'Baden-Württemberg', 'Bayern', 'Berlin', 'Brandenburg', 'Bremen', 'Hamburg', 'Hessen',
                 'Mecklenburg-Vorpommern', 'Niedersachsen', 'Nordrhein-Westfalen', 'Rheinland-Pfalz', 'Saarland',
                 'Sachsen', 'Sachsen-Anhalt', 'Schleswig-Holstein', 'Thüringen'}


# ---------- Hilfen: Adresse (slug), Projektion, Geometrie ----------

def slug(text):
    t = text.lower()
    for a, b in (('ä', 'ae'), ('ö', 'oe'), ('ü', 'ue'), ('ß', 'ss')):
        t = t.replace(a, b)
    t = unicodedata.normalize('NFKD', t).encode('ascii', 'ignore').decode()
    return re.sub(r'[^a-z0-9]+', '-', t).strip('-')


class Projektion:
    """Längen-/Breitengrad → Meter rund um einen Mittelpunkt (für kleine Flächen genau genug)."""
    def __init__(self, lon0, lat0):
        self.lon0, self.lat0 = lon0, lat0
        self.kx = 111320.0 * math.cos(math.radians(lat0))
        self.ky = 110574.0

    def hin(self, p):
        return ((p[0] - self.lon0) * self.kx, (p[1] - self.lat0) * self.ky)

    def zurueck(self, x, y):
        return (self.lon0 + x / self.kx, self.lat0 + y / self.ky)


def flaeche(r):
    return abs(sum(x1 * y2 - x2 * y1 for (x1, y1), (x2, y2) in zip(r, r[1:] + r[:1]))) / 2


def laenge(r):
    return sum(math.hypot(x2 - x1, y2 - y1) for (x1, y1), (x2, y2) in zip(r, r[1:]))


def huelle(punkte):
    """Konvexe Hülle (monotone chain)."""
    p = sorted(set(punkte))
    if len(p) < 3:
        return p
    def kreuz(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    unten, oben = [], []
    for q in p:
        while len(unten) >= 2 and kreuz(unten[-2], unten[-1], q) <= 0:
            unten.pop()
        unten.append(q)
    for q in reversed(p):
        while len(oben) >= 2 and kreuz(oben[-2], oben[-1], q) <= 0:
            oben.pop()
        oben.append(q)
    return unten[:-1] + oben[:-1]


def vereinfachen(r, toleranz):
    """Douglas-Peucker (ohne Rekursion), Ring bleibt geschlossen."""
    if len(r) < 4:
        return r
    behalten = [False] * len(r)
    behalten[0] = behalten[-1] = True
    stapel = [(0, len(r) - 1)]
    while stapel:
        a, b = stapel.pop()
        (x1, y1), (x2, y2) = r[a], r[b]
        dx, dy = x2 - x1, y2 - y1
        l2 = dx * dx + dy * dy
        best, idx = -1.0, -1
        for i in range(a + 1, b):
            x, y = r[i]
            if l2 == 0:
                d = math.hypot(x - x1, y - y1)
            else:
                t = max(0.0, min(1.0, ((x - x1) * dx + (y - y1) * dy) / l2))
                d = math.hypot(x - (x1 + t * dx), y - (y1 + t * dy))
            if d > best:
                best, idx = d, i
        if best > toleranz and idx > 0:
            behalten[idx] = True
            stapel.append((a, idx))
            stapel.append((idx, b))
    return [p for p, k in zip(r, behalten) if k]


def im_ring(x, y, r):
    drin = False
    j = len(r) - 1
    for i in range(len(r)):
        xi, yi = r[i]
        xj, yj = r[j]
        if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi) + xi:
            drin = not drin
        j = i
    return drin


def im_polygon(x, y, poly):
    return im_ring(x, y, poly[0]) and not any(im_ring(x, y, h) for h in poly[1:])


def abstand_zum_rand(x, y, polys):
    """Abstand eines Punkts zum nächsten Ufer (negativ, wenn außerhalb)."""
    drin = any(im_polygon(x, y, p) for p in polys)
    best = float('inf')
    for poly in polys:
        for r in poly:
            for (x1, y1), (x2, y2) in zip(r, r[1:]):
                dx, dy = x2 - x1, y2 - y1
                l2 = dx * dx + dy * dy
                t = 0.0 if l2 == 0 else max(0.0, min(1.0, ((x - x1) * dx + (y - y1) * dy) / l2))
                d = math.hypot(x - (x1 + t * dx), y - (y1 + t * dy))
                if d < best:
                    best = d
    return best if drin else -best


def weiteste_stelle(polys, genauigkeit):
    """Punkt im Wasser, der am weitesten vom Ufer weg ist (Polylabel-Verfahren, vereinfacht)."""
    xs = [x for p in polys for x, _ in p[0]]
    ys = [y for p in polys for _, y in p[0]]
    x0, y0, x1, y1 = min(xs), min(ys), max(xs), max(ys)
    zelle = min(x1 - x0, y1 - y0)
    if zelle <= 0:
        return (x0, y0, 0.0)
    h = zelle / 2
    import heapq
    zellen = []
    def neu(cx, cy, h):
        d = abstand_zum_rand(cx, cy, polys)
        return (-(d + h * math.sqrt(2)), cx, cy, h, d)
    x = x0
    while x < x1:
        y = y0
        while y < y1:
            heapq.heappush(zellen, neu(x + h, y + h, h))
            y += zelle
        x += zelle
    # Startwert: Mittelpunkt der Fläche (Schwerpunkt des größten Rings)
    gross = max(polys, key=lambda p: flaeche(p[0]))[0]
    cx = sum(x for x, _ in gross) / len(gross)
    cy = sum(y for _, y in gross) / len(gross)
    best = (cx, cy, abstand_zum_rand(cx, cy, polys))
    schritte = 0
    while zellen and schritte < 1500:
        schritte += 1
        _, cx, cy, h, d = heapq.heappop(zellen)
        if d > best[2]:
            best = (cx, cy, d)
        if d + h * math.sqrt(2) - best[2] <= genauigkeit:
            continue
        h /= 2
        for ax, ay in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
            heapq.heappush(zellen, neu(cx + ax * h, cy + ay * h, h))
    return best


def entfernung_km(a, b):
    """Luftlinie zwischen (lat, lon)-Punkten in km."""
    la1, lo1, la2, lo2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    h = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return 2 * 6371.0 * math.asin(math.sqrt(h))


def richtung(a, b):
    """Himmelsrichtung von a nach b (deutsch)."""
    dy = b[0] - a[0]
    dx = (b[1] - a[1]) * math.cos(math.radians(a[0]))
    winkel = (math.degrees(math.atan2(dx, dy)) + 360) % 360
    return ['nördlich', 'nordöstlich', 'östlich', 'südöstlich', 'südlich', 'südwestlich', 'westlich', 'nordwestlich'][int((winkel + 22.5) // 45) % 8]


# ---------- 1) Seen aus dem Deutschland-Auszug ----------

def seen_lesen():
    seen = []
    with open(QUELLE, 'rb') as f:
        for zeile in f:
            if b'"natural":"water"' not in zeile:
                continue
            try:
                o = json.loads(zeile.lstrip(b'\x1e'))
            except ValueError:
                continue
            p, g = o['properties'], o['geometry']
            name = (p.get('name') or '').strip()
            if not name or g['type'] not in ('Polygon', 'MultiPolygon'):
                continue
            typ = p.get('water', '')
            if typ in OHNE_TYP or p.get('intermittent') == 'yes' or p.get('salt') == 'yes':
                continue
            if KUESTE.search(name):          # Bodden, Haff, Förde … sind nichts für Karpfen
                continue
            polys_ll = g['coordinates'] if g['type'] == 'MultiPolygon' else [g['coordinates']]
            r0 = polys_ll[0][0]
            proj = Projektion(sum(q[0] for q in r0) / len(r0), sum(q[1] for q in r0) / len(r0))
            polys = [[[proj.hin(q) for q in r] for r in poly] for poly in polys_ll]
            m2 = sum(flaeche(poly[0]) - sum(flaeche(h) for h in poly[1:]) for poly in polys)
            if m2 < MIN_HA * 1e4:
                continue
            seen.append(see_berechnen(p, typ, name, polys, proj))
            if len(seen) % 1000 == 0:
                print(len(seen), 'Seen …', flush=True)
    return seen


def see_berechnen(p, typ, name, polys, proj):
    m2 = sum(flaeche(poly[0]) - sum(flaeche(h) for h in poly[1:]) for poly in polys)
    ufer = sum(laenge(poly[0]) for poly in polys)
    inseln = sum(len(poly) - 1 for poly in polys)
    # Länge = größter Abstand zweier Uferpunkte, Breite = Ausdehnung quer dazu
    h = huelle([q for poly in polys for q in poly[0]])
    lang, a, b = 0.0, h[0], h[0]
    for i in range(len(h)):
        for j in range(i + 1, len(h)):
            d = math.hypot(h[j][0] - h[i][0], h[j][1] - h[i][1])
            if d > lang:
                lang, a, b = d, h[i], h[j]
    if lang > 0:
        nx, ny = -(b[1] - a[1]) / lang, (b[0] - a[0]) / lang
        quer = [q[0] * nx + q[1] * ny for q in h]
        breit = max(quer) - min(quer)
    else:
        breit = 0.0
    # Weiteste Stelle vom Ufer (auf vereinfachtem Umriss gerechnet, sonst dauert es bei großen Seen zu lange)
    tol = max(lang / 600, 0.5)
    einfach = [[vereinfachen(r, tol) for r in poly] for poly in polys]
    einfach = [[r for r in poly if len(r) >= 4] for poly in einfach]
    einfach = [poly for poly in einfach if poly] or polys
    wx, wy, wd = weiteste_stelle(einfach, max(lang / 300, 1.0))
    lon, lat = proj.zurueck(wx, wy)
    # Umriss fürs Bild: in Metern relativ zur weitesten Stelle, auf ganze Meter (große Seen gröber)
    tol_bild = max(lang / 500, 1.0)
    umriss = []
    for poly in polys:
        ringe = []
        for r in poly:
            v = vereinfachen(r, tol_bild)
            if len(v) >= 4 and flaeche(v) > (lang / 200) ** 2:
                ringe.append([[round(x - wx), round(y - wy)] for x, y in v])
        if ringe and len(ringe[0]) >= 4:
            umriss.append(ringe)
    tags = {k: v for k, v in p.items() if not k.startswith('@') and k in
            ('wikidata', 'wikipedia', 'ele', 'depth', 'alt_name', 'loc_name', 'fishing', 'access', 'operator', 'website', 'reservoir_type', 'boat', 'swimming')}
    return {
        'osm': f"{p['@type'][0]}{p['@id']}", 'name': name, 'typ': typ,
        'ha': round(m2 / 1e4, 1), 'ufer_m': round(ufer), 'laenge_m': round(lang), 'breite_m': round(breit),
        'weiteste_m': round(wd), 'inseln': inseln, 'lat': round(lat, 5), 'lon': round(lon, 5),
        'umriss': umriss, 'tags': tags,
    }


# ---------- 2) Gemeinde, Landkreis, Bundesland ----------

def verwaltung_zuordnen(seen, admin_datei):
    raster = collections.defaultdict(list)          # 0,1°-Raster → Seen darin
    for i, s in enumerate(seen):
        raster[(int(s['lon'] * 10), int(s['lat'] * 10))].append(i)
    with open(admin_datei, 'rb') as f:
        for zeile in f:
            o = json.loads(zeile.lstrip(b'\x1e'))
            p, g = o['properties'], o['geometry']
            stufe = p.get('admin_level')
            if stufe not in ('4', '6', '8') or not p.get('name'):
                continue
            if stufe == '4' and p['name'] not in BUNDESLAENDER:
                continue
            polys = g['coordinates'] if g['type'] == 'MultiPolygon' else [g['coordinates']]
            xs = [q[0] for poly in polys for q in poly[0]]
            ys = [q[1] for poly in polys for q in poly[0]]
            x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
            for cx in range(int(x0 * 10) - 1, int(x1 * 10) + 1):
                for cy in range(int(y0 * 10) - 1, int(y1 * 10) + 1):
                    for i in raster.get((cx, cy), ()):
                        s = seen[i]
                        if x0 <= s['lon'] <= x1 and y0 <= s['lat'] <= y1 and any(im_polygon(s['lon'], s['lat'], poly) for poly in polys):
                            s.setdefault('verwaltung', {})[stufe] = p['name']


# ---------- 3) Adressen, Nachbarn, Doppelte ----------

def kreis_name(k):
    return k or ''


def adressen_vergeben(seen):
    vergeben = collections.Counter()
    for s in seen:
        v = s.get('verwaltung', {})
        s['bundesland'] = v.get('4', '')
        s['kreis'] = v.get('6', '')
        s['gemeinde'] = v.get('8') or (s['kreis'] if s['kreis'] and not re.search(r'kreis|region', s['kreis'], re.I) else '')
        s.pop('verwaltung', None)
        basis = slug(s['name'])
        ort = slug(s['gemeinde']) if s['gemeinde'] else ''
        # Ort anhängen, außer er steckt schon im Namen („Pleidelsheimer Baggersee“)
        if ort and ort[:max(5, len(ort) - 2)] not in basis:
            basis = f'{basis}-{ort}'
        s['slug'] = basis
        vergeben[basis] += 1
    zweite = collections.Counter()
    for s in sorted(seen, key=lambda s: -s['ha']):
        if vergeben[s['slug']] > 1:
            zweite[s['slug']] += 1
            if zweite[s['slug']] > 1:
                s['slug'] = f"{s['slug']}-{zweite[s['slug']]}"


def nachbarn_finden(seen, anzahl=8, max_km=30):
    raster = collections.defaultdict(list)
    for i, s in enumerate(seen):
        raster[(int(s['lon'] * 4), int(s['lat'] * 4))].append(i)
    for s in seen:
        kandidaten = []
        cx, cy = int(s['lon'] * 4), int(s['lat'] * 4)
        for dx in range(-3, 4):
            for dy in range(-2, 3):
                for j in raster.get((cx + dx, cy + dy), ()):
                    t = seen[j]
                    if t is s:
                        continue
                    d = entfernung_km((s['lat'], s['lon']), (t['lat'], t['lon']))
                    if d <= max_km:
                        kandidaten.append((d, j))
        kandidaten.sort()
        s['nachbarn'] = [{'slug': seen[j]['slug'], 'name': seen[j]['name'], 'ha': seen[j]['ha'],
                          'km': round(d, 1), 'richtung': richtung((s['lat'], s['lon']), (seen[j]['lat'], seen[j]['lon']))}
                         for d, j in kandidaten[:anzahl]]


def doppelte_entfernen(seen):
    """Gleicher Name und weniger als 300 m auseinander → nur den größeren behalten."""
    seen.sort(key=lambda s: -s['ha'])
    behalten = []
    nach_name = collections.defaultdict(list)
    for s in seen:
        if any(entfernung_km((s['lat'], s['lon']), (t['lat'], t['lon'])) < 0.3 for t in nach_name[s['name']]):
            continue
        nach_name[s['name']].append(s)
        behalten.append(s)
    return behalten


if __name__ == '__main__':
    admin = sys.argv[1] if len(sys.argv) > 1 else os.path.join(DATEN, 'seiten', 'admin.geojsonseq')
    seen = seen_lesen()
    print(len(seen), 'Seen ab', MIN_HA, 'ha gelesen', flush=True)
    seen = doppelte_entfernen(seen)
    verwaltung_zuordnen(seen, admin)
    vorher = len(seen)
    seen = [s for s in seen if s.get('verwaltung', {}).get('4')]          # nur Seen in Deutschland
    print(vorher - len(seen), 'Seen außerhalb Deutschlands weggelassen', flush=True)
    adressen_vergeben(seen)
    nachbarn_finden(seen)
    os.makedirs(os.path.dirname(ZIEL), exist_ok=True)
    with open(ZIEL, 'w') as f:
        json.dump(seen, f, ensure_ascii=False, separators=(',', ':'))
    print(len(seen), 'Seen gespeichert →', ZIEL)
