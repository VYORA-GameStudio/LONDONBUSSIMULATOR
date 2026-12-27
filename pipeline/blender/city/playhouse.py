"""Playhouse Theatre (F. H. Fowler, 1881-82; interior de Blow y Billerey, 1907) con el ático de oficinas de 1987, Aria House.

Local: X a lo largo de Northumberland Avenue desde Craven Street, Y hacia dentro, Z en metros ODN. La fachada es una cinta de once vanos
que sigue la planta y se curva hacia el viaducto. Medido en el LiDAR: alturas, cuerpos y marquesina. De la foto de 1908 y la descripción
de la memoria de patrimonio de 2021: orden, vanos, frontones, óculos y entrada. Estimado: dibujo del ático, faldones, trasera y colores.
"""
import bisect
import math
import random

from mathutils import Matrix

import kit
import parts as p
from mesh import Mesh
from kit import SLATE
from parts import DARK, LEAD, RUSTIC, STONE, WALL, shift

W, BAYS = 4.5, 11
BASE = 4.8
# cotas a 51 px por metro sobre la foto, desde la acera (6,0)
PLINTH, CAP, ORDER, FLOOR, FRIEZE, TOP = 6.8, 10.1, 10.95, 11.7, 16.65, 17.95
ATTIC, PARAPET, ROOF = 24.6, 25.7, 30.3
PLAN = [(-4, 0), (0, 0), (8, 0), (17, 0), (25.5, 0), (29.4, .4), (32.5, 1.5), (35.8, 4.2), (38.2, 7.6), (39.0, 10.6), (39.3, 13.5), (39.1, 17.0), (38.6, 20)]
DOORS = {0: 9.3, 2: 9.0, 4: 9.0}


def smooth():
    """Planta muestreada cada 10 cm: curva de Catmull-Rom por los puntos de Overture; recta hasta el arranque de la curva."""
    out = [(i * .1, 0.0) for i in range(255)]
    for i in range(4, len(PLAN) - 2):
        a, b, c, d = PLAN[i - 1:i + 3] if i > 4 else ((21.6, 0), *PLAN[4:7])
        for k in range(40):
            t = k / 40
            out.append(tuple(.5 * (2 * v + (w - u) * t + (2 * u - 5 * v + 4 * w - q) * t * t + (3 * v - u - 3 * w + q) * t ** 3) for u, v, w, q in zip(a, b, c, d)))
    path, length = [out[0]], [0.0]
    for q in out[1:]:
        length.append(length[-1] + math.dist(path[-1], q))
        path.append(q)
    return path, length


PATH, LENGTH = smooth()


def on(s):
    """Punto y tangente de la fachada a la distancia `s`."""
    i = max(1, min(len(PATH) - 1, bisect.bisect(LENGTH, s)))
    (ax, ay), (bx, by) = PATH[i - 1], PATH[i]
    t, d = (s - LENGTH[i - 1]) / (LENGTH[i] - LENGTH[i - 1]), math.dist(PATH[i - 1], PATH[i])
    lo, hi = PATH[max(0, i - 6)], PATH[min(len(PATH) - 1, i + 6)]
    n = math.dist(lo, hi)
    return ax + (bx - ax) * t, ay + (by - ay) * t, (hi[0] - lo[0]) / n if d else 1, (hi[1] - lo[1]) / n


def cut(points, x, keep):
    """Parte de un polígono a un lado de x."""
    out = []
    for a, b in zip(points, points[1:] + points[:1]):
        ina, inb = (a[0] - x) * keep >= -1e-6, (b[0] - x) * keep >= -1e-6
        if ina:
            out.append(a)
        if ina != inb:
            t = (x - a[0]) / (b[0] - a[0])
            out.append(tuple(u + (v - u) * t for u, v in zip(a, b)))
    clean = [q for i, q in enumerate(out) if math.dist(q, out[i - 1]) > 1e-5]
    return clean if len(clean) > 2 else None


def bend(flat, start, on=on, step=None):
    """Dobla una pieza recta sobre la planta; las caras largas se trocean para seguir la curva."""
    m, step = Mesh(), step or (1.5 if p.Detail.far else .75)
    index = {}

    def vertex(q, tag):
        if tag in index:
            return index[tag]
        x, y, tx, ty = on(start + q[0])
        m.verts.append((x - ty * q[1], y + tx * q[1], q[2]))
        if tag is not None:
            index[tag] = len(m.verts) - 1
        return len(m.verts) - 1

    for f, mat, soft in zip(flat.faces, flat.mats, flat.smooth):
        pts = [flat.verts[i] for i in f]
        lo, hi = min(q[0] for q in pts), max(q[0] for q in pts)
        name = flat.names[mat]
        if hi - lo <= step * 1.05:
            m.faces.append(tuple(vertex(q, i) for q, i in zip(pts, f)))
            m.mats.append(m._mat(name))
            m.smooth.append(soft)
            continue
        first, last = math.floor(lo / step), math.ceil(hi / step)
        for k in range(first, last):
            piece = cut(pts, k * step, 1)
            piece = piece and cut(piece, (k + 1) * step, -1)
            if piece:
                m.faces.append(tuple(vertex(q, None) for q in piece))
                m.mats.append(m._mat(name))
                m.smooth.append(False)
    return m


def flatten(m, x, y, width, z0, z1, cap, depth=.16):
    """Pilastra corintia; de lejos, sin hojas."""
    if p.Detail.far:
        kit.shaft(m, x, y, z0, z1, width, depth, STONE, cap)
    else:
        p.pilaster(m, x, width, y - depth, depth, z0, z1, cap)


def oculus(m, x, z, y, rng, open_):
    kit.ring(m, x, z, .36, .36, .17, y - .1, .1, STONE)
    back = Mesh()
    kit.ring(back, x, z, .36, .36, .17, y - .1, .1, STONE)
    m.add(back, Matrix.Translation((2 * x, 0, 2 * z)) @ Matrix.Rotation(math.pi, 4, "Y"))  # mitad de abajo
    n = 8 if p.Detail.far else 20
    m.face([(x + .37 * math.cos(2 * math.pi * i / n), y - .015, z + .37 * math.sin(2 * math.pi * i / n)) for i in range(n)], "escaparate" if open_ else WALL)
    if open_:
        m.box(x - .025, x + .025, y - .05, y - .01, z - .36, z + .36, "blanco", "b")
    if not p.Detail.far:  # hojas sobre el óculo
        for i in range(5):
            a = math.pi * (.2 + .15 * i)
            p.blob(m, (x + .62 * math.cos(a), y - .06, z + .62 * math.sin(a)), .1, .8, 5)


def upper(i):
    """Piso principal: pilastras gigantes, ventana con frontón y óculo. Ciegas del segundo al sexto vano."""
    m, rng = Mesh(), random.Random(40 + i)
    c, real = W / 2, i in (0, 1) or i > 5
    hole = kit.Hole(c, 1.08, FLOOR + .12, 13.75)
    kit.wall(m, 0, W, ORDER, FRIEZE, 0, [hole], WALL, .28, STONE)
    m.sweep([(.1, ORDER), (.1, ORDER + .12), (.05, ORDER + .16), (.05, FLOOR - .16), (.12, FLOOR - .12), (.12, FLOOR), (0, FLOOR + .03)], [(0, 0), (W, 0)], STONE, caps=False)
    if real:
        kit.light(m, hole, .16, rng, 2, 3)
    else:
        a, b, z0, z1 = hole.box
        m.face([(a, .14, z0), (b, .14, z0), (b, .14, z1), (a, .14, z1)], WALL)
    kit.architrave(m, hole, 0, .17, .08)
    round_ = i in (7, 8)
    p.pediment(m, c, 14.2, 1.75, -.06, .3, round_)
    for s in (-1, 1):
        kit.console(m, c + s * .72, 14.2, 0, .55, .24, STONE, .16)
    oculus(m, c, 15.75, 0, rng, round_)
    if round_ and not p.Detail.far:
        for s in (-1, 1):
            p.garland(m, (c + s * .55, 16.35), (c + s * 1.4, 16.3), .22, 0, rng, .1)
            p.garland(m, (c + s * 1.4, 16.3), (c + s * 1.42, 15.3), 0, 0, rng, .08)
    flatten(m, 0, 0, .72, FLOOR, FRIEZE, .62)
    if i == BAYS - 1:
        flatten(m, W - .36, 0, .72, FLOOR, FRIEZE, .62)
    kit.cornice(m, [(0, 0), (W, 0)], FRIEZE, TOP, .62, STONE, .56, True, .46)
    return m


def attic(i):
    """Ático de 1987, «pastiche» del orden de abajo: el documento lo describe, pero no lo dibuja."""
    m, rng = Mesh(), random.Random(70 + i)
    c = W / 2
    low = [kit.Hole(c + d, .95, 19.1, 21.3) for d in (-.85, .85)]
    high = [kit.Hole(c + d, .95, 22.35, 23.55) for d in (-.85, .85)]
    kit.wall(m, 0, W, TOP, 21.8, .12, low, WALL, .25, STONE)
    kit.wall(m, 0, W, 21.8, 23.95, .12, high, WALL, .25, STONE)
    for h in (*low, *high):
        kit.light(m, h, .27, rng, 2, 3 if h.z0 < 22 else 2)
        if not p.Detail.far:
            kit.architrave(m, h, .12, .1, .05)
    path = [(0, .12), (W, .12)]
    m.sweep([(.08, TOP), (.08, 18.6), (.03, 18.7), (0, 18.72)], path, STONE, caps=False)
    kit.string(m, path, 21.7, .12, .24)
    for x in (0, *([W - .3] if i == BAYS - 1 else [])):
        kit.shaft(m, x, .12, 18.72, 23.95, .6, .12, STONE, .3)
    kit.cornice(m, path, 23.9, ATTIC, .42, STONE, 0, False, .4)
    kit.balustrade(m, (0, W), .15, ATTIC, PARAPET - ATTIC, [c], .3)
    return m


def ground(i):
    """Planta baja almohadillada: puertas o ventanas ciegas con cornisa, y rejillas de ventilación."""
    m, rng = Mesh(), random.Random(20 + i)
    c = W / 2
    if i == 9:
        hole = kit.Hole(c, 1.5, BASE, 8.45, .75)
    elif i in DOORS:
        hole = kit.Hole(c, 1.35, BASE, DOORS[i] - .35)
    elif i == 5:
        hole = kit.Hole(c, 1.7, BASE, 7.95)
    else:
        hole = kit.Hole(c, 1.12, 7.55, 9.35)
    kit.wall(m, 0, W, PLINTH, CAP, 0, [hole], RUSTIC, .3, STONE, 1.4, .41)
    for a, b in ([(0, hole.box[0]), (hole.box[1], W)] if hole.z0 == BASE else [(0, W)]):
        m.sweep([(.1, BASE), (.1, PLINTH - .12), (.03, PLINTH), (0, PLINTH)], [(a, 0), (b, 0)], STONE)
    if hole.z0 == BASE:
        if i == 9:
            kit.archivolt(m, hole, 0, .24, .1)
        else:
            kit.architrave(m, kit.Hole(c, hole.w, PLINTH, hole.spring), 0, .2, .08, sill=False)
            kit.hood(m, c, hole.w + .7, hole.spring + .22, 0, .22, True)
        a, b, z0, z1 = hole.box
        m.face([(x, .3, z) for x, z in ([(a, z0), (b, z0)] + (hole.curve[::-1] if hole.curve else [(b, z1), (a, z1)]))], "puerta")
        if not p.Detail.far:
            for s in (0, 1):
                l = a + .08 + s * (hole.w / 2)
                for lo, hi in ((6.3, 7.1), (7.25, hole.spring - .15)):
                    kit.panel(m, l, l + hole.w / 2 - .16, lo, hi, .3, "puerta", .05, .03)
    else:
        a, b, z0, z1 = hole.box
        m.face([(a, .16, z0), (b, .16, z0), (b, .16, z1), (a, .16, z1)], WALL)
        kit.architrave(m, hole, 0, .16, .07)
        kit.hood(m, c, 1.75, 9.55, 0, .22, False)
        m.box(c - .55, c + .55, -.02, .02, 6.95, 7.3, DARK, "b")
    order(m, W, [0] + ([W - .33] if i == BAYS - 1 else []))
    return m


def order(m, w, at):
    for x in at:
        m.box(x - .42, x + .42, -.24, 0, BASE, PLINTH + .1, STONE, "bd")
        flatten(m, x, 0, .64, PLINTH + .1, CAP, .5, .14)
    kit.cornice(m, [(0, 0), (w, 0)], CAP, ORDER, .4, STONE, 0, True, .5)


def entrance():
    """Los vanos octavo y noveno: tres puertas entre columnas y la marquesina parisina de hierro y vidrio."""
    m = Mesh()
    w, a, b, head = 2 * W, 1.0, 2 * W - 1.0, 9.15
    hole = kit.Hole(W, b - a, BASE, head)
    kit.wall(m, 0, w, PLINTH, CAP, 0, [hole], RUSTIC, .9, STONE, 1.4, .41)
    for x0, x1 in ((0, a), (b, w)):
        m.sweep([(.1, BASE), (.1, PLINTH - .12), (.03, PLINTH), (0, PLINTH)], [(x0, 0), (x1, 0)], STONE)
    m.box(a, b, -.06, .3, head - .02, CAP - .05, STONE, "bt")
    n = 3
    for i in range(1, n):
        x = a + (b - a) * i / n
        m.lathe([(.3, BASE), (.3, 6.25), (.24, 6.3), (.23, 7.2), (.2, 8.8), (.27, 8.9), (.3, 9.02), (.3, head)], (x, .2), STONE, 8 if p.Detail.far else 18)
    m.face([(a, .9, BASE), (b, .9, BASE), (b, .9, head), (a, .9, head)], "escaparate")
    if not p.Detail.far:
        for i in range(7):
            x = a + (b - a) * i / 6
            m.box(x - .06, x + .06, .8, .9, BASE, head, "puerta", "bdt")
        for z in (6.05, 8.45):
            m.box(a, b, .82, .9, z, z + .14, "puerta", "blr")
    order(m, w, [0])
    # marquesina: el LiDAR la da unos 5 m sobre la acera entre los metros 32 y 40 de fachada
    x0, x1, out = .5, w - .5, 2.7
    arcs = [(0, 11.1), (.7, 11.05), (1.4, 10.85), (2.1, 10.5), (out, 10.05)]
    line = [(x0, -.1), (x1, -.1)]
    m.sweep(arcs, line, "vidrio_claro", caps=False)
    m.sweep([(o, z - .03) for o, z in arcs[::-1]], line, "vidrio_claro", caps=False)
    m.sweep([(out - .02, 9.55), (out + .04, 9.55), (out + .04, 10.12), (out - .02, 10.12), (out - .02, 9.55)], line, "blanco", caps=False)
    ribs = 6 if p.Detail.far else 12
    for i in range(ribs + 1):
        x = x0 + (x1 - x0) * i / ribs
        m.tube([(x, -.1 - o, z + .02) for o, z in arcs], .035, "hierro", 5)
    if not p.Detail.far:
        for i in range(36):
            x = x0 + (x1 - x0) * (i + .5) / 36
            m.box(x - .07, x + .07, -.1 - out - .05, -.1 - out - .02, 9.4, 9.58, "hierro", "bt")
    return m


def roofs():
    """Faldones de pizarra tras la balaustrada y los tres cuerpos: remate curvo, patio de butacas y escena."""
    m = Mesh()
    end = BAYS * W
    ribbon = lambda a, b, pr, mat: m.add(bend(strip(b - a, pr, mat), a))  # noqa: E731
    ribbon(0, 25.5, [(-.3, ATTIC + .05), (-.8, ATTIC + .05)], LEAD)
    ribbon(0, 25.5, [(-.8, ATTIC + .05), (-3.9, ROOF), (-4.2, ROOF + .05)], SLATE)
    ribbon(25.5, end, [(-.3, ATTIC + .05), (-.8, ATTIC + .05)], LEAD)
    ribbon(25.5, end, [(-.8, ATTIC + .05), (-2.6, 28.2), (-2.8, 28.25)], SLATE)
    inner = []
    for i in range(20):
        x, y, tx, ty = on(25.5 + (end - 25.5) * i / 19)
        inner.append((x - ty * 2.8, y + tx * 2.8, 28.25))
    m.face([*inner, (30, 16.0, 28.25), (25.5, 16.0, 28.25)], LEAD)
    brick = "ladrillo_gris"
    m.face([(25.5, 4.2, 28.0), (25.5, 16, 28.0), (25.5, 16, 31.25), (25.5, 4.2, ROOF + .05)], brick)
    for x0, x1, y0, y1, z0, z1 in ((13, 25.5, 4.2, 16.0, ROOF, 31.25), (1.0, 13, 6.2, 16.0, ROOF - .1, 34.15)):
        m.box(x0, x1, y0, y1, z0, z1, brick, "dt")
        m.face([(x0 - .06, y0 - .06, z1 + .12), (x1 + .06, y0 - .06, z1 + .12), (x1 + .06, y1 + .06, z1 + .12), (x0 - .06, y1 + .06, z1 + .12)], LEAD)
        m.box(x0 - .06, x1 + .06, y0 - .06, y1 + .06, z1 - .02, z1 + .12, STONE, "dt")
    m.face([(0, 4.2, ROOF), (13, 4.2, ROOF), (13, 6.2, ROOF), (0, 6.2, ROOF)], LEAD)
    m.face([(0, .8, ATTIC), (0, 4.2, ATTIC), (0, 4.2, ROOF)], brick)
    # trasera de ladrillo, contra la estación, y testero que cierra la curva
    x, y, _, _ = on(end)
    rear = [(x, y), (38.9, 16.7), (30.4, 16.7), (30.3, 19.7), (24.6, 19.7), (24.6, 16.1), (.2, 16.1)]
    tops = [ATTIC, 28.2, 28.2, 28.2, 28.2, ROOF]
    for (a, b), (c, d), z in zip(rear, rear[1:], tops):
        m.face([(a, b, BASE), (c, d, BASE), (c, d, z), (a, b, z)], brick)
    m.face([(24.6, 16.0, 28.25), (30.4, 16.0, 28.25), (30.3, 19.7, 28.25), (24.6, 19.7, 28.25)], LEAD)
    m.face([(30.3, 16.0, 28.24), (37, 14.5, 28.24), (38.9, 16.7, 28.24), (30.4, 16.7, 28.24)], LEAD)
    for x, y in ((16, 14.6), (22, 14.6)):
        m.lathe([(.55, 31.25), (.55, 32.1), (.7, 32.15), (.7, 32.3), (.1, 32.5)], (x, y), "panel_gris", 8)
    return m


def strip(length, profile, mat):
    m = Mesh()
    m.sweep(profile, [(0, 0), (length, 0)], mat, caps=False)
    return m


def aria():
    """Aria House, a Craven Street: ladrillo de Londres y ventanas de cuarterones, de estilo georgiano."""
    m, rng = Mesh(), random.Random(9)
    brick, x0, x1, y0, y1, top = "ladrillo_gris", -4.6, .1, 4.1, 16.1, 30.4
    floors = [(6.6 + 3.05 * i) for i in range(8)]
    runs = [(shift(x0, y0), x1 - x0, 1), (Matrix.Translation((x0, y1, 0)) @ Matrix.Rotation(-math.pi / 2, 4, "Z"), y1 - y0, 4)]
    for q, w, n in runs:
        part = Mesh()
        for k, z in enumerate(floors):
            holes = [kit.Hole(w * (i + .5) / n, 1.15, z + .75, z + (2.7 if k in (1, 2) else 2.35)) for i in range(n)]
            if k == 0 and n == 1:
                holes = [kit.Hole(w / 2, 1.2, BASE, z + 2.4)]
            kit.wall(part, 0, w, BASE if k == 0 else z, min(top, z + 3.05), 0, holes, "estuco" if k == 0 else brick, .2, "estuco")
            for h in holes:
                if h.z0 == BASE:
                    part.face([(h.box[0], .2, h.z0), (h.box[1], .2, h.z0), (h.box[1], .2, h.spring), (h.box[0], .2, h.spring)], "puerta")
                    continue
                kit.light(part, h, .1, rng, 3, 4)
                part.box(h.box[0] - .06, h.box[1] + .06, -.06, .02, h.z0 - .1, h.z0, STONE, "b")
                part.box(h.box[0] - .12, h.box[1] + .12, -.02, 0, h.spring, h.spring + .3, "ladrillo_rojo", "b")
        kit.string(part, [(0, 0), (w, 0)], floors[1] - .1, .1, .22)
        kit.cornice(part, [(0, 0), (w, 0)], top - .6, top, .35, STONE, 0, False, .3)
        m.add(part, q)
    m.face([(x1, y1, BASE), (x0, y1, BASE), (x0, y1, top), (x1, y1, top)], brick)
    m.face([(x0, y0, top), (x1 + 1, y0, top), (x1 + 1, y1, top), (x0, y1, top)], LEAD)
    kit.chimney(m, -2.6, 14.8, top, top + 2.4, 2.2, .8, brick, 4)
    return m


def build(define, put):
    # vanos rectos: 1-5; se repiten como módulos. Los demás van doblados sobre la planta
    for name, make in (("alto", upper), ("atico", attic), ("bajo", ground)):
        for i in range(5):
            twin = {"alto": {3: 2, 4: 2}, "atico": {2: 0, 3: 1, 4: 0}, "bajo": {3: 1, 4: 2}}[name].get(i)
            if name == "alto" and i == 1:
                twin = 0
            key = i if twin is None else twin
            if twin is None:
                define(f"{name}_{key}", make(i), shift(W * i))
            else:
                put(f"{name}_{key}", shift(W * i))
        curve = Mesh()
        for i in range(5, BAYS):
            if name == "bajo" and i in (7, 8):
                if i == 7:
                    curve.add(bend(entrance(), W * 7))
                continue
            curve.add(bend(make(i), W * i))
        define(f"{name}_curva", curve, shift())
    define("cubiertas", roofs(), shift())
    side = Mesh()  # costado a Craven Street, delante de Aria House
    side.wall(0, 4.1, BASE, ATTIC, 0, [], WALL, 2)
    for z0, z1, out in ((CAP, ORDER, .3), (FRIEZE, TOP, .5), (23.9, ATTIC, .4)):
        kit.cornice(side, [(0, 0), (4.1, 0)], z0, z1, out, STONE, 0, False, .5)
    define("costado", side, Matrix.Translation((0, 4.1, 0)) @ Matrix.Rotation(-math.pi / 2, 4, "Z"))
    define("aria_house", aria(), shift())
