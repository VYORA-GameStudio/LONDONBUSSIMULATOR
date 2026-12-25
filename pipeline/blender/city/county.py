"""County Hall (Ralph Knott, 1911-1933): frente al río con la media luna de columnas, tejado empinado, chimeneas y aguja.

Medido: planta de Overture; aleros, cumbrera, chimeneas, patios y aguja (58 m ODN), de LiDAR. Documentado: seis plantas, barroco eduardiano y
media luna con columnas hacia el río (Survey of London). No se ha podido consultar ninguna foto: ancho y dibujo de los vanos, orden, buhardillas,
materiales de cubierta y remate de la aguja son estimados.
Local: X este, Y norte, Z=0 en el paseo; las coordenadas de la planta son (este, norte) de la escena.
"""
import math
import random

from mathutils import Matrix, Vector

import goggs as g
import kit as k
import parts as p
from banqueting import ionic
from kit import Hole
from mesh import Mesh
from parts import DARK, GRANITE, LEAD, RUSTIC, STONE, WALL, shift

TILE = "teja"
PLAN = g.Plan((600, 200), (700, 200), 100)
at_plan = lambda q: (q[0], 1000 - q[1])  # noqa: E731
BAY = 4.7
PODIUM, NECK, CORNICE, EAVES, RIDGE = 8.4, 18.3, 20.6, 21.3, 31.0
DECK = 4.1  # terraza de la media luna, de LiDAR
OUT = 1.1  # vuelo del basamento bajo las columnas
C, R, FROM, TO = (608.3, 797.7), 29.3, math.radians(63.9), math.radians(-66.6)  # media luna: centro, radio y extremos
ARC = [(C[0] + R * math.cos(a), C[1] + R * math.sin(a)) for a in (FROM + (TO - FROM) * i / 14 for i in range(15))]
SOUTH = [(606.7, 686.8), (683.2, 674)]
EAST = [(683.2, 674), (701, 750), (717, 819.5), (734.2, 894.3)]
NORTH = [(734.2, 894.3), (629.3, 911.7)]
WEST_N = [(629.3, 911.7), (622.2, 840.5), (617.7, 841), (616.4, 826.3), ARC[0]]
WEST_S = [ARC[-1], (611.4, 773.4), (609.1, 757), (614.6, 756.3), (606.7, 686.8)]
OUTLINE = [*SOUTH, *EAST[1:], *NORTH[1:], *WEST_N[1:-1], *ARC, *WEST_S[1:-1]]
YARDS = [[(646.6, 889.7), (713, 878.7), (707, 857.7), (645.4, 867.7)], [(647.4, 855.7), (698.6, 846.7), (695.4, 825.7), (645.4, 833.7)],
         [(650, 819.7), (701, 812.7), (692, 769.7), (669, 767.7), (651, 785.7)], [(636, 760.7), (680, 754.7), (673, 721.7), (633, 726.7)], [(623, 716.7), (677, 706.7), (673, 690.7), (622, 698.7)]]
CHIMNEYS = [(658, 903), (635, 899), (725, 883), (633, 877), (724, 877), (631, 866), (719, 860), (716, 849), (627, 843), (712, 831), (710, 820), (705, 801), (698, 774), (652, 767),
            (666, 765), (618, 757), (696, 753), (691, 743), (617, 733), (687, 725), (617, 722), (634, 722), (668, 716), (685, 714), (614, 700), (680, 696), (628, 691), (664, 686)]


def giant(m, x, y, z0, z1, r):
    """Columna jónica de dos plantas, adosada."""
    seg = 8 if p.Detail.far else 12
    m.box(x - r * 1.36, x + r * 1.36, y - r * 1.36, y + r, z0, z0 + .2, STONE, "db")
    b = z0 + .2
    m.lathe([(r * q, b + h) for q, h in ((1.32, 0), (1.36, .08), (1.2, .18), (1.1, .24), (1.2, .34), (1, .5))] + [(r * (1 - .14 * t ** 1.8), b + .5 + (z1 - b - 1) * t) for t in (.2, .45, .7, 1)], (x, y), STONE, seg)
    ionic(m, x, y - r * .8, z1, r * 1.75, r * 1.4, 8)


def rail(m, x0, x1, y, z, height=.9, piers=(), pitch=.36):
    """Balaustrada ligera para remates altos."""
    k.balustrade(m, (x0, x1), y, z, height, piers, 1e3, pier=.3)
    n = max(1, int((x1 - x0) / (pitch * (2 if p.Detail.far else 1))))
    for i in range(n):
        c = x0 + (x1 - x0) * (i + .5) / n
        m.lathe([(.05, z + .15), (.1, z + .15 + (height - .35) * .35), (.045, z + height - .2)], (c, y), STONE, 3 if p.Detail.far else 5)


def path(w, y, step):
    n = max(1, round(w / step)) if step else 1
    return [(w * i / n, y) for i in range(n + 1)]


def low(m, w, y, rng, step=0, terrace=False):
    """Basamento: zócalo de granito, planta baja de arcos y entreplanta, almohadillados."""
    x = w / 2
    m.sweep([(.16, -1.5), (.16, 1), (0, 1.2)], path(w, y, step), GRANITE, caps=False)
    arch, small = Hole(x, 1.9, 1.35, 3.6, .95), Hole(x, 1.5, 5.75, 7.35)
    cell = 1.2 if step else 1.4
    if terrace:  # la terraza tapa la planta baja: salidas altas en vez de arcos y entreplanta
        small = Hole(x, 1.6, DECK + .12, 7.35)
    for h, z0, z1 in ((small, 1.2, PODIUM),) if terrace else ((arch, 1.2, 5.25), (small, 5.25, PODIUM)):
        if p.Detail.far:
            m.wall(0, w, z0, z1, y, [h.box], RUSTIC, cell if step else 5)
            if h.curve:
                for (ax, az), (bx, bz) in zip(h.curve, h.curve[1:]):
                    m.face([(ax, y, az), (bx, y, bz), (bx, y, h.box[3]), (ax, y, h.box[3])], RUSTIC)
            m.reveal((*h.box[:3], h.spring) if h.curve else h.box, y, .5, STONE)
        else:
            k.wall(m, 0, w, z0, z1, y, [h], RUSTIC, .5, course=.6 if h is arch else 0)
        k.light(m, h, y + .4, rng, 3, 3)
    if not p.Detail.far:
        if not terrace:
            p.arch(m, x, 3.6, .95, y, .1, .5, 9)
        p.voussoirs(m, x, 7.35, 1.5, y, .6, 5)
    m.sweep([(0, PODIUM), (.12, PODIUM + .1), (.12, PODIUM + .4), (.22, PODIUM + .5), (.22, PODIUM + .62), (0, PODIUM + .68)], path(w, y, step), STONE, caps=False)


def high(m, w, y, rng, step=0, pediment=False):
    """Dos plantas nobles bajo la cornisa."""
    x = w / 2
    holes = [Hole(x, 1.55, 10, 13.2), Hole(x, 1.4, 14.95, 17.1)]
    m.wall(0, w, PODIUM + .5, NECK, y, [h.box for h in holes], WALL, 1.2 if step else 5)
    for i, h in enumerate(holes):
        m.reveal(h.box, y, .4, STONE)
        k.light(m, h, y + .3, rng, 3, 4)
        k.architrave(m, h, y, .24, .09)
    if pediment:
        p.pediment(m, x, 13.62, 2.3, y - .1, .2, True)
    else:
        k.hood(m, x, 2.5, 13.55, y, .36)
    if not p.Detail.far:
        k.panel(m, x - .75, x + .75, 9.2, 9.75, y)


def top(m, w, y, step=0):
    line = path(w, y, step)
    k.cornice(m, line, NECK, CORNICE, 1.0, STONE, .78, False, .42)
    m.sweep([(-.05, CORNICE), (-.05, EAVES), (-.5, EAVES + .05)], line, STONE, caps=False)


def bay(pediment):
    m, rng = Mesh(), random.Random(21 + pediment)
    low(m, BAY, 0, rng)
    high(m, BAY, 0, rng, 0, pediment)
    top(m, BAY, 0)
    return m


def noble(w=BAY, step=0, terrace=False):
    """Vano con columnas de dos plantas sobre el basamento avanzado."""
    m, rng = Mesh(), random.Random(33)
    low(m, w, -OUT, rng, step, terrace)
    high(m, w, 0, rng, step, True)
    top(m, w, -OUT + .12, step)
    for (ax, _), (bx, _) in zip(path(w, 0, step), path(w, 0, step)[1:]):
        m.face([(ax, -OUT, PODIUM + .6), (bx, -OUT, PODIUM + .6), (bx, 0, PODIUM + .6), (ax, 0, PODIUM + .6)], STONE)
        m.face([(ax, 0, NECK), (bx, 0, NECK), (bx, -OUT + .1, NECK), (ax, -OUT + .1, NECK)], STONE)
    giant(m, 0, -.42, PODIUM + .65, NECK, .5)
    if not p.Detail.far:
        rail(m, .75, w - .75, -.62, PODIUM + .62, .85)
    return m


def concave(m):
    m.verts = [((R + y) * math.sin(x / R), -R + (R + y) * math.cos(x / R), z) for x, y, z in m.verts]
    return m


def cheek(column):
    """Vuelta del basamento y de la cornisa en los extremos de un tramo de columnas."""
    m, e, y = Mesh(), -.68, -OUT + .12
    m.box(e, .02, -OUT, .3, -1.5, PODIUM + .62, RUSTIC, "db")
    m.sweep([(.16, -1.5), (.16, 1), (0, 1.2)], [(e, .3), (e, -OUT), (0, -OUT)], GRANITE, caps=False)
    m.sweep([(0, PODIUM), (.12, PODIUM + .1), (.12, PODIUM + .4), (.22, PODIUM + .5), (.22, PODIUM + .62), (0, PODIUM + .68)], [(e, .3), (e, -OUT), (0, -OUT)], STONE, caps=False)
    line = [(e, 1), (e, y), (.02, y)]
    m.face([(e, y, NECK), (e, 1, NECK), (.02, 1, NECK), (.02, y, NECK)], STONE)
    k.cornice(m, line, NECK, CORNICE, 1.0, STONE, .78, False, .42)
    m.sweep([(-.05, CORNICE), (-.05, EAVES), (-.5, EAVES + .05)], line, STONE, caps=False)
    if column:
        giant(m, 0, -.42, PODIUM + .65, NECK, .5)
    return m


def dormers():
    m, rng = Mesh(), random.Random(5)
    k.dormer(m, 0, 1.0, EAVES + .5, 2.0, 2.5, rng, 2.2, "curvo", cols=3)
    k.dormer(m, 0, 3.05, EAVES + 4.9, 1.5, 1.8, rng, 1.8, "plano", cols=2)
    return m


def court(top_=RIDGE, size=5.8):
    """Vano de patio, sin adornos."""
    m, rng, detail = Mesh(), random.Random(7), p.Detail.far
    p.Detail.far = True  # los patios solo se ven desde el aire
    holes = [Hole(size / 2, 1.5, z, z + 2.2) for z in (1.6, 5.4, 10.4, 14.8, 19, 23) if z + 3 < top_]
    m.wall(0, size, -1.5, top_, 0, [h.box for h in holes], WALL, 6)
    for h in holes:
        m.reveal(h.box, 0, .25, STONE)
        a, b, z0, z1 = h.box
        m.face([(a, .2, z0), (b, .2, z0), (b, .2, z1), (a, .2, z1)], rng.choice((DARK, DARK, p.BLIND)))
        for bar in ((h.x - .04, h.x + .04, z0, z1), (a, b, z1 - .9, z1 - .82)):
            m.face([(bar[0], .17, bar[2]), (bar[1], .17, bar[2]), (bar[1], .17, bar[3]), (bar[0], .17, bar[3])], "blanco")
    m.sweep([(0, top_ - .5), (.3, top_ - .3), (.3, top_), (-.3, top_ + .1)], [(0, 0), (size, 0)], STONE, caps=False)
    p.Detail.far = detail
    return m


def inset(ring, d):
    """Contorno antihorario retirado `d` hacia dentro, con los mismos ingletes que `Mesh.sweep`."""
    out, q = [], [Vector(v) for v in ring]
    for i, v in enumerate(q):
        a, b = (v - q[i - 1]).normalized(), (q[(i + 1) % len(q)] - v).normalized()
        na, nb = Vector((a.y, -a.x)), Vector((b.y, -b.x))
        out.append(tuple(v - (na + nb) / max(.2, 1 + na.dot(nb)) * d))
    return out


def floors(rings):
    """Suelo de los patios, medio dedo por encima de la acera."""
    m = Mesh()
    for q in rings:
        area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(q, q[1:] + q[:1]))
        m.face([(x, y, .3) for x, y in (q if area > 0 else q[::-1])], STONE)
    return m


def fleche():
    """Aguja sobre la media luna: tambor, templete de columnas y chapitel de plomo."""
    m, seg = Mesh(), 8
    turn = math.pi / 8
    ring = lambda r: [(r * math.cos(turn + math.pi * i / 4), r * math.sin(turn + math.pi * i / 4)) for i in range(8)]  # noqa: E731
    m.box(-3.6, 3.6, -3.6, 3.6, RIDGE - .5, 33.4, STONE, "d")
    m.sweep([(0, 33.4), (.35, 33.6), (.35, 33.9), (-.6, 34)], [(-3.6, -3.6), (3.6, -3.6), (3.6, 3.6), (-3.6, 3.6)], STONE, closed=True)
    m.lathe([(1.7, 33.5), (1.7, 39.6)], (0, 0), DARK, seg, flat=True)
    m.sweep([(0, 33.6), (0, 35), (-.1, 35.05), (-1.1, 35.1)], ring(2.9), STONE, closed=True)
    for x, y in ring(2.55):
        m.lathe([(.34, 35), (.26, 35.3), (.23, 38.9), (.34, 39.2)], (x, y), STONE, 6 if p.Detail.far else 12)
    m.sweep([(-1.2, 39.2), (0, 39.2), (.05, 39.9), (.4, 40.2), (.4, 40.5), (-.5, 40.7), (-.6, 41.4), (-1.1, 42.6), (-1.75, 43.3), (-1.85, 45), (-1.7, 45.1), (-1.7, 45.4), (-2.05, 45.6), (-2.72, 52)], ring(2.9), LEAD, closed=True)
    m.lathe([(.12, 51.8), (.3, 52.2), (.12, 52.6), (.03, 53)], (0, 0), "dorado", 8)
    return m


def roofs():
    """Tejado empinado hasta la azotea, chimeneas de piedra y cubiertas bajas de los patios."""
    m = Mesh()
    ring = [(x - 600, y - 800) for x, y in OUTLINE]
    m.sweep([(-.4, EAVES), (-5, RIDGE - .1), (-5, RIDGE + .15), (-5.4, RIDGE + .15), (-5.4, RIDGE)], ring, TILE, closed=True)
    for x, y in CHIMNEYS:
        c = Vector((x + 3 - 600, y + .7 - 800))
        i = min(range(len(ring)), key=lambda j: abs((Vector(ring[(j + 1) % len(ring)]) - Vector(ring[j])).normalized().cross(c - Vector(ring[j]))) if 0 <= (c - Vector(ring[j])).dot(Vector(ring[(j + 1) % len(ring)]) - Vector(ring[j])) <= (Vector(ring[(j + 1) % len(ring)]) - Vector(ring[j])).length_squared else 1e9)
        d = Vector(ring[(i + 1) % len(ring)]) - Vector(ring[i])
        part = Mesh()
        k.chimney(part, 0, 0, RIDGE - 4, 38.6, 3.0, 1.25, STONE, 3, along=True)
        m.add(part, Matrix.Translation((c.x, c.y, 0)) @ Matrix.Rotation(math.atan2(d.y, d.x), 4, "Z"))
    for (x, y), r, z, seg in (((678, 876), 10.5, 24.5, 24), ((667, 794.5), 14.5, 19, 8), ((655, 740.7), 17.5, 2.6, 28)):
        m.lathe([(r, -1.5), (r, z)], (x - 600, y - 800), WALL, seg, flat=True)
        m.lathe([(r + .4, z - .1), (r + .4, z + .3), (r * .5, z + 2.1), (r * .3, z + 2.2), (r * .3, z + 3), (.02, z + 3.6)], (x - 600, y - 800), LEAD, seg, flat=seg == 8)
    return m


def terrace():
    """Terraza ante la media luna: planta y altura medidas; arcos y balaustrada, estimados."""
    m, rng, z = Mesh(), random.Random(9), DECK
    ring = [(x - 600, y - 800) for x, y in ARC]
    m.face([(x, y, z) for x, y in [(13.5, 20.9), (8.4, -24.3), *ring[::-1]]], STONE)
    a, b = Vector((13.5, 20.9)), Vector((8.4, -24.3))
    w, n = (b - a).length, 13
    bay_ = w / n
    f = Mesh()
    f.sweep([(.14, -1.5), (.14, .5), (0, .65)], [(0, 0), (w, 0)], GRANITE)
    for i in range(n):
        x, h = bay_ * (i + .5), Hole(bay_ * (i + .5), 1.7, .75, 2.3, .85)
        k.wall(f, bay_ * i, bay_ * (i + 1), .6, z - .3, 0, [h], RUSTIC, .5, course=0 if p.Detail.far else .5)
        k.light(f, h, .4, rng, 3, 2)
        if not p.Detail.far:
            p.arch(f, x, 2.3, .85, 0, .08, .4, 7)
        rail(f, bay_ * i, bay_ * (i + 1), .2, z, 1.0)
    f.sweep([(0, z - .35), (.16, z - .2), (.16, z), (-.5, z + .01)], [(0, 0), (w, 0)], STONE)
    m.add(f, Matrix.Translation((a.x, a.y, 0)) @ Matrix.Rotation(math.atan2(b.y - a.y, b.x - a.x), 4, "Z"))
    for p0, p1 in ((ring[0], (13.5, 20.9)), ((8.4, -24.3), ring[-1])):  # costados hasta los pabellones
        m.face([(*p0, -1.5), (*p1, -1.5), (*p1, z), (*p0, z)], WALL)
    return m


def build(define, put):
    add = g.Kit(define, put)
    fr = lambda a, b: PLAN.frame(at_plan(a), at_plan(b))  # noqa: E731

    def run(a, b, kind):
        """`kind`: c, todo columnas; e, columnas en los dos vanos de cada extremo; m, en el centro; l, liso."""
        at, length = fr(a, b)
        n = max(1, round(length / BAY))
        w = length / n
        flags = [kind == "c" or (kind == "e" and (i < 2 or i >= n - 2)) or (kind == "m" and abs(i - (n - 1) / 2) < 3) for i in range(n)]
        for i, on in enumerate(flags):
            here = at @ shift(w * i) @ Matrix.Diagonal((w / BAY, 1, 1, 1))
            if on:
                add("vano_noble", noble, here)
                if not i or not flags[i - 1]:
                    add("costado", lambda: cheek(False), at @ shift(w * i))
                if i == n - 1 or not flags[i + 1]:
                    add("costado_columna", lambda: cheek(True), at @ shift(w * (i + 1), mirror=True))
            else:
                add(("vano", "vano_fronton")[i % 2], lambda j=i: bay(j % 2 == 1), here)
            if length > 10 and (i % 2 == 0 or n < 5) and 0 < i < n - 1:
                add("buhardillas", dormers, at @ shift(w * (i + .5)))
    run(*SOUTH, "e")
    for i, (a, b) in enumerate(zip(EAST, EAST[1:])):
        run(a, b, "m" if i == 1 else "l")
    run(*NORTH, "e")
    for line, kinds in ((WEST_N, "elcl"), (WEST_S, "lcle")):
        for (a, b), kind in zip(zip(line, line[1:]), kinds):
            run(a, b, kind)
    n = 15
    step = (FROM - TO) / n
    for i in range(n):
        a = FROM - step * i
        at = Matrix.Translation((C[0] + R * math.cos(a) - 600, C[1] + R * math.sin(a) - 800, 0)) @ Matrix.Rotation(a - math.pi / 2, 4, "Z")
        add("media_luna", lambda: concave(noble(R * step, .8, True)), at)
        if i % 2:
            add("buhardillas", dormers, at @ Matrix.Rotation(-step / 2, 4, "Z") @ shift(R * step / 2))
    for q in YARDS:
        g.wrap(add, PLAN, [at_plan(v) for v in q], "vano_patio", court, 5.8)
    first = Matrix.Translation((C[0] + R * math.cos(FROM) - 600, C[1] + R * math.sin(FROM) - 800, 0)) @ Matrix.Rotation(FROM - math.pi / 2, 4, "Z")
    last = Matrix.Translation((C[0] + R * math.cos(TO) - 600, C[1] + R * math.sin(TO) - 800, 0)) @ Matrix.Rotation(TO - math.pi / 2, 4, "Z")
    add("costado", lambda: cheek(False), first)
    add("costado_columna", lambda: cheek(True), last @ shift(mirror=True))
    define("patios", floors([[(x - 600, y - 800) for x, y in q] for q in YARDS]), shift())
    define("azotea", g.flat_roof(PLAN, [at_plan(v) for v in inset(OUTLINE, 5.2)], [[at_plan(v) for v in q] for q in YARDS], RIDGE), shift())
    define("tejados", roofs(), shift())
    define("aguja", fleche(), shift(43.9, -1.5))
    define("terraza", terrace(), shift())
