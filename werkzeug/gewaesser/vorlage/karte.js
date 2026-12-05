// CarpD-Gewässerseiten: Satellitenkarte (Apple MapKit JS) im Kasten des Umrisses.
// Datenschutz: Die Seite lädt NICHTS von Apple, bis jemand auf „Satellitenkarte anzeigen“ tippt (zwei Klicks,
// siehe /datenschutz.html#satellitenkarte). Die Wahl wird nicht gemerkt – kein Cookie, nichts auf dem Gerät.
// Ablauf nach dem Tippen:
//   1. Schlüssel von unserer Funktion „karten-token“ (Supabase, supabase/functions/karten-token im App-Ordner)
//   2. MapKit JS von Apple laden, nur die Grundkarte (Bibliothek „map“), mit dem Schlüssel starten
//   3. Satellitenbild mit dem Ausschnitt aus data-karte (Süd,West,Nord,Ost; gebaut von seiten.py karten_rahmen)
// Der Schlüssel gilt bei Apple nur für carpd.de – in der Vorschau auf dem Mac kommt deshalb der Fehler-Hinweis.
(function () {
  'use strict';
  var TOKEN = 'https://pajfamucnxdhnhrekykr.supabase.co/functions/v1/karten-token';
  var MAPKIT = 'https://cdn.apple-mapkit.com/mk/6/mapkit.core.js';   // Hauptversion 6 fest, kleine Updates automatisch
  var FEHLER = 'Die Satellitenkarte lässt sich gerade nicht laden. Versuch es später noch einmal.';

  var bild = document.getElementById('see-bild');
  var wahl = document.getElementById('sat-wahl');
  if (!bild || !wahl || !bild.dataset.karte) return;
  var knopf = document.getElementById('sat-knopf');
  var hinweis = document.getElementById('sat-hinweis');
  var text = document.getElementById('bild-text');
  var box = document.getElementById('satkarte');
  var umriss = bild.querySelector('.umriss');
  var umrissText = text ? text.textContent : '';
  var hinweisHtml = hinweis.innerHTML;
  var karte = null;
  var laedt = false;

  function anzeigen(satellit) {
    if (satellit && umriss) {
      // gleiche Höhe wie der Umriss, damit die Seite nicht springt
      var hoehe = umriss.getBoundingClientRect().height;
      box.style.height = Math.round(Math.max(280, Math.min(480, hoehe || 360))) + 'px';
    }
    bild.classList.toggle('mit-satellit', satellit);
    knopf.textContent = satellit ? 'Umriss anzeigen' : 'Satellitenkarte anzeigen';
    if (text) text.textContent = satellit ? 'Satellitenbild von Apple Karten. Verschieben und zoomen geht mit den Fingern.' : umrissText;
    hinweis.hidden = satellit;
  }

  function fehler() {
    laedt = false;
    karte = null;
    box.innerHTML = '';
    anzeigen(false);
    knopf.disabled = false;
    hinweis.textContent = FEHLER;
  }

  function schluesselHolen() {
    var abbruch = typeof AbortController === 'function' ? new AbortController() : null;
    var uhr = setTimeout(function () { if (abbruch) abbruch.abort(); }, 12000);
    return fetch(TOKEN, abbruch ? { signal: abbruch.signal } : {})
      .then(function (antwort) {
        if (!antwort.ok) throw new Error('Schlüssel: ' + antwort.status);
        return antwort.text();
      })
      .then(function (schluessel) {
        clearTimeout(uhr);
        if (!schluessel || schluessel.length < 20) throw new Error('Schlüssel leer');
        return schluessel.trim();
      }, function (f) { clearTimeout(uhr); throw f; });
  }

  function mapkitLaden() {
    return new Promise(function (fertig, abgebrochen) {
      if (window.mapkit && window.mapkit.Map) return fertig();
      var uhr = setTimeout(function () { abgebrochen(new Error('MapKit: Zeit')); }, 20000);
      window.carpdKarteBereit = function () {
        clearTimeout(uhr);
        if (window.mapkit && window.mapkit.Map) fertig(); else abgebrochen(new Error('MapKit: Bibliothek'));
      };
      var skript = document.createElement('script');
      skript.src = MAPKIT;
      skript.crossOrigin = 'anonymous';
      skript.async = true;
      skript.setAttribute('data-callback', 'carpdKarteBereit');
      skript.setAttribute('data-libraries', 'map');
      skript.setAttribute('data-language', 'de');
      skript.onerror = function () { clearTimeout(uhr); abgebrochen(new Error('MapKit: Laden')); };
      document.head.appendChild(skript);
    });
  }

  function karteBauen() {
    var r = bild.dataset.karte.split(',').map(Number);   // Süd, West, Nord, Ost
    var mk = window.mapkit;
    var sicht = mk.FeatureVisibility || {};
    var optionen = {
      mapType: (mk.MapType && mk.MapType.Satellite) || 'satellite',
      region: new mk.BoundingRegion(r[2], r[3], r[0], r[1]).toCoordinateRegion(),
      showsMapTypeControl: false,
      showsPointsOfInterest: false,
      showsUserLocationControl: false,
      isRotationEnabled: false,
    };
    if (sicht.Hidden) optionen.showsCompass = sicht.Hidden;
    if (sicht.Adaptive) optionen.showsScale = sicht.Adaptive;
    hinweis.innerHTML = hinweisHtml;   // nach einem früheren Fehler wieder der normale Hinweis
    anzeigen(true);   // erst sichtbar machen, dann bauen: MapKit braucht die Größe des Kastens
    karte = new mk.Map(box, optionen);
    laedt = false;
    knopf.disabled = false;
  }

  function starten(schluessel) {
    var mk = window.mapkit;
    var fertig = false;
    var uhr = setTimeout(function () { if (!fertig) { fertig = true; fehler(); } }, 15000);   // Apple antwortet nicht
    mk.addEventListener('error', function () { if (!fertig) { fertig = true; clearTimeout(uhr); fehler(); } });
    mk.addEventListener('configuration-change', function (ereignis) {
      if (!fertig && ereignis.status === 'Initialized') { fertig = true; clearTimeout(uhr); karteBauen(); }
    });
    mk.init({ authorizationCallback: function (done) { done(schluessel); }, language: 'de' });
  }

  knopf.addEventListener('click', function () {
    if (laedt) return;
    if (karte) { anzeigen(!bild.classList.contains('mit-satellit')); return; }
    laedt = true;
    knopf.disabled = true;
    knopf.textContent = 'Karte wird geladen …';
    var schluessel;
    schluesselHolen()
      .then(function (s) { schluessel = s; return mapkitLaden(); })
      .then(function () { starten(schluessel); })
      .catch(fehler);
  });

  wahl.hidden = false;
})();
