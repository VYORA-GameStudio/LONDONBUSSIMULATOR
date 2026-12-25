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
            pieces = [points]
            if i == n - 1:  # el carril interior se interrumpe ante las isletas de los monumentos
                cut = shapely.LineString(points).difference(shapely.union_all([shapely.box(0, a, 400, b) for a, b in config["carriles_cortados"]]))
                pieces = [list(g.coords) for g in getattr(cut, "geoms", [cut]) if g.length > 15]
            for k, points in enumerate(pieces):
                out.append({"id": f"{name}{i}" + (f".{k}" if k else ""), "points": scene(points), "width": LANE, "speedLimit": 20 * 0.44704, "kind": "bus" if name == "N" and i == 0 else "general",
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


# frente modelado: origen y final de la fachada, fondo que ocupa el activo, altura del resto
FRONTS = {
    "goggs": ("43b76f03", (132, 309.5), (138.5, 212.9), 17, 22.4),
    "foreign-office": ("48128811", (143.55, 192.5), (138.55, 94), 17, 24.2),
    "cabinet-office": ("4ba48ae7", (131.9, 78.7), (127.5, -11), 17, 20.4),
}
LINK = "228aa57f"  # arco de King Charles Street, dentro del activo foreign-office
# Ministerio de Defensa, Banqueting House, Horse Guards, el Palacio de Westminster con Westminster Hall, la Abadía con su sala capitular y la Weston Tower, y St Margaret's, enteros
WHOLE = ("d95f1a7c", "2d22e8da", "1efcdd91", "4c97bee5", "358eb2c0", "5ee0a505", "b0aa5388", "c8f9e960", "ec5956c2", "4e1fe087", "10ae7fe0",
         "cd5df908", "a90765bf", "97d5c937", "408f5d8f")
# monumentos que tendrán modelo propio: hasta entonces, volumen liso y no la fachada corriente
PENDING = {"24a8d48c": "10 Downing Street", "adbe5ea0": "Old War Office"}
EAST = ("0633de32", "dccaee7a", "cd6ee9df", "7a00d152", "c0fe1c26", "2f8b9151")
# cuerpos lisos tras las fachadas de la acera este: norte, sur, oeste, este y altura (bajo el antepecho)
BODIES = [(116.2, 134.7, 188, 198, 13.6), (131.6, 152, 203.9, 222, 17.6), (159.2, 166.1, 183.6, 196, 12), (166.3, 180.7, 183.4, 197, 16.4), (184.1, 195.9, 183.2, 194.5, 16), (196.1, 206.8, 183, 194.2, 17.3),
          (207, 211.2, 182.7, 200, 16), (224.8, 236.3, 181.8, 203.5, 16.9), (236.5, 251.5, 181.2, 203.5, 17.2), (251.7, 259.4, 180.7, 203.5, 12.3), (259.6, 267.1, 180.4, 203.5, 10.6),
          (267.4, 280.7, 180.1, 203, 16.8), (280.9, 298.1, 179.6, 203, 18), (298.3, 302.4, 179.3, 203, 22.8), (302.6, 314.5, 181, 190.9, 23), (302.6, 314.5, 191, 201.8, 18.6)]


def without_modelled(buildings):
    """Quita los edificios que ya son activos y deja su parte trasera como volumen. Devuelve también sus plantas."""
    plan = {b["id"][:8]: shapely.Polygon(b["outline"]) for b in buildings}
    done = {code for code, *_ in FRONTS.values()} | {LINK, "e8b13135", *WHOLE, *EAST}
    solids = []

    def add(name, shape, height):
        shape = max(getattr(shape, "geoms", [shape]), key=lambda g: g.area)
        keep.append({"id": name, "outline": [[round(x, 2), round(z, 2)] for x, z in shape.exterior.simplify(.15).coords[:-1]], "height": height, "origin": "estimado"})
    # por debajo de 1,5 m no hay edificio: son obras o cubiertas a ras de suelo
    keep = [b for b in buildings if b["id"][:8] not in done and b["height"] >= 1.5]
    for name, (code, a, b, depth, height) in FRONTS.items():
        strip = shapely.LineString([a, b]).buffer(depth, cap_style="square")
        add(f"{name}-resto", plan[code].difference(strip), height)
        solids.append(plan[code].intersection(strip))
    for i, (z0, z1, x0, x1, height) in enumerate(BODIES):
        add(f"este-cuerpo-{i}", shapely.box(x0, z0, x1, z1), height)
    add("richmond-resto", plan[EAST[0]].difference(shapely.box(178, 100, 222, 153)).difference(shapely.box(178, 153, 197.5, 183)), 18.5)
    solids += [plan[c] for c in (*EAST, *WHOLE)]
    out = [[[round(x, 2), round(z, 2)] for x, z in g.exterior.simplify(.1).coords[:-1]] for s in solids for g in getattr(s, "geoms", [s]) if g.area > 5]
    return keep, out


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
    buildings, solids = without_modelled(buildings)
    for b in buildings:
        if b["id"][:8] in PENDING:
            b["pending"] = PENDING[b["id"][:8]]
    props = []
    kinds = {"traffic_signals": "semaforo", "street_lamp": "farola", "bus_stop": "parada", "fire_hydrant": "hidrante"}
    for row, shape in layer("infrastructure", box):
        if row["class"] in kinds and shape.geom_type == "Point":
            props.append({"kind": kinds[row["class"]], "at": scene(shape.coords)[0], "origin": "real"})
    for row, shape in layer("land", box):
        if row["class"] == "tree":
            props.append({"kind": "arbol", "at": scene(shape.coords)[0], "origin": "real"})
    walls = shapely.union_all([shapely.Polygon(s) for s in solids]).buffer(3.4, join_style="mitre")
    greens = []
    for row, shape in layer("land_use", box):
        if row["class"] == "grass" and shape.geom_type == "Polygon":
            flat = shapely.Polygon(scene(shape.exterior.coords)).difference(walls).intersection(shapely.box(config["limites"][0], N0 - DN - config["limites"][3], config["limites"][2], N0 - DN - config["limites"][1]))
            greens += [{"outline": [[round(x, 2), round(z, 2)] for x, z in g.exterior.coords[:-1]], "origin": "real"} for g in getattr(flat, "geoms", [flat]) if g.area > 20]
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
        "barriers": [{"kind": m["tipo"], "line": scene(m["linea"]), "origin": m.get("origen", "real")} for m in config["muros"]],
        "props": props,
        "greens": greens,
        "monuments": [{"id": q["id"], "at": scene([q["en"]])[0], "turn": q["giro"], "origin": q["origen"]} for q in config["monumentos"]],
        "buildings": buildings,
        "solids": solids,
        "landmarks": [{"id": "goggs", "asset": "buildings/treasury", "at": scene([[132, 690.5]])[0], "toward": scene([[138.5, 787.1]])[0], "base": 5.05, "origin": "real+estimado"},
                      {"id": "east", "asset": "buildings/east", "at": [182, 159], "toward": [182, 260], "base": 4.4, "origin": "real+estimado"},
                      {"id": "foreign-office", "asset": "buildings/foreign_office", "at": FRONTS["foreign-office"][1], "toward": FRONTS["foreign-office"][2], "base": 4.42, "origin": "real+estimado"},
                      {"id": "cabinet-office", "asset": "buildings/cabinet_office", "at": FRONTS["cabinet-office"][1], "toward": FRONTS["cabinet-office"][2], "base": 3.95, "origin": "real+estimado"},
                      {"id": "defence", "asset": "buildings/defence", "at": [200.5, -88.3], "toward": [208.4, 72.6], "base": 4.2, "origin": "real+estimado"},
                      {"id": "banqueting-house", "asset": "buildings/banqueting_house", "at": [153.77, -83.5], "toward": [161, -47], "base": 4.35, "origin": "real+estimado"},
                      {"id": "horse-guards", "asset": "buildings/horse_guards", "at": [121.9, -55.1], "toward": [102.5, -138.3], "base": 4.28, "origin": "real+estimado"},
                      {"id": "abbey", "asset": "buildings/abbey", "at": [1.5, 503.7], "toward": [160, 513], "base": 4.6, "origin": "real+estimado"},
                      {"id": "st-margarets", "asset": "buildings/st_margarets", "at": [100.9, 454.8], "toward": [149, 452.8], "base": 4.9, "origin": "real+estimado"},
                      *({"id": name.replace("_", "-"), "asset": f"buildings/{name}", "at": [200, 400], "toward": [300, 400], "base": 4.5, "origin": "real+estimado"} for name in ("westminster_hall", "parliament", "parliament_towers")),
                      {"id": "elizabeth-tower", "asset": "landmarks/elizabeth_tower", "at": scene([[271.7, 640.8]])[0], "toward": scene([[281.7, 639.9]])[0], "base": 4.4, "origin": "real+estimado"}],
        "sources": [
            {"name": "Overture Maps", "license": "ODbL-1.0", "use": "plantas, bordillos, mobiliario, ejes"},
            {"name": "Environment Agency LiDAR", "license": "OGL-UK-3.0", "use": "terreno y alturas"},
        ],
    }
    counts = {}
    for group in ("blocks", "islands", "lanes", "crossings", "signals", "barriers", "props", "greens", "monuments", "buildings"):
        for item in data[group]:
            counts.setdefault(group, {}).setdefault(item["origin"], 0)
            counts[group][item["origin"]] += 1
    data["provenance"] = counts
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")))
    print(json.dumps(counts, ensure_ascii=False), OUT.stat().st_size)


if __name__ == "__main__":
    main()
