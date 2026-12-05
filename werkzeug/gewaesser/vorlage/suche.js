// CarpD-Gewässersuche (Startseite und /gewaesser/): Namen tippen → passende Seen-Seiten.
// Läuft ganz im Browser: Die Liste /gewaesser/suche.json (gebaut von werkzeug/gewaesser/seiten.py) wird beim ersten
// Antippen des Felds geladen. Es geht nichts an fremde Dienste, es wird nichts gespeichert.
// Eintrag in der Liste: [Name, Adresse, Ort, Bundesland-Kürzel, Hektar] – sortiert nach Größe.
(function () {
  'use strict';
  var LISTE = '/gewaesser/suche.json';
  var HOECHSTENS = 8;
  var seen = null;
  var laden = null;

  // „Müritz“ findet man mit „müritz“, „mueritz“ und „muritz“: jeder Name steht in beiden Schreibweisen in der Suche
  function norm(text, mitE) {
    var t = String(text).toLowerCase().replace(/ß/g, 'ss');
    if (mitE) t = t.replace(/ä/g, 'ae').replace(/ö/g, 'oe').replace(/ü/g, 'ue');
    return t.normalize('NFD').replace(/[̀-ͯ]/g, '').replace(/[^a-z0-9]+/g, ' ').trim();
  }

  function holen() {
    if (!laden) {
      laden = fetch(LISTE)
        .then(function (r) { if (!r.ok) throw new Error('Liste ' + r.status); return r.json(); })
        .then(function (liste) {
          seen = liste.map(function (s) {
            return { s: s, name: norm(s[0], true) + ' | ' + norm(s[0], false), ort: norm(s[2], true) + ' ' + norm(s[2], false) };
          });
        })
        .catch(function (fehler) { laden = null; throw fehler; });
    }
    return laden;
  }

  function suchen(frage) {
    var q = norm(frage, true);
    if (q.length < 2) return [];
    var woerter = q.split(' ');
    var treffer = [];
    for (var i = 0; i < seen.length; i++) {
      var see = seen[i];
      var heu = see.name + ' ' + see.ort;
      var passt = true;
      for (var j = 0; j < woerter.length && passt; j++) passt = heu.indexOf(woerter[j]) >= 0;
      if (!passt) continue;
      // Zuerst Namen, die so anfangen; dann Namen mit einem Wort, das so anfängt; dann der Rest (z. B. Treffer im Ort)
      var rang = see.name.indexOf(q) === 0 || see.name.indexOf('| ' + q) >= 0 ? 0
        : (' ' + see.name).indexOf(' ' + woerter[0]) >= 0 ? 1 : 2;
      treffer.push({ s: see.s, rang: rang, nr: i });
    }
    treffer.sort(function (a, b) { return a.rang - b.rang || a.nr - b.nr; });   // bei Gleichstand: größerer See zuerst
    return treffer.slice(0, HOECHSTENS);
  }

  function hektar(ha) {
    return ha.toLocaleString('de-DE', { minimumFractionDigits: ha < 100 ? 1 : 0, maximumFractionDigits: ha < 100 ? 1 : 0 }) + ' ha';
  }

  function eintrag(s) {
    var li = document.createElement('li');
    var a = document.createElement('a');
    a.href = '/gewaesser/' + s[1] + '/';
    var name = document.createElement('b');
    name.textContent = s[0];
    var info = document.createElement('span');
    var wo = s[2] ? s[2] + (s[3] ? ' (' + s[3] + ')' : '') : s[3];   // ohne Ort (z. B. Bodensee): nur das Bundesland
    info.textContent = (wo ? wo + ', ' : '') + hektar(s[4]);
    a.appendChild(name);
    a.appendChild(info);
    li.appendChild(a);
    return li;
  }

  function einrichten(form) {
    var feld = form.querySelector('input');
    var liste = form.querySelector('.treffer');
    var status = form.querySelector('.suche-status');
    var alleLinks = function () { return liste.querySelectorAll('a'); };

    function zeigen() {
      var frage = feld.value;
      liste.textContent = '';
      if (norm(frage, true).length < 2) { status.textContent = ''; return; }
      if (!seen) {
        status.textContent = 'Seen werden geladen …';
        holen().then(zeigen, function () {
          status.textContent = 'Die Suche klappt gerade nicht. Alle Seen findest du nach Bundesland sortiert unter carpd.de/gewaesser.';
        });
        return;
      }
      var treffer = suchen(frage);
      treffer.forEach(function (t) { liste.appendChild(eintrag(t.s)); });
      status.textContent = treffer.length === 0
        ? 'Kein See gefunden. Prüf die Schreibweise – wir nehmen nach und nach weitere Seen auf.'
        : treffer.length === 1 ? '1 See gefunden' : treffer.length + ' Seen gefunden';
    }

    feld.addEventListener('focus', function () { holen().catch(function () {}); }, { once: true });
    feld.addEventListener('input', zeigen);
    form.addEventListener('submit', function (ereignis) {
      ereignis.preventDefault();
      var erster = alleLinks()[0];
      if (erster) location.href = erster.href;
    });
    form.addEventListener('keydown', function (ereignis) {
      var links = Array.prototype.slice.call(alleLinks());
      var pos = links.indexOf(document.activeElement);
      if (ereignis.key === 'ArrowDown' && links.length) {
        ereignis.preventDefault();
        links[Math.min(pos + 1, links.length - 1)].focus();
      } else if (ereignis.key === 'ArrowUp' && pos >= 0) {
        ereignis.preventDefault();
        (pos === 0 ? feld : links[pos - 1]).focus();
      } else if (ereignis.key === 'Escape') {
        feld.value = '';
        zeigen();
        feld.focus();
      }
    });
  }

  document.querySelectorAll('form[data-suche]').forEach(einrichten);
})();
