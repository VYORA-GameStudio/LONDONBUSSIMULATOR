"""Las dos esquinas de Northumberland Avenue con Trafalgar Square: Grand Buildings (Sidell Gibson, 1986) y Trafalgar Buildings (F. y H. Francis, 1881-82).
Local: x = este − 530100, y = norte − 181380 (EPSG:27700), con Z sobre el nivel del mar.

De Overture: plantas; las curvas son círculos ajustados a ellas (residuo menor de 0,5 m). Del LiDAR de 1 m: faldones, azoteas, atrio, sitio y altura de las cúpulas y de la torre.
De la ficha 1266434 de Historic England (Trafalgar Buildings): cinco plantas y mansarda, nueve vanos y esquina de cinco, entrada central en arco, tiendas entre pilastras de granito
pulido, ventanas de tres hojas en pabellones y centro, mirador en la segunda, pilastras gigantes, buhardillas con frontón unidas por balaustrada y cúpulas cuadradas con óculos.
De textos sobre Grand Buildings: frente semicircular, piedra de Portland, tiendas, mansarda con buhardillas y cúpulas cuadradas; el dibujo de sus huecos es estimado.
Sin las tallas de animales de Barry Baldwin, que tienen derechos.
"""
import math
import random

from mathutils import Matrix

import kit as k
import parts as p
from canada import deck, offset, rail, span
from mesh import Mesh
from parts import DARK, LEAD, STONE, WALL, shift

GRANITE, SLATE = "granito_rojo", "pizarra"
OUT = .35  # vuelo de los pabellones


def around(c, r, a, b, n):
    return [(c[0] + r * math.cos(math.radians(a + (b - a) * i / n)), c[1] + r * math.sin(math.radians(a + (b - a) * i / n))) for i in range(n + 1)]


def cut(a, b, sizes):
    """Puntos intermedios del tramo recto con vanos de anchos relativos `sizes`."""
    total, out, run = sum(sizes), [a], 0
    for s in sizes:
        run += s
        out.append((a[0] + (b[0] - a[0]) * run / total, a[1] + (b[1] - a[1]) * run / total))
    return out


class Front:
    """Fachada continua dividida en vanos: puntos, clase de cada vano y cota de la acera en cada punto."""

    def __init__(self, points, kinds, levels):
        self.points, self.kinds = points, kinds
        run = [0]
        for a, b in zip(points, points[1:]):
            run.append(run[-1] + math.dist(a, b))
        self.levels = []
        for q in run:  # `levels`: [(punto, cota)]
            known = [(run[min(range(len(points)), key=lambda i: math.dist(points[i], at))], z) for at, z in levels]
            before, after = max((e for e in known if e[0] <= q + .01), default=known[0]), min((e for e in known if e[0] >= q - .01), default=known[-1])
            t = (q - before[0]) / max(.01, after[0] - before[0])
            self.levels.append(before[1] + (after[1] - before[1]) * min(1, t))

    def bays(self):
        for i, kind in enumerate(self.kinds):
            at, length = span(self.points[i], self.points[i + 1])
            yield at @ shift(0, -OUT if kind.startswith("P") else 0), length, kind, self.levels[i], self.levels[i + 1]

    def line(self):
        """Línea de cornisa, con los quiebros de los pabellones."""
        out = []
        for at, length, *_ in self.bays():
            for x in (0, length):
                q = at @ Matrix.Translation((x, 0, 0)).to_translation()
                if not out or math.dist(out[-1], q[:2]) > .12:
                    out.append((q[0], q[1]))
        return out

    def returns(self, m, z1):
        """Cantos de los pabellones."""
        for i, kind in enumerate(self.kinds):
            at, length = span(self.points[i], self.points[i + 1])
            for x, side, j in ((0, -1, i - 1), (length, 1, i + 1)):
                if kind.startswith("P") and not (0 <= j < len(self.kinds) and self.kinds[j].startswith("P")):
                    part = Mesh()
                    face = [(x, -OUT, 5), (x, .3, 5), (x, .3, z1), (x, -OUT, z1)]
                    part.face(face if side > 0 else face[::-1], WALL)
                    m.add(part, at)


def shop(w, g0, g1, top, mid, rng, door=False, arch=False):
    """Planta baja de un vano sobre acera en cuesta: escaparate de dos alturas entre medias pilastras de granito pulido."""
    m, low = Mesh(), min(g0, g1)
    high = max(g0, g1)
    head = top - 1.25
    a, b = .42, w - .42
    if arch:  # entrada en arco con arquivolta
        half = min(1.5, (b - a) / 2)
        h = k.Hole(w / 2, half * 2, high + .05, head - half, half)
        k.wall(m, 0, w, low - .3, top - .9, 0, [h], WALL, .9, STONE, 1.6)
        k.archivolt(m, h, 0, .34, .14)
        k.door(m, h, .8, rng, "roble", (2, 4))
        m.box(h.box[0], h.box[1], .0, .9, low - .3, h.z0, "granito", "bd")
    else:
        base = high + (.06 if door else .55)
        m.box(a, b, .22, .6, low - .3, base, GRANITE, "bd")
        m.reveal((a, b, low - .3, head), 0, .5, STONE)
        for z0, z1 in ((base, mid - .22), (mid + .22, head)):
            if z1 - z0 < .5:
                continue
            for q0, q1, c0, c1 in ((a, a + .08, z0, z1), (b - .08, b, z0, z1), (a, b, z0, z0 + .08), (a, b, z1 - .08, z1)):
                m.box(q0, q1, .3, .4, c0, c1, "escaparate", "b")
            n = max(2, round((b - a) / 1.1))
            for i in range(1, n):
                c = a + (b - a) * i / n
                m.box(c - .025, c + .025, .32, .4, z0, z1, "escaparate", "btd")
            m.face([(a, .37, z0), (b, .37, z0), (b, .37, z1), (a, .37, z1)], p.GLASS)
            m.reveal((a, b, z0, z1), .4, 1.6, DARK)
            m.face([(a, 2, z0), (b, 2, z0), (b, 2, z1), (a, 2, z1)], "estor" if rng.random() < .45 else DARK)
        if mid - .22 > base:
            m.box(a, b, .24, .5, mid - .22, mid + .22, "escaparate", "b")
        m.box(0, w, 0, .4, head, top - .9, WALL, "bt")
    for x0, x1 in ((0, .42), (w - .42, w)):  # medias pilastras: se completan con el vano vecino
        m.box(x0, x1, -.16, .05, low - .3, high + .5, "granito", "bd")
        m.box(x0 + (.05 if x0 else 0), x1 - (.05 if not x0 else 0), -.1, .05, high + .5, head - .35, GRANITE, "bd")
        m.box(x0, x1, -.18, .05, head - .35, head, STONE, "b")
        m.box(x0, x1, -.02, 0, low - .3, top - .9, WALL, "b")
    return m


def entablature(m, line, top):
    m.sweep([(.04, top - .95), (.16, top - .9), (.16, top - .72), (.1, top - .68), (.1, top - .32), (.3, top - .2), (.36, top - .1), (.36, top), (0, top + .05)], line, STONE, caps=False)


def louvre(m, corners, z0, z1, top, eyes=(0, 1, 3)):
    """Cúpula cuadrada de pizarra con óculos y crestería; `corners` va en sentido antihorario."""
    def hull(d):
        return offset(corners, -d, True)
    half = min(math.dist(corners[0], corners[1]), math.dist(corners[1], corners[2])) / 2
    h = z1 - z0
    shape = [(.18, z0), (.2, z0 + h * .3), (half * .13, z0 + h * .52), (half * .28, z0 + h * .74), (half * .5, z0 + h * .92), (half - top, z1)]
    for (d0, a), (d1, b) in zip(shape, shape[1:]):
        r0, r1 = hull(d0), hull(d1)
        for i in range(4):
            j = (i + 1) % 4
            m.face([(*r0[i], a), (*r0[j], a), (*r1[j], b), (*r1[i], b)], SLATE)
    if not p.Detail.far:  # limas de plomo
        for i in range(4):
            m.tube([(*hull(d)[i], z) for d, z in shape], .09, LEAD, 5)
    lid = hull(half - top)
    m.sweep([(0, z1 - .1), (.16, z1), (.16, z1 + .16), (0, z1 + .22), (-.3, z1 + .22)], lid, LEAD, closed=True, caps=False)
    deck(m, lid, z1 + .2)
    for i in range(4):
        at, length = span(lid[i], lid[(i + 1) % 4])
        crest = Mesh()
        k.railing(crest, 0, length, .1, z1 + .2, .75, .22)
        m.add(crest, at)
    for i in eyes:  # óculos sobre cada faldón
        at, length = span(corners[i], corners[(i + 1) % 4])
        r, z = min(.78, length * .14), z0 + h * .22
        eye = Mesh()
        eye.lathe([(r * .82, 0), (r * .86, .16), (r, .2), (r * 1.16, .2), (r * 1.26, .1), (r * 1.26, -.9)], (0, 0), STONE, 10 if p.Detail.far else 22)
        part = Mesh()
        part.add(eye, Matrix.Translation((length / 2, .02, z)) @ Matrix.Rotation(math.pi / 2, 4, "X"))
        part.polygon([(length / 2 + r * .84 * math.cos(2 * math.pi * j / 18), z + r * .84 * math.sin(2 * math.pi * j / 18)) for j in range(18)], .0, .05, "vidrio_claro")
        part.box(length / 2 - r * 1.5, length / 2 + r * 1.5, -.12, .5, z - r * 1.5, z - r * 1.25, STONE, "b")
        m.add(part, at)


def slope(m, line, profile, closed=False, mat=SLATE):
    """Faldón por una línea en planta: perfil [(hacia dentro, z)]."""
    rings = [([*offset(line, -d, closed)], z) for d, z in profile]
    n = len(line)
    for (r0, z0), (r1, z1) in zip(rings, rings[1:]):
        flat = z1 - z0 < (math.dist(r0[0], r1[0])) * .6
        for i in range(n if closed else n - 1):
            j = (i + 1) % n
            m.face([(*r0[i], z0), (*r0[j], z0), (*r1[j], z1), (*r1[i], z1)], LEAD if flat else mat)


# ---------------------------------------------------------------- Grand Buildings
CURVE, RADIUS = (10.39, 21.81), 20.55
TOWER, TURN = (82.94, -9.32), 8.19
NE, END, KNEE, SOUTH = (20.1, 61.2), (71.2, -14.3), (51.7, 28.2), (79.3, 3.0)
ARC = around(CURVE, RADIUS, 135.4, 255.3, 12)
SHOPS, FIRST, SECOND, THIRD, EAVES, CORN = 14.4, 19.0, 22.9, 26.4, 29.7, 31.2
BAY = 3.6


def grand_front():
    points = cut(NE, ARC[0], [4.2, 4.2] + [3.6] * 7) + ARC[1:]
    kinds = ["P", "P"] + ["b"] * 7 + ["P", "P"] + ["b"] * 8 + ["P", "P"]
    avenue = cut(ARC[-1], END, [1] * 19)
    points += avenue[1:]
    kinds += ["b"] * 7 + ["PE", "P"] + ["b"] * 10
    west = Front(points, kinds, [(NE, 9.75), (ARC[0], 9.4), (ARC[6], 8.6), (ARC[-1], 8.0), (avenue[10], 7.0), (END, 6.5)])
    a, b = cut(SOUTH, KNEE, [1] * 10), cut(KNEE, NE, [3.6] * 10 + [4.2, 4.2])
    east = Front(a + b[1:], ["b"] * 20 + ["P", "P"], [(SOUTH, 5.75), (KNEE, 6.4), (NE, 9.75)])
    turn = around(TOWER, TURN, 186, 458, 11)
    return west, east, Front(turn, ["b"] * 11, [(turn[0], 6.6), (turn[4], 6.4), (turn[11], 5.8)])


def grand_bay(w=BAY, pavilion=False):
    """Las cuatro plantas de piedra: principal en arco, segunda con frontón, y tercera y ático de huecos pareados."""
    m, rng = Mesh(), random.Random(1986 + pavilion)
    c = w / 2
    h = k.Hole(c, 1.7, SHOPS + .75, 17.1, .85)
    k.wall(m, 0, w, SHOPS, FIRST, 0, [h], WALL, .42, STONE, 1.4, .92)
    k.light(m, h, .3, rng, 2, 3)
    k.archivolt(m, h, 0, .24, .1)
    for z0, z1 in ((SHOPS + .1, SHOPS + .22), (SHOPS + .76, SHOPS + .9)):  # antepecho de balaustres
        m.box(c - 1.3, c + 1.3, -.54, -.3, z0, z1, STONE, "b" if z0 < SHOPS + .5 else "")
    for s in (-1, 1):
        m.box(c + s * 1.2 - .12, c + s * 1.2 + .12, -.56, 0, SHOPS + .1, SHOPS + .92, STONE, "bd")
    for i in range(0 if p.Detail.far else 7):
        m.lathe([(.05, SHOPS + .22), (.1, SHOPS + .42), (.05, SHOPS + .76)], (c - .84 + .28 * i, -.42), STONE, 6)
    m.box(c - 1.4, c + 1.4, -.62, 0, SHOPS - .06, SHOPS + .1, STONE, "b")
    h = k.Hole(c, 1.5, FIRST + .6, SECOND - .95)
    k.wall(m, 0, w, FIRST, SECOND, 0, [h], WALL, .4, STONE, 1.4)
    k.light(m, h, .28, rng, 2, 4)
    k.architrave(m, h, 0, .2, .08)
    p.pediment(m, c, SECOND - .72, 2.2, 0, .3, pavilion)
    for z0, z1, lo, hi, rise in ((SECOND, THIRD, SECOND + .55, THIRD - .7, 0), (THIRD, EAVES, THIRD + .5, EAVES - .85, .35)):
        holes = [k.Hole(c + s * .72, 1.0, lo, hi, rise, False) for s in (-1, 1)]
        k.wall(m, 0, w, z0, z1, 0, holes, WALL, .36, STONE, 1.4)
        for h in holes:
            k.light(m, h, .25, rng, 2, 3)
            if not rise:
                k.architrave(m, h, 0, .13, .06, sill=False)
        m.box(c - 1.4, c + 1.4, -.14, .1, lo - .16, lo, STONE, "b")
        if rise:
            k.shaft(m, c, 0, lo, hi, .3, .08, cap=.2)
    for z in (FIRST - .16, THIRD - .14):
        k.string(m, [(0, 0), (w, 0)], z, .13, .28)
    for x0, x1 in ((0, .3), (w - .3, w)):  # medias pilastras de dos plantas
        m.box(x0, x1, -.12, 0, FIRST + .12, FIRST + .5, STONE, "b")
        m.box(x0, x1, -.08, 0, FIRST + .5, THIRD - .65, STONE, "b")
        m.box(x0, x1, -.13, 0, THIRD - .65, THIRD - .14, STONE, "b")
        if pavilion:
            m.box(x0, x1, -.1, 0, SHOPS, FIRST - .16, STONE, "b")
            m.box(x0, x1, -.1, 0, THIRD + .14, EAVES, STONE, "b")
    return m


def grand_dormers(w=BAY):
    m, rng = Mesh(), random.Random(7)
    k.dormer(m, w / 2, .75, CORN + .1, 1.9, 3.1, rng, 1.8, "frontón")
    k.dormer(m, w / 2, 1.75, 37.0, 1.15, 1.7, rng, 1.6, "curvo", face=LEAD)
    return m


def grand_roof(fronts):
    west, east, turn = fronts
    m, rng = Mesh(), random.Random(3)
    for front in (west, east):
        front.returns(m, CORN - .2)
    ring = west.points + east.points[:-1]
    eaves = west.line()
    for line in (eaves, east.line()):
        entablature(m, line, SHOPS)
        k.cornice(m, line, EAVES, CORN, .85, STONE, .62, True, .42)
        rail(m, line, CORN + .02, CORN + 1.0, every=BAY, pitch=.5)
    m.face([(*END, 5), (*SOUTH, 5), (*SOUTH, CORN + .1), (*END, CORN + .1)], WALL)  # testero, detrás de la torre
    slope(m, ring, [(-.3, CORN), (.7, CORN + .06), (1.25, 36.2), (2.5, 41.2), (4.6, 43.1), (6, 44.15)], True)
    # atrio acristalado, en el marco de Northumberland Avenue
    u, v, o = (.9673, -.25363), (.25363, .9673), (-.5, 4.5)
    q = lambda a, b: (o[0] + u[0] * a + v[0] * b, o[1] + u[1] * a + v[1] * b)  # noqa: E731
    well = [q(9, 18), q(41, 18), q(38, 30), q(28, 38), q(9, 38)]
    deck(m, offset(ring, -6, True), 44.15, [well])
    m.sweep([(0, 41), (0, 44.6), (.3, 44.6), (.3, 44.1)], well[::-1], LEAD, closed=True, caps=False)
    at = Matrix(((u[0], v[0], 0, o[0]), (u[1], v[1], 0, o[1]), (0, 0, 1, 0), (0, 0, 0, 1)))
    glass, n = Mesh(), 10
    for i in range(n):
        a, b = 9 + 32 * i / n, 9 + 32 * (i + 1) / n
        far = min(38, 38 - max(0, (b - 28)) * .8)
        c = (a + b) / 2
        glass.face([(a, 18, 42), (c, 18, 43.9), (c, far, 43.9), (a, far, 42)][::-1], "vidrio_claro")
        glass.face([(c, 18, 43.9), (b, 18, 42), (b, far, 42), (c, far, 43.9)][::-1], "vidrio_claro")
        for j in range(8):
            y = 18 + (far - 18) * j / 7
            glass.tube([(a, y, 42.04), (c, y, 43.94), (b, y, 42.04)], .045, "blanco", 4)
    m.add(glass, at)
    # cúpulas cuadradas: arranques de la curva, centro de la avenida y esquina del Strand
    pairs = [(west, 9), (west, 19), (west, 28)]
    for front, i in pairs:
        a, b, c = front.points[i], front.points[i + 1], front.points[i + 2]
        at, length = span(a, c)
        depth = 7.4
        sag = (b[0] - a[0]) * at.col[1][0] + (b[1] - a[1]) * at.col[1][1]
        q = [(at @ Matrix.Translation((x, y, 0)).to_translation())[:2] for x, y in ((-.1, sag - .1), (length + .1, sag - .1), (length + .1, sag + depth), (-.1, sag + depth))]
        louvre(m, q, CORN + .1, 47.6, 2.2)
    a, b = west.points[2], east.points[-3]
    louvre(m, [b, NE, a, (a[0] + b[0] - NE[0], a[1] + b[1] - NE[1])], CORN + .1, 47.9, 2.4, (0, 1, 2))
    # torre de la esquina de Northumberland Street: un ático más y cupulín
    line = turn.points
    entablature(m, line, SHOPS)
    k.cornice(m, line, EAVES, CORN, .7, STONE, .62, False, .42)
    for i in range(11):
        at, length = span(line[i], line[i + 1])
        part = Mesh()
        h = k.Hole(length / 2, 1.5, CORN + .6, 33.6)
        k.wall(part, 0, length, CORN - .1, 34.6, .1, [h], WALL, .35, STONE, 2)
        k.light(part, h, .35, rng, 2, 3)
        k.architrave(part, h, .1, .16, .06)
        m.add(part, at)
    close = around(TOWER, TURN - .1, 0, 360, 22)[:-1]
    m.sweep([(0, 34.5), (.1, 34.6), (.4, 34.8), (.4, 35), (0, 35.1), (-.4, 35.1)], close, STONE, closed=True, caps=False)
    rail(m, close, 35.05, 35.9, closed=True, pitch=.5)
    slope(m, close, [(.6, 35.05), (3.4, 36.75), (4.9, 36.85)], True, LEAD)
    m.lathe([(3.4, 36.7), (3.4, 38.6), (3.65, 38.75), (3.65, 39.0), (3.3, 39.1), (3.15, 40.3), (2.55, 41.8), (1.5, 43), (.45, 43.6), (.35, 44.1), (.12, 44.4), (.06, 46.4), (.004, 46.5)], TOWER, LEAD, 12 if p.Detail.far else 28)
    for i in range(8):
        t = 2 * math.pi * i / 8
        part = Mesh()
        part.box(-.55, .55, -.06, .2, 37.1, 38.4, "vidrio_claro", "b")
        k.architrave(part, k.Hole(0, 1.1, 37.1, 38.4), 0, .12, .1)
        m.add(part, Matrix.Translation((TOWER[0] + 3.38 * math.cos(t), TOWER[1] + 3.38 * math.sin(t), 0)) @ Matrix.Rotation(t + math.pi / 2, 4, "Z"))
    return m


# ---------------------------------------------------------------- Trafalgar Buildings
HUB, SWEEP = (-23.77, -27.22), 13.6
SMALL, WIDE = 2.62, 5.6
T = (12.0, 15.9, 19.5, 22.6, 25.3, 26.6)  # tiendas, cuatro plantas y coronación


def trafalgar_front():
    quad = around(HUB, SWEEP, 75.3, 180, 5)
    start = (10.6, -22.1)
    line = cut(start, quad[0], [SMALL, WIDE, SMALL, SMALL, 5.0, SMALL, SMALL, WIDE, SMALL])
    points = line + quad[1:] + [(-36.9, -30.3)]
    kinds = ["b", "P", "b", "b", "C", "b", "b", "P", "b"] + ["q"] * 5 + ["b"]
    return Front(points, kinds, [(start, 7.2), (line[4], 7.5), (quad[0], 7.1), (quad[-1], 6.5), (points[-1], 6.4)])


def triple(m, c, lo, hi, w, rng, frontal=0.0, rise=0.0):
    """Ventana de tres hojas, con la central más ancha."""
    side, mid = w * .2, w * .4
    holes = [k.Hole(c + s * (mid / 2 + .16 + side / 2), side, lo, hi) for s in (-1, 1)] + [k.Hole(c, mid, lo, hi, rise, False)]
    for h, cols in zip(holes, (1, 1, 2)):
        k.light(m, h, .26, rng, cols, 4)
    for s in (-1, 1):
        k.shaft(m, c + s * (mid / 2 + .08), 0, lo, hi, .16, .07, cap=.22)
        k.shaft(m, c + s * (mid / 2 + .24 + side), 0, lo, hi, .16, .07, cap=.22)
    m.box(c - w / 2 - .1, c + w / 2 + .1, -.12, .1, lo - .15, lo, STONE, "b")
    return holes


def trafalgar_bay(w, kind):
    m, rng = Mesh(), random.Random(1881 + ord(kind[0]))
    c, wide = w / 2, w > 4
    for i, (z0, z1) in enumerate(zip(T, T[1:5])):
        lo, hi = z0 + (.6 if i else .7), z1 - (.8 if i < 2 else .6)
        if wide:
            ww = min(3.5, w * .66)
            side, mid = ww * .2, ww * .4
            holes = triple(m, c, lo, hi, ww, rng)
            k.wall(m, 0, w, z0, z1, 0, holes, WALL, .36, STONE, 1.4, .45 if i == 0 else 0)
            m.box(c - ww / 2 - .1, c + ww / 2 + .1, -.06, 0, hi, hi + .2, STONE, "b")
            if i in (0, 1):
                p.pediment(m, c, hi + .22, ww + .5, 0, .32, i == 1)
            else:
                k.hood(m, c, ww + .4, hi + .2, 0, .2, False)
        else:
            h = k.Hole(c, 1.15, lo, hi)
            k.wall(m, 0, w, z0, z1, 0, [h], WALL, .36, STONE, 1.4, .45 if i == 0 else 0)
            k.light(m, h, .26, rng, 2, 4)
            k.architrave(m, h, 0, .17, .07)
            k.hood(m, c, 1.75, hi + .2, 0, .24, i < 2)
        if i == 1 and wide:
            k.balconette(m, c, min(3.4, w * .64), lo, 0, .3, .8)
    k.string(m, [(0, 0), (w, 0)], T[1] - .14, .14, .3)
    k.string(m, [(0, 0), (w, 0)], T[3] - .12, .1, .22)
    edge = .34 if wide else .2
    for x0, x1 in ((0, edge), (w - edge, w)):  # medias pilastras gigantes
        m.box(x0, x1, -.16, 0, T[1] + .16, T[1] + .6, STONE, "b")
        m.box(x0, x1, -.1, 0, T[1] + .6, T[4] - .62, STONE, "b")
        m.box(x0, x1, -.14, 0, T[4] - .62, T[4] - .5, STONE, "b")
        m.box(x0, x1, -.18, 0, T[4] - .5, T[4] - .02, STONE, "b")
        if not p.Detail.far:
            for q in (x0 + .05, x1 - .05):
                p.blob(m, (q, -.2, T[4] - .24), .09, 1, 6)
    if kind == "C":  # mirador curvo de la segunda planta
        a, z0, z1 = 1.55, T[1] + .3, T[2] - .55
        bow = [(c - a, 0), (c - a * .8, -.55), (c - a * .3, -.85), (c + a * .3, -.85), (c + a * .8, -.55), (c + a, 0)]
        m.sweep([(-.1, z0 - 1.0), (.0, z0 - .55), (.12, z0 - .1), (.12, z0), (0, z0), (0, z0 + .6)], bow, STONE, caps=False)
        m.sweep([(0, z1 - .35), (0, z1 - .1), (.14, z1), (.14, z1 + .12), (-.8, z1 + .3)], bow, STONE, caps=False)
        for (ax, ay), (bx, by) in zip(bow, bow[1:]):
            m.face([(ax, ay + .06, z0 + .6), (bx, by + .06, z0 + .6), (bx, by + .06, z1 - .35), (ax, ay + .06, z1 - .35)], "vidrio_claro")
        for x, y in bow:
            m.box(x - .07, x + .07, y - .03, y + .12, z0 + .6, z1 - .35, STONE, "td")
    return m


def trafalgar_dormer(w):
    m = Mesh()
    k.dormer(m, w / 2, .3, T[5] + .05, 1.6 if w < 4 else 2.3, 2.7, random.Random(5), 1.9, "frontón", cols=2 if w < 4 else 3)
    return m


def trafalgar_roof(front):
    m, rng = Mesh(), random.Random(9)
    front.returns(m, T[5] - .2)
    line = front.line()
    entablature(m, line, T[0])
    k.cornice(m, line, T[4], T[5], .75, STONE, .55, True, .42)
    rail(m, line, T[5] + .02, T[5] + 1.0, every=2.62, pitch=.5)
    base = front.points
    slope(m, base, [(-.2, T[5]), (.7, T[5] + .06), (1.6, 31.7), (4, 32.5), (7, 34.3)])
    back = [(-15.8, -29.7), (-6.5, -32.4), (-6, -34), (4.5, -36.5), (8.4, -36.5)]
    deck(m, [*offset(base, -7), (-32, -30.16), *back], 34.3)
    wall = [base[-1], *back, (8.4, -36.5), base[0]]
    for a, b in zip(wall, wall[1:]):
        if a != b:
            m.face([(*a, 5), (*b, 5), (*b, 34.3), (*a, 34.3)], WALL)
    for i in (1, 7):
        at, length = span(base[i], base[i + 1])
        q = [(at @ Matrix.Translation((x, y, 0)).to_translation())[:2] for x, y in ((0, -.1), (length, -.1), (length, 9.4), (0, 9.4))]
        louvre(m, q, T[5] + .1, 37.9, 1.5)
    for i, j in ((3, 9), (6, 9), (9, 8), (12, 6)):  # chimeneas de los muros medianeros
        at, _ = span(base[i], base[i + 1])
        part = Mesh()
        k.chimney(part, 0, j, 33, 36.6, 1.8, .8, STONE, 5, True)
        m.add(part, at)
    return m


def neighbour():
    """Pabellón de la antigua Hotel Victoria que Overture incluye en la planta de Trafalgar Buildings: volumen y alturas del LiDAR, dibujo estimado."""
    m, rng = Mesh(), random.Random(1887)
    a, b = (16.4, -23.6), (10.6, -22.1)
    at, w = span(a, b)
    part = Mesh()
    levels = (12.0, 15.8, 19.2, 22.4, 25.4, 28.2)
    for z0, z1 in zip(levels, levels[1:]):
        holes = [k.Hole(w * t, 1.2, z0 + .7, z1 - .7) for t in (.28, .72)]
        k.wall(part, 0, w, z0, z1, -.25, holes, WALL, .35, STONE, 1.5)
        for h in holes:
            k.light(part, h, 0, rng, 2, 4)
            k.architrave(part, h, -.25, .16, .07)
            k.hood(part, h.x, 1.8, h.box[3] + .18, -.25, .2, False)
    part.add(shop(w, 7.1, 7.2, 12.0, 10.4, rng), shift(0, -.25))
    q = [(0, 14), (0, -.25), (w, -.25), (w, 14)]
    entablature(part, q, 12.0)
    k.cornice(part, q, 28.2, 29.6, .7, STONE, .55, False, .42)
    for s in ((0, 1), (3, 2)):
        side = [(*q[s[0]], 5), (*q[s[1]], 5), (*q[s[1]], 28.4), (*q[s[0]], 28.4)]
        part.face(side if s[0] == 0 else side[::-1], WALL)
    part.face([(w, 14, 5), (0, 14, 5), (0, 14, 28.4), (w, 14, 28.4)], WALL)
    k.dormer(part, w / 2, .1, 29.6, 2.4, 3.1, rng, 2.2, "curvo")
    louvre(part, [(0, -.25), (w, -.25), (w, 14), (0, 14)], 29.6, 43, 1.0, (1, 3))
    m.add(part, at)
    return m


def build(define, put):
    made = {}

    def bays(front, name, module, width, dormers, roofless=(), top=SHOPS, mid=11.4):
        shops, rng = Mesh(), random.Random(len(name))
        for i, (at, length, kind, g0, g1) in enumerate(front.bays()):
            key = f"{name}_{kind[0]}"
            w = width(kind)
            q = at @ Matrix.Diagonal((length / w, 1, 1, 1))
            put(key, q) if key in made else define(key, module(w, kind), q)
            made[key] = True
            arch = kind in ("PE", "C")
            shops.add(shop(length, g0, g1, top, mid, rng, i % 4 == 2, arch), at)
            if dormers and i not in roofless:
                key += "_buhardilla"
                put(key, q) if key in made else define(key, dormers(w), q)
                made[key] = True
        define(f"{name}_tiendas", shops, shift())
    grand = grand_front()
    module = lambda w, kind: grand_bay(w, kind[0] == "P")  # noqa: E731
    west, east, tower = grand
    skip = lambda front: [i for i, q in enumerate(front.kinds) if q[0] == "P"]  # noqa: E731
    bays(west, "grand", module, lambda kind: BAY, grand_dormers, skip(west))
    shops, rng = Mesh(), random.Random(12)
    for front in (east, tower):
        for i, (at, length, kind, g0, g1) in enumerate(front.bays()):
            q = at @ Matrix.Diagonal((length / BAY, 1, 1, 1))
            put(f"grand_{kind}", q)
            shops.add(shop(length, g0, g1, SHOPS, 11.4, rng, i % 5 == 2), at)
            if front is east and kind == "b":
                put("grand_b_buhardilla", q)
    define("grand_tiendas_este", shops, shift())
    define("grand_cubierta", grand_roof(grand), shift())
    front = trafalgar_front()
    bays(front, "trafalgar", trafalgar_bay, lambda kind: {"b": SMALL, "P": WIDE, "C": 5.0, "q": 4.97}[kind], trafalgar_dormer, skip(front), T[0], 10.4)
    define("trafalgar_cubierta", trafalgar_roof(front), shift())
    define("vecino", neighbour(), shift())
