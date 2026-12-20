# ANIMATION.md: Draufsicht „Verspätung am Fahrplan“ (Szenenformat und Wiederverwendung)

Diese Datei beschreibt die abspielbare Draufsicht dieser Demo so, dass dieselbe Komponente in eine andere Demo der Netz-Linie übernommen werden kann (Kopie der Dateien, kein Import zwischen Demo-Ordnern). Die Bauart folgt der Draufsicht des Ringsorters
(`drehkreuz-ringsorter-demo`, dort `ANIMATION.md`): eine Szene als JSON, eine selbstgenügende Seite, `st.iframe(seite(...), height="content")`; Szenenform, `seite`, `szene_text` und `szene_hash` sind gleich benannt. **Anders** ist die Zeit: Der Ring läuft in ganzen Ticks,
dieser Knoten in stetiger Zeit (Bedienzeiten), deshalb springt die Bedienung von Ereignis zu Ereignis statt von Tick zu Tick. Modellannahmen, keine Betriebsdaten.

## 1. Was die Komponente ist

| Datei | Aufgabe |
|---|---|
| `vsp_szene.py` | baut aus dem Protokoll eines Laufs (`vsp_algorithm.protokoll`) eine Szene als JSON-Struktur und bettet sie in die Seite ein (`seite`). Rechnet nichts Neues. |
| `vsp_draufsicht.html` | selbstgenügende Seite (HTML, CSS, zwei Skripte): Block `daten` (die Szenen), Block `kern` (Auswertung und Zeichnen, ohne DOM benutzbar, für Tests), Block `ui` (Regler, Tasten, Zeitschleife). |
| `tests/draufsicht_pruefen.js` | prüft die Seite mit Node ohne Browser (Auswertung gegen eine unabhängige Zählung, Zeichnen gegen einen Ersatz-Zeichenkontext, Bedienung gegen ein nachgebautes `document`/`window`). |

Die App ruft `vsp_szene.szene_live(...)` und `vsp_szene.seite(...)`; `seite(felder, dunkel)` nimmt ein oder zwei Felder `(Titel, Szene)` (hell oder dunkel mit `vsp_layout.dunkles_design()`). Zwei Felder laufen mit einem gemeinsamen Schieber.

## 2. Funktionen von `vsp_szene.py`

| Funktion | Zweck |
|---|---|
| `fenster_von(m, rho, c)` | Beginn des Ausschnitts: ein halber Takt vor der ersten Fahrplanzeit, zu der nur noch Fahrzeuge mit Nummer ≥ 300 kommen (die Kurven zählen die ersten 300 Ankünfte nicht). Bei `m` = 8 und 16 gehören einzelne Fahrzeuge mit Nummer ≥ 300 noch zu einer früheren Fahrplanzeit (`m` = 8: Nr. 300 bis 303 bei 38 Takten, Beginn bei 38,5 Takten), sie kommen vor dem Ausschnitt an. Hängt nur vom Fahrplan ab, nicht von der Verspätung. |
| `lauf(m, verteilung, d, rho, c, ks, seed, bis, zusatz=0)` | Protokoll aller Fahrzeuge mit Fahrplanzeit vor `bis` (und `zusatz` weiterer): Fahrplanzeit, Ankunft, Rang, Bedienbeginn, Bedienende, Bediener. Dieselben Ankünfte und Bedienzeiten wie die Kurven (`quelle_fahrplan`, `bedienzeiten`). |
| `szene(kopf, prot, von, dauer)` | Szene für den Ausschnitt `[von, von + dauer)`. Wirft `ValueError`, wenn das Protokoll sich widerspricht (Bedienbeginn vor Ankunft, Ankunft vor Fahrplanzeit, Bedienzeit 0, überlappende Bedienungen eines Bedieners, Bedienbeginn nicht in der Reihenfolge der Ankunft). |
| `szene_live(m, verteilung, d, rho_pct, c, ks, seed, von=None, dauer=40.0, zusatz=0)` | rechnet den Lauf bis zum Ende des Ausschnitts und ruft `szene`. |
| `szene_text(sz)`, `szene_hash(sz)` | kanonische Textform (Schlüssel sortiert, ohne Leerzeichen) und ihr SHA-256. |
| Konstante `SZENE_DAUER` | 40 Bedienzeiten. |

Der Kern liefert den Bedienbeginn und den Bediener über `vsp_algorithm.protokoll`: dieselbe Rechnung wie `wartezeiten` (der Bediener mit der kleinsten Freizeit, bei Gleichstand der mit der kleinsten Nummer), aber mit Python-Zahlen; `tests/test_szene.py` verlangt Beginn − Ankunft bitgleich zu `wartezeiten` und zur getrennten Ereignissimulation.
Im Szenenbau steht kein `**`, kein `pow`, `exp`, `log` und kein `math` (ein Test prüft das am Syntaxbaum). Die Zeiten stehen unverändert (JSON mit der kürzesten verlustfrei lesbaren Darstellung, keine Rundung).

## 3. Format der Szene (`format` = 1)

Alle Zeiten sind Zeiten des Laufs in Bedienzeiten, nicht auf den Beginn des Ausschnitts bezogen. `null` heißt: nie oder erst ab `bis` (Ereignisse ab `bis` stehen nicht in der Szene, damit sie nicht von der Länge des Laufs abhängt: ein kurzer Lauf, der nur die Fahrzeuge
mit Fahrplanzeit vor `bis` enthält, gibt dieselbe Szene wie ein längerer).

| Feld | Inhalt |
|---|---|
| `format` | Versionsnummer des Formats |
| `kopf` | `m` (Fahrzeuge je Fahrplanzeit), `c` (Bediener), `ks` (Erlang-k der Bedienzeit), `rho`, `verteilung`, `d` (mittlere Verspätung in Takten), `takt`, `seed`; nur zur Anzeige |
| `von`, `bis` | Ausschnitt `[von, bis)` |
| `fahrzeuge` | Fahrzeuge mit Fahrplanzeit vor `bis`, die nicht schon vor `von` fertig bedient sind; nach Nummer sortiert |
| `summe` | Zähler am Ende des Ausschnitts (nur Ereignisse in `[von, bis)`): `angekommen`, `begonnen`, `fertig`, `wartezeit_summe` (Summe über die Fahrzeuge, deren Bedienung im Ausschnitt beginnt), `mit_wartezeit` (davon mit Wartezeit > 0), `wartezeit_max` |
| `ende` | Stand am Ende des Ausschnitts: `schlange`, `unterwegs`, `in_bedienung` |

Ein Fahrzeug (`fahrzeuge[i]`):

| Feld | Bedeutung | Herkunft |
|---|---|---|
| `nr` | Nummer in der Reihenfolge der Fahrplanzeiten | Fahrplan |
| `pulk` | `nr // m`: Nummer des Pulks (Fahrzeuge einer Fahrplanzeit); bestimmt die Farbe | abgeleitet |
| `soll` | Fahrplanzeit | Fahrplan (`fahrplan`) |
| `an` | tatsächliche Ankunft (`soll` plus Verspätung), `null` ab `bis` | Quelle (`quelle_fahrplan`, unsortiert je Fahrzeug) |
| `k` | Rang in der Reihenfolge der Ankünfte (Warteschlange: wer zuerst kommt), `null` wenn `an` unbekannt | abgeleitet (stabile Sortierung) |
| `be` | Bedienbeginn, `null` ab `bis` | `protokoll` |
| `en` | Bedienende (`be` plus Bedienzeit), `null` ab `bis` | `protokoll` |
| `bed` | Nummer des Bedieners (0 …), `null` wenn `be` unbekannt | `protokoll` |

Reihenfolge der Zeiten je Fahrzeug: `soll ≤ an ≤ be < en`. Zustand zur Zeit `t` (nur nachschlagen, nie rechnen): vor dem Fahrplan, wenn `soll > t` (nicht gezeigt); unterwegs, wenn `an > t` oder unbekannt; in der Warteschlange, wenn `an ≤ t < be`;
in Bedienung bei Bediener `bed`, wenn `be ≤ t < en`; sonst fertig. Zähler zählen Ereignisse mit `von ≤ Zeit ≤ t`. Ein Fahrzeug ohne Wartezeit (`be = an`) steht nie in der Warteschlange.

## 4. Was die Seite zeichnet (und aus welchem Feld)

* **Zeitstrahl** (oben, `von` bis `bis`): je Fahrplanzeit ein Dreieck (`soll`, Farbe `pulk`, mit „×m“ wenn Platz ist; hell, solange die Zeit noch nicht erreicht ist), je Fahrzeug ein Punkt bei `an` (gefüllt, wenn angekommen, hohl, wenn noch unterwegs) und eine Linie von `soll` zu `an`.
  Der rote Strich ist die Zeit `t`; links davon ist die Vergangenheit schwach hinterlegt.
* **Unterwegs** (links): Fahrzeuge mit `soll ≤ t < an`. **Warteschlange** (Mitte): Fahrzeuge mit `an ≤ t < be`, der Erste (kleinster Rang `k`) steht rechts, daneben „Erster wartet seit“. **Bediener** (rechts): je Bediener das Fahrzeug in Bedienung mit Balken `(t − be) / (en − be)`
  und seiner Wartezeit `be − an`, sonst „frei“.
* Zähler (`angekommen`, `Bedienung begonnen`, `fertig bedient`, `mittlere Wartezeit` der Fahrzeuge, deren Bedienung im Ausschnitt beginnt, Stand jetzt); Bedienung mit Knöpfen (Neustart, voriges und nächstes **Ereignis**, Abspielen), Schieber in Zehnteln einer Bedienzeit, Tempo (1 bis 16 Bedienzeiten je Sekunde)
  und Tastatur (Leertaste, Pfeile zum Ereignis, mit Umschalttaste eine Bedienzeit, Pos1, Ende, Plus, Minus). Mit reduzierter Bewegung (Systemeinstellung) springt das Abspielen von Ereignis zu Ereignis.
* Ein Gleiten der Fahrzeuge zwischen den Kästen gibt es nicht: Die Zeit läuft stetig, der rote Strich und die Balken bewegen sich, Fahrzeuge wechseln den Kasten in dem Augenblick, in dem das Protokoll es sagt.

## 5. Wiederverwendung in den Schwesterdemos

Die Dateien werden kopiert und umbenannt (Präfix der Demo statt `vsp_`); `vsp_szene.py` importiert nur `vsp_algorithm`, `vsp_constants` und `vsp_scenario` der eigenen Demo, die Seite importiert nichts.

**Je Demo anzupassen:** `lauf` (aus welchem Kern das Protokoll kommt), `kopf` (andere Reglerwerte), die Farbe nach `pulk` (`farbe(...)` im Skript; bei einer anderen Einteilung ein Feld `klasse`, das die Farbe bestimmt), `KACHELN` im Skript und `summe`/`ende` in `szene`
(weitere Zähler, dazu der Test in `draufsicht_pruefen.js`), die Beschriftung der Kästen. Zwei Läufe nebeneinander sind eingebaut (`seite([(Titel A, Szene A), (Titel B, Szene B)], dunkel)`); beide laufen mit einem Schieber, die kürzere Dauer gilt.

**Regeln, die die Tests durchsetzen** (in der Kopie mitnehmen): jedes Fahrzeug höchstens einmal, nach Nummer sortiert; Reihenfolge der Zeiten; nichts ab `bis`; Zähler der Szene gleich einer getrennten Zählung aus der Ereignissimulation; Szene unabhängig von der Länge des Laufs;
Protokoll bitgleich zu den Wartezeiten des Kerns; Hash einer Referenzszene gegen Plattformabweichungen; kein `**`, `pow`, `exp`, `log` im Szenenbau; Seite ohne Bibliothek und ohne Adresse.

## 6. Stand der Prüfungen

Windows: alle Tests der Demo grün (Zahl in der README). Nicht geprüft: ein Linux-Lauf (der Hash der Referenzszene ist nur unter Windows 11 mit Python 3.14 und numpy 2.5 gerechnet), ein echter Browser außer einer Sichtprüfung im Browser-Pane
(Standardeinstellung, dunkles Design, beide Felder), die Lesbarkeit der Palette für Farbenblinde (jeder Pulk hat zusätzlich sein eigenes Dreieck im Zeitstrahl und die Zahl der Fahrzeuge; eine Simulation der Farbwahrnehmung wurde nicht gerechnet).
