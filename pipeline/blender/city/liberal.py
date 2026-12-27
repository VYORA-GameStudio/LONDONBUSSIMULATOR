"""National Liberal Club, 1 Whitehall Place (Alfred Waterhouse, 1884-87). Local: x = este − 530300, y = norte − 181245 (EPSG:27700), con Z sobre el nivel del mar.

De la ficha 1066072 de Historic England: piedra de Portland y pizarra, cinco y seis plantas con cuerpos de hastial y mansarda con buhardillas; frente quebrado a Whitehall Place rematado
en una torre poligonal de campanario gótico con aguja cónica; ventanas tripartitas de parteluz y travesaño, galerías en las plantas altas, miradores ochavados de tres plantas y terraza al río.
De una descripción de 1890: torre de 180 pies en el ángulo noreste, con la entrada debajo.
De una fotografía (Geograph 4771434, por Commons): cotas de cada planta, dibujo de la torre, orden de miradores y paños en Whitehall Place y silueta de los hastiales, a 26,9 píxeles por metro en la torre.
Del LiDAR de 1 m: azotea a 39, bordes a 35-37, patio cubierto a 24,5 y terraza a 9.
De la fotografía 21B.1 del London View Management Framework: hastiales y ejes del frente al río y cotas del campanario.
Estimado: plantas bajas al río y frente a Whitehall Court, que repiten las piezas de Whitehall Place, porche de la torre, muro de la terraza y todo lo que tapa el árbol de la foto.
"""
import math
import random

from mathutils import Matrix

import kit as k
import parts as p
from canada import deck, offset, rail, span
from mesh import Mesh
from metropole import prism, stack
from parts import LEAD, STONE, WALL, shift

SLATE = "pizarra"
L = lambda e, n: (e - 300, n - 1245)  # noqa: E731
BASE, PL, S1, BIG, S3, CORN, TOP, FLAT = 3.8, 9.1, 16.8, 23.2, 29.0, 32.0, 36.0, 39.1
SPIRE = L(321.2, 1267.4)
G, P = 6.2, 4.72  # ancho del cuerpo con mirador y del paño
NORTH = (L(317.5, 1269.0), L(286.5, 1255.2))
WEST = (L(283.9, 1249.6), L(278.9, 1227.3))
EAST = (L(313.9, 1220), L(323.9, 1264))
# reparto de cada frente: clase, inicio y ancho
ROWS = {
    "n": (NORTH, (("G", .4, 6.2), ("P", 6.6, 4.75), ("P", 11.35, 4.75), ("G", 16.1, 6.2), ("P", 22.3, 4.7), ("P", 27.0, 4.7))),
    "w": (WEST, (("P", 0, 5.0), ("P", 5.0, 5.0), ("G", 10.0, 6.2), ("P", 16.2, 6.65))),
    "e": (EAST, (("P", 0, 3.8), ("T", 3.8, 6.2), ("P", 10.0, 4.5), ("P", 14.5, 4.5), ("T", 19.0, 6.2), ("P", 25.2, 5.25), ("P", 30.45, 5.25), ("G", 35.7, 6.2))),
}
BAY = [(.35, 0), (1.5, -1.55), (4.7, -1.55), (5.85, 0)]


def cross(m, c, w, lo, hi, rng, y=0.0, lights=2, frame=.16):
    """Ventana de parteluces y travesaño de piedra. Devuelve el hueco, que abre quien hace el muro."""
    h = k.Hole(c, w, lo, hi)
    k.light(m, h, y + .24, rng, lights * 2, 6 if hi - lo > 3 else 4)
    bar = lo + (hi - lo) * .64
    for i in range(1, lights):
        x = c - w / 2 + w * i / lights
        m.box(x - .07, x + .07, y + .02, y + .26, lo, hi, STONE, "tdb")
    if hi - lo > 1.9:
        m.box(c - w / 2, c + w / 2, y + .02, y + .26, bar - .07, bar + .07, STONE, "lrb")
    if frame:
        k.architrave(m, h, y, frame, .06)
    return h


def post(m, x, y, z0, z1, r):
    """Columna corta y lisa de galería."""
    m.lathe([(r * 1.4, z0), (r * 1.4, z0 + .12), (r, z0 + .2), (r * .9, z1 - .3), (r * 1.3, z1 - .16), (r * 1.45, z1 - .14), (r * 1.45, z1)], (x, y), STONE, 6 if p.Detail.far else 10)


def panel(w, rng):
    """Paño entre miradores, con las seis plantas."""
    m, c = Mesh(), w / 2
    hole = k.Hole(c, 1.7, 5.4, 7.9)
    k.wall(m, 0, w, BASE, PL, 0, [hole], WALL, .3, STONE, 1.6, .5)
    k.light(m, hole, .22, rng, 4, 3)
    for z0, z1, lo, hi in ((PL, S1, 10.3, 14.7), (S1, BIG, 17.6, 22.0)):
        k.wall(m, 0, w, z0, z1, 0, [cross(m, c, 1.8, lo, hi, rng)], WALL, .32, STONE, 1.6)
        m.box(c - 1.2, c + 1.2, -.12, 0, hi + .2, hi + .36, STONE, "b")
        for s in (-1, 1):  # bajantes y pilastras lisas
            m.box(c + s * 1.95 - .16, c + s * 1.95 + .16, -.07, 0, z0 + .2, z1 - .1, STONE, "b")
    xs = [c + s * w * .235 for s in (-1, 1)]
    for z0, z1, lo, hi in ((BIG, S3, 25.5, 28.0), (S3, CORN, 29.7, 31.3), (CORN, TOP - .5, 33.4, 34.9)):
        k.wall(m, 0, w, z0, z1, 0, [cross(m, x, 1.15, lo, hi, rng, frame=.12) for x in xs], WALL, .32, STONE, 1.6)
        for x in (.12, c, w - .12) if lo < 33 else ():
            k.shaft(m, x, 0, max(z0, lo - .5), hi + .35, .24, .1)
    if not p.Detail.far:
        m.lathe([(.5, 33.3), (.5, 34.6), (.36, 34.95), (.02, 35.15)], (c, .32), "interior", 12)
    # ménsulas del balcón corrido
    n = 5
    for i in range(n):
        k.console(m, w * (i + .5) / n, 24.2, 0, .85, .62, STONE, .26)
    return m


def peaked(m, w, c):
    """Hastial triangular del frente al río: arco ciego, ventana doble, faldones cóncavos y edículo."""
    slope = [(c - .85 - (c - .95) * (1 - t) ** 1.25, TOP + 3.9 * t) for t in (i / 7 for i in range(8))]
    half = [(.1, TOP - .1), *slope, (c - .85, 41.0), (c - .6, 41.0), (c - .55, 41.6), (c, 41.9)]
    m.polygon([*half, *[(w - x, z) for x, z in half[-2::-1]]], 0, .5, STONE, True)
    for s in (-1, 1):
        x = c + s * .42
        m.box(x - .24, x + .24, -.03, 0, 37.9, 39.3, p.GLASS, "b")
        m.box(x - .34, x + .34, -.1, 0, 37.75, 37.9, STONE, "b")
        m.box(x - .34, x + .34, -.08, 0, 39.3, 39.45, STONE, "b")
        p.urn(m, c + s * (c - .25), .25, TOP, 1.3)
    line = [(c - 1.9 * math.cos(math.pi * i / 10), TOP + .1 + 1.25 * math.sin(math.pi * i / 10)) for i in range(11)]
    for (ax, az), (bx, bz) in zip(line, line[1:]):
        m.face([(ax, -.14, az), (bx, -.14, bz), (bx, -.14, bz + .24), (ax, -.14, az + .24)], STONE)
        m.face([(ax, -.14, az + .24), (bx, -.14, bz + .24), (bx, 0, bz + .24), (ax, 0, az + .24)], STONE)
        m.face([(bx, -.14, bz), (ax, -.14, az), (ax, 0, az), (bx, 0, bz)], STONE)
    k.string(m, [(0, 0), (w, 0)], TOP - .05, .14, .2)
    k.string(m, [(c - .85, 0), (c + .85, 0)], 39.95, .12, .18)
    m.lathe([(.3, 41.75), (.3, 41.9), (.16, 42.0), (.24, 42.3), (.02, 42.6)], (c, .25), STONE, 8)
    for a, b in (((.4, 36.3), (c, 40.8)), ((c, 40.8), (w - .4, 36.3))):
        m.face([(a[0], .5, a[1]), (b[0], .5, b[1]), (b[0], 7.5, b[1]), (a[0], 7.5, a[1])], SLATE)
    m.face([(w - .4, 7.5, 36.3), (.4, 7.5, 36.3), (c, 7.5, 40.8)], SLATE)


def pavilion(w, rng, plain=False):
    """Cuerpo de hastial con mirador ochavado de tres plantas y galería encima."""
    m, c = Mesh(), w / 2
    # muro del fondo, visible solo desde la galería hacia arriba
    m.wall(0, w, BASE, BIG, 0, [(BAY[0][0], BAY[3][0], BASE, BIG)], WALL, 2)
    for (a, b), wide in zip(zip(BAY, BAY[1:]), (1.05, 2.3, 1.05)):
        at, length = span(a, b)
        part, q = Mesh(), length / 2
        low = k.Hole(q, wide * .8, 5.4, 7.9)
        k.wall(part, 0, length, BASE, PL, 0, [low], WALL, .3, STONE, 1.6, .5)
        k.light(part, low, .22, rng, 2 if wide < 2 else 4, 3)
        for z0, z1, lo, hi in ((PL, S1, 10.3, 14.7), (S1, BIG + .3, 17.6, 22.0)):
            k.wall(part, 0, length, z0, z1, 0, [cross(part, q, wide, lo, hi, rng, lights=1 if wide < 2 else 2, frame=.14)], WALL, .32, STONE, 1.6)
        # galería: antepecho de balaustres, y arriba cornisa con otro antepecho
        rail(part, [(0, 0), (length, 0)], 24.6, 25.5, every=9, pitch=.3, pier=.3)
        rail(part, [(0, 0), (length, 0)], 28.9, 29.85, every=9, pitch=.3, pier=.3)
        m.add(part, at)
    for x, y in BAY[1:3]:
        for d in (0, .75 if x < c else -.75):
            post(m, x + d + (.1 if x < c else -.1), y + .3, 25.5, 28.1, .17)
    m.sweep([(0, 23.3), (.1, 23.4), (.1, 23.7), (.32, 24.0), (.42, 24.35), (.42, 24.55), (0, 24.65)], BAY, STONE, caps=False)
    m.sweep([(0, 28.1), (.06, 28.12), (.06, 28.4), (.22, 28.6), (.3, 28.75), (.3, 28.9), (0, 28.95)], BAY, STONE, caps=False)
    m.face([(x, y, 24.62) for x, y in BAY], LEAD)
    m.face([(x, y, 28.95) for x, y in BAY], LEAD)
    m.face([(x, y, 28.1) for x, y in BAY[::-1]], STONE)
    m.sweep([(0, 28.9), (0, 28.1), (-.45, 28.1)], BAY, STONE, caps=False)
    k.wall(m, 0, w, BIG, S3, 0, [cross(m, c + s * 1.35, 1.3, 25.0, 27.9, rng, frame=.12) for s in (-1, 1)], WALL, .32, STONE, 1.6)
    k.wall(m, 0, w, S3, CORN, 0, [cross(m, c + s * 1.35, 1.2, 29.9, 31.4, rng, frame=.12) for s in (-1, 1)], WALL, .32, STONE, 1.6)
    k.wall(m, 0, w, CORN, TOP, 0, [cross(m, c, 2.5, 33.3, 35.0, rng, lights=3, frame=.14), *(cross(m, c + s * 2.35, .75, 33.4, 34.9, rng, lights=1, frame=.1) for s in (-1, 1))], WALL, .32, STONE, 1.6)
    for x in (.18, 1.35, w - 1.35, w - .18):
        k.shaft(m, x, 0, CORN + 1, TOP - .1, .3, .12)
    if plain:
        peaked(m, w, c)
        return m
    p.pediment(m, c, 35.35, 2.9, -.05, .3, True)
    # hastial con hombros curvos y edículo
    arcs = [(.45 + 1.25 * math.sin(q), 37.0 + 1.5 * (1 - math.cos(q))) for q in (math.pi * i / 12 for i in range(7))]
    half = [(0, TOP), (0, 37.0), *arcs, (1.7, 39.6), (2.05, 39.6), (2.05, 41.3), (2.45, 42.2), (c, 42.75)]
    m.polygon([*half, *[(w - x, z) for x, z in half[-2::-1]]], 0, .5, STONE, True)
    for s in (-1, 1):
        p.urn(m, c + s * (c - .3), .25, 37.0, 1.5)
        k.shaft(m, c + s * .95, 0, 39.75, 41.2, .24, .1)
        k.shaft(m, c + s * 1.3, 0, TOP + .3, 38.6, .26, .1)
        for z0, z1 in ((37.0, 38.3), (39.9, 41.0)):
            m.box(c + s * .42 - .32, c + s * .42 + .32, -.03, 0, z0, z1, p.GLASS, "b")
            m.box(c + s * .42 - .42, c + s * .42 + .42, -.1, 0, z0 - .12, z0, STONE, "b")
            m.box(c + s * .42 - .42, c + s * .42 + .42, -.08, 0, z1, z1 + .14, STONE, "b")
    for z, a in ((TOP + .05, w), (38.75, 3.0), (39.6, 2.5)):
        k.string(m, [(c - a / 2, 0), (c + a / 2, 0)], z, .14, .2)
    p.pediment(m, c, 41.25, 2.1, -.05, .4, False)
    p.urn(m, c, .25, 42.6, 1.0)
    # tejado a dos aguas detrás del hastial
    for a, b in (((.3, 36.4), (c, 41.4)), ((c, 41.4), (w - .3, 36.4))):
        m.face([(a[0], .5, a[1]), (b[0], .5, b[1]), (b[0], 8, b[1]), (a[0], 8, a[1])], SLATE)
    m.face([(w - .3, 8, 36.4), (.3, 8, 36.4), (c, 8, 41.4)], SLATE)
    return m


def tower():
    """Torre de doce caras: fuste con arcos ciegos, friso calado, campanario gótico, balaustrada, aguja y linterna."""
    m, n = Mesh(), 12
    low, high = 3.75, 4.02
    wide = lambda r: 2 * r * math.tan(math.pi / n)  # noqa: E731
    rng = random.Random(1887)
    shaft, crown = [Mesh(), Mesh()], Mesh()
    for j, part in enumerate(shaft):
        w = wide(low)
        c = w / 2
        slits = [k.Hole(c, .36, z, z + 1.15) for z in (7.0, 11.2, 15.6, 20.2, 24.6, 28.2)] if j else []
        k.wall(part, 0, w, BASE, 32.9, 0, slits, WALL, .22, STONE, 1.7)
        for h in slits:
            part.box(h.x - .18, h.x + .18, .14, .2, h.z0, h.spring, p.GLASS, "b")
            k.architrave(part, h, 0, .1, .05)
        for x0, x1 in ((0, .2), (w - .2, w)):
            part.box(x0, x1, -.16, 0, 9.3, 30.9, STONE, "b")
        # arco ciego y enjutas hasta el vuelo del cuerpo alto
        half = c - .2
        out = [(c - half * math.cos(math.pi * i / 10), 30.9 + half * math.sin(math.pi * i / 10)) for i in range(11)]
        for (ax, az), (bx, bz) in zip(out, out[1:]):
            part.face([(ax, -.16, az), (bx, -.16, bz), (bx, -.16, 32.4), (ax, -.16, 32.4)], STONE)
            part.face([(ax, -.16, az), (ax, 0, az), (bx, 0, bz), (bx, -.16, bz)], STONE)
        for x0, x1 in ((0, .2), (w - .2, w)):
            part.face([(x0, -.16, 30.9), (x1, -.16, 30.9), (x1, -.16, 32.4), (x0, -.16, 32.4)], STONE)
    w = wide(high)
    c = w / 2
    slot = k.Hole(c, .5, 33.7, 34.75, .25)
    k.wall(crown, 0, w, 32.9, 36.6, 0, [slot], WALL, .3, STONE, 1.7)
    k.light(crown, slot, .2, rng, 1, 3)
    k.archivolt(crown, slot, 0, .12, .05, False)
    # friso calado
    crown.wall(0, w, 36.6, 40.4, 0, [], WALL, 2)
    crown.box(c - .72, c + .72, -.02, 0, 37.7, 39.6, "interior", "b")
    for a, b in (((-.72, 37.7), (.72, 39.6)), ((-.72, 39.6), (.72, 37.7)), ((-.72, 38.65), (0, 39.6)), ((0, 39.6), (.72, 38.65)), ((.72, 38.65), (0, 37.7)), ((0, 37.7), (-.72, 38.65))):
        crown.tube([(c + a[0], -.07, a[1]), (c + b[0], -.07, b[1])], .075, STONE, 4)
    for x0, x1, z0, z1 in ((-.84, .84, 37.55, 37.7), (-.84, .84, 39.6, 39.75), (-.84, -.72, 37.7, 39.6), (.72, .84, 37.7, 39.6)):
        crown.box(c + x0, c + x1, -.12, 0, z0, z1, STONE, "b")
    # ventana del campanario: dos luces y rosetón
    h = k.Hole(c, 1.2, 40.9, 44.3, .75)
    k.wall(crown, 0, w, 40.4, 46.3, 0, [h], WALL, .4, STONE, 1.7)
    k.light(crown, h, .32, rng, 2, 6, STONE)
    k.archivolt(crown, h, 0, .16, .08, False)
    for x in (-.6, 0, .6):
        crown.box(c + x - .06, c + x + .06, .06, .24, 40.9, 44.0, STONE, "db")
    for x in (-.3, .3):
        crown.tube([(c + x + .28 * math.cos(math.pi * i / 6), .14, 43.7 + .42 * math.sin(math.pi * i / 6)) for i in range(7)], .05, STONE, 4)
    crown.tube([(c + .22 * math.cos(math.pi * i / 5), .14, 44.5 + .22 * math.sin(math.pi * i / 5)) for i in range(11)], .05, STONE, 4)
    for x in (0, w):
        crown.lathe([(.17, 40.6), (.17, 40.9), (.1, 41.0), (.1, 44.6), (.17, 44.8), (.17, 45.1), (.02, 45.6)], (x, 0), STONE, 6)
    for i in range(n):
        at = Matrix.Rotation(2 * math.pi * i / n, 4, "Z")
        # las caras del suroeste quedan dentro del edificio
        a = math.degrees(2 * math.pi * i / n) % 360  # 0 mira al sur; crece hacia el este
        if not 240 < a < 335:
            m.add(shaft[1 if i % 2 == 0 else 0], at @ shift(-wide(low) / 2, -low))
        m.add(crown, at @ shift(-w / 2, -high))
    ring = lambda r: [(r / math.cos(math.pi / n) * math.sin(2 * math.pi * (i + .5) / n), -r / math.cos(math.pi / n) * math.cos(2 * math.pi * (i + .5) / n)) for i in range(n)]  # noqa: E731
    for r, prof in ((low, [(0, 4), (.35, 4), (.35, 5.2), (.2, 5.4), (.2, 8.7), (.32, 8.9), (.32, 9.2), (0, 9.4)]), (low, [(.16, 32.3), (.2, 32.35), (.42, 32.75), (.42, 32.95), (.27, 33.1)]),
                    (high, [(0, 33.3), (.12, 33.4), (.12, 33.6), (0, 33.7)]), (high, [(0, 36.4), (.16, 36.55), (.16, 36.75), (0, 36.9)]), (high, [(0, 40.1), (.1, 40.15), (.24, 40.4), (.24, 40.6), (0, 40.75)]),
                    (high, [(0, 45.7), (.1, 45.8), (.1, 46.1), (.34, 46.5), (.5, 46.65), (.5, 47.0), (-.3, 47.05)])):
        m.sweep(prof, ring(r), STONE, closed=True, caps=False)
    rail(m, ring(high + .3), 47.0, 48.1, True, every=9, pitch=.3, pier=.3)
    for x, y in ring(high + .28):
        m.lathe([(.16, 47.0), (.16, 48.3), (.2, 48.35), (.02, 48.8)], (x, y), STONE, 6)
    deck(m, ring(high + .2), 47.05)
    m.lathe([(3.55, 47.05), (3.45, 47.5), (1.15, 53.7), (1.2, 53.75)], (0, 0), SLATE, 12, True)
    m.lathe([(1.3, 53.6), (1.3, 53.9), (.98, 54.1), (.92, 55.8), (1.12, 55.95), (1.12, 56.15), (.8, 56.3), (.74, 57.4), (.95, 57.55), (.95, 57.7), (.72, 58.0), (.5, 58.5), (.14, 58.9), (.1, 59.2), (.16, 59.3), (.02, 59.5)], (0, 0), LEAD, 12, True)
    for i in range(6):
        a = 2 * math.pi * i / 6
        m.lathe([(.09, 54.1), (.07, 55.7), (.12, 55.8)], (1.08 * math.cos(a), 1.08 * math.sin(a)), LEAD, 5)
    # porche: puerta en arco y galería de dos columnas encima
    porch = Mesh()
    d = low + 2.0
    door = k.Hole(0, 1.7, BASE, 6.9, .85)
    k.wall(porch, -2.0, 2.0, BASE, 9.1, -d, [door], WALL, .5, STONE, 1.6, .5)
    k.door(porch, door, -d + .35, rng, "roble", (2, 3))
    k.archivolt(porch, door, -d, .4, .12)
    for s in (-1, 1):
        q = [(s * 2, -d, BASE), (s * 2, -low + .3, BASE), (s * 2, -low + .3, 9.1), (s * 2, -d, 9.1)]
        porch.face(q if s > 0 else q[::-1], WALL)
        for x in (1.75, .6):
            post(porch, s * x, -d + .3, 10.0, 13.0, .19)
    path = [(-2, -low), (-2, -d), (2, -d), (2, -low)]
    porch.sweep([(0, 9.0), (.2, 9.2), (.2, 9.45), (0, 9.5)], path, STONE, caps=False)
    deck(porch, path, 9.5)
    rail(porch, path, 9.3, 10.0, every=9, pitch=.3, pier=.3)
    k.cornice(porch, path, 13.0, 14.1, .3, STONE, 0, False, .4)
    deck(porch, path, 14.15)
    deck(porch, path, 13.0, mat=STONE)
    m.add(porch, Matrix.Rotation(math.radians(125), 4, "Z"))
    # cotas del cuerpo alto, según la fotografía 21B.1 del London View Management Framework
    marks = ((36.9, 36.9), (40.4, 39.7), (46.3, 44.7), (48.8, 47.2), (53.7, 53.7), (99, 99))

    def level(z):
        for (a, u), (b, v) in zip(marks, marks[1:]):
            if a <= z <= b:
                return u + (z - a) * (v - u) / (b - a)
        return z

    m.verts = [(x, y, level(z)) for x, y, z in m.verts]
    return m


def corner(m, rng):
    """Chaflán entre Whitehall Place y Whitehall Court."""
    pts = [L(288.6, 1256.1), L(285.6, 1255.4), L(283.1, 1252.6), L(283.9, 1249.6)]
    for a, b in zip(pts, pts[1:]):
        at, w = span(a, b)
        part, c = Mesh(), w / 2
        rows = ((BASE, PL, 5.4, 7.9), (PL, S1, 10.3, 14.7), (S1, BIG, 17.6, 22.0), (BIG, S3, 25.5, 28.0), (S3, CORN, 29.7, 31.3), (CORN, TOP - .5, 33.4, 34.9))
        for i, (z0, z1, lo, hi) in enumerate(rows):
            k.wall(part, 0, w, z0, z1, 0, [cross(part, c, 1.35, lo, hi, rng, frame=.13)], WALL, .32, STONE, 1.6, 0 if i else .5)
        m.add(part, at)
    return pts


def fronts():
    """Línea continua de las tres fachadas, sin miradores, y sus cuerpos de hastial."""
    n, w = NORTH, WEST
    return [n[0], L(288.6, 1256.1), L(285.6, 1255.4), L(283.1, 1252.6), w[0], w[1]], [EAST[0], EAST[1]]


def roof(line, river):
    m, rng = Mesh(), random.Random(6)
    south = [WEST[1], L(306.9, 1221), EAST[0]]
    hall = [*line, *south[1:], EAST[1]]  # antihorario: norte, oeste, sur y este
    yard = [L(294, 1246), L(294, 1231.5), L(305, 1229.5), L(306, 1246)]
    # mansarda en los tres frentes y medianera al sur
    r0, r1, r2 = hall, offset(hall, -.7, False), offset(hall, -2.1, False)
    n = len(hall)
    for i in range(n - 1):
        if i in (5, 6):
            continue
        for (qa, za), (qb, zb) in (((r0, TOP), (r1, TOP)), ((r1, TOP), (r2, FLAT))):
            m.face([(*qa[i], za), (*qa[i + 1], za), (*qb[i + 1], zb), (*qb[i], zb)], SLATE if zb > za else LEAD)
    top = [r2[0], *r2[1:5], (r2[5][0], hall[5][1]), hall[6], (r2[7][0], hall[7][1]), r2[8]]
    deck(m, top, FLAT, [yard])
    for a, b in zip(yard, [*yard[1:], yard[0]]):  # patio cubierto
        at, w = span(b, a)
        part = Mesh()
        part.wall(0, w, 24.4, FLAT, 0, [], "ladrillo_gris", 3)
        for i in range(0 if p.Detail.far else max(1, round(w / 3))):
            for z in (26, 30, 34):
                x = w * (i + .5) / max(1, round(w / 3))
                part.box(x - .5, x + .5, -.03, 0, z, z + 1.8, "vidrio_claro", "b")
                part.box(x - .6, x + .6, -.06, 0, z - .14, z, STONE, "b")
        m.add(part, at)
    deck(m, yard, 24.5)
    q = [L(296.5, 1243), L(296.5, 1234), L(303, 1233), L(303, 1243)]
    prism(m, q, 24.5, 25.2, "blanco", "vidrio_claro")
    # medianera con Whitehall Court
    for a, b in zip(south, south[1:]):
        m.face([(*a, BASE), (*b, BASE), (*b, FLAT), (*a, FLAT)], WALL)
    # buhardillas en los paños
    for (a, b), row in ROWS.values():
        at, _ = span(a, b)
        part = Mesh()
        for kind, x, w in row:
            if kind == "P":
                k.dormer(part, x + w / 2, .95, TOP + .1, 1.7, 2.3, rng, 2.2, "curvo", cols=2)
        m.add(part, at)
    # chimeneas y casetones de azotea
    for (e, nn), h in (((308, 1259), 43.3), ((294, 1254), 43.3), ((285.5, 1245), 42.8), ((286, 1231), 43.0), ((314.5, 1246), 43.0), ((311, 1231), 43.0)):
        stack(m, shift(*L(e, nn)), 0, 0, FLAT - 1, h, 2.6, 1.1)
    for e, nn, w, d, h in ((287, 1236, 5, 7, 41.6), (299, 1224.5, 9, 4, 41.4), (298, 1250, 8, 4, 40.6)):
        prism(m, [L(e, nn), L(e + w, nn), L(e + w, nn + d), L(e, nn + d)], FLAT, h, WALL)
    return m


def terrace():
    """Terraza al río y su muro."""
    m = Mesh()
    ring = [L(313.9, 1220), L(323.8, 1218.2), L(335.4, 1269.5), L(326.2, 1270.2), L(323.9, 1264)]
    top = 8.6
    deck(m, ring, top, mat=STONE)
    for a, b in zip(ring[:4], ring[1:4]):
        to, w = span(a, b)
        part, n = Mesh(), max(1, round(w / 4.2))
        rng = random.Random(9)
        holes = [k.Hole(w * (i + .5) / n, 1.7, 4.9, 6.5, .85) for i in range(n)]
        k.wall(part, 0, w, 3.4, top - .3, 0, holes, WALL, .35, STONE, 1.7, .5)
        for h in holes:
            k.light(part, h, .26, rng, 3, 4)
            p.keystone(part, h.x, 7.3, 7.9, .32, -.08, 0)
        m.add(part, to)
    m.sweep([(0, top - .4), (.1, top - .35), (.25, top - .12), (.25, top), (0, top + .02)], ring[:4], STONE, caps=False)
    rail(m, ring[:4], top, top + 1.05, every=4.2, pitch=.42)
    return m


def build(define, put):
    rng, made = random.Random(1884), {}
    make = {"P": lambda: panel(P, random.Random(5)), "G": lambda: pavilion(G, random.Random(6)), "T": lambda: pavilion(G, random.Random(6), True)}
    size = {"P": P, "G": G, "T": G}
    trim = Mesh()
    for (a, b), row in ROWS.values():
        at, _ = span(a, b)
        for kind, x, w in row:
            q = at @ shift(x) @ Matrix.Diagonal((w / size[kind], 1, 1, 1))
            key = f"liberal_{kind}"
            put(key, q) if key in made else define(key, make[kind](), q)
            made[key] = True
    corner(trim, rng)
    at, _ = span(*EAST)  # paño ciego contra la torre
    blind = Mesh()
    blind.wall(41.9, 45.1, BASE, TOP - .5, 0, [], WALL, 2)
    trim.add(blind, at)
    line, river = fronts()
    for path in (line, river):
        trim.sweep([(0, PL - .35), (.1, PL - .3), (.22, PL - .1), (.22, PL + .1), (0, PL + .2)], path, STONE, caps=False)
        k.string(trim, path, S1 - .25, .16, .4)
        trim.sweep([(0, 22.7), (.08, 22.75), (.08, 23.1)], path, STONE, caps=False)
        trim.sweep([(0, 24.15), (.62, 24.2), (.7, 24.3), (.7, 24.55), (0, 24.6)], path, STONE, caps=False)
        k.string(trim, path, S3 - .1, .12, .3)
        k.cornice(trim, path, CORN - .35, CORN + .6, .6, STONE, .45, True, .3)
        trim.sweep([(0, TOP - .5), (.12, TOP - .45), (.12, TOP - .2), (0, TOP - .1), (0, TOP), (-.75, TOP), (-.75, TOP - .6)], path, STONE, caps=False)
    # antepecho del balcón corrido, solo en los paños
    for (a, b), row in ROWS.values():
        at, _ = span(a, b)
        part = Mesh()
        for kind, x, w in row:
            if kind == "P":
                rail(part, [(x, -.62), (x + w, -.62)], 24.55, 25.35, every=9, pitch=.32, pier=.3)
        trim.add(part, at)
    define("liberal_fajas", trim, shift())
    define("liberal_cubierta", roof(line, river), shift())
    define("liberal_torre", tower(), shift(*SPIRE))
    define("liberal_terraza", terrace(), shift())
