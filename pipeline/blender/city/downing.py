"""Números 10, 11 y 12 de Downing Street, con la casa trasera del n.º 10 y la verja de Whitehall.

Planta de Overture y volúmenes de LiDAR. Fichas de Historic England: el 10, tres plantas, sótano y mansarda con buhardillas, cinco ventanas de
ancho; el 12, de R. Erith (1960-63), ladrillo rojo y pizarra. Los ladrillos del 10 y el 11 están pintados de negro. La puerta del 10 cae donde
los datos marcan la entrada. Estimado: vanos del 11 y del 12, fachadas al jardín, alturas de planta y dibujo de la verja.
Local: X hacia el este (igual que la escena), -Y hacia la calle, Z=0 en la acera del n.º 10.
"""
import math
import random

from mathutils import Matrix

import houses
import kit as k
import parts as p
from kit import SLATE, Hole
from mesh import Mesh
from parts import IRON, LEAD, STONE, shift

BLACK, RED, WHITE, PAINT = "ladrillo_negro", "ladrillo_rojo", k.WHITE, "negro"
FLOORS = ((0, 3.9, .95, 3.05), (3.9, 7.9, 4.55, 7.0), (7.9, 11.1, 8.4, 10.15))
EAVES, TOP = 11.1, 12.1
BAY = 3.2


def trim(m, w, mat):
    """Zócalo, imposta, cornisa y antepecho comunes a todos los frentes."""
    m.box(0, w, -.06, .02, -3.2, .3, STONE if mat == RED else mat, "bd")
    m.box(0, w, -.05, .01, 3.82, 4.02, STONE if mat == RED else mat, "b")
    if p.Detail.far:
        m.box(0, w, -.2, .02, EAVES - .3, EAVES, STONE, "b")
    else:
        k.cornice(m, [(0, 0), (w, 0)], EAVES - .45, EAVES + .05, .26, STONE, 0, False, .3)
    m.box(0, w, .02, .37, EAVES, TOP, mat, "d")
    m.box(0, w, -.05, .43, TOP, TOP + .12, STONE, "d")


def flat_arch(m, h, mat):
    if p.Detail.far:
        return
    n = 9
    for j in range(n):
        lo, hi = [h.x + h.w * (q / n - .5) for q in (j, j + 1)], [h.x + h.w * 1.3 * (q / n - .5) for q in (j, j + 1)]
        m.polygon([(lo[0] + .005, h.box[3]), (lo[1] - .005, h.box[3]), (hi[1] - .005, h.box[3] + .32), (hi[0] + .005, h.box[3] + .32)], -.012, .01, mat)


def floors(m, w, xs, mat, rng, width=1.15, skip=()):
    for i, (z0, z1, lo, hi) in enumerate(FLOORS):
        holes = [Hole(x, width, lo, hi) for j, x in enumerate(xs) if (i, j) not in skip]
        extra = [Hole(xs[j], 1.25, .16, 2.55, .625) for f, j in skip if f == i]
        k.wall(m, 0, w, z0 if i else -.6, z1, 0, holes + extra, mat, .16, WHITE)
        for h in holes:
            k.light(m, h, .1, rng, 3, 4)
            flat_arch(m, h, mat)
            m.box(h.box[0] - .07, h.box[1] + .07, -.08, .12, h.z0 - .11, h.z0, STONE, "b")


def bay(mat):
    m = Mesh()
    floors(m, BAY, [BAY / 2], mat, random.Random(12 if mat == RED else 10))
    trim(m, BAY, mat)
    return m


def crown(m, x, y, z, s=1.0):
    m.lathe([(.07 * s, z), (.085 * s, z + .05 * s), (.07 * s, z + .1 * s)], (x, y), "dorado", 8)
    for i in range(3):
        a = math.pi * i / 3
        m.tube([(x + .08 * s * math.cos(a + q) * math.cos(t), y + .08 * s * math.sin(a + q) * math.cos(t), z + .1 * s + .12 * s * math.sin(t)) for q, t in ((0, 0), (0, .8), (0, 1.57))], .012 * s, "dorado", 4)
    p.blob(m, (x, y, z + .25 * s), .03 * s, mat="dorado")


def overthrow(m, x, w, y):
    """Arco de hierro de doble voluta sobre la entrada, con farol y corona."""
    a, b = x - w / 2, x + w / 2
    for q in (a, b):
        m.lathe([(.05, .1), (.045, 1.5), (.07, 1.55), (.01, 1.75)], (q, y), IRON, 8)
        m.tube([(q, y, 1.45), (q, y, 2.15), (q + (x - q) * .12, y, 2.5)], .028, IRON, 6)
        if not p.Detail.far:
            s = 1 if q < x else -1
            m.tube([(q + s * (.2 + .17 * (1 - t / 14) * math.cos(t * .75)), y, 2.42 + .17 * (1 - t / 14) * math.sin(t * .75)) for t in range(13)], .016, IRON, 5)
    m.tube([(x - w / 2 * math.cos(math.pi * i / 10) * .94, y, 2.45 + .42 * math.sin(math.pi * i / 10)) for i in range(11)], .028, IRON, 6)
    m.lathe([(.05, 2.86), (.11, 2.93)], (x, y), IRON, 4 if p.Detail.far else 8, flat=True)
    m.lathe([(.12, 2.93), (.19, 3.33)], (x, y), "cristal_farola", 4 if p.Detail.far else 8, flat=True)
    m.lathe([(.22, 3.33), (.2, 3.38), (.07, 3.5), (.05, 3.56)], (x, y), IRON, 4 if p.Detail.far else 8, flat=True)
    if not p.Detail.far:
        crown(m, x, y, 3.56)


def entrance(m, h, number, rng):
    """Puerta negra de seis cuarterones con montante en abanico, marco claro, guardapolvo sobre ménsulas y peldaño de piedra."""
    k.door(m, h, .12, rng, PAINT, (2, 3))
    a, b, c, d = h.box
    for q in (a - .17, b):
        m.box(q, q + .17, -.07, .02, .1, 2.6, WHITE, "bd")
    k.archivolt(m, h, 0, .17, .06, False, WHITE, False)
    k.hood(m, h.x, h.w + .95, d + .3, 0, .42, True, WHITE)
    m.box(h.x - .95, h.x + .95, -.95, .15, -.6, .15, STONE, "bd")
    if not p.Detail.far:
        houses.text(m, str(number), h.x, .1, 1.93, .17, "blanco")
        m.box(h.x - .2, h.x + .2, .09, .12, 1.02, 1.1, "dorado", "b")  # buzón
        p.blob(m, (h.x, .08, 1.6), .055, mat=IRON)  # llamador
        m.tube([(h.x - .06, .07, 1.57), (h.x - .05, .05, 1.47), (h.x + .05, .05, 1.47), (h.x + .06, .07, 1.57)], .01, IRON, 5)


def front(w, n, door, number, gaps):
    """Frente a la calle con su puerta en el vano `door` y verja de foso con los tramos `gaps`."""
    m, rng = Mesh(), random.Random(number)
    xs = houses.even(w, n)
    floors(m, w, xs, BLACK, rng, 1.2 if w / n > 3 else 1.08, {(0, door)})
    trim(m, w, BLACK)
    entrance(m, Hole(xs[door], 1.25, .16, 2.55, .625), number, rng)
    x = xs[door]
    if number == 10:
        overthrow(m, x, 1.9, -.95)
    else:
        for q in (x - .95, x + .95):
            m.lathe([(.045, .1), (.04, 1.5), (.065, 1.55), (.01, 1.72)], (q, -.95), IRON, 8)
    for a, b in ((.05, x - .95), (x + .95, w - .05)):
        k.railing(m, a, b, -.95, .1, 1.15, .13, False)
        m.box(a, b, -1.02, -.88, -.4, .1, STONE, "bd")
        m.box(a, b, -.88, 0, .02, .04, p.DARK, "bdfrl")
    for q in (x - .95, x + .95):
        for i in range(8):
            y = -.95 + .95 * i / 8
            m.box(q - .012, q + .012, y - .012, y + .012, .1, 1.2, IRON, "d")
        m.box(q - .02, q + .02, -.95, 0, 1.06, 1.1, IRON)
    for x in xs[::2] if number == 10 else (xs[0], xs[2], xs[4]):
        k.dormer(m, x, 1.0, TOP + .55, 1.25, 1.6, rng, 2.2, "plano", face=WHITE, cols=2)
    return m


def roof(m, x0, x1, y0, y1, rise=4.3, run=1.9, base=TOP):
    """Mansarda de pizarra a cuatro aguas con azotea de plomo."""
    e = .4
    plan = [(x0 + e, y0 + e), (x1 - e, y0 + e), (x1 - e, y1 - e), (x0 + e, y1 - e)]
    m.sweep([(0, base - .9), (0, base - .35), (-run, base + rise)], plan, SLATE, closed=True, caps=False)
    r = e + run
    m.face([(x0 + r, y0 + r, base + rise), (x1 - r, y0 + r, base + rise), (x1 - r, y1 - r, base + rise), (x0 + r, y1 - r, base + rise)], LEAD)


def roofs():
    m, z = Mesh(), 0
    roof(m, 10.4, 23.4, -3.5, 14.6, 4.6, 2.2)
    roof(m, 21, 43.5, 0, 14.8, 4.6, 2.2)
    roof(m, 43.4, 60.6, .1, 14.8, 5, 2.2)
    roof(m, 39.7, 53.2, 14.6, 25, 4, 1.8)
    roof(m, 39.7, 69, 24.2, 38.8, 4.4, 2.2)
    roof(m, 61.8, 73.3, 6.5, 30.6, 2.2, 1.5)
    m.box(60.5, 72.9, .5, 7, 9.3, 9.5, LEAD, "d")
    for x, y, mat in ((30, 6, BLACK), (43.45, 7, BLACK), (60.2, 7, BLACK), (22.8, 6, RED), (11.4, 6, RED), (46, 31, BLACK), (62, 31, BLACK), (67, 14, BLACK)):
        k.chimney(m, x, y, TOP, 19.2, 2.4, .85, mat, 6, along=True)
    # cuerpos bajos y muros ciegos que se ven por encima de los vecinos
    for a, b, c, d, top, mat in ((60.5, 60.9, 0, 14.8, TOP, BLACK), (53, 53.4, 14.8, 24.4, TOP, BLACK), (61.6, 62, 6.6, 30, TOP, BLACK), (73, 73.4, .4, 30.4, TOP, BLACK), (68.8, 69.1, 24.4, 38.6, TOP, BLACK)):
        m.box(a, b, c, d, -3, top, mat, "d")
    return m


def low_wing():
    """Ala baja al este del n.º 10, con su cuerpo semicircular a ras de calle."""
    m, rng = Mesh(), random.Random(9)
    w = 12.4
    xs = houses.even(w, 4)
    for z0, z1, lo, hi in FLOORS[:2]:
        holes = [Hole(x, 1.15, lo, hi) for i, x in enumerate(xs) if z0 or i in (0, 3)]
        k.wall(m, 0, w, z0 if z0 else -.6, z1 if not z0 else 8.6, 0, holes, BLACK, .16, WHITE)
        for h in holes:
            k.light(m, h, .1, rng, 3, 4)
            flat_arch(m, h, BLACK)
    m.box(0, w, -.05, .35, 8.6, 9.5, BLACK, "d")
    m.box(0, w, -.1, .42, 9.5, 9.62, STONE, "d")
    n, c, r = 12, 7.25, 2.45
    arc = [(c - r * math.cos(math.pi * i / n), -r * math.sin(math.pi * i / n)) for i in range(n + 1)]
    m.sweep([(0, -2), (0, 3.9), (.1, 3.95), (.1, 4.15), (0, 4.2)], arc, BLACK, caps=False)
    m.face([(x, y, 4.2) for x, y in arc], LEAD)
    return m


def lodge():
    """Cuerpo de entrada de una planta entre el 11 y el 12."""
    m, rng, w = Mesh(), random.Random(13), 6.8
    door, side = Hole(1.9, 1.25, .16, 2.55, .625), Hole(4.9, 1.15, .95, 2.95)
    k.wall(m, 0, w, -.6, 4, 0, [door, side], RED, .16, WHITE)
    entrance(m, door, 12, rng)
    k.light(m, side, .1, rng, 3, 4)
    flat_arch(m, side, RED)
    m.box(0, w, -.06, 3.4, 4, 4.2, STONE, "d")
    m.box(0, w, 0, .3, 4.2, 4.7, RED, "d")
    m.box(0, w, -.06, .02, -3.2, .15, STONE, "bd")
    return m


def gates():
    """Cancela de Downing Street hacia Whitehall: rejas altas con remates dorados y faroles; las hojas centrales, abiertas."""
    m, z = Mesh(), -1.35
    posts = (-5, -2.6, 2.6, 5)
    for x in posts:
        m.box(x - .2, x + .2, -.2, .2, z - .4, z + 3.5, PAINT, "d")
        m.sweep([(0, z + 3.5), (.08, z + 3.56), (.08, z + 3.66), (-.2, z + 3.8)], [(x - .2, -.2), (x + .2, -.2), (x + .2, .2), (x - .2, .2)], PAINT, closed=True)
        s = 5 if p.Detail.far else 8
        m.lathe([(.05, z + 3.8), (.05, z + 4.05), (.13, z + 4.1)], (x, 0), IRON, s, flat=True)
        m.lathe([(.13, z + 4.1), (.21, z + 4.55)], (x, 0), "cristal_farola", s, flat=True)
        m.lathe([(.25, z + 4.55), (.06, z + 4.75), (.02, z + 4.95)], (x, 0), IRON, s, flat=True)
    leaf = Mesh()
    k.railing(leaf, 0, 2.4, 0, z + .1, 3.1, .12, True)
    for h in (1.3, 1.6):
        leaf.box(0, 2.4, -.025, .025, z + h, z + h + .05, PAINT)
    if not p.Detail.far:
        for i in range(8):
            c = .15 + .3 * i
            leaf.tube([(c + .11 * math.cos(q * math.pi / 5), 0, z + 1.475 + .11 * math.sin(q * math.pi / 5)) for q in range(11)], .012, "dorado", 4)
    m.add(leaf, shift(-4.9))
    m.add(leaf, shift(2.5))
    for x, a in ((-2.55, 1.45), (2.55, math.pi - 1.45)):
        m.add(leaf, Matrix.Translation((x, .1, 0)) @ Matrix.Rotation(a, 4, "Z"))
    return m


def build(define, put):
    define("diez", front(17, 5, 1, 10, ()), shift(43.5, .1))
    define("once", front(13.5, 5, 3, 11, ()), shift(30))
    define("doce_entrada", lodge(), shift(23.2, -3.2))
    define("ala_baja", low_wing(), shift(60.5, .3))
    define("cubiertas", roofs(), shift())
    define("verja", gates(), Matrix.Translation((135.6, -14.3, 0)) @ Matrix.Rotation(math.pi / 2, 4, "Z"))
    made = set()

    def run(name, mat, a, b, n):
        """`n` vanos de `a` a `b`, con el exterior a la derecha del avance."""
        d = math.dist(a, b)
        at = Matrix.Translation((*a, 0)) @ Matrix.Rotation(math.atan2(b[1] - a[1], b[0] - a[0]), 4, "Z")
        for i in range(n):
            q = at @ shift(d * i / n) @ Matrix.Diagonal((d / n / BAY, 1, 1, 1))
            if name in made:
                put(name, q)
            else:
                define(name, bay(mat), q)
                made.add(name)
    run("vano_rojo", RED, (10.4, -3.5), (23.2, -3.5), 4)
    run("vano_rojo", RED, (23.2, -3.5), (23.2, 0), 1)
    run("vano_rojo", RED, (23.2, .1), (30, .1), 2)
    run("vano_rojo", RED, (10.4, 14.6), (10.4, -3.5), 6)
    run("vano_rojo", RED, (30, 14.8), (10.4, 14.6), 6)
    run("vano_negro", BLACK, (39.7, 14.9), (30, 14.8), 3)
    run("vano_negro", BLACK, (39.7, 38.8), (39.7, 14.9), 7)
    run("vano_negro", BLACK, (69, 38.8), (39.7, 38.8), 9)
