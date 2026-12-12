import os
import pandas as pd
import pydeck as pdk
import streamlit as st
from datetime import datetime
from streamlit_geolocation import streamlit_geolocation
from core.connectors import (
    extreure_data_hora_clip,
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
st.write("Detecció automàtica d'espècies per IA multimodal (càmeres de fototrampeig, àudio i vídeo), geolocalització GPS i anàlisi ecològica.")

tab1, tab2 = st.tabs(["🤖 1. Càmera / Captura IA i Mapa", "📊 2. Base de Dades i Creuaments"])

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
    st.subheader("📹🎙️ Processador de Clips de Càmera (Fototrampeig / Vigilància)")
    st.write("Arrossega de cop els retalls de vídeo (`.mp4`, `.mov`), àudio (`.wav`, `.mp3`) o imatges gravats per la càmera. El sistema extraurà la data/hora del nom del fitxer i identificarà cada espècie.")




    clips_camera = st.file_uploader(
        "Selecciona un o diversos clips de la càmera",
        type=["mp4", "mov", "avi", "wav", "webm", "wav", "mp3", "ogg", "jpg", "jpeg", "png", "webp"],
        accept_multiple_files=True
    )

    if clips_camera:
        st.info(f"📁 S'han carregat **{len(clips_camera)} clips** llestos per analitzar.")
        if st.button("🚀 Analitzar tots els clips amb IA", type="primary"):
            barra = st.progress(0)
            resultats_lot = []

            for idx, clip in enumerate(clips_camera):
                with st.spinner(f"Analitzant clip {idx + 1}/{len(clips_camera)}: `{clip.name}`..."):
                    try:
                        data_clip, hora_clip = extreure_data_hora_clip(clip.name)
                        if clip.type.startswith("video"):
                            sensor_clip = "Vídeo Càmera (IA)"
                        elif clip.type.startswith("audio"):
                            sensor_clip = "Ecosó / Àudio (IA)"
                        else:
                            sensor_clip = "Fototrampeig (IA)"

                        res_ia = identificar_especie_ia(clip.getvalue(), clip.type)
                        fila = enriquir_i_desar(
                            nom_estacio, lat, lon,
                            data_clip, hora_clip, sensor_clip,
                            res_ia.get("nom_comu", "Desconeguda"),
                            res_ia.get("nom_cientific", "Desconeguda"),
                            res_ia.get("confianca", "Mitjana"),
                            f"[{clip.name}] {res_ia.get('notes', '')}",
                            radi_mapa
                        )
                        resultats_lot.append(fila)
                    except Exception as e:
                        st.warning(f"No s'ha pogut processar `{clip.name}`: {e}")

                barra.progress((idx + 1) / len(clips_camera))

            if resultats_lot:
                df_lot = pd.concat(resultats_lot, ignore_index=True)
                st.success(f"✅ Processats {len(df_lot)} clips correctament!")
                st.dataframe(df_lot, use_container_width=True)

    with st.expander("📂 Importar històric des d'un arxiu CSV (o carregar dades de mostra)"):
        arxiu_csv = st.file_uploader("Puja un fitxer CSV amb les columnes del registre", type=["csv"])
        if arxiu_csv is not None:
            df_csv = pd.read_csv(arxiu_csv)
            st.dataframe(df_csv.head(), use_container_width=True)
            if st.button("💾 Incorporar CSV al Registre Global"):
                desar_dades_globals(df_csv, RUTA_LOCAL, COLUMNES)
                st.success(f"✅ S'han incorporat {len(df_csv)} registres al sistema!")

with tab2:
    st.subheader("Registre Global i Creuaments Ecològics")
    df_g = carregar_dades_globals(RUTA_LOCAL, COLUMNES)

    if df_g.empty:
        st.info("Encara no hi ha registres. Puja clips de càmera o un CSV a la Pestanya 1 per començar.")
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

