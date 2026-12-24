"""Descarga las teselas LiDAR de 1 m (Environment Agency) que cubren una zona.

Uso: python fetch_lidar.py [oeste sur este norte]   (EPSG:27700; por defecto, la zona piloto)
Una petición cada vez y sin repetir lo ya descargado: el servicio limita el tráfico.
"""
import http.client
import json
import sys
import time
import urllib.error

from pyproj import Transformer

from common import PILOT, RAW, fetch, record

API = "https://environment.data.gov.uk/tiles/collections/survey"
PRODUCTS = ("lidar_composite_dtm", "lidar_composite_last_return_dsm")


def main():
    w, s, e, n = map(float, sys.argv[1:5]) if len(sys.argv) > 4 else PILOT
    to_wgs = Transformer.from_crs(27700, 4326, always_xy=True)
    ring = [to_wgs.transform(*p) for p in ((w, s), (e, s), (e, n), (w, n), (w, s))]
    body = json.dumps({"type": "Polygon", "coordinates": [ring]}).encode()
    found = json.loads(fetch(f"{API}/search", body, {"Content-Type": "application/geo+json"}))["results"]
    best = {}
    for r in found:
        if r["product"]["id"] in PRODUCTS and r["resolution"]["id"] == "1":
            key = (r["product"]["id"], r["tile"]["id"])
            if key not in best or r["year"]["id"] > best[key]["year"]["id"]:
                best[key] = r
    if not best:
        sys.exit("El servicio no ofrece LiDAR de 1 m para esa zona")
    out = RAW / "lidar"
    out.mkdir(parents=True, exist_ok=True)
    missing = []
    for (product, tile), r in sorted(best.items()):
        path = out / f"{product}-{r['year']['id']}-{tile}.zip"
        if path.exists():
            print("ya estaba", path.name)
            continue
        try:
            data = fetch(r["uri"])
        except (urllib.error.HTTPError, OSError, http.client.HTTPException) as error:
            print("FALLA", path.name, error, flush=True)
            missing.append(path.name)
            time.sleep(5)
            continue
        if data[:2] != b"PK":
            sys.exit(f"{path.name}: la respuesta no es un ZIP")
        path.write_bytes(data)
        record(path, url=r["uri"], license="Open Government Licence",
               attribution="© Environment Agency copyright and/or database right")
        print(path.name, f"{len(data) / 1e6:.1f} MB", flush=True)
        time.sleep(3)
    if missing:
        sys.exit(f"Faltan {len(missing)} teselas; vuelve a ejecutar más tarde")


if __name__ == "__main__":
    main()
