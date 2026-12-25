"""Puente de Westminster (Thomas Page con Charles Barry, 1862): siete arcos elípticos de hierro sobre pilas de granito.

Luces documentadas: 94' 9", 104' 6", 115' y 120' al centro; ancho, 85 pies. Posición de las pilas de Overture y rasante de LiDAR.
La tracería de enjutas y pretiles y las farolas son interpretación propia. Local: X de la orilla de Westminster a la de Lambeth, Z en m ODN.
"""
import math

import numpy as np
from mathutils import Matrix

import parts as p
import street
from mesh import Mesh
from parts import STONE, WALL, shift

IRON, LAMP, GOLD = "verde_puente", "cristal_farola", "dorado"
HALF, SPRING, PIER = 13.0, 3.7, 3.05
SPANS = (28.9, 31.9, 35.1, 36.6, 35.1, 31.9, 28.9)
RISE_GAP = 1.15  # del tablero a la clave


class Deck:
    def __init__(self, path):
        s = street.Sector(path)
        self.sector = s
        (ax, az), (bx, bz) = s.data["bridge"]
        self.a, self.u = np.array([ax, street.NORTH - az]), np.array([bx - ax, az - bz])
        self.length = float(np.hypot(*self.u))
        self.u /= self.length

    def __call__(self, x):
        at = self.a + self.u * x
        side = np.array([-self.u[1], self.u[0]])
        return float(self.sector.pavement([at + side * 12.5])[0])


def ellipse(c, half, crown, n):
    """Semielipse rebajada de arranque a arranque."""
    return [(c - half * math.cos(math.pi * i / n), SPRING + (crown - SPRING) * math.sin(math.pi * i / n) ** .85) for i in range(n + 1)]


def span(deck, c, width):
    m, far = Mesh(), p.Detail.far
    half, n = width / 2, 12 if far else 30
    crown = deck(c) - RISE_GAP
    low = ellipse(c, half, crown, n)
    top = [deck(x) - .22 for x, _ in low]
    # bóveda vista desde el agua y cuchillos de hierro
    m.grid([[(x, y, z + .45) for x, z in low] for y in (-HALF, HALF)], IRON, flip=True)
    for i in range(3 if far else 13):
        y = -HALF + 2 * HALF * i / (2 if far else 12)
        for (ax, az), (bx, bz) in zip(low, low[1:]):
            e = .12
            m.face([(ax, y - e, az), (bx, y - e, bz), (bx, y - e, bz + .5), (ax, y - e, az + .5)], IRON)
            m.face([(bx, y + e, bz), (ax, y + e, az), (ax, y + e, az + .5), (bx, y + e, bz + .5)], IRON)
            m.face([(bx, y - e, bz), (ax, y - e, az), (ax, y + e, az), (bx, y + e, bz)], IRON)
    for s in (-1, 1):
        face = Mesh()
        y = -HALF - .12
        for (ax, az), (bx, bz), ta, tb in zip(low, low[1:], top, top[1:]):
            face.face([(ax, y, az + .5), (bx, y, bz + .5), (bx, y, tb), (ax, y, ta)], IRON)
            face.face([(ax, y - .16, az), (bx, y - .16, bz), (bx, y - .16, bz + .55), (ax, y - .16, az + .55)], IRON)  # rosca
            face.face([(ax, y - .16, az + .55), (bx, y - .16, bz + .55), (bx, y, bz + .55), (ax, y, az + .55)], IRON)
            face.face([(bx, y - .16, bz), (ax, y - .16, az), (ax, y + .2, az), (bx, y + .2, bz)], IRON)
        if not far:
            for side in (-1, 1):  # enjutas: círculos lobulados decrecientes con escudo
                x = c + side * (half - .3)
                while True:
                    zl = SPRING + (crown - SPRING) * math.sqrt(max(0, 1 - ((x - side * 1.2 - c) / half) ** 2)) + .6
                    zt = deck(x) - .5
                    r = min(1.75, (zt - zl) / 2 * .92)
                    if r < .3:
                        break
                    x -= side * r
                    ring(face, x, zt - r, r, y, .09)
                    for q in range(4):
                        a = math.pi / 2 * q + math.pi / 4
                        ring(face, x + r * .43 * math.cos(a), zt - r + r * .43 * math.sin(a), r * .36, y, .05)
                    if r > .8:
                        face.polygon([(x - .28, zt - r + .3), (x - .28, zt - r - .1), (x, zt - r - .42), (x + .28, zt - r - .1), (x + .28, zt - r + .3)], y - .16, y, GOLD)
                    x -= side * r * 1.05
        cornice_and_parapet(face, deck, c - half - PIER / 2 + .9, c + half + PIER / 2 - .9, y)
        m.add(face, Matrix() if s < 0 else Matrix.Translation((0, 0, 0)) @ Matrix.Diagonal((1, -1, 1, 1)))
    return m


def ring(m, x, z, r, y, t):
    n = 12
    c = [(math.cos(2 * math.pi * i / n), math.sin(2 * math.pi * i / n)) for i in range(n)]
    for (ca, sa), (cb, sb) in zip(c, c[1:] + c[:1]):
        q = lambda u, v, k, h: (x + u * k, h, z + v * k)  # noqa: E731
        m.face([q(ca, sa, r - 2 * t, y - .1), q(cb, sb, r - 2 * t, y - .1), q(cb, sb, r, y - .1), q(ca, sa, r, y - .1)][::-1], IRON)
        m.face([q(ca, sa, r, y - .1), q(cb, sb, r, y - .1), q(cb, sb, r, y), q(ca, sa, r, y)][::-1], IRON)
        m.face([q(cb, sb, r - 2 * t, y - .1), q(ca, sa, r - 2 * t, y - .1), q(ca, sa, r - 2 * t, y), q(cb, sb, r - 2 * t, y)][::-1], IRON)


def cornice_and_parapet(m, deck, a, b, y):
    """Imposta y pretil calado de tréboles, siguiendo la rasante."""
    far = p.Detail.far
    n = max(2, round((b - a) / (6 if far else 3)))
    xs = [a + (b - a) * i / n for i in range(n + 1)]

    def strip(profile):
        for x0, x1 in zip(xs, xs[1:]):
            z0, z1 = deck(x0), deck(x1)
            for (u, h), (v, g) in zip(profile, profile[1:]):
                m.face([(x0, y - u, z0 + h), (x1, y - u, z1 + h), (x1, y - v, z1 + g), (x0, y - v, z0 + g)], IRON)
    strip([(0, -.5), (.12, -.42), (.12, -.3), (.34, -.12), (.34, .06), (-.1, .1)])
    strip([(.16, .06), (.16, .24), (.02, .28), (-.14, .28), (-.14, .02)])
    strip([(.05, 1.0), (.2, 1.06), (.2, 1.2), (.0, 1.26), (-.22, 1.2), (-.22, 1.06), (-.08, 1.0)])
    count = round((b - a) / (1.6 if far else .52))
    w = (b - a) / count
    for i in range(count):
        x = a + w * (i + .5)
        z = deck(x)
        m.box(x - w / 2 - .05, x - w / 2 + .05, y - .05, y + .07, z + .26, z + 1.02, IRON, "td")
        if not far:  # trébol: tres lóbulos entre montantes
            for dx, dz in ((-.12, .74), (.12, .74), (0, .92)):
                hexa = [(x + dx + .115 * math.cos(math.pi * q / 3), z + dz + .1 * math.sin(math.pi * q / 3)) for q in range(6)]
                for (u, v), (s, t) in zip(hexa, hexa[1:] + hexa[:1]):
                    m.face([(u, y - .03, v), (s, y - .03, t), (s, y + .04, t), (u, y + .04, v)], IRON)
                    k = lambda q, c, e: c + (q - c) * e  # noqa: E731
                    m.face([(k(u, x + dx, .72), y - .03, k(v, z + dz, .72)), (k(s, x + dx, .72), y - .03, k(t, z + dz, .72)), (s, y - .03, t), (u, y - .03, v)][::-1], IRON)
            m.box(x - .03, x + .03, y - .03, y + .04, z + .26, z + .68, IRON, "td")


def pier(deck, x, abutment=0):
    """Pila de granito con tajamares y medias columnas octogonales hasta el pretil."""
    m, h = Mesh(), PIER / 2
    if not abutment:
        plan = [(x - h, -HALF - 1), (x, -HALF - 3.4), (x + h, -HALF - 1), (x + h, HALF + 1), (x, HALF + 3.4), (x - h, HALF + 1)]
        m.sweep([(.35, -3), (.35, 1.2), (0, 1.5), (0, 3.6), (.2, 3.7), (.2, 4.1), (-.5, 4.6)], plan, STONE, closed=True)
        m.box(x - h + .3, x + h - .3, -HALF, HALF, 4, deck(x) - .4, WALL, "d")
    z = deck(x)
    for s in (-1, 1):
        y = s * (HALF + .15)
        r = 1.5
        octo = [(x + r * math.cos(math.pi * (i + .5) / 4), y + r * .9 * math.sin(math.pi * (i + .5) / 4)) for i in range(8)]
        m.sweep([(.12, 3.6 if not abutment else 1), (.12, 4.4), (0, 4.6), (0, z - .7), (.18, z - .5), (.18, z - .15), (0, z), (0, z + 1.05), (.14, z + 1.12), (.14, z + 1.4), (-.5, z + 1.5)], octo, STONE, closed=True)
        m.face([(a + (x - a) * .3, b + (y - b) * .3, z + 1.5) for a, b in octo], STONE)
        if not p.Detail.far:
            for i in range(8):  # paneles góticos
                a = math.pi * i / 4
                q = Mesh()
                for u in (-.42, .42):
                    q.box(u - .05, u + .05, -.05, .03, 4.8, z - .8, STONE, "b")
                m.add(q, Matrix.Translation((x + 1.386 * math.cos(a), y + 1.25 * math.sin(a), 0)) @ Matrix.Rotation(a + math.pi / 2, 4, "Z"))
    return m


def candelabrum():
    """Farola triple de hierro: fuste octogonal, brazos lobulados y tres faroles octogonales."""
    m, far = Mesh(), p.Detail.far
    seg = 5 if far else 8
    m.lathe([(.42, 0), (.42, .25), (.3, .35), (.3, 1.0), (.36, 1.06), (.2, 1.2), (.12, 1.4), (.1, 2.7), (.17, 2.78), (.17, 2.9), (.08, 3.0), (.07, 3.75)], (0, 0), IRON, seg, flat=True)
    spots = [(0, 3.75, 1.15), (-.72, 3.0, 1), (.72, 3.0, 1)]
    for x, z, k in spots:
        m.lathe([(.05 * k, z), (.16 * k, z + .08), (.17 * k, z + .12)], (x, 0), IRON, seg, flat=True)
        m.lathe([(.17 * k, z + .12), (.27 * k, z + .72)], (x, 0), LAMP, seg, flat=True)
        m.lathe([(.31 * k, z + .72), (.3 * k, z + .8), (.12 * k, z + 1.02), (.05 * k, z + 1.1), (.06 * k, z + 1.18), (.01, z + 1.42)], (x, 0), IRON, seg, flat=True)
        if x:
            m.tube([(0, 0, 2.55), (x * .5, 0, 2.62), (x * .92, 0, 2.78), (x, 0, 3.02)], .04, IRON, 4 if far else 6)
    if not far:
        for x in (-.36, .36):
            ring(m, x, 2.88, .16, .02, .03)
    return m


def build(define, put):
    deck = Deck("assets-src/sectors/parliament-street.json")
    x = (deck.length - sum(SPANS) - 6 * PIER) / 2
    first = x - PIER / 2
    lamps = [first]
    define("estribo_0", pier(deck, first, 1), shift())
    for i, w in enumerate(SPANS):
        define(f"arco_{i}", span(deck, x + w / 2, w), shift())
        x += w + PIER
        define(f"pila_{i}" if i < 6 else "estribo_1", pier(deck, x - PIER / 2, int(i == 6)), shift())
        lamps.append(x - PIER / 2)
    made = False
    for x in lamps:
        for y in (-HALF - .15, HALF + .15):
            at = shift(x, y, deck(x) + 1.5)
            if made:
                put("candelabro", at)
            else:
                define("candelabro", candelabrum(), at)
                made = True
