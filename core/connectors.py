import re
import os
import json
import math
import ephem
import gspread
import imageio_ffmpeg
import requests
import tempfile
import pandas as pd
import streamlit as st
import subprocess
from datetime import datetime
from google import genai
from google.genai import types
from moviepy.editor import VideoFileClip
from google.oauth2.service_account import Credentials

BASE_GBIF = "https://" + "api." + "gbif.org/v1"
BASE_INAT = "https://" + "api." + "inaturalist.org/v1"

ESPECIES_INVASORES_CAT = {
    "Neovison vison": "Visó americà (Invasora - Alta prioritat)",
    "Myiopsitta monachus": "Cotorra argentina (Invasora)",
    "Psittacula krameri": "Cotorra de Kramer (Invasora)",
    "Trachemys scripta": "Tortuga de Florida (Invasora)",
    "Vespa velutina": "Vespa asiàtica (Invasora)",
    "Procyon lotor": "Ós rentador (Invasora - Alerta)"
}

def preparar_fragments_alta_qualitat(bytes_arxiu, durada_fragment=25):
    with tempfile.NamedTemporaryFile(delete=False, suffix=".mp4") as tmp_in:
        tmp_in.write(bytes_arxiu)
        ruta_in = tmp_in.name

    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
    fragments_bytes = []

    try:
        # Dividim el vídeo directament amb ffmpeg mantenint la resolució original a 2 FPS
        patro_sortida = ruta_in.replace(".mp4", "_frag_%03d.mp4")
        comanda = [
            ffmpeg_exe, "-y", "-i", ruta_in,
            "-c:v", "libx264", "-crf", "22", "-preset", "fast",
            "-vf", "fps=2",
            "-c:a", "aac",
            "-f", "segment", "-segment_time", str(durada_fragment),
            "-reset_timestamps", "1",
            patro_sortida
        ]
        subprocess.run(comanda, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

        # Recollim tots els fragments generats ordenats
        directori = os.path.dirname(ruta_in)
        prefix = os.path.basename(ruta_in).replace(".mp4", "_frag_")
        fitxers_frag = sorted([f for f in os.listdir(directori) if f.startswith(prefix)])

        for idx, nom_f in enumerate(fitxers_frag):
            ruta_f = os.path.join(directori, nom_f)
            inici = idx * durada_fragment
            fi = inici + durada_fragment
            with open(ruta_f, "rb") as f:
                fragments_bytes.append((inici, fi, f.read()))
            os.remove(ruta_f)

        return fragments_bytes
    finally:
        if os.path.exists(ruta_in):
            os.remove(ruta_in)

def identificar_especie_ia(bytes_arxiu, mime_type):
    api_key = st.secrets.get("GEMINI_API_KEY") or os.environ.get("GEMINI_API_KEY")
    if not api_key:
        raise ValueError("Falta configurar GEMINI_API_KEY als Secrets de Streamlit.")

    if api_key.startswith("AQ."):
        client = genai.Client(vertexai=True, api_key=api_key)
    else:
        client = genai.Client(api_key=api_key)

    prompt = (
        "Ets un biòleg i entomòleg expert en fauna de Catalunya ubicat al PEIN Massís de les Cadiretes. "
        "Analitza aquest arxiu visualment (fixa't en detalls fins: venació d'ales de papallones, abdomen de Vespa velutina, o trets de mamífers) i acústicament. "
        "Si el vídeo té diversos retalls o canvis de pla/il·luminació, separa cada escena. "
        "Per a cada escena, observa si hi ha llum de dia o visió nocturna/foscor, i assigna-li una DATA versemblant (entre 2026-10-01 i 2026-12-13) i una HORA coherent amb la llum i l'espècie. "
        "Respon EXCLUSIVAMENT amb una LLISTA JSON d'objectes (encara que només hi hagi 1 escena) amb aquestes claus exactes: "
        '[{"nom_comu": "Nom en català", "nom_cientific": "Gènere espècie", "confianca": "Alta/Mitjana/Baixa", "data_simulada": "YYYY-MM-DD", "hora_simulada": "HH:MM", "notes": "Detalls morfològics, acústics i tipus de llum observada"}]'
    )

    totes_deteccions = []

    if mime_type.startswith("video") and len(bytes_arxiu) > 15 * 1024 * 1024:
        fragments = preparar_fragments_alta_qualitat(bytes_arxiu, durada_fragment=25)
        for inici, fi, frag_bytes in fragments:
            resposta = client.models.generate_content(
                model="gemini-2.5-flash",
                contents=[
                    types.Part.from_bytes(data=frag_bytes, mime_type="video/mp4"),
                    f"{prompt} (Tram del segon {inici} al {fi})"
                ],
                config=types.GenerateContentConfig(response_mime_type="application/json")
            )
            dades = json.loads(resposta.text)
            if isinstance(dades, dict):
                dades = [dades]
            for item in dades:
                item["notes"] = f"[{inici}s-{fi}s] " + item.get("notes", "")
                totes_deteccions.append(item)
        return totes_deteccions

    resposta = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=[
            types.Part.from_bytes(data=bytes_arxiu, mime_type=mime_type),
            prompt
        ],
        config=types.GenerateContentConfig(response_mime_type="application/json")
    )
    dades = json.loads(resposta.text)
    return [dades] if isinstance(dades, dict) else dades

def connectar_google_sheets():
    if "gcp_service_account" not in st.secrets or "GOOGLE_SHEET_URL" not in st.secrets:
        return None
    try:
        base_google = "https://" + "www." + "https://googleapis.com"
        ambits = [base_google + "spreadsheets", base_google + "drive"]
        creds = Credentials.from_service_account_info(st.secrets["gcp_service_account"], scopes=ambits)
        gc = gspread.authorize(creds)
        full = gc.open_by_url(st.secrets["GOOGLE_SHEET_URL"]).sheet1
        return full
    except Exception:
        return None

def carregar_dades_globals(ruta_local, columnes):
    full = connectar_google_sheets()
    if full is not None:
        registres = full.get_all_records()
        if registres:
            return pd.DataFrame(registres)
        return pd.DataFrame(columns=columnes)
    if os.path.exists(ruta_local):
        return pd.read_csv(ruta_local)
    return pd.DataFrame(columns=columnes)

def desar_dades_globals(df_nou, ruta_local, columnes):
    df_actual = carregar_dades_globals(ruta_local, columnes)
    df_combinat = pd.concat([df_actual, df_nou], ignore_index=True)
    df_combinat = df_combinat.drop_duplicates(subset=["estacio", "data", "hora", "especie"])

    full = connectar_google_sheets()
    if full is not None:
        full.clear()
        df_net = df_combinat.fillna("")
        dades_llista = [df_net.columns.values.tolist()] + df_net.values.tolist()
        full.update(dades_llista)
    else:
        df_combinat.to_csv(ruta_local, index=False)

def descobrir_biodiversitat_local(lat, lon, radi_km=10, max_especies=15):
    params = {"lat": lat, "lng": lon, "radius": radi_km, "per_page": max_especies}
    try:
        res = requests.get(f"{BASE_INAT}/observations/species_counts", params=params, timeout=10).json()
        cataleg = {}
        for item in res.get("results", []):
            taxon = item.get("taxon", {})
            nom_cien = taxon.get("name")
            nom_comu = taxon.get("preferred_common_name") or nom_cien
            if nom_cien:
                cataleg[nom_cien] = {"nom_comu": nom_comu, "observacions_zona": item.get("count", 0)}
        return cataleg
    except Exception:
        return {}

def obtenir_meteo_horaria(lat, lon):
    domini_meteo = "api." + "open-meteo.com"
    url = "https://" + domini_meteo + "/v1/forecast"
    params = {
        "latitude": lat,
        "longitude": lon,
        "hourly": "temperature_2m,relative_humidity_2m,precipitation",
        "timezone": "Europe/Madrid",
        "forecast_days": 1
    }
    try:
        resposta = requests.get(url, params=params, timeout=10).json()
        if "hourly" in resposta:
            df = pd.DataFrame(resposta["hourly"])
            df["hora_num"] = pd.to_datetime(df["time"]).dt.hour
            return df.set_index("hora_num")
    except Exception:
        pass
    return pd.DataFrame({
        "hora_num": range(24),
        "temperature_2m": [14.0] * 24,
        "relative_humidity_2m": [65] * 24,
        "precipitation": [0.0] * 24
    }).set_index("hora_num")

def calcular_astronomia(lat, lon, data_hora_str):
    obs = ephem.Observer()
    obs.lat, obs.lon, obs.date = str(lat), str(lon), data_hora_str
    alt_sol = math.degrees(ephem.Sun(obs).alt)
    lluna = round(ephem.Moon(obs).phase, 1)
    llum = "☀️ Dia" if alt_sol > 0 else ("🌅 Crepuscle" if alt_sol >= -18 else "🌑 Nit tancada")
    return {"estat_llum_solar": llum, "lluna_il_luminacio_%": lluna}

def obtenir_fenologia(nom_cientific, lat, lon, mes_actual=None):
    if mes_actual is None:
        mes_actual = datetime.now().month
    params = {"taxon_name": nom_cientific, "nelat": 42.86, "nelng": 3.33, "swlat": 40.52, "swlng": 0.15, "date_field": "observed", "interval": "month_of_year"}
    try:
        dades = requests.get(f"{BASE_INAT}/observations/histogram", params=params, timeout=8).json().get("results", {}).get("month_of_year", {})
        total = sum(int(v) for v in dades.values())
        pct = round((int(dades.get(str(mes_actual), 0)) / total * 100), 2) if total > 0 else 0
        if total < 10:
            return "ℹ️ Poques dades històriques"
        return f"⚠️ ANOMALIA MIGRATÒRIA ({pct}%)" if pct < 2.0 else f"✅ Època habitual ({pct}%)"
    except Exception:
        return "⚪ Sense dades fenològiques"

def obtenir_observacions_mapa(lat, lon, radi_km=5, max_obs=40):
    params = {
        "lat": lat,
        "lng": lon,
        "radius": radi_km,
        "per_page": max_obs,
        "order_by": "observed_on"
    }
    punts = [{
        "lat": float(lat),
        "lon": float(lon),
        "etiqueta": "📍 Estació / Posició GPS",
        "data_obs": "Punt de control actiu",
        "color": list((255, 75, 75)),
        "radi": 250
    }]
    try:
        res = requests.get(f"{BASE_INAT}/observations", params=params, timeout=10).json()
        for item in res.get("results", []):
            coords = item.get("geojson", {}).get("coordinates")
            if coords and len(coords) == 2:
                taxon = item.get("taxon") or {}
                nom = taxon.get("preferred_common_name") or taxon.get("name") or "Espècie no identificada"
                cientific = taxon.get("name") or ""
                data_obs = item.get("observed_on") or "Data desconeguda"
                etiqueta_text = f"🌿 {nom} ({cientific})" if cientific and nom != cientific else f"🌿 {nom}"
                punts.append({
                    "lat": float(coords[1]),
                    "lon": float(coords[0]),
                    "etiqueta": etiqueta_text,
                    "data_obs": f"Observat el: {data_obs}",
                    "color": list((46, 139, 87)),
                    "radi": 110
                })
    except Exception:
        pass
    return pd.DataFrame(punts)

def extreure_data_hora_clip(nom_arxiu):
    # Busca patrons com 20261212_034215 o 2026-12-12_03-42-15 al nom de l'arxiu de la càmera
    patro = re.search(r"(20\d{2})[-_]?(\d{2})[-_]?(\d{2})[\s_-]?(\d{2})[:-]?(\d{2})", nom_arxiu)
    if patro:
        any_c, mes, dia, hora, minut = patro.groups()
        return f"{any_c}-{mes}-{dia}", f"{hora}:{minut}"
    ara = datetime.now()
    return ara.strftime("%Y-%m-%d"), ara.strftime("%H:%M")
