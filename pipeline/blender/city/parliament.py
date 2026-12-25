"""Palacio de Westminster (Charles Barry y A. W. N. Pugin, 1840-1870) y Westminster Hall (1097; portada y cubierta de 1393-1401).

Plantas de Overture y alturas de LiDAR donde no había andamios en 2022; vanos y proporciones contados sobre fotografías.
Marco común: X este y Y norte desde el punto de escena (200, 400); Z=0 en la rasante de New Palace Yard (4,5 m ODN).
"""
import math
import random

from mathutils import Matrix

import gothic as g
import kit as k
from kit import Hole
from mesh import Mesh
from parts import DARK, RUSTIC, STONE, WALL, Detail

O = (200, 400)
BAY = 4.9
F1, F2, F3, EAVES = 6.0, 12.1, 17.6, 18.7  # fajas entre pisos y arranque del antepecho


def P(x, z):
    """De la escena al marco local."""
    return x - O[0], O[1] - z


def along(a, b, u=0.0, v=0.0, sx=1.0, sz=1.0):
    """Fachada que va de `a` a `b` (escena), con el exterior a la derecha; `v` la adelanta."""
    (ax, ay), (bx, by) = P(*a), P(*b)
    return Matrix.Translation((ax, ay, 0)) @ Matrix.Rotation(math.atan2(by - ay, bx - ax), 4, "Z") @ Matrix.Translation((u, -v, 0)) @ Matrix.Diagonal((sx, 1, sz, 1))


def bay(oriel=False):
    """Vano corriente de tres pisos: ventana de cuatro luces con travesaño, faja tallada y antepecho calado."""
    m, w = Mesh(), BAY
    a, b = 1.0, w - 1.0
    y = -.55 if oriel else 0
    rows = ((1.5, 5.6, 3.7), (7.6, 11.7, 9.8), (13.7, 17.2, 15.5))
    if oriel:  # mirador en ochavo sobre el paño
        g.wall_with(m, 0, w, -2.5, EAVES, 0, [])
        f = Mesh()
        for (x0, x1, y0, y1, n) in ((.65, 1.25, 0, y, 1), (1.25, w - 1.25, y, y, 3), (w - 1.25, w - .65, y, 0, 1)):
            q = Mesh()
            length = math.hypot(x1 - x0, y1 - y0)
            holes = [(.12, length - .12, c, d) for c, d, _ in rows]
            g.wall_with(q, 0, length, -2.5, EAVES, 0, holes, .22)
            for c, d, t in rows:
                g.panes(q, .12, length - .12, c, d, 0, n, (t,), .22)
            for z in (F1, F2, F3):
                g.band(q, 0, length, z, z + 1.28, 0, n)
            f.add(q, Matrix.Translation((x0, y0, 0)) @ Matrix.Rotation(math.atan2(y1 - y0, x1 - x0), 4, "Z"))
        m.add(f)
    else:
        g.wall_with(m, 0, w, -2.5, EAVES, 0, [(a, b, c, d) for c, d, _ in rows])
        for c, d, t in rows:
            g.panes(m, a, b, c, d, 0, 4, (t,))
            g.frame(m, a - .14, b + .14, c - .14, d + .14, 0, .12, .07)
            g.strips(m, .5, a - .16, c - .1, d + .1, 0, 1)
            g.strips(m, b + .16, w - .5, c - .1, d + .1, 0, 1)
        for z in (F1, F2, F3):
            g.band(m, 0, w, z, z + 1.28, 0, 5)
    m.sweep([(.2, -2.5), (.2, .6), (.1, .8), (.1, 1.05), (0, 1.15)], [(0, y), (w, y)], STONE, caps=False)
    g.parapet(m, 0, w, EAVES + .1, y * .6, 3)
    m.face([(0, 0, EAVES + .15), (w, 0, EAVES + .15), (w, 2, EAVES + .15), (0, 2, EAVES + .15)], "plomo")
    return m


def pier():
    m = Mesh()
    g.buttress(m, 0, EAVES, .5, -.1, 7.2, (F1, F2, F3))
    return m


def corner():
    """Torrecilla de esquina de los frentes."""
    m = Mesh()
    g.turret(m, 0, 0, 1.45, (F1, F2, F3), 0, ((21.5, 25.6),), 7.5)
    return m


def plain(make):
    """Versión sin talla de un módulo, para los frentes que no se ven desde la calle."""
    before = Detail.far, Mesh.flat_blocks
    Detail.far = Mesh.flat_blocks = True
    out = make()
    Detail.far, Mesh.flat_blocks = before
    return out


def fronts(define, put):
    """Todos los frentes con los mismos módulos: (desde, hasta, vanos, miradores, escala vertical, a la vista)."""
    rows = [((265.4, 375), (261.5, 414.2), 8, False, 1, True), ((257.6, 417.9), (239.2, 415.3), 4, False, 1, True), ((317.4, 377), (276.9, 373.5), 8, False, 1, True),
            ((224.7, 512.3), (220.7, 552.5), 8, True, 1.06, True), ((219.6, 566.5), (216.4, 611.5), 9, True, 1.06, True),
            ((318.4, 377), (316.4, 404.4), 5, False, 1.3, False), ((335.1, 378.5), (318.4, 377), 3, True, 1.3, False), ((332.9, 405.8), (335.1, 378.5), 5, True, 1.3, False), ((316.4, 404.4), (332.9, 405.8), 3, False, 1.3, False),
            ((314.7, 480), (321.2, 407.6), 14, True, 1, False), ((308.6, 537), (314.7, 480), 11, True, 1, False), ((302.6, 612.4), (308.6, 537), 15, True, 1, False),
            ((309.7, 642.9), (312.3, 615), 5, True, 1.3, False), ((298.6, 641.9), (309.7, 642.9), 2, False, 1.3, False), ((312.3, 615), (301.3, 614), 2, False, 1.3, False), ((301.3, 614), (298.6, 641.9), 5, False, 1.3, False),
            ((234.8, 635.6), (298.6, 641.9), 13, True, 1, False)]
    made, corners = set(), []

    def add(name, make, matrix, near):
        name += "" if near else "_liso"
        if name in made:
            put(name, matrix)
        else:
            define(name, make() if near else plain(make), matrix)
        made.add(name)
    for a, b, n, oriels, sz, near in rows:
        step = math.hypot(b[0] - a[0], b[1] - a[1]) / n
        for i in range(n):
            wide = oriels and i % 2
            add("mirador" if wide else "vano", (lambda: bay(True)) if wide else bay, along(a, b, step * i, 0, step / BAY, sz), near)
        for i in range(1, n):
            add("estribo", pier, along(a, b, step * i, 0, 1, sz), near)
        for x, z in (a, b):
            if all(math.hypot(x - u, z - v) > 3 for u, v in corners):
                corners.append((x, z))
                add("esquina", corner, Matrix.Translation((*P(x, z), 0)) @ Matrix.Diagonal((1, 1, sz, 1)), near)


def arcade():
    """Galería baja del lado este de New Palace Yard."""
    m, w = Mesh(), BAY
    g.tracery(m, w / 2, 1.55, .9, 2.4, 1.1, 0, 0, w, 4.0, 4, (), .3)
    m.wall(0, w, -2.5, .9, 0, [], STONE, 2)
    g.parapet(m, 0, w, 4.0, 0, 3, .9)
    m.polygon([(w / 2 - .9, 4.7), (w / 2 + .9, 4.7), (w / 2, 6.3)], -.08, .1, STONE, True)
    g.crocket(m, w / 2, 0, 6.45, .16)
    m.box(-.3, .3, -.5, 0, -2.5, 3.6, STONE, "b")
    m.face([(0, .1, 4.3), (w, .1, 4.3), (w, 7, 4.9), (0, 7, 4.9)], "plomo")
    return m


def river_turret(x, y):
    m = Mesh()
    g.turret(m, x, y, 1.1, (F1, F2, F3, 24, 30), 36, (), 5.5, slits=False)
    return m


def bodies():
    """Cubiertas y cuerpos interiores: planta y altura medidas; sin detalle, porque no se ven desde la calle."""
    m = Mesh()

    def block(points, z1, mat=WALL):
        plan = [P(*q) for q in points]
        area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(plan, plan[1:] + plan[:1]))
        plan = plan if area > 0 else plan[::-1]
        n, inner = len(plan), []
        for i, (x, y) in enumerate(plan):  # metido 1 m tras las fachadas, que tienen fondo
            (ax, ay), (bx, by) = plan[i - 1], plan[(i + 1) % n]
            u, v = math.hypot(x - ax, y - ay), math.hypot(bx - x, by - y)
            inner.append((x + ((ax - x) / u + (bx - x) / v), y + ((ay - y) / u + (by - y) / v)))
        g.prism(m, inner, -2.5, z1, mat)

    def ridge(a, b, half, z0, z1, hips=(False, False)):
        g.roof(m, P(*a), P(*b), half, z0, z1, hips=hips)
    e = EAVES - .3
    # patio norte: ala este, ala sur, frente norte y pabellón
    block([(265.6, 372), (276.6, 373), (272.7, 418), (261.8, 417)], e)
    ridge((271, 373), (267, 418), 5.4, e, 23.6)
    block([(239.4, 415.6), (262, 418.6), (261, 427), (238.2, 424)], e)
    ridge((240.2, 420.2), (262, 423), 3.4, e, 22.5, (True, False))
    block([(276.9, 373.7), (317.5, 377.2), (316.8, 385), (276.2, 381.5)], e)
    ridge((276.5, 377.6), (317, 381), 3.8, e, 23)
    block([(318.5, 377.2), (335, 378.6), (332.8, 405.7), (316.6, 404.3)], 24)
    ridge((326.7, 378), (324.8, 405), 8, 24, 31, (True, True))
    # frente del río y alas que lo unen con el eje
    block([(321, 406), (302.7, 612), (284, 610.4), (302.3, 404.4)], e)
    ridge((317, 406), (298.7, 612), 4.6, e, 25)
    ridge((307, 405), (288.7, 611), 4.8, e, 25)
    block([(301.4, 614.2), (312.2, 615.1), (309.5, 642.7), (298.8, 641.7)], 24)
    ridge((306.8, 615), (304, 642), 5.2, 24, 31, (True, True))
    # espinazo central
    block([(262, 418), (279, 419.5), (262, 611), (245, 609.5)], e)
    ridge((270.5, 419), (253.5, 610), 8.2, e, 26)
    for z in (418, 470, 541):
        x = 270 - (z - 418) * .089
        block([(x, z - 4), (x + 38, z - .6), (x + 37.3, z + 7.4), (x - .7, z + 4)], e - 1)
        ridge((x, z), (x + 38, z + 3.4), 4, e - 1, 22.5)
    # ala sur y frente de Old Palace Yard
    block([(235, 635.4), (298.6, 641.6), (299.7, 630), (236, 624)], e)
    ridge((235.4, 629.7), (299, 636), 5.6, e, 24.5)
    top = EAVES * 1.06 - .3
    block([(224.9, 512.5), (216.7, 611.5), (229, 612.5), (237.5, 513.6)], top)
    ridge((231, 513), (222.8, 612), 6, top, 26)
    # patios bajos al este de Westminster Hall
    block([(238, 424), (252, 426), (243, 492), (228.5, 490)], 10)
    # dos torres del frente del río
    for x, z in ((310.4, 473.5), (304.2, 542.5)):
        q = [(x - 4.6, z - 5.4), (x + 5.2, z - 4.5), (x + 4.3, z + 5.4), (x - 5.6, z + 4.5)]
        block(q, 34, STONE)
        ridge((x + .2, z - 4.6), (x - .7, z + 4.6), 4.2, 34, 39, (True, True))
        for u, v in q:
            m.add(plain(lambda: river_turret(*P(u, v))))
    return m


def royal_porch():
    """Resalte de Old Palace Yard entre dos torrecillas. Composición estimada."""
    m, w = Mesh(), 14.0
    top = 24.5
    g.tracery(m, w / 2, 3.3, 9.4, 15.5, 3.4, 0, 0, w, 20.4, 6, (12.4,), .5)
    m.wall(0, w, -2.5, 9.4, 0, [(w / 2 - 2, w / 2 + 2, -2.5, 6)], STONE, 1.4)
    g.tracery(m, w / 2, 2, 0, 3.6, 2.4, 0, w / 2 - 2, w / 2 + 2, 6, 4, (), .9, door="roble")
    m.wall(0, w, 20.4, top, 0, [], STONE, 1.6)
    for z in (6.9, 20.6):
        g.band(m, 0, w, z, z + 1.4, 0, 12)
    for a, b in ((1.4, 3.3), (w - 3.3, w - 1.4)):
        for lo, hi in ((9, 13.6), (14.2, 20)):
            g.strips(m, a, b, lo, hi, 0, 3)
    g.strips(m, 1.5, w - 1.5, 22.3, top - .1, 0, 18)
    g.parapet(m, 0, w, top, 0, 7)
    for x, s in ((0, -1), (w, 1)):
        q = [(x, 0, -2.5), (x, 5, -2.5), (x, 5, top), (x, 0, top)]
        m.face(q if s < 0 else q[::-1], STONE)
        g.turret(m, x, 0, 1.6, (6.9, 13.6, 20.6), 0, ((26, 30.4),), 8.5)
    m.face([(0, 0, top), (w, 0, top), (w, 8, top), (0, 8, top)], "plomo")
    return m


def victoria(half=11.2):
    """Una cara de Victoria Tower (98,5 m), sin las torrecillas."""
    m, a = Mesh(), half - 2.6
    gate, z = 14.6, 0
    # arco real, faja de estatuas, dos órdenes de tres ventanas y galerías
    g.tracery(m, 0, 5.2, 0, 8.4, 5.4, 0, -a, a, gate, 8, (5.2,), 1.8, door=DARK)
    if not g.far():  # verja del Sovereign's Entrance
        for i in range(41):
            m.box(-5 + .25 * i - .025, -5 + .25 * i + .025, 1.5, 1.55, 0, 5.2, "hierro", "bd")
        for q in (.4, 4.6):
            m.box(-5.1, 5.1, 1.48, 1.56, q, q + .12, "hierro", "b")
    m.wall(-a, a, -2.5, 0, 0, [], STONE, 4)
    g.band(m, -a, a, gate, gate + 1.6, 0, 11)
    m.wall(-a, a, gate + 1.6, 22.4, 0, [], STONE, 1.6)
    g.strips(m, -a + .2, a - .2, gate + 2, 21, 0, 22, .14)
    pitch = 2 * a / 3
    for z0, spring, rise, top in ((22.4, 32.6, 2.7, 38.4), (47, 57, 2.9, 62.6)):
        g.band(m, -a, a, z0 - 1.5, z0, 0, 11)
        for i in range(3):
            c = -a + pitch * (i + .5)
            g.tracery(m, c, 1.75, z0, spring, rise, 0, c - pitch / 2, c + pitch / 2, top, 3, (z0 + 5.2,), .8)
            for s in (-1, 1):  # conopio y florón
                pts = [(c + s * 2.3, 0, spring + .3), (c + s * 1.4, -.16, spring + rise * .8), (c + s * .35, -.2, spring + rise + 1), (c, -.2, spring + rise + 2.5)]
                m.tube(pts, .13, STONE, 5)
                if not g.far():
                    for q in pts[1:3]:
                        g.crocket(m, *q, .24)
            g.crocket(m, c, -.2, spring + rise + 2.8, .4)
        g.band(m, -a, a, top, top + 1.5, 0, 11)
    for z0, z1 in ((39.9, 45.5), (64.1, 69.6)):  # galerías de luces estrechas
        n, w = 9, 2 * a / 9
        holes = [(-a + w * i + .42, -a + w * (i + 1) - .42, z0 + 1, z1 - .5) for i in range(n)]
        g.wall_with(m, -a, a, z0, z1, 0, holes, .5)
        for h in holes:
            m.face([(h[0], .5, h[2]), (h[1], .5, h[2]), (h[1], .5, h[3]), (h[0], .5, h[3])], DARK)
            if not g.far():
                g.light_head(m, h[0], h[1], h[3], .08, .05)
                g.frame(m, h[0] - .16, h[1] + .16, h[2] - .16, h[3] + .16, 0, .1, .1)
    g.band(m, -a, a, 69.6, 71.4, 0, 11)
    # antepecho calado de tres gabletes
    m.wall(-a, a, 71.4, 73.4, 0, [], STONE, 2)
    g.strips(m, -a + .1, a - .1, 71.6, 73.3, 0, 18, .1)
    for i in range(3):
        c = -a + pitch * (i + .5)
        for q, w, h in ((0, 1.1, 3.6), (-1.85, .7, 1.4), (1.85, .7, 1.4)):
            m.polygon([(c + q - w, 73.4), (c + q + w, 73.4), (c + q + w, 73.4 + h * .6), (c + q, 73.4 + h), (c + q - w, 73.4 + h * .6)], -.08, .3, STONE, True)
            if not g.far():
                g.frame(m, c + q - w * .6, c + q + w * .6, 73.5, 73.4 + h * .6, -.1, .09, .08)
        g.crocket(m, c, .1, 77.4, .35)
    for i in range(4):
        m.lathe([(.32, 71.4), (.28, 76), (.4, 76.1), (.02, 78.6)], (-a + pitch * i, -.1), STONE, 4, flat=True)
    # tejado de hierro con crestería dorada
    b = a - 1.2
    m.face([(-a, .8, 72), (a, .8, 72), (b, 2.6, 80.4), (-b, 2.6, 80.4)], g.IRON_ROOF)
    m.box(-b, b, 2.5, 2.7, 80.4, 81, g.GOLD, "b")
    if not g.far():
        for i in range(15):
            q = -b + 2 * b * (i + .5) / 15
            m.lathe([(.05, 81), (.05, 82), (.16, 82.2), (.01, 82.8)], (q, 2.6), g.GOLD, 4, flat=True)
    return m


def victoria_turret():
    m = Mesh()
    g.turret(m, 0, 0, 2.7, (7, 14.6, 20.9, 30, 38.4, 45.5, 54, 62.6, 69.6, 75), 0, ((78.6, 84), (85.4, 89.4)), 8.7, g.GOLD, slits=False)
    return m


def victoria_crown():
    """Linterna de hierro dorado y mástil con la bandera del Reino Unido, recogida como paño plano."""
    m = Mesh()
    m.box(-6.2, 6.2, -6.2, 6.2, 80.2, 80.5, g.IRON_ROOF, "d")
    for x in (-3, 3):
        for y in (-3, 3):
            m.lathe([(.28, 80.5), (.24, 85.2), (.4, 85.3), (.02, 88)], (x, y), g.GOLD, 6, flat=True)
            m.tube([(x, y, 84.6), (x * .55, y * .55, 88.5), (0, 0, 92.4)], .17, g.GOLD, 5)
    for z in (81.6, 84.6):
        m.sweep([(0, z), (.12, z + .1), (.12, z + .4), (0, z + .5)], [(-3, -3), (3, -3), (3, 3), (-3, 3)], g.GOLD, closed=True, caps=False)
    m.lathe([(.55, 80.4), (.36, 92.2), (.6, 92.6), (.6, 93.2), (.3, 93.6), (.16, 113.4), (.34, 113.7), (.34, 114.2), (.02, 114.6)], (0, 0), "hierro", 10)
    # bandera de 7,3 x 3,7 m, ondeando al este
    w, h, z, n = 7.3, 3.65, 109, 4 if g.far() else 14
    wave = lambda x: .35 * math.sin(x * 1.1) * min(1, x / 2)  # noqa: E731

    def cloth(points, mat, d):
        """Franja recta, partida para seguir la onda; `d` la separa del paño."""
        (ax, az), (bx, bz), t = points
        nx, nz = -(bz - az), bx - ax
        q = math.hypot(nx, nz)
        nx, nz = nx / q * t / 2, nz / q * t / 2
        for i in range(n):
            u, v = i / n, (i + 1) / n
            c = [(ax + (bx - ax) * s + r * nx, az + (bz - az) * s + r * nz) for s, r in ((u, -1), (v, -1), (v, 1), (u, 1))]
            c = [(min(w, max(0, a)), min(h, max(0, b))) for a, b in c]
            for side in (-1, 1):
                f = [(.2 + a, wave(a) - side * -d, z + b) for a, b in c]
                m.face(f if side < 0 else f[::-1], mat)
    cloth(((0, h / 2), (w, h / 2), h), "bandera_azul", .0)
    for a, b in (((0, 0), (w, h)), ((0, h), (w, 0))):
        cloth((a, b, h / 5), "bandera_blanca", .012)
        cloth((a, b, h / 15), "bandera_roja", .02)
    for t, mat, d in ((h / 3, "bandera_blanca", .028), (h / 5, "bandera_roja", .036)):
        cloth(((0, h / 2), (w, h / 2), t), mat, d)
        cloth(((w / 2, 0), (w / 2, h), t), mat, d)
    return m


def central():
    """Central Tower (91,4 m): ochavo con dos lancetas por cara, pináculos exentos, linterna abierta y aguja con cardinas."""
    m = Mesh()
    r, u = 8.6, 4.1
    g.octa(m, 0, 0, [(r + .5, 10), (r + .5, 25), (r, 25.6), (r, 26)])

    def lower(f, i):
        h = r * math.tan(math.pi / 8)
        for s in (-1, 1):
            c = s * h * .46
            g.tracery(f, c, 1.05, 27, 40.4, 1.5, 0, min(0, s * h), max(0, s * h), 42.8, 2, (30.6, 34.2, 37.6), .45)
        f.wall(-h, h, 26, 27, 0, [], STONE, 3)
        f.sweep([(0, 42.8), (.25, 43), (.3, 43.3), (.05, 43.5), (.05, 44.2), (-.3, 44.3)], [(-h, 0), (h, 0)], STONE, caps=False)
        for q in range(5):
            c = h * (q - 2) * .42
            f.box(c - .42, c + .42, -.05, .25, 44.2, 45.1, STONE, "d")
    g.around(m, 0, 0, r, lower)
    steps = [(r - .2, 44.2)]
    for q in range(9):  # tejado de piedra escalonado
        a, z = r - .4 - (r - .4 - u - .5) * (q + 1) / 9, 44.2 + 5 * (q + 1) / 9
        steps += [(a + .25, z), (a, z)]
    g.octa(m, 0, 0, steps)

    def upper(f, i):
        h = u * math.tan(math.pi / 8)
        c = g.pointed(0, h * .62, 58.2, 1.3, 4)
        f.wall(-h, h, 49.2, 60.4, 0, [(-h * .62, h * .62, 50.4, 59.5)], STONE, 3)
        for (ax, az), (bx, bz) in zip(c, c[1:]):
            f.face([(ax, 0, az), (bx, 0, bz), (bx, 0, 59.5), (ax, 0, 59.5)], STONE)
        for s in (-1, 1):
            q = [(s * h * .62, 0, 50.4), (s * h * .62, .5, 50.4), (s * h * .62, .5, 58.2), (s * h * .62, 0, 58.2)]
            f.face(q if s < 0 else q[::-1], STONE)
        g.bar(f, -.09, .09, .1, .35, 50.4, 59.4)
        for z in (52.8, 55.4):
            f.box(-h * .62, h * .62, .1, .35, z - .08, z + .08, STONE, "blr")
        f.sweep([(0, 60.4), (.2, 60.6), (.2, 60.9), (0, 61.1), (-.3, 61.9), (-.3, 63.6), (-.1, 63.8), (-.6, 64)], [(-h, 0), (h, 0)], STONE, caps=False)
    g.around(m, 0, 0, u, upper)
    line = [(2.9, 63.9), (2.35, 70), (2.5, 70.2), (2.5, 70.6), (2.2, 70.8), (1.45, 78), (1.6, 78.2), (1.6, 78.6), (1.35, 78.8), (.3, 87.6)]
    g.octa(m, 0, 0, line)
    g.octa(m, 0, 0, [(.3, 87.6), (.7, 88), (.7, 88.4), (.12, 88.7), (.1, 90), (.3, 90.2), (.3, 90.5), (.02, 91.4)], g.GOLD)
    if not g.far():
        for i in range(8):
            q = math.pi / 8 + i * math.pi / 4
            for n in range(22):
                z = 65 + n
                (r0, z0), (r1, z1) = next((a, b) for a, b in zip(line, line[1:]) if a[1] <= z <= b[1])
                rr = (r0 + (r1 - r0) * (z - z0) / (z1 - z0)) / g.C8 + .08
                g.crocket(m, rr * math.cos(q), rr * math.sin(q), z, .2)

    def needle(x, y, z0, z1, w):
        m.lathe([(w, z0), (w * .85, z1 - w * 7), (w * 1.3, z1 - w * 6.8), (w * 1.3, z1 - w * 6.4), (w * .9, z1 - w * 6.2), (.02, z1)], (x, y), STONE, 4, flat=True)
    for i in range(8):
        q = math.pi / 8 + i * math.pi / 4
        c, s = math.cos(q), math.sin(q)
        at = lambda d: (d * c, d * s)  # noqa: E731,B023
        g.octa(m, *at(r / g.C8), [(.75, 22), (.75, 40), (.62, 40.4), (.62, 45)])
        needle(*at(r / g.C8), 45, 50.5, .55)
        needle(*at(12.2), 20, 47, .62)
        m.tube([(*at(12.2), 36), (*at(11.2), 38.6), (*at(r / g.C8), 40)], .3, STONE, 4)
        m.tube([(*at(12.2), 25.5), (*at(r / g.C8), 29)], .4, STONE, 4)
        needle(*at(6.7), 46, 57.5, .42)
        needle(*at(5.6), 48, 64.5, .3)
        m.tube([(*at(5.6), 57), (*at(5.2), 58.8), (*at(u / g.C8), 59.6)], .17, STONE, 4)
        needle(*at(u / g.C8), 60.6, 66, .3)
    return m


def vent(m, x, y, r, z0, z1, spire):
    """Torre de ventilación ochavada, simplificada."""
    g.turret(m, x, y, r, tuple(z0 + (z1 - z0) * t for t in (0, .5)), 0, ((z1, z1 + r * 1.9),), spire, base=10, slits=False)


def palace(define, put):
    fronts(define, put)
    n, a, b = 8, (257.7, 378), (253.9, 416.6)
    step = math.hypot(b[0] - a[0], b[1] - a[1]) / n
    define("galeria", arcade(), along(a, b, 0, 0, step / BAY))
    for i in range(1, n):
        put("galeria", along(a, b, step * i, 0, step / BAY))
    define("cuerpos", bodies(), Matrix())


def towers(define, put):
    """Victoria Tower, resalte de Old Palace Yard, Central Tower y torres de ventilación."""
    define("resalte", royal_porch(), along((220.4, 552.9), (219.2, 566.8), 0, 3.4))
    turn = -math.radians(5.2)
    core = Matrix.Translation((*P(223.6, 624.6), 0)) @ Matrix.Rotation(turn, 4, "Z")
    face, corner_ = Matrix.Translation((0, -10.6, 0)), Matrix.Translation((9.1, -9.1, 0))
    quarter = [Matrix.Rotation(math.pi / 2 * i, 4, "Z") for i in range(4)]
    define("victoria", victoria(), core @ face)
    define("victoria_esquina", victoria_turret(), core @ corner_)
    for q in quarter[1:]:
        put("victoria", core @ q @ face)
        put("victoria_esquina", core @ q @ corner_)
    define("victoria_remate", victoria_crown(), core)
    define("central", central(), Matrix.Translation((*P(260, 499.5), 0)) @ Matrix.Rotation(turn, 4, "Z"))
    m = Mesh()
    vent(m, *P(268.6, 417.4), 4.4, 20, 28, 8.7)
    vent(m, *P(305, 400.5), 3.2, 18, 25, 8.4)
    vent(m, *P(249.5, 537), 3.4, 22, 32, 10)
    g.turret(m, *P(259.6, 416.6), 2.0, (F1, F2, F3), 0, ((22, 26),), 5.5)
    define("torres", m, Matrix())


# --- Westminster Hall, St Stephen's Porch y anexo de Pearson -----------------------------------------------

HALL_A, HALL_B = (211.0, 417.2), (200.3, 489.4)  # muro oeste, de norte a sur
WIDTH, LENGTH, HALL_EAVES, HALL_RIDGE = 24.4, 73.0, 12.6, 26.2


def hall_frame():
    """X de oeste a este sobre la portada norte e Y hacia el sur: fachada local con el exterior al norte."""
    ax, ay = P(*HALL_A)
    bx, by = P(*HALL_B)
    a = math.atan2(by - ay, bx - ax) + math.pi / 2
    # el exterior de la portada mira al norte: X local va de este a oeste
    return Matrix.Translation((ax, ay, 0)) @ Matrix.Rotation(a + math.pi, 4, "Z") @ Matrix.Translation((-WIDTH, 0, 0))


def battlement(m, path, z, closed=False, t=.35):
    """Almenas lisas de la portada medieval."""
    m.sweep([(0, z - .5), (.22, z - .28), (.22, z - .1), (.06, z), (.06, z + 1.1), (.12, z + 1.15), (.12, z + 1.25), (-t, z + 1.3), (-t, z)], path, WALL, closed=closed, caps=False)
    ends = path + path[:1] if closed else path
    for (ax, ay), (bx, by) in zip(ends, ends[1:]):
        length = math.hypot(bx - ax, by - ay)
        n = max(1, round(length / 2.3))
        f = Mesh()
        for i in range(n):
            c = length * (i + .5) / n
            f.box(c - .62, c + .62, -.08, t, z + 1.2, z + 2.0, WALL, "d")
            f.box(c - .68, c + .68, -.14, t + .06, z + 2.0, z + 2.12, STONE)
        m.add(f, Matrix.Translation((ax, ay, 0)) @ Matrix.Rotation(math.atan2(by - ay, bx - ax), 4, "Z"))


def niche(m, x, z, y, h=3.3):
    """Hornacina con peana y doselete, vacía."""
    m.box(x - .5, x + .5, y - .04, y, z, z + h * .72, DARK if g.far() else RUSTIC, "b")
    m.box(x - .58, x - .48, y - .16, y, z, z + h * .75, STONE, "b")
    m.box(x + .48, x + .58, y - .16, y, z, z + h * .75, STONE, "b")
    g.octa(m, x, y - .1, [(.05, z - .7), (.34, z - .3), (.5, z - .12), (.5, z)])
    g.octa(m, x, y - .1, [(.42, z + h * .7), (.58, z + h * .73), (.58, z + h * .86), (.34, z + h * .9), (.03, z + h * 1.14)])


def hall_window(m, x, z0, z1, y, w=1.5):
    """Ventana de dos luces con guardapolvo, en las torres de la portada."""
    spring = z1 - .55
    g.tracery(m, x, w / 2, z0, spring, .55, y, x - w / 2, x + w / 2, z1, 2, ((z0 + spring) / 2,), .4, WALL, False)
    for s in (-1, 1):
        m.tube([(x + s * (w / 2 + .3), y - .1, spring - .5), (x + s * (w / 2 + .25), y - .1, spring + .1), (x + s * w * .25, y - .12, z1 + .12), (x, y - .12, z1 + .22)], .1, STONE, 5)


def hall_front():
    """Portada norte: gablete con la gran ventana de nueve luces, porche y dos torres almenadas."""
    m, w = Mesh(), WIDTH
    c, tower = w / 2, 7.3
    a, b = tower - .3, w - tower + .3
    z0, spring, rise = 7.6, 14.2, 5.0
    # paño central: zócalo con porche, ventana y gablete
    door = 2.5
    m.wall(a, b, -2.8, 0, .9, [], STONE, 4)
    m.wall(a, b, 0, 7.6, .9, [(c - door, c + door, 0, 5.6)], WALL, 1.6)
    f = Mesh()
    g.tracery(f, c, door, 0, 2.6, 2.6, .9, c - door, c + door, 5.6, 5, (), 1.6, WALL, door="roble")
    m.add(f)
    g.band(m, a, b, 5.7, 7.5, .8, 12)
    for s in (-1, 1):
        niche(m, c + s * (door + .85), 1.6, .85, 2.4)
    g.tracery(m, c, 4.1, z0, spring, rise, 1.0, a, b, 19.6, 9, (z0 + 3.1,), .7, WALL)
    slope = (HALL_RIDGE + 1 - HALL_EAVES) / (w / 2)
    z = lambda x: HALL_RIDGE + 1 - abs(x - c) * slope  # noqa: E731
    m.face([(a, 1, 19.6), (b, 1, 19.6), (c + (HALL_RIDGE + 1 - 19.6) / slope, 1, 19.6), (c, 1, HALL_RIDGE + 1), (c - (HALL_RIDGE + 1 - 19.6) / slope, 1, 19.6)][2:], WALL)
    for s in (-1, 1):
        x1 = c + s * (HALL_RIDGE + 1 - 17) / slope
        q = [(x1, 17), (c, HALL_RIDGE + 1)]
        m.tube([(q[0][0], .95, q[0][1]), (c, .95, q[1][1])], .24, STONE, 5)
        for i in range(8):
            t = (i + .5) / 8
            px = x1 + (c - x1) * t
            m.box(px - .2, px + .2, .75, 1.15, z(px) + .1, z(px) + .75, STONE, "d")
            g.crocket(m, px, .95, z(px) + .95, .26)
    # gran pináculo del vértice
    g.octa(m, c, 1.2, [(1.25, 25.4), (1.25, 27.2), (1.4, 27.4), (1.4, 27.8), (1.05, 28), (1.05, 32.4)])
    if not g.far():
        g.around(m, c, 1.2, 1.05, lambda f, i: g.strips(f, -.38, .38, 28.2, 32.2, 0, 1))
        for px, py in g.octagon(c, 1.2, 1.25):
            m.lathe([(.12, 31.4), (.1, 33.2), (.16, 33.3), (.01, 34.6)], (px, py), STONE, 4, flat=True)
    g.spirelet(m, c, 1.2, 32.4, 7.4, 1.0, rows=7)
    # torres
    top = 19.8
    for i, x0 in enumerate((0, w - tower)):
        x1, mid = x0 + tower, x0 + tower / 2
        for lo, hi, hz0, hz1 in ((5.4, 12.9, 7.8, 10.9), (12.9, top, 14.6, 17.6)):
            m.wall(x0, x1, lo, hi, 0, [(mid - .75, mid + .75, hz0, hz1)], WALL, 1.6)
            hall_window(m, mid, hz0, hz1, 0)
        m.wall(x0, x1, -2.8, 5.4, 0, [], STONE, 1.6)
        g.strips(m, x0 + .1, x1 - .1, .8, 4.9, 0, 12, .12)
        for s in (-1, 1):
            niche(m, mid + s * 2.0, 8.0, 0)
        for x, s in ((x0, -1), (x1, 1)):
            f = Mesh()
            f.wall(-6.6 if s < 0 else 0, 0 if s < 0 else 6.6, -2.8, 5.4, 0, [], STONE, 2)
            f.wall(-6.6 if s < 0 else 0, 0 if s < 0 else 6.6, 5.4, top, 0, [], WALL, 1.6)
            q = -3.3 if s < 0 else 3.3
            if x in (0, w):
                hall_window(f, q, 7.8, 10.9, -.02)
            m.add(f, k.side(x, s < 0))
        path = [(x0, 6.6), (x0, 0), (x1, 0), (x1, 6.6)]
        for zz in (5.3, 12.8):
            m.sweep([(0, zz), (.16, zz + .06), (.2, zz + .2), (0, zz + .34)], path, STONE, caps=False)
        battlement(m, [(x0, 0), (x1, 0), (x1, 6.6), (x0, 6.6)], top, True)
        m.face([(x0, 6.6, -1), (x1, 6.6, -1), (x1, 6.6, top), (x0, 6.6, top)][::-1], WALL)
        m.face([(x0, 0, top + .3), (x1, 0, top + .3), (x1, 6.6, top + .3), (x0, 6.6, top + .3)], "plomo")
        # torreta de escalera en la esquina exterior trasera
        x = x0 + 1 if i == 0 else x1 - 1
        g.octa(m, x, 6, [(1.5, -2.8), (1.5, 22.6), (1.75, 22.9), (1.75, 24.2), (1.4, 24.3), (1.4, 23.5), (.01, 23.5)], WALL)
        for px, py in g.octagon(x, 6, 1.5):
            m.box(px - .34, px + .34, py - .34, py + .34, 24.1, 24.9, WALL, "d")
        for zz in (2.5, 6.5, 10.5, 14.5, 18):
            q = x - 1.51 if i == 0 else x + 1.51
            m.face([(q, 6.15, zz), (q, 5.85, zz), (q, 5.85, zz + 1.1), (q, 6.15, zz + 1.1)][::1 if i == 0 else -1], DARK)
    return m


def hall_body():
    """Nave: muros altos almenados, cubierta de pizarra y linterna de plomo."""
    m, w = Mesh(), WIDTH
    y0, y1 = 1.4, LENGTH
    for x, left in ((0, True), (w, False)):
        f = Mesh()
        a, b = (-y1, -y0) if left else (y0, y1)
        f.wall(a, b, -2.8, HALL_EAVES + .4, 0, [], WALL, 3)
        n = 12
        for i in range(n):
            c = a + (b - a) * (i + .5) / n
            f.box(c - 1.6, c + 1.6, -.1, .35, HALL_EAVES + .3, HALL_EAVES + 1.2, WALL, "d")
            f.box(c - 1.68, c + 1.68, -.16, .4, HALL_EAVES + 1.2, HALL_EAVES + 1.34, STONE)
        for i in range(6):  # óculos del claristorio, medio ocultos por el anexo
            c = a + (b - a) * (i + .5) / 6
            g.tracery(f, c, 1.1, 8.4, 9.6, 1.4, -.03, c - 1.1, c + 1.1, 11, 3, (), .3, WALL)
        f.sweep([(0, 11.5), (.14, 11.6), (.14, 11.8), (0, 11.9)], [(a, 0), (b, 0)], STONE, caps=False)
        m.add(f, k.side(x, left))
    c = w / 2
    m.face([(.3, y0, HALL_EAVES), (c, y0, HALL_RIDGE), (c, y1, HALL_RIDGE), (.3, y1, HALL_EAVES)][::-1], "pizarra")
    m.face([(w - .3, y0, HALL_EAVES), (c, y0, HALL_RIDGE), (c, y1, HALL_RIDGE), (w - .3, y1, HALL_EAVES)], "pizarra")
    m.tube([(c, y0, HALL_RIDGE), (c, y1, HALL_RIDGE)], .2, "plomo", 5)
    # linterna ochavada, en el tercio sur (LiDAR)
    y = 52
    g.octa(m, c, y, [(1.9, 23.5), (1.9, 28.6), (2.2, 28.8), (2.2, 29.2), (1.35, 29.6), (1.35, 32.8), (1.6, 33), (1.6, 33.3), (.9, 34), (.4, 35.2), (.05, 37.5)], "plomo")
    if not g.far():
        g.around(m, c, y, 1.9, lambda f, i: [f.box(-.6, .6, -.05, 0, 25.4 + .42 * q, 25.6 + .42 * q, "hierro", "b") for q in range(7)] and None)
        g.around(m, c, y, 1.35, lambda f, i: f.box(-.3, .3, -.03, 0, 30, 32.4, DARK, "bdtlr"))
        for px, py in g.octagon(c, y, 2.3):
            m.lathe([(.11, 28.6), (.09, 33), (.15, 33.1), (.01, 34.6)], (px, py), "plomo", 4, flat=True)
    return m


def annexe_bay(w):
    """Tramo del anexo de Pearson (1888): estribo escalonado con pináculo y dos ventanas geminadas por piso."""
    m = Mesh()
    lo, hi = -2.8, 6.6
    m.wall(0, w, lo, hi, 0, [(q - .85, q + .85, a, b) for q in (w * .3, w * .72) for a, b in ((-1.9, .1), (2.2, 5.1))], RUSTIC, 1.6)
    for q in (w * .3, w * .72):
        g.tracery(m, q, .85, -1.9, -.9, 1.0, 0, q - .85, q + .85, .1, 3, (), .5, RUSTIC)
        g.tracery(m, q, .85, 2.2, 3.9, 1.2, 0, q - .85, q + .85, 5.1, 2, (), .5, RUSTIC)
    m.sweep([(0, 1.1), (.14, 1.16), (.18, 1.3), (0, 1.5)], [(0, 0), (w, 0)], STONE, caps=False)
    m.sweep([(0, 6.0), (.2, 6.15), (.24, 6.35), (.05, 6.5), (.05, 7.3), (.12, 7.36), (.12, 7.5), (-.4, 7.6)], [(0, 0), (w, 0)], STONE, caps=False)
    m.face([(0, .3, 7.4), (w, .3, 7.4), (w, 9, 9.4), (0, 9, 9.4)], "plomo")
    # contrafuerte menor entre ventanas, con gablete
    c = w * .51
    m.box(c - .4, c + .4, -.75, 0, lo, 2.6, RUSTIC, "bd")
    m.polygon([(c - .48, 2.6), (c + .48, 2.6), (c, 3.9)], -.8, 0, STONE)
    # contrafuerte mayor
    for z0, z1, d in ((lo, 1.4, 2.6), (1.4, 5.2, 2.1), (5.2, 8.6, 1.5)):
        m.box(-.85, .85, -d, 0, z0, z1, RUSTIC, "bdt")
    for z, d0, d1 in ((1.4, 2.6, 2.1), (5.2, 2.1, 1.5)):
        m.face([(-.85, -d0, z), (.85, -d0, z), (.85, -d1, z + .9), (-.85, -d1, z + .9)], STONE)
    for y in (-1.55, .1):  # remate a dos aguas
        m.polygon([(-.95, 8.6), (.95, 8.6), (0, 10.2)], y, y + .12, STONE, True)
    for s in (-1, 1):
        q = [(s * .98, -1.6, 8.55), (0, -1.6, 10.25), (0, .3, 10.25), (s * .98, .3, 8.55)]
        m.face(q if s < 0 else q[::-1], STONE)
    g.spirelet(m, 0, -.7, 9.3, 4.4, .62, rows=4)
    # arbotante hacia el muro de la nave
    m.box(-.35, .35, 0, 9.5, 7.2, 8.6, RUSTIC, "db")
    m.face([(-.42, 0, 8.6), (.42, 0, 8.6), (.42, 9.5, 11.4), (-.42, 9.5, 11.4)], STONE)
    for s in (-1, 1):
        q = [(s * .4, 0, 8.6), (s * .4, 9.5, 8.6), (s * .4, 9.5, 11.4)]
        m.face(q if s > 0 else q[::-1], RUSTIC)
    return m


def north_wing(w=22.0, d=11.0):
    """Ala noroeste hacia New Palace Yard: ventanas de medio punto con guardapolvo."""
    m, rng = Mesh(), random.Random(1888)
    for matrix, length, n in ((Matrix(), w, 5), (k.side(w, False), d, 2)):
        f = Mesh()
        xs = [length * (i + .5) / n for i in range(n)]
        for lo, hi, a, b in ((-2.8, 3.4, .6, 2.0), (3.4, 9.2, 4.6, 6.8)):
            holes = [Hole(x, 1.7, a, b, .85) for x in xs]
            k.wall(f, 0, length, lo, hi, 0, holes, RUSTIC, .4)
            for h in holes:
                k.light(f, h, .3, rng, 2, 2, STONE)
                k.archivolt(f, h, 0, .2, .1, False, STONE, False)
        for z in (3.3, 8.6):
            k.string(f, [(0, 0), (length, 0)], z, .18, .3)
        f.sweep([(0, 9.2), (.12, 9.25), (.12, 10), (-.4, 10.1)], [(0, 0), (length, 0)], STONE, caps=False)
        m.add(f, matrix)
    m.face([(w, d, -2.8), (0, d, -2.8), (0, d, 9.6), (w, d, 9.6)], RUSTIC)
    m.face([(0, d, -2.8), (0, 0, -2.8), (0, 0, 9.6), (0, d, 9.6)], RUSTIC)
    g.roof(m, (0, d / 2), (w, d / 2), d / 2 - .3, 9.4, 11.8, "plomo", (True, True), False)
    return m


def stephen_front(w=16.0):
    """Frente oeste de St Stephen's Porch, entre las dos grandes torrecillas."""
    m, c = Mesh(), w / 2
    m.wall(0, w, -2.8, 7.4, 0, [(c - 1.9, c + 1.9, -2.8, 5.4)], STONE, 1.5)
    g.tracery(m, c, 1.9, 0, 3.2, 2.2, 0, c - 1.9, c + 1.9, 5.4, 4, (), 1.2, door="roble")
    m.wall(c - 1.9, c + 1.9, -2.8, 0, 0, [], STONE, 4)
    g.band(m, 0, w, 6.0, 7.4, 0, 14)
    g.tracery(m, c, 3.9, 7.4, 14.4, 4.4, 0, 0, w, 19.8, 9, (10.8,), .7)
    for a, b in ((2.2, 3.7), (w - 3.7, w - 2.2)):
        for lo, hi in ((7.7, 12), (12.6, 19.4)):
            g.strips(m, a, b, lo, hi, 0, 3)
    g.band(m, 0, w, 19.8, 21.2, 0, 14)
    g.parapet(m, 0, w, 21.2, 0, 8)
    m.polygon([(1.5, 21.2), (w - 1.5, 21.2), (c, 29.5)], .8, 1.1, STONE, True)
    for x in (0, w):
        g.turret(m, x, .3, 2.6, (6, 11.8, 17.2, 20.6), 0, ((23, 28), (29, 32)), 9.5)
    return m


def chapel_bay(w=5.6):
    """Vano alto del costado sur, con ventana apuntada."""
    m = Mesh()
    m.wall(0, w, -2.8, 7.4, 0, [], STONE, 1.6)
    g.strips(m, .5, w - .5, 1.4, 5.7, 0, 7)
    g.band(m, 0, w, 6.0, 7.4, 0, 5)
    g.tracery(m, w / 2, 1.75, 8.2, 14.2, 2.5, 0, 0, w, 19.8, 4, (11.2,), .5)
    m.wall(0, w, 7.4, 8.2, 0, [], STONE, 2)
    g.band(m, 0, w, 19.8, 21.2, 0, 5)
    g.parapet(m, 0, w, 21.2, 0, 3)
    g.buttress(m, 0, 21.2, .6, -.2, 8, (6, 12.4, 19.8))
    return m


def westminster_hall(define, put):
    frame = hall_frame()
    define("portada", hall_front(), frame)
    define("nave", hall_body(), frame)
    a, b, n = (197.6, 424.2), (189.6, 481.5), 5
    length = math.hypot(b[0] - a[0], b[1] - a[1])
    define("anexo", annexe_bay(length / n), along(a, b))
    for i in range(1, n):
        put("anexo", along(a, b, length / n * i))
    define("ala_norte", north_wing(), along((209.6, 412.6), (187.8, 409.4)))
    # St Stephen's: NO, SO, SE del cuerpo
    nw, sw = (193.4, 487.9), (191.0, 503.6)
    define("st_stephen", stephen_front(math.hypot(sw[0] - nw[0], sw[1] - nw[1])), along(nw, sw))
    se = (250.0, 513.0)
    n = 10
    step = math.hypot(se[0] - sw[0], se[1] - sw[1]) / n
    define("capilla", chapel_bay(), along(sw, se, step, 0, step / 5.6))
    for i in range(2, n):
        put("capilla", along(sw, se, step * i, 0, step / 5.6))
    ne = (252.4, 497.3)
    for i in range(n - 1):
        put("capilla", along(ne, nw, step * i, 0, step / 5.6))
    m = Mesh()
    g.prism(m, [P(*q) for q in ((194.6, 502.6), (249, 511.6), (251.2, 498.6), (196.8, 489.8))], -2.8, 20.8, STONE)
    mid = lambda p, q: ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)  # noqa: E731
    g.roof(m, P(*mid(nw, sw)), P(*mid(ne, se)), 7.4, 20.9, 29)
    # terraza baja junto al ala norte: planta de Overture; su cubierta queda 1,3 m sobre el patio (LiDAR)
    plan = [P(*q) for q in [(188.12, 405.4), (181.25, 404.39), (178.75, 421.52), (189.31, 423.05), (190.87, 412.42), (187.18, 411.88)]]
    area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(plan, plan[1:] + plan[:1]))
    plan = plan if area > 0 else plan[::-1]
    g.prism(m, plan, -2.8, 1, RUSTIC)
    m.sweep([(0, .6), (.14, .7), (.14, 1.3), (-.3, 1.3), (-.3, .9)], plan, STONE, closed=True, caps=False)
    define("st_stephen_cuerpo", m, Matrix())
