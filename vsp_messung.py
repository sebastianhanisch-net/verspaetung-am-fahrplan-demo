"""Messreihe dieser Demo mit den VORAB festgelegten Hypothesen (tools/HYPOTHESEN.md, geschrieben 2026-12-20 vor dem ersten Lauf mit diesen Seeds).

Seeds 14100 bis 14139 (vsp_constants.SWEEP_SEEDS), Kern der Demo (SplitMix64). `bericht()` gibt den Bericht als Markdown und die Urteile zurück;
`tools/messung_stueck2.py` druckt ihn (nach `tools/MESSUNG.md`), `tests/test_claims.py` rechnet ihn nach.
"""

import vsp_constants as C
import vsp_evaluation as ev
from vsp_evaluation import d_text, de, deutlich_ueber

RHO, CC, KS = 85, 2, 2


def f(t):
    return f"{t[0]:.2f} ± {t[1]:.2f}"




def nicht_fallend(werte):
    return all(not deutlich_ueber(a, b) for a, b in zip(werte, werte[1:]))


def beste_verbesserung(werte):
    d, w = ev.bestes_d(werte)
    return d, w, 100.0 * (1 - w[0] / werte[0][0])


def bericht() -> tuple[str, list[tuple[str, bool, str]]]:
    """(Markdown-Bericht, Urteile als [(Name, bestätigt, Text)])."""
    out: list[str] = []
    URTEIL: list[tuple[str, bool, str]] = []

    def P(text=""):
        out.append(text)

    def urteil(name, bedingung, text):
        URTEIL.append((name, bool(bedingung), text))

    P("# Messung: Verspätung am Fahrplan, Seeds 14100 bis 14139\n")
    P(f"Zeiten in Bedienzeiten, c = {CC}, Erlang-2-Bedienung, Last {RHO} % (Standard), {C.N_ANKUENFTE} Ankünfte je Lauf (die ersten {C.N_EINSCHWING} nicht gezählt), "
          f"{len(C.SWEEP_SEEDS)} Seeds; Mittel ± Standardfehler der Lauf-Mittel. Verspätung d in Takten.\n")

    po = ev.mittel_se(ev.poisson_je_seed(RHO, CC, KS))
    P(f"Poisson-Bezug (gleiche Rate): {f(po)}\n")

    # --- Hauptkurven: exponentiell
    tab = ev.tabelle_kurven("exp", RHO, CC, KS)
    P("## Wartezeit gegen d, je Pulkgröße m (exponentielle Verspätung)\n")
    P("| d (Takte) | " + " | ".join(f"m = {m}" for m in C.PULKGROESSEN) + " |")
    P("|---|" + "---|" * len(C.PULKGROESSEN))
    for i, d in enumerate(C.D_GRID):
        P(f"| {d_text(d)} | " + " | ".join(f(tab[m][i]) for m in C.PULKGROESSEN) + " |")

    P("\nBeste Verspätung je Pulkgröße (d > 0 im Raster) gegen d = 0\n")
    P("| m | d = 0 | bestes d | Wartezeit dort | Verbesserung |\n|---|---|---|---|---|")
    for m in C.PULKGROESSEN:
        d, w, v = beste_verbesserung(tab[m])
        P(f"| {m} | {f(tab[m][0])} | {d_text(d)} | {f(w)} | {v:.0f} % |")

    # H2a, H2b, H2c, H2d
    urteil("H2a", nicht_fallend(tab[1]), "Einzelfahrplan (exponentiell): nicht fallend über d = 0 bis 4: " + ", ".join(de(w[0]) for w in tab[1]))
    b4, w4, v4 = beste_verbesserung(tab[4])
    b8, w8, v8 = beste_verbesserung(tab[8])
    urteil("H2b", v4 >= 10 and v8 >= 10, f"Pulk 4: bestes d = {d_text(b4)}, {de(w4[0])} gegen {de(tab[4][0][0])} ({v4:.0f} %); Pulk 8: bestes d = {d_text(b8)}, {de(w8[0])} gegen {de(tab[8][0][0])} ({v8:.0f} %)")
    d_min8 = min(range(len(C.D_GRID)), key=lambda i: tab[8][i][0])
    urteil("H2c", C.D_GRID[d_min8] <= 0.5, f"Minimum bei m = 8 liegt bei d = {d_text(C.D_GRID[d_min8])}")
    urteil("H2d", tab[1][C.D_GRID.index(4.0)][0] < 0.75 * po[0], f"Einzel bei d = 4: {de(tab[1][C.D_GRID.index(4.0)][0])} gegen 75 % von Poisson {de(0.75 * po[0])}")

    # H2k: nicht fallend in m
    ok_k, bad_k = True, []
    for i, d in enumerate(C.D_GRID):
        reihe = [tab[m][i] for m in C.PULKGROESSEN]
        if not nicht_fallend(reihe):
            ok_k = False
            bad_k.append(d)
    urteil("H2k", ok_k, "Wartezeit nicht fallend in m über 1, 2, 4, 8, 16 bei jedem d des Rasters" + ("" if ok_k else f" (verletzt bei d = {bad_k})"))

    # --- Robustheit (H2e)
    P("\n## Robustheit (Pulk m = 8): beste Verspätung gegen d = 0\n")
    P("| Fall | d = 0 | bestes d | Wartezeit dort | Verbesserung |\n|---|---|---|---|---|")
    rob_ok = True
    robust = {}
    for text, vert, r in (("exponentiell, Last 85 % (Standard)", "exp", 85), ("gleichverteilt, Last 85 %", "gleich", 85), ("exponentiell, Last 70 %", "exp", 70),
                          ("exponentiell, Last 90 %", "exp", 90), ("80 % pünktlich, Last 85 %", "achtzig", 85)):
        z = ev.zeile(ev.kurve_eine(8, vert, r, CC, KS))
        d, w, v = beste_verbesserung(z)
        robust[(vert, r)] = (z, d, w, v)
        if (vert, r) in (("gleich", 85), ("exp", 70), ("exp", 90)):
            rob_ok &= v >= 10
        P(f"| {text} | {f(z[0])} | {d_text(d)} | {f(w)} | {v:.0f} % |")
    urteil("H2e", rob_ok, "Pulk 8: Verbesserung mindestens 10 % bei gleichverteilter Verspätung und bei Last 70 % und 90 %: "
           + ", ".join(f"{k[0]}/{k[1]}: {robust[k][3]:.0f} %" for k in (("gleich", 85), ("exp", 70), ("exp", 90))))

    # --- 80/20 (H2f)
    P("\n## Verteilung der Verspätung bei gleichem Mittel (Pulk m = 8 und Einzelfahrplan)\n")
    P("| d (Takte) | m = 8 exponentiell | m = 8 gleichverteilt | m = 8 80/20 | m = 1 exponentiell | m = 1 80/20 |\n|---|---|---|---|---|---|")
    e8, g8, a8 = robust[("exp", 85)][0], robust[("gleich", 85)][0], robust[("achtzig", 85)][0]
    e1 = tab[1]
    a1 = ev.zeile(ev.kurve_eine(1, "achtzig", RHO, CC, KS))
    for i, d in enumerate(C.D_GRID):
        P(f"| {d_text(d)} | {f(e8[i])} | {f(g8[i])} | {f(a8[i])} | {f(e1[i])} | {f(a1[i])} |")
    i_d = [C.D_GRID.index(x) for x in (0.25, 0.5, 1.0)]
    urteil("H2f(i)", all(deutlich_ueber(a8[i], e8[i]) for i in i_d), "m = 8, 80/20 gegen exponentiell bei d = 0,25; 0,5; 1: " + "; ".join(f"{de(a8[i][0])} gegen {de(e8[i][0])}" for i in i_d))
    _, _, ve = beste_verbesserung(e8)
    _, _, va = beste_verbesserung(a8)
    urteil("H2f(ii)", va < ve, f"größte Verbesserung gegen d = 0: 80/20 {va:.0f} %, exponentiell {ve:.0f} %")
    urteil("H2f(iii)", va >= 10, f"80/20: größte Verbesserung {va:.0f} % (Schwelle 10 %)")
    urteil("H2f′", nicht_fallend(a1), "Einzelfahrplan, 80/20: nicht fallend über d = 0 bis 4: " + ", ".join(de(w[0]) for w in a1))

    # --- Grenzwert (H2g, H2h)
    P("\n## Einzelfahrplan: Verspätung bis weit über das Raster (exponentiell)\n")
    P("| d (Takte) | Wartezeit | in % von Poisson |\n|---|---|---|")
    gz = ev.zeile(ev.kurve_eine(1, "exp", RHO, CC, KS, C.D_GRENZ))
    for d, w in zip(C.D_GRENZ, gz):
        P(f"| {d_text(d)} | {f(w)} | {100 * w[0] / po[0]:.0f} % |")
    urteil("H2g", gz[C.D_GRENZ.index(64.0)][0] >= 0.9 * po[0], f"Einzel bei d = 64: {de(gz[C.D_GRENZ.index(64.0)][0])} gegen 90 % von Poisson {de(0.9 * po[0])}")
    urteil("H2h", gz[C.D_GRENZ.index(16.0)][0] < 0.9 * po[0], f"Einzel bei d = 16: {de(gz[C.D_GRENZ.index(16.0)][0])} gegen 90 % von Poisson {de(0.9 * po[0])}")

    # --- Last-Karte
    P("\n## Pulk m = 8, exponentiell: Wartezeit gegen d für drei Lasten\n")
    P("| d (Takte) | " + " | ".join(f"Last {r} %" for r in C.RHO_KARTE) + " |\n|---|" + "---|" * len(C.RHO_KARTE))
    karte = {r: ev.zeile(ev.kurve_eine(8, "exp", r, CC, KS)) for r in C.RHO_KARTE}
    for i, d in enumerate(C.D_GRID):
        P(f"| {d_text(d)} | " + " | ".join(f(karte[r][i]) for r in C.RHO_KARTE) + " |")
    P("\nPoisson-Bezug je Last: " + ", ".join(f"{r} %: {f(ev.mittel_se(ev.poisson_je_seed(r, CC, KS)))}" for r in C.RHO_KARTE))

    # --- Urteile
    P("\n## Urteile gegen die vorab festgelegten Hypothesen\n")
    P("| Hypothese | Urteil | Zahl |\n|---|---|---|")
    for name, ok, text in URTEIL:
        P(f"| {name} | {'bestätigt' if ok else '**widerlegt**'} | {text} |")

    return "\n".join(out) + "\n", URTEIL
