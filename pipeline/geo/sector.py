"""Genera el sector «parliament-street» a partir de Overture, LiDAR, alturas y ajustes revisables.

Uso: python sector.py. Necesita antes fetch_lidar.py, fetch_overture.py y building_heights.py.
Salida: assets-src/sectors/parliament-street.json, en coordenadas de escena (X este, Z sur, Y metros ODN).
"""
import json
import pathlib

import numpy as np
import pyarrow.parquet as pq
import shapely
from pyproj import Transformer

from building_heights import raster
from common import RAW, ROOT

HERE = pathlib.Path(__file__).resolve().parent
OUT = ROOT / "assets-src" / "sectors" / "parliament-street.json"
FORMAT, CELL = 1, 10
E0, N0, DN = 530_000, 180_000, 179_000
LANE = 3.1  # Whitehall se estrecha a 18,5 m al norte: seis carriles de 3,1 m


def scene(points):
    """De los ajustes (este-530000, norte-179000) a la escena."""
    return [[round(x, 2), round(N0 - DN - y, 2)] for x, y in points]


def layer(name, box):
    to_bng = Transformer.from_crs(4326, 27700, always_xy=True)
    for row in pq.read_table(RAW / "overture" / "piloto" / f"{name}.parquet").to_pylist():
        shape = shapely.transform(shapely.from_wkb(row["geometry"]), lambda a: np.column_stack(to_bng.transform(a[:, 0], a[:, 1])))
        shape = shapely.transform(shape, lambda a: a - (E0, DN))
        if shape.intersects(box):
            yield row, shape


def ground(box):
    """Terreno LiDAR suavizado (sigma 8 m) en malla de 10 m: rasante sin coches ni ruido."""
    x0, y0, x1, y1 = box
    pad = 40
    z, _ = raster("lidar_composite_dtm", (E0 + x0 - pad, DN + y0 - pad, E0 + x1 + pad, DN + y1 + pad))
    z = np.where(np.isfinite(z) & (z > -5), z, np.nan)
    valid = np.isfinite(z)
    kernel = np.exp(-0.5 * (np.arange(-24, 25) / 8) ** 2)

    def smooth(a):
        a = np.apply_along_axis(np.convolve, 0, a, kernel, "same")
        return np.apply_along_axis(np.convolve, 1, a, kernel, "same")
    z = smooth(np.where(valid, z, 0)) / np.maximum(smooth(valid.astype(float)), 1e-6)
    nx, ny = int((x1 - x0) // CELL) + 1, int((y1 - y0) // CELL) + 2
    rows = []
    for j in range(ny):  # de norte (Z menor) a sur
        row = int(round(pad + j * CELL))
        rows.append([round(float(z[min(row, z.shape[0] - 1), pad + i * CELL]), 3) for i in range(nx)])
    return {"x": x0, "z": N0 - DN - y1, "cell": CELL, "columns": nx, "rows": ny, "heights": [h for r in rows for h in r]}


def round_off(points):
    """Redondea quiebros (Chaikin, dos vueltas): un autobús no gira en un vértice."""
    for _ in range(2):
        new = [points[0]]
        for (ax, ay), (bx, by) in zip(points, points[1:]):
            new += [(ax * .75 + bx * .25, ay * .75 + by * .25), (ax * .25 + bx * .75, ay * .25 + by * .75)]
        points = new + [points[-1]]
    return points


def lanes(config):
    """Carriles por la izquierda: hacia el norte al oeste del eje, hacia el sur al este."""
    axis, out = shapely.LineString(config["eje"]), []
    n = config["carriles_por_sentido"]
    for name, side, reverse in (("N", 1, False), ("S", -1, True)):
        for i in range(n):  # 0 = junto al bordillo
            line = axis.offset_curve(side * LANE * (n - i - 0.5))
            points = list(line.coords)
            if (points[0][1] > points[-1][1]) != reverse:
                points = points[::-1]
            access = config["accesos"].get(f"{name}{i}", {})
            points = round_off(access.get("antes", []) + points + access.get("despues", []))
            out.append({"id": f"{name}{i}", "points": scene(points), "width": LANE, "speedLimit": 20 * 0.44704, "kind": "bus" if name == "N" and i == 0 else "general",
                        "left": f"{name}{i - 1}" if i else None, "right": f"{name}{i + 1}" if i < n - 1 else None, "next": [], "origin": "estimado"})
    return out


def signals(config, blocks):
    """Báculos junto al bordillo, a la izquierda de la línea de detención de cada sentido (posición estimada)."""
    kerbs = shapely.union_all([shapely.LineString(b["bordillo"]) for b in blocks] + [shapely.LinearRing(i["borde"]) for i in config["isletas"][:1]])
    out = []
    for n, c in enumerate(config["pasos"]):
        for name, back in (("N", -3.4), ("S", 3.4)):  # hacia el norte se frena al sur del paso
            y = c["y"] + back
            hits = shapely.LineString([(c["x"][0] - 4, y), (c["x"][1] + 4, y)]).intersection(kerbs)
            xs = sorted(g.x for g in getattr(hits, "geoms", [hits]) if g.geom_type == "Point")
            if n == 1 and name == "N" or n == 0 and name == "S" or not xs:
                continue  # a cada lado de la isleta solo circula un sentido
            west, east = xs[0] - .55, xs[-1] + .55
            for x in (west, east):
                near = (x == west) == (name == "N")
                out.append({"at": scene([(x, y if near else c["y"] - back * .55)])[0], "faces": "S" if name == "N" else "N", "crossing": n, "origin": "estimado"})
    return out


def main():
    config = json.loads((HERE / "parliament_street.json").read_text())
    box = shapely.box(*config["limites"])
    heights = {r["id"]: r for r in json.loads((ROOT / "data" / "build" / "heights-piloto.json").read_text())}
    wide = shapely.box(-150, 400, 390, 1300)
    buildings = []
    for row, shape in layer("building", wide):
        data = heights.get(row["id"], {})
        height, state = data.get("p50"), data.get("state")
        if height is None or state == "sin dato":
            height, origin = row.get("height"), "estimado"
        else:
            origin = "real" if state == "fiable" else "estimado"
        for part in getattr(shape, "geoms", [shape]):
            if height and part.area > 25:
                buildings.append({"id": row["id"], "outline": scene(part.exterior.simplify(0.15).coords[:-1]), "height": round(float(height), 1), "origin": origin})
    # resto del edificio cuya fachada ya es un activo: su planta menos la franja modelada (17 m)
    front = shapely.LineString([(132, 690.5), (138.5, 787.1)])
    whole = shapely.Polygon([(x, N0 - DN - z) for x, z in next(b for b in buildings if b["id"].startswith("43b76f03"))["outline"]])
    rest = whole.difference(front.buffer(17, cap_style="square"))
    rest = max(getattr(rest, "geoms", [rest]), key=lambda g: g.area)
    buildings = [b for b in buildings if not b["id"].startswith(("43b76f03", "e8b13135"))]
    buildings.append({"id": "goggs-resto", "outline": scene(rest.exterior.simplify(.15).coords[:-1]), "height": 22.4, "origin": "estimado"})
    props = []
    kinds = {"traffic_signals": "semaforo", "street_lamp": "farola", "bus_stop": "parada", "fire_hydrant": "hidrante"}
    for row, shape in layer("infrastructure", box):
        if row["class"] in kinds and shape.geom_type == "Point":
            props.append({"kind": kinds[row["class"]], "at": scene(shape.coords)[0], "origin": "real"})
    for row, shape in layer("land", box):
        if row["class"] == "tree":
            props.append({"kind": "arbol", "at": scene(shape.coords)[0], "origin": "real"})
    blocks = [{"id": b["id"], "kerb": scene(b["bordillo"]), "outline": scene(b["bordillo"] + config["cierre"][b["id"]]), "origin": b["origen"]} for b in config["manzanas"]]
    x0, y0, x1, y1 = config["limites"]
    data = {
        "format": FORMAT, "id": "parliament-street", "crs": "EPSG:27700", "originEasting": E0, "originNorthing": N0,
        "bounds": [x0, N0 - DN - y1, x1, N0 - DN - y0],
        "ground": ground(config["limites"]),
        "blocks": blocks,
        "islands": [{"outline": scene(i["borde"]), "fence": i.get("valla", False), "origin": i["origen"]} for i in config["isletas"]],
        "axis": scene(config["eje"]),
        "lanes": lanes(config),
        "crossings": [{"z": round(N0 - DN - c["y"], 2), "x": c["x"], "signals": c["semaforo"], "origin": "real"} for c in config["pasos"]],
        "signals": signals(config, config["manzanas"]),
        "barriers": [{"kind": m["tipo"], "line": scene(m["linea"]), "origin": "real"} for m in config["muros"]],
        "props": props,
        "buildings": buildings,
        "landmarks": [{"id": "goggs", "asset": "buildings/treasury", "at": scene([[132, 690.5]])[0], "toward": scene([[138.5, 787.1]])[0], "base": 5.05, "origin": "real+estimado"},
                      {"id": "elizabeth-tower", "asset": "landmarks/elizabeth_tower", "at": scene([[271.7, 640.8]])[0], "toward": scene([[281.7, 639.9]])[0], "base": 4.4, "origin": "real+estimado"}],
        "sources": [
            {"name": "Overture Maps", "license": "ODbL-1.0", "use": "plantas, bordillos, mobiliario, ejes"},
            {"name": "Environment Agency LiDAR", "license": "OGL-UK-3.0", "use": "terreno y alturas"},
        ],
    }
    counts = {}
    for group in ("blocks", "islands", "lanes", "crossings", "signals", "barriers", "props", "buildings"):
        for item in data[group]:
            counts.setdefault(group, {}).setdefault(item["origin"], 0)
            counts[group][item["origin"]] += 1
    data["provenance"] = counts
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")))
    print(json.dumps(counts, ensure_ascii=False), OUT.stat().st_size)


if __name__ == "__main__":
    main()
