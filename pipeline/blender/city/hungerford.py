"""Puente ferroviario de Hungerford (John Hawkshaw, 1864) y pasarelas Golden Jubilee (Lifschutz Davidson y WSP, 2002).

Local: X del Embankment a Lambeth, a lo largo de la vía, desde el eje de la torre norte de Brunel; Y aguas abajo; Z en metros ODN.
Medido en el LiDAR: tablero a 12,0 m, plataforma de vía a 12,6 m, línea de las cuatro cerchas, tambores y bordes. Medido en las fotos 15B y 18B
del London View Management Framework, con la posición publicada de la cámara: mástiles, tirantes, torres y paso de la celosía.
Documentado: vanos de 154 y 100 pies, vigas de 14 pies de canto, tablero de 4,7 m y mástiles de 813 mm en el centro y 450 mm en las puntas.
Estimado: apoyos bajo la calle, vigas transversales, collares, viaducto de la orilla sur y piezas ocultas en las fotos.
"""
import math

from mathutils import Matrix, Vector

import parts as p
from mesh import Mesh
from parts import STONE, shift

GREEN, WHITE, STEEL, BRICK, IRON, SLAB = "verde_puente", "blanco", "aluminio", "ladrillo_rojo", "plomo", "panel_gris"
BAY, SPAN = 51.25 / 12, 51.25
LINES = (-32.0, -23.5, -17.6, -2.7)  # cerchas
LOW, HIGH, RAIL, DECK = 12.3, 16.8, 12.6, 12.0
UP, DOWN, HALF = -42.3, 7.8, 2.35  # ejes de las pasarelas y medio ancho
MIDDLE = (UP + DOWN) / 2
SOUTH = 204.9  # eje del pilar de Surrey
FANS = (7.8, 11.1, 13.7, 15.6, 16.8, 18.0)
SINGLES = (51.6, 102.4, 152.6, 258.2)
MAST = -10.0  # eje del mástil del Embankment
END = 308.0  # estribo de Lambeth
WEST = -102.0


def bar(m, a, b, w, h, mat, ends=False):
    """Perfil rectangular de `a` a `b`; `w` en horizontal y `h` en el plano vertical."""
    a, b = Vector(a), Vector(b)
    t = (b - a).normalized()
    side = t.cross(Vector((0, 0, 1)))
    side = side.normalized() if side.length > .01 else Vector((0, 1, 0))
    up = side.cross(t)
    ring = lambda q: [q + side * (i * w / 2) + up * (j * h / 2) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]  # noqa: E731
    m.grid([ring(a), ring(b)], mat, close=True, smooth=False)
    if ends:
        m.face(ring(a)[::-1], mat)
        m.face(ring(b), mat)


def rod(m, a, b, r=.03, mat=WHITE):
    m.tube([a, b], r, mat, 3)


def lattice(m, a, b, solid=(False, False)):
    """Un paño de cercha entre dos puntos en planta: cordones de palastro, aspa y montantes."""
    (ax, ay), (bx, by) = a, b
    n = math.hypot(bx - ax, by - ay)
    ux, uy = (bx - ax) / n, (by - ay) / n
    at = lambda t, z, o=0.0: (ax + ux * t * n - uy * o, ay + uy * t * n + ux * o, z)  # noqa: E731
    for z0, z1, plate in ((LOW, LOW + .62, LOW + .04), (HIGH - .75, HIGH, HIGH - .04)):
        bar(m, at(0, (z0 + z1) / 2), at(1, (z0 + z1) / 2), .5, z1 - z0, GREEN)
        bar(m, at(0, plate), at(1, plate), .92, .08, GREEN)
    z0, z1 = LOW + .55, HIGH - .7
    for o in ((0,) if p.Detail.far else (-.2, .2)):
        bar(m, at(0, z0, o), at(1, z1, o), .13, .34, GREEN)
        bar(m, at(0, z1, -o), at(1, z0, -o), .13, .34, GREEN)
    for t in ((0,) if p.Detail.far else (0, .5)):
        bar(m, at(t, z0), at(t, z1), .3, .2, GREEN)
    for t, on in zip((0, 1), solid):  # palastro sobre los apoyos
        if on:
            c = abs(t - .2)
            bar(m, at(c - .2, (z0 + z1) / 2), at(c + .2, (z0 + z1) / 2), .34, z1 - z0, GREEN, True)


def span():
    """Un vano de río: cuatro cerchas de doce paños, tablero con vigas transversales y seis vías."""
    m = Mesh()
    for y in LINES:
        for i in range(12):
            lattice(m, (BAY * i, y), (BAY * (i + 1), y), (i == 0, i == 11))
    floor(m, [(0, LINES[0], LINES[-1]), (SPAN, LINES[0], LINES[-1])])
    for y in (-29.6, -26, -15.3, -11.9, -8.4, -5):
        for g in (-.72, .72):
            m.box(0, SPAN, y + g - .035, y + g + .035, RAIL, RAIL + .15, IRON, "lrd")
    return m


def floor(m, edges):
    """Tablero de vía entre los bordes [(x, sur, norte)]: losa, imposta y vigas transversales."""
    for (a, s0, n0), (b, s1, n1) in zip(edges, edges[1:]):
        m.face([(a, s0, RAIL), (b, s1, RAIL), (b, n1, RAIL), (a, n0, RAIL)], SLAB)
        m.face([(a, n0, RAIL - .35), (b, n1, RAIL - .35), (b, s1, RAIL - .35), (a, s0, RAIL - .35)], IRON)
        for (y0, y1), o in (((s0, s1), -.2), ((n0, n1), .2)):
            bar(m, (a, y0 + o, 11.85), (b, y1 + o, 11.85), .12, 1.1, GREEN)
            bar(m, (a, y0 + o, 11.32), (b, y1 + o, 11.32), .5, .08, GREEN)
        n = max(1, round((b - a) / (BAY * (2 if p.Detail.far else 1))))
        for i in range(n):
            t = (i + .5) / n
            x = a + (b - a) * t
            m.box(x - .2, x + .2, s0 + (s1 - s0) * t, n0 + (n1 - n0) * t, 11.35, RAIL - .3, IRON, "fbt")


def cylinders():
    """Apoyo de río: cilindros de hierro bajo las cerchas exteriores y de hormigón en medio, con cabecero."""
    m, seg = Mesh(), 12 if p.Detail.far else 24
    for y in LINES:
        outer = y in (LINES[0], LINES[-1])
        if outer:
            m.lathe([(1.62, 1.5), (1.62, 4.6), (1.5, 4.7), (1.5, 7.9), (1.6, 7.95), (1.6, 8.15), (1.5, 8.2), (1.5, 10.6), (1.72, 10.75), (1.72, 11.3)], (0, y), IRON, seg, True, True)
        else:
            m.lathe([(1.9, 1.5), (1.9, 6.3), (1.55, 7.5), (1.55, 11.3)], (0, y), STONE, seg, True, True)
    m.box(-.7, .7, LINES[0] - .4, LINES[-1] + .4, 10.55, 11.4, IRON)
    return m


def ring(c, z, r, a, b, n):
    return [(c + r * math.cos(a + (b - a) * i / n), z + r * math.sin(a + (b - a) * i / n)) for i in range(n + 1)]


def tower_face(m, y, plaster):
    """Una cara de la torre: paño de ladrillo entre pilastras, cornisa y frontón de medio punto."""
    n = 10 if p.Detail.far else 24
    for x0, x1 in ((-4.6, -3.5), (3.5, 4.6)):
        m.box(x0, x1, y - .14, y + .1, 11.2, 18.2, STONE, "b")
        if not p.Detail.far:
            for i in range(9):  # sillares de esquina
                m.box(x0 - .02, x1 + .02, y - .2, y, 11.45 + i * .74, 11.45 + i * .74 + .6, STONE, "bd")
    m.face([(-3.5, y, 11.2), (3.5, y, 11.2), (3.5, y, 18.2), (-3.5, y, 18.2)], BRICK)
    m.box(-3.1, 3.1, y - .1, y, 16.9, 17.1, STONE, "b")
    crown = 19.4
    outer, inner = ring(0, crown, 3.92, 0, math.pi, n), ring(0, crown, 3.15, 0, math.pi, n)
    for (a, b), (c, d) in zip(zip(outer, outer[1:]), zip(inner, inner[1:])):
        m.face([(a[0], y - .25, a[1]), (b[0], y - .25, b[1]), (d[0], y - .25, d[1]), (c[0], y - .25, c[1])], STONE)
        m.face([(c[0], y - .25, c[1]), (d[0], y - .25, d[1]), (d[0], y + .35, d[1]), (c[0], y + .35, c[1])], STONE)
    m.face([(x, y + .3, z) for x, z in inner], SLAB if plaster else BRICK)
    if not plaster:
        a, b = ring(0, crown, 2.45, 0, math.pi, n), ring(0, crown, 2.15, 0, math.pi, n)
        for i in range(n):
            m.face([(q[0], y + .2, q[1]) for q in (a[i], a[i + 1], b[i + 1], b[i])], STONE)


def tower():
    """Torre de ladrillo de Brunel (1845) sobre el pilar; +Y mira a la pasarela y -Y a la vía."""
    m, depth = Mesh(), 1.25
    face, back = Mesh(), Mesh()
    tower_face(face, -depth, False)
    tower_face(back, -depth, True)
    m.add(face, Matrix.Rotation(math.pi, 4, "Z"))
    m.add(back)
    for s in (-1, 1):
        x = s * 4.6
        m.face([(x, -depth * s, 11.2), (x, depth * s, 11.2), (x, depth * s, 18.2), (x, -depth * s, 18.2)], BRICK)
    path = [(-4.6, -depth), (4.6, -depth), (4.6, depth), (-4.6, depth)]
    m.sweep([(0, 17.95), (.18, 18.05), (.18, 18.3), (.05, 18.35), (.05, 18.75), (.3, 18.9), (.5, 19.05), (.5, 19.3), (.38, 19.4), (-.3, 19.45)], path, STONE, closed=True)
    m.box(-4.4, 4.4, -depth, depth, 19.35, 19.45, STONE, "dflrb")
    n = 10 if p.Detail.far else 24
    arc = ring(0, 19.4, 3.92, 0, math.pi, n)
    m.grid([[(x, y, z) for x, z in arc] for y in (-depth - .25, depth + .25)], STONE, flip=True)
    for s in (-1, 1):
        m.box(s * 4.3 - .35, s * 4.3 + .35, -depth, depth, 19.4, 20.1, STONE, "d")
    return m


def pier():
    """Pilar de ladrillo de Brunel: testeros con gran arco rehundido, flancos lisos y zócalo de piedra escalonado."""
    m, n = Mesh(), 10 if p.Detail.far else 24
    y0, y1, top = -37.6, 3.4, 11.3
    steps = ((1.0, 4.2, 6.7), (4.2, 5.1, 6.3), (5.1, 6.0, 5.9), (6.0, 6.9, 5.45))
    for z0, z1, half in steps:
        m.box(-half, half, y0 - half + 5, y1 + half - 5, z0, z1, STONE, "d")
    for s, y in ((-1, y0), (1, y1)):
        front, z, r = Mesh(), 6.9, 3.55
        p.spandrel(front, 0, z, r, -5, 5, top, y0, BRICK, n)
        arc = ring(0, z, r, 0, math.pi, n)
        front.grid([[(x, y0, q) for x, q in arc], [(x, y0 + 1.1, q) for x, q in arc]], BRICK, smooth=False)
        front.face([(x, y0 + 1.1, q) for x, q in arc], BRICK)
        outer = ring(0, z, r + .45, 0, math.pi, n)
        for i in range(n):
            front.face([(q[0], y0 - .03, q[1]) for q in (outer[i], outer[i + 1], arc[i + 1], arc[i])], STONE)
        for x in (-5, 4.1):
            for i in range(3 if p.Detail.far else 6):
                w = .9 if i % 2 else .6
                a = x if x < 0 else 5 - w
                front.box(a - .03, a + w + .03, y0 - .04, y0 + .3, 6.95 + i * .72, 6.95 + i * .72 + .66, STONE, "b")
        m.add(front, None if s < 0 else Matrix.Translation((0, y0 + y1, 0)) @ Matrix.Rotation(math.pi, 4, "Z"))
        m.box(-5.15, 5.15, y - .15, y + .15, top - .3, top, STONE)
    for s in (-1, 1):
        x = s * 5
        for i in range(8):  # en paños, para que la oclusión tenga dónde posarse
            a, b = (y0 + (y1 - y0) * (i + k) / 8 for k in ((0, 1) if s > 0 else (1, 0)))
            m.face([(x, a, 6.9), (x, b, 6.9), (x, b, top), (x, a, top)], BRICK)
    m.box(-5, 5, y0, y1, top - .1, top, STONE, "dflrb")
    return m


def walkway(length, posts=5):
    """Tramo de pasarela centrado en Y: losa de hormigón nervada y barandilla de acero inoxidable."""
    m, far = Mesh(), p.Detail.far
    h = HALF
    section = [(-h, DECK), (-h, DECK - .42), (-h + .5, DECK - .5), (-.9, DECK - .85), (.9, DECK - .85), (h - .5, DECK - .5), (h, DECK - .42), (h, DECK)]
    m.grid([[(x, y, z) for y, z in section] for x in (0, length)], STONE, flip=True, smooth=False)
    m.face([(0, -h, DECK), (length, -h, DECK), (length, h, DECK), (0, h, DECK)], SLAB)
    if not far:
        for i in range(round(length / 3.4)):
            x = (i + .5) * length / round(length / 3.4)
            m.box(x - .12, x + .12, -h + .1, h - .1, DECK - .8, DECK - .44, STONE, "tb")
    for s in (-1, 1):
        rail(m, (0, s * (h - .12), DECK), (length, s * (h - .12), DECK), posts)
    return m


def rail(m, a, b, posts):
    """Barandilla de montantes, pasamanos y cables; admite pendiente."""
    a, b, far = Vector(a), Vector(b), p.Detail.far
    up = Vector((0, 0, 1))
    for i in range(posts):
        q = a + (b - a) * ((i + .5) / posts)
        m.box(q.x - .035, q.x + .035, q.y - .035, q.y + .035, q.z, q.z + 1.15, STEEL, "d")
    bar(m, a + up * 1.17, b + up * 1.17, .09, .06, STEEL)
    for z in ((.6,) if far else (.2, .42, .64, .86)):
        bar(m, a + up * z, b + up * z, .025, .025, STEEL)


def swell(t):
    """Grosor del mástil: 450 mm en las puntas y 813 mm en el centro."""
    return .225 + .18 * math.sin(math.pi * min(1, max(0, t)))


def head(m, top, lean, sides=(-1, 1)):
    """Cabeza: aguja y aletas de las que cuelgan los tirantes. `top` es la punta y `lean` la dirección del mástil."""
    top, seg = Vector(top), 6 if p.Detail.far else 12
    neck = top - lean * 3.6
    m.tube([neck, top - lean * 1.2, top], lambda t: .22 - .17 * t, WHITE, seg)
    for s in sides:
        for y in (-.16, .16):
            m.polygon([(neck.x, neck.z + 1.5), (neck.x, neck.z - .1), (neck.x + s * 1.75, neck.z - .55), (neck.x + s * 1.7, neck.z - .3)][::-1 if s < 0 else 1], neck.y + y - .03, neck.y + y + .03, WHITE, True)
    return neck


def fan(m, neck, s, offsets):
    """Abanico de tirantes de un lado, a los dos bordes del tablero."""
    for i, q in enumerate(offsets):
        for e in (-1, 1):
            a = (neck.x + s * (.5 + .22 * i), neck.y + e * .16, neck.z - .12 - .06 * i)
            b = (neck.x + s * q, e * (HALF + .06), DECK - .22)
            rod(m, a, b)
            if not p.Detail.far:
                m.lathe([(.02, b[2] - .11), (.11, b[2] - .05), (.11, b[2] + .05), (.02, b[2] + .11)], (b[0], b[1]), WHITE, 6)


def single():
    """Mástil sencillo aguas abajo: pie en un tambor junto al cilindro, inclinado hasta colocar la punta sobre el eje de la pasarela."""
    m, far = Mesh(), p.Detail.far
    seg = 8 if far else 16
    y = lambda q: q - DOWN  # noqa: E731
    m.lathe([(2.3, 1.5), (2.3, 3.9), (2.3, 5.2)], (0, y(2.4)), STONE, 14 if far else 32, False, True)
    foot, top = Vector((0, y(3.0), 5.35)), Vector((0, y(7.6), 31.8))
    lean = (top - foot).normalized()
    m.lathe([(.5, 5.2), (.5, 5.32), (.3, 5.45)], (0, foot.y), WHITE, seg)
    m.tube([foot + (top - lean * 3.4 - foot) * i / 6 for i in range(7)], swell, WHITE, seg)
    neck = head(m, top, lean)
    for s in (-1, 1):
        fan(m, neck, s, FANS)
        arm = Vector((s * 3.1, y(5.5), 10.75))
        rod(m, neck + Vector((s * .5, 0, -.1)), arm, .04)
        rod(m, arm, (s * 1.7, y(1.6), 5.2), .05)
        m.tube([(s * .3, foot.y - .2, 5.4), arm], .11, WHITE, 6)
        m.tube([(s * 1.4, y(-2.4), 10.4), arm], .11, WHITE, 6)
        m.tube([arm, (s * 3.1, y(8.6), 11.35)], .09, WHITE, 6)
        if not far:
            m.lathe([(.05, 10.52), (.26, 10.6), (.26, 10.9), (.05, 10.98)], (arm.x, arm.y), WHITE, 10)
    m.tube([(-3.1, y(5.5), 10.75), (3.1, y(5.5), 10.75)], .11, WHITE, 6)
    m.lathe([(1.5, 10.15), (1.82, 10.2), (1.82, 10.6), (1.5, 10.65)], (0, y(LINES[-1])), WHITE, 12 if far else 24, True)
    return m


def twin():
    """Mástiles gemelos sobre el gran tambor, abiertos en abanico y unidos por arriba; frente al pilar de Surrey."""
    m, far = Mesh(), p.Detail.far
    seg = 8 if far else 16
    y = lambda q: q - DOWN  # noqa: E731
    n = 20 if far else 48
    plan = lambda k, z: [(k * 6.1 * math.copysign(abs(math.cos(a)) ** .8, math.cos(a)), y(21.4) + k * 7.4 * math.copysign(abs(math.sin(a)) ** .8, math.sin(a)), z) for a in (2 * math.pi * i / n for i in range(n))]  # noqa: E731
    m.grid([plan(1, 1.5), plan(1, 3.95), plan(1.012, 4.0), plan(1.012, 5.1), plan(1, 5.2)], STONE, close=True, smooth=False)
    m.face(plan(1, 5.2), STONE)
    necks = []
    for s, foot, top in ((-1, -3.2, -5.5), (1, 3.4, 6.2)):
        a, b = Vector((foot, y(16), 5.35)), Vector((top, y(8), 31.8))
        lean = (b - a).normalized()
        m.box(a.x - .8, a.x + .8, a.y - .55, a.y + .55, 5.15, 5.4, STONE, "d")
        m.tube([a + (b - lean * 3.4 - a) * i / 6 for i in range(7)], swell, WHITE, seg)
        neck = head(m, b, lean, (s,))
        necks.append(neck)
        fan(m, neck, s, (4.0, 8.7, 12.0, 14.4, 16.2, 17.5, 18.8))
        for x, q in ((s * 5.0, 25.4), (s * 1.3, 26.6)):  # tirantes de retenida al tambor
            for e in (-.14, 0, .14):
                rod(m, neck + Vector((e, .1, .1)), (x + e, y(q), 5.25), .035)
            m.box(x - .4, x + .4, y(q) - .25, y(q) + .25, 5.15, 5.4, WHITE, "d")
        low = a + lean * 4.9
        m.tube([low, (0, y(10.3), 11.3)], .12, WHITE, 6)
        m.tube([(0, y(10.3), 11.3), a + Vector((-s * .4, 0, .2))], .1, WHITE, 6)
        m.tube([low, (top * .5, y(9.6), 11.35)], .1, WHITE, 6)
    m.tube([Vector((-4.2, y(14.6), 10.2)), Vector((4.5, y(14.6), 10.2))], .13, WHITE, 6)
    m.tube([necks[0] + Vector((0, 0, .5)), necks[1] + Vector((0, 0, .5))], .07, WHITE, 6)
    return m


def straddle():
    """Mástil en A del Embankment: por los túneles del metro no se apoya en el río; las patas abrazan el tablero."""
    m, far = Mesh(), p.Detail.far
    seg = 8 if far else 16
    top = Vector((0, 0, 42.6))
    neck = head(m, top, Vector((0, 0, 1)))
    for s in (-1, 1):
        a, b = Vector((0, s * 5, 8.2)), Vector((0, s * .16, 39.6))
        m.tube([a + (b - a) * i / 6 for i in range(7)], swell, WHITE, seg)
        m.lathe([(1.25, 3.8), (1.2, 4.9), (.8, 7.6), (.62, 8.1), (.4, 8.2)], (0, s * 5), STONE, 12 if far else 24, False, True)
        q = a + (b - a) * ((10.9 - a.z) / (b.z - a.z))
        m.tube([q, (0, s * 1.4, 11.2)], .13, WHITE, 6)
        fan(m, neck, s, (10, 17, 22.5, 26.5, 29.5, 31.8) if s > 0 else (6, 10.5, 14.5, 18, 20.5, 22.5))
    return m


def edges(x):
    """Bordes del tablero de tres vanos, que se abre hacia la estación; quiebros medidos en el LiDAR."""
    north = ((WEST, 17.0), (-81, 13.7), (-57, 8.8), (-33, 5.4), (-19, 2.6), (-5, -.4), (0, -2.7))
    for (a, u), (b, v) in zip(north, north[1:]):
        if x <= b:
            return -32.3 - 2.7 * min(1, -x / 102), u + (v - u) * (x - a) / (b - a)
    return LINES[0], LINES[-1]


def fork():
    """Los tres vanos sobre el Embankment y Embankment Place, con sus apoyos. Origen en X = -51."""
    m = Mesh()
    n = 24
    xs = [WEST + (0 - WEST) * i / n for i in range(n + 1)]
    lines = [(x + 51, *edges(x)) for x in xs]
    floor(m, lines)
    for k, t in enumerate((0, .29, .6, 1)):
        path = [(x, s + (e - s) * t) for x, s, e in lines]
        if k in (1, 2):  # al llegar al río enlazan con las cerchas interiores
            path = [(x, y + (LINES[k] - y) * max(0, 1 - (51 - x) / 60)) for x, y in path]
        for i, (a, b) in enumerate(zip(path, path[1:])):
            lattice(m, a, b, (i % 8 == 0, i % 8 == 7))
    for x in (-35, -69):
        s, e = edges(x)
        m.box(x + 50.4, x + 51.6, s - .2, e + .2, 10.5, 11.4, IRON)
        for i in range(5):
            y = s + 1.4 + (e - s - 2.8) * i / 4
            m.lathe([(1.0, 3.8), (1.0, 4.5), (.75, 4.65), (.7, 9.9), (.95, 10.2), (.95, 10.55)], (x + 51, y), IRON, 10 if p.Detail.far else 18, True)
    s, e = edges(WEST)
    for i in range(6):  # frente ciego del viaducto de la estación
        a, b = s + (e - s) * i / 6, s + (e - s) * (i + 1) / 6
        m.face([(0, a, 3.6), (0, b, 3.6), (0, b, 11.4), (0, a, 11.4)], BRICK)
        m.box(0, .3, a - .4, a + .4, 3.6, 11.4, STONE, "ld")
    m.box(-.5, .4, s - .4, e + .4, 11.2, 11.5, STONE)
    return m


def viaduct():
    """Viaducto de ladrillo de la orilla sur, con arcos ciegos. Origen en el estribo."""
    m, wide, n = Mesh(), 10.6, 8 if p.Detail.far else 18
    y0, y1 = LINES[0] - .6, LINES[-1] + .6
    m.box(0, 5 * wide, y0 + .7, y1 - .7, 3.6, 12.4, BRICK, "dfb")
    m.box(0, 5 * wide, y0, y1, RAIL - .1, RAIL, SLAB, "dfblr")
    front = Mesh()
    for i in range(5):
        c, r = wide * (i + .5), 4.1
        x0 = wide * i
        front.face([(x0, y0, 3.6), (c - r, y0, 3.6), (c - r, y0, 7), (x0, y0, 7)], BRICK)
        front.face([(c + r, y0, 3.6), (x0 + wide, y0, 3.6), (x0 + wide, y0, 7), (c + r, y0, 7)], BRICK)
        p.spandrel(front, c, 7, r, x0, x0 + wide, 13.2, y0, BRICK, n)
        arc = [(c + r, 3.6), *ring(c, 7, r, 0, math.pi, n), (c - r, 3.6)]
        front.grid([[(x, y0, z) for x, z in arc], [(x, y0 + 1.6, z) for x, z in arc]], BRICK, smooth=False)
        front.face([(x, y0 + 1.6, z) for x, z in arc], "interior")
    front.box(0, 5 * wide, y0 - .15, y0 + .5, 13.2, 13.5, STONE)
    front.box(0, 5 * wide, y0 - .12, y0, 11.6, 11.85, STONE, "b")
    front.face([(5 * wide, y0 + .4, 12.4), (0, y0 + .4, 12.4), (0, y0 + .4, 13.2), (5 * wide, y0 + .4, 13.2)], BRICK)
    m.add(front)
    m.add(front, Matrix.Translation((5 * wide, y0 + y1, 0)) @ Matrix.Rotation(math.pi, 4, "Z"))
    for x in (0, 5 * wide):
        m.face([(x, y0, 3.6), (x, y0, 13.2), (x, y0 + .7, 13.2), (x, y0 + .7, 3.6)], BRICK)
        m.face([(x, y1, 3.6), (x, y1 - .7, 3.6), (x, y1 - .7, 13.2), (x, y1, 13.2)], BRICK)
    return m


# escaleras: arranque, llegada (X, Y locales), semiancho y cota del pie
STAIRS = {
    "norte_arriba": ((-62.4, -43.0), (-41.0, -41.4), 1.7, 5.6),
    "norte_abajo": ((-36.9, 23.7), (-37.2, 10.2), 1.9, 4.75),
    "sur_arriba": ((282.4, -60.5), (282.4, -44.7), 1.8, 5.55),
    "sur_abajo": ((281.4, 26.0), (281.4, 10.2), 1.8, 5.2),
}
FLIGHTS = 9  # partes iguales: la quinta es el rellano


def level(t, z0):
    """Rasante de una escalera a la fracción `t` de su recorrido."""
    k = t * FLIGHTS
    return z0 + (DECK - z0) * (min(k, 4) + max(0, k - 5)) / (FLIGHTS - 1)


def stair(name):
    (ax, ay), (bx, by), half, z0 = STAIRS[name]
    run = math.hypot(bx - ax, by - ay)
    m, n = Mesh(), 45 if not p.Detail.far else 18
    for i in range(n):
        a, b = run * i / n, run * (i + 1) / n
        z = level((i + 1) / n, z0)
        m.box(a, b, -half, half, max(z - .45, 3.6), z, STONE, "br" if i < n - 1 else "b")
        if not p.Detail.far:
            m.box(a, a + .07, -half, half, z, z + .012, SLAB, "d")
    for s in (-1, 1):
        y = s * (half - .1)
        for t0, t1, posts in ((0, 4 / 9, 4), (4 / 9, 5 / 9, 1), (5 / 9, 1, 4)):
            rail(m, (run * t0, y, level(t0, z0)), (run * t1, y, level(t1, z0)), posts)
    for t in (.5, .94):  # soportes
        m.box(run * t - .3, run * t + .3, -half + .35, half - .35, 3.6, level(t, z0) - .4, STONE, "td")
    return m


def lay(name):
    (ax, ay), (bx, by), _, _ = STAIRS[name]
    return Matrix.Translation((ax, ay, 0)) @ Matrix.Rotation(math.atan2(by - ay, bx - ax), 4, "Z")


def landing(length):
    """Extremo de pasarela con un lado abierto a la escalera."""
    m, h = Mesh(), HALF
    m.box(0, length, -h, h, DECK - .5, DECK - .004, STONE)
    m.face([(0, -h, DECK), (length, -h, DECK), (length, h, DECK), (0, h, DECK)], SLAB)
    rail(m, (0, -h + .12, DECK), (length, -h + .12, DECK), 3)
    rail(m, (0, h - .12, DECK), (2.5, h - .12, DECK), 1)
    rail(m, (length - .12, -h, DECK), (length - .12, h, DECK), 2)
    m.box(length / 2 - .5, length / 2 + .5, -1.4, 1.4, 3.6, DECK - .45, STONE, "td")
    return m


def build(define, put):
    for i in range(6):
        (put if i else lambda n, q: define(n, span(), q))("vano", shift(SPAN * i))
    for i, x in enumerate((1, 2, 3, 5)):
        (put if i else lambda n, q: define(n, cylinders(), q))("apoyo", shift(SPAN * x))
    define("pilar", pier(), shift())
    put("pilar", shift(SOUTH))
    define("torre", tower(), shift(0, -2.3))
    turn = Matrix.Rotation(math.pi, 4, "Z")
    for q in (shift(SOUTH, -2.3), shift(0, -32.3) @ turn, shift(SOUTH, -32.3) @ turn):
        put("torre", q)
    define("abanico", fork(), shift(-51))
    define("viaducto", viaduct(), shift(END - .5))
    put("viaducto", shift(END + 52.5))
    # pasarelas: la de aguas arriba es la imagen especular de la de aguas abajo
    other = Matrix.Translation((0, UP, 0)) @ Matrix.Scale(-1, 4, (0, 1, 0))
    long, first = 10.25, True
    for start, stop, base in ((-32.8, 277.0, shift(0, DOWN)), (-41.0, 278.0, other)):
        n = round((stop - start) / long)
        k = (stop - start) / n / long
        for i in range(n):
            q = base @ shift(start + (stop - start) * i / n) @ Matrix.Diagonal((k, 1, 1, 1))
            define("pasarela", walkway(long), q) if first else put("pasarela", q)
            first = False
        for name, make, xs in (("mastil", single, SINGLES), ("gemelos", twin, (SOUTH,)), ("mastil_a", straddle, (MAST,))):
            for x in xs:
                put(name, base @ shift(x)) if name in made_once else define(name, make(), base @ shift(x))
                made_once.add(name)
    define("rellano", landing(6.4), shift(277.0, DOWN))
    put("rellano", Matrix.Translation((278.0, 0, 0)) @ other)
    put("rellano", Matrix.Translation((-32.8, DOWN, 0)) @ Matrix.Scale(-1, 4, (1, 0, 0)))
    for name in STAIRS:
        define(f"escalera_{name}", stair(name), lay(name))
    made_once.clear()


made_once = set()
