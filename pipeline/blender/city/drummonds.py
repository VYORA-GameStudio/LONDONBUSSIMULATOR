"""Lado oeste de Whitehall junto a Trafalgar Square: banco Drummonds, su vecino y el Trafalgar Theatre. Marco local y ayudas: los de `whitehall.py`.

Banco (ficha 1225731 de Historic England y foto de Wikipedia): tres plantas y ático en piedra de Portland; siete ventanas a Whitehall con frontón sobre las tres centrales,
esquina curva de cinco vanos con pilastras jónicas, frontones alternos y balaustrada. La curva es la circunferencia que pasa por tres puntos de la planta de Overture.
Teatro (E. A. Stone, 1930): medidas de una foto frontal de Wikipedia, 53 píxeles por metro, y altura del LiDAR. Sin carteles ni logotipos: los soportes van lisos.
Vecino: huecos y mansarda de la misma foto del banco. Alturas del LiDAR: 25,2 m el banco, 20,7 m el teatro y 34,8 m el vecino. Traseras estimadas.
"""
import math
import random

import kit as k
import parts as p
from canada import deck, rail, span
from charing import slope
from houses import text
from mesh import Mesh
from parts import LEAD, STONE, WALL, shift
from whitehall import BROWN, blank, gable, local, plain, windows

START, END = local([(49.9, 1309.7), (42.2, 1332.1)])
BOW = local([(41.2, 1331.8), (37.2, 1339.1), (26.6, 1337.6)])
BAY = 3.384
PIER, WIDE = .55, 3.72  # remates de la esquina y vano de su curva
BAND, SILL, FLOOR, CORN, ATTIC, TOP = 11.3, 12.3, 16.6, 20.0, 21.2, 24.0


def circle(a, b, c):
    """Centro, radio, ángulo inicial y longitud del arco antihorario a-b-c."""
    d = 2 * (a[0] * (b[1] - c[1]) + b[0] * (c[1] - a[1]) + c[0] * (a[1] - b[1]))
    q = [v[0] ** 2 + v[1] ** 2 for v in (a, b, c)]
    x = (q[0] * (b[1] - c[1]) + q[1] * (c[1] - a[1]) + q[2] * (a[1] - b[1])) / d
    y = (q[0] * (c[0] - b[0]) + q[1] * (a[0] - c[0]) + q[2] * (b[0] - a[0])) / d
    r, t = math.dist((x, y), a), math.atan2(a[1] - y, a[0] - x)
    return (x, y), r, t, ((math.atan2(c[1] - y, c[0] - x) - t) % (2 * math.pi)) * r


HUB, RADIUS, TURN, ARC = circle(*BOW)


def bow(s, y=0.0):
    t = TURN + s / RADIUS
    return HUB[0] + (RADIUS - y) * math.cos(t), HUB[1] + (RADIUS - y) * math.sin(t)


def bay(m, x0, w, kind, rng, curved=False):
    """Un vano de las cuatro plantas. `kind`: '' liso, 't' frontón triangular, 'c' curvo."""
    c, x1, cell = x0 + w / 2, x0 + w, .75 if curved else 1.6
    wide = 1.75 if curved else 1.4
    windows(m, x0, x1, 5.2, BAND, [c], 7.4, 10.45, rng, wide, dress=0, course=.47, depth=.34, cols=1, rows=2)
    p.keystone(m, c, 10.45, 10.95, .4, -.14, 0)
    m.box(c - wide / 2 - .1, c + wide / 2 + .1, -.3, 0, 7.4, 7.62, "flor_hoja", "b")  # jardinera
    for i in range(0 if p.Detail.far else 7):
        p.blob(m, (c - wide / 2 + wide * (i + .5) / 7, -.2, 7.68), .12, .8, 5, ("flor_roja", "flor_hoja")[i % 2])
    for i, (z0, z1, lo, hi, tall) in enumerate(((BAND, FLOOR, 12.7, 15.35, wide), (FLOOR, CORN, 17.05, 19.45, wide), (ATTIC, TOP, 21.75, 23.35, wide * .78))):
        holes = [k.Hole(c, tall, lo, hi)]
        k.wall(m, x0, x1, z0, z1, 0, holes, WALL, .38, STONE, cell, .47 if i == 2 else 0)
        k.light(m, holes[0], .28, rng, 1, 2)
        k.architrave(m, holes[0], 0, .19 if i < 2 else .13, .08, .06 if i == 0 else 0)
        if i == 0 and kind:
            p.pediment(m, c, hi + .26, wide + .75, 0, .26, kind == "c")
        elif i == 0:
            k.string(m, [(x0, 0), (x1, 0)], 15.75, .16, .24)


def bank():
    m, rng = Mesh(), random.Random(1879)
    at, length = span(START, END)
    front = Mesh()
    for i in range(7):
        bay(front, BAY * i, BAY, ("", "", "t", "c", "t", "", "")[i], rng)
    for i in (2, 3, 4, 5):  # pilastras gigantes del cuerpo central
        k.shaft(front, BAY * i, 0, SILL, CORN, .72, .2, cap=.62, order="jonico")
    for x in (.35, length - .35):
        k.shaft(front, x, 0, ATTIC, TOP, .7, .1, cap=.25)
    k.string(front, [(0, 0), (BAY * 2 - .4, 0)], FLOOR - .1, .1, .2)
    k.string(front, [(BAY * 5 + .4, 0), (length, 0)], FLOOR - .1, .1, .2)
    gable(front, BAY * 2 - .4, BAY * 5 + .4, ATTIC - .02, 2.1, -.42, 0)
    p.cartouche(front, BAY * 3.5, ATTIC + .95, -.44, 1.1, .95)
    m.add(front, at)
    curve = Mesh()
    wide = (ARC - 2 * PIER) / 5
    for i in range(5):
        bay(curve, PIER + wide * i, wide, "tctct"[i], rng, True)
    for a, b in ((0, PIER), (ARC - PIER, ARC)):
        curve.rustic(a, b, 5.2, BAND, 0, [], WALL, .47)
        curve.wall(a, b, BAND, TOP, 0, [], WALL, 1)
    for i in range(6):
        x = PIER + wide * i
        k.shaft(curve, x, 0, SILL, CORN, .78, .2, cap=.62, order="jonico")
        k.shaft(curve, x, 0, 5.4, 10.9, .9, .12, cap=.3)
        k.shaft(curve, x, 0, ATTIC, TOP, .7, .08, cap=.25)
    curve.verts = [(*bow(x, y), z) for x, y, z in curve.verts]
    m.add(curve)
    dense = [bow(ARC * i / 30) for i in range(31)]
    line = [START, END, *dense]
    m.sweep([(.2, 5), (.2, 6.7), (.08, 6.85), (0, 6.9)], line, STONE, caps=False)
    m.sweep([(0, 11.05), (.12, 11.1), (.12, 11.3), (.04, 11.35), (.04, 11.85), (.3, 12), (.4, 12.1), (.4, 12.28), (.05, 12.36), (.05, 12.62), (0, 12.66)], line, STONE, caps=False)
    m.sweep([(0, FLOOR + .2), (.1, FLOOR + .24), (.1, FLOOR + .42), (0, FLOOR + .45)], line, STONE, caps=False)
    k.cornice(m, line, CORN, ATTIC, .62, STONE, .5, True, .46)
    k.cornice(m, line, TOP - .1, 24.45, .4, STONE, 0, False, .3)
    rail(m, [START, END], 24.45, 25.4, every=BAY, pitch=.4)
    rail(m, dense[::3], 24.45, 25.4, every=2.2, pitch=.36, pier=.4)
    return m, line


def bank_rest(line):
    """Cubierta, patio y alas traseras hacia Spring Gardens, con las alturas del LiDAR."""
    m, rng = Mesh(), random.Random(1881)
    turn, wing, corner, a, b, back = local([(27.6, 1335.0), (18.9, 1332.3), (23.3, 1318.9), (17.8, 1317.0), (18.2, 1315.8), (23.0, 1300.6)])
    floors = ((5.2, 11.3, 7.4, 10.4), (11.3, 16.6, 12.7, 15.35), (16.6, 20.8, 17.2, 19.4), (20.8, 23.6, 21.5, 23))
    blank(m, [line[1], line[2]], 5, 24.4, WALL)
    plain(m, turn, wing, floors, 3, rng, w=1.3, rows=2)
    plain(m, wing, corner, floors, 4, rng, w=1.3, rows=2)
    plain(m, corner, a, floors, 1, rng, w=1.3, rows=2)
    plain(m, b, back, floors, 4, rng, w=1.3, rows=2)
    blank(m, [a, b], 3.5, 23.6, WALL)
    blank(m, [line[-1], turn], 5, 24.2, WALL)
    low = [line[-1], turn, wing, corner, a, b, back]
    k.string(m, low[1:], 20.7, .16, .3)
    k.cornice(m, low[1:], 23.5, 24.4, .45, STONE, .55, False, .42)
    rail(m, low[1:], 24.4, 25.3, every=3.4, pitch=.45)
    u, v = (line[1][0] - line[0][0]) / 23.69, (line[1][1] - line[0][1]) / 23.69
    q = lambda s, d: (line[0][0] + u * s - v * d, line[0][1] + v * s + u * d)  # noqa: E731
    well = [q(4.5, 11), q(13, 11), q(13, 23), q(4.5, 23)]
    deck(m, [*line, *low[1:]], 24.3, [well])
    blank(m, [*well[::-1], well[-1]], 13.3, 24.3, WALL)
    deck(m, well, 13.4)
    slope(m, line, [(-.5, 24.4), (1.4, 26.4), (3.2, 27.3), (6.5, 27.4), (8.8, 24.4)])
    for s, d in ((1.2, 5), (15.2, 6), (15.4, 15)):  # chimeneas
        part = Mesh()
        k.chimney(part, 0, 0, 24, 28.6, 2.2, .8, STONE, 6, True)
        m.add(part, shift(*q(s, d)) @ span(line[0], line[1])[0].to_3x3().to_4x4())
    return m


def neighbour():
    """Casa de piedra de siete plantas entre el teatro y el banco: dos huecos, cornisa muy volada y mansarda con dos filas de buhardillas."""
    m, rng = Mesh(), random.Random(12)
    a, b, c, d = local([(52.3, 1302.1), (49.9, 1309.7), (23.0, 1300.6), (26.2, 1289.8)])
    at, w = span(a, b)
    part, xs = Mesh(), (w * .3, w * .7)
    gate = k.Hole(w / 2, w - 1.5, 5.3, 8.3)
    k.wall(part, 0, w, 4.8, 11.2, 0, [gate], WALL, 1.6, STONE, 1.6)
    part.box(gate.box[0], gate.box[1], 1.5, 1.7, 5.2, 8.4, "interior", "b")
    part.box(.9, w - .9, -.06, .1, 9.3, 10.6, "escaparate", "b")
    for i in range(6):
        part.box(1 + (w - 2.3) * i / 6, 1 + (w - 2.3) * (i + .82) / 6, -.09, -.05, 9.42, 10.5, "vidrio_claro", "b")
    part.sweep([(0, 10.9), (.45, 11), (.45, 11.2), (0, 11.3)], [(0, 0), (w, 0)], STONE, caps=False)
    for i, (z0, z1, lo, hi) in enumerate(((11.2, 15.3, 12.1, 14.7), (15.3, 19.4, 16.4, 18.8), (19.4, 22.7, 20, 22.1), (22.7, 26.1, 23.3, 25.4))):
        windows(part, 0, w, z0, z1, [x + s * .62 for x in xs for s in (-1, 1)] if i == 0 else xs, lo, hi, rng, .95 if i == 0 else 1.2, dress=.13, rows=2)
        if i in (0, 2):
            k.string(part, [(0, 0), (w, 0)], z1 - .12, .12, .22)
    k.cornice(part, [(0, 8), (0, 0), (w, 0), (w, 8)], 26, 27.2, 1.05, STONE, .7, True, .35)
    slope(part, [(0, 0), (w, 0)], [(-.8, 27.2), (.4, 27.3), (3.4, 34), (5, 34.8)])
    for x in xs:
        k.dormer(part, x, .75, 27.7, 1.7, 2.2, rng, 1.6, "plano", cols=3)
        k.dormer(part, x, 2.1, 30.9, 1.7, 2.0, rng, 1.6, "plano", cols=3)
    m.add(part, at)
    for (q0, q1), brick in (((b, c), "estuco"), ((c, d), BROWN), ((d, a), "estuco")):
        at, length = span(q0, q1)
        side = Mesh()
        z = 27.2
        side.wall(0, length, 4.5, z, 0, [], brick, 3)
        if brick == "estuco":  # testeros encalados, con el perfil de la mansarda
            far = lambda x: x if q0 is b else length - x  # noqa: E731
            top = [(far(0), z), (far(3.4), 34), (far(5), 34.8), (far(length), 34.8), (far(length), z)]
            side.face([(x, 0, t) for x, t in (top[::-1] if q0 is b else top)], brick)
            for x in (6.5, 11):
                side.box(far(x) - 1.2, far(x) + 1.2, -.05, .9, 33, 36.4, "estuco", "d")
                side.box(far(x) - 1.3, far(x) + 1.3, -.12, 1, 36.2, 36.6, "granito", "d")
        else:
            side.wall(0, length, z, 34.8, 0, [], brick, 3)
        m.add(side, at)
    u = [(b[i] - a[i]) / w for i in (0, 1)]
    deck(m, [(a[0] - u[1] * 5, a[1] + u[0] * 5), (b[0] - u[1] * 5, b[1] + u[0] * 5), c, d], 34.78)
    return m


def theatre():
    """Fachada lisa escalonada, tres nichos en arco, ojos de buey y marquesina."""
    m, rng = Mesh(), random.Random(1930)
    a, b = local([(57.6, 1287.5), (52.3, 1302.1)])
    w = math.dist(a, b)
    c, l, r = w / 2, 3.2, w - 3.2
    top = 19.6
    for x0, x1 in ((0, l), (r, w)):  # cuerpos laterales: rendija vertical y ojo de buey
        x = (x0 + x1) / 2
        slit = k.Hole(x, .62, 8.4, 14.0)
        k.wall(m, x0, x1, 5, 18.6, 0, [slit], WALL, .5, STONE, 1.3)
        for z0, z1, mat in ((12.8, 14, "vidrio_claro"), (11.5, 12.8, "plomo_claro"), (9.9, 11.5, "vidrio_claro"), (8.4, 9.9, "plomo_claro")):
            m.box(slit.box[0], slit.box[1], .34 if mat[0] == "v" else .26, .5, z0, z1, mat, "b")
        n = 10 if p.Detail.far else 20
        disc = lambda q, y: [(x + q * math.cos(2 * math.pi * i / n), y, 16.55 + q * math.sin(2 * math.pi * i / n)) for i in range(n)]  # noqa: E731
        m.face(disc(.31, -.01), "vidrio_claro")
        ring = [disc(.31, -.012), disc(.31, -.05), disc(.4, -.05), disc(.4, 0)]
        m.grid(ring[::-1], STONE, close=True, smooth=False)
        for s in (-.1, .1):
            m.box(x + s - .015, x + s + .015, -.03, 0, 16.27, 16.83, "blanco", "b")
        m.sweep([(0, 18.5), (.1, 18.55), (.1, 18.95), (-.1, 19), (-.1, 19.3), (-.5, 19.35)], [(x0, 0), (x1, 0)], STONE, caps=False)
    niches = [k.Hole(c + d, 1.4, 9.5, 14.1, .7) for d in (-1.95, 0, 1.95)]
    slots = [k.Hole(c + d, 1.42, 16.45, 17.0) for d in (-1.95, 0, 1.95)]
    door = k.Hole(c, 6.7, 5.4, 8.3)
    k.wall(m, l, r, 5, top, -.35, [*niches, *slots, door], WALL, .3, STONE, 1.2)
    for s, x in ((1, l), (-1, r)):
        side = [(x, -.35, 5), (x, 0, 5), (x, 0, top), (x, -.35, top)]
        m.face(side[::-1] if s > 0 else side, WALL)
    for h in niches:  # derrame en abanico hasta la vidriera
        inner = k.Hole(h.x, .82, 9.5, 14.1, .41)
        rows = [[(h.box[0], -.05, 9.5), *((u, -.05, v) for u, v in h.curve), (h.box[1], -.05, 9.5)], [(inner.box[0], .4, 9.5), *((u, .4, v) for u, v in inner.curve), (inner.box[1], .4, 9.5)]]
        m.grid(rows, STONE)
        m.face([(h.box[0], -.05, 9.5), (h.box[1], -.05, 9.5), (inner.box[1], .4, 9.5), (inner.box[0], .4, 9.5)], STONE)
        m.face([(inner.box[0], .4, 9.5), (inner.box[1], .4, 9.5), *((u, .4, v) for u, v in inner.curve[::-1])], "vidrio_claro")
        m.box(inner.box[0], inner.box[1], .33, .42, 11.1, 12.6, "plomo_claro", "b")
        for i in range(1, 3):
            m.box(inner.box[0] + .82 * i / 3 - .012, inner.box[0] + .82 * i / 3 + .012, .37, .4, 9.5, 14.1, "marco", "btd")
    for h in slots:
        k.light(m, h, -.15, rng, 4, 2, "marco")
        m.box(h.box[0] - .1, h.box[1] + .1, -.42, -.35, 16.33, 16.45, STONE, "b")
    line = [(l, 0), (l, -.35), (r, -.35), (r, 0)]
    m.sweep([(0, top - .1), (.06, top - .06), (.06, top), (-.12, top + .02), (-.12, 20.15), (-.24, 20.18), (-.24, 20.7), (-.7, 20.75)], line, STONE, caps=False)
    m.box(l + .3, r - .3, .2, 1, 19, 20.7, WALL, "d")
    # vestíbulo acristalado y vitrinas sin cartel
    m.face([(door.box[0], .5, 5.4), (door.box[1], .5, 5.4), (door.box[1], .5, 8.3), (door.box[0], .5, 8.3)], p.GLASS)
    m.face([(door.box[0], 2.4, 5.4), (door.box[1], 2.4, 5.4), (door.box[1], 2.4, 8.3), (door.box[0], 2.4, 8.3)], p.DARK)
    for i in range(7):
        x = door.box[0] + 6.7 * i / 6
        m.box(x - .05, x + .05, .4, .52, 5.4, 8.3, "bronce", "btd")
    m.box(door.box[0], door.box[1], -.4, .5, 7.85, 8.3, "dorado", "b")
    for x0, x1, y in ((.2, 2.9, 0), (l + .06, l + 1.08, -.35), (r - 1.08, r - .06, -.35), (w - 2.9, w - .2, 0)):
        m.box(x0, x1, y - .1, y, 6.35, 7.95, "negro", "b")
        m.box(x0 + .08, x1 - .08, y - .12, y - .1, 6.43, 7.87, "panel_rojo" if x1 - x0 > 2 else "panel_amarillo", "b")
    # marquesina con bombillas
    m.box(c - 4.7, c + 4.7, -3.3, -.3, 8.55, 9.25, "negro")
    m.box(c - 4.72, c + 4.72, -3.34, -.3, 9.15, 9.27, "aluminio", "b")
    text(m, "THEATRE", c, -3.32, 8.7, .52, "blanco")
    for i in range(0 if p.Detail.far else 12):
        for y in (-2.9, -2.2, -1.5):
            p.blob(m, (c - 4.3 + 8.6 * i / 11, y, 8.52), .075, .8, 6, "cristal_farola")
    for s in (-1, 1):  # banderolas verticales, lisas
        q = [(c + s * 4.45, -.35), (c + s * 3.5, -1.0), (c + s * 3.35, -.35)]
        q = q if s < 0 else q[::-1]
        for (ax, ay), (bx, by) in zip(q, q[1:]):
            m.face([(ax, ay, 9.4), (bx, by, 9.4), (bx, by, 14), (ax, ay, 14)], "panel_rojo")
        m.face([(x, y, 14) for x, y in q], "negro")
        m.face([(x, y, 9.4) for x, y in q[::-1]], "negro")
    return m, span(a, b)[0], w


def theatre_rest(at, w):
    """Sala: volumen de ladrillo con el patio y las azoteas del LiDAR."""
    m = Mesh()
    ring = local([(52.3, 1302.1), (42.6, 1299.3), (26.2, 1289.8), (30.5, 1276.1), (47.5, 1281.8), (46.8, 1283.9), (57.6, 1287.5)])
    blank(m, ring, 4.5, 18.6, BROWN)
    deck(m, ring, 18.5)
    part = Mesh()
    part.box(1.5, w - 2, 11, 20, 18.4, 21.4, BROWN, "d")
    part.box(.8, w - 1.4, 10.4, 20.6, 21.4, 21.7, LEAD)
    part.box(8.5, 12.5, 3.6, 6.6, 18.4, 20.4, "aluminio", "d")
    m.add(part, at)
    return m


def build(define, put):
    front, line = bank()
    define("drummonds", front, shift())
    define("drummonds_trasera", bank_rest(line), shift())
    define("drummonds_vecino", neighbour(), shift())
    m, at, w = theatre()
    define("teatro", m, at)
    define("teatro_sala", theatre_rest(at, w), shift())
