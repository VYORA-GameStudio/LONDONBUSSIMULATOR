"""Admiralty Citadel (Ministry of Works, con W. A. Forsyth, 1939-41): búnker de hormigón cubierto de enredadera.

Contorno de Overture y altura de cada cuerpo de LiDAR. De una foto de 2008: aristas redondeadas, troneras, remates lisos y enredadera hasta media altura
o hasta arriba. Estimado: número y sitio de las troneras, puerta, juntas de encofrado y borde de la enredadera.
Local: X este, Y norte desde (-100, 1140); Z=0 a 4 m sobre el mar.
"""
import math
import random

import numpy as np

import parts as p
from mesh import UV_SPAN, Mesh
from parts import DARK, STONE, shift

IVY, DECK = "enredadera", "piedra_rustica"
ORIGIN = (-100, 1140)
GATE = (-79.5, 1236.5)
# cuerpos: contorno antihorario (este, norte), cota superior sobre el mar y si lleva enredadera
BLOCKS = {
    "principal": ([(-109.9, 1216.7), (-109, 1213.4), (-102.9, 1212), (-91.2, 1164.6), (-93.5, 1158.9), (-74.3, 1144.4), (-71, 1145.2), (-68, 1158.5), (-66, 1172), (-75.6, 1210.5), (-82, 1212), (-85, 1224), (-88, 1232.1)], 17.9, (.7, 1)),
    "bajo_oeste": ([(-109, 1213.4), (-96.1, 1160.8), (-92.6, 1158.2), (-90, 1165), (-101.6, 1213)], 12, (.75, 1)),
    "norte": ([(-88.2, 1232), (-85.4, 1223), (-82.4, 1211), (-75.8, 1209.8), (-69, 1211), (-75.7, 1237.3), (-82.5, 1236)], 15.1, (.5, .95)),
    "bajo_este": ([(-72, 1145), (-59.2, 1148.1), (-58.4, 1156.2), (-57, 1159.2), (-55.2, 1159.6), (-56.8, 1168), (-58.4, 1167.6), (-69, 1211), (-76, 1210), (-66.4, 1172), (-69, 1158)], 12.2, (.3, .8)),
    "torre": ([(-70, 1171), (-66, 1172), (-75.4, 1207), (-79.4, 1206)], 20.2, None),
    "caseta": ([(-84, 1197.5), (-78.5, 1198.9), (-79.4, 1202.4), (-84.9, 1201)], 20, None),
    "torre_exenta": ([(-121.3, 1191.6), (-119.4, 1184.2), (-115.8, 1185.1), (-117.7, 1192.5)], 10, None),
    "bastion_suroeste": ([(-97.4, 1165.6), (-96.2, 1160.6), (-92.4, 1157.8), (-91, 1165.8)], 14.3, (.6, .9)),
    "bastion_sureste": ([(-62.4, 1151), (-58.9, 1151.9), (-58.2, 1156.4), (-62.2, 1155.6)], 15, None),
}
LOW = {"torre": 17.5, "caseta": 17.5, "bastion_sureste": 12}
# troneras: arista del cuerpo, fracción, cota, ancho y alto
SLITS = {
    "torre_exenta": [(0, .5, 8.8, 1.6, .6), (1, .5, 8.8, 1.4, .6), (2, .5, 8.8, 1.6, .6)],
    "principal": [(2, .12, 15, 2.6, 1.0), (2, .34, 15, 2.6, 1.0), (2, .56, 15, 2.6, 1.0), (2, .8, 15, 2.6, 1.0), (4, .3, 13.2, 2.2, 1.4), (4, .72, 13.2, 2.2, 1.4), (12, .25, 13.4, 2.6, 1.8), (12, .7, 13.4, 2.6, 1.8)],
    "bajo_este": [(0, .5, 9.6, 2.0, .9), (6, .3, 9.8, 2.2, .9), (6, .65, 9.8, 2.2, .9)], "norte": [(5, .5, 12.4, 1.8, 1.0)],
    "torre": [(1, .2, 19, 1.6, .6), (1, .5, 19, 1.6, .6), (1, .8, 19, 1.6, .6), (0, .5, 19, 1.4, .7), (3, .25, 19, 1.6, .6), (3, .6, 19, 1.6, .6)],
    "bastion_suroeste": [(0, .5, 13.1, 1.6, .6), (1, .5, 13.1, 1.6, .6)], "bastion_sureste": [(0, .5, 13.6, 1.4, .6), (1, .5, 13.6, 1.6, .6)],
}


key = lambda v: tuple(round(float(np.float32(c)), 3) for c in v)  # noqa: E731


class Clad(Mesh):
    """Malla con la enredadera desarrollada a lo largo del muro, para que la hoja no se estire en las curvas."""

    def __init__(self):
        super().__init__()
        self.arc, self.total = {}, 0

    def data(self, name, materials):
        mesh = super().data(name, materials)
        uv = mesh.uv_layers[0].data
        for poly in mesh.polygons:
            if mesh.materials[poly.material_index].name != IVY:
                continue
            at = [mesh.vertices[mesh.loops[i].vertex_index].co for i in poly.loop_indices]
            run = [self.arc[key(v)] for v in at]
            wrap = max(run) - min(run) > self.total / 2
            for i, v, s in zip(poly.loop_indices, at, run):
                uv[i].uv = ((s + (self.total if wrap and s < self.total / 2 else 0)) / UV_SPAN, v.z / UV_SPAN)
        return mesh


def rounded(ring, r=2.4, n=5):
    """Redondea las esquinas salientes. Devuelve la planta y, por lado original, sus extremos."""
    out, sides = [], []
    for i, b in enumerate(ring):
        a, c = ring[i - 1], ring[(i + 1) % len(ring)]
        la, lc = math.dist(a, b), math.dist(b, c)
        ua, uc = ((a[0] - b[0]) / la, (a[1] - b[1]) / la), ((c[0] - b[0]) / lc, (c[1] - b[1]) / lc)
        convex = ua[0] * uc[1] - ua[1] * uc[0] < 0
        d = min(r, la * .4, lc * .4) if convex and ua[0] * uc[0] + ua[1] * uc[1] > -.93 else 0
        p0, p1 = (b[0] + ua[0] * d, b[1] + ua[1] * d), (b[0] + uc[0] * d, b[1] + uc[1] * d)
        steps = 1 if p.Detail.far else n
        corner = [tuple((1 - t) ** 2 * p0[k] + 2 * t * (1 - t) * b[k] + t * t * p1[k] for k in (0, 1)) for t in (j / steps for j in range(steps + 1))] if d else [b]
        sides.append((corner[0], corner[-1]))
        out += corner
    return out, [(sides[i][1], sides[(i + 1) % len(sides)][0]) for i in range(len(sides))]


def block(name):
    ring, top, ivy = BLOCKS[name]
    m, rng = Clad(), random.Random(name)
    ring = [(x - ORIGIN[0], y - ORIGIN[1]) for x, y in ring]
    base, top = LOW.get(name, 2) - 4, top - 4
    plan, sides = rounded(ring)
    far = p.Detail.far
    n = len(plan)
    for i in range(n):  # paños divididos para la oclusión, con una junta de encofrado cada tongada
        a, b = plan[i], plan[(i + 1) % n]
        length = math.dist(a, b)
        cols = 1 if far else max(1, round(length / 3))
        rows = 1 if far else max(1, round((top - base) / 2.4))
        nx, ny = (b[1] - a[1]) / length, (a[0] - b[0]) / length
        at = lambda t, z, o=0.0: (a[0] + (b[0] - a[0]) * t + nx * o, a[1] + (b[1] - a[1]) * t + ny * o, z)  # noqa: B023, E731
        for r in range(rows):
            z0, z1 = base + (top - base) * r / rows, base + (top - base) * (r + 1) / rows
            for c in range(cols):
                t0, t1 = c / cols, (c + 1) / cols
                if far:
                    m.face([at(t0, z0), at(t1, z0), at(t1, z1), at(t0, z1)], STONE)
                    continue
                m.face([at(t0, z0), at(t1, z0), at(t1, z1 - .05), at(t0, z1 - .05)], STONE)
                m.face([at(t0, z1 - .05), at(t1, z1 - .05), at(t1, z1 - .025, -.03), at(t0, z1 - .025, -.03)], STONE)
                m.face([at(t0, z1 - .025, -.03), at(t1, z1 - .025, -.03), at(t1, z1), at(t0, z1)], STONE)
    m.sweep([(.0, top - .02), (.0, top), (-.12, top + .06), (-.7, top + .06), (-.7, top - .35)], plan, STONE, closed=True)
    m.face([(x, y, top - .3) for x, y in plan], DECK)
    if ivy:
        drape(m, plan, base, top, ivy, rng)
    for side, t, z, w, h in SLITS.get(name, ()):
        a, b = sides[side]
        length = math.dist(a, b)
        ux, uy = (b[0] - a[0]) / length, (b[1] - a[1]) / length
        s, z = length * t, z - 4
        at = lambda u, o, h_: (a[0] + ux * u + uy * o, a[1] + uy * u - ux * o, h_)  # noqa: B023, E731
        q = Mesh()
        for x0, x1, z0, z1 in ((-w / 2 - .3, w / 2 + .3, h / 2, h / 2 + .35), (-w / 2 - .3, w / 2 + .3, -h / 2 - .3, -h / 2), (-w / 2 - .3, -w / 2, -h / 2, h / 2), (w / 2, w / 2 + .3, -h / 2, h / 2)):
            q.box(x0, x1, -.42, .1, z0, z1, STONE)
        q.face([(-w / 2, -.13, -h / 2), (w / 2, -.13, -h / 2), (w / 2, -.13, h / 2), (-w / 2, -.13, h / 2)], DARK)
        if not far:
            for i in range(1, 4):
                q.box(-w / 2 + w * i / 4 - .025, -w / 2 + w * i / 4 + .025, -.2, -.14, -h / 2, h / 2, p.IRON)
        out = .28 if ivy else 0  # el recerco asoma por encima de la enredadera
        q.verts = [at(s + x, out - y, z + v) for x, y, v in q.verts]
        m.add(q)
    return m


def drape(m, plan, base, top, share, rng):
    """Manto de enredadera, separado del muro y con borde irregular."""
    step, n, seed = 6 if p.Detail.far else 1.1, len(plan), rng.uniform(0, 9)
    rows = 1 if p.Detail.far else 8
    sides = [tuple((plan[(i + 1) % n][k] - plan[i][k]) / math.dist(plan[i], plan[(i + 1) % n]) for k in (0, 1)) for i in range(n)]
    posts, walk = [], 0
    for i, a in enumerate(plan):
        b, length = plan[(i + 1) % n], math.dist(a, plan[(i + 1) % n])
        cols = max(1, round(length / step))
        for c in range(cols):
            ux, uy = sides[i] if c else tuple(u + v for u, v in zip(sides[i - 1], sides[i]))
            size, s = math.hypot(ux, uy), walk + length * c / cols
            x, y = (a[k] + (b[k] - a[k]) * c / cols for k in (0, 1))
            wave = .5 + .5 * math.sin(s * .21 + seed) * math.cos(s * .083 + 2 * seed)
            z = min(top + .12, base + (top - base) * (share[0] + (share[1] - share[0]) * wave) + .25 * math.sin(s * 1.9) + .18 * math.sin(s * 4.3 + seed))
            posts.append([])
            for f in range(rows + 1):
                puff = .22 + .09 * math.sin(2.1 * x + 1.3 * y + 1.7 * f) + .06 * math.cos(3.7 * y - 1.9 * x + 2.9 * f) if f < rows else .05
                posts[-1].append((x + uy / size * puff, y - ux / size * puff, base + (z - base) * f / rows))
                m.arc[key(posts[-1][-1])] = s
        walk += length
    m.total = walk
    m.grid([[post[f] for post in posts] for f in range(rows + 1)], IVY, True)


def gate():
    """Entrada hacia The Mall: machones de hormigón y puerta de acero (estimada)."""
    m = Mesh()
    for x in (-3.1, 3.1, -1.5, 1.5):
        m.box(x - .35, x + .35, -1.7, .2, 0, 7.2, STONE, "d")
    m.box(-3.7, 3.7, -2.0, .2, 7.2, 8.0, STONE)
    m.box(-1.15, 1.15, -.12, .1, 2.4, 5.6, "puerta")
    m.box(-1.15, 1.15, -.08, .1, 5.6, 7.2, DARK)
    return m


def build(define, put):
    for name in BLOCKS:
        define(name, block(name), shift())
    from mathutils import Matrix
    define("puerta", gate(), shift(GATE[0] - ORIGIN[0], GATE[1] - ORIGIN[1] + .3) @ Matrix.Rotation(math.radians(192), 4, "Z"))
