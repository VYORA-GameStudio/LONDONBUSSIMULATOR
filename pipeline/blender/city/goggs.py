"""Resto de las Government Offices Great George Street: frentes sur, oeste y norte, torres, patios y cubiertas.

Planta de Overture y alturas de LiDAR. Los frentes reutilizan los módulos de Parliament Street (el edificio es de un solo
diseño); el reparto exacto de vanos y el centro del frente oeste son estimados. Las dos cúpulas de tres cuerpos del frente
sur llegan a 51 m ODN según LiDAR; su dibujo es una interpretación.
Marco local: el mismo de `treasury` (X de sur a norte, exterior de Parliament Street hacia -Y).
"""
import math
import random

from mathutils import Matrix, Vector
from mathutils.geometry import delaunay_2d_cdt

import kit as k
import parts as p
import treasury as t
import treasury_center as tc
from mesh import Mesh
from parts import LEAD, RUSTIC, STONE, WALL, shift

O, T = (132, 309.5), (138.5, 212.9)  # esquinas del frente a Parliament Street, en escena
# tramos (de, a), recorridos con el exterior a la derecha del avance visto desde arriba
SOUTH = [((-67.6, 293.6), (-50.6, 295.2)), ((-41.9, 295.8), (8.1, 299.1)), ((73.4, 303.6), (123.4, 307))]
RECESS_S = [((16.6, 297.7), (31.9, 298.7)), ((50, 299.9), (65, 300.9))]
PORTICO_S = ((31.9, 297.6), (50, 298.8))
NORTH = [((129.9, 214.4), (79.8, 211)), ((14.4, 206.6), (-35.6, 203.3)), ((-44.3, 202.6), (-61.2, 201.5))]
RECESS_N = [((71, 214.4), (22.9, 211.2))]
WEST = [((-72.2, 211), (-73.8, 234.3)), ((-77.4, 259.7), (-77.1, 283.2))]
PORTICO_W = ((-77.8, 238), (-79, 255.6))
CORNERS = [((-61.2, 201.5), (-72.2, 211)), ((-77.1, 283.2), (-67.6, 293.6))]
HIGH = [((-35.5, 201.2), (-44.1, 200.6)), ((-50.7, 297.2), (-42.1, 297.8))]
DOMED = [((8, 301.1), (16.6, 301.7)), ((64.6, 304.9), (73.3, 305.5))]
LOW = [((79.8, 209), (71.2, 208.4)), ((23.2, 205.2), (14.5, 204.6))]
OUTER = [(129.9, 214.4), (79.8, 211), (79.8, 214), (71, 214.4), (22.9, 211.2), (14.4, 206.6), (-61.2, 201.5), (-68, 204.5), (-72.2, 211), (-73.8, 234.3), (-77.5, 238), (-78.5, 255.6), (-76.5, 259.7),
         (-77.1, 283.2), (-74, 290), (-67.6, 293.6), (8.1, 299.1), (17, 297.7), (65, 300.9), (73.4, 303.6), (123.4, 307)]
CIRCLE = ((43.5, 253), 23.2)
YARDS = [[(-37.5, 232), (-10.5, 234), (-12.6, 266.5), (-39, 265)], [(88, 240), (117, 242), (113.8, 276), (85, 274)]]
ROOFS = [(-59, 233, -48, 261), (-20, 214, 7, 225), (82, 221, 100, 231), (107, 222, 119, 233), (-1, 233, 8, 272), (-61, 270, -48, 285), (-45, 275, -31, 286), (-23, 277, 4, 288), (80, 283, 98, 295), (103, 285, 118, 297), (-61, 210, -47, 224)]


class Plan:
    """Marco local de una fachada cuyos extremos se conocen en escena."""
    def __init__(self, o, t_, length):
        self.o, self.u = o, ((t_[0] - o[0]) / length, (t_[1] - o[1]) / length)

    def local(self, q):
        (ux, uz), dx, dz = self.u, q[0] - self.o[0], q[1] - self.o[1]
        return Vector((dx * ux + dz * uz, dx * uz - dz * ux))

    def frame(self, a, b, back=0.0):
        """Marco de un tramo y su longitud; `back` retira el módulo para que su paramento caiga en la planta."""
        a, b = self.local(a), self.local(b)
        d = b - a
        return Matrix.Translation((a.x, a.y, 0)) @ Matrix.Rotation(math.atan2(d.y, d.x), 4, "Z") @ shift(0, -back), d.length


HERE = Plan(O, T, t.LENGTH)
frame = HERE.frame


class Kit:
    """Define cada módulo la primera vez que se usa y después lo repite."""
    def __init__(self, define, put):
        self.define, self.put, self.seen = define, put, set()

    def __call__(self, name, make, matrix):
        if name in self.seen:
            self.put(name, matrix)
        else:
            self.define(name, make(), matrix)
            self.seen.add(name)


def run(add, a, b, order=True):
    """Tramo de ala: vanos alternos con frontón curvo y recto, y pilastras cada dos."""
    at, length = frame(a, b, 2)
    n = max(1, round(length / t.BAY))
    w = length / n
    for i in range(n):
        m = at @ shift(w * i) @ Matrix.Diagonal((w / t.BAY, 1, 1, 1))
        add(*(("vano_curvo", lambda: t.bay(True, 11)) if i % 2 == 0 else ("vano_recto", lambda: t.bay(False, 29))), m)
        if order and i and i % 2 == 0:
            add("pilastra", lambda: t.support("pilastra"), at @ shift(w * i))


def bent(length, radius):
    """Tres vanos doblados sobre un cuarto de círculo: las esquinas redondeadas del oeste."""
    m, w = Mesh(), length / 3
    for i in range(3):
        m.add(t.bay(i % 2 == 0, 41 + i), shift(w * i) @ Matrix.Diagonal((w / t.BAY, 1, 1, 1)))
    out = []
    for x, y, z in m.verts:
        a, r = x / radius, radius + 2 - y
        out.append((r * math.sin(a), radius - r * math.cos(a), z))
    m.verts = out
    return m


def plain_bay(seed):
    """Vano sencillo de patio: cinco plantas de ventanas, imposta y cornisa."""
    m, rng, w = Mesh(), random.Random(seed), t.BAY
    x = w / 2
    holes = [(x - .6, x + .6, z0, z1) for z0, z1 in ((1.2, 3.9), (5.7, 7.9), (10.2, 13), (14.7, 17), (18.6, 20.4))]
    m.wall(0, w, 0, 9.3, 0, holes[:2], RUSTIC, 3)
    m.wall(0, w, 9.3, t.CORNICE, 0, holes[2:], WALL, 3)
    for h in holes:
        m.reveal(h, 0, .3, STONE)
        p.window(m, x, h[2], h[3], 1.2, .25, rng, 2, 2)
        m.box(x - .75, x + .75, -.1, .02, h[2] - .15, h[2], STONE, "b")
    for z, out in ((9.3, .15), (14.0, .1)):
        m.sweep([(0, z - .3), (out, z - .2), (out, z), (0, z + .05)], [(0, 0), (w, 0)], STONE, caps=False)
    m.sweep([(0, 21.6), (.2, 21.8), (.25, 22.2), (.7, 22.4), (.75, 22.75), (0, 22.85), (0, 23.7), (-.4, 23.75)], [(0, 0), (w, 0)], STONE, caps=False)
    return m


def wrap(add, plan, ring, name="vano_patio", make=lambda: plain_bay(7), size=t.BAY):
    """Rodea un patio: la planta va en sentido horario visto desde arriba, y cada lado mira hacia dentro."""
    pts = [plan.local(q) for q in ring]
    area = sum(a.x * b.y - b.x * a.y for a, b in zip(pts, pts[1:] + pts[:1]))
    pts = pts[::-1] if area > 0 else pts
    for a, b in zip(pts, pts[1:] + pts[:1]):
        d = b - a
        n = max(1, round(d.length / size))
        at = Matrix.Translation((a.x, a.y, 0)) @ Matrix.Rotation(math.atan2(d.y, d.x), 4, "Z")
        for i in range(n):
            add(name, make, at @ shift(d.length * i / n) @ Matrix.Diagonal((d.length / n / size, 1, 1, 1)))


def flat_roof(plan, outer, holes, z, mat=LEAD):
    """Cubierta plana con los patios abiertos."""
    m, coords, edges = Mesh(), [], []
    rings = [[plan.local(q) for q in r] for r in (outer, *holes)]
    for r in rings:
        n, at = len(r), len(coords)
        coords += r
        edges += [(at + i, at + (i + 1) % n) for i in range(n)]
    verts, _, faces, *_ = delaunay_2d_cdt(coords, edges, [], 0, 1e-4)

    def within(c, r):
        hit = False
        for a, b in zip(r, r[1:] + r[:1]):
            if (a.y > c.y) != (b.y > c.y) and c.x < (b.x - a.x) * (c.y - a.y) / (b.y - a.y) + a.x:
                hit = not hit
        return hit
    for f in faces:
        q = [verts[i] for i in f]
        c = sum(q, Vector((0, 0))) / len(q)
        if within(c, rings[0]) and not any(within(c, r) for r in rings[1:]):
            s = sum(a.x * b.y - b.x * a.y for a, b in zip(q, q[1:] + q[:1]))
            m.face([(v.x, v.y, z) for v in (q if s > 0 else q[::-1])], mat)
    return m


def roof_blocks(plan, boxes, z, height=3.2, chimneys=True):
    """Cubiertas a cuatro aguas truncadas, según las manchas altas del LiDAR."""
    m = Mesh()
    for x0, z0, x1, z1 in boxes:
        ring = [plan.local(q) for q in ((x0, z1), (x1, z1), (x1, z0), (x0, z0))]
        m.sweep([(0, z), (0, z + .5), (-2.2, z + height), (-2.6, z + height + .1)], [tuple(q) for q in ring], LEAD, closed=True)
        inner = [q + ((ring[i - 1] - q).normalized() + (ring[(i + 1) % 4] - q).normalized()) * 2.6 for i, q in enumerate(ring)]
        m.face([(q.x, q.y, z + height + .1) for q in inner], LEAD)
        if chimneys:
            c = sum(ring, Vector((0, 0))) / 4
            for s in (-1, 1):
                k.chimney(m, c.x + s * abs(ring[0].x - ring[2].x) * .42, c.y, z, z + 5, 1.8, .9, STONE, 4)
    return m


def cupola():
    """Tres cuerpos sobre la torre: templete de columnas, linterna y cúpula con remate; de 34 a 46 m sobre la acera."""
    m, w, z = Mesh(), t.TOWER / 2, t.TOWER_CORNICE
    seg = 8 if p.Detail.far else 24
    m.lathe([(3.5, z), (3.5, z + 1.5), (3.62, z + 1.6), (3.62, z + 1.85), (2.5, z + 1.9)], (w, w), STONE, seg)
    m.lathe([(2.35, z + 1.8), (2.35, z + 6.6)], (w, w), WALL, seg)
    for i in range(8):
        a = math.pi * (i + .5) / 4
        x, y = w + 2.95 * math.cos(a), w + 2.95 * math.sin(a)
        p.column(m, x, y, z + 1.85, z + 6.5, .27, 6 if p.Detail.far else 12)
        q = Mesh()
        q.box(-.62, .62, -2.42, -2.3, z + 2.3, z + 5.6, p.DARK, "b")
        p.arch(q, 0, z + 5.1, .62, -2.36, .05, .22, 7, STONE, .08)
        m.add(q, Matrix.Translation((w, w, 0)) @ Matrix.Rotation(math.pi / 4 * i, 4, "Z"))
    m.lathe([(2.3, z + 6.5), (3.3, z + 6.5), (3.32, z + 6.95), (3.65, z + 7.2), (3.65, z + 7.45), (2.6, z + 7.5), (2.6, z + 8.1), (2.72, z + 8.2), (2.7, z + 8.35)], (w, w), STONE, seg)
    m.lathe([(2.68, z + 8.3), (2.6, z + 9.0), (2.3, z + 9.8), (1.8, z + 10.5), (1.25, z + 10.95), (1.0, z + 11.1)], (w, w), LEAD, seg)
    m.lathe([(1.05, z + 11.05), (1.05, z + 11.3), (.72, z + 11.35), (.72, z + 13), (.98, z + 13.1), (.98, z + 13.3), (.7, z + 13.4)], (w, w), STONE, 6 if p.Detail.far else 12)
    m.lathe([(.74, z + 13.35), (.6, z + 13.9), (.25, z + 14.3), (.12, z + 14.45), (.2, z + 14.7), (.05, z + 15), (.02, z + 16)], (w, w), LEAD, 6 if p.Detail.far else 12)
    return m


def low_tower():
    """Torre sin ático: dos caras nobles, cornisa y balaustrada."""
    m, rng, w = Mesh(), random.Random(9), t.TOWER
    turn = lambda i: Matrix.Translation((w / 2, w / 2, 0)) @ Matrix.Rotation(-math.pi / 2 * i, 4, "Z") @ Matrix.Translation((-w / 2, -w / 2, 0))  # noqa: E731
    for i in range(4):
        f = Mesh()
        if i < 2:
            t.tower_order(f, rng)
        else:
            f.wall(0, w, 0, 20.2, .05, [], WALL, 2.5)
        t.teeth(f, 0, w, .05, t.CAP_TOP, t.CORNICE, .95)
        t.balustrade(f, .3, w - .3, .55, t.CORNICE + .05, 1.7)
        m.add(f, turn(i))
    for profile in (t.PLINTH, t.BAND_P, t.IMPOST_P):
        m.sweep(profile, [(0, w), (0, 0), (w, 0), (w, 2.6)], STONE, caps=False, step=1.2)
    m.sweep(t.entablature(t.CAP_TOP, t.CORNICE, .95), [(.05, .05), (w - .05, .05), (w - .05, w - .05), (.05, w - .05)], STONE, closed=True, caps=False, step=1.2)
    m.sweep([(0, 24.4), (-2.4, 26.6), (-2.5, 26.7)], [(.9, .9), (w - .9, .9), (w - .9, w - .9), (.9, w - .9)], LEAD, closed=True, caps=False)
    m.box(.5, w - .5, .5, w - .5, 22.7, t.CORNICE + .08, LEAD, "d")
    m.box(3, w - 3, 3, w - 3, 26.5, 26.72, LEAD, "d")
    return m


def centre(add, a, b, sides=False):
    """Pórtico y ático en un cuerpo central."""
    at, length = frame(a, b)
    add("portico", lambda: tc.portico(17), at @ shift(length / 2))
    add("atico", lambda: tc.attic(23), at @ shift(length / 2))
    for x, mirror in ((-t.SIDE, False), (length + t.SIDE, True)):
        if sides:
            add("cuerpo_lateral", lambda: tc.side(5), at @ shift(x, mirror=mirror))


def south(define, put):
    add = Kit(define, put)
    for a, b in SOUTH:
        run(add, a, b)
    for a, b in RECESS_S:
        run(add, a, b, False)
    centre(add, *PORTICO_S)


def west(define, put):
    add = Kit(define, put)
    for a, b in (*NORTH[1:], *WEST):
        run(add, a, b)
    centre(add, *PORTICO_W, True)
    for i, (a, b) in enumerate(CORNERS):
        at, chord = frame(a, b)
        radius = chord / math.sqrt(2)
        define(f"esquina_{i}", bent(radius * math.pi / 2, radius), at @ Matrix.Rotation(-math.pi / 4, 4, "Z"))


def towers(define, put):
    add = Kit(define, put)
    for i, (a, b) in enumerate((*HIGH, *DOMED)):
        at, length = frame(a, b)
        mirror = (a, b) in (HIGH[0], DOMED[1])  # la cara noble de costado mira a la calle por la que se llega
        add("torre", lambda: t.tower(3), at @ (shift(length, mirror=True) if mirror else shift()))
        if (a, b) in DOMED:
            add("cupula", cupola, at)


def courts(define, put):
    add = Kit(define, put)
    for a, b in LOW:
        at, length = frame(a, b)
        add("torre_baja", low_tower, at @ (shift(length, mirror=True) if (a, b) == LOW[1] else shift()))
    run(add, *NORTH[0])
    (cx, cz), r = CIRCLE
    n = 32
    circle = [(cx + r * math.cos(2 * math.pi * i / n), cz + r * math.sin(2 * math.pi * i / n)) for i in range(n)]
    for ring in (circle, *YARDS):
        wrap(add, HERE, ring)
    for a, b in RECESS_N:
        at, length = frame(a, b)
        n = round(length / t.BAY)
        for i in range(n):
            put("vano_patio", at @ shift(length * i / n) @ Matrix.Diagonal((length / n / t.BAY, 1, 1, 1)))
    define("azotea", flat_roof(HERE, OUTER, [circle, *YARDS], t.CORNICE + .02), shift())
    define("cubiertas", roof_blocks(HERE, ROOFS, t.CORNICE + .02), shift())
