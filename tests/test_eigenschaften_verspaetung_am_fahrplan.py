"""Eigenschaftstests (ORACLE-PLAYBOOK §5.2, Simulationen und Zufallsverfahren, Warteschlangen): Aussagen, die für den Kern gelten müssen, ohne dass das richtige Ergebnis bekannt ist.

Jede Eigenschaft gilt allgemein (nicht nur für das heutige Verhalten des Codes); die Voraussetzung steht im Test. Je 20 bis 40 Instanzen mit festem Seed."""

import numpy as np
import pytest

import vsp_algorithm as A
import vsp_constants as C
import vsp_scenario as S

SEEDS = range(14600, 14630)


def _lauf(seed, m=4, d=0.5, v="exp", rho=0.85, c=2, n=300):
    return S.quelle_fahrplan(seed, n, m, d, v, rho, c)


def test_verspaetung_zieht_kein_fahrzeug_vor_den_fahrplan():
    """Jede Verspätung ist >= 0: Die k-kleinste tatsächliche Ankunft liegt nie vor der k-kleinsten Fahrplanzeit (für jede Verteilung, jedes d)."""
    for seed in SEEDS:
        for v in C.VERTEILUNGEN:
            for d in (0.1, 1.0, 4.0):
                a = _lauf(seed, 4, d, v)
                assert np.all(a >= S.fahrplan(300, 4, S.takt(4, 0.85, 2)))


def test_tagesmenge_bleibt_gleich_und_ankuenfte_sind_sortiert():
    for seed in SEEDS:
        for m in C.PULKGROESSEN:
            for d in (0.0, 0.5, 4.0):
                a = _lauf(seed, m, d)
                assert len(a) == 300 and np.all(np.diff(a) >= 0)


def test_gleicher_seed_gleiche_ausgabe_anderer_seed_andere():
    a, b = _lauf(14600), _lauf(14600)
    assert np.array_equal(a, b)
    assert not np.array_equal(a, _lauf(14601))
    assert np.array_equal(S.bedienzeiten(14600, 50, 2), S.bedienzeiten(14600, 50, 2))
    assert not np.array_equal(S.bedienzeiten(14600, 50, 2), S.bedienzeiten(14601, 50, 2))


def test_zeitskalierung_skaliert_die_wartezeiten_genau():
    """Alle Zeiten (Ankünfte und Bedienzeiten) mit 2 multipliziert: die Wartezeiten verdoppeln sich bitgleich (Faktor 2 ist exakt in Gleitkommazahlen)."""
    for seed in SEEDS:
        a = _lauf(seed, 4, 0.5)
        bed = S.bedienzeiten(seed, 300, 2)
        for c in (1, 2, 3):
            assert np.array_equal(A.wartezeiten(2 * a, 2 * bed, c), 2 * A.wartezeiten(a, bed, c))


def test_zeitverschiebung_aendert_keine_wartezeit():
    """Alle Ankünfte um 64 später: Der Knoten beginnt leer, die Wartezeiten bleiben gleich. Zeiten und Bedienzeiten sind Vielfache von 1/8, damit alle Summen exakt sind."""
    a = np.repeat(np.arange(1.0, 30.0), 2)
    bed = ((np.arange(len(a)) % 7) + 1) / 8.0
    for c in (1, 2):
        assert np.array_equal(A.wartezeiten(a + 64.0, bed, c), A.wartezeiten(a, bed, c))


def test_wartezeiten_sind_nie_negativ_und_ohne_last_null():
    for seed in SEEDS:
        a = _lauf(seed, 8, 1.0, "exp", 0.95, 1)
        w = A.wartezeiten(a, S.bedienzeiten(seed, 300, 2), 1)
        assert w.min() >= 0.0
    # Bedienzeit 0: niemand wartet, egal wie dicht die Ankünfte liegen
    assert A.wartezeiten(np.zeros(20), np.zeros(20), 1).max() == 0.0


def test_so_viele_bediener_wie_fahrzeuge_niemand_wartet():
    a = np.repeat([1.0, 2.0], 5)
    assert A.wartezeiten(a, np.full(10, 3.0), 10).max() == 0.0


def test_laeufe_sind_unabhaengig_von_ihrer_reihenfolge_im_stapel():
    """Eine Zeile je Lauf: Vertauschen der Zeilen vertauscht nur die Ergebniszeilen."""
    a = np.stack([_lauf(s, 8, 0.5) for s in range(14600, 14606)])
    bed = np.stack([S.bedienzeiten(s, 300, 2) for s in range(14600, 14606)])
    w = A.wartezeiten(a, bed, 2)
    perm = np.array([3, 0, 5, 1, 4, 2])
    assert np.array_equal(A.wartezeiten(a[perm], bed[perm], 2), w[perm])


def test_verspaetung_skaliert_mit_dem_mittel_bei_gleichem_zufall():
    """Dieselben Gleichverteilten, nur mit dem Mittel skaliert: exponentiell und gleichverteilt verdoppeln sich bei doppeltem Mittel."""
    for v in ("exp", "gleich"):
        assert np.allclose(S.verspaetungen(14600, 500, 2.0, v), 2 * S.verspaetungen(14600, 500, 1.0, v), rtol=1e-12)


def test_ein_pulk_ohne_verspaetung_wartet_mindestens_so_lang_wie_derselbe_pulk_halber_groesse_im_mittel():
    """Gleiche Tagesmenge, gleiche Last: Der Pulk von 2m Fahrzeugen kommt auf einmal, der von m in doppelt so dichter Folge; im Mittel über 30 Läufe wartet der größere Pulk nicht weniger
    (Fahrplan ohne Verspätung, c = 2, Erlang-2; Mittel über Läufe, nicht je Lauf)."""
    seeds = range(14600, 14630)
    n, c = 2000, 2
    bed = np.stack([S.bedienzeiten(s, n, 2) for s in seeds])
    mittel = {}
    for m in (1, 2, 4, 8):
        a = np.stack([S.quelle_fahrplan(s, n, m, 0.0, "exp", 0.85, c) for s in seeds])
        mittel[m] = A.mittlere_wartezeiten(a, bed, c, 100).mean()
    assert mittel[1] <= mittel[2] <= mittel[4] <= mittel[8]
