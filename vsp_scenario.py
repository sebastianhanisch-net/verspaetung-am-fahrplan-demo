"""Szenario: die Quelle eines Knotens. Fahrplan (Einzel oder Pulk), Verspätung je Fahrzeug, Poisson-Bezug, Bedienzeiten.

Zeiten in Bedienzeiten (mittlere Bedienzeit 1). Die Last ρ legt die Ankunftsrate fest: λ = ρ · c. Der **Takt** eines Fahrplans mit m Fahrzeugen je Fahrplanzeit
ist m / λ, damit bleibt die mittlere Ankunftsrate gleich, egal wie groß der Pulk ist (gleiche Tagesmenge). Die Verspätung d wird in Takten angegeben.
Zufall: SplitMix64 aus `vsp_zufall.py` (kein numpy.random), ein Strom je (Seed, Zweck, Teil).
"""

import numpy as np

import vsp_zufall as z

# Zwecke der Zufallsströme: (Seed, Zweck, 0)
Z_ANKUNFT, Z_BEDIEN, Z_VERSPAET, Z_AUSWAHL = 1, 2, 4, 6

ANTEIL_SPAET = 0.2     # Verteilung „achtzig“: jedes Fahrzeug ist mit dieser Wahrscheinlichkeit verspätet ...
FAKTOR_SPAET = 5.0     # ... und dann im Mittel um das Fünffache der mittleren Verspätung (Mittel insgesamt: 0,2 · 5 · d = d)


def _gleich(seed: int, zweck: int, n: int) -> np.ndarray:
    return z.gleichverteilt(z.strom_zustand(seed, zweck, 0), n)


def ankunftsrate(rho: float, c: int) -> float:
    return rho * c


def takt(m: int, rho: float, c: int) -> float:
    """Abstand zweier Fahrplanzeiten; m Fahrzeuge je Fahrplanzeit ergeben im Mittel die Rate λ."""
    return m / ankunftsrate(rho, c)


def fahrplan(n: int, m: int, takt_: float) -> np.ndarray:
    """Pünktlicher Fahrplan: m Fahrzeuge je Fahrplanzeit, erste Fahrplanzeit nach einem Takt, n Ankünfte insgesamt."""
    return (np.arange(n) // m) * takt_ + takt_


def verspaetungen(seed: int, n: int, mittel: float, verteilung: str) -> np.ndarray:
    """Verspätung je Fahrzeug in Zeiteinheiten, nie negativ, mit dem Mittel `mittel`. Dieselben Gleichverteilten für jedes Mittel (skaliert nur):
    Kurven über d sind damit glatt (gemeinsamer Zufall), ohne dass sich die Verteilung ändert."""
    if verteilung == "exp":
        return -mittel * z.ln(1.0 - _gleich(seed, Z_VERSPAET, n))
    if verteilung == "gleich":
        return _gleich(seed, Z_VERSPAET, n) * 2.0 * mittel
    if verteilung == "achtzig":
        spaet = _gleich(seed, Z_AUSWAHL, n) < ANTEIL_SPAET
        return np.where(spaet, -(FAKTOR_SPAET * mittel) * z.ln(1.0 - _gleich(seed, Z_VERSPAET, n)), 0.0)
    raise ValueError(verteilung)


def ankuenfte_mit_verspaetung(plan: np.ndarray, verspaetung: np.ndarray) -> np.ndarray:
    """Tatsächliche Ankunftszeiten (aufsteigend sortiert; ein verspätetes Fahrzeug kann hinter spätere Fahrplanzeiten geraten)."""
    return np.sort(plan + verspaetung)


def quelle_fahrplan(seed: int, n: int, m: int, d_takte: float, verteilung: str, rho: float, c: int) -> np.ndarray:
    """Ankünfte eines Fahrplans mit Pulkgröße m und mittlerer Verspätung d (in Takten)."""
    t = takt(m, rho, c)
    plan = fahrplan(n, m, t)
    if d_takte <= 0:
        return plan
    return ankuenfte_mit_verspaetung(plan, verspaetungen(seed, n, d_takte * t, verteilung))


def quelle_poisson(seed: int, n: int, rho: float, c: int) -> np.ndarray:
    """Poisson-Bezug: gleiche Rate, unabhängige exponentielle Abstände."""
    return np.cumsum(-(1.0 / ankunftsrate(rho, c)) * z.ln(1.0 - _gleich(seed, Z_ANKUNFT, n)))


def bedienzeiten(seed: int, n: int, ks: int) -> np.ndarray:
    """Erlang-k-Bedienzeiten mit Mittel 1 (Summe von ks Exponentiellen mit Mittel 1/ks)."""
    u = z.gleichverteilt(z.strom_zustand(seed, Z_BEDIEN, 0), n * ks).reshape(n, ks)
    return (-(1.0 / ks) * z.ln(1.0 - u)).sum(axis=1)
