"""Kern gegen Handrechnung auf Mini-Instanzen (conftest.py) und gegen die Definitionen von Fahrplan, Verspätung und Bedienzeit."""

import numpy as np
import pytest

import vsp_algorithm as A
import vsp_constants as C
import vsp_scenario as S


def _mittel(plan, bed, c=1, verspaetung=None):
    a = plan if verspaetung is None else S.ankuenfte_mit_verspaetung(plan, verspaetung)
    return float(A.wartezeiten(a, bed, c)[0].mean())


@pytest.mark.parametrize("d, erwartet", [(0.0, 0.5), (0.5, 0.25), (1.0, 0.0), (2.0, 0.0), (3.0, 0.0), (3.5, 0.1875)])
def test_pulk_von_zwei_handrechnung(pulk2, d, erwartet):
    """Zweites Fahrzeug jedes Pulks um d verspätet: bis d = 3 ist seine Wartezeit max(0, 1 - d), Mittel über alle 8 Fahrzeuge die Hälfte davon; bei d = 3,5 trifft es den nächsten Pulk, dessen erstes Fahrzeug 0,5 wartet (3 von 8)."""
    plan, bed = pulk2
    verspaetung = np.tile([0.0, d], 4)
    assert _mittel(plan, bed, 1, verspaetung) == pytest.approx(erwartet)


def test_pulk_von_zwei_ohne_verspaetung_wartezeiten_im_einzelnen(pulk2):
    plan, bed = pulk2
    assert list(A.wartezeiten(plan, bed, 1)[0]) == [0.0, 1.0] * 4


def test_einzelfahrplan_eine_verspaetung_schadet(einzel2):
    """Fahrzeug 1 (Fahrplanzeit 2) kommt um 1,5 später: Ankunft 3,5, belegt bis 4,5. Das nächste (Ankunft 4) wartet 0,5; alle anderen nicht. Mittel 0,5 / 8 = 0,0625; ohne Verspätung 0."""
    plan, bed = einzel2
    verspaetung = np.zeros(8)
    verspaetung[0] = 1.5
    assert _mittel(plan, bed, 1) == 0.0
    assert _mittel(plan, bed, 1, verspaetung) == pytest.approx(0.5 / 8)
    assert 0.5 / 8 == 0.0625


def test_zwei_bediener_handrechnung():
    """4 Fahrzeuge zur Zeit 0, Bedienzeit je 2, zwei Bediener: die ersten beiden warten 0, die nächsten beiden 2."""
    w = A.wartezeiten(np.zeros(4), np.full(4, 2.0), 2)[0]
    assert list(w) == [0.0, 0.0, 2.0, 2.0]


def test_fahrplan_pulk_handrechnung():
    """Pulk 2, Takt 3: erste Fahrplanzeit nach einem Takt (3), dann 6, 9; je zwei Fahrzeuge."""
    assert list(S.fahrplan(6, 2, 3.0)) == [3.0, 3.0, 6.0, 6.0, 9.0, 9.0]
    assert list(S.fahrplan(5, 1, 0.5)) == [0.5, 1.0, 1.5, 2.0, 2.5]


def test_takt_haelt_die_rate_gleich():
    """Takt = m / (ρ c): m Fahrzeuge je Takt ergeben für jedes m dieselbe mittlere Rate ρ c."""
    for m in C.PULKGROESSEN:
        assert m / S.takt(m, 0.85, 2) == pytest.approx(0.85 * 2)
    assert S.takt(8, 0.85, 2) == pytest.approx(8 / 1.7)


def test_mittel_der_verspaetungen_ist_d_fuer_alle_verteilungen():
    """Mittel einer großen Stichprobe (n = 200 000 aus einem Strom) bei d·Takt = 3: exponentiell, gleichverteilt, 80/20 (Mittel 0,2 · 5 · 3 = 3)."""
    for v in C.VERTEILUNGEN:
        x = S.verspaetungen(7, 200_000, 3.0, v)
        assert x.min() >= 0.0
        assert x.mean() == pytest.approx(3.0, rel=0.03), v


def test_achtzig_zwanzig_hat_80_prozent_puenktliche():
    x = S.verspaetungen(7, 200_000, 3.0, "achtzig")
    assert (x == 0.0).mean() == pytest.approx(0.8, abs=0.005)
    assert x[x > 0].mean() == pytest.approx(15.0, rel=0.03)   # 5 · 3


def test_gleichverteilte_verspaetung_liegt_in_null_bis_zwei_d():
    x = S.verspaetungen(11, 50_000, 3.0, "gleich")
    assert x.min() >= 0.0 and x.max() < 6.0


@pytest.mark.parametrize("ks", [1, 2, 4, 16])
def test_bedienzeit_mittel_eins_und_varianz_ein_ks_tel(ks):
    s = S.bedienzeiten(5, 100_000, ks)
    assert s.mean() == pytest.approx(1.0, rel=0.01)
    assert s.var() == pytest.approx(1.0 / ks, rel=0.03)


def test_poisson_rate():
    a = S.quelle_poisson(3, 100_000, 0.85, 2)
    assert np.all(np.diff(a) > 0)
    assert (len(a) / a[-1]) == pytest.approx(1.7, rel=0.01)


def test_batch_zeile_ist_ein_einzelner_lauf():
    """`lauf_fahrplan` rechnet alle (d, Seed) in einem Durchgang; jede Zelle muss dem Einzellauf entsprechen (Reihenfolge d-Block, darin Seeds)."""
    seeds, ds = (14100, 14101, 14102), (0.0, 0.5, 2.0)
    n = 500
    erg = A.lauf_fahrplan(4, ds, "exp", 0.85, 2, 2, seeds=seeds, n=n)
    assert erg.shape == (3, 3)
    for i, d in enumerate(ds):
        for j, seed in enumerate(seeds):
            a = S.quelle_fahrplan(seed, n, 4, d, "exp", 0.85, 2)
            w = A.wartezeiten(a, S.bedienzeiten(seed, n, 2), 2)[0]
            assert erg[i, j] == w[C.N_EINSCHWING:].mean()


def test_d_null_ist_der_reine_fahrplan():
    a = S.quelle_fahrplan(14100, 100, 8, 0.0, "exp", 0.85, 2)
    assert np.array_equal(a, S.fahrplan(100, 8, S.takt(8, 0.85, 2)))
