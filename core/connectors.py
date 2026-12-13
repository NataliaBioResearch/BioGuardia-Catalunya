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
from google.oauth2.service_account import Credentials

BASE_GBIF = "https://gbif.org"
BASE_INAT = "https://inaturalist.org"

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
        # Mantenim resolució original a 2 FPS per llegir bé les lletres de les cantonades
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

def identificar_especie_ia(bytes_arxiu, mime_type, nom_arxiu=""):
    api_key = st.secrets.get("GEMINI_API_KEY") or os.environ.get("GEMINI_API_KEY")
    if not api_key:
        raise ValueError("Falta configurar GEMINI_API_KEY als Secrets de Streamlit.")

    client = genai.Client(api_key=api_key, vertexai=False)

    prompt = f"""
    Ets un biòleg expert en fauna i anàlisi de vídeos de fototrampeig (imatge i àudio).
    Nom de l'arxiu original: "{nom_arxiu}"

    TASCA PRINCIPAL:
    1. SEPARACIÓ DE SEQÜÈNCIES: Detecta cada tall d'escena independent on aparegui o se senti fauna. Si el mateix individu continua durant tot el clip sense talls, registra'l un sol cop; si hi ha un tall d'escena i apareix una nova captació, crea una entrada separada.
    2. IDENTIFICACIÓ VISUAL I ACÚSTICA: Identifica l'espècie tant per la imatge com pels SONS de la pista d'àudio (cants, vocalitzacions, trepitjades). Indica si la detecció és visual, acústica o ambdues.
    3. EXTRACCIÓ FLEXIBLE DE METADADES (OCR EN QUALSEVOL ZONA + NOM D'ARXIU - SENSE INVENTAR):
       - Escaneja TOTA la pantalla del vídeo (qualsevol cantonada, franja superior, franja inferior o text sobreimprès) ja que la posició canvia segons el model de càmera.
       - DATA I HORA: Llegeix la marca de temps impresa al vídeo. Converteix la data al format "YYYY-MM-DD" i l'hora a format 24h "HH:MM". Si no n'hi ha al vídeo, posa null. NO t'inventis ni simulis cap data ni hora.
       - UBICACIÓ / CÀMERA: Cerca qualsevol nom de lloc, municipi, reserva, coordenades GPS o codi de càmera escrit en qualsevol lloc de la pantalla. Si no hi ha ubicació escrita al vídeo, extreu-la del nom de l'arxiu ("{nom_arxiu}") si hi apareix clarament. Si no és enlloc, posa null.
       - FRANJA LUMÍNICA: Indica sempre la llum observable ("☀️ Dia", "🌑 Nit (infrarojos)" o "🌅 Crepuscle").

    Respon EXCLUSIVAMENT amb una LLISTA JSON vàlida amb aquestes claus exactes per a cada seqüència detectada:
    [
        {{
            "nom_comu": "Nom comú en català",
            "nom_cientific": "Gènere espècie",
            "confianca": "Alta/Mitjana/Baixa",
            "data": "YYYY-MM-DD o null",
            "hora": "HH:MM o null",
            "ubicacio": "Ubicació llegida al vídeo o extreta de l'arxiu, o null",
            "franja_llum": "☀️ Dia / 🌑 Nit (infrarojos) / 🌅 Crepuscle",
            "notes": "Modalitat (Visual/Acústica), detalls morfològics o sonors i comportament"
        }}
    ]
    """

    totes_deteccions = []

    if mime_type.startswith("video") and len(bytes_arxiu) > 15 * 1024 * 1024:
        fragments = preparar_fragments_alta_qualitat(bytes_arxiu, durada_fragment=25)
        for inici, fi, frag_bytes in fragments:
            resposta = client.models.generate_content(
                model="gemini-3.5-flash-lite",
                contents=[
                    types.Part.from_bytes(data=frag_bytes, mime_type="video/mp4"),
                    f"{prompt}\n(Tram del segon {inici} al {fi} del vídeo original)"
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
        model="gemini-3.5-flash-lite",
        contents=[
            types.Part.from_bytes(data=bytes_arxiu, mime_type=mime_type),
            prompt
        ],
        config=types.GenerateContentConfig(response_mime_type="application/json")
    )
    dades = json.loads(resposta.text)
    return [dades] if isinstance(dades, dict) else dades

def geolocalitzar_ubicacio(text_ubicacio, lat_defecte, lon_defecte):
    """Intenta obtenir coordenades reals si el text conté coordenades GPS o el nom d'un lloc."""
    if not text_ubicacio or str(text_ubicacio).lower() in ("null", "none", ""):
        return lat_defecte, lon_defecte

    # 1. Comprova si hi ha coordenades numèriques (ex: 41.758, 2.928)
    match_coords = re.search(r"(-?\d{1,2}\.\d+)[,\s]+(-?\d{1,3}\.\d+)", str(text_ubicacio))
    if match_coords:
        return float(match_coords.group(1)), float(match_coords.group(2))

    # 2. Comprova espais naturals de Catalunya (nou bloc)
    INDRETS_NATURALS = {
        "serralada de marina": (41.4830, 2.2660),
        "collserola": (41.4360, 2.0940),
        "montseny": (41.7730, 2.4110),
        "cadiretes": (41.7580, 2.9280),
        "aiguamolls": (42.2260, 3.0950),
        "delta de l'ebre": (40.7060, 0.7280),
        "garraf": (41.2910, 1.8830),
        "montserrat": (41.5930, 1.8370)
    }
    text_baix = str(text_ubicacio).lower()
    for clau, coords in INDRETS_NATURALS.items():
        if clau in text_baix:
            return coords

    # 3. Cerca el nom del municipi a l'API de geocodificació d'Open-Meteo
    try:
        nom_net = re.sub(r"[_-]", " ", str(text_ubicacio)).strip()
        url = "https://open-meteo.com"
        res = requests.get(url, params={"name": nom_net, "count": 1, "language": "ca"}, timeout=6).json()
        if res.get("results"):
            r = res["results"][0]
            return float(r["latitude"]), float(r["longitude"])
    except Exception:
        pass

    return lat_defecte, lon_defecte

def connectar_google_sheets():
    if "gcp_service_account" not in st.secrets or "GOOGLE_SHEET_URL" not in st.secrets:
        return None
    try:
        base_google = "https://googleapis.com"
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
    df_combinat = df_combinat.drop_duplicates(subset=["estacio", "data", "hora", "especie", "notes"])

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

def obtenir_meteo_horaria(lat, lon, data_str=None):
    """Consulta la meteorologia històrica si hi ha data real, o l'actual si no n'hi ha."""
    try:
        if data_str and re.match(r"^\d{4}-\d{2}-\d{2}$", str(data_str)):
            url = "https://open-meteo.com"
            params = {
                "latitude": lat,
                "longitude": lon,
                "start_date": data_str,
                "end_date": data_str,
                "hourly": "temperature_2m,relative_humidity_2m,precipitation",
                "timezone": "auto"
            }
        else:
            url = "https://open-meteo.com"
            params = {
                "latitude": lat,
                "longitude": lon,
                "hourly": "temperature_2m,relative_humidity_2m,precipitation",
                "timezone": "auto",
                "forecast_days": 1
            }

        resposta = requests.get(url, params=params, timeout=10).json()
        if "hourly" in resposta:
            df = pd.DataFrame(resposta["hourly"])
            df["hora_num"] = pd.to_datetime(df["time"]).dt.hour
            return df.set_index("hora_num")
    except Exception:
        pass
    return None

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
    params = {"taxon_name": nom_cientific, "lat": lat, "lng": lon, "radius": 50, "date_field": "observed", "interval": "month_of_year"}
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
    patro = re.search(r"(20\d{2})[-_]?(\d{2})[-_]?(\d{2})[\s_-]?(\d{2})[:-]?(\d{2})", nom_arxiu)
    if patro:
        any_c, mes, dia, hora, minut = patro.groups()
        return f"{any_c}-{mes}-{dia}", f"{hora}:{minut}"
    return None, None
