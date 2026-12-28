from datetime import date
import math

import pandas as pd


def filtrar_periode(
    df: pd.DataFrame,
    data_inici: date,
    data_fi: date,
    incloure_sense_data: bool = False,
) -> pd.DataFrame:
    dates = pd.to_datetime(df["data_utc"], errors="coerce").dt.date
    dins_periode = dates.ge(data_inici) & dates.le(data_fi)
    if incloure_sense_data:
        dins_periode |= dates.isna()
    return df.loc[dins_periode]


def calcular_indicadors_resum(df: pd.DataFrame) -> dict[str, int | float | None]:
    dates = pd.to_datetime(df["data_utc"], errors="coerce").dropna()
    registres_datats = len(dates)
    if registres_datats:
        dies_calendari = max(1, (dates.max() - dates.min()).days + 1)
        registres_per_100_dies = round(registres_datats / dies_calendari * 100, 1)
    else:
        dies_calendari = None
        registres_per_100_dies = None

    deteccions_juvenils = int(
        df["edat_sexe"].astype(str).str.contains("Cria|Immadur", case=False, na=False).sum()
    )
    proporcio_juvenils = round(deteccions_juvenils / len(df) * 100, 1) if len(df) else 0.0

    taxons = df["nom_cientific"].astype("string").str.strip().dropna()
    taxons = taxons[~taxons.str.casefold().isin({"", "n/d", "none", "nan", "indeterminat", "desconeguda"})]
    frequències = taxons.value_counts()
    shannon = 0.0
    for recompte in frequències:
        proporcio = recompte / len(taxons)
        shannon -= proporcio * math.log(proporcio)
    if taxons.empty:
        shannon = None

    return {
        "dies_calendari": dies_calendari,
        "deteccions_juvenils": deteccions_juvenils,
        "proporcio_juvenils": proporcio_juvenils,
        "registres_datats": registres_datats,
        "registres_per_100_dies": registres_per_100_dies,
        "shannon": shannon,
        "taxons_identificats": int(taxons.nunique()),
    }
