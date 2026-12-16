import os
import requests
import pandas as pd
from datetime import datetime, timezone

RUTA_CSV = "data/registre_global/registre_global_catalunya.csv"
MAX_REGISTRES_TOTAL = 15000  # Límit segur (~4 MB) per garantir fluïdesa a Streamlit Cloud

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

def obtenir_inaturalist_historic_i_recent(pagines=5, per_pagina=100):
    """Obté observacions verificades de Catalunya i el mar Català (tota la biodiversitat) amb data i coordenades."""
    url = "https://api.inaturalist.org/v1/observations"
    files = []
    for pag in range(1, pagines + 1):
        params = {
            "swlat": 40.50, "swlng": 0.10, "nelat": 42.90, "nelng": 3.40,
            "quality_grade": "research",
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
                nom_comu = taxon.get("preferred_common_name") or nom_cien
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
                    "estat_terreny_sat": "N/D",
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
                    "estat_ecologic": "🚨 Invasora (Exòtica)" if taxon.get("introduced") else "✅ Autòctona",
                    "fenologia": "Dins de temporada habitual",
                    "sensor": "🎙️ Bioacústica Pública (iNat CAT)" if te_so else "📷 Xarxa Pública (iNaturalist CAT)",
                    "confianca_ia": "Alta",
                    "franja_llum": "☀️ Dia",
                    "temp_c": "N/D", "humitat_%": "N/D", "pluja_mm": "N/D", "vent_kmh": "N/D",
                    "pressio_hpa": "N/D", "fenomen_meteo": "N/D", "lluna_%": "N/D",
                    "qualitat_aire": "N/D", "sol_radiacio": "N/D",
                    "agents_externs": "🟢 Sense pertorbacions registrades",
                    "pressions_regulacio": "🛡️ Registre xarxa ciutadana",
                    "llindar_ambiental": "🟢 DINS DE LLINDAR AMBIENTAL PERMÈS",
                    "notes": f"Sincronitzat automàticament (iNat ID: {obs.get('id')})"
                })
        except Exception as e:
            print(f"Error iNaturalist pàg {pag}: {e}")
    return files

def obtenir_gbif_historic_catalunya(anys=(2005, 2010, 2015, 2020, 2024, 2025, 2026), limit_per_any=120):
    """Obté cites històriques i actuals de Catalunya (BDBC, ICO, ICM-CSIC) via GBIF API."""
    url = "https://api.gbif.org/v1/occurrence/search"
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
                if not occ.get("species") or occ.get("decimalLatitude") is None or len(data_raw) < 10:
                    continue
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
                    "estat_terreny_sat": "N/D",
                    "data_utc": data_raw,
                    "hora_utc": "12:00",
                    "especie": occ.get("vernacularName") or occ.get("species"),
                    "nom_cientific": occ.get("species"),
                    "gbif_key": f"GBIF:{occ.get('speciesKey')}" if occ.get("speciesKey") else "N/D",
                    "grup_taxonomic": occ.get("kingdom") or "Biodiversitat",
                    "estat_uicn": "🟢 Risc mínim / Sense amenaça",
                    "individu_id": "Sense ID",
                    "freq_khz": "Bioacústica GBIF" if es_so else "N/D",
                    "trets_biologics": "Cita científica / Històrica",
                    "accio": "Registre acústic" if es_so else "Cita oficial / Històrica",
                    "agrupacio": "Solitari (1 ind.)",
                    "edat_sexe": "Indeterminat",
                    "estat_sanitari": "✅ Sa / Normal",
                    "benestar_animal": "😌 Conducta natural / Relaxat",
                    "estat_ecologic": "✅ Autòctona",
                    "fenologia": "Dins de temporada habitual",
                    "sensor": "🌐 Repositori GBIF Catalunya (BDBC/ICO/CSIC)",
                    "confianca_ia": "Alta",
                    "franja_llum": "☀️ Dia",
                    "temp_c": "N/D", "humitat_%": "N/D", "pluja_mm": "N/D", "vent_kmh": "N/D",
                    "pressio_hpa": "N/D", "fenomen_meteo": "N/D", "lluna_%": "N/D",
                    "qualitat_aire": "N/D", "sol_radiacio": "N/D",
                    "agents_externs": "🟢 Sense pertorbacions registrades",
                    "pressions_regulacio": "🛡️ Repositori científic",
                    "llindar_ambiental": "🟢 DINS DE LLINDAR AMBIENTAL PERMÈS",
                    "notes": f"Dataset GBIF ({any_q}): {occ.get('datasetName') or occ.get('institutionCode') or 'GBIF.es'}"
                })
        except Exception as e:
            print(f"Error GBIF any {any_q}: {e}")
    return files

if __name__ == "__main__":
    os.makedirs(os.path.dirname(RUTA_CSV), exist_ok=True)
    df_existent = pd.read_csv(RUTA_CSV) if os.path.exists(RUTA_CSV) else pd.DataFrame(columns=COLUMNES)

    nous = obtenir_inaturalist_historic_i_recent() + obtenir_gbif_historic_catalunya()
    if nous:
        df_nous = pd.DataFrame(nous)
        df_total = pd.concat([df_existent, df_nous], ignore_index=True)
        for col in COLUMNES:
            if col not in df_total.columns:
                df_total[col] = "N/D"
        df_total = df_total[COLUMNES].drop_duplicates(subset=["estacio", "data_utc", "nom_cientific", "lat", "lon"], keep="first")
        if len(df_total) > MAX_REGISTRES_TOTAL:
            df_total = df_total.tail(MAX_REGISTRES_TOTAL)
        df_total.to_csv(RUTA_CSV, index=False)
        print(f"Sincronització completada: {len(df_total)} registres totals desats.")
