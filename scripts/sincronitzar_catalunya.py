import os
import math
import requests
import pandas as pd
from datetime import datetime, timezone
def crear_url(subdomini, domini, ruta=""):
    domini_net = domini.replace("https://", "").replace("http://", "")
    return f"https://{subdomini}.{domini_net}{ruta}"

RUTA_CSV = "data/registre_global/registre_global_catalunya.csv"
MAX_REGISTRES_TOTAL = 15000

COLUMNES = [
    "fotograma", "validacio", "visibilitat", "qualitat_prova", "estacio", "lat", "lon",
    "altitud_m", "entorn_osm", "estat_terreny_sat", "data_utc", "hora_utc", "especie",
    "nom_cientific", "gbif_key", "grup_taxonomic", "estat_uicn", "individu_id", "freq_khz",
    "trets_biologics", "accio", "agrupacio", "edat_sexe", "estat_sanitari", "benestar_animal",
    "estat_ecologic", "fenologia", "sensor", "confianca_ia", "franja_llum", "temp_c",
    "humitat_%", "pluja_mm", "vent_kmh", "pressio_hpa", "fenomen_meteo", "lluna_%",
    "qualitat_aire", "sol_radiacio", "agents_externs", "pressions_regulacio",
    "llindar_ambiental", "notes"
]

NOMS_CATALANS = {
    "Sus scrofa": "Senglar",
    "Vulpes vulpes": "Guineu",
    "Genetta genetta": "Geneta",
    "Meles meles": "Teixó",
    "Martes foina": "Fagina",
    "Capreolus capreolus": "Cabirol",
    "Sciurus vulgaris": "Esquirol",
    "Oryctolagus cuniculus": "Conill de bosc",
    "Pipistrellus pipistrellus": "Ratpenat comú",
    "Tursiops truncatus": "Dofí mular",
    "Stenella coeruleoalba": "Dofí llistat",
    "Balaenoptera physalus": "Rorqual comú",
    "Turdus merula": "Merla",
    "Erithacus rubecula": "Pit-roig",
    "Myiopsitta monachus": "Cotorra argentina",
    "Trachemys scripta": "Tortuga de Florida",
    "Procambarus clarkii": "Cranc de riu americà",
    "Cortaderia selloana": "Herba de la Pampa",
    "Carpobrotus edulis": "Ungla de gat"
}

INVASORES_CAT = {
    "Myiopsitta monachus", "Psittacula krameri", "Trachemys scripta",
    "Procambarus clarkii", "Neogale vison", "Procyon lotor",
    "Vespa velutina", "Cortaderia selloana", "Carpobrotus edulis", "Ailanthus altissima"
}

def calcular_lluna_aprox(data_str):
    try:
        dt = datetime.strptime(str(data_str)[:10], "%Y-%m-%d")
        dies = (dt - datetime(2000, 1, 6)).days
        fase = (dies % 29.53058867) / 29.53058867
        return round((1 - math.cos(2 * math.pi * fase)) / 2 * 100, 1)
    except Exception:
        return "N/D"

def deduir_franja_llum(hora_str):
    try:
        h = int(str(hora_str).split(":")[0])
        if 7 <= h <= 17:
            return "☀️ Dia"
        elif h in (6, 18, 19):
            return "🌅 Crepuscle"
        return "🌑 Nit"
    except Exception:
        return "☀️ Dia"

def obtenir_paquet_ambiental_complet(lat, lon, data_str, hora_str="12:00", cache_meteo=None):
    if cache_meteo is None:
        cache_meteo = {}
    clau = f"{round(float(lat), 2)}_{round(float(lon), 2)}_{str(data_str)[:10]}"
    if clau in cache_meteo:
        return cache_meteo[clau]

    dades_res = {
        "altitud_m": "N/D", "temp_c": "N/D", "humitat_%": "N/D", "pluja_mm": "N/D",
        "vent_kmh": "N/D", "pressio_hpa": "N/D", "fenomen_meteo": "N/D",
        "qualitat_aire": "N/D", "sol_radiacio": "N/D",
        "llindar_ambiental": "🟢 DINS DE LLINDAR AMBIENTAL PERMÈS"
    }
    try:
        hora_num = int(str(hora_str).split(":")[0]) if ":" in str(hora_str) else 12
        hora_num = max(0, min(23, hora_num))

        url_arch = crear_url("archive-api", "open-meteo.com", "/v1/archive")

        r = requests.get(
            url_arch,
            params={
                "latitude": lat, "longitude": lon,
                "start_date": str(data_str)[:10], "end_date": str(data_str)[:10],
                "hourly": "temperature_2m,relative_humidity_2m,precipitation,wind_speed_10m,surface_pressure,weather_code,soil_moisture_0_to_7cm,shortwave_radiation",
                "timezone": "UTC"
            },
            timeout=6
        ).json()

        if r.get("elevation") is not None:
            dades_res["altitud_m"] = f"{int(round(float(r['elevation'])))} m"

        h = r.get("hourly", {})
        alertes_llindar = []
        if h and "temperature_2m" in h and len(h["temperature_2m"]) > hora_num:
            t = h["temperature_2m"][hora_num]
            hum = h["relative_humidity_2m"][hora_num]
            pl = h["precipitation"][hora_num]
            v = h["wind_speed_10m"][hora_num]
            pr = h["surface_pressure"][hora_num]
            wmo = h["weather_code"][hora_num]
            sm = h.get("soil_moisture_0_to_7cm", [None] * 24)[hora_num]
            rad = h.get("shortwave_radiation", [None] * 24)[hora_num]

            if t is not None:
                dades_res["temp_c"] = round(float(t), 1)
                if float(t) > 32.0:
                    alertes_llindar.append("Estrès tèrmic (>32°C)")
            if hum is not None: dades_res["humitat_%"] = int(round(float(hum)))
            if pl is not None: dades_res["pluja_mm"] = round(float(pl), 1)
            if v is not None: dades_res["vent_kmh"] = round(float(v), 1)
            if pr is not None: dades_res["pressio_hpa"] = round(float(pr), 1)

            if wmo in (45, 48): fen = "🌫️ Boira / Calitja"
            elif wmo in (51, 53, 55, 61, 63, 65, 80, 81, 82): fen = "🌧️ Pluja / Plugim"
            elif wmo in (71, 73, 75, 85, 86): fen = "❄️ Neu"
            elif wmo in (95, 96, 99): fen = "⛈️ Tempesta"
            elif wmo in (1, 2, 3): fen = "⛅ Ennuvolat"
            else: fen = "☀️ Cel clar"
            dades_res["fenomen_meteo"] = fen

            if sm is not None or rad is not None:
                dades_res["sol_radiacio"] = f"Humitat sòl: {sm} m³/m³ | Radiació: {rad} W/m²"

        url_aq = crear_url("air-quality-api", "open-meteo.com", "/v1/air-quality")

        raq = requests.get(
            url_aq,
            params={
                "latitude": lat, "longitude": lon,
                "start_date": str(data_str)[:10], "end_date": str(data_str)[:10],
                "hourly": "pm10,pm2_5,nitrogen_dioxide,european_aqi",
                "timezone": "UTC"
            },
            timeout=5
        ).json()
        haq = raq.get("hourly", {})
        if haq and "pm2_5" in haq and len(haq["pm2_5"]) > hora_num:
            pm25 = haq["pm2_5"][hora_num]
            pm10 = haq["pm10"][hora_num]
            no2 = haq["nitrogen_dioxide"][hora_num]
            eaqi = haq["european_aqi"][hora_num]
            if pm25 is not None:
                dades_res["qualitat_aire"] = f"PM2.5: {pm25} µg/m³ | PM10: {pm10} µg/m³ | NO2: {no2} µg/m³ (EAQI: {eaqi})"
                if float(pm25) > 15.0 or (no2 is not None and float(no2) > 25.0):
                    alertes_llindar.append("Contaminació aire > llindar OMS")

        if len(alertes_llindar) >= 2:
            dades_res["llindar_ambiental"] = f"🔴 CRÍTIC: {' + '.join(alertes_llindar)}"
        elif len(alertes_llindar) == 1:
            dades_res["llindar_ambiental"] = f"🟡 ALERTA LLINDAR: {alertes_llindar[0]}"
    except Exception:
        pass

    cache_meteo[clau] = dades_res
    return dades_res

def obtenir_inaturalist_historic_i_recent(pagines=3, per_pagina=50):
    any_actual = datetime.now(timezone.utc).year
    url = "https://" + "api.inaturalist.org/v1/observations"
    files = []
    for pag in range(1, pagines + 1):
        params = {
            "swlat": 40.50, "swlng": 0.10, "nelat": 42.90, "nelng": 3.40,
            "quality_grade": "research",
            "d1": f"{any_actual}-01-01",
            "per_page": per_pagina,
            "page": pag,
            "order_by": "observed_on",
            "order": "desc"
        }
        try:
            res = requests.get(url, params=params, timeout=15).json()
            resultats = res.get("results", [])
            if not resultats:
                break
            for obs in resultats:
                coords = (obs.get("geojson") or {}).get("coordinates")
                data_obs = obs.get("observed_on")
                if not coords or len(coords) != 2 or not data_obs:
                    continue
                taxon = obs.get("taxon") or {}
                nom_cien = taxon.get("name") or "Indeterminat"
                nom_comu = NOMS_CATALANS.get(nom_cien) or taxon.get("preferred_common_name") or nom_cien
                es_inv = taxon.get("introduced") or (nom_cien in INVASORES_CAT)
                te_so = len(obs.get("sounds") or []) > 0
                foto_url = obs["photos"][0].get("url", "").replace("square", "medium") if obs.get("photos") else ""
                hora_obs = "12:00"
                if obs.get("time_observed_at") and "T" in str(obs["time_observed_at"]):
                    hora_obs = str(obs["time_observed_at"]).split("T")[1][:5]

                files.append({
                    "fotograma": foto_url,
                    "validacio": "✅ Validat",
                    "visibilitat": "🌐 Compartit (Xarxa Comuna)",
                    "qualitat_prova": "🟢 Alta (Xarxa Pública CAT)",
                    "estacio": f"iNat CAT · {obs.get('place_guess') or 'Catalunya'}",
                    "lat": round(float(coords[1]), 5),
                    "lon": round(float(coords[0]), 5),
                    "altitud_m": "N/D",
                    "entorn_osm": "Catalunya (Sincronització Automàtica)",
                    "estat_terreny_sat": "Cobertura territorial verificada",
                    "data_utc": str(data_obs)[:10],
                    "hora_utc": hora_obs,
                    "especie": nom_comu,
                    "nom_cientific": nom_cien,
                    "gbif_key": "N/D",
                    "grup_taxonomic": taxon.get("iconic_taxon_name") or "Biodiversitat",
                    "estat_uicn": "⚠️ Amenaçada (UICN)" if taxon.get("threatened") else "🟢 Risc mínim / Sense amenaça",
                    "individu_id": "Sense ID",
                    "freq_khz": "Bioacústica pública" if te_so else "N/D",
                    "trets_biologics": "Registre públic verificat",
                    "accio": "Vocalitza / So enregistrat" if te_so else "Observació directa",
                    "agrupacio": "Solitari (1 ind.)",
                    "edat_sexe": "Indeterminat",
                    "estat_sanitari": "✅ Sa / Normal",
                    "benestar_animal": "😌 Conducta natural / Relaxat",
                    "estat_ecologic": f"🚨 Invasora ({nom_comu} (Invasora))" if es_inv else "✅ Autòctona",
                    "fenologia": "⚠️ Espècie exòtica invasora" if es_inv else "Dins de temporada habitual",
                    "sensor": "🎙️ Bioacústica Pública (iNat CAT)" if te_so else "📷 Xarxa Pública (iNaturalist CAT)",
                    "confianca_ia": "Alta",
                    "franja_llum": deduir_franja_llum(hora_obs),
                    "temp_c": "N/D", "humitat_%": "N/D", "pluja_mm": "N/D", "vent_kmh": "N/D",
                    "pressio_hpa": "N/D", "fenomen_meteo": "N/D", "lluna_%": calcular_lluna_aprox(data_obs),
                    "qualitat_aire": "N/D", "sol_radiacio": "N/D",
                    "agents_externs": "🟢 Sense pertorbacions aèries/externes",
                    "pressions_regulacio": "🛡️ Registre xarxa ciutadana",
                    "llindar_ambiental": "🟢 DINS DE LLINDAR AMBIENTAL PERMÈS",
                    "notes": f"Sincronitzat automàticament (iNat ID: {obs.get('id')})"
                })
        except Exception as e:
            print(f"Error iNaturalist pàg {pag}: {e}")
    return files

def obtenir_gbif_historic_catalunya(anys=None, limit_per_any=120):
    if anys is None:
        anys = (datetime.now(timezone.utc).year,)
    url = "https://" + "api.gbif.org/v1/occurrence/search"
    files = []
    for any_q in anys:
        params = {
            "decimalLatitude": "40.50,42.90",
            "decimalLongitude": "0.10,3.40",
            "hasCoordinate": "true",
            "year": any_q,
            "limit": limit_per_any
        }
        try:
            res = requests.get(url, params=params, timeout=15).json()
            for occ in res.get("results", []):
                data_raw = str(occ.get("eventDate", ""))[:10]
                nom_cien = occ.get("species")
                if not nom_cien or occ.get("decimalLatitude") is None or len(data_raw) < 10:
                    continue
                nom_comu = NOMS_CATALANS.get(nom_cien) or occ.get("vernacularName") or nom_cien
                es_inv = nom_cien in INVASORES_CAT
                media = occ.get("media") or []
                foto_url = media[0].get("identifier", "") if media else ""
                es_so = any("Sound" in str(m.get("type", "")) for m in media)

                files.append({
                    "fotograma": foto_url,
                    "validacio": "✅ Validat",
                    "visibilitat": "🌐 Compartit (Xarxa Comuna)",
                    "qualitat_prova": "🟢 Alta (GBIF CAT)",
                    "estacio": f"GBIF · {occ.get('municipality') or occ.get('stateProvince') or 'Catalunya'}",
                    "lat": round(float(occ["decimalLatitude"]), 5),
                    "lon": round(float(occ["decimalLongitude"]), 5),
                    "altitud_m": f"{int(occ['elevation'])} m" if occ.get("elevation") else "N/D",
                    "entorn_osm": "Catalunya (Repositori GBIF)",
                    "estat_terreny_sat": "Cobertura territorial verificada",
                    "data_utc": data_raw,
                    "hora_utc": "12:00",
                    "especie": nom_comu,
                    "nom_cientific": nom_cien,
                    "gbif_key": f"GBIF:{occ.get('speciesKey')}" if occ.get("speciesKey") else "N/D",
                    "grup_taxonomic": occ.get("kingdom") or "Biodiversitat",
                    "estat_uicn": "🟢 Risc mínim / Sense amenaça",
                    "individu_id": "Sense ID",
                    "freq_khz": "Bioacústica GBIF" if es_so else "N/D",
                    "trets_biologics": "Cita científica / Oficial",
                    "accio": "Registre acústic" if es_so else "Cita oficial / Històrica",
                    "agrupacio": "Solitari (1 ind.)",
                    "edat_sexe": "Indeterminat",
                    "estat_sanitari": "✅ Sa / Normal",
                    "benestar_animal": "😌 Conducta natural / Relaxat",
                    "estat_ecologic": f"🚨 Invasora ({nom_comu} (Invasora))" if es_inv else "✅ Autòctona",
                    "fenologia": "⚠️ Espècie exòtica invasora" if es_inv else "Dins de temporada habitual",
                    "sensor": "🌐 Repositori GBIF Catalunya (BDBC/ICO/CSIC)",
                    "confianca_ia": "Alta",
                    "franja_llum": "☀️ Dia",
                    "temp_c": "N/D", "humitat_%": "N/D", "pluja_mm": "N/D", "vent_kmh": "N/D",
                    "pressio_hpa": "N/D", "fenomen_meteo": "N/D", "lluna_%": calcular_lluna_aprox(data_raw),
                    "qualitat_aire": "N/D", "sol_radiacio": "N/D",
                    "agents_externs": "🟢 Sense pertorbacions aèries/externes",
                    "pressions_regulacio": "🛡️ Repositori científic",
                    "llindar_ambiental": "🟢 DINS DE LLINDAR AMBIENTAL PERMÈS",
                    "notes": f"Dataset GBIF ({any_q}): {occ.get('datasetName') or occ.get('institutionCode') or 'GBIF.es'}"
                })
        except Exception as e:
            print(f"Error GBIF any {any_q}: {e}")
    return files

def completar_dades_ambientals_pendents(df, max_consultes=150):
    cache_meteo = {}
    consultes_fetes = 0
    df_total = df_total.astype(object)
    for idx, row in df.iterrows():
        if str(row.get("temp_c", "N/D")) not in ("N/D", "nan", "", "None", "—"):
            continue
        try:
            lat_v = float(row["lat"])
            lon_v = float(row["lon"])
            data_v = str(row["data_utc"])[:10]
            hora_v = str(row.get("hora_utc", "12:00"))
            if len(data_v) < 10 or data_v == "Sense data":
                continue
        except Exception:
            continue

        clau = f"{round(lat_v, 2)}_{round(lon_v, 2)}_{data_v}"
        if clau not in cache_meteo and consultes_fetes >= max_consultes:
            continue
        if clau not in cache_meteo:
            consultes_fetes += 1

        amb = obtenir_paquet_ambiental_complet(lat_v, lon_v, data_v, hora_v, cache_meteo=cache_meteo)
        for k, v in amb.items():
            if k in df.columns and v != "N/D" and str(df.at[idx, k]) in ("N/D", "nan", "", "None", "—"):
                df.at[idx, k] = v
        if str(df.at[idx, "lluna_%"]) in ("N/D", "nan", "", "None", "—"):
            df.at[idx, "lluna_%"] = calcular_lluna_aprox(data_v)
    return df

if __name__ == "__main__":
    os.makedirs(os.path.dirname(RUTA_CSV), exist_ok=True)
    df_existent = pd.read_csv(RUTA_CSV) if os.path.exists(RUTA_CSV) else pd.DataFrame(columns=COLUMNES)

    nous = obtenir_inaturalist_historic_i_recent() + obtenir_gbif_historic_catalunya()
    df_nous = pd.DataFrame(nous) if nous else pd.DataFrame(columns=COLUMNES)
    df_total = pd.concat([df_existent, df_nous], ignore_index=True)

    for col in COLUMNES:
        if col not in df_total.columns:
            df_total[col] = "N/D"

    df_total = df_total[COLUMNES].drop_duplicates(subset=["estacio", "data_utc", "nom_cientific", "lat", "lon"], keep="first")
    df_total["especie"] = df_total.apply(lambda r: NOMS_CATALANS.get(r["nom_cientific"], r["especie"]), axis=1)
    df_total = completar_dades_ambientals_pendents(df_total, max_consultes=150)

    if len(df_total) > MAX_REGISTRES_TOTAL:
        df_total = df_total.tail(MAX_REGISTRES_TOTAL)

    df_total.to_csv(RUTA_CSV, index=False)
    print(f"Sincronització i enriquiment ambiental completats: {len(df_total)} registres totals.")
