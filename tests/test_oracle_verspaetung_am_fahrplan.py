"""Orakel-Test verspaetung-am-fahrplan-demo: der Kern (Wartezeiten eines FIFO-Knotens mit c Bedienern) gegen andere Rechenwege.

1. **Zweitsimulation, bitgleich.** Eine getrennte ereignisdiskrete Simulation (Ereignisliste mit heapq, Warteschlange als deque, Bediener als Zähler) rechnet dieselben Ankünfte
   und Bedienzeiten. Beide Wege kennen keine gemeinsame Funktion; verlangt wird `np.array_equal` der Wartezeiten, auf 60 Instanzen mit allen Quellen, c = 1 bis 4 und Bedienstreuung k = 1 bis 16.
2. **Geschlossene Formeln für zufällige Ankünfte** (hier gibt es sie, für den Fahrplan mit Verspätung nicht): Erlang C (M/M/c) und Pollaczek-Chintschin (M/G/1 mit Erlang-k-Bedienung),
   jeweils gegen die Simulation innerhalb von 3 Standardfehlern über die 40 festen Läufe. Die Formeln stehen hier ausgeschrieben, nach I. Adan und J. Resing, „Queueing Theory“ (TU Eindhoven, 28.02.2002):
   M/M/c Gl. (5.1) und (5.3), S. 44; M/G/1 Gl. (7.14) mit der mittleren Restbedienzeit (7.15), S. 68. An einem Handwert geprüft (c = 2, a = 1,6: Wartewahrscheinlichkeit 64/90 = 0,7111, Wq = 0,7111 / 0,4 = 1,7778).
Beides ist ein anderer Rechenweg als der Kern (DEMO-PLAYBOOK §12)."""

import heapq
from collections import deque
from math import factorial

import numpy as np
import pytest

import vsp_algorithm as A
import vsp_constants as C
import vsp_evaluation as ev
import vsp_scenario as S


def ereignis_simulation(ankuenfte, bedienzeit, c):
    """Getrennte Ereignissimulation: Ankunft- und Abgangsereignisse in einer Ereignisliste, FIFO-Warteschlange, c Bediener als Zähler. Gibt die Wartezeiten je Ankunft."""
    n = len(ankuenfte)
    wartezeit = np.empty(n)
    ereignisse = [(float(ankuenfte[i]), 1, i) for i in range(n)]   # (Zeit, Art, Nummer); Art 0 = Abgang vor Art 1 = Ankunft bei Gleichstand
    heapq.heapify(ereignisse)
    warteschlange = deque()
    frei = c
    while ereignisse:
        zeit, art, i = heapq.heappop(ereignisse)
        if art == 1:
            if frei > 0:
                frei -= 1
                wartezeit[i] = zeit - ankuenfte[i]
                heapq.heappush(ereignisse, (zeit + float(bedienzeit[i]), 0, i))
            else:
                warteschlange.append(i)
        else:
            if warteschlange:
                j = warteschlange.popleft()
                wartezeit[j] = zeit - ankuenfte[j]
                heapq.heappush(ereignisse, (zeit + float(bedienzeit[j]), 0, j))
            else:
                frei += 1
    return wartezeit


def test_handbeispiel_der_zweitsimulation():
    """Das Orakel selbst an einem Handbeispiel: ein Bediener, Ankünfte 0, 1, 2, Bedienzeit 2 je Fahrzeug: Beginn 0, 2, 4, Wartezeiten 0, 1, 2."""
    assert list(ereignis_simulation(np.array([0.0, 1.0, 2.0]), np.full(3, 2.0), 1)) == [0.0, 1.0, 2.0]
    assert list(ereignis_simulation(np.zeros(4), np.full(4, 2.0), 2)) == [0.0, 0.0, 2.0, 2.0]


def _instanzen():
    quellen = ["poisson"] + [(m, v, d) for m in (1, 2, 8, 16) for v in C.VERTEILUNGEN for d in (0.0, 0.25, 1.0, 4.0)]
    fall = 0
    for q in quellen:
        for c in (1, 2, 3, 4):
            fall += 1
            if fall % 3 == 0:   # jede dritte Kombination: 60 Instanzen
                yield q, c, (1, 2, 4, 16)[fall % 4], 14500 + fall


def test_kern_ist_bitgleich_zur_zweitsimulation_auf_60_instanzen():
    anzahl = 0
    for q, c, ks, seed in _instanzen():
        n = 400
        rho = (0.5, 0.7, 0.85, 0.95)[seed % 4]
        a = S.quelle_poisson(seed, n, rho, c) if q == "poisson" else S.quelle_fahrplan(seed, n, q[0], q[2], q[1], rho, c)
        bed = S.bedienzeiten(seed, n, ks)
        assert np.array_equal(A.wartezeiten(a, bed, c)[0], ereignis_simulation(a, bed, c)), (q, c, ks, seed)
        anzahl += 1
    assert anzahl >= 60


def test_gleichzeitige_ankuenfte_im_pulk_bitgleich():
    """Pulks (viele Fahrzeuge zur selben Zeit) und Abgänge, die genau auf eine Ankunft fallen (Bedienzeit 1, ganzzahlige Zeiten): der Gleichstand verändert keine Wartezeit."""
    a = np.repeat(np.arange(1.0, 40.0), 3)
    bed = np.ones(len(a))
    for c in (1, 2, 3, 4):
        assert np.array_equal(A.wartezeiten(a, bed, c)[0], ereignis_simulation(a, bed, c))


# --- Geschlossene Formeln für zufällige Ankünfte ------------------------------------------------------------------------------------------

def erlang_c_wq(rho: float, c: int) -> float:
    """Mittlere Wartezeit im M/M/c, Bedienzeit 1: Wq = P(warten) / (c - λ), P(warten) = (a^c / c!) / (1 - ρ) / (Σ_{k<c} a^k / k! + (a^c / c!) / (1 - ρ))."""
    a = rho * c
    summe = sum(a ** k / factorial(k) for k in range(c))
    letzter = a ** c / factorial(c) / (1.0 - rho)
    return letzter / (summe + letzter) / (c - a)


def pollaczek_chintschin_wq(rho: float, ks: int) -> float:
    """M/G/1, Bedienzeit Erlang-ks mit Mittel 1: Wq = λ E[S²] / (2 (1 - ρ)), E[S²] = 1 + 1/ks, λ = ρ."""
    return rho * (1.0 + 1.0 / ks) / (2.0 * (1.0 - rho))


def test_formeln_an_handwerten():
    assert erlang_c_wq(0.8, 2) == pytest.approx(64 / 90 / 0.4)                       # a = 1,6: Wartewahrscheinlichkeit 0,7111
    assert erlang_c_wq(0.5, 1) == pytest.approx(0.5 / (1 - 0.5))                      # M/M/1: Wq = ρ / (1 - ρ)
    assert pollaczek_chintschin_wq(0.8, 1) == pytest.approx(4.0)                      # exponentiell: ρ / (1 - ρ)
    assert pollaczek_chintschin_wq(0.8, 2) == pytest.approx(3.0)


@pytest.mark.parametrize("rho_pct, c", [(60, 1), (80, 1), (60, 2), (80, 2), (80, 3)])
def test_poisson_exponentiell_trifft_erlang_c(rho_pct, c):
    mittel, se = ev.mittel_se(ev.poisson_je_seed(rho_pct, c, 1))
    assert abs(mittel - erlang_c_wq(rho_pct / 100, c)) < 3 * se, (mittel, se)


@pytest.mark.parametrize("rho_pct, ks", [(60, 2), (80, 2), (80, 4), (70, 16)])
def test_poisson_ein_bediener_trifft_pollaczek_chintschin(rho_pct, ks):
    mittel, se = ev.mittel_se(ev.poisson_je_seed(rho_pct, 1, ks))
    assert abs(mittel - pollaczek_chintschin_wq(rho_pct / 100, ks)) < 3 * se, (mittel, se)
