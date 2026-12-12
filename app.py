import os
import pandas as pd
import pydeck as pdk
import streamlit as st
from datetime import datetime
from streamlit_geolocation import streamlit_geolocation
from core.connectors import (
    identificar_especie_ia,
    connectar_google_sheets,
    carregar_dades_globals,
    desar_dades_globals,
    descobrir_biodiversitat_local,
    obtenir_meteo_horaria,
    calcular_astronomia,
    obtenir_fenologia,
    obtenir_observacions_mapa,
    ESPECIES_INVASORES_CAT
)

st.set_page_config(page_title="BioGuardia Catalunya", page_icon="🌿", layout="wide")

os.makedirs("data/registre_global", exist_ok=True)
RUTA_LOCAL = "data/registre_global/registre_global_catalunya.csv"

COLUMNES = [
    "estacio", "lat", "lon", "data", "hora", "sensor",
    "especie", "nom_cientific", "confianca_ia", "estat_ecologic",
    "fenologia", "llum", "lluna_%", "temp_c", "humitat_%", "notes"
]

def enriquir_i_desar(estacio, lat, lon, data_str, hora_str, sensor, nom_comu, nom_cien, confianca, notes, radi_km):
    cataleg = descobrir_biodiversitat_local(lat, lon, radi_km=radi_km)
    df_meteo = obtenir_meteo_horaria(lat, lon)
    h_num = max(0, min(23, int(str(hora_str).split(":")[0])))
    meteo = df_meteo.loc[h_num]
    astro = calcular_astronomia(lat, lon, f"{data_str} {hora_str}:00")
    feno = obtenir_fenologia(nom_cien, lat, lon)
    estat_eco = ESPECIES_INVASORES_CAT.get(
        nom_cien,
        "✅ Autòctona" if nom_cien in cataleg else "🆕 Nova cita local"
    )

    fila = pd.DataFrame([{
        "estacio": estacio,
        "lat": round(float(lat), 5),
        "lon": round(float(lon), 5),
        "data": data_str,
        "hora": hora_str,
        "sensor": sensor,
        "especie": nom_comu,
        "nom_cientific": nom_cien,
        "confianca_ia": confianca,
        "estat_ecologic": estat_eco,
        "fenologia": feno,
        "llum": astro["estat_llum_solar"],
        "lluna_%": astro["lluna_il_luminacio_%"],
        "temp_c": meteo["temperature_2m"],
        "humitat_%": meteo["relative_humidity_2m"],
        "notes": notes
    }])
    desar_dades_globals(fila, RUTA_LOCAL, COLUMNES)
    return fila

with st.sidebar:
    st.title("📍 Geolocalització")
    st.write("Prem el botó per detectar la teva posició GPS:")
    ubicacio_gps = streamlit_geolocation()

    if ubicacio_gps and ubicacio_gps.get("latitude") is not None:
        lat_def = float(ubicacio_gps["latitude"])
        lon_def = float(ubicacio_gps["longitude"])
        estacio_def = f"GPS_{round(lat_def, 3)}_{round(lon_def, 3)}"
        st.success(f"GPS actiu: {lat_def:.4f}, {lon_def:.4f}")
    else:
        lat_def = 41.7580
        lon_def = 2.9280
        estacio_def = "EIN_Puig_Cadiretes"

    nom_estacio = st.text_input("Nom de l'indret / Estació", value=estacio_def)
    lat = st.number_input("Latitud", value=lat_def, format="%.5f")
    lon = st.number_input("Longitud", value=lon_def, format="%.5f")
    radi_mapa = st.slider("Radi d'exploració (km)", min_value=1, max_value=25, value=5)

    st.divider()
    if connectar_google_sheets() is not None:
        st.caption("☁️ Base de dades: **Google Sheets connectat**")
    else:
        st.caption("💾 Base de dades: **CSV Local** (configura Google Sheets als Secrets per persistència al núvol)")

st.title("🌿 BioGuardia Catalunya: Xarxa Intel·ligent de Biodiversitat")
st.write("Detecció automàtica d'espècies per IA multimodal (imatge, àudio i vídeo), geolocalització GPS i anàlisi ecològica.")

tab1, tab2 = st.tabs(["🤖 1. Captura IA i Mapa en Viu", "📊 2. Base de Dades i Creuaments"])

with tab1:
    st.subheader(f"🗺️ Mapa interactiu: {nom_estacio}")
    df_mapa = obtenir_observacions_mapa(lat, lon, radi_km=radi_mapa)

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

    st.pydeck_chart(
        pdk.Deck(
            layers=[capa_punts],
            initial_view_state=pdk.ViewState(latitude=lat, longitude=lon, zoom=12),
            tooltip={"text": "{etiqueta}\n{data_obs}"}
        ),
        use_container_width=True
    )
    st.caption("🔴 Posició actual | 🟢 Cites properes d'iNaturalist (passa el cursor per veure l'espècie)")

    st.divider()
    st.subheader("🎙️📷🎬 Identificació Automàtica d'Espècies (IA)")
    st.write("Puja una fotografia, una gravació d'àudio o un vídeo curt. El sistema identificarà l'espècie i creuarà les metadades automàticament.")

    arxiu_captura = st.file_uploader(
        "Selecciona o arrossega un arxiu de camp",
        type=["jpg", "jpeg", "png", "webp", "wav", "mp3", "ogg", "mp4", "mov"]
    )

    if arxiu_captura is not None:
        col_prev, col_accio = st.columns([1, 1])
        with col_prev:
            if arxiu_captura.type.startswith("image"):
                st.image(arxiu_captura, use_container_width=True)
                sensor_detectat = "Imatge (IA)"
            elif arxiu_captura.type.startswith("audio"):
                st.audio(arxiu_captura)
                sensor_detectat = "Ecosó / Àudio (IA)"
            else:
                st.video(arxiu_captura)
                sensor_detectat = "Vídeo (IA)"

        with col_accio:
            ara = datetime.now()
            data_cap = st.date_input("Data de captura", value=ara.date())
            hora_cap = st.time_input("Hora de captura", value=ara.time())

            if st.button("✨ Analitzar amb IA i Registrar Espècie", type="primary"):
                with st.spinner("Identificant l'espècie amb IA i consultant dades ambientals..."):
                    try:
                        resultat_ia = identificar_especie_ia(arxiu_captura.getvalue(), arxiu_captura.type)
                        nom_c = resultat_ia.get("nom_comu", "Desconeguda")
                        nom_s = resultat_ia.get("nom_cientific", "Desconeguda")
                        conf = resultat_ia.get("confianca", "Mitjana")
                        notes_ia = resultat_ia.get("notes", "")

                        df_nou = enriquir_i_desar(
                            nom_estacio, lat, lon,
                            data_cap.strftime("%Y-%m-%d"),
                            hora_cap.strftime("%H:%M"),
                            sensor_detectat, nom_c, nom_s, conf, notes_ia, radi_mapa
                        )
                        st.success(f"🎯 Identificat: **{nom_c}** (*{nom_s}*) — Confiança: **{conf}**")
                        st.info(f"💡 {notes_ia}")
                        st.dataframe(df_nou, use_container_width=True)
                    except Exception as e:
                        st.error(f"Error en l'anàlisi: {e}")

with tab2:
    st.subheader("Registre Global i Creuaments Ecològics")
    df_g = carregar_dades_globals(RUTA_LOCAL, COLUMNES)

    if df_g.empty:
        st.info("Encara no hi ha registres. Puja una imatge, àudio o vídeo a la Pestanya 1 per començar.")
    else:
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Total registres", len(df_g))
        m2.metric("Espècies úniques", df_g["nom_cientific"].nunique())
        m3.metric("Alertes invasores", df_g["estat_ecologic"].astype(str).str.contains("Invasora", na=False).sum())
        m4.metric("Temp. mitjana (°C)", round(pd.to_numeric(df_g["temp_c"], errors="coerce").mean(), 1))

        st.dataframe(df_g, use_container_width=True)

        st.divider()
        st.subheader("📈 Creuaments de Metadades")
        g1, g2 = st.columns(2)
        with g1:
            st.write("**Freqüència per espècie**")
            st.bar_chart(df_g["especie"].value_counts())
        with g2:
            st.write("**Activitat segons fase de llum solar**")
            st.bar_chart(df_g["llum"].value_counts())

        csv_bytes = df_g.to_csv(index=False).encode("utf-8")
        st.download_button(
            label="📥 Descarregar Registre Global (CSV)",
            data=csv_bytes,
            file_name=f"bioguardia_global_{datetime.now().strftime('%Y%m%d')}.csv",
            mime="text/csv"
        )
