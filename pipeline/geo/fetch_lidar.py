"""Descarga las teselas LiDAR de 1 m (Environment Agency) que cubren una zona y comprueba que no falta nada.

Uso: python fetch_lidar.py [--zona piloto] [--fijar]
Compara cada GeoTIFF con el manifiesto versionado (manifests/lidar-<zona>.json); --fijar lo reescribe.
Termina con error si falta una tesela, si algún fichero está dañado o si su contenido ha cambiado.
"""
import hashlib
import http.client
import io
import json
import pathlib
import sqlite3
import sys
import tempfile
import time
import zipfile

from pyproj import Transformer

from common import RAW, fetch, record, write, zone

API = "https://environment.data.gov.uk/tiles/collections/survey"
PRODUCTS = ("lidar_composite_dtm", "lidar_composite_last_return_dsm")
YEAR = "2022"  # versión del mosaico, no fecha del vuelo
TILE = 5000
MANIFESTS = pathlib.Path(__file__).parent / "manifests"


def tile_names(bounds):
    """Teselas de 5 km de la malla británica que tocan la zona. Solo cuadrícula TQ (Londres)."""
    w, s, e, n = bounds
    if not (500_000 <= w < e <= 600_000 and 100_000 <= s < n <= 200_000):
        sys.exit("Zona fuera de la cuadrícula TQ")
    columns = range(int(w // TILE), int(-(-e // TILE)))
    rows = range(int(s // TILE), int(-(-n // TILE)))
    return [f"TQ{(c * 5) % 100:02d}{(r * 5) % 100:02d}" for c in columns for r in rows]


def inspect(data):
    """Comprueba el ZIP entero y describe su GeoTIFF. El ZIP cambia en cada descarga; el GeoTIFF no."""
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        if bad := z.testzip():
            raise zipfile.BadZipFile(f"dañado: {bad}")
        tif = [n for n in z.namelist() if n.endswith(".tif")]
        if len(tif) != 1:
            raise zipfile.BadZipFile("no contiene un único GeoTIFF")
        content = z.read(tif[0])
        flights = set()
        for name in (n for n in z.namelist() if n.endswith(".gpkg")):
            with tempfile.NamedTemporaryFile(suffix=".gpkg") as f:
                f.write(z.read(name))
                f.flush()
                db = sqlite3.connect(f.name)
                for (table,) in db.execute("select table_name from gpkg_contents").fetchall():
                    cursor = db.execute(f'select * from "{table}"')
                    fields = [d[0] for d in cursor.description]
                    if "SD_FLOWN" in fields:
                        flights |= {f"{r[fields.index('SD_FLOWN')][:10]}/{r[fields.index('ED_FLOWN')][:10]}" for r in cursor}
                db.close()
    return {"tif": tif[0], "bytes": len(content), "sha256": hashlib.sha256(content).hexdigest(), "flown": sorted(flights)}


def main():
    name, bounds = zone(sys.argv)
    expected = [(p, t) for p in PRODUCTS for t in tile_names(bounds)]
    out = RAW / "lidar"
    offered = {}
    if any(not (out / f"{p}-{YEAR}-{t}.zip").exists() for p, t in expected):
        w, s, e, n = bounds
        to_wgs = Transformer.from_crs(27700, 4326, always_xy=True)
        ring = [to_wgs.transform(*p) for p in ((w, s), (e, s), (e, n), (w, n), (w, s))]
        body = json.dumps({"type": "Polygon", "coordinates": [ring]}).encode()
        for r in json.loads(fetch(f"{API}/search", body, {"Content-Type": "application/geo+json"}))["results"]:
            if r["resolution"]["id"] == "1" and r["year"]["id"] == YEAR:
                offered[r["product"]["id"], r["tile"]["id"]] = r["uri"]
    path = MANIFESTS / f"lidar-{name}.json"
    known = json.loads(path.read_text()) if path.exists() else {}
    found, problems = {}, []
    for product, tile in expected:
        file = out / f"{product}-{YEAR}-{tile}.zip"
        try:
            if file.exists():
                state = "ya estaba"
                data = file.read_bytes()
            elif (product, tile) not in offered:
                raise LookupError("el servicio no la ofrece")
            else:
                state = "descargada"
                data = fetch(offered[product, tile])
                time.sleep(3)
            info = inspect(data)
            if state == "descargada":
                write(file, data)
                record(file, url=offered[product, tile], license="OGL-UK-3.0",
                       attribution="© Environment Agency copyright and/or database right")
        except (OSError, LookupError, EOFError, zipfile.BadZipFile, sqlite3.Error, http.client.HTTPException) as error:
            problems.append(f"{file.name}: {error}")
            print("FALLA", problems[-1], flush=True)
            continue
        found[file.name] = info
        if "--fijar" not in sys.argv and known.get(file.name, {}).get("sha256") != info["sha256"]:
            problems.append(f"{file.name}: no coincide con el manifiesto")
        print(state, file.name, f"{info['bytes'] / 1e6:.0f} MB, vuelos {', '.join(info['flown']) or 'sin fecha'}", flush=True)
    print(f"Zona {name}: {len(found)} de {len(expected)} teselas válidas ({len(found) / len(expected):.0%})")
    if problems:
        sys.exit("\n".join([f"{len(problems)} problema(s); vuelve a ejecutar, lo válido no se repite:", *problems]))
    if "--fijar" in sys.argv:
        write(path, (json.dumps(found, indent=1, ensure_ascii=False) + "\n").encode())


if __name__ == "__main__":
    main()
