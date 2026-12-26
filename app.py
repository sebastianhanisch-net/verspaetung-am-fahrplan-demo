"""Verspätung am Fahrplan - interaktive Konzept-Demo
Sebastian Hanisch - Operations Research und Machine Learning

Ein Knoten mit Warteschlange wird von einem Fahrplan beschickt (Einzelfahrzeuge oder Pulks), jedes Fahrzeug kommt später als geplant.
Hilft oder schadet die Verspätung der Wartezeit? Aufbau und Regeln stehen im DEMO-PLAYBOOK.md (§2).

Lauffähig mit: streamlit run app.py
"""

import streamlit as st

import vsp_constants as C
import vsp_szene as SZ
from vsp_evaluation import (
    Settings,
    d_text,
    de,
    de_vz,
    kurve_eine,
    kurven,
    mittel_se,
    poisson_je_seed,
    verdict_grenzwert,
    verdict_last,
    verdict_vergleich_verteilungen,
    verdict_wirkung,
    zeile,
    zeitstrahl,
)
from vsp_layout import dunkles_design, kopf_css
from vsp_presets import (
    bounds,
    init_session_state_defaults,
    load_permalink_settings,
    randomize_seed,
    sidebar_presets,
    sync_query_params,
)
from vsp_visualization import build_grenzwert, build_kurven, build_last, build_verteilungen, build_zeitstrahl

st.set_page_config(page_title="Verspätung am Fahrplan – Sebastian Hanisch", layout="wide")


@st.cache_data(show_spinner=False)
def _kurven(verteilung, rho_pct, c, ks):
    return {m: zeile(a) for m, a in kurven(verteilung, rho_pct, c, ks).items()}


@st.cache_data(show_spinner=False)
def _poisson(rho_pct, c, ks):
    return mittel_se(poisson_je_seed(rho_pct, c, ks))


@st.cache_data(show_spinner=False)
def _eine(m, verteilung, rho_pct, c, ks, d_raster=C.D_GRID):
    return zeile(kurve_eine(m, verteilung, rho_pct, c, ks, d_raster))


# Fester Kopf: nur der Titel bleibt beim Scrollen oben (Stylesheet in vsp_layout.py).
st.html(kopf_css(dunkles_design()))
with st.container(key="kopf"):
    st.title("🚉 Verspätung am Fahrplan")
st.markdown(
    """
Ein **Knoten** mit Warteschlange (*c* gleiche Bediener, wer zuerst kommt, wird zuerst bedient) wird nach einem **Fahrplan** beschickt: ein Fahrzeug je Fahrplanzeit oder ein **Pulk** von *m* Fahrzeugen
gleichzeitig, bei gleicher Tagesmenge. Dann kommt jedes Fahrzeug **später als geplant**, nie früher. **Hilft das der Wartezeit oder schadet es?** Im Modell hängt das vom Fahrplan ab (gemessen bei Last 85 %, 2 Bedienern, Erlang-2-Bedienzeit und exponentieller Verspätung):
dem Einzelfahrplan nützt Verspätung nicht (seine Wartezeit steigt mit ihr), einem Pulk ab *m* = 4 hilft eine kleine (*m* = 4 um 21 %, *m* = 16 um 63 % kürzere Wartezeit; Deutung: Sie zieht ihn auseinander). Dass Verspätung Spitzen verschmiert, zeigt schon die `gate-demo` (siehe Abgrenzung); hier kommen die **Kurve über Pulkgröße und Last** und der **Gegenbefund zum Einzelfahrplan** dazu.
**Alle Anlagenwerte sind angenommen** (Bedienzeiten statt Minuten, keine Betriebsdaten).

**Abgrenzung:** [`gate-demo`](https://github.com/sebastian-hanisch/gate-demo) vergleicht Terminsystem und freie Anfahrt und nennt schon, dass Verspätung die Spitzen verschmiert;
[`robuste-kaiplatz-demo`](https://github.com/sebastian-hanisch/robuste-kaiplatz-demo) fragt, wie man auf verspätete Schiffe **reagiert** (Puffer, Neuplanung); hier gibt es keinen Eingriff, die Verspätung ist nur
eine Streuungsquelle an einem Knoten. [`bunching-demo`](https://github.com/sebastian-hanisch/bunching-demo) zeigt Pulkbildung auf einer Linie mit Rückkopplung zwischen den Fahrzeugen; hier gibt es keine.

Weiter unten: der Zeitstrahl **vorher/nachher**, die Kernfrage, drei **🔬 Experimente** (Form der Verspätung, Last, Grenzwert beim Einzelfahrplan), **🚧 Wo die Annahmen enden** und der Expander **📐 Mathematische Formulierung**.
"""
)

# erklaerseite:einfach:start (erzeugt von tools/set_demo_explainer.py (Website-Repo) aus tools/content/explainers/wenn-verspaetung-bleibt-erklaert.json, nicht von Hand ändern)
with st.expander("💬 In einfachen Worten"):
    st.markdown(
        """
Ein Tor, ein Kai oder eine Schleuse bekommt seine Fahrzeuge nach Fahrplan: entweder eines nach dem anderen in gleichen Abständen oder mehrere zur selben Zeit als Pulk. In Wirklichkeit kommen sie später. Die Demo zeigt, ob das die Wartezeit verlängert oder verkürzt. Beim Fahrplan mit einzelnen Fahrzeugen nützt Verspätung in den gemessenen Einstellungen nicht, sie nimmt ihm das Gleichmaß. Bei großen Pulks kann eine kleine Verspätung helfen, vermutlich weil sie die Fahrzeuge auseinanderzieht. Auch was passiert, wenn nur wenige Fahrzeuge verspätet sind, dafür stärker, lässt sich ausprobieren. Alle Werte sind angenommen, nichts ist an einer echten Anlage gemessen.

[Ausführlich und verständlich erklärt, mit Fachteil](https://sebastianhanisch.net/wenn-verspaetung-bleibt-erklaert.html)
        """
    )
# erklaerseite:einfach:end

with st.expander("So funktioniert die Simulation", expanded=True):
    st.markdown(
        """
1. **Fahrplan:** Fahrplanzeiten im Abstand eines **Takts** (Takt = *m* / Ankunftsrate), zu jeder kommen *m* Fahrzeuge. Die Ankunftsrate ist Last × *c* (Zeiten in **Bedienzeiten**, mittlere Bedienzeit 1), die Tagesmenge bleibt für jedes *m* gleich.
2. **Verspätung:** jedes Fahrzeug kommt unabhängig um eine Zufallszeit später (Mittel *d* Takte, nie negativ); die Ankünfte werden danach nach Zeit sortiert.
3. **Knoten:** *c* Bediener, Bedienzeit Erlang-*k* mit Mittel 1, unendliche Schlange. Die Wartezeit ist Bedienbeginn minus Ankunft.
4. **Kurven:** Mittel über **40 feste Läufe** (Seeds 14100 bis 14139) mit je 6000 Ankünften, die ersten 300 zählen nicht; die Striche an den Punkten sind Standardfehler.

**Warum das so kommt (Deutung, nicht gemessen):** Ein Pulk trifft den Knoten auf einmal, die Hinteren warten. Eine kleine Verspätung zieht ihn auseinander. Eine große Verspätung macht den Ankunftsstrom zufälliger und nimmt dem Fahrplan sein Gleichmaß;
beim Einzelfahrplan gibt es nichts auseinanderzuziehen, er verliert nur sein Gleichmaß.
        """
    )

st.caption("🔗 Die Adresszeile oben spiegelt Ihre aktuelle Konfiguration wider – einfach kopieren, um ein Szenario zu teilen.")

load_permalink_settings()
init_session_state_defaults()

with st.sidebar:
    sidebar_presets()  # Schnellstart oben, das aktive Preset ist hervorgehoben
    st.header("⚙️ Einstellungen")
    st.markdown("**Fahrplan**")
    m = st.select_slider(
        "Fahrzeuge je Fahrplanzeit (Pulkgröße m)", options=C.PULKGROESSEN, key="m_select",
        format_func=lambda x: "1 (Einzelfahrplan)" if x == 1 else str(x), help="1 = ein Fahrzeug je Fahrplanzeit; sonst kommen m Fahrzeuge gleichzeitig, der Takt wird m-mal länger, die Tagesmenge bleibt gleich.")
    st.markdown("**Verspätung**")
    verteilung = st.radio(
        "Verteilung der Verspätung (gleiches Mittel d)", options=C.VERTEILUNGEN, key="verteilung_radio", format_func=lambda v: C.VERTEILUNG_NAMEN[v],
        help="Alle drei sind nie negativ und haben dasselbe Mittel d. Bei 80/20 ist jedes Fahrzeug mit Wahrscheinlichkeit 0,2 (im Mittel jedes fünfte) verspätet, dann im Mittel um 5d; die übrigen sind pünktlich.")
    d = st.select_slider(
        "Mittlere Verspätung d (in Takten)", options=C.D_GRID, key="d_select", format_func=d_text,
        help="Ein Takt ist der Abstand zweier Fahrplanzeiten. d = 0: alle pünktlich.")
    st.markdown("**Knoten**")
    rho_pct = st.slider("Last ρ (%)", *bounds("rho_slider"), step=5, key="rho_slider", format="%d%%", help="Ankunftsrate in Prozent der Bedienrate aller Bediener.")
    c = st.slider("Bediener c", *bounds("c_slider"), key="c_slider", help="Gleiche Bediener mit gemeinsamer Warteschlange.")
    ks = st.select_slider(
        "Streuung der Bedienzeit", options=C.ERLANG_K, key="ks_select",
        format_func=lambda k: "exponentiell (k = 1)" if k == 1 else f"Erlang-{k}", help="Erlang-k mit Mittel 1: k = 1 streut stark, k = 16 fast fest.")
    st.markdown("**Zeitstrahl**")
    seed = st.number_input("Zufalls-Seed des Zeitstrahls", *bounds("seed_input"), key="seed_input", step=1, help="Nur der Zeitstrahl zeigt einen einzelnen Lauf; die Kurven nutzen die 40 festen Seeds.")
    st.button("🎲 Neuen Lauf zeigen", width="stretch", on_click=randomize_seed)

sync_query_params({"m_select": m, "verteilung_radio": verteilung, "d_select": d, "rho_slider": rho_pct, "c_slider": c, "ks_select": ks, "seed_input": int(seed)})

s = Settings(int(m), verteilung, float(d), int(rho_pct), int(c), int(ks), int(seed))
with st.spinner("Rechne 40 Läufe je Kurvenpunkt …"):
    tab = _kurven(s.verteilung, s.rho_pct, s.c, s.ks)
    poisson = _poisson(s.rho_pct, s.c, s.ks)
i = C.D_GRID.index(s.d)
w0, wd = tab[s.m][0], tab[s.m][i]

# --- Ergebnis ------------------------------------------------------------------------------------------------------------------------------

st.markdown("## 🎯 Ergebnis")
m1, m2, m3 = st.columns(3)
# Delta immer als „mein Wert minus Referenz“; die Farbe regelt delta_color="inverse" (Vorzeichen-Falle, DEMO-PLAYBOOK §2).
m1.metric("Wartezeit bei d = 0", f"{de(w0[0])}", delta="Referenz", delta_color="off", help="Mittlere Wartezeit in Bedienzeiten, Mittel über 40 Läufe.")
m2.metric(f"Wartezeit bei d = {d_text(s.d)}", f"{de(wd[0])}", delta=f"{de_vz(wd[0] - w0[0])} gegen d = 0", delta_color="inverse")
m3.metric("Poisson-Bezug", f"{de(poisson[0])}", delta="zufällige Ankünfte", delta_color="off", help="Gleiche Ankunftsrate, gleicher Knoten, aber unabhängige exponentielle Abstände statt Fahrplan.")
st.plotly_chart(build_kurven(tab, poisson[0], s.m, s.d), width="stretch", key="kurven_chart")
st.caption(
    f"Mittlere Wartezeit in Bedienzeiten gegen die mittlere Verspätung, eine Linie je Pulkgröße (Verteilung: {C.VERTEILUNG_NAMEN[s.verteilung]}, Last {s.rho_pct} %, {s.c} Bediener). "
    "Gestrichelt: zufällige Ankünfte (Poisson) bei gleicher Rate. Der rote Ring markiert die Einstellung der Seitenleiste; die Striche sind Standardfehler über 40 Läufe."
)

st.markdown("### ⏱️ Zeitstrahl: vorher und nachher")
zs = zeitstrahl(s)
st.plotly_chart(build_zeitstrahl(zs, s.m), width="stretch", key="zeitstrahl_chart")
st.caption(
    f"Ein Lauf (Seed {s.seed}), die Fahrplanzeiten 20 bis 23 Takte nach dem Start. Oben die Ankünfte nach dem Fahrplan (mittlere Wartezeit der {len(zs['vorher']['a'])} Fahrzeuge im Fenster {de(zs['vorher']['mittel'])}), "
    f"unten dieselben Fahrzeuge mit Verspätung (mittlere Wartezeit der {len(zs['nachher']['a'])} Fahrzeuge im Fenster {de(zs['nachher']['mittel'])}). Farbe: Wartezeit; gleichzeitig ankommende Fahrzeuge stehen übereinander. "
    + ("Das Fenster liegt noch in der Anlaufphase vor den 300 nicht gezählten Fahrzeugen; seine Mittel sind mit den Kurven nicht vergleichbar. " if s.m <= 8 else "")
    + "Ein einzelnes Fenster eines einzelnen Laufs ist kein Befund; die Kurve oben mittelt über 40 Läufe."
)

# --- Draufsicht ----------------------------------------------------------------------------------------------------------------------------

st.markdown("### 🗺️ Draufsicht: Fahrzeuge, Warteschlange, Bediener")
von_zeit = SZ.fenster_von(s.m, s.rho, s.c)
st.caption(
    f"Derselbe Lauf wie der Zeitstrahl (Seed {s.seed}), abgespielt von der Zeit {de(von_zeit, 1)} bis {de(von_zeit + SZ.SZENE_DAUER, 1)} Bedienzeiten, also nach den ersten 300 Fahrzeugen des Fahrplans, die die Kurven nicht zählen. "
    "Links die Fahrzeuge, deren Fahrplanzeit vorbei ist und die noch nicht da sind, in der Mitte die Warteschlange, rechts die Bediener. Oben der Zeitstrahl: jedes Fahrzeug von seiner Fahrplanzeit (Dreieck) zu seiner Ankunft (Punkt). "
    + ("Mit d = 0 sind alle pünktlich; wählen Sie eine Verspätung, dann steht der pünktliche Lauf links neben dem verspäteten. " if s.d <= 0 else "Links der pünktliche Lauf, rechts derselbe mit Verspätung (gleicher Zufalls-Seed). ")
    + "Die Draufsicht rechnet nichts, sie spielt das Protokoll des Laufs ab; Zähler gelten nur für diesen Ausschnitt. Ein Ausschnitt eines Laufs ist kein Befund; die Kurve oben mittelt über 40 Läufe."
)
szene_vorher = SZ.szene_live(s.m, s.verteilung, 0.0, s.rho_pct, s.c, s.ks, s.seed)
felder = [(f"Pünktlich (d = 0), Pulkgröße {s.m}", szene_vorher)]
if s.d > 0:
    felder.append((f"Mit Verspätung d = {d_text(s.d)} Takt ({C.VERTEILUNG_NAMEN[s.verteilung]}), Pulkgröße {s.m}", SZ.szene_live(s.m, s.verteilung, s.d, s.rho_pct, s.c, s.ks, s.seed)))
st.iframe(SZ.seite(felder, dunkles_design()), height="content")

# --- Kernfrage -----------------------------------------------------------------------------------------------------------------------------

st.markdown("## ❓ Kernfrage: Hilft oder schadet diese Verspätung bei diesem Fahrplan?")
kind, text = verdict_wirkung(s.m, s.d, C.VERTEILUNG_NAMEN[s.verteilung], w0, wd, poisson[0])
getattr(st, kind)(text)

st.markdown("---")

# --- Experimente ---------------------------------------------------------------------------------------------------------------------------

st.subheader("🔬 Experiment 1: Wie wirkt die Form der Verspätung bei gleichem Mittel?")
vert_tab = {v: (tab[s.m] if v == s.verteilung else _eine(s.m, v, s.rho_pct, s.c, s.ks)) for v in C.VERTEILUNGEN}
st.plotly_chart(build_verteilungen(vert_tab, poisson[0]), width="stretch", key="verteilung_chart")
kind, text = verdict_vergleich_verteilungen(s.m, s.d, {v: vert_tab[v][i] for v in C.VERTEILUNGEN})
st.caption(f"Pulkgröße {s.m} aus der Seitenleiste, Last {s.rho_pct} %, {s.c} Bediener; die drei Verteilungen haben bei jedem d dasselbe Mittel. Mittel über 40 Läufe.")
getattr(st, kind)(text)

st.subheader("🔬 Experiment 2: Hängt der Nutzen von der Last ab?")
karte = {r: _eine(s.m, s.verteilung, r, s.c, s.ks) for r in C.RHO_KARTE}
st.plotly_chart(build_last(karte), width="stretch", key="last_chart")
kind, text = verdict_last(s.m, karte)
st.caption(f"Pulkgröße {s.m}, Verteilung {C.VERTEILUNG_NAMEN[s.verteilung]}, {s.c} Bediener; die Last der Seitenleiste gilt hier nicht, es werden {', '.join(str(r) for r in C.RHO_KARTE[:-1])} und {C.RHO_KARTE[-1]} % gezeigt. Mittel über 40 Läufe.")
getattr(st, kind)(text)

st.subheader("🔬 Experiment 3: Wie weit macht Verspätung allein den Fahrplan zum Zufall?")
grenz = _eine(1, "exp", s.rho_pct, s.c, s.ks, C.D_GRENZ)
st.plotly_chart(build_grenzwert(grenz, poisson[0]), width="stretch", key="grenz_chart")
kind, text = verdict_grenzwert(grenz, poisson)
st.caption(f"Nur Einzelfahrplan, exponentielle Verspätung bis 64 Takte, Last {s.rho_pct} %, {s.c} Bediener. Pulks sind hier nicht gemessen: Bei großem d dauert der Anlauf länger als die 300 nicht gezählten Ankünfte.")
getattr(st, kind)(text)

st.markdown("---")

# --- Grenzen -------------------------------------------------------------------------------------------------------------------------------

st.subheader("🚧 Wo die Annahmen enden")
st.markdown(
    """
| Annahme | Was passiert, wenn sie verletzt ist | Gemessen? |
|---|---|---|
| **Verspätung nie negativ** (kein Fahrzeug kommt früher) | Frühankunft zieht einen Pulk anders auseinander. | nein |
| **Jedes Fahrzeug verspätet sich unabhängig** | Eine gemeinsame Verspätung eines ganzen Pulks ist nicht gemessen. Verwandt, aber unabhängig je Fahrzeug, ist der 80/20-Fall (Experiment 1): Bei *m* = 8 wartet er im Raster höchstens 12 % kürzer als ohne Verspätung (exponentiell: 44 %; Last 85 %, 2 Bediener). | nein |
| **Die Quelle hängt nicht vom Knoten ab** (Fahrzeuge fahren weiter, egal wie lange sie warten) | Bremst der Knoten seine Quelle (feste Flotte), ändern sich die Zahlen. | nein, nicht Gegenstand dieser Demo |
| **Knoten: gleiche Bediener, FIFO, unendliche Schlange, keine Blockierung** | Bei Vorrang, Prioritäten oder Platzmangel gelten die Zahlen nicht. | nein |
| **Mittelwerte** | Gezeigt wird die mittlere Wartezeit; Schwanz und Verteilung der Wartezeit sind nicht gemessen. | nein |
| **Belegt ist nur** c = 2 Bediener, Erlang-2-Bedienung, Pulkgrößen 1 bis 16, d bis 4 Takte (Einzelfahrplan bis 64) | Die Regler lassen mehr zu (c bis 4, andere Streuung); diese Einstellungen sind nicht in der README belegt. | nur die genannten |
"""
)

st.markdown("---")

with st.expander("📐 Mathematische Formulierung"):
    # erklaerseite:lesehilfe:start (erzeugt von tools/set_demo_explainer.py (Website-Repo) aus tools/content/explainers/wenn-verspaetung-bleibt-erklaert.json, nicht von Hand ändern)
    st.markdown(
        r"""
**Lesehilfe.** Gegeben sind Bedienerzahl $c$, Last $\rho$, Pulkgröße $m$, mittlere Verspätung $d$ in Takten und die Bedienzeiten. Gesucht ist die mittlere Wartezeit $\bar W$ der Ankünfte.

| Symbol | Bedeutung |
|---|---|
| $\lambda$ | Ankunftsrate: Fahrzeuge je mittlerer Bedienzeit |
| $T$ | Takt: Abstand zweier Fahrplanzeiten |
| $p_i$, $D_i$ | Fahrplanzeit und Verspätung des Fahrzeugs $i$ |
| $a_{(i)}$ | Ankunftszeit der $i$-ten Ankunft, aufsteigend sortiert |
| $F_j$ | Zeitpunkt, an dem Bediener $j$ frei wird |
| $W_{(i)}$ | Wartezeit der $i$-ten Ankunft |

[Schritt für Schritt erklärt, mit Herleitung und Literatur](https://sebastianhanisch.net/wenn-verspaetung-bleibt-erklaert.html#fachleute)
        """
    )
    # erklaerseite:lesehilfe:end
    st.markdown(
        r"""
**Gegeben:** Bedienerzahl $c$, Last $\rho$, Pulkgröße $m$, mittlere Verspätung $d$ (in Takten), Bedienzeiten $S_i$ (Erlang-$k$, Mittel 1). **Gesucht:** die mittlere Wartezeit $\bar W$ der Ankünfte.

| Symbol | Bedeutung |
|---|---|
| $\lambda = \rho\,c$ | Ankunftsrate (Fahrzeuge je Bedienzeit) |
| $T = m/\lambda$ | Takt, Abstand der Fahrplanzeiten |
| $p_i = (\lfloor i/m \rfloor + 1)\,T$ | Fahrplanzeit des Fahrzeugs $i = 0, 1, \dots, n-1$ |
| $D_i \ge 0$ | Verspätung, unabhängig; Mittel $d\,T$ |
| $a_{(1)} \le \dots \le a_{(n)}$ | die sortierten Werte $p_i + D_i$ |
| $F_j$ | Zeitpunkt, an dem Bediener $j$ frei wird |

**Verspätung.** Exponentiell: $D_i = -dT \ln(1-U_i)$. Gleichverteilt: $D_i = 2\,dT\,U_i$. 80/20: $D_i = 0$ mit Wahrscheinlichkeit $0{,}8$, sonst exponentiell mit Mittel $5\,dT$; das Mittel ist $0{,}2 \cdot 5\,dT = dT$.

**Knoten (FIFO).** Für die Ankünfte in Reihenfolge: Bediener $j^\ast = \arg\min_j F_j$, Bedienbeginn $B = \max(a_{(i)}, F_{j^\ast})$, Wartezeit $W_{(i)} = B - a_{(i)}$, danach $F_{j^\ast} \leftarrow B + S_{(i)}$. Gezählt wird der Mittelwert $\bar W$ ohne die ersten 300 Ankünfte.

**Keine geschlossene Lösung.** Für einen Fahrplan mit zufälliger Verspätung gibt es hier keine Formel für $\bar W$; die Kurven sind Simulation (40 Läufe, SplitMix64). Geprüft wird die Simulation an anderer Stelle: gegen eine getrennte Ereignissimulation (bitgleich),
gegen von Hand gerechnete Mini-Instanzen und, für zufällige Ankünfte, gegen die Standardformeln der Warteschlangentheorie (Erlang C bei exponentieller Bedienung, Pollaczek-Chintschin bei einem Bediener).

**Literatur.** Die Formeln von Erlang C und Pollaczek-Chintschin stehen z. B. in I. Adan und J. Resing, „Queueing Theory“ (TU Eindhoven, Fassung von 2002): M/M/c in Gl. (5.1) und (5.3), S. 44; M/G/1 in Gl. (7.14) und (7.15), S. 68. Die Aussagen dieser Demo zur
Unpünktlichkeit sind Modellaussagen; sie sind nicht mit veröffentlichten Aussagen verglichen und werden niemandem zugeschrieben.
        """
    )

st.markdown("---")
st.caption(
    "Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – "
    "Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). "
    "Mehr zu den Demos: [Interaktive Demos](https://sebastianhanisch.net/demos.html)."
)
