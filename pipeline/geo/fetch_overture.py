"""Descarga de Overture Maps (base OpenStreetMap, ODbL) lo necesario para una zona e informa de qué hay.

Uso: python fetch_overture.py [--zona piloto]
"""
import collections
import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import pyarrow.compute as pc
import pyarrow.dataset as ds
import pyarrow.fs as fs
import pyarrow.parquet as pq
import shapely
from pyproj import Transformer

from common import RAW, record, zone

RELEASE = "2026-12-16.0"
LAYERS = {"building": "buildings", "building_part": "buildings", "segment": "transportation", "connector": "transportation",
          "infrastructure": "base", "land": "base", "land_use": "base", "water": "base"}


def main():
    name, bounds = zone(sys.argv)
    w, s, e, n = bounds
    to_wgs = Transformer.from_crs(27700, 4326, always_xy=True)
    corners = [to_wgs.transform(x, y) for x in (w, e) for y in (s, n)]
    x0, x1 = min(c[0] for c in corners), max(c[0] for c in corners)
    y0, y1 = min(c[1] for c in corners), max(c[1] for c in corners)
    options = {"anonymous": True, "region": "us-west-2"}
    if proxy := os.environ.get("HTTPS_PROXY"):
        options["proxy_options"] = proxy
    if ca := os.environ.get("SSL_CERT_FILE"):
        options["tls_ca_file_path"] = ca
    box = lambda key: pc.field("bbox", key)  # noqa: E731
    where = (box("xmin") < x1) & (box("xmax") > x0) & (box("ymin") < y1) & (box("ymax") > y0)

    def layer(kind):
        path = f"overturemaps-us-west-2/release/{RELEASE}/theme={LAYERS[kind]}/type={kind}/"
        return ds.dataset(path, filesystem=fs.S3FileSystem(**options)).to_table(filter=where)

    with ThreadPoolExecutor(4) as pool:
        tables = dict(zip(LAYERS, pool.map(layer, LAYERS)))
    if empty := [k for k, t in tables.items() if not t.num_rows]:
        sys.exit(f"Capas vacías: {empty}")
    out = RAW / "overture" / name
    out.mkdir(parents=True, exist_ok=True)
    for kind, table in tables.items():
        pq.write_table(table, out / f"{kind}.parquet")
    record(out / "overture", release=RELEASE, license="ODbL-1.0", attribution="© OpenStreetMap contributors, Overture Maps Foundation")
    inventory(tables, shapely.box(*bounds))


def inventory(tables, area):
    """Lo que toca la zona, no el rectángulo geográfico que se descarga."""
    to_bng = Transformer.from_crs(4326, 27700, always_xy=True)

    def rows(kind):
        for r in tables[kind].to_pylist():
            r["shape"] = shapely.transform(shapely.from_wkb(r["geometry"]), lambda a: np.column_stack(to_bng.transform(a[:, 0], a[:, 1])))
            if r["shape"].intersects(area):
                yield r

    infra = list(rows("infrastructure"))
    count = collections.Counter(r["class"] for r in infra)
    kerbs = sum(r["shape"].intersection(area).length for r in infra if r["class"] == "kerb")
    parts = list(rows("building_part"))
    drivable = {"primary", "secondary", "tertiary", "residential", "unclassified"}
    roads = [r for r in rows("segment") if r["subtype"] == "road" and r["class"] in drivable]
    report = {
        "edificios": sum(1 for _ in rows("building")), "partes": len(parts), "partes con altura": sum(r["height"] is not None for r in parts),
        "calzada km": round(sum(r["shape"].intersection(area).length for r in roads) / 1000, 1), "tramos": len(roads),
        "tramos con anchura": sum(bool(r["width_rules"]) for r in roads), "bordillo m": round(kerbs),
        **{k: count[k] for k in ("traffic_signals", "crossing", "bus_stop", "street_lamp", "bollard", "post_box")},
        "árboles": sum(r["subtype"] == "tree" for r in rows("land")),
    }
    print(json.dumps(report, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
