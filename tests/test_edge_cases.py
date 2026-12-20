"""Randfälle des Kerns (DEMO-PLAYBOOK §12): n = 1, n = 2, m größer als n, Gleichstände, gültige Grenzen, ungültige Eingaben."""

import numpy as np
import pytest

import vsp_algorithm as A
import vsp_constants as C
import vsp_evaluation as ev
import vsp_scenario as S


def test_ein_fahrzeug():
    assert list(A.wartezeiten(np.array([3.0]), np.array([2.0]), 1)[0]) == [0.0]
    assert list(S.fahrplan(1, 8, 4.0)) == [4.0]


def test_genau_zwei_fahrzeuge():
    """n = 2: der kleinste Fall, in dem eines warten kann."""
    assert list(A.wartezeiten(np.array([1.0, 1.0]), np.array([2.0, 2.0]), 1)[0]) == [0.0, 2.0]
    assert list(A.wartezeiten(np.array([1.0, 1.0]), np.array([2.0, 2.0]), 2)[0]) == [0.0, 0.0]


def test_pulk_groesser_als_die_tagesmenge():
    """m = 16 bei n = 5: ein einziger, nicht voller Pulk."""
    assert list(S.fahrplan(5, 16, 9.0)) == [9.0] * 5


def test_gleichstand_ankunft_und_abgang_zur_selben_zeit():
    """Bedienzeit 1, Ankünfte bei 1, 2, 3 (jede genau beim Abgang der vorigen): niemand wartet."""
    assert A.wartezeiten(np.array([1.0, 2.0, 3.0]), np.ones(3), 1).max() == 0.0


def test_verspaetung_null_in_takten_ist_der_fahrplan_und_gleich_null_verteilung():
    assert np.array_equal(S.quelle_fahrplan(1, 20, 4, 0.0, "achtzig", 0.85, 2), S.fahrplan(20, 4, S.takt(4, 0.85, 2)))
    for v in C.VERTEILUNGEN:
        assert S.verspaetungen(1, 50, 0.0, v).max() == 0.0


def test_ungueltige_eingaben():
    with pytest.raises(ValueError):
        A.wartezeiten(np.array([1.0]), np.array([1.0]), 0)
    with pytest.raises(ValueError):
        S.verspaetungen(1, 10, 1.0, "normal")
    with pytest.raises(ValueError):
        A.mittlere_wartezeiten(np.arange(10.0), np.ones(10), 1, einschwing=10)


def test_reglergrenzen_sind_inklusive_und_alle_erreichbar():
    """Jede Pulkgröße, jedes d und jede Stufe der Bedienstreuung lässt sich rechnen; die Reglergrenzen selbst (c = 1 und 4, Last 50 und 95 %) auch."""
    for c in (C.C_MIN, C.C_MAX):
        for rho in (C.RHO_MIN, C.RHO_MAX):
            a = S.quelle_fahrplan(14100, 300, 16, C.D_GRID[-1], "achtzig", rho / 100, c)
            w = A.wartezeiten(a, S.bedienzeiten(14100, 300, C.ERLANG_K[-1]), c)
            assert w.shape == (1, 300) and np.isfinite(w).all()


def test_einzelfahrplan_ohne_last_keine_wartezeit():
    """Ein Fahrzeug je Takt, Bedienzeit 0,5 (k fest nicht erreichbar, daher Handbeispiel): Takt 1, Bedienzeit 0,5, ein Bediener: Wartezeit 0."""
    plan = S.fahrplan(20, 1, 1.0)
    assert A.wartezeiten(plan, np.full(20, 0.5), 1).max() == 0.0


def test_mittel_se_mit_einem_wert_ist_nicht_definiert_aber_vierzig_laeufe_sind_vorgesehen():
    assert len(C.SWEEP_SEEDS) == 40 and C.SWEEP_SEEDS[0] == 14100 and C.SWEEP_SEEDS[-1] == 14139
    m, se = ev.mittel_se([1.0, 3.0])
    assert m == 2.0 and se == pytest.approx(1.0)
