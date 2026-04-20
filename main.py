"""
Orquestador del pipeline completo.
Uso: venv/bin/python main.py
Requiere: data/raw/denuncias_pnp.csv descargado manualmente de datosabiertos.gob.pe
"""
import subprocess
import sys

python = sys.executable

steps = [
    ("1. Scraping Urbania",        ["python", "src/scraper.py"]),
    ("2. Geocodificación",         ["python", "src/geocoder.py"]),
    ("3. Indexación H3 inmuebles", ["python", "src/h3_indexer.py"]),
    ("4. Procesamiento PNP",       ["python", "src/pnp.py"]),
    ("5. Extracción POIs OSM",     ["python", "src/pois.py"]),
]

for name, cmd in steps:
    print(f"\n{'='*50}\n{name}\n{'='*50}")
    cmd[0] = python
    result = subprocess.run(cmd, capture_output=False)
    if result.returncode != 0:
        print(f"ERROR en {name} (código {result.returncode}) — continuando...")
