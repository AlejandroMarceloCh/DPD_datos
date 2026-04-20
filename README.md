# PredictRent — Parte 1: Pipeline de Ingestión de Datos

## Descripción
Pipeline de datos para el proyecto de predicción de alquileres en Lima.
Extrae, limpia e indexa datos de tres fuentes: Urbania, PNP y OpenStreetMap.

## Estructura

```
predictrent/
├── data/
│   ├── raw/          # Datos crudos tal como llegan de cada fuente
│   └── processed/    # Datos limpios, geocodificados e indexados con H3
├── src/
│   ├── scraper.py    # Extracción de inmuebles desde Urbania
│   ├── geocoder.py   # Geocodificación de distritos vía Nominatim
│   ├── h3_indexer.py # Conversión lat/lon → Hex-ID (resolución 8)
│   ├── pnp.py        # Procesamiento del CSV de denuncias PNP
│   └── pois.py       # Extracción de POIs desde OpenStreetMap
├── requirements.txt
└── main.py           # Orquestador del pipeline completo
```

## Instalación

```bash
python3 -m venv venv
source venv/bin/activate  # Mac/Linux
pip install -r requirements.txt
playwright install chromium
```

## Uso

### Pipeline completo
```bash
# Primero descarga manualmente el CSV de PNP en data/raw/denuncias_pnp.csv
# Fuente: https://www.datosabiertos.gob.pe (buscar "denuncias" o "delitos")
venv/bin/python main.py
```

### Módulos individuales
```bash
venv/bin/python src/scraper.py     # Solo scraping Urbania
venv/bin/python src/geocoder.py    # Solo geocodificación
venv/bin/python src/h3_indexer.py  # Solo indexación H3
venv/bin/python src/pnp.py         # Solo procesamiento PNP
venv/bin/python src/pois.py        # Solo POIs OSM
```

## Entregables

| Archivo | Descripción |
|---|---|
| `data/processed/inmuebles.csv` | Propiedades limpias con precio USD, área m², distrito, coordenadas y h3_index_8 |
| `data/processed/delitos_h3.csv` | Denuncias PNP agregadas por hexágono H3, con flag de baja_confianza |
| `data/processed/pois.csv` | POIs de OSM dentro de 1km de cada hexágono, normalizados a 5 categorías |

## Esquema de columnas — inmuebles.csv

| Columna | Tipo | Descripción |
|---|---|---|
| id_portal | string | ID único del anuncio en Urbania |
| url | string | URL del anuncio |
| precio_usd | float | Precio en USD (convertido desde PEN si aplica, tipo de cambio 3.35) |
| area_m2 | float | Área total en m² |
| num_habitaciones | int | Número de dormitorios |
| num_banos | int | Número de baños |
| distrito | string | Distrito según portal (ej. "Miraflores, Lima") |
| direccion | string | Dirección del anuncio |
| latitud | float | Latitud geocodificada (Nominatim) |
| longitud | float | Longitud geocodificada (Nominatim) |
| h3_index_8 | string | Hex-ID H3 resolución 8 (~0.7 km²) |

## Decisiones de calidad

- **Descarte obligatorio:** registros sin precio_usd o sin area_m2
- **Validación de negocio:** area < 20 m² o precio <= 0 → descartado
- **Geocodificación:** por distrito (cacheada), no por dirección exacta — reduce llamadas a Nominatim
- **H3 resolución 8:** hexágonos de ~0.7 km² para Lima urbana; permite joins O(1) con delitos y POIs
- **Baja confianza PNP:** hexágonos con menos de 5 denuncias marcados como `baja_confianza=True`

## Métricas de calidad

- Propiedades extraídas de Urbania (30 páginas): **769**
- Propiedades geocodificadas: **769/769**
- Propiedades con H3 index: **769/769**
- Hexágonos únicos cubiertos: **31**
- POIs extraídos desde OSM: **4,756** (parque: 1953, educación: 1348, comercio: 1048, salud: 285, transporte: 122)
- Delitos descargados del Mininter SIPCOPM (ArcGIS): **109,914** (Lima, todas las fechas)
- Delitos filtrados últimos 12 meses: **21,550**
- Hexágonos únicos con delitos: **915**
- Fuente: `seguridadciudadana.mininter.gob.pe` — coordenadas exactas por incidente
