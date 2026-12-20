"""Die Zufallsquelle ist eine unveränderte Kopie von `kai-gesamt-demo/tk_zufall.py`: Prüfsumme der Datei (SHA-256 des Textes mit Zeilenenden \\n).
Dazu eine Handrechnung der ersten SplitMix64-Ausgabe, damit die Kopie auch als Rechnung stimmt (nicht nur als Datei)."""

import hashlib
import json
from pathlib import Path

import numpy as np

import vsp_zufall as z

ROOT = Path(__file__).resolve().parent.parent
SUMMEN = json.loads((ROOT / "tests" / "kern_pruefsummen.json").read_text(encoding="utf-8"))


def test_kopierte_datei_ist_unveraendert():
    inhalt = (ROOT / "vsp_zufall.py").read_bytes().decode("utf-8").replace("\r\n", "\n")
    assert hashlib.sha256(inhalt.encode("utf-8")).hexdigest() == SUMMEN["vsp_zufall.py"]


def test_splitmix64_erste_ausgabe_von_hand():
    """SplitMix64 mit Zustand 0: z = 0x9E3779B97F4A7C15; z = (z ^ z >> 30) * 0xBF58476D1CE4E5B9; z = (z ^ z >> 27) * 0x94D049BB133111EB; Ausgabe z ^ z >> 31
    (Ganzzahlrechnung mod 2^64, hier unabhängig mit Python-Ganzzahlen nachgerechnet)."""
    m = (1 << 64) - 1
    x = 0x9E3779B97F4A7C15
    x = ((x ^ (x >> 30)) * 0xBF58476D1CE4E5B9) & m
    x = ((x ^ (x >> 27)) * 0x94D049BB133111EB) & m
    erwartet = x ^ (x >> 31)
    assert z.splitmix_erste(0) == erwartet
    # die vektorisierte Fassung liefert aus Zustand 0 als erste Zahl dieselbe Ausgabe, auf [0, 1) abgebildet (obere 53 Bit)
    assert z.gleichverteilt(0, 1)[0] == (erwartet >> 11) / float(1 << 53)


def test_ln_gegen_math_log_bis_zur_letzten_stelle_nah():
    import math

    x = np.array([1e-12, 1e-6, 0.1, 0.5, 0.999999, 1.0, 1.5, 2.0, 10.0])
    assert np.allclose(z.ln(x), [math.log(v) for v in x], rtol=1e-14, atol=0)
