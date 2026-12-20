"""Draufsicht (`vsp_draufsicht.html`, gebaut mit `vsp_szene.seite`): die Seite ist selbstgenügend (keine Bibliothek, keine Adresse), die Szene lässt sich ohne Fehler im Datenblock
einbetten, das Skript wird mit Node gegen eine unabhängige Zählung aus den Rohfeldern der Szene und gegen ein nachgebautes document/window geprüft (überspringt sich ohne Node),
und die App bettet die Draufsicht mit den Reglern der Seitenleiste ein: links der pünktliche Lauf, rechts derselbe mit Verspätung (nur eine Szene, wenn d = 0)."""

import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest
import streamlit
from streamlit.testing.v1 import AppTest

import vsp_constants as C
import vsp_szene as Z

NODE = shutil.which("node")
DEMO = Path(__file__).resolve().parent.parent
VORLAGE = (DEMO / "vsp_draufsicht.html").read_text(encoding="utf-8")
PRUEFER = Path(__file__).with_name("draufsicht_pruefen.js")
NACHRICHT = "streamlit:iframe:setSize"
APP_PFAD = str(DEMO / "app.py")
TIMEOUT = 300


def _szene(**kw):
    args = dict(m=8, verteilung="exp", d=0.5, rho_pct=85, c=2, ks=2, seed=14100)
    args.update(kw)
    return Z.szene_live(**args)


def _block(seite, id_):
    return re.search(r'<script id="%s"[^>]*>(.*?)</script>' % id_, seite, flags=re.S).group(1)


def _node(tmp_path, felder, dunkel=False):
    seite = tmp_path / "seite.html"
    seite.write_text(Z.seite(felder, dunkel), encoding="utf-8")
    return subprocess.run([NODE, str(PRUEFER), str(seite)], capture_output=True, text=True, encoding="utf-8", timeout=300)


# ---------------------------------------------------------------- Seite
def test_seite_ist_selbstgenuegend_ohne_bibliothek_und_ohne_adresse():
    seite = Z.seite([("Test", _szene())], False)
    for text in (VORLAGE, seite):
        assert not re.search(r"https?:|//[a-z]|src\s*=|href\s*=|<link|<img|<iframe|<object|<embed|@import|url\(|import\(|fetch\(|XMLHttpRequest|WebSocket|sendBeacon|eval\(", text, flags=re.I)
        assert text.count("<script") == 3 and text.count("</script>") == 3 and text.count("<style>") == 1
    assert "__DATEN__" not in seite and VORLAGE.count("__DATEN__") == 1


def test_szene_ist_ohne_fehler_im_datenblock_einbettbar():
    """Ein Titel mit `</script>` oder `<!--` beendet den Block nicht: `<` steht als JSON-Escape; der Block liest sich verlustfrei zurück."""
    sz = _szene()
    boeser = '</script><script>alert(1)</script><!-- & "x"  '
    seite = Z.seite([(boeser, sz)], True)
    assert seite.count("</script>") == 3 and "<!--" not in _block(seite, "daten") and "<" not in _block(seite, "daten")
    daten = json.loads(_block(seite, "daten"))
    assert daten["dunkel"] is True and daten["felder"][0]["titel"] == boeser and daten["felder"][0]["szene"] == sz
    zwei = json.loads(_block(Z.seite([("A", sz), ("B", _szene(d=0.0))], False), "daten"))
    assert [f["titel"] for f in zwei["felder"]] == ["A", "B"] and zwei["dunkel"] is False


def test_seite_meldet_ihre_hoehe_mit_der_nachricht_die_streamlit_versteht():
    assert NACHRICHT in VORLAGE
    dateien = list((Path(streamlit.__file__).parent / "static" / "static" / "js").glob("IFrame*.js"))
    assert dateien and any(NACHRICHT in d.read_text(encoding="utf-8") for d in dateien)


def test_hell_und_dunkel_reduzierte_bewegung_und_tastatur_stehen_in_der_seite():
    assert "html.dunkel" in VORLAGE and 'classList.add("dunkel")' in VORLAGE and "prefers-reduced-motion: reduce" in VORLAGE
    for taste in ("ArrowLeft", "ArrowRight", "Home", "End", "Space", "keydown"):
        assert taste in VORLAGE, taste
    for knopf in ("b-anfang", "b-zurueck", "b-spiel", "b-vor", "tempo", "regler"):
        assert 'id="%s"' % knopf in VORLAGE, knopf
    assert 'aria-live="off"' in VORLAGE and "sr-only" in VORLAGE and "tabindex" in VORLAGE
    assert not re.search(r"(?<!Zufalls-)Seeds?\b", VORLAGE)                                     # Fachwort nur mit Bindestrich (Schreibregel)


def test_farben_sind_je_pulk_verschieden_und_die_pulks_haben_je_ein_dreieck_im_zeitstrahl():
    farben = re.search(r"var FARBEN = \[(.*?)\];", VORLAGE, flags=re.S).group(1)
    liste = re.findall(r'"(#[0-9A-Fa-f]{6})"', farben)
    assert len(liste) == len(set(liste)) >= 8
    # nicht nur Farbe: ein Dreieck je Fahrplanzeit mit der Zahl der Fahrzeuge, hohler Punkt für unterwegs, Balken für den Fortschritt der Bedienung
    assert "gesehen[f.pulk]" in VORLAGE and '"\\u00d7" + sz.kopf.m' in VORLAGE and "punkt-unterwegs" in VORLAGE and "pal.balken" in VORLAGE


def test_seite_nennt_ihre_grenzen():
    assert "Die Draufsicht rechnet nichts" in VORLAGE and "Alle Anlagenwerte sind angenommen" in VORLAGE


# ---------------------------------------------------------------- Skript mit Node
SZENEN = [
    ("standard", [dict()]),
    ("einzel", [dict(m=1, d=1.0, seed=14101)]),
    ("pulk16_viel_verspaetung", [dict(m=16, d=4.0, rho_pct=90, seed=14105)]),
    ("vier_bediener", [dict(m=4, verteilung="gleich", d=0.25, rho_pct=70, c=4, ks=16, seed=14102)]),
    ("achtzig_zwanzig", [dict(m=8, verteilung="achtzig", d=0.1, seed=14106)]),
    ("ein_bediener", [dict(m=2, d=0.5, rho_pct=50, c=1, ks=1, seed=14107)]),
]


@pytest.mark.skipif(NODE is None, reason="Node ist nicht installiert")
@pytest.mark.parametrize("name,kws", SZENEN, ids=[n for n, _ in SZENEN])
def test_skript_der_draufsicht(tmp_path, name, kws):
    lauf = _node(tmp_path, [(name, _szene(**kw)) for kw in kws], name == "einzel")
    assert lauf.returncode == 0, lauf.stdout + lauf.stderr
    assert "Fehler: 0" in lauf.stdout


@pytest.mark.skipif(NODE is None, reason="Node ist nicht installiert")
def test_skript_mit_zwei_feldern_und_dunklem_design(tmp_path):
    lauf = _node(tmp_path, [("A", _szene(d=0.0)), ("B", _szene())], True)
    assert lauf.returncode == 0, lauf.stdout + lauf.stderr
    assert "Fehler: 0" in lauf.stdout


@pytest.mark.skipif(NODE is None, reason="Node ist nicht installiert")
def test_der_pruefer_des_skripts_findet_eine_verfaelschte_szene(tmp_path):
    """Negativkontrolle: stimmt ein Bedienbeginn nicht mehr mit dem Zähler der Szene überein, schlägt die JS-Prüfung an (sie prüft also wirklich)."""
    sz = _szene()
    sz["summe"]["begonnen"] += 1
    lauf = _node(tmp_path, [("kaputt", sz)])
    assert lauf.returncode != 0 and "Zähler am Ende" in lauf.stdout


@pytest.mark.skipif(NODE is None, reason="Node ist nicht installiert")
def test_der_pruefer_findet_ein_fahrzeug_in_zwei_zustaenden(tmp_path):
    """Negativkontrolle 2: ein Fahrzeug, das schon bedient wird, bevor es angekommen ist, bricht die Zählung (Stand gegen Rohfelder)."""
    sz = _szene()
    f = next(x for x in sz["fahrzeuge"] if x["be"] is not None and x["be"] > x["an"])
    f["be"] = f["an"] - 0.5
    lauf = _node(tmp_path, [("kaputt", sz)])
    assert lauf.returncode != 0


# ---------------------------------------------------------------- Einbindung in die App
def _iframe_daten(at):
    rahmen = [e for e in at.main if e.type == "iframe"]
    assert len(rahmen) == 1
    return json.loads(_block(rahmen[0].proto.srcdoc, "daten"))


def test_app_bettet_die_draufsicht_mit_dem_lauf_der_seitenleiste_ein():
    at = AppTest.from_file(APP_PFAD, default_timeout=TIMEOUT)
    at.run(timeout=TIMEOUT)
    assert not at.exception, [str(e) for e in at.exception]
    daten = _iframe_daten(at)
    assert daten["dunkel"] is False and len(daten["felder"]) == 2
    vorher, nachher = (f["szene"] for f in daten["felder"])
    s = dict(m=C.DEFAULT_M, verteilung=C.DEFAULT_VERTEILUNG, rho_pct=C.DEFAULT_RHO_PCT, c=C.DEFAULT_C, ks=C.DEFAULT_KS, seed=C.DEFAULT_SEED)
    assert vorher == Z.szene_live(d=0.0, **s) and nachher == Z.szene_live(d=C.DEFAULT_D, **s)
    assert (vorher["von"], vorher["bis"]) == (nachher["von"], nachher["bis"])
    assert vorher["kopf"]["d"] == 0.0 and nachher["kopf"]["d"] == C.DEFAULT_D and vorher["kopf"]["seed"] == nachher["kopf"]["seed"] == C.DEFAULT_SEED
    texte = " ".join(c.value for c in at.caption)
    assert "Die Draufsicht rechnet nichts, sie spielt das Protokoll des Laufs ab; Zähler gelten nur für diesen Ausschnitt" in texte
    assert any("Draufsicht" in m.value for m in at.markdown)


def test_app_zeigt_ohne_verspaetung_nur_ein_feld_und_folgt_den_reglern():
    at = AppTest.from_file(APP_PFAD, default_timeout=TIMEOUT)
    at.run(timeout=TIMEOUT)
    at.select_slider(key="d_select").set_value(0.0)
    at.run(timeout=TIMEOUT)
    assert not at.exception, [str(e) for e in at.exception]
    assert len(_iframe_daten(at)["felder"]) == 1
    at.select_slider(key="d_select").set_value(1.0)
    at.select_slider(key="m_select").set_value(4)
    at.slider(key="c_slider").set_value(3)
    at.run(timeout=TIMEOUT)
    assert not at.exception, [str(e) for e in at.exception]
    daten = _iframe_daten(at)
    assert len(daten["felder"]) == 2
    kopf = daten["felder"][1]["szene"]["kopf"]
    assert (kopf["m"], kopf["c"], kopf["d"]) == (4, 3, 1.0)
