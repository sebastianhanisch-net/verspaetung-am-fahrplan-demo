# Verspätung am Fahrplan – Streamlit-Demo

**[→ Demo live ausprobieren](https://sebastianhanisch-verspaetung-am-fahrplan-demo.streamlit.app/)**

Konzepte-Demo für die Website „Sebastian Hanisch – Operations Research und Machine Learning“. Sie gehört zu einer Reihe über die **Quelle eines Knotens mit Warteschlange**
(Fahrplan, Pulk, Verspätung statt zufälliger Ankünfte); die Reihe ist noch nicht auf der Website eingebunden. **Alle Anlagenwerte sind angenommen:** ein Knoten mit 1 bis 4 gleichen Bedienern,
Zeiten in Bedienzeiten statt Minuten, keine Betriebsdaten.

## Warum dieses Problem

Ein Knoten (Kai, Tor, Schleuse, Sortierer) bekommt seine Fahrzeuge nach einem Fahrplan: eines je Fahrplanzeit (**Einzelfahrplan**) oder ein **Pulk** von *m* Fahrzeugen auf einmal, bei gleicher Tagesmenge.
Dann kommt jedes Fahrzeug später als geplant. **Hilft das der Wartezeit oder schadet es?** Im Modell dieser Demo hängt es vom Fahrplan ab: Der pünktliche Einzelfahrplan ist gleichmäßiger als
zufällige Ankünfte; Verspätung nützt ihm nicht, seine Wartezeit steigt mit der Verspätung (gemessen bei Last 85 %, 2 Bedienern, Erlang-2-Bedienzeit und exponentieller Verspätung). Ein pünktlicher Pulk wartet länger als der pünktliche Einzelfahrplan, und ab einer Pulkgröße von 4 verkürzt eine kleine Verspätung die Wartezeit deutlich (bei Last 85 %, 2 Bedienern und exponentieller Verspätung: *m* = 4 um 21 %, *m* = 16 um 63 %; Deutung: Sie zieht den Pulk auseinander; gemessen sind nur die Wartezeiten).

**Abgrenzung (der Effekt „Verspätung entzerrt Pulks“ ist nicht neu):**

| Nachbar | Frage dort | Unterschied hier |
|---|---|---|
| [`gate-demo`](https://github.com/sebastian-hanisch/gate-demo) | Terminsystem gegen freie Anfahrt am Lkw-Gate; die README sagt schon, dass Verspätung die Spitzen verschmiert | dort Stoßzeitprofil und Terminsystem als Entscheidung; hier **stationäre Last** und eine abstrakte Quelle (Einzel oder Pulk). Dazu kommen die Kurve über Pulkgröße und Last und der Gegenbefund zum Einzelfahrplan |
| [`robuste-kaiplatz-demo`](https://github.com/sebastian-hanisch/robuste-kaiplatz-demo) | Schiffe kommen später als die Fahrplan-ETA; Puffer, Neuplanung, Hellsehen am Kai (Planeingriff) | hier **kein Eingriff**: die Verspätung ist eine Streuungsquelle an einem Knoten bei fester Tagesmenge. Die Verteilung „80 % pünktlich, 20 % mit Mittel 5d“ bei gleichem Mittel wird von dort übernommen |
| [`bunching-demo`](https://github.com/sebastian-hanisch/bunching-demo) | Pulkbildung von Bussen auf einer Linie mit Rückkopplung (Verzug → Haltezeit) | hier **keine Rückkopplung** zwischen den Fahrzeugen, der Knoten ist das Ziel, nicht die Linie |

## Modell

* **Knoten:** *c* gleiche Bediener, FIFO, unendliche Schlange, keine Blockierung; Bedienzeit Erlang-*k* mit Mittel 1 (die Zeiteinheit heißt Bedienzeit). Last ρ: Ankunftsrate λ = ρ · *c*.
* **Fahrplan:** Fahrplanzeiten im Abstand des **Takts** *T* = *m* / λ, zu jeder kommen *m* Fahrzeuge; die mittlere Ankunftsrate ist für jedes *m* gleich (gleiche Tagesmenge).
* **Verspätung:** jedes Fahrzeug unabhängig, nie negativ, mit Mittel *d* · *T* (*d* in Takten). Drei Verteilungen mit **gleichem Mittel**: exponentiell; gleichverteilt auf [0, 2 *d T*]; „80 % pünktlich“: mit Wahrscheinlichkeit 0,8 keine Verspätung, sonst exponentiell mit Mittel 5 *d T*.
  Die Ankünfte werden nach der Verspätung nach Zeit sortiert.
* **Wartezeit:** Bedienbeginn minus Ankunft; je Ankunft bedient der Bediener, der zuerst frei wird. Formeln im Expander „📐 Mathematische Formulierung“ der App.
* **Keine geschlossene Lösung** für einen Fahrplan mit zufälliger Verspätung; die Kurven sind Simulation. Für zufällige Ankünfte (Poisson) gibt es Formeln, gegen die der Kern geprüft wird (siehe Verifikation).

## Methodik

* Jede Kurve ist das **Mittel über 40 feste Läufe** (Seeds 14100 bis 14139, `SWEEP_SEEDS`) mit je 6000 Ankünften, die ersten 300 zählen nicht (Einschwingen aus dem leeren Knoten). Der Standardfehler ist die Standardabweichung der 40 Lauf-Mittel durch √40.
  Ein Unterschied gilt als erkennbar, wenn er mehr als 2 · √(SE<sub>a</sub>² + SE<sub>b</sub>²) beträgt. Die Zufallszahlen kommen aus **SplitMix64** (`vsp_zufall.py`, unveränderte Kopie von `tk_zufall.py` aus `kai-gesamt-demo`, Prüfsumme im Test; nach dem Dateikopf stammen die Rechenfunktionen aus `puffer-entkopplung-demo`: `ln`, `exp` und `cos` liefern dort bitgleiche Werte (einmaliger Vergleich an je 200 000 Werten, nicht im Test));
  Logarithmen aus Grundrechenarten, damit die Werte auf Windows und Linux gleich sind (die CI rechnet sie unter Linux nach, siehe Verifikation).
* Die Läufe eines Seeds teilen sich Bedienzeiten und Zufallszahlen der Verspätung über alle *d* (die Verspätung wird nur skaliert): Die Kurven über *d* sind dadurch glatt.
* Die **Hypothesen wurden vorher festgelegt** (`tools/HYPOTHESEN.md`, nach der Angabe dort vor dem Messlauf geschrieben; ein Versionsverlauf, der die Reihenfolge belegt, liegt nicht vor; Nachtrag dort); der Messbericht mit allen Tabellen und Urteilen ist `tools/MESSUNG.md` (erzeugt von `tools/messung_stueck2.py`, nachgerechnet in `tests/test_claims.py`).
* Der **Zeitstrahl** der App zeigt einen einzelnen Lauf (Seed einstellbar) und ist kein Befund.
* Die **Draufsicht** (abspielbar, `vsp_draufsicht.html`) zeigt denselben Lauf: links die Fahrzeuge, deren Fahrplanzeit vorbei ist und die noch nicht angekommen sind, in der Mitte die Warteschlange, rechts die *c* Bediener mit dem Fortschritt der laufenden Bedienung;
  oben der Zeitstrahl mit der Fahrplanzeit (Dreieck, Farbe = Pulk) und der Ankunft (Punkt) jedes Fahrzeugs, verbunden durch die Verspätung. Mit gewählter Verspätung steht der pünktliche Lauf links neben dem verspäteten (gleicher Zufalls-Seed, gleiches Zeitfenster:
  40 Bedienzeiten, beginnend einen halben Takt vor der ersten Fahrplanzeit, zu der nur noch Fahrzeuge ab Nummer 300 kommen; bei *m* = 8 und 16 haben einzelne Fahrzeuge mit Nummer ab 300 noch eine frühere Fahrplanzeit). Die Draufsicht **rechnet nichts**, sie ordnet das Protokoll des Kerns (`protokoll` in `vsp_algorithm.py`) um; Szenenformat und Wiederverwendung stehen in `ANIMATION.md`.
  Auch sie ist ein einzelner Lauf und kein Befund.

## Befunde (gemessen, keine Behauptungen)

Wenn in einer Zeile nichts anderes steht, gilt: *c* = 2 Bediener, Erlang-2-Bedienzeit, Last 85 %, exponentielle Verspätung, Wartezeit in Bedienzeiten, Mittel über 40 Läufe (Seeds 14100 bis 14139). Jede Zahl dieser Tabelle rechnet `tests/test_claims.py` nach (Zeile „Test“).

| Frage | Befund | Test |
|---|---|---|
| **Poisson-Bezug** | Bei zufälligen Ankünften mit gleicher Rate: 2,00 ± 0,07 | `test_poisson_bezug` |
| **Einzelfahrplan** (*m* = 1): schadet Verspätung? | Wartezeit 0,53 bei *d* = 0, 0,68 bei *d* = 1, 0,93 bei *d* = 4; über das Raster *d* = 0; 0,1; 0,25; 0,5; 1; 2; 4 an keiner Stelle erkennbar fallend. Selbst bei *d* = 4 Takten liegt er bei 47 % der Poisson-Wartezeit | `test_einzelfahrplan` |
| **Pulk von 8**: hilft Verspätung? | Wartezeit 1,81 bei *d* = 0 und 1,02 bei *d* = 0,5 Takt (44 % kürzer); kleinste Wartezeit des Rasters bei *d* = 0,5; bei *d* = 4 wieder 1,45 | `test_pulk_von_8` |
| **Pulkgröße**: ab wann? | *m* = 4: 0,97 → 0,76 bei *d* = 0,25 (21 % kürzer); *m* = 16: 3,66 → 1,35 bei *d* = 1 (63 % kürzer); *m* = 2: 0,61 → 0,59 bei *d* = 0,1 (3 % kürzer), nach dem Kriterium dieser README (2 Standardfehler, ohne die gemeinsamen Zufallszahlen der Läufe auszunutzen) nicht erkennbar; im gepaarten Vergleich über dieselben Seeds klein, aber vorhanden; *m* = 1: kein Nutzen (siehe Einzelfahrplan) | `test_pulkgroesse` |
| **Reihenfolge nach Pulkgröße** | Bei jedem *d* des Rasters ist die Wartezeit nicht fallend in *m* über *m* = 1, 2, 4, 8, 16 (kein Schritt erkennbar fallend; *d* in Takten, die absolute Verspätung wächst also mit *m*) | `test_reihenfolge_nach_pulkgroesse` |
| **Robustheit** (*m* = 8, bestes *d* des Rasters gegen *d* = 0) | exponentiell, Last 85 %: 44 %; gleichverteilte Verspätung, Last 85 %: 53 %; exponentiell bei Last 70 %: 66 %; bei Last 90 %: 33 % kürzer; bei allen vier hat *d* = 0,5 die kleinste mittlere Wartezeit im Raster (bei Last 90 % nicht erkennbar besser als *d* = 0,25) | `test_robustheit` |
| **80 % pünktlich, 20 % mit Mittel 5*d*** (gleiches Mittel *d*) | *m* = 8: größte Verbesserung gegen *d* = 0 im Raster 12 % (bei *d* = 0,1: 1,60 gegen 1,81), bei *d* = 0,25 noch 9 %, bei 0,5 6 %; ab *d* = 1 (2 %) kein erkennbarer Unterschied zu *d* = 0. Bei *d* = 0,25; 0,5 und 1 wartet 80/20 erkennbar länger als exponentiell (1,65 gegen 1,08; 1,71 gegen 1,02; 1,78 gegen 1,13). Einzelfahrplan: nicht fallend in *d*; bei *d* = 0,25 und 0,5 länger als exponentiell (0,61 gegen 0,56; 0,66 gegen 0,60), bei *d* = 4 kürzer (0,86 gegen 0,93) | `test_achtzig_zwanzig` |
| **Grenzwert beim Einzelfahrplan** (Verspätung bis 64 Takte; Pulks nicht gemessen) | Wartezeit in % von Poisson: 27 % bei *d* = 0, 47 % bei 4, 55 % bei 8, 64 % bei 16, 73 % bei 32, **82 % bei 64**. Sie steigt mit jedem Schritt des Rasters 0; 1; 4; 8; 16; 32; 64 und erreicht Poisson bis *d* = 64 nicht | `test_grenzwert` |
| **Hypothesen** | 12 Urteile zu zehn vorab festgelegten Hypothesen (`tools/HYPOTHESEN.md`; H2f in drei Teilen): 11 bestätigt, **eine widerlegt**: Der Einzelfahrplan erreicht bei 64 Takten nicht, wie erwartet, mindestens 90 % der Poisson-Wartezeit (82 %) | `test_hypothesen` |

Dass die Zeilen mit den Zahlen der README übereinstimmen, prüft `test_readme_nennt_die_gemessenen_zahlen`.

## Ehrliche Grenzen

* **Der Gegenbefund ist ein Modellbefund.** Er gilt für unabhängige, nie negative Verspätungen an einem FIFO-Knoten mit gleichen Bedienern. Er ist nicht mit veröffentlichten Aussagen zum Einfluss der Unpünktlichkeit auf die Wartezeit
  verglichen und keiner Quelle zugeschrieben; es gibt keinen Literaturtest, nur Orakel gegen Standardformeln (siehe Verifikation).
* **Der Grenzwert fiel anders aus als erwartet:** Die Hypothese „bei 64 Takten mindestens 90 % von Poisson“ ist widerlegt (82 %). Ob und wann der Einzelfahrplan Poisson erreicht, bleibt offen; gemessen ist nur bis 64 Takte, nur für den Einzelfahrplan.
* **Belegt ist nur *c* = 2, Erlang-2-Bedienzeit, Pulkgrößen 1, 2, 4, 8, 16, *d* bis 4 Takte (Einzelfahrplan bis 64).** Die Regler lassen *c* = 1 bis 4 und andere Bedienstreuung zu; diese Einstellungen sind in dieser README nicht belegt.
  Last: belegt 85 %; 70 und 90 % nur für *m* = 8 und exponentielle Verspätung.
* **Beim Pulk wirkt eine Verspätung, die jedes Fahrzeug nur mit Wahrscheinlichkeit 0,2 trifft, deutlich schwächer:** Bei *m* = 8 ist die Wartezeit höchstens 12 % kürzer als ohne Verspätung, bei exponentieller Verspätung 44 %. Das Ergebnis zu „80 % pünktlich“ gilt für diese eine Verteilung (Anteil 0,2, Faktor 5) und *m* = 8; andere Anteile sind nicht gemessen.
* **Die Erklärung „der Pulk wird auseinandergezogen“ ist eine Deutung**, nicht gemessen (gemessen sind Wartezeiten, nicht die Abstände der Ankünfte).
* **Mittelwerte:** Gezeigt wird die mittlere Wartezeit; Schwanz und Verteilung der Wartezeit sind nicht gemessen. Eine Umsetzung, ein Knoten; die Zahlen sind keine Betriebsdaten.
* **Anlauf und Ende** (ein langes *d* verzögert die ersten Ankünfte, der Lauf endet mit einer ausdünnenden Quelle) verfälschen beim Einzelfahrplan die Werte nicht erkennbar: Ohne die letzten 300 Ankünfte ändert sich die mittlere Wartezeit des Einzelfahrplans bei *d* = 64 von 1,641 auf 1,645 (einmalige Nachrechnung, nicht im Test).

## Verifikation

* **Kern:** Wartezeiten gegen Handrechnung auf Mini-Instanzen (Pulk 2 alle 4 mit einem Bediener, *d* hier als Zeit, um die das zweite Fahrzeug jedes Pulks später kommt: Mittel 0,5 bei *d* = 0, 0,25 bei 0,5, 0 von 1 bis 3, bei 3,5 wieder 0,1875, weil es dann in den nächsten Pulk läuft; Einzelfahrplan mit einer Verspätung von 1,5: 0,0625), Fahrplan, Takt, Verspätungsverteilungen (Mittel, Anteil Pünktlicher) und Bedienzeiten (Mittel, Varianz) gegen ihre Definition.
* **Orakel** (`tests/test_oracle_verspaetung_am_fahrplan.py`): getrennte **Ereignissimulation** (Ereignisliste, Warteschlange, Zähler) bitgleich auf mindestens 60 Instanzen mit allen Quellen, *c* = 1 bis 4 und *k* = 1 bis 16, dazu Pulks mit gleichzeitigen Ankünften und Abgängen; Poisson-Läufe gegen **Erlang C** (5 Fälle) und **Pollaczek-Chintschin** (4 Fälle) innerhalb von 3 Standardfehlern (Formeln nach I. Adan und J. Resing, „Queueing Theory“, TU Eindhoven, 2002, Gl. (5.1), (5.3), (7.14) und (7.15)).
* **Eigenschaften** (`tests/test_eigenschaften_…`): Verspätung zieht kein Fahrzeug vor den Fahrplan, gleiche Tagesmenge, gleicher Seed gleiche Ausgabe, Verdoppeln aller Zeiten verdoppelt die Wartezeiten bitgleich, Zeitverschiebung ändert nichts, Wartezeiten nie negativ, Reihenfolge der Läufe im Stapel egal.
* **Zufallsquelle:** Prüfsumme der kopierten Datei und von Hand gerechnete erste SplitMix64-Ausgabe (`tests/test_zufall_kopie.py`).
* **Draufsicht** (`tests/test_szene.py`, `tests/test_draufsicht.py`): das Protokoll gegen `wartezeiten` und die Ereignissimulation (bitgleich) und von Hand; die Szene von Hand gerechnet, ihr Format und die Reihenfolge der Zeiten; ihre Zähler gegen eine getrennte Zählung aus der Ereignissimulation;
  **kurzer und langer Lauf geben dieselbe Szene**; Determinismus und Hash einer Referenzszene (unter Windows gerechnet, in der CI unter Linux gleich); kein `**`, `pow`, `exp`, `log` im Szenenbau. Die Seite ist selbstgenügend (keine Bibliothek, keine Adresse) und wird mit Node ohne Browser geprüft
  (Auswertung zu mehreren hundert Zeiten je Szene gegen eine unabhängige Zählung, Zeichnen gegen einen Ersatz-Zeichenkontext, Bedienung gegen ein nachgebautes `document`; ohne Node übersprungen). Zwei Negativkontrollen zeigen, dass der Prüfer eine verfälschte Szene findet.
* **Aussagen:** `tests/test_claims.py` rechnet jede Zahl der Befunde-Tabelle nach (Messreihe `vsp_messung.py`, 12 Urteile) und vergleicht sie mit dem Text; `tests/test_verdicts.py` prüft jede Schwelle und jede Zahl der Verdikte der App.
* **Oberfläche:** AppTest-Rauchtest (jeder Button, jeder Regler an seinen Grenzen), Presets, Layout (Schnellstart oben in der Seitenleiste, fester Kopf, aktives Preset hervorgehoben), Footer, Laufzeit-Importe.
* **Testzahl:** 213 Tests (`pytest --collect-only -q tests`). Im Browser-Pane durchgeklickt (Konsole ohne Fehler); die Draufsicht dort abgespielt, mit dem Schieber und den Ereignisknöpfen bedient und bei 375, 1024 und 1600 Pixeln Breite angesehen (ein Durchlauf, kein Test aller Regler); ein Lauf von `tools/messung_stueck2.py` dauerte auf dieser Maschine rund 5 Sekunden.
* **Plattform:** Der Kern rechnet nur mit +, − und Maximum auf Gleitkommazahlen und eigenen Logarithmen (kein `numpy.random`, kein `math.log`); die Zahlen sind deshalb auf Windows und Linux gleich. Die CI (GitHub Actions, Ubuntu, Python 3.12) führt alle Tests aus, darunter den Hash der Referenzszene und den Vergleich mit `tools/MESSUNG.md`. Windows legt Dateien mit Zeilenenden `\r\n` ab; die Prüfsumme der kopierten Datei und der Vergleich mit `tools/MESSUNG.md` normalisieren sie.

## Dateistruktur

| Datei | Zweck |
|---|---|
| `.github/workflows/tests.yml` | CI: Push, Pull Request, wöchentlicher Canary |
| `.gitignore` | venv, Caches, Streamlit-Secrets |
| `.streamlit/config.toml` | Streamlit-Einstellungen (keine Nutzungsstatistik) |
| `ANIMATION.md` | Szenenformat und Wiederverwendung der Draufsicht |
| `app.py` | Streamlit-App: Kurven, Zeitstrahl, Draufsicht, Kernfrage, drei Experimente, Grenzen, Formeln |
| `requirements-dev.txt` | Laufzeit plus pytest |
| `requirements.txt` | Laufzeit-Bibliotheken (ungepinnt) |
| `vsp_algorithm.py` | Kern: Knoten mit *c* Bedienern, Wartezeiten für viele Läufe gleichzeitig; `protokoll` für die Draufsicht |
| `vsp_constants.py` | Regler-Grenzen, feste Annahmen, Seeds, Farben, Presets |
| `vsp_evaluation.py` | Kennzahlen, Mittel und Standardfehler, Verdikte, Zeitstrahl |
| `vsp_layout.py` | Fester Kopf (Stylesheet) |
| `vsp_messung.py` | Messreihe mit den vorab festgelegten Hypothesen (Bericht und Urteile) |
| `vsp_presets.py` | Permalink (Begrenzen), Presets (Schnellstart in der Seitenleiste, aktives Preset hervorgehoben), Zufalls-Seed-Button |
| `vsp_draufsicht.html` | Draufsicht: selbstgenügende Seite (Daten, Kern zum Auswerten und Zeichnen, Bedienung), ohne Bibliothek |
| `vsp_scenario.py` | Quelle: Fahrplan, Verspätung, Poisson-Bezug, Bedienzeiten |
| `vsp_szene.py` | Szene der Draufsicht aus dem Protokoll des Kerns, Einbettung in die Seite |
| `vsp_visualization.py` | Plotly-Abbildungen (Achsen gesperrt) |
| `vsp_zufall.py` | SplitMix64 und Logarithmus aus Grundrechenarten (unveränderte Kopie, Prüfsumme in `tests/kern_pruefsummen.json`) |
| `tools/HYPOTHESEN.md`, `tools/MESSUNG.md`, `tools/messung_stueck2.py` | Hypothesen vorab, Messbericht, Skript |
| `tests/` | Handrechnung, Orakel, Eigenschaften, Randfälle, Aussagen, Verdikte, Presets, Layout, AppTest-Smoke-Test, Footer, Laufzeit-Importe, Prüfsumme, Szene und Draufsicht (`draufsicht_pruefen.js` mit Node) |

## Bewusst nicht umgesetzt

* **Frühankunft** (negative Verspätung) und **gemeinsame Verspätung eines ganzen Pulks** (abhängige Verspätungen).
* **Rückkopplung vom Knoten auf die Quelle** (eine feste Flotte, die nach der Bedienung wieder abfährt): hier hängt die Quelle nicht vom Knoten ab.
* **Eingriffe gegen die Verspätung** (Puffer, Neuplanung, Terminsystem): dafür stehen `robuste-kaiplatz-demo` und `gate-demo`.
* **Schiffsdaten, AIS-Daten** und echte Betriebsdaten: alle Anlagenwerte sind angenommen.
* **Pulks bei sehr großer Verspätung** (Anlauf länger als das Einschwingen), **Quantile der Wartezeit**, andere Anteile bei „80 % pünktlich“, PDF-Export.

## Lokal ausführen

```bash
python3 -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate

pip install -r requirements.txt
streamlit run app.py
```

## Tests ausführen

```bash
pip install -r requirements-dev.txt
pytest tests/ -v
```

Gebaut mit Streamlit, Plotly und NumPy.

---

Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). Mehr zu den Demos: [Interaktive Demos](https://sebastianhanisch.net/demos.html).
