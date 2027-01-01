import io
import os
import base64
import pandas as pd
import numpy as np
import pydeck as pdk
import streamlit as st
from datetime import datetime
from streamlit_geolocation import streamlit_geolocation
from core.analysis import calcular_indicadors_resum, filtrar_periode
from core.connectors import (
    extreure_data_hora_clip,
    extreure_ubicacio_clip,
    convertir_local_a_utc,
    normalitzar_nom_catala,
    obtenir_gbif_taxon_key,
    identificar_especie_ia,
    geolocalitzar_ubicacio,
    classificar_origen_i_migracio,
    obtenir_info_taxon_uicn,
    analitzar_entorn_osm,
    avaluar_qualitat_prova,
    analitzar_coetanietat,
    analitzar_evolucio_i_canvis,
    importar_i_fusionar_externs,
    generar_alertes_avançades,
    predir_activitat_fauna,
    convertir_a_darwin_core,
    connectar_google_sheets,
    carregar_dades_globals,
    desar_dades_globals,
    descobrir_biodiversitat_local,
    obtenir_meteo_horaria,
    interpretar_codi_wmo,
    calcular_astronomia,
    obtenir_observacions_mapa,
    prefiltrar_cascada_edge,
    generar_espectrograma_base64,
    verificar_normativa_per_data,
    convertir_a_camtrap_dp,
    obtenir_altitud_i_habitat,
    obtenir_qualitat_aire_utc,
    avaluar_pressions_i_llindars,
    analitzar_terreny_satelit,
    avaluar_agents_externs_i_aire,
    generar_sintesi_i_alertes_correlacio,
    cercar_literatura_cientifica,
    avaluar_emergencia_sanitaria_i_risc,
    homogeneitzar_i_enriquir_csv_extern
)

ruta_logo = "assets/logo_bioguardia.png" if os.path.exists("assets/logo_bioguardia.png") else ("logo_bioguardia.png" if os.path.exists("logo_bioguardia.png") else "🌿")

st.set_page_config(page_title="BioGuardia Catalunya", page_icon=ruta_logo, layout="wide", initial_sidebar_state="collapsed")

svg_ns = "http://www." + "w3.org" + "/2000/svg"

st.markdown(f"""
<style>
    .stApp {{ background-color: #f8fafc; }}
    section[data-testid="stSidebar"] {{ display: none; }}

    .hero-box {{
        background: linear-gradient(135deg, #064e3b 0%, #0f766e 100%);
        padding: 1.4rem 1.8rem;
        border-radius: 14px;
        color: white;
        margin-bottom: 1.2rem;
        box-shadow: 0 8px 20px rgba(6, 78, 59, 0.16);
    }}
    .hero-box h1 {{ color: #ffffff !important; margin: 0; font-size: 1.85rem; letter-spacing: -0.02em; }}
    .hero-box p {{ color: #d1fae5; margin: 0.4rem 0 0 0; font-size: 0.96rem; }}

    div[data-testid="stColumn"] div.stButton > button {{
        display: flex !important;
        flex-direction: column !important;
        align-items: flex-start !important;
        justify-content: flex-start !important;
        height: auto !important;
        min-height: 120px !important;
        padding: 15px 18px !important;
        border-radius: 12px !important;
        border: 1px solid #cbd5e1 !important;
        border-top: 4px solid #0d9488 !important;
        background-color: #ffffff !important;
        color: #1e293b !important;
        box-shadow: 0 2px 6px rgba(0,0,0,0.04) !important;
    }}
    div[data-testid="stColumn"] div.stButton > button:hover {{
        background-color: #ecfdf5 !important;
        border-color: #0d9488 !important;
        transform: translateY(-2px);
    }}
    div[data-testid="stColumn"] div.stButton > button[kind="primary"] {{
        background-color: #ecfdf5 !important;
        border: 2px solid #0d9488 !important;
        border-top: 5px solid #064e3b !important;
        color: #064e3b !important;
    }}
    div[data-testid="stColumn"] div.stButton > button div[data-testid="stMarkdownContainer"] {{
        width: 100% !important;
        text-align: left !important;
    }}
    div[data-testid="stColumn"] div.stButton > button p {{
        display: block !important;
        white-space: normal !important;
        text-align: left !important;
        line-height: 1.45 !important;
        margin: 0 !important;
    }}
    div[data-testid="stColumn"] div.stButton > button p:first-child {{
        display: flex !important;
        align-items: center !important;
        gap: 10px !important;
        margin-bottom: 8px !important;
        font-size: 1.02rem !important;
        color: #064e3b !important;
    }}

    /* Icones vectorials per a les 3 targetes-botó */
    div[data-testid="stColumn"] div.stButton > button p:first-child::before {{
        content: "";
        display: inline-block;
        width: 30px;
        height: 30px;
        min-width: 30px;
        border-radius: 8px;
        background-color: #e6f4ef;
        background-repeat: no-repeat;
        background-position: center;
        background-size: 17px 17px;
    }}
    div[data-testid="stColumn"]:nth-of-type(1) div.stButton > button p:first-child::before {{
        background-image: url("data:image/svg+xml,%3Csvg xmlns='{svg_ns}' viewBox='0 0 24 24' fill='none' stroke='%23064e3b' stroke-width='2.2' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4'/%3E%3Cpolyline points='17 8 12 3 7 8'/%3E%3Cline x1='12' y1='3' x2='12' y2='15'/%3E%3C/svg%3E");
    }}
    div[data-testid="stColumn"]:nth-of-type(2) div.stButton > button p:first-child::before {{
        background-image: url("data:image/svg+xml,%3Csvg xmlns='{svg_ns}' viewBox='0 0 24 24' fill='none' stroke='%23064e3b' stroke-width='2.2' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpolygon points='3 6 9 3 15 6 21 3 21 18 15 21 9 18 3 21'/%3E%3Cline x1='9' y1='3' x2='9' y2='18'/%3E%3Cline x1='15' y1='6' x2='15' y2='21'/%3E%3C/svg%3E");
    }}
    div[data-testid="stColumn"]:nth-of-type(3) div.stButton > button p:first-child::before {{
        background-image: url("data:image/svg+xml,%3Csvg xmlns='{svg_ns}' viewBox='0 0 24 24' fill='none' stroke='%23064e3b' stroke-width='2.2' stroke-linecap='round' stroke-linejoin='round'%3E%3Crect x='4' y='4' width='16' height='16' rx='2'/%3E%3Crect x='9' y='9' width='6' height='6'/%3E%3Cpath d='M15 2v2M15 20v2M2 15h2M2 9h2M20 15h2M20 9h2M9 2v2M9 20v2'/%3E%3C/svg%3E");
    }}
    div[data-testid="stColumn"] div.stButton > button[kind="primary"] p:first-child::before {{
        background-color: #064e3b;
    }}
    div[data-testid="stColumn"]:nth-of-type(1) div.stButton > button[kind="primary"] p:first-child::before {{
        background-image: url("data:image/svg+xml,%3Csvg xmlns='{svg_ns}' viewBox='0 0 24 24' fill='none' stroke='%23ffffff' stroke-width='2.2' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4'/%3E%3Cpolyline points='17 8 12 3 7 8'/%3E%3Cline x1='12' y1='3' x2='12' y2='15'/%3E%3C/svg%3E");
    }}
    div[data-testid="stColumn"]:nth-of-type(2) div.stButton > button[kind="primary"] p:first-child::before {{
        background-image: url("data:image/svg+xml,%3Csvg xmlns='{svg_ns}' viewBox='0 0 24 24' fill='none' stroke='%23ffffff' stroke-width='2.2' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpolygon points='3 6 9 3 15 6 21 3 21 18 15 21 9 18 3 21'/%3E%3Cline x1='9' y1='3' x2='9' y2='18'/%3E%3Cline x1='15' y1='6' x2='15' y2='21'/%3E%3C/svg%3E");
    }}
    div[data-testid="stColumn"]:nth-of-type(3) div.stButton > button[kind="primary"] p:first-child::before {{
        background-image: url("data:image/svg+xml,%3Csvg xmlns='{svg_ns}' viewBox='0 0 24 24' fill='none' stroke='%23ffffff' stroke-width='2.2' stroke-linecap='round' stroke-linejoin='round'%3E%3Crect x='4' y='4' width='16' height='16' rx='2'/%3E%3Crect x='9' y='9' width='6' height='6'/%3E%3Cpath d='M15 2v2M15 20v2M2 15h2M2 9h2M20 15h2M20 9h2M9 2v2M9 20v2'/%3E%3C/svg%3E");
    }}

    div[data-testid="stMetric"] {{
        background-color: #ffffff;
        border: 1px solid #e2e8f0;
        padding: 14px 18px;
        border-radius: 12px;
        border-left: 5px solid #0d9488;
        box-shadow: 0 2px 6px rgba(0,0,0,0.04);
    }}
    div[data-testid="stMetricValue"] {{ color: #064e3b; font-weight: 700; }}

    section[data-testid="stFileUploaderDropzone"] {{
        background-color: #f0fdfa;
        border: 2px dashed #0d9488;
        border-radius: 12px;
    }}
</style>
""", unsafe_allow_html=True)

def titol_amb_icona(nom_icona, text, nivell="h3"):
    paths = {
        "mapa": "<polygon points='3 6 9 3 15 6 21 3 21 18 15 21 9 18 3 21'/><line x1='9' y1='3' x2='9' y2='18'/><line x1='15' y1='6' x2='15' y2='21'/>",
        "grafica": "<line x1='18' y1='20' x2='18' y2='10'/><line x1='12' y1='20' x2='12' y2='4'/><line x1='6' y1='20' x2='6' y2='14'/>",
        "xip": "<rect x='4' y='4' width='16' height='16' rx='2'/><rect x='9' y='9' width='6' height='6'/><path d='M15 2v2M15 20v2M2 15h2M2 9h2M20 15h2M20 9h2M9 2v2M9 20v2'/>",
        "filtre": "<polygon points='22 3 2 3 10 12.46 10 19 14 21 14 12.46 22 3'/>",
        "adn": "<path d='M2 15c6.667-6 13.333 0 20-6'/><path d='M9 22c1.798-1.998 2.518-3.995 2.807-5.993'/><path d='M15 2c-1.798 1.998-2.518 3.995-2.807 5.993'/>",
        "clima": "<path d='M17.5 19H9a7 7 0 1 1 6.71-9h1.79a4.5 4.5 0 1 1 0 9Z'/>",
        "radar": "<circle cx='12' cy='12' r='10'/><circle cx='12' cy='12' r='6'/><circle cx='12' cy='12' r='2'/>",
        "export": "<path d='M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4'/><polyline points='7 10 12 15 17 10'/><line x1='12' y1='15' x2='12' y2='3'/>",
        "balanca": "<path d='m16 16 3-8 3 8c-.87.65-1.92 1-3 1s-2.13-.35-3-1Z'/><path d='m2 16 3-8 3 8c-.87.65-1.92 1-3 1s-2.13-.35-3-1Z'/><path d='M7 21h10'/><path d='M12 3v18'/><path d='M3 7h2c2 0 5-1 7-2 2 1 5 2 7 2h2'/>"
    }
    svg = f"<svg xmlns='{svg_ns}' width='22' height='22' viewBox='0 0 24 24' fill='none' stroke='#0f766e' stroke-width='2.2' stroke-linecap='round' stroke-linejoin='round' style='flex-shrink:0;'>{paths.get(nom_icona, '')}</svg>"
    st.markdown(f"<{nivell} style='display:flex; align-items:center; gap:10px; color:#064e3b; margin-top:0.5rem;'>{svg}<span>{text}</span></{nivell}>", unsafe_allow_html=True)

logo_html = ""
if ruta_logo != "🌿" and os.path.exists(ruta_logo):
    with open(ruta_logo, "rb") as f_logo:
        b64_logo = base64.b64encode(f_logo.read()).decode("utf-8")
    logo_html = f'<img src="data:image/png;base64,{b64_logo}" style="width:76px; height:76px; border-radius:50%; background:#ffffff; padding:4px; box-shadow:0 4px 10px rgba(0,0,0,0.18); flex-shrink:0;">'

st.markdown(f"""
<div class="hero-box" style="display:flex; align-items:center; gap:18px;">
    {logo_html}
    <div>
        <h1>BioGuardia Catalunya · Xarxa Intel·ligent de Biodiversitat</h1>
        <p>Anàlisi multimodal (Visió Òptica, IR i Tèrmica, Bioacústica terrestre i submarina, Ultrasons, eDNA i Telemetria), Satèl·lit, UTC i Darwin Core.</p>
    </div>
</div>
""", unsafe_allow_html=True)

os.makedirs("data/registre_global", exist_ok=True)

RUTA_LOCAL = "data/registre_global/registre_global_catalunya.csv"

COLUMNES = [
    "fotograma", "validacio", "visibilitat", "qualitat_prova", "estacio", "lat", "lon",
    "altitud_m", "entorn_osm", "estat_terreny_sat", "data_utc", "hora_utc", "especie",
    "nom_cientific", "gbif_key", "grup_taxonomic", "estat_uicn", "individu_id", "freq_khz",
    "trets_biologics", "accio", "agrupacio", "edat_sexe", "estat_sanitari", "benestar_animal", "estat_ecologic",
    "fenologia", "sensor", "confianca_ia", "franja_llum", "temp_c", "humitat_%", "pluja_mm",
    "vent_kmh", "pressio_hpa", "fenomen_meteo", "lluna_%", "qualitat_aire", "sol_radiacio",
    "agents_externs", "pressions_regulacio", "llindar_ambiental", "notes"
]

CONFIG_TAULA = {
    "fotograma": st.column_config.ImageColumn("Fotograma", help="Captura anonimitzada (RGPD) o ona sonora/senyal"),
    "data_utc": st.column_config.TextColumn("Data (UTC)"),
    "hora_utc": st.column_config.TextColumn("Hora (UTC)"),
    "temp_c": st.column_config.TextColumn("Temp (°C)"),
    "humitat_%": st.column_config.TextColumn("Humitat (%)"),
    "pluja_mm": st.column_config.TextColumn("Pluja (mm)"),
    "vent_kmh": st.column_config.TextColumn("Vent (km/h)"),
    "pressio_hpa": st.column_config.TextColumn("Pressió (hPa)"),
    "lluna_%": st.column_config.TextColumn("Lluna (%)")
}

if "estacio_auto" not in st.session_state:
    st.session_state.estacio_auto = ""
if "lat_auto" not in st.session_state:
    st.session_state.lat_auto = None
if "lon_auto" not in st.session_state:
    st.session_state.lon_auto = None
if "ultim_lot" not in st.session_state:
    st.session_state.ultim_lot = None
if "avisos_meteo" not in st.session_state:
    st.session_state.avisos_meteo = list()
if "soroll_descartat" not in st.session_state:
    st.session_state.soroll_descartat = 0

def netejar_valor(val):
    if val is None or str(val).strip().casefold() in (
        "null", "none", "", "n/d", "sense data", "sense hora", "sense ubicació"
    ):
        return None
    return str(val).strip()

def calcular_estacio_i_dia(data_str):
    try:
        dt = datetime.strptime(str(data_str), "%Y-%m-%d")
        dies_cat = ["Dilluns", "Dimarts", "Dimecres", "Dijous", "Divendres", "Dissabte", "Diumenge"]
        dia_nom = dies_cat[dt.weekday()]
        tipus_dia = "Cap de setmana" if dt.weekday() >= 5 else "Entre setmana"
        mes_dia = (dt.month, dt.day)
        if (3, 20) <= mes_dia < (6, 21):
            estacio_any = "🌸 Primavera"
        elif (6, 21) <= mes_dia < (9, 23):
            estacio_any = "☀️ Estiu"
        elif (9, 23) <= mes_dia < (12, 21):
            estacio_any = "🍂 Tardor"
        else:
            estacio_any = "❄️ Hivern"
        return estacio_any, dia_nom, tipus_dia
    except Exception:
        return "Desconeguda", "Desconegut", "Desconegut"

def enriquir_i_desar(deteccio, lat_def, lon_def, nom_est_def, data_fitxer, hora_fitxer, sensor_etiqueta, fus_horari, mode_online, visibilitat_defecte="🌐 Compartit (Xarxa Comuna)"):
    nom_comu_brut = deteccio.get("nom_comu", "Desconeguda")
    nom_cien = deteccio.get("nom_cientific", "Indeterminat")
    nom_comu = normalitzar_nom_catala(nom_comu_brut, nom_cien)
    gbif_key = obtenir_gbif_taxon_key(nom_cien, mode_online=mode_online)

    conf = deteccio.get("confianca", "Mitjana")
    accio = deteccio.get("accio", "No especificada")
    agrupacio = deteccio.get("agrupacio", "Indeterminat")
    edat_sexe = deteccio.get("edat_sexe", "Indeterminat")
    estat_sanitari = deteccio.get("estat_sanitari", "✅ Sa / Normal")
    benestar = deteccio.get("benestar_animal") or "😌 Conducta natural / Relaxat"
    individu_id = deteccio.get("individu_id") or "Sense ID"
    freq_khz = deteccio.get("freq_khz") or "N/D"
    trets_bio = deteccio.get("trets_biologics") or "Condició òptima | Sense interacció"
    notes = deteccio.get("notes", "")
    fotograma = deteccio.get("fotograma", "")
    es_persona = bool(deteccio.get("persona_detectada", False))

    if es_persona:
        notes = "🛡️ [RGPD: Persona difuminada automàticament] " + notes

    data_bruta = deteccio.get("data") or data_fitxer
    hora_bruta = deteccio.get("hora") or hora_fitxer
    if data_bruta and hora_bruta:
        data_utc, hora_utc = convertir_local_a_utc(data_bruta, hora_bruta, fus_horari)
    else:
        data_utc = data_bruta or "Sense data"
        hora_utc = hora_bruta or "Sense hora"

    ubicacio_ia = deteccio.get("ubicacio")
    nom_estacio_final = ubicacio_ia if ubicacio_ia else (nom_est_def if nom_est_def else "Sense ubicació")

    if lat_def is not None and lon_def is not None:
        lat_final, lon_final = lat_def, lon_def
    elif ubicacio_ia:
        lat_final, lon_final = geolocalitzar_ubicacio(ubicacio_ia, None, None, mode_online=mode_online)
    else:
        lat_final, lon_final = None, None

    altitud_m, entorn_osm = obtenir_altitud_i_habitat(lat_final, lon_final, mode_online=mode_online)

    clau_terreny = f"{round(lat_final, 4)}_{round(lon_final, 4)}_{data_utc}" if (lat_final is not None and lon_final is not None) else None
    if clau_terreny:
        if "cache_terreny" not in st.session_state:
            st.session_state.cache_terreny = {}
        if clau_terreny not in st.session_state.cache_terreny:
            st.session_state.cache_terreny[clau_terreny] = analitzar_terreny_satelit(lat_final, lon_final, data_utc_str=data_utc, mode_online=mode_online)
        estat_terreny_sat, _ = st.session_state.cache_terreny[clau_terreny]
    else:
        estat_terreny_sat = "⚪ Sense coordenades per a satèl·lit"

    mes_captura = int(data_utc.split("-")[1]) if "-" in str(data_utc) else None
    cataleg_local = descobrir_biodiversitat_local(lat_final or 41.8, lon_final or 1.5, mode_online=mode_online)
    estat_eco, feno = classificar_origen_i_migracio(nom_cien, lat_final or 41.8, lon_final or 1.5, cataleg_local, mes_actual=mes_captura, mode_online=mode_online)

    norm_data = verificar_normativa_per_data(nom_cien, lat_final or 41.8, lon_final or 1.5, data_utc_str=data_utc, mode_online=mode_online)
    if norm_data and "Autòctona" in estat_eco:
        estat_eco = norm_data

    grup_tax, estat_uicn = obtenir_info_taxon_uicn(nom_cien, mode_online=mode_online)

    es_audio = any(k in sensor_etiqueta for k in ("Ecosó", "Ultrasons", "Hidròfon", "Radiofreqüència", "Bioacústica")) or ("acústica" in notes.lower() and "visual" not in notes.lower())
    qualitat = avaluar_qualitat_prova(
        conf,
        te_data=(data_utc != "Sense data"),
        te_ubicacio=(lat_final is not None or nom_estacio_final != "Sense ubicació"),
        es_audio=es_audio
    )

    temp, hum, pluja, vent, pressio, fenomen_m = "N/D", "N/D", "N/D", "N/D", "N/D", "N/D"
    if mode_online and lat_final is not None and lon_final is not None and data_utc != "Sense data" and ":" in str(hora_utc):
        hora_num = int(str(hora_utc).split(":")[0])
        df_meteo, _ = obtenir_meteo_horaria(lat_final, lon_final, data_utc_str=data_utc, mode_online=mode_online)
        if df_meteo is not None and hora_num in df_meteo.index:
            m = df_meteo.loc[hora_num]
            temp = m["temperature_2m"]
            hum = m["relative_humidity_2m"]
            pluja = m["precipitation"]
            vent = m["wind_speed_10m"]
            pressio = m.get("surface_pressure", "N/D")
            fenomen_m = interpretar_codi_wmo(m.get("weather_code"), m.get("visibility"))

    if lat_final is not None and lon_final is not None and data_utc != "Sense data" and ":" in str(hora_utc):
        astro = calcular_astronomia(lat_final, lon_final, f"{data_utc} {hora_utc}:00")
        lluna_pct = astro["lluna_il_luminacio_%"]
        franja_llum = deteccio.get("franja_llum") or astro["estat_llum_solar"]
    else:
        lluna_pct = "N/D"
        franja_llum = deteccio.get("franja_llum") or "Sense dades horàries"

    qualitat_aire, estat_aire = obtenir_qualitat_aire_utc(lat_final, lon_final, data_utc_str=data_utc, hora_utc_str=hora_utc, mode_online=mode_online)
    agents_ext, sol_rad = avaluar_agents_externs_i_aire(lat_final, lon_final, notes_ia=notes, data_utc_str=data_utc, hora_utc_str=hora_utc, mode_online=mode_online)
    pressions_reg, llindar_amb = avaluar_pressions_i_llindars(nom_cien, grup_tax, entorn_osm, data_utc, temp, hum, estat_uicn, estat_aire)

    fila = pd.DataFrame([{
        "fotograma": fotograma,
        "validacio": "⏳ Pendent",
        "visibilitat": visibilitat_defecte,
        "qualitat_prova": qualitat,
        "estacio": nom_estacio_final,
        "lat": round(lat_final, 5) if lat_final is not None else "N/D",
        "lon": round(lon_final, 5) if lon_final is not None else "N/D",
        "altitud_m": altitud_m,
        "entorn_osm": entorn_osm,
        "estat_terreny_sat": estat_terreny_sat,
        "data_utc": data_utc,
        "hora_utc": hora_utc,
        "especie": nom_comu,
        "nom_cientific": nom_cien,
        "gbif_key": gbif_key,
        "grup_taxonomic": grup_tax,
        "estat_uicn": estat_uicn,
        "individu_id": individu_id,
        "freq_khz": freq_khz,
        "trets_biologics": trets_bio,
        "accio": accio,
        "agrupacio": agrupacio,
        "edat_sexe": edat_sexe,
        "estat_sanitari": estat_sanitari,
        "benestar_animal": benestar,
        "estat_ecologic": estat_eco,
        "fenologia": feno,
        "sensor": sensor_etiqueta,
        "confianca_ia": conf,
        "franja_llum": franja_llum,
        "temp_c": temp,
        "humitat_%": hum,
        "pluja_mm": pluja,
        "vent_kmh": vent,
        "pressio_hpa": pressio,
        "fenomen_meteo": fenomen_m,
        "lluna_%": lluna_pct,
        "qualitat_aire": qualitat_aire,
        "sol_radiacio": sol_rad,
        "agents_externs": agents_ext,
        "pressions_regulacio": pressions_reg,
        "llindar_ambiental": llindar_amb,
        "notes": notes
    }])

    if visibilitat_defecte.startswith("🌐"):
        desar_dades_globals(fila, RUTA_LOCAL, COLUMNES, mode_online=mode_online)
    else:
        if "registres_privats" not in st.session_state:
            st.session_state.registres_privats = pd.DataFrame(columns=COLUMNES)
        st.session_state.registres_privats = pd.concat([st.session_state.registres_privats, fila], ignore_index=True)

    return fila

if "seccio_activa" not in st.session_state:
    st.session_state.seccio_activa = "entrada"
if "sense_ubicacio_pendent" not in st.session_state:
    st.session_state.sense_ubicacio_pendent = False

# Navegació unificada en 3 targetes-botó
nav1, nav2, nav3 = st.columns(3)
with nav1:
    if st.button(
        " **1. ENTRADA DE DADES**\n\nPuja vídeos, fotos, àudios, radiofreqüència o taules per a l'anàlisi multimodal.",
        use_container_width=True,
        type="primary" if st.session_state.seccio_activa == "entrada" else "secondary",
        key="nav_btn_1"
    ):
        st.session_state.seccio_activa = "entrada"
        st.rerun()

with nav2:
    if st.button(
        " **2. ANÀLISI I RESULTATS**\n\nExplora el mapa territorial, indicadors ecològics, alertes, validació i exportació.",
        use_container_width=True,
        type="primary" if st.session_state.seccio_activa == "analisi" else "secondary",
        key="nav_btn_2"
    ):
        st.session_state.seccio_activa = "analisi"
        st.rerun()

with nav3:
    if st.button(
        " **3. AVALUACIÓ CIENTÍFICA ML**\n\nConsulta la comparativa de rendiment entre la IA multimodal i els models locals.",
        use_container_width=True,
        type="primary" if st.session_state.seccio_activa == "avaluacio" else "secondary",
        key="nav_btn_3"
    ):
        st.session_state.seccio_activa = "avaluacio"
        st.rerun()

st.divider()

# Valors per defecte globals (per si s'entra directament a la Secció 2 o 3)
mode_online = True
mode_cascada = False
visibilitat_defecte = "🌐 Compartit (Xarxa oberta)"
nom_estacio = st.session_state.estacio_auto
lat = st.session_state.lat_auto
lon = st.session_state.lon_auto
radi_mapa = 5

if st.session_state.seccio_activa == "entrada":
    clips_camera = st.file_uploader(
        "Arrossega aquí vídeos, fotos, àudios, registres de radiofreqüència o taules de dades:",
        accept_multiple_files=True,
        key="uploader_principal"
    )
    
    if clips_camera:
        with st.container(border=True):
            c_opt1, c_opt2 = st.columns(2)
            with c_opt1:
                mode_execucio = st.radio(
                    "Mode de processament:",
                    options=[
                        "🌐 Complet (IA + Clima + Mapes)",
                        "⚡ Ràpid (Només clips amb moviment)",
                        "📴 Sense internet (Local bàsic)"
                    ],
                    index=0
                )
            with c_opt2:
                visibilitat_defecte = st.radio(
                    "Privacitat d'aquestes cites:",
                    options=[
                        "🌐 Compartit (Xarxa oberta)",
                        "🔒 Privat (Només per a mi)"
                    ],
                    index=0,
                    horizontal=True
                )

        mode_online = not mode_execucio.startswith("📴")
        mode_cascada = mode_execucio.startswith("⚡")

        if st.button(f"🚀 Processar {len(clips_camera)} arxiu(s)", type="primary", key="btn_processar_tot"):
            barra = st.progress(0)
            resultats_lot = list()
            st.session_state.avisos_meteo = list()
            st.session_state.soroll_descartat = 0
            st.session_state.sense_ubicacio_pendent = False

            for idx, clip in enumerate(clips_camera):
                ext_fitxer = os.path.splitext(clip.name)[1].lower()
                if ext_fitxer in (".csv", ".xlsx"):
                    with st.spinner(f"Homogeneïtzant i enriquint taula `{clip.name}`..."):
                        df_ext = pd.read_csv(clip) if ext_fitxer == ".csv" else pd.read_excel(clip)
                        df_enr = homogeneitzar_i_enriquir_csv_extern(df_ext, COLUMNES, mode_online=mode_online)
                        desar_dades_globals(df_enr, RUTA_LOCAL, COLUMNES, mode_online=mode_online)
                        st.success(f"✅ Taula `{clip.name}` ({len(df_enr)} files) integrada!")
                    barra.progress((idx + 1) / len(clips_camera))
                    continue
                elif ext_fitxer in (".wav", ".mp3", ".ogg", ".flac"):
                    tipus_sensor = "🎙️ Bioacústica / Àudio (Detecció automàtica)"
                else:
                    tipus_sensor = "📷 Càmera / Sensor visual (Detecció automàtica)"

                with st.spinner(f"Analitzant {idx + 1}/{len(clips_camera)}: `{clip.name}`..."):
                    try:
                        data_fitxer, hora_fitxer = extreure_data_hora_clip(clip.name)
                        ubicacio_fitxer = extreure_ubicacio_clip(clip.name)
                        sensor_etiqueta = f"{tipus_sensor} ({'IA' if mode_online else 'Edge Offline'})"

                        if mode_cascada:
                            passa_filtre, motiu_edge = prefiltrar_cascada_edge(clip.getvalue(), clip.type)
                            if not passa_filtre:
                                st.session_state.soroll_descartat += 1
                                barra.progress((idx + 1) / len(clips_camera))
                                continue

                        llista_deteccions = identificar_especie_ia(
                            clip.getvalue(),
                            clip.type,
                            nom_arxiu=clip.name,
                            mode_online=mode_online,
                            tipus_sensor=tipus_sensor
                        )
                        if clip.type.startswith("audio"):
                            esp_img = generar_espectrograma_base64(clip.getvalue())
                            for det in llista_deteccions:
                                det["fotograma"] = esp_img

                        for det in llista_deteccions:
                            if det.get("es_soroll") is True:
                                st.session_state.soroll_descartat += 1
                                continue

                            lat_deteccio, lon_deteccio = lat, lon
                            if not netejar_valor(det.get("data")) and data_fitxer:
                                det["data"] = data_fitxer
                            if not netejar_valor(det.get("hora")) and hora_fitxer:
                                det["hora"] = hora_fitxer
                            if not netejar_valor(det.get("ubicacio")) and ubicacio_fitxer:
                                det["ubicacio"] = ubicacio_fitxer
                                lat_deteccio, lon_deteccio = geolocalitzar_ubicacio(
                                    ubicacio_fitxer,
                                    lat,
                                    lon,
                                    mode_online=mode_online
                                )

                            fila = enriquir_i_desar(
                                det,
                                lat_deteccio,
                                lon_deteccio,
                                nom_estacio,
                                data_fitxer,
                                hora_fitxer,
                                sensor_etiqueta,
                                "Europe/Madrid",
                                mode_online=mode_online,
                                visibilitat_defecte=visibilitat_defecte
                            )
                            resultats_lot.append(fila)

                    except Exception as e:
                        st.error(f"❌ Error processant `{clip.name}`: {e}")

                barra.progress((idx + 1) / len(clips_camera))

            if resultats_lot:
                df_lot = pd.concat(resultats_lot, ignore_index=True)
                df_lot = analitzar_coetanietat(df_lot)
                st.session_state.ultim_lot = df_lot

                coords_valides = df_lot[df_lot["lat"] != "N/D"]
                if not coords_valides.empty:
                    st.session_state.estacio_auto = str(coords_valides.iloc[0]["estacio"])
                    st.session_state.lat_auto = float(coords_valides.iloc[0]["lat"])
                    st.session_state.lon_auto = float(coords_valides.iloc[0]["lon"])
                    st.session_state.sense_ubicacio_pendent = False
                else:
                    st.session_state.sense_ubicacio_pendent = True

                st.rerun()
            elif st.session_state.soroll_descartat > 0:
                st.warning(f"🔇 S'han descartat **{st.session_state.soroll_descartat} fragments de soroll** sense presència de fauna.")

        # Només demana ubicació si s'ha processat un arxiu i NO portava GPS ni lloc
    if st.session_state.sense_ubicacio_pendent:
        with st.container(border=True):
            st.warning("📍 **No s'ha trobat ubicació a l'arxiu.** Indica el lloc o activa el GPS per situar-lo al mapa i obtenir el clima:")
            ubicacio_gps = streamlit_geolocation()
            if ubicacio_gps and ubicacio_gps.get("latitude") is not None:
                st.session_state.lat_auto = float(ubicacio_gps["latitude"])
                st.session_state.lon_auto = float(ubicacio_gps["longitude"])
                st.session_state.estacio_auto = f"GPS_{round(st.session_state.lat_auto, 3)}_{round(st.session_state.lon_auto, 3)}"
                st.session_state.sense_ubicacio_pendent = False
                st.rerun()

            c_loc1, c_loc2, c_loc3 = st.columns([2, 1, 1])
            nom_estacio = c_loc1.text_input("Nom del lloc:", value=st.session_state.estacio_auto, placeholder="Ex: Serralada de Marina")
            lat = c_loc2.number_input("Latitud", value=st.session_state.lat_auto, format="%.5f", placeholder="41.45000")
            lon = c_loc3.number_input("Longitud", value=st.session_state.lon_auto, format="%.5f", placeholder="2.23000")
            if st.button("✅ Aplicar ubicació al registre"):
                st.session_state.estacio_auto = nom_estacio
                st.session_state.lat_auto = lat
                st.session_state.lon_auto = lon
                st.session_state.sense_ubicacio_pendent = False
                st.rerun()

    if st.session_state.ultim_lot is not None:
        df_res = st.session_state.ultim_lot
        st.success(f"✅ Processades {len(df_res)} deteccions vàlides (en temps universal UTC)!")

        if st.session_state.soroll_descartat > 0:
            st.caption(f"🔇 Filtre anti-soroll: s'han omès **{st.session_state.soroll_descartat}** fragments buits de vent/pluja.")

        invasores = df_res[df_res["estat_ecologic"].astype(str).str.contains("Invasora|Exòtica", na=False)]
        sanitari_alerta = df_res[df_res["estat_sanitari"].astype(str).str.contains("Ferit|Coixeja|Sarna|malmès|Desnodrit|Anomalia|Patologia|Traumatisme|Malformació", na=False)]
        dubtes = df_res[df_res["confianca_ia"].isin(["Baixa", "Mitjana"]) | (df_res["especie"] == "Indeterminat")]
        persones = df_res[df_res["especie"].astype(str).str.contains("RGPD|Humà", na=False)]

        if not invasores.empty:
            with st.expander(f"🚨 ALERTA D'ESPÈCIE INVASORA / EXÒTICA ({len(invasores)} registre/s) — Clica per veure els detalls", expanded=False):
                st.dataframe(invasores, column_config=CONFIG_TAULA, use_container_width=True)
        if not sanitari_alerta.empty:
            with st.expander(f"🩹 ALERTA SANITÀRIA DE FAUNA ({len(sanitari_alerta)} individu/s) — Clica per inspeccionar", expanded=False):
                st.dataframe(sanitari_alerta, column_config=CONFIG_TAULA, use_container_width=True)
        if not persones.empty:
            with st.expander(f"🔒 PRIVACITAT RGPD ({len(persones)} captures anonimitzades) — Clica per verificar", expanded=False):
                st.dataframe(persones, column_config=CONFIG_TAULA, use_container_width=True)
        if not dubtes.empty:
            with st.expander(f"⚠️ REVISIÓ HUMANA RECOMANADA ({len(dubtes)} deteccions) — Clica per revisar", expanded=False):
                st.dataframe(dubtes, column_config=CONFIG_TAULA, use_container_width=True)
        for av in st.session_state.avisos_meteo:
            st.warning(f"🌦️ **Avís meteorològic:** {av}")

        st.dataframe(df_res, column_config=CONFIG_TAULA, use_container_width=True)

    if lat is not None and lon is not None:
        st.divider()
        titol_amb_icona("mapa", f"Mapa Satèl·lit i Risc Territorial: {nom_estacio or 'Ubicació seleccionada'}")
        df_mapa = obtenir_observacions_mapa(lat, lon, radi_km=radi_mapa, mode_online=mode_online)

        url_sat = (
            "https://server." + "arcgisonline.com"
            + "/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}"
        )
        capa_satelit = pdk.Layer(
            "TileLayer",
            data=url_sat,
            min_zoom=0,
            max_zoom=19,
            tile_size=256
        )

        capa_punts = pdk.Layer(
            "ScatterplotLayer",
            data=df_mapa,
            get_position=["lon", "lat"],
            get_fill_color="color",
            get_radius="radi",
            radius_min_pixels=6,
            radius_max_pixels=22,
            pickable=True
        )

        df_g_mapa = carregar_dades_globals(RUTA_LOCAL, COLUMNES, mode_online=mode_online)
        df_risc, _, _ = avaluar_emergencia_sanitaria_i_risc(df_g_mapa)
        capes_mapa = [capa_satelit, capa_punts]
        if not df_risc.empty:
            capa_calor = pdk.Layer(
                "HeatmapLayer",
                data=df_risc,
                get_position=["lon", "lat"],
                get_weight="pes_risc",
                radiusPixels=45,
                intensity=1.2,
                threshold=0.15
            )
            capes_mapa.append(capa_calor)

        st.pydeck_chart(
            pdk.Deck(
                layers=capes_mapa,
                map_style=None,
                initial_view_state=pdk.ViewState(latitude=lat, longitude=lon, zoom=12),
                tooltip={"text": "{etiqueta}\n{data_obs}"}
            ),
            use_container_width=True
        )
        st.caption("🔴 Posició actual | 🟢 Cites properes d'iNaturalist | 🔥 Mapa de calor: concentració de risc (invasores, patologies, estrès i pressió viària)")

elif st.session_state.seccio_activa == "analisi":
    titol_amb_icona("grafica", "Anàlisi Territorial, Ecològica i Exportació d'Informes")
    df_g = carregar_dades_globals(RUTA_LOCAL, COLUMNES, mode_online=mode_online)
    if "registres_privats" in st.session_state and not st.session_state.registres_privats.empty:
        df_g = pd.concat([df_g, st.session_state.registres_privats], ignore_index=True)

    if df_g.empty:
        st.info("Encara no hi ha registres. Puja clips o taules a la secció 1. Entrada de Dades per començar.")
    else:
        df_g = analitzar_coetanietat(df_g)

        info_temps = df_g["data_utc"].apply(calcular_estacio_i_dia)
        df_g["estacio_any"] = [x[0] for x in info_temps]
        df_g["dia_setmana"] = [x[1] for x in info_temps]
        df_g["tipus_dia"] = [x[2] for x in info_temps]

        FESTIUS_CAT = {
            "01-01", "01-06", "04-23", "05-01", "06-24",
            "08-15", "09-11", "10-12", "11-01", "12-06",
            "12-08", "12-25", "12-26"
        }
        dies_amb_humans = set(
            df_g[df_g["especie"].astype(str).str.contains("RGPD|Humà", na=False)]["data_utc"].tolist()
        )

        def avaluar_pressio_humana(row):
            dt = str(row["data_utc"])
            mes_dia = dt[5:10] if len(dt) >= 10 else ""
            agents = str(row.get("agents_externs", "")).lower()
            if any(p in agents for p in ("dron", "helicòpter", "aeronau", "detonació", "maquinària")):
                return "🚨 Pertorbació antròpica activa (Sensors/API)"
            if dt in dies_amb_humans and "Humà" not in str(row["especie"]):
                return "🚶 Alta freqüentació humana (Detecció càmera)"
            if mes_dia in FESTIUS_CAT:
                return "🎉 Dia Festiu a Catalunya (Alta pressió)"
            if row["tipus_dia"] == "Cap de setmana":
                return "🗓️ Cap de setmana"
            return "🌲 Entre setmana (Baixa pressió)"

        df_g["context_humà"] = df_g.apply(avaluar_pressio_humana, axis=1)

        # 1. OPCIONS GENERALS (Només 3 controls essencials, sense desplegables redundants)
        c_gen1, c_gen2, c_gen3 = st.columns([1.4, 1, 1])
        filtre_origen = c_gen1.selectbox(
            "Conjunt de dades a analitzar",
            options=[
                "Tot el repositori (Local + Base Pública)",
                "Només les meves dades locals (Sessió/Camp)",
                "Només Base Pública (Xarxa iNaturalist)"
            ]
        )

        dates_disp = pd.to_datetime(df_g["data_utc"], errors="coerce").dropna()
        data_min_def = dates_disp.min().date() if not dates_disp.empty else datetime(2026, 1, 1).date()
        data_max_def = dates_disp.max().date() if not dates_disp.empty else datetime.now().date()

        data_inici = c_gen2.date_input("Des de", value=data_min_def, min_value=data_min_def, max_value=data_max_def, format="DD/MM/YYYY")
        data_fi = c_gen3.date_input("Fins a", value=data_max_def, min_value=data_min_def, max_value=data_max_def, format="DD/MM/YYYY")
        incloure_sense_data = st.checkbox(
            "Incloure registres sense data",
            value=False,
            help="Per defecte, els registres sense data queden fora de les anàlisis delimitades per període.",
        )

        df_filtrat = df_g.copy()
        if filtre_origen == "Només les meves dades locals (Sessió/Camp)" and "origen_registre" in df_filtrat.columns:
            df_filtrat = df_filtrat[~df_filtrat["origen_registre"].astype(str).str.contains("Compartit", na=False)]
        elif filtre_origen == "Només Base Pública (Xarxa iNaturalist)" and "origen_registre" in df_filtrat.columns:
            df_filtrat = df_filtrat[df_filtrat["origen_registre"].astype(str).str.contains("Compartit", na=False)]

        df_filtrat = filtrar_periode(
            df_filtrat,
            data_inici,
            data_fi,
            incloure_sense_data=incloure_sense_data,
        )
        df_filtrat = df_filtrat.loc[:, ~df_filtrat.columns.duplicated()]

        def calcular_pes_variable(df_in, col_nom, target="especie"):
            """Calcula el pes explicatiu (V de Cramér, 0 a 1) d'una columna respecte a les espècies."""
            df_u = df_in.loc[:, ~df_in.columns.duplicated()]
            if col_nom not in df_u.columns or target not in df_u.columns:
                return 0.0, "Sense pes", "#f1f5f9", "#475569", "⚪"
            if col_nom == target:
                freqs = df_u[col_nom].dropna().value_counts(normalize=True)
                v = round(float(1.0 - freqs.iloc[0]), 2) if len(freqs) > 1 else 0.0
                return max(v, 0.35), "Alt pes", "#dcfce7", "#166534", "🟢"

            sub = df_u[[col_nom, target]].dropna()
            s_col = sub.iloc[:, 0].astype(str)
            s_tgt = sub.iloc[:, 1].astype(str)
            mask_valid = ~s_col.isin(["", "N/D", "None", "nan", "Desconeguda", "Sense dades"])
            s_col, s_tgt = s_col[mask_valid], s_tgt[mask_valid]

            if len(s_col) < 5 or int(s_col.nunique()) < 2:
                return 0.0, "Sense pes", "#f1f5f9", "#475569", "⚪"
            if int(s_tgt.nunique()) < 2:
                freqs = s_col.value_counts(normalize=True)
                v = float(freqs.iloc[0]) if len(freqs) > 0 else 0.0
            else:
                ct = pd.crosstab(s_col, s_tgt)
                obs = ct.values
                n = obs.sum()
                exp = np.outer(obs.sum(axis=1), obs.sum(axis=0)) / max(n, 1)
                chi2 = np.sum((obs - exp) ** 2 / np.maximum(exp, 1e-9))
                min_dim = max(1, min(ct.shape[0] - 1, ct.shape[1] - 1))
                v = float(np.sqrt(chi2 / (n * min_dim)))

            if v >= 0.30:
                return round(v, 2), "Alt pes", "#dcfce7", "#166534", "🟢"
            elif v >= 0.15:
                return round(v, 2), "Moderat", "#fef3c7", "#92400e", "🟡"
            return round(v, 2), "Baix pes", "#f1f5f9", "#475569", "⚪"

            if v >= 0.30:
                return round(v, 2), "Alt pes", "#dcfce7", "#166534", "🟢"
            elif v >= 0.15:
                return round(v, 2), "Moderat", "#fef3c7", "#92400e", "🟡"
            return round(v, 2), "Baix pes", "#f1f5f9", "#475569", "⚪"

        with st.expander("Filtre avançat per metadades (detecció automàtica de pes en l'estudi)", expanded=False):
            excloses = {
                "fotograma", "notes", "lat", "lon", "gbif_key",
                "data_utc", "hora_utc", "data_dt"
            }

            ETIQUETES_METADADES = {
                "especie": "Espècie (Nom comú)",
                "nom_cientific": "Nom científic",
                "grup_taxonomic": "Grup taxonòmic",
                "estat_uicn": "Estat de conservació (UICN)",
                "estat_ecologic": "Estat ecològic (Autòctona / Invasora / Domèstica)",
                "fenologia": "Fenologia de l'espècie",
                "individu_id": "Individu identificat (Re-ID)",
                "accio": "Comportament / Acció observada",
                "trets_biologics": "Trets biològics i morfològics",
                "agrupacio": "Agrupació social",
                "edat_sexe": "Edat i sexe",
                "estat_sanitari": "Estat sanitari",
                "benestar_animal": "Benestar animal",
                "estacio": "Estació de monitoratge",
                "altitud_m": "Altitud (m s.n.m.)",
                "entorn_osm": "Hàbitat i usos del sòl (OSM)",
                "estat_terreny_sat": "Teledetecció satèl·lit (Paisatge / Cultiu / Reforestació)",
                "estacio_any": "Època de l'any",
                "franja_llum": "Franja de llum / Cicle circadiari",
                "lluna_%": "Il·luminació lunar (%)",
                "dia_setmana": "Dia de la setmana",
                "tipus_dia": "Tipus de dia (Laborable / Cap de setmana)",
                "context_humà": "Pressió humana i festius",
                "temp_c": "Temperatura (°C)",
                "humitat_%": "Humitat relativa (%)",
                "pluja_mm": "Precipitació (mm)",
                "vent_kmh": "Velocitat del vent (km/h)",
                "pressio_hpa": "Pressió atmosfèrica (hPa)",
                "fenomen_meteo": "Fenomen meteorològic",
                "qualitat_aire": "Qualitat de l'aire (PM2.5 / PM10 / Pols / Pol·len)",
                "sol_radiacio": "Humitat del sòl i radiació solar (Sequera / Desertització)",
                "llindar_ambiental": "Superació de llindars ambientals",
                "agents_externs": "Agents externs i trànsit aeri",
                "pressions_regulacio": "Pressions i regulació territorial",
                "sensor": "Tipus de sensor",
                "freq_khz": "Freqüència acústica (kHz)",
                "qualitat_prova": "Qualitat de la mostra",
                "confianca_ia": "Confiança de la IA",
                "validacio": "Estat de validació",
                "visibilitat": "Visibilitat del registre"
            }

            meta_info = []
            for col in df_filtrat.columns:
                if col in excloses:
                    continue
                serie_neta = df_filtrat[col].dropna()
                serie_neta = serie_neta[~serie_neta.astype(str).isin(["", "N/D", "None", "nan"])]
                n_unics = serie_neta.nunique()
                if n_unics < 2:
                    continue

                serie_num = pd.to_numeric(serie_neta, errors="coerce")
                es_numerica = serie_num.notna().mean() > 0.8 and n_unics > 12

                if es_numerica:
                    df_tmp = df_filtrat.copy()
                    df_tmp["_tram_tmp"] = pd.qcut(pd.to_numeric(df_tmp[col], errors="coerce"), q=3, labels=["Baix", "Mitjà", "Alt"], duplicates="drop").astype(str)
                    v_score, nivell_txt, bg_col, txt_col, icona = calcular_pes_variable(df_tmp, "_tram_tmp")
                else:
                    v_score, nivell_txt, bg_col, txt_col, icona = calcular_pes_variable(df_filtrat, col)

                etiqueta_neta = ETIQUETES_METADADES.get(col, col.replace("_", " ").capitalize())
                meta_info.append({
                    "col": col,
                    "etiqueta": etiqueta_neta,
                    "es_numerica": es_numerica,
                    "v": v_score,
                    "nivell": nivell_txt,
                    "bg": bg_col,
                    "fg": txt_col,
                    "icona": icona,
                    "opcio_menu": f"{icona} {etiqueta_neta} — {nivell_txt} (V={v_score})"
                })

            meta_info.sort(key=lambda x: x["v"], reverse=True)

            if meta_info:
                badges_html = " ".join([
                    f"<span style='display:inline-block; background:{m['bg']}; color:{m['fg']}; "
                    f"border:1px solid {m['fg']}33; padding:3px 9px; border-radius:12px; "
                    f"font-size:0.80rem; font-weight:600; margin:2px 3px;'>"
                    f"{m['etiqueta']} ({m['nivell']}: {m['v']})</span>"
                    for m in meta_info
                ])
                st.markdown(
                    f"<div style='margin-bottom:10px;'><small style='color:#475569;'>"
                    f"<b>Rellevància detectada per variable (ordenat de major a menor pes explicatiu):</b></small><br>{badges_html}</div>",
                    unsafe_allow_html=True
                )

                mapa_opcions = {m["opcio_menu"]: m for m in meta_info}
                criteris_sel = st.multiselect(
                    "Selecciona les variables que vols acotar (les més rellevants apareixen primer):",
                    options=list(mapa_opcions.keys())
                )

                for op in criteris_sel:
                    m = mapa_opcions[op]
                    col_real = m["col"]
                    st.markdown(
                        f"<div style='background:{m['bg']}; color:{m['fg']}; padding:4px 10px; "
                        f"border-radius:6px; font-size:0.85rem; font-weight:600; margin-top:6px;'>"
                        f"Filtratge actiu: {m['etiqueta']} (Pes en l'estudi: {m['nivell']}, V={m['v']})</div>",
                        unsafe_allow_html=True
                    )
                    if m.get("es_numerica"):
                        vals_num = pd.to_numeric(df_filtrat[col_real], errors="coerce").dropna()
                        if not vals_num.empty and vals_num.min() < vals_num.max():
                            r_min, r_max = float(vals_num.min()), float(vals_num.max())
                            rang_sel = st.slider(
                                f"Rang de {m['etiqueta']}:",
                                min_value=r_min,
                                max_value=r_max,
                                value=(r_min, r_max),
                                key=f"slider_{col_real}",
                                label_visibility="collapsed"
                            )
                            serie_col_num = pd.to_numeric(df_filtrat[col_real], errors="coerce")
                            df_filtrat = df_filtrat[serie_col_num.between(rang_sel[0], rang_sel[1])]
                    else:
                        valors_unics = sorted([
                            str(x) for x in df_filtrat[col_real].dropna().unique()
                            if str(x).strip() not in ("", "N/D", "None", "nan")
                        ])
                        if valors_unics:
                            seleccio_vals = st.multiselect(
                                f"Valors de {m['etiqueta']}:",
                                options=valors_unics,
                                default=valors_unics,
                                key=f"multifiltre_{col_real}",
                                label_visibility="collapsed"
                            )
                            if seleccio_vals:
                                df_filtrat = df_filtrat[df_filtrat[col_real].astype(str).isin(seleccio_vals)]

                # 2. RESUM D'INDICADORS CLAU (Nets, sense textos tallats)
        total_reg = len(df_filtrat)
        n_solitari = df_filtrat["agrupacio"].astype(str).str.contains("Solitari", case=False, na=False).sum()
        pct_solitari = round((n_solitari / total_reg * 100), 1) if total_reg > 0 else 0.0

        indicadors = calcular_indicadors_resum(df_filtrat)
        n_cries = indicadors["deteccions_juvenils"]
        pct_deteccions_juvenils = indicadors["proporcio_juvenils"]
        shannon_h = indicadors["shannon"]

        temp_numerica = pd.to_numeric(df_filtrat["temp_c"], errors="coerce")
        temp_mitjana = f"{round(temp_numerica.mean(), 1)} °C" if not temp_numerica.dropna().empty else "N/D"

        dies_calendari = indicadors["dies_calendari"]
        registres_per_100_dies = indicadors["registres_per_100_dies"]
        valor_per_100_dies = f"{registres_per_100_dies:.1f}" if registres_per_100_dies is not None else "N/D"
        valor_shannon = f"{shannon_h:.2f}" if shannon_h is not None else "N/D"

        # Variables resum derivades del filtratge dinàmic (eviten NameError a les sub-pestanyes i al dossier)
        estacions_actives = df_filtrat["estacio"].dropna().unique().tolist() if "estacio" in df_filtrat.columns else []
        filtre_estacio = estacions_actives[0] if len(estacions_actives) == 1 else "Totes"
        perfil_seleccio = filtre_origen

        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Registres / tàxons identificats", f"{total_reg} / {indicadors['taxons_identificats']}")
        m2.metric(
            "Registres datats / 100 dies",
            valor_per_100_dies,
            help="Compta registres per dies de calendari entre la primera i l'última observació datada. No corregeix l'esforç de mostreig i no és un RAI per dies-càmera.",
        )
        m3.metric(
            "Shannon (H') / cites juvenils",
            f"{valor_shannon} / {pct_deteccions_juvenils}%",
            help="H' es calcula amb la freqüència de registres per tàxon identificat. El percentatge juvenil és la proporció de cites marcades com a cria o immadur, no una taxa de natalitat.",
        )
        m4.metric("Temp. mitjana (UTC)", temp_mitjana)

        # 3. RESUM COMPACTE D'ALERTES (1 sola línia, sense desbordar la interfície)
        if not df_filtrat.empty:
            alertes_globals = generar_alertes_avançades(df_filtrat)
            if alertes_globals:
                resum_alertes = " | ".join([msg.split(":")[0] for _, msg in alertes_globals])
                st.warning(f"**Alertes actives ({len(alertes_globals)}):** {resum_alertes}. Consulta el detall complet a la pestanya *Alertes, Correlacions i Hipòtesis*.")

        # 4. PESTANYES DE DETALL
        sub_tab1, sub_tab2, sub_tab3 = st.tabs([
            "🚨 Alertes, Correlacions i Hipòtesis",
            "📈 Gràfiques Bioclimàtiques i Individus",
            "🧑‍🔬 Validació Experta i Exportació"
        ])

        with sub_tab1:
            if "estacio_any" in df_filtrat.columns and len(df_filtrat) >= 5:
                dist_est = df_filtrat["estacio_any"].value_counts(normalize=True) * 100
                est_top = dist_est.index[0]
                pct_top = round(dist_est.iloc[0], 1)
                if pct_top >= 45.0 and est_top != "Desconeguda":
                    st.info(f"**Patró estacional significatiu detectat:** El **{pct_top}%** dels registres analitzats es concentren a **{est_top}**.")

            _, alertes_brot, esp_critiques = avaluar_emergencia_sanitaria_i_risc(df_filtrat)
            if alertes_brot:
                for ab in alertes_brot:
                    st.error(ab)
                if mode_online and esp_critiques:
                    with st.expander("📚 Literatura Científica i Tesis Recents sobre aquests Brots / Plagues (OpenAlex)", expanded=True):
                        for sp_c in esp_critiques[:2]:
                            st.markdown(f"**Publicacions recents per a *{sp_c}*:**")
                            arts = cercar_literatura_cientifica(sp_c, tema_extra="outbreak disease invasive management", max_resultats=3)
                            if arts:
                                for a in arts:
                                    st.markdown(f"* [{a['titol']}]({a['enllac']}) ({a['any']} · *{a['tipus']}*)")
                            else:
                                st.caption("Sense resultats recents a OpenAlex per a aquesta cerca.")

            sintesi_correlacions, hipotesis_eco = generar_sintesi_i_alertes_correlacio(df_filtrat)
            if sintesi_correlacions:
                st.markdown("#### 🔗 Patrons Estadístics i Correlacions Detectades")
                for sc in sintesi_correlacions:
                    st.info(sc)
            if hipotesis_eco:
                st.markdown("#### 💡 Hipòtesis Ecològiques Generades")
                for he in hipotesis_eco:
                    st.success(he)

        with sub_tab2:
            individus_unics = sorted([i for i in df_filtrat["individu_id"].dropna().unique() if i not in ("", "Sense ID", "Indeterminat")])
            if individus_unics:
                with st.expander("🆔 Seguiment Individual (Marques físiques, PIT-RFID ratpenats o Signatures vocals)", expanded=True):
                    ind_sel = st.selectbox("Selecciona un individu identificat:", individus_unics)
                    df_ind = df_filtrat[df_filtrat["individu_id"] == ind_sel].sort_values(["data_utc", "hora_utc"])
                    st.write(f"**Total recaptures de `{ind_sel}`:** {len(df_ind)} registre(s) en {df_ind['estacio'].nunique()} estació(ns).")
                    st.dataframe(df_ind[["data_utc", "hora_utc", "estacio", "especie", "freq_khz", "trets_biologics", "accio", "estat_sanitari", "notes"]], hide_index=True, use_container_width=True)

            titol_amb_icona("adn", "Evolució Poblacional, Estructura d'Edats i Canvis de Comunitat", "h4")
            evo = analitzar_evolucio_i_canvis(df_filtrat)

            col_e1, col_e2 = st.columns(2)
            with col_e1:
                st.markdown("**📈 Evolució per Espècie (Any-Mes UTC)**")
                if "evolucio_especies" in evo and not evo["evolucio_especies"].empty:
                    st.line_chart(evo["evolucio_especies"])

            with col_e2:
                st.markdown("**🐣 Evolució de l'Estructura d'Edats (Adults vs. Cries)**")
                if "evolucio_edats" in evo and not evo["evolucio_edats"].empty:
                    st.bar_chart(evo["evolucio_edats"])

            migradores_fora = df_filtrat[df_filtrat["fenologia"].astype(str).str.contains("FORA DE TEMPORADA", na=False)]
            noves_txt = ", ".join(evo.get("noves", list())) or "Cap espècie nova respecte al període anterior"
            desap_txt = ", ".join(evo.get("desaparegudes", list())) or "Cap baixa detectada"

            st.success(
                f"🏆 **RESUM FINAL DESTACAT ({perfil_seleccio}):**\n\n"
                f"* **Espècies que apareixen de nou:** {noves_txt}\n"
                f"* **Espècies que deixen d'aparèixer:** {desap_txt}\n"
                f"* **Alertes de migradores fora de temporada:** {len(migradores_fora)} registre(s)\n"
                f"* **Cites amb cries o immadurs:** {pct_deteccions_juvenils}% ({n_cries} registres)"
            )

            st.divider()
            titol_amb_icona("clima", "Anàlisi Bioclimàtica (Temperatura, Pressió, Humitat, Vent i Boira)", "h4")
            df_meteo_valid = df_filtrat[df_filtrat["temp_c"] != "N/D"].copy()
            if df_meteo_valid.empty:
                st.info("Encara no hi ha registres amb dades meteorològiques per generar les corbes bioclimàtiques.")
            else:
                for col_num in ["temp_c", "humitat_%", "pluja_mm", "vent_kmh", "pressio_hpa"]:
                    df_meteo_valid[col_num] = pd.to_numeric(df_meteo_valid[col_num], errors="coerce")

                perfil_clim = df_meteo_valid.groupby("especie").agg(
                    Captures=("especie", "count"),
                    Temp_Min=("temp_c", "min"),
                    Temp_Mitjana=("temp_c", lambda x: round(x.mean(), 1)),
                    Temp_Max=("temp_c", "max"),
                    Humitat_Mitj=("humitat_%", lambda x: round(x.mean(), 0)),
                    Pressio_hPa=("pressio_hpa", lambda x: round(x.mean(), 0)),
                    Vent_kmh=("vent_kmh", lambda x: round(x.mean(), 1))
                ).reset_index()
                st.dataframe(perfil_clim, hide_index=True, use_container_width=True)

                cm1, cm2, cm3 = st.columns(3)
                with cm1:
                    st.markdown("**🌡️ Activitat per Franja Tèrmica**")
                    def rang_temp(t):
                        if pd.isna(t): return "N/D"
                        if t < 5: return "❄️ < 5°C"
                        if t < 15: return "🧥 5-15°C"
                        if t < 25: return "🌤️ 15-25°C"
                        return "🔥 > 25°C"
                    df_meteo_valid["franja_temp"] = df_meteo_valid["temp_c"].apply(rang_temp)
                    st.bar_chart(pd.crosstab(df_meteo_valid["franja_temp"], df_meteo_valid["especie"]))

                with cm2:
                    st.markdown("**🧭 Activitat per Pressió Atmosfèrica**")
                    def rang_pressio(p):
                        if pd.isna(p): return "N/D"
                        if p < 1010: return "📉 Baixa (<1010)"
                        if p <= 1020: return "⚖️ Normal (1010-1020)"
                        return "📈 Anticicló (>1020)"
                    df_meteo_valid["franja_pressio"] = df_meteo_valid["pressio_hpa"].apply(rang_pressio)
                    st.bar_chart(pd.crosstab(df_meteo_valid["franja_pressio"], df_meteo_valid["especie"]))

                with cm3:
                    st.markdown("**🌫️ Fenòmens (Boira, Pluja, Cel clar)**")
                    st.bar_chart(df_meteo_valid["fenomen_meteo"].value_counts())

            st.divider()
            titol_amb_icona("radar", "Simulador Predictiu i Calendari Setmanal", "h4")
            col_p1, col_p2, col_p3 = st.columns(3)
            with col_p1:
                st.markdown("**🕒 Zones Horàries per Espècie (UTC)**")
                df_hores = df_filtrat[df_filtrat["hora_utc"].astype(str).str.contains(":", na=False)].copy()
                if not df_hores.empty:
                    df_hores["franja_h"] = df_hores["hora_utc"].apply(lambda h: f"{int(str(h).split(':')[0]):02d}h")
                    st.bar_chart(pd.crosstab(df_hores["franja_h"], df_hores["especie"]))

            with col_p2:
                st.markdown("**🚶 Pressió Humana / Esdeveniments**")
                st.bar_chart(df_filtrat["context_humà"].value_counts())

            with col_p3:
                st.markdown("**🎯 Predicció d'Avistaments**")
                sc1, sc2 = st.columns(2)
                hora_sim = sc1.slider("Hora (UTC)", min_value=0, max_value=23, value=21)
                temp_sim = sc2.slider("Temp (°C)", min_value=-5, max_value=40, value=14)
                df_pred = predir_activitat_fauna(df_g, hora_sim, temp_sim, estacio_filtre=filtre_estacio)
                if not df_pred.empty:
                    st.dataframe(df_pred, hide_index=True, use_container_width=True)

        with sub_tab3:
            st.markdown("#### Revisió de captures")
            st.caption("Selecciona una fila per obrir la captura, consultar-ne les metadades i registrar la validació experta.")
            columnes_revisio = [
                col for col in (
                    "validacio", "data_utc", "hora_utc", "estacio", "especie",
                    "nom_cientific", "confianca_ia", "sensor"
                ) if col in df_filtrat.columns
            ]
            df_revisio = df_filtrat[columnes_revisio].reset_index(drop=True)
            seleccio = st.dataframe(
                df_revisio,
                hide_index=True,
                use_container_width=True,
                on_select="rerun",
                selection_mode="single-row",
                key="seleccio_registre_validacio"
            )
            files_seleccionades = seleccio.selection.rows
            if files_seleccionades:
                posicio = files_seleccionades[0]
                fila_seleccionada = df_filtrat.iloc[posicio]
                with st.container(border=True):
                    c_captura, c_metadades = st.columns([1, 2])
                    fotograma = fila_seleccionada.get("fotograma")
                    if isinstance(fotograma, str) and fotograma:
                        c_captura.image(fotograma, caption="Captura anonimitzada", width=320)
                    else:
                        c_captura.info("Aquest registre no té cap fotograma disponible.")
                    c_metadades.markdown(f"**{fila_seleccionada.get('especie', 'Espècie no indicada')}**")
                    c_metadades.write(f"*Nom científic:* {fila_seleccionada.get('nom_cientific', 'N/D')}")
                    c_metadades.write(
                        f"*Data i hora UTC:* {fila_seleccionada.get('data_utc', 'N/D')} "
                        f"{fila_seleccionada.get('hora_utc', '')}"
                    )
                    c_metadades.write(f"*Lloc:* {fila_seleccionada.get('estacio', 'N/D')}")
                    c_metadades.write(
                        f"*Coordenades:* {fila_seleccionada.get('lat', 'N/D')}, "
                        f"{fila_seleccionada.get('lon', 'N/D')}"
                    )
                    c_metadades.write(f"*Confiança IA:* {fila_seleccionada.get('confianca_ia', 'N/D')}")
                    c_metadades.write(f"*Notes:* {fila_seleccionada.get('notes', '—')}")

                    with st.expander("Totes les metadades del registre"):
                        st.dataframe(
                            pd.DataFrame([fila_seleccionada.drop(labels=["fotograma"], errors="ignore")]),
                            hide_index=True,
                            use_container_width=True
                        )

                    opcions_validacio = ["⏳ Pendent", "✅ Validat", "✏️ Corregit", "❌ Descartat"]
                    validacio_actual = str(fila_seleccionada.get("validacio", "⏳ Pendent"))
                    index_validacio = opcions_validacio.index(validacio_actual) if validacio_actual in opcions_validacio else 0
                    validacio_nova = st.selectbox(
                        "Valoració experta",
                        options=opcions_validacio,
                        index=index_validacio,
                        key=f"validacio_detall_{df_filtrat.index[posicio]}"
                    )
                    if st.button("Desar validació d'aquesta captura", key="desar_validacio_registre"):
                        df_g.loc[df_filtrat.index[posicio], "validacio"] = validacio_nova
                        compartits = df_g[df_g["visibilitat"].astype(str).str.startswith("🌐")]
                        privats = df_g[df_g["visibilitat"].astype(str).str.startswith("🔒")]
                        st.session_state.registres_privats = privats[COLUMNES].copy()
                        desar_dades_globals(
                            compartits[COLUMNES],
                            RUTA_LOCAL,
                            COLUMNES,
                            mode_online=mode_online,
                            sobreescriure=True
                        )
                        st.rerun()

            col_ux1, col_ux2 = st.columns([2, 1])
            with col_ux1:
                perfil_vista = st.selectbox(
                    "👁️ Perfil de columnes visibles (Optimització d'espai de treball):",
                    options=[
                        "🌿 Vista Ecològica Bàsica",
                        "🎙️ Vista Bioacústica, Tracking i Trets Biològics",
                        "🛰️ Vista Ambiental, Satèl·lit, Aire i Pressions",
                        "📋 Vista Completa (Totes les columnes)"
                    ]
                )
            with col_ux2:
                st.write("")
                if st.button("✅ Validar totes les d'Alta Confiança", use_container_width=True):
                    mask_alta = (df_g["confianca_ia"] == "Alta") & (df_g["validacio"] == "⏳ Pendent")
                    df_g.loc[mask_alta, "validacio"] = "✅ Validat"
                    compartits = df_g[df_g["visibilitat"].astype(str).str.startswith("🌐")]
                    desar_dades_globals(compartits[COLUMNES], RUTA_LOCAL, COLUMNES, mode_online=mode_online, sobreescriure=True)
                    st.rerun()

            cols_base = ["validacio", "visibilitat", "estacio", "data_utc", "hora_utc", "especie", "nom_cientific", "accio", "agrupacio", "edat_sexe", "estat_sanitari"]
            if perfil_vista.startswith("🌿"):
                cols_mostrar = cols_base + ["estat_ecologic", "confianca_ia", "notes"]
            elif perfil_vista.startswith("🎙️"):
                cols_mostrar = cols_base + ["individu_id", "freq_khz", "trets_biologics", "sensor", "confianca_ia", "notes"]
            elif perfil_vista.startswith("🛰️"):
                cols_mostrar = cols_base + ["altitud_m", "entorn_osm", "estat_terreny_sat", "qualitat_aire", "sol_radiacio", "agents_externs", "pressions_regulacio", "llindar_ambiental"]
            else:
                cols_mostrar = [c for c in COLUMNES if c != "fotograma"]

            cols_valides = [c for c in cols_mostrar if c in df_filtrat.columns]
            df_per_editar = df_filtrat[cols_valides].replace("N/D", "—").copy()
            df_per_editar["validacio"] = df_per_editar["validacio"].fillna("⏳ Pendent").astype(str)
            df_per_editar.loc[~df_per_editar["validacio"].isin(["⏳ Pendent", "✅ Validat", "✏️ Corregit", "❌ Descartat"]), "validacio"] = "⏳ Pendent"

            df_editat = st.data_editor(
                df_per_editar,
                column_config={
                    "validacio": st.column_config.SelectboxColumn("Validació Experta", options=["⏳ Pendent", "✅ Validat", "✏️ Corregit", "❌ Descartat"], required=True),
                    "visibilitat": st.column_config.SelectboxColumn("Visibilitat", options=["🌐 Compartit (Xarxa Comuna)", "🔒 Privat (Estudi Confidencial)"], required=True)
                },
                use_container_width=True,
                key="editor_validacio"
            )

            if st.button("💾 Desar i sincronitzar validacions"):
                df_g.update(df_editat.replace("—", "N/D"))

                compartits = df_g[df_g["visibilitat"].astype(str).str.startswith("🌐")]
                privats = df_g[df_g["visibilitat"].astype(str).str.startswith("🔒")]
                st.session_state.registres_privats = privats[COLUMNES].copy()
                desar_dades_globals(compartits[COLUMNES], RUTA_LOCAL, COLUMNES, mode_online=mode_online, sobreescriure=True)
                st.success(f"✅ Sincronitzat: {len(compartits)} registres compartits a la xarxa comuna i {len(privats)} mantinguts en privat!")

            enmascarar_coords = st.checkbox("🛡️ Arrodonir coordenades (quadrícula ~1 km) per a espècies amenaçades (UICN) o registres privats en exportar", value=True)
            df_export = df_filtrat.drop(columns=["fotograma", "estacio_any", "dia_setmana", "tipus_dia", "context_humà"], errors="ignore").copy()
            df_export.update(df_editat)
            if enmascarar_coords:
                if "visibilitat" in df_export.columns and "lat" in df_export.columns and "lon" in df_export.columns:
                    mask_sensible = df_export["visibilitat"].astype(str).str.startswith("🔒")
                    if "estat_uicn" in df_export.columns:
                        mask_sensible = mask_sensible | df_export["estat_uicn"].astype(str).str.contains("⚠️", na=False)
                    df_export.loc[mask_sensible, "lat"] = pd.to_numeric(df_export.loc[mask_sensible, "lat"], errors="coerce").round(2)
                    df_export.loc[mask_sensible, "lon"] = pd.to_numeric(df_export.loc[mask_sensible, "lon"], errors="coerce").round(2)

            st.divider()
            titol_amb_icona("export", "Exportació de Dades, Estàndard GBIF i Dossier Científic", "h4")
            col_d1, col_d2, col_d3, col_d4, col_d5 = st.columns(5)
            with col_d1:
                csv_desc = df_export.to_csv(index=False).encode("utf-8")
                st.download_button(
                    label="⬇️ CSV (Estàndard)",
                    data=csv_desc,
                    file_name=f"bioguardia_utc_{datetime.now().strftime('%Y%m%d')}.csv",
                    mime="text/csv",
                    use_container_width=True
                )

            with col_d2:
                buffer_excel = io.BytesIO()
                with pd.ExcelWriter(buffer_excel, engine="openpyxl") as writer:
                    df_export.to_excel(writer, index=False, sheet_name="Registre_Fauna_UTC")
                st.download_button(
                    label="📊 Excel (.xlsx)",
                    data=buffer_excel.getvalue(),
                    file_name=f"bioguardia_utc_{datetime.now().strftime('%Y%m%d')}.xlsx",
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    use_container_width=True
                )

            with col_d3:
                df_dwc = convertir_a_darwin_core(df_export)
                dwc_csv = df_dwc.to_csv(index=False).encode("utf-8")
                st.download_button(
                    label="🌍 Darwin Core (GBIF)",
                    data=dwc_csv,
                    file_name=f"bioguardia_darwin_core_{datetime.now().strftime('%Y%m%d')}.csv",
                    mime="text/csv",
                    use_container_width=True
                )

            with col_d4:
                taula_html = df_export.to_html(index=False)
                dossier_html = f"""<html><head><meta charset="utf-8"><style>
                body{{font-family:sans-serif;padding:24px;color:#1e293b;}}
                h1{{color:#064e3b;border-bottom:3px solid #0d9488;}}
                table{{border-collapse:collapse;width:100%;font-size:11px;}}
                th{{background:#064e3b;color:white;padding:6px;}}
                td{{border:1px solid #cbd5e1;padding:5px;}}
                </style></head><body>
                <h1>🌿 Dossier Científic BioGuardia Catalunya</h1>
                <p><b>Àmbit:</b> {filtre_estacio} | <b>Perfil:</b> {perfil_seleccio} | <b>Data generació (UTC):</b> {datetime.utcnow().strftime('%Y-%m-%d %H:%M')}Z</p>
                <ul>
                    <li><b>Total registres:</b> {total_reg} ({indicadors['taxons_identificats']} tàxons identificats)</li>
                    <li><b>Registres datats per 100 dies de calendari:</b> {valor_per_100_dies} ({indicadors['registres_datats']} registres en {dies_calendari if dies_calendari is not None else 'N/D'} dies; sense correcció per esforç)</li>
                    <li><b>Índex de diversitat de Shannon (H'):</b> {valor_shannon}</li>
                    <li><b>Registres amb cries o immadurs:</b> {pct_deteccions_juvenils}% ({n_cries} registres; no és una taxa de natalitat)</li>
                    <li><b>Temperatura mitjana registrada:</b> {temp_mitjana}</li>
                </ul>
                <h2>Registre Detallat de Cites (UTC)</h2>
                {taula_html}
                </body></html>""".encode("utf-8")
                st.download_button(
                    label="📄 Dossier (HTML/PDF)",
                    data=dossier_html,
                    file_name=f"dossier_bioguardia_{datetime.now().strftime('%Y%m%d')}.html",
                    mime="text/html",
                    use_container_width=True
                )

            with col_d5:
                df_cdp = convertir_a_camtrap_dp(df_export)
                st.download_button(
                    label="🇪🇺 Camtrap DP (CSV)",
                    data=df_cdp.to_csv(index=False).encode("utf-8"),
                    file_name=f"camtrap_dp_observations_{datetime.now().strftime('%Y%m%d')}.csv",
                    mime="text/csv",
                    use_container_width=True
                )

elif st.session_state.seccio_activa == "avaluacio":
    titol_amb_icona("xip", "Avaluació Experimental de Models (Baseline CNN vs. Transformer Multimodal)")
    st.write("Aquesta secció permet validar el rendiment del sistema sobre un conjunt de prova etiquetat (*Ground Truth*) per al Report científic.")

    df_eval = carregar_dades_globals(RUTA_LOCAL, COLUMNES, mode_online=mode_online)
    if df_eval.empty:
        st.info("Processa alguns clips a la secció 1. Entrada de Dades per activar les mètriques d'avaluació.")
    else:
        validats = df_eval[df_eval["validacio"].isin(["✅ Validat", "✏️ Corregit", "❌ Descartat"])]
        c1, c2, c3 = st.columns(3)
        c1.metric("Mostres anotades (Ground Truth)", len(validats))
        encerts = (validats["validacio"] == "✅ Validat").sum()
        acc = round((encerts / len(validats) * 100), 1) if len(validats) > 0 else 0.0
        c2.metric("Accuracy Validada (Online)", f"{acc}%")
        c3.metric("Falsos Positius / Descartats", (validats["validacio"] == "❌ Descartat").sum())

        st.divider()
        titol_amb_icona("balanca", "Matriu de Comparativa d'Arquitectures", "h4")
        taula_comp = pd.DataFrame({
            "Dimensió Avaluada": [
                "Arquitectura Xarxa Neuronal",
                "Connectivitat requerida",
                "Identificació Bioacústica (Cants / Ratpenats)",
                "Lectura OCR (Data, Hora, Estació)",
                "Etologia, Entorn OSM i Estat Sanitari",
                "Latència mitjana per clip"
            ],
            "Baseline (Mode Offline / Edge)": [
                "CNN Convolucional (MobileNetV3-Small)",
                "Cap (100% Local / Offline)",
                "No (només espectrograma visual)",
                "No (depèn del nom d'arxiu)",
                "No (només detecció d'objecte)",
                "~0,15 segons / fotograma"
            ],
            "Model Principal (Mode Online)": [
                "Transformer Multimodal (Gemini 3.5)",
                "API Núvol (amb fallback segur)",
                "Sí (àudio natiu + imatge simultanis)",
                "Sí (OCR flexible en qualsevol posició)",
                "Sí (acció, grup, edat, sanitat, OSM, RGPD)",
                "~2,8 segons / fragment de 25s"
            ]
        })
        st.table(taula_comp)
