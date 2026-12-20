"""Plotly-Abbildungen. Alle Achsen sind gesperrt (fixedrange), damit Touch-Geräte beim Scrollen nicht am Diagramm hängen bleiben."""

import numpy as np
import plotly.graph_objects as go

import vsp_constants as C
from vsp_evaluation import d_text, de


def lock_axes(fig):
    fig.update_xaxes(fixedrange=True)
    fig.update_yaxes(fixedrange=True)
    return fig


def _base(fig, height=380):
    fig.update_layout(height=height, margin=dict(l=10, r=10, t=10, b=10), legend=dict(orientation="h", y=-0.28), plot_bgcolor="rgba(0,0,0,0)")
    return lock_axes(fig)


def _d_achse(fig, d_raster, titel="mittlere Verspätung d (in Takten)"):
    labels = [d_text(d) for d in d_raster]
    fig.update_xaxes(title_text=titel, type="category", categoryorder="array", categoryarray=labels)


def build_kurven(tab: dict, poisson: float, m_gewaehlt: int, d_gewaehlt: float, d_raster=C.D_GRID):
    """Wartezeit gegen d, eine Linie je Pulkgröße; gestrichelt der Poisson-Bezug, ein Ring markiert die Einstellung der Seitenleiste."""
    labels = [d_text(d) for d in d_raster]
    fig = go.Figure()
    for m, werte in tab.items():
        fig.add_trace(go.Scatter(
            x=labels, y=[w[0] for w in werte], error_y=dict(type="data", array=[w[1] for w in werte], thickness=1, width=2),
            mode="lines+markers", name="Einzelfahrplan (m = 1)" if m == 1 else f"Pulk m = {m}",
            line=dict(color=C.M_FARBEN[m], width=4 if m == m_gewaehlt else 2), opacity=1.0 if m == m_gewaehlt else 0.55,
            hovertemplate=f"m = {m}, d = %{{x}} Takt: %{{y:.2f}} Bedienzeiten<extra></extra>"))
    fig.add_hline(y=poisson, line=dict(color=C.COLOR_POISSON, dash="dash"), annotation_text=f"Poisson {de(poisson)}", annotation_position="top left")
    if d_gewaehlt in d_raster:
        i = d_raster.index(d_gewaehlt)
        fig.add_trace(go.Scatter(x=[labels[i]], y=[tab[m_gewaehlt][i][0]], mode="markers", name="Einstellung", hoverinfo="skip",
                                 marker=dict(size=16, color="rgba(0,0,0,0)", line=dict(color=C.COLOR_MARK, width=3))))
    _d_achse(fig, d_raster)
    fig.update_yaxes(title_text="mittlere Wartezeit (Bedienzeiten)", rangemode="tozero")
    return _base(fig)


def _stapel(a: np.ndarray, schritt: float = 0.06) -> np.ndarray:
    """Senkrechter Versatz für Fahrzeuge mit gleicher Ankunftszeit (ein Pulk steht sonst als ein Punkt übereinander)."""
    rang = np.zeros(len(a))
    for i in range(1, len(a)):
        rang[i] = rang[i - 1] + 1 if a[i] == a[i - 1] else 0
    return rang * schritt


def build_zeitstrahl(z: dict, m: int):
    """Ankünfte eines Laufs: oben pünktlich (Fahrplan), unten mit Verspätung. Farbe = Wartezeit; Fahrzeuge einer Fahrplanzeit stehen übereinander."""
    wmax = max([1e-9] + [float(z[k]["w"].max()) for k in ("vorher", "nachher") if len(z[k]["w"])])
    fig = go.Figure()
    for name, y0, titel in (("vorher", 2.0, "pünktlich (Fahrplan)"), ("nachher", 0.0, "mit Verspätung")):
        a, w = z[name]["a"], z[name]["w"]
        fig.add_trace(go.Scatter(
            x=a, y=y0 + _stapel(a), mode="markers", name=titel, customdata=w, showlegend=False,
            marker=dict(size=11, color=w, colorscale="YlOrRd", cmin=0, cmax=wmax, line=dict(width=0.6, color="rgba(60,60,60,0.7)"),
                        colorbar=dict(title="Wartezeit", thickness=12) if name == "vorher" else None, showscale=name == "vorher"),
            hovertemplate="Ankunft %{x:.2f}, Wartezeit %{customdata:.2f}<extra>" + titel + "</extra>"))
    t = z["takt"]
    k = int(np.ceil(z["lo"] / t))
    while k * t < z["hi"]:
        fig.add_vline(x=k * t, line=dict(color="rgba(128,128,128,0.45)", dash="dot", width=1))
        k += 1
    fig.update_xaxes(title_text="Zeit (Bedienzeiten); gepunktet: Fahrplanzeiten", range=[z["lo"], z["hi"]])
    fig.update_yaxes(tickvals=[0.3, 2.3], ticktext=["mit Verspätung", "pünktlich"], range=[-0.4, 3.6 if m > 1 else 3.0])
    return _base(fig, height=330)


def build_verteilungen(tab: dict, poisson: float, d_raster=C.D_GRID):
    """Gleiche Pulkgröße, drei Verteilungen mit gleichem Mittel d."""
    labels = [d_text(d) for d in d_raster]
    fig = go.Figure()
    for v, werte in tab.items():
        fig.add_trace(go.Scatter(x=labels, y=[w[0] for w in werte], error_y=dict(type="data", array=[w[1] for w in werte], thickness=1, width=2),
                                 mode="lines+markers", name=C.VERTEILUNG_NAMEN[v], line=dict(color=C.VERT_FARBEN[v], width=3),
                                 hovertemplate=C.VERTEILUNG_NAMEN[v] + ", d = %{x} Takt: %{y:.2f}<extra></extra>"))
    fig.add_hline(y=poisson, line=dict(color=C.COLOR_POISSON, dash="dash"), annotation_text=f"Poisson {de(poisson)}", annotation_position="top left")
    _d_achse(fig, d_raster)
    fig.update_yaxes(title_text="mittlere Wartezeit (Bedienzeiten)", rangemode="tozero")
    return _base(fig)


def build_last(karte: dict, d_raster=C.D_GRID):
    """Gleiche Pulkgröße, Wartezeit gegen d für mehrere Lasten, jeweils geteilt durch die Wartezeit bei d = 0 (Verbesserung auf einen Blick)."""
    labels = [d_text(d) for d in d_raster]
    fig = go.Figure()
    for rho_pct, werte in karte.items():
        w0 = werte[0][0]
        fig.add_trace(go.Scatter(x=labels, y=[100.0 * w[0] / w0 if w0 > 0 else 100.0 for w in werte], mode="lines+markers", name=f"Last {rho_pct} %",
                                 line=dict(color=C.RHO_FARBEN.get(rho_pct, C.COLOR_LINE), width=3),
                                 customdata=[w[0] for w in werte], hovertemplate=f"Last {rho_pct} %, d = %{{x}} Takt: %{{y:.0f}} % von d = 0 (%{{customdata:.2f}} Bedienzeiten)<extra></extra>"))
    fig.add_hline(y=100, line=dict(color=C.COLOR_POISSON, dash="dot"))
    _d_achse(fig, d_raster)
    fig.update_yaxes(title_text="Wartezeit in % der Wartezeit bei d = 0", rangemode="tozero")
    return _base(fig)


def build_grenzwert(werte: list, poisson: float, d_raster=C.D_GRENZ):
    """Einzelfahrplan: Wartezeit in Prozent der Poisson-Wartezeit gegen d bis 64 Takte."""
    labels = [d_text(d) for d in d_raster]
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=labels, y=[100.0 * w[0] / poisson if poisson > 0 else 0.0 for w in werte], mode="lines+markers", name="Einzelfahrplan",
                             line=dict(color=C.M_FARBEN[1], width=3), customdata=[w[0] for w in werte],
                             hovertemplate="d = %{x} Takt: %{y:.0f} % von Poisson (%{customdata:.2f} Bedienzeiten)<extra></extra>"))
    fig.add_hline(y=100, line=dict(color=C.COLOR_POISSON, dash="dash"), annotation_text="Poisson = 100 %", annotation_position="bottom right")
    _d_achse(fig, d_raster)
    fig.update_yaxes(title_text="Wartezeit in % von Poisson", range=[0, 110])
    return _base(fig, height=320)
