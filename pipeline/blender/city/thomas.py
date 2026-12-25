"""Hospital St Thomas': Ala Sur victoriana (Henry Currey, 1868-1871) con el Bloque 9 de la Escuela de Medicina, y las alas modernas.

Ficha de protección (1358293 y 1080373, leídas en extractos): ladrillo rojo de Fareham con piedra de Portland y cubierta de pizarra; tres pabellones de cara al
río unidos por columnatas de columnas toscanas pareadas; torres de esquina con pilastras almohadilladas, compuestas pareadas en la tercera planta y cupulín
octogonal de piedra; logia central de tres vanos con columnas compuestas pareadas; costados de trece vanos, mansarda y buhardillas de ladrillo con frontón.
Alas de Yorke Rosenberg Mardall (azulejo claro, bandas corridas y carpintería marrón), Urgencias y Evelina: sobre las fotos del informe municipal
«Draft Lambeth Site Allocations DPD, SA2 Evidence» (Lambeth, 2022). El Ala Sur solo se ha visto de lejos.
Medido: plantas de Overture y alturas de LiDAR. Estimado: vanos del Ala Sur y de los patios, frentes que no salen en las fotos e interior del atrio.
Local: X este, Y norte, Z=0 en la acera; las coordenadas de la planta son (este, norte) de la escena.
"""
import math
import random

from mathutils import Matrix, Vector

import goggs as g
import kit as k
import parts as p
from banqueting import ionic
from county import inset, rail
from kit import Hole
from mesh import Mesh
from parts import DARK, GLASS, LEAD, RUSTIC, STONE, WALL, shift

BRICK, SLATE, TILE, PANEL, CLAY, WHITE = "ladrillo_rojo", "pizarra", "azulejo", "panel_gris", "terracota_roja", "blanco"
ORIGIN = (600, 400)
PLAN = g.Plan((ORIGIN[0], 1000 - ORIGIN[1]), (ORIGIN[0] + 100, 1000 - ORIGIN[1]), 100)
E, N = Vector((.9947, -.1028)), Vector((.1028, .9947))  # ejes del Ala Sur
FLOORS = (0, 5.2, 10.4, 15.4, 20.4)
SIDE, TOWER = 3.75, 6.4
FRONTS = [((578.6, 403.5), 26.3, 53), ((573.3, 355.9), 28.2, 53), ((569.6, 308.8), 27.4, 52)]  # esquina sur, ancho del frente y fondo de cada pabellón


def local(q):
    return Vector((q[0] - ORIGIN[0], q[1] - ORIGIN[1]))


def plain(make):
    """La misma pieza sin talla menuda, para caras que solo se ven desde el aire."""
    far, p.Detail.far = p.Detail.far, True
    try:
        return make()
    finally:
        p.Detail.far = far


def rect(at, du, dv):
    a = Vector(at)
    return [tuple(a), tuple(a + E * du), tuple(a + E * du + N * dv), tuple(a + N * dv)]


def ccw(ring):
    area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(ring, ring[1:] + ring[:1]))
    return ring if area > 0 else ring[::-1]


def cap(m, ring, z, mat=LEAD):
    """Cubierta plana de un contorno cualquiera."""
    part = g.flat_roof(PLAN, [(x, 1000 - y) for x, y in ring], [], z, mat)
    m.add(part)


def around(add, ring, name, make, size, skip=()):
    """Repite un vano por todo el contorno; `skip` son lados tapados por otro cuerpo."""
    pts = [local(q) for q in ccw(ring)]
    for i, (a, b) in enumerate(zip(pts, pts[1:] + pts[:1])):
        if i in skip:
            continue
        d = b - a
        n = max(1, round(d.length / size))
        at = Matrix.Translation((a.x, a.y, 0)) @ Matrix.Rotation(math.atan2(d.y, d.x), 4, "Z")
        for j in range(n):
            add(name, make, at @ shift(d.length * j / n) @ Matrix.Diagonal((d.length / n / size, 1, 1, 1)))


# --- Ala Sur -------------------------------------------------------------------------------------------------------------------------

def bands(m, w, y=0, tops=FLOORS[1:4]):
    line = [(0, y), (w, y)]
    m.sweep([(.16, -1.5), (.16, .7), (0, .85)], line, STONE, caps=False)
    for z in tops:
        m.sweep([(0, z - .2), (.1, z - .14), (.1, z + .1), (.16, z + .14), (.16, z + .24), (0, z + .3)], line, STONE, caps=False)


def brick_side(floors=4, seed=1, w=SIDE):
    """Vano corriente: una ventana de guillotina por planta, con guarnición de piedra."""
    m, rng, z1 = Mesh(), random.Random(seed), FLOORS[floors] if floors < 5 else 0
    holes = [Hole(w / 2, 1.35, FLOORS[i] + 1.15, FLOORS[i] + 4.2, .32 if i < 2 else 0) for i in range(floors)]
    k.wall(m, 0, w, -.2, z1, 0, holes, BRICK, .3, cell=5)
    for h in holes:
        k.light(m, h, .22, rng, 2, 4)
        if not p.Detail.far:
            k.architrave(m, h, 0, .2, .06) if not h.curve else k.archivolt(m, h, 0, .2, .06)
    bands(m, w, tops=FLOORS[1:floors])
    k.cornice(m, [(0, 0), (w, 0)], z1 - .9, z1 + .25, .55, STONE, .62, False, .35)
    return m


def attic(w=1.9):
    m = Mesh()
    k.dormer(m, 0, .45, FLOORS[4] + .9, w, 2.7, random.Random(4), 2.3, "frontón", face=BRICK, cols=2)
    return m


def mansard(m, ring, z, half, rise=7.4):
    """Mansarda de pizarra a cuatro aguas sobre un contorno alargado."""
    pts = [tuple(local(q)) for q in ccw(ring)]
    m.sweep([(.3, z + .2), (-.25, z + .3)], pts, LEAD, closed=True)
    m.sweep([(-.25, z + .3), (-2.0, z + rise * .72)], pts, SLATE, closed=True)
    m.sweep([(-1.95, z + rise * .72), (-1.95, z + rise * .72 + .15), (-half + .05, z + rise)], pts, LEAD, closed=True)


def tower_face(w=TOWER):
    """Cara de torre: pilastras almohadilladas abajo, compuestas pareadas en la tercera planta y cornisa de modillones."""
    m, rng, x = Mesh(), random.Random(6), w / 2
    for i in range(4):
        z0, z1 = FLOORS[i], FLOORS[i + 1]
        h = Hole(x, 1.7, z0 + 1.1, z0 + 4.1, .85 if i == 3 else .35 if i == 0 else 0)
        if i == 3:
            h = Hole(x, 1.7, z0 + 1.0, z0 + 3.0, .85)
        k.wall(m, 0, w, z0 - (.2 if not i else 0), z1, 0, [h], BRICK, .35, cell=5)
        k.light(m, h, .27, rng, 3, 4)
        if h.curve:
            k.archivolt(m, h, 0, .26, .1)
        else:
            k.architrave(m, h, 0, .24, .08)
            p.pediment(m, x, h.z1 + .35 if hasattr(h, "z1") else z0 + 4.45, 2.4, -.08, .16, i == 2)
        for s in (-1, 1):
            if i < 3:  # pilastra de sillares
                a = x + s * (x - .55)
                n = 4 if p.Detail.far else 9
                step = (z1 - z0 - .3) / n
                for j in range(n):
                    m.box(a - .55, a + .55, -.2, .05, z0 + .28 + step * j, z0 + .28 + step * (j + 1) - (0 if p.Detail.far else .05), RUSTIC, "b")
            else:
                for off in (.36, 1.12):
                    c = x + s * (x - off)
                    m.box(c - .27, c + .27, -.2, .05, z0 + .3, z1 - 1.3, STONE, "b")
                    m.box(c - .33, c + .33, -.27, .05, z0 + .3, z0 + .75, STONE, "b")
                    ionic(m, c, -.24, z1 - .85, .56, .25, 7)
    bands(m, w)
    k.cornice(m, [(-.02, 0), (w + .02, 0)], FLOORS[4] - .85, FLOORS[4] + .55, .85, STONE, .5, False, .35)
    rail(m, .25, w - .25, .05, FLOORS[4] + .55, 1.0)
    return m


def cupola():
    """Cupulín octogonal de piedra, con arcos, cornisa honda y remate."""
    m, r, turn = Mesh(), 2.15, math.pi / 8
    ring = lambda q: [(q * math.cos(turn + math.pi * i / 4), q * math.sin(turn + math.pi * i / 4)) for i in range(8)]  # noqa: E731
    z0, z1, w = FLOORS[4] + .6, FLOORS[4] + 5.2, 2 * r * math.tan(math.pi / 8)
    m.box(-TOWER / 2 + .1, TOWER / 2 - .1, -TOWER / 2 + .1, TOWER / 2 - .1, z0 - .1, z0 + .05, LEAD, "d")
    for i in range(8):
        f, h = Mesh(), Hole(w / 2, 1.0, z0 + 1.0, z0 + 3.2, .5)
        k.wall(f, 0, w, z0, z1, 0, [h], WALL, .35, cell=5)
        f.face([(0, .5, z0), (w, .5, z0), (w, .5, z1), (0, .5, z1)], DARK)
        for x in (.1, w - .1):
            f.box(x - .12, x + .12, -.12, .05, z0, z1 - .6, STONE, "bd")
        if not p.Detail.far:
            k.archivolt(f, h, 0, .15, .06)
        m.add(f, Matrix.Rotation(math.pi / 4 * i, 4, "Z") @ Matrix.Translation((-w / 2, -r, 0)))
    m.sweep([(0, z0), (.25, z0 + .02), (.25, z0 + .5), (0, z0 + .6)], ring(r / math.cos(turn)), STONE, closed=True)
    m.sweep([(0, z1 - .5), (.12, z1 - .35), (.12, z1 - .1), (.5, z1 + .15), (.5, z1 + .4), (-.3, z1 + .55)], ring(r / math.cos(turn)), STONE, closed=True)
    top = z1 + .5
    m.lathe([(2.05, top), (1.85, top + .45), (1.35, top + 1.0), (.85, top + 1.75), (.5, top + 2.6), (.34, top + 3.1), (.42, top + 3.25), (.14, top + 3.45), (.2, top + 3.65), (.02, top + 4.3)], (0, 0), STONE, 8 if p.Detail.far else 16)
    return m


def pair(m, x, y, z0, z1, r, order):
    for s in (-1, 1):
        c = x + s * r * 1.55
        m.box(c - r * 1.3, c + r * 1.3, y - r * 1.3, y + r * 1.3, z0, z0 + .18, STONE, "d")
        m.lathe([(r * 1.25, z0 + .18), (r * 1.25, z0 + .3), (r, z0 + .42), (r * .98, z0 + (z1 - z0) * .4), (r * .85, z1 - .4), (r * 1.05, z1 - .3), (r * 1.2, z1 - .16)], (c, y), STONE, 7 if p.Detail.far else 12)
        if order:
            ionic(m, c, y - r * .9, z1, r * 1.8, r * 1.8, 7)
        else:
            m.box(c - r * 1.25, c + r * 1.25, y - r * 1.25, y + r * 1.25, z1 - .16, z1, STONE, "t")


def loggia(w):
    """Centro del frente al río: tres vanos y, en la tercera planta, logia con columnas pareadas."""
    m, rng, bay, y = Mesh(), random.Random(9), w / 3, .35
    xs = [bay * (i + .5) for i in range(3)]
    for i in range(4):
        z0, z1, back = FLOORS[i], FLOORS[i + 1], 3.0 if i == 3 else y
        holes = [Hole(x, 1.75, z0 + (.25 if i in (0, 3) else 1.0), z0 + 3.0 if i in (0, 3) else z0 + 4.1, .87 if i in (0, 3) else 0) for x in xs]
        k.wall(m, 0, w, z0 - (.2 if not i else 0), z1, back, holes, BRICK, .35, cell=5)
        for h in holes:
            k.light(m, h, back + .27, rng, 3, 4)
            if h.curve:
                k.archivolt(m, h, back, .28, .1)
            else:
                k.architrave(m, h, back, .24, .08)
                k.hood(m, h.x, 2.6, z0 + 4.45, back, .32)
    m.sweep([(.16, -1.5), (.16, .7), (0, .85)], [(0, y), (w, y)], STONE, caps=False)
    for z in FLOORS[1:4]:
        m.sweep([(0, z - .2), (.1, z - .14), (.1, z + .1), (.16, z + .14), (.16, z + .24), (0, z + .3)], [(0, y), (w, y)], STONE, caps=False)
    z0, z1 = FLOORS[3], FLOORS[4]
    m.face([(0, y, z0 + .28), (w, y, z0 + .28), (w, 3, z0 + .28), (0, 3, z0 + .28)], STONE)
    for x, s in ((0, 1), (w, -1)):
        q = [(x, 3, z0), (x, y, z0), (x, y, z1), (x, 3, z1)]
        m.face(q[::-1] if s > 0 else q, BRICK)
    for i in range(4):
        x = min(max(bay * i, .75), w - .75)
        pair(m, x, y + .5, z0 + .28, z1 - .9, .27, True)
        if i < 3:
            rail(m, x + .85, bay * (i + 1) - (.85 if i < 2 else 1.6), y + .4, z0 + .28, 1.0)
    m.face([(0, 3, z1 - .9), (w, 3, z1 - .9), (w, y, z1 - .9), (0, y, z1 - .9)], STONE)
    k.cornice(m, [(0, y), (w, y)], z1 - .9, z1 + .55, .85, STONE, .5, False, .35)
    m.face([(0, y, z1 + .5), (w, y, z1 + .5), (w, 3.5, z1 + .5), (0, 3.5, z1 + .5)], LEAD)
    rail(m, 0, w, y + .15, z1 + .55, 1.0, (bay, 2 * bay))
    return m


def screen(w=4.2):
    """Columnata toscana de columnas pareadas entre pabellones."""
    m = Mesh()
    pair(m, 0, .5, .5, 4.3, .3, False)
    m.box(0, w, .1, 3, -1.5, .5, STONE, "db")
    m.sweep([(0, 4.3), (.05, 4.35), (.05, 4.9), (.35, 5.1), (.35, 5.3), (-3, 5.4)], [(0, .15), (w, .15)], STONE, caps=False)
    m.face([(0, 3, 4.3), (w, 3, 4.3), (w, .15, 4.3), (0, .15, 4.3)], STONE)
    m.face([(0, 3, .5), (w, 3, .5), (w, 3, 4.3), (0, 3, 4.3)], BRICK)
    h = Hole(w / 2, 1.5, 1.4, 3.6)
    m.face([(h.x - .75, 2.96, 1.2), (h.x + .75, 2.96, 1.2), (h.x + .75, 2.96, 3.8), (h.x - .75, 2.96, 3.8)], DARK)
    rail(m, 0, w, .35, 5.35, .95, (0,))
    return m


def infill(top, w=5.4):
    """Cuerpo bajo de patio, de ladrillo liso."""
    m, rng, n = Mesh(), random.Random(3), max(1, round(top / 4))
    step = top / n
    holes = [Hole(w / 2, 1.8, step * i + 1.0, step * i + min(3.0, step - .5)) for i in range(n)]
    k.wall(m, 0, w, -1.5, top, 0, holes, BRICK, .2, cell=6)
    for h in holes:
        k.light(m, h, .14, rng, 2, 2)
    m.sweep([(0, top - .1), (.12, top), (.12, top + .4), (-.3, top + .42)], [(0, 0), (w, 0)], STONE, caps=False)
    return m


BLOCKS = [  # cuerpos del Ala Sur: contorno, plantas, medio ancho de la mansarda (0, azotea)
    ([(631, 385), (641.8, 383.9), (646.5, 440), (636, 441)], 4, 0), ([(622.5, 320.8), (634.3, 319.5), (638.6, 356.5), (626.8, 358)], 4, 5.8),
    ([(613, 336), (626, 334.6), (627.3, 346.6), (614.3, 348)], 4, 0), ([(613.5, 384), (631, 382.2), (632.8, 399.5), (615.3, 401.3)], 4, 0),
    ([(609.5, 443.5), (634, 441), (635, 454), (610.5, 456.5)], 4, 0), ([(634, 441), (646.5, 440), (648, 458), (636, 459)], 3, 0),
    ([(583.5, 446.5), (603, 444.5), (604, 455), (584.5, 457)], 2, 5.3),
]
LOW = [([(587, 457.5), (624, 453), (625.5, 474), (587.6, 475.5)], 8.4), ([(624, 455), (651, 453), (652.5, 474.5), (625.5, 477)], 10.4), ([(646, 412), (657.8, 415.5), (660.4, 422.7), (663.8, 472), (652, 473)], 7.2),
       ([(585, 385.6), (613, 383), (614.7, 400), (586.8, 402.6)], 8.4), ([(580, 338), (612, 335), (614.2, 357), (582, 360)], 5.4), ([(588, 426.5), (622, 422.5), (623, 437), (589.5, 440.5)], 5.4)]
SCHOOL = [([(568, 223), (591.5, 221.5), (594, 252.5), (576.5, 254.3), (571, 254.8)], 3), ([(562.8, 255.5), (573, 254.8), (574, 276), (564.5, 276.6)], 3), ([(594.5, 249), (605.3, 247.6), (607.4, 273), (597, 274.1)], 3)]
SCHOOL_LOW = [([(560.5, 215), (568, 214.6), (571, 254.8), (563, 255.4)], 5.2), ([(555.5, 158), (567.2, 156.1), (590.5, 211.5), (591.5, 221.5), (561, 223.5)], 5)]


def school_tower():
    """Torre del Bloque 9: cuerpo de ladrillo con paños hundidos y remate de piedra."""
    m, w = Mesh(), 5.6
    for i in range(4):
        f, rng = Mesh(), random.Random(i)
        h = Hole(w / 2, 1.5, 16.6, 22.4, .75)
        k.wall(f, 0, w, 0, 24.6, 0, [h], BRICK, .3, cell=6)
        k.light(f, h, .22, rng, 2, 6)
        k.archivolt(f, h, 0, .25, .1)
        k.quoins(f, 0, 1, 14, 24.4, 0)
        k.quoins(f, w, -1, 14, 24.4, 0)
        b = Hole(w / 2, 1.9, 26.1, 28.6, .95)
        k.wall(f, .5, w - .5, 25.6, 30.2, .5, [b], WALL, .35, cell=6)
        f.face([(.5, 1.1, 25.6), (w - .5, 1.1, 25.6), (w - .5, 1.1, 30.2), (.5, 1.1, 30.2)], DARK)
        k.archivolt(f, b, .5, .22, .08)
        rail(f, .2, w - .2, .2, 25.6, .95)
        m.add(f, Matrix.Rotation(math.pi / 2 * i, 4, "Z") @ Matrix.Translation((-w / 2, -w / 2, 0)))
    sq = lambda r: [(-r, -r), (r, -r), (r, r), (-r, r)]  # noqa: E731
    m.sweep([(0, 24.3), (.15, 24.5), (.5, 25.1), (.5, 25.4), (-1.2, 25.62)], sq(w / 2), STONE, closed=True)
    m.sweep([(0, 29.9), (.12, 30.1), (.4, 30.4), (.4, 30.6), (0, 30.7)], sq(w / 2 - .5), STONE, closed=True)
    m.sweep([(.2, 30.7), (-1.45, 33), (-1.5, 33)], sq(w / 2 - .5), LEAD, closed=True)
    m.box(-.8, .8, -.8, .8, 32.9, 33.1, LEAD, "d")
    return m


def south_wing(define, put):
    add = g.Kit(define, put)
    roofs, flats = Mesh(), Mesh()
    turn = math.atan2(E.y, E.x)
    for i, (at, width, depth) in enumerate(FRONTS):
        o, mid = Vector(at), width - 2 * TOWER
        # el frente al río mira al oeste: se recorre de norte a sur
        north = local(tuple(o + N * width))
        front = Matrix.Translation((north.x, north.y, 0)) @ Matrix.Rotation(turn - math.pi / 2, 4, "Z")
        add(f"logia_{i}", lambda w=mid: loggia(w), front @ shift(TOWER))
        for s in (0, width - TOWER):
            c = local(tuple(o + N * (s + TOWER / 2) + E * TOWER / 2))
            for j in range(4):
                add(*(("torre", tower_face) if j in ((3, 0) if s == 0 else (3, 2)) else ("torre_trasera", lambda: plain(tower_face))), Matrix.Translation((c.x, c.y, 0)) @ Matrix.Rotation(turn + math.pi / 2 * j, 4, "Z") @ shift(-TOWER / 2, -TOWER / 2))
            add("cupulin", cupola, Matrix.Translation((c.x, c.y, 0)) @ Matrix.Rotation(turn, 4, "Z"))
        body = rect(tuple(o + N * TOWER + E * 3.3), depth - 3.3, mid)
        mansard(roofs, body, FLOORS[4], mid / 2)
        a, b = [local(q) for q in body[:2]], [local(q) for q in body[2:]]
        for (p0, p1), first in ((a, TOWER - 3.3), (b, 0)):
            length = (p1 - p0).length - (TOWER - 3.3)
            m4 = Matrix.Translation((p0.x, p0.y, 0)) @ Matrix.Rotation(math.atan2((p1 - p0).y, (p1 - p0).x), 4, "Z") @ shift(first)
            for j in range(13):
                here = m4 @ shift(length * j / 13)
                near = j >= 9 if first == 0 else j < 4
                add(*(("costado", brick_side) if near else ("costado_4", lambda: plain(brick_side))), here @ Matrix.Diagonal((length / 13 / SIDE, 1, 1, 1)))
                if j % 2 == 0:
                    add("buhardilla", attic, here @ shift(length / 26))
        e0, e1 = local(body[1]), local(body[2])
        for j in range(3):
            add("costado_4", lambda: plain(brick_side), Matrix.Translation((e0.x, e0.y, 0)) @ Matrix.Rotation(turn + math.pi / 2, 4, "Z") @ shift(mid * j / 3) @ Matrix.Diagonal((mid / 3 / SIDE, 1, 1, 1)))
    for a, b in (((582.6, 383.7), (584.4, 402.6)), ((577.2, 337.5), (579.6, 354.6)), ((586, 431.4), (587.8, 445.5))):  # columnatas
        a, b = local(a), local(b)
        a, b = a + (a - b).normalized() * 1.2, b + (b - a).normalized() * 1.2
        d, n = a - b, max(2, round((a - b).length / 4.2))
        for j in range(n):
            add("columnata", screen, Matrix.Translation((b.x, b.y, 0)) @ Matrix.Rotation(math.atan2(d.y, d.x), 4, "Z") @ shift(d.length * j / n) @ Matrix.Diagonal((d.length / n / 4.2, 1, 1, 1)))
    for ring, floors, half in (*BLOCKS, *((r, f, 0) for r, f in SCHOOL)):
        around(add, ring, f"costado_{floors}", lambda f=floors: plain(lambda: brick_side(f)), SIDE)
        if half:
            mansard(roofs, ring, FLOORS[floors], half, 7.4 if floors == 4 else 5)
        else:
            cap(flats, inset(ccw(ring), .1), FLOORS[floors] + .2)
    for ring, z in (*LOW, *SCHOOL_LOW):
        around(add, ring, f"bajo_{round(z * 10)}", lambda t=z: infill(t), 5.4)
        cap(flats, inset(ccw(ring), .1), z + .3)
    for (x, y), top in (((625.5, 413.5), 33), ((622, 366.5), 29.5), ((617, 317.5), 29.5)):  # torretas de ventilación, medidas; su dibujo es estimado
        q = local((x, y))
        roofs.box(q.x - 1.3, q.x + 1.3, q.y - 1.3, q.y + 1.3, 22, top - .6, BRICK, "db")
        roofs.sweep([(0, top - .8), (.3, top - .5), (.3, top - .2), (-1.25, top)], [(q.x - 1.3, q.y - 1.3), (q.x + 1.3, q.y - 1.3), (q.x + 1.3, q.y + 1.3), (q.x - 1.3, q.y + 1.3)], STONE, closed=True)
    define("mansardas", roofs, shift())
    define("azoteas", flats, shift())
    q = local((581, 224.5))
    add("torre_escuela", school_tower, Matrix.Translation((q.x, q.y, 0)) @ Matrix.Rotation(turn, 4, "Z"))


# --- Alas modernas -------------------------------------------------------------------------------------------------------------------

def pane(m, x0, x1, z0, z1, y, rng, posts, frame=WHITE):
    """Paño de vidrio con montantes y estores a distinta altura."""
    m.face([(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)], GLASS)
    m.face([(x0, y + .5, z0), (x1, y + .5, z0), (x1, y + .5, z1), (x0, y + .5, z1)], DARK)
    for i in range(posts):
        a, b = x0 + (x1 - x0) * i / posts, x0 + (x1 - x0) * (i + 1) / posts
        if drop := rng.choice((0, 0, .3, .55, 1)):
            m.face([(a, y + .12, z1 - (z1 - z0) * drop), (b, y + .12, z1 - (z1 - z0) * drop), (b, y + .12, z1), (a, y + .12, z1)], p.BLIND)
        if i and not p.Detail.far:
            m.box(a - .035, a + .035, y - .05, y + .02, z0, z1, frame, "btd")


def strips(w, base, top, floors, open_=False, mat=TILE, seed=5):
    """Vano de plantas corridas: antepecho de azulejo volado y banda continua de ventanas, sin pilares a la vista."""
    m, rng = Mesh(), random.Random(seed)
    fh = (top - .9 - base) / floors
    for i in range(floors):
        z = base + fh * i
        m.box(0, w, 0, .5, z - (.3 if i or open_ else 0), z + fh * .34, mat, "blr")
        pane(m, 0, w, z + fh * .34, z + fh - .3, .42, rng, 6, p.FRAME)
    m.box(0, w, 0, .5, top - 1.2, top, mat, "lr")
    m.face([(0, .5, top), (w, .5, top), (w, 3, top - .02), (0, 3, top - .02)], LEAD)
    if open_:  # planta baja abierta y retranqueada
        pane(m, 0, w, .3, base - .3, 3.2, rng, 5, p.FRAME)
        m.face([(0, 3.3, -1.5), (w, 3.3, -1.5), (w, 3.3, .3), (0, 3.3, .3)], PANEL)
        m.face([(0, 3.3, base - .3), (w, 3.3, base - .3), (w, 0, base - .3), (0, 0, base - .3)], PANEL)
        m.box(-.45, .45, .25, 1.0, -1.5, base - .3, mat, "td")
    elif base > 0:
        m.box(0, w, .05, .5, -1.5, base, PANEL, "blr")
    if not p.Detail.far:  # juntas del azulejo
        for i in range(floors):
            z = base + fh * i
            for q in (.11, .23):
                m.face([(0, -.004, z + fh * q), (w, -.004, z + fh * q), (w, -.004, z + fh * q + .018), (0, -.004, z + fh * q + .018)], PANEL)
    return m


def blind(w, top):
    """Testero ciego de azulejo, con su despiece."""
    m = Mesh()
    m.face([(0, 0, -1.5), (w, 0, -1.5), (w, 0, top), (0, 0, top)], TILE)
    m.box(0, w, 0, .5, top - .1, top, TILE, "blr")
    if not p.Detail.far:
        for i in range(1, round(top / 1.15)):
            z = 1.15 * i
            m.face([(0, -.004, z), (w, -.004, z), (w, -.004, z + .02), (0, -.004, z + .02)], PANEL)
        for i in range(round(w / 1.15)):
            x = w * i / round(w / 1.15)
            m.face([(x, -.004, 0), (x + .02, -.004, 0), (x + .02, -.004, top), (x, -.004, top)], PANEL)
    return m


def emergency(w, top):
    """Urgencias: caja de paneles claros sobre una planta baja oscura y retranqueada."""
    m, rng = Mesh(), random.Random(14)
    pane(m, 0, w, .2, 2.5, 2.2, rng, 4, p.FRAME)
    m.face([(0, 2.2, 2.5), (w, 2.2, 2.5), (w, 0, 2.5), (0, 0, 2.5)], PANEL)
    m.box(0, w, 0, .5, 2.5, top, WHITE, "blr")
    if not p.Detail.far:
        for i in range(4):
            x = w * i / 4
            m.face([(x, -.005, 2.5), (x + .05, -.005, 2.5), (x + .05, -.005, top), (x, -.005, top)], PANEL)
    return m


def curtain(w, top, floors):
    """Muro cortina del Ala Este: vidrio y antepechos claros."""
    m, rng = Mesh(), random.Random(8)
    fh = top / floors
    for i in range(floors):
        z = fh * i
        m.box(0, w, .02, .3, z, z + .75, PANEL, "blr")
        pane(m, 0, w, z + .75, z + fh, .1, rng, 3, PANEL)
        m.box(0, w, -.12, .05, z + .7, z + .8, WHITE, "blr")
    m.box(-.09, .09, -.25, .1, -1.5, top, WHITE, "bd")
    m.box(0, w, -.1, .5, top, top + .9, WHITE, "lr")
    return m


def clay(w, top, floors):
    """Vano de terracota del Evelina."""
    m, rng = Mesh(), random.Random(11)
    fh = top / floors
    holes = [Hole(w / 2, w * .92, fh * i + .95, fh * i + fh - .45) for i in range(floors)]
    m.wall(0, w, -.2, top, 0, [h.box for h in holes], CLAY, 6)
    for h in holes:
        m.reveal(h.box, 0, .3, CLAY)
        pane(m, *h.box, .25, rng, 3)
    if not p.Detail.far:
        for i in range(floors * 4):  # juntas horizontales de las piezas
            z = fh * i / 4
            if any(h.box[2] - .05 < z < h.box[3] + .05 for h in holes):
                continue
            m.face([(0, -.004, z), (w, -.004, z), (w, -.004, z + .03), (0, -.004, z + .03)], DARK)
    m.box(0, w, -.12, .5, top - .05, top + .35, WHITE, "lr")
    return m


NORTH = [(600.8, 488.5), (663.4, 482.8), (669.2, 547.1), (606.7, 552.8)]
LAMBETH = [(677, 482.2), (757.8, 474.3), (766.3, 537.4), (680.8, 545)]
GASSIOT = [[(685.2, 577.3), (700.5, 576), (705.3, 629.2), (689.5, 630.5)], [(743.5, 572.4), (762.8, 570.8), (767.3, 624.1), (748, 625.7)]]
PODIUM = [(700.6, 577), (743.6, 573.4), (748, 625), (705.2, 628.6)]
EAST = [(668.2, 419.3), (679.5, 418.2), (706, 439), (706, 446), (682.9, 467.7), (672.6, 468.9)]
EAST_LOW = [([(694.6, 411.7), (704.5, 410.8), (710.4, 415.9), (754.5, 411), (758.8, 454.5), (761.8, 454.8), (763.6, 473.9), (710.5, 478.5), (708.6, 461.2), (698.2, 462.2), (697.6, 453.8), (705.9, 446.2), (705.9, 439), (693, 428.6)], 5), ([(715, 416), (741.5, 413), (745, 456), (718.5, 458.6)], 16), ([(720.5, 459), (747, 456.5), (748.5, 473), (722.5, 475.2)], 10)]
STAIR = [(662.8, 409), (675, 408), (676.2, 418.2), (664, 419.3)]
EVELINA = [(659.6, 372.6), (728, 365.1), (755.3, 399.1), (664.8, 403.9)]


def box_mass(add, flats, ring, name, make, size, top, skip=()):
    around(add, ring, name, make, size, skip)
    cap(flats, inset(ccw(ring), .45), top - .05)


def atrium():
    """Bóveda acristalada del Evelina, con malla triangular de acero; el perfil es el del LiDAR."""
    m = Mesh()
    a, b, c, d = (local(q) for q in EVELINA)
    prof = [(0, 8), (0, 20), (1.6, 24), (4.2, 27.6), (7.4, 30.4), (10.8, 32.6), (14.6, 34)]
    at = lambda u, s, z: (*((a.lerp(d, s / 31.7)).lerp(b.lerp(c, s / 31.7), u)), z)  # noqa: E731
    n = 12 if p.Detail.far else 24
    rows = [[at(i / n, s, z) for i in range(n + 1)] for s, z in [(0, 8), (0, 12), (0, 16), *prof[1:]]]
    for r0, r1 in zip(rows, rows[1:]):
        for i in range(n):
            m.face([r0[i], r0[i + 1], r1[i + 1], r1[i]], GLASS)
    t = .11
    for j, (r0, r1) in enumerate(zip(rows, rows[1:])):
        for i in range(n):
            m.tube([r0[i], r1[i + 1]] if (i + j) % 2 else [r0[i + 1], r1[i]], t, WHITE, 3)
        if j % 2 == 0 or not p.Detail.far:
            m.tube(r1, t * .8, WHITE, 3)
    for u, flip in ((0, 0), (1, 1)):  # testeros
        q = [at(u, s, z) for s, z in prof] + [at(u, 14.6, 8)]
        m.face(q if flip else q[::-1], GLASS)
        for s, z in ((2.4, 25.1), (4.8, 28.1), (7.2, 30.2), (9.6, 31.8), (12, 33)):  # montantes del testero
            m.tube([at(u, s, 8), at(u, s, z)], .09, WHITE, 3)
        for z, s in ((12, 0), (16, 0), (20, 0), (24, 1.6), (28, 4.7)):
            m.tube([at(u, s, z), at(u, 14.6, z)], .08, WHITE, 3)
        q = [at(u, 0, -1.5), at(u, 0, 8), at(u, 14.6, 8), at(u, 14.6, -1.5)]  # basamento
        m.face(q if flip else q[::-1], CLAY)
    q = [at(0, -.05, -1.5), at(1, -.05, -1.5), at(1, -.05, 8), at(0, -.05, 8)]
    m.face(q, CLAY)
    m.face([at(0, -.05, 8), at(1, -.05, 8), at(1, .3, 8), at(0, .3, 8)], WHITE)
    for z in (8, 12.5, 17, 21.5, 26, 30):  # galerías que se ven tras el vidrio
        s = 13.4 if z > 8 else 1
        m.face([at(0, s, z + .1), at(1, s, z + .1), at(1, 14.6, z + .1), at(0, 14.6, z + .1)], PANEL)
        if z > 8:
            m.face([at(0, 13.4, z - .3), at(1, 13.4, z - .3), at(1, 13.4, z + 1), at(0, 13.4, z + 1)], ("panel_rojo", "panel_amarillo", "panel_azul")[int(z / 4.4) % 3])
    m.face([at(0, 14.5, 0), at(1, 14.5, 0), at(1, 14.5, 34), at(0, 14.5, 34)], WHITE)
    m.face([at(0, 14.6, 34), at(1, 14.6, 34), at(1, 31.2, 31.5), at(0, 31.2, 31.5)], LEAD)
    for u, flip in ((0, 0), (1, 1)):
        q = [at(u, 14.6, 28), at(u, 14.6, 34), at(u, 31.2, 31.5), at(u, 31.2, 28)]
        m.face(q[::-1] if flip else q, CLAY)
    return m


def fountain():
    """Estanque del jardín. La escultura de Naum Gabo tiene derechos de autor: en su lugar va un surtidor neutro."""
    m = Mesh()
    m.lathe([(6.2, -.3), (6.2, .45), (5.7, .5), (5.65, .2)], (0, 0), "granito", 32)
    m.lathe([(5.66, .3), (.02, .3)], (0, 0), "agua_estanque", 32)
    m.lathe([(1.1, .2), (.9, .8), (.5, .95), (.02, 1)], (0, 0), "granito", 16)
    return m


def modern(define, put):
    add = g.Kit(define, put)
    flats = Mesh()
    box_mass(add, flats, NORTH, "ala_norte", lambda: strips(6.95, 4.6, 47.4, 12, True), 6.95, 46.9)
    core = inset(NORTH, 7.6)
    around(add, core, "torreon_norte", lambda: strips(6.6, 46.6, 52.2, 1), 6.6)
    cap(flats, inset(core, .45), 51.9)
    box_mass(add, flats, LAMBETH, "ala_lambeth", lambda: strips(7.2, 4.4, 20.4, 4, True, seed=6), 7.2, 19.9)
    core = inset(LAMBETH, 5.5)
    around(add, core, "ala_lambeth_alta", lambda: strips(7.0, 19.8, 26.4, 1, seed=7), 7.0)
    cap(flats, inset(core, .45), 25.9)
    for ring in GASSIOT:
        box_mass(add, flats, ring, "gassiot", lambda: strips(6.2, 3.0, 22.2, 7, True, seed=9), 6.2, 21.7, (0, 2))
        around(add, ring, "testero_gassiot", lambda: blind(5.1, 22.2), 5.1, (1, 3))
    for ring in ([(688.4, 578.4), (695.9, 577.8), (697.3, 596.4), (689.8, 597)], [(752.6, 573.2), (760.5, 572.6), (762, 591.3), (754.1, 592)]):  # cajas de escalera
        around(add, ring, "caja_gassiot", lambda: strips(6.2, 21.6, 27.2, 1, seed=3), 6.2)
        cap(flats, inset(ring, .45), 26.9)
    box_mass(add, flats, PODIUM, "podio", lambda: strips(6.2, .6, 5.2, 1, seed=4), 6.2, 4.8, (1, 3))
    box_mass(add, flats, EAST, "ala_este", lambda: curtain(5.2, 48.8, 13), 5.2, 49.4)
    box_mass(add, flats, STAIR, "escalera_este", lambda: strips(5.6, .6, 47, 13, seed=2), 5.6, 46.6)
    for i, (ring, top) in enumerate(EAST_LOW):
        box_mass(add, flats, ring, f"este_bajo_{i}", (lambda t=top: strips(6.0, .6, t + .5, max(1, round(t / 4)), seed=20)) if i else lambda: emergency(6.0, 5.5), 6.0, top)
    plant = inset(EAST, 6.5)
    around(add, plant, "maquinas_este", lambda: strips(5.0, 48.6, 52.2, 1, seed=1), 5.0)
    cap(flats, inset(plant, .45), 51.8)
    a, b, c, d = EVELINA
    mid = lambda p0, p1: tuple(Vector(p0).lerp(Vector(p1), 14.6 / 31.7))  # noqa: E731
    around(add, [mid(a, d), mid(b, c), c, d], "evelina", lambda: clay(5.4, 31.5, 7), 5.4, (0,))
    define("atrio_evelina", atrium(), shift())
    for ring, z in (([(757, 433.5), (767.4, 432.1), (768.3, 445.6), (758.2, 446.4)], 4.4), ([(689.6, 478.1), (688.5, 465.8), (697.9, 464.8), (709, 466), (709.5, 476.5)], 4.6), ([(594.9, 507.2), (600.7, 506.8), (601.7, 521.5), (595.9, 522)], 4)):
        box_mass(add, flats, ring, f"anexo_{round(z * 10)}", lambda t=z: strips(5, .5, t + .5, 1, seed=12), 5, z)
    band = Mesh()  # marquesina roja de Urgencias, sin rótulo
    a, b = local((754.6, 412)), local((758.7, 453.5))
    n = (b - a).normalized()
    q = [a, b, b + Vector((n.y, -n.x)) * 1.6, a + Vector((n.y, -n.x)) * 1.6]
    band.sweep([(0, 2.7), (0, 3.6), (-.6, 3.62)], [tuple(v) for v in (a, *q[3:], q[2], b)], "panel_rojo", caps=False)
    cap(band, ccw([tuple(v) for v in q]), 3.6, "panel_rojo")
    define("marquesina", band, shift())
    define("azoteas", flats, shift())
    q = local((625.1, 614.3))
    add("estanque", fountain, Matrix.Translation((q.x, q.y, 0)))
