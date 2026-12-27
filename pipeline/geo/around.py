"""Suelo de la zona ampliada: calzadas, manzanas, césped, agua, puente, verjas, farolas y árboles, a partir de Overture.

La calle ajustada a mano (Whitehall, Parliament Street y sus bocacalles) se conserva tal cual dentro de KEEP; lo demás
sale de los ejes de calle, con la anchura medida hasta el bordillo más cercano cuando existe y estimada cuando no.
Coordenadas: (este-530000, norte-179000), como en los ajustes.
"""
import numpy as np
import shapely
import shapely.ops
from shapely import LineString, Polygon, box

KEEP = shapely.union_all([box(60, 670, 300, 1151), box(149, 560, 180, 672)])
WIDTH = {"primary": 5.6, "secondary": 5.2, "tertiary": 4.6, "residential": 3.6, "unclassified": 3.6, "service": 2.4}  # semianchos estimados
REDS = ("The Mall", "Constitution Hill", "Spur Road", "Queens Gardens")  # asfalto rojo
EXPANSE = shapely.Point(-868, 700)  # calzada abierta entre la verja del palacio y el Victoria Memorial: Overture la da como zona peatonal
BRIDGE = [(333, 664.8), (341, 664.5), (590, 659.5), (600, 659.3)]  # eje del tablero de Westminster Bridge
BRIDGE_HALF, ROAD_HALF = 13.0, 8.4  # 26 m de ancho total y calzada entre aceras
# Bridge Street, su cruce con Victoria Embankment y la salida del puente en Lambeth, con los bordillos reales de Overture; donde
# faltan, el borde lo pone el carril bici. Se suman a la calzada calculada.
CORRIDOR = [
    [(183, 656.3), (186.5, 657.4), (190, 658.6), (203, 659.1), (229, 659.1), (245, 660.3), (252, 661), (267, 661.1), (275, 660.9), (285, 660.1), (297, 659), (309, 657.9), (318, 657.1), (331, 656.35), (345, 656.05),
     (345, 672.85), (340.5, 673.2), (334.8, 673.5), (328.1, 673.8), (325.8, 674), (320.2, 675.1), (317.6, 676.1), (316.9, 677.3), (316.8, 678.9), (317.2, 683.8), (317.5, 688.9), (319.4, 709.3), (320, 723.8), (311, 742),
     (300, 755), (299.2, 730.2), (295.9, 727), (294.2, 701.6), (297.3, 698.2), (295.3, 690.4), (293.8, 685.3), (291.4, 681.6), (288.5, 679.4), (286.3, 678.1), (283.8, 677.4), (280.7, 677.2), (265.4, 677.8), (210.9, 678.8), (183, 678.8)],
    [(585, 668), (600, 669.3), (611, 671.3), (640, 672.3), (660, 671.5), (676, 670.2), (690, 652.4), (672, 649.2), (655, 648.6), (620, 649.4), (600, 650.4), (585, 651.2)],
]
REFUGE = [(299.2, 679.5), (299.2, 676.8), (300.6, 674.9), (303.2, 674.3), (305.4, 675.1), (306.7, 676.3), (307.6, 684), (307.7, 689.4), (307.6, 695.4), (305.3, 726), (303.6, 726), (301.9, 704.4), (300.2, 689.8), (299.6, 684.7)]
SPINE = [(191, 671), (232, 671), (264, 670.9), (283, 670.2), (295, 669.2), (311, 667.9), (331, 665.6), *BRIDGE[1:3], (600, 659.4), (643, 661)]  # eje de Bridge Street y del puente
CYCLE_HALF, SPLIT = 1.85, .24  # media anchura del carril bici de doble sentido y medio separador
TRACK = 1.8  # carriles bici del puente, según TfL
CUTS = [box(130, 655, 183, 690), box(271, 655, 280, 670), box(300, 650, 322, 690), box(311, 690, 330, 697)]  # donde el separador se interrumpe
WALKS = [((182.3, 658.3), (182.3, 678.8)), ((331.7, 656.4), (331.7, 673.7)), ((293.7, 684.9), (299.6, 684.7)), ((307.6, 684.4), (317.2, 684))]  # pasos reales fuera de la avenida
STOPS = [((189.4, 663.8), (189.4, 670.8)), ((284.2, 670.4), (284.2, 676.9)), ((336.6, 658.3), (336.6, 664.4)), ((295.9, 691.6), (300.1, 691.6))]  # líneas de detención
# báculos: posición estimada junto a semáforos reales; sentido al que miran y fase
SIGNALS = [((190.6, 662.9), "E", 1), ((190.2, 679.7), "E", 1), ((283.4, 678.4), "W", 2), ((300.4, 676.4), "W", 2), ((337.6, 655.2), "E", 2), ((337.6, 674.4), "E", 2), ((294.6, 692.4), "N", 4), ((301.4, 691.4), "N", 4)]
PARADE = [(-52, 1151), (-56, 1132), (-44, 1010), (-40, 992), (62, 1004), (66, 1040), (62, 1090), (58, 1151)]  # explanada de Horse Guards Parade, según LiDAR


# terraplén de 1857 a Duck Island: Overture lo da como puente, pero el LiDAR lo muestra macizo y T. Knox (1995) lo documenta
CAUSEWAY = LineString([(-94, 899.6), (-101.5, 902.7), (-106.5, 904.3), (-112.9, 905.4), (-117.7, 905.7), (-121, 905.5), (-129, 903.5)]).buffer(2.3)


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


def landing(half=17):
    """El tablero con sus arranques: aquí no hay pretil de ribera ni farolas de delfines."""
    return LineString([(332, 664.7), (599, 659.3)]).buffer(half, cap_style="flat")


def water(layer, area):
    """Támesis y lago de St James's Park; el tablero del puente no se descuenta."""
    out = []
    for row, shape in layer("water", area):
        if row["class"] in ("river", "lake", "basin") and shape.geom_type == "Polygon":
            smooth_bank = shape.buffer(8, join_style="mitre").buffer(-8, join_style="mitre") if row["class"] == "river" else shape.difference(CAUSEWAY)  # sin pilas ni pontones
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
        named = (row["names"] or {}).get("primary") in ("Bridge Street", "Westminster Bridge", "Downing Street", "King Charles Street", *REDS)  # su eje sale de SPINE, están cerradas al tráfico o no se conocen sus marcas
        if row["subtype"] != "road" or kind not in WIDTH or shape.geom_type != "LineString":
            continue
        flags = {v for f in row.get("road_flags") or [] for v in f["values"]}
        if "is_tunnel" in flags and (row["names"] or {}).get("primary") not in REDS or shape.intersection(solid).length > .25 * shape.length or kind == "service" and shape.intersects(palace):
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
            if kind in ("primary", "secondary", "tertiary", "residential", "unclassified") and not oneway and not named:
                marks.append(part)
    strips += [s for r, s in layer("land_use", EXPANSE) if r["class"] == "pedestrian"]
    paved = shapely.union_all([s for r, s in layer("land_use", area) if r["class"] in ("pedestrian", "plaza") and not s.contains(EXPANSE) and s.geom_type.endswith("Polygon") and not s.intersects(LineString(BRIDGE))])
    new = shapely.union_all(strips).difference(shapely.union_all([solid.buffer(1.8), paved, wet]))
    new = new.buffer(-1.2).buffer(3.7).buffer(-2.5).difference(shapely.union_all([solid.buffer(.8), paved]))
    deck = LineString(BRIDGE).buffer(ROAD_HALF, cap_style="flat")
    new = shapely.union_all([new.difference(bridge_deck(30)), deck, box(300, 650, 336, 676).intersection(new)])
    inner = KEEP.buffer(-3).union(box(152, 655, 177, 680))
    joined = shapely.union_all([new.difference(KEEP), hand.intersection(KEEP)]).buffer(2.5).buffer(-2.5)
    road = shapely.union_all([joined.difference(inner), hand.intersection(inner)]).buffer(.02).buffer(-.02).intersection(area)
    road = shapely.union_all(polygons(road, 30))
    busy = shapely.union_all([shapely.Point(p).buffer(13) for p, n in ends.items() if n > 2])
    axes = shapely.union_all(marks).intersection(road.buffer(-2.2)).difference(shapely.union_all([busy, box(118, 560, 186, 1151), LineString(SPINE).buffer(5)]))
    return road, [g for g in lines(shapely.line_merge(axes) if axes.geom_type != "LineString" else axes, 9)], strips


def cycleways(layer, area):
    """Eje del carril bici de doble sentido de Bridge Street y Victoria Embankment."""
    names = ("Bridge Street", "Victoria Embankment")
    return [g for row, shape in layer("segment", area) if row["class"] == "cycleway" and (row["names"] or {}).get("primary") in names for g in lines(shape.intersection(area), 5)]


def rework(road, tracks, solid):
    """Suma a la calzada el recorrido al puente con sus carriles bici y le resta isletas y separadores, que pasan a ser bordillo."""
    paved = shapely.union_all([road, *(Polygon(q) for q in CORRIDOR), *(t.buffer(CYCLE_HALF, cap_style="flat") for t in tracks)])
    near = shapely.union_all([*(Polygon(q) for q in CORRIDOR), *tracks]).buffer(6)
    paved = shapely.union_all([paved, paved.buffer(3).buffer(-3).intersection(near)]).difference(shapely.union_all([solid.buffer(.8), Polygon(REFUGE)]))
    middle, splits = LineString(SPINE), []
    for t in tracks:
        sides = [t.offset_curve(q * (CYCLE_HALF + SPLIT)) for q in (-1, 1)]
        inner = shapely.union_all(polygons(paved)).buffer(-1.4)
        splits.append(max(sides, key=lambda g: g.intersection(inner).length))  # noqa: B023
    deck = LineString(BRIDGE[1:3])
    splits += [shapely.ops.substring(deck.offset_curve(q * (ROAD_HALF - TRACK - SPLIT)), 4, deck.length - 4) for q in (-1, 1)]
    gaps = shapely.union_all([*CUTS, *(LineString(w).buffer(2.4) for w in WALKS)])
    splits = [g for q in splits for g in lines(q.difference(gaps), 8)]
    kerbs = shapely.union_all([g.simplify(.05).buffer(SPLIT) for g in splits])
    return shapely.union_all(polygons(paved.difference(kerbs), 30)), splits


def strokes(road, tracks, splits, layer, area):
    """Marcas viales del recorrido al puente y bordes pintados de las vías principales: [(tipo, línea)].

    Los pasos y semáforos son reales; carriles, líneas rojas, sumideros y registros, estimados.
    """
    out = []
    spine, paths = LineString(SPINE), shapely.union_all([LineString(w).buffer(4.5) for w in WALKS])
    stops = shapely.union_all([LineString(q).buffer(2) for q in STOPS])
    clear = shapely.union_all([box(285, 640, 326, 700), paths, stops])
    edge = road.buffer(-.9)
    out += [("eje", g) for g in lines(spine.intersection(edge).difference(clear), 6)]
    for q in (-3.1, 3.1):
        out += [("carril", g) for g in lines(spine.offset_curve(q).intersection(edge).difference(clear), 6)]
    for t in tracks:
        inside = t.intersection(road.buffer(-1)).difference(paths)
        out += [("bici_eje", g) for g in lines(shapely.line_merge(inside) if inside.geom_type != "LineString" else inside, 6)]
        out += [("bici", LineString([t.interpolate(d), t.interpolate(d + 1.6)])) for d in np.arange(12, t.length - 6, 45)]
    deck = LineString(BRIDGE[1:3])
    for q in (-1, 1):  # en el puente cada carril bici va en el sentido del tráfico, por la izquierda
        line = deck.offset_curve(q * (ROAD_HALF - TRACK / 2))
        out += [("bici", LineString([line.interpolate(d), line.interpolate(d + 1.6 * q)])) for d in np.arange(16, deck.length - 6, 45)]
        out += [("continua", g) for g in lines(LineString(BRIDGE[2:3] + [(610, 659.4), (650, 660.6)]).offset_curve(q * (ROAD_HALF - TRACK)).intersection(road.buffer(-1)), 8)]
    out += [("paso", LineString(w)) for w in WALKS] + [("alto", LineString(q)) for q in STOPS]
    main = shapely.union_all([s for r, s in layer("segment", area) if r["class"] == "primary" and s.geom_type == "LineString"]).buffer(16)
    skip = shapely.union_all([paths, box(100, 676, 215, 1151), *(g.buffer(1.6) for g in splits)])
    for d in (.24, .4):
        for g in polygons(road.buffer(-d)):
            for ring in (g.exterior, *g.interiors):
                part = LineString(ring.coords).intersection(main).intersection(area.buffer(-1)).difference(skip)
                out += [("roja", q.simplify(.03)) for q in lines(shapely.line_merge(part) if part.geom_type == "MultiLineString" else part, 3)]
    grids = LineString(BRIDGE).buffer(9)
    for g in polygons(road.buffer(-.75)):
        for ring in (g.exterior, *g.interiors):
            for d in np.arange(9, ring.length, 27):
                a, b = ring.interpolate(d), ring.interpolate(d + .5)
                if not (box(145, 676, 180, 1151).contains(a) or paths.contains(a) or not area.buffer(-2).contains(a)):
                    out.append(("sumidero", LineString([a, b])))
    for d in np.arange(20, spine.length - 20, 37):  # registros en la rodada, fuera del tablero
        a, b = spine.offset_curve(1.6 if int(d) % 2 else -4.6).interpolate(d), spine.offset_curve(1.6 if int(d) % 2 else -4.6).interpolate(d + .6)
        if road.buffer(-1).contains(a) and not grids.contains(a) and not clear.contains(a):
            out.append(("registro", LineString([a, b])))
    return out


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


def beds(layer, area, lawns):
    """Arriates de los jardines de la Reina: los recintos pequeños de clase «garden» dentro del césped."""
    grass = shapely.union_all(lawns)
    return [g.simplify(.05) for r, s in layer("land_use", shapely.Point(-842, 739).buffer(110)) if r["class"] == "garden" and s.area < 200 for g in polygons(s.buffer(-.15).intersection(grass), 8)]


BALUSTRADES = ("d01088ac", "1acae18c")  # cierres de piedra de los jardines de la Reina
GARDEN = ("a1af734b", "3455fa89", "23eab84b")  # tapia del jardín de Downing Street
CADIZ_RAIL = "1263614d"  # postes del mortero de Cádiz: van en su modelo
PALACE_RAIL = "eda51220"  # verja de la explanada: va en el activo del palacio


def fences(layer, area, road, solid, wet):
    """Verjas y muros bajos reales fuera de la calle ajustada."""
    out, taken = [], shapely.union_all([KEEP, road.buffer(.3), solid.buffer(.4), wet.buffer(2)])
    for row, shape in layer("infrastructure", area):
        if row["class"] in ("fence", "wall") and shape.geom_type == "LineString" and row["id"][:8] not in (PALACE_RAIL, CADIZ_RAIL):
            clean = shape.difference(taken).intersection(area)
            kind = "tapia" if row["id"][:8] in GARDEN else "balaustrada" if row["id"][:8] in BALUSTRADES else "verja" if row["class"] == "fence" else "murete"
            out += [(kind, g.simplify(.1)) for g in lines(clean, 2.5)]
    return out


def dolphins(pools, solid, former):
    """Farolas de delfines sobre el pretil del Támesis, cada 20 m (ritmo estimado); primero, las del tramo `former`."""
    out = []
    keep = solid.buffer(4).union(landing())
    for kind, g in (*former, *pools):
        if kind == "river":
            for d in np.arange(0, g.exterior.length, 20):
                p = g.exterior.interpolate(d)
                if not keep.contains(p) and all(np.hypot(p.x - x, p.y - y) > 14 for x, y in out):
                    out.append((p.x, p.y))
    return out


GATE = shapely.box(131, 905, 140, 921)  # verja de Downing Street: ahí no va ninguna farola estimada


def lamps(road, land, solid, real, placed):
    """Farolas estimadas cada 32 m junto a los bordillos sin farolas en los datos. Las de `placed` conservan su sitio aunque la zona crezca."""
    free = land.difference(shapely.union_all([road.buffer(.5), solid.buffer(1.2), bridge_deck(14)]))
    reach = free.buffer(.05)
    out = [tuple(q) for q in placed if reach.contains(shapely.Point(q)) and all(np.hypot(q[0] - x, q[1] - y) > 31.9 for x, y in real)]
    taken = [*real, *out]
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
