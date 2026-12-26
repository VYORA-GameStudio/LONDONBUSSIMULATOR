"""St Martin-in-the-Fields (James Gibbs, 1721-1726) y el pabellón de vidrio de la cripta. Local propio: fachada al oeste hacia -Y, X al sur y Z sobre el nivel del mar.

De Overture: planta. Del LiDAR de 1 m: piso (14,5), aleros (27,7), cumbrera (32) y silueta de la torre. De la documentación: altura de la aguja (59 m), orden corintio,
pórtico de seis columnas y cinco tramos entre columnas exentas pareadas. De fotografías: cuerpos de la torre, reloj azul, huecos con sillares resaltados. Estimado: molduras y despieces.
"""
import math
import random

from mathutils import Matrix

import kit as k
import parts as p
from admiralty import gable, oculus
from mesh import Mesh
from parts import DARK, LEAD, STONE, WALL, shift

FLOOR, NECK, CORN, TOP, GROUND = 14.6, 25.1, 27.1, 28.4, 12.7
HALF, WEST, EAST, SIDE = 9.5, 7.2, 49.3, 12.6  # semiancho del pórtico, principio y fin de la nave, semiancho de la nave
FRAME = Matrix(((-.2425, .9701, 0, 89.9), (-.9701, -.2425, 0, 99.8), (0, 0, 1, 0), (0, 0, 0, 1)))
COLUMN = .58


def gibbs(m, h, y):
    """Recuadro de Gibbs: jambas con sillares alternos y dovelas."""
    k.archivolt(m, h, y, .24, .07, True) if h.curve else k.architrave(m, h, y, .24, .07, 0)
    n = max(3, round((h.spring - h.z0) / .52)) if h.curve else 5
    top = h.spring if h.curve else h.box[3]
    for s in (-1, 1):
        for i in range(n):
            if i % 2 == 0:
                z = h.z0 + (top - h.z0) * i / n
                x = h.x + s * (h.w / 2 + .16)
                m.box(x - .24, x + .24, y - .14, y, z, z + (top - h.z0) / n, STONE, "b")


def window_pair(m, x, y, rng):
    low = k.Hole(x, 1.55, 15.9, 18.1, .28, False)
    high = k.Hole(x, 1.9, 19.6, 23.9, .95)
    return low, high


def dress(m, low, high, y, rng):
    for h, c, r in ((low, 3, 3), (high, 4, 6)):
        k.light(m, h, y + .08, rng, c, r)
        gibbs(m, h, y)
        m.box(h.x - h.w / 2 - .4, h.x + h.w / 2 + .4, y - .2, y, h.z0 - .22, h.z0, STONE, "b")


def side():
    """Costado de la nave: cinco tramos con pilastras entre dos cuerpos con columnas exentas en nicho."""
    m, rng, w = Mesh(), random.Random(1726), EAST - WEST
    end, bay = 5.6, (w - 11.2) / 5
    for a in (0, w - end):
        c = a + end / 2
        h = window_pair(m, c, 1.0, rng)
        k.wall(m, a + .9, a + end - .9, FLOOR, 19, 1.0, h[:1], WALL, .3, STONE, 1.6)
        k.wall(m, a + .9, a + end - .9, 19, NECK, 1.0, h[1:], WALL, .3, STONE, 1.6)
        dress(m, *h, 1.0, rng)
        for x0, x1 in ((a, a + .9), (a + end - .9, a + end)):
            k.wall(m, x0, x1, FLOOR, NECK, 0, [], WALL, 0)
        m.face([(a + .9, 0, FLOOR), (a + .9, 1, FLOOR), (a + .9, 1, NECK), (a + .9, 0, NECK)], WALL)
        m.face([(a + end - .9, 1, FLOOR), (a + end - .9, 0, FLOOR), (a + end - .9, 0, NECK), (a + end - .9, 1, NECK)], WALL)
        for x in (a + 1.55, a + end - 1.55):
            p.column(m, x, .32, FLOOR, NECK, .52, 24, 0)
        for x in (a + .45, a + end - .45):
            p.pilaster(m, x, .95, -.18, .18, FLOOR, NECK, 1.2)
        m.face([(a + .9, 0, NECK), (a + .9, 1, NECK), (a + end - .9, 1, NECK), (a + end - .9, 0, NECK)][::-1], STONE)
    holes = [window_pair(m, end + bay * (i + .5), 0, rng) for i in range(5)]
    k.wall(m, end, w - end, FLOOR, 19, 0, [h[0] for h in holes], WALL, .3, STONE, 1.6)
    k.wall(m, end, w - end, 19, NECK, 0, [h[1] for h in holes], WALL, .3, STONE, 1.6)
    for i, h in enumerate(holes):
        dress(m, *h, 0, rng)
        if i:
            p.pilaster(m, end + bay * i, 1.05, -.2, .2, FLOOR, NECK, 1.2)
    m.sweep([(.3, GROUND), (.3, FLOOR - .5), (.14, FLOOR - .3), (.14, FLOOR), (-.1, FLOOR)], [(0, 0), (w, 0)], STONE)
    k.cornice(m, [(0, 0), (w, 0)], NECK, CORN, .85, STONE, .62, False, .45)
    n = 7
    k.balustrade(m, (0, w), .1, CORN + .02, TOP - CORN, [w * i / n for i in range(1, n)], .32, STONE, .7)
    return m


def portico():
    m, rng = Mesh(), random.Random(6)
    xs = [-8.75 + 3.5 * i for i in range(6)]
    for x in xs:
        p.column(m, x, .8, FLOOR, NECK, COLUMN, 28, 0)
    for s in (-1, 1):
        p.column(m, s * 8.75, 4.0, FLOOR, NECK, COLUMN, 28, 0)
        p.pilaster(m, s * 8.75, 1.1, WEST - .2, .2, FLOOR, NECK, 1.25)
        for x in (1.75, 5.25):
            p.pilaster(m, s * x, 1.0, WEST - .2, .2, FLOOR, NECK, 1.25)
        h = window_pair(m, s * 11, WEST, rng)
        k.wall(m, *sorted((s * HALF, s * SIDE)), FLOOR, 19, WEST, h[:1], WALL, .3, STONE, 1.6)
        k.wall(m, *sorted((s * HALF, s * SIDE)), 19, NECK, WEST, h[1:], WALL, .3, STONE, 1.6)
        dress(m, *h, WEST, rng)
    doors = [k.Hole(x, 1.9 if x else 2.1, FLOOR, 18.3 if x else 18.9, .4, False) for x in (-7.0, -3.5, 0, 3.5, 7.0)]
    upper = [k.Hole(x, 1.6, 20.2, 23.6, .8) for x in (-7.0, -3.5, 0, 3.5, 7.0)]
    k.wall(m, -HALF, HALF, FLOOR, 19.4, WEST, doors, WALL, .35, STONE, 1.6)
    k.wall(m, -HALF, HALF, 19.4, NECK, WEST, upper, WALL, .3, STONE, 1.6)
    for h in doors:
        gibbs(m, h, WEST)
        m.box(h.box[0], h.box[1], WEST + .3, WEST + .35, FLOOR, h.box[3], DARK, "b")
        for s in (-1, 1):
            m.box(h.x + s * h.w / 4 - h.w / 4 + .03, h.x + s * h.w / 4 + h.w / 4 - .03, WEST + .2, WEST + .3, FLOOR, h.box[3] - .75, "roble", "b")
    for h in upper:
        k.light(m, h, WEST + .08, rng, 3, 5)
        gibbs(m, h, WEST)
    m.face([(-HALF, 0, FLOOR), (HALF, 0, FLOOR), (HALF, WEST + .4, FLOOR), (-HALF, WEST + .4, FLOOR)], STONE)
    around = [(-HALF - .4, WEST), (-HALF - .4, -.4), (HALF + .4, -.4), (HALF + .4, WEST)]
    n = 11  # gradas por tres lados
    profile = [(.36 * n, GROUND)]
    for i in range(n, 0, -1):
        z = FLOOR - (FLOOR - GROUND) * i / n
        profile += [(.36 * i, z), (.36 * i, z + (FLOOR - GROUND) / n)]
    m.sweep([*profile, (0, FLOOR), (-.5, FLOOR)], around, "granito_claro")
    path = [(-HALF, WEST - .9), (-HALF, 0), (HALF, 0), (HALF, WEST - .9)]
    k.cornice(m, path, NECK, CORN, .85, STONE, .62, False, .45)
    for s in (-1, 1):
        k.cornice(m, [(-SIDE, WEST + 2), (-SIDE, WEST), (-HALF, WEST)] if s < 0 else [(HALF, WEST), (SIDE, WEST), (SIDE, WEST + 2)], NECK, CORN, .85, STONE, .62, False, .45)
        k.balustrade(m, tuple(sorted((s * (HALF + .3), s * SIDE))), WEST + .1, CORN + .02, TOP - CORN, (), .32, STONE, .7)
    m.face([(-HALF, WEST, NECK), (HALF, WEST, NECK), (HALF, 0, NECK), (-HALF, 0, NECK)], STONE)
    for i in range(5):
        m.box(-7.0 + 3.5 * i - .3, -7.0 + 3.5 * i + .3, 1.4, WEST, NECK - .3, NECK, STONE, "t")
    gable(m, 0, CORN - .1, HALF + .1, 4.4, 0, WEST)
    if not p.Detail.far:  # armas reales, masa sin rasgos: escudo entre dos soportes
        p.cartouche(m, 0, 28.9, -.02, 1.9, 1.5)
        for s in (-1, 1):
            for x, z, r in ((1.35, 28.4, .3), (1.5, 28.95, .32), (1.3, 29.5, .24), (1.95, 28.1, .24), (2.5, 27.95, .18)):
                p.blob(m, (s * x, -.04, z), r, 1.0, 7)
    return m


def tower():
    """Torre: dado con óculo, campanario, cuerpo del reloj, templete de ocho lados y aguja."""
    m, rng = Mesh(), random.Random(59)
    c = (0, 11.0)
    square = lambda r: [(-r, -r), (r, -r), (r, r), (-r, r)]  # noqa: E731
    base = Mesh()
    levels = [(4.2, 28, 38.4), (3.85, 39.3, 45.9), (3.25, 46.9, 51.0)]
    for i, (r, z0, z1) in enumerate(levels):
        face = Mesh()
        holes = [k.Hole(0, 2.0, 40.6, 44.9, 1.0)] if i == 1 else []
        k.wall(face, -r, r, z0, z1, 0, holes, WALL, .35, STONE, 1.6)
        if i == 0:
            oculus(face, 0, 34.9, 1.15, 0)
            k.panel(face, -r + .5, r - .5, 32.6, 37.4, 0)
        elif i == 1:
            h = holes[0]
            gibbs(face, h, 0)
            face.box(h.box[0], h.box[1], .3, .35, h.z0, h.box[3], DARK, "b")
            for j in range(12):
                z = h.z0 + .15 + 3.9 * j / 12
                face.face([(h.box[0], .28, z + .22), (h.box[0], .1, z), (h.box[1], .1, z), (h.box[1], .28, z + .22)][::-1], STONE)
            for s in (-1, 1):
                for x in (r - .4, r - 1.35):
                    k.shaft(face, s * x, 0, z0, z1, .68, .14, cap=.5, order="jonico")
        else:
            seg = 16 if p.Detail.far else 40
            dial = Mesh()
            dial.lathe([(.001, .1), (1.35, .1)], (0, 0), "esfera_azul", seg)
            dial.lathe([(1.3, .12), (1.42, .2), (1.55, .2), (1.62, 0)], (0, 0), STONE, seg)
            for j in range(12):
                a = math.pi / 6 * j
                dial.tube([(1.0 * math.cos(a), 1.0 * math.sin(a), .12), (1.24 * math.cos(a), 1.24 * math.sin(a), .12)], .035, "dorado", 4)
            for a, l in ((math.radians(60), .72), (math.radians(-30), 1.05)):
                dial.tube([(-.2 * math.cos(a), -.2 * math.sin(a), .15), (l * math.cos(a), l * math.sin(a), .15)], .04, "dorado", 4)
            face.add(dial, Matrix.Translation((0, 0, 49.0)) @ Matrix.Rotation(math.pi / 2, 4, "X"))
            for s in (-1, 1):
                k.shaft(face, s * (r - .35), 0, z0, z1, .6, .12, cap=.4)
        for q in range(4):
            base.add(face, Matrix.Rotation(math.pi / 2 * q, 4, "Z") @ Matrix.Translation((0, -r, 0)))
    ring = lambda r, prof: base.sweep(prof, square(r), STONE, closed=True)  # noqa: E731
    ring(4.2, [(.0, 38.0), (.1, 38.1), (.1, 38.4), (.5, 38.7), (.5, 38.95), (.1, 39.1), (-.4, 39.4)])
    ring(3.85, [(0, 45.6), (.1, 45.7), (.1, 46.1), (.6, 46.45), (.6, 46.75), (-.7, 46.95)])
    ring(3.25, [(0, 50.7), (.1, 50.8), (.1, 51.1), (.5, 51.4), (.5, 51.65), (-1.2, 51.85)])
    for sx in (-1, 1):
        for sy in (-1, 1):
            p.urn(base, sx * 3.75, sy * 3.75, 46.75, 2.2)
            p.urn(base, sx * 2.95, sy * 2.95, 51.7, 1.7)
    # templete: ocho pilares con arcos y columnas adosadas
    r8, inner = 2.55, 2.55 * math.cos(math.pi / 8)
    m8 = Mesh()
    w = 2.55 * math.sin(math.pi / 8)
    h = k.Hole(0, 1.05, 52.6, 56.1, .52)
    k.wall(m8, -w, w, 51.8, 57.2, 0, [h], WALL, .45, STONE, 1.6)
    k.archivolt(m8, h, 0, .15, .06, True)
    for q in range(8):
        base.add(m8, Matrix.Rotation(math.pi / 4 * q, 4, "Z") @ Matrix.Translation((0, -inner, 0)))
        a = math.pi / 4 * q + math.pi / 8
        p.column(base, 2.75 * math.cos(a), 2.75 * math.sin(a), 51.85, 57.0, .24, 14)
    base.lathe([(1.2, 51.9), (1.2, 57.1)], (0, 0), DARK, 8)
    oct_ = lambda r: [(r * math.cos(math.pi / 8 + math.pi / 4 * i), r * math.sin(math.pi / 8 + math.pi / 4 * i)) for i in range(8)]  # noqa: E731
    base.sweep([(.3, 57.0), (.42, 57.1), (.42, 57.4), (.8, 57.7), (.8, 57.9), (-.5, 58.15)], oct_(r8), STONE, closed=True)
    for x, y in oct_(2.85):
        p.urn(base, x, y, 57.9, 1.3)
    # arranque cóncavo y aguja con óculos
    base.lathe([(2.5, 58.0), (2.05, 58.5), (1.8, 59.4), (1.72, 60.2), (1.95, 60.4), (1.95, 60.6), (1.6, 60.75), (.34, 70.2), (.42, 70.3), (.42, 70.45), (.2, 70.6)], (0, 0), STONE, 8, flat=True)
    if not p.Detail.far:
        for z in (59.2, 61.9, 63.7, 65.5, 67.2):
            r = (1.74 if z < 60 else 1.6 - 1.26 * (z - 60.75) / 9.45) * math.cos(math.pi / 8)
            for q in range(8):
                a = math.pi / 4 * q + math.pi / 8 + math.pi / 8
                o = Mesh()
                o.lathe([(.001, .015), (.2 * r / 1.5, .015), (.2 * r / 1.5, .05), (.3 * r / 1.5, .05), (.33 * r / 1.5, 0)], (0, 0), STONE, 10)
                o.lathe([(.001, .02), (.2 * r / 1.5, .02)], (0, 0), DARK, 10)
                base.add(o, Matrix.Rotation(a, 4, "Z") @ Matrix.Translation((r, 0, z)) @ Matrix.Rotation(math.pi / 2 - .13, 4, "Y"))
    base.lathe([(.12, 70.5), (.09, 70.9), (.32, 71.1), (.4, 71.4), (.32, 71.7), (.08, 71.85), (.05, 72.4), (.16, 72.5), (.05, 72.65), (.03, 73.4), (.005, 73.6)], (0, 0), "dorado", 12)
    base.box(-.95, .75, -.02, .02, 72.75, 72.95, "dorado", "")
    base.box(-.95, -.35, -.02, .02, 72.65, 73.2, "dorado", "")
    m.add(base, Matrix.Translation((*c, 0)))
    return m


def east_end():
    """Testero con ventana veneciana y frontón."""
    m, rng, w = Mesh(), random.Random(9), 2 * SIDE
    c = SIDE
    mid = k.Hole(c, 2.6, 17.6, 23.6, 1.3)
    wings = [k.Hole(c + s * 2.7, 1.3, 17.6, 21.6) for s in (-1, 1)]
    k.wall(m, 0, w, FLOOR, NECK, 0, [mid, *wings], WALL, .3, STONE, 1.6)
    for h in (mid, *wings):
        k.light(m, h, .08, rng, 3, 7)
    k.archivolt(m, mid, 0, .24, .08)
    for x in (.8, 5.4, w - 5.4, w - .8):
        p.pilaster(m, x, 1.1, -.2, .2, FLOOR, NECK, 1.2)
    m.sweep([(.3, GROUND), (.3, FLOOR - .5), (.14, FLOOR - .3), (.14, FLOOR), (-.1, FLOOR)], [(0, 0), (w, 0)], STONE)
    k.cornice(m, [(0, .5), (0, 0), (w, 0), (w, .5)], NECK, CORN, .85, STONE, .62, False, .45)
    gable(m, c, CORN - .1, 9.6, 4.2, 0, 1.0)
    for a, b in ((0, 3.0), (w - 3.0, w)):
        k.balustrade(m, (a, b), .1, CORN + .02, TOP - CORN, (), .32, STONE, .7)
    return m


def roof():
    m = Mesh()
    a, b, y0, y1 = 10.6, SIDE, WEST - .2, EAST - .3
    for s in (-1, 1):
        q = [(s * a, y0, 27.5), (s * a, y1, 27.5), (0, y1, 31.7), (0, y0, 31.7)]
        m.face(q if s > 0 else q[::-1], LEAD)
        q = [(s * b, y0, 27.2), (s * b, y1, 27.2), (s * a, y1, 27.5), (s * a, y0, 27.5)]
        m.face(q if s > 0 else q[::-1], LEAD)
    return m


def pavilion():
    """Pabellón circular de acceso a la cripta: vidrio y cubierta plana."""
    m = Mesh()
    seg = 16 if p.Detail.far else 40
    m.lathe([(4.8, 14.2), (4.8, 14.55), (4.5, 14.55), (4.5, 18.4)], (0, 0), "vidrio", seg)
    m.lathe([(4.5, 18.35), (5.2, 18.4), (5.25, 18.75), (5.0, 18.9), (.01, 19.0)], (0, 0), "aluminio", seg)
    for i in range(20):
        a = 2 * math.pi * i / 20
        m.box(4.48 * math.cos(a) - .03, 4.48 * math.cos(a) + .03, 4.52 * math.sin(a) - .03, 4.52 * math.sin(a) + .03, 14.5, 18.4, "aluminio", "td")
    return m


def build(define, put):
    define("portico", portico(), FRAME)
    south = FRAME @ Matrix.Translation((SIDE, WEST, 0)) @ Matrix.Rotation(math.pi / 2, 4, "Z")
    north = FRAME @ Matrix.Translation((-SIDE, EAST, 0)) @ Matrix.Rotation(-math.pi / 2, 4, "Z")
    define("costado", side(), south)
    put("costado", north)
    define("testero", east_end(), FRAME @ Matrix.Translation((SIDE, EAST, 0)) @ Matrix.Rotation(math.pi, 4, "Z"))
    define("cubierta", roof(), FRAME)
    define("torre", tower(), FRAME)
    define("cripta", pavilion(), shift(116, 117))
