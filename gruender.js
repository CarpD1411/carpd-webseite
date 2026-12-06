/* CarpD-Gründerpreis – Abschnitt + Formular für carpd.de (Startseite) und carpd.de/gruender/.
 *
 * ┌─────────────────────────────────────────────────────────────────────────────────────────┐
 * │  ALLE WERTE HIER ÄNDERN (Preise, Fristen, Plätze, Gratismonat) – sonst nirgends.          │
 * └─────────────────────────────────────────────────────────────────────────────────────────┘
 */
var GRUENDER = {
  testPlaetze: 200,             // so viele Testangler-Plätze (muss zu GRENZE in der Server-Funktion passen)
  testBis: '2026-12-31',        // letzter Tag der Testangler-Anmeldung
  wechselAb: '2027-01-01',      // ab diesem Tag (oder wenn die Testangler voll sind) ist der Gründerpreis die Hauptaktion
  launch: '2027-03-01',         // Start in den Stores
  gruenderBis: '2027-03-15',    // letzter Tag, an dem man den Gründerpreis abschließen kann (Warteliste)
  gratisMonat: true,            // Gründer-Abo startet mit 1 Monat gratis
  preise: {
    // Deutschland (Euro)
    de: { gruender: '39,99 €', jahr: '49,99 €', monat: '5,99 €', monatImJahr: '71,88 €' },
    // England (Pfund) – umgerechnet am 20.11.2026 (Kurs ca. 0,86 £/€, in England 20 % statt 19 % Steuer),
    // so dass nach Steuer mindestens so viel übrig bleibt wie in Deutschland. null = „Preis in £ folgt“.
    en: { gruender: '£34.99', jahr: '£44.99', monat: '£4.99', monatImJahr: '£59.88' },
    // Kroatien (Euro, wie Deutschland – Seite carpd.de/hr/, 01.12.2026)
    hr: { gruender: '39,99 €', jahr: '49,99 €', monat: '5,99 €', monatImJahr: '71,88 €' },
    // Italien (Euro, wie Deutschland – Seite carpd.de/it/, 03.12.2026)
    it: { gruender: '39,99 €', jahr: '49,99 €', monat: '5,99 €', monatImJahr: '71,88 €' }
  },
  // Kroatische Seite: Mails gibt es auf dem Server noch nicht auf Kroatisch → solange 'en' schicken
  // (sonst kämen deutsche Mails). Auf 'hr' stellen, sobald Funktion warteliste/testmail kroatisch können.
  // Beim Umstellen auf 'hr' auch den Zusatz „(zasad na engleskom)” streichen: hier in T.hr.klein und in hr/index.html (Testformular).
  hrMailSprache: 'hr', // seit 02.12.2026 (carpd.de/hr live, kroatische Mails auf dem Server)
  // Italienische Seite (carpd.de/it, gebaut 03.12.2026). Mails auf Italienisch – setzt SQL 085 + die fünf
  // Mail-Funktionen aus Zweig italienisch-mails voraus. Diese Seite NIE vorher live schalten (sonst schlagen
  // italienische Anmeldungen fehl). Notfalls 'en' – dann bekämen Italiener englische UK-Mails mit £-Preisen.
  itMailSprache: 'it',
  server: 'https://pajfamucnxdhnhrekykr.supabase.co/functions/v1/warteliste'
};

(function () {
  'use strict';

  // ---------- Texte (Deutsch / Englisch) ----------
  var T = {
    de: {
      titel: 'Keinen Platz mehr bekommen? Sichere dir den Gründerpreis.',
      titelVorn: 'Sichere dir den CarpD-Gründerpreis.',
      einleitung: 'Trag dich vor dem Start in die Warteliste ein und hol dir CarpD Pro dauerhaft günstiger.',
      proJahr: 'im Jahr',
      statt: 'statt',
      monatHinweis: function (p) { return 'regulär ' + p.jahr + ' ab dem Start · oder ' + p.monatImJahr + ' bei monatlicher Zahlung (12 × ' + p.monat + ')'; },
      preisFolgt: 'Preis in £ folgt',
      punkte: ['Solange dein Abo läuft', 'Gründer-Abzeichen in der App', 'Nur für die Warteliste – nur bis zum Launch'],
      gratis: 'Mit 1 Monat gratis zum Start',
      knopf: 'Gründerpreis sichern',
      bedingungen: 'Bedingungen',
      formTitel: 'Gründerpreis sichern',
      email: 'Deine E-Mail-Adresse', emailPh: 'deine@email.de',
      vorname: 'Vorname', optional: '(freiwillig)', vornamePh: 'Max',
      geraet: 'Dein Handy', land: 'Dein Land', de: 'Deutschland', uk: 'Großbritannien',
      zustimmung: 'Ich möchte Infos zu CarpD und zu meinem Gründerpreis per Mail bekommen (Abmelden jederzeit). Mehr in der <a href="{d}#warteliste">Datenschutzerklärung</a>.',
      senden: 'Gründerpreis sichern',
      klein: 'Du bekommst eine Mail zur Bestätigung. Nur bestätigte E-Mails bekommen den Gründerpreis.',
      danke: 'Du bist dabei! Bitte bestätige noch deine E-Mail – schau bei Gmail auch unter „Werbung“ und im Spam-Ordner. Zum Launch am 01.03.2027 bekommst du deinen Gründerpreis per Mail. Melde dich in der App am besten mit derselben E-Mail an.',
      vorschau: 'Vorschau: Hier würde jetzt die Bestätigungs-Mail verschickt. Es wurde nichts gesendet.',
      fEmail: 'Bitte prüf deine E-Mail-Adresse.',
      fHaken: 'Bitte setz noch das Häkchen.',
      fServer: 'Das hat nicht geklappt. Bitte versuch es später noch einmal.',
      fNetz: 'Keine Verbindung. Bitte versuch es später noch einmal.',
      moment: 'Einen Moment …',
      beendet: 'Die Aktion Gründerpreis ist beendet. Danke an alle Gründer!',
      geschlossen: 'Die Warteliste ist geschlossen – CarpD ist gestartet! Wer sich vor dem Start eingetragen hat, kann den Gründerpreis noch bis 15.03.2027 in der App abschließen (Mehr → CarpD Pro).',
      testVoll: 'Alle Plätze vergeben',
      testBeendet: 'Testangler-Anmeldung beendet',
      testZuText: 'Danke für euer Interesse! Sichere dir jetzt den Gründerpreis.',
      kopfKnopf: 'Gründerpreis sichern',
      aufruf: 'CarpD startet am {d}. Trag dich jetzt in die Warteliste ein und sichere dir den Gründerpreis.',
      werbungVorab: 'Founder price – until launch only:', werbungTitel: 'CarpD Pro for {p}', werbungJahr: 'a year.',
      werbungVorab: 'Gründerpreis – nur bis zum Start:', werbungTitel: 'CarpD Pro für {p}', werbungJahr: 'im Jahr.',
      datenschutz: 'datenschutz.html'
    },
    en: {
      titel: 'Missed a test spot? Secure the founder price.',
      titelVorn: 'Secure the CarpD founder price.',
      einleitung: 'Join the waiting list before launch and get CarpD Pro for less – for as long as you stay.',
      proJahr: 'per year',
      statt: 'instead of',
      monatHinweis: function (p) { return 'regular ' + p.jahr + ' from launch · or ' + p.monatImJahr + ' when paying monthly (12 × ' + p.monat + ')'; },
      preisFolgt: '£ price coming soon',
      punkte: ['As long as your subscription runs', 'Founder badge in the app', 'Waiting list only – only until launch'],
      gratis: 'Starts with 1 month free',
      knopf: 'Secure founder price',
      bedingungen: 'Terms',
      formTitel: 'Secure founder price',
      email: 'Your email address', emailPh: 'you@email.com',
      vorname: 'First name', optional: '(optional)', vornamePh: 'Sam',
      geraet: 'Your phone', land: 'Your country', de: 'Germany', uk: 'UK',
      zustimmung: 'I would like to receive information about CarpD and my founder price by email (unsubscribe at any time). More in the <a href="{d}#warteliste">privacy notice</a>.',
      senden: 'Secure founder price',
      klein: 'You will receive an email to confirm. Only confirmed emails get the founder price.',
      danke: 'You are in! Please confirm your email address – in Gmail also check “Promotions” and your spam folder. At launch on 1 March 2027 we will email you your founder price. Tip: sign in to the app with the same email address.',
      vorschau: 'Preview: the confirmation email would be sent now. Nothing was sent.',
      fEmail: 'Please check your email address.',
      fHaken: 'Please tick the box.',
      fServer: 'That did not work. Please try again later.',
      fNetz: 'No connection. Please try again later.',
      moment: 'One moment …',
      beendet: 'The founder price offer has ended. Thanks to all founders!',
      geschlossen: 'The waiting list is closed – CarpD has launched! If you joined before launch, you can still take up the founder price in the app until 15 March 2027 (More → CarpD Pro).',
      testVoll: 'All spots taken',
      testBeendet: 'Test angler sign-up closed',
      testZuText: 'Thanks for your interest! Secure the founder price now.',
      kopfKnopf: 'Secure founder price',
      aufruf: 'CarpD launches on {d}. Join the waiting list now and secure the founder price.',
      datenschutz: 'uk/privacy.html'
    },
    hr: {
      titel: 'Nema više mjesta za testere? Osiguraj osnivačku cijenu.',
      titelVorn: 'Osiguraj CarpD osnivačku cijenu.',
      einleitung: 'Upiši se na listu čekanja prije pokretanja i dobij CarpD Pro trajno povoljnije.',
      proJahr: 'godišnje',
      statt: 'umjesto',
      monatHinweis: function (p) { return 'redovno ' + p.jahr + ' od pokretanja · ili ' + p.monatImJahr + ' uz mjesečno plaćanje (12 × ' + p.monat + ')'; },
      preisFolgt: 'Cijena uskoro',
      punkte: ['Dok god ti pretplata traje', 'Osnivačka značka u aplikaciji', 'Samo za listu čekanja – samo do pokretanja'],
      gratis: 'Počinje s 1 mjesecom besplatno',
      knopf: 'Osiguraj osnivačku cijenu',
      bedingungen: 'Uvjeti',
      formTitel: 'Osiguraj osnivačku cijenu',
      email: 'Tvoja e-mail adresa', emailPh: 'tvoj@email.hr',
      vorname: 'Ime', optional: '(neobavezno)', vornamePh: 'Ivan',
      geraet: 'Tvoj mobitel', land: 'Tvoja zemlja', de: 'Njemačka', uk: 'Ujedinjeno Kraljevstvo',
      zustimmung: 'Želim primati informacije o CarpD-u i svojoj osnivačkoj cijeni e-mailom (odjava u bilo kojem trenutku). Više u <a href="{d}#warteliste">izjavi o privatnosti</a>.',
      senden: 'Osiguraj osnivačku cijenu',
      klein: 'Dobit ćeš e-mail za potvrdu. Osnivačku cijenu dobivaju samo potvrđene e-mail adrese.',
      danke: 'Na listi si! Još potvrdi svoju e-mail adresu – u Gmailu pogledaj i pod „Promocije” i u mapi neželjene pošte. Na pokretanju 1. 3. 2027. poslat ćemo ti osnivačku cijenu e-mailom. Savjet: u aplikaciju se prijavi istom e-mail adresom.',
      vorschau: 'Pregled: ovdje bi se sada poslao e-mail za potvrdu. Ništa nije poslano.',
      fEmail: 'Provjeri svoju e-mail adresu.',
      fHaken: 'Označi još kvačicu.',
      fServer: 'Nije uspjelo. Pokušaj ponovno kasnije.',
      fNetz: 'Nema mreže. Pokušaj ponovno kasnije.',
      moment: 'Trenutak …',
      beendet: 'Akcija osnivačke cijene je završena. Hvala svim osnivačima!',
      geschlossen: 'Lista čekanja je zatvorena – CarpD je pokrenut! Tko se upisao/la prije pokretanja, osnivačku cijenu može još do 15. 3. 2027. aktivirati u aplikaciji (Više → CarpD Pro).',
      testVoll: 'Sva mjesta su popunjena',
      testBeendet: 'Prijava testera je završena',
      testZuText: 'Hvala na interesu! Osiguraj sada osnivačku cijenu.',
      kopfKnopf: 'Osnivačka cijena',
      aufruf: 'CarpD se pokreće {d} Upiši se sada na listu čekanja i osiguraj osnivačku cijenu.',
      werbungVorab: 'Osnivačka cijena – samo do pokretanja:', werbungTitel: 'CarpD Pro za {p}', werbungJahr: 'godišnje.',
      datenschutz: 'privatnost.html'
    },
    it: {
      titel: 'Posti da tester esauriti? Assicurati il prezzo fondatore.',
      titelVorn: 'Assicurati il prezzo fondatore di CarpD.',
      einleitung: 'Iscriviti alla lista d’attesa prima del lancio e avrai CarpD Pro a un prezzo più basso finché resti abbonato.',
      proJahr: 'all’anno',
      statt: 'invece di',
      monatHinweis: function (p) { return 'prezzo normale ' + p.jahr + ' dal lancio · oppure ' + p.monatImJahr + ' con pagamento mensile (12 × ' + p.monat + ')'; },
      preisFolgt: 'Prezzo in arrivo',
      punkte: ['Finché il tuo abbonamento continua', 'Badge da fondatore nell’app', 'Solo per la lista d’attesa – solo fino al lancio'],
      gratis: 'Si parte con 1 mese gratis',
      knopf: 'Assicurati il prezzo fondatore',
      bedingungen: 'Condizioni',
      formTitel: 'Assicurati il prezzo fondatore',
      email: 'Il tuo indirizzo e-mail', emailPh: 'tuo@email.it',
      vorname: 'Nome', optional: '(facoltativo)', vornamePh: 'Marco',
      geraet: 'Il tuo telefono', land: 'Il tuo paese', de: 'Germania', uk: 'Regno Unito',
      zustimmung: 'Voglio ricevere via e-mail informazioni su CarpD e sul mio prezzo fondatore (disiscrizione in qualsiasi momento). Maggiori dettagli nell’<a href="{d}#warteliste">informativa sulla privacy</a>.',
      senden: 'Assicurati il prezzo fondatore',
      klein: 'Riceverai un’e-mail di conferma. Il prezzo fondatore spetta solo agli indirizzi confermati.',
      danke: 'Sei dentro! Ora conferma il tuo indirizzo e-mail – su Gmail guarda anche in «Promozioni» e nella cartella spam. Al lancio, il 1º marzo 2027, ti invieremo il tuo prezzo fondatore via e-mail. Nell’app accedi preferibilmente con lo stesso indirizzo e-mail.',
      vorschau: 'Anteprima: qui verrebbe inviata l’e-mail di conferma. Non è stato inviato nulla.',
      fEmail: 'Controlla il tuo indirizzo e-mail.',
      fHaken: 'Spunta la casella.',
      fServer: 'Non ha funzionato. Riprova più tardi.',
      fNetz: 'Nessuna connessione. Riprova più tardi.',
      moment: 'Un momento …',
      beendet: 'L’offerta prezzo fondatore è terminata. Grazie a tutti i fondatori!',
      geschlossen: 'La lista d’attesa è chiusa – CarpD è disponibile! Chi si è iscritto prima del lancio può ancora attivare il prezzo fondatore nell’app fino al 15 marzo 2027 (Altro → CarpD Pro).',
      testVoll: 'Tutti i posti sono stati assegnati',
      testBeendet: 'Iscrizioni dei tester chiuse',
      testZuText: 'Grazie per l’interesse! Assicurati ora il prezzo fondatore.',
      kopfKnopf: 'Prezzo fondatore',
      aufruf: 'CarpD parte il {d}. Iscriviti ora alla lista d’attesa e assicurati il prezzo fondatore.',
      werbungVorab: 'Prezzo fondatore – solo fino al lancio:', werbungTitel: 'CarpD Pro a {p}', werbungJahr: 'all’anno.',
      datenschutz: 'privacy.html'
    }
  };

  // Bedingungen – wörtlich wie vorgegeben (Gratismonat: entschieden JA am 20.11.2026)
  var BEDINGUNGEN = {
    de: {
      titel: 'Gründerpreis CarpD Pro',
      punkte: [
        'CarpD Pro zum Gründerpreis von 39,99 € pro Jahr statt regulär 49,99 € pro Jahr bzw. 5,99 € pro Monat (12 × 5,99 € = 71,88 € im Jahr).',
        'Der Gründerpreis gilt, solange dein Abo ohne Unterbrechung läuft – vorbehaltlich Anpassungen durch App Store bzw. Google Play aufgrund von Steuer- oder Währungsänderungen.',
        'Das Abo verlängert sich nach den Bedingungen von App Store bzw. Google Play, bis du kündigst.',
        'Inklusive Gründerstatus (Abzeichen) in der App, solange das Gründer-Abo aktiv ist.',
        'Kündigst du oder läuft dein Abo aus, entfallen Gründerpreis und Gründerstatus. Ein späteres Abo ist nur zum dann gültigen Normalpreis möglich.',
        'Warteliste: Der Gründerpreis kann nur bis einschließlich 15.03.2027 abgeschlossen werden und nur mit der E-Mail-Adresse, die auf der Warteliste bestätigt wurde.',
        'Testangler: erhalten 1 Jahr CarpD Pro kostenlos. Danach können sie den Gründerpreis ohne Frist abschließen. Das Gratisjahr verlängert sich nicht automatisch und kostet nichts.',
        'Das Gründer-Abo startet mit 1 Monat gratis.',
        'Abschluss, Zahlung und Kündigung laufen über App Store bzw. Google Play. Kündigen kannst du jederzeit in deinen Store-Einstellungen.',
        'Gesetzliche Rechte (z. B. Widerrufsrecht) bleiben unberührt.'
      ]
    },
    en: {
      titel: 'CarpD Pro Founder Price',
      punkte: [
        // Preise in £ aus GRUENDER.preise.en – solange dort null steht, kommt der Hinweis „£ prices follow“
        (function (p) {
          return p.gruender
            ? 'CarpD Pro at the founder price of ' + p.gruender + ' per year instead of the regular ' + p.jahr + ' per year or ' + p.monat + ' per month (12 × ' + p.monat + ' = ' + p.monatImJahr + ' per year).'
            : 'CarpD Pro at a founder price per year in pounds (£), below the regular yearly and monthly price. The exact £ prices will be shown here before launch.';
        })(GRUENDER.preise.en),
        'The founder price applies as long as your subscription runs without interruption – subject to adjustments by the App Store or Google Play due to tax or currency changes.',
        'The subscription renews according to the terms of the App Store or Google Play until you cancel.',
        'Includes founder status (badge) in the app while the founder subscription is active.',
        'If you cancel or your subscription expires, the founder price and founder status end. A later subscription is only available at the regular price at that time.',
        'Waiting list: the founder price can only be purchased until 15 March 2027 (inclusive) and only with the email address confirmed on the waiting list.',
        'Test anglers: receive 1 year of CarpD Pro free of charge. Afterwards they can take the founder price with no deadline. The free year does not renew automatically and costs nothing.',
        'The founder subscription starts with 1 month free.',
        'Purchase, payment and cancellation are handled via the App Store or Google Play. You can cancel at any time in your store settings.',
        'Statutory rights (e.g. right of withdrawal) remain unaffected.'
      ]
    },
    hr: {
      titel: 'CarpD Pro osnivačka cijena',
      punkte: [
        'CarpD Pro po osnivačkoj cijeni od 39,99 € godišnje umjesto redovnih 49,99 € godišnje odnosno 5,99 € mjesečno (12 × 5,99 € = 71,88 € godišnje).',
        'Osnivačka cijena vrijedi dok god ti pretplata traje bez prekida – uz moguće prilagodbe od strane App Storea odnosno Google Playa zbog promjena poreza ili tečaja.',
        'Pretplata se produžuje prema uvjetima App Storea odnosno Google Playa dok je ne otkažeš.',
        'Uključuje status osnivača (značku) u aplikaciji dok je pretplata za osnivače aktivna.',
        'Ako otkažeš ili ti pretplata istekne, osnivačka cijena i status osnivača prestaju. Kasnija pretplata moguća je samo po tada važećoj redovnoj cijeni.',
        'Lista čekanja: osnivačku cijenu moguće je aktivirati samo do uključivo 15. 3. 2027. i samo s e-mail adresom potvrđenom na listi čekanja.',
        'Testeri: dobivaju 1 godinu CarpD Pro besplatno. Nakon toga mogu bez roka aktivirati osnivačku cijenu. Besplatna godina se ne produžuje automatski i ništa ne košta.',
        'Pretplata za osnivače počinje s 1 mjesecom besplatno.',
        'Aktivacija, plaćanje i otkazivanje idu preko App Storea odnosno Google Playa. Otkazati možeš u bilo kojem trenutku u postavkama trgovine.',
        'Zakonska prava (npr. pravo na odustanak) ostaju netaknuta.'
      ]
    },
    it: {
      titel: 'Prezzo fondatore CarpD Pro',
      punkte: [
        'CarpD Pro al prezzo fondatore di 39,99 € all’anno invece del prezzo normale di 49,99 € all’anno o 5,99 € al mese (12 × 5,99 € = 71,88 € all’anno).',
        'Il prezzo fondatore vale finché il tuo abbonamento continua senza interruzioni – salvo adeguamenti da parte di App Store o Google Play dovuti a variazioni fiscali o di cambio.',
        'L’abbonamento si rinnova secondo le condizioni di App Store o Google Play finché non lo disdici.',
        'Include lo status di fondatore (badge) nell’app finché l’abbonamento fondatore è attivo.',
        'Se disdici o il tuo abbonamento scade, il prezzo fondatore e lo status di fondatore decadono. Un abbonamento successivo è possibile solo al prezzo normale allora in vigore.',
        'Lista d’attesa: il prezzo fondatore può essere attivato solo fino al 15 marzo 2027 compreso e solo con l’indirizzo e-mail confermato nella lista d’attesa.',
        'Tester: ricevono 1 anno di CarpD Pro gratis. Dopo possono attivare il prezzo fondatore senza scadenza. L’anno gratuito non si rinnova automaticamente e non costa nulla.',
        'L’abbonamento fondatore parte con 1 mese gratis.',
        'Attivazione, pagamento e disdetta avvengono tramite App Store o Google Play. Puoi disdire in qualsiasi momento nelle impostazioni dello store.',
        'Restano salvi i diritti previsti dalla legge (ad es. il diritto di recesso).'
      ]
    }
  };

  // ---------- Hilfen ----------
  var suche = new URLSearchParams(location.search);
  // Vorschau: auf dem Mac (nicht carpd.de) wird nichts gesendet; ?datum=2027-01-02 und ?voll zum Ausprobieren
  // Auch der geheime Vorschau-Ordner auf carpd.de (z. B. /hr-vorschau-…/) schickt nichts
  var VORSCHAU = !/(^|\.)carpd\.de$/.test(location.hostname) || /vorschau/.test(location.pathname);
  var heute = (VORSCHAU && suche.get('datum')) || new Date().toLocaleDateString('sv-SE', { timeZone: 'Europe/Berlin' });
  function esc(s) { return String(s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }
  var EMAIL = /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/;

  // Kanal: ?kanal=messe / meta / … – sonst entscheidet der Server anhand von utm_source
  var KANAELE = ['landingpage', 'messe', 'meta', 'sonstiges'];
  var kanal = (suche.get('kanal') || '').toLowerCase();
  if (KANAELE.indexOf(kanal) < 0) kanal = '';
  var quelle = (suche.get('utm_source') || (kanal && kanal !== 'landingpage' ? kanal : '') || 'webseite').slice(0, 40);

  // ---------- Abschnitt bauen ----------
  function preisBlock(sp) {
    var t = T[sp], p = GRUENDER.preise[sp];
    if (!p.gruender) return '<p class="gp-preis"><span class="gp-neu">' + esc(t.preisFolgt) + '</span></p>';
    // Bewusst KEIN durchgestrichener Preis (gibt es vor dem Start noch nicht zu kaufen) – „regulär … ab dem Start“ darunter
    return '<p class="gp-preis"><span class="gp-neu">' + esc(p.gruender) + '</span><span class="gp-jahr">' + esc(t.proJahr) + '</span></p>' +
      '<p class="gp-unter">' + esc(t.monatHinweis(p)) + '</p>';
  }

  function bauen(ziel, sp, offen, pfad) {
    var t = T[sp], b = BEDINGUNGEN[sp];
    var vorn = ziel.getAttribute('data-vorn') === 'ja';
    var punkte = t.punkte.concat(GRUENDER.gratisMonat ? [t.gratis] : []);
    ziel.innerHTML =
      '<div class="breite gp">' +
        '<div class="gp-text">' +
          '<p class="gp-marke">Carp<span class="d">D</span> Pro · ' + ({ en: 'Founder price', hr: 'Osnivačka cijena', it: 'Prezzo fondatore' }[sp] || 'Gründerpreis') + '</p>' +
          '<h2>' + esc(vorn ? t.titelVorn : t.titel) + '</h2>' +
          '<p class="gp-einleitung">' + esc(t.einleitung) + '</p>' +
          preisBlock(sp) +
          '<ul class="gp-punkte">' + punkte.map(function (x) { return '<li>' + esc(x) + '</li>'; }).join('') + '</ul>' +
          '<details class="gp-bedingungen"><summary>' + esc(t.bedingungen) + '</summary>' +
            '<h3>' + esc(b.titel) + '</h3><ul>' + b.punkte.map(function (x) { return '<li>' + esc(x) + '</li>'; }).join('') + '</ul>' +
          '</details>' +
        '</div>' +
        '<div class="gp-seite">' +
          '<button class="knopf gp-oeffnen" type="button"' + (offen ? ' hidden' : '') + '>' + esc(t.knopf) + '</button>' +
          '<form class="formular gp-form" novalidate' + (offen ? '' : ' hidden') + '>' +
            '<h3>' + esc(t.formTitel) + '</h3>' +
            '<label class="feld">' + esc(t.email) + '<input type="email" name="email" placeholder="' + esc(t.emailPh) + '" autocomplete="email" required></label>' +
            '<label class="feld">' + esc(t.vorname) + ' <span class="gp-frei">' + esc(t.optional) + '</span><input type="text" name="vorname" maxlength="40" placeholder="' + esc(t.vornamePh) + '" autocomplete="given-name"></label>' +
            '<fieldset><legend>' + esc(t.geraet) + '</legend><div class="handy-wahl">' +
              '<label><input type="radio" name="handy" value="iphone"><span>iPhone</span></label>' +
              '<label><input type="radio" name="handy" value="android"><span>Android</span></label></div></fieldset>' +
            // Kroatische und italienische Seite: kein Länder-Knopf (Land = HR bzw. IT, wird unten mitgeschickt)
            (sp === 'hr' || sp === 'it' ? '' : '<fieldset><legend>' + esc(t.land) + '</legend><div class="handy-wahl">' +
              '<label><input type="radio" name="land" value="DE"' + (sp === 'de' ? ' checked' : '') + '><span>' + esc(t.de) + '</span></label>' +
              '<label><input type="radio" name="land" value="UK"' + (sp === 'en' ? ' checked' : '') + '><span>' + esc(t.uk) + '</span></label></div></fieldset>') +
            '<label class="zustimmung"><input type="checkbox" name="zustimmung"><span>' + t.zustimmung.replace('{d}', pfad + t.datenschutz) + '</span></label>' +
            // Zweites, freiwilliges Häkchen „Newsletter“ (Texte in newsletter.js – nur wenn die Seite es lädt)
            (window.CarpDNewsletter ? CarpDNewsletter.haken(sp) : '') +
            '<input type="text" name="firma" tabindex="-1" autocomplete="off" class="falle" aria-hidden="true">' +
            '<button class="knopf" type="submit">' + esc(t.senden) + '</button>' +
            '<p class="meldung" role="status"></p>' +
            '<p class="klein-text gp-klein">' + esc(t.klein) + '</p>' +
          '</form>' +
        '</div>' +
      '</div>';

    var knopf = ziel.querySelector('.gp-oeffnen'), f = ziel.querySelector('form'), m = ziel.querySelector('.meldung');
    knopf.addEventListener('click', function () { knopf.hidden = true; f.hidden = false; f.email.focus(); });
    f.addEventListener('submit', function (e) {
      e.preventDefault();
      var email = f.email.value.trim();
      if (!EMAIL.test(email)) return melden(m, t.fEmail);
      if (!f.zustimmung.checked) return melden(m, t.fHaken);
      if (VORSCHAU) return melden(m, t.vorschau + ' – ' + t.danke, true);
      var b = f.querySelector('button[type=submit]'); b.disabled = true; m.className = 'meldung'; m.textContent = t.moment;
      var wahl = function (n) { var x = f.querySelector('input[name=' + n + ']:checked'); return x ? x.value : null; };
      fetch(GRUENDER.server, {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          gruender: true, einwilligung: true, newsletter: !!(window.CarpDNewsletter && CarpDNewsletter.angehakt(f)),
          email: email, vorname: f.vorname.value.trim(),
          handy: wahl('handy'), land: sp === 'hr' ? 'HR' : sp === 'it' ? 'IT' : wahl('land'), kanal: kanal,
          quelle: quelle === 'webseite' && (sp === 'it' || sp === 'hr') ? 'webseite-' + sp : quelle,
          sprache: sp === 'hr' ? GRUENDER.hrMailSprache : sp === 'it' ? GRUENDER.itMailSprache : sp, firma: f.firma.value
        })
      }).then(function (r) { return r.json().then(function (d) { return r.ok && d.ok; }); })
        .then(function (ok) {
          if (ok) { melden(m, t.danke, true); f.reset(); }
          else melden(m, t.fServer);
        })
        .catch(function () { melden(m, t.fNetz); })
        .then(function () { b.disabled = false; });
    });
  }

  function melden(m, text, gut) { m.className = 'meldung'; void m.offsetWidth; m.className = 'meldung zeigen ' + (gut ? 'gut' : 'schlecht'); m.textContent = text; }

  // ---------- Phase bestimmen und Seite umstellen ----------
  // „unten“: Testangler ist Hauptaktion, Gründerpreis klein darunter
  // „vorn“:  Testangler voll ODER ab wechselAb → Gründerpreis oben, Testangler zeigt „Alle Plätze vergeben“
  // „aus“:   nach gruenderBis → nur noch Hinweis „Aktion beendet“
  function phase(voll) {
    if (heute > GRUENDER.gruenderBis) return 'aus';
    // Ab dem Start: keine neuen Einträge mehr (Plan: Gründerpreis nur für die Warteliste vor dem Start)
    if (heute >= GRUENDER.launch) return 'geschlossen';
    if (voll || heute >= GRUENDER.wechselAb) return 'vorn';
    return 'unten';
  }

  function anwenden(ziel, sp, pfad, voll, festOffen) {
    var p = phase(voll), t = T[sp];
    document.documentElement.setAttribute('data-gruender', p);
    if (p === 'aus' || p === 'geschlossen') {
      ziel.innerHTML = '<div class="breite gp-aus"><p>' + esc(p === 'aus' ? t.beendet : t.geschlossen) + '</p></div>';
      return;
    }
    ziel.setAttribute('data-vorn', p === 'vorn' || festOffen ? 'ja' : 'nein');
    bauen(ziel, sp, festOffen || p === 'vorn', pfad);

    // Startseite: bei „vorn“ den Abschnitt direkt unter den Start-Bereich holen, Knöpfe umstellen, Testangler schließen
    var test = document.getElementById('test');
    if (p === 'vorn' && test) {
      var start = document.querySelector('.start');
      if (start && start.parentNode) start.parentNode.insertBefore(ziel, start.nextSibling);
      test.classList.add('voll');
      var zuTitel = test.querySelector('.test-zu h3'), zuText = test.querySelector('.test-zu p');
      if (zuTitel) zuTitel.textContent = voll ? t.testVoll : t.testBeendet;
      if (zuText) zuText.textContent = t.testZuText;
      document.querySelectorAll('a[href="#test"], a[href="#formularOben"]').forEach(function (a) { a.setAttribute('href', '#gruender'); a.textContent = t.kopfKnopf; });
      // Besucher aus der Werbung: statt „1 Jahr Pro für Testangler“ der Gründerpreis als Überschrift (Preis aus GRUENDER)
      var hg = document.querySelector('.h-gp'), pr = GRUENDER.preise[sp];
      if (document.body.classList.contains('werbung')) {
        document.body.classList.remove('werbung');
        if (hg && pr.gruender) {
          hg.innerHTML = '<span class="vorab">' + esc(t.werbungVorab) + '</span>' + esc(t.werbungTitel.replace('{p}', pr.gruender)) + ' <em>' + esc(t.werbungJahr) + '</em>';
          document.body.classList.add('werbung-gp');
        }
      }
    }
  }

  // Datum für Texte („01.03.2027“ / „1 March 2027“ / „1. 3. 2027.“) – Fristen bleiben oben in GRUENDER
  function datumText(sp, iso) {
    var d = iso.split('-');
    if (sp === 'en') return +d[2] + ' ' + ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'][+d[1] - 1] + ' ' + d[0];
    if (sp === 'hr') return +d[2] + '. ' + (+d[1]) + '. ' + d[0] + '.';
    if (sp === 'it') return (+d[2] === 1 ? '1º' : +d[2]) + ' ' + ['gennaio', 'febbraio', 'marzo', 'aprile', 'maggio', 'giugno', 'luglio', 'agosto', 'settembre', 'ottobre', 'novembre', 'dicembre'][+d[1] - 1] + ' ' + d[0];
    return d[2] + '.' + d[1] + '.' + d[0];
  }

  // ---------- Start ----------
  window.CarpDGruender = {
    // Unterseiten (Funktionen, Preise): Testangler-Knöpfe nach dem Stichtag umstellen – wie auf der Startseite.
    // Ab wechselAb: Knopf → „Gründerpreis sichern“ (Startseite #gruender), Aufruf-Text [data-test-aufruf] → Warteliste.
    // Ab dem Start (launch): Testangler-Knöpfe und Aufruf ausblenden. Nur nach Datum, ohne Server-Anfrage.
    knoepfe: function (opt) {
      var sp = opt && (opt.sprache === 'en' || opt.sprache === 'hr' || opt.sprache === 'it') ? opt.sprache : 'de';
      var t = T[sp] || T.de, p = phase(VORSCHAU && suche.has('voll'));
      if (p === 'unten') return;
      document.documentElement.setAttribute('data-gruender', p);
      var vorn = p === 'vorn';
      document.querySelectorAll('a[href="index.html#test"]').forEach(function (a) {
        if (vorn) { a.setAttribute('href', 'index.html#gruender'); a.textContent = t.kopfKnopf; } else a.style.display = 'none';
      });
      document.querySelectorAll('[data-test-aufruf]').forEach(function (el) {
        if (vorn) el.textContent = t.aufruf.replace('{d}', datumText(sp, GRUENDER.launch)); else el.style.display = 'none';
      });
    },

    starten: function (opt) {
      var ziel = document.getElementById('gruender');
      if (!ziel) return;
      var sp = opt && (opt.sprache === 'en' || opt.sprache === 'hr' || opt.sprache === 'it') ? opt.sprache : 'de';
      var pfad = (opt && opt.pfad) || '';
      var festOffen = !!(opt && opt.offen);
      // Vorschau: ?voll tut so, als wären alle Testangler-Plätze weg
      if (VORSCHAU) return anwenden(ziel, sp, pfad, suche.has('voll'), festOffen);
      anwenden(ziel, sp, pfad, false, festOffen);
      // Testangler voll? Server fragen (wie bisher) – dann umschalten
      // Dieselbe Anfrage wie das Testangler-Formular auf der Seite – nur einmal stellen (window.__carpdStand)
      (function (l) { var c = window.__carpdStand = window.__carpdStand || {}; return c[l] || (c[l] = fetch(GRUENDER.server + '?stand=1&land=' + l).then(function (r) { return r.json(); })); })(sp === 'en' ? 'UK' : 'DE')
        .then(function (d) { if (d && d.voll) anwenden(ziel, sp, pfad, true, festOffen); })
        .catch(function () {});
    }
  };
})();
