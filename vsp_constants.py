"""Konstanten: Regler-Grenzen, feste Annahmen, Farben und Presets.

Alle Zahlen dieser Demo sind angenommen (keine Betriebsdaten, keine Anlage). Zeiten werden in Bedienzeiten gemessen: Die mittlere Bedienzeit ist 1.
"""

# --- Knoten und Messraster (feste Annahmen, nicht per Regler) -------------------------------------------------------------------------------
N_ANKUENFTE = 6000                      # Ankünfte je Lauf
N_EINSCHWING = 300                      # die ersten Ankünfte werden nicht gezählt (Einschwingen aus dem leeren Knoten)
SWEEP_SEEDS = tuple(range(14100, 14140))  # 40 feste Läufe für alle Kurven und Zahlen: nie ein einzelner Seed als Befund (Messreihe dieser Demo)

# --- Regler ---------------------------------------------------------------------------------------------------------------------------------
PULKGROESSEN = (1, 2, 4, 8, 16)         # Fahrzeuge je Fahrplanzeit; 1 = Einzelfahrplan
D_GRID = (0.0, 0.1, 0.25, 0.5, 1.0, 2.0, 4.0)   # mittlere Verspätung in Takten (Takt = Pulkgröße / Ankunftsrate)
D_GRENZ = (0.0, 1.0, 4.0, 8.0, 16.0, 32.0, 64.0)           # nur Einzelfahrplan: Verspätung bis weit über das Raster hinaus (Grenzwert zum Zufall)
RHO_MIN, RHO_MAX, DEFAULT_RHO_PCT = 50, 95, 85   # Last in Prozent (ganze Zahlen: kein Gleitkomma-Vergleich in Presets und Adresszeile)
C_MIN, C_MAX, DEFAULT_C = 1, 4, 2
ERLANG_K = (1, 2, 4, 16)                # Bedienstreuung: Erlang-k mit Mittel 1 (k = 1 exponentiell, großes k fast fest)
DEFAULT_KS = 2
SEED_MAX, DEFAULT_SEED = 999999, 14100  # Seed des Zeitstrahls (ein Lauf zum Anschauen; die Kurven nutzen SWEEP_SEEDS)
RHO_KARTE = (70, 85, 90)                # Lasten der Last-Karte (Prozent)

VERTEILUNGEN = ("exp", "gleich", "achtzig")
VERTEILUNG_NAMEN = {
    "exp": "exponentiell",
    "gleich": "gleichverteilt auf [0, 2d]",
    "achtzig": "80 % pünktlich, 20 % mit Mittel 5d",
}
DEFAULT_VERTEILUNG = "exp"
DEFAULT_M, DEFAULT_D = 8, 0.5

# --- Farben ---------------------------------------------------------------------------------------------------------------------------------
COLOR_POISSON = "#8a8a8a"
COLOR_LINE = "#4c78a8"
COLOR_MARK = "#c0392b"
M_FARBEN = {1: "#3fa796", 2: "#8fc98a", 4: "#e8a33d", 8: "#e0533f", 16: "#a56cc1"}
VERT_FARBEN = {"exp": "#e0533f", "gleich": "#4c78a8", "achtzig": "#e8a33d"}
RHO_FARBEN = {70: "#3fa796", 85: "#e0533f", 90: "#a56cc1"}

# --- Presets (Schnellstart) -----------------------------------------------------------------------------------------------------------------
# Jedes Preset legt alle Regler fest; was fehlt, meint den Standardwert.
def _preset(m, verteilung, d, rho_pct=DEFAULT_RHO_PCT):
    return {"m": m, "verteilung": verteilung, "d": d, "rho_pct": rho_pct, "c": DEFAULT_C, "ks": DEFAULT_KS, "seed": DEFAULT_SEED}


PRESETS = {
    "Pulk von 8: kleine Verspätung hilft (Voreinstellung)": _preset(8, "exp", 0.5),
    "Einzelfahrplan: Verspätung schadet": _preset(1, "exp", 1.0),
    "Pulk von 4": _preset(4, "exp", 0.25),
    "Pulk von 8: 80 % pünktlich, 20 % spät": _preset(8, "achtzig", 0.5),
    "Pulk von 8 bei hoher Last (90 %)": _preset(8, "exp", 0.5, 90),
}
PRESET_HELP = {
    "Pulk von 8: kleine Verspätung hilft (Voreinstellung)": "8 Fahrzeuge je Fahrplanzeit, Verspätung exponentiell mit Mittel 0,5 Takt, Last 85 %, 2 Bediener. Deutung: Die Verspätung zieht den Pulk auseinander (gemessen sind nur die Wartezeiten).",
    "Einzelfahrplan: Verspätung schadet": "Ein Fahrzeug je Fahrplanzeit, mittlere Verspätung 1 Takt. Deutung: Der gleichmäßige Fahrplan wird durch Verspätung nur unregelmäßiger.",
    "Pulk von 4": "4 Fahrzeuge je Fahrplanzeit, Verspätung 0,25 Takt: ein Pulk mittlerer Größe.",
    "Pulk von 8: 80 % pünktlich, 20 % spät": "Gleiche mittlere Verspätung wie in der Voreinstellung (0,5 Takt), aber jedes Fahrzeug ist nur mit Wahrscheinlichkeit 0,2 verspätet, dann im Mittel um 2,5 Takte.",
    "Pulk von 8 bei hoher Last (90 %)": "Wie die Voreinstellung, aber Last 90 %: Der Knoten ist fast voll, die Wartezeiten sind länger.",
}
