/* CarpD-Newsletter „CarpD-Bissanzeiger“ (04.12.2026, SQL 087 + Funktion warteliste)
   - Feld zum Eintragen: <section id="newsletter"></section> auf der Seite, dann
     <script src="newsletter.js"></script><script>CarpDNewsletter.feld({ sprache: 'de', pfad: '' });</script>
   - Zweites, freiwilliges Häkchen in den Formularen Testangler (index-Seiten) und Gründerpreis (gruender.js):
     CarpDNewsletter.haken('de') liefert das HTML, angehakt(form) sagt, ob es gesetzt ist.
   Double-Opt-in: Erst der Klick in der Bestätigungs-Mail trägt wirklich ein (carpd.de/warteliste.html?nb=…).
   Texte für alle 4 Sprachen stehen nur hier. */
(function () {
  var SERVER = 'https://pajfamucnxdhnhrekykr.supabase.co/functions/v1/warteliste';
  var VORSCHAU = !/(^|\.)carpd\.de$/.test(location.hostname);
  var EMAIL = /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/;
  // Datenschutz-Abschnitt „newsletter“, vom Hauptordner der Webseite aus
  var DATENSCHUTZ = { de: 'datenschutz.html', en: 'uk/privacy.html', hr: 'hr/privatnost.html', it: 'it/privacy.html' };

  var T = {
    de: {
      was: ['Neue Funktionen und Updates, bevor sie jeder kennt', 'Starttermin und Gründerpreis-Frist – du verpasst nichts', 'Aktionen und Gewinnspiele, die es nur hier gibt', 'Du entscheidest mit, was wir als Nächstes bauen'],
      titel: 'Der CarpD-Bissanzeiger.',
      text: 'Unser Newsletter piept nur, wenn’s wirklich was gibt.',
      email: 'Deine E-Mail-Adresse', ph: 'deine@email.de', knopf: 'Bissanzeiger scharf stellen',
      hinweis: 'Kein Dauerpiepen: höchstens 1–2 Mails im Monat. Du bekommst zuerst eine Mail zur Bestätigung, abmelden geht jederzeit mit einem Klick. Mehr in der <a href="{d}#newsletter">Datenschutzerklärung</a>.',
      danke: 'Fast geschafft! Schau in dein Postfach und bestätige die Mail – dann ist dein Bissanzeiger scharf. Bei Gmail auch unter „Werbung“ und im Spam-Ordner nachsehen.',
      vorschau: 'Vorschau: Hier würde jetzt die Bestätigungs-Mail verschickt. Es wurde nichts gesendet.',
      fEmail: 'Bitte prüf deine E-Mail-Adresse.', fViel: 'Gerade kommen sehr viele Anmeldungen an. Bitte versuch es in einer Stunde noch einmal.',
      fServer: 'Das hat nicht geklappt. Bitte versuch es später noch einmal.', fNetz: 'Keine Verbindung. Bitte versuch es später noch einmal.',
      moment: 'Einen Moment …',
      haken: '<b>Bissanzeiger scharf stellen:</b> Schickt mir den CarpD-Newsletter mit neuen Funktionen, Updates und Aktionen zuerst. Freiwillig, mit eigener Bestätigungs-Mail, abmelden jederzeit.'
    },
    en: {
      was: ['New features and updates before anyone else', 'Launch date and founder price deadline – you won’t miss a thing', 'Offers and giveaways you’ll only find here', 'You help decide what we build next'],
      titel: 'The CarpD Bite Alarm.',
      text: 'Our newsletter only beeps when there’s really something new.',
      email: 'Your email address', ph: 'your@email.co.uk', knopf: 'Switch it on',
      hinweis: 'No constant beeping: 1–2 emails a month at most. You’ll get an email to confirm first, and you can unsubscribe at any time with one click. More in our <a href="{d}#newsletter">privacy notice</a>.',
      danke: 'Almost done! Check your inbox and confirm the email – then your bite alarm is on. In Gmail also look under “Promotions” and in your spam folder.',
      vorschau: 'Preview: the confirmation email would be sent now. Nothing was sent.',
      fEmail: 'Please check your email address.', fViel: 'Lots of sign-ups are coming in right now. Please try again in an hour.',
      fServer: 'That didn’t work. Please try again later.', fNetz: 'No connection. Please try again later.',
      moment: 'One moment …',
      haken: '<b>Switch on the Bite Alarm:</b> send me the CarpD newsletter with new features, updates and offers first. Optional, with its own confirmation email, unsubscribe at any time.'
    },
    hr: {
      was: ['Nove funkcije i ažuriranja prije svih ostalih', 'Datum pokretanja i rok za osnivačku cijenu – ništa ne propuštaš', 'Akcije i nagradne igre koje postoje samo ovdje', 'Suodlučuješ što ćemo sljedeće izraditi'],
      titel: 'CarpD signalizator.',
      text: 'Naš newsletter zapišti samo kad se stvarno nešto događa.',
      email: 'Tvoja e-mail adresa', ph: 'tvoj@email.hr', knopf: 'Uključi signalizator',
      hinweis: 'Bez stalnog pištanja: najviše 1–2 e-maila mjesečno. Najprije dobivaš e-mail za potvrdu, a odjava je moguća u bilo kojem trenutku jednim klikom. Više u <a href="{d}#newsletter">izjavi o privatnosti</a>.',
      danke: 'Skoro gotovo! Pogledaj sandučić i potvrdi e-mail – tada je tvoj signalizator uključen. U Gmailu pogledaj i pod „Promocije” te u neželjenoj pošti.',
      vorschau: 'Pregled: ovdje bi se sada poslao e-mail za potvrdu. Ništa nije poslano.',
      fEmail: 'Provjeri svoju e-mail adresu.', fViel: 'Trenutno stiže jako puno prijava. Pokušaj ponovno za sat vremena.',
      fServer: 'Nije uspjelo. Pokušaj ponovno kasnije.', fNetz: 'Nema veze. Pokušaj ponovno kasnije.',
      moment: 'Trenutak …',
      haken: '<b>Uključi signalizator:</b> pošaljite mi CarpD newsletter s novim funkcijama, ažuriranjima i akcijama prije svih. Dobrovoljno, s posebnim e-mailom za potvrdu, odjava u bilo kojem trenutku.'
    },
    it: {
      was: ['Nuove funzioni e aggiornamenti prima di tutti', 'Data di lancio e scadenza del prezzo fondatore – non ti perdi nulla', 'Promozioni e concorsi che trovi solo qui', 'Decidi con noi cosa costruiremo dopo'],
      titel: 'Il segnalatore CarpD.',
      text: 'La nostra newsletter suona solo quando c’è davvero qualcosa di nuovo.',
      email: 'Il tuo indirizzo e-mail', ph: 'tuo@email.it', knopf: 'Attiva il segnalatore',
      hinweis: 'Niente suoni continui: al massimo 1–2 e-mail al mese. Prima ricevi una e-mail di conferma e puoi disiscriverti in qualsiasi momento con un clic. Maggiori dettagli nell’<a href="{d}#newsletter">informativa sulla privacy</a>.',
      danke: 'Ci siamo quasi! Controlla la tua casella e conferma l’e-mail – così il tuo segnalatore è attivo. In Gmail guarda anche in «Promozioni» e nello spam.',
      vorschau: 'Anteprima: qui ora partirebbe l’e-mail di conferma. Non è stato inviato nulla.',
      fEmail: 'Controlla il tuo indirizzo e-mail.', fViel: 'In questo momento arrivano moltissime iscrizioni. Riprova tra un’ora.',
      fServer: 'Non ha funzionato. Riprova più tardi.', fNetz: 'Nessuna connessione. Riprova più tardi.',
      moment: 'Un momento …',
      haken: '<b>Attiva il segnalatore:</b> mandatemi la newsletter di CarpD con nuove funzioni, aggiornamenti e promozioni in anteprima. Facoltativo, con una e-mail di conferma a parte, disiscrizione in qualsiasi momento.'
    }
  };
  function sp(w) { return w === 'en' || w === 'hr' || w === 'it' ? w : 'de'; }
  function esc(s) { return String(s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }

  // Eigene Stile (nur mit nl- vorne), damit es auf allen Seiten gleich aussieht – Farben aus den Seiten-Variablen
  function stile() {
    if (document.getElementById('nl-stil')) return;
    var s = document.createElement('style');
    s.id = 'nl-stil';
    s.textContent =
      '.nl{border-top:1px solid var(--linie,#2A2C22);padding:56px 0}' +
      '.nl-innen{max-width:1160px;margin:0 auto;padding:0 24px;display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1.1fr);gap:28px 56px;align-items:center}' +
      '.nl h2{font-family:var(--marke,"Barlow Semi Condensed",sans-serif);font-weight:700;font-size:clamp(32px,4.4vw,44px);line-height:1.05;margin:0 0 12px}' +
      '.nl-text{margin:0;color:var(--schilf,var(--neben,#A3A3A3));font-size:19px;max-width:34em}' +
      '.nl-was{list-style:none;margin:18px 0 0;padding:0;display:grid;gap:10px}' +
      '.nl-was li{position:relative;padding-left:30px;font-size:18px;line-height:1.4;color:var(--text,#F2F2F2)}' +
      '.nl-was li::before{content:"";position:absolute;left:2px;top:.32em;width:16px;height:16px;border-radius:50%;background:var(--oliv,#8A9A3B) url("data:image/svg+xml,%3Csvg xmlns=%27http://www.w3.org/2000/svg%27 viewBox=%270 0 16 16%27%3E%3Cpath d=%27M4.5 8.2l2.3 2.3 4.7-5%27 fill=%27none%27 stroke=%27%230B0B0B%27 stroke-width=%272%27 stroke-linecap=%27round%27 stroke-linejoin=%27round%27/%3E%3C/svg%3E") center/16px no-repeat}' +
      '.nl form{display:flex;flex-direction:column;gap:12px}' +
      '.nl-zeile{display:flex;gap:10px;flex-wrap:wrap}' +
      '.nl input[type=email]{flex:1 1 220px;min-width:0;min-height:56px;padding:0 18px;border-radius:14px;border:1.5px solid var(--linie,#2A2C22);background:var(--nacht,var(--hg,#0B0B0B));color:var(--text,#F2F2F2);font-size:18px;font-family:inherit}' +
      '.nl input[type=email]:focus{outline:none;border-color:var(--oliv,#8A9A3B);box-shadow:0 0 0 4px var(--schein,rgba(138,154,59,.14))}' +
      '.nl .knopf{flex:none}' +
      '.nl-hinweis{margin:0;font-size:15px;color:var(--schilf,var(--neben,#A3A3A3))}' +
      '.nl-meldung{min-height:24px;margin:0;font-weight:600}' +
      '.nl-meldung.gut{color:var(--oliv-hell,#A8BA4A)}.nl-meldung.schlecht{color:#E0342B}' +
      '.nl-label{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0)}' +
      '.nl-falle{position:absolute;left:-9999px;width:1px;height:1px;opacity:0}' +
      '.zustimmung.nl-haken b{color:var(--text,#F2F2F2);font-weight:600}' +
      '@media (max-width:760px){.nl{padding:44px 0}.nl-innen{grid-template-columns:1fr}.nl .knopf{width:100%}}';
    document.head.appendChild(s);
  }

  function quelle() {
    var u = new URLSearchParams(location.search);
    var kanal = (u.get('kanal') || '').toLowerCase().slice(0, 20);
    return { quelle: (u.get('utm_source') || (kanal && kanal !== 'landingpage' ? kanal : '') || 'webseite').slice(0, 40), kanal: kanal };
  }

  function melden(m, text, gut) { m.className = 'nl-meldung ' + (gut ? 'gut' : 'schlecht'); m.textContent = text; }

  window.CarpDNewsletter = {
    // HTML für das zweite, freiwillige Häkchen (nicht vorab gesetzt)
    haken: function (sprache) {
      stile();
      return '<label class="zustimmung nl-haken"><input type="checkbox" name="newsletter"><span>' + T[sp(sprache)].haken + '</span></label>';
    },
    angehakt: function (form) { return !!(form && form.newsletter && form.newsletter.checked); },

    // Eigenes Feld „Der CarpD-Bissanzeiger“ (Newsletter) in <section id="newsletter">
    feld: function (opt) {
      var s = sp(opt && opt.sprache), t = T[s], pfad = (opt && opt.pfad) || '';
      var ziel = document.getElementById((opt && opt.id) || 'newsletter');
      if (!ziel) return;
      stile();
      ziel.classList.add('nl');
      ziel.innerHTML =
        '<div class="nl-innen">' +
          '<div><h2>' + esc(t.titel) + '</h2><p class="nl-text">' + esc(t.text) + '</p>' +
            '<ul class="nl-was">' + t.was.map(function (z) { return '<li>' + esc(z) + '</li>'; }).join('') + '</ul></div>' +
          '<form novalidate>' +
            '<div class="nl-zeile">' +
              '<label class="nl-label" for="nl-email">' + esc(t.email) + '</label>' +
              '<input id="nl-email" type="email" name="email" placeholder="' + esc(t.ph) + '" autocomplete="email" required>' +
              '<button class="knopf" type="submit">' + esc(t.knopf) + '</button>' +
            '</div>' +
            '<input type="text" name="firma" tabindex="-1" autocomplete="off" class="nl-falle" aria-hidden="true">' +
            '<p class="nl-meldung" role="status"></p>' +
            '<p class="nl-hinweis">' + t.hinweis.replace('{d}', pfad + DATENSCHUTZ[s]) + '</p>' +
          '</form>' +
        '</div>';
      var f = ziel.querySelector('form'), m = ziel.querySelector('.nl-meldung');
      f.addEventListener('submit', function (e) {
        e.preventDefault();
        var email = f.email.value.trim();
        if (!EMAIL.test(email)) return melden(m, t.fEmail);
        if (VORSCHAU) return melden(m, t.vorschau + ' – ' + t.danke, true);
        var b = f.querySelector('button'); b.disabled = true; m.className = 'nl-meldung'; m.textContent = t.moment;
        var q = quelle();
        fetch(SERVER, {
          method: 'POST', headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ liste: 'newsletter', einwilligung: true, email: email, sprache: s, quelle: q.quelle, kanal: q.kanal, firma: f.firma.value })
        }).then(function (r) { return r.json().then(function (d) { d.ok = r.ok && d.ok; return d; }); })
          .then(function (d) {
            if (d.ok) { melden(m, t.danke, true); f.reset(); }
            else melden(m, d.grund === 'viel' ? t.fViel : t.fServer);
          })
          .catch(function () { melden(m, t.fNetz); })
          .then(function () { b.disabled = false; });
      });
    }
  };
})();
