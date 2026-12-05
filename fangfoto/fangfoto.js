// CarpD-Fangfoto (carpd.de/fangfoto/): setzt das Wasserzeichen der App auf ein Foto – komplett im Browser.
// Nichts wird hochgeladen und nichts gespeichert (keine Cookies, kein Browser-Speicher).
// Das fertige Bild entsteht auf einem <canvas> und wird als neues JPG erzeugt. Dabei fallen alle Zusatzangaben des
// Fotos weg, auch der Ort (GPS).
// Aussehen wie in der App (src/app/fang-ansicht.tsx, Komponente „Wasserzeichen“): Dort ist das Foto 358 Punkte breit
// (iPhone), das Logo 34, Rand 12, Abstand 6, „CarpD“ 17 (Barlow Semi Condensed fett, Sperrung 1), die Zeilen darunter
// 14 (Handy-Schrift, 600), schwarzer Schatten (Radius 5, 1 nach unten), alles zusammen zu 30 % sichtbar.
// Hier steht „carpd.de“ statt „CarpD“ (für Leute, die uns noch nicht kennen), sonst ist alles gleich und wächst mit
// der Bildbreite mit. Das Zeichen lässt sich hier nicht abschalten (in der App nur mit Pro).
(function () {
  'use strict';

  var MAX_SEITE = 2048;          // längste Seite des fertigen Bildes (wie die Fotos in der App)
  var APP_BREITE = 358;          // so breit ist das Foto in der App (Punkte) – danach richten sich alle Maße
  var MASS = { logo: 34, rand: 12, abstand: 6, marke: 17, sperrung: 1, zeile: 14, schatten: 5, schattenY: 1 };
  var DECKKRAFT = 0.3;
  var MARKE_SCHRIFT = '"Barlow Semi Condensed", "Arial Narrow", sans-serif';
  var HANDY_SCHRIFT = '-apple-system, BlinkMacSystemFont, system-ui, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif';

  function $(id) { return document.getElementById(id); }
  var eingabe = $('foto'), leer = $('leer'), bild = $('bild'), bildText = $('bild-text'), anderes = $('anderes');
  var gewicht = $('gewicht'), art = $('art'), artEigen = $('art-eigen'), name = $('name');
  var teilen = $('teilen'), speichern = $('speichern'), status = $('status'), vorschau = $('vorschau');
  if (!eingabe || !bild || !bild.getContext) return;

  var basis = null;                                // Foto ohne Zeichen, schon verkleinert
  var ebene = document.createElement('canvas');    // Zeichen auf eigener Ebene, dann zu 30 % darüber (wie in der App)
  var logo = new Image();
  var logoBereit = new Promise(function (ok) { logo.onload = ok; logo.onerror = ok; });
  logo.src = '/fangfoto/logo-wasserzeichen.png';
  var schriftBereit = document.fonts && document.fonts.load
    ? document.fonts.load('700 40px "Barlow Semi Condensed"').catch(function () {})
    : Promise.resolve();

  var stand = 0, datei = null, dateiStand = -1, vorbereiten = 0, malen = 0;

  // „Teilen“ nur, wo der Browser Bilder teilen kann (iPhone, Android, Safari am Mac …) – sonst nur „Bild speichern“
  var kannTeilen = false;
  try {
    var probe = new File([new Blob(['x'], { type: 'image/jpeg' })], 'x.jpg', { type: 'image/jpeg' });
    kannTeilen = !!(navigator.share && navigator.canShare && navigator.canShare({ files: [probe] }));
  } catch (e) { kannTeilen = false; }
  if (kannTeilen) { teilen.hidden = false; speichern.classList.add('leer'); }

  function melden(text, fehler) { status.textContent = text || ''; status.classList.toggle('fehler', !!fehler); }

  // ---------- Foto wählen ----------
  document.querySelectorAll('[data-foto-waehlen]').forEach(function (k) {
    k.addEventListener('click', function () { eingabe.value = ''; eingabe.click(); });
  });
  eingabe.addEventListener('change', function () { if (eingabe.files && eingabe.files[0]) laden(eingabe.files[0]); });

  // Am Computer: Foto einfach auf die Fläche ziehen
  ['dragenter', 'dragover'].forEach(function (typ) {
    vorschau.addEventListener(typ, function (e) { e.preventDefault(); leer.classList.add('drueber'); });
  });
  ['dragleave', 'drop'].forEach(function (typ) {
    vorschau.addEventListener(typ, function () { leer.classList.remove('drueber'); });
  });
  vorschau.addEventListener('drop', function (e) {
    e.preventDefault();
    var f = e.dataTransfer && e.dataTransfer.files && e.dataTransfer.files[0];
    if (f) laden(f);
  });

  function laden(f) {
    if (f.type && f.type.indexOf('image/') !== 0) { melden('Das ist kein Foto. Bitte wähl ein Bild aus.', true); return; }
    melden('Foto wird geladen …');
    var url = URL.createObjectURL(f);
    var img = new Image();
    img.onload = function () {
      // Hochkant-Fotos dreht der Browser selbst richtig herum (Ausrichtung steht im Foto)
      var w = img.naturalWidth, h = img.naturalHeight;
      if (!w || !h) { fehlerBeimLaden(url); return; }
      try {
        basis = verkleinern(img, w, h);
      } catch (e) {
        fehlerBeimLaden(url);
        return;
      }
      URL.revokeObjectURL(url);
      ebene.width = basis.width; ebene.height = basis.height;
      leer.hidden = true; bild.hidden = false; bildText.hidden = false; anderes.hidden = false;
      melden('');
      Promise.all([logoBereit, schriftBereit]).then(neuMalen);
    };
    img.onerror = function () { fehlerBeimLaden(url); };
    img.src = url;
  }

  // Auf höchstens 2048 Pixel. Sehr große Fotos (z. B. 48 MP) in zwei Schritten: schöner, und keine Leinwand wird
  // größer als 4096 Pixel (Safari auf dem iPhone verträgt keine riesigen Leinwände).
  function verkleinern(img, w, h) {
    var faktor = Math.min(1, MAX_SEITE / Math.max(w, h));
    var bw = Math.max(1, Math.round(w * faktor)), bh = Math.max(1, Math.round(h * faktor));
    var quelle = img;
    if (faktor < 0.5) {
      var zwischen = document.createElement('canvas');
      zwischen.width = bw * 2; zwischen.height = bh * 2;
      var zc = zwischen.getContext('2d');
      zc.imageSmoothingEnabled = true; zc.imageSmoothingQuality = 'high';
      zc.drawImage(img, 0, 0, zwischen.width, zwischen.height);
      quelle = zwischen;
    }
    var fertig = document.createElement('canvas');
    fertig.width = bw; fertig.height = bh;
    var c = fertig.getContext('2d');
    c.imageSmoothingEnabled = true; c.imageSmoothingQuality = 'high';
    c.drawImage(quelle, 0, 0, bw, bh);
    if (quelle !== img) { quelle.width = 0; quelle.height = 0; }   // Speicher gleich wieder frei
    return fertig;
  }

  function fehlerBeimLaden(url) {
    URL.revokeObjectURL(url);
    melden('Dieses Foto kann dein Browser nicht öffnen. Versuch es mit einem JPG- oder PNG-Foto.', true);
  }

  // ---------- Angaben: „18,4 kg · Spiegler“ wie in der App ----------
  function zahl(wert) { return wert.toFixed(1).replace('.', ','); }
  function angabe() {
    var teile = [];
    var kg = parseFloat((gewicht.value || '').replace(',', '.'));
    if (isFinite(kg) && kg > 0 && kg < 100) teile.push(zahl(Math.round(kg * 10) / 10) + ' kg');
    var a = art.value === 'andere' ? (artEigen.value || '').trim() : art.value;
    if (a) teile.push(a.charAt(0).toUpperCase() + a.slice(1));
    return teile.join(' · ');
  }

  art.addEventListener('change', function () {
    artEigen.hidden = art.value !== 'andere';
    if (!artEigen.hidden) artEigen.focus();
    geaendert();
  });
  [gewicht, artEigen, name].forEach(function (f) { f.addEventListener('input', geaendert); });
  $('angaben').addEventListener('submit', function (e) { e.preventDefault(); });

  function geaendert() {
    if (!basis || malen) return;
    malen = requestAnimationFrame(function () { malen = 0; neuMalen(); });
  }

  // ---------- Malen ----------
  function neuMalen() {
    if (!basis) return;
    var w = basis.width, h = basis.height;
    if (bild.width !== w || bild.height !== h) { bild.width = w; bild.height = h; }
    var ctx = bild.getContext('2d');
    ctx.globalAlpha = 1;
    ctx.drawImage(basis, 0, 0);

    var z = ebene.getContext('2d');
    z.clearRect(0, 0, w, h);
    zeichen(z, w, h);
    ctx.globalAlpha = DECKKRAFT;
    ctx.drawImage(ebene, 0, 0);
    ctx.globalAlpha = 1;

    stand++;
    speichern.disabled = false; teilen.disabled = false;
    clearTimeout(vorbereiten);
    vorbereiten = setTimeout(dateiVorbereiten, 400);
  }

  function breite(z, text, sperrung) {
    if (!sperrung) return z.measureText(text).width;
    var summe = 0;
    for (var i = 0; i < text.length; i++) summe += z.measureText(text[i]).width + sperrung;
    return summe;
  }
  function schreiben(z, text, x, y, sperrung) {
    if (!sperrung) { z.fillText(text, x, y); return; }
    for (var i = 0; i < text.length; i++) { z.fillText(text[i], x, y); x += z.measureText(text[i]).width + sperrung; }
  }

  // Unten rechts: Logo, daneben „carpd.de“, darunter Gewicht · Art und der Name (wenn eingetragen)
  function zeichen(z, w, h) {
    var s = w / APP_BREITE;
    var zeilen = [{ text: 'carpd.de', groesse: MASS.marke, stil: '700 ', familie: MARKE_SCHRIFT, sperrung: MASS.sperrung }];
    var a = angabe(), n = (name.value || '').trim();
    if (a) zeilen.push({ text: a, groesse: MASS.zeile, stil: '600 ', familie: HANDY_SCHRIFT, sperrung: 0 });
    if (n) zeilen.push({ text: n, groesse: MASS.zeile, stil: '600 ', familie: HANDY_SCHRIFT, sperrung: 0 });

    var logoS = MASS.logo * s, rand = MASS.rand * s, abstand = MASS.abstand * s;
    var platz = w - 2 * rand - logoS - abstand;
    function messen(f) {
      var max = 0;
      zeilen.forEach(function (zl) {
        z.font = zl.stil + (zl.groesse * s * f) + 'px ' + zl.familie;
        max = Math.max(max, breite(z, zl.text, zl.sperrung * s * f));
      });
      return max;
    }
    // Passt ein sehr langer Name nicht in die Bildbreite, wird die Schrift kleiner (das Logo bleibt gleich)
    var f = 1, spalte = messen(1);
    if (spalte > platz) { f = platz / spalte; spalte = messen(f); }

    var hoehe = 0;
    zeilen.forEach(function (zl) { zl.hoehe = zl.groesse * s * f * 1.2; hoehe += zl.hoehe; });
    var block = Math.max(logoS, hoehe);
    var x = w - rand - (logoS + abstand + spalte);
    var y = h - rand - block;

    z.shadowColor = 'transparent';
    if (logo.complete && logo.naturalWidth) z.drawImage(logo, x, y + (block - logoS) / 2, logoS, logoS);
    // Kräftiger Schatten wie in der App: macht die Schrift auf hellem Himmel, Sand oder Schuppen lesbar
    z.fillStyle = '#FFFFFF';
    z.textBaseline = 'middle';
    z.shadowColor = 'rgba(0,0,0,1)';
    z.shadowBlur = MASS.schatten * s;
    z.shadowOffsetX = 0;
    z.shadowOffsetY = MASS.schattenY * s;
    var ty = y + (block - hoehe) / 2;
    zeilen.forEach(function (zl) {
      z.font = zl.stil + (zl.groesse * s * f) + 'px ' + zl.familie;
      schreiben(z, zl.text, x + logoS + abstand, ty + zl.hoehe / 2, zl.sperrung * s * f);
      ty += zl.hoehe;
    });
    z.shadowColor = 'transparent';
  }

  // ---------- Fertiges Bild: JPG wie in der App (Qualität 0,92) ----------
  function dateiName() {
    var d = new Date();
    function zwei(n) { return (n < 10 ? '0' : '') + n; }
    return 'carpd-fangfoto-' + d.getFullYear() + '-' + zwei(d.getMonth() + 1) + '-' + zwei(d.getDate()) + '.jpg';
  }
  // Kurz nach der letzten Änderung schon vorbereiten, damit „Teilen“ sofort aufgeht
  function dateiVorbereiten() {
    var meinStand = stand;
    if (!bild.toBlob) return;
    bild.toBlob(function (b) {
      if (!b || meinStand !== stand) return;
      datei = new File([b], dateiName(), { type: 'image/jpeg' });
      dateiStand = meinStand;
    }, 'image/jpeg', 0.92);
  }
  // Noch nicht fertig (gerade getippt)? Dann sofort und ohne Warten erzeugen – Safari erlaubt Teilen nur direkt
  // im Tippen, nicht erst nach einer Wartezeit.
  function aktuelleDatei() {
    if (datei && dateiStand === stand) return datei;
    var daten = bild.toDataURL('image/jpeg', 0.92);
    var roh = atob(daten.split(',')[1]);
    var bytes = new Uint8Array(roh.length);
    for (var i = 0; i < roh.length; i++) bytes[i] = roh.charCodeAt(i);
    datei = new File([bytes], dateiName(), { type: 'image/jpeg' });
    dateiStand = stand;
    return datei;
  }

  teilen.addEventListener('click', function () {
    if (!basis) return;
    var f;
    try { f = aktuelleDatei(); } catch (e) { melden('Das Bild ließ sich nicht erstellen. Versuch es mit einem anderen Foto.', true); return; }
    navigator.share({ files: [f] }).then(function () { melden(''); }).catch(function (e) {
      if (e && e.name === 'AbortError') return;      // Teilen abgebrochen – kein Fehler
      melden('Teilen hat nicht geklappt. Tippe auf „Bild speichern“.', true);
    });
  });

  speichern.addEventListener('click', function () {
    if (!basis) return;
    var f;
    try { f = aktuelleDatei(); } catch (e) { melden('Das Bild ließ sich nicht erstellen. Versuch es mit einem anderen Foto.', true); return; }
    var url = URL.createObjectURL(f);
    var a = document.createElement('a');
    a.href = url; a.download = f.name;
    document.body.appendChild(a); a.click(); a.remove();
    setTimeout(function () { URL.revokeObjectURL(url); }, 60000);
    melden('Gespeichert als „' + f.name + '“.');
  });
})();
