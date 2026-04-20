import pandas as pd
import osmnx as ox
import h3
from shapely.geometry import Point

RESOLUTION = 8
RADIUS_M = 1000

TAG_MAP = {
    "park": "parque", "garden": "parque", "playground": "parque",
    "train_station": "transporte", "subway_entrance": "transporte",
    "bus_station": "transporte", "station": "transporte",
    "supermarket": "comercio", "convenience": "comercio",
    "mall": "comercio", "marketplace": "comercio",
    "school": "educacion", "university": "educacion",
    "hospital": "salud", "clinic": "salud", "pharmacy": "salud",
}

OSM_TAGS = {
    "amenity": ["park", "hospital", "clinic", "school", "university", "bus_station", "marketplace"],
    "leisure": ["park", "garden", "playground"],
    "public_transport": ["station"],
    "railway": ["station", "subway_entrance", "train_station"],
    "shop": ["supermarket", "convenience", "mall"],
}

def normalize_tag(row):
    for col in ["amenity", "leisure", "public_transport", "railway", "shop"]:
        val = row.get(col)
        if val and val in TAG_MAP:
            return TAG_MAP[val]
    return "otro"

def get_pois_for_hex(hex_id):
    try:
        lat, lon = h3.cell_to_latlng(hex_id)
        gdf = ox.features_from_point((lat, lon), tags=OSM_TAGS, dist=RADIUS_M)
        records = []
        for _, feat in gdf.iterrows():
            cat = normalize_tag(feat)
            name = feat.get("name", "")
            geom = feat.geometry
            if geom is None:
                continue
            centroid = geom.centroid if geom.geom_type != "Point" else geom
            dist = Point(lon, lat).distance(Point(centroid.x, centroid.y)) * 111320
            records.append({
                "hex_id": hex_id,
                "categoria": cat,
                "nombre": name,
                "distancia_m": round(dist, 1),
            })
        return records
    except Exception:
        return []

def main():
    df = pd.read_csv("data/processed/inmuebles.csv")
    unique_hexes = df["h3_index_8"].dropna().unique().tolist()
    print(f"Extrayendo POIs para {len(unique_hexes)} hexágonos únicos...")

    all_pois = []
    for i, hex_id in enumerate(unique_hexes):
        pois = get_pois_for_hex(hex_id)
        all_pois.extend(pois)
        if (i + 1) % 10 == 0:
            print(f"  {i+1}/{len(unique_hexes)} hexágonos procesados, {len(all_pois)} POIs")

    pois_df = pd.DataFrame(all_pois)
    pois_df.to_csv("data/processed/pois.csv", index=False)
    print(f"Total POIs: {len(pois_df)} → data/processed/pois.csv")

if __name__ == "__main__":
    main()
