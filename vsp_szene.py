"""Szene der Draufsicht: bildet das Protokoll eines Laufs (Fahrplanzeit, Ankunft, Bedienbeginn, Bedienende, Bediener je Fahrzeug) als JSON-Struktur ab, die `vsp_draufsicht.html` abspielt.

Die Szene rechnet nichts Neues. Sie liest nur das Protokoll des Kerns (`vsp_algorithm.protokoll`, bitgleich zu `wartezeiten`) und die Fahrplanzeiten und ordnet es um: je Fahrzeug
seine Fahrplanzeit (`soll`), seine Ankunft (`an`), den Bedienbeginn (`be`), das Bedienende (`en`), den Bediener (`bed`), die Pulknummer (`pulk`) und den Rang in der Warteschlange (`k`, nur bei bekannter Ankunft).
Kein pow, exp oder log im Szenenbau; die Zeiten stehen unverändert (JSON mit der kürzesten Darstellung, die sich verlustfrei zurücklesen lässt), daher auf jeder Plattform dieselbe Szene,
soweit der Kern es ist (nur +, −, max und der eigene Logarithmus, siehe `vsp_zufall.py`).

Zeiten sind Zeiten des Laufs in Bedienzeiten, nicht auf den Beginn des Ausschnitts bezogen. Der Ausschnitt ist [von, bis) mit bis = von + dauer. Ereignisse ab `bis` stehen nicht in der Szene
(None), damit sie nicht von der Länge des Laufs abhängt: eine Szene aus einem kurzen Lauf (nur die Fahrzeuge mit Fahrplanzeit vor `bis`) ist dieselbe wie die aus einem längeren.
Das Format steht in ANIMATION.md. Modellannahmen, keine Betriebsdaten."""

import hashlib
import json
from pathlib import Path

import numpy as np

import vsp_algorithm as A
import vsp_constants as C
import vsp_scenario as S

VORLAGE = Path(__file__).resolve().parent / "vsp_draufsicht.html"
FORMAT = 1
SZENE_DAUER = 40.0        # Länge des Ausschnitts in Bedienzeiten
KOPF_FELDER = ("m", "c", "ks", "rho", "verteilung", "d", "takt", "seed")


def _vor(x, bis):
    """Ereigniszeit des Protokolls als Szenenzeit: None, wenn sie erst ab `bis` liegt."""
    return float(x) if x < bis else None


def fenster_von(m: int, rho: float, c: int) -> float:
    """Beginn des Ausschnitts: einen halben Takt vor der ersten Fahrplanzeit, zu der nur noch Fahrzeuge mit Nummer ≥ `N_EINSCHWING` kommen; alle Fahrzeuge mit kleinerer Nummer
    (die Kurven zählen die ersten 300 Ankünfte nicht) haben ihre Fahrplanzeit davor. Bei m = 8 und 16 haben einzelne Fahrzeuge mit Nummer ≥ 300 noch eine frühere Fahrplanzeit (m = 8: Nr. 300 bis 303 bei 38 T, Beginn 38,5 T).
    Hängt nur vom Fahrplan ab, nicht von der Verspätung: beide Felder der Draufsicht zeigen dasselbe Zeitfenster."""
    k = -(-C.N_EINSCHWING // m)
    return float((k + 0.5) * S.takt(m, rho, c))


def lauf(m: int, verteilung: str, d: float, rho: float, c: int, ks: int, seed: int, bis: float, zusatz: int = 0) -> dict:
    """Protokoll eines Laufs für alle Fahrzeuge mit Fahrplanzeit vor `bis` (und `zusatz` weitere, für Vergleiche mit einem längeren Lauf), je Fahrzeug in der Reihenfolge der Fahrplanzeiten.
    Die Eingaben sind die der Kurven (`quelle_fahrplan`, `bedienzeiten`): dieselben Zufallsströme, dieselben Ankünfte."""
    t = S.takt(m, rho, c)
    alle = S.fahrplan((int(bis / t) + 3) * m, m, t)
    n = int((alle < bis).sum()) + zusatz
    soll = S.fahrplan(n, m, t)
    an = soll if d <= 0 else soll + S.verspaetungen(seed, n, d * t, verteilung)
    ordnung = np.argsort(an, kind="stable")                      # Fahrzeug an Rang k
    rang = np.empty(n, dtype=np.int64)
    rang[ordnung] = np.arange(n)
    bed = S.bedienzeiten(seed, n, ks)
    start, wer = A.protokoll(an[ordnung], bed, c)
    be = start[rang]
    return {"soll": soll.tolist(), "an": an.tolist(), "be": be.tolist(), "en": (start + bed)[rang].tolist(), "bed": wer[rang].tolist(), "k": rang.tolist(), "n": n}


def szene(kopf: dict, prot: dict, von: float, dauer: float) -> dict:
    """Szene für den Ausschnitt [von, von + dauer) aus dem Protokoll `prot` von `lauf`. `kopf`: Angaben zur Einstellung (nur zur Anzeige). Wirft `ValueError`, wenn das Protokoll
    sich widerspricht (Bedienbeginn vor der Ankunft, überlappende Bedienungen eines Bedieners, Bedienbeginn nicht in Warteschlangenreihenfolge)."""
    if dauer <= 0 or von < 0:
        raise ValueError("Ausschnitt: von ≥ 0 und dauer > 0")
    bis = von + dauer
    n = len(prot["soll"])
    soll, an, be, en, bed, rang = prot["soll"], prot["an"], prot["be"], prot["en"], prot["bed"], prot["k"]
    c = kopf["c"]
    for i in range(n):
        if not (an[i] >= soll[i] and be[i] >= an[i] and en[i] > be[i] and 0 <= bed[i] < c):
            raise ValueError("Fahrzeug %d: Zeiten widersprechen sich" % i)
    nach_rang = sorted(range(n), key=lambda i: rang[i])
    for a, b in zip(nach_rang, nach_rang[1:]):
        if be[b] < be[a]:
            raise ValueError("Fahrzeug %d wird vor %d bedient, kam aber später an" % (b, a))
    for j in range(c):
        eigene = sorted((i for i in range(n) if bed[i] == j), key=lambda i: be[i])
        for a, b in zip(eigene, eigene[1:]):
            if be[b] < en[a]:
                raise ValueError("Bediener %d: Fahrzeuge %d und %d überlappen" % (j, a, b))
    fahrzeuge = []
    for i in range(n):
        if soll[i] >= bis or en[i] < von:
            continue
        fahrzeuge.append({"nr": i, "pulk": i // kopf["m"], "soll": float(soll[i]), "an": _vor(an[i], bis), "k": int(rang[i]) if an[i] < bis else None, "be": _vor(be[i], bis),
                          "en": _vor(en[i], bis), "bed": int(bed[i]) if be[i] < bis else None})
    wartend = [f for f in fahrzeuge if f["be"] is not None and von <= f["be"]]
    zeiten = [f["be"] - f["an"] for f in wartend]
    summe = {"angekommen": sum(1 for f in fahrzeuge if f["an"] is not None and f["an"] >= von), "begonnen": len(wartend),
             "fertig": sum(1 for f in fahrzeuge if f["en"] is not None and f["en"] >= von), "wartezeit_summe": sum(zeiten),
             "mit_wartezeit": sum(1 for w in zeiten if w > 0), "wartezeit_max": max(zeiten) if zeiten else 0.0}
    ende = {"schlange": sum(1 for f in fahrzeuge if f["an"] is not None and f["be"] is None), "unterwegs": sum(1 for f in fahrzeuge if f["an"] is None),
            "in_bedienung": sum(1 for f in fahrzeuge if f["be"] is not None and f["en"] is None)}
    kopf_aus = {k: kopf[k] for k in KOPF_FELDER if k in kopf}
    kopf_aus.update({k: v for k, v in kopf.items() if k not in kopf_aus})
    return {"format": FORMAT, "kopf": kopf_aus, "von": float(von), "bis": float(bis), "fahrzeuge": fahrzeuge, "summe": summe, "ende": ende}


def szene_live(m: int, verteilung: str, d: float, rho_pct: int, c: int, ks: int, seed: int, von: float = None, dauer: float = SZENE_DAUER, zusatz: int = 0) -> dict:
    """Rechnet den Lauf bis zum Ende des Ausschnitts und baut die Szene daraus. Mit `zusatz` werden weitere Fahrzeuge mitgerechnet (längerer Lauf); die Szene bleibt dieselbe."""
    rho = rho_pct / 100.0
    if von is None:
        von = fenster_von(m, rho, c)
    prot = lauf(m, verteilung, d, rho, c, ks, seed, von + dauer, zusatz)
    kopf = {"m": m, "c": c, "ks": ks, "rho": rho, "verteilung": verteilung, "d": d, "takt": S.takt(m, rho, c), "seed": seed}
    return szene(kopf, prot, von, dauer)


def szene_text(sz: dict) -> str:
    """Kanonische Textform der Szene (für Hash und Einbettung): Schlüssel sortiert, keine Leerzeichen."""
    return json.dumps(sz, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def szene_hash(sz: dict) -> str:
    return hashlib.sha256(szene_text(sz).encode("utf-8")).hexdigest()


def seite(felder: list, dunkel: bool = False) -> str:
    """HTML der Draufsicht. `felder`: Liste von (Titel, Szene), ein oder zwei Felder. Nur selbst erzeugte Daten übergeben. `<` steht im Datenblock als JSON-Escape,
    damit kein Text den Block beenden kann."""
    daten = {"dunkel": bool(dunkel), "felder": [{"titel": titel, "szene": sz} for titel, sz in felder]}
    text = json.dumps(daten, separators=(",", ":"), ensure_ascii=False).replace("<", "\\u003c")
    return VORLAGE.read_text(encoding="utf-8").replace("__DATEN__", text)
