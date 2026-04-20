import time
import pandas as pd
from geopy.geocoders import Nominatim
from geopy.exc import GeocoderTimedOut

geolocator = Nominatim(user_agent="predictrent_dpd")

_cache = {}

def normalize_distrito(distrito):
    # "Caballeros, Punta Hermosa" → "Punta Hermosa"
    # "Miraflores, Lima" → "Miraflores"
    parts = [p.strip() for p in distrito.split(",")]
    # Last meaningful part that isn't "Lima"
    for part in reversed(parts):
        if part.lower() not in ("lima", ""):
            return part
    return parts[0]

def geocode_district(distrito):
    if not distrito:
        return None, None
    if distrito in _cache:
        return _cache[distrito]
    normalized = normalize_distrito(distrito)
    query = f"{normalized}, Lima, Peru"
    try:
        loc = geolocator.geocode(query, timeout=10)
        time.sleep(1.1)  # Nominatim rate limit
        if loc:
            _cache[distrito] = (loc.latitude, loc.longitude)
            return loc.latitude, loc.longitude
    except GeocoderTimedOut:
        pass
    _cache[distrito] = (None, None)
    return None, None

def geocode_dataframe(df):
    lats, lons = [], []
    distritos = df["distrito"].tolist()
    unique = list(dict.fromkeys(d for d in distritos if d))
    print(f"Geocodificando {len(unique)} distritos únicos...")
    for d in unique:
        lat, lon = geocode_district(d)
        print(f"  {d} → {lat}, {lon}")
    for d in distritos:
        lat, lon = geocode_district(d) if d else (None, None)
        lats.append(lat)
        lons.append(lon)
    df["latitud"] = lats
    df["longitud"] = lons
    return df

if __name__ == "__main__":
    df = pd.read_csv("data/raw/inmuebles_raw.csv")
    df = geocode_dataframe(df)
    df.to_csv("data/raw/inmuebles_raw.csv", index=False)
    print(f"Geocodificados: {df['latitud'].notna().sum()}/{len(df)}")
