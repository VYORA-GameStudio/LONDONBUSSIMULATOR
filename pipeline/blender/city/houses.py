"""Acera este de Parliament Street: una función por casa, de norte (izquierda) a sur (derecha).

Anchos, materiales, plantas y alturas: planta real de Overture y LiDAR. Composición: fichas de Historic England
(docs/etapa-1/referencias.md). Lo que ninguna fuente detalla está interpretado y ahí se dice.
X de 0 a w, Z=0 en la acera, exterior hacia -Y.
"""
import math
import random

from mathutils import Matrix

import kit as k
import parts as p
from kit import SLATE, STUCCO, Hole, side
from mesh import Mesh
from parts import GRANITE, LEAD, STONE, WALL

RED, STOCK, AMBER, BUFF, BATH, SANDSTONE = "ladrillo_rojo", "ladrillo_gris", "ladrillo_ambar", "terracota", "piedra_bath", "arenisca"


def even(w, n, margin=0.0):
    return [margin + (w - 2 * margin) * (i + .5) / n for i in range(n)]


def plinth(m, x0, x1, y=0.0, h=.5, mat=GRANITE, proj=.08):
    m.sweep([(proj, -.6), (proj, h - .05), (0, h)], [(x0, y), (x1, y)], mat, caps=True)


def parapet(m, x0, x1, y, z, h=.9, mat=STONE, cope=STONE):
    m.box(x0, x1, y, y + .35, z, z + h, mat, "d")
    m.box(x0, x1, y - .06, y + .41, z + h, z + h + .14, cope, "d")


# --- 85 Whitehall: casa de ladrillo del XVIII, tres vanos, bajo de estuco acanalado -------------------------
def n85(w=7.1):
    m, rng, xs = Mesh(), random.Random(85), even(7.1, 3, .35)
    ground = [Hole(xs[0], 1.15, 0.95, 3.15), Hole(xs[1], 1.15, .95, 3.15), Hole(xs[2], 1.2, .1, 3.15)]
    k.wall(m, 0, w, 0, 4.0, 0, ground, STUCCO, .3, STUCCO, course=.42, joint=.025)
    for h in ground[:2]:
        k.light(m, h, .2, rng, 1, 2)
        m.box(h.box[0] - .1, h.box[1] + .1, -.12, .1, .82, .95, STUCCO, "b")
    k.door(m, ground[2], .22, rng)
    plinth(m, 0, xs[2] - .7, 0, .5, STUCCO)
    k.string(m, [(0, 0), (w, 0)], 3.95, .14, .3, STUCCO)

    def noble(h, i):
        k.architrave(m, h, 0, .17, .07, .06, STUCCO)
        k.hood(m, h.x, h.w + .75, h.box[3] + .22, 0, .24, True, STUCCO)
    k.storey(m, w, 4.2, 8.35, xs, 1.15, 4.85, 7.35, STOCK, rng, dress=noble, cols=1, rows=2, jamb=STUCCO)
    k.string(m, [(0, 0), (w, 0)], 8.3, .1, .28, STUCCO)
    k.storey(m, w, 8.5, 12.2, xs, 1.12, 9.1, 11.15, STOCK, rng, dress=lambda h, i: k.architrave(m, h, 0, .16, .06, .05, STUCCO), cols=1, rows=2, jamb=STUCCO)
    k.cornice(m, [(0, 0), (w, 0)], 12.2, 12.85, .42, STUCCO, .5)
    k.storey(m, w, 12.8, 16.6, xs, 1.1, 13.5, 15.3, STOCK, rng, dress=lambda h, i: k.architrave(m, h, 0, .14, .05, 0, STUCCO), cols=1, rows=2, jamb=STUCCO)
    k.string(m, [(0, 0), (w, 0)], 16.4, .16, .3, STUCCO)
    parapet(m, 0, w, 0, 16.7, .85, STOCK)
    # vuelta norte, al patio de Richmond House
    f = Mesh()
    f.wall(-12.6, 0, 0, 17.55, 0, [], STOCK, 2.5)
    for z0, z1 in ((4.85, 7.2), (9.1, 11.1), (13.5, 15.2)):
        for x in (-9.6, -3.4):
            h = Hole(x, 1.1, z0, z1)
            f.box(x - .55, x + .55, -.012, 0, z0, z1, p.DARK, "b")
            p.window(f, x, z0, z1, 1.1, -.06, rng, 1, 2, k.WHITE)
            k.architrave(f, h, -.02, .14, .06, 0, STUCCO)
    k.string(f, [(-12.6, 0), (0, 0)], 3.95, .12, .28, STUCCO)
    k.string(f, [(-12.6, 0), (0, 0)], 8.3, .1, .28, STUCCO)
    m.add(f, side(w))
    k.mansard(m, 0, w, .6, 12.4, 16.8, 2.1, 1.9, SLATE, (True, False))
    k.chimney(m, w - .5, 5, 17, 21, 2.6, .8, STOCK, 5, along=True)
    return m


# --- 54, antiguo banco (A. Williams, 1898-9): granito gris, ladrillo rojo y piedra; mansarda de pizarra -----
def n54(w=14.7):
    m, rng = Mesh(), random.Random(54)
    ends, mid = 3.5, even(w, 3, 3.5)
    xs = [ends / 2, *mid, w - ends / 2]
    # bajo: arquería de granito entre columnas adosadas
    holes = [Hole(x, 1.75, 1.05 if i != 4 else .1, 3.15, .875) for i, x in enumerate(xs)]
    k.wall(m, 0, w, 0, 5.0, 0, holes, GRANITE, .45, GRANITE, course=.5, joint=.03)
    for i, h in enumerate(holes):
        if i == 4:
            k.door(m, h, .34, rng, "puerta", (2, 4))
        else:
            k.light(m, h, .34, rng, 2, 2, p.OAK)
            m.box(h.box[0] - .1, h.box[1] + .1, -.14, .2, .9, 1.05, GRANITE, "b")
        k.archivolt(m, h, 0, .24, .07, True, GRANITE, False)
    edges = [0.35, ends, *[(a + b) / 2 for a, b in zip(mid, mid[1:])], w - ends, w - .35]
    for x in edges:
        m.box(x - .3, x + .3, -.42, 0, -.3, .85, GRANITE, "bd")
        m.lathe([(.27, .85), (.27, .95), (.22, 1.02), (.21, 1.1), (.2, 3.9), (.17, 4.15), (.22, 4.2), (.19, 4.26), (.27, 4.42), (.27, 4.5)], (x, -.2), GRANITE, 8 if p.Detail.far else 16)
    k.cornice(m, [(0, -.12), (w, -.12)], 4.5, 5.5, .5, STONE, 0, True, .55)
    # tres plantas de ladrillo con fajas de piedra
    for z in (6.9, 8.4, 11.1, 12.5, 14.6):
        m.box(0, w, -.035, .02, z, z + .24, STONE, "b")
    levels = ((5.4, 9.5, 6.1, 8.55), (9.5, 13.2, 10.2, 12.2), (13.2, 16.5, 13.9, 15.55))
    for n, (z0, z1, lo, hi) in enumerate(levels):
        def dress(h, i, n=n):
            k.architrave(m, h, 0, .18, .08, 0)
            if n == 0:
                p.pediment(m, h.x, h.box[3] + .2, h.w + .5, -.08, .1, i % 2 == 1)
            elif n == 1:
                k.hood(m, h.x, h.w + .6, h.box[3] + .2, 0, .2)
            else:
                p.keystone(m, h.x, h.box[3] - .02, h.box[3] + .42, .26, -.17, 0)
            m.box(h.x - .035, h.x + .035, .08, .16, h.z0, h.spring, STONE, "btd")
        k.storey(m, w - ends, z0, z1, mid, 1.45, lo, hi, RED, rng, dress=dress, cols=2, rows=2, x0=ends, depth=.24)
        for a in (0, w - ends):  # cuerpos extremos, algo salientes, con ventana triple
            x = a + ends / 2
            m.box(a + .02, a + ends - .02, -.2, 0, z0, z1, RED, "bftd")
            h = Hole(x, 2.1, lo, hi)
            k.wall(m, a + .02, a + ends - .02, z0, z1, -.2, [h], RED, .3)
            k.light(m, h, .02, rng, 3, 2)
            k.architrave(m, h, -.2, .18, .08, .06)
            for c in (-.36, .36):
                m.box(x + c - .06, x + c + .06, -.12, .08, lo, hi, STONE, "btd")
            m.box(h.box[0], h.box[1], -.12, .08, lo + (hi - lo) * .66, lo + (hi - lo) * .66 + .11, STONE, "b")
            if n == 0:
                k.hood(m, x, 3.1, hi + .24, -.2, .28)
        for a, s in ((0.02, -1), (ends - .02, 1), (w - ends + .02, -1), (w - .02, 1)):
            k.quoins(m, a, s, z0, z1, -.2, STONE, .37, .04)
    path = [(0, -.2), (ends, -.2), (ends, 0), (w - ends, 0), (w - ends, -.2), (w, -.2)]
    k.string(m, path, 9.4, .1, .26)
    k.string(m, path, 13.1, .1, .26)
    k.cornice(m, path, 16.5, 17.55, .5, STONE, .5, False, .45)
    k.balustrade(m, (ends + .1, w - ends - .1), .05, 17.55, .95)
    # hastiales curvos sobre los cuerpos extremos
    for a in (0, w - ends):
        gable(m, a + .05, a + ends - .05, 17.55, 5.6, -.15, rng, RED, STONE)
        k.mansard(m, a + .3, a + ends - .3, .5, 9, 17.6, 3.6, 1.3)
    k.mansard(m, ends - .3, w - ends + .3, .6, 14, 17.6, 3.8, 1.5)
    for x in mid:
        k.dormer(m, x, .75, 18.4, 1.5, 2.0, rng, 1.7, "curvo")
    k.chimney(m, w - .5, 6.5, 18, 24.6, 3, .85, RED, 6, along=True)
    k.chimney(m, .5, 6.5, 18, 23.6, 3, .85, RED, 6, along=True)
    return m


def gable(m, x0, x1, z, h, y, rng, mat, trim, window=True, volutes=True):
    """Hastial de perfil mixtilíneo, con ventana, faja y remate."""
    w, c = x1 - x0, (x0 + x1) / 2
    half = w / 2
    shape = [(1, 0), (1, .22), (.86, .25), (.8, .34), (.66, .42), (.6, .5), (.6, .64), (.5, .66), (.44, .74), (.3, .82), (.26, .86)]
    top = [(.26 * math.cos(math.pi * i / 8), .86 + .14 * math.sin(math.pi * i / 8)) for i in range(1, 8)]
    right = [(c + a * half, z + b * h) for a, b in shape]
    line = right + [(c + a * half, z + b * h) for a, b in top] + [(2 * c - a, b) for a, b in reversed(right)]
    m.polygon(line, y, y + .35, mat, True)
    for (ax, az), (bx, bz) in zip(line, line[1:]):  # albardilla
        m.face([(ax, y - .09, az), (bx, y - .09, bz), (bx, y + .42, bz), (ax, y + .42, az)][::-1], trim)
        n = math.hypot(bx - ax, bz - az) or 1
        dx, dz = -(bz - az) / n * .13, (bx - ax) / n * .13
        m.face([(ax, y - .09, az), (ax + dx, y - .09, az + dz), (bx + dx, y - .09, bz + dz), (bx, y - .09, bz)], trim)
    if window:
        hole = Hole(c, w * .36, z + h * .12, z + h * .38)
        m.box(hole.box[0], hole.box[1], y - .015, y, hole.z0, hole.spring, p.DARK, "b")
        p.window(m, c, hole.z0, hole.spring, hole.w, y - .07, rng, 2, 2, k.WHITE)
        k.architrave(m, hole, y - .03, .13, .07)
        p.pediment(m, c, hole.spring + .16, hole.w + .2, y - .05, .05, True)
    for b in (.22, .64):
        a = next(s for s, t in shape if t == b) * half
        m.sweep([(0, z + b * h - .1), (.07, z + b * h - .05), (.12, z + b * h + .05), (0, z + b * h + .1)], [(c - a, y), (c + a, y)], trim)
    if volutes and not p.Detail.far:
        for s in (-1, 1):
            q = (c + s * half * .76, z + h * .33)
            m.tube([(q[0] + (.34 - .03 * i) * math.cos(i * .8) * s, y - .06, q[1] + (.34 - .03 * i) * math.sin(i * .8)) for i in range(10)], .06, trim, 5)
    p.urn(m, c, y + .17, z + h, .95)
    k.rosette(m, c, z + h * .76, y, .26, trim)


# --- 53 (H. Huntly-Gordon, 1896): ladrillo rojo y terracota ocre, torrecilla al norte y hastial al sur -------
def n53(w=12.1):
    m, rng = Mesh(), random.Random(53)
    turret, bay = 2.5, 3.5
    mid = [turret + (w - turret - bay) * t for t in (.27, .73)]
    # bajo de terracota: arcos rebajados y puerta descentrada
    spans = [(1.35, 1.5, .95), (4.05, 1.9, .95), (6.85, 1.9, .1), (10.2, 2.6, .95)]
    holes = [Hole(x, a, lo, 3.3, .42, False) for x, a, lo in spans]
    k.wall(m, 0, w, 0, 4.4, 0, holes, BUFF, .4, BUFF)
    plinth(m, 0, 5.8, 0, .55)
    plinth(m, 7.9, w, 0, .55)
    for i, h in enumerate(holes):
        if i == 2:
            k.door(m, h, .3, rng)
            for t in range(3):
                k.ring(m, h.x, h.spring, h.w / 2 + .13 * t, h.rise + .12 * t, .1, -.05 - .05 * t, .05 + .05 * t, BUFF, h)
        else:
            k.light(m, h, .28, rng, 2 if h.w < 2 else 3, 2, p.OAK)
            k.ring(m, h.x, h.spring, h.w / 2, h.rise, .2, -.07, .07, BUFF, h)
        for s in (-1, 1):
            m.box(*sorted((h.x + s * h.w / 2, h.x + s * (h.w / 2 + .2))), -.07, 0, h.z0, h.spring, BUFF, "bd")
    for x in (.3, 2.55, 5.5, 8.35, w - .28):
        k.shaft(m, x, 0, .5, 4.3, .4, .14, BUFF)
    k.cornice(m, [(0, -.06), (w, -.06)], 4.3, 5.35, .36, BUFF, 0, True, .62)
    k.scrolls(m, .2, w - .2, 4.55, 4.9, -.1, BUFF, 1)
    levels = ((5.3, 9.0, 6.0, 7.75), (9.0, 12.6, 9.6, 11.3), (12.6, 15.9, 13.1, 14.7))
    for n, (z0, z1, lo, hi) in enumerate(levels):
        def dress(h, i):
            k.ring(m, h.x, h.spring, h.w / 2, h.rise, .22, -.08, .08, BUFF, h)
            for s in (-1, 1):
                m.box(*sorted((h.x + s * h.w / 2, h.x + s * (h.w / 2 + .22))), -.08, 0, h.z0, h.spring, BUFF, "bd")
            m.box(h.box[0] - .28, h.box[1] + .28, -.16, .1, h.z0 - .14, h.z0, BUFF, "b")
            p.keystone(m, h.x, h.box[3] - .04, h.box[3] + .36, .24, -.16, 0, BUFF)
        # arcos carpaneles
        holes = [Hole(x, 1.55, lo, hi, .5) for x in mid]
        k.wall(m, turret, w - bay, z0, z1, 0, holes, RED, .32, BUFF)
        for i, h in enumerate(holes):
            k.light(m, h, .22, rng, 2, 2)
            dress(h, i)
        # cuerpo del hastial: ventana de montantes
        a = w - bay
        m.box(a, w, -.25, 0, z0, z1, RED, "bftd")
        mullioned(m, a + bay / 2, 2.4, lo, hi + .45, -.25, rng, a + .0, w, z0, z1, RED, BUFF, 3)
        # torrecilla: medio octógono
        drum(m, turret / 2 + .05, .12, 1.28, z0, z1, lo, hi + .4, rng, RED, BUFF)
        if n < 2:
            band = z1 - .52
            m.box(turret, a, -.05, .02, band, band + .44, BUFF, "b")
            k.scrolls(m, turret + .1, a - .1, band + .04, band + .4, -.05, BUFF, n)
            m.box(a, w, -.31, -.2, band, band + .44, BUFF, "b")
            k.scrolls(m, a + .1, w - .1, band + .04, band + .4, -.31, BUFF, n + 1)
    k.cornice(m, [(turret, 0), (w - bay, 0), (w - bay, -.25), (w, -.25)], 15.7, 16.9, .42, BUFF, .42, False, .5)
    k.scrolls(m, turret + .1, w - bay - .1, 16.0, 16.28, -.03, BUFF)
    parapet(m, turret, w - bay, .02, 16.9, .7, RED, BUFF)
    gable(m, w - bay, w, 16.9, 5.4, -.22, rng, RED, BUFF)
    k.mansard(m, w - bay + .25, w - .25, .4, 12, 16.9, 3.6, 1.2)
    k.mansard(m, turret - .4, w - bay + .3, .7, 12.5, 16.9, 3.4, 2.4)
    k.dormer(m, sum(mid) / 2, .9, 17.4, 1.7, 1.75, rng, 2, "frontón", face=BUFF)
    # ático de la torrecilla y cúpula de plomo con linterna
    c = (turret / 2 + .05, .12)
    drum(m, *c, 1.28, 15.9, 18.7, 16.75, 18.1, rng, BUFF, BUFF, True)
    seg = 12 if p.Detail.far else 24
    m.lathe([(1.3, 18.6), (1.5, 18.75), (1.52, 18.95), (1.36, 19.0), (1.34, 19.5), (1.22, 20.0), (1.0, 20.45), (.68, 20.8), (.42, 20.95), (.42, 21.05)], c, LEAD, seg)
    m.lathe([(.42, 21.05), (.42, 21.15), (.3, 21.2), (.3, 21.95), (.42, 22.0), (.42, 22.1), (.34, 22.2), (.2, 22.5), (.07, 22.7), (.05, 23.2), (.1, 23.28), (.01, 23.5)], c, BUFF, 8 if p.Detail.far else 12)
    k.chimney(m, w - .5, 6, 17, 23.4, 2.6, .8, RED, 5, along=True)
    k.chimney(m, .6, 7, 17, 22.4, 2.6, .8, RED, 5, along=True)
    return m


def mullioned(m, x, width, lo, hi, y, rng, x0, x1, z0, z1, mat, trim, n=3, transom=.64):
    """Ventana de montantes y travesaño en piedra, con su paño de muro."""
    h = Hole(x, width, lo, hi)
    k.wall(m, x0, x1, z0, z1, y, [h], mat, .3, trim)
    k.light(m, h, y + .2, rng, n, 2)
    lights(m, h, y, trim, n, transom)
    k.architrave(m, h, y, .16, .06, 0, trim)


def lights(m, h, y, trim, n=3, transom=.64):
    for i in range(1, n):
        c = h.box[0] + h.w * i / n
        m.box(c - .06, c + .06, y + .04, y + .24, h.z0, h.spring, trim, "btd")
    if transom:
        z = h.z0 + (h.spring - h.z0) * transom
        m.box(h.box[0], h.box[1], y + .05, y + .24, z - .055, z + .055, trim, "b")


def drum(m, cx, cy, r, z0, z1, lo, hi, rng, mat, trim, full=False):
    """Torrecilla octogonal: cinco caras a la calle (u ocho si `full`), con ventana en tres."""
    n = 8
    width = 2 * r * math.tan(math.pi / n)
    for i in range(n if full else 5):
        q = math.pi / 4 * ((i if full else i - 2))
        f = Mesh()
        if (i in (0, 1, 7) if full else i in (1, 2, 3)):
            h = Hole(0, width * .56, lo, hi)
            k.wall(f, -width / 2, width / 2, z0, z1, -r, [h], mat, .22, trim)
            k.light(f, h, -r + .14, rng, 1, 3)
            z = lo + (hi - lo) * .64
            f.box(h.box[0], h.box[1], -r + .02, -r + .16, z - .05, z + .05, trim, "b")
        else:
            f.wall(-width / 2, width / 2, z0, z1, -r, [], mat, 3)
        for s in (-1, 1):
            f.box(*sorted((s * width / 2, s * (width / 2 - .13))), -r - .04, -r, z0, z1, trim, "b")
        for z in (lo - .14, hi):
            f.box(-width / 2, width / 2, -r - .07, -r, z, z + .16, trim, "b")
        m.add(f, Matrix.Translation((cx, cy, 0)) @ Matrix.Rotation(q, 4, "Z"))


# --- 49 y 50 (c. 1880-90): pareja italianizante, cinco plantas y tres vanos cada una --------------------------
def n49(w=11.1):
    m, rng, half = Mesh(), random.Random(49), 11.1 / 2
    xs = [c for a in (0, half) for c in (a + .95, a + half / 2, a + half - .95)]
    # bajo reformado con granito y entablamento hondo a modo de rótulo
    doors = (0, 5)
    holes = [Hole(x, 1.15, .1 if i in doors else .9, 3.35) for i, x in enumerate(xs)]
    k.wall(m, 0, w, 0, 3.75, 0, holes, GRANITE, .45, GRANITE)
    for i, h in enumerate(holes):
        (k.door(m, h, .36, rng) if i in doors else k.light(m, h, .34, rng, 1, 2, p.OAK))
    for x in (.18, 1.78, half - 1.78, half, half + 1.78, w - 1.78, w - .18):
        k.shaft(m, x, 0, 0, 3.7, .32, .13, GRANITE)
    k.cornice(m, [(0, -.1), (w, -.1)], 3.7, 4.85, .4, STONE, 0, True, .66)

    def first(h, i):
        k.architrave(m, h, 0, .17, .08)
        k.hood(m, h.x, h.w + .66, h.box[3] + .22, 0, .26)
    k.storey(m, w, 4.8, 8.3, xs, 1.05, 5.3, 7.4, WALL, rng, dress=first, cols=1, rows=2)
    k.string(m, [(0, 0), (w, 0)], 8.25, .12, .24)

    def second(h, i):
        k.architrave(m, h, 0, .15, .06, .05)
        k.hood(m, h.x, h.w + .5, h.box[3] + .19, 0, .18, False)
    k.storey(m, w, 8.4, 11.4, xs, 1.02, 8.9, 10.6, WALL, rng, dress=second, cols=1, rows=2)
    k.string(m, [(0, 0), (w, 0)], 11.3, .12, .24)

    def arcade(h, i):  # arquería corrida sobre columnillas
        k.archivolt(m, h, 0, .17, .08, True, STONE, False)
        for s in (-1, 1):
            c = h.x + s * (h.w / 2 + .11)
            m.lathe([(.12, 11.6), (.12, 11.7), (.085, 11.76), (.08, 13.3), (.13, 13.42), (.13, 13.5)], (c, -.07), STONE, 5 if p.Detail.far else 10)
    k.storey(m, w, 11.4, 14.5, xs, 1.0, 11.75, 13.5, WALL, rng, rise=.5, dress=arcade, cols=1, rows=2)
    k.string(m, [(0, 0), (w, 0)], 14.4, .1, .2)
    k.storey(m, w, 14.5, 16.7, xs, .95, 14.95, 16.25, STONE, rng, dress=lambda h, i: k.architrave(m, h, 0, .12, .05), cols=1, rows=2)
    k.cornice(m, [(0, 0), (w, 0)], 16.6, 17.75, .62, STONE, .46, True, .4)
    for x in (.02, half, w - .02):
        s = 0 if x == half else (-1 if x < 1 else 1)
        for z0, z1 in ((4.9, 8.2), (8.5, 11.25), (11.55, 14.35), (14.6, 16.6)):
            k.quoins(m, x - .2 if not s else x, -1 if not s else s, z0, z1, 0, wide=(.3, .4) if not s else (.14, .22))
    k.balustrade(m, (0, w), .1, 17.75, .85, (half,))
    k.mansard(m, 0, w, .6, 11.5, 17.8, 1.5, 2.0)
    for x in (half / 2, w - half / 2):
        k.dormer(m, x, .95, 17.95, 1.5, 1.5, rng, 2)
    for x in (.45, half, w - .45):
        k.chimney(m, x, 5, 18, 21.8, 2.6, .8, STOCK, 5, along=True)
    return m


# --- 48, taberna de esquina (c. 1890-99): un vano a la calle y cinco a Derby Gate, miradores y hastial -------
def n48(w=5.75, deep=18.6):
    m, rng = Mesh(), random.Random(48)

    def pub(f, x0, x1, bays, doors):
        width = (x1 - x0) / bays
        holes = []
        for i in range(bays):
            c = x0 + width * (i + .5)
            holes.append(Hole(c, width - .62, .1 if i in doors else 1.0, 3.05, .3, False))
        k.wall(f, x0, x1, 0, 3.75, 0, holes, STONE, .35)
        for i, h in enumerate(holes):
            if i in doors:
                k.door(f, h, .28, rng, "puerta", (2, 3))
            else:
                k.light(f, h, .22, rng, max(2, round(h.w / .7)), 3, p.OAK)
                f.box(h.box[0], h.box[1], -.02, .2, .55, 1.0, p.OAK, "bd")
            k.ring(f, h.x, h.spring, h.w / 2, h.rise, .13, -.05, .05, STONE, h)
        for i in range(bays + 1):
            c = min(max(x0 + width * i, x0 + .24), x1 - .24)
            f.box(c - .2, c + .2, -.2, 0, -.4, .75, GRANITE, "bd")
            k.shaft(f, c, 0, .75, 3.6, .36, .17, GRANITE, .3)
        f.box(x0, x1, -.17, .02, 3.6, 4.2, "rotulo", "b")
        k.string(f, [(x0, -.12), (x1, -.12)], 4.18, .22, .28)

    def floors(f, x0, x1, xs, oriel):
        """Tres plantas con un mirador de dos alturas centrado en oriel."""
        flat = [x for x in xs if abs(x - oriel) > .1]
        for z0, z1, lo, hi in ((4.3, 8.0, 5.0, 7.3), (8.0, 11.5, 8.6, 10.8), (11.5, 15.0, 12.2, 14.2)):
            top = z0 > 11
            holes = [Hole(x, 1.5, lo, hi) for x in (xs if top else flat)]
            k.wall(f, x0, x1, z0, z1, 0, holes, WALL, .3)
            for h in holes:
                k.light(f, h, .2, rng, 2, 3)
                lights(f, h, 0, STONE, 2)
                k.architrave(f, h, 0, .15, .06)
                if top:
                    p.pediment(f, h.x, hi + .16, h.w + .16, -.05, .05, True)
                else:
                    k.hood(f, h.x, h.w + .5, hi + .18, 0, .16, False)
            k.string(f, [(x0, 0), (x1, 0)], z1 - .2, .1, .22)
        bay_window(f, oriel, 3.3, ((4.5, 7.95, 5.15, 7.3), (7.95, 11.4, 8.7, 10.85)), rng)

    pub(m, 0, w, 2, (1,))
    floors(m, 0, w, [w / 2], w / 2)
    k.cornice(m, [(0, 0), (w, 0)], 14.9, 15.75, .4, STONE, .4, False, .45)
    gable(m, .1, w - .1, 15.75, 5.6, -.02, rng, STONE, STONE)
    k.statue(m, w / 2, -.35, 15.8, 1.5)
    f = Mesh()
    xs = even(deep, 5, .5)
    pub(f, 0, deep, 5, (2,))
    floors(f, 0, deep, xs, xs[2])
    k.cornice(f, [(0, 0), (deep, 0)], 14.9, 15.75, .4, STONE, .4, False, .45)
    gable(f, xs[2] - 2.1, xs[2] + 2.1, 15.75, 4.6, 0, rng, STONE, STONE)
    for x in (xs[0], xs[4]):
        k.dormer(f, x, .35, 16.1, 1.5, 1.7, rng, 1.8)
    parapet(f, 0, xs[2] - 2.1, .02, 15.75, .4)
    parapet(f, xs[2] + 2.1, deep, .02, 15.75, .4)
    m.add(f, side(w, False))
    k.mansard(m, .35, w - .3, .3, deep, 15.75, 3.2, 1.35, SLATE, (False, True))
    m.wall(0, w, 0, 15.75, deep, [], STOCK, 6)
    k.chimney(m, .45, 5, 16, 21.4, 2.4, .75, RED, 5, along=True)
    k.chimney(m, .45, 14, 16, 21.4, 2.4, .75, RED, 5, along=True)
    text(m, "THE OMNIBUS", w / 2, -.185, 3.72, .42)
    lamp_bracket(m, w - .3, -.2, 5.2)
    return m


def bay_window(m, x, width, floors, rng, mat=STONE, out=.62, base=True, top=True):
    """Mirador ochavado de varias alturas, con maineles en forma de pilastra."""
    a, b, q = x - width / 2, x + width / 2, out * .85
    path = [(a, 0), (a + q, -out), (b - q, -out), (b, 0)]
    for z0, z1, lo, hi in floors:
        for (ax, ay), (bx, by), n in ((path[0], path[1], 1), (path[1], path[2], 3), (path[2], path[3], 1)):
            length = math.hypot(bx - ax, by - ay)
            f, h = Mesh(), Hole(length / 2, length - .3, lo, hi)
            k.wall(f, 0, length, z0, z1, 0, [h], mat, .18, mat)
            k.light(f, h, .1, rng, n, 3)
            lights(f, h, -.04, mat, n)
            if n > 1:
                k.scrolls(f, .2, length - .2, z0 + .12, lo - .14, 0, mat)
                for i in range(n + 1):
                    k.shaft(f, .11 + (length - .22) * i / n, 0, lo - .05, hi + .12, .13, .06, mat, .16)
            m.add(f, Matrix.Translation((ax, ay, 0)) @ Matrix.Rotation(math.atan2(by - ay, bx - ax), 4, "Z"))
        k.string(m, path, z1 - .28, .1, .26, mat)
    if top:
        z = floors[-1][1]
        m.face([(px, py, z) for px, py in path], LEAD)
        m.sweep([(0, z), (.05, z + .02), (.05, z + .42), (.1, z + .46), (.1, z + .56), (-.12, z + .58), (-.12, z)], path, mat, caps=False)
    if base:  # repisa moldurada
        z = floors[0][0]
        for i, (t, dz) in enumerate(((1, 0), (.96, -.12), (.72, -.3), (.42, -.46), (.12, -.62))):
            ring_ = [(a + (x - a) * (1 - t) * .5, 0), (a + q + (x - a - q) * (1 - t) * .5, -out * t), (b - q - (b - q - x) * (1 - t) * .5, -out * t), (b - (b - x) * (1 - t) * .5, 0)]
            row = [(px, py, z + dz) for px, py in ring_]
            if i:
                m.grid([row, last], mat, smooth=False)
            last = row


def text(m, words, x, y, z, size, mat="dorado"):
    """Rótulo en relieve con la tipografía libre incluida en Blender."""
    import bpy
    curve = bpy.data.curves.new("rotulo", "FONT")
    curve.body, curve.size, curve.align_x, curve.extrude, curve.resolution_u = words, size, "CENTER", .012, 2
    obj = bpy.data.objects.new("rotulo", curve)
    data = obj.to_mesh()
    for poly in data.polygons:
        m.face([(x + data.vertices[i].co.x, y - data.vertices[i].co.z, z + data.vertices[i].co.y) for i in poly.vertices], mat)
    obj.to_mesh_clear()
    bpy.data.objects.remove(obj)
    bpy.data.curves.remove(curve)


def lamp_bracket(m, x, y, z):
    """Muestra colgante lisa, sin marca."""
    m.tube([(x, y, z), (x, y - .95, z)], .022, p.IRON, 5)
    m.tube([(x, y, z - .5), (x, y - .3, z - .3), (x, y - .6, z)], .014, p.IRON, 4)
    m.box(x - .03, x + .03, y - .92, y - .2, z - 1.05, z - .1, "rotulo")
    k_ = Mesh()
    k.panel(k_, .06, .66, -1.0, -.15, 0, "dorado", .03, .012)
    for left in (True, False):
        m.add(k_, Matrix.Translation((x + (-.03 if left else .03), y - (.2 if left else .92), z)) @ side(0, left))
    m.lathe([(.01, z + .08), (.05, z), (.01, z - .08)], (x, y - .95), "dorado", 6)
