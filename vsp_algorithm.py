"""Kern: Knoten mit c gleichen Bedienern, FIFO, unendliche Schlange. Gerechnet für viele Läufe gleichzeitig (eine Zeile je Lauf).

Je Ankunft: der Bediener, der am frühesten frei wird, bedient sie ab max(Ankunft, frei). Wartezeit = Beginn minus Ankunft. Das ist dieselbe Rechnung
wie eine ereignisdiskrete Simulation mit Warteschlange, nur ohne Ereignisliste; `tests/test_oracle_verspaetung_am_fahrplan.py` rechnet sie mit einer
getrennten Ereignissimulation (heapq) nach und verlangt bitgleiche Wartezeiten.
"""

import numpy as np

import vsp_constants as C
import vsp_scenario as S


def wartezeiten(ankuenfte: np.ndarray, bedienzeit: np.ndarray, c: int) -> np.ndarray:
    """Wartezeiten aller Ankünfte, Form (Läufe, n). `ankuenfte` je Zeile aufsteigend; `bedienzeit` Form (Läufe, n) oder (n,) (gleich für alle Läufe)."""
    a = np.atleast_2d(np.asarray(ankuenfte, dtype=np.float64))
    if c < 1:
        raise ValueError("c muss mindestens 1 sein")
    runs, n = a.shape
    s = np.broadcast_to(np.asarray(bedienzeit, dtype=np.float64), a.shape)
    a_t = np.ascontiguousarray(a.T)   # (n, Läufe): jede Ankunftsnummer zusammenhängend
    s_t = np.ascontiguousarray(s.T)
    frei = np.zeros((runs, c))
    zeilen = np.arange(runs)
    w_t = np.empty_like(a_t)
    for i in range(n):
        j = frei.argmin(axis=1)
        start = np.maximum(a_t[i], frei[zeilen, j])
        w_t[i] = start - a_t[i]
        frei[zeilen, j] = start + s_t[i]
    return np.ascontiguousarray(w_t.T)


def mittlere_wartezeiten(ankuenfte: np.ndarray, bedienzeit: np.ndarray, c: int, einschwing: int = C.N_EINSCHWING) -> np.ndarray:
    """Mittlere Wartezeit je Lauf ohne die ersten `einschwing` Ankünfte."""
    n = np.atleast_2d(ankuenfte).shape[1]
    if not 0 <= einschwing < n:
        raise ValueError("einschwing muss kleiner sein als die Zahl der Ankünfte")
    return wartezeiten(ankuenfte, bedienzeit, c)[:, einschwing:].mean(axis=1)


def bedienzeiten_matrix(ks: int, seeds=C.SWEEP_SEEDS, n: int = C.N_ANKUENFTE) -> np.ndarray:
    return np.stack([S.bedienzeiten(s, n, ks) for s in seeds])


def lauf_poisson(rho: float, c: int, ks: int, seeds=C.SWEEP_SEEDS, n: int = C.N_ANKUENFTE) -> np.ndarray:
    """Mittlere Wartezeit je Seed bei Poisson-Ankünften (Bezug)."""
    a = np.stack([S.quelle_poisson(s, n, rho, c) for s in seeds])
    return mittlere_wartezeiten(a, bedienzeiten_matrix(ks, seeds, n), c)


def lauf_fahrplan(m: int, d_raster, verteilung: str, rho: float, c: int, ks: int, seeds=C.SWEEP_SEEDS, n: int = C.N_ANKUENFTE) -> np.ndarray:
    """Mittlere Wartezeit je (d, Seed), Form (len(d_raster), len(seeds)). Alle d und alle Seeds laufen in einem Durchgang; die Bedienzeiten
    eines Seeds sind für jedes d dieselben (gemeinsamer Zufall)."""
    d_raster = tuple(d_raster)
    a = np.stack([S.quelle_fahrplan(s, n, m, d, verteilung, rho, c) for d in d_raster for s in seeds])
    bed = np.tile(bedienzeiten_matrix(ks, seeds, n), (len(d_raster), 1))
    return mittlere_wartezeiten(a, bed, c).reshape(len(d_raster), len(seeds))


def protokoll(ankuenfte: np.ndarray, bedienzeit: np.ndarray, c: int) -> tuple[np.ndarray, np.ndarray]:
    """Ein Lauf mit dem, was `wartezeiten` nur als Differenz zurückgibt: Bedienbeginn und Nummer des Bedieners je Ankunft (Reihenfolge der aufsteigend sortierten Ankünfte).
    Dieselbe Rechnung wie `wartezeiten` (der Bediener mit der kleinsten Freizeit, bei Gleichstand der mit der kleinsten Nummer; Beginn = max(Ankunft, Freizeit)),
    mit Python-Zahlen statt Feldern; `tests/test_szene.py` verlangt Beginn − Ankunft bitgleich zu `wartezeiten`. Die Draufsicht (`vsp_szene.py`) ordnet nur dieses Protokoll um."""
    if c < 1:
        raise ValueError("c muss mindestens 1 sein")
    a = np.asarray(ankuenfte, dtype=np.float64).ravel().tolist()
    s = np.asarray(bedienzeit, dtype=np.float64).ravel().tolist()
    if len(a) != len(s):
        raise ValueError("Ankünfte und Bedienzeiten haben verschiedene Längen")
    frei = [0.0] * c
    start, wer = [], []
    for ai, si in zip(a, s):
        j = frei.index(min(frei))
        b = max(ai, frei[j])
        start.append(b)
        wer.append(j)
        frei[j] = b + si
    return np.array(start, dtype=np.float64), np.array(wer, dtype=np.int64)
