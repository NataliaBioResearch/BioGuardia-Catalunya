import os
import pandas as pd
import streamlit as st
from datetime import datetime
from core.connectors import (
    descobrir_biodiversitat_local,
    obtenir_meteo_horaria,
    calcular_astronomia,
    obtenir_fenologia,
    obtenir_observacions_mapa,
    ESPECIES_INVASORES_CAT
)

st.set_page_config(page_title="BioGuardia Catalunya", page_icon="🌿", layout="wide")

os.makedirs("data/registre_global", exist_ok=True)
RUTA_GLOBAL = "data/registre_global/registre_global_catalunya.csv"
if not os.path.exists(RUTA_GLOBAL):
    pd.DataFrame(columns=["estacio", "lat", "lon", "data", "hora", "sensor", "especie", "nom_cientific", "estat_ecologic", "fenologia", "llum", "lluna_%", "temp_c", "humitat_%"]).to_csv(RUTA_GLOBAL, index=False)

with st.sidebar:
    st.title("⚙️ Estació Geolocalitzada")
    nom_estacio = st.text_input("Nom de l'indret", value="EIN_Puig_Cadiretes")
    lat = st.number_input("Latitud", value=41.7580, format="%.4f")
    lon = st.number_input("Longitud", value=2.9280, format="%.4f")
    radi_mapa = st.slider("Radi d'exploració al mapa (km)", min_value=1, max_value=25, value=5)

st.title("🌿 BioGuardia Catalunya: Xarxa Intel·ligent de Biodiversitat")
st.write("Sistema multimodal d'anàlisi ecològica, ecosons, fenologia migratòria i detecció d'espècies invasores.")

tab1, tab2 = st.tabs(["🌍 1. Explorador i Simulació Geolocalitzada", "☁️ 2. Registre Global Consultable"])

with tab1:
    st.subheader(f"🗺️ Mapa interactiu: {nom_estacio}")
    df_mapa = obtenir_observacions_mapa(lat, lon, radi_km=radi_mapa)
    st.map(df_mapa, latitude="lat", longitude="lon", color="color", size="mida", use_container_width=True)
    st.caption("🔴 Estació seleccionada | 🟢 Observacions geolocalitzades recents (iNaturalist)")

    if st.button("🚀 Executar Descobriment i Anàlisi Pilot a la Zona", type="primary"):
        with st.spinner("Consultant bases de dades de Catalunya, astronomia i meteorologia..."):
            cataleg = descobrir_biodiversitat_local(lat, lon, radi_km=radi_mapa)
            df_meteo = obtenir_meteo_horaria(lat, lon)
            avui = datetime.now().strftime("%Y-%m-%d")
            
            pilot = [
                {"hora": "02:03", "sensor": "Imatge (IR)", "nom": "Geneta", "cien": "Genetta genetta"},
                {"hora": "03:42", "sensor": "Ecosó (Àudio)", "nom": "Xot eurasiàtic", "cien": "Otus scops"},
                {"hora": "04:14", "sensor": "Ecosó (Àudio)", "nom": "Guineu", "cien": "Vulpes vulpes"},
                {"hora": "13:39", "sensor": "Ecosó (Àudio)", "nom": "Pit-roig", "cien": "Erithacus rubecula"},
                {"hora": "15:12", "sensor": "Imatge (RGB)", "nom": "Papallona de l'alzina", "cien": "Satyrium ilicis"},
                {"hora": "19:46", "sensor": "Imatge (RGB)", "nom": "Senglar", "cien": "Sus scrofa"},
                {"hora": "21:20", "sensor": "Ecosó (Ultrasons)", "nom": "Ratpenat nan", "cien": "Pipistrellus pipistrellus"},
                {"hora": "23:15", "sensor": "Imatge (IR)", "nom": "Visó americà", "cien": "Neovison vison"},
            ]
            
            files = []
            for p in pilot:
                h_num = int(p["hora"].split(":")[0])
                meteo = df_meteo.loc[h_num]
                astro = calcular_astronomia(lat, lon, f"{avui} {p['hora']}:00")
                feno = obtenir_fenologia(p["cien"], lat, lon)
                estat_eco = ESPECIES_INVASORES_CAT.get(p["cien"], "✅ Autòctona" if p["cien"] in cataleg else "🆕 Nova cita local")
                
                files.append({
                    "estacio": nom_estacio, "lat": lat, "lon": lon, "data": avui, "hora": p["hora"],
                    "sensor": p["sensor"], "especie": p["nom"], "nom_cientific": p["cien"],
                    "estat_ecologic": estat_eco, "fenologia": feno,
                    "llum": astro["estat_llum_solar"], "lluna_%": astro["lluna_il_luminacio_%"],
                    "temp_c": meteo["temperature_2m"], "humitat_%": meteo["relative_humidity_2m"]
                })
                
            df_res = pd.DataFrame(files)
            st.success("✅ Anàlisi completada!")
            st.dataframe(df_res, use_container_width=True)
            
            df_global = pd.read_csv(RUTA_GLOBAL)
            df_global = pd.concat([df_global, df_res]).drop_duplicates(subset=["estacio", "data", "hora", "especie"])
            df_global.to_csv(RUTA_GLOBAL, index=False)

with tab2:
    st.subheader("Base de Dades Global Consultable")
    df_g = pd.read_csv(RUTA_GLOBAL)
    if df_g.empty:
        st.info("Encara no hi ha registres. Executa la simulació a la Pestanya 1.")
    else:
        st.map(df_g[["lat", "lon"]].drop_duplicates(), use_container_width=True)
        st.dataframe(df_g, use_container_width=True)
        st.bar_chart(df_g["especie"].value_counts())

