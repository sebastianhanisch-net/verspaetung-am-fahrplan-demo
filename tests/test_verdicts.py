"""Verdikte an von Hand gesetzten Werten (DEMO-PLAYBOOK §12): jede Schwelle und jede Zahl im Text steht hier. Ein Verdikt ist eine reine Funktion (Art, Text)."""

import vsp_evaluation as ev


def test_wirkung_hilft_nennt_beide_wartezeiten_und_prozent():
    kind, text = ev.verdict_wirkung(8, 0.5, "exponentiell", (1.81, 0.01), (1.02, 0.01), 2.0)
    assert kind == "success"
    assert "hilft" in text and "0,5 Takt" in text and "**1,02** statt 1,81" in text and "44 % kürzer" in text and "Poisson: 2,00" in text
    assert "mit 8 Fahrzeugen je Fahrplanzeit" in text


def test_wirkung_schadet_beim_einzelfahrplan():
    kind, text = ev.verdict_wirkung(1, 1.0, "exponentiell", (0.53, 0.01), (0.68, 0.01), 2.0)
    assert kind == "warning"
    assert "dem Einzelfahrplan" in text and "schadet" in text and "**0,68** statt 0,53" in text and "28 % länger" in text


def test_wirkung_schwelle_ist_zwei_kombinierte_standardfehler():
    se = 0.01
    grenze = 2 * (2 * se * se) ** 0.5            # 2 · √(SE² + SE²) = 0,028284…
    assert ev.verdict_wirkung(2, 0.1, "exponentiell", (1.0, se), (1.0 - grenze - 1e-9, se), 2.0)[0] == "success"
    assert ev.verdict_wirkung(2, 0.1, "exponentiell", (1.0, se), (1.0 - grenze + 1e-9, se), 2.0)[0] == "info"
    assert ev.verdict_wirkung(2, 0.1, "exponentiell", (1.0, se), (1.0 + grenze - 1e-9, se), 2.0)[0] == "info"
    assert ev.verdict_wirkung(2, 0.1, "exponentiell", (1.0, se), (1.0 + grenze + 1e-9, se), 2.0)[0] == "warning"


def test_wirkung_ohne_unterschied_und_ohne_verspaetung():
    kind, text = ev.verdict_wirkung(2, 0.1, "exponentiell", (0.61, 0.01), (0.59, 0.01), 2.0)
    assert kind == "info" and "kein Unterschied" in text and "0,59 gegen 0,61" in text
    kind, text = ev.verdict_wirkung(8, 0.0, "exponentiell", (1.81, 0.01), (1.81, 0.01), 2.0)
    assert kind == "info" and "pünktlich" in text and "**1,81**" in text and "(Poisson) wären es 2,00" in text


def test_wirkung_ohne_basis_kein_prozentsatz_durch_null():
    assert ev.prozent_unter(0.5, 0.0) == 0.0 and ev.prozent_unter(1.0, 4.0) == 75.0 and ev.prozent_unter(5.0, 4.0) == -25.0
    kind, text = ev.verdict_wirkung(1, 1.0, "exponentiell", (0.0, 0.0), (0.0, 0.0), 2.0)
    assert kind == "info"


def test_vergleich_der_verteilungen():
    se = 0.01
    kind, text = ev.verdict_vergleich_verteilungen(8, 0.5, {"exp": (1.02, se), "gleich": (0.86, se), "achtzig": (1.71, se)})
    assert kind == "info" and "exponentiell 1,02" in text and "gleichverteilt 0,86" in text and "80 % pünktlich 1,71" in text
    assert text.startswith("Bei 8 Fahrzeugen je Fahrplanzeit und mittlerer Verspätung 0,5 Takt")
    assert "**länger**" in text and "0,69 Bedienzeiten mehr" in text
    kind, text = ev.verdict_vergleich_verteilungen(1, 4.0, {"exp": (0.93, se), "gleich": (0.9, se), "achtzig": (0.86, se)})
    assert text.startswith("Beim Einzelfahrplan und mittlerer Verspätung 4 Takt")
    assert "**kürzer**" in text and "0,07 Bedienzeiten weniger" in text
    assert "kein Unterschied" in ev.verdict_vergleich_verteilungen(1, 2.0, {"exp": (0.79, se), "gleich": (0.79, se), "achtzig": (0.79, se)})[1]
    assert "keinen Unterschied" in ev.verdict_vergleich_verteilungen(8, 0.0, {"exp": (1.8, se), "gleich": (1.8, se), "achtzig": (1.8, se)})[1]


def test_last_karte_zaehlt_die_lasten_mit_erkennbarer_besserung():
    se = 0.01
    z70 = [(1.47, se), (1.02, se), (0.62, se), (0.50, se), (0.53, se), (0.58, se), (0.63, se)]
    z90 = [(2.22, se), (1.86, se), (1.53, se), (1.49, se), (1.64, se), (1.86, se), (2.13, se)]
    kind, text = ev.verdict_last(8, {70: z70, 90: z90})
    assert kind == "success"
    assert "ρ = 70 %: 1,47 ohne Verspätung, 0,50 bei 0,5 Takt (66 % kürzer)" in text and "ρ = 90 %: 2,22 ohne Verspätung, 1,49 bei 0,5 Takt (33 % kürzer)" in text
    assert "Bei allen 2 Lasten" in text
    flach = [(1.0, se)] * 7
    kind, text = ev.verdict_last(1, {70: z70, 85: flach})
    assert kind == "info" and "Bei 1 von 2 Lasten" in text


def test_grenzwert_nennt_prozent_von_poisson_je_d():
    kind, text = ev.verdict_grenzwert([(0.54, 0.01), (1.0, 0.01), (1.64, 0.03)], (2.0, 0.07), (0.0, 4.0, 64.0))
    assert kind == "info" and "d = 0: 27 %" in text and "d = 4: 50 %" in text and "d = 64: 82 %" in text and "2,00 Bedienzeiten" in text


def test_zahlenformate():
    assert ev.de(1.8149) == "1,81" and ev.de_vz(0.75) == "+0,75" and ev.de_vz(-0.5) == "-0,50"
    assert [ev.d_text(d) for d in (0.0, 0.1, 0.25, 1.0, 64.0)] == ["0", "0,1", "0,25", "1", "64"]


def test_bestes_d_waehlt_das_kleinste_nicht_null_und_bei_gleichstand_das_kleinere_d():
    werte = [(1.0, 0), (0.9, 0), (0.7, 0), (0.7, 0), (0.8, 0), (0.9, 0), (1.0, 0)]
    assert ev.bestes_d(werte) == (0.25, (0.7, 0))
    assert ev.bestes_d([(0.1, 0), (0.9, 0), (0.8, 0), (0.95, 0), (0.9, 0), (0.9, 0), (0.9, 0)])[0] == 0.25   # d = 0 zählt nicht
