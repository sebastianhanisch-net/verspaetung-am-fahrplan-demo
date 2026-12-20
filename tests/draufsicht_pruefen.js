/* Prüft das Skript der Draufsicht ohne Browser:  node draufsicht_pruefen.js seite.html
   1. Auswertung je Szene zu vielen Zeiten gegen eine unabhängige Zählung aus den Rohfeldern der Fahrzeuge, Zeichnen gegen einen Ersatz-Zeichenkontext (nur endliche Zahlen).
   2. Bedienung: das Skript der Seite läuft gegen ein nachgebautes document/window (Abspielen, Ereignissprung, Neustart, Tempo, Schieber, Tastatur, reduzierte Bewegung). */
"use strict";
var fs = require("fs");
var vm = require("vm");

var html = fs.readFileSync(process.argv[2], "utf-8");
function block(id) {
  var m = html.match(new RegExp('<script id="' + id + '"[^>]*>([\\s\\S]*?)</script>'));
  if (!m) { throw new Error("Block " + id + " fehlt"); }
  return m[1];
}
var fehler = [], pruefungen = 0;
function fordere(ok, text) { pruefungen++; if (!ok && fehler.length < 12) { fehler.push(text); } }

var texte = [], gezeichnet = { kreise: 0, striche: 0 };
function kontext() {
  var z = {};
  ["save", "restore", "beginPath", "closePath", "rect", "clip", "moveTo", "lineTo", "arc", "stroke", "fill", "fillRect", "strokeRect", "setLineDash", "setTransform", "translate", "rotate"].forEach(function (n) {
    z[n] = function () {
      for (var i = 0; i < arguments.length; i++) {
        var a = arguments[i];
        if (typeof a === "number") { fordere(isFinite(a), n + " bekommt " + a); }
      }
      if (n === "arc") { gezeichnet.kreise++; }
      if (n === "stroke") { gezeichnet.striche++; }
    };
  });
  z.fillText = function (t, x, y) { texte.push(String(t)); fordere(isFinite(x) && isFinite(y), "fillText " + t + " " + x + " " + y); };
  z.measureText = function (t) { return { width: 6 * String(t).length }; };
  return z;
}

var daten = JSON.parse(block("daten"));
var modul = { exports: {} };
vm.runInNewContext(block("kern"), { module: modul, Math: Math, parseInt: parseInt, String: String });
var Kern = modul.exports;

/* unabhängige Zählung aus den Rohfeldern: jedes Fahrzeug hat zu jeder Zeit genau einen Zustand */
function zustand(f, t) {
  if (f.soll > t) { return "fahrplan"; }
  if (f.an === null || f.an > t) { return "unterwegs"; }
  if (f.be === null || f.be > t) { return "schlange"; }
  if (f.en === null || f.en > t) { return "bedienung"; }
  return "fertig";
}
function zaehle(sz, t) {
  var z = { ang: 0, beg: 0, fer: 0, sum: 0, unterwegs: 0, schlange: 0, bedient: 0, erster: null };
  sz.fahrzeuge.forEach(function (f) {
    if (f.an !== null && f.an >= sz.von && f.an <= t) { z.ang++; }
    if (f.be !== null && f.be >= sz.von && f.be <= t) { z.beg++; z.sum += f.be - f.an; }
    if (f.en !== null && f.en >= sz.von && f.en <= t) { z.fer++; }
    var s = zustand(f, t);
    if (s === "unterwegs") { z.unterwegs++; }
    if (s === "schlange") { z.schlange++; if (z.erster === null || f.an < z.erster) { z.erster = f.an; } }
    if (s === "bedienung") { z.bedient++; }
  });
  return z;
}

daten.felder.forEach(function (feld) {
  var sz = feld.szene, kopf = sz.kopf, dauer = sz.bis - sz.von, c = kopf.c, i, s;
  Kern.vorbereiten(sz);
  var zeiten = [sz.von, sz.bis];
  for (i = 0; i <= 120; i++) { zeiten.push(sz.von + dauer * i / 120 + 0.0137 * (i % 5)); }
  sz.fahrzeuge.forEach(function (f) {                   // genau auf den Ereignissen und knapp davor und danach
    [f.an, f.be, f.en].forEach(function (x) { if (x !== null) { zeiten.push(x, x - 1e-9, x + 1e-9); } });
  });
  zeiten.forEach(function (t) {
    var z = Kern.auswerten(sz, t), r = zaehle(sz, z.t);
    fordere(z.t >= sz.von && z.t <= sz.bis, "Zeit liegt im Ausschnitt");
    fordere(z.zaehler.angekommen === r.ang && z.zaehler.begonnen === r.beg && z.zaehler.fertig === r.fer, "Zähler bei t=" + z.t + ": " + JSON.stringify(z.zaehler) + " gegen " + JSON.stringify(r));
    fordere(Math.abs(z.zaehler.wartezeitSumme - r.sum) < 1e-9, "Wartezeitsumme bei t=" + z.t);
    fordere(z.jetzt.schlange === r.schlange && z.jetzt.unterwegs === r.unterwegs && z.jetzt.belegt === r.bedient, "Stand bei t=" + z.t + ": " + JSON.stringify(z.jetzt) + " gegen " + JSON.stringify(r));
    fordere(r.erster === null ? z.jetzt.erster === 0 : Math.abs(z.jetzt.erster - (z.t - r.erster)) < 1e-9, "Erster wartet seit, bei t=" + z.t);
    fordere(z.schlange.every(function (f, j) { return j === 0 || z.schlange[j - 1].k < f.k; }), "Warteschlange in der Reihenfolge der Ankunft");
    var belegt = 0;
    z.bedienung.forEach(function (f, j) {
      if (f) { belegt++; fordere(f.bed === j && f.be <= z.t && (f.en === null || f.en > z.t), "Bediener " + j + " bedient zu Unrecht"); }
    });
    fordere(belegt === z.jetzt.belegt && z.bedienung.length === c, "Bedienerzahl");
    fordere(z.schlange.every(function (f) { return f.an <= z.t && (f.be === null || f.be > z.t); }), "Schlange zu Unrecht");
    fordere(z.unterwegs.every(function (f) { return f.soll <= z.t && (f.an === null || f.an > z.t); }), "unterwegs zu Unrecht");
  });
  var ende = Kern.auswerten(sz, sz.bis);
  fordere(ende.zaehler.angekommen === sz.summe.angekommen && ende.zaehler.begonnen === sz.summe.begonnen && ende.zaehler.fertig === sz.summe.fertig &&
    Math.abs(ende.zaehler.wartezeitSumme - sz.summe.wartezeit_summe) < 1e-9 && ende.zaehler.mitWartezeit === sz.summe.mit_wartezeit, "Zähler am Ende gegen summe: " + JSON.stringify(ende.zaehler) + " " + JSON.stringify(sz.summe));
  fordere(ende.jetzt.schlange === sz.ende.schlange && ende.jetzt.unterwegs === sz.ende.unterwegs && ende.jetzt.belegt === sz.ende.in_bedienung, "Stand am Ende gegen ende");
  var anfang = Kern.auswerten(sz, sz.von);
  fordere(anfang.zaehler.angekommen === 0 || sz.fahrzeuge.some(function (f) { return f.an === sz.von; }), "Zähler am Anfang");
  // Ereignisse: aufsteigend, ohne Doppelte, im Ausschnitt
  fordere(sz._ereignisse.every(function (x, j) { return x >= 0 && x < dauer + 1e-9 && (j === 0 || x > sz._ereignisse[j - 1]); }), "Ereignisliste");
  // Zeichnen: Zwischenstände, drei Breiten, hell und dunkel
  for (i = 0; i <= 24; i++) {
    var t = sz.von + dauer * i / 24;
    var zz = Kern.auswerten(sz, t);
    [300, 560, 900].forEach(function (w) {
      [false, true].forEach(function (dunkel) {
        texte = [];
        Kern.zeichneFeld(kontext(), w, Kern.hoehe(w), sz, zz, Kern.palette(dunkel), { reduziert: (i % 2) === 0 });
        fordere(texte.some(function (x) { return /^Warteschlange: \d+$/.test(x); }), "Warteschlange beschriftet");
        fordere(texte.some(function (x) { return /^Unterwegs: \d+$/.test(x); }), "Unterwegs beschriftet");
        fordere(texte.filter(function (x) { return /^B\d+$/.test(x); }).length === c, "Beschriftung der Bediener");
        fordere(texte.indexOf("Fahrplan") >= 0 && texte.indexOf("Ankunft") >= 0, "Beschriftung des Zeitstrahls");
      });
    });
  }
  ["dreieck", "punkt-da", "punkt-unterwegs", "linie", "jetzt", "schlange", "bediener-arbeitet", "bediener-frei"].forEach(function (art) { Kern.symbol(kontext(), art, 44, 30, Kern.palette(false)); });
  fordere(gezeichnet.kreise > 0 && gezeichnet.striche > 0, "es wurde gezeichnet");
  fordere(Kern.beschreibung(sz, Kern.auswerten(sz, sz.von + 5)).indexOf("Bediener belegt") > 0, "Text für Screenreader");
});

// Bedienung
function element(tag) {
  var e = { tagName: String(tag).toUpperCase(), children: [], attrs: {}, listeners: {}, style: {}, value: "", max: "", open: false, textContent: "", clientWidth: 560 };
  e.appendChild = function (c) { e.children.push(c); return c; };
  e.setAttribute = function (k, v) { e.attrs[k] = String(v); };
  e.getAttribute = function (k) { return e.attrs[k]; };
  e.addEventListener = function (n, f) { (e.listeners[n] = e.listeners[n] || []).push(f); };
  e.classList = { add: function () {} };
  e.getContext = kontext;
  e.querySelectorAll = function (name) {
    var aus = [];
    (function suche(k) { k.children.forEach(function (c) { if (c.tagName === name.toUpperCase()) { aus.push(c); } suche(c); }); })(e);
    return aus;
  };
  return e;
}
function bedienung(reduziert) {
  var ids = {};
  ["b-anfang", "b-zurueck", "b-spiel", "b-vor", "regler", "zeit-text", "felder", "legende", "legendenkasten", "sr-text", "daten"].forEach(function (id) {
    ids[id] = element(id === "daten" ? "script" : "div");
  });
  ids.tempo = element("select");
  ["1", "2", "4", "8", "16"].forEach(function (v) { var o = element("option"); o.value = v; ids.tempo.appendChild(o); });
  ids.tempo.value = "4";
  ids.daten.textContent = block("daten");
  var rahmen = null;
  var dokument = element("document");
  dokument.getElementById = function (id) { return ids[id]; };
  dokument.createElement = element;
  dokument.documentElement = element("html");
  var fenster = { requestAnimationFrame: function (f) { rahmen = f; }, addEventListener: function () {}, devicePixelRatio: 1 };
  if (reduziert !== undefined) { fenster.matchMedia = function () { return { matches: reduziert }; }; }
  vm.runInNewContext(block("ui"), { document: dokument, window: fenster, Kern: Kern, Math: Math, JSON: JSON, Date: Date, Number: Number, String: String, Object: Object });
  var jetzt = 0;
  return {
    ids: ids, dokument: dokument,
    klick: function (id) { ids[id].listeners.click.forEach(function (f) { f(); }); },
    bild: function (ms) { jetzt += ms; var f = rahmen; rahmen = null; f(jetzt); },
    taste: function (key, extra) {
      var ev = { key: key, code: key === " " ? "Space" : key, target: { tagName: "BODY" }, shiftKey: false, ctrlKey: false, metaKey: false, altKey: false, verhindert: false, preventDefault: function () { this.verhindert = true; } };
      Object.keys(extra || {}).forEach(function (k) { ev[k] = extra[k]; });
      (dokument.listeners.keydown || []).forEach(function (f) { f(ev); });
      return ev;
    }
  };
}
var dauer = Math.min.apply(null, daten.felder.map(function (f) { return f.szene.bis - f.szene.von; }));
var alleEreignisse = [];
daten.felder.forEach(function (f) { alleEreignisse = alleEreignisse.concat(Kern.vorbereiten(f.szene)._ereignisse); });
alleEreignisse.sort(function (a, b) { return a - b; });
alleEreignisse = alleEreignisse.filter(function (x, i) { return i === 0 || x !== alleEreignisse[i - 1]; });
function stufe(u) { return Number(u.ids.regler.value) / 10; }

[undefined, false, true].forEach(function (reduziert) {
  var u = bedienung(reduziert), ids = u.ids, name = "Bedienung (reduziert=" + reduziert + ")";
  u.bild(16);
  fordere(ids.felder.children.length === daten.felder.length, name + ": Felderzahl");
  fordere(ids.regler.max === String(Math.round(dauer * 10)), name + ": Reglerende " + ids.regler.max);
  fordere(ids["zeit-text"].textContent === "Anfang", name + ": Startzeit " + ids["zeit-text"].textContent);
  fordere(ids.tempo.value === (reduziert ? "1" : "4"), name + ": Starttempo " + ids.tempo.value);
  fordere(ids.legende.children.length === 8, name + ": Legende");
  u.klick("b-spiel"); u.bild(16);
  fordere(ids["b-spiel"].textContent === "Pause", name + ": Knopf zeigt Pause");
  for (var i = 0; i < 50; i++) { u.bild(100); }                    // 5 s Echtzeit
  var lauf = stufe(u);
  if (!reduziert) { fordere(lauf >= 5 * 4 - 0.2 && lauf <= 5 * 4 + 0.2, name + ": nach 5 s Wiedergabe steht der Schieber bei " + lauf); }
  else { fordere(lauf > 0 && alleEreignisse.some(function (x) { return Math.abs(x - lauf) < 0.06; }), name + ": ohne Bewegung steht der Schieber auf einem Ereignis (" + lauf + ")"); }
  fordere(/^Zeit \d+,\d von \d+$/.test(ids["zeit-text"].textContent), name + ": Zeittext " + ids["zeit-text"].textContent);
  u.klick("b-spiel"); u.bild(16);
  fordere(ids["b-spiel"].textContent === "Abspielen", name + ": Knopf zeigt Abspielen");
  var s = stufe(u);
  fordere(Math.abs(s - lauf) < 0.11, name + ": Pause hält (" + lauf + " nach " + s + ")");
  u.klick("b-vor"); u.bild(16);
  var nach = stufe(u), erwartet = alleEreignisse.filter(function (x) { return x > s + 0.05; })[0];
  fordere(Math.abs(nach - erwartet) < 0.06, name + ": nächstes Ereignis (" + s + " nach " + nach + ", erwartet " + erwartet + ")");
  u.klick("b-zurueck"); u.bild(16);
  var davor = alleEreignisse.filter(function (x) { return x < erwartet - 1e-9; });                 // der Schieber zeigt nur Zehntel: gegen das genaue Ereignis prüfen
  var voriges = davor.length ? davor[davor.length - 1] : 0;
  fordere(Math.abs(stufe(u) - voriges) < 0.06, name + ": voriges Ereignis (" + stufe(u) + ", erwartet " + voriges + ")");
  u.klick("b-anfang"); u.bild(16);
  fordere(stufe(u) === 0 && ids["zeit-text"].textContent === "Anfang", name + ": Neustart");
  u.klick("b-zurueck"); u.bild(16);
  fordere(stufe(u) === 0, name + ": nicht vor den Anfang");
  ids.regler.value = String(Math.round(dauer * 10)); ids.regler.listeners.input.forEach(function (f) { f(); }); u.bild(16);
  fordere(ids["zeit-text"].textContent === "Zeit " + dauer.toFixed(1).replace(".", ",") + " von " + Math.round(dauer), name + ": Schieber ans Ende (" + ids["zeit-text"].textContent + ")");
  u.klick("b-vor"); u.bild(16);
  fordere(stufe(u) === dauer, name + ": nicht über das Ende");
  u.klick("b-spiel"); u.bild(16); u.bild(100);
  fordere(stufe(u) < 5, name + ": Abspielen am Ende beginnt von vorn: " + ids.regler.value);
  u.klick("b-spiel"); u.bild(16);
  // Tastatur
  var ev = u.taste(" "); u.bild(16);
  fordere(ev.verhindert && ids["b-spiel"].textContent === "Pause", name + ": Leertaste startet");
  u.taste(" "); u.bild(16);
  fordere(ids["b-spiel"].textContent === "Abspielen", name + ": Leertaste stoppt");
  u.taste("Home"); u.bild(16);
  u.taste("ArrowRight"); u.bild(16);
  fordere(Math.abs(stufe(u) - alleEreignisse[0]) < 0.06, name + ": Pfeil rechts springt zum ersten Ereignis");
  var vor = stufe(u);
  u.taste("ArrowRight", { shiftKey: true }); u.bild(16);
  fordere(Math.abs(stufe(u) - (vor + 1)) < 0.06, name + ": Umschalt + Pfeil rechts geht eine Bedienzeit");
  u.taste("ArrowLeft", { shiftKey: true }); u.bild(16);
  fordere(Math.abs(stufe(u) - vor) < 0.06, name + ": Umschalt + Pfeil links");
  u.taste("End"); u.bild(16);
  fordere(stufe(u) === dauer, name + ": Ende");
  u.taste("Home"); u.bild(16);
  fordere(stufe(u) === 0, name + ": Pos1");
  var vorher = ids.tempo.value; u.taste("+"); u.bild(16);
  fordere(Number(ids.tempo.value) > Number(vorher) || vorher === "16", name + ": Plus erhöht das Tempo");
  u.taste("-"); u.taste("-"); u.taste("-"); u.taste("-"); u.taste("-"); u.bild(16);
  fordere(ids.tempo.value === "1", name + ": Minus senkt das Tempo bis 1 Bedienzeit/s");
  var knopf = u.taste(" ", { target: { tagName: "BUTTON" } });
  fordere(!knopf.verhindert, name + ": Leertaste auf einem Knopf wird nicht abgefangen");
  var strg = u.taste(" ", { ctrlKey: true });
  fordere(!strg.verhindert, name + ": Strg + Leertaste wird nicht abgefangen");
  fordere(/Bediener belegt/.test(ids["sr-text"].textContent), name + ": Text für Screenreader");
  ids.legendenkasten.open = true; ids.legendenkasten.listeners.toggle.forEach(function (f) { f(); });
});

console.log("Prüfungen: " + pruefungen + ", Fehler: " + fehler.length);
fehler.forEach(function (f) { console.log("  " + f); });
process.exit(fehler.length ? 1 : 0);
