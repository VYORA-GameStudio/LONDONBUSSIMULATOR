"""Suelo de la zona ampliada: calzadas, manzanas, césped, agua, puente, verjas, farolas y árboles, a partir de Overture.

La calle ajustada a mano (Whitehall, Parliament Street y sus bocacalles) se conserva tal cual dentro de KEEP; lo demás
sale de los ejes de calle, con la anchura medida hasta el bordillo más cercano cuando existe y estimada cuando no.
Coordenadas: (este-530000, norte-179000), como en los ajustes.
"""
import numpy as np
import shapely
from shapely import LineString, Polygon, box

KEEP = shapely.union_all([box(60, 670, 300, 1151), box(149, 560, 180, 672)])
WIDTH = {"primary": 5.6, "secondary": 5.2, "tertiary": 4.6, "residential": 3.6, "unclassified": 3.6, "service": 2.4}  # semianchos estimados
BRIDGE = [(333, 664.8), (341, 664.5), (590, 659.5), (600, 659.3)]  # eje del tablero de Westminster Bridge
BRIDGE_HALF, ROAD_HALF = 13.0, 8.4  # 26 m de ancho total y calzada entre aceras
PARADE = [(-52, 1151), (-56, 1132), (-44, 1010), (-40, 992), (62, 1004), (66, 1040), (62, 1090), (58, 1151)]  # explanada de Horse Guards Parade, según LiDAR


def polygons(shape, area=0.0):
    return [g for g in getattr(shape, "geoms", [shape]) if g.geom_type == "Polygon" and g.area > area]


def lines(shape, length=0.0):
    return [g for g in getattr(shape, "geoms", [shape]) if g.geom_type == "LineString" and g.length > length]


def smooth(points, rounds=2):
    """Redondeo de los bordillos ajustados a mano (Chaikin 1:4)."""
    for _ in range(rounds):
        out = [points[0]]
        for (ax, ay), (bx, by) in zip(points, points[1:]):
            out += [(ax * .8 + bx * .2, ay * .8 + by * .2), (ax * .2 + bx * .8, ay * .2 + by * .8)]
        points = out + [points[-1]]
    return points


def bridge_deck(half=BRIDGE_HALF):
    return LineString(BRIDGE[1:3]).buffer(half, cap_style="flat")


def water(layer, area):
    """Támesis y lago de St James's Park; el tablero del puente no se descuenta."""
    out = []
    for row, shape in layer("water", area):
        if row["class"] in ("river", "lake") and shape.geom_type == "Polygon":
            smooth_bank = shape.buffer(8, join_style="mitre").buffer(-8, join_style="mitre") if row["class"] == "river" else shape  # sin pilas ni pontones
            for g in polygons(smooth_bank.intersection(area), 200):
                out.append((row["class"], Polygon(g.exterior, [h for h in g.interiors if Polygon(h).area > 400]).simplify(.15)))
    return out


def carriageway(config, layer, area, solid, wet):
    """Superficie de calzada y líneas de eje de las calles nuevas."""
    hand = box(*config["limites"]).difference(shapely.union_all(
        [Polygon(smooth(b["bordillo"]) + config["cierre"][b["id"]]).buffer(0) for b in config["manzanas"]]))
    kerbs = [s for r, s in layer("infrastructure", area) if r["class"] == "kerb" and s.geom_type == "LineString"]
    kerbs = shapely.union_all(kerbs)
    palace = box(176, 340, 345, 668)
    strips, marks, ends = [], [], {}
    for row, shape in layer("segment", area):
        kind = row["class"]
        if row["subtype"] != "road" or kind not in WIDTH or shape.geom_type != "LineString":
            continue
        flags = {v for f in row.get("road_flags") or [] for v in f["values"]}
        if "is_tunnel" in flags or shape.intersection(solid).length > .25 * shape.length or kind == "service" and shape.intersects(palace):
            continue
        for part in lines(shape.intersection(area)):
            half = WIDTH[kind]
            probes = [part.interpolate(t, normalized=True) for t in np.linspace(.1, .9, 7)]
            near = np.array([kerbs.distance(p) for p in probes])
            if kind != "service" and (near < 9).sum() >= 4:
                half = float(np.clip(np.median(near[near < 9]), 3, 8.5))
            strips.append(part.buffer(half + .2, cap_style="round" if kind != "service" else "flat"))
            for p in (part.coords[0], part.coords[-1]):
                ends[tuple(np.round(p, 1))] = ends.get(tuple(np.round(p, 1)), 0) + 1
            rules = row.get("access_restrictions") or []
            oneway = any(r.get("access_type") == "denied" and (r.get("when") or {}).get("heading") == "backward" for r in rules)
            if kind in ("primary", "secondary", "tertiary", "residential", "unclassified") and not oneway:
                marks.append(part)
    paved = shapely.union_all([s for r, s in layer("land_use", area) if r["class"] in ("pedestrian", "plaza") and s.geom_type.endswith("Polygon") and not s.intersects(LineString(BRIDGE))])
    new = shapely.union_all(strips).difference(shapely.union_all([solid.buffer(1.8), paved, wet]))
    new = new.buffer(-1.2).buffer(3.7).buffer(-2.5).difference(shapely.union_all([solid.buffer(.8), paved]))
    deck = LineString(BRIDGE).buffer(ROAD_HALF, cap_style="flat")
    new = shapely.union_all([new.difference(bridge_deck(30)), deck, box(300, 650, 336, 676).intersection(new)])
    inner = KEEP.buffer(-3).union(box(152, 655, 177, 680))
    joined = shapely.union_all([new.difference(KEEP), hand.intersection(KEEP)]).buffer(2.5).buffer(-2.5)
    road = shapely.union_all([joined.difference(inner), hand.intersection(inner)]).buffer(.02).buffer(-.02).intersection(area)
    road = shapely.union_all(polygons(road, 30))
    busy = shapely.union_all([shapely.Point(p).buffer(13) for p, n in ends.items() if n > 2])
    axes = shapely.union_all(marks + [LineString(BRIDGE)]).intersection(road.buffer(-2.2)).difference(shapely.union_all([busy, box(118, 560, 186, 1151)]))
    return road, [g for g in lines(shapely.line_merge(axes) if axes.geom_type != "LineString" else axes, 9)], strips


def blocks(road, land):
    """Manzanas e isletas: lo que no es calzada ni agua, con sus patios como huecos."""
    out = []
    for g in polygons(land.difference(road), 6):
        g = g.simplify(.06)
        out.append(Polygon(g.exterior, [h for h in g.interiors if Polygon(h).area > 25]))
    return sorted(out, key=lambda g: -g.area)


def greens(layer, area, road, solid, wet, old):
    """Césped, jardines y parques, sin caminos ni edificios. `old` es el césped ya presente en la calle ajustada."""
    grass, park, paths = [], [], []
    for row, shape in layer("land_use", area):
        if shape.geom_type.endswith("Polygon"):
            if row["class"] in ("grass", "garden", "flowerbed"):
                grass.append(shape)
            elif row["class"] == "park":
                park.append(shape)
            elif row["class"] in ("pedestrian", "plaza"):
                paths.append(shape)
    foot = [s.buffer(1.5) for r, s in layer("segment", area) if r["subtype"] == "road" and r["class"] in ("footway", "path", "steps", "pedestrian", "cycleway") and s.geom_type == "LineString"]
    walks = shapely.union_all(foot)
    lawn = shapely.union_all([*grass, shapely.union_all(park).difference(shapely.union_all(paths))])
    lawn = lawn.difference(shapely.union_all([walks, road.buffer(.5), solid.buffer(.6), wet.buffer(1.2), Polygon(PARADE)])).intersection(area)
    lawn = lawn.buffer(-.7).buffer(.7)  # quita lengüetas
    return [g.simplify(.08) for g in polygons(shapely.union_all([lawn.difference(old), *[]]), 14)]


def fences(layer, area, road, solid, wet):
    """Verjas y muros bajos reales fuera de la calle ajustada."""
    out = []
    for row, shape in layer("infrastructure", area):
        if row["class"] in ("fence", "wall") and shape.geom_type == "LineString":
            clean = shape.difference(shapely.union_all([KEEP, road.buffer(.3), solid.buffer(.4), wet.buffer(2)])).intersection(area)
            out += [("verja" if row["class"] == "fence" else "murete", g.simplify(.1)) for g in lines(clean, 2.5)]
    return out


def dolphins(pools, solid):
    """Farolas de delfines sobre el pretil del Támesis, cada 20 m (ritmo estimado)."""
    out = []
    keep = solid.buffer(4).union(bridge_deck(17))
    for kind, g in pools:
        if kind == "river":
            for d in np.arange(0, g.exterior.length, 20):
                p = g.exterior.interpolate(d)
                if not keep.contains(p):
                    out.append((p.x, p.y))
    return out


def lamps(road, land, solid, real):
    """Farolas estimadas cada 32 m junto a los bordillos sin farolas en los datos."""
    out, taken = [], list(real)
    free = land.difference(shapely.union_all([road.buffer(.5), solid.buffer(1.2), bridge_deck(14)]))
    for ring in [r for g in polygons(road) for r in (g.exterior, *g.interiors)]:
        for d in np.arange(6, ring.length, 8):
            p, q = ring.interpolate(d), ring.interpolate(d + .5)
            dx, dy = (q.x - p.x) * 2, (q.y - p.y) * 2
            at = shapely.Point(p.x + dy * .75, p.y - dx * .75)  # el exterior va en sentido antihorario: la acera queda a la derecha
            if not free.contains(at):
                at = shapely.Point(p.x - dy * .75, p.y + dx * .75)
            if free.contains(at) and all((at.x - x) ** 2 + (at.y - y) ** 2 > 32 ** 2 for x, y in taken):
                taken.append((at.x, at.y))
                out.append((at.x, at.y))
    return out
