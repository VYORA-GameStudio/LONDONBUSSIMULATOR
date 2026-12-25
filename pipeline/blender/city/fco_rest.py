"""Resto del Foreign Office: Downing Street, St James's Park y King Charles Street, con sus torres, patios y cubiertas.

Planta de Overture y alturas de LiDAR. Los niveles son los de la fachada a Whitehall (`west.py`); los vanos van simplificados
y su reparto es estimado. Marco local: el de `foreign_office`.
"""
import math
import random

from mathutils import Matrix

import goggs as g
import kit as k
import parts as p
import west as w
from kit import Hole
from mesh import Mesh
from parts import LEAD, OAK, RUSTIC, STONE, WALL, shift

PLAN = g.Plan((143.55, 192.5), (138.55, 94), w.FO)
RUNS = [((127.2, 94.4), (98.1, 95.7)), ((92, 90), (-12.2, 85.7)), ((-29, 95.1), (-30.4, 125.5)), ((-59.6, 134), (-60.4, 145.3)), ((-62.3, 145.2), (-63.9, 168.2)),
        ((-62.1, 168.3), (-62.8, 179.2)), ((-62.8, 179.2), (127, 191.4))]
RETURNS = [((98.1, 95.7), (92, 90)), ((-30.4, 125.5), (-39, 125.4)), ((-60.4, 145.3), (-62.3, 145.2)), ((-63.9, 168.2), (-62.1, 168.3))]
CURVE = ((-50.4, 126), (-59.6, 134))
PAVILION = [(-11.9, 79.4), (-29, 78.2), (-30.1, 95.1), (-13, 96.3)]
TOWER = [(-38.6, 125.4), (-49.6, 124.7), (-50.4, 136.9), (-39.4, 137.6)]
OUTER = [(127.2, 94.4), (98.1, 95.7), (92, 90), (-12.2, 85.7), (-29, 95.1), (-30.4, 125.5), (-50.4, 126), (-57, 129.8), (-59.6, 134), (-60.4, 145.3), (-62.3, 145.2), (-63.9, 168.2), (-62.8, 179.2), (127, 191.4)]
YARDS = [[(15, 113), (88, 116.5), (86, 165), (13, 161)], [(-18, 109), (0, 110), (-1, 128), (-19, 126.5)], [(101, 114.5), (117.5, 115.5), (116.5, 132.5), (100.5, 131.5)], [(100, 149), (125, 150.5), (124, 169), (98.5, 167.5)]]
ROOFS = [(20, 92, 80, 103), (-20, 91, 8, 103), (-54, 150, -4, 167), (0, 171, 36, 181), (44, 171, 118, 184), (91, 100, 97, 160), (4, 112, 10, 160), (-28, 105, -22, 126), (102, 135, 123, 147)]


def bay():
    """Vano secundario: basamento con dos ventanas y dos plantas nobles de arcos entre pilastras."""
    m, rng, wide, x = Mesh(), random.Random(81), w.BAY, w.BAY / 2
    low = [Hole(x, 1.35, 1.9, 4.75), Hole(x, 1.25, 6.7, 8.45)]
    m.wall(0, wide, -.6, 9, 0, [h.box for h in low], RUSTIC, 2.4)
    for h in low:
        m.reveal(h.box, 0, .35, STONE)
        p.window(m, x, h.box[2], h.box[3], h.w, .3, rng, 2, 2, OAK)
        m.box(h.box[0] - .2, h.box[1] + .2, -.13, .05, h.box[2] - .17, h.box[2], STONE, "b")
    p.voussoirs(m, x, 4.75, 1.35, 0, .7, 3)
    for z0, z1, lo, spring, base, cap in ((9, 16.6, 11.05, 13.9, 10.95, 15.4), (16.6, 24, 17.5, 20.4, 17.35, 21.95)):
        h = Hole(x, 1.9, lo, spring, .95)
        k.wall(m, 0, wide, z0, z1, 0, [h], WALL, .4, cell=2.4)
        k.light(m, h, .3, rng, 2, 2, OAK)
        if not p.Detail.far:
            k.archivolt(m, h, 0, .24, .09)
        for s in (.42, wide - .42):
            m.box(s - .3, s + .3, -.16, 0, base, cap, STONE, "b")
            m.box(s - .37, s + .37, -.23, 0, cap - .35, cap, STONE, "b")
    path = [(0, 0), (wide, 0)]
    for profile in ([(.16, -.6), (.16, .8), (0, .95)], [(0, 8.95), (.1, 9.1), (.1, 9.5), (.45, 9.75), (.5, 10.05), (.12, 10.1), (.12, 10.9), (0, 11)],
                    [(0, 15.4), (.1, 15.5), (.1, 15.95), (.55, 16.3), (.62, 16.6), (.12, 16.65), (.12, 17.3), (0, 17.36)],
                    [(0, 21.95), (.12, 22.1), (.12, 22.9), (.4, 23.1), (.9, 23.3), (1, 23.95), (.1, 24.05), (.1, 25.5), (.18, 25.55), (.18, 25.7), (-.3, 25.75)]):
        m.sweep(profile, path, STONE, caps=False)
    return m


def tower(size, top, high):
    """Torre italianizante de planta cuadrada; con `high`, mirador de arcos y cubierta de plomo."""
    m, rng, h = Mesh(), random.Random(82), size
    for i in range(4):
        f = Mesh()
        n = 2 if high else 3
        q = h / n
        for j in range(n):
            f.add(bay(), shift(q * j) @ Matrix.Diagonal((q / w.BAY, 1, 1, 1)))
        z0 = 25.5
        base = max(z0 + 1.6, top - 9)
        if high:
            k.string(f, [(0, 0), (h, 0)], base - .6, .25, .4)
        holes = [Hole(q * (j + .5), q * .42, base, top - 3.2, q * .21) for j in range(n)]
        k.wall(f, 0, h, z0, top - 1, 0, holes, WALL, .45, cell=2)
        for a in holes:
            k.light(f, a, .35, rng, 2, 2, OAK)
            if not p.Detail.far:
                k.archivolt(f, a, 0, .24, .1)
        for x in (.45, h - .45):
            f.box(x - .45, x + .45, -.2, 0, z0, top - 1.2, STONE, "b")
        k.cornice(f, [(0, 0), (h, 0)], top - 1.5, top, .9, STONE, 0 if p.Detail.far else .7, False, .4)
        k.balustrade(f, (0, h), .3, top + .02, 1.1, (.4, h / 2, h - .4), .3)
        m.add(f, Matrix.Translation((h / 2, h / 2, 0)) @ Matrix.Rotation(-math.pi / 2 * i, 4, "Z") @ Matrix.Translation((-h / 2, -h / 2, 0)))
    m.sweep([(0, top), (-.05, top + .6), (-h * .46, top + (4 if high else 2.4))], [(.8, .8), (h - .8, .8), (h - .8, h - .8), (.8, h - .8)], LEAD, closed=True)
    m.box(0, h, 0, h, top - .2, top + .02, LEAD, "d")
    return m


def curved(length, radius):
    m, wide = Mesh(), length / 3
    for i in range(3):
        m.add(bay(), shift(wide * i) @ Matrix.Diagonal((wide / w.BAY, 1, 1, 1)))
    m.verts = [((radius - y) * math.sin(x / radius), radius - (radius - y) * math.cos(x / radius), z) for x, y, z in m.verts]
    return m


def build(define, put):
    add = g.Kit(define, put)
    for a, b in RUNS:
        at, length = PLAN.frame(a, b)
        n = max(1, round(length / w.BAY))
        for i in range(n):
            add("vano", bay, at @ shift(length * i / n) @ Matrix.Diagonal((length / n / w.BAY, 1, 1, 1)))
    walls = Mesh()
    for a, b in RETURNS:  # resaltos cortos entre tramos
        a, b = PLAN.local(a), PLAN.local(b)
        walls.face([(a.x, a.y, -.6), (b.x, b.y, -.6), (b.x, b.y, 9), (a.x, a.y, 9)], RUSTIC)
        walls.face([(a.x, a.y, 9), (b.x, b.y, 9), (b.x, b.y, 25.7), (a.x, a.y, 25.7)], WALL)
    define("resaltos", walls, shift())
    at, chord = PLAN.frame(*CURVE)
    radius = chord / math.sqrt(2)
    define("esquina", curved(radius * math.pi / 2, radius), at @ Matrix.Rotation(-math.pi / 4, 4, "Z"))
    for name, ring, top, high in (("pabellon", PAVILION, 30, False), ("torre", TOWER, 39.4, True)):
        at, size = PLAN.frame(ring[0], ring[1])
        define(name, tower(size, top, high), at)
    for ring in YARDS:
        g.wrap(add, PLAN, ring)
    define("azotea", g.flat_roof(PLAN, OUTER, YARDS, w.TOP + .05), shift())
    define("cubiertas", g.roof_blocks(PLAN, ROOFS, w.TOP + .05, 4), shift())
