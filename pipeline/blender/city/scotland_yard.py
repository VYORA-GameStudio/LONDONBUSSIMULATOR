"""Hotel Great Scotland Yard, 3-5 Great Scotland Yard. Local: x = este − 530135, y = norte − 181265 (EPSG:27700), con Z sobre el nivel del mar.

De una fotografía de su fachada (Galliard Homes): zócalo vidriado rojo, bajo de medio arco, planta noble de ventanas de cruceta con marco de piedra, faja, y pares de guillotinas con
recercado de ladrillo rojo y clave sobre muro pardo; portada de arco almohadillado con puerta verde, cornisa y rótulo; faroles de cobre; un vano cada cuatro metros. De otra (Geograph
1623573, por Commons): cuerpos extremos de ladrillo y piedra a franjas y gran cornisa. De la nota de obra: cinco plantas eduardianas y dos añadidas, con mansarda de pizarra de Westmorland.
Del LiDAR de 1 m: antepecho a 24-25, cubierta a 28-30 y patio de unos 6 × 9 metros.
Estimado: cotas de las dos últimas plantas, ancho de los cuerpos extremos, buhardillas y costados.
"""
import math
import random

from mathutils import Matrix

import kit as k
import parts as p
from canada import banner, deck, span
from charing import slope
from kirkland import rear
from mesh import Mesh
from metropole import prism, well
from monuments import text, union
from parts import STONE, shift

BROWN, RED, WHITE, GREEN = "ladrillo_negro", "ladrillo_rojo", "blanco", "verde_puerta"
A, B, LENGTH = (-13.2, -20.2), (19.7, -3.6), 36.85
BASE, PL, BAND, F1, F2, F3, CORN, TOP = 3.9, 5.8, 11.2, 11.9, 15.8, 19.7, 23.2, 24.5
LOFT, ROOF = 27.4, 28.9
ENDS, BAY, OUT = 4.425, 4.0, .35
X = lambda i: ENDS + BAY * i  # noqa: E731


def pair(m, w, rng, stripes=False):
    """Tres plantas de ventanas pareadas con recercado de ladrillo rojo."""
    c, gap = w / 2, .75
    for i, (z0, z1) in enumerate(((F1, F2), (F2, F3), (F3, CORN))):
        lo, hi = z0 + .55, z0 + (2.65 if i < 2 else 2.3)
        holes = [k.Hole(c + s * gap, .98, lo, hi) for s in (-1, 1)]
        k.wall(m, 0, w, z0, z1, 0, holes, BROWN, .16, RED, 1.6)
        for h in holes:
            k.light(m, h, .08, rng, 2, 4, WHITE)
            k.architrave(m, h, .0, .05, .02, mat=WHITE, sill=False)
            for a, b in ((h.x - .72, h.x - .54), (h.x + .54, h.x + .7)):
                m.box(a, b, -.025, 0, lo, hi, RED, "bt")
            m.polygon([(h.x - .56, hi + .05), (h.x + .56, hi + .05), (h.x + .72, hi + .4), (h.x - .72, hi + .4)], -.03, 0, RED)
            p.keystone(m, h.x, hi + .05, hi + .56, .24, -.07, 0)
            m.box(h.x - .64, h.x + .64, -.1, .1, lo - .13, lo, STONE, "b")
            m.box(h.x - .55, h.x + .55, -.025, 0, lo - .5, lo - .13, RED, "t")
        if stripes:
            n = 5 if i < 2 else 4
            for j in range(n):
                z = z0 + (z1 - z0) * (j + .25) / n
                for a, b in ((0, .7), (w - .7, w)):
                    m.box(a, b, -.05, 0, z, z + .38, STONE)


def cruciform(m, c, rng, lo=7.75, hi=10.35):
    """Ventana noble de cruceta con marco de piedra, claves y repisa colgada."""
    h = k.Hole(c, 1.72, lo, hi)
    k.architrave(m, h, 0, .3, .09, .06, sill=False)
    for a, b in ((-.86, -.03), (.03, .86)):
        for z0, z1, rows in ((lo, hi - .68, 3), (hi - .58, hi, 1)):
            k.light(m, k.Hole(c + (a + b) / 2, b - a, z0, z1), .1, rng, 2, rows, WHITE)
    m.box(c - .06, c + .06, .02, .14, lo, hi, WHITE)
    m.box(c - .86, c + .86, .02, .14, hi - .68, hi - .58, WHITE)
    for s in (-1, 0, 1):
        x = c + s * .62
        m.polygon([(x - .13, hi + .1), (x + .13, hi + .1), (x + .19 + .05 * s, BAND), (x - .19 + .05 * s, BAND)], -.14, 0, STONE)
    m.box(c - 1.05, c + 1.05, -.16, .1, lo - .16, lo, STONE, "b")
    m.box(c - .98, c + .98, -.08, 0, lo - .68, lo - .16, STONE)
    return h


def low(w, kind, rng):
    """Bajo y planta noble: `v` corriente, `n` junto a la puerta, `P` cuerpo extremo, `D` portada."""
    m, c = Mesh(), w / 2
    if kind == "D":
        h = k.Hole(c, 2.6, BASE, 7.7, 1.3)
        m.wall(0, w, BASE, PL - .25, 0, [(c - 1.3, c + 1.3, BASE, PL - .25)], RED, 2)
        k.wall(m, 0, w, PL - .25, BAND, 0, [k.Hole(c, 2.6, PL - .25, 7.7, 1.3)], BROWN, .5, GREEN, 1.6)
        # puerta verde con cuatro hojas acristaladas, cuarterones y abanico
        m.box(c - 1.3, c + 1.3, .3, .4, BASE, 7.7, GREEN, "b")
        for s in (-1, 1):
            for x in (.3, .9):
                m.box(c + s * x - .2, c + s * x + .2, .27, .3, 4.85, 6.7, "vidrio_claro", "b")
                for z in (5.3, 5.75, 6.2):
                    m.box(c + s * x - .2, c + s * x + .2, .25, .27, z, z + .04, GREEN, "b")
                k.panel(m, c + s * x - .2, c + s * x + .2, 4.1, 4.7, .3, GREEN)
                k.panel(m, c + s * x - .2, c + s * x + .2, 6.95, 7.45, .3, GREEN)
        m.box(c - 1.3, c + 1.3, .2, .3, 6.75, 6.85, GREEN, "b")
        m.box(c - 1.3, c + 1.3, .18, .3, 7.55, 7.72, GREEN, "b")
        m.polygon([(c - 1.3 * math.cos(math.pi * i / 14), 7.7 + 1.3 * math.sin(math.pi * i / 14)) for i in range(15)][::-1], .3, .34, "vidrio_claro")
        k.ring(m, c, 7.7, 1.16, 1.16, .14, .2, .12, GREEN)
        # arco de dovelas alternas y jambas almohadilladas
        n = 13
        for i in range(n):
            a, b = math.pi * i / n, math.pi * (i + 1) / n
            r = 1.98 if i % 2 else 2.14
            q = [(c - q * math.cos(t), 7.7 + q * math.sin(t)) for q, t in ((1.3, a + .015), (1.3, b - .015), (r, b - .015), (r, a + .015))]
            m.polygon(q[::-1], -.12, .02, STONE)
        for s in (-1, 1):
            for i in range(6):
                z = BASE + 1.15 + i * .45
                a, b = sorted((c + s * 1.3, c + s * (1.98 if i % 2 else 2.14)))
                m.box(max(0, a), min(w, b), -.12, .02, z, z + .42, STONE)
            m.box(*sorted((c + s * 1.3, c + s * 2.0)), -.06, .02, BASE, BASE + 1.15, RED, "b")
        k.console(m, c, 10.0, -.12, 1.1, .3, STONE, .42)
        m.box(c - 1.68, c + 1.68, -.08, 0, 10.1, 10.85, STONE)
        text(m, "GREAT SCOTLAND YARD", c, -.085, 10.4, .19, "hierro", .03)
        for s in (-1, 1):
            m.box(c + s * 1.98 - .3, c + s * 1.98 + .3, -.12, 0, 9.85, BAND, STONE)
        return m
    tall = kind == "n"
    first = k.Hole(c, 1.5 if tall else 1.72, 4.25, 6.45 if tall else 5.45, 0 if tall else .72)
    noble = k.Hole(c, 1.72, 7.75, 10.35)
    box = first.box
    m.wall(0, w, BASE, PL - .25, 0, [(box[0], box[1], box[2], PL - .25)] if not tall else [(box[0], box[1], box[2], PL - .25)], RED, 2)
    up = k.Hole(c, first.w, PL - .25, first.spring, first.rise) if first.spring > PL - .25 else None
    if up:
        k.wall(m, 0, w, PL - .25, BAND, 0, [up, noble], BROWN, .2, STONE, 1.6)
    else:  # el arranque del arco queda bajo la faja del zócalo
        q = PL - .25
        half = .86 * math.sqrt(max(0, 1 - ((q - first.spring) / first.rise) ** 2))
        cap = k.Hole(c, 2 * half, q, q + .001, first.spring + first.rise - q)
        k.wall(m, 0, w, q, BAND, 0, [cap, noble], BROWN, .2, STONE, 1.6)
        m.polygon([(c - .86, first.spring), (c - half, q), (c - .86, q)], 0, .1, RED)
        m.polygon([(c + .86, first.spring), (c + .86, q), (c + half, q)], 0, .1, RED)
    k.light(m, first, .12, rng, 4, 4, WHITE)
    if tall:
        for s in (-1, 1):
            for i in range(6):
                a, b = sorted((c + s * .75, c + s * (1.0 if i % 2 else 1.18)))
                m.box(a, b, -.08, 0, BASE + .1 + i * .42, BASE + .5 + i * .42, STONE)
        for s in (-1, 0, 1):
            x = c + s * .5
            m.polygon([(x - .14, 6.45), (x + .14, 6.45), (x + .2 + .06 * s, 6.95), (x - .2 + .06 * s, 6.95)], -.13, 0, STONE)
        k.string(m, [(c - 1.2, 0), (c + 1.2, 0)], 6.95, .16, .14)
        m.box(c - 1.0, c + 1.0, -.08, 0, 7.05, 7.1, STONE)
    else:
        k.ring(m, c, first.spring, .86, first.rise, .3, -.05, .05, RED)
        p.keystone(m, c, first.spring + first.rise - .04, first.spring + first.rise + .55, .42, -.13, 0)
        for x in (-.43, 0, .43):
            top = first.spring + first.rise * math.sqrt(1 - (x / .86) ** 2)
            m.box(c + x - (.045 if x == 0 else .018), c + x + (.045 if x == 0 else .018), .06, .12, first.spring, top, WHITE, "btd")
    k.railing(m, c - .8, c + .8, -.05, 4.25, .6, .8)
    cruciform(m, c, rng)
    for a, b in ((0, box[0] - (.45 if tall else 0)), (box[1] + (.45 if tall else 0), w)):  # albardilla del zócalo
        m.sweep([(0, PL - .3), (.08, PL - .28), (.08, PL - .06), (0, PL)], [(a, 0), (b, 0)], STONE, caps=False)
    return m


def lantern(x, y, z, r):
    """Farol de cobre de pared."""
    m = Mesh()
    m.box(x - .02, x + .02, y, 0, z + .62 * r * 2, z + .62 * r * 2 + .05, "hierro")
    for (r0, z0), (r1, z1) in (((.22 * r, 0), (.42 * r, .95 * r)), ((.46 * r, .95 * r), (.12 * r, 1.4 * r))):
        ring = lambda q, h: [(x - q, y - q, z + h), (x + q, y - q, z + h), (x + q, y + q, z + h), (x - q, y + q, z + h)]  # noqa: E731
        a, b = ring(r0, z0), ring(r1, z1)
        for i in range(4):
            m.face([a[i], a[(i + 1) % 4], b[(i + 1) % 4], b[i]], "cristal_farola" if z0 == 0 else "cobre_nuevo")
            if z0 == 0:
                m.tube([a[i], b[i]], .025 * r, "cobre_nuevo", 4)
        m.face(b, "cobre_nuevo")
    return m


def line(back=14.8):
    e = LENGTH
    return [(0, back), (0, -OUT), (ENDS, -OUT), (ENDS, 0), (e - ENDS, 0), (e - ENDS, -OUT), (e, -OUT), (e, 7)]


def roof():
    m, rng = Mesh(), random.Random(1910)
    e = LENGTH
    rim = [(0, 14.8), (0, 0), (e, 0), (e, 27.8), (39, 28), (39.4, 34.9), (9.8, 35), (9.6, 27.9), (4.4, 28.1), (4.4, 14.8)]
    yard = [(16, 16), (22, 16), (22, 25), (16, 25)]
    slope(m, rim, [(.5, TOP - .3), (.55, TOP), (1.9, LOFT), (3.6, ROOF)], True)
    from canada import offset
    deck(m, offset(rim, -3.6, True), ROOF, [yard[::-1]])
    well(m, yard, 8, ROOF)
    m.sweep([(0, ROOF), (.1, ROOF + .05), (.1, ROOF + .3), (-.15, ROOF + .3), (-.15, ROOF)], yard[::-1], STONE, closed=True, caps=False)
    for i in range(7):
        k.dormer(m, X(i) + BAY / 2, .62, TOP + .15, 2.2, 2.0, rng, 2.2, "plano", cols=4)
    for x in (ENDS / 2, e - ENDS / 2):
        k.dormer(m, x, .4, TOP + .15, 2.5, 2.3, rng, 2.4, "frontón", cols=4)
    # costados y trasera
    for i, (a, b) in enumerate(zip(rim, [*rim[1:], rim[0]])):
        if i == 1:
            continue
        rear(m, a, b, BASE, CORN + .5, BROWN, 3.6, start=15 if i == 2 else 13 if i in (8, 9, 7) else None)
        at, w = span(a, b)
        cap = Mesh()
        cap.sweep([(0, CORN + .3), (.25, CORN + .5), (.25, CORN + .7), (0, CORN + .8), (0, TOP), (-.5, TOP), (-.5, TOP - .4)], [(0, 0), (w, 0)], STONE, caps=False)
        m.add(cap, at)
    for x, y in ((7, 9), (30, 9), (30, 27)):
        k.chimney(m, x, y, ROOF - 1, ROOF + 2.2, 2.4, .9, RED, 4, along=True)
    for x, y, w, d in ((13, 6, 9, 5), (25, 14, 6, 8)):
        prism(m, [(x, y), (x + w, y), (x + w, y + d), (x, y + d)], ROOF, ROOF + 1.1, "aluminio", "aluminio")
    return m


def build(define, put):
    at = span(A, B)[0]
    rng = random.Random(1829)
    upper, ends = Mesh(), Mesh()
    pair(upper, BAY, rng)
    pair(ends, ENDS, rng, True)
    lows = {"v": (0, 1, 5, 6), "n": (2, 4), "D": (3,)}
    for kind, places in lows.items():
        part = low(BAY, kind, random.Random(ord(kind)))
        for j, i in enumerate(places):
            q = at @ shift(X(i))
            put(f"yard_{kind}", q) if j else define(f"yard_{kind}", part, q)
    for i in range(7):
        put("yard_pares", at @ shift(X(i))) if i else define("yard_pares", upper, at @ shift(X(i)))
    ends.add(low(ENDS, "P", random.Random(4)))
    for j, x in enumerate((0, LENGTH - ENDS)):
        put("yard_extremo", at @ shift(x, -OUT)) if j else define("yard_extremo", ends, at @ shift(x, -OUT))
    trim, path = Mesh(), line()
    trim.sweep([(0, BAND), (.06, BAND + .02), (.06, BAND + .3), (.18, BAND + .42), (.18, BAND + .62), (0, F1)], path, STONE, caps=False)
    k.cornice(trim, path, CORN - .1, CORN + .85, .85, STONE, .55, True, .35)
    trim.sweep([(0, CORN + .85), (0, TOP - .15), (.07, TOP - .12), (.07, TOP), (-.5, TOP), (-.5, TOP - .4)], path, STONE, caps=False)
    for a, b, y in ((path[2], path[3], 0), (path[4], path[5], 0)):  # cantos de los cuerpos extremos
        trim.face([(*a, PL), (*b, PL), (*b, CORN), (*a, CORN)], BROWN)
        trim.face([(*a, BASE), (*b, BASE), (*b, PL), (*a, PL)], RED)
    for x, s in ((0, -1), (LENGTH, 1)):  # vuelta de la esquina
        for z0, z1, mat in ((BASE, PL, RED), (PL, TOP - .1, BROWN)):
            q = [(x, -OUT, z0), (x, 0, z0), (x, 0, z1), (x, -OUT, z1)]
            trim.face(q[::s], mat)
    c = X(3) + BAY / 2
    k.cornice(trim, [(c - 2.5, 0), (c - 2.5, -.25), (c + 2.5, -.25), (c + 2.5, 0)], 11.0, 11.95, .6, STONE, .3, True, .2)
    trim.box(c - 2.5, c + 2.5, -.25, 0, 11.0, 11.05, STONE, "b")
    for s in (-1, 1):
        trim.add(lantern(c + s * 2.45, -.62, 7.75, 1.0))
        for x in (6, 10):
            trim.add(lantern(c + s * x, -.5, 7.7, .8))
    for i in (-1, 0, 1):
        trim.tube([(c + i * 2.1, -.3, 11.95), (c + i * 2.1, -1.9, 17.4)], .05, WHITE, 6)
    define("yard_fajas", trim, at)
    define("yard_cubierta", roof(), at)
    flag = Mesh()
    banner(flag, 0, 0, 0, 1.9, .95, union, 24, 12)
    for i in (-1, 0, 1):
        q = at @ Matrix.Translation((c + i * 2.1, -1.85, 17.2)) @ Matrix.Rotation(math.radians(80), 4, "Y") @ Matrix.Rotation(math.pi / 2, 4, "X")
        put("yard_bandera", q) if i > -1 else define("yard_bandera", flag, q)
