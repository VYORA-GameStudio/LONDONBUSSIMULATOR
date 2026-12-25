"""Old War Office (William Young, terminado por Clyde Young en 1906): trapecio con cuatro torres redondas de cúpula.

Plantas, orden, torres, pabellones y remates, sobre las fotos del folleto oficial «The Old War Office Building: a history» (Ministry of Defence),
que además documenta la fila de columnas jónicas desde la segunda planta en los frentes oeste y norte. Planta de Overture; cotas, centros de torre
y patios, de LiDAR. Estimado: número de vanos de los frentes norte y este, y las figuras, que son neutras.
Local: X este, Y norte, Z=0 en la acera; las coordenadas de la planta son (este, norte) de la escena.
"""
import math
import random

from mathutils import Matrix, Vector

import county as c
import goggs as g
import kit as k
import parts as p
from county import giant, inset, path, rail
from kit import Hole
from mesh import Mesh
from parts import DARK, LEAD, RUSTIC, STONE, WALL, shift

ORIGIN = (100, 1100)
PLAN = g.Plan((ORIGIN[0], 1000 - ORIGIN[1]), (ORIGIN[0] + 100, 1000 - ORIGIN[1]), 100)
BAY, PAV, R = 3.8, 10.5, 6.6
MID, BASE, NECK, TOP, RAIL, ROOF = 5.4, 9.2, 18.9, 21.0, 22.2, 25.8
TOWERS = {"no": (130.5, 1180.9), "so": (149.7, 1118.9), "se": (233.8, 1144.5), "ne": (255.4, 1237.1)}
LINES = {"o": ((135.4, 1151.8), (138.7, 1139.8), "no", "so"), "s": ((149, 1111.7), (239.5, 1139), "so", "se"), "e": ((239.5, 1139), (263.2, 1236), "se", "ne"), "n": ((255.4, 1242.2), (125.9, 1184), "ne", "no")}
YARDS = [[(164.7, 1175.2), (189.7, 1182.7), (198, 1145.2), (176.3, 1134.3)], [(212, 1203.5), (234.7, 1212), (235.5, 1206), (228.8, 1163.5), (222, 1163.5)]]
BLOCKS = [[(207, 1158), (221, 1150), (212, 1206), (194.5, 1200.5)], [(238, 1181), (248, 1181), (250, 1203), (237, 1204)]]


def openings(m, w, y, rng, groups, step=0):
    """Dos plantas almohadilladas; `groups` son pares (centro, ancho)."""
    line = path(w, y, step)
    m.sweep([(.3, -1.5), (.3, .7), (.12, .95), (.12, 1.3), (0, 1.4)], line, STONE, caps=len(groups) > 1)
    for z0, z1, lo, hi in ((1.3, MID, 1.75, 4.55), (MID, BASE, 6.15, 8.2)):
        holes = [Hole(x, q, lo, hi) for x, q in groups]
        if step or p.Detail.far:
            if step and not p.Detail.far and z0 < MID:
                m.rustic(0, w, z0, z1, y, [h.box for h in holes], RUSTIC, .6, .85)
            else:
                m.wall(0, w, z0, z1, y, [h.box for h in holes], WALL, 1 if step else 6)
            for h in holes:
                m.reveal(h.box, y, .5, STONE)
        else:
            k.wall(m, 0, w, z0, z1, y, holes, RUSTIC if z0 < MID else WALL, .5, course=.6 if z0 < MID else 0)
        for h in holes:
            k.light(m, h, y + .4, rng, 2 if h.w < 1.2 else 3, 3)
            if not p.Detail.far:
                p.keystone(m, h.x, hi, hi + .5, .4, y - .12, y + .05)
    m.sweep([(0, MID - .15), (.1, MID - .1), (.1, MID + .15), (0, MID + .2)], line, STONE, caps=False)
    m.sweep([(0, BASE), (.15, BASE + .1), (.15, BASE + .35), (.32, BASE + .45), (.32, BASE + .6), (0, BASE + .66)], line, STONE, caps=False)


def upper(m, w, y, rng, xs, step=0):
    holes = [Hole(x, q, lo, hi) for x in xs for q, lo, hi in ((1.4, 10.75, 13.7), (1.3, 15.4, 17.7))]
    m.wall(0, w, BASE + .5, NECK, y, [h.box for h in holes], WALL, 1 if step else 6 if p.Detail.far else 5)
    for i, h in enumerate(holes):
        m.reveal(h.box, y, .4, STONE)
        k.light(m, h, y + .3, rng, 3, 4)
        k.architrave(m, h, y, .18, .07)
        if i % 2 == 0:
            p.pediment(m, h.x, 14.05, 1.9, y - .06, .15, True) if step else k.hood(m, h.x, 2.2, 14, y, .3)


def crown(m, w, y, step=0, parapet=True):
    line = path(w, y, step)
    k.cornice(m, line, NECK, TOP, .95, STONE, .55, False, .42)
    if parapet:
        rail(m, 0, w, y + .25, TOP + .02, RAIL - TOP)


def plain():
    m, rng = Mesh(), random.Random(3)
    openings(m, BAY, 0, rng, [(BAY / 2, 1.35)])
    upper(m, BAY, 0, rng, [BAY / 2])
    crown(m, BAY, 0)
    return m


def colonnade():
    """Vano con el muro retirado detrás de la columnata."""
    m, rng, w, back = Mesh(), random.Random(4), BAY, 1.6
    openings(m, w, 0, rng, [(w / 2, 1.35)])
    upper(m, w, back, rng, [w / 2])
    crown(m, w, .1)
    m.face([(0, 0, BASE + .62), (w, 0, BASE + .62), (w, back, BASE + .62), (0, back, BASE + .62)], STONE)
    m.face([(0, back, NECK), (w, back, NECK), (w, .1, NECK), (0, .1, NECK)], STONE)
    giant(m, 0, .7, BASE + .64, NECK, .5)
    return m


def attic():
    m, rng = Mesh(), random.Random(6)
    k.dormer(m, 0, 1.5, TOP + .5, 1.7, 2.1, rng, 2.4, "plano", cols=2)
    return m


def bow(m, x, z, w, rise, y, out=.7):
    """Frontón curvo grande, con dentículos en la rosca."""
    n = 8 if p.Detail.far else 18
    line = k.segment(x, z, w / 2, rise, n)
    m.face([(a, y, b) for a, b in [(x - w / 2, z), (x + w / 2, z), *line[::-1][1:-1]]], WALL)
    prof = ((0, -.5), (.12, -.42), (out * .7, -.2), (out, -.05), (out, .2), (-1.2, .3))
    for (ax, az), (bx, bz) in zip(line, line[1:]):
        for (o0, h0), (o1, h1) in zip(prof, prof[1:]):
            m.face([(ax, y - o0, az + h0), (bx, y - o0, bz + h0), (bx, y - o1, bz + h1), (ax, y - o1, az + h1)], STONE)
        if not p.Detail.far:
            q = Matrix.Translation(((ax + bx) / 2, 0, (az + bz) / 2)) @ Matrix.Rotation(-math.atan2(bz - az, bx - ax), 4, "Y")
            t = Mesh()
            t.box(-.13, .13, y - .42, y, -.42, -.16, STONE, "b")
            m.add(t, q)


def pavilion():
    """Cuerpo con gran arco entre columnas, frontón curvo, grupo escultórico y ático."""
    m, rng, w, x, y = Mesh(), random.Random(8), PAV, PAV / 2, -.6
    openings(m, w, y, rng, [(x - 1.75, .85), (x, 1.35), (x + 1.75, .85)])
    h = Hole(x, 4.0, 10.6, 14.7, 2.0)
    k.wall(m, 0, w, BASE + .5, NECK, 0, [h], WALL, .9)
    k.light(m, h, .8, rng, 3, 3)
    k.archivolt(m, h, 0, .42, .14)
    m.box(x - 2, x + 2, .35, .85, 14.2, 14.75, STONE, "b")
    for s in (-1, 1):  # columnillas de la ventana tripartita
        m.lathe([(.24, 10.6), (.2, 10.9), (.17, 13.9), (.25, 14.2)], (x + s * .72, .5), STONE, 6 if p.Detail.far else 12)
        giant(m, x + s * 3.05, -.1, BASE + .64, NECK, .48)
        giant(m, x + s * 4.4, -.1, BASE + .64, NECK, .48)
    if not p.Detail.far:
        p.keystone(m, x, 16.5, 18.1, .8, -.32, .05)
        rail(m, x - 2, x + 2, .1, BASE + .62, 1.0)
    m.face([(0, y, BASE + .62), (w, y, BASE + .62), (w, 0, BASE + .62), (0, 0, BASE + .62)], STONE)
    m.face([(0, 0, NECK), (w, 0, NECK), (w, y, NECK), (0, y, NECK)], STONE)
    ring = [(0, 4.2), (0, y), (w, y), (w, 4.2)]
    k.cornice(m, ring, NECK, TOP, .95, STONE, .55, False, .42)
    for a, s in ((0, -1), (w, 1)):
        for z0, z1, y0, mat in ((-1.5, BASE + .6, y, RUSTIC), (BASE + .5, NECK, 0, WALL)):
            q = [(a, 4.2, z0), (a, y0, z0), (a, y0, z1), (a, 4.2, z1)]
            m.face(q if s < 0 else q[::-1], mat)
    bow(m, x, TOP - .1, 8.4, 2.1, y + .1)
    for s in (-1, 1):  # grupo de figuras neutras sentadas y machones del ático
        k.statue(m, x + s * 1.25, .35, TOP + 1.5, 2.6)
        if not p.Detail.far:
            m.tube([(x + s * 1.3, 0, TOP + 2.6), (x + s * 2.1, -.25, TOP + 2.4), (x + s * 2.9, -.15, TOP + 1.7)], .27, STONE, 7)
            m.tube([(x + s * 1.45, .1, TOP + 3.3), (x + s * 2.1, -.05, TOP + 3.1), (x + s * 2.4, -.05, TOP + 2.7)], .13, STONE, 6)
        a = x + s * 4.1
        m.box(a - .75, a + .75, .1, 4.6, TOP, 25, STONE, "d")
        m.sweep([(0, 24.7), (.25, 24.9), (.25, 25.2), (-.5, 25.3)], [(a - .75, .1), (a + .75, .1), (a + .75, 4.6), (a - .75, 4.6)], STONE, closed=True)
    m.box(x - 3.4, x + 3.4, 1.3, 5, TOP, 26, WALL, "d")
    m.sweep([(0, 25.6), (.35, 25.9), (.35, 26.2), (-1.2, 27)], [(x - 3.4, 1.3), (x + 3.4, 1.3), (x + 3.4, 5), (x - 3.4, 5)], STONE, closed=True)
    m.box(x - 2.2, x + 2.2, 2.5, 3.8, 26.8, 27.02, LEAD, "d")
    return m


def porch():
    """Pórtico de la entrada a Whitehall: columnas toscanas y balcón."""
    m, w, d = Mesh(), 11.0, 2.7
    for x in (.5, 2.1, 4.0, 7.0, 8.9, 10.5):
        m.lathe([(.5, 0), (.5, .2), (.4, .4), (.38, 2), (.33, 4.3), (.45, 4.5), (.48, 4.65)], (x, -d + .5), STONE, 8 if p.Detail.far else 18)
    m.box(0, w, -d, 0, -.8, .05, STONE, "db")
    m.box(0, w, -d, 0, 4.65, 5.3, STONE, "b")
    m.sweep([(0, 5.1), (.3, 5.3), (.3, 5.55), (-.4, 5.6)], [(0, 0), (0, -d), (w, -d), (w, 0)], STONE, caps=False)
    m.face([(0, -d, 5.58), (w, -d, 5.58), (w, 0, 5.58), (0, 0, 5.58)], STONE)
    rail(m, 0, w, -d + .25, 5.58, 1.0, (3, 8))
    m.box(4.6, 6.4, -.08, .05, 0, 4.2, "puerta", "b")
    return m


def drum():
    """Un octavo de la torre redonda: dos plantas de sillares, orden y ático."""
    w, step = 2 * math.pi * R / 8, .75
    m, rng = Mesh(), random.Random(12)
    openings(m, w, 0, rng, [(w / 2, 1.6)], step)
    upper(m, w, .15, rng, [w / 2], step)
    crown(m, w, -.25, step, False)
    line = path(w, 0, step)
    for (a, _), (b, _) in zip(line, line[1:]):
        m.face([(a, .15, NECK), (b, .15, NECK), (b, -.25, NECK), (a, -.25, NECK)], STONE)
        m.face([(a, -.3, TOP + .05), (b, -.3, TOP + .05), (b, .6, TOP + .1), (a, .6, TOP + .1)], STONE)
    giant(m, 0, .32, BASE + .64, NECK, .46)
    h = Hole(w / 2, 1.5, 21.7, 23.6)
    m.wall(0, w, TOP, 24.4, .45, [h.box], WALL, 1)
    m.reveal(h.box, .45, .4, STONE)
    k.light(m, h, .75, rng, 3, 3)
    k.architrave(m, h, .45, .16, .06)
    m.box(-.35, .35, .3, .6, TOP, 24.4, STONE, "bd")
    m.sweep([(0, 24.3), (.1, 24.4), (.1, 24.7), (.45, 24.95), (.5, 25.2), (-1, 25.3)], path(w, .45, step), STONE, caps=False)
    for i in range(3):
        rail(m, w * i / 3, w * (i + 1) / 3, 1.1, 25.25)
    m.verts = [((R - y) * math.sin(x / R), R - (R - y) * math.cos(x / R), z) for x, y, z in m.verts]
    return m


def belfry():
    """Templete octogonal, segundo cuerpo, cúpula y linterna."""
    m = Mesh()
    turn = math.pi / 8
    ring = lambda r: [(r * math.cos(turn + math.pi * i / 4), r * math.sin(turn + math.pi * i / 4)) for i in range(8)]  # noqa: E731
    m.lathe([(R - .5, 25.28), (.02, 25.5)], (0, 0), LEAD, 24)
    m.sweep([(0, 25.2), (0, 26.4), (.15, 26.45), (.15, 26.7), (-.5, 26.75)], ring(4.35), STONE, closed=True)
    for z0, z1, r, half, spring in ((26.6, 30.9, 3.55, .72, 29.2), (31.6, 33.9, 3.0, .55, 32.7)):
        w = 2 * r * math.tan(math.pi / 8)
        for i in range(8):
            f, h = Mesh(), Hole(w / 2, 2 * half, z0 + .5, spring, half)
            k.wall(f, 0, w, z0, z1, 0, [h], WALL, .5)
            f.face([(0, .5, z0), (w, .5, z0), (w, .5, z1), (0, .5, z1)], DARK)
            if not p.Detail.far:
                k.archivolt(f, h, 0, .16, .07)
            m.add(f, Matrix.Rotation(math.pi / 4 * i, 4, "Z") @ Matrix.Translation((-w / 2, -r, 0)))
    for x, y in ring(4.12):
        m.lathe([(.33, 26.7), (.25, 26.95), (.21, 30.2), (.32, 30.45), (.32, 30.6)], (x, y), STONE, 6 if p.Detail.far else 12)
    for x, y in ring(3.3):
        m.lathe([(.24, 31.6), (.18, 31.8), (.17, 33.6), (.25, 33.8)], (x, y), STONE, 5 if p.Detail.far else 10)
    m.sweep([(-.9, 30.6), (0, 30.6), (.05, 31), (.4, 31.3), (.4, 31.55), (-1.1, 31.65)], ring(4.3), STONE, closed=True)
    m.sweep([(-.6, 33.8), (0, 33.8), (.3, 34.1), (.3, 34.3), (-.5, 34.4)], ring(3.4), STONE, closed=True)
    m.lathe([(3.05, 34.3), (3.0, 34.8), (2.75, 35.6), (2.2, 36.4), (1.4, 37), (.75, 37.25)], (0, 0), STONE, 12 if p.Detail.far else 28)
    m.lathe([(.8, 37.2), (.8, 37.4), (.5, 37.45), (.5, 38.1), (.68, 38.2), (.4, 38.5), (.1, 38.8), (.16, 39), (.02, 39.6)], (0, 0), STONE, 8 if p.Detail.far else 14)
    return m


def build(define, put):
    add = g.Kit(define, put)
    spots, corners = {key: Vector((x - ORIGIN[0], y - ORIGIN[1])) for key, (x, y) in TOWERS.items()}, []
    rows = {"o": [("p",), *["c"] * 9, ("p",)], "s": [("p",), *"llll", ("p",), *"ll", ("p",), *"llll", ("p",)], "e": [("p",), *["l"] * 18, ("p",)],
            "n": [("p",), *["c"] * 8, ("p",), *["c"] * 8, ("p",), *["c"] * 8, ("p",)]}
    planes = []
    for key, (a, b, t0, t1) in LINES.items():
        a, b = Vector((a[0] - ORIGIN[0], a[1] - ORIGIN[1])), Vector((b[0] - ORIGIN[0], b[1] - ORIGIN[1]))
        d = (b - a).normalized()
        planes.append((a, d))
        s0, s1 = (spots[t0] - a).dot(d) + 5.2, (spots[t1] - a).dot(d) - 5.2
        row = rows[key]
        pavs = sum(isinstance(r, tuple) for r in row)
        w = (s1 - s0 - pavs * PAV) / (len(row) - pavs)
        o = a + d * s0
        at, x = Matrix.Translation((o.x, o.y, 0)) @ Matrix.Rotation(math.atan2(d.y, d.x), 4, "Z"), 0
        for i, r in enumerate(row):
            if isinstance(r, tuple):
                add("pabellon", pavilion, at @ shift(x))
                x += PAV
                continue
            name, make = ("columnata", colonnade) if r == "c" else ("vano", plain)
            add(name, make, at @ shift(x) @ Matrix.Diagonal((w / BAY, 1, 1, 1)))
            add("buhardilla", attic, at @ shift(x + w / 2))
            x += w
        if key == "o":
            add("portico", porch, at @ shift((s1 - s0) / 2 - 5.5))
    for i, (a, d) in enumerate(planes):  # esquinas teóricas: cortes de cada frente con el anterior
        b, e = planes[i - 1]
        corners.append(tuple(a + d * ((b - a).cross(e) / d.cross(e))))
    m = Mesh()
    m.sweep([(-.6, TOP), (-1.9, TOP + .3), (-3.6, ROOF - .1), (-3.6, ROOF + .15), (-4, ROOF + .15), (-4, ROOF)], corners, LEAD, closed=True)
    for q in BLOCKS:  # cuerpos altos del interior
        ring = [(x - ORIGIN[0], y - ORIGIN[1]) for x, y in q]
        m.sweep([(0, ROOF - .5), (0, 31.6), (.2, 31.8), (.2, 32), (-1.6, 33.6), (-1.7, 33.6)], ring, WALL, closed=True)
        m.face([(x, y, 33.6) for x, y in inset(ring, 1.7)], LEAD)
    define("tejados", m, shift())
    scene = lambda v: (v[0] + ORIGIN[0], 1000 - v[1] - ORIGIN[1])  # noqa: E731
    define("patios", c.floors([[(x - ORIGIN[0], y - ORIGIN[1]) for x, y in q] for q in YARDS]), shift())
    define("azotea", g.flat_roof(PLAN, [scene(v) for v in inset(corners, 3.8)], [[c.at_plan(v) for v in q] for q in YARDS], ROOF), shift())
    for q in YARDS:
        g.wrap(add, PLAN, [c.at_plan(v) for v in q], "vano_patio", lambda: c.court(ROOF, 5.2), 5.2)
    for v in spots.values():
        for i in range(8):
            add("torre", drum, Matrix.Translation((v.x, v.y, 0)) @ Matrix.Rotation(math.pi / 4 * i, 4, "Z") @ shift(0, -R))
        add("cupula", belfry, Matrix.Translation((v.x, v.y, 0)))
