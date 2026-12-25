"""Iglesia de St Margaret, Westminster (1486-1523; torre y piedra de Portland de John James, 1734-1738).

Marco: X hacia el este por el eje de la nave desde el porche oeste, Y hacia el norte y Z=0 en la calle.
Planta de Overture y alturas de LiDAR; número de vanos, molduras y tracería son estimados.
"""
import math

from mathutils import Matrix

import gothic as g
from abbey import crenel, extrude_x, face
from mesh import Mesh
from parts import DARK, STONE, WALL

LEAD = "plomo"
WEST, EAST, HALF = 3.6, 45.2, 10.4  # nave con sus laterales
VESSEL, TOP = 4.15, 14.6  # semiancho y antepecho de la nave central
TOWER, SIDE = (5.8, 14.2), 4.0  # centro y semiancho de la torre


def window(m, c, half, z0, spring, rise, y, x0, x1, top, lights, transoms=()):
    """Ventana perpendicular con guardapolvo."""
    g.tracery(m, c, half, z0, spring, rise, y, x0, x1, top, lights, transoms, .42, WALL)
    if not g.far():
        m.tube([(x, y - .06, z) for x, z in g.pointed(c, half + .22, spring, rise + .2, 7)], .09, STONE, 4)
        for s in (-1, 1):
            m.box(c + s * (half + .22) - .14, c + s * (half + .22) + .14, y - .2, y, spring - .2, spring, STONE, "b")


def buttress(m, x, z1, d=1.3, w=.8):
    for a, b, e in ((-2, z1 * .55, d), (z1 * .55, z1, d * .62)):
        extrude_x(m, x, w, [(-e, a), (0, a), (0, b + e * .8), (-e, b)], WALL)


def aisle_bay(w):
    """Tramo lateral: gran ventana de cuatro luces, estribo y almenas."""
    m = Mesh()
    m.wall(0, w, -2, 2.4, 0, [], WALL, 2)
    window(m, w / 2, w * .34, 2.4, 6.1, 1.5, 0, 0, w, 8.6, 4, (4.4,))
    m.sweep([(.24, -2), (.24, .7), (.1, 1), (0, 1.05)], [(0, 0), (w, 0)], STONE, caps=False)
    m.sweep([(0, 2.1), (.14, 2.2), (.14, 2.32), (0, 2.4)], [(0, 0), (w, 0)], STONE, caps=False)
    crenel(m, 0, w, 8.6, 0, 3, 1.3, .32)
    buttress(m, 0, 8.0)
    return m


def nave_bay(w):
    m = Mesh()
    window(m, w / 2, w * .32, 10.2, 12.0, 1.1, 0, 0, w, 13.6, 3)
    m.wall(0, w, 8.4, 10.2, 0, [], WALL, 2)
    crenel(m, 0, w, 13.6, 0, 3, 1.2, .32)
    return m


def tower_face():
    """Una cara de la torre: ventana baja, reloj de sol azul y gran hueco de campanas."""
    m, a = Mesh(), SIDE
    m.wall(-a, a, -2, 3.2, 0, [], WALL, 2)
    window(m, 0, 1.25, 3.2, 7.2, 1.5, 0, -a, a, 10.8, 3, (5.2,))
    m.wall(-a, a, 10.8, 20.2, 0, [], WALL, 2)
    window(m, 0, 1.8, 20.2, 25.0, 2.0, 0, -a, a, 29.6, 4, (22.6,))
    if not g.far():
        for i in range(10):  # lamas
            m.box(-1.75, 1.75, .3, .42, 20.5 + .55 * i, 20.62 + .55 * i, LEAD, "b")
    m.box(-1.3, 1.3, -.1, 0, 14.0, 16.6, STONE, "b")
    m.box(-1.15, 1.15, -.13, -.1, 14.15, 16.45, "azul_prusia", "b")
    if not g.far():
        for i in range(9):  # líneas horarias y gnomon
            q = math.pi * (i + .5) / 9
            c, s = math.cos(q), math.sin(q)
            k = min(1.05 / max(abs(c), 1e-6), 1.95 / s)
            m.tube([(.3 * c, -.14, 16.2 - .3 * s), (k * c, -.14, 16.2 - k * s)], .022, "dorado", 3)
        m.tube([(0, -.13, 16.2), (0, -.75, 15.2)], .03, "dorado", 4)
    for z in (1.0, 10.4, 19.0, 29.3):
        m.sweep([(0, z), (.2, z + .1), (.24, z + .3), (0, z + .45)], [(-a, 0), (a, 0)], STONE, caps=False)
    crenel(m, -a, a, 29.8, 0, 5, 1.8, .35)
    return m


def tower_corner():
    """Torrecilla ochavada de esquina con pináculo de cardinas."""
    m = Mesh()
    prof = [(.95, -2), (.95, .9), (.8, 1.2)]
    for z in (10.4, 19.0, 29.3):
        prof += [(.8, z), (.98, z + .1), (.98, z + .35), (.8, z + .5)]
    g.octa(m, 0, 0, [*prof, (.8, 32.2), (.98, 32.4), (.98, 32.7), (.7, 32.8)], WALL)
    g.spirelet(m, 0, 0, 32.8, 3.4, .66, rows=4)
    if not g.far():
        g.around(m, 0, 0, .8, lambda f, i: [g.strips(f, -.28, .28, a, b, 0, 1) for a, b in ((1.6, 10), (11.2, 18.6), (19.8, 28.9))] and None)
    return m


def end(east):
    """Hastial de la nave central con ventana de cinco luces y almenas escalonadas."""
    m, w = Mesh(), 2 * VESSEL
    m.wall(0, w, -2, 3, 0, [], WALL, 2)
    window(m, w / 2, 2.7, 6.2 if not east else 3, 9.4, 2.4, 0, 0, w, 13.6, 5, (6.4,) if east else ())
    if not east:
        m.wall(0, w, 3, 6.2, 0, [], WALL, 2)
    crenel(m, 0, w, 13.6, 0, 5, 1.2, .32)
    for x in (0, w):
        g.octa(m, x, .1, [(.7, -2), (.6, 1), (.6, 15.2), (.75, 15.4), (.75, 15.7), (.5, 15.8)], WALL)
        g.spirelet(m, x, .1, 15.8, 2.2, .48, rows=3)
    return m


def aisle_end(w):
    m = Mesh()
    m.wall(0, w, -2, 2.4, 0, [], WALL, 2)
    window(m, w / 2, w * .28, 2.4, 6.1, 1.5, 0, 0, w, 8.6, 3, (4.4,))
    crenel(m, 0, w, 8.6, 0, 4, 1.3, .32)
    return m


def porch():
    """Porche oeste, de tres arcos y antepecho calado (J. L. Pearson, 1891)."""
    m, w = Mesh(), 8.3
    n = w / 3
    for i in range(3):
        c = n * (i + .5)
        window(m, c, .95, 0 if i == 1 else 1.6, 2.7, .9, 0, n * i, n * (i + 1), 4.4, 2)
        if i != 1:
            m.wall(n * i, n * (i + 1), -2, 1.6, 0, [], WALL, 2)
        else:
            m.box(c - .95, c + .95, .2, .3, 0, 2.7, "roble", "b")
            for s in (-1, 1):
                m.wall(*sorted((c + s * .95, c + s * n / 2)), -2, 0, 0, [], WALL, 2)
    g.parapet(m, 0, w, 4.5, 0, 6, 1.0)
    for x in (0, n, 2 * n, w):
        m.box(x - .28, x + .28, -.5, 0, -2, 4.7, WALL, "bd")
        g.spirelet(m, x, -.2, 4.7, 1.9, .3, rows=3)
    return m


def bodies():
    m = Mesh()
    g.prism(m, [(WEST + .5, -HALF + .5), (EAST - .5, -HALF + .5), (EAST - .5, HALF - .5), (WEST + .5, HALF - .5)], -2, 8.9, WALL, LEAD)
    g.prism(m, [(WEST + .5, -VESSEL + .5), (47.2, -VESSEL + .5), (47.2, VESSEL - .5), (WEST + .5, VESSEL - .5)], 0, 13.8, WALL, LEAD)
    g.roof(m, (WEST + .4, 0), (47.7, 0), VESSEL - .35, 13.8, 14.9, LEAD, (False, False), False)
    g.prism(m, [(.3, -VESSEL + .3), (WEST, -VESSEL + .3), (WEST, VESSEL - .3), (.3, VESSEL - .3)], 3.4, 4.7, WALL, LEAD)
    for p, r in (((.1, -VESSEL), (WEST, -VESSEL)), ((WEST, VESSEL), (.1, VESSEL))):  # costados del porche
        f, w = Mesh(), WEST - .1
        f.wall(0, w, -2, 1.6, 0, [], WALL, 2)
        window(f, w / 2, .95, 1.6, 2.7, .9, 0, 0, w, 4.4, 2)
        g.parapet(f, 0, w, 4.5, 0, 3, 1.0)
        m.add(f, face(p, r))
    for x in (WEST, EAST):  # machones de esquina
        for y in (-HALF, HALF):
            m.box(x - .55, x + .55, y - .55, y + .55, -2, 10.3, WALL, "d")
            m.box(x - .65, x + .65, y - .65, y + .65, 10.3, 10.5, STONE)
    # torre: cubierta baja de plomo y asta
    x, y = TOWER
    a = SIDE - .8
    q = [(x - a, y - a), (x + a, y - a), (x + a, y + a), (x - a, y + a)]
    g.prism(m, q, 0, 30, DARK, LEAD)
    for (ax, ay), (bx, by) in zip(q, q[1:] + q[:1]):
        m.face([(ax, ay, 30), (bx, by, 30), (x, y, 33.4)], LEAD)
    m.lathe([(.07, 33), (.05, 40.6), (.12, 40.7), (.12, 40.9), (.01, 41)], (x, y), STONE, 6)
    # sacristía sureste, baja
    s = [(33.1, -15.8), (43.2, -15.8), (43.2, -HALF), (33.1, -HALF)]
    for p, r in zip(s, s[1:] + s[:1]):
        if p[1] == r[1] == -HALF:
            continue
        f, w = Mesh(), math.dist(p, r)
        n = max(1, round(w / 3.3))
        for i in range(n):
            window(f, w * (i + .5) / n, .85, 1.4, 2.9, .5, 0, w * i / n, w * (i + 1) / n, 4.6, 2)
        f.wall(0, w, -2, 1.4, 0, [], WALL, 2)
        crenel(f, 0, w, 4.6, 0, 2 * n, 1.0, .3)
        m.add(f, face(p, r))
    m.face([(x, y, 4.8) for x, y in s], LEAD)
    return m


def build(define, put):
    n = 10
    step = (EAST - WEST) / n
    north, south = face((EAST, HALF), (WEST, HALF)), face((WEST, -HALF), (EAST, -HALF))
    for i in range(8):  # los dos últimos tramos del norte los ocupa la torre
        q = north @ Matrix.Translation((step * i, 0, 0))
        define("lateral", aisle_bay(step), q) if i == 0 else put("lateral", q)
    for i in range(n):
        put("lateral", south @ Matrix.Translation((step * i, 0, 0)))
    high = [face((47.9, VESSEL), (WEST, VESSEL)), face((WEST, -VESSEL), (47.9, -VESSEL))]
    step = (47.9 - WEST) / n
    for j, q in enumerate(high):
        for i in range(n):
            r = q @ Matrix.Translation((step * i, 0, 0))
            define("central", nave_bay(step), r) if i == j == 0 else put("central", r)
    define("oeste", end(False), face((WEST, VESSEL), (WEST, -VESSEL)))
    define("este", end(True), face((47.9, -VESSEL), (47.9, VESSEL)))
    w = HALF - VESSEL
    define("testero", aisle_end(w), face((EAST, -HALF), (EAST, -VESSEL)))
    put("testero", face((EAST, VESSEL), (EAST, HALF)))
    put("testero", face((WEST, -VESSEL), (WEST, -HALF)))
    put("testero", face((WEST, HALF), (WEST, VESSEL)))
    define("porche", porch(), face((.1, VESSEL), (.1, -VESSEL)))
    core = Matrix.Translation((*TOWER, 0))
    for i in range(4):
        q = core @ Matrix.Rotation(math.pi / 2 * i, 4, "Z")
        f, c = q @ Matrix.Translation((0, -SIDE, 0)), q @ Matrix.Translation((SIDE - .1, .1 - SIDE, 0))
        if i == 0:
            define("torre", tower_face(), f)
            define("torrecilla", tower_corner(), c)
        else:
            put("torre", f)
            put("torrecilla", c)
    define("cuerpos", bodies(), Matrix())
