# gfrp_one_shot.py
# ════════════════════════════════════════════════════════════════
#  GFRP – ONE-SHOT  |  Streamlit Full-Stack  |  FR/EN  |  2026
# ════════════════════════════════════════════════════════════════
import streamlit as st
import pandas as pd
import numpy as np
import pydeck as pdk
from datetime import datetime
import time
import json
import random
from pathlib import Path
import threading
try:
    import streamlit.components.v1 as components
except:
    pass

# --------------------------------------------------
# 1. CONFIG GLOBALE
# --------------------------------------------------
st.set_page_config(
    page_title="GFRP – Global Flood Risk Platform",
    page_icon="🌍",
    layout="wide",
    initial_sidebar_state="expanded"
)

# --------------------------------------------------
# 2. I18n
# --------------------------------------------------
TEXTS = {
    "fr": {
        "title": "🌍 Plateforme Mondiale des Risques d’Inondation (GFRP)",
        "year": "Année",
        "scenario": "Scénario IPCC",
        "water_level": "Niveau d’eau additionnel (m)",
        "temp": "Température additionnelle (°C)",
        "volc": "Indice d’activité volcanique",
        "mig": "Facteur de migration",
        "search": "Rechercher un pays",
        "alerts": "Alertes en temps réel",
        "sect1": "1. Montée des eaux",
        "sect2": "2. Déglaciation",
        "sect3": "3. Volcans",
        "sect4": "4. Migrations",
        "voice_on": "🔊 Voix ON",
        "voice_off": "🔇 Voix OFF",
        "pop_affect": "Population affectée",
        "depl": "Déplacés estimés",
        "recep": "Récepteurs possibles",
        "level": "Niveau",
        "country_nf": "Pays non trouvé",
        "stable": "Situation stable",
        "crit": "CRITIQUE",
        "high": "ÉLEVÉ",
        "med": "MODÉRÉ",
        "low": "FAIBLE"
    },
    "en": {
        "title": "🌍 Global Flood Risk Platform (GFRP)",
        "year": "Year",
        "scenario": "IPCC Scenario",
        "water_level": "Additional water level (m)",
        "temp": "Additional temperature (°C)",
        "volc": "Volcanic activity index",
        "mig": "Migration factor",
        "search": "Search a country",
        "alerts": "Real-time alerts",
        "sect1": "1. Sea-level rise",
        "sect2": "2. Deglaciation",
        "sect3": "3. Volcanoes",
        "sect4": "4. Migrations",
        "voice_on": "🔊 Voice ON",
        "voice_off": "🔇 Voice OFF",
        "pop_affect": "Affected population",
        "depl": "Estimated displaced",
        "recep": "Possible receivers",
        "level": "Level",
        "country_nf": "Country not found",
        "stable": "Stable situation",
        "crit": "CRITICAL",
        "high": "HIGH",
        "med": "MEDIUM",
        "low": "LOW"
    }
}

# --------------------------------------------------
# 3. DONNÉES « BDD »
# --------------------------------------------------
COUNTRIES = {
    "Madagascar": {"pop": 28_000_000, "risk": "high", "coords": [-18.77, 46.87]},
    "Bangladesh": {"pop": 166_000_000, "risk": "very_high", "coords": [23.68, 90.36]},
    "Maldives": {"pop": 540_000, "risk": "critical", "coords": [3.20, 73.22]},
    "Netherlands": {"pop": 17_000_000, "risk": "high", "coords": [52.13, 5.29]},
    "USA": {"pop": 331_000_000, "risk": "medium", "coords": [37.09, -95.71]},
    "France": {"pop": 67_000_000, "risk": "low", "coords": [46.22, 2.21]},
    "Fiji": {"pop": 900_000, "risk": "medium", "coords": [-16.57, 179.41]},
    "Tuvalu": {"pop": 11_000, "risk": "critical", "coords": [-8.52, 179.19]},
    "Kiribati": {"pop": 120_000, "risk": "critical", "coords": [1.85, -157.38]},
    "Nigeria": {"pop": 218_000_000, "risk": "high", "coords": [9.08, 8.68]},
    "Indonesia": {"pop": 273_000_000, "risk": "very_high", "coords": [-2.55, 118.01]},
    "Brazil": {"pop": 215_000_000, "risk": "medium", "coords": [-14.23, -51.92]},
}

RISK_LEVELS = {"critical": 4, "very_high": 3, "high": 2, "medium": 1, "low": 0}
LEVEL_COLORS = {4: "red", 3: "orange", 2: "yellow", 1: "green", 0: "white"}

# --------------------------------------------------
# 4. OUTILS
# --------------------------------------------------
def speak(text, lang):
    """Synthèse vocale (threadée pour ne pas bloquer Streamlit)"""
    if st.session_state.get("voice", True):
        try:
            import pyttsx3
            engine = pyttsx3.init()
            engine.setProperty("rate", 170)
            engine.setProperty("voice", lang)
            threading.Thread(target=lambda: (engine.say(text), engine.runAndWait())).start()
        except Exception:
            # Fallback : Web Speech API via HTML
            components.html(
                f"""
                <script>
                if('speechSynthesis' in window){{
                    const u = new SpeechSynthesisUtterance("{text}");
                    u.lang = "{lang}";
                    u.rate = 0.9;
                    speechSynthesis.speak(u);
                }}
                </script>
                """,
                height=0
            )

def alert_color(level):
    return LEVEL_COLORS.get(level, "white")

def displaced_calc(pop, year, scenario, water):
    """Formule simple : plus d’eau → plus de déplacés"""
    base = pop * 0.05  # 5 % de base
    factor = (year - 2026) / 74
    rise = {"low": 0.38, "medium": 0.68, "high": 0.77}.get(scenario, 0.68) + water
    return int(base * factor * (rise / 0.68))

# --------------------------------------------------
# 5. SESSION STATE
# --------------------------------------------------
if "alerts" not in st.session_state:
    st.session_state.alerts = []
if "voice" not in st.session_state:
    st.session_state.voice = True
if "lang" not in st.session_state:
    st.session_state.lang = "fr"

# --------------------------------------------------
# 6. SIDEBAR
# --------------------------------------------------
with st.sidebar:
    lang = st.session_state.lang
    t = TEXTS[lang]
    st.header("⚙️ " + t["title"])
    lang = st.radio("Langue", ["fr", "en"], horizontal=True)
    st.session_state.lang = lang
    t = TEXTS[lang]  # re-load

    year = st.slider(t["year"], 2026, 2100, 2050)
    scenario = st.selectbox(t["scenario"], ["low", "medium", "high"])
    voice_btn = st.button(t["voice_on"] if not st.session_state.voice else t["voice_off"])
    if voice_btn:
        st.session_state.voice = not st.session_state.voice
        st.rerun()

    st.markdown("---")
    search = st.text_input(t["search"], placeholder="Ex: Madagascar")
    if search and search.lower() not in [c.lower() for c in COUNTRIES]:
        st.warning(t["country_nf"])

# --------------------------------------------------
# 7. ALERTES SIMULÉES
# --------------------------------------------------
def push_alert(country, typ, lvl, msg):
    alert = {
        "time": datetime.now().strftime("%H:%M:%S"),
        "country": country,
        "type": typ,
        "level": lvl,
        "msg": msg,
        "color": alert_color(lvl)
    }
    st.session_state.alerts.append(alert)
    speak(msg, "fr-FR" if st.session_state.lang == "fr" else "en-US")

# Simulation toutes les 10s
if "last_sim" not in st.session_state:
    st.session_state.last_sim = time.time()

if time.time() - st.session_state.last_sim > 10:
    st.session_state.last_sim = time.time()
    c = random.choice(list(COUNTRIES.keys()))
    lvl = random.choice([3, 2, 1])
    typ = random.choice(["cyclone", "inondation", "volcan"])
    msgs = {
        "fr": {
            "cyclone": f"Cyclone actif approchant {c} – vents à 200 km/h",
            "inondation": f"Montée des eaux de 50 cm détectée à {c}",
            "volcan": f"Activité volcanique anormale enregistrée près de {c}"
        },
        "en": {
            "cyclone": f"Active cyclone approaching {c} – winds 200 km/h",
            "inondation": f"50 cm water rise detected at {c}",
            "volcan": f"Abnormal volcanic activity recorded near {c}"
        }
    }
    push_alert(c, typ, lvl, msgs[st.session_state.lang][typ])

# --------------------------------------------------
# 8. AFFICHAGE ALERTES
# --------------------------------------------------
st.header("🔔 " + t["alerts"])
if st.session_state.alerts:
    for a in st.session_state.alerts[-5:]:
        color = a["color"]
        st.markdown(
            f"""
            <div style='padding:8px;border-left:6px solid {color};background:#f0f0f0;'>
            <b>{a["time"]}</b> – <b>{a["country"]}</b> – {a["type"].upper()} – {a["msg"]}
            </div>
            """,
            unsafe_allow_html=True
        )
else:
    st.info(t["stable"])

# --------------------------------------------------
# 9. CARTES INTERACTIVES
# --------------------------------------------------
st.header("🗺️ Cartes interactives")

# Params globaux
water = st.slider(t["water_level"], 0.0, 2.0, 0.5)
temp = st.slider(t["temp"], 0.0, 5.0, 1.5)
volc = st.slider(t["volc"], 0, 10, 5)
migf = st.slider(t["mig"], 0.5, 2.0, 1.0)

# Fonction générique pour Layer
def make_layer(df, color, radius_field, tooltip):
    return pdk.Layer(
        "ScatterplotLayer",
        df,
        get_position=["lon", "lat"],
        get_radius=radius_field,
        get_fill_color=color,
        pickable=True,
    )

# 9.1 Carte Inondations
st.subheader(t["sect1"])
flood_df = pd.DataFrame([
    {"lat": c["coords"][0], "lon": c["coords"][1], "r": 60000 * (water + 0.2) * (RISK_LEVELS.get(c["risk"], 0) + 1)}
    for c in COUNTRIES.values()
])
flood_layer = make_layer(flood_df, [0, 100, 200, 180], "r", "inondation")
view = pdk.ViewState(latitude=10, longitude=10, zoom=1.5, pitch=0)
st.pydeck_chart(pdk.Deck(layers=[flood_layer], initial_view_state=view, tooltip={"text": "Zone inondable simulée"}))

# 9.2 Carte Déglaciation
st.subheader(t["sect2"])
ice_df = pd.DataFrame([
    {"lat": np.random.uniform(60, 90), "lon": np.random.uniform(-180, 180), "r": 40000 * (5 - temp) / 5}
    for _ in range(300)
])
ice_layer = make_layer(ice_df, [255, 255, 255, 200], "r", "glace")
st.pydeck_chart(pdk.Deck(layers=[ice_layer], initial_view_state=view, tooltip={"text": "Fonte simulée"}))

# 9.3 Carte Volcans
st.subheader(t["sect3"])
volc_df = pd.DataFrame([
    {"lat": np.random.uniform(-60, 60), "lon": np.random.uniform(-180, 180), "r": 50000 * volc / 10}
    for _ in range(150)
])
volc_layer = make_layer(volc_df, [255, 0, 0, 180], "r", "volcan")
st.pydeck_chart(pdk.Deck(layers=[volc_layer], initial_view_state=view, tooltip={"text": "Activité volcanique"}))

# 9.4 Carte Migrations (ArcLayer)
st.subheader(t["sect4"])
arc_df = pd.DataFrame([
    {
        "source_lon": COUNTRIES[c1]["coords"][1],
        "source_lat": COUNTRIES[c1]["coords"][0],
        "target_lon": COUNTRIES[c2]["coords"][1],
        "target_lat": COUNTRIES[c2]["coords"][0],
    }
    for c1, c2 in zip(random.choices(list(COUNTRIES.keys()), k=80), random.choices(list(COUNTRIES.keys()), k=80))
    if c1 != c2
])
arc_layer = pdk.Layer(
    "ArcLayer",
    arc_df,
    get_source_position=["source_lon", "source_lat"],
    get_target_position=["target_lon", "target_lat"],
    get_source_color=[255, 200, 0],
    get_target_color=[200, 0, 0],
    get_width=2 * migf,
    pickable=True,
)
st.pydeck_chart(pdk.Deck(layers=[arc_layer], initial_view_state=view, tooltip={"text": "Route migratoire"}))

# --------------------------------------------------
# 10. DÉTAILS PAR PAYS (si recherche)
# --------------------------------------------------
if search:
    found = {k: v for k, v in COUNTRIES.items() if search.lower() in k.lower()}
    if found:
        country = list(found.keys())[0]
        data = found[country]
        st.subheader(f"📍 {country}")
        col1, col2 = st.columns(2)
        with col1:
            st.metric(t["pop_affect"], f"{data['pop']:,}")
            depl = displaced_calc(data["pop"], year, scenario, water)
            st.metric(t["depl"], f"{depl:,}")
        with col2:
            lvl = RISK_LEVELS.get(data["risk"], 0)
            st.metric(t["level"], t[data["risk"]], delta_color="inverse")
            st.markdown(f"[**Couleur d’alerte :** <span style='color:{alert_color(lvl)}'>●</span>]", unsafe_allow_html=True)
    else:
        st.warning(t["country_nf"])

# --------------------------------------------------
# 11. FOOTER
# --------------------------------------------------
st.markdown("---")
st.caption("GFRP © 2026 – Simulation open-source à des fins éducatives et humanitaires.")