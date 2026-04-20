"""
Procesa el CSV de ocurrencias PNP descargado del ArcGIS del Mininter.
Fuente: seguridadciudadana.mininter.gob.pe (SIPCOPM)
"""
import pandas as pd
import h3
from datetime import datetime, timedelta

RESOLUTION = 8
RAW_PATH = "data/raw/denuncias_pnp.csv"
OUT_PATH = "data/processed/delitos_h3.csv"

LAT_MIN, LAT_MAX = -12.5, -11.7
LON_MIN, LON_MAX = -77.2, -76.8

def main():
    df = pd.read_csv(RAW_PATH, low_memory=False)
    print(f"Cargado: {len(df)} registros")

    # Clean coordinates
    df["latitud"] = pd.to_numeric(df["latitud"], errors="coerce")
    df["longitud"] = pd.to_numeric(df["longitud"], errors="coerce")
    df = df.dropna(subset=["latitud", "longitud"])
    df = df[
        df["latitud"].between(LAT_MIN, LAT_MAX) &
        df["longitud"].between(LON_MIN, LON_MAX)
    ]
    print(f"Tras filtro Lima: {len(df)} registros")

    # fecha_registro is Unix timestamp in milliseconds
    df["fecha"] = pd.to_datetime(df["fecha_registro"], unit="ms", errors="coerce")
    cutoff = datetime.now() - timedelta(days=365)
    before = len(df)
    df = df[df["fecha"] >= cutoff]
    print(f"Últimos 12 meses: {before} → {len(df)} registros")

    # Add H3 index
    df["hex_id"] = df.apply(
        lambda r: h3.latlng_to_cell(r["latitud"], r["longitud"], RESOLUTION),
        axis=1
    )

    # Aggregate by hex + tipo
    summary = (
        df.groupby(["hex_id", "generico"])
        .size()
        .reset_index(name="conteo")
        .rename(columns={"generico": "tipo_delito"})
    )

    summary["baja_confianza"] = summary["conteo"] < 5

    summary.to_csv(OUT_PATH, index=False)
    print(f"Hexágonos únicos: {summary['hex_id'].nunique()}")
    print(f"Total filas en delitos_h3.csv: {len(summary)}")
    print(f"Exportado → {OUT_PATH}")

if __name__ == "__main__":
    main()
