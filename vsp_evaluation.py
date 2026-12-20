"""Kennzahlen, Verdikt-Logik und Sweeps.

Alle Kurven sind Mittel über die 40 festen Läufe `SWEEP_SEEDS` (je Lauf 6000 Ankünfte, die ersten 300 nicht gezählt); der Standardfehler ist die Standardabweichung der
40 Lauf-Mittel durch √40. Ein Unterschied gilt als erkennbar, wenn er mehr als 2 · √(SE_a² + SE_b²) beträgt (konservativ: gemeinsamer Zufall der Läufe bleibt ungenutzt).
Verdikte sind reine Funktionen `verdict_*(...) -> (Art, Text)`; die App ruft `getattr(st, Art)(Text)`.
"""

from dataclasses import dataclass
from functools import lru_cache
from math import hypot, sqrt

import numpy as np

import vsp_algorithm as A
import vsp_constants as C
import vsp_scenario as S

SIGMAS = 2.0


@dataclass(frozen=True)
class Settings:
    m: int = C.DEFAULT_M
    verteilung: str = C.DEFAULT_VERTEILUNG
    d: float = C.DEFAULT_D
    rho_pct: int = C.DEFAULT_RHO_PCT
    c: int = C.DEFAULT_C
    ks: int = C.DEFAULT_KS
    seed: int = C.DEFAULT_SEED

    @property
    def rho(self) -> float:
        return self.rho_pct / 100.0


# --- Hilfen ---------------------------------------------------------------------------------------------------------------------------------

def de(x: float, nd: int = 2) -> str:
    """Zahl mit Dezimalkomma."""
    return f"{x:.{nd}f}".replace(".", ",")


def de_vz(x: float, nd: int = 2) -> str:
    """Zahl mit Vorzeichen und Dezimalkomma (für Deltas)."""
    return f"{x:+.{nd}f}".replace(".", ",")


def d_text(d: float) -> str:
    """Verspätung in Takten ohne überflüssige Nullen: 0,25 · 0,5 · 1 · 64."""
    return f"{d:g}".replace(".", ",")


def mittel_se(per_seed) -> tuple[float, float]:
    a = np.asarray(per_seed, dtype=float)
    return float(a.mean()), float(a.std(ddof=1) / sqrt(len(a)))


def deutlich_ueber(a: tuple[float, float], b: tuple[float, float], k: float = SIGMAS) -> bool:
    """Liegt a mehr als k kombinierte Standardfehler über b? (a, b = (Mittel, Standardfehler))"""
    return a[0] - b[0] > k * hypot(a[1], b[1])


def prozent_unter(wert: float, basis: float) -> float:
    """Um wie viel Prozent der Basis `wert` unter `basis` liegt (negativ: darüber); ohne Basis (0) gibt es nichts zu vergleichen."""
    return 0.0 if basis <= 0 else 100.0 * (basis - wert) / basis


# --- Messläufe (gecacht; Rückgabe nicht verändern) ------------------------------------------------------------------------------------------

@lru_cache(maxsize=48)
def kurven(verteilung: str, rho_pct: int, c: int, ks: int, d_raster: tuple = C.D_GRID) -> dict:
    """{m: Array (len(d_raster), Seeds)} der mittleren Wartezeiten je Lauf, für alle Pulkgrößen."""
    return {m: A.lauf_fahrplan(m, d_raster, verteilung, rho_pct / 100.0, c, ks) for m in C.PULKGROESSEN}


@lru_cache(maxsize=48)
def poisson_je_seed(rho_pct: int, c: int, ks: int) -> np.ndarray:
    return A.lauf_poisson(rho_pct / 100.0, c, ks)


@lru_cache(maxsize=48)
def kurve_eine(m: int, verteilung: str, rho_pct: int, c: int, ks: int, d_raster: tuple = C.D_GRID) -> np.ndarray:
    """Array (len(d_raster), Seeds) für eine Pulkgröße (für Vergleiche, die nur eine Pulkgröße brauchen)."""
    return A.lauf_fahrplan(m, d_raster, verteilung, rho_pct / 100.0, c, ks)


def zeile(per_seed_je_d: np.ndarray) -> list[tuple[float, float]]:
    """(Mittel, SE) je d aus einem Array (len(d), Seeds)."""
    return [mittel_se(r) for r in per_seed_je_d]


def bestes_d(werte: list[tuple[float, float]], d_raster=C.D_GRID) -> tuple[float, tuple[float, float]]:
    """d > 0 mit der kleinsten mittleren Wartezeit (Gleichstand: kleineres d)."""
    i = min(range(1, len(d_raster)), key=lambda j: (werte[j][0], j))
    return d_raster[i], werte[i]


# --- Zeitstrahl (ein Lauf zum Anschauen) ----------------------------------------------------------------------------------------------------

def zeitstrahl(s: Settings, start_takt: int = 20, takte: int = 4) -> dict:
    """Ankünfte eines Laufs vor (pünktlich) und nach der Verspätung in einem Fenster von `takte` Takten, mit Wartezeiten. Das Fenster beginnt einen halben Takt vor der
    Fahrplanzeit `start_takt` · Takt, so dass genau die Fahrplanzeiten `start_takt` bis `start_takt + takte - 1` (in Takten) darin liegen, auch wenn Rundung sie um ein Bit verschiebt."""
    n = C.N_ANKUENFTE
    plan = S.quelle_fahrplan(s.seed, n, s.m, 0.0, s.verteilung, s.rho, s.c)
    spaet = S.quelle_fahrplan(s.seed, n, s.m, s.d, s.verteilung, s.rho, s.c)
    bed = S.bedienzeiten(s.seed, n, s.ks)
    w = A.wartezeiten(np.stack([plan, spaet]), bed, s.c)
    t = S.takt(s.m, s.rho, s.c)
    lo, hi = (start_takt - 0.5) * t, (start_takt + takte - 0.5) * t
    out = {"takt": t, "lo": lo, "hi": hi}
    for name, a, wz in (("vorher", plan, w[0]), ("nachher", spaet, w[1])):
        mask = (a >= lo) & (a < hi)
        out[name] = {"a": a[mask], "w": wz[mask], "mittel": float(wz[mask].mean()) if mask.any() else 0.0}
    return out


# --- Verdikte -------------------------------------------------------------------------------------------------------------------------------

def verdict_wirkung(m: int, d: float, verteilung_name: str, w0: tuple[float, float], wd: tuple[float, float], poisson: float) -> tuple[str, str]:
    """Kernfrage: hilft oder schadet die Verspätung d bei Pulkgröße m? w0 = Wartezeit ohne Verspätung, wd = mit; beide (Mittel, SE) in Bedienzeiten."""
    fahrplan = "dem Einzelfahrplan" if m == 1 else f"dem Pulk-Fahrplan mit {m} Fahrzeugen je Fahrplanzeit"
    if d <= 0:
        return "info", (f"Ohne Verspätung kommen alle Fahrzeuge pünktlich: Wartezeit **{de(w0[0])}** Bedienzeiten bei {fahrplan}; "
                        f"bei zufälligen Ankünften (Poisson) wären es {de(poisson)}. Verspätung wählen, um die Wirkung zu sehen.")
    if deutlich_ueber(w0, wd):
        return "success", (f"Bei {fahrplan} **hilft** eine mittlere Verspätung von {d_text(d)} Takt ({verteilung_name}): Wartezeit **{de(wd[0])}** statt {de(w0[0])} Bedienzeiten, "
                           f"also {de(prozent_unter(wd[0], w0[0]), 0)} % kürzer als ohne Verspätung (Poisson: {de(poisson)}).")
    if deutlich_ueber(wd, w0):
        return "warning", (f"Bei {fahrplan} **schadet** eine mittlere Verspätung von {d_text(d)} Takt ({verteilung_name}): Wartezeit **{de(wd[0])}** statt {de(w0[0])} Bedienzeiten, "
                           f"also {de(-prozent_unter(wd[0], w0[0]), 0)} % länger als ohne Verspätung (Poisson: {de(poisson)}).")
    return "info", (f"Bei {fahrplan} ist mit einer mittleren Verspätung von {d_text(d)} Takt ({verteilung_name}) kein Unterschied zu erkennen: "
                    f"{de(wd[0])} gegen {de(w0[0])} Bedienzeiten (innerhalb von {int(SIGMAS)} Standardfehlern).")


def verdict_vergleich_verteilungen(m: int, d: float, werte: dict[str, tuple[float, float]]) -> tuple[str, str]:
    """Drei Verteilungen mit gleichem Mittel d bei Pulkgröße m. `werte` = {Schlüssel: (Mittel, SE)}."""
    exp, gleich, acht = werte["exp"], werte["gleich"], werte["achtzig"]
    wer = "Beim Einzelfahrplan" if m == 1 else f"Bei {m} Fahrzeugen je Fahrplanzeit"
    kopf = f"{wer} und mittlerer Verspätung {d_text(d)} Takt: exponentiell {de(exp[0])}, gleichverteilt {de(gleich[0])}, 80 % pünktlich {de(acht[0])} Bedienzeiten."
    if d <= 0:
        return "info", "Ohne Verspätung gibt es keinen Unterschied zwischen den Verteilungen: " + kopf
    if deutlich_ueber(acht, exp):
        return "info", kopf + f" Die 80/20-Verteilung wartet bei gleichem Mittel **länger** als die exponentielle ({de(acht[0] - exp[0])} Bedienzeiten mehr)."
    if deutlich_ueber(exp, acht):
        return "info", kopf + f" Die 80/20-Verteilung wartet bei gleichem Mittel **kürzer** als die exponentielle ({de(exp[0] - acht[0])} Bedienzeiten weniger)."
    return "info", kopf + " Zwischen 80/20 und exponentiell ist bei gleichem Mittel kein Unterschied zu erkennen."


def verdict_last(m: int, zeilen: dict[int, list[tuple[float, float]]], d_raster=C.D_GRID) -> tuple[str, str]:
    """Beste Verspätung je Last. `zeilen` = {ρ in %: [(Mittel, SE) je d]}."""
    teile, hilft = [], 0
    for rho_pct, werte in zeilen.items():
        d_best, w_best = bestes_d(werte, d_raster)
        besser = deutlich_ueber(werte[0], w_best)
        hilft += besser
        teile.append(f"ρ = {rho_pct} %: {de(werte[0][0])} ohne Verspätung, {de(w_best[0])} bei {d_text(d_best)} Takt ({de(prozent_unter(w_best[0], werte[0][0]), 0)} % kürzer)")
    kopf = f"Pulkgröße {m}, beste Verspätung aus dem Raster je Last: " + "; ".join(teile) + "."
    if hilft == len(zeilen):
        return "success", kopf + f" Bei allen {len(zeilen)} Lasten gibt es eine Verspätung, die die Wartezeit erkennbar senkt."
    return "info", kopf + f" Bei {hilft} von {len(zeilen)} Lasten senkt eine Verspätung die Wartezeit erkennbar."


def verdict_grenzwert(werte: list[tuple[float, float]], poisson: tuple[float, float], d_raster=C.D_GRENZ) -> tuple[str, str]:
    """Einzelfahrplan: Wartezeit gegen die Poisson-Wartezeit, je Verspätung. Zeigt, wie weit Verspätung allein den Fahrplan zum Zufall macht."""
    anteile = [100.0 * w[0] / poisson[0] if poisson[0] > 0 else 0.0 for w in werte]
    teile = ", ".join(f"d = {d_text(d)}: {de(a, 0)} %" for d, a in zip(d_raster, anteile))
    return "info", f"Wartezeit des Einzelfahrplans in Prozent der Poisson-Wartezeit ({de(poisson[0])} Bedienzeiten): {teile}."


# --- Tabellen für README und Messskript ----------------------------------------------------------------------------------------------------

def tabelle_kurven(verteilung: str, rho_pct: int, c: int, ks: int) -> dict[int, list[tuple[float, float]]]:
    return {m: zeile(a) for m, a in kurven(verteilung, rho_pct, c, ks).items()}
