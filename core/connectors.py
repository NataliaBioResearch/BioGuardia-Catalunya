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
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo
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

def crear_url(subdomini, domini, ruta=""):
    """Construeix adreces URL d'API de forma segura."""
    protocol = "https" + "://"
    prefix = f"{subdomini}." if subdomini else ""
    return f"{protocol}{prefix}{domini}{ruta}"

BASE_GBIF = crear_url("api", "gbif.org", "/v1")
BASE_INAT = crear_url("api", "inaturalist.org", "/v1")

NOMS_CATALANS_NORMALITZATS = {
    "Genetta genetta": "Geneta",
    "Columba palumbus": "Tudó",
    "Martes foina": "Fagina",
    "Meles meles": "Teixó",
    "Capreolus capreolus": "Cabirol",
    "Sus scrofa": "Senglar",
    "Vulpes vulpes": "Guineu",
    "Oryctolagus cuniculus": "Conill de bosc",
    "Garrulus glandarius": "Gaig",
    "Turdus merula": "Merla",
    "Erithacus rubecula": "Pit-roig",
    "Parus major": "Mallerenga carbonera",
    "Cyanistes caeruleus": "Mallerenga blava",
    "Mustela nivalis": "Mostela",
    "Sciurus vulgaris": "Esquirol",
    "Erinaceus europaeus": "Eriçó comú",
    "Atelerix algirus": "Eriçó clar",
    "Pipistrellus pipistrellus": "Ratpenat comú",
    "Pipistrellus kuhlii": "Ratpenat de vores clares",
    "Myotis myotis": "Ratpenat de musell agut",
    "Rhinolophus ferrumequinum": "Ratpenat de ferradura gros",
    "Tadarida teniotis": "Ratpenat cuallarg",
    "Tursiops truncatus": "Dofí mular",
    "Stenella coeruleoalba": "Dofí llistat",
    "Delphinus delphis": "Dofí comú",
    "Grampus griseus": "Cap d'olla gris",
    "Globicephala melas": "Cap d'olla negre",
    "Physeter macrocephalus": "Catxalot",
    "Balaenoptera physalus": "Rorqual comú",
    "Gulosus aristotelis": "Corb marí emplomallat", 
    "Phalacrocorax carbo": "Corb marí gros",
}

ESPECIES_AUTOCTONES_CAT = {
    "Genetta genetta", "Columba palumbus", "Martes foina", "Meles meles",
    "Capreolus capreolus", "Sus scrofa", "Vulpes vulpes", "Oryctolagus cuniculus",
    "Garrulus glandarius", "Turdus merula", "Sciurus vulgaris", "Mustela nivalis"
}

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

ESPECIES_DOMESTIQUES = {
    "Canis lupus familiaris": "Gos domèstic",
    "Felis catus": "Gat domèstic / assilvestrat",
    "Ovis aries": "Ovella domèstica",
    "Capra hircus": "Cabra domèstica",
    "Bos taurus": "Vaca / Bou domèstic",
    "Equus caballus": "Cavall domèstic",
    "Equus asinus": "Ase / Ruc",
    "Sus scrofa domesticus": "Porc domèstic",
    "Gallus gallus domesticus": "Gallina domèstica"
}

def normalitzar_nom_catala(nom_comu, nom_cientific):
    """Corregeix errades ortogràfiques menors i aplica la nomenclatura oficial catalana."""
    if nom_cientific in NOMS_CATALANS_NORMALITZATS:
        return NOMS_CATALANS_NORMALITZATS[nom_cientific]
    if nom_comu:
        return str(nom_comu).strip().capitalize()
    return "Desconeguda"

def obtenir_gbif_taxon_key(nom_cientific, mode_online=True):
    """Obté l'identificador taxonòmic oficial del GBIF Backbone (interoperabilitat BDBC/CSIC)."""
    if not mode_online or not nom_cientific or str(nom_cientific).lower() in ("indeterminat", "desconeguda", "homo sapiens"):
        return "N/D"
    try:
        res = requests.get(f"{BASE_GBIF}/species/match", params={"name": nom_cientific}, timeout=5).json()
        usage_key = res.get("usageKey")
        if usage_key:
            return f"GBIF:{usage_key}"
    except Exception:
        pass
    return "N/D"

def convertir_local_a_utc(data_str, hora_str, fus_origen="Europe/Madrid"):
    """Converteix data i hora locals (amb horari d'estiu/hivern) a temps universal UTC."""
    if not data_str or not hora_str:
        return None, None
    try:
        dt_naive = datetime.strptime(f"{data_str} {hora_str}", "%Y-%m-%d %H:%M")
        dt_local = dt_naive.replace(tzinfo=ZoneInfo(fus_origen))
        dt_utc = dt_local.astimezone(ZoneInfo("UTC"))
        return dt_utc.strftime("%Y-%m-%d"), dt_utc.strftime("%H:%M")
    except Exception:
        return data_str, hora_str

def classificar_origen_i_migracio(nom_cientific, lat, lon, cataleg_local, mes_actual=None, mode_online=True):
    """Classifica l'espècie en Domèstica, Invasora, Exòtica, Migradora o Autòctona."""
    if not nom_cientific or str(nom_cientific).lower() in ("indeterminat", "desconeguda", "homo sapiens"):
        return "⚪ Pendent / No fauna", "⚪ No avaluat"

    if nom_cientific in ESPECIES_DOMESTIQUES:
        return f"🏠 Domèstica ({ESPECIES_DOMESTIQUES[nom_cientific]})", "⚪ Espècie domèstica"

    if nom_cientific in ESPECIES_INVASORES_CAT:
        return f"🚨 Invasora ({ESPECIES_INVASORES_CAT[nom_cientific]})", "⚠️ Espècie exòtica invasora"

    es_autoctona_cat = (nom_cientific in ESPECIES_AUTOCTONES_CAT) or (nom_cientific in cataleg_local)
    estat_origen = "✅ Autòctona" if es_autoctona_cat else "🆕 Nova cita local"
    estat_feno = "⚪ Sense dades fenològiques"

    if not mode_online:
        return estat_origen, estat_feno

    if mes_actual is None:
        mes_actual = datetime.now().month

    try:
        if not es_autoctona_cat:
            params_obs = {"taxon_name": nom_cientific, "lat": lat, "lng": lon, "radius": 50, "per_page": 1}
            res_obs = requests.get(f"{BASE_INAT}/observations", params=params_obs, timeout=6).json()
            if res_obs.get("results"):
                taxon = res_obs["results"][0].get("taxon", dict())
                if taxon.get("introduced"):
                    estat_origen = "⚠️ Exòtica / Introduïda"
                elif taxon.get("native"):
                    estat_origen = "✅ Autòctona"

        params_hist = {"taxon_name": nom_cientific, "lat": lat, "lng": lon, "radius": 50, "date_field": "observed", "interval": "month_of_year"}
        dades = requests.get(f"{BASE_INAT}/observations/histogram", params=params_hist, timeout=8).json().get("results", dict()).get("month_of_year", dict())
        total = sum(int(v) for v in dades.values())
        if total >= 10:
            pct = round((int(dades.get(str(mes_actual), 0)) / total * 100), 2)
            mesos_actius = sum(1 for v in dades.values() if int(v) > 0)
            es_migradora = mesos_actius <= 8
            if es_migradora and pct < 2.0:
                estat_feno = f"🚨 MIGRADORA FORA DE TEMPORADA ({pct}%)"
            elif es_migradora:
                estat_feno = f"🕊️ Migradora en època habitual ({pct}%)"
            else:
                estat_feno = f"✅ Resident habitual ({pct}%)"
        else:
            estat_feno = "ℹ️ Poques dades històriques"
    except Exception:
        pass

    return estat_origen, estat_feno

def obtenir_info_taxon_uicn(nom_cientific, mode_online=True):
    """Obté el grup taxonòmic i l'estat de conservació UICN des d'iNaturalist."""
    if not nom_cientific or str(nom_cientific).lower() in ("indeterminat", "desconeguda", "homo sapiens"):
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

def analitzar_entorn_osm(lat, lon, mode_online=True):
    """Consulta OpenStreetMap (Overpass) per detectar carreteres, rius, nuclis urbans o medi marí."""
    if not mode_online or lat is None or lon is None:
        return "📴 Sense anàlisi territorial (Offline)"
    try:
        url = crear_url("overpass-api", "de", "/api/interpreter")
        consulta = f"""
        [out:json][timeout:6];
        (
          way(around:250,{lat},{lon})["highway"~"motorway|trunk|primary|secondary|tertiary"];
          way(around:250,{lat},{lon})["waterway"~"river|stream"];
          way(around:300,{lat},{lon})["landuse"~"residential|industrial"];
          way(around:1500,{lat},{lon})["natural"="coastline"];
        );
        out tags 6;
        """
        resp = requests.post(url, data={"data": consulta}, timeout=7).json()
        elements = resp.get("elements", list())
        if not elements:
            return "🌊 Medi pelàgic / Mar obert o Interior forestal"

        etiquetes = set()
        for el in elements:
            tags = el.get("tags", dict())
            if "highway" in tags:
                etiquetes.add("🚨 Proximitat Carretera (<250m - Risc atropellament)")
            if "waterway" in tags:
                etiquetes.add("🌊 Corredor Fluvial (<250m)")
            if "landuse" in tags:
                etiquetes.add("🏘️ Interfície Urbana (<300m)")
            if tags.get("natural") == "coastline":
                etiquetes.add("⚓ Zona Costanera / Litoral (<1,5km)")
        return " | ".join(sorted(list(etiquetes)))
    except Exception:
        return "⚪ Entorn no verificat"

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
    """Genera una miniatura JPEG en base64 per a deteccions acústiques o de ràdiofreqüència."""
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

def classificar_offline_cnn(bytes_arxiu, mime_type, nom_arxiu="", tipus_sensor="Càmera Òptica / IR"):
    """Executa detecció 100% local (sense internet) amb MobileNetV3 + anàlisi tèrmica/lluminosa."""
    data_f, hora_f = extreure_data_hora_clip(nom_arxiu)
    if mime_type.startswith("audio") or "Radiofreqüència" in tipus_sensor:
        etiqueta = "Senyal Telemetria / Radiofreqüència" if "Radiofreqüència" in tipus_sensor else "Detecció acústica local"
        return [{
            "nom_comu": etiqueta,
            "nom_cientific": "Indeterminat",
            "individu_id": "Sense ID",
            "confianca": "Baixa",
            "es_soroll": False,
            "accio": "Desplaçament / Senyal" if "Radiofreqüència" in tipus_sensor else "Canta / Vocalitza",
            "agrupacio": "Solitari (1 ind.)",
            "edat_sexe": "Indeterminat",
            "estat_sanitari": "⚪ No avaluat",
            "data": data_f,
            "hora": hora_f,
            "ubicacio": None,
            "franja_llum": "📡 Telemetria / Àudio",
            "fotograma": icona_audio_base64(),
            "persona_detectada": False,
            "notes": f"[Mode Offline Edge - {tipus_sensor}] Senyal enregistrat sense connexió."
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
    llum_det = "🌡️ Tèrmica (Infraroig llunyà)" if "Tèrmica" in tipus_sensor else "☀️ Dia"

    if b64_img and "," in b64_img:
        raw_bytes = base64.b64decode(b64_img.split(",")[1])
        arr = np.frombuffer(raw_bytes, np.uint8)
        frame = cv2.imdecode(arr, cv2.IMREAD_COLOR)
        if frame is not None:
            if "Tèrmica" not in tipus_sensor:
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
        "individu_id": "Sense ID",
        "confianca": conf_pred,
        "es_soroll": False,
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
        "notes": f"[Mode Offline Edge - {tipus_sensor}] Processat localment."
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

def identificar_especie_ia(bytes_arxiu, mime_type, nom_arxiu="", mode_online=True, tipus_sensor="Càmera Òptica / IR"):
    if not mode_online:
        return classificar_offline_cnn(bytes_arxiu, mime_type, nom_arxiu=nom_arxiu, tipus_sensor=tipus_sensor)

    api_key = st.secrets.get("GEMINI_API_KEY") or os.environ.get("GEMINI_API_KEY")
    if not api_key:
        raise ValueError("Falta configurar GEMINI_API_KEY als Secrets de Streamlit.")

    client = genai.Client(api_key=api_key, vertexai=False)

    prompt = f"""
    Ets un biòleg expert en fauna, flora, fongs, etologia, bioacústica (aus, ratpenats en kHz, cetacis), imatge tèrmica, telemetria/RFID i ADN ambiental (eDNA).
    Nom de l'arxiu original: "{nom_arxiu}" | Modalitat de sensor: "{tipus_sensor}"

    TASCA PRINCIPAL:
    1. FILTRATGE DE SOROLL I AGENTS EXTERNS:
       - Si l'arxiu conté ÚNICAMENT soroll ambiental natural (vent, pluja, onatge, fulles) sense fauna, flora singular, persones ni agents externs pertorbadors, marca "es_soroll": true.
       - Si hi ha fauna, flora/fongs, rastres, eDNA, persones O agents externs pertorbadors (dron/UAV, helicòpter/avioneta, tret/detonació, maquinària forestal/agrícola), marca "es_soroll": false i anota l'agent extern a "notes".
    2. DISCRIMINACIÓ D'ESPÈCIES I MODALITATS (IGUALS VS. DIFERENTS):
       - ESPÈCIES DIFERENTS: Si apareixen DUES O MÉS ESPÈCIES DIFERENTS, CREA UNA ENTRADA JSON SEPARADA PER A CADA ESPÈCIE.
       - MATEIXA ESPÈCIE: Si apareixen diversos individus de la MATEIXA ESPÈCIE alhora, registra'ls en UNA SOLA ENTRADA indicant el recompte a "agrupacio".
       - Si apareix un humà, marca "persona_detectada": true i "nom_comu": "Humà (Anonimitzat RGPD)".
    3. ETOLOGIA, INDIVIDUS, PARÀMETRES ACÚSTICS, TRETS BIOLÒGICS I SANITAT:
       - "individu_id": ID únic per marques físiques, codi PIT-RFID/anella (ex: "RFID-4092"), signatura vocal/xiulet (ex: "Ind-Vocal-A") o codi mostra eDNA. Si no es pot individualitzar, posa null.
       - "freq_khz": Freqüència pic o rang acústic dominant (ex: "45 kHz (FM-QCF)", "8-14 kHz (Xiulet signatura)") o "N/D".
       - "trets_biologics": Indica de forma concisa: Condició corporal / Morfologia (ex: "Condició òptima", "Prim", "Muda", "Cornamenta desenvolupada") | Interacció tròfica / Dieta (ex: "Transporta presa", "Consumint fruit/vegetació", "Sense interacció") | Genètica / Marcatge (ex: "Mostra pèl/excrement", "Collar VHF" o "Cap").
       - "accio": Camina, Corre, Menja / Caça, Beu, Explora, Marca, Vigila, Canta / Vocalitza, Ecolocalització / Feeding buzz, Pas PIT-RFID, Rastre indirecte, Detecció eDNA.
       - "agrupacio": Solitari (1 ind.), Parella (2 ind.), Femella amb cries (3 ind.), Grup / Colònia (4+ ind.).
       - "edat_sexe": Adult, Immadur / Cria, Adult + Cries, Mascle adult, Femella, Indeterminat.
       - "estat_sanitari": "✅ Sa / Normal", "💧 Moll", "🟤 Brut / Enfangat", "🩹 Anomalia física / Traumatisme / Coixesa", "⚠️ Patologia visible / Malformació / Alteració pelatge".
       - "benestar_animal": "😌 Conducta natural / Relaxat | 👀 Alerta / Vigilància | 😰 Estrès / Fugida (pertorbació) | ⚠️ Desorientació / Conducta anòmala",

    4. EXTRACCIÓ FLEXIBLE DE METADADES (OCR + NOM D'ARXIU - SENSE INVENTAR):
       - DATA I HORA: Llegeix "YYYY-MM-DD" i "HH:MM". Si no n'hi ha, posa null.
       - UBICACIÓ / CÀMERA: Llegeix el nom de lloc, reserva o coordenades GPS. Si no n'hi ha, posa null.
       - FRANJA LUMÍNICA: "☀️ Dia", "🌑 Nit (infrarojos)", "🌅 Crepuscle", "🌡️ Tèrmica" o "📡 Bioacústica / Telemetria / eDNA".

    Respon EXCLUSIVAMENT amb una LLISTA JSON vàlida amb aquestes claus exactes:
    [
        {{
            "es_soroll": false,
            "nom_comu": "Nom comú en català",
            "nom_cientific": "Gènere espècie",
            "individu_id": "Ind-01 / Ind-Vocal-A / RFID-01 o null",
            "freq_khz": "45 kHz (FM-QCF) o N/D",
            "trets_biologics": "Condició òptima | Sense interacció tròfica | Sense marcatge",
            "confianca": "Alta/Mitjana/Baixa",
            "segon_fotograma": 2.5,
            "persona_detectada": false,
            "accio": "Camina / Vocalitza / Ecolocalització...",
            "agrupacio": "Solitari (1 ind.) / Grup...",
            "edat_sexe": "Adult / Cria / Mascle...",
            "estat_sanitari": "✅ Sa / Normal",
            "data": "YYYY-MM-DD o null",
            "hora": "HH:MM o null",
            "ubicacio": "Ubicació llegida o extreta de l'arxiu, o null",
            "franja_llum": "☀️ Dia / 🌑 Nit (infrarojos) / 🌅 Crepuscle / 📡 Bioacústica",
            "notes": "Modalitat, agents externs (drons/aeronaus/maquinària) i observacions"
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
                if ("acústica" in notes_txt.lower() and "visual" not in notes_txt.lower()) or "Radiofreqüència" in tipus_sensor:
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
        if mime_type.startswith("audio") or "Radiofreqüència" in tipus_sensor or ("acústica" in notes_txt.lower() and "visual" not in notes_txt.lower()):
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
            url = crear_url("geocoding-api", "open-meteo.com", "/v1/search")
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
        base_google = crear_url("www", "googleapis.com", "/auth/")
        ambits = [base_google + "spreadsheets", base_google + "drive"]
        creds = Credentials.from_service_account_info(st.secrets["gcp_service_account"], scopes=ambits)
        gc = gspread.authorize(creds)
        full = gc.open_by_url(st.secrets["GOOGLE_SHEET_URL"]).sheet1
        return full
    except Exception:
        return None

@st.cache_data(ttl=300, show_spinner="Carregant dades de la xarxa...")
def carregar_dades_globals(ruta_local, columnes, mode_online=True):
    """Carrega les dades des de Google Sheets (si està configurat) o des del CSV local."""
    df = pd.DataFrame(columns=columnes)
    if mode_online:
        full = connectar_google_sheets(mode_online=True)
        if full is not None:
            try:
                dades = full.get_all_records()
                if dades:
                    df = pd.DataFrame(dades)
            except Exception:
                pass
    if df.empty and os.path.exists(ruta_local):
        try:
            df = pd.read_csv(ruta_local)
        except Exception:
            df = pd.DataFrame(columns=columnes)

    for col in columnes:
        if col not in df.columns:
            df[col] = "N/D"
    return df[columnes] if not df.empty else pd.DataFrame(columns=columnes)
    
def desar_dades_globals(df_nou, ruta_local, columnes, mode_online=True, sobreescriure=False):
    if sobreescriure:
        df_combinat = df_nou.copy()
    else:
        df_actual = carregar_dades_globals(ruta_local, columnes, mode_online=mode_online)
        df_combinat = pd.concat([df_actual, df_nou], ignore_index=True)
        df_combinat = df_combinat.drop_duplicates(subset=["estacio", "data_utc", "hora_utc", "especie", "notes"])

    full = connectar_google_sheets(mode_online=mode_online)
    if full is not None:
        full.clear()
        df_net = df_combinat.drop(columns=["fotograma"], errors="ignore").fillna("")
        dades_llista = [df_net.columns.values.tolist()] + df_net.values.tolist()
        full.update(dades_llista)
    df_combinat.to_csv(ruta_local, index=False)
    carregar_dades_globals.clear()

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

def interpretar_codi_wmo(codi, visibilitat_m):
    """Tradueix el codi meteorològic WMO i la visibilitat a fenomen observable (boira, pluja, neu...)."""
    try:
        c = int(codi)
        vis = float(visibilitat_m) if visibilitat_m is not None else 10000.0
        if c in (45, 48) or vis < 1000:
            return f"🌫️ Boira (vis. {int(vis)}m)"
        if c in (51, 53, 55, 56, 57, 61, 63, 65, 66, 67, 80, 81, 82):
            return "🌧️ Pluja / Plugim"
        if c in (71, 73, 75, 77, 85, 86):
            return "❄️ Neu / Calamarsa"
        if c in (95, 96, 99):
            return "⛈️ Tempesta"
        if c in (1, 2, 3):
            return "⛅ Ennuvolat"
        return "☀️ Cel clar"
    except Exception:
        return "⚪ N/D"

def obtenir_meteo_horaria(lat, lon, data_utc_str=None, mode_online=True):
    """Consulta temperatura, humitat, pluja, vent, pressió, visibilitat i boira en UTC."""
    if not mode_online:
        return None, "Mode Offline actiu"
    try:
        vars_horaries = "temperature_2m,relative_humidity_2m,precipitation,wind_speed_10m,surface_pressure,visibility,weather_code"
        if data_utc_str and re.match(r"^\d{4}-\d{2}-\d{2}$", str(data_utc_str)):
            url = crear_url("archive-api", "open-meteo.com", "/v1/archive")
            params = {
                "latitude": lat, "longitude": lon,
                "start_date": data_utc_str, "end_date": data_utc_str,
                "hourly": vars_horaries, "timezone": "UTC"
            }
        else:
            url = crear_url("api", "open-meteo.com", "/v1/forecast")
            params = {
                "latitude": lat, "longitude": lon,
                "hourly": vars_horaries, "timezone": "UTC", "forecast_days": 1
            }

        resp = requests.get(url, params=params, timeout=10)
        if resp.status_code != 200:
            return None, f"Error HTTP {resp.status_code} d'Open-Meteo"
        resposta = resp.json()
        if "hourly" in resposta:
            df = pd.DataFrame(resposta["hourly"])
            df["hora_num"] = pd.to_datetime(df["time"]).dt.hour
            return df.set_index("hora_num"), None
        return None, "Resposta incompleta d'Open-Meteo"
    except Exception as e:
        return None, f"Error de connexió meteorològica: {e}"

def calcular_astronomia(lat, lon, data_hora_utc_str):
    obs = ephem.Observer()
    obs.lat, obs.lon, obs.date = str(lat), str(lon), data_hora_utc_str
    alt_sol = math.degrees(ephem.Sun(obs).alt)
    lluna = round(ephem.Moon(obs).phase, 1)
    llum = "☀️ Dia" if alt_sol > 0 else ("🌅 Crepuscle" if alt_sol >= -18 else "🌑 Nit tancada")
    return {"estat_llum_solar": llum, "lluna_il_luminacio_%": lluna}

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
        "locale": "ca",
        "per_page": max_obs,
        "order_by": "observed_on"
    }
    try:
        res = requests.get(f"{BASE_INAT}/observations", params=params, timeout=10).json()
        for item in res.get("results", list()):
            coords = item.get("geojson", dict()).get("coordinates")
            if coords and len(coords) == 2:
                taxon = item.get("taxon") or dict()
                cientific = taxon.get("name") or "Indeterminat"
                nom_inat = taxon.get("preferred_common_name") or ""
                nom_cat = normalitzar_nom_catala(nom_inat, cientific)
                if nom_cat == nom_inat and nom_inat != cientific and not any(c in nom_inat.lower() for c in ("à", "è", "é", "í", "ò", "ó", "ú", "ç", "l·l", "ny")):
                    etiqueta_text = f"🌿 {cientific}"
                elif nom_cat != cientific:
                    etiqueta_text = f"🌿 {nom_cat} ({cientific})"
                else:
                    etiqueta_text = f"🌿 {cientific}"

                data_obs = item.get("observed_on") or "Data desconeguda"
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
    """Detecta si cada captura coincideix el mateix dia UTC o a <60 min amb altres captures."""
    if df.empty:
        return df
    df = df.copy()
    resultats_coetani = list()

    for idx, row in df.iterrows():
        est = row.get("estacio", "")
        dt = row.get("data_utc", "")
        hr = row.get("hora_utc", "")
        esp = row.get("especie", "")

        if not dt or dt in ("Sense data", "N/D") or not est or est == "Sense ubicació":
            resultats_coetani.append("⚪ Sense data/lloc per creuar")
            continue

        mateix_dia = df[(df["estacio"] == est) & (df["data_utc"] == dt) & (df.index != idx)]
        if mateix_dia.empty:
            resultats_coetani.append("🔹 Captura aïllada aquell dia")
            continue

        coetanis_propers = list()
        try:
            h1, m1 = map(int, str(hr).split(":")[:2])
            minuts_1 = h1 * 60 + m1
            for _, r2 in mateix_dia.iterrows():
                if ":" in str(r2.get("hora_utc", "")):
                    h2, m2 = map(int, str(r2["hora_utc"]).split(":")[:2])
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

def analitzar_evolucio_i_canvis(df):
    """Analitza l'evolució poblacional, estructura d'edats i espècies noves/desaparegudes entre períodes."""
    if df.empty:
        return dict()

    df_valid = df[df["data_utc"].astype(str).str.match(r"^\d{4}-\d{2}-\d{2}$", na=False)].copy()
    if df_valid.empty:
        return {"resum": "Calen dates vàlides (YYYY-MM-DD) per calcular l'evolució temporal."}

    df_valid = df_valid.sort_values("data_utc")
    df_valid["any_mes"] = df_valid["data_utc"].apply(lambda d: str(d)[:7])
    periodes = sorted(df_valid["any_mes"].unique().tolist())

    resultats = {
        "periodes": periodes,
        "evolucio_especies": pd.crosstab(df_valid["any_mes"], df_valid["especie"]),
        "evolucio_edats": pd.crosstab(df_valid["any_mes"], df_valid["edat_sexe"]),
        "noves": list(),
        "desaparegudes": list()
    }

    if len(periodes) >= 2:
        meitat = len(periodes) // 2
        p_antic = set(periodes[:meitat])
        p_recent = set(periodes[meitat:])

        esp_antigues = set(df_valid[df_valid["any_mes"].isin(p_antic)]["especie"].unique())
        esp_recents = set(df_valid[df_valid["any_mes"].isin(p_recent)]["especie"].unique())

        resultats["noves"] = sorted(list(esp_recents - esp_antigues))
        resultats["desaparegudes"] = sorted(list(esp_antigues - esp_recents))

    return resultats

def importar_i_fusionar_externs(df_extern, nom_observador, ruta_local, columnes, mode_online=True):
    """Normalitza un CSV/Excel d'un altre usuari o estació, l'adapta a UTC i el fusiona."""
    if df_extern.empty:
        return 0
    df_norm = df_extern.copy()

    if "data" in df_norm.columns and "data_utc" not in df_norm.columns:
        df_norm["data_utc"] = df_norm["data"]
    if "hora" in df_norm.columns and "hora_utc" not in df_norm.columns:
        df_norm["hora_utc"] = df_norm["hora"]

    for col in columnes:
        if col not in df_norm.columns:
            df_norm[col] = ""

    df_norm["fotograma"] = df_norm["fotograma"].fillna("")
    df_norm["validacio"] = df_norm["validacio"].replace("", "⏳ Pendent").fillna("⏳ Pendent")
    if nom_observador:
        df_norm["notes"] = df_norm["notes"].astype(str).apply(
            lambda n: f"[Col·laborador: {nom_observador}] {n}" if nom_observador not in n else n
        )

    df_norm = df_norm[columnes]
    desar_dades_globals(df_norm, ruta_local, columnes, mode_online=mode_online, sobreescriure=False)
    return len(df_norm)

def generar_alertes_avançades(df):
    """Analitza el conjunt global per detectar brots sanitaris, expansió d'invasores i espècies UICN."""
    alertes = list()
    if df.empty:
        return alertes

    inv = df[df["estat_ecologic"].astype(str).str.contains("Invasora|Exòtica", na=False)]
    if not inv.empty:
        estacions_inv = inv["estacio"].unique().tolist()
        especies_inv = inv["especie"].unique().tolist()
        alertes.append(("error", f"🚨 EXPANSIÓ D'INVASORES: Detectades {', '.join(especies_inv)} a {len(estacions_inv)} estació(ns): {', '.join(estacions_inv)}."))

    malalts = df[df["estat_sanitari"].astype(str).str.contains("Ferit|Coixeja|Sarna|malmès|Desnodrit", na=False)]
    if len(malalts) >= 2:
        alertes.append(("error", f"🩹 ALERTA EPIDEMIOLÒGICA: S'han acumulat {len(malalts)} captures amb símptomes sanitaris o lesions. Cal inspecció veterinària."))
    elif len(malalts) == 1:
        alertes.append(("warning", f"🩹 AVÍS SANITARI: 1 individu detectat amb possible afectació física ({malalts.iloc[0]['especie']} a {malalts.iloc[0]['estacio']})."))

    amenacades = df[df["estat_uicn"].astype(str).str.contains("⚠️", na=False)]
    if not amenacades.empty:
        esp_prot = amenacades["especie"].unique().tolist()
        alertes.append(("warning", f"🛡️ FAUNA PROTEGIDA / AMENAÇADA (UICN): Presència confirmada de {', '.join(esp_prot)}."))

    pluja_num = pd.to_numeric(df["pluja_mm"], errors="coerce")
    vent_num = pd.to_numeric(df["vent_kmh"], errors="coerce")
    if (pluja_num > 5.0).any() or (vent_num > 40.0).any():
        alertes.append(("info", "⛈️ ACTIVITAT EN METEOROLOGIA ADVERSA: S'han registrat moviments de fauna durant episodis de pluja intensa o vent fort."))

    return alertes

def predir_activitat_fauna(df, hora_objectiu, temp_objectiu, estacio_filtre="Totes"):
    """Model predictiu basat en similitud ambiental i freqüència històrica multi-estació."""
    if df.empty:
        return pd.DataFrame()

    dades = df.copy()
    if estacio_filtre != "Totes":
        dades_est = dades[dades["estacio"] == estacio_filtre]
        if len(dades_est) >= 3:
            dades = dades_est

    dades = dades[~dades["especie"].isin(["Indeterminat", "Desconeguda", ""])]
    if dades.empty:
        return pd.DataFrame()

    puntuacions = dict()
    for _, row in dades.iterrows():
        esp = row["especie"]
        pes = 1.0

        if ":" in str(row.get("hora_utc", "")):
            try:
                h_reg = int(str(row["hora_utc"]).split(":")[0])
                diff_h = min(abs(h_reg - hora_objectiu), 24 - abs(h_reg - hora_objectiu))
                pes += max(0.0, (6 - diff_h) * 0.4)
            except Exception:
                pass

        try:
            t_reg = float(row["temp_c"])
            diff_t = abs(t_reg - temp_objectiu)
            pes += max(0.0, (10.0 - diff_t) * 0.15)
        except Exception:
            pass

        puntuacions[esp] = puntuacions.get(esp, 0.0) + pes

    total_pes = sum(puntuacions.values())
    llista_pred = list()
    for esp, pts in sorted(puntuacions.items(), key=lambda x: x[1], reverse=True):
        prob = round((pts / total_pes) * 100, 1)
        nivell = "🟢 Molt Alta" if prob >= 35 else ("🟡 Moderada" if prob >= 15 else "⚪ Baixa")
        llista_pred.append({
            "Espècie": esp,
            "Probabilitat estimada (%)": prob,
            "Índex d'activitat": nivell
        })

    return pd.DataFrame(llista_pred)

def convertir_a_darwin_core(df):
    """Transforma el DataFrame al format estàndard internacional Darwin Core (GBIF) en UTC."""
    if df.empty:
        return pd.DataFrame()
    dwc = pd.DataFrame()
    dwc["occurrenceID"] = [
        f"urn:bioguardia:cat:{row.get('data_utc', 'nodate')}:{idx+1}"
        for idx, (_, row) in enumerate(df.iterrows())
    ]
    dwc["basisOfRecord"] = df["sensor"].apply(
        lambda s: "MachineObservation" if "IA" in str(s) or "Offline" in str(s) else "HumanObservation"
    )
    dwc["scientificName"] = df["nom_cientific"]
    dwc["vernacularName"] = df["especie"]
    dwc["eventDate"] = df.apply(
        lambda r: f"{r['data_utc']}T{r['hora_utc']}:00Z" if r["data_utc"] != "Sense data" and r["hora_utc"] != "Sense hora" else r["data_utc"],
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

def prefiltrar_cascada_edge(bytes_arxiu, mime_type):
    """Prefiltre local ràpid (MobileNetV3) per al Mode Cascada Edge -> Núvol."""
    if not mime_type.startswith("video") and not mime_type.startswith("image"):
        return True, "Àudio/Telemetria passa directe al model multimodal"
    model, pesos = carregar_model_cnn_offline()
    if model is None:
        return True, "Model Edge no disponible, enviant al núvol"

    if mime_type.startswith("video"):
        b64_img = extreure_fotograma_base64(bytes_arxiu, 1.5)
    else:
        b64_img = f"data:image/jpeg;base64,{base64.b64encode(bytes_arxiu).decode('utf-8')}"

    if not b64_img or "," not in b64_img:
        return True, "Fotograma no extret, enviant al núvol"

    raw_bytes = base64.b64decode(b64_img.split(",")[1])
    arr = np.frombuffer(raw_bytes, np.uint8)
    frame = cv2.imdecode(arr, cv2.IMREAD_COLOR)
    if frame is None:
        return True, "Imatge no llegible"

    img_pil = Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
    preprocess = pesos.transforms()
    batch = preprocess(img_pil).unsqueeze(0)
    with torch.no_grad():
        preds = model(batch).squeeze(0).softmax(0)
        top_score = float(preds.max().item())
        top_label = pesos.meta["categories"][int(preds.argmax().item())]

    # Si la confiança màxima en qualsevol classe d'objecte/animal és ínfima (<4%), es descarta com a fons estàtic
    if top_score < 0.04:
        return False, f"Descartat pel filtre Edge local (fons sense activitat, conf. {top_score:.2f})"
    return True, f"Validat per Edge ({top_label}, conf. {top_score:.2f}) -> Enviat al Transformer"

def generar_espectrograma_base64(bytes_audio):
    """Genera un espectrograma acústic/ultrasònic real amb FFmpeg per a bioacústica i quiròpters."""
    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
    with tempfile.NamedTemporaryFile(delete=False, suffix=".wav") as tmp_in:
        tmp_in.write(bytes_audio)
        ruta_in = tmp_in.name
    ruta_img = ruta_in + ".jpg"
    try:
        comanda = [
            ffmpeg_exe, "-y", "-i", ruta_in,
            "-lavfi", "showspectrumpic=s=320x180:mode=combined:color=viridis:legend=0",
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
        if os.path.exists(ruta_in):
            os.remove(ruta_in)
        if os.path.exists(ruta_img):
            os.remove(ruta_img)
    return icona_audio_base64()

def verificar_normativa_per_data(nom_cientific, lat, lon, data_utc_str=None, mode_online=True):
    """Consulta dinàmica d'estatus invasor/introduït i protecció vinculada a la data de registre."""
    if not mode_online or not nom_cientific or str(nom_cientific).lower() in ("indeterminat", "desconeguda", "homo sapiens"):
        return None
    try:
        params = {"taxon_name": nom_cientific, "lat": lat, "lng": lon, "radius": 80, "per_page": 1}
        if data_utc_str and re.match(r"^\d{4}-\d{2}-\d{2}$", str(data_utc_str)):
            params["d2"] = data_utc_str
        res = requests.get(f"{BASE_INAT}/observations", params=params, timeout=6).json()
        if res.get("results"):
            taxon = res["results"][0].get("taxon") or dict()
            if taxon.get("introduced"):
                return f"🚨 Espècie introduïda/invasora verificada (data ref. {data_utc_str or 'actual'})"
            if taxon.get("threatened"):
                return f"🛡️ Espècie protegida/amenaçada verificada (data ref. {data_utc_str or 'actual'})"
    except Exception:
        pass
    return None

def convertir_a_camtrap_dp(df):
    """Exporta les observacions al format estàndard europeu Camtrap DP (observations.csv)."""
    if df.empty:
        return pd.DataFrame()
    cdp = pd.DataFrame()
    cdp["observationID"] = [f"obs_{idx+1:05d}" for idx in range(len(df))]
    cdp["deploymentID"] = df["estacio"].apply(lambda e: re.sub(r"[^a-zA-Z0-9_-]", "_", str(e)))
    cdp["mediaID"] = df["notes"].apply(lambda n: str(n).split("]")[0].replace("[", "") if "[" in str(n) else "media_01")
    cdp["eventStart"] = df.apply(
        lambda r: f"{r['data_utc']}T{r['hora_utc']}:00Z" if r["data_utc"] != "Sense data" and r["hora_utc"] != "Sense hora" else "",
        axis=1
    )
    cdp["observationLevel"] = "event"
    cdp["observationType"] = df["especie"].apply(lambda e: "human" if "Humà" in str(e) or "RGPD" in str(e) else "animal")
    cdp["scientificName"] = df["nom_cientific"]
    cdp["vernacularName"] = df["especie"]
    cdp["count"] = df["agrupacio"].apply(lambda a: int(re.search(r"\d+", str(a)).group()) if re.search(r"\d+", str(a)) else 1)
    cdp["lifeStage"] = df["edat_sexe"]
    cdp["behavior"] = df["accio"]
    cdp["individualID"] = df["individu_id"]
    cdp["classificationMethod"] = df["sensor"].apply(lambda s: "machine" if "IA" in str(s) or "Edge" in str(s) else "human")
    cdp["classificationConfidence"] = df["confianca_ia"]
    cdp["observationComments"] = df["estat_sanitari"] + " | " + df["notes"].astype(str)
    return cdp

def obtenir_altitud_i_habitat(lat, lon, mode_online=True):
    """Obté l'altitud (m s.n.m.) via Copernicus DEM i l'hàbitat/vegetació/urbanisme via OSM."""
    if not mode_online or lat is None or lon is None:
        return "N/D", "📴 Sense anàlisi territorial (Offline)"

    altitud_str = "N/D"
    try:
        url_elev = crear_url("api", "open-meteo.com", "/v1/elevation")
        r_elev = requests.get(
            url_elev,
            params={"latitude": lat, "longitude": lon},
            timeout=5
        ).json()
        if r_elev.get("elevation"):
            altitud_str = f"{int(round(r_elev['elevation'][0]))} m"
    except Exception:
        pass

    try:
        url = crear_url("overpass-api", "de", "/api/interpreter")
        consulta = f"""
        [out:json][timeout:7];
        (
          way(around:250,{lat},{lon})["natural"~"wood|scrub|heath|grassland|wetland|water|bare_rock|sand|coastline"];
          relation(around:250,{lat},{lon})["natural"~"wood|scrub|heath|grassland|wetland"];
          way(around:250,{lat},{lon})["landuse"~"forest|meadow|farmland|orchard|vineyard|residential|industrial|commercial|quarry"];
          way(around:250,{lat},{lon})["highway"~"motorway|trunk|primary|secondary|tertiary"];
          way(around:250,{lat},{lon})["waterway"~"river|stream"];
        );
        out tags 10;
        """
        resp = requests.post(url, data={"data": consulta}, timeout=8).json()
        elements = resp.get("elements", list())
        if not elements:
            return altitud_str, "🌿 Mosaic agroforestal / Medi pelàgic"

        etiquetes = set()
        for el in elements:
            tags = el.get("tags", dict())
            nat = tags.get("natural", "")
            lu = tags.get("landuse", "")
            if nat == "wood" or lu == "forest":
                etiquetes.add("🌲 Bosc / Massa forestal")
            elif nat in ("scrub", "heath"):
                etiquetes.add("🌿 Matollar / Garriga mediterrània")
            elif nat == "grassland" or lu == "meadow":
                etiquetes.add("🌾 Prat / Pastura")
            elif lu in ("farmland", "orchard", "vineyard"):
                etiquetes.add("🚜 Sòl agrícola / Conreus")
            elif nat in ("wetland", "water") or "waterway" in tags:
                etiquetes.add("💧 Aiguamoll / Curs fluvial")
            elif nat in ("bare_rock", "sand"):
                etiquetes.add("🪨 Roquissar / Sòl nu")
            elif nat == "coastline":
                etiquetes.add("⚓ Litoral / Medi marí")

            if lu in ("residential", "industrial", "commercial"):
                etiquetes.add("🏘️ Sòl urbà / Industrial (<250m)")
            if "highway" in tags:
                etiquetes.add("🚨 Infraestructura viària (<250m)")

        habitat_str = " | ".join(sorted(list(etiquetes))) if etiquetes else "🌿 Hàbitat mixt no classificat"
        return altitud_str, habitat_str
    except Exception:
        return altitud_str, "⚪ Hàbitat no verificat"

def obtenir_qualitat_aire_utc(lat, lon, data_utc_str=None, hora_utc_str=None, mode_online=True):
    """Obté partícules en suspensió (PM2.5, PM10), NO2, pols sahariana i pol·len via Open-Meteo Air Quality."""
    if not mode_online or lat is None or lon is None or not data_utc_str or data_utc_str == "Sense data":
        return "N/D", "⚪ Sense dades aire"
    try:
        hora_num = int(str(hora_utc_str).split(":")[0]) if hora_utc_str and ":" in str(hora_utc_str) else 12
        url = crear_url("air-quality-api", "open-meteo.com", "/v1/air-quality")
        params = {
            "latitude": lat,
            "longitude": lon,
            "hourly": "pm10,pm2_5,nitrogen_dioxide,european_aqi,dust,grass_pollen,olive_pollen",
            "start_date": data_utc_str,
            "end_date": data_utc_str,
            "timezone": "UTC"
        }
        res = requests.get(url, params=params, timeout=6).json()
        hourly = res.get("hourly", dict())
        if hourly and "pm2_5" in hourly and len(hourly["pm2_5"]) > hora_num:
            pm25 = hourly["pm2_5"][hora_num]
            pm10 = hourly["pm10"][hora_num]
            no2 = hourly["nitrogen_dioxide"][hora_num]
            eaqi = hourly["european_aqi"][hora_num]

            extres = []
            dust_list = hourly.get("dust", [])
            dust_val = dust_list[hora_num] if len(dust_list) > hora_num else None
            if dust_val is not None and dust_val >= 20:
                extres.append(f"Pols sahariana: {round(dust_val)} µg/m³")

            gram_list = hourly.get("grass_pollen", [])
            oliv_list = hourly.get("olive_pollen", [])
            pol_gram = gram_list[hora_num] if len(gram_list) > hora_num else None
            pol_oliv = oliv_list[hora_num] if len(oliv_list) > hora_num else None
            if (pol_gram is not None and pol_gram >= 10) or (pol_oliv is not None and pol_oliv >= 10):
                extres.append(f"Pol·len actiu (Gram:{pol_gram or 0}/Oliv:{pol_oliv or 0} gr/m³)")

            sufix = f" | {' | '.join(extres)}" if extres else ""
            resum = f"PM2.5: {pm25} µg/m³ | PM10: {pm10} µg/m³ | NO2: {no2} µg/m³ (EAQI: {eaqi}){sufix}"
            supera = (pm25 is not None and pm25 > 15) or (pm10 is not None and pm10 > 45) or (no2 is not None and no2 > 25)
            estat_aire = "🔴 Supera llindar OMS" if supera else "🟢 Qualitat bona"
            return resum, estat_aire
    except Exception:
        pass
    return "N/D", "⚪ Sense dades aire"
    try:
        hora_num = int(str(hora_utc_str).split(":")[0]) if hora_utc_str and ":" in str(hora_utc_str) else 12
        url = crear_url("air-quality-api", "open-meteo.com", "/v1/air-quality")
        params = {
            "latitude": lat,
            "longitude": lon,
            "hourly": "pm10,pm2_5,nitrogen_dioxide,european_aqi",
            "start_date": data_utc_str,
            "end_date": data_utc_str,
            "timezone": "UTC"
        }
        res = requests.get(url, params=params, timeout=6).json()
        hourly = res.get("hourly", dict())
        if hourly and "pm2_5" in hourly and len(hourly["pm2_5"]) > hora_num:
            pm25 = hourly["pm2_5"][hora_num]
            pm10 = hourly["pm10"][hora_num]
            no2 = hourly["nitrogen_dioxide"][hora_num]
            eaqi = hourly["european_aqi"][hora_num]
            resum = f"PM2.5: {pm25} µg/m³ | PM10: {pm10} µg/m³ | NO2: {no2} µg/m³ (EAQI: {eaqi})"
            supera = (pm25 is not None and pm25 > 15) or (pm10 is not None and pm10 > 45) or (no2 is not None and no2 > 25)
            estat_aire = "🔴 Supera llindar OMS" if supera else "🟢 Qualitat bona"
            return resum, estat_aire
    except Exception:
        pass
    return "N/D", "⚪ Sense dades aire"

def avaluar_pressions_i_llindars(nom_cientific, grup_tax, habitat_str, data_utc_str, temp_c, humitat, estat_uicn, estat_aire):
    """Determina estacionalitat agrícola, pressió de caça/pesca (veda vs hàbil) i llindars ambientals."""
    mes = int(str(data_utc_str).split("-")[1]) if "-" in str(data_utc_str) else None
    nom_l = str(nom_cientific).lower()
    hab_l = str(habitat_str).lower()
    grup_l = str(grup_tax).lower()

    info_paisatge = []
    if "agrícola" in hab_l or "conreus" in hab_l:
        cicles = {
            1: "Repòs hivernal / Poda", 2: "Floració ametller/fruiter", 3: "Brotació primaveral",
            4: "Creixement cereal/vinya", 5: "Floració cultius estiu", 6: "Sega cereal / Maduració",
            7: "Rostoll estival / Regadiu", 8: "Collita fruita / Pre-verema", 9: "Verema / Llaurada",
            10: "Sembra cereal tardor", 11: "Collita oliva / Germinació", 12: "Repòs hivernal"
        }
        info_paisatge.append(f"🌾 Cultiu ({cicles.get(mes, 'Cicle anual')})")
    if "forestal" in hab_l or "bosc" in hab_l:
        info_paisatge.append("🌲 Cobertura forestal / Renaturalització")
    elif "matollar" in hab_l or "garriga" in hab_l:
        info_paisatge.append("🌿 Regeneració arbustiva / Matollar")
    elif "urbà" in hab_l or "industrial" in hab_l:
        info_paisatge.append("🏗️ Pressió urbanística / Fragmentació")

    cinegetiques_majors = ("sus scrofa", "capreolus capreolus", "cervus elaphus", "dama dama", "rupicapra pyrenaica", "ovis gmelini")
    cinegetiques_menors = ("vulpes vulpes", "oryctolagus cuniculus", "lepus granatensis", "alectoris rufa", "columba palumbus", "turdus philomelos", "scolopax rusticola")
    regulacio = "🛡️ Espècie no cinegètica / Protegida"

    if any(sp in nom_l for sp in cinegetiques_majors):
        if mes in (9, 10, 11, 12, 1, 2, 3):
            regulacio = "🎯 Cinegètica Major: Període HÀBIL de caça (Batudes)"
        else:
            regulacio = "🚫 Cinegètica Major: Època de VEDA (Cria/Gestació)"
    elif any(sp in nom_l for sp in cinegetiques_menors):
        if mes in (10, 11, 12, 1, 2):
            regulacio = "🎯 Cinegètica Menor: Període HÀBIL de caça"
        else:
            regulacio = "🚫 Cinegètica Menor: Època de VEDA"
    elif "actinopterygii" in grup_l or "mollusca" in grup_l or "crustacea" in grup_l or "marí" in hab_l or "fluvial" in hab_l:
        if "cetacea" in grup_l or "delphinidae" in grup_l or "balaenopteridae" in grup_l:
            regulacio = "🐋 Cetaci estrictament protegit (Sense pesca)"
        elif mes in (3, 4, 5, 6, 7, 8, 9):
            regulacio = "🎣 Medi aquàtic: Temporada alta de pesca"
        else:
            regulacio = "🐟 Medi aquàtic: Temporada baixa / Vedes hivernals"

    alertes_llindar = []
    if "Supera llindar" in str(estat_aire):
        alertes_llindar.append("Contaminació aire > llindar OMS")
    try:
        if temp_c != "N/D" and humitat != "N/D" and float(temp_c) > 32.0 and float(humitat) < 30.0:
            alertes_llindar.append("Estrès bioclimàtic extrem (Calor/Sequera)")
    except Exception:
        pass
    if "⚠️" in str(estat_uicn) and ("urbà" in hab_l or "HÀBIL" in regulacio):
        alertes_llindar.append("Espècie sensible sota pressió antròpica")

    if len(alertes_llindar) >= 2:
        llindar_final = f"🔴 CRÍTIC: {' + '.join(alertes_llindar)}"
    elif len(alertes_llindar) == 1:
        llindar_final = f"🟡 ALERTA LLINDAR: {alertes_llindar[0]}"
    else:
        llindar_final = "🟢 DINS DE LLINDAR AMBIENTAL PERMÈS"

    paisatge_str = " | ".join(info_paisatge) if info_paisatge else "🌿 Medi natural sense alteració"
    return f"{paisatge_str} || {regulacio}", llindar_final

def analitzar_terreny_satelit(lat, lon, data_utc_str=None, mode_online=True):
    """Descarrega la tessel·la satèl·lit del punt (lat, lon) i analitza l'estat del terreny (cultius, sega, obres, incendi)."""
    if not mode_online or lat is None or lon is None:
        return "📴 Sense teledetecció (Offline)", ""

    try:
        delta = 0.0022
        bbox = f"{lon - delta},{lat - delta},{lon + delta},{lat + delta}"
        url_img = (
            crear_url("server", "arcgisonline.com", "/ArcGIS/rest/services/World_Imagery/MapServer/export")
            + f"?bbox={bbox}&bboxSR=4326&size=400,400&imageSR=4326&format=jpg&f=image"
        )
        resp_img = requests.get(url_img, timeout=8)
        if resp_img.status_code != 200 or not resp_img.content:
            return "⚪ Imatge satèl·lit no disponible", ""

        b64_terreny = f"data:image/jpeg;base64,{base64.b64encode(resp_img.content).decode('utf-8')}"
        client = obtenir_client_gemini()
        if client is None:
            return "🛰️ Ortofoto capturada (pendent anàlisi IA)", b64_terreny

        prompt_terreny = f"""
        Analitza aquesta imatge aèria / satèl·lit d'alta resolució (400x400 m) centrada a ({lat}, {lon}), data {data_utc_str or 'actual'}.
        Identifica en UNA SOLA LÍNIA concisa (màxim 15 paraules) l'estat físic del terreny i possibles pertorbacions (Bosc dens, Matollar, Cultiu verd/madur, Camp segat/rostoll, Zona cremada/incendi, Tala, Noves carreteres/obres, Urbanització).
        """
        part_img = types.Part.from_bytes(data=resp_img.content, mime_type="image/jpeg")
        resposta = None
        for mod in ["gemini-3.5-flash-lite", "gemini-3.5-flash"]:
            try:
                resposta = client.models.generate_content(model=mod, contents=[part_img, prompt_terreny])
                if resposta and resposta.text:
                    break
            except Exception:
                continue

        diagnosi = resposta.text.strip().replace("\n", " ") if (resposta and resposta.text) else "🛰️ Cobertura territorial registrada"
        return diagnosi, b64_terreny
    except Exception:
        return "⚪ Error en lectura satèl·lit", ""

def avaluar_agents_externs_i_aire(lat, lon, notes_ia="", data_utc_str=None, hora_utc_str=None, mode_online=True):
    """Detecta trànsit aeri, parcs eòlics/heliports, humitat del sòl i agents externs (drons, maquinària, trets)."""
    agents = []
    notes_l = str(notes_ia).lower()

    if any(p in notes_l for p in ("dron", "drone", "uav", "hèlix")):
        agents.append("🛸 Dron / UAV detectat a l'escena")
    if any(p in notes_l for p in ("helicòpter", "avioneta", "avió", "aeronau")):
        agents.append("🚁 Aeronau / Helicòpter a baixa alçada")
    if any(p in notes_l for p in ("tret", "detonació", "escopeta", "caçador")):
        agents.append("💥 Detonació / Activitat cinegètica")
    if any(p in notes_l for p in ("motoserra", "tractor", "maquinària", "excavadora")):
        agents.append("🚜 Maquinària forestal / agrícola")

    if not mode_online or lat is None or lon is None:
        return " | ".join(agents) if agents else "🟢 Sense pertorbacions aèries/externes", "N/D"

    try:
        url_osm = crear_url("overpass-api", "de", "/api/interpreter")
        consulta = f"""
        [out:json][timeout:6];
        (
          node(around:3000,{lat},{lon})["aeroway"~"aerodrome|helipad"];
          way(around:3000,{lat},{lon})["aeroway"~"aerodrome|helipad|runway"];
          node(around:3000,{lat},{lon})["power"="generator"]["generator:source"="wind"];
        );
        out tags 5;
        """
        res_osm = requests.post(url_osm, data={"data": consulta}, timeout=6).json()
        for el in res_osm.get("elements", list()):
            tags = el.get("tags", dict())
            if "aeroway" in tags:
                agents.append("✈️ Proximitat Heliport / Aeròdrom (<3km - Trànsit aeri)")
            if tags.get("generator:source") == "wind":
                agents.append("🌬️ Parc Eòlic (<3km - Risc col·lisió aus/quiròpters)")
    except Exception:
        pass

    try:
        if data_utc_str == datetime.now(timezone.utc).strftime("%Y-%m-%d"):
            d = 0.09
            url_sky = crear_url("opensky-network", "org", "/api/states/all")
            r_sky = requests.get(
                url_sky,
                params={"lamin": lat - d, "lomin": lon - d, "lamax": lat + d, "lomax": lon + d},
                timeout=4
            )
            if r_sky.status_code == 200:
                estats = r_sky.json().get("states") or list()
                vols_baixos = [s for s in estats if s[7] is not None and float(s[7]) < 1500]
                if vols_baixos:
                    agents.append(f"🛩️ {len(vols_baixos)} aeronau(s) a baixa alçada (<1500m - OpenSky)")
    except Exception:
        pass

    sol_str = "N/D"
    try:
        if data_utc_str and data_utc_str != "Sense data":
            hora_num = int(str(hora_utc_str).split(":")[0]) if hora_utc_str and ":" in str(hora_utc_str) else 12
            url_sol = crear_url("archive-api", "open-meteo.com", "/v1/archive")
            r_sol = requests.get(
                url_sol,
                params={
                    "latitude": lat, "longitude": lon,
                    "start_date": data_utc_str, "end_date": data_utc_str,
                    "hourly": "soil_moisture_0_to_7cm,shortwave_radiation",
                    "timezone": "UTC"
                },
                timeout=5
            ).json()
            h_data = r_sol.get("hourly", dict())
            if h_data and "soil_moisture_0_to_7cm" in h_data and len(h_data["soil_moisture_0_to_7cm"]) > hora_num:
                sm = h_data["soil_moisture_0_to_7cm"][hora_num]
                rad = h_data["shortwave_radiation"][hora_num]
                sol_str = f"Humitat sòl: {sm} m³/m³ | Radiació: {rad} W/m²"
    except Exception:
        pass

    agents_final = " | ".join(sorted(list(set(agents)))) if agents else "🟢 Sense pertorbacions aèries/externes"
    return agents_final, sol_str

def generar_sintesi_i_alertes_correlacio(df, mode_online=True):
    """Calcula correlacions estadístiques multivariants, dispara alertes significatives i redacta hipòtesis ecològiques."""
    alertes_sig = []
    troballes = []

    if df is None or len(df) < 3:
        return [], ["ℹ️ Calen almenys 3 registres filtrats per calcular correlacions significatives."]

    df_num = df.copy()
    df_num["temp_num"] = pd.to_numeric(df_num["temp_c"], errors="coerce")
    df_num["alt_num"] = pd.to_numeric(df_num.get("altitud_m", pd.Series(dtype=str)).astype(str).str.replace(" m", "", regex=False), errors="coerce")

    if df_num["temp_num"].notna().sum() >= 4 and df_num["alt_num"].notna().sum() >= 4:
        corr_ta = df_num["temp_num"].corr(df_num["alt_num"])
        if pd.notna(corr_ta) and abs(corr_ta) >= 0.6:
            alertes_sig.append(f"📈 **Gradient Altitudinal Significatiu (r = {corr_ta:.2f}):** Forta associació entre cota ({int(df_num['alt_num'].min())}–{int(df_num['alt_num'].max())} m) i règim tèrmic.")
            troballes.append(f"Correlació temperatura-altitud r={corr_ta:.2f}")

    if "agents_externs" in df.columns:
        amb_pertorb = df[~df["agents_externs"].astype(str).str.startswith("🟢")]
        if len(amb_pertorb) > 0:
            pct_pert = round((len(amb_pertorb) / len(df)) * 100, 1)
            esp_afectades = ", ".join(amb_pertorb["especie"].dropna().unique()[:4])
            if pct_pert >= 20.0 or amb_pertorb["estat_uicn"].astype(str).str.contains("⚠️", na=False).any():
                alertes_sig.append(f"🚨 **Alerta de Pertorbació Externa ({pct_pert}%):** Agents externs (trànsit aeri/drons/maquinària/caça) coexistint amb: *{esp_afectades}*.")
            troballes.append(f"Pertorbacions externes en el {pct_pert}% de captures ({esp_afectades})")

    if "llindar_ambiental" in df.columns:
        critics = df[df["llindar_ambiental"].astype(str).str.contains("🔴|🟡", na=False)]
        if len(critics) > 0:
            pct_crit = round((len(critics) / len(df)) * 100, 1)
            alertes_sig.append(f"⚠️ **Superació de Llindars Ambientals ({pct_crit}%):** {len(critics)} observació(ns) sota estrès de qualitat de l'aire (PM2.5/NO2) o calor extrema.")
            troballes.append(f"{len(critics)} registres fora de llindar ambiental òptim")

    if "estat_terreny_sat" in df.columns:
        canvis_terreny = df[df["estat_terreny_sat"].astype(str).str.contains("segat|cremada|incendi|obres|tala|carreteres", case=False, na=False)]
        if len(canvis_terreny) > 0:
            esp_terreny = ", ".join(canvis_terreny["especie"].dropna().unique()[:4])
            alertes_sig.append(f"🛰️ **Canvi Coetani del Terreny Detectat per Satèl·lit:** Associat a sega, obres o pertorbació amb presència de: *{esp_terreny}*.")
            troballes.append(f"Alteració del terreny per satèl·lit vinculada a {esp_terreny}")

    hipotesis = []
    if troballes:
        resum_dades = f"Registres: {len(df)} | Espècies: {df['nom_cientific'].nunique()} | Troballes: {'; '.join(troballes)}"
        if mode_online:
            client = obtenir_client_gemini()
            if client is not None:
                try:
                    prompt_hip = f"""
                    Ets un ecòleg quantitatiu. A partir d'aquestes evidències estadístiques de BioGuardia Catalunya:
                    {resum_dades}
                    Redacta 2 hipòtesis científiques breus i contrastables (en català, màxim 2 línies cadascuna) sobre la relació entre aquestes variables ambientals i la biodiversitat observada.
                    """
                    for mod in ["gemini-3.5-flash-lite", "gemini-3.5-flash"]:
                        try:
                            r = client.models.generate_content(model=mod, contents=prompt_hip)
                            if r and r.text:
                                hipotesis = [lin.strip() for lin in r.text.strip().split("\n") if lin.strip()]
                                break
                        except Exception:
                            continue
                except Exception:
                    pass
        if not hipotesis:
            hipotesis = [f"🔬 **Hipòtesi de treball:** Les condicions detectades ({'; '.join(troballes)}) modulen l'activitat i la distribució espacial de les espècies registrades."]

    return alertes_sig, hipotesis

def cercar_literatura_cientifica(nom_cientific, tema_extra="biodiversity conservation disease invasive", max_resultats=4):
    """Consulta OpenAlex API (articles científics, revistes i tesis doctorals) per a l'espècie o alerta."""
    if not nom_cientific or str(nom_cientific).lower() in ("indeterminat", "desconeguda"):
        return []
    try:
        url = crear_url("api", "openalex.org", "/works")
        params = {
            "search": f"{nom_cientific} {tema_extra}",
            "sort": "publication_date:desc",
            "per-page": max_resultats
        }
        res = requests.get(url, params=params, timeout=7).json()
        articles = []
        for w in res.get("results", []):
            titol = w.get("title") or "Sense títol"
            any_pub = w.get("publication_year") or ""
            doi = w.get("doi") or w.get("id") or ""
            tipus = w.get("type") or "article"
            articles.append({
                "titol": titol,
                "any": any_pub,
                "tipus": tipus,
                "enllac": doi
            })
        return articles
    except Exception:
        return []

def obtenir_client_gemini():
    """Retorna el client oficial de Gemini si hi ha clau API configurada."""
    api_key = st.secrets.get("GEMINI_API_KEY") or os.environ.get("GEMINI_API_KEY")
    if not api_key:
        return None
    return genai.Client(api_key=api_key, vertexai=False)

def avaluar_emergencia_sanitaria_i_risc(df):
    """Calcula el pes de risc territorial per al Mapa de Calor i detecta brots sanitaris/plagues (<15 dies)."""
    punts_risc = []
    alertes_brot = []
    especies_critiques = []

    if df is None or df.empty:
        return pd.DataFrame(), [], []

    for _, row in df.iterrows():
        try:
            lat_v = float(row["lat"])
            lon_v = float(row["lon"])
        except Exception:
            continue

        pes = 1.0
        motius = []
        if "Invasora" in str(row.get("estat_ecologic", "")) or "Exòtica" in str(row.get("estat_ecologic", "")):
            pes += 4.0
            motius.append("Invasora")
        if any(k in str(row.get("estat_sanitari", "")) for k in ("Anomalia", "Patologia", "Traumatisme", "Ferit", "Sarna", "Coixesa")):
            pes += 5.0
            motius.append("Patologia/Lesió")
        if any(k in str(row.get("benestar_animal", "")) for k in ("Estrès", "Fugida", "Desorientació")):
            pes += 3.0
            motius.append("Estrès/Baix benestar")
        if "Carretera" in str(row.get("entorn_osm", "")) or "CRÍTIC" in str(row.get("llindar_ambiental", "")):
            pes += 3.0
            motius.append("Pressió viària/ambiental")

        punts_risc.append({
            "lat": lat_v,
            "lon": lon_v,
            "pes_risc": pes,
            "detall": f"{row.get('especie', '')} ({', '.join(motius) if motius else 'Activitat normal'})"
        })

    df_valid = df.copy()
    df_valid["dt_parsed"] = pd.to_datetime(df_valid["data_utc"], errors="coerce")

    for (estacio, nom_cien), grup in df_valid.groupby(["estacio", "nom_cientific"]):
        if str(nom_cien).lower() in ("indeterminat", "desconeguda", ""):
            continue
        grup_ord = grup.dropna(subset=["dt_parsed"]).sort_values("dt_parsed")
        if len(grup_ord) < 2:
            continue

        span_dies = (grup_ord["dt_parsed"].max() - grup_ord["dt_parsed"].min()).days
        if span_dies <= 15:
            afectats_salut = grup_ord[
                grup_ord["estat_sanitari"].astype(str).str.contains("Anomalia|Patologia|Traumatisme|Ferit|Sarna", na=False) |
                grup_ord["benestar_animal"].astype(str).str.contains("Estrès|Fugida|Desorientació", na=False)
            ]
            if len(afectats_salut) >= 2:
                esp_nom = grup_ord.iloc[0]["especie"]
                alertes_brot.append(f"🚨 **EMERGÈNCIA SANITÀRIA / BENESTAR ({estacio}):** {len(afectats_salut)} individus de *{esp_nom}* (*{nom_cien}*) amb patologies o estrès agut en {span_dies} dies.")
                especies_critiques.append(nom_cien)

            es_plaga = grup_ord["estat_ecologic"].astype(str).str.contains("Invasora|Exòtica", na=False).any()
            if es_plaga and len(grup_ord) >= 3:
                esp_nom = grup_ord.iloc[0]["especie"]
                alertes_brot.append(f"🪲 **ALERTA D'EXPLOSIÓ DE PLAGA / INVASORA ({estacio}):** {len(grup_ord)} registres acumulats de *{esp_nom}* (*{nom_cien}*) en {span_dies} dies.")
                especies_critiques.append(nom_cien)

    return pd.DataFrame(punts_risc), alertes_brot, list(set(especies_critiques))

def homogeneitzar_i_enriquir_csv_extern(df_extern, columnes_desti, mode_online=True, max_files_enriquir=50):
    """Mapeja columnes d'arxius externs (GBIF, iNat, Excel propi) i els enriqueix amb clima, aire, altitud i taxonomia."""
    if df_extern is None or df_extern.empty:
        return pd.DataFrame(columns=columnes_desti)

    # 1. Diccionari d'equivalències habituals (Darwin Core, iNaturalist, Excel en català/castellà/anglès)
    mapa_cols = {
        "scientificName": "nom_cientific", "species": "nom_cientific", "nom_cientific": "nom_cientific",
        "vernacularName": "especie", "common_name": "especie", "especie": "especie",
        "decimalLatitude": "lat", "latitude": "lat", "latitud": "lat", "lat": "lat",
        "decimalLongitude": "lon", "longitude": "lon", "longitud": "lon", "lon": "lon",
        "eventDate": "data_utc", "observed_on": "data_utc", "data": "data_utc", "data_utc": "data_utc",
        "eventTime": "hora_utc", "hora": "hora_utc", "hora_utc": "hora_utc",
        "locality": "estacio", "place_guess": "estacio", "estacio": "estacio", "ubicacio": "estacio",
        "individualCount": "agrupacio", "organismID": "individu_id", "occurrenceRemarks": "notes"
    }

    df_norm = pd.DataFrame()
    for col_orig in df_extern.columns:
        col_neta = str(col_orig).strip()
        if col_neta in mapa_cols:
            df_norm[mapa_cols[col_neta]] = df_extern[col_orig]
        elif col_neta in columnes_desti:
            df_norm[col_neta] = df_extern[col_orig]

    # 2. Completar columnes mancants amb valors per defecte
    for col in columnes_desti:
        if col not in df_norm.columns:
            df_norm[col] = "N/D"

    df_norm["validacio"] = df_norm["validacio"].replace("N/D", "✅ Validat (Importat)")
    df_norm["visibilitat"] = df_norm["visibilitat"].replace("N/D", "🌐 Compartit (Xarxa Comuna)")
    df_norm["sensor"] = df_norm["sensor"].replace("N/D", "📥 Dataset Extern Enriquit")
    df_norm["data_utc"] = df_norm["data_utc"].astype(str).str[:10]
    df_norm["hora_utc"] = df_norm["hora_utc"].replace("N/D", "12:00").astype(str).str[:5]

    # 3. Enriquiment automàtic en línia (clima, qualitat de l'aire, altitud, UICN i català)
    if mode_online:
        for idx, row in df_norm.head(max_files_enriquir).iterrows():
            nom_cien = str(row.get("nom_cientific", "Indeterminat"))
            df_norm.at[idx, "especie"] = normalitzar_nom_catala(str(row.get("especie", nom_cien)), nom_cien)
            _, uicn = obtenir_info_taxon_uicn(nom_cien, mode_online=True)
            df_norm.at[idx, "estat_uicn"] = uicn

            try:
                lat_v, lon_v = float(row["lat"]), float(row["lon"])
                data_v, hora_v = str(row["data_utc"]), str(row["hora_utc"])
                alt_s, hab_s = obtenir_altitud_i_habitat(lat_v, lon_v, mode_online=True)
                df_norm.at[idx, "altitud_m"] = alt_s
                df_norm.at[idx, "entorn_osm"] = hab_s

                if "-" in data_v and ":" in hora_v:
                    h_num = int(hora_v.split(":")[0])
                    df_m, _ = obtenir_meteo_horaria(lat_v, lon_v, data_utc_str=data_v, mode_online=True)
                    if df_m is not None and h_num in df_m.index:
                        m = df_m.loc[h_num]
                        df_norm.at[idx, "temp_c"] = m["temperature_2m"]
                        df_norm.at[idx, "humitat_%"] = m["relative_humidity_2m"]
                        df_norm.at[idx, "pluja_mm"] = m["precipitation"]
                        df_norm.at[idx, "vent_kmh"] = m["wind_speed_10m"]
                        df_norm.at[idx, "pressio_hpa"] = m.get("surface_pressure", "N/D")
                        df_norm.at[idx, "fenomen_meteo"] = interpretar_codi_wmo(m.get("weather_code"), m.get("visibility"))

                    q_aire, e_aire = obtenir_qualitat_aire_utc(lat_v, lon_v, data_utc_str=data_v, hora_utc_str=hora_v, mode_online=True)
                    df_norm.at[idx, "qualitat_aire"] = q_aire
                    _, llindar = avaluar_pressions_i_llindars(nom_cien, "", hab_s, data_v, df_norm.at[idx, "temp_c"], df_norm.at[idx, "humitat_%"], uicn, e_aire)
                    df_norm.at[idx, "llindar_ambiental"] = llindar
            except Exception:
                continue

    return df_norm[columnes_desti]
