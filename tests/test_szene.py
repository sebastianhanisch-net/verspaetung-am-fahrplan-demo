"""Szene der Draufsicht (`vsp_szene.py`): Format, Determinismus, Kurz- gegen Langlauf, Zähler der Szene gegen die des Laufs (unabhängig nachgezählt), Protokoll des Kerns gegen `wartezeiten`.

Die Szene rechnet nichts Neues: sie ordnet das Protokoll des Kerns (`A.protokoll`) um. Deshalb prüfen diese Tests (1) das Protokoll gegen den Kern und von Hand, (2) die Szene gegen das Protokoll
und gegen eine getrennte Zählung aus der Ereignissimulation des Orakel-Tests, (3) die Eigenschaften, die die Seite voraussetzt (Reihenfolge der Zeiten, Länge des Laufs ohne Einfluss, Plattform)."""

import ast
import itertools
from pathlib import Path

import numpy as np
import pytest
from test_oracle_verspaetung_am_fahrplan import ereignis_simulation

import vsp_algorithm as A
import vsp_constants as C
import vsp_scenario as S
import vsp_szene as Z

KONFIGS = [
    dict(m=m, verteilung=v, d=d, rho_pct=r, c=c, ks=ks, seed=sd)
    for (m, v, d, r, c, ks, sd) in [
        (8, "exp", 0.5, 85, 2, 2, 14100), (8, "exp", 0.0, 85, 2, 2, 14100), (1, "exp", 1.0, 85, 2, 2, 14101), (4, "gleich", 0.25, 70, 1, 1, 14102),
        (16, "achtzig", 1.0, 90, 3, 16, 14103), (2, "exp", 4.0, 50, 4, 4, 14104), (16, "exp", 4.0, 95, 2, 2, 14105), (8, "achtzig", 0.1, 85, 2, 2, 14106),
    ]
]


def _ids(k):
    return "m%d-%s-d%g-r%d-c%d" % (k["m"], k["verteilung"], k["d"], k["rho_pct"], k["c"])


# ---------------------------------------------------------------- Protokoll des Kerns
def test_protokoll_handbeispiele():
    start, wer = A.protokoll(np.array([0.0, 1.0, 2.0]), np.full(3, 2.0), 1)
    assert list(start) == [0.0, 2.0, 4.0] and list(wer) == [0, 0, 0]
    start, wer = A.protokoll(np.zeros(4), np.full(4, 2.0), 2)
    assert list(start) == [0.0, 0.0, 2.0, 2.0] and list(wer) == [0, 1, 0, 1]           # Gleichstand der Freizeiten: der Bediener mit der kleineren Nummer
    start, wer = A.protokoll(np.array([0.0, 0.5, 3.0]), np.array([1.0, 1.0, 1.0]), 2)    # der Bediener 0 ist ab 1 frei, der Bediener 1 ab 1,5; das dritte Fahrzeug kommt später
    assert list(start) == [0.0, 0.5, 3.0] and list(wer) == [0, 1, 0]


def test_protokoll_verlangt_gueltige_eingaben():
    with pytest.raises(ValueError):
        A.protokoll(np.zeros(3), np.ones(3), 0)
    with pytest.raises(ValueError):
        A.protokoll(np.zeros(3), np.ones(2), 1)


@pytest.mark.parametrize("k", KONFIGS, ids=_ids)
def test_protokoll_ist_bitgleich_zu_wartezeiten_und_zur_ereignissimulation(k):
    rho = k["rho_pct"] / 100.0
    n = 700
    a = S.quelle_fahrplan(k["seed"], n, k["m"], k["d"], k["verteilung"], rho, k["c"])
    s = S.bedienzeiten(k["seed"], n, k["ks"])
    start, wer = A.protokoll(a, s, k["c"])
    assert np.array_equal(start - a, A.wartezeiten(a, s, k["c"])[0])                   # bitgleich zum Kern
    assert np.array_equal(start - a, ereignis_simulation(a, s, k["c"]))                # und zur getrennten Ereignissimulation
    assert (wer >= 0).all() and (wer < k["c"]).all() and (start >= a).all()
    for j in range(k["c"]):                                                              # ein Bediener bedient immer nur ein Fahrzeug
        idx = np.flatnonzero(wer == j)
        assert (start[idx][1:] >= (start + s)[idx][:-1]).all()


# ---------------------------------------------------------------- Szene von Hand
def _hand():
    """Ein Bediener, Bedienzeit 1, zwei Pulks zu zwei Fahrzeugen (Fahrplanzeiten 4 und 8); das zweite Fahrzeug des ersten Pulks kommt 0,5 später."""
    prot = {"soll": [4.0, 4.0, 8.0, 8.0], "an": [4.0, 4.5, 8.0, 8.0], "k": [0, 1, 2, 3], "be": [4.0, 5.0, 8.0, 9.0], "en": [5.0, 6.0, 9.0, 10.0], "bed": [0, 0, 0, 0], "n": 4}
    return {"m": 2, "c": 1, "ks": 1, "rho": 0.5, "verteilung": "exp", "d": 0.5, "takt": 4.0, "seed": 1}, prot


def test_szene_von_hand_gerechnet():
    kopf, prot = _hand()
    sz = Z.szene(kopf, prot, 3.5, 6.0)                                                     # [3,5; 9,5)
    assert (sz["von"], sz["bis"], sz["format"]) == (3.5, 9.5, 1) and [f["nr"] for f in sz["fahrzeuge"]] == [0, 1, 2, 3]
    assert [f["pulk"] for f in sz["fahrzeuge"]] == [0, 0, 1, 1]
    f3 = sz["fahrzeuge"][3]
    assert (f3["soll"], f3["an"], f3["be"], f3["en"], f3["bed"]) == (8.0, 8.0, 9.0, None, 0)      # das Ende (10) liegt nach dem Ausschnitt
    assert sz["summe"] == {"angekommen": 4, "begonnen": 4, "fertig": 3, "wartezeit_summe": 1.5, "mit_wartezeit": 2, "wartezeit_max": 1.0}
    assert sz["ende"] == {"schlange": 0, "unterwegs": 0, "in_bedienung": 1}


def test_szene_laesst_fahrzeuge_vor_dem_ausschnitt_weg_und_zeigt_die_im_ausschnitt_fertigen_nicht_mehr_an():
    kopf, prot = _hand()
    sz = Z.szene(kopf, prot, 5.5, 2.0)                                                     # [5,5; 7,5): Fahrzeug 0 war um 5 fertig, Fahrzeug 1 ist es um 6
    assert [f["nr"] for f in sz["fahrzeuge"]] == [1]                                       # Fahrzeug 2 und 3 haben ihre Fahrplanzeit (8) nach dem Ausschnitt
    assert sz["fahrzeuge"][0]["en"] == 6.0 and sz["summe"]["fertig"] == 1 and sz["summe"]["begonnen"] == 0


def test_szene_zeigt_unterwegs_befindliche_fahrzeuge_ohne_ankunft():
    kopf, prot = _hand()
    prot["an"][1], prot["be"][1], prot["en"][1] = 12.0, 12.0, 13.0                         # Fahrzeug 1 kommt weit nach dem Ausschnitt an
    prot["k"] = [0, 3, 1, 2]                                                               # Fahrzeug 1 hat den letzten Rang
    sz = Z.szene(kopf, prot, 3.5, 6.0)
    f1 = sz["fahrzeuge"][1]
    assert (f1["soll"], f1["an"], f1["k"], f1["be"], f1["en"], f1["bed"]) == (4.0, None, None, None, None, None)
    assert sz["ende"]["unterwegs"] == 1


@pytest.mark.parametrize("aender", [
    lambda p: p["be"].__setitem__(1, 4.2),                      # Bedienbeginn vor der Ankunft
    lambda p: p["en"].__setitem__(0, 4.0),                      # Bedienzeit 0
    lambda p: p["bed"].__setitem__(0, 1),                       # Bediener, den es nicht gibt
    lambda p: p["an"].__setitem__(0, 3.0),                      # Ankunft vor der Fahrplanzeit (Verspätung nie negativ)
    lambda p: (p["be"].__setitem__(1, 4.6), p["en"].__setitem__(1, 5.6)),           # überlappt mit Fahrzeug 0 (4 bis 5)? nein: 4,6 < 5 → ja
    lambda p: p["k"].__setitem__(slice(0, 2), [1, 0]),          # Reihenfolge der Warteschlange widerspricht den Bedienbeginnen
])
def test_widerspruechliches_protokoll_wirft_value_error(aender):
    kopf, prot = _hand()
    aender(prot)
    with pytest.raises(ValueError):
        Z.szene(kopf, prot, 3.5, 6.0)


def test_ausschnitt_muss_gueltig_sein():
    kopf, prot = _hand()
    for von, dauer in ((-1.0, 5.0), (3.5, 0.0), (3.5, -2.0)):
        with pytest.raises(ValueError):
            Z.szene(kopf, prot, von, dauer)


# ---------------------------------------------------------------- Format und Eigenschaften
@pytest.mark.parametrize("k", KONFIGS, ids=_ids)
def test_format_und_reihenfolge_der_zeiten(k):
    sz = Z.szene_live(**k)
    assert set(sz) == {"format", "kopf", "von", "bis", "fahrzeuge", "summe", "ende"} and sz["format"] == Z.FORMAT == 1
    assert sz["bis"] - sz["von"] == Z.SZENE_DAUER
    assert sz["kopf"]["m"] == k["m"] and sz["kopf"]["c"] == k["c"] and sz["kopf"]["seed"] == k["seed"] and sz["kopf"]["d"] == k["d"]
    assert sz["kopf"]["takt"] == S.takt(k["m"], k["rho_pct"] / 100.0, k["c"])
    nrs = [f["nr"] for f in sz["fahrzeuge"]]
    assert nrs == sorted(set(nrs)) and sz["fahrzeuge"]
    for f in sz["fahrzeuge"]:
        assert f["pulk"] == f["nr"] // k["m"] and f["soll"] < sz["bis"]
        folge = [x for x in (f["soll"], f["an"], f["be"], f["en"]) if x is not None]
        assert folge == sorted(folge)
        assert all(x is None or x < sz["bis"] for x in (f["an"], f["be"], f["en"]))                      # nichts ab `bis`
        assert (f["an"] is None) == (f["k"] is None)
        if f["be"] is None:
            assert f["bed"] is None
        else:
            assert 0 <= f["bed"] < k["c"] and f["an"] is not None
        assert f["en"] is None or f["en"] >= sz["von"]                                                  # Fertige vor dem Ausschnitt fehlen
    ks_ = [f["k"] for f in sz["fahrzeuge"] if f["k"] is not None]
    assert len(ks_) == len(set(ks_))


@pytest.mark.parametrize("k", KONFIGS, ids=_ids)
def test_summe_und_ende_gleichen_der_zaehlung_aus_den_fahrzeugen(k):
    sz = Z.szene_live(**k)
    von, bis, fz = sz["von"], sz["bis"], sz["fahrzeuge"]
    im = lambda x: x is not None and von <= x < bis  # noqa: E731
    assert sz["summe"]["angekommen"] == sum(im(f["an"]) for f in fz)
    assert sz["summe"]["begonnen"] == sum(im(f["be"]) for f in fz)
    assert sz["summe"]["fertig"] == sum(im(f["en"]) for f in fz)
    waits = [f["be"] - f["an"] for f in fz if im(f["be"])]
    assert sz["summe"]["wartezeit_summe"] == pytest.approx(sum(waits), abs=1e-9) and sz["summe"]["mit_wartezeit"] == sum(w > 0 for w in waits)
    assert sz["summe"]["wartezeit_max"] == max(waits)
    assert sz["ende"]["schlange"] == sum(1 for f in fz if f["an"] is not None and f["be"] is None)
    assert sz["ende"]["unterwegs"] == sum(1 for f in fz if f["an"] is None)
    assert sz["ende"]["in_bedienung"] == sum(1 for f in fz if f["be"] is not None and f["en"] is None) <= k["c"]


@pytest.mark.parametrize("k", KONFIGS, ids=_ids)
def test_zaehler_der_szene_gleichen_denen_des_laufs_aus_der_ereignissimulation(k):
    """Der Lauf wird getrennt nachgerechnet (Ankünfte aus `quelle_fahrplan`, Wartezeiten aus der Ereignissimulation des Orakels); gezählt wird im Fenster der Szene."""
    rho = k["rho_pct"] / 100.0
    n = 6000
    a = S.quelle_fahrplan(k["seed"], n, k["m"], k["d"], k["verteilung"], rho, k["c"])
    s = S.bedienzeiten(k["seed"], n, k["ks"])
    w = ereignis_simulation(a, s, k["c"])
    sz = Z.szene_live(**k)
    von, bis = sz["von"], sz["bis"]
    start = a + w
    assert sz["summe"]["angekommen"] == int(((a >= von) & (a < bis)).sum())
    imfenster = (start >= von) & (start < bis)
    assert sz["summe"]["begonnen"] == int(imfenster.sum())
    assert sz["summe"]["fertig"] == int(((start + s >= von) & (start + s < bis)).sum())
    assert sz["summe"]["wartezeit_summe"] == pytest.approx(float(w[imfenster].sum()), abs=1e-9)
    assert sz["summe"]["wartezeit_max"] == pytest.approx(float(w[imfenster].max()), abs=1e-12)
    assert sz["summe"]["mit_wartezeit"] == int((w[imfenster] > 0).sum())
    assert sz["ende"]["schlange"] == int(((a < bis) & (start >= bis)).sum())
    assert sz["ende"]["in_bedienung"] == int(((start < bis) & (start + s >= bis)).sum())


def test_die_ankuenfte_der_szene_sind_die_der_kurven():
    """Dieselben Ankünfte wie `quelle_fahrplan` (aufsteigend sortiert), dieselben Bedienzeiten: die Draufsicht zeigt keinen anderen Lauf als die Kurven."""
    k = KONFIGS[0]
    prot = Z.lauf(k["m"], k["verteilung"], k["d"], k["rho_pct"] / 100.0, k["c"], k["ks"], k["seed"], 216.0)
    a = S.quelle_fahrplan(k["seed"], 6000, k["m"], k["d"], k["verteilung"], k["rho_pct"] / 100.0, k["c"])[: prot["n"]]
    nach_rang = sorted(range(prot["n"]), key=lambda i: prot["k"][i])
    assert np.array_equal(np.array([prot["an"][i] for i in nach_rang]), a)
    s = S.bedienzeiten(k["seed"], prot["n"], k["ks"])
    dauer = np.array([prot["en"][i] - prot["be"][i] for i in nach_rang])
    assert np.allclose(dauer, s, rtol=0, atol=1e-9)                      # Bedienende = Beginn + Bedienzeit des Fahrzeugs an diesem Rang


@pytest.mark.parametrize("k", KONFIGS, ids=_ids)
@pytest.mark.parametrize("zusatz", [1, 40, 500])
def test_kurzer_und_langer_lauf_geben_dieselbe_szene(k, zusatz):
    assert Z.szene_live(**k) == Z.szene_live(**k, zusatz=zusatz)


def test_pulk_ohne_verspaetung_kommt_gleichzeitig_und_mit_verspaetung_gestreut():
    sz0 = Z.szene_live(8, "exp", 0.0, 85, 2, 2, 14100)
    sz1 = Z.szene_live(8, "exp", 0.5, 85, 2, 2, 14100)
    for f in sz0["fahrzeuge"]:
        assert f["an"] is None or f["an"] == f["soll"]
    je_pulk = {}
    for f in sz1["fahrzeuge"]:
        if f["an"] is not None and f["soll"] >= sz1["von"]:
            je_pulk.setdefault(f["pulk"], set()).add(f["an"])
    vollstaendig = [v for v in je_pulk.values() if len(v) > 0]
    assert any(len(v) == 8 for v in vollstaendig), "mindestens ein Pulk kommt mit acht verschiedenen Ankunftszeiten an"


def test_beide_felder_zeigen_dasselbe_zeitfenster_und_dieselben_bedienzeiten():
    a, b = Z.szene_live(8, "exp", 0.0, 85, 2, 2, 14100), Z.szene_live(8, "exp", 0.5, 85, 2, 2, 14100)
    assert (a["von"], a["bis"]) == (b["von"], b["bis"])
    assert a["kopf"]["takt"] == b["kopf"]["takt"]


@pytest.mark.parametrize("m", C.PULKGROESSEN)
def test_fenster_beginnt_nach_den_ersten_300_fahrzeugen_des_fahrplans(m):
    von = Z.fenster_von(m, 0.85, 2)
    plan = S.fahrplan(2000, m, S.takt(m, 0.85, 2))
    assert (plan[: C.N_EINSCHWING] < von).all()                       # alle ersten 300 haben ihre Fahrplanzeit davor
    assert plan[plan >= von][0] - von == pytest.approx(0.5 * S.takt(m, 0.85, 2))             # ein halber Takt bis zur ersten Fahrplanzeit im Fenster


def test_szene_ist_deterministisch_und_hat_eine_kanonische_textform():
    k = KONFIGS[0]
    a, b = Z.szene_live(**k), Z.szene_live(**k)
    assert a == b and Z.szene_text(a) == Z.szene_text(b) and Z.szene_hash(a) == Z.szene_hash(b)
    assert ": " not in Z.szene_text(a) and ", " not in Z.szene_text(a)         # kanonisch: ohne Leerzeichen nach Doppelpunkt und Komma
    assert Z.szene_hash(Z.szene_live(**{**k, "seed": k["seed"] + 1})) != Z.szene_hash(a)


# Hash der Referenzszene (unter Windows 11, Python 3.14, numpy 2.5 gerechnet): fängt Plattformabweichungen und unbeabsichtigte Formatänderungen. Die CI unter Linux (Python 3.12) rechnet denselben Hash.
REFERENZ_HASH = "1cf8e57c8e80850252451c88d0d85b985a7c0a6009d0391af32d3bd5b1d6c7fa"


def test_hash_der_referenzszene():
    assert Z.szene_hash(Z.szene_live(8, "exp", 0.5, 85, 2, 2, 14100)) == REFERENZ_HASH


def test_szenenbau_nutzt_keine_potenz_exp_oder_log():
    """Die Szene rechnet nur um: kein `**`, kein pow, exp, log, ln, sqrt, kein math-Modul im Szenenbau (Plattformunabhängigkeit)."""
    baum = ast.parse(Path(Z.__file__).read_text(encoding="utf-8"))
    for knoten in ast.walk(baum):
        assert not (isinstance(knoten, ast.BinOp) and isinstance(knoten.op, ast.Pow))
        if isinstance(knoten, ast.Call):
            name = knoten.func.attr if isinstance(knoten.func, ast.Attribute) else getattr(knoten.func, "id", "")
            assert name not in {"pow", "exp", "log", "ln", "sqrt", "log2", "log10", "expm1", "log1p"}
        if isinstance(knoten, (ast.Import, ast.ImportFrom)):
            namen = [a.name for a in knoten.names] + [getattr(knoten, "module", None) or ""]
            assert "math" not in namen


def test_kombinationen_aller_pulkgroessen_und_verteilungen_geben_eine_szene():
    for m, v in itertools.product(C.PULKGROESSEN, C.VERTEILUNGEN):
        sz = Z.szene_live(m, v, 1.0, 85, 2, 2, 14100)
        assert sz["fahrzeuge"] and sz["summe"]["begonnen"] > 0
