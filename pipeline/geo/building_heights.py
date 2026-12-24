"""Altura de cada edificio de la zona piloto: superficie menos terreno (LiDAR de 1 m).

Escribe data/build/heights-pilot.json y muestra cobertura y comparación con alturas de OSM.
"""
import json
import zipfile

import numpy as np
import pyarrow.parquet as pq
import rasterio
import shapely
from pyproj import Transformer
from rasterio.features import geometry_mask
from rasterio.merge import merge

from common import PILOT, RAW, ROOT

# Torres anchas de altura publicada (Wikipedia, 24-12-2026): nombre, este, norte, metros, tolerancia.
# Se excluyen agujas y columnas finas: una malla de 1 m no las recoge.
CONTROL = (("Victoria Tower", 530_224, 179_376, 98.5, 3), ("Elizabeth Tower", 530_270, 179_641, 96.0, 7))
MIN_CELLS = 12  # menos celdas de 1 m no dan una altura fiable


def raster(product, bounds):
    sources = []
    for path in sorted((RAW / "lidar").glob(f"{product}-*.zip")):
        name = next(n for n in zipfile.ZipFile(path).namelist() if n.endswith(".tif"))
        sources.append(rasterio.open(f"zip://{path}!{name}"))
    assert sources, f"faltan teselas de {product}: ejecuta fetch_lidar.py"
    data, transform = merge(sources, bounds=bounds, nodata=-9999)
    return np.where(data[0] < -100, np.nan, data[0]), transform


def main():
    pad = 60
    bounds = (PILOT[0] - pad, PILOT[1] - pad, PILOT[2] + pad, PILOT[3] + pad)
    ground, transform = raster("lidar_composite_dtm", bounds)
    surface, other = raster("lidar_composite_last_return_dsm", bounds)
    assert transform == other and ground.shape == surface.shape
    above = surface - ground
    for name, east, north, published, tolerance in CONTROL:
        window = (east - 14, north - 14, east + 14, north + 14)  # puede quedar fuera de la zona
        height = raster("lidar_composite_last_return_dsm", window)[0] - raster("lidar_composite_dtm", window)[0]
        measured = float(np.nanmax(height))
        print(f"control {name}: LiDAR {measured:.1f} m, publicado {published} m")
        assert abs(measured - published) <= tolerance, "el LiDAR no coincide con la altura publicada"
    to_bng = Transformer.from_crs(4326, 27700, always_xy=True)
    zone = shapely.box(*PILOT)
    rows = []
    for b in pq.read_table(RAW / "overture" / "buildings-pilot.parquet").to_pylist():
        shape = shapely.transform(shapely.from_wkb(b["geometry"]), lambda a: np.column_stack(to_bng.transform(a[:, 0], a[:, 1])))
        if not zone.contains(shape.centroid):
            continue
        inner = shape.buffer(-1)  # evita calle y vecinos en el borde
        cells = above[geometry_mask([inner if not inner.is_empty else shape], above.shape, transform, invert=True)]
        cells = cells[np.isfinite(cells)]
        ok = len(cells) >= MIN_CELLS and np.percentile(cells, 90) >= 2
        rows.append({
            "id": b["id"], "name": (b["names"] or {}).get("primary"), "area": round(shape.area, 1),
            "roof": round(float(np.percentile(cells, 90)), 1) if ok else None,
            "median": round(float(np.median(cells)), 1) if ok else None,
            "top": round(float(cells.max()), 1) if ok else None,
            "osm": b["height"], "floors": b["num_floors"], "source": "real" if ok else "estimado",
        })
    out = ROOT / "data" / "build" / "heights-pilot.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(rows, ensure_ascii=False, indent=1))

    big = [r for r in rows if r["area"] >= 30]
    good = [r for r in big if r["roof"]]
    print(f"terreno sin dato: {np.isnan(ground).mean():.2%}  superficie sin dato: {np.isnan(surface).mean():.2%}")
    print(f"edificios {len(rows)}, de 30 m² o más {len(big)}, con altura LiDAR {len(good)} ({len(good) / len(big):.1%}); "
          f"con altura o plantas en OSM {sum(bool(r['osm'] or r['floors']) for r in big)}")
    for key, reference in (("altura OSM", lambda r: r["osm"]), ("plantas OSM × 3,5 m", lambda r: r["floors"] and r["floors"] * 3.5)):
        diff = np.array([r["roof"] - reference(r) for r in good if reference(r)])
        if len(diff):
            print(f"frente a {key}: n={len(diff)} sesgo {np.median(diff):+.1f} m, mediana |dif| {np.median(abs(diff)):.1f} m, p90 {np.percentile(abs(diff), 90):.1f} m")
    for r in sorted((r for r in good if r["name"]), key=lambda r: -r["top"])[:14]:
        print(f"  {r['name'][:44]:44} tejado {r['roof']:5} máx. {r['top']:5} OSM {r['osm']}")
    for r in [r for r in big if not r["roof"]][:12]:
        print("  sin altura:", r["name"], r["area"], "m²")


if __name__ == "__main__":
    main()
