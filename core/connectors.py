import os
import math
import ephem
import requests
import pandas as pd
from datetime import datetime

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

def descobrir_biodiversitat_local(lat, lon, radi_km=10, max_especies=15):
    params = {"lat": lat, "lng": lon, "radius": radi_km, "per_page": max_especies}
    res = requests.get(f"{BASE_INAT}/observations/species_counts", params=params, timeout=10).json()
    cataleg = {}
    for item in res.get("results", []):
        taxon = item.get("taxon", {})
        nom_cien = taxon.get("name")
        nom_comu = taxon.get("preferred_common_name") or nom_cien
        if nom_cien:
            cataleg[nom_cien] = {"nom_comu": nom_comu, "observacions_zona": item.get("count", 0)}
    return cataleg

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
        "etiqueta": "📍 Estació Geolocalitzada",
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
