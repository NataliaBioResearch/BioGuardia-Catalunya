import re
import os
import cv2
import json
import math
import time
import base64
import ephem
import gspread
import numpy as np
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

try:
    import torch
    from PIL import Image
    from torchvision.models import mobilenet_v3_small, MobileNet_V3_Small_Weights
    TORCH_DISPONIBLE = True
except Exception:
    TORCH_DISPONIBLE = False

BASE_GBIF = "https://" + "api.gbif.org" + "/v1"
BASE_INAT = "https://" + "api.inaturalist.org" + "/v1"

ESPECIES_INVASORES_CAT = {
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
    "Trachemys scripta": "Tortuga de Florida (Invasora)",
    "Pseudemys peninsularis": "Tortuga de península (Invasora)",
    "Graptemys pseudogeographica": "Tortuga mapa (Invasora)",
    "Chrysemys picta": "Tortuga pintada (Invasora)",
    "Lithobates catesbeianus": "Granota toro (Invasora - Alta prioritat)",
    "Xenopus laevis": "Granota d'ungles africana (Invasora)",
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

def avaluar_estatus_ecologic(nom_cientific, lat, lon, cataleg_local, mode_online=True):
    """Combina el catàleg legal català amb la consulta en temps real a iNaturalist."""
    if not nom_cientific or str(nom_cientific).lower() in ("indeterminat", "desconeguda"):
        return "⚪ Pendent d'identificació"
    if nom_cientific in ESPECIES_INVASORES_CAT:
        return f"🚨 {ESPECIES_INVASORES_CAT[nom_cientific]}"

    if mode_online:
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

    if not mode_online:
        return "📴 No catalogada com a invasora (Offline)"
    return "✅ Autòctona" if nom_cientific in cataleg_local else "🆕 Nova cita local"

def obtenir_info_taxon_uicn(nom_cientific, mode_online=True):
    """Obté el grup taxonòmic i l'estat de conservació UICN des d'iNaturalist."""
    if not nom_cientific or str(nom_cientific).lower() in ("indeterminat", "desconeguda"):
        return "Indeterminat", "⚪ No avaluat"
    if not mode_online:
        return "🌿 Fauna (Offline)", "📴 Sense consulta UICN"
    try:
        res = requests.get(f"{BASE_INAT}/taxa", params={"q": nom_cientific, "per_page": 1}, timeout=6).json()
        resultats = res.get("results", list())
        if resultats:
            t = resultats[0]
            grup = t.get("iconic_taxon_name", "Fauna")
            traduccions_grup = {
                "Mammalia": "🐾 Mamífers", "Aves": "🦅 Aus", "Reptilia": "🦎 Rèptils",
                "Amphibia": "🐸 Amfibis", "Insecta": "🐝 Insectes", "Arachnida": "🕷️ Aràcnids"
            }
            grup_cat = traduccions_grup.get(grup, f"🌿 {grup}")
            uicn = (t.get("conservation_status") or dict()).get("status_name", "")
            estat_uicn = f"⚠️ {uicn.capitalize()}" if uicn else "🟢 Risc mínim / Sense amenaça"
            return grup_cat, estat_uicn
    except Exception:
        pass
    return "🌿 Fauna", "⚪ Sense dades UICN"

def anonimitzar_rgpd_imatge(ruta_img, forcar_difuminat=False):
    """Detecta cares/persones amb OpenCV i les difumina per complir el RGPD."""
    try:
        img = cv2.imread(ruta_img)
        if img is None:
            return False
        if forcar_difuminat:
            img_blur = cv2.GaussianBlur(img, (51, 51), 0)
            cv2.imwrite(ruta_img, img_blur)
            return True

        gris = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        cascades = [
            cv2.data.haarcascades + "haarcascade_frontalface_default.xml",
            cv2.data.haarcascades + "haarcascade_fullbody.xml"
        ]
        detectat = False
        for ruta_xml in cascades:
            if os.path.exists(ruta_xml):
                detector = cv2.CascadeClassifier(ruta_xml)
                zones = detector.detectMultiScale(gris, scaleFactor=1.1, minNeighbors=4, minSize=(25, 25))
                for (x, y, w, h) in zones:
                    regio = img[y:y+h, x:x+w]
                    img[y:y+h, x:x+w] = cv2.GaussianBlur(regio, (51, 51), 0)
                    detectat = True
        if detectat:
            cv2.imwrite(ruta_img, img)
        return detectat
    except Exception:
        return False

def icona_audio_base64():
    """Genera una miniatura JPEG en base64 per a deteccions acústiques."""
    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
    with tempfile.NamedTemporaryFile(delete=False, suffix=".jpg") as tmp_out:
        ruta_img = tmp_out.name
    try:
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

def extreure_fotograma_base64(bytes_arxiu, segon_exacte, forcar_rgpd=False):
    """Extreu 1 fotograma, aplica anonimització RGPD si cal i el retorna en base64."""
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
            anonimitzar_rgpd_imatge(ruta_img, forcar_difuminat=forcar_rgpd)
            with open(ruta_img, "rb") as f:
                b64 = base64.b64encode(f.read()).decode("utf-8")
            return f"data:image/jpeg;base64,{b64}"
    except Exception:
        pass
    finally:
        if os.path.exists(ruta_in):
            os.remove(ruta_in)
        if os.path.exists(ruta_img):
            os.remove(ruta_img)
    return None

@st.cache_resource
def carregar_model_cnn_offline():
    """Carrega la xarxa neuronal convolucional local (MobileNetV3) per a Mode Offline/Baseline."""
    if not TORCH_DISPONIBLE:
        return None, None
    pesos = MobileNet_V3_Small_Weights.DEFAULT
    model = mobilenet_v3_small(weights=pesos)
    model.eval()
    return model, pesos

def classificar_offline_cnn(bytes_arxiu, mime_type, nom_arxiu=""):
    """Executa detecció 100% local (sense internet) amb MobileNetV3 + anàlisi de lluminositat."""
    data_f, hora_f = extreure_data_hora_clip(nom_arxiu)
    if mime_type.startswith("audio"):
        return [{
            "nom_comu": "Detecció acústica local",
            "nom_cientific": "Indeterminat",
            "confianca": "Baixa",
            "accio": "Canta / Vocalitza",
            "agrupacio": "Indeterminat",
            "edat_sexe": "Indeterminat",
            "estat_sanitari": "⚪ No avaluat (Àudio)",
            "data": data_f,
            "hora": hora_f,
            "ubicacio": None,
            "franja_llum": "⚪ No aplicable (Àudio)",
            "fotograma": icona_audio_base64(),
            "persona_detectada": False,
            "notes": "[Mode Offline Edge] Pista d'àudio enregistrada sense connexió."
        }]

    if mime_type.startswith("video"):
        b64_img = extreure_fotograma_base64(bytes_arxiu, 2.0)
    else:
        with tempfile.NamedTemporaryFile(delete=False, suffix=".jpg") as tmp:
            tmp.write(bytes_arxiu)
            ruta_tmp = tmp.name
        anonimitzar_rgpd_imatge(ruta_tmp)
        with open(ruta_tmp, "rb") as f:
            b64_img = f"data:image/jpeg;base64,{base64.b64encode(f.read()).decode('utf-8')}"
        os.remove(ruta_tmp)

    nom_pred = "Indeterminat"
    conf_pred = "Baixa"
    llum_det = "☀️ Dia"

    if b64_img and "," in b64_img:
        raw_bytes = base64.b64decode(b64_img.split(",")[1])
        arr = np.frombuffer(raw_bytes, np.uint8)
        frame = cv2.imdecode(arr, cv2.IMREAD_COLOR)
        if frame is not None:
            hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
            saturacio_mitjana = float(hsv[:, :, 1].mean())
            brillantor_mitjana = float(hsv[:, :, 2].mean())
            if saturacio_mitjana < 18:
                llum_det = "🌑 Nit (infrarojos)"
            elif brillantor_mitjana < 75:
                llum_det = "🌅 Crepuscle"

            model, pesos = carregar_model_cnn_offline()
            if model is not None:
                img_pil = Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
                preprocess = pesos.transforms()
                batch = preprocess(img_pil).unsqueeze(0)
                with torch.no_grad():
                    preds = model(batch).squeeze(0).softmax(0)
                    class_id = int(preds.argmax().item())
                    score = float(preds[class_id].item())
                    etiqueta_en = pesos.meta["categories"][class_id]
                    nom_pred = f"{etiqueta_en} (CNN Local)"
                    conf_pred = "Alta" if score > 0.6 else ("Mitjana" if score > 0.25 else "Baixa")

    return [{
        "nom_comu": nom_pred,
        "nom_cientific": nom_pred,
        "confianca": conf_pred,
        "accio": "Indeterminat (Offline)",
        "agrupacio": "Indeterminat",
        "edat_sexe": "Indeterminat",
        "estat_sanitari": "⚪ No avaluat (Offline)",
        "data": data_f,
        "hora": hora_f,
        "ubicacio": None,
        "franja_llum": llum_det,
        "fotograma": b64_img or "",
        "persona_detectada": False,
        "notes": "[Mode Offline Edge - MobileNetV3] Processat localment sense connexió a internet."
    }]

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
    for intent in range(4):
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

def identificar_especie_ia(bytes_arxiu, mime_type, nom_arxiu="", mode_online=True):
    if not mode_online:
        return classificar_offline_cnn(bytes_arxiu, mime_type, nom_arxiu=nom_arxiu)

    api_key = st.secrets.get("GEMINI_API_KEY") or os.environ.get("GEMINI_API_KEY")
    if not api_key:
        raise ValueError("Falta configurar GEMINI_API_KEY als Secrets de Streamlit.")

    client = genai.Client(api_key=api_key, vertexai=False)

    prompt = f"""
    Ets un biòleg expert en fauna, etologia i sanitat animal analitzant vídeos de fototrampeig (imatge i àudio).
    Nom de l'arxiu original: "{nom_arxiu}"

    TASCA PRINCIPAL:
    1. SEPARACIÓ DE SEQÜÈNCIES: Detecta cada tall d'escena independent on aparegui o se senti fauna o persones. Si el mateix individu continua durant tot el clip sense talls, registra'l un sol cop; si hi ha un tall d'escena i apareix una nova captació, crea una entrada separada.
    2. IDENTIFICACIÓ VISUAL I ACÚSTICA: Identifica l'espècie tant per la imatge com pels SONS de la pista d'àudio. Indica el segon exacte ("segon_fotograma") dins del clip on l'animal es veu més nítid. Si apareix un humà, marca "persona_detectada": true i "nom_comu": "Humà (Anonimitzat RGPD)".
    3. ETOLOGIA, DEMOGRAFIA I ESTAT SANITARI:
       - "accio": Tria o combina l'acció principal (Camina, Corre, Menja / Cerca aliment, Beu, Explora la càmera, Defeca / Micciona / Marca, Aturat / Vigila, Canta / Vocalitza).
       - "agrupacio": Indica el recompte i estructura (ex: "Solitari (1 ind.)", "Parella (2 ind.)", "Femella amb cries (3 ind.)", "Grup (4+ ind.)").
       - "edat_sexe": Estima edat i sexe si són visibles (ex: "Adult", "Immadur / Cria", "Adult + Cries", "Mascle adult", "Indeterminat").
       - "estat_sanitari": Observa l'aspecte físic (ex: "✅ Sa / Normal", "💧 Moll", "🟤 Brut / Enfangat", "🩹 Ferit / Coixeja", "⚠️ Pelatge malmès / Sarna").
    4. EXTRACCIÓ FLEXIBLE DE METADADES (OCR EN QUALSEVOL ZONA + NOM D'ARXIU - SENSE INVENTAR):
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
            "persona_detectada": false,
            "accio": "Camina / Menja / Explora...",
            "agrupacio": "Solitari (1 ind.) / Grup...",
            "edat_sexe": "Adult / Cria / Mascle...",
            "estat_sanitari": "✅ Sa / Normal",
            "data": "YYYY-MM-DD o null",
            "hora": "HH:MM o null",
            "ubicacio": "Ubicació llegida al vídeo o extreta de l'arxiu, o null",
            "franja_llum": "☀️ Dia / 🌑 Nit (infrarojos) / 🌅 Crepuscle",
            "notes": "Modalitat (Visual/Acústica), detalls morfològics o sonors i observacions"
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
                es_persona = bool(item.get("persona_detectada", False))
                if "acústica" in notes_txt.lower() and "visual" not in notes_txt.lower():
                    item["fotograma"] = icona_audio_base64()
                else:
                    seg_rel = float(item.get("segon_fotograma") or 1.0)
                    item["fotograma"] = extreure_fotograma_base64(bytes_arxiu, inici + seg_rel, forcar_rgpd=es_persona) or icona_audio_base64()
                item["notes"] = f"[{inici}s-{fi}s] " + notes_txt
                totes_deteccions.append(item)
        return fusionar_deteccions_consecutives(totes_deteccions)

    continguts_curt = [
        types.Part.from_bytes(data=bytes_arxiu, mime_type=mime_type),
        prompt
    ]
    resposta = cridar_gemini_segur(client, continguts_curt, config_json)
    dades = json.loads(resposta.text)
    llista = [dades] if isinstance(dades, dict) else dades
    for item in llista:
        notes_txt = item.get("notes", "")
        es_persona = bool(item.get("persona_detectada", False))
        if mime_type.startswith("audio") or ("acústica" in notes_txt.lower() and "visual" not in notes_txt.lower()):
            item["fotograma"] = icona_audio_base64()
        elif mime_type.startswith("video"):
            seg_rel = float(item.get("segon_fotograma") or 1.0)
            item["fotograma"] = extreure_fotograma_base64(bytes_arxiu, seg_rel, forcar_rgpd=es_persona) or icona_audio_base64()
        elif mime_type.startswith("image"):
            with tempfile.NamedTemporaryFile(delete=False, suffix=".jpg") as tmp:
                tmp.write(bytes_arxiu)
                ruta_tmp = tmp.name
            anonimitzar_rgpd_imatge(ruta_tmp, forcar_difuminat=es_persona)
            with open(ruta_tmp, "rb") as f:
                item["fotograma"] = f"data:image/jpeg;base64,{base64.b64encode(f.read()).decode('utf-8')}"
            os.remove(ruta_tmp)
        else:
            item["fotograma"] = icona_audio_base64()
    return llista

def geolocalitzar_ubicacio(text_ubicacio, lat_defecte, lon_defecte, mode_online=True):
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

    if mode_online:
        try:
            nom_net = re.sub(r"[_-]", " ", str(text_ubicacio)).strip()
            url = "https://" + "geocoding-api." + "open-meteo.com" + "/v1/search"
            res = requests.get(url, params={"name": nom_net, "count": 1, "language": "ca"}, timeout=6).json()
            if res.get("results"):
                r = res["results"][0]
                return float(r["latitude"]), float(r["longitude"])
        except Exception:
            pass

    return lat_defecte, lon_defecte

def connectar_google_sheets(mode_online=True):
    if not mode_online or "gcp_service_account" not in st.secrets or "GOOGLE_SHEET_URL" not in st.secrets:
        return None
    try:
        base_google = "https://" + "www." + "googleapis.com" + "/auth/"
        ambits = [base_google + "spreadsheets", base_google + "drive"]
        creds = Credentials.from_service_account_info(st.secrets["gcp_service_account"], scopes=ambits)
        gc = gspread.authorize(creds)
        full = gc.open_by_url(st.secrets["GOOGLE_SHEET_URL"]).sheet1
        return full
    except Exception:
        return None

def carregar_dades_globals(ruta_local, columnes, mode_online=True):
    full = connectar_google_sheets(mode_online=mode_online)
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

def desar_dades_globals(df_nou, ruta_local, columnes, mode_online=True, sobreescriure=False):
    if sobreescriure:
        df_combinat = df_nou.copy()
    else:
        df_actual = carregar_dades_globals(ruta_local, columnes, mode_online=mode_online)
        df_combinat = pd.concat([df_actual, df_nou], ignore_index=True)
        df_combinat = df_combinat.drop_duplicates(subset=["estacio", "data", "hora", "especie", "notes"])

    full = connectar_google_sheets(mode_online=mode_online)
    if full is not None:
        full.clear()
        df_net = df_combinat.drop(columns=["fotograma"], errors="ignore").fillna("")
        dades_llista = [df_net.columns.values.tolist()] + df_net.values.tolist()
        full.update(dades_llista)
    df_combinat.to_csv(ruta_local, index=False)

def descobrir_biodiversitat_local(lat, lon, radi_km=10, max_especies=15, mode_online=True):
    if not mode_online:
        return dict()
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

def obtenir_meteo_horaria(lat, lon, data_str=None, mode_online=True):
    if not mode_online:
        return None, "Mode Offline actiu (sense consulta meteorològica)"
    try:
        if data_str and re.match(r"^\d{4}-\d{2}-\d{2}$", str(data_str)):
            url = "https://" + "archive-api." + "open-meteo.com" + "/v1/archive"
            params = {
                "latitude": lat,
                "longitude": lon,
                "start_date": data_str,
                "end_date": data_str,
                "hourly": "temperature_2m,relative_humidity_2m,precipitation,wind_speed_10m,surface_pressure",
                "timezone": "auto"
            }
        else:
            url = "https://" + "api." + "open-meteo.com" + "/v1/forecast"
            params = {
                "latitude": lat,
                "longitude": lon,
                "hourly": "temperature_2m,relative_humidity_2m,precipitation,wind_speed_10m,surface_pressure",
                "timezone": "auto",
                "forecast_days": 1
            }

        resposta = requests.get(url, params=params, timeout=10).json()
        if "hourly" in resposta:
            df = pd.DataFrame(resposta["hourly"])
            df["hora_num"] = pd.to_datetime(df["time"]).dt.hour
            return df.set_index("hora_num"), None
        return None, f"Resposta incompleta d'Open-Meteo: {resposta.get('reason', 'desconegut')}"
    except Exception as e:
        return None, f"Error de connexió meteorològica: {e}"

def calcular_astronomia(lat, lon, data_hora_str):
    obs = ephem.Observer()
    obs.lat, obs.lon, obs.date = str(lat), str(lon), data_hora_str
    alt_sol = math.degrees(ephem.Sun(obs).alt)
    lluna = round(ephem.Moon(obs).phase, 1)
    llum = "☀️ Dia" if alt_sol > 0 else ("🌅 Crepuscle" if alt_sol >= -18 else "🌑 Nit tancada")
    return {"estat_llum_solar": llum, "lluna_il_luminacio_%": lluna}

def obtenir_fenologia(nom_cientific, lat, lon, mes_actual=None, mode_online=True):
    if not mode_online or not nom_cientific or str(nom_cientific).lower() in ("indeterminat", "desconeguda"):
        return "⚪ Sense dades fenològiques"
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

def obtenir_observacions_mapa(lat, lon, radi_km=5, max_obs=40, mode_online=True):
    punts = [{
        "lat": float(lat),
        "lon": float(lon),
        "etiqueta": "📍 Estació / Posició GPS",
        "data_obs": "Punt de control actiu",
        "color": list((255, 75, 75)),
        "radi": 250
    }]
    if not mode_online:
        return pd.DataFrame(punts)
    params = {
        "lat": lat,
        "lng": lon,
        "radius": radi_km,
        "per_page": max_obs,
        "order_by": "observed_on"
    }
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

def fusionar_deteccions_consecutives(deteccions):
    """Agrupa aparicions de la mateixa espècie en fragments consecutius (Event Grouping)."""
    if not deteccions or len(deteccions) <= 1:
        return deteccions
    fusionades = [deteccions[0]]
    for actual in deteccions[1:]:
        anterior = fusionades[-1]
        mateixa_especie = (
            str(actual.get("nom_cientific", "")).lower() == str(anterior.get("nom_cientific", "")).lower()
            and str(actual.get("nom_cientific", "")).lower() not in ("indeterminat", "desconeguda", "")
        )
        mateixa_data = (actual.get("data") == anterior.get("data"))
        mateixa_hora = (actual.get("hora") == anterior.get("hora"))

        if mateixa_especie and mateixa_data and mateixa_hora:
            anterior["notes"] = anterior.get("notes", "") + " | Continuïtat: " + actual.get("notes", "")
            if anterior.get("confianca") != "Alta" and actual.get("confianca") == "Alta":
                anterior["confianca"] = "Alta"
        else:
            fusionades.append(actual)
    return fusionades

def avaluar_qualitat_prova(confianca, te_data, te_ubicacio, es_audio):
    """Assigna un semàfor de qualitat científica a cada registre."""
    punts = 0
    if str(confianca) == "Alta":
        punts += 2
    elif str(confianca) == "Mitjana":
        punts += 1
    if te_data:
        punts += 1
    if te_ubicacio:
        punts += 1
    if not es_audio:
        punts += 1

    if punts >= 4:
        return "🟢 Òptima (5/5)" if punts == 5 else "🟢 Alta (4/5)"
    elif punts >= 2:
        return "🟡 Parcial (Revisar)"
    return "🔴 Baixa (Prioritari)"

def analitzar_coetanietat(df):
    """Detecta si cada captura coincideix el mateix dia o a <60 min amb altres captures de l'estació."""
    if df.empty:
        return df
    df = df.copy()
    resultats_coetani = list()

    for idx, row in df.iterrows():
        est = row.get("estacio", "")
        dt = row.get("data", "")
        hr = row.get("hora", "")
        esp = row.get("especie", "")

        if not dt or dt in ("Sense data", "N/D") or not est or est == "Sense ubicació":
            resultats_coetani.append("⚪ Sense data/lloc per creuar")
            continue

        mateix_dia = df[(df["estacio"] == est) & (df["data"] == dt) & (df.index != idx)]
        if mateix_dia.empty:
            resultats_coetani.append("🔹 Captura aïllada aquell dia")
            continue

        coetanis_propers = list()
        try:
            h1, m1 = map(int, str(hr).split(":")[:2])
            minuts_1 = h1 * 60 + m1
            for _, r2 in mateix_dia.iterrows():
                if ":" in str(r2.get("hora", "")):
                    h2, m2 = map(int, str(r2["hora"]).split(":")[:2])
                    diff = abs((h2 * 60 + m2) - minuts_1)
                    if diff <= 60:
                        relacio = "mateixa espècie" if r2["especie"] == esp else r2["especie"]
                        coetanis_propers.append(f"{relacio} ({diff} min)")
        except Exception:
            pass

        if coetanis_propers:
            resultats_coetani.append(f"⏱️ Coetani (<1h): {', '.join(set(coetanis_propers))}")
        else:
            altres_esp = set(mateix_dia["especie"].tolist())
            resultats_coetani.append(f"📅 Mateix dia amb: {', '.join(altres_esp)}")

    df["coetani_cronograma"] = resultats_coetani
    return df

def convertir_a_darwin_core(df):
    """Transforma el DataFrame al format estàndard internacional Darwin Core (GBIF)."""
    if df.empty:
        return pd.DataFrame()
    dwc = pd.DataFrame()
    dwc["occurrenceID"] = [
        f"urn:bioguardia:cat:{row.get('data', 'nodate')}:{idx+1}"
        for idx, (_, row) in enumerate(df.iterrows())
    ]
    dwc["basisOfRecord"] = df["sensor"].apply(
        lambda s: "MachineObservation" if "IA" in str(s) or "Offline" in str(s) else "HumanObservation"
    )
    dwc["scientificName"] = df["nom_cientific"]
    dwc["vernacularName"] = df["especie"]
    dwc["eventDate"] = df.apply(
        lambda r: f"{r['data']}T{r['hora']}:00" if r["data"] != "Sense data" and r["hora"] != "Sense hora" else r["data"],
        axis=1
    )
    dwc["locality"] = df["estacio"]
    dwc["decimalLatitude"] = df["lat"]
    dwc["decimalLongitude"] = df["lon"]
    dwc["countryCode"] = "ES"
    dwc["stateProvince"] = "Catalunya"
    dwc["identificationVerificationStatus"] = df.get("validacio", "⏳ Pendent")
    dwc["occurrenceRemarks"] = df["notes"]
    return dwc
