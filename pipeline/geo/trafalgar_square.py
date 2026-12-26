"""Trafalgar Square: recinto hundido, escalinatas, fuentes y muros, en metros desde el eje de la Columna de Nelson.

U corre hacia el este, a lo largo de la National Gallery, y V hacia ella. Plantas de Overture; cotas del LiDAR de 1 m.
"""
import shapely
from shapely import LineString, Point, Polygon, box

ORIGIN, U, V = (19.0, 1419.5), (.96145, .27498), (-.27498, .96145)


def at(u, v):
    """De la plaza a (este, norte)."""
    return ORIGIN[0] + u * U[0] + v * V[0], ORIGIN[1] + u * U[1] + v * V[1]


def place(shape):
    return shapely.transform(shape, lambda q: q @ [U, V] + ORIGIN)


# muros laterales con su esquina redondeada: cara al recinto, de sur a norte
WEST = [(-51.5, 13), (-51.7, 27.7), (-51.9, 44.7), (-52, 61.4), (-51.9, 62.6), (-50.9, 65.1), (-49.6, 67), (-47.9, 68.6), (-46.4, 69.6), (-44.7, 70.3), (-42.5, 70.6), (-41, 70.7)]
EAST = [(51, 13), (51.4, 28.5), (51.9, 45.5), (52.2, 56.7), (52.3, 62.2), (52.2, 63.4), (51.6, 65.2), (50.4, 67.5), (48.7, 69.2), (46.8, 70.3), (44.6, 71.1), (41.9, 71.3), (40.4, 71.4)]
TERRACE = [[(-41, 62.2), (-39.5, 61.2), (-13.4, 61.3), (-13.4, 71.4)], [(12.8, 71.4), (12.8, 61.5), (39.4, 61.9), (40.4, 62.6)]]  # borde de la terraza norte
COURT = Polygon([*WEST, *TERRACE[0], *TERRACE[1], *EAST[::-1]])
LANDING, CORNER, TOP = 10.25, 11.3, 12.33  # rellano central, rellanos de esquina y terraza norte
# superficies pisables: eje, semiancho y cotas repartidas a lo largo del eje; manda la primera que cubre un punto
MODELLED = shapely.union_all([shapely.box(-18, -14, 18, 27), shapely.box(-75, 93, 75, 110)])  # aquí las verjas y los muretes van en los modelos
DECKS = [
    ([(-.3, 60.6), (-.3, 63)], 13.1, [9.5, LANDING]), ([(-.3, 63), (-.3, 64.4)], 13.1, [LANDING]), ([(-.3, 64.4), (-.3, 71.4)], 13.1, [LANDING, TOP]),
    *(([(s * 47.2, 57.4), (s * 47.2, 63)], 5.2, [9.5, CORNER]) for s in (-1, 1)),
    ([(-44, 67), (-41, 67)], 4, [CORNER, TOP]), ([(43.4, 67), (40.4, 67)], 4.6, [CORNER, TOP]),
    ([(-48.4, 63), (-48.4, 71)], 4.5, [CORNER]), ([(48, 63), (48, 72)], 4.7, [CORNER]),
    ([(0, 13), (0, 62)], 53, [9.44, 9.5]),
]
BASINS = [(-25, 34.4), (25.5, 34.7)]
WATER = 9.72
# pedestales: centro y semiejes de lo que no se atraviesa
RAILS = [[(-71.5, 14.2), (-69.4, 14.2), (-69.4, 68.4), (-71.8, 68.4)]]  # verja de los patios de Canada House
BLOCKS = [((-40.85, 59.1), (1.45, 2.4)), ((40.75, 59.35), (1.45, 2.65)), ((-40.4, 10.8), (1.35, 1.35)), ((40.1, 11.3), (1.35, 1.35)), ((6.4, -50.3), (1.6, 2.1)), ((-52.3, 97.6), (1, 1)), ((50.6, 97.4), (1, 1))]
# contorno del suelo modelado alrededor: hasta donde llegan las bocacalles
REACH = Polygon([(-60, -110), (-122, -45), (-133, 5), (-133, 98), (-96, 98), (-96, 150), (72, 150), (74, 182), (130, 182), (124, 112), (166, 104), (178, 60), (160, -10), (128, -100), (60, -110)])



def basin(centre, grow=0.0):
    """Estanque de cuatro lóbulos: cuadrado con un semicírculo en cada lado."""
    x, y = centre
    shape = shapely.union_all([box(x - 9.3, y - 9.1, x + 9.3, y + 9.1), *(Point(x + a, y + b).buffer(5.7, 12) for a, b in ((8.5, 0), (-8.5, 0), (0, 8.5), (0, -8.5)))])
    return shape.buffer(grow, join_style="mitre").simplify(.03)


def walls():
    """Muros y pretiles que cortan el paso."""
    lines = [WEST, EAST, *TERRACE]
    solid = shapely.union_all([LineString(q).buffer(.3, cap_style="flat") for q in lines])
    return solid.union(LineString([(-41, 60.5), (-41, 63.2)]).buffer(.3)).union(LineString([(40.4, 60.5), (40.4, 63.2)]).buffer(.3))


def obstacles():
    """Lo que no se atraviesa, ya en (este, norte)."""
    blocks = [box(x - a, y - b, x + a, y + b) for (x, y), (a, b) in BLOCKS]
    return [place(g) for g in (*(Polygon(q) for q in RAILS), *getattr(walls(), "geoms", [walls()]), *blocks, *(basin(c, .45) for c in BASINS))]


def decks():
    """[(polígono, eje, cotas)] en (este, norte)."""
    out = []
    for line, half, levels in DECKS:
        shape = LineString(line).buffer(half, cap_style="flat").intersection(COURT)
        out.append((place(max(getattr(shape, "geoms", [shape]), key=lambda g: g.area)), [at(*p) for p in line], levels))
    return out


def strokes(road, layer):
    """Pasos reales de peatones y carriles estimados de las calles que rodean la plaza: [(tipo, línea)]."""
    reach = place(REACH)
    marks = [g for r, g in layer("infrastructure", reach) if r["class"] == "crossing" and g.geom_type == "Point"]
    walks, out = [], []
    for row, line in layer("segment", reach):
        if row["class"] in ("footway", "pedestrian", "cycleway") and line.geom_type == "LineString":
            for g in getattr(line.intersection(road).intersection(reach), "geoms", [line.intersection(road).intersection(reach)]):
                straight = LineString([g.coords[0], g.coords[-1]]) if g.geom_type == "LineString" and len(g.coords) > 1 else None
                if straight and 5 < straight.length < 19 and any(g.distance(q) < 2 for q in marks) and all(straight.distance(w) > 4 for w in walks):
                    walks.append(straight)
    out += [("paso", w) for w in walks]
    lines = [g for r, g in layer("segment", reach) if r["class"] == "primary" and g.geom_type == "LineString"]
    joints = [Point(q) for g in lines for q in (g.coords[0], g.coords[-1])]
    busy = shapely.union_all([*(w.buffer(5) for w in walks), *(q.buffer(9) for q in joints if sum(q.distance(g) < .5 for g in lines) > 2)])
    chains = shapely.line_merge(shapely.union_all(lines))
    for chain in getattr(chains, "geoms", [chains]):
        for d in (-1.7, 1.7):
            free = chain.offset_curve(d).intersection(road.buffer(-2.4)).intersection(reach.buffer(-1)).difference(busy)
            out += [("carril", g.simplify(.05)) for g in getattr(free, "geoms", [free]) if g.geom_type == "LineString" and g.length > 8]
    return out
