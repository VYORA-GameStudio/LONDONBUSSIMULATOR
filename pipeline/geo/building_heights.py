"""Altura de cada edificio de una zona: superficie menos terreno (LiDAR de 1 m), con su fiabilidad.

Uso: python building_heights.py [--zona piloto]
Escribe data/build/heights-<zona>.json. Tener dato no es tener la altura correcta: cada edificio queda como
  fiable     la planta está casi toda ocupada por un volumen de altura coherente
  dudoso     hay dato, pero mezcla suelo y volúmenes: revisar a mano
  sin_dato   muy pequeño, o sin nada en pie cuando se voló
"""
import json
import sys
import zipfile

import numpy as np
import pyarrow.parquet as pq
import rasterio
import shapely
import shapely.affinity
from pyproj import Transformer
from rasterio.features import geometry_mask
from rasterio.merge import merge

from common import RAW, ROOT, zone

# Torres anchas de altura publicada (Wikipedia, 24-12-2026): nombre, este, norte, metros, tolerancia.
# Solo descartan errores groseros de unidades, cota o posición: no validan cubiertas ni cornisas.
CONTROL = (("Victoria Tower", 530_224, 179_376, 98.5, 3), ("Elizabeth Tower", 530_270, 179_641, 96.0, 7))
MIN_AREA = 30  # m²; por debajo son casetas y mobiliario
MIN_CELLS = 12
MIN_FILLED = 0.9  # parte de la planta que debe superar 2 m


def raster(product, bounds):
    sources = []
    for path in sorted((RAW / "lidar").glob(f"{product}-*.zip")):
        name = next(n for n in zipfile.ZipFile(path).namelist() if n.endswith(".tif"))
        sources.append(rasterio.open(f"zip://{path}!{name}"))
    if not sources:
        sys.exit(f"Faltan teselas de {product}: ejecuta fetch_lidar.py")
    data, transform = merge(sources, bounds=bounds, nodata=-9999)
    return np.where(data[0] < -100, np.nan, data[0]), transform


def classify(cells):
    """Estado y percentiles 50 y 90 a partir de las alturas sobre el suelo de una planta."""
    cells = cells[np.isfinite(cells)]
    if len(cells) < MIN_CELLS or np.percentile(cells, 90) < 2:
        return "sin_dato", None, None
    p50, p90 = np.percentile(cells, (50, 90))
    solid = (cells > 2).mean() >= MIN_FILLED and p50 >= 0.5 * p90
    return "fiable" if solid else "dudoso", round(float(p50), 1), round(float(p90), 1)


def main():
    name, bounds = zone(sys.argv)
    pad = 60
    window = (bounds[0] - pad, bounds[1] - pad, bounds[2] + pad, bounds[3] + pad)
    ground, transform = raster("lidar_composite_dtm", window)
    surface, other = raster("lidar_composite_last_return_dsm", window)
    if transform != other or ground.shape != surface.shape:
        sys.exit("Terreno y superficie no encajan")
    above = surface - ground
    if name == "piloto":
        for title, east, north, published, tolerance in CONTROL:
            col, row = map(int, ~transform * (east, north))
            measured = float(np.nanmax(above[row - 14:row + 14, col - 14:col + 14]))
            print(f"control {title}: máximo LiDAR {measured:.1f} m, publicado {published} m")
            if abs(measured - published) > tolerance:
                sys.exit("El LiDAR no coincide con la altura publicada")

    def cells(shape):
        inner = shape.buffer(-1)  # evita calle y vecinos en el borde
        return above[geometry_mask([inner if not inner.is_empty else shape], above.shape, transform, invert=True)]

    to_bng = Transformer.from_crs(4326, 27700, always_xy=True)
    area, rows, moved = shapely.box(*bounds), [], []
    for b in pq.read_table(RAW / "overture" / name / "building.parquet").to_pylist():
        shape = shapely.transform(shapely.from_wkb(b["geometry"]), lambda a: np.column_stack(to_bng.transform(a[:, 0], a[:, 1])))
        if not area.contains(shape.centroid):
            continue
        state, p50, p90 = classify(cells(shape))
        rows.append({"id": b["id"], "name": (b["names"] or {}).get("primary"), "area": round(shape.area, 1), "state": state,
                     "p50": p50, "p90": p90, "osm": b["height"], "floors": b["num_floors"]})
        if shape.area >= MIN_AREA:
            moved.append(classify(cells(shapely.affinity.translate(shape, 30, 30)))[0])
    out = ROOT / "data" / "build" / f"heights-{name}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(rows, ensure_ascii=False, indent=1))

    big = [r for r in rows if r["area"] >= MIN_AREA]
    share = lambda states, s: f"{states.count(s)} ({states.count(s) / len(states):.1%})"  # noqa: E731
    states = [r["state"] for r in big]
    print(f"celdas sin dato: terreno {np.isnan(ground).mean():.2%}, superficie {np.isnan(surface).mean():.2%}")
    print(f"edificios de {MIN_AREA} m² o más: {len(big)}")
    for s in ("fiable", "dudoso", "sin_dato"):
        print(f"  {s:9} {share(states, s):14} con las plantas movidas 30 m: {share(moved, s)}")
    pairs = [(r["p90"], r["osm"]) for r in big if r["state"] == "fiable" and r["osm"]]
    if pairs:
        diff = np.array([a - b for a, b in pairs])
        print(f"fiables con altura en OSM: {len(pairs)}; p90 LiDAR menos OSM, mediana {np.median(diff):+.1f} m (definiciones distintas)")
    print("dudosos mayores:")
    for r in sorted((r for r in big if r["state"] == "dudoso"), key=lambda r: -r["area"])[:15]:
        print(f"  {(r['name'] or r['id'][:8])[:42]:42} {r['area']:8.0f} m²  p50 {r['p50']:5}  p90 {r['p90']:5}  OSM {r['osm']}")


if __name__ == "__main__":
    main()
