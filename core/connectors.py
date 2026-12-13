import re
import os
import json
import math
import base64
import ephem
import gspread
import imageio_ffmpeg
import requests
import tempfile
import time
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
    # Mamífers
    "Neovison vison": "Visó americà (Invasora - Alta prioritat)",
    "Neogale vison": "Visó americà (Invasora - Alta prioritat)",
    "Procyon lotor": "Ós rentador (Invasora - Alerta)",
    "Myocastor coypus": "Coipú (Invasora - Alerta)",
    "Nasua nasua": "Coatí (Invasora)",
    "Mustela putorius furo": "Fura (Invasora / Assilvestrada)",
    "Ammotragus lervia": "Arruí (Invasora)",
    "Ovis orientalis musimon": "Mufló (Invasora)",
    "Rattus norvegicus": "Rata comuna (Invasora)",
    "Rattus rattus": "Rata negra (Invasora)",
    # Aus
    "Myiopsitta monachus": "Cotorra argentina (Invasora)",
    "Psittacula krameri": "Cotorra de Kramer (Invasora)",
    "Estrilda astrild": "Bec de corall senegalès (Invasora)",
    "Estrilda troglodytes": "Bec de corall cuanegre (Invasora)",
    "Amandava amandava": "Bengali vermell (Invasora)",
    "Euplectes afer": "Teixidor daurat (Invasora)",
    "Ploceus melanocephalus": "Teixidor de cap negre (Invasora)",
    "Leiothrix lutea": "Rossinyol del Japó (Invasora)",
    "Alopochen aegyptiaca": "Oca del Nil (Invasora)",
    "Oxyura jamaicensis": "Ànec de Jamaica (Invasora - Alta prioritat)",
    "Threskiornis aethiopicus": "Ibis sagrat (Invasora)",
    # Rèptils i Amfibis
    "Trachemys scripta": "Tortuga de Florida (Invasora)",
    "Pseudemys peninsularis": "Tortuga de península (Invasora)",
    "Graptemys pseudogeographica": "Tortuga mapa (Invasora)",
    "Chrysemys picta": "Tortuga pintada (Invasora)",
    "Lithobates catesbeianus": "Granota toro (Invasora - Alta prioritat)",
    "Xenopus laevis": "Granota d'ungles africana (Invasora)",
    # Insectes i Invertebrats
    "Vespa velutina": "Vespa asiàtica (Invasora)",
    "Cydalima perspectalis": "Papallona del boix (Invasora)",
    "Rhynchophorus ferrugineus": "Morrut de les palmeres (Invasora)",
    "Paysandisia archon": "Papallona de les palmeres (Invasora)",
    "Aedes albopictus": "Mosquit tigre (Invasora)",
    "Procambarus clarkii": "Cranc de riu americà (Invasora)",
    "Pacifastacus leniusculus": "Cranc senyal (Invasora)",
    "Pomacea maculata": "Cargol poma (Invasora - Alta prioritat)",
    "Dreissena polymorpha": "Musclo zebrat (Invasora)"
}

def avaluar_estatus_ecologic(nom_cientific, lat, lon, cataleg_local):
    """Combina el catàleg legal català amb la consulta en temps real a iNaturalist."""
    if nom_cientific in ESPECIES_INVASORES_CAT:
        return f"🚨 {ESPECIES_INVASORES_CAT[nom_cientific]}"

    try:
        params = {
            "taxon_name": nom_cientific,
            "lat": lat,
            "lng": lon,
            "radius": 50,
            "per_page": 1
        }
        res = requests.get(f"{BASE_INAT}/observations", params=params, timeout=6).json()
        resultats = res.get("results", list())
        if resultats:
            taxon = resultats[0].get("taxon", dict())
            if taxon.get("introduced"):
                return "⚠️ Exòtica / Introduïda (iNaturalist)"
            if taxon.get("native"):
                return "✅ Autòctona (iNaturalist)"
    except Exception:
        pass

    return "✅ Autòctona" if nom_cientific in cataleg_local else "🆕 Nova cita local"

def icona_audio_base64():
    """Genera una miniatura JPEG en base64 per a deteccions acústiques o sense fotograma."""
    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
    with tempfile.NamedTemporaryFile(delete=False, suffix=".jpg") as tmp_out:
        ruta_img = tmp_out.name
    try:
        # Genera un fotograma JPEG fosc amb una forma d'ona sonora blava al centre
        comanda = [
            ffmpeg_exe, "-y",
            "-f", "lavfi", "-i", "anoisesrc=color=pink:amplitude=0.5:d=1",
            "-filter_complex", "showwavespic=s=320x180:colors=#38bdf8",
            "-frames:v", "1", ruta_img
        ]
        subprocess.run(comanda, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        if os.path.exists(ruta_img):
            with open(ruta_img, "rb") as f:
                b64 = base64.b64encode(f.read()).decode("utf-8")
            return f"data:image/jpeg;base64,{b64}"
    except Exception:
        pass
    finally:
        if os.path.exists(ruta_img):
            os.remove(ruta_img)
    return ""

def extreure_fotograma_base64(bytes_arxiu, segon_exacte):
    """Extreu 1 fotograma en el segon indicat i el retorna en base64 per a Streamlit."""
    with tempfile.NamedTemporaryFile(delete=False, suffix=".mp4") as tmp_in:
        tmp_in.write(bytes_arxiu)
        ruta_in = tmp_in.name
    ruta_img = ruta_in.replace(".mp4", ".jpg")
    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
    try:
        seg = max(0.0, float(segon_exacte))
        comanda = [
            ffmpeg_exe, "-y", "-ss", str(seg), "-i", ruta_in,
            "-frames:v", "1", "-vf", "scale=320:-1", "-q:v", "4",
            ruta_img
        ]
        subprocess.run(comanda, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        if not os.path.exists(ruta_img) and seg > 1.5:
            comanda[3] = str(seg - 1.5)
            subprocess.run(comanda, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        if os.path.exists(ruta_img):
            with open(ruta_img, "rb") as f:
                b64 = base64.b64encode(f.read()).decode("utf-8")
            return f"data:image/jpeg;base64,{b64}"
        subprocess.run(comanda, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        if not os.path.exists(ruta_img) and seg > 1.5:
            comanda[3] = str(seg - 1.5)
        subprocess.run(comanda, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except Exception:
        pass
    finally:
        if os.path.exists(ruta_in):
            os.remove(ruta_in)
        if os.path.exists(ruta_img):
            os.remove(ruta_img)
    return None

def preparar_fragments_alta_qualitat(bytes_arxiu, durada_fragment=25):
    with tempfile.NamedTemporaryFile(delete=False, suffix=".mp4") as tmp_in:
        tmp_in.write(bytes_arxiu)
        ruta_in = tmp_in.name

    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
    fragments_bytes = list()

    try:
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

def cridar_gemini_segur(client, continguts, config):
    models_disponibles = ["gemini-3.5-flash-lite", "gemini-3.5-flash"]
    for intent in range(3):
        model_actual = models_disponibles[intent % len(models_disponibles)]
        try:
            return client.models.generate_content(
                model=model_actual,
                contents=continguts,
                config=config
            )
        except Exception as e:
            if "503" in str(e) or "UNAVAILABLE" in str(e) or "429" in str(e):
                time.sleep(3 * (intent + 1))
                continue
            raise e
    raise RuntimeError("Els servidors de Gemini estan saturats temporalment. Torna-ho a provar d'aquí a 1 minut.")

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
    2. IDENTIFICACIÓ VISUAL I ACÚSTICA: Identifica l'espècie tant per la imatge com pels SONS de la pista d'àudio. Indica el segon exacte ("segon_fotograma") dins del clip on l'animal es veu més nítid.
    3. EXTRACCIÓ FLEXIBLE DE METADADES (OCR EN QUALSEVOL ZONA + NOM D'ARXIU - SENSE INVENTAR):
       - Escaneja TOTA la pantalla del vídeo (qualsevol cantonada o franja).
       - DATA I HORA: Llegeix la marca de temps impresa al vídeo ("YYYY-MM-DD" i "HH:MM"). Si no n'hi ha, posa null. NO t'inventis res.
       - UBICACIÓ / CÀMERA: Llegeix el nom de lloc, reserva o coordenades GPS escrites a la pantalla o al nom de l'arxiu ("{nom_arxiu}"). Si no n'hi ha, posa null.
       - FRANJA LUMÍNICA: Indica sempre la llum observable ("☀️ Dia", "🌑 Nit (infrarojos)" o "🌅 Crepuscle").

    Respon EXCLUSIVAMENT amb una LLISTA JSON vàlida amb aquestes claus exactes:
    [
        {{
            "nom_comu": "Nom comú en català",
            "nom_cientific": "Gènere espècie",
            "confianca": "Alta/Mitjana/Baixa",
            "segon_fotograma": 2.5,
            "data": "YYYY-MM-DD o null",
            "hora": "HH:MM o null",
            "ubicacio": "Ubicació llegida al vídeo o extreta de l'arxiu, o null",
            "franja_llum": "☀️ Dia / 🌑 Nit (infrarojos) / 🌅 Crepuscle",
            "notes": "Modalitat (Visual/Acústica), detalls morfològics o sonors i comportament"
        }}
    ]
    """

    totes_deteccions = list()
    config_json = types.GenerateContentConfig(response_mime_type="application/json")

    if mime_type.startswith("video") and len(bytes_arxiu) > 15 * 1024 * 1024:
        fragments = preparar_fragments_alta_qualitat(bytes_arxiu, durada_fragment=25)
        for inici, fi, frag_bytes in fragments:
            continguts_frag = [
                types.Part.from_bytes(data=frag_bytes, mime_type="video/mp4"),
                f"{prompt}\n(Tram del segon {inici} al {fi} del vídeo original)"
            ]
            resposta = cridar_gemini_segur(client, continguts_frag, config_json)
            dades = json.loads(resposta.text)
            if isinstance(dades, dict):
                dades = [dades]
            for item in dades:
                notes_txt = item.get("notes", "")
                if "acústica" in notes_txt.lower() and "visual" not in notes_txt.lower():
                    item["fotograma"] = icona_audio_base64()
                else:
                    seg_rel = float(item.get("segon_fotograma") or 1.0)
                    item["fotograma"] = extreure_fotograma_base64(bytes_arxiu, inici + seg_rel) or icona_audio_base64()
                item["notes"] = f"[{inici}s-{fi}s] " + notes_txt
                totes_deteccions.append(item)
        return totes_deteccions

    continguts_curt = [
        types.Part.from_bytes(data=bytes_arxiu, mime_type=mime_type),
        prompt
    ]
    resposta = cridar_gemini_segur(client, continguts_curt, config_json)
    dades = json.loads(resposta.text)
    llista = [dades] if isinstance(dades, dict) else dades
    for item in llista:
        notes_txt = item.get("notes", "")
        if mime_type.startswith("audio") or ("acústica" in notes_txt.lower() and "visual" not in notes_txt.lower()):
            item["fotograma"] = icona_audio_base64()
        elif mime_type.startswith("video"):
            seg_rel = float(item.get("segon_fotograma") or 1.0)
            item["fotograma"] = extreure_fotograma_base64(bytes_arxiu, seg_rel) or icona_audio_base64()
        elif mime_type.startswith("image"):
            b64 = base64.b64encode(bytes_arxiu).decode("utf-8")
            item["fotograma"] = f"data:{mime_type};base64,{b64}"
        else:
            item["fotograma"] = icona_audio_base64()
    return llista

def geolocalitzar_ubicacio(text_ubicacio, lat_defecte, lon_defecte):
    if not text_ubicacio or str(text_ubicacio).lower() in ("null", "none", ""):
        return lat_defecte, lon_defecte

    match_coords = re.search(r"(-?\d{1,2}\.\d+)[,\s]+(-?\d{1,3}\.\d+)", str(text_ubicacio))
    if match_coords:
        return float(match_coords.group(1)), float(match_coords.group(2))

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
            df = pd.DataFrame(registres)
            for col in columnes:
                if col not in df.columns:
                    df[col] = ""
            return df[columnes]
        return pd.DataFrame(columns=columnes)
    if os.path.exists(ruta_local):
        df = pd.read_csv(ruta_local)
        for col in columnes:
            if col not in df.columns:
                df[col] = ""
        return df[columnes]
    return pd.DataFrame(columns=columnes)

def desar_dades_globals(df_nou, ruta_local, columnes):
    df_actual = carregar_dades_globals(ruta_local, columnes)
    df_combinat = pd.concat([df_actual, df_nou], ignore_index=True)
    df_combinat = df_combinat.drop_duplicates(subset=["estacio", "data", "hora", "especie", "notes"])

    full = connectar_google_sheets()
    if full is not None:
        full.clear()
        df_net = df_combinat.drop(columns=["fotograma"], errors="ignore").fillna("")
        dades_llista = [df_net.columns.values.tolist()] + df_net.values.tolist()
        full.update(dades_llista)
    else:
        df_combinat.to_csv(ruta_local, index=False)

def descobrir_biodiversitat_local(lat, lon, radi_km=10, max_especies=15):
    params = {"lat": lat, "lng": lon, "radius": radi_km, "per_page": max_especies}
    try:
        res = requests.get(f"{BASE_INAT}/observations/species_counts", params=params, timeout=10).json()
        cataleg = dict()
        for item in res.get("results", list()):
            taxon = item.get("taxon", dict())
            nom_cien = taxon.get("name")
            nom_comu = taxon.get("preferred_common_name") or nom_cien
            if nom_cien:
                cataleg[nom_cien] = {"nom_comu": nom_comu, "observacions_zona": item.get("count", 0)}
        return cataleg
    except Exception:
        return dict()

def obtenir_meteo_horaria(lat, lon, data_str=None):
    """Consulta la meteorologia històrica real (archive-api) o la previsió d'avui."""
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
        dades = requests.get(f"{BASE_INAT}/observations/histogram", params=params, timeout=8).json().get("results", dict()).get("month_of_year", dict())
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
        for item in res.get("results", list()):
            coords = item.get("geojson", dict()).get("coordinates")
            if coords and len(coords) == 2:
                taxon = item.get("taxon") or dict()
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
