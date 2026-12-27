"""Whitehall Court (Thomas Archer y A. Green, 1884). Local: x = este − 530280, y = norte − 181170 (EPSG:27700), con Z sobre el nivel del mar.

De la ficha 1266894 de Historic England: piedra de Portland y pizarra, ocho y nueve plantas sobre sótano y una o dos de áticos, detalles franceses del Loira, dos pabellones principales a los
jardines, cuatro a la calle Whitehall Court, el mayor con cuerpos laterales de cúpula, tres puertas con marquesina de hierro y vidrio y bosque de chimeneas.
De la fotografía 21B.1 del London View Management Framework (Alcaldía de Londres), con posición de cámara publicada: anchos, cotas y dibujo del frente al río y de los remates que asoman detrás.
El ajuste de la cámara da un rumbo de 293,8° frente a los 293,6° publicados.
Del LiDAR de 1 m: azotea a 39-40, áticos a 42-43, pabellones de atrás a 48-54, terrazas a 9-10 y patio.
Estimado: frentes a la calle y a Horse Guards Avenue, que repiten las piezas del río; plantas tapadas por los árboles, marquesinas, chimeneas interiores y muros de las terrazas.
"""
import math
import random

from mathutils import Matrix

import kit as k
import parts as p
from canada import deck, rail, span
from liberal import post
from mesh import Mesh
from metropole import prism, well
from parts import GLASS, LEAD, STONE, WALL, shift

SLATE, IRON = "pizarra", "hierro"
L = lambda e, n: (e - 280, n - 1170)  # noqa: E731
BASE, BELOW, ARCADE = 4.0, 10.9, 18.3
EAVES, FLAT = 36.9, 39.9
FLOORS = ((18.3, 21.6, 19.1, 21.0), (21.6, 24.8, 22.0, 24.1), (24.8, 29.0, 26.0, 28.3), (29.0, 32.7, 29.6, 31.9))
LAST = (32.7, EAVES, 33.7, 35.8)
SE, NE, NW, SW = L(291.4, 1111.1), L(316.5, 1218.9), L(278.6, 1227.3), L(254.1, 1119.8)
SIZE = {"P": 5.4, "D": 5.4, "G": 5.8, "C": 9.8, "Cd": 9.8, "W": 17.6, "Wd": 17.6, "E": 11.4}
OUT = {"P": 0, "D": 0, "G": .5, "C": .6, "Cd": .6, "W": .8, "Wd": .8, "E": 0}
# reparto de cada frente, de izquierda a derecha: clase, inicio y ancho
ROWS = {
    "este": (SE, NE, (("P", 11.4, 5.0), ("G", 16.4, 5.8), ("P", 22.2, 5.4), ("P", 27.6, 5.0), ("G", 32.6, 5.8), ("P", 38.4, 4.9), ("W", 43.3, 17.6), ("P", 60.9, 5.35), ("P", 66.25, 5.35),
                      ("C", 71.6, 10.0), ("P", 81.6, 5.4), ("P", 87.0, 5.4), ("W", 92.4, 17.6))),
    "oeste": (NW, SW, (("G", .3, 5.8), ("P", 6.1, 5.0), ("P", 11.1, 5.0), ("D", 16.1, 5.0), ("P", 21.1, 5.0), ("P", 26.1, 5.0), ("Wd", 31.1, 17.6), ("P", 48.7, 5.65), ("P", 54.35, 5.65), ("P", 60.0, 5.65),
                       ("Cd", 65.65, 10.0), ("P", 75.65, 5.8), ("P", 81.45, 5.8), ("P", 87.25, 5.8), ("P", 93.05, 5.85), ("E", 98.9, 11.4))),
    "sur": (SW, SE, (("E", 0, 11.4), ("P", 11.4, 4.8), ("G", 16.2, 5.8), ("P", 22.0, 4.9), ("E", 26.9, 11.4))),
}


def cross(m, c, w, lo, hi, rng, y=0.0, lights=2, frame=.13):
    """Ventana con cruz de piedra y una hoja por luz."""
    h = k.Hole(c, w, lo, hi)
    k.light(m, h, y + .24, rng, lights, 3)
    if lights > 1:
        m.box(c - .07, c + .07, y + .02, y + .26, lo, hi, STONE, "tdb")
    bar = lo + (hi - lo) * .64
    m.box(c - w / 2, c + w / 2, y + .02, y + .26, bar - .07, bar + .07, STONE, "lrb")
    if frame:
        k.architrave(m, h, y, frame, .06)
    return h


def iron_rail(m, x, width, z, y, out=.42, h=.85):
    """Balcón de hierro: losa, barrotes y pasamanos."""
    a, b, f = x - width / 2, x + width / 2, y - out
    m.box(a - .04, b + .04, f - .04, y, z - .12, z, STONE, "b")
    for q in (z + .06, z + h * .72, z + h):
        m.box(a, b, f - .02, f + .02, q - .02, q + .02, IRON, "lr")
        for s in (a, b):
            m.box(s - .02, s + .02, f, y, q - .02, q + .02, IRON, "fb")
    n = max(2, round(width / (.5 if p.Detail.far else .2)))
    for i in range(n + 1):
        c = a + width * i / n
        m.box(c - .013, c + .013, f - .013, f + .013, z, z + h, IRON, "tdb")
    for i in range(1, 0 if p.Detail.far else 3):
        for s in (a, b):
            m.box(s - .013, s + .013, y - out * i / 3 - .013, y - out * i / 3 + .013, z, z + h, IRON, "td")


def finial(m, x, y, z, h, r=.16):
    """Espiga de plomo torneada."""
    m.lathe([(r * 1.6, z), (r, z + h * .12), (r * 1.9, z + h * .22), (r * .7, z + h * .32), (r * 1.2, z + h * .45), (r * .4, z + h * .55), (.02, z + h)], (x, y), LEAD, 5 if p.Detail.far else 7)


def spike(m, x, y, z, h, w=.36):
    """Pináculo de piedra: dado y aguja."""
    m.box(x - w / 2, x + w / 2, y - w / 2, y + w / 2, z, z + h * .3, STONE, "d")
    m.lathe([(w * .75, z + h * .3), (w * .75, z + h * .36), (w * .45, z + h * .42), (w * .55, z + h * .55), (.02, z + h)], (x, y), STONE, 4 if p.Detail.far else 6)


def hip(m, box, z0, top, z1, mat=SLATE):
    """Faldones de pabellón entre un rectángulo (x0, x1, y0, y1) y otro más pequeño."""
    ring = lambda q, z: [(q[0], q[2], z), (q[1], q[2], z), (q[1], q[3], z), (q[0], q[3], z)]  # noqa: E731
    a, b = ring(box, z0), ring(top, z1)
    for i in range(4):
        m.face([a[i], a[(i + 1) % 4], b[(i + 1) % 4], b[i]], mat)
    m.face(b, LEAD)


def chimney(m, x, y, z0, z1, w=1.5, d=1.5):
    """Chimenea de sillería con recuadros y remate a cuatro aguas."""
    a, b, c, e = x - w / 2, x + w / 2, y - d / 2, y + d / 2
    ring = [(a, c), (b, c), (b, e), (a, e)]
    m.box(a, b, c, e, z0, z1 - .9, STONE, "td")
    m.sweep([(0, z1 - 1.3), (.06, z1 - 1.25), (.22, z1 - 1.0), (.22, z1 - .85), (0, z1 - .8)], ring, STONE, closed=True, caps=False)
    top = [(a - .15, c - .15), (b + .15, c - .15), (b + .15, e + .15), (a - .15, e + .15)]
    for i in range(4):
        q, r = top[i], top[(i + 1) % 4]
        m.face([(*q, z1 - .85), (*r, z1 - .85), (x, y, z1)], STONE)
    if not p.Detail.far:
        for q in (-.3, .3):
            for s, y0 in ((-1, c), (1, e)):
                m.box(x + q * w - .09, x + q * w + .09, *sorted((y0, y0 + s * .07)), max(z0, z1 - 5.5), z1 - 1.5, STONE, "d")


def bands(m, path, top=True):
    """Impostas y cornisas comunes a todos los frentes."""
    m.sweep([(0, 10.5), (.1, 10.55), (.24, 10.8), (.24, 11.0), (0, 11.1)], path, STONE, caps=False)
    m.sweep([(0, 17.75), (.07, 17.8), (.07, 18.05), (.3, 18.25), (.3, 18.42), (0, 18.5)], path, STONE, caps=False)
    m.sweep([(0, 24.3), (.08, 24.35), (.45, 24.62), (.5, 24.75), (.5, 24.88), (0, 24.95)], path, STONE, caps=False)
    k.string(m, path, 28.85, .14, .3)
    m.sweep([(0, 32.3), (.08, 32.35), (.3, 32.55), (.34, 32.7), (.34, 32.8), (0, 32.9)], path, STONE, caps=False)
    if top:
        m.sweep([(0, EAVES - .75), (.06, EAVES - .7), (.06, EAVES - .45), (.38, EAVES - .15), (.42, EAVES), (-.6, EAVES + .05)], path, STONE, caps=False)


def terrace_rail(m, x0, x1, y=0.0, z=32.75, out=.75):
    """Balcón corto de piedra sobre ménsulas."""
    m.box(x0, x1, y - out, y, z - .12, z + .12, STONE, "b")
    for x in (x0 + .2, x1 - .2):
        k.console(m, x, z - .12, y, .55, out * .85, STONE, .24)
    rail(m, [(x0, y), (x0, y - out + .02), (x1, y - out + .02), (x1, y)], z + .1, z + 1.0, every=9, pitch=.42, pier=.3)


def rooms(m, w, xs, rng, y=0.0, x0=0.0, width=1.25, iron=(), last=True):
    """Las cuatro plantas iguales, y la quinta si toca, con una ventana de cruz en cada eje."""
    for z0, z1, lo, hi in (*FLOORS, *((LAST,) if last else ())):
        k.wall(m, x0, x0 + w, z0, z1, y, [cross(m, x, width, lo, hi, rng, y, frame=.13) for x in xs], WALL, .3, STONE, 2.6)
    for x, wide in iron:
        iron_rail(m, x, wide, 29.45, y)


def arcade(m, c, w, rng, x0=0.0, r=1.6, y=0.0):
    """Gran arco de la planta noble."""
    h = k.Hole(c, 2 * r, 11.3, 15.4, r)
    k.wall(m, x0, x0 + w, BELOW, ARCADE, y, [h], WALL, .6, STONE, 2.6, .8)
    k.light(m, h, y + .5, rng, 4, 5)
    k.archivolt(m, h, y, .32, .1)


def base(m, w, xs, rng, x0=0.0, y=0.0, width=1.3, door=None):
    """Bajo y entresuelo rústicos, con portal y marquesina si se pide."""
    holes = [k.Hole(x, width, lo, hi) for x in xs if x != door for lo, hi in ((5.4, 7.2), (8.1, 10.0))]
    for h in holes:
        k.light(m, h, y + .26, rng, 2, 3)
    if door is not None:
        h = k.Hole(door, 2.2, BASE, 7.4, 1.1)
        holes.append(h)
        k.door(m, h, y + .4, rng, "roble", (2, 3))
        k.archivolt(m, h, y, .34, .12)
        canopy(m, door, y)
    k.wall(m, x0, x0 + w, BASE, BELOW, y, holes, WALL, .36, STONE, 2.6, .75)


def canopy(m, c, y, w=4.6, out=3.0, z=8.9):
    """Marquesina de hierro y vidrio, a tres aguas."""
    a, b, f = c - w / 2, c + w / 2, y - out
    m.face([(a, f, z), (b, f, z), (b - 1.0, y, z + .75), (a + 1.0, y, z + .75)], "vidrio_claro")
    m.face([(a, y, z), (a, f, z), (a + 1.0, y, z + .75)], "vidrio_claro")
    m.face([(b, f, z), (b, y, z), (b - 1.0, y, z + .75)], "vidrio_claro")
    m.face([(a, y, z - .02), (b, y, z - .02), (b, f, z - .02), (a, f, z - .02)], "vidrio_claro")
    m.box(a - .06, b + .06, f - .06, f + .02, z - .28, z + .08, IRON)
    for x in (a, b):
        m.box(x - .05, x + .05, f, y, z - .28, z + .08, IRON)
        m.tube([(x, y - .05, z - 1.7), (x, y - .5, z - .75), (x, y - 1.5, z - .28)], .05, IRON, 5)
        m.tube([(x, y, z + 1.9), (x, f + .3, z + .05)], .03, IRON, 4)
    for i in range(0 if p.Detail.far else 7):
        x = a + w * i / 6
        m.tube([(x, f, z + .03), (min(max(x, a + 1.0), b - 1.0), y, z + .78)], .025, IRON, 4)
        m.lathe([(.02, z - .5), (.1, z - .42), (.02, z - .28)], (x, f - .02), IRON, 5)


def panel(w, rng, door=False):
    """Paño corriente: ventanas pareadas, balcones y buhardilla en la mansarda."""
    m, c = Mesh(), w / 2
    xs = (c - .88, c + .88)
    base(m, w, () if door else xs, rng, door=c if door else None)
    arcade(m, c, w, rng)
    rooms(m, w, xs, rng, iron=((c, 3.5),))
    terrace_rail(m, c - 1.75, c + 1.75)
    m.box(c - 1.75, c + 1.75, -.12, 0, 35.95, 36.1, STONE, "b")
    for x in (.16, w - .16):
        k.shaft(m, x, 0, 33.0, 36.15, .3, .09)
        for z0, z1 in ((18.5, 24.3), (25.0, 28.85), (29.2, 32.3)):
            m.box(x - .14, x + .14, -.07, 0, z0, z1, STONE, "bd")
    bands(m, [(0, 0), (w, 0)])
    # antepecho corrido sobre la imposta de la sexta
    rail(m, [(c - 1.9, -.44), (c + 1.9, -.44)], 24.85, 25.6, every=9, pitch=.42, pier=.3)
    m.face([(0, .5, EAVES), (w, .5, EAVES), (w, 2.1, FLAT), (0, 2.1, FLAT)], SLATE)
    m.box(0, w, 2.0, 2.2, FLAT - .05, FLAT + .1, LEAD, "d")
    k.dormer(m, c, .45, EAVES + .05, 2.2, 1.95, rng, 2.0, "frontón", cols=4)
    for s in (-1, 1):
        spike(m, c + s * 1.45, .55, EAVES, 1.9, .34)
    spike(m, c, .5, EAVES + 2.5, 1.0, .22)
    return m


def loggia(m, xs, r, x0, x1, rng, z0=32.8, spring=36.2, top=37.6):
    """Galería abierta de arcos con su fondo de ventanas."""
    holes = [k.Hole(x, 2 * r, z0, spring, r) for x in xs]
    k.wall(m, x0, x1, z0 - .1, top, 0, holes, WALL, .45, STONE, 2.6)
    m.wall(x0, x1, z0, top, 1.7, [], WALL, 3)
    m.face([(x0, .4, z0 + .05), (x1, .4, z0 + .05), (x1, 1.7, z0 + .05), (x0, 1.7, z0 + .05)], LEAD)
    m.face([(x0, 1.7, top - .1), (x1, 1.7, top - .1), (x1, .4, top - .1), (x0, .4, top - .1)], STONE)
    for h in holes:
        cross(m, h.x, 1.1, z0 + .3, 35.8, rng, 1.5, frame=0)
        k.archivolt(m, h, 0, .15, .07, not p.Detail.far, legs=False)
    for a, b in zip(xs, xs[1:]):
        post(m, (a + b) / 2, -.16, z0 + .9, spring + .1, .15)


def gable(m, c, z, w, floor, rng, windows, lift, back=5.0, y=0.0):
    """Hastial de piedra: cuerpo de ventanas, frontón, espigas y tejado a dos aguas detrás. `lift` es la altura del ático que lleva encima."""
    a, b, top = c - w / 2, c + w / 2, z + floor
    n, pitch = windows, (w - .5) / windows
    xs = [a + .25 + pitch * (i + .5) for i in range(n)]
    k.wall(m, a, b, z, top, y, [cross(m, x, min(pitch - .55, 1.7), z + .4, top - .35, rng, y, 2 if n == 1 else 1, .12 if n == 1 else 0) for x in xs], WALL, .25, STONE, 2.6)
    for x in (a + .13, *((q + r) / 2 for q, r in zip(xs, xs[1:])), b - .13):
        k.shaft(m, x, y, z + .1, top, .26, .1)
    m.box(a, b, y, y + back, z, top, WALL, "fbd")
    if lift:
        half = w * .3
        m.box(c - half, c + half, y, y + .5, top + .2, top + lift, STONE, "d")
        p.cartouche(m, c, top + lift * .55, y, lift * .85, 1.0)
        for s in (-1, 1):
            spike(m, c + s * (w / 2 - .2), y + .2, top + .2, 1.4, .3)
        k.string(m, [(a, y), (b, y)], top, .16, .22)
        p.pediment(m, c, top + lift, 2 * half, y, .5, True)
        end = top + lift + .2 + 2 * half * .24
    else:
        p.pediment(m, c, top, w, y, .5, False)
        end = top + .3 + w * .27
        for s in (-1, 1):
            spike(m, c + s * (w / 2 + .05), y + .2, top + .2, 1.1, .26)
    spike(m, c, y + .2, end, 1.6, .3)
    ridge = min(end, top + w * .3)
    for q, r in (((a, top), (c, ridge)), ((c, ridge), (b, top))):
        m.face([(q[0], y + .5, q[1]), (r[0], y + .5, r[1]), (r[0], y + back, r[1]), (q[0], y + back, q[1])], SLATE)
    m.face([(b, y + back, z), (a, y + back, z), (a, y + back, top), (c, y + back, ridge), (b, y + back, top)], WALL)


def crown(m, w):
    """Entablamento de los cuerpos con galería."""
    k.cornice(m, [(0, 2.4), (0, 0), (w, 0), (w, 2.4)], 37.5, 38.5, .45, STONE, .5, False, .4)
    m.box(0, w, 0, 2.4, EAVES - .5, 38.4, WALL, "fd")


def loggia_bay(w, rng):
    """Cuerpo estrecho: galería de dos arcos y hastial de tres ventanas."""
    m, c = Mesh(), w / 2
    xs = (c - .98, c + .98)
    path = [(0, .6), (0, 0), (w, 0), (w, .6)]
    base(m, w, xs, rng)
    arcade(m, c, w, rng, r=1.75)
    rooms(m, w, xs, rng, last=False, iron=((c, 3.7),))
    loggia(m, xs, .78, 0, w, rng)
    for x in (.3, w - .3):
        k.shaft(m, x, 0, 33.0, 37.5, .5, .16)
        for z0, z1 in ((18.5, 24.3), (25.0, 28.85), (29.2, 32.3)):
            m.box(x - .2, x + .2, -.09, 0, z0, z1, STONE, "bd")
    for x in (0, w):
        q = [(x, 0, BASE), (x, .9, BASE), (x, .9, 37.6), (x, 0, 37.6)]
        m.face(q if x else q[::-1], WALL)
    bands(m, path, False)
    terrace_rail(m, c - 2.0, c + 2.0)
    crown(m, w)
    gable(m, c, 38.5, 4.2, 2.3, rng, 3, 0)
    for x in (.35, w - .35):
        spike(m, x, .3, 38.5, 1.7, .36)
    return m


def arcaded(w, rng, door=True):
    """Cuerpo de cinco arcos con pabellón de cubierta truncada."""
    m, c = Mesh(), w / 2
    xs = [c + 1.72 * i for i in (-2, -1, 0, 1, 2)]
    four = (c - 3.1, c - 1.35, c + 1.35, c + 3.1)
    path = [(0, .7), (0, 0), (w, 0), (w, .7)]
    base(m, w, four, rng, door=c if door else None)
    for x0, mid in ((0, c - 2.35), (w / 2, c + 2.35)):
        arcade(m, mid, w / 2, rng, x0)
    rooms(m, w, four, rng, last=False, iron=((c - 2.22, 3.4), (c + 2.22, 3.4)))
    loggia(m, xs, .62, 0, w, rng)
    for x in (.3, w - .3):
        k.shaft(m, x, 0, 33.0, 37.5, .46, .16)
    for x in (0, w):
        q = [(x, 0, BASE), (x, .9, BASE), (x, .9, 37.6), (x, 0, 37.6)]
        m.face(q if x else q[::-1], WALL)
    bands(m, path, False)
    terrace_rail(m, .5, w - .5)
    crown(m, w)
    gable(m, c, 38.5, 5.0, 3.6, rng, 3, 1.3, 3.0)
    for s in (-1, 1):  # aletas con cartela
        x = c + s * 3.6
        disc = [(x + .72 * math.cos(math.pi * i / 8), 39.5 + .72 * math.sin(math.pi * i / 8)) for i in range(9)]
        m.polygon([(x - .72, 38.5), (x + .72, 38.5), *disc], 0, .4, STONE, True)
        p.cartouche(m, x, 39.3, 0, .9, .9)
        spike(m, c + s * 4.6, .3, 38.5, 1.9, .36)
    hip(m, (.6, w - .6, 1.2, 10.4), 38.4, (c - 1.6, c + 1.6, 4.6, 7.0), 48.4)
    m.box(c - 1.75, c + 1.75, 4.45, 7.15, 48.4, 48.7, LEAD, "d")
    for x in [c - 1.6 + 3.2 * i / 8 for i in range(9)]:
        for y in (4.6, 7.0):
            m.box(x - .03, x + .03, y - .03, y + .03, 48.7, 49.4, IRON, "d")
    for y in (4.6, 7.0):
        m.box(c - 1.65, c + 1.65, y - .04, y + .04, 49.05, 49.13, IRON)
    finial(m, c, 5.8, 48.6, 3.2)
    return m


def turret(m, x0, rng, w=4.0, d=3.8):
    """Remate de esquina del pabellón: cuerpo con ventana y aguja de pizarra."""
    c, y0, y1 = x0 + w / 2, -.3, d - .3
    path = [(x0, y0), (x0 + w, y0), (x0 + w, y1), (x0, y1)]
    k.wall(m, x0, x0 + w, 41.0, 47.0, y0, [cross(m, c, 1.35, 43.0, 45.4, rng, y0, frame=.14)], WALL, .3, STONE, 2.6)
    m.box(x0, x0 + w, y0, y1, 41.0, 47.0, WALL, "ftd")
    for x in (x0 + .3, x0 + w - .3):
        k.shaft(m, x, y0, 42.6, 46.5, .46, .14)
        post(m, x + (.62 if x < c else -.62), y0 - .1, 42.7, 46.4, .12)
    m.sweep([(0, 42.4), (.14, 42.45), (.14, 42.6), (0, 42.7)], path, STONE, closed=True, caps=False)
    m.sweep([(0, 46.4), (.08, 46.45), (.08, 46.75), (.36, 47.05), (.4, 47.3), (-.3, 47.35)], path, STONE, closed=True, caps=False)
    for x in (x0 + .35, x0 + w - .35):
        for y in (y0 + .35, y1 - .35):
            m.lathe([(.36, 47.3), (.36, 47.75), (.26, 48.05), (.02, 48.2)], (x, y), STONE, 6 if p.Detail.far else 8)
    cy = (y0 + y1) / 2
    hip(m, (x0 + .55, x0 + w - .55, y0 + .5, y1 - .5), 47.3, (c - .16, c + .16, cy - .16, cy + .16), 51.2)
    finial(m, c, cy, 51.1, 2.2, .13)


def great(w, rng, door=False):
    """Pabellón mayor: orden gigante, torrecillas, hastial central y muros laterales sobre las cubiertas vecinas."""
    m, c, deep = Mesh(), w / 2, 14.0
    ends, mids = (2.0, w - 2.0), (5.35, 7.7, 9.9, 12.25)
    axes = (ends[0], *mids, ends[1])
    path = [(0, .9), (0, 0), (w, 0), (w, .9)]
    base(m, w, (2.0, 5.0, 12.6, 15.6) if door else axes, rng, width=1.2, door=c if door else None)
    for x0, x1, mid in ((0, 4.0, 2.0), (4.0, 8.8, 6.4), (8.8, 13.6, 11.2), (13.6, w, w - 2.0)):
        arcade(m, mid, x1 - x0, rng, x0, 1.25 if x1 - x0 < 4.5 else 1.6)
    rooms(m, w, axes, rng, last=False, iron=((ends[0], 2.3), (mids[0], 1.9), (c, 3.9), (mids[3], 1.9), (ends[1], 2.3)))
    # dos plantas bajo un orden gigante
    holes = [cross(m, x, 1.25, 33.8, 35.6, rng, 0, frame=.12) for x in axes]
    arches = [k.Hole(x, 1.25, 36.6, 38.25, .62) for x in axes]
    for h in arches:
        k.light(m, h, .24, rng, 2, 3)
        k.archivolt(m, h, 0, .16, .07)
        iron_rail(m, h.x, 1.3, 36.62, 0, .16, .7)
    k.wall(m, 0, w, 32.7, 39.6, 0, [*holes, *arches], WALL, .3, STONE, 2.6)
    edges = (.35, 3.65, 4.35, 6.5, 8.8, 11.1, 13.25, 13.95, w - .35)
    for x in edges:
        k.shaft(m, x, 0, 33.0, 39.6, .52, .18, cap=.55)
        for z0, z1 in ((18.5, 24.3), (25.0, 28.85), (29.2, 32.3)):
            m.box(x - .2, x + .2, -.08, 0, z0, z1, STONE, "bd")
    for x in (0, w):  # laterales
        for y0, y1, z0, z1 in ((0, .9, BASE, 39.6), (.9, deep, EAVES - 2, 39.6)):
            q = [(x, y0, z0), (x, y1, z0), (x, y1, z1), (x, y0, z1)]
            m.face(q if x else q[::-1], WALL)
    m.face([(w, deep, FLAT - 1), (0, deep, FLAT - 1), (0, deep, 41), (w, deep, 41)], WALL)
    bands(m, path, False)
    terrace_rail(m, c - 2.3, c + 2.3)
    k.cornice(m, [(0, deep), (0, 0), (w, 0), (w, deep)], 39.5, 41.0, .65, STONE, .6, False, .4)
    m.face([(0, 0, 41), (w, 0, 41), (w, deep, 41), (0, deep, 41)], LEAD)
    rail(m, [(4.0, .05), (w - 4.0, .05)], 41.0, 42.6, every=3.2, pitch=.42, pier=.5)
    turret(m, 0, rng)
    turret(m, w - 4.0, rng)
    # hastial central
    y, a, b = 1.2, c - 2.65, c + 2.65
    low = cross(m, c, 1.6, 42.9, 44.7, rng, y, frame=.14)
    high = k.Hole(c, 1.5, 46.0, 48.2, .75)
    k.light(m, high, y + .24, rng, 2, 4, STONE)
    k.archivolt(m, high, y, .34, .16)
    k.wall(m, a, b, 41, 49.6, y, [low, high], WALL, .3, STONE, 2.6)
    m.box(a, b, y, y + 3.4, 41, 49.6, WALL, "fbd")
    for x in (a + .3, a + 1.0, b - 1.0, b - .3):
        k.shaft(m, x, y, 42.4, 47.4, .4, .14)
        m.box(x - .2, x + .2, y - .12, y, 47.4, 49.6, STONE, "b")
    k.string(m, [(a, y), (b, y)], 47.4, .22, .34)
    k.string(m, [(a, y), (b, y)], 45.2, .14, .26)
    for s in (-1, 1):  # aletas de voluta
        curve = [(c + s * (2.65 + 2.0 * t), 47.4 - 1.5 * math.sin(t * math.pi / 2)) for t in (i / 6 for i in range(7))]
        pts = [(c + s * 2.65, 41), *curve[::1], (c + s * 4.65, 41)]
        m.polygon(pts if s < 0 else pts[::-1], y + .15, .5, STONE, True)
        spike(m, c + s * 2.6, y + .1, 49.6, 2.2, .4)
    p.pediment(m, c, 49.5, 5.2, y, .6, False)
    p.cartouche(m, c, 50.2, y - .05, 1.1, .9)
    spike(m, c, y + .15, 51.2, 2.3, .4)
    for q, r in (((a, 49.6), (c, 51.0)), ((c, 51.0), (b, 49.6))):
        m.face([(q[0], y + .5, q[1]), (r[0], y + .5, r[1]), (r[0], y + 5, r[1]), (q[0], y + 5, q[1])], SLATE)
    return m


def spire(tall=True):
    """Cubierta del pabellón mayor: con linterna hacia el río y con espiga hacia la calle."""
    m, y = Mesh(), 7.4
    if tall:
        hip(m, (-6.9, 6.9, y - 5.9, y + 5.9), 41.0, (-1.45, 1.45, y - 1.45, y + 1.45), 57.2)
        seg = 8
        m.lathe([(2.0, 57.15), (1.95, 57.35), (1.35, 58.2), (1.2, 58.4), (1.2, 59.5), (1.3, 59.6), (1.3, 59.75), (.55, 59.8)], (0, y), LEAD, seg, True)
        m.lathe([(.5, 59.75), (.5, 61.8)], (0, y), "interior", 6)
        for i in range(seg):
            q = 2 * math.pi * (i + .5) / seg
            m.lathe([(.13, 59.75), (.1, 60.0), (.1, 61.4), (.17, 61.8)], (1.08 * math.cos(q), y + 1.08 * math.sin(q)), LEAD, 5)
        m.lathe([(1.15, 61.7), (1.5, 61.85), (1.5, 62.0), (1.2, 62.15), (.32, 64.6), (.36, 64.7)], (0, y), LEAD, seg, True)
        finial(m, 0, y, 64.6, 3.6, .2)
    else:
        hip(m, (-6.9, 6.9, y - 5.9, y + 5.9), 41.0, (-.95, .95, y - .95, y + .95), 54.4)
        hip(m, (-1.1, 1.1, y - 1.1, y + 1.1), 54.4, (-.3, .3, y - .3, y + .3), 56.0, LEAD)
        finial(m, 0, y, 56.0, 2.4, .2)
    return m


def end_front(w, rng):
    """Frente del pabellón de esquina: tres ejes, arcos en la última planta y hastial."""
    m, c = Mesh(), w / 2
    xs = (3.5, c, w - 3.5)
    base(m, w, xs, rng)
    k.wall(m, 0, w, BELOW, ARCADE, 0, [cross(m, x, 1.4, 12.3, 15.9, rng) for x in xs], WALL, .36, STONE, 2.6, .8)
    rooms(m, w, xs, rng, last=False, iron=((c, 5.8),))
    arches = [k.Hole(x, 1.3, 33.5, 36.2, .65) for x in xs]
    for h in arches:
        k.light(m, h, .26, rng, 2, 4)
        k.archivolt(m, h, 0, .18, .08)
    k.wall(m, 0, w, 32.7, 38.0, 0, arches, WALL, .32, STONE, 2.6)
    for x in (.4, 2.3, w - 2.3, w - .4):
        k.shaft(m, x, 0, 33.0, 37.7, .5, .15)
        for z0, z1 in ((11.2, 17.7), (18.5, 24.3), (25.0, 28.85), (29.2, 32.3)):
            m.box(x - .2, x + .2, -.08, 0, z0, z1, STONE, "bd")
    path = [(0, .7), (0, 0), (w, 0), (w, .7)]  # los retornos cierran el inglete de la esquina
    bands(m, path, False)
    terrace_rail(m, 2.6, w - 2.6)
    k.cornice(m, path, 37.6, 38.6, .5, STONE, .6, False, .4)
    k.wall(m, 0, w, 38.5, 39.8, .05, [], STONE, .3, STONE, 2)
    k.string(m, [(0, .05), (w, .05)], 39.6, .12, .2)
    gable(m, c, 39.8, 3.6, 3.6, rng, 1, 1.0, 4.0, .1)
    for s in (-1, 1):
        curve = [(c + s * (1.8 + 1.1 * t), 41.6 - 1.7 * math.sin(t * math.pi / 2)) for t in (i / 6 for i in range(7))]
        pts = [(c + s * 1.8, 39.8), *curve]
        m.polygon(pts if s < 0 else pts[::-1], .2, .4, STONE, True)
    return m


def end_roof(w=11.4):
    """Cubierta del pabellón de esquina, con sus petos sobre las cubiertas vecinas y cubos en los ángulos."""
    m = Mesh()
    q = [(.06, .06), (w - .06, .06), (w - .06, w - .06), (.06, w - .06)]
    for a, b in zip(q, [*q[1:], q[0]]):
        m.face([(*a, EAVES + .05), (*b, EAVES + .05), (*b, 39.8), (*a, 39.8)], WALL)
    m.face([(*v, 39.75) for v in q], LEAD)
    c = w / 2
    hip(m, (c - 4.9, c + 4.9, c - 4.9, c + 4.9), 39.75, (c - .85, c + .85, c - .85, c + .85), 49.5)
    hip(m, (c - 1.0, c + 1.0, c - 1.0, c + 1.0), 49.5, (c - .3, c + .3, c - .3, c + .3), 51.0, LEAD)
    finial(m, c, c, 50.9, 3.6, .2)
    for x in (.5, w - .5):
        for y in (.5, w - .5):
            m.lathe([(.42, 38.6), (.42, 43.2), (.6, 43.5), (.6, 43.9), (.42, 44.0), (.42, 44.8), (.25, 45.3), (.12, 45.6), (.2, 45.9), (.02, 47.0)], (x, y), STONE, 6 if p.Detail.far else 10)
    return m


def roof():
    """Azotea, áticos, patio, medianera y chimeneas, en el sistema del frente este (x hacia el norte, y hacia dentro)."""
    m = Mesh()
    to, n = span(SE, NE)
    deep = 38.2
    yard = [(79, 21), (87.5, 21), (87.5, 25.5), (79, 25.5)]
    deck(m, [(2, 2.1), (n, 2.1), (n, deep - 2.1), (2, deep - 2.1)], FLAT, [yard])
    well(m, yard, 11.0, FLAT)
    m.face([(n - .02, 0, BASE), (n - .02, deep, BASE), (n - .02, deep, FLAT), (n - .02, 0, FLAT)], WALL)
    for x0, x1, y0, y1, z in ((61.5, 91.5, 4.4, 19.5, 43.0), (62, 78, 19.5, 27, 42.6), (12.5, 42.5, 4.2, 11.5, 41.7), (24, 58, 17, 26, 42.2), (94, 108, 16, 30, 42.4), (6, 20, 14, 26, 42.0)):
        prism(m, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], FLAT, z, WALL)
        count = 0 if p.Detail.far or y0 > 5 else int((x1 - x0) / 2.6)
        for i in range(count):
            x = x0 + (x1 - x0) * (i + .5) / count
            if 71 < x < 82:
                continue
            m.box(x - .75, x + .75, y0 - .05, y0, FLAT + .7, z - .5, STONE, "b")
            for s in (-1, 1):
                m.box(x + s * .34 - .28, x + s * .34 + .28, y0 - .07, y0 - .05, FLAT + .82, z - .62, GLASS, "b")
    # bosque de chimeneas: las del frente, medidas en la foto; las demás, estimadas
    for x, y, z, w, d in ((10.9, 5.5, 46.5, 1.9, 1.9), (15.6, 6, 42.6, 1.7, 1.7), (28.0, 6, 42.6, 1.8, 1.8), (32.0, 6, 43.0, 1.6, 1.6), (39.0, 6, 43.0, 1.8, 1.8), (42.2, 5.6, 51.7, 1.9, 5.6), (61.6, 5.6, 51.4, 1.8, 3.4), (65.0, 6, 45.4, 1.8, 1.8),
                          (71.2, 5, 46.0, 1.7, 1.7), (82.0, 5, 46.4, 1.7, 1.7), (91.3, 5.6, 51.6, 1.9, 5.6), (26, 14, 44.5, 1.6, 2.6), (48, 21, 45.0, 1.6, 2.6), (58, 28, 45.0, 1.6, 2.6), (75, 24, 45.5, 1.6, 2.6), (93, 22, 45.0, 1.6, 2.6),
                          (36, 31.5, 45.0, 1.7, 1.7), (14, 31.5, 44.5, 1.7, 1.7), (59.0, 33, 48.5, 1.8, 4.0), (81.8, 33, 48.5, 1.8, 4.0), (98, 31.5, 44.5, 1.7, 1.7), (20, 18, 44.5, 1.6, 2.6)):
        chimney(m, x, y, FLAT - .5, z, w, d)
    out = Mesh()
    out.add(m, to)
    return out


def terraces():
    """Terrazas a los jardines, con sótano rústico."""
    m = Mesh()
    to, _ = span(SE, NE)
    for x0, x1 in ((.4, 23.9), (32.2, 40.0), (65.1, 73.0), (81.3, 89.9)):
        path = [(x0, 0), (x0, -7.3), (x1, -7.3), (x1, 0)]
        deck(m, path, 9.8, mat=STONE)
        for (a, b), long in zip(zip(path, path[1:]), (False, True, False)):
            at, w = span(a, b)
            part, n = Mesh(), max(1, round(w / 4))
            holes = [k.Hole(w * (i + .5) / n, 1.5, 5.2, 7.2, .75) for i in range(n)] if long else []
            k.wall(part, 0, w, 3.4, 9.6, 0, holes, WALL, .35, STONE, 1.7, .5)
            for h in holes:
                k.light(part, h, .26, random.Random(8), 2, 3)
            m.add(part, at)
        m.sweep([(0, 9.4), (.1, 9.45), (.25, 9.65), (.25, 9.8), (0, 9.82)], path, STONE, caps=False)
        rail(m, path, 9.8, 10.8, every=4, pitch=.7)
    out = Mesh()
    out.add(m, to)
    return out


def build(define, put):
    made = set()
    make = {"P": lambda q: panel(q, random.Random(1)), "D": lambda q: panel(q, random.Random(2), True), "G": lambda q: loggia_bay(q, random.Random(3)), "C": lambda q: arcaded(q, random.Random(4), False), "Cd": lambda q: arcaded(q, random.Random(4)),
            "W": lambda q: great(q, random.Random(5)), "Wd": lambda q: great(q, random.Random(5), True), "E": lambda q: end_front(q, random.Random(6))}

    def place(key, mesh, at):
        put(key, at) if key in made else define(key, mesh(), at)
        made.add(key)

    for name, (a, b, row) in ROWS.items():
        at, _ = span(a, b)
        for kind, x, w in row:
            where = at @ shift(x, -OUT[kind]) @ Matrix.Diagonal((w / SIZE[kind], 1, 1, 1))
            key = f"court_{kind}"
            place(key, lambda: make[kind](SIZE[kind]), where)  # noqa: B023
            if kind in ("W", "Wd"):
                roofed = at @ shift(x + w / 2, -OUT[kind])
                place("court_aguja" if name == "este" else "court_punta", lambda: spire(name == "este"), roofed)  # noqa: B023
    east, _ = span(SE, NE)
    place("court_E", None, east)
    place("court_esquina", end_roof, east)
    place("court_esquina", end_roof, span(SW, SE)[0])
    define("court_cubierta", roof(), shift())
    define("court_terrazas", terraces(), shift())
