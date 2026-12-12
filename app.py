import os
import pandas as pd
import pydeck as pdk
import streamlit as st
from datetime import datetime, time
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
os.makedirs("data/media", exist_ok=True)
RUTA_GLOBAL = "data/registre_global/registre_global_catalunya.csv"

COLUMNES_REGISTRE = [
    "estacio", "lat", "lon", "data", "hora", "sensor",
    "especie", "nom_cientific", "estat_ecologic", "fenologia",
    "llum", "lluna_%", "temp_c", "humitat_%", "arxiu_adjunt"
]

if not os.path.exists(RUTA_GLOBAL):
    pd.DataFrame(columns=COLUMNES_REGISTRE).to_csv(RUTA_GLOBAL, index=False)

def processar_observacio(estacio, lat, lon, data_str, hora_str, sensor, nom_comu, nom_cien, cataleg, df_meteo, arxiu_adjunt=""):
    h_num = int(str(hora_str).split(":")[0])
    h_num = max(0, min(23, h_num))
    meteo = df_meteo.loc[h_num]
    astro = calcular_astronomia(lat, lon, f"{data_str} {hora_str}:00")
    feno = obtenir_fenologia(nom_cien, lat, lon)
    estat_eco = ESPECIES_INVASORES_CAT.get(
        nom_cien,
        "✅ Autòctona" if nom_cien in cataleg else "🆕 Nova cita local"
    )
    return {
        "estacio": estacio,
        "lat": lat,
        "lon": lon,
        "data": data_str,
        "hora": hora_str,
        "sensor": sensor,
        "especie": nom_comu,
        "nom_cientific": nom_cien,
        "estat_ecologic": estat_eco,
        "fenologia": feno,
        "llum": astro["estat_llum_solar"],
        "lluna_%": astro["lluna_il_luminacio_%"],
        "temp_c": meteo["temperature_2m"],
        "humitat_%": meteo["relative_humidity_2m"],
        "arxiu_adjunt": arxiu_adjunt
    }

def desar_registres(df_nous):
    df_global = pd.read_csv(RUTA_GLOBAL)
    df_global = pd.concat([df_global, df_nous], ignore_index=True)
    df_global = df_global.drop_duplicates(subset=["estacio", "data", "hora", "especie"])
    df_global.to_csv(RUTA_GLOBAL, index=False)

with st.sidebar:
    st.title("⚙️ Estació Geolocalitzada")
    nom_estacio = st.text_input("Nom de l'indret", value="EIN_Puig_Cadiretes")
    lat = st.number_input("Latitud", value=41.7580, format="%.4f")
    lon = st.number_input("Longitud", value=2.9280, format="%.4f")
    radi_mapa = st.slider("Radi d'exploració al mapa (km)", min_value=1, max_value=25, value=5)

st.title("🌿 BioGuardia Catalunya: Xarxa Intel·ligent de Biodiversitat")
st.write("Sistema multimodal d'anàlisi ecològica, ecosons, fenologia migratòria i detecció d'espècies invasores.")

tab1, tab2 = st.tabs(["🌍 1. Mapa i Registre de Camp", "☁️ 2. Registre Global Consultable"])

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

    vista_inicial = pdk.ViewState(
        latitude=lat,
        longitude=lon,
        zoom=12,
        pitch=0
    )

    st.pydeck_chart(
        pdk.Deck(
            layers=[capa_punts],
            initial_view_state=vista_inicial,
            tooltip={"text": "{etiqueta}\n{data_obs}"}
        ),
        use_container_width=True
    )
    st.caption("🔴 Estació seleccionada | 🟢 Observacions properes d'iNaturalist (passa el ratolí per sobre d'un punt per veure l'espècie)")

    st.divider()
    st.subheader("📝 Registre d'Observacions Reals de Camp")

    mode_registre = st.radio(
        "Selecciona el mètode d'entrada de dades:",
        ["🎙️ Formulari Manual i Pujada d'Àudio / Imatge", "📂 Importació Massiva per CSV"],
        horizontal=True
    )

    if mode_registre == "🎙️ Formulari Manual i Pujada d'Àudio / Imatge":
        with st.form("formulari_camp", clear_on_submit=True):
            col1, col2, col3 = st.columns(3)
            with col1:
                data_obs = st.date_input("Data de l'observació", value=datetime.now().date())
                hora_obs = st.time_input("Hora", value=datetime.now().time())
            with col2:
                nom_comu = st.text_input("Nom comú de l'espècie", placeholder="Ex: Rossinyol")
                nom_cien = st.text_input("Nom científic", placeholder="Ex: Luscinia megarhynchos")
            with col3:
                sensor = st.selectbox(
                    "Tipus de sensor o registre",
                    ["Ecosó (Àudio)", "Ecosó (Ultrasons)", "Imatge (RGB)", "Imatge (IR)", "Observació directa"]
                )
                arxiu_media = st.file_uploader(
                    "Adjunta gravació o fotografia (opcional)",
                    type=["wav", "mp3", "ogg", "jpg", "jpeg", "png"]
                )

            enviat = st.form_submit_button("💾 Analitzar i Desar Observació", type="primary")

            if enviat:
                if not nom_comu or not nom_cien:
                    st.error("Cal indicar tant el nom comú com el nom científic de l'espècie.")
                else:
                    with st.spinner("Calculant astronomia, meteorologia i fenologia..."):
                        nom_arxiu_desat = ""
                        if arxiu_media is not None:
                            ruta_media = os.path.join("data/media", arxiu_media.name)
                            with open(ruta_media, "wb") as f:
                                f.write(arxiu_media.getbuffer())
                            nom_arxiu_desat = arxiu_media.name

                        cataleg = descobrir_biodiversitat_local(lat, lon, radi_km=radi_mapa)
                        df_meteo = obtenir_meteo_horaria(lat, lon)
                        fila = processar_observacio(
                            nom_estacio, lat, lon,
                            data_obs.strftime("%Y-%m-%d"),
                            hora_obs.strftime("%H:%M"),
                            sensor, nom_comu.strip(), nom_cien.strip(),
                            cataleg, df_meteo, nom_arxiu_desat
                        )
                        df_nou = pd.DataFrame([fila])
                        desar_registres(df_nou)
                        st.success(f"✅ Observació de **{nom_comu}** analitzada i desada al registre!")
                        st.dataframe(df_nou, use_container_width=True)

                        if arxiu_media is not None:
                            if arxiu_media.type.startswith("audio"):
                                st.audio(arxiu_media)
                            elif arxiu_media.type.startswith("image"):
                                st.image(arxiu_media, caption=f"Captura adjunta: {nom_comu}", width=350)

    else:
        st.write("Puja un fitxer CSV amb les columnes: `data`, `hora`, `sensor`, `especie`, `nom_cientific`.")
        exemple_csv = "data,hora,sensor,especie,nom_cientific\n2026-12-12,06:30,Ecosó (Àudio),Pit-roig,Erithacus rubecula\n2026-12-12,21:15,Imatge (IR),Geneta,Genetta genetta\n"
        st.download_button(
            label="📥 Descarregar plantilla CSV d'exemple",
            data=exemple_csv,
            file_name="plantilla_camp_bioguardia.csv",
            mime="text/csv"
        )

        arxiu_csv = st.file_uploader("Selecciona el fitxer CSV de camp", type=["csv"])
        if arxiu_csv is not None:
            df_pujat = pd.read_csv(arxiu_csv)
            st.write("Previsualització de les dades pujades:")
            st.dataframe(df_pujat, use_container_width=True)

            if st.button("⚙️ Processar i Incorporar CSV al Registre", type="primary"):
                columnes_requerides = {"data", "hora", "sensor", "especie", "nom_cientific"}
                if not columnes_requerides.issubset(set(df_pujat.columns)):
                    st.error(f"El CSV ha de contenir les columnes obligatòries: {', '.join(columnes_requerides)}")
                else:
                    with st.spinner("Enriquint cada registre amb dades ecològiques i meteorològiques..."):
                        cataleg = descobrir_biodiversitat_local(lat, lon, radi_km=radi_mapa)
                        df_meteo = obtenir_meteo_horaria(lat, lon)
                        files_processades = []
                        for _, row in df_pujat.iterrows():
                            fila = processar_observacio(
                                nom_estacio, lat, lon,
                                str(row["data"]), str(row["hora"]),
                                str(row["sensor"]), str(row["especie"]), str(row["nom_cientific"]),
                                cataleg, df_meteo, arxiu_csv.name
                            )
                            files_processades.append(fila)
                        df_resultat_csv = pd.DataFrame(files_processades)
                        desar_registres(df_resultat_csv)
                        st.success(f"✅ S'han processat i incorporat {len(df_resultat_csv)} registres!")
                        st.dataframe(df_resultat_csv, use_container_width=True)

    with st.expander("🧪 Simulació Pilot (Dades de demostració)"):
        if st.button("🚀 Executar Simulació Pilot a la Zona"):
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
                files = [
                    processar_observacio(nom_estacio, lat, lon, avui, p["hora"], p["sensor"], p["nom"], p["cien"], cataleg, df_meteo, "Simulació pilot")
                    for p in pilot
                ]
                df_res = pd.DataFrame(files)
                desar_registres(df_res)
                st.success("✅ Simulació completada i afegida al registre!")
                st.dataframe(df_res, use_container_width=True)

with tab2:
    st.subheader("Base de Dades Global Consultable")
    df_g = pd.read_csv(RUTA_GLOBAL)
    if df_g.empty:
        st.info("Encara no hi ha registres. Afegeix una observació de camp a la Pestanya 1.")
    else:
        st.dataframe(df_g, use_container_width=True)
        col_g1, col_g2 = st.columns([3, 1])
        with col_g1:
            st.bar_chart(df_g["especie"].value_counts())
        with col_g2:
            csv_descarrega = df_g.to_csv(index=False).encode("utf-8")
            st.download_button(
                label="📥 Exportar tot el Registre Global (CSV)",
                data=csv_descarrega,
                file_name="registre_global_bioguardia.csv",
                mime="text/csv"
            )
