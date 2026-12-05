// CarpD-Gewässerseiten: Ab dem Start am 01.03.2027 zeigen die Knöpfe „App laden“ statt „Auf die Warteliste“ –
// ohne dass die Seiten neu hochgeladen werden müssen. Texte und Links stehen in data-nach-start(-link), gesetzt in seiten.py.
(function () {
  var START = Date.UTC(2027, 1, 28, 23, 0, 0); // 01.03.2027, 00:00 Uhr deutsche Zeit
  if (Date.now() < START) return;
  document.querySelectorAll('[data-nach-start]').forEach(function (el) {
    el.textContent = el.getAttribute('data-nach-start');
    var link = el.getAttribute('data-nach-start-link');
    if (link) el.setAttribute('href', link);
  });
})();
