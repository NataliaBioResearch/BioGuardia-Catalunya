import io
import os
import pandas as pd
import pydeck as pdk
import streamlit as st
from datetime import datetime
from streamlit_geolocation import streamlit_geolocation
from core.connectors import (
    extreure_data_hora_clip,
    identificar_especie_ia,
    geolocalitzar_ubicacio,
    avaluar_estatus_ecologic,
    obtenir_info_taxon_uicn,
    avaluar_qualitat_prova,
    analitzar_coetanietat,
    convertir_a_darwin_core,
    connectar_google_sheets,
    carregar_dades_globals,
    desar_dades_globals,
    descobrir_biodiversitat_local,
    obtenir_meteo_horaria,
    calcular_astronomia,
    obtenir_fenologia,
    obtenir_observacions_mapa
)

st.set_page_config(page_title="BioGuardia Catalunya", page_icon="🌿", layout="wide")

st.markdown("""
<style>
    .hero-box {
        background: linear-gradient(135deg, #064e3b 0%, #0f766e 100%);
        padding: 1.4rem 1.8rem;
        border-radius: 12px;
        color: white;
        margin-bottom: 1.2rem;
        box-shadow: 0 4px 14px rgba(0,0,0,0.12);
    }
    .hero-box h1 { color: #ffffff !important; margin: 0; font-size: 1.85rem; }
    .hero-box p { color: #d1fae5; margin: 0.4rem 0 0 0; font-size: 0.96rem; }
    div[data-testid="stMetric"] {
        background-color: #f8fafc;
        border: 1px solid #e2e8f0;
        padding: 12px 16px;
        border-radius: 10px;
        border-left: 4px solid #0d9488;
    }
</style>
<div class="hero-box">
    <h1>🌿 BioGuardia Catalunya · Monitoratge Intel·ligent de Biodiversitat</h1>
    <p>Anàlisi multimodal (vídeo, àudio i OCR), etologia i sanitat animal, Mode Dual Online/Offline, privacitat RGPD i estàndard Darwin Core.</p>
</div>
""", unsafe_allow_html=True)

os.makedirs("data/registre_global", exist_ok=True)
RUTA_LOCAL = "data/registre_global/registre_global_catalunya.csv"

COLUMNES = [
    "fotograma", "validacio", "qualitat_prova", "estacio", "lat", "lon", "data", "hora",
    "sensor", "grup_taxonomic", "especie", "nom_cientific", "confianca_ia",
    "estat_ecologic", "estat_uicn", "accio", "agrupacio", "edat_sexe", "estat_sanitari",
    "coetani_cronograma", "fenologia", "llum", "lluna_%", "temp_c", "humitat_%",
    "pluja_mm", "vent_kmh", "pressio_hpa", "notes"
]

CONFIG_TAULA = {
    "fotograma": st.column_config.ImageColumn("Fotograma", help="Captura anonimitzada (RGPD) o ona sonora"),
    "validacio": st.column_config.SelectboxColumn(
        "Validació Experta",
        options=["⏳ Pendent", "✅ Validat", "✏️ Corregit", "❌ Descartat"],
        required=True
    ),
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

def netejar_valor(val):
    if val is None or str(val).strip().lower() in ("null", "none", ""):
        return None
    return str(val).strip()

def enriquir_i_desar(estacio_def, lat_def, lon_def, det_dict, sensor, clip_name, radi_km, mode_online=True):
    ubicacio_neta = netejar_valor(det_dict.get("ubicacio"))
    estacio_barra = netejar_valor(estacio_def)

    if ubicacio_neta:
        estacio_final = ubicacio_neta
        lat_final, lon_final = geolocalitzar_ubicacio(ubicacio_neta, lat_def, lon_def, mode_online=mode_online)
    elif estacio_barra:
        estacio_final = estacio_barra
        lat_final, lon_final = geolocalitzar_ubicacio(estacio_barra, lat_def, lon_def, mode_online=mode_online)
    else:
        estacio_final = "Sense ubicació"
        lat_final, lon_final = lat_def, lon_def

    te_coords = (lat_final is not None and lon_final is not None)
    data_neta = netejar_valor(det_dict.get("data"))
    hora_neta = netejar_valor(det_dict.get("hora"))

    temp_c = None
    humitat = None
    pluja = None
    vent = None
    pressio = None
    lluna_pct = None
    llum_final = det_dict.get("franja_llum") or "⚪ Desconeguda"
    mes_obs = None

    if data_neta:
        try:
            mes_obs = int(data_neta.split("-")[1])
        except Exception:
            mes_obs = None

    if te_coords and data_neta and hora_neta:
        try:
            astro = calcular_astronomia(lat_final, lon_final, f"{data_neta} {hora_neta}:00")
            llum_final = astro["estat_llum_solar"]
            lluna_pct = astro["lluna_il_luminacio_%"]
        except Exception:
            pass

        df_meteo, err_meteo = obtenir_meteo_horaria(lat_final, lon_final, data_str=data_neta, mode_online=mode_online)
        if err_meteo and err_meteo not in st.session_state.avisos_meteo:
            st.session_state.avisos_meteo.append(err_meteo)

        if df_meteo is not None:
            try:
                h_num = max(0, min(23, int(hora_neta.split(":")[0])))
                if h_num in df_meteo.index:
                    meteo = df_meteo.loc[h_num]
                    temp_c = round(float(meteo["temperature_2m"]), 1)
                    humitat = int(meteo["relative_humidity_2m"])
                    pluja = round(float(meteo["precipitation"]), 1)
                    vent = round(float(meteo["wind_speed_10m"]), 1)
                    pressio = int(round(float(meteo["surface_pressure"])))
            except Exception:
                pass

    nom_comu = det_dict.get("nom_comu", "Desconeguda")
    nom_cien = det_dict.get("nom_cientific", "Desconeguda")
    confianca = det_dict.get("confianca", "Mitjana")
    notes_raw = det_dict.get("notes", "")
    es_audio = ("acústica" in notes_raw.lower() and "visual" not in notes_raw.lower()) or ("Ecosó" in sensor)

    grup_tax, estat_uicn = obtenir_info_taxon_uicn(nom_cien, mode_online=mode_online)

    if te_coords:
        cataleg = descobrir_biodiversitat_local(lat_final, lon_final, radi_km=radi_km, mode_online=mode_online)
        feno = obtenir_fenologia(nom_cien, lat_final, lon_final, mes_actual=mes_obs, mode_online=mode_online)
        estat_eco = avaluar_estatus_ecologic(nom_cien, lat_final, lon_final, cataleg, mode_online=mode_online)
    else:
        feno = obtenir_fenologia(nom_cien, 41.8, 1.5, mes_actual=mes_obs, mode_online=mode_online)
        estat_eco = avaluar_estatus_ecologic(nom_cien, 41.8, 1.5, dict(), mode_online=mode_online)

    qualitat = avaluar_qualitat_prova(
        confianca=confianca,
        te_data=bool(data_neta and hora_neta),
        te_ubicacio=(estacio_final != "Sense ubicació"),
        es_audio=es_audio
    )

    fila = pd.DataFrame([{
        "fotograma": det_dict.get("fotograma") or "",
        "validacio": "⏳ Pendent",
        "qualitat_prova": qualitat,
        "estacio": estacio_final,
        "lat": round(float(lat_final), 5) if te_coords else "N/D",
        "lon": round(float(lon_final), 5) if te_coords else "N/D",
        "data": data_neta if data_neta else "Sense data",
        "hora": hora_neta if hora_neta else "Sense hora",
        "sensor": sensor,
        "grup_taxonomic": grup_tax,
        "especie": nom_comu,
        "nom_cientific": nom_cien,
        "confianca_ia": confianca,
        "estat_ecologic": estat_eco,
        "estat_uicn": estat_uicn,
        "accio": det_dict.get("accio", "Indeterminat"),
        "agrupacio": det_dict.get("agrupacio", "Indeterminat"),
        "edat_sexe": det_dict.get("edat_sexe", "Indeterminat"),
        "estat_sanitari": det_dict.get("estat_sanitari", "✅ Sa / Normal"),
        "coetani_cronograma": "Calculant...",
        "fenologia": feno,
        "llum": llum_final,
        "lluna_%": lluna_pct if lluna_pct is not None else "N/D",
        "temp_c": temp_c if temp_c is not None else "N/D",
        "humitat_%": humitat if humitat is not None else "N/D",
        "pluja_mm": pluja if pluja is not None else "N/D",
        "vent_kmh": vent if vent is not None else "N/D",
        "pressio_hpa": pressio if pressio is not None else "N/D",
        "notes": f"[{clip_name}] {notes_raw}"
    }])
    desar_dades_globals(fila, RUTA_LOCAL, COLUMNES, mode_online=mode_online)
    return fila

with st.sidebar:
    st.title("⚙️ Mode d'Operació")
    mode_execucio = st.radio(
        "Connectivitat i motor IA:",
        options=["🌐 Online (Multimodal + APIs)", "📴 Offline / Edge (CNN Local)"],
        index=0,
        help="El Mode Offline executa una xarxa neuronal local (MobileNetV3) sense internet."
    )
    mode_online = mode_execucio.startswith("🌐")

    st.divider()
    st.title("📍 Geolocalització")
    st.write("Opcional: activa el GPS o escriu un indret (s'omplirà sol si el vídeo en té):")
    ubicacio_gps = streamlit_geolocation()

    if ubicacio_gps and ubicacio_gps.get("latitude") is not None:
        st.session_state.lat_auto = float(ubicacio_gps["latitude"])
        st.session_state.lon_auto = float(ubicacio_gps["longitude"])
        st.session_state.estacio_auto = f"GPS_{round(st.session_state.lat_auto, 3)}_{round(st.session_state.lon_auto, 3)}"
        st.success(f"GPS actiu: {st.session_state.lat_auto:.4f}, {st.session_state.lon_auto:.4f}")

    nom_estacio = st.text_input(
        "Nom de l'indret / Estació",
        value=st.session_state.estacio_auto,
        placeholder="Es detectarà del vídeo..."
    )
    lat = st.number_input("Latitud", value=st.session_state.lat_auto, format="%.5f", placeholder="En blanc")
    lon = st.number_input("Longitud", value=st.session_state.lon_auto, format="%.5f", placeholder="En blanc")
    radi_mapa = st.slider("Radi d'exploració (km)", min_value=1, max_value=25, value=5)

    st.divider()
    if not mode_online:
        st.caption("📴 Base de dades: **CSV Local (Mode Edge sense xarxa)**")
    elif connectar_google_sheets(mode_online=True) is not None:
        st.caption("☁️ Base de dades: **Google Sheets connectat**")
    else:
        st.caption("💾 Base de dades: **CSV Local**")

tab1, tab2 = st.tabs(["🤖 1. Càmera / Captura IA i Mapa", "📊 2. Base de Dades, Validació i Darwin Core"])

with tab1:
    if lat is not None and lon is not None:
        st.subheader(f"🗺️ Mapa interactiu: {nom_estacio or 'Ubicació seleccionada'}")
        df_mapa = obtenir_observacions_mapa(lat, lon, radi_km=radi_mapa, mode_online=mode_online)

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
        st.caption("🔴 Posició actual | 🟢 Cites properes d'iNaturalist (en Mode Online)")
    else:
        st.info("📍 Geolocalització en blanc. El sistema llegirà la ubicació directament del vídeo o nom de l'arxiu (o pots activar el GPS al menú esquerre).")

    st.divider()
    st.subheader("📹🎙️ Processador de Clips de Càmera (Fototrampeig / Vigilància)")
    st.write("Arrossega els retalls de vídeo (`.mp4`, `.mov`), àudio (`.wav`, `.mp3`) o imatges. El sistema aplica difuminat RGPD, separa seqüències, extreu etologia/estat sanitari i creua metadades.")

    clips_camera = st.file_uploader(
        "Selecciona un o diversos clips de la càmera",
        accept_multiple_files=True
    )

    if clips_camera:
        st.info(f"📁 S'han carregat **{len(clips_camera)} clips** llestos per analitzar en **{mode_execucio}**.")
        if st.button("🚀 Analitzar tots els clips", type="primary"):
            barra = st.progress(0)
            resultats_lot = list()
            st.session_state.avisos_meteo = list()

            for idx, clip in enumerate(clips_camera):
                with st.spinner(f"Analitzant clip {idx + 1}/{len(clips_camera)}: `{clip.name}`..."):
                    try:
                        data_fitxer, hora_fitxer = extreure_data_hora_clip(clip.name)
                        if not mode_online:
                            sensor_clip = "Edge Offline (CNN Local)"
                        elif clip.type.startswith("video"):
                            sensor_clip = "Vídeo Càmera HD (IA)"
                        elif clip.type.startswith("audio"):
                            sensor_clip = "Ecosó / Àudio (IA)"
                        else:
                            sensor_clip = "Fototrampeig (IA)"

                        llista_deteccions = identificar_especie_ia(
                            clip.getvalue(),
                            clip.type,
                            nom_arxiu=clip.name,
                            mode_online=mode_online
                        )

                        for det in llista_deteccions:
                            if not netejar_valor(det.get("data")) and data_fitxer:
                                det["data"] = data_fitxer
                            if not netejar_valor(det.get("hora")) and hora_fitxer:
                                det["hora"] = hora_fitxer

                            fila = enriquir_i_desar(
                                nom_estacio, lat, lon,
                                det,
                                sensor_clip,
                                clip.name,
                                radi_mapa,
                                mode_online=mode_online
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
                elif df_lot.iloc[0]["estacio"] != "Sense ubicació":
                    st.session_state.estacio_auto = str(df_lot.iloc[0]["estacio"])

                st.rerun()

    if st.session_state.ultim_lot is not None:
        df_res = st.session_state.ultim_lot
        st.success(f"✅ Processades {len(df_res)} deteccions correctament!")

        # Sistema d'alertes intel·ligents
        invasores = df_res[df_res["estat_ecologic"].astype(str).str.contains("Invasora|Exòtica", na=False)]
        sanitari_alerta = df_res[df_res["estat_sanitari"].astype(str).str.contains("Ferit|Coixeja|Sarna|malmès|Desnodrit", na=False)]
        dubtes = df_res[df_res["confianca_ia"].isin(["Baixa", "Mitjana"]) | (df_res["especie"] == "Indeterminat")]
        persones = df_res[df_res["especie"].astype(str).str.contains("RGPD|Humà", na=False)]

        if not invasores.empty:
            st.error(f"🚨 **ALERTA D'ESPÈCIE INVASORA / EXÒTICA:** S'han detectat **{len(invasores)} registres** d'espècies invasores!")
        if not sanitari_alerta.empty:
            st.error(f"🩹 **ALERTA SANITÀRIA DE FAUNA:** S'ha detectat **{len(sanitari_alerta)} individu(s)** amb possibles lesions, coixesa o afectació del pelatge!")
        if not persones.empty:
            st.info(f"🔒 **PRIVACITAT RGPD:** S'han anonimitzat automàticament **{len(persones)} captures** amb presència humana.")
        if not dubtes.empty:
            st.warning(f"⚠️ **REVISIÓ HUMANA RECOMANADA:** Hi ha **{len(dubtes)} deteccions amb confiança baixa/mitjana o indeterminades**. Revisa-les a la Pestanya 2.")
        for av in st.session_state.avisos_meteo:
            st.warning(f"🌦️ **Avís meteorològic:** {av}")

        st.dataframe(df_res, column_config=CONFIG_TAULA, use_container_width=True)

    with st.expander("📂 Importar històric des d'un arxiu CSV"):
        arxiu_csv = st.file_uploader("Puja un fitxer CSV amb les columnes del registre", type=["csv"])
        if arxiu_csv is not None:
            df_csv = pd.read_csv(arxiu_csv)
            st.dataframe(df_csv.head(), use_container_width=True)
            if st.button("💾 Incorporar CSV al Registre Global"):
                desar_dades_globals(df_csv, RUTA_LOCAL, COLUMNES, mode_online=mode_online)
                st.success(f"✅ S'han incorporat {len(df_csv)} registres al sistema!")

with tab2:
    st.subheader("📊 Registre Global, Validació Experta i Estàndard Científic")
    df_g = carregar_dades_globals(RUTA_LOCAL, COLUMNES, mode_online=mode_online)

    if df_g.empty:
        st.info("Encara no hi ha registres. Puja clips de càmera o un CSV a la Pestanya 1 per començar.")
    else:
        df_g = analitzar_coetanietat(df_g)

        col_f1, col_f2, col_f3 = st.columns(3)
        estacions_disp = ["Totes"] + sorted(df_g["estacio"].dropna().unique().tolist())
        especies_disp = ["Totes"] + sorted(df_g["especie"].dropna().unique().tolist())
        estatus_disp = ["Tots"] + sorted(df_g["estat_ecologic"].dropna().unique().tolist())

        filtre_estacio = col_f1.selectbox("📍 Filtra per Estació", estacions_disp)
        filtre_especie = col_f2.selectbox("🐾 Filtra per Espècie", especies_disp)
        filtre_estatus = col_f3.selectbox("🌿 Filtra per Estatus Ecològic", estatus_disp)

        df_filtrat = df_g.copy()
        if filtre_estacio != "Totes":
            df_filtrat = df_filtrat[df_filtrat["estacio"] == filtre_estacio]
        if filtre_especie != "Totes":
            df_filtrat = df_filtrat[df_filtrat["especie"] == filtre_especie]
        if filtre_estatus != "Tots":
            df_filtrat = df_filtrat[df_filtrat["estat_ecologic"] == filtre_estatus]

        temp_numerica = pd.to_numeric(df_filtrat["temp_c"], errors="coerce")
        temp_mitjana = f"{round(temp_numerica.mean(), 1)} °C" if not temp_numerica.dropna().empty else "N/D"
        alertes_inv = df_filtrat["estat_ecologic"].astype(str).str.contains("Invasora|Exòtica", na=False).sum()
        pendents_val = (df_filtrat["validacio"] == "⏳ Pendent").sum()

        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Registres mostrats", len(df_filtrat))
        m2.metric("Espècies úniques", df_filtrat["nom_cientific"].nunique())
        m3.metric("Alertes exòtiques/invasores", alertes_inv)
        m4.metric("Temp. mitjana / Pendents", f"{temp_mitjana} ({pendents_val} rev.)")

        if not df_filtrat.empty:
            especie_top = df_filtrat["especie"].value_counts().idxmax()
            accio_top = df_filtrat["accio"].value_counts().idxmax()
            st.info(
                f"📌 **Síntesi ecològica:** L'espècie més freqüent és **{especie_top}** "
                f"({df_filtrat['especie'].value_counts().max()} cites) i el comportament predominant és **{accio_top}**."
            )

        df_coords = df_filtrat[(df_filtrat["lat"] != "N/D") & (df_filtrat["lon"] != "N/D")].copy()
        if not df_coords.empty:
            df_coords["lat_num"] = pd.to_numeric(df_coords["lat"], errors="coerce")
            df_coords["lon_num"] = pd.to_numeric(df_coords["lon"], errors="coerce")
            df_coords = df_coords.dropna(subset=["lat_num", "lon_num"])

            if not df_coords.empty:
                st.markdown("#### 🗺️ Distribució Espacial de les Captures")
                df_coords["color_punt"] = df_coords["estat_ecologic"].apply(
                    lambda x: list((220, 38, 38)) if ("Invasora" in str(x) or "Exòtica" in str(x)) else list((16, 185, 129))
                )
                capa_det = pdk.Layer(
                    "ScatterplotLayer",
                    data=df_coords,
                    get_position=["lon_num", "lat_num"],
                    get_fill_color="color_punt",
                    get_radius=180,
                    radius_min_pixels=7,
                    radius_max_pixels=20,
                    pickable=True
                )
                st.pydeck_chart(
                    pdk.Deck(
                        layers=[capa_det],
                        initial_view_state=pdk.ViewState(
                            latitude=float(df_coords["lat_num"].mean()),
                            longitude=float(df_coords["lon_num"].mean()),
                            zoom=11
                        ),
                        tooltip={"text": "🐾 {especie} ({accio})\n📍 {estacio}\n📅 {data} {hora}\n🌡️ {temp_c}°C"}
                    ),
                    use_container_width=True
                )
                st.caption("🟢 Espècie autòctona / nova cita | 🔴 Alerta espècie invasora o exòtica")

        st.divider()
        col_g1, col_g2, col_g3 = st.columns(3)

        with col_g1:
            st.markdown("#### 🐾 Freqüència per Espècie")
            st.bar_chart(df_filtrat["especie"].value_counts())

        with col_g2:
            st.markdown("#### 🏃 Etograma (Accions)")
            st.bar_chart(df_filtrat["accio"].value_counts())

        with col_g3:
            st.markdown("#### 🌓 Activitat per Llum")
            st.bar_chart(df_filtrat["llum"].value_counts())

        st.divider()
        st.markdown("#### 🧑‍🔬 Taula de Revisió i Validació Experta (Editable)")
        st.caption("Pots modificar l'estat de **Validació Experta**, corregir l'espècie o l'estat sanitari i desar els canvis.")
                st.divider()
        st.markdown("#### 🧑‍🔬 Taula de Revisió i Validació Experta (Editable)")
        st.caption("Pots modificar l'estat de **Validació Experta**, corregir l'espècie o l'estat sanitari i desar els canvis.")

        CONFIG_EDITOR = {k: v for k, v in CONFIG_TAULA.items() if k != "fotograma"}
        df_per_editar = df_filtrat.drop(columns=["fotograma"], errors="ignore")

        df_editat = st.data_editor(
            df_per_editar,
            column_config=CONFIG_EDITOR,
            use_container_width=True,
            key="editor_validacio"
        )

        if st.button("💾 Desar canvis de validació"):
            df_g.update(df_editat)
            desar_dades_globals(df_g, RUTA_LOCAL, COLUMNES, mode_online=mode_online, sobreescriure=True)
            st.success("✅ Canvis de validació desats correctament!")

        st.divider()
        st.markdown("#### 📤 Exportació de Dades i Estàndards Científics")
        col_d1, col_d2, col_d3 = st.columns(3)

        with col_d1:
            csv_desc = df_editat.to_csv(index=False).encode("utf-8")
            st.download_button(
                label="⬇️ Descarregar CSV Complet",
                data=csv_desc,
                file_name=f"bioguardia_catalunya_{datetime.now().strftime('%Y%m%d')}.csv",
                mime="text/csv",
                use_container_width=True
            )

        with col_d2:
            buffer_excel = io.BytesIO()
            with pd.ExcelWriter(buffer_excel, engine="openpyxl") as writer:
                df_editat.to_excel(writer, index=False, sheet_name="Registre_Fauna")
            st.download_button(
                label="📊 Descarregar Excel (.xlsx)",
                data=buffer_excel.getvalue(),
                file_name=f"bioguardia_catalunya_{datetime.now().strftime('%Y%m%d')}.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                use_container_width=True
            )

        with col_d3:
            df_dwc = convertir_a_darwin_core(df_editat)
            dwc_csv = df_dwc.to_csv(index=False).encode("utf-8")
            st.download_button(
                label="🌍 Exportar Darwin Core (GBIF)",
                data=dwc_csv,
                file_name=f"bioguardia_darwin_core_{datetime.now().strftime('%Y%m%d')}.csv",
                mime="text/csv",
                use_container_width=True
            )

