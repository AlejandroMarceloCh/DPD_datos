import h3
import pandas as pd

RESOLUTION = 8

def add_h3_index(df, lat_col="latitud", lon_col="longitud", out_col="h3_index_8"):
    def to_h3(row):
        try:
            if pd.notna(row[lat_col]) and pd.notna(row[lon_col]):
                return h3.latlng_to_cell(row[lat_col], row[lon_col], RESOLUTION)
        except Exception:
            pass
        return None
    df[out_col] = df.apply(to_h3, axis=1)
    return df

if __name__ == "__main__":
    df = pd.read_csv("data/raw/inmuebles_raw.csv")
    df = add_h3_index(df)
    indexed = df["h3_index_8"].notna().sum()
    print(f"H3 indexados: {indexed}/{len(df)}")
    df.to_csv("data/processed/inmuebles.csv", index=False)
    print("Exportado → data/processed/inmuebles.csv")
