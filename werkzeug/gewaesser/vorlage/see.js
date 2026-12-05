// CarpD-Gewässerseiten: Live-Werte beim Öffnen – Luftdruck mit Trend, Wind, Beißindex, Wetter, Sonne, Mond.
// Gerechnet wie in der App, damit beide dasselbe zeigen:
//   Luftdruck/Trend: src/wetter/openMeteo.ts (Trend = Änderung über 72 Std., ab 3 hPa steigend/fallend)
//   Wassertemperatur (nur intern für den Beißindex – angezeigt wird sie in der App mit Pro): src/wetter/wasser.ts
//   Beißindex: src/beissindex/beissindex.ts (Faustregel-Gewichte; ohne eigenes Ufer und ohne gelernte Gewichte)
//   Sonne und Mond: src/wetter/himmel.ts
// Das Wetter kommt über unsere Funktion „wetter“ (Open-Meteo mit Lizenz, Supabase EU). Open-Meteo sieht nur die
// auf etwa 1 km gerundeten Koordinaten des Sees, nie die Adresse der Besucher. Kein Cookie, nichts wird gespeichert.

import { getMoonIllumination, getMoonTimes, getPosition, getTimes } from './suncalc.js';

const FUNKTION = 'https://pajfamucnxdhnhrekykr.supabase.co/functions/v1/wetter';
const seite = document.getElementById('see');
const lat = Number(seite.dataset.lat);
const lon = Number(seite.dataset.lon);
const ha = Number(seite.dataset.ha);

const TAG_MS = 86400000;
const zwei = (n) => String(n).padStart(2, '0');
const uhrzeit = (d) => (d && !isNaN(d) ? `${zwei(d.getHours())}:${zwei(d.getMinutes())}` : '–');
const zahl = (x, stellen = 0) => x.toLocaleString('de-DE', { minimumFractionDigits: stellen, maximumFractionDigits: stellen });
const tag = (ms) => {
  const d = new Date(ms);
  return `${d.getFullYear()}-${zwei(d.getMonth() + 1)}-${zwei(d.getDate())}`;
};

// Nur in der Vorschau auf dem Mac (127.0.0.1): direkt bei Open-Meteo, solange der Server noch keinen Schlüssel hat.
// Online (carpd.de) immer über unseren Server – das kostenlose Open-Meteo ist nur für private Nutzung.
const VORSCHAU = location.hostname === '127.0.0.1' || location.hostname === 'localhost';

async function holen(abfrage) {
  const abbruch = new AbortController();
  const uhr = setTimeout(() => abbruch.abort(), 12000);
  try {
    if (VORSCHAU) {
      const direkt = await fetch(`https://api.open-meteo.com/v1/forecast?${abfrage}`, { signal: abbruch.signal });
      if (!direkt.ok) throw new Error(`Wetter: ${direkt.status}`);
      return await direkt.json();
    }
    // text/plain: keine Vorab-Anfrage des Browsers nötig, die Funktion liest den Inhalt trotzdem als JSON
    const antwort = await fetch(FUNKTION, {
      method: 'POST',
      headers: { 'Content-Type': 'text/plain' },
      body: JSON.stringify({ abfrage }),
      signal: abbruch.signal,
    });
    if (!antwort.ok) throw new Error(`Wetter: ${antwort.status}`);
    return await antwort.json();
  } finally {
    clearTimeout(uhr);
  }
}

// ---------- Wassertemperatur (geschätzt) wie in src/wetter/wasser.ts ----------

function traegheitTage(flaecheHa) {
  if (!flaecheHa) return 7;
  if (flaecheHa < 1) return 3;
  if (flaecheHa < 10) return 4;
  if (flaecheHa < 100) return 5;
  return 9;
}

function gleichgewicht(t) {
  if (t.sonne === null) return t.luft;
  const sonneWatt = (t.sonne * 1e6) / 86400;
  const windMs = (t.wind ?? 10) / 3.6;
  const austausch = 20 + 4 * windMs;
  const bilanz = 0.9 * sonneWatt - 60;
  return t.luft + Math.min(3, Math.max(-2, bilanz / austausch));
}

function wasserSchaetzen(tage, traegheit) {
  if (tage.length < 14) return null;
  let wasser = tage.slice(0, 7).reduce((a, b) => a + gleichgewicht(b), 0) / 7;
  for (const t of tage.slice(7)) wasser += (gleichgewicht(t) - wasser) / traegheit;
  return Math.min(30, Math.max(1, wasser));
}

// ---------- Beißindex wie in src/beissindex/beissindex.ts ----------

const GEWICHTE = { druck: 25, wasser: 20, zeit: 20, wind: 15, wolken: 10, mond: 10 };

function druckWert(aenderung12, luftdruck) {
  let wert;
  if (aenderung12 <= -3) wert = 0.6;
  else if (aenderung12 <= -0.5) wert = 1;
  else if (aenderung12 < 0.5) wert = 0.65;
  else if (aenderung12 < 3) wert = 0.4;
  else wert = 0.2;
  if (luftdruck >= 1025 && wert > 0.4) wert *= 0.8;
  return wert;
}

function wasserWert(grad) {
  if (grad === null) return 0.5;
  if (grad < 8) return 0.15;
  if (grad < 10) return 0.35;
  if (grad < 15) return 0.6;
  if (grad <= 24) return 1;
  if (grad <= 26) return 0.7;
  return 0.4;
}

function zeitWert(zeit, bewoelkung) {
  const hoehe = (getPosition(new Date(zeit), lat, lon).altitude * 180) / Math.PI;
  if (hoehe < -12) return 0.9;
  if (hoehe < 6) return 1;
  if (bewoelkung >= 70) return 0.55;
  return hoehe > 40 ? 0.25 : 0.35;
}

// Ohne eigenes Ufer (das kennt nur die App): wie in der App mit „kein Ufer“
function windWert(kmh) {
  if (kmh > 35) return 0.3;
  if (kmh < 3) return 0.5;
  return 0.7;
}

function wolkenWert(bewoelkung, regen) {
  if (regen > 4) return 0.5;
  let wert = bewoelkung >= 60 ? 0.9 : bewoelkung >= 30 ? 0.7 : 0.45;
  if (regen >= 0.2) wert = Math.min(1, wert + 0.1);
  return wert;
}

function mondWert(zeit) {
  const licht = getMoonIllumination(new Date(zeit)).fraction;
  return licht < 0.15 || licht > 0.85 ? 1 : 0.5;
}

function beissindex({ zeit, luftdruck, aenderung12, wasser, bewoelkung, regen, windKmh }) {
  const teile = {
    druck: druckWert(aenderung12, luftdruck),
    wasser: wasserWert(wasser),
    zeit: zeitWert(zeit, bewoelkung),
    wind: windWert(windKmh),
    wolken: wolkenWert(bewoelkung, regen),
    mond: mondWert(zeit),
  };
  const summe = Object.values(GEWICHTE).reduce((a, b) => a + b, 0);
  let wert = Object.keys(GEWICHTE).reduce((a, k) => a + teile[k] * GEWICHTE[k], 0) / summe;
  if (wasser !== null && wasser < 10) wert *= 0.55 + 0.45 * teile.wasser;
  if (wasser !== null && wasser > 26) wert *= 0.7 + 0.3 * teile.wasser;
  return Math.round(wert * 100);
}

const stufe = (p) => (p >= 80 ? 'sehr gut' : p >= 60 ? 'gut' : p >= 40 ? 'okay' : 'mäßig');

// ---------- Sonne und Mond wie in src/wetter/himmel.ts ----------

function phasenName(phase) {
  if (phase < 0.03 || phase > 0.97) return 'Neumond';
  if (phase < 0.22) return 'Zunehmende Sichel';
  if (phase < 0.28) return 'Erstes Viertel';
  if (phase < 0.47) return 'Zunehmender Mond';
  if (phase < 0.53) return 'Vollmond';
  if (phase < 0.72) return 'Abnehmender Mond';
  if (phase < 0.78) return 'Letztes Viertel';
  return 'Abnehmende Sichel';
}

const RICHTUNG = ['Nord', 'Nordost', 'Ost', 'Südost', 'Süd', 'Südwest', 'West', 'Nordwest'];
const himmelsrichtung = (grad) => RICHTUNG[Math.round(grad / 45) % 8];

function vorzeichen(wert) {
  const gerundet = Math.round(wert * 10) / 10;
  if (gerundet === 0) return '±0';
  return (gerundet > 0 ? '+' : '−') + zahl(Math.abs(gerundet), 1);
}

const PFEIL = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 2l6.5 8.5h-4.5V22h-4V10.5H5.5z"/></svg>';
const TREND_PFEIL = { steigend: 45, fallend: 135, stabil: 90 };

function kachel(id, wert, unter) {
  const k = document.getElementById(id);
  k.querySelector('.wert').innerHTML = wert;
  k.querySelector('.unter').innerHTML = unter;
}

function himmelZeigen() {
  const jetzt = new Date();
  const versatz = -jetzt.getTimezoneOffset();
  const sonne = getTimes(jetzt, lat, lon, 0, versatz);
  const morgen = getTimes(new Date(jetzt.getTime() + TAG_MS), lat, lon, 0, versatz);
  // Groß die nächste Zeit, darunter die andere
  if (jetzt < sonne.sunrise) kachel('k-sonne', uhrzeit(sonne.sunrise), `<b>Aufgang</b><br>Untergang ${uhrzeit(sonne.sunset)}`);
  else if (jetzt < sonne.sunset) kachel('k-sonne', uhrzeit(sonne.sunset), `<b>Untergang</b><br>Aufgang war ${uhrzeit(sonne.sunrise)}`);
  else kachel('k-sonne', uhrzeit(morgen.sunrise), `<b>Aufgang morgen</b><br>Untergang war ${uhrzeit(sonne.sunset)}`);

  const licht = getMoonIllumination(jetzt);
  const mond = getMoonTimes(jetzt, lat, lon, versatz);
  kachel('k-mond', `${zahl(Math.round(licht.fraction * 100))} <small>% beleuchtet</small>`,
    `<b>${phasenName(licht.phase)}</b><br>Aufgang ${uhrzeit(mond.rise)}, Untergang ${uhrzeit(mond.set)}`);
}

async function wetterZeigen() {
  const jetzt = Date.now();
  const stunden = new URLSearchParams({
    latitude: lat.toFixed(2),
    longitude: lon.toFixed(2),
    hourly: 'temperature_2m,pressure_msl,wind_speed_10m,wind_direction_10m,cloud_cover,precipitation,wind_gusts_10m',
    past_days: '3',
    forecast_days: '1',
    timeformat: 'unixtime',
  });
  const tageAbfrage = new URLSearchParams({
    latitude: lat.toFixed(2),
    longitude: lon.toFixed(2),
    daily: 'temperature_2m_mean,shortwave_radiation_sum,wind_speed_10m_mean',
    start_date: tag(jetzt - 35 * TAG_MS),
    end_date: tag(jetzt),
    timezone: 'auto',
  });
  const [a, t] = await Promise.all([holen(stunden.toString()), holen(tageAbfrage.toString()).catch(() => null)]);
  const h = a.hourly;
  let i = -1;
  for (let k = h.time.length - 1; k >= 0; k--) if (h.time[k] <= jetzt / 1000) { i = k; break; }
  if (i < 0) throw new Error('Keine Stunde passt');

  // Luftdruck: Trend über 3 Tage (wie in der App), angezeigt mit der Änderung in 24 und 3 Stunden.
  // „über 3 Tage“ steht dabei, weil der Trend sonst wie ein Fehler wirkt (z. B. „steigend“ über „24 Std.: −3,4“).
  const verlauf = h.pressure_msl.slice(Math.max(0, i - 72), i + 1);
  const aenderung = verlauf[verlauf.length - 1] - verlauf[0];
  const trend = aenderung >= 3 ? 'steigend' : aenderung <= -3 ? 'fallend' : 'stabil';
  const in_ = (std) => verlauf[verlauf.length - 1] - verlauf[Math.max(0, verlauf.length - 1 - std)];
  kachel('k-druck', `${Math.round(h.pressure_msl[i])} <small>hPa</small>`,
    `<span class="pfeil" style="transform:rotate(${TREND_PFEIL[trend]}deg)">${PFEIL}</span><b>${trend}</b><br>über 3 Tage<br>24 Std.: ${vorzeichen(in_(24))}<br>3 Std.: ${vorzeichen(in_(3))}`);

  // Wind: Pfeil zeigt, wohin der Wind weht
  const richtung = h.wind_direction_10m[i];
  const boeen = h.wind_gusts_10m?.[i];
  kachel('k-wind', `${zahl(Math.round(h.wind_speed_10m[i]))} <small>km/h</small>`,
    `<span class="pfeil" style="transform:rotate(${(richtung + 180) % 360}deg)">${PFEIL}</span>aus <b>${himmelsrichtung(richtung)}</b>` +
    (typeof boeen === 'number' ? `<br>Böen ${zahl(Math.round(boeen))} km/h` : ''));

  // Wetter
  const wolken = h.cloud_cover[i];
  const regen = h.precipitation[i];
  const himmel = wolken < 20 ? 'klar' : wolken < 50 ? 'leicht bewölkt' : wolken < 85 ? 'bewölkt' : 'bedeckt';
  // „|| 0“: aus −0,3 °C wird 0 statt „-0“
  kachel('k-wetter', `${zahl(Math.round(h.temperature_2m[i]) || 0)} <small>°C</small>`,
    `${himmel}, ${regen >= 0.1 ? `Regen ${zahl(regen, 1)} mm` : 'kein Regen'}`);

  // Beißindex jetzt (Stunde 0 wie in der App: Beginn der aktuellen Stunde)
  let tage = [];
  if (t && t.daily) {
    const d = t.daily;
    d.temperature_2m_mean.forEach((luft, k) => {
      if (luft === null) return;
      tage.push({ luft, sonne: d.shortwave_radiation_sum?.[k] ?? null, wind: d.wind_speed_10m_mean?.[k] ?? null });
    });
  }
  const wasser = wasserSchaetzen(tage, traegheitTage(ha));
  const pos = verlauf.length - 1;
  const punkte = beissindex({
    zeit: h.time[i] * 1000,
    luftdruck: h.pressure_msl[i],
    aenderung12: verlauf[pos] - verlauf[Math.max(0, pos - 12)],
    wasser,
    bewoelkung: wolken,
    regen,
    windKmh: h.wind_speed_10m[i],
  });
  kachel('k-beiss', `${punkte} <small>von 100</small>`,
    `<b>${stufe(punkte)}</b><br><a class="pro" href="#mehr">Beste Zeit: in der App</a>`);

  document.getElementById('stand').textContent = `Stand: ${uhrzeit(new Date())} Uhr. Wetterdaten: Open-Meteo.com`;
}

himmelZeigen();
wetterZeigen().catch(() => {
  document.getElementById('stand').textContent = 'Wetter gerade nicht erreichbar – bitte später neu laden. Sonne und Mond stimmen trotzdem.';
});
