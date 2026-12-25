"""Banqueting House (Inigo Jones, 1619-1622; revestida por Soane en 1829-1830).

Órdenes, vanos y proporciones contados sobre una fotografía de la fachada; planta de Overture y altura de LiDAR.
Local: X de norte (0) a sur, Z=0 en la acera, exterior hacia -Y. El costado norte y el frente este son estimados.
"""
import math
import random

from mathutils import Matrix

import kit as k
import parts as p
from kit import Hole
from mesh import Mesh
from parts import LEAD, RUSTIC, STONE, WALL

LENGTH, DEPTH = 37.2, 21.0
BAY, FIRST = 4.7, 2.15  # ancho de vano y eje de la primera pilastra interior
BASE, LOW, MID, UP, TOP, RAIL = 3.05, 10.15, 11.6, 18.6, 20.0, 22.3
SUPPORTS = [FIRST + BAY * i for i in range(8)]
COLUMNS = (2, 3, 4, 5)  # medias columnas en los tres vanos centrales; el resto, pilastras
W = .92


def ionic(m, x, y, z, w, d, coils=17):
    """Capitel jónico de volutas en ángulo, como los de Scamozzi que siguió Jones. `z` es su coronación."""
    a, b, h = x - w / 2, x + w / 2, .55
    m.sweep([(0, z - h), (.05, z - h + .03), (.05, z - h + .07), (0, z - h + .1), (.04, z - .3), (.1, z - .2), (.1, z - .1), (.15, z - .08), (.15, z), (-.05, z)],
            [(a, y + d), (a, y), (b, y), (b, y + d)], STONE, caps=False)
    if p.Detail.far:
        return
    for s in (-1, 1):
        cx, cz = x + s * (w / 2 + .05), z - .38
        out = (s * .8, -.6)
        turns = [(.29 - .0165 * i, math.pi / 2 - i * .62) for i in range(coils)]
        m.tube([(cx + out[0] * r * math.cos(t), y - .13 - out[1] * r * math.cos(t), cz + r * math.sin(t)) for r, t in turns], lambda t: .06 - .025 * t, STONE, 6 if coils > 12 else 5)
        p.blob(m, (cx, y - .15, cz), .07, 1, 7)
    for i in range(3):  # ovas del equino
        p.blob(m, (x + (i - 1) * w * .2, y - .05, z - .27), .055, 1.2, 6)


def ionic_pilaster(m, x):
    y, z0, z1 = -.2, BASE, LOW
    plan = [(x - W / 2, .05), (x - W / 2, y), (x + W / 2, y), (x + W / 2, .05)]
    m.sweep([(.12, z0), (.12, z0 + .16), (.1, z0 + .2), (.12, z0 + .28), (.05, z0 + .35), (.07, z0 + .44), (0, z0 + .5), (0, z1 - .5)], plan, STONE, caps=False)
    ionic(m, x, y, z1, W, .25)


def ionic_column(m, x):
    r, y, z0, z1, seg = .47, -.22, BASE, LOW, 10 if p.Detail.far else 28
    m.box(x - r * 1.36, x + r * 1.36, y - r * 1.36, .05, z0, z0 + .16, STONE, "db")
    b = z0 + .16
    base = [(1.34, 0), (1.38, .05), (1.34, .12), (1.2, .15), (1.1, .2), (1.18, .28), (1.22, .33), (1.05, .4), (1, .5)]
    m.lathe([(r * q, b + h) for q, h in base] + [(r * (1 - .13 * t ** 1.8), b + .5 + (z1 - b - 1) * t) for t in (.15, .35, .55, .75, .9, 1)], (x, y), STONE, seg)
    ionic(m, x, y - r * .8, z1, r * 1.7, .6)


def breaks(proj_pilaster, proj_column):
    """Planta del entablamento: resalta sobre cada soporte y dobla las esquinas."""
    e, h = .0, W / 2 + .08
    spans = [(-.2, FIRST + h, proj_pilaster)]
    spans += [(x - h, x + h, proj_column if i in COLUMNS else proj_pilaster) for i, x in enumerate(SUPPORTS) if 0 < i < 7]
    spans += [(SUPPORTS[7] - h, LENGTH + .2, proj_pilaster)]
    path = [(-.2, DEPTH), (-.2, -spans[0][2])]
    for i, (a, b, d) in enumerate(spans):
        path += [(a, -d)] * (i > 0) + [(b, -d)] * (i < 7)
        if i < 7:
            path += [(b, -e), (spans[i + 1][0], -e)]
    return path + [(LENGTH + .2, -spans[-1][2]), (LENGTH + .2, DEPTH)]


def lattice(m, h, y, rng, rows):
    """Guillotina de cristales pequeños, blanca, como en la fotografía."""
    k.light(m, h, y, rng, 5, rows)


def ground(m, rng):
    """Basamento almohadillado con ventanas bajas de dintel adovelado; avanza en los tres vanos centrales."""
    mid0, mid1 = SUPPORTS[2] - .75, SUPPORTS[5] + .75
    for x0, x1, y, bays in ((-.35, mid0, -.42, (0, 1)), (mid0, mid1, -.95, (2, 3, 4)), (mid1, LENGTH + .35, -.42, (5, 6))):
        holes = [Hole(SUPPORTS[i] + BAY / 2, 1.25, .75, 1.75) for i in bays]
        k.wall(m, x0, x1, 0, 2.55, y, holes, RUSTIC, .45, course=.42, joint=.045)
        for h in holes:
            k.light(m, h, y + .35, rng, 5, 3)
            p.voussoirs(m, h.x, 1.75, 1.25, y, .78, 5)
    ring = [(-.35, DEPTH), (-.35, -.42), (mid0, -.42), (mid0, -.95), (mid1, -.95), (mid1, -.42), (LENGTH + .35, -.42), (LENGTH + .35, DEPTH)]
    m.sweep([(0, 2.5), (.05, 2.55), (.08, 2.68), (.02, 2.75), (.02, BASE - .1), (.08, BASE - .06), (.08, BASE), (-1.4, BASE + .02)], ring, STONE, caps=False)
    for x, s in ((mid0, 1), (mid1, -1)):
        q = [(x, -.42, 0), (x, -.95, 0), (x, -.95, 2.55), (x, -.42, 2.55)]
        m.face(q if s > 0 else q[::-1], RUSTIC)


def main_floor(m, rng):
    holes = [Hole(SUPPORTS[i] + BAY / 2, 1.5, 4.5, 7.65) for i in range(7)]
    k.wall(m, 0, LENGTH, BASE, LOW, 0, holes, WALL, .42, course=.47, joint=.022)
    for i, h in enumerate(holes):
        lattice(m, h, .3, rng, 9)
        k.architrave(m, h, -.02, .24, .1, .06)
        a, b = h.x - 1.12, h.x + 1.12
        m.box(a, b, -.1, .02, 7.92, 8.2, STONE, "b")
        for s in (-1, 1):  # jambas exteriores
            c = h.x + s * .98
            m.box(c - .11, c + .11, -.09, .02, 4.4, 7.95, STONE, "b")
        frontispiece(m, h.x, 8.2, 2.35, i % 2 == 0)
        if i in (2, 3, 4):  # antepecho de balaustres bajo los tres vanos centrales
            m.box(a - .22, b + .22, -.62, .02, 4.2, 4.42, STONE, "b")
            m.box(a - .2, b + .2, -.6, .02, BASE, BASE + .2, STONE, "bd")
            for c in (a - .02, b + .02):
                m.box(c - .18, c + .18, -.56, .02, BASE + .2, 4.2, STONE, "bdt")
            for j in range(6):
                p.baluster(m, a + .36 + (b - a - .72) * j / 5, -.4, BASE + .2, 4.2, 7)
        else:
            m.box(a - .15, b + .15, -.16, .02, BASE + .02, 4.25, STONE, "bd")
            m.box(a - .2, b + .2, -.24, .02, 4.25, 4.42, STONE, "b")


def frontispiece(m, x, z, width, curved):
    """Frontón sin clave, triangular o rebajado, con su cornisa."""
    h = width / 2
    m.sweep([(0, z), (.05, z + .02), (.1, z + .1), (.24, z + .13), (.24, z + .22), (0, z + .24)], [(x - h, .02), (x - h, -.1), (x + h, -.1), (x + h, .02)], STONE)
    w, rise, n = h + .24, .62 if curved else .66, (4 if p.Detail.far else 12) if curved else 2
    line = [(x - w + 2 * w * i / n, z + .22 + rise * ((1 - (2 * i / n - 1) ** 2) ** .75 if curved else 1 - abs(2 * i / n - 1))) for i in range(n + 1)]
    m.face([(a, -.1, c) for a, c in line], STONE)
    for (ax, az), (bx, bz) in zip(line, line[1:]):
        steps = ((-.1, -.02), (-.3, .02), (-.34, .16), (.02, .2))
        for (y0, d0), (y1, d1) in zip(steps, steps[1:]):
            m.face([(ax, y0, az + d0), (bx, y0, bz + d0), (bx, y1, bz + d1), (ax, y1, az + d1)], STONE)


def upper_floor(m, rng):
    z0 = MID
    holes = [Hole(SUPPORTS[i] + BAY / 2, 1.5, 13.2, 16.0) for i in range(7)]
    k.wall(m, 0, LENGTH, z0, UP, 0, holes, WALL, .42, course=.47, joint=.022)
    for h in holes:
        lattice(m, h, .3, rng, 8)
        k.architrave(m, h, -.02, .26, .1, .12)
        m.box(h.x - 1.1, h.x + 1.1, -.12, .02, 16.24, 16.52, STONE, "b")
        k.hood(m, h.x, 2.5, 16.5, -.04, .42, False)
        for s in (-1, 1):
            k.console(m, h.x + s * 1.12, 16.52, -.02, .85, .3, STONE, .2)
        for s in (-1, 1):  # dos festones por vano, con máscara en medio
            p.garland(m, (h.x + s * .26, UP - .3), (h.x + s * 1.72, UP - .3), .26, -.03, rng, .125)
        mask(m, h.x, UP - .42)


def mask(m, x, z):
    if p.Detail.far:
        m.box(x - .15, x + .15, -.12, 0, z - .2, z + .2, STONE, "b")
        return
    p.blob(m, (x, -.1, z), .16, 1.35, 10)
    p.blob(m, (x, -.24, z - .02), .045, 1.6, 6)
    for s in (-1, 1):
        p.blob(m, (x + s * .07, -.22, z + .07), .035, .7, 6)
        m.tube([(x + s * .03, -.12, z + .24), (x + s * .18, -.1, z + .14), (x + s * .2, -.06, z - .16)], .04, STONE, 5)


def flank(m, left, rng):
    """Costado de piedra lisa (tapado en parte por las casas vecinas)."""
    f = Mesh()
    a, b = (-DEPTH, 0) if left else (0, DEPTH)
    for z0, z1, mat, course in ((0, 2.55, RUSTIC, .42), (BASE, LOW, WALL, .47), (MID, UP, WALL, .47)):
        k.wall(f, a, b, z0, z1, -.35 if z0 == 0 else 0, [], mat, course=course, joint=.03)
    m.add(f, k.side(LENGTH, left))


def back(m, rng):
    """Frente este: mismos niveles y vanos, sin orden. Estimado."""
    f = Mesh()
    xs = [SUPPORTS[i] + BAY / 2 for i in range(7)]
    f.wall(0, LENGTH, 0, BASE, 0, [], WALL, 3)
    for z0, z1, lo, hi in ((BASE, LOW, 4.5, 7.65), (MID, UP, 13.2, 16)):
        holes = [Hole(x, 1.5, lo, hi) for x in xs]
        k.wall(f, 0, LENGTH, z0, z1, 0, holes, WALL, .42, cell=3)
        for h in holes:
            k.light(f, h, .3, rng, 3, 4)
            k.architrave(f, h, 0, .22, .08)
    for z0, z1 in ((LOW, MID), (UP, TOP)):
        k.cornice(f, [(-.2, 0), (LENGTH + .2, 0)], z0, z1, .6, brackets=0)
    k.balustrade(f, (0, LENGTH), .25, TOP + .55, RAIL - TOP - .55, SUPPORTS, .4)
    f.box(0, LENGTH, .05, .5, TOP - .1, TOP + .55, STONE, "bd")
    m.add(f, p.shift(LENGTH, DEPTH) @ Matrix.Rotation(math.pi, 4, "Z"))


def front():
    m, rng = Mesh(), random.Random(1619)
    ground(m, rng)
    main_floor(m, rng)
    upper_floor(m, rng)
    for i, x in [(None, .55), *enumerate(SUPPORTS), (None, LENGTH - .55)]:
        if i in COLUMNS:
            ionic_column(m, x)
            m.box(x - W / 2 - .12, x + W / 2 + .12, -.75, .02, MID - .02, MID + .12, STONE, "bd")
            p.column(m, x, -.2, MID + .1, UP, .41, 24)
        else:
            ionic_pilaster(m, x)
            p.pilaster(m, x, .84, -.16, .2, MID, UP, 1.0)
    k.cornice(m, breaks(.24, .72), LOW, MID, .58, brackets=.0, dentils=True, frieze=.46)
    k.cornice(m, breaks(.2, .68), UP, TOP, .62, brackets=.36, dentils=False, frieze=.46)
    for left in (True, False):
        flank(m, left, rng)
    # ático: plinto continuo, pedestales sobre cada soporte y balaustres
    m.sweep([(0, TOP), (.04, TOP + .02), (.04, TOP + .5), (-.5, TOP + .52)], [(0, DEPTH), (0, 0), (LENGTH, 0), (LENGTH, DEPTH)], STONE, caps=False)
    marks = [.8, *SUPPORTS[1:7], LENGTH - .8]
    k.balustrade(m, (0, LENGTH), .3, TOP + .5, RAIL - TOP - .5, marks, .3, pier=.7)
    for x in (1.35, LENGTH - 1.35):
        m.box(x - 1.35, x + 1.35, .1, .5, TOP + .5, RAIL + .03, STONE, "d")
    for left in (True, False):
        f = Mesh()
        a = -DEPTH if left else 0
        k.balustrade(f, (a, a + DEPTH), .3, TOP + .5, RAIL - TOP - .5, [a + 4.2 * i for i in range(1, 5)], .36, pier=.6)
        m.add(f, k.side(LENGTH, left))
    # cubierta de plomo a cuatro aguas, 26 m en la cumbrera según el LiDAR
    m.sweep([(-.5, TOP + .5), (-9.2, 25.6), (-10.4, 25.8)], [(0, 0), (LENGTH, 0), (LENGTH, DEPTH), (0, DEPTH)], LEAD, closed=True, caps=False)
    for i in COLUMNS:  # mástiles inclinados sobre los pedestales centrales
        x = SUPPORTS[i]
        m.tube([(x, .1, RAIL - .1), (x, -3.6, RAIL + 3.1)], .05, "blanco", 6)
        p.blob(m, (x, -3.65, RAIL + 3.12), .09, 1, 7)
    x = SUPPORTS[5]
    m.lathe([(.07, RAIL), (.05, RAIL + 5.4), (.01, RAIL + 5.5)], (x, .3), "blanco", 8)
    back(m, rng)
    return m


def annexe(w=4.85, d=15.9, top=19.2):
    """Cuerpo norte de la escalera (Wyatt, 1798), retranqueado, con la puerta. Composición estimada."""
    m, rng = Mesh(), random.Random(1798)
    x = w / 2
    door = Hole(x, 1.5, .15, 2.45)
    k.wall(m, 0, w, 0, 2.95, 0, [door], RUSTIC, .4, course=.42, joint=.045)
    k.door(m, door, .25, rng, "puerta", (2, 3), False)
    p.voussoirs(m, x, 2.45, 1.5, 0, .55, 5)
    m.box(x - 1.1, x + 1.1, -.7, 0, 0, .15, STONE, "bd")
    for z0, z1, lo, hi in ((BASE, LOW, 4.6, 7.4), (MID, 17.9, 13.2, 15.7)):
        h = Hole(x, 1.3, lo, hi)
        k.wall(m, 0, w, z0, z1, 0, [h], WALL, .4, course=.47, joint=.022)
        k.light(m, h, .28, rng, 4, 7)
        k.architrave(m, h, 0, .22, .09)
        k.hood(m, x, 2.2, hi + .3, 0, .34)
    m.box(0, w, -.1, .1, 2.9, BASE, STONE, "bd")
    f = Mesh()
    for z0, z1 in ((0, BASE), (BASE, LOW), (MID, 17.9)):
        holes = [Hole(-d + d * (i + .5) / 3, 1.3, z0 + 1.5, z0 + 4.2) for i in range(3)] if z0 else []
        k.wall(f, -d, 0, z0, z1, 0, holes, WALL, .4, cell=2.5)
        for h in holes:
            k.light(f, h, .28, rng, 4, 6)
            k.architrave(f, h, 0, .22, .09)
    m.add(f, k.side(w, True))
    path = [(0, d), (0, 0), (w, 0)]
    k.cornice(m, path, LOW, MID, .5, brackets=0, dentils=True)
    k.cornice(m, path, 17.9, top, .55, brackets=.36)
    m.sweep([(0, top), (0, top + .9), (.06, top + .92), (.06, top + 1.05), (-.4, top + 1.07)], path, STONE, caps=False)
    m.face([(0, d, top + .2), (0, 0, top + .2), (w, 0, top + .2), (w, d, top + .2)], LEAD)
    m.face([(w, d, 0), (0, d, 0), (0, d, top + 1), (w, d, top + 1)], WALL)
    return m
