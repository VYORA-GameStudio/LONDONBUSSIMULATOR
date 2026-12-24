"""Descarga edificios de Overture Maps (base OpenStreetMap, ODbL) para una zona.

Uso: python fetch_buildings.py [oeste sur este norte]   (EPSG:27700; por defecto, la zona piloto)
"""
import os
import sys

import pyarrow.compute as pc
import pyarrow.dataset as ds
import pyarrow.fs as fs
import pyarrow.parquet as pq
from pyproj import Transformer

from common import PILOT, RAW, record

RELEASE = "2026-12-16.0"
COLUMNS = ["id", "geometry", "bbox", "height", "num_floors", "has_parts", "facade_material", "roof_shape", "names", "class", "sources"]


def main():
    w, s, e, n = map(float, sys.argv[1:5]) if len(sys.argv) > 4 else PILOT
    to_wgs = Transformer.from_crs(27700, 4326, always_xy=True)
    corners = [to_wgs.transform(x, y) for x in (w, e) for y in (s, n)]
    x0, x1 = min(c[0] for c in corners), max(c[0] for c in corners)
    y0, y1 = min(c[1] for c in corners), max(c[1] for c in corners)
    options = {"anonymous": True, "region": "us-west-2"}
    if proxy := os.environ.get("HTTPS_PROXY"):
        options["proxy_options"] = proxy
    if ca := os.environ.get("SSL_CERT_FILE"):
        options["tls_ca_file_path"] = ca
    path = f"overturemaps-us-west-2/release/{RELEASE}/theme=buildings/type=building/"
    box = lambda key: pc.field("bbox", key)  # noqa: E731
    where = (box("xmin") < x1) & (box("xmax") > x0) & (box("ymin") < y1) & (box("ymax") > y0)
    table = ds.dataset(path, filesystem=fs.S3FileSystem(**options)).to_table(filter=where, columns=COLUMNS)
    if not table.num_rows:
        sys.exit("Sin edificios en esa zona")
    out = RAW / "overture" / "buildings-pilot.parquet"
    out.parent.mkdir(parents=True, exist_ok=True)
    pq.write_table(table, out)
    record(out, release=RELEASE, license="ODbL-1.0", attribution="© OpenStreetMap contributors, Overture Maps Foundation")
    print(out.name, table.num_rows, "edificios")


if __name__ == "__main__":
    main()
