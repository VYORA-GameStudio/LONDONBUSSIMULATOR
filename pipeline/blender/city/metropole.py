"""Corinthia London, antiguo Hotel Metropole (F. y H. Francis con J. E. Saunders, 1883-85).
Local: x = este − 530260, y = norte − 181290 (EPSG:27700), con Z sobre el nivel del mar.

De Overture: planta y patios. Del LiDAR de 1 m: sitio y altura de los pabellones (47,8), faldones (41,5), azoteas y ático moderno (44,6).
De una fotografía de época de Wikimedia Commons, solo como referencia: basamento almohadillado en arco, dos órdenes de plantas entre fajas, cornisa de ménsulas,
ático, esquina redonda con cúpula de escamas, pabellones con tejado alto y chimeneas de piedra, y grupos de 2, 6, 8 y 6 ventanas en la avenida.
Estimado: cotas de planta (de la foto, con ±0,5 m), portadas, frente oeste, patios y todo lo que añadió la reforma de 2008-11.
"""
import math
import random

import kit as k
import parts as p
from canada import deck, offset, rail, span
from charing import Front, around, cut, louvre, slope
from mesh import Mesh
from parts import DARK, LEAD, STONE, WALL, shift

SLATE = "pizarra"
BASE, G, S1, BAND, S3, TOP, S5, EAVES = 4.0, 14.4, 19.0, 23.3, 27.7, 31.2, 32.3, 35.7
HIGH, RIDGE, PEAK = 39.6, 41.4, 47.6  # cornisa de los pabellones, faldón corriente y pabellones
R, HUB = 5.78, (54.2, 6.5)
L = lambda e, n: (e - 260, n - 1290)  # noqa: E731


def prism(m, pts, z0, z1, wall=WALL, top=LEAD, skip=()):
    """Bloque de planta cualquiera; `skip` omite muros que no se ven."""
    if sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(pts, [*pts[1:], pts[0]])) < 0:
        pts = pts[::-1]
    for i, (a, b) in enumerate(zip(pts, [*pts[1:], pts[0]])):
        if i not in skip:
            m.face([(*a, z0), (*b, z0), (*b, z1), (*a, z1)], wall)
    if top:
        deck(m, pts, z1)


def well(m, pts, z0, z1):
    """Patio: muros hacia dentro y suelo."""
    if sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(pts, [*pts[1:], pts[0]])) < 0:
        pts = pts[::-1]
    for a, b in zip(pts, [*pts[1:], pts[0]]):
        m.face([(*b, z0), (*a, z0), (*a, z1), (*b, z1)], "ladrillo_gris")
        at, length = span(b, a)
        n, part = max(1, round(length / 3.2)), Mesh()
        if not p.Detail.far:
            for i in range(n):
                for j in range(6):
                    x, z = length * (i + .5) / n, z0 + 2 + j * 4
                    if z + 2 < z1:
                        part.box(x - .55, x + .55, -.03, 0, z, z + 1.9, "vidrio_claro", "b")
                        part.box(x - .65, x + .65, -.06, 0, z - .14, z, STONE, "b")
        m.add(part, at)
    deck(m, pts, z0)


def bay(w, kind, width=1.25):
    """Vano completo, de la acera a la cornisa. `P`: pabellón, con una planta más; `D`: portada; `w`: frente oeste, sin adornos."""
    m, rng = Mesh(), random.Random(1883 + ord(kind[0]))
    c, rich = w / 2, kind != "w"
    if kind == "D":
        h = k.Hole(c, 2.3, 5.75, 11.2, 1.15)
        k.wall(m, 0, w, BASE, G, 0, [h], WALL, .9, STONE, 1.5, .5)
        k.door(m, h, .7, rng, "roble", (2, 4))
        k.archivolt(m, h, 0, .3, .14)
        for s in (-1, 1):  # pórtico de dos columnas
            p.column(m, c + s * 1.32, -1.7, 5.6, 11.6, .24, 14)
        m.box(c - 1.6, c + 1.6, -2.05, 0, 11.6, 12.25, STONE, "b")
        m.sweep([(0, 12.2), (.22, 12.35), (.26, 12.5), (0, 12.55)], [(c - 1.6, 0), (c - 1.6, -2.05), (c + 1.6, -2.05), (c + 1.6, 0)], STONE, caps=False)
        m.face([(c - 1.6, -2.05, 12.54), (c + 1.6, -2.05, 12.54), (c + 1.6, 0, 12.54), (c - 1.6, 0, 12.54)], LEAD)
        m.box(c - 1.75, c + 1.75, -2.3, .1, BASE, 5.75, "granito", "bd")
    else:
        h = k.Hole(c, width + .12, 7.35, 11.5, (width + .12) / 2)
        low = k.Hole(c, width - .1, 5.95, 6.6)
        k.wall(m, 0, w, BASE, 6.85, 0, [low], WALL, .3, STONE, 1.6)
        k.wall(m, 0, w, 6.85, G, 0, [h], WALL, .45, STONE, 1.5, .55)
        m.face([(low.box[0], .28, 5.95), (low.box[1], .28, 5.95), (low.box[1], .28, 6.6), (low.box[0], .28, 6.6)], DARK)
        k.light(m, h, .3, rng, 2, 3)
        m.box(0, w, -.12, 0, 6.85, 7.05, STONE, "b")
        if rich:
            k.archivolt(m, h, 0, .22, .1)
    rows = [(G, S1, 15.35, 18.0), (S1, BAND, 19.75, 22.3), (BAND, S3, 24.6, 26.9), (S3, TOP, 28.35, 30.6), (TOP, EAVES, 32.9, 34.9)]
    if kind == "P":
        rows.append((EAVES, HIGH - .7, 36.3, 38.2))
    for i, (z0, z1, lo, hi) in enumerate(rows):
        h = k.Hole(c, width, lo, hi)
        k.wall(m, 0, w, z0, z1, 0, [h], WALL, .36, STONE, 1.6)
        k.light(m, h, .26, rng, 2, 2)
        if not rich:
            m.box(c - width / 2 - .15, c + width / 2 + .15, -.1, 0, lo - .16, lo, STONE, "b")
            continue
        k.architrave(m, h, 0, .16, .07)
        if i == 0:
            p.pediment(m, c, hi + .26, width + .75, 0, .26, kind == "b")
        elif i == 2:
            k.hood(m, c, width + .6, hi + .2, 0, .2, False)
    if kind in "Pq":  # pilastras de dos plantas entre fajas, a medias con el vano vecino
        for x0, x1 in ((0, .36), (w - .36, w)):
            for z0, z1 in ((G + .1, BAND - .05), (BAND + .6, TOP - .1)):
                m.box(x0, x1, -.17, 0, z0, z0 + .7, STONE, "bd")
                m.box(x0, x1, -.11, 0, z0 + .7, z1 - .6, STONE, "btd")
                m.box(x0, x1, -.2, 0, z1 - .6, z1, STONE, "b")
    return m


def strings(m, line):
    """Fajas y cornisa principal, corridas por toda la fachada."""
    m.sweep([(0, G - .5), (.12, G - .45), (.16, G - .2), (.3, G - .1), (.3, G + .02), (0, G + .1)], line, STONE, caps=False)
    k.cornice(m, line, BAND - .35, BAND + .55, .42, STONE, 0, True, .3)
    k.cornice(m, line, TOP - .15, S5, .8, STONE, .72, False, .4)


def groups(front):
    """Tramos seguidos de vanos de la misma altura: (es pabellón, primer vano, último vano)."""
    out = []
    for i, kind in enumerate(front.kinds):
        tall = kind.startswith("P")
        if out and out[-1][0] == tall:
            out[-1][2] = i
        else:
            out.append([tall, i, i])
    return out


def stack(m, at, x, y, z0, z1, w=2.3, d=1.0):
    """Chimenea de piedra con fajas, a lo ancho del faldón."""
    part = Mesh()
    part.box(x - d / 2, x + d / 2, y - w / 2, y + w / 2, z0, z1 - .5, STONE, "td")
    ring = [(x - d / 2, y - w / 2), (x + d / 2, y - w / 2), (x + d / 2, y + w / 2), (x - d / 2, y + w / 2)]
    for z, o in ((z0 + (z1 - z0) * .45, .08), (z0 + (z1 - z0) * .72, .08), (z1 - .6, .2)):
        part.sweep([(0, z), (o, z + .1), (o, z + .28), (0, z + .36)], ring, STONE, closed=True, caps=False)
    part.box(x - d / 2 - .1, x + d / 2 + .1, y - w / 2 - .1, y + w / 2 + .1, z1 - .3, z1, STONE, "d")
    for i in range(0 if p.Detail.far else 4):
        part.lathe([(.14, z1), (.16, z1 + .5), (.11, z1 + .55)], (x, y - w / 2 + w * (i + .5) / 4), "barro", 8)
    m.add(part, at)


def pavilion(m, front, i, j, peak=PEAK, depth=9.4, ends=True):
    """Tejado alto de un pabellón que ocupa los vanos i..j: cuerpo, cúpula cuadrada con crestería, buhardillas y chimeneas."""
    at, width = span(front.points[i], front.points[j + 1])
    at, rng = at @ shift(0, -.35), random.Random(i)
    part = Mesh()
    q = [(0, 0), (width, 0), (width, depth), (0, depth)]
    for a, b in ((1, 2), (2, 3), (3, 0)):
        part.face([(*q[a], EAVES - .2), (*q[b], EAVES - .2), (*q[b], HIGH), (*q[a], HIGH)], WALL)
    k.cornice(part, [(0, depth), (0, 0), (width, 0), (width, depth)], HIGH - .8, HIGH, .5, STONE, .6, False, .4)
    tops = [(0, width)] if width < 14 else [(0, 7.0), (width - 7.0, width)]
    for a, b in tops:
        louvre(part, [(a, 0), (b, 0), (b, depth), (a, depth)], HIGH + .02, peak, 1.6, ())
        for s in ((a + b) / 2,):
            k.dormer(part, s, -.12, HIGH + .1, 2.3, 2.7, rng, 1.8, "frontón", cols=2)
            k.dormer(part, s, .05, HIGH + 3.6, 1.1, 1.5, rng, 1.6, "curvo", face=LEAD)
        for x, y in ((a + .5, .5), (b - .5, .5)):  # remates de hierro
            part.lathe([(.16, HIGH), (.16, HIGH + .5), (.28, HIGH + .7), (.1, HIGH + 1.1), (.01, HIGH + 2)], (x, y), STONE, 8)
    if len(tops) > 1:  # cuerpo central, entre las dos cúpulas
        a, b = 7.0, width - 7.0
        part.face([(a - 1, .3, HIGH), (b + 1, .3, HIGH), (b + 1, 1.7, 44.5), (a - 1, 1.7, 44.5)], SLATE)
        part.face([(a - 1, 1.7, 44.5), (b + 1, 1.7, 44.5), (b + 1, 4.5, 46.1), (a - 1, 4.5, 46.1)], SLATE)
        part.face([(a - 1, 4.5, 46.1), (b + 1, 4.5, 46.1), (b + 1, depth, 46.1), (a - 1, depth, 46.1)], LEAD)
        part.face([(b + 1, depth, HIGH), (a - 1, depth, HIGH), (a - 1, depth, 46.1), (b + 1, depth, 46.1)], LEAD)
        n = 4
        for t in range(n):
            x = a + (b - a) * (t + .5) / n
            k.dormer(part, x, .4, HIGH + .1, 1.7, 2.6, rng, 1.8, "frontón")
            k.dormer(part, x, 1.3, HIGH + 3.3, 1.0, 1.4, rng, 1.6, "curvo", face=LEAD)
    m.add(part, at)
    for x in (-.65, width + .65) if ends else ():
        stack(m, at, x, 4.4, EAVES, 48.6 if peak > 47 else 47)


def roof(front, line):
    m, rng = Mesh(), random.Random(8)
    for tall, i, j in groups(front):
        if tall:
            pavilion(m, front, i, j)
            continue
        path = front.points[i:j + 2]
        k.cornice(m, path, EAVES - .5, EAVES + .1, .36, STONE, 0, True, .3)
        if front.kinds[i] != "w":
            rail(m, path, EAVES + .1, EAVES + .85, every=2.9, pitch=.5)
    ring = front.points[:-1]
    slope(m, ring, [(-.15, EAVES + .08), (.75, EAVES + .1), (1.15, 38.6), (2.1, RIDGE), (3.2, RIDGE + .35)], True)
    wells = [[L(*q) for q in pts] for pts in (
        [(233.7, 1272.2), (230.7, 1276.1), (239.6, 1291.1), (242.5, 1290.4), (250.7, 1273.2), (236.0, 1266.5)],
        [(253.2, 1290.5), (252.7, 1295.8), (253.7, 1301.6), (288.8, 1294.4), (288.5, 1289.9), (259.6, 1277.2), (255.9, 1283.2)])]
    deck(m, offset(ring, -3.2, True), RIDGE + .35, wells)
    for pts in wells:
        well(m, pts, 15.0, RIDGE + .35)
    # esquina: faldón de escamas ya resuelto arriba; casquete de plomo con linterna baja y ático moderno detrás
    m.lathe([(3.7, RIDGE - .1), (3.75, RIDGE + .1), (2.6, RIDGE + 1.0), (1.5, RIDGE + 1.5), (1.45, RIDGE + 1.9), (1.7, RIDGE + 2.0), (.9, RIDGE + 2.5), (.01, RIDGE + 2.8)], HUB, LEAD, 14 if p.Detail.far else 32)
    u, v, o = (.9669, -.255), (-.255, -.9669), L(235.7, 1323.3)
    q = lambda a, b: (o[0] + u[0] * a + v[0] * b, o[1] + u[1] * a + v[1] * b)  # noqa: E731
    pent = [q(58, 9.4), q(71, 9.4), q(71, 15.2), q(65, 19), q(58.5, 21)]
    prism(m, pent, RIDGE, 44.6, "vidrio_claro")
    m.sweep([(0, 44.1), (.4, 44.2), (.4, 44.6), (0, 44.65)], pent[::-1] if sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(pent, [*pent[1:], pent[0]])) < 0 else pent, LEAD, closed=True, caps=False)
    for i, kind in enumerate(front.kinds):  # buhardillas de los tramos corrientes
        if kind.startswith("P"):
            continue
        at, length = span(front.points[i], front.points[i + 1])
        part = Mesh()
        if kind != "w" or i % 2:
            k.dormer(part, length / 2, .8, EAVES + .15, 1.55, 2.2, rng, 1.3, "curvo" if kind in "qw" else "frontón")
        if kind != "w" and (kind == "q" or i % 2):
            k.dormer(part, length / 2, 1.2, 38.9, 1.15, 1.5, rng, 1.4, "plano", face=LEAD)
        m.add(part, at)
    return m


def fronts():
    lo, hi = around(HUB, R, -65.8, 75.2, 5), None
    west_end, start = L(235.7, 1323.3), L(241.1, 1257.6)
    place = cut(start, lo[0], [2.7] * 4 + [3.0] * 3 + [2.93] * 14 + [3.4] * 3 + [3.1] * 3)
    avenue = cut(lo[-1], west_end, [2.4] + [3.65] * 2 + [2.88] * 6 + [3.1] * 8 + [2.85] * 6 + [3.0] * 4)
    side = cut(L(230.9, 1321.1), L(216.3, 1284.2), [1] * 12)
    points = place + lo[1:] + avenue[1:] + side + [L(227.5, 1272.4), *cut(L(235.0, 1254.7), start, [1, 1])]
    kinds = ["b"] * 4 + ["P"] * 3 + ["b"] * 7 + ["D"] + ["b"] * 6 + ["P"] * 3 + ["b"] * 3 + ["q"] * 5 + ["b"] + ["P"] * 2 + ["b"] * 6 + ["P"] * 8 + ["b"] * 6 + ["P"] * 4 + ["w"] * 13 + ["x"] * 2 + ["b"] * 2
    return Front(points, kinds, [(points[0], 5.0)])


def build(define, put):
    front, made = fronts(), set()
    nominal = {"b": 2.9, "P": 3.1, "q": 2.85, "w": 3.3, "D": 2.93}
    body = Mesh()
    door = [i for i, kind in enumerate(front.kinds) if kind == "P"][6 + 2 + 3]  # portada de la avenida, en el cuerpo central
    for i, (at, length, kind, *_) in enumerate(front.bays()):
        if kind == "x":  # medianera con 10 Whitehall Place
            body.add(_party(length), at)
            continue
        q = at @ _wide(length / nominal[kind])
        name = f"metropole_{kind}"
        if name in made:
            put(name, q)
        else:
            made.add(name)
            define(name, bay(nominal[kind], kind), q)
        if i == door:
            porch = Mesh()
            for s in (-1, 1):
                p.column(porch, length / 2 + s * 1.15, -1.5, 5.7, 11.7, .24, 14)
            porch.box(-.05, length + .05, -1.85, 0, 11.7, 12.3, STONE, "b")
            porch.box(-.15, length + .15, -2.1, .1, BASE, 5.85, "granito", "bd")
            porch.box(length / 2 - .8, length / 2 + .8, -.04, .05, 5.85, 10.9, "roble", "b")
            body.add(porch, at)
    line = [q for q in front.line()]
    strings(body, line)
    front.returns(body, HIGH - .3)
    define("metropole_fajas", body, shift())
    define("metropole_cubierta", roof(front, line), shift())


def _party(length):
    m = Mesh()
    m.face([(0, 0, BASE), (length, 0, BASE), (length, 0, EAVES + .2), (0, 0, EAVES + .2)], WALL)
    return m


def _wide(s):
    from mathutils import Matrix
    return Matrix.Diagonal((s, 1, 1, 1))
