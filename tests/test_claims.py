"""Jede Zahl der Befunde-Tabelle der README wird hier nachgerechnet (DEMO-PLAYBOOK §4 und §11a): mit denselben Auswertungsfunktionen wie die App,
als Mittel über die 40 festen Läufe (`SWEEP_SEEDS`), unter den Bedingungen, die die README nennt (c = 2, Erlang-2-Bedienzeit, Last 85 %, exponentielle Verspätung,
wenn nichts anderes dasteht). Der Test sucht außerdem die gerechnete Zahl in der Zeile der README: Text und Rechnung können nicht auseinanderlaufen.

Zahl -> Test: Poisson-Bezug (test_poisson_bezug), Einzelfahrplan (test_einzelfahrplan), Pulk von 8 (test_pulk_von_8), Pulkgröße (test_pulkgroesse),
Reihenfolge (test_reihenfolge_nach_pulkgroesse), Robustheit (test_robustheit), 80/20 (test_achtzig_zwanzig), Grenzwert (test_grenzwert), Hypothesen (test_hypothesen).
Exakte Zahlen (auf zwei Stellen gerundet); die Rundung auf Windows und Linux ist dieselbe, weil der Kern nur +, - und max auf Gleitkommazahlen rechnet.
Nicht im Test (Messung dieser README): die einmalige Nachrechnung ohne die letzten 300 Ankünfte (Zeile „Anlauf und Ende“)."""

import re
from pathlib import Path

import pytest

import vsp_constants as C
import vsp_evaluation as ev
import vsp_messung as M
from vsp_evaluation import d_text, de, deutlich_ueber, mittel_se

ROOT = Path(__file__).resolve().parent.parent
README = (ROOT / "README.md").read_text(encoding="utf-8")
STD = (85, 2, 2)   # Last in %, Bediener, Erlang-k der Bedienzeit


def zeile(stichwort: str) -> str:
    treffer = [z for z in README.splitlines() if z.startswith("| **" + stichwort)]
    assert len(treffer) == 1, stichwort
    return treffer[0]


def prozent(w0, w) -> int:
    return round(100.0 * (1.0 - w / w0))


@pytest.fixture(scope="module")
def tab():
    return ev.tabelle_kurven("exp", *STD)


@pytest.fixture(scope="module")
def poisson():
    return mittel_se(ev.poisson_je_seed(*STD))


@pytest.fixture(scope="module")
def bericht():
    return M.bericht()


def nicht_fallend(werte):
    return all(not deutlich_ueber(a, b) for a, b in zip(werte, werte[1:]))


def test_poisson_bezug(poisson):
    z = zeile("Poisson-Bezug")
    assert f"{de(poisson[0])} ± {de(poisson[1])}" in z and de(poisson[0]) == "2,00" and de(poisson[1]) == "0,07"


def test_einzelfahrplan(tab, poisson):
    w = tab[1]
    z = zeile("Einzelfahrplan")
    i = C.D_GRID.index
    for d, text in ((0.0, "0,53"), (1.0, "0,68"), (4.0, "0,93")):
        assert de(w[i(d)][0]) == text and f"{text} bei *d* = {d_text(d)}" in z
    assert nicht_fallend(w)                       # an keiner Stelle des Rasters erkennbar fallend
    assert w[i(1.0)][0] > w[0][0] and deutlich_ueber(w[i(1.0)], w[0]) and deutlich_ueber(w[i(4.0)], w[i(1.0)])   # und von d = 0 über 1 bis 4 erkennbar steigend
    assert round(100 * w[i(4.0)][0] / poisson[0]) == 47 and "47 %" in z


def test_pulk_von_8(tab):
    w = tab[8]
    z = zeile("Pulk von 8")
    i = C.D_GRID.index
    assert de(w[0][0]) == "1,81" and de(w[i(0.5)][0]) == "1,02" and de(w[i(4.0)][0]) == "1,45"
    assert prozent(w[0][0], w[i(0.5)][0]) == 44
    assert min(range(len(w)), key=lambda j: w[j][0]) == i(0.5)                      # kleinste Wartezeit des Rasters bei d = 0,5
    assert deutlich_ueber(w[0], w[i(0.5)])
    for text in ("1,81", "1,02", "44 % kürzer", "*d* = 0,5", "1,45"):
        assert text in z


def test_pulkgroesse(tab):
    z = zeile("Pulkgröße")
    i = C.D_GRID.index
    for m, d, a, b, p in ((4, 0.25, "0,97", "0,76", 21), (16, 1.0, "3,66", "1,35", 63)):
        assert de(tab[m][0][0]) == a and de(tab[m][i(d)][0]) == b and prozent(tab[m][0][0], tab[m][i(d)][0]) == p
        assert f"*m* = {m}: {a} → {b} bei *d* = {d_text(d)} ({p} % kürzer)" in z
        assert deutlich_ueber(tab[m][0], tab[m][i(d)])
    # m = 2: bestes d des Rasters (d > 0) ist 0,1 mit 0,59 gegen 0,61, innerhalb von 2 Standardfehlern: kein erkennbarer Nutzen
    d2, w2 = ev.bestes_d(tab[2])
    assert d2 == 0.1 and de(tab[2][0][0]) == "0,61" and de(w2[0]) == "0,59"
    assert not deutlich_ueber(tab[2][0], w2) and "*m* = 2: 0,61 → 0,59 bei *d* = 0,1 (3 % kürzer)" in z and prozent(tab[2][0][0], w2[0]) == 3
    # ... aber gepaart über dieselben 40 Seeds (gemeinsame Zufallszahlen) ist die Senkung vorhanden: Mittel der Differenzen mehr als 2 Standardfehler über 0
    roh = ev.kurve_eine(2, "exp", *STD)
    diff = roh[0] - roh[C.D_GRID.index(0.1)]
    assert diff.mean() > 2 * diff.std(ddof=1) / len(diff) ** 0.5 and "im gepaarten Vergleich über dieselben Seeds klein, aber vorhanden" in z
    # m = 1: kein Nutzen: kein d > 0 liegt erkennbar unter d = 0
    assert all(not deutlich_ueber(tab[1][0], w) for w in tab[1][1:])


def test_reihenfolge_nach_pulkgroesse(tab):
    for j, d in enumerate(C.D_GRID):
        assert nicht_fallend([tab[m][j] for m in C.PULKGROESSEN]), d
    assert "nicht fallend in *m*" in zeile("Reihenfolge nach Pulkgröße")


def test_robustheit():
    z = zeile("Robustheit")
    fall = {}
    for name, vert, rho in (("exp85", "exp", 85), ("gleich85", "gleich", 85), ("exp70", "exp", 70), ("exp90", "exp", 90)):
        werte = ev.zeile(ev.kurve_eine(8, vert, rho, 2, 2))
        d, w = ev.bestes_d(werte)
        fall[name] = (d, prozent(werte[0][0], w[0]))
    assert fall == {"exp85": (0.5, 44), "gleich85": (0.5, 53), "exp70": (0.5, 66), "exp90": (0.5, 33)}
    i = C.D_GRID.index
    for vert, rho in (("exp", 85), ("gleich", 85), ("exp", 70), ("exp", 90)):      # d = 0,5 hat die kleinste mittlere Wartezeit im ganzen Raster
        werte = ev.zeile(ev.kurve_eine(8, vert, rho, 2, 2))
        assert min(range(len(werte)), key=lambda j: werte[j][0]) == i(0.5)
    w90 = ev.zeile(ev.kurve_eine(8, "exp", 90, 2, 2))
    assert not deutlich_ueber(w90[i(0.25)], w90[i(0.5)])                         # bei Last 90 % nicht erkennbar besser als d = 0,25
    for text in ("Last 85 %: 44 %", "Last 85 %: 53 %", "Last 70 %: 66 %", "bei Last 90 %: 33 %", "bei allen vier hat *d* = 0,5 die kleinste mittlere Wartezeit im Raster (bei Last 90 % nicht erkennbar besser als *d* = 0,25)"):
        assert text in z


def test_achtzig_zwanzig(tab):
    z = zeile("80 % pünktlich")
    i = C.D_GRID.index
    a8 = ev.zeile(ev.kurve_eine(8, "achtzig", *STD))
    e8 = tab[8]
    gr = [prozent(a8[0][0], a8[j][0]) for j in range(len(a8))]
    assert max(gr[1:]) == 12 and gr[i(0.1)] == 12 and [gr[i(d)] for d in (0.25, 0.5, 1.0)] == [9, 6, 2]
    assert de(a8[i(0.1)][0]) == "1,60" and de(a8[0][0]) == "1,81"
    for d in (1.0, 2.0, 4.0):                     # ab d = 1 kein erkennbarer Unterschied zu d = 0 (in keiner Richtung)
        assert not deutlich_ueber(a8[0], a8[i(d)]) and not deutlich_ueber(a8[i(d)], a8[0])
    assert "bei 0,5 6 %; ab *d* = 1 (2 %) kein erkennbarer Unterschied zu *d* = 0" in z
    assert deutlich_ueber(a8[0], a8[i(0.5)])      # bis d = 0,5 dagegen erkennbar
    for d, a, e in ((0.25, "1,65", "1,08"), (0.5, "1,71", "1,02"), (1.0, "1,78", "1,13")):
        assert deutlich_ueber(a8[i(d)], e8[i(d)]) and de(a8[i(d)][0]) == a and de(e8[i(d)][0]) == e
        assert f"{a} gegen {e}" in z
    # Einzelfahrplan
    a1, e1 = ev.zeile(ev.kurve_eine(1, "achtzig", *STD)), tab[1]
    assert nicht_fallend(a1)
    for d, a, e in ((0.25, "0,61", "0,56"), (0.5, "0,66", "0,60")):
        assert deutlich_ueber(a1[i(d)], e1[i(d)]) and de(a1[i(d)][0]) == a and de(e1[i(d)][0]) == e and f"{a} gegen {e}" in z
    assert deutlich_ueber(e1[i(4.0)], a1[i(4.0)]) and de(a1[i(4.0)][0]) == "0,86" and de(e1[i(4.0)][0]) == "0,93" and "0,86 gegen 0,93" in z


def test_grenzwert(poisson):
    z = zeile("Grenzwert beim Einzelfahrplan")
    g = ev.zeile(ev.kurve_eine(1, "exp", *STD, C.D_GRENZ))
    anteile = {d: round(100 * w[0] / poisson[0]) for d, w in zip(C.D_GRENZ, g)}
    assert anteile == {0.0: 27, 1.0: 34, 4.0: 47, 8.0: 55, 16.0: 64, 32.0: 73, 64.0: 82}
    for text in ("27 % bei *d* = 0", "47 % bei 4", "55 % bei 8", "64 % bei 16", "73 % bei 32", "**82 % bei 64**"):
        assert text in z
    assert all(b[0] > a[0] for a, b in zip(g, g[1:]))             # steigt mit jedem Schritt des Rasters
    assert g[-1][0] < 0.9 * poisson[0] and g[-1][0] < poisson[0]   # erreicht Poisson (und 90 % davon) bis d = 64 nicht
    assert "erreicht Poisson bis *d* = 64 nicht" in z


def test_hypothesen(bericht):
    _, urteile = bericht
    namen = {n: ok for n, ok, _ in urteile}
    assert len(urteile) == 12 and sum(namen.values()) == 11 and [n for n, ok in namen.items() if not ok] == ["H2g"]
    z = zeile("Hypothesen")
    hyp = {n.split("(")[0] for n in namen}                                    # H2f(i) bis (iii) zählen als eine Hypothese
    assert len(hyp) == 10                                                      # zehn Hypothesen in tools/HYPOTHESEN.md, zwölf Urteile
    assert "12 Urteile zu zehn vorab festgelegten Hypothesen" in z and "H2f in drei Teilen" in z and "11 bestätigt" in z and "**eine widerlegt**" in z and "(82 %)" in z


def test_messbericht_in_tools_ist_der_aktuelle_lauf(bericht):
    text = (ROOT / "tools" / "MESSUNG.md").read_text(encoding="utf-8").replace("\r\n", "\n")
    assert text == bericht[0]


def test_readme_nennt_die_gemessenen_zahlen(tab):
    """Die Tabelle der README enthält genau die Zeilen, die die Tests oben prüfen."""
    zeilen = [z for z in README.splitlines() if z.startswith("| **")]
    schluessel = ("Poisson-Bezug", "Einzelfahrplan", "Pulk von 8", "Pulkgröße", "Reihenfolge nach Pulkgröße", "Robustheit", "80 % pünktlich", "Grenzwert beim Einzelfahrplan", "Hypothesen")
    assert [next(s for s in schluessel if z.startswith("| **" + s)) for z in zeilen if any(z.startswith("| **" + s) for s in schluessel)] == list(schluessel)


def test_standard_seeds_und_laeufe_wie_in_der_readme():
    assert (C.SWEEP_SEEDS[0], C.SWEEP_SEEDS[-1], len(C.SWEEP_SEEDS), C.N_ANKUENFTE, C.N_EINSCHWING) == (14100, 14139, 40, 6000, 300)
    for text in ("Seeds 14100 bis 14139", "40 feste Läufe", "6000 Ankünften", "die ersten 300 zählen nicht"):
        assert text in README


def test_testzahl_in_der_readme_stimmt_mit_der_suite(pytestconfig):
    m = re.search(r"\*\*Testzahl:\*\* (\d+) Tests", README)
    assert m, "Testzahl fehlt in der README"
    import subprocess
    import sys

    out = subprocess.run([sys.executable, "-m", "pytest", "--collect-only", "-q", "-p", "no:cacheprovider", str(ROOT / "tests")], capture_output=True, text=True, cwd=ROOT).stdout
    anzahl = int(re.search(r"(\d+) tests? collected", out).group(1))
    assert int(m.group(1)) == anzahl
