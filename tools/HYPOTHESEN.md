# Vorab festgelegte Hypothesen der Messreihe zu „Verspätung am Fahrplan“ — geschrieben 2026-12-20 VOR dem ersten Lauf mit diesen Seeds

Messaufbau: der Kern der Demo (`verspaetung-am-fahrplan-demo`, SplitMix64 aus `vsp_zufall.py`, kein `numpy.random`), **frische Seeds 14100 bis 14139** (40 Seeds),
Knoten c = 2, Erlang-2-Bedienzeit (Mittel 1), 6000 Ankünfte je Lauf, die ersten 300 verworfen, Last ρ = 0,85 (Standard), Verspätung d in **Takten** (Takt = m / λ, λ = ρ · c),
nie negativ. Ein Ergebnis zählt als **bestätigt**, wenn die Bedingung mit den Zahlen aus dem Lauf erfüllt ist, sonst als **widerlegt**; es wird nichts nachträglich verschoben.
Die Erwartungen stammen aus einer früheren Vormessung mit anderen Seeds (13000 bis 13039) und einer anderen Umsetzung des Knotens; sie ist nicht der Beleg. Raster von d: 0; 0,1; 0,25; 0,5; 1; 2; 4 (für den Grenzwert beim Einzelfahrplan zusätzlich 8; 16; 32; 64).
Standardfehler = Standardabweichung der 40 Seed-Mittel durch √40; „2 Standardfehler“ heißt 2 · √(SE_a² + SE_b²).

## Wiederholung der Hypothesen der Vormessung (jetzt mit frischen Seeds und dem Kern der Demo)

* **H2a** Einzelfahrplan (m = 1, Verspätung exponentiell): Wartezeit nicht fallend über das Raster d = 0 bis 4 (jeder Schritt höchstens 2 Standardfehler unter dem Vorgänger).
* **H2b** Pulk m = 4 und m = 8 (exponentiell): es gibt ein d > 0 im Raster mit Wartezeit um **mindestens 10 %** unter der bei d = 0.
* **H2c** Bei m = 8 liegt das Minimum über das Raster d = 0 bis 4 bei d ≤ 0,5 Takt.
* **H2d** Einzelfahrplan bei d = 4: Wartezeit unter 75 % der Poisson-Wartezeit (gleiche Last, gleicher Knoten).
* **H2e** m = 8: auch bei gleichverteilter Verspätung (auf [0, 2d]) und bei ρ = 0,7 und ρ = 0,9 (exponentiell) gibt es ein d > 0 mit mindestens 10 % Verbesserung gegen d = 0.

## Neu: die Verteilung „80 % pünktlich, 20 % mit Mittel 5d“ (wie in `robuste-kaiplatz-demo`; gleiches Mittel d wie die Exponentialverteilung)

Verspätung des einzelnen Fahrzeugs: mit Wahrscheinlichkeit 0,8 gleich 0, mit Wahrscheinlichkeit 0,2 exponentiell mit Mittel 5d; Mittel insgesamt d. Begründung der Erwartung (nicht gemessen):
die pünktlichen 80 % eines Pulks bleiben beisammen, es werden also weniger Fahrzeuge aus dem Pulk gelöst als bei einer Verspätung, die jedes Fahrzeug trifft.

* **H2f** Pulk m = 8, ρ = 0,85:
  * (i) bei d = 0,25; 0,5 und 1 liegt die Wartezeit der 80/20-Verteilung jeweils um mehr als 2 Standardfehler **über** der der Exponentialverteilung mit gleichem Mittel;
  * (ii) die größte Verbesserung gegen d = 0 über das Raster d = 0,1 bis 4 ist bei 80/20 **kleiner** als bei der Exponentialverteilung;
  * (iii) auch bei 80/20 gibt es ein d > 0 im Raster mit mindestens 10 % Verbesserung gegen d = 0.
* **H2f′** Einzelfahrplan m = 1: auch bei 80/20 ist die Wartezeit nicht fallend über d = 0 bis 4 (Schritt höchstens 2 Standardfehler unter dem Vorgänger).

## Neu: Grenzwert d → groß beim Einzelfahrplan und Pulkgröße

* **H2g** Einzelfahrplan m = 1, exponentiell: bei d = 64 Takten liegt die Wartezeit bei **mindestens 90 %** der Poisson-Wartezeit (Verspätung allein macht den Fahrplan erst bei sehr großer Verspätung zum Zufall).
* **H2h** Einzelfahrplan m = 1: bei d = 16 Takten liegt die Wartezeit **unter 90 %** der Poisson-Wartezeit.
* **H2k** Bei jedem d des Rasters 0 bis 4 ist die Wartezeit **nicht fallend in m** über m = 1, 2, 4, 8, 16 (Schritt höchstens 2 Standardfehler unter dem Vorgänger; d in Takten, also wächst die absolute Verspätung mit m).

## Nicht in dieser Messung (bleibt offen, nicht erraten)

* Andere Pulkgrößen als 1, 2, 4, 8, 16; andere Bedienstreuung als Erlang-2 (die App lässt k = 1, 2, 4, 16 zu, belegt wird nur k = 2); c ≠ 2.
* Pulkgröße > 1 bei d ≥ 8 Takten (Einschwingen: bei m = 8 und d = 64 Takten dauert der Anlauf der Verspätung länger als die 300 verworfenen Ankünfte, die Werte wären verzerrt).
* Frühankunft (negative Verspätung), Rückkopplung zwischen Fahrzeugen.

## Nachtrag (nach dem Festlegen, vor dem Messlauf)

Nach dem Schreiben dieser Hypothesen und vor dem Messlauf lief einmal eine Laufzeitprobe mit denselben Seeds (nur Pulk 8 und Einzelfahrplan, exponentiell, d = 0 bis 4, Last 85 %, plus Poisson),
um zu sehen, wie lange der Kern für 40 Läufe braucht. Sie hat keine Hypothese und kein Raster verändert; die Zahlen der Probe stimmen mit dem Messlauf überein (gleicher Kern, gleiche Seeds).
