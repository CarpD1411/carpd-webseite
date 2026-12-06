// CarpD-Gewässerseiten: Der Aufruf-Knopf (Kopf und Kasten „Mehr in der App“) folgt denselben Stufen wie die Startseite
// (gruender.js, Funktion phase) – ohne dass die Seiten neu hochgeladen werden müssen:
//   jetzt:                                  „Testangler werden“    (steht so im HTML, gesetzt in seiten.py)
//   Testangler voll ODER ab 01.01.2027:     „Gründerpreis sichern“ (data-vorn, data-vorn-link)
//   ab 01.03.2027:                          „App laden“            (data-nach-start, data-nach-start-link)
// Die Tage und die Server-Adresse müssen zu GRUENDER in /gruender.js passen (wechselAb, launch, server).
// Zum Ausprobieren: ?voll oder ?datum=2027-01-02 an die Adresse hängen.
(function () {
  var WECHSEL_AB = '2027-01-01', START = '2027-03-01';
  var STAND = 'https://pajfamucnxdhnhrekykr.supabase.co/functions/v1/warteliste?stand=1&land=DE';
  var suche = new URLSearchParams(location.search);
  var heute = suche.get('datum') || new Date().toLocaleDateString('sv-SE', { timeZone: 'Europe/Berlin' });

  function setzen(stufe) {
    document.querySelectorAll('[data-' + stufe + ']').forEach(function (el) {
      el.textContent = el.getAttribute('data-' + stufe);
      var link = el.getAttribute('data-' + stufe + '-link');
      if (link) el.setAttribute('href', link);
    });
  }

  if (heute >= START) return setzen('nach-start');
  if (heute >= WECHSEL_AB || suche.has('voll')) return setzen('vorn');
  if (!window.fetch) return;
  fetch(STAND).then(function (r) { return r.ok ? r.json() : null; })
    .then(function (d) { if (d && d.voll === true) setzen('vorn'); })
    .catch(function () { /* ohne Antwort bleibt „Testangler werden“ */ });
})();
