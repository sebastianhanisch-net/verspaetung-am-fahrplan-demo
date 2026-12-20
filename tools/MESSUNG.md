# Messung: Verspätung am Fahrplan, Seeds 14100 bis 14139

Zeiten in Bedienzeiten, c = 2, Erlang-2-Bedienung, Last 85 % (Standard), 6000 Ankünfte je Lauf (die ersten 300 nicht gezählt), 40 Seeds; Mittel ± Standardfehler der Lauf-Mittel. Verspätung d in Takten.

Poisson-Bezug (gleiche Rate): 2.00 ± 0.07

## Wartezeit gegen d, je Pulkgröße m (exponentielle Verspätung)

| d (Takte) | m = 1 | m = 2 | m = 4 | m = 8 | m = 16 |
|---|---|---|---|---|---|
| 0 | 0.53 ± 0.01 | 0.61 ± 0.01 | 0.97 ± 0.01 | 1.81 ± 0.01 | 3.66 ± 0.01 |
| 0,1 | 0.54 ± 0.01 | 0.59 ± 0.01 | 0.83 ± 0.01 | 1.43 ± 0.01 | 2.81 ± 0.01 |
| 0,25 | 0.56 ± 0.01 | 0.62 ± 0.01 | 0.76 ± 0.01 | 1.08 ± 0.01 | 1.83 ± 0.01 |
| 0,5 | 0.60 ± 0.01 | 0.69 ± 0.01 | 0.81 ± 0.01 | 1.02 ± 0.01 | 1.37 ± 0.02 |
| 1 | 0.68 ± 0.01 | 0.80 ± 0.01 | 0.94 ± 0.01 | 1.13 ± 0.02 | 1.35 ± 0.02 |
| 2 | 0.79 ± 0.01 | 0.93 ± 0.02 | 1.10 ± 0.02 | 1.28 ± 0.02 | 1.48 ± 0.02 |
| 4 | 0.93 ± 0.02 | 1.10 ± 0.02 | 1.28 ± 0.02 | 1.45 ± 0.02 | 1.64 ± 0.03 |

Beste Verspätung je Pulkgröße (d > 0 im Raster) gegen d = 0

| m | d = 0 | bestes d | Wartezeit dort | Verbesserung |
|---|---|---|---|---|
| 1 | 0.53 ± 0.01 | 0,1 | 0.54 ± 0.01 | -1 % |
| 2 | 0.61 ± 0.01 | 0,1 | 0.59 ± 0.01 | 3 % |
| 4 | 0.97 ± 0.01 | 0,25 | 0.76 ± 0.01 | 21 % |
| 8 | 1.81 ± 0.01 | 0,5 | 1.02 ± 0.01 | 44 % |
| 16 | 3.66 ± 0.01 | 1 | 1.35 ± 0.02 | 63 % |

## Robustheit (Pulk m = 8): beste Verspätung gegen d = 0

| Fall | d = 0 | bestes d | Wartezeit dort | Verbesserung |
|---|---|---|---|---|
| exponentiell, Last 85 % (Standard) | 1.81 ± 0.01 | 0,5 | 1.02 ± 0.01 | 44 % |
| gleichverteilt, Last 85 % | 1.81 ± 0.01 | 0,5 | 0.86 ± 0.01 | 53 % |
| exponentiell, Last 70 % | 1.47 ± 0.00 | 0,5 | 0.50 ± 0.00 | 66 % |
| exponentiell, Last 90 % | 2.22 ± 0.03 | 0,5 | 1.49 ± 0.03 | 33 % |
| 80 % pünktlich, Last 85 % | 1.81 ± 0.01 | 0,1 | 1.60 ± 0.01 | 12 % |

## Verteilung der Verspätung bei gleichem Mittel (Pulk m = 8 und Einzelfahrplan)

| d (Takte) | m = 8 exponentiell | m = 8 gleichverteilt | m = 8 80/20 | m = 1 exponentiell | m = 1 80/20 |
|---|---|---|---|---|---|
| 0 | 1.81 ± 0.01 | 1.81 ± 0.01 | 1.81 ± 0.01 | 0.53 ± 0.01 | 0.53 ± 0.01 |
| 0,1 | 1.43 ± 0.01 | 1.50 ± 0.01 | 1.60 ± 0.01 | 0.54 ± 0.01 | 0.56 ± 0.01 |
| 0,25 | 1.08 ± 0.01 | 1.10 ± 0.01 | 1.65 ± 0.01 | 0.56 ± 0.01 | 0.61 ± 0.01 |
| 0,5 | 1.02 ± 0.01 | 0.86 ± 0.01 | 1.71 ± 0.02 | 0.60 ± 0.01 | 0.66 ± 0.01 |
| 1 | 1.13 ± 0.02 | 1.03 ± 0.01 | 1.78 ± 0.02 | 0.68 ± 0.01 | 0.72 ± 0.01 |
| 2 | 1.28 ± 0.02 | 1.22 ± 0.02 | 1.82 ± 0.02 | 0.79 ± 0.01 | 0.79 ± 0.01 |
| 4 | 1.45 ± 0.02 | 1.40 ± 0.02 | 1.85 ± 0.02 | 0.93 ± 0.02 | 0.86 ± 0.01 |

## Einzelfahrplan: Verspätung bis weit über das Raster (exponentiell)

| d (Takte) | Wartezeit | in % von Poisson |
|---|---|---|
| 0 | 0.53 ± 0.01 | 27 % |
| 1 | 0.68 ± 0.01 | 34 % |
| 4 | 0.93 ± 0.02 | 47 % |
| 8 | 1.10 ± 0.02 | 55 % |
| 16 | 1.27 ± 0.02 | 64 % |
| 32 | 1.46 ± 0.02 | 73 % |
| 64 | 1.64 ± 0.03 | 82 % |

## Pulk m = 8, exponentiell: Wartezeit gegen d für drei Lasten

| d (Takte) | Last 70 % | Last 85 % | Last 90 % |
|---|---|---|---|
| 0 | 1.47 ± 0.00 | 1.81 ± 0.01 | 2.22 ± 0.03 |
| 0,1 | 1.02 ± 0.00 | 1.43 ± 0.01 | 1.86 ± 0.03 |
| 0,25 | 0.62 ± 0.00 | 1.08 ± 0.01 | 1.53 ± 0.03 |
| 0,5 | 0.50 ± 0.00 | 1.02 ± 0.01 | 1.49 ± 0.03 |
| 1 | 0.53 ± 0.01 | 1.13 ± 0.02 | 1.64 ± 0.03 |
| 2 | 0.58 ± 0.01 | 1.28 ± 0.02 | 1.86 ± 0.03 |
| 4 | 0.63 ± 0.01 | 1.45 ± 0.02 | 2.13 ± 0.04 |

Poisson-Bezug je Last: 70 %: 0.73 ± 0.01, 85 %: 2.00 ± 0.07, 90 %: 3.31 ± 0.15

## Urteile gegen die vorab festgelegten Hypothesen

| Hypothese | Urteil | Zahl |
|---|---|---|
| H2a | bestätigt | Einzelfahrplan (exponentiell): nicht fallend über d = 0 bis 4: 0,53, 0,54, 0,56, 0,60, 0,68, 0,79, 0,93 |
| H2b | bestätigt | Pulk 4: bestes d = 0,25, 0,76 gegen 0,97 (21 %); Pulk 8: bestes d = 0,5, 1,02 gegen 1,81 (44 %) |
| H2c | bestätigt | Minimum bei m = 8 liegt bei d = 0,5 |
| H2d | bestätigt | Einzel bei d = 4: 0,93 gegen 75 % von Poisson 1,50 |
| H2k | bestätigt | Wartezeit nicht fallend in m über 1, 2, 4, 8, 16 bei jedem d des Rasters |
| H2e | bestätigt | Pulk 8: Verbesserung mindestens 10 % bei gleichverteilter Verspätung und bei Last 70 % und 90 %: gleich/85: 53 %, exp/70: 66 %, exp/90: 33 % |
| H2f(i) | bestätigt | m = 8, 80/20 gegen exponentiell bei d = 0,25; 0,5; 1: 1,65 gegen 1,08; 1,71 gegen 1,02; 1,78 gegen 1,13 |
| H2f(ii) | bestätigt | größte Verbesserung gegen d = 0: 80/20 12 %, exponentiell 44 % |
| H2f(iii) | bestätigt | 80/20: größte Verbesserung 12 % (Schwelle 10 %) |
| H2f′ | bestätigt | Einzelfahrplan, 80/20: nicht fallend über d = 0 bis 4: 0,53, 0,56, 0,61, 0,66, 0,72, 0,79, 0,86 |
| H2g | **widerlegt** | Einzel bei d = 64: 1,64 gegen 90 % von Poisson 1,80 |
| H2h | bestätigt | Einzel bei d = 16: 1,27 gegen 90 % von Poisson 1,80 |
