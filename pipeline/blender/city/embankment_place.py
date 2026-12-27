"""Embankment Place (Terry Farrell y Ove Arup, 1990) sobre los andenes de Charing Cross, con la cubierta de vías y el viaducto.

Marco de la estación: X de Villiers Street (0) a Hungerford Lane (69,8); Y del Strand (0) al río; Z en metros ODN.
Las piezas simétricas se dibujan respecto al eje de la bóveda (X = 42,8). Medido en el LiDAR: planta, torres, bóvedas (radios
de 20 y 22 m), hombros y terraza. Medido en la foto 18B.2 del London View Management Framework, con la posición publicada de la
cámara: aro, columnas, forjados, celosía, mirador, piñones y huecos. Estimado: testero hacia el Strand, frente a Villiers Street
por debajo de los árboles, portal de vías y la cara oculta de las torres.
"""
import math

from mathutils import Matrix

import kit
import parts as p
from hungerford import bar
from mesh import Mesh
from parts import DARK, GLASS, STONE, WALL, shift

AXIS, HALF = 42.8, 27.0
METAL, SLATE, COPPER, WHITE, BRICK, RAIL = "teja_hierro", "plomo", "verdin", "blanco", "ladrillo_rojo", "aluminio"
GROUND, TRACK, EAVE = 4.0, 12.6, 46.8
FRONT, BACK = (22.0, 30.3), (20.0, 41.3)  # radio y altura del centro de las dos bóvedas
FACE, STEP, END, NORTH = 163.5, 136.0, 151.0, 64.0  # testeros y arranque de las alas
FLOORS = (32.4, 36.4, 40.9, 45.2)
BAY = 3.7


def n_(near, far):
    return far if p.Detail.far else near


def arc(r, c, x0, x1, n):
    """Puntos (x, z) de una circunferencia de radio `r` y centro (0, c) entre dos abscisas."""
    a0, a1 = math.asin(x0 / r), math.asin(x1 / r)
    return [(r * math.sin(a0 + (a1 - a0) * i / n), c + r * math.cos(a0 + (a1 - a0) * i / n)) for i in range(n + 1)]


def vault(m, r, c, half, y0, y1):
    """Cubierta metálica engatillada, con dos franjas de lucernarios y la pasarela de mantenimiento."""
    n, bays = n_(24, 12), max(1, round((y1 - y0) / BAY))
    line = arc(r, c, -half, half, n)
    ys = [y0 + (y1 - y0) * i / bays for i in range(bays + 1)]
    m.grid([[(x, y, z) for x, z in line] for y in ys], SLATE)
    if p.Detail.far:
        return
    for y in ys:
        ribs = arc(r + .16, c, -half, half, n)
        m.grid([[(x, y - .09, z) for x, z in line], [(x, y - .09, z) for x, z in ribs], [(x, y + .09, z) for x, z in ribs], [(x, y + .09, z) for x, z in line]], SLATE, smooth=False)
    for side in (-1, 1):
        for a, b in ((.30, .47), (.62, .76)):
            lo, hi = ((r + .1) * math.sin(q) * side for q in (a, b))
            lo, hi = (lo, c + (r + .1) * math.cos(a)), (hi, c + (r + .1) * math.cos(b))
            for y, z in zip(ys, ys[1:]):
                quad = [(lo[0], y + .3, lo[1]), (hi[0], y + .3, hi[1]), (hi[0], z - .3, hi[1]), (lo[0], z - .3, lo[1])]
                m.face(quad if side < 0 else quad[::-1], "escaparate")
    for side in (-.6, .6):
        for h in (.55, 1.1):
            m.box(side - .03, side + .03, y0 + 1, y1 + 1.5, c + r + h - .03, c + r + h + .03, RAIL)
        for y in ys[1:]:
            m.box(side - .03, side + .03, y - .03, y + .03, c + r - .1, c + r + 1.1, RAIL, "d")
    m.box(-.65, .65, y0 + 1, y1 + 1.5, c + r + .05, c + r + .13, RAIL)


def rim(m, r, c, half, thick, y, deep):
    """Aro de piedra clara del testero, con un escalón interior. El exterior mira a +Y."""
    n = n_(32, 16)
    for r0, r1, y1 in ((r - thick, r + .25, y), (r - thick - .35, r - thick + .3, y - .7)):
        outer, inner = arc(r1, c, -half * r1 / r, half * r1 / r, n), arc(r0, c, -half * r0 / r, half * r0 / r, n)
        m.grid([[(x, y1, z) for x, z in inner], [(x, y1, z) for x, z in outer]], STONE, flip=True, smooth=False)
        m.grid([[(x, y1, z) for x, z in outer], [(x, y1 - deep, z) for x, z in outer]], STONE, flip=True)
        m.grid([[(x, y1 - deep, z) for x, z in inner], [(x, y1, z) for x, z in inner]], STONE, flip=True)
        for line, s in ((0, 1), (-1, -1)):
            q = [(*inner[line][:1], y1, inner[line][1]), (outer[line][0], y1, outer[line][1]), (outer[line][0], y1 - deep, outer[line][1]), (inner[line][0], y1 - deep, inner[line][1])]
            m.face(q if s > 0 else q[::-1], STONE)


def glazing(m, r, c, half, y, floor, floors, pitch=1.35):
    """Muro cortina tras el aro: paños oscuros, montantes y cantos de forjado."""
    top = lambda x: c + math.sqrt(max(0, r * r - x * x))  # noqa: E731
    n = max(4, round(2 * half / pitch / n_(1, 2)))
    xs = [-half + 2 * half * i / n for i in range(n + 1)]
    for a, b in zip(xs, xs[1:]):
        m.face([(b, y, floor), (a, y, floor), (a, y, top(a)), (b, y, top(b))], "escaparate")
        if not p.Detail.far:
            m.box(a - .05, a + .05, y, y + .16, floor, top(a) - .05, METAL, "btd")
    for z in floors:
        w = min(half, math.sqrt(max(0, r * r - max(0, z + .4 - c) ** 2)))
        m.box(-w, w, y, y + .24, z - .45, z + .35, METAL, "b")


def facade():
    """Testero al río: aro, dos columnas, celosía en V y mirador central."""
    m = Mesh()
    r, c = FRONT
    rim(m, r, c, 18.5, 2.7, FACE, 3.2)
    inner = r - 2.7
    glazing(m, inner + .1, c, 16.4, FACE - 2.6, 28.5, FLOORS)
    y = FACE - 1.3
    limit = lambda x: c + math.sqrt(max(0, inner * inner - x * x))  # noqa: E731
    for z in FLOORS:
        w = min(16.5, math.sqrt(max(0, inner ** 2 - max(0, z - c) ** 2)))
        for d in (-.42, .42):
            m.box(-w, w, y - .11, y + .11, z + d - .11, z + d + .11, STONE)
    for k in range(-5, 2):  # las V bajan 4,4 m de una a otra y suben a 30 grados
        for d in (0, .85):
            base, pts = 41.7 + 4.4 * k + d, []
            for i in range(166):
                x = i * .1
                z = base + .577 * x
                if 28.6 < z < limit(x) and x < 16.5:
                    pts.append((x, z))
            if len(pts) > 12:
                (x0, z0), (x1, z1) = pts[0], pts[-1]
                for s in (-1, 1):
                    bar(m, (s * x0, y + .2, z0), (s * x1, y + .2, z1), .24, .24, STONE)
    seg = n_(28, 12)
    for s in (-1, 1):
        at = (s * 18.2, FACE - 1.6)
        m.lathe([(1.95, 28.4), (1.95, 29), (1.75, 29.1), (1.72, 40.3), (1.95, 40.45), (1.95, 40.9)], at, STONE, seg)
        m.polygon([(at[0] - 2, 40.9), (at[0] + 2, 40.9), (at[0] + 2, 42.6 if s > 0 else 44.2), (at[0] - 2, 44.2 if s > 0 else 42.6)], FACE - 3.4, FACE + .1, STONE)
        m.face([(at[0] + 2, FACE + .1, 40.9), (at[0] - 2, FACE + .1, 40.9), (at[0] - 2, FACE + .1, 44.2 if s > 0 else 42.6), (at[0] + 2, FACE + .1, 42.6 if s > 0 else 44.2)], STONE)
    # mirador: antepecho calado, luna y banda de cobre
    a, b, y1 = 6.5, FACE - 2.4, FACE + 1.6
    ring = [(a, b), (a, y1), (-a, y1), (-a, b)]
    for (ax, ay), (bx, by) in zip(ring, ring[1:]):
        m.face([(ax, ay, 32), (bx, by, 32), (bx, by, 37), (ax, ay, 37)], "vidrio_claro")
        m.face([(ax, ay, 28.5), (bx, by, 28.5), (bx, by, 32), (ax, ay, 32)], "escaparate")
        size = math.hypot(bx - ax, by - ay)
        n = max(1, round(size / 1.45))
        for i in range(n + 1):
            x, y = ax + (bx - ax) * i / n, ay + (by - ay) * i / n
            m.box(x - .11, x + .11, y - .11, y + .11, 28.5, 37, WHITE, "td")
        for z in (28.9, 30.0, 31.1, 32.1):
            bar(m, (ax, ay, z), (bx, by, z), .2, .2, WHITE)
    m.sweep([(.05, 36.9), (.3, 37), (.45, 38.6), (.3, 38.7), (-.4, 38.75)], ring, COPPER, caps=False)
    m.face([(x, y, 38.7) for x, y in ring], COPPER)
    return m


def rear():
    """Testero alto, por encima de la bóveda delantera."""
    m = Mesh()
    rim(m, *BACK, 17.6, 2.4, STEP, 2.4)
    glazing(m, BACK[0] - 2.3, BACK[1], 15.4, STEP - 2, 46, (50.6, 54.8))
    return m


def strand():
    """Testero hacia el Strand, sobre la cubierta de vías: mismo aro y muro cortina (dibujo estimado)."""
    m = Mesh()
    rim(m, *BACK, 17.6, 2.4, 0, 2.4)
    glazing(m, BACK[0] - 2.3, BACK[1], 15.4, -2, 25, (28.4, 32.4, 36.4, 40.9, 45.2, 50.6, 54.8))
    for s in (-1, 1):
        a, b = sorted((s * 15.4, s * HALF))
        m.face([(b, -.4, 24), (a, -.4, 24), (a, -.4, 50.4), (b, -.4, 50.4)], WALL)
        for z0, z1 in ((28, 31.2), (32.4, 35.6), (36.8, 40), (42.6, 44.6)):
            m.box(a + 1.6, b - 1.6, -.4, -.3, z0, z1, "escaparate", "b")
            for i in range(1, 6):
                x = a + 1.6 + (b - a - 3.2) * i / 6
                m.box(x - .08, x + .08, -.4, -.22, z0, z1, STONE, "btd")
        m.box(a, b, -.5, .1, 46.6, 47, STONE)
    return m


def slot(m, x0, x1, z0, z1, y=0.0, cols=2, rows=4):
    """Hueco alto y estrecho con carpintería metálica."""
    m.reveal((x0, x1, z0, z1), y, .35, WALL)
    m.face([(x0, y + .35, z0), (x1, y + .35, z0), (x1, y + .35, z1), (x0, y + .35, z1)], "escaparate")
    if p.Detail.far:
        return
    for i in range(1, cols):
        x = x0 + (x1 - x0) * i / cols
        m.box(x - .05, x + .05, y + .2, y + .36, z0, z1, METAL, "btd")
    for i in range(1, rows):
        z = z0 + (z1 - z0) * i / rows
        m.box(x0, x1, y + .22, y + .36, z - .14, z + .14, METAL, "blr")


def joints(m, w, z0, z1, y=0.0):
    """Juntas horizontales marcadas del aplacado de granito."""
    if not p.Detail.far:
        for z in range(math.ceil(z0), math.floor(z1), 2):
            m.box(0, w, y - .03, y + .01, z, z + .1, STONE, "b")


def side_bay(low):
    """Vano lateral de granito: ventana alta, ventana cuadrada y ático de chapa. `low` es la cota donde empieza."""
    m = Mesh()
    tall, square = (1.05, 2.65, 29.4, 38.6), (1.05, 2.65, 42.6, 44.3)
    m.wall(0, BAY, low, EAVE, 0, [tall, square], WALL, n_(2.4, 20))
    slot(m, *tall, cols=2, rows=3)
    slot(m, *square, cols=2, rows=1)
    m.sweep([(0, EAVE - .7), (.12, EAVE - .6), (.12, EAVE - .1), (.25, EAVE), (-.7, EAVE + .02)], [(0, 0), (BAY, 0)], STONE, caps=False)
    m.box(0, BAY, .7, 1, EAVE, 50.4, METAL, "bdlr")
    m.face([(.5, .68, 47.5), (BAY - .5, .68, 47.5), (BAY - .5, .68, 49.5), (.5, .68, 49.5)], "escaparate")
    m.polygon([(0, EAVE), (.3, EAVE), (.3, 50.9), (0, 50.9)], .2, .7, SLATE)
    m.box(0, BAY, .5, 10.5, 50.3, 50.5, SLATE, "bdlr")
    joints(m, BAY, max(low, 14), 46)
    return m


def base_bay():
    """Vano del zócalo del viaducto, con arco ciego de ladrillo."""
    m = Mesh()
    arch = kit.Hole(BAY / 2, 2.6, GROUND, 8, 1.3)
    kit.wall(m, 0, BAY, GROUND, TRACK + .6, 0, [arch], BRICK, .5, BRICK, 3)
    m.face([(x, .5, z) for x, z in [(BAY / 2 - 1.3, GROUND), (BAY / 2 + 1.3, GROUND), *reversed(arch.curve)]], DARK)
    m.box(0, BAY, -.12, .1, TRACK, TRACK + .6, STONE, "bd")
    return m


def wing():
    """Ala delantera (mitad de X positivas): piñón de granito con óculo, paño metálico y costado con ventanas."""
    m = Mesh()
    y, top = FACE, 41.5
    eye = [(23.4 + .75 * math.cos(2 * math.pi * i / 16), 44.7 + .75 * math.sin(2 * math.pi * i / 16)) for i in range(16)]
    back = lambda x0, x1, z0, z1, mat, d=0: m.face([(x1, y - d, z0), (x0, y - d, z0), (x0, y - d, z1), (x1, y - d, z1)], mat)  # noqa: E731
    back(24.4, HALF, 28.4, 40.4, WALL)
    back(19.6, HALF, 40.4, 42.8, WALL)
    m.face([(HALF, y, 42.8), (17.9, y, 42.8), (22.4, y, EAVE), (HALF, y, EAVE)], WALL)
    m.face([(x, y + .02, z) for x, z in eye][::-1], DARK)
    if not p.Detail.far:
        m.grid([[(x, y + .02, z) for x, z in eye], [(23.4 + (x - 23.4) * 1.25, y + .06, 44.7 + (z - 44.7) * 1.25) for x, z in eye]], STONE, close=True, flip=True, smooth=False)
        for z in range(30, 46, 2):
            m.box(24.4 if z < 40 else 19.8 if z < 43 else 20.4, HALF, y - .01, y + .03, z, z + .1, STONE, "b")
    # remate del piñón y cubierta tras él
    for (ax, az), (bx, bz) in (((HALF, EAVE), (22.4, EAVE)), ((22.4, EAVE), (17.9, 42.8))):
        m.face([(ax, y + .1, az), (bx, y + .1, bz), (bx, y - .9, bz), (ax, y - .9, az)], STONE)
        m.face([(ax, y - .9, az), (bx, y - .9, bz), (bx, y - .9, top), (ax, y - .9, top)], WALL)
        m.face([(ax, y + .1, az), (ax, y + .1, az - .4), (bx, y + .1, bz - .4), (bx, y + .1, bz)], STONE)
    m.face([(17, END, top), (HALF, END, top), (HALF, y, top), (17, y, top)], SLATE)
    # paño metálico entre la columna y el granito
    m.face([(24.4, y - 1.2, 28.4), (19.4, y - 1.2, 28.4), (19.4, y - 1.2, 40.4), (24.4, y - 1.2, 40.4)], "escaparate")
    m.face([(24.4, y, 28.4), (24.4, y - 1.2, 28.4), (24.4, y - 1.2, 40.4), (24.4, y, 40.4)], WALL)
    m.face([(24.4, y, 40.4), (24.4, y - 1.2, 40.4), (19.4, y - 1.2, 40.4), (19.4, y, 40.4)], WALL)
    for x in (20.3, 21.3, 22.3, 23.3, 24.2):
        m.box(x - .14, x + .14, y - 1.2, y - .85, 28.4, 40.4, METAL, "btd")
    for z in (*FLOORS[:3], 30.2, 34.4, 38.6):
        m.box(19.4, 24.4, y - 1.2, y - .98, z - .3, z + .3, METAL, "b")
    # costado: +X
    side, w = Mesh(), FACE - END
    holes = [(1.2, 2.7, 29.6, 38.4), (5.6, 7.1, 29.6, 38.4), (8.8, 10.3, 29.6, 38.4), (1.2, 2.7, 42.6, 44.3), (5.6, 7.1, 42.6, 44.3), (8.8, 10.3, 42.6, 44.3)]
    side.wall(0, w, 13.2, EAVE, 0, holes, WALL, n_(2.4, 20))
    for i, h in enumerate(holes):
        slot(side, *h, cols=2, rows=6 if i % 3 == 0 else 3 if i < 3 else 1)
    side.sweep([(0, EAVE - .4), (.1, EAVE - .4), (.1, EAVE), (-.9, EAVE)], [(0, 0), (w, 0)], STONE, caps=False)
    joints(side, w, 14, 46)
    side.face([(w, .9, top), (0, .9, top), (0, .9, EAVE), (w, .9, EAVE)], WALL)
    m.add(side, Matrix.Translation((HALF, END, 0)) @ Matrix.Rotation(math.pi / 2, 4, "Z"))
    return m


def tower(front):
    """Torre de comunicaciones (mitad de X positivas): bloque de granito que baja en cuña hacia la bóveda, ranura y mirador de cobre."""
    m = Mesh()
    top, inner, foot, y0, y1 = (54.0, 23.2, (12.8, 46.8), 137.2, 150.6) if front else (63.3, 27.0, (14.8, 55.0), 78.2, 92.4)
    out, mid = 31.5, (y0 + y1) / 2
    low = 40.0 if front else 49.0
    shape = [(HALF - .2, low), (out, low), (out, top), (inner, top), foot, (foot[0], low)] if front else [(inner - .2, low), (out, low), (out, top), (inner, top), foot, (foot[0], low)]
    m.face([(x, y0, z) for x, z in shape], WALL)
    m.face([(x, y1, z) for x, z in shape[::-1]], WALL)
    for y in (y0, y1):  # pie de la torre, por fuera del muro lateral
        q = [(HALF - .5, y, GROUND), (out, y, GROUND), (out, y, low), (HALF - .5, y, low)]
        m.face(q if y == y0 else q[::-1], WALL)
    (x0, z0), (x1, z1) = (inner, top), foot
    m.face([(out, y0, top), (out, y1, top), (inner, y1, top), (inner, y0, top)], SLATE)
    m.face([(x0, y0, z0), (x0, y1, z0), (x1, y1, z1), (x1, y0, z1)], STONE)
    m.face([(x1, y0, z1), (x1, y1, z1), (x1, y1, low), (x1, y0, low)], WALL)
    if not p.Detail.far:
        for y, a, b in ((y0, y0 - .03, y0 + .01), (y1, y1 - .01, y1 + .03)):
            for z in range(16, int(top), 2):
                lo = HALF if z < low else max(foot[0], inner - (top - z) * (inner - foot[0]) / (top - foot[1])) if z > foot[1] else foot[0]
                m.box(lo, out + .02, a, b, z, z + .1, STONE)
    # coronación curva de cobre
    span = out + .5 - inner - .3
    rows = [[(out + .5 - span * i / 10, y, top + .3 + span * .8 * (math.cos(.42 - .75 * i / 10) - math.cos(.42))) for i in range(11)] for y in (y0 + 1, y1 - 1)]
    m.grid(rows, COPPER, flip=True)
    m.grid([[(x, y, z - .35) for x, y, z in q] for q in rows], COPPER)
    for q, s in zip(rows, (1, -1)):
        for a, b in zip(q, q[1:]):
            quad = [a, b, (b[0], b[1], b[2] - .35), (a[0], a[1], a[2] - .35)]
            m.face(quad[::-1] if s > 0 else quad, COPPER)
    for y in (y0 + 1.6, y1 - 1.6):
        m.box(inner + 1, out - 1, y - .15, y + .15, top, top + .9, METAL, "d")
    # costado con la ranura central
    side, w = Mesh(), y1 - y0
    a, b = w / 2 - 1.8, w / 2 + 1.8
    side.wall(0, w, GROUND, top, 0, [(a, b, 8, top - 6.4)], WALL, n_(2.6, 24))
    side.reveal((a, b, 8, top - 6.4), 0, 1.4, WALL)
    side.face([(a, 1.4, 8), (b, 1.4, 8), (b, 1.4, top - 6.4), (a, 1.4, top - 6.4)], "escaparate")
    for z in range(10, int(top - 7), 2):
        side.box(a, b, 1.15, 1.42, z - .25, z + .25, METAL, "blr")
    side.box((a + b) / 2 - .25, (a + b) / 2 + .25, .5, 1.42, 8, top - 8, METAL, "btd")
    joints(side, a, 14, top)
    for z in range(14, int(top), 2):
        if not p.Detail.far:
            side.box(b, w, -.03, .01, z, z + .1, STONE, "b")
    a, b = w / 2 - 2.8, w / 2 + 2.8
    plan = [(a, 0), (a + .5, -3), (b - .5, -3), (b, 0)]
    if front:  # mirador entre dos bandas de cobre
        side.sweep([(-2.6, top - 7.6), (-.3, top - 6.2), (.1, top - 6.1), (.1, top - 5), (0, top - 4.9)], plan, COPPER, caps=False)
        side.sweep([(0, top - 4.9), (0, top - 1.7)], plan, "escaparate", caps=False)
        side.sweep([(0, top - 1.7), (.15, top - 1.65), (.15, top - .5), (.5, top - .3), (.5, top - .1), (-2.5, top + .1)], plan, COPPER, caps=False)
        for x in [a + .5 + (b - a - 1) * i / 4 for i in range(5)]:
            side.box(x - .08, x + .08, -3.1, -2.95, top - 4.9, top - 1.7, METAL, "btd")
    else:  # lamas verticales de cobre
        side.sweep([(-2.6, top - 8.2), (-.4, top - 7), (0, top - 6.9), (0, top - .4)], plan, "escaparate", caps=False)
        for i in range(6):
            x = a + .5 + (b - a - 1) * i / 5
            side.polygon([(x - .16, top - 7), (x + .16, top - 7), (x + .16, top + .5), (x - .16, top + .5)], -3.7, -2.9, COPPER)
        for z in (top - 7, top - .5):
            side.sweep([(0, z), (.55, z), (.55, z + .35), (-2.5, z + .4)], plan, COPPER, caps=False)
    m.add(side, Matrix.Translation((out, y0, 0)) @ Matrix.Rotation(math.pi / 2, 4, "Z"))
    return m


def shoulders():
    """Azoteas a los lados de las bóvedas, equipos de la azotea y cierres."""
    m = Mesh()
    for s in (-1, 1):
        for x0, x1, y0, y1, z in ((16.8, HALF, STEP, END, 46.4),):
            a, b = sorted((s * x0, s * x1))
            m.box(a, b, y0, y1, 41, z, SLATE, "d")
            m.face([(b, y1, 28), (a, y1, 28), (a, y1, 46.4), (b, y1, 46.4)], WALL)
        a, b = sorted((s * 15.6, s * (HALF - .7)))
        m.face([(b, STEP, 40), (a, STEP, 40), (a, STEP, 50.4), (b, STEP, 50.4)], WALL)
    # equipos: solo en el lado de Hungerford Lane, y uno menor
    for x0, x1, y0, y1, z0, z1 in ((12.6, 19.6, 104.5, 127, 50, 62.2),):
        m.box(x0, x1, y0, y1, z0, z1, METAL, "d")
        if not p.Detail.far:
            for i in range(5):
                y = y0 + 1 + (y1 - y0 - 2) * i / 4
                m.box(x1, x1 + .35, y - .25, y + .25, z0, z1 + .3, RAIL, "ld")
            for z in range(51, 62):
                m.box(x1, x1 + .12, y0, y1, z + .3, z + .5, SLATE, "l")
        m.box(x0 + 1.5, x0 + 3, y0 + 2, y0 + 3.5, z1, z1 + 1.6, METAL, "d")
    return m


def terrace():
    """Terraza sobre las vías, portal del viaducto y marquesina hacia el puente."""
    m = Mesh()
    deck, sunk = 28.5, 23.6
    for a, b, y0, y1, z in ((-HALF, HALF, END, 170, deck), (-HALF, -10.5, 170, 177, deck), (10.5, HALF, 170, 177, deck), (-10.5, 10.5, 170, 177, sunk)):
        m.face([(a, y0, z), (b, y0, z), (b, y1, z), (a, y1, z)], SLATE)
    front = Mesh()  # de izquierda a derecha visto desde el río
    for a, b, y, z, n in ((0, 16.5, 0, deck, 4), (16.5, 37.5, 0, sunk, 5), (37.5, 54, 0, deck, 4)):
        w = (b - a) / n
        holes = [(a + w * i + w / 2 - .8 + d, a + w * i + w / 2 - .1 + d, 21.2, z - 1.7) for i in range(n) for d in (0, .95)]
        front.wall(a, b, 19.4, z, y, holes, WALL, n_(2.4, 20))
        for h in holes:
            slot(front, *h, cols=1, rows=2)
        front.sweep([(0, z - .5), (.14, z - .45), (.14, z), (.14, z + 1), (-.25, z + 1), (-.25, z)], [(a, y), (b, y)], STONE)
    for x, s in ((16.5, 1), (37.5, -1)):
        q = [(x, 0, sunk), (x, 7, sunk), (x, 7, deck + 1), (x, 0, deck + 1)]
        front.face(q if s > 0 else q[::-1], WALL)
    front.face([(16.5, 7, sunk), (37.5, 7, sunk), (37.5, 7, deck), (16.5, 7, deck)], WALL)
    front.sweep([(.1, deck - .4), (.1, deck + 1), (-.25, deck + 1), (-.25, deck)], [(16.5, 7), (37.5, 7)], STONE)
    m.add(front, Matrix.Translation((HALF, 177, 0)) @ Matrix.Rotation(math.pi, 4, "Z"))
    # marquesina y portal de vías
    m.box(-HALF, HALF, 150, 183.4, 18.9, 19.5, SLATE)
    m.box(-HALF, HALF, 183.1, 183.5, 18.2, 19.7, STONE)
    for i in range(8):
        x = -HALF + .6 + (2 * HALF - 1.2) * i / 7
        m.box(x - .45, x + .45, 181.9, 183.2, TRACK, 18.9, STONE, "td")
    m.face([(HALF, 165, TRACK), (-HALF, 165, TRACK), (-HALF, 165, 18.9), (HALF, 165, 18.9)], DARK)
    m.face([(-HALF, 150, TRACK), (HALF, 150, TRACK), (HALF, 192, TRACK), (-HALF, 178, TRACK)], "granito")
    for s in (-1, 1):  # costados: abiertos sobre el zócalo
        q = [(s * HALF, END, TRACK), (s * HALF, 177, TRACK), (s * HALF, 177, deck), (s * HALF, END, deck)]
        m.face(q if s > 0 else q[::-1], WALL)
        a, b = sorted((s * (HALF - .4), s * HALF))
        m.box(a, b, 177, 183.4, TRACK, TRACK + 1.3, WALL, "d")
        m.box(a - .02, b + .02, END, 177, deck, deck + 1, STONE, "d")
    base = Mesh()
    n = 12
    w = 2 * HALF / n
    for i in range(n):
        base.add(base_bay(), shift(w * i) @ Matrix.Scale(w / BAY, 4, (1, 0, 0)))
    m.add(base, Matrix.Translation((HALF, 183.2, 0)) @ Matrix.Rotation(math.pi, 4, "Z"))
    return m


def prow():
    """Cuerpo bajo de la esquina de Villiers Street y Embankment Place, con la proa acristalada. X del marco de la estación."""
    m = Mesh()
    x0, x1, y0, y1, top = 1.2, 15.8, 152.4, 181, 27.4
    m.face([(x0, y0, top), (x1, y0, top), (x1, y1, top), (x0, y1, top)], SLATE)
    street = Mesh()  # hacia Villiers Street
    wide = (y1 - y0) / 6
    for i in range(6):
        a = wide * i
        holes = [(a + 1.0, a + 2.1, 20.4, 26), (a + 2.7, a + 3.8, 20.4, 26), (a + .9, a + wide - .9, 13.2, 17.6)]
        shop = (a + .7, a + wide - .7, 5.6, 10.2)
        street.wall(a, a + wide, GROUND, top, 0, [*holes, shop], WALL, n_(2.4, 20))
        for h in holes:
            slot(street, *h, cols=1 if h[2] > 20 else 3, rows=2)
        slot(street, *shop, cols=3, rows=2)
    for z in (11.2, 18.8, 26.9):
        street.sweep([(0, z), (.16, z + .08), (.16, z + .45), (0, z + .5)], [(0, 0), (y1 - y0, 0)], STONE, caps=False)
    joints(street, y1 - y0, 12, 26)
    m.add(street, Matrix.Translation((x0, y1, 0)) @ Matrix.Rotation(-math.pi / 2, 4, "Z"))
    m.face([(x1, y1, GROUND), (x0, y1, GROUND), (x0, y1, top), (x1, y1, top)], WALL)
    m.face([(x0, y0, GROUND), (x1, y0, GROUND), (x1, y0, top), (x0, y0, top)], WALL)
    m.sweep([(.1, top - .5), (.1, top + .9), (-.25, top + .9), (-.25, top)], [(x0, y1), (x0, y0), (x1, y0)], STONE)
    # proa: dos plantas de luna curva con balcón, sobre un fuste
    c, r, k = (8.6, 180.6), 7.0, n_(14, 8)
    def bow(rad):  # noqa: E306
        return [(c[0] + rad * math.cos(math.pi * i / k), c[1] + rad * math.sin(math.pi * i / k)) for i in range(k + 1)]
    line = bow(r)
    m.sweep([(-3.6, GROUND), (-3.6, 17.2), (-.4, 19.4), (.3, 19.6), (.3, 20.4), (-.1, 20.4)], line, WALL, caps=False)
    m.sweep([(-3.45, 5.4), (-3.45, 9.6)], line, "escaparate", caps=False)
    m.sweep([(-3.6, 9.6), (-3.2, 9.7), (-3.2, 10.3), (-3.6, 10.4)], line, STONE, caps=False)
    for x, y in bow(r - 3.45)[::2]:
        m.box(x - .22, x + .22, y - .22, y + .22, GROUND, 9.7, STONE, "td")
    for z0, z1 in ((11.6, 13.4), (14.4, 16.2)):
        for i in range(1, k, 2):
            q = bow(r - 3.53)[i:i + 2]
            m.face([(*q[0], z0), (*q[1], z0), (*q[1], z1), (*q[0], z1)], "escaparate")
    m.sweep([(-.6, 20.4), (-.6, 23.6)], line, "vidrio_claro", caps=False)
    m.sweep([(-.6, 23.6), (.5, 23.8), (.5, 24.3), (-.4, 24.4)], line, STONE, caps=False)
    m.sweep([(-.4, 24.4), (-.4, 27.5)], line, "vidrio_claro", caps=False)
    m.sweep([(-.4, 27.5), (.8, 27.7), (.8, 28.0), (-6.8, 29.6)], line, "panel_gris", caps=False)
    m.sweep([(-2.6, 20.4), (-2.6, 27.5)], line, DARK, caps=False)
    for z0, z1, d in ((20.4, 23.6, -.6), (24.4, 27.5, -.4)):
        for x, y in bow(r + d + .05):
            m.box(x - .09, x + .09, y - .09, y + .09, z0, z1, METAL, "td")
    if not p.Detail.far:
        for i in range(k * 3 + 1):
            t = math.pi * i / k / 3
            x, y = c[0] + (r + .2) * math.cos(t), c[1] + (r + .2) * math.sin(t)
            m.box(x - .07, x + .07, y - .07, y + .07, 20.4, 21.5, WHITE, "td")
    m.sweep([(.1, 21.4), (.32, 21.4), (.32, 21.6), (.1, 21.6)], line, WHITE, caps=False)
    return m


def range_bay():
    """Vano del frente a Villiers Street: soportal con tiendas, tres plantas de granito y ático retranqueado (dibujo estimado)."""
    m, w = Mesh(), 4.25
    shop = (.5, w - .5, 5, 10.4)
    holes = [(a, b, z0, z1) for z0, z1 in ((12.9, 15.4), (17.2, 19.7), (21.5, 24)) for a, b in ((.75, 1.95), (2.3, 3.5))]
    m.wall(0, w, GROUND, 27.6, 0, [shop, *holes], WALL, n_(2.4, 20))
    slot(m, *shop, cols=3, rows=2)
    for h in holes:
        slot(m, *h, cols=1, rows=2)
    for z in (11.1, 25.6):
        m.sweep([(0, z), (.18, z + .1), (.18, z + .5), (0, z + .55)], [(0, 0), (w, 0)], STONE, caps=False)
    m.sweep([(0, 27.2), (.2, 27.3), (.2, 27.6), (.05, 27.6), (.05, 28.6), (-.3, 28.6), (-.3, 28.2)], [(0, 0), (w, 0)], STONE, caps=False)
    m.box(0, w, .1, 13.4, 28, 28.2, SLATE, "bdlr")
    joints(m, w, 12, 25)
    return m


def shed():
    """Cubierta de los andenes: dientes acristalados a lo largo de las vías entre muros de ladrillo."""
    m, n = Mesh(), 8
    x0, x1, y0, y1 = 17.4, 69.8, 16.8, NORTH - 2
    w = (x1 - x0) / n
    for i in range(n):
        a = x0 + w * i
        c, b = a + w / 2, a + w
        m.face([(a, y0, 24.7), (c, y0, 26.1), (c, y1, 26.1), (a, y1, 24.7)][::-1], "escaparate")
        m.face([(c, y0, 26.1), (b, y0, 24.7), (b, y1, 24.7), (c, y1, 26.1)][::-1], SLATE)
        if not p.Detail.far:
            for k in range(1, 12):
                y = y0 + (y1 - y0) * k / 12
                bar(m, (a, y, 24.75), (c, y, 26.15), .12, .1, RAIL)
        m.box(a - .2, a + .2, y0, y1, 24.5, 24.9, SLATE, "fbd")
        m.face([(b, y1, 24.7), (a, y1, 24.7), (c, y1, 26.1)], METAL)
    m.face([(x0 - 2, y1, 24.4), (x1, y1, 24.4), (x1, NORTH + .1, 24.4), (x0 - 2, NORTH + .1, 24.4)], SLATE)
    return m


def lane():
    """Muro de ladrillo a Hungerford Lane, bajo la cubierta de vías, con contrafuertes."""
    m, w = Mesh(), 6.0
    m.wall(0, w, GROUND, 24.6, 0, [], BRICK, n_(3, 20))
    m.box(0, .8, -.35, 0, GROUND, 22.6, BRICK, "bd")
    for z0, z1 in ((14.2, 21.4),):
        hole = kit.Hole(w / 2 + .4, 3.2, z0, z1 - 1.6, 1.6)
        m.face([(x, -.02, z) for x, z in [(hole.box[0], z0), (hole.box[1], z0), *reversed(hole.curve)]], DARK)
        kit.ring(m, hole.x, hole.spring, 1.6, 1.6, .35, -.1, .1, STONE)
    m.sweep([(0, 23.6), (.15, 23.7), (.15, 24.2), (.3, 24.4), (.3, 24.7), (-.4, 24.75)], [(0, 0), (w, 0)], STONE, caps=False)
    return m


def link():
    """Acceso desde Villiers Street, entre el hotel y las oficinas: cuerpo bajo con marquesina (estimado)."""
    m = Mesh()
    side = Mesh()
    w = 16.2
    holes = [(1 + 3.6 * i, 3.9 + 3.6 * i, 6.6, 10.6) for i in range(4)]
    side.wall(0, w, GROUND, 14, 0, holes, WALL, n_(2.4, 20))
    for h in holes:
        slot(side, *h, cols=2, rows=2)
    side.sweep([(0, 13.3), (.2, 13.4), (.2, 14), (-.3, 14.05)], [(0, 0), (w, 0)], STONE, caps=False)
    side.box(.4, w - .4, -2, 0, 11.4, 11.65, "vidrio_claro", "b")
    m.add(side, Matrix.Translation((1.6, 78.4, 0)) @ Matrix.Rotation(-math.pi / 2, 4, "Z"))
    m.face([(1.6, 62.2, 14), (17, 62.2, 14), (17, 78.4, 14), (1.6, 78.4, 14)], SLATE)
    m.face([(17, 61, GROUND), (17, 79, GROUND), (17, 79, 24.7), (17, 61, 24.7)][::-1], BRICK)
    return m


def build(define, put):
    at = Matrix.Translation((AXIS, 0, 0))
    mirror = Matrix.Scale(-1, 4, (1, 0, 0))
    body = Mesh()
    vault(body, *BACK, 17.4, NORTH, STEP - .5)
    vault(body, *FRONT, 18.3, STEP - 1, FACE - .3)
    define("bovedas", body, at)
    for name, make in (("testero", facade), ("testero_alto", rear), ("hombros", shoulders), ("terraza", terrace)):
        define(name, make(), at)
    define("testero_strand", strand(), at @ Matrix.Translation((0, NORTH, 0)) @ Matrix.Rotation(math.pi, 4, "Z"))
    for name, make in (("ala", wing), ("torre", lambda: tower(True)), ("torre_alta", lambda: tower(False))):
        define(name, make(), at)
        put(name, at @ mirror)
    # vanos laterales, entre las torres
    east, west = Matrix.Rotation(math.pi / 2, 4, "Z"), Matrix.Rotation(-math.pi / 2, 4, "Z")
    first = True
    for a, b in ((NORTH, 78.2), (92.4, 137.2)):
        n = round((b - a) / BAY)
        k = Matrix.Diagonal(((b - a) / n / BAY, 1, 1, 1))
        for i in range(n):
            y = a + (b - a) * i / n
            for q in (at @ Matrix.Translation((HALF, y, 0)) @ east @ k, at @ Matrix.Translation((-HALF, y + (b - a) / n, 0)) @ west @ k):
                define("vano", side_bay(TRACK + .6), q) if first else put("vano", q)
                first = False
    define("zocalo", base_bay(), at @ Matrix.Translation((HALF, NORTH, 0)) @ east)
    for i in range(1, 32):
        put("zocalo", at @ Matrix.Translation((HALF, NORTH + BAY * i, 0)) @ east)
    n, w = 15, 4.25
    define("frente_villiers", range_bay(), Matrix.Translation((1.6, 78.4 + w, 0)) @ west)
    for i in range(1, n):
        put("frente_villiers", Matrix.Translation((1.6, 78.4 + w * (i + 1), 0)) @ west)
    ends = Mesh()
    for y, s in ((78.4, 1), (78.4 + n * w, -1)):
        q = [(1.6, y, GROUND), (15.8, y, GROUND), (15.8, y, 28.2), (1.6, y, 28.2)]
        ends.face(q if s > 0 else q[::-1], WALL)
    ends.box(6, 13, 108, 121, 28, 33, METAL, "d")
    define("costados_villiers", ends, shift())
    define("proa", prow(), shift())
    define("cubierta_vias", shed(), shift())
    define("muro_lane", lane(), Matrix.Translation((69.8, 22, 0)) @ east)
    for i in range(1, 7):
        put("muro_lane", Matrix.Translation((69.8, 22 + 6 * i, 0)) @ east)
    define("acceso_villiers", link(), shift())
