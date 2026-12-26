"""Whitehall entre Horse Guards y Richmond Terrace: 36 Whitehall (Paymaster General's Office), 61 Whitehall (RUSI) y Gwydyr House.
Local: x = este − 530130, y = norte − 181090 (EPSG:27700), con Z sobre el nivel del mar. Plantas de Overture; azoteas, patio y rasantes del LiDAR de 1 m.

36 Whitehall, ficha 1357390 de Historic England: John Lane, 1732-33; ladrillo pardo y piedra, tres plantas y cinco ventanas, tres vanos centrales con frontón, marcos de Gibbs; crujía norte de 1806.
Frente a Horse Guards Parade, traído en 1910 de Great George Street: piedra, tres plantas sobre basamento, extremos salientes con frontón y balcón en la principal.
Gwydyr House, ficha 1066107: 1772, con ático de 1886; medidas de una foto de Wikipedia, 33 píxeles por metro.
RUSI, ficha 1266924: Aston Webb e Ingress Bell, 1893-95. Solo hay foto de su extremo sur (cuerpo ochavado con ventanas adinteladas, cornisa y balaustrada): el centro del frente es estimado,
igual que las cotas de planta del 36 y todas las traseras. Mansarda y cúpula de vidrio de 61 Whitehall: de su reforma reciente, con la altura del LiDAR.
"""
import math
import random

import kit as k
import parts as p
from canada import deck, greek, rail, span
from charing import slope
from mesh import Mesh
from parts import LEAD, STONE, WALL, shift
from whitehall import BROWN, blank, gable, local, plain, windows


def at(ring):
    return local(ring, 130, 1090)


def gibbs(m, h, y=0.0, key=True):
    """Marco de Gibbs: jambas de sillares alternos y dintel de dovelas."""
    a, b, c, d = h.box
    n = max(3, round((d - c) / .42))
    s = (d - c) / n
    for i in range(n):
        out, wide = (.13, .34) if i % 2 == 0 else (.06, .2)
        for x, side in ((a, -1), (b, 1)):
            m.box(*sorted((x, x + side * wide)), y - out, y, c + s * i, c + s * (i + 1), STONE, "b")
    if not h.curve:
        p.voussoirs(m, h.x, d, h.w, y - .03, .5, 5, STONE)


def steps(m, x0, x1, y, z0, z1, run=.32, n=5):
    """Escalinata recta hacia la calle, con el peldaño alto en `y`."""
    for i in range(n):
        m.box(x0, x1, y - run * (n - i), y, z0 + (z1 - z0) * i / n, z0 + (z1 - z0) * (i + 1) / n, "granito", "bd")


# ---------------------------------------------------------------- 36 Whitehall
def paymaster():
    m, rng = Mesh(), random.Random(1732)
    south, turn, a, b, back, west, end, *low = at([(100.2, 1140.4), (98.6, 1146.2), (99.6, 1146.4), (93.0, 1166.4), (66.9, 1159.4), (62.7, 1157.1), (68.6, 1136.1), (76.6, 1135.2)])
    frame, w = span(a, b)
    part, c = Mesh(), w / 2
    pitch = 3.95
    xs = [c + pitch * i for i in (-2, -1, 0, 1, 2)]
    e0, e1 = c - pitch * 1.5, c + pitch * 1.5
    for x0, x1, y in ((0, e0, 0), (e0, e1, -.3), (e1, w, 0)):
        here = [x for x in xs if x0 < x < x1]
        low_ = [x for x in here if x != c]
        for h in windows(part, x0, x1, 4.6, 8.9, low_, 5.6, 7.9, rng, 1.2, BROWN, y, 0, 3, 4, gaps=[k.Hole(c, 1.6, 4.62, 8.88)] if y else ()):
            gibbs(part, h, y)
        for h in windows(part, x0, x1, 8.9, 13.2, here, 9.7, 12.25, rng, 1.2, BROWN, y, .17, 3, 4):
            if y:
                p.pediment(part, h.x, 12.47, 1.9, y, .26, False) if h.x != c else p.pediment(part, h.x, 12.47, 2.1, y, .3, True)
        windows(part, x0, x1, 13.2, 16.0, here, 13.75, 15.35, rng, 1.2, BROWN, y, .15, 3, 2)
    door = k.Hole(c, 1.45, 4.75, 7.55, .72)
    k.wall(part, c - .8, c + .8, 4.6, 8.9, -.3, [door], STONE, .4, STONE, 1)
    k.door(part, door, .05, rng, "puerta", (2, 3))
    gibbs(part, door, -.32)
    k.archivolt(part, door, -.32, .3, .1, True, legs=False)
    k.hood(part, c, 2.7, 8.75, -.32, .3)
    steps(part, c - 1.4, c + 1.4, -.3, 4.1, 4.75, n=4)
    path = [(0, 0), (e0, 0), (e0, -.3), (e1, -.3), (e1, 0), (w, 0)]
    part.sweep([(.1, 3.6), (.1, 4.55), (0, 4.65)], path, STONE, caps=False)
    k.string(part, path, 8.8, .12, .28)
    k.cornice(part, path, 16, 16.9, .55, STONE, .5, False, .42)
    gable(part, e0, e1, 16.85, 1.9, -.34, 1.6, tympanum=BROWN)
    p.cartouche(part, c, 17.65, -.36, .95, .8)
    for x0, x1 in ((0, e0 - .3), (e1 + .3, w)):
        part.box(x0, x1, .05, .4, 16.9, 17.7, BROWN, "d")
        part.sweep([(0, 17.65), (.1, 17.7), (.1, 17.85), (-.45, 17.9)], [(x0, .05), (x1, .05)], STONE, caps=False)
    part.face([(0, .4, 17), (w, .4, 17), (w, 3, 18.65), (0, 3, 18.65)], "pizarra")
    k.quoins(part, 0, -1, 4.6, 16, 0)
    k.quoins(part, w, 1, 4.6, 16, 0)
    for x0, x1 in ((.1, c - 1.7), (c + 1.7, w - .1)):  # reja de la acera
        k.railing(part, x0, x1, -1.15, 4.1, 1.15, .15, ends=.0)
    m.add(part, frame)
    # crujía retranqueada del sur y costados
    floors = ((4.6, 8.9, 5.6, 7.9), (8.9, 13.2, 9.7, 12.25), (13.2, 16, 13.75, 15.35))
    plain(m, south, turn, floors, 2, rng, w=1.15, mat=BROWN, dress=0, cols=3)
    k.cornice(m, [south, turn], 16, 16.9, .4, STONE, .5, False, .42)
    blank(m, [turn, a], 3.6, 16.9, BROWN)
    plain(m, b, back, floors, 5, rng, w=1.15, mat=BROWN, dress=0, cols=3)
    plain(m, (end[0] + 8.1, end[1] - .8), south, floors, 5, rng, w=1.15, mat=BROWN, dress=0, cols=3)
    blank(m, [end, low[0]], 3.6, 18.6, WALL)
    # frente a la explanada
    west_, d = span((west[0] - .1, west[1] + .2), end)
    m.add(parade(d), west_)
    blank(m, [back, west], 3.6, 20.2, WALL)
    # cubiertas y patio del LiDAR
    u = ((b[0] - a[0]) / w, (b[1] - a[1]) / w)
    q = lambda s, v: (a[0] + u[0] * s - u[1] * v, a[1] + u[1] * s + u[0] * v)  # noqa: E731
    well = [q(7.4, 11), q(13, 11), q(13, 21), q(7.4, 21)]
    f0, f1 = q(-6.2, 3.4), q(w, 3)
    deck(m, [f0, q(0, 3), f1, back, west, end, low[0]], 18.62, [well])
    m.face([(*south, 17), (*turn, 17), (*q(0, 3), 18.62), (*f0, 18.62)], "pizarra")
    m.face([(*south, 16.9), (*south, 17), (*f0, 18.62), (*f0, 16.9)][::-1], BROWN)
    blank(m, [b, back], 16, 18.62, BROWN)
    blank(m, [(end[0] + 8.1, end[1] - .8), south], 16, 17.2, BROWN)
    blank(m, [(end[0] + 8.1, end[1] - .8), f0], 17, 18.62, BROWN)
    blank(m, [*well[::-1], well[-1]], 2, 18.62, BROWN)
    deck(m, well, 2.1)
    box = Mesh()
    box.box(.5, 6, 9.6, 17.4, 18.5, 20.95, BROWN, "d")
    box.box(.3, 6.2, 9.4, 17.6, 20.95, 21.1, LEAD)
    for x, y in ((3.5, 5), (14, 4.6), (18.3, 15)):
        k.chimney(box, x, y, 18.4, 21.8, 2.0, .8, BROWN, 5)
    m.add(box, frame)
    return m


def parade(w):
    """Frente de piedra a Horse Guards Parade."""
    m, rng = Mesh(), random.Random(1910)
    c, e = w / 2, 5.2
    ends = [(0, e, -.55, [e / 2]), (e, w - e, 0.0, [c - 3.55, c, c + 3.55]), (w - e, w, -.55, [w - e / 2])]
    for x0, x1, y, xs in ends:
        wide = 1.5 if y else 1.25
        k.wall(m, x0, x1, 3.6, 5.6, y - .1, [k.Hole(x, 1.0, 4.45, 5.25) for x in xs], WALL, .3, STONE, 1.6, .5)
        for x in xs:
            k.light(m, k.Hole(x, 1.0, 4.45, 5.25), y + .15, rng, 3, 2)
        for h in windows(m, x0, x1, 5.6, 10, xs, 6.4, 9.1, rng, wide, y=y, dress=0, cols=3, course=.55):
            p.keystone(m, h.x, 9.1, 9.7, .4, y - .13, y)
        for h in windows(m, x0, x1, 10, 14.6, xs, 10.7, 13.45, rng, wide, y=y, dress=.18, cols=3):
            p.pediment(m, h.x, 13.7, wide + .8, y, .28, bool(y)) if y or h.x == c else k.hood(m, h.x, wide + .7, 13.7, y, .26)
        windows(m, x0, x1, 14.6, 17.6, xs, 15.2, 16.95, rng, wide, y=y, dress=.15, cols=3, rows=2)
        if y:
            for x in (x0 + .4, x1 - .4):
                k.shaft(m, x, y, 10.2, 17.6, .62, .12, cap=.45)
    for x, s in ((e, 1), (w - e, -1)):
        side = [(x, -.55, 3.6), (x, 0, 3.6), (x, 0, 18.6), (x, -.55, 18.6)]
        m.face(side if s > 0 else side[::-1], WALL)
    path = [(0, 0), (0, -.55), (e, -.55), (e, 0), (w - e, 0), (w - e, -.55), (w, -.55), (w, 0)]
    m.sweep([(0, 5.5), (.16, 5.55), (.16, 5.75), (0, 5.8)], path, STONE, caps=False)
    k.string(m, path, 9.9, .15, .32)
    k.cornice(m, path, 17.5, 18.6, .6, STONE, .5, True, .42)
    for x0 in (0, w - e):
        gable(m, x0, x0 + e, 18.55, 1.55, -.6, 1.5)
        p.cartouche(m, x0 + e / 2, 19.12, -.62, .7, .7)
    rail(m, [(e + .4, 0), (w - e - .4, 0)], 18.6, 19.55, every=3.55, pitch=.42)
    m.box(e, w - e, -1.15, 0, 10.0, 10.2, STONE, "b")  # balcón de la planta principal
    for i in range(7):
        k.console(m, e + .4 + (w - 2 * e - .8) * i / 6, 10.0, 0, .55, 1.0, w=.22)
    k.railing(m, e + .05, w - e - .05, -1.1, 10.2, .95, .15)
    m.face([(0, .35, 18.6), (w, .35, 18.6), (w, 2.2, 20.2), (0, 2.2, 20.2)], "pizarra")
    m.box(0, w, 2.2, 10.2, 18.5, 20.22, LEAD, "df")
    for x in (1.2, w - 1.2):
        k.chimney(m, x, 5, 20.1, 22.4, 2.0, .8, BROWN, 5, True)
    return m


# ---------------------------------------------------------------- RUSI, 61 Whitehall
HIGH = ((4.7, 7.7, 5.2, 6.75), (7.7, 11.9, 8.55, 10.9), (11.9, 16.9, 12.9, 15.7), (16.9, 20.8, 18, 19.8))


def tower_bay(m, line, rng):
    """Cuerpo ochavado de cuatro plantas, con cornisa y balaustrada de remate."""
    for (ax, ay), (bx, by) in zip(line, line[1:]):
        frame, length = span((ax, ay), (bx, by))
        part = Mesh()
        wide = min(1.25, length - .75)
        for i, (z0, z1, lo, hi) in enumerate(HIGH):
            if wide < .5:
                k.wall(part, 0, length, z0, z1, 0, [], WALL, course=.55 if i < 2 else 0)
                continue
            holes = [k.Hole(length / 2, wide, lo, hi)]
            k.wall(part, 0, length, z0, z1, 0, holes, WALL, .55, STONE, 1.3, .55 if i < 2 else 0)
            k.light(part, holes[0], .42, rng, 2, (2, 4, 4, 3)[i])
            part.box(length / 2 - wide / 2 - .15, length / 2 + wide / 2 + .15, -.12, .1, lo - .2, lo, STONE, "b")
            if i < 2:
                p.voussoirs(part, length / 2, hi, wide, 0, .55, 3, STONE)
            else:
                k.architrave(part, holes[0], 0, .14, .06)
        m.add(part, frame)
    m.sweep([(.18, 3.7), (.18, 4.6), (0, 4.8)], line, STONE, caps=False)
    for z in (7.45, 11.7):
        k.string(m, line, z, .14, .32)
    k.string(m, line, 16.7, .2, .36)
    k.cornice(m, line, 20.6, 21.9, .65, STONE, .5, True, .44)
    rail(m, line, 21.9, 22.95, every=2.2, pitch=.36, pier=.4)
    m.face([(x, y, 21.95) for x, y in line], LEAD)


def rusi():
    m, rng = Mesh(), random.Random(1893)
    a, b = at([(161.95, 1047.0), (164.3, 1031.0)])
    frame, w = span(a, b)
    part, c, t = Mesh(), w / 2, 4.7
    for x0 in (0, w - t):
        tower_bay(part, [(x0, 0), (x0 + 1.2, -.95), (x0 + t - 1.2, -.95), (x0 + t, 0)], rng)
    x0, x1 = t, w - t
    xs = [c - 2.2, c, c + 2.2]
    door = k.Hole(c, 1.6, 4.55, 7.0, .8)
    side = [k.Hole(x, .95, 5.4, 6.9) for x in (xs[0], xs[2])]
    k.wall(part, x0, x1, 4.3, 7.7, 0, [door, *side], WALL, .5, STONE, 1.3, .55)
    k.door(part, door, .3, rng, "roble", (2, 3))
    k.archivolt(part, door, 0, .3, .12)
    for h in side:
        k.light(part, h, .35, rng, 2, 2)
        p.voussoirs(part, h.x, 6.9, .95, 0, .5, 3, STONE)
    for h in windows(part, x0, x1, 7.7, 11.9, xs, 8.55, 10.9, rng, 1.15, dress=.16, course=.55, depth=.4):
        p.pediment(part, h.x, 11.12, 1.85, 0, .24, h.x == c)
    # galería de dos plantas entre columnas pareadas
    for i, (z0, z1, lo, hi) in enumerate(((11.9, 16.4, 12.9, 15.5), (16.4, 20.6, 17.3, 19.6))):
        windows(part, x0, x1, z0, z1, xs, lo, hi, rng, 1.15, y=1.1, dress=.15)
    part.box(x0, x1, -.35, 1.15, 11.75, 12.0, STONE, "bd")
    for x in (x0 + .42, c - 1.38, c - .82, c + .82, c + 1.38, x1 - .42):
        greek(part, x, .22, 12, 20.2, .27, 16, True, 0)
    for x, s in ((x0, 1), (x1, -1)):
        q = [(x, 0, 11.9), (x, 1.15, 11.9), (x, 1.15, 20.6), (x, 0, 20.6)]
        part.face(q if s > 0 else q[::-1], STONE)
    k.string(part, [(x0, 0), (x1, 0)], 11.65, .3, .3)
    k.cornice(part, [(x0, 0), (x1, 0)], 20.2, 21.9, .6, STONE, .5, True, .46)
    rail(part, [(x0, 0), (x1, 0)], 21.9, 22.95, every=2.2, pitch=.36, pier=.4)
    slope(part, [(0, .9), (w, .9)], [(0, 21.9), (.9, 23.4), (3, 24.75)])  # mansarda de la reforma
    for x in (t / 2, *xs, w - t / 2):
        k.dormer(part, x, 1.15, 22, 1.35, 2.0, rng, 1.8, "plano", face="plomo_claro")
    for x0, x1, y1 in ((0, .5, 6), (w - .5, w, 6)):  # muros medianeros con chimeneas
        part.box(x0, x1, .3, y1, 21.9, 25.6, WALL, "d")
        for i in range(3):
            p.blob(part, ((x0 + x1) / 2, 1.5 + i * 1.3, 25.9), .2, 1.6, 6, "barro")
    for x0, x1 in ((.1, c - 1.5), (c + 1.5, w - .1)):
        k.railing(part, x0, x1, -1.5, 4.35, 1.2, .16, True)
    m.add(part, frame)
    ring = at([(164.3, 1031.0), (166.4, 1030.4), (183.1, 1033.2), (187.2, 1035.1), (190.7, 1038.7), (190.0, 1043.5), (188.1, 1047.6), (181.4, 1051.2), (162.1, 1047.1)])
    floors = ((7.7, 11.9, 8.6, 10.9), (11.9, 16.9, 12.9, 15.6), (16.9, 20.3, 17.7, 19.5))
    for q0, q1, n in ((ring[2], ring[3], 1), (ring[3], ring[4], 2), (ring[4], ring[5], 2), (ring[5], ring[6], 2), (ring[6], ring[7], 3)):
        plain(m, q0, q1, floors, n, rng, foot=2.5, mat=BROWN, dress=0, w=1.2)
    blank(m, [ring[0], ring[1], ring[2]], 3, 21, BROWN)
    blank(m, [ring[7], ring[8]], 3, 21, BROWN)
    deck(m, ring, 20.3)
    block = Mesh()  # cuerpo alto hasta 17 m de fondo y cúpula de vidrio trasera
    block.box(.2, w - .2, 3.8, 18.5, 20.2, 24.7, "pizarra", "df")
    k.railing(block, .6, w - .6, 4.6, 24.7, 1.0, .5)
    block.lathe([(3.1, 20.2), (3.1, 21), (3.25, 21.05), (3.25, 21.25), (3, 21.3)], (8.4, 21.6), STONE, 14 if p.Detail.far else 28)
    block.lathe([(3 * math.cos(i * math.pi / 12), 21.3 + 1.5 * math.sin(i * math.pi / 12)) for i in range(6)] + [(.05, 22.8)], (8.4, 21.6), "vidrio_claro", 14 if p.Detail.far else 28)
    for i in range(14):
        t_ = 2 * math.pi * i / 14
        block.tube([(8.4 + 3.02 * math.cos(q) * math.cos(t_), 21.6 + 3.02 * math.cos(q) * math.sin(t_), 21.32 + 1.5 * math.sin(q)) for q in (j * math.pi / 12 for j in range(7))], .035, "blanco", 4)
    m.add(block, frame)
    return m


# ---------------------------------------------------------------- Gwydyr House
def gwydyr():
    """Cinco ventanas; cotas de la foto: rasante 4,4 y pretil 22,5."""
    m, rng = Mesh(), random.Random(1772)
    a, b, c_, d_ = at([(167.5, 1030.6), (169.5, 1010.8), (182.3, 1012.5), (180.8, 1032.9)])
    frame, w = span(a, b)
    part, c = Mesh(), w / 2
    xs = [c - 7.95, c - 4.75, c, c + 4.75, c + 7.95]
    sides = [x for x in xs if x != c]
    cells = 1.2
    for z0, z1, row, lo, hi, rows in ((4.4, 9.9, sides, 5.8, 8.6, 4), (9.9, 14.9, sides, 10.75, 13.75, 4), (14.9, 19.0, xs, 15.8, 17.9, 4), (19.0, 22.2, xs, 19.95, 21.25, 2)):
        holes = [k.Hole(x, 1.36, lo, hi) for x in row]
        middle = [k.Hole(c, 3.3, 4.5, 9.8)] if z0 < 5 else [k.Hole(c, 3.1, 10.0, 14.85)] if z0 < 10 else []
        k.wall(part, 0, w, z0, z1, 0, [*holes, *middle], BROWN, .3, "blanco", cells)
        for h in holes:  # cajones de ventana pintados, casi a haces
            k.light(part, h, .1, rng, 3, rows)
            k.architrave(part, h, .02, .1, .03, mat="blanco", sill=False)
            part.box(h.x - .85, h.x + .85, -.12, .1, lo - .16, lo, STONE, "b")
    # portada: arco sobre la puerta entre columnas dóricas, con luces laterales
    door = k.Hole(c, 1.25, 5.3, 8.25, .62)
    lights = [k.Hole(c + s * 1.12, .42, 6.3, 8.1) for s in (-1, 1)]
    k.wall(part, c - 1.65, c + 1.65, 4.4, 9.8, .12, [door, *lights], STONE, .35, STONE, 1)
    k.door(part, door, .35, rng, "roble", (2, 4))
    k.archivolt(part, door, .12, .2, .06, True, legs=False)
    for h in lights:
        k.light(part, h, .35, rng, 1, 4)
    for x in (c - 1.55, c - .78, c + .78, c + 1.55):
        part.lathe([(.2, 5.3), (.2, 5.4), (.16, 5.48), (.15, 6.5), (.125, 7.95), (.13, 8.0), (.17, 8.08), (.19, 8.12), (.19, 8.2)], (x, -.1), STONE, 8 if p.Detail.far else 14)
        part.box(x - .22, x + .22, -.32, .12, 8.2, 8.32, STONE, "b")
        part.box(x - .22, x + .22, -.32, .12, 4.4, 5.3, STONE, "b")
    part.sweep([(0, 9.0), (.05, 9.05), (.05, 9.2), (.02, 9.25), (.02, 9.6), (.2, 9.72), (.3, 9.8), (.3, 9.92), (0, 9.98)], [(c - 1.8, .1), (c - 1.8, -.3), (c + 1.8, -.3), (c + 1.8, .1)], STONE)
    for i in range(9):  # estrías y rosetas del friso
        k.rosette(part, c - 1.5 + 3 * i / 8, 9.42, -.32, .11)
    steps(part, c - 1.75, c + 1.75, -.3, 4.4, 5.3, .32, 6)
    # serliana de la planta principal, con balaustrada debajo
    arch = k.Hole(c, 1.36, 10.95, 14.1, .68)
    pair = [k.Hole(c + s * 1.18, .5, 10.95, 13.75) for s in (-1, 1)]
    k.wall(part, c - 1.55, c + 1.55, 10, 14.85, 0, [arch, *pair], STONE, .3, STONE, 1)
    k.light(part, arch, .2, rng, 3, 4)
    for h in pair:
        k.light(part, h, .2, rng, 1, 4)
    k.archivolt(part, arch, 0, .16, .08, True, legs=False)
    for x in (c - 1.55, c - .81, c + .81, c + 1.55):
        part.lathe([(.17, 10.95), (.17, 11.03), (.13, 11.1), (.125, 12.2), (.1, 13.5), (.11, 13.55), (.16, 13.66), (.16, 13.75)], (x, -.12), STONE, 8 if p.Detail.far else 12)
    for x0, x1 in ((c - 1.8, c - .68), (c + .68, c + 1.8)):
        part.sweep([(0, 13.75), (.04, 13.8), (.04, 14), (.18, 14.12), (.24, 14.2), (.24, 14.3), (0, 14.34)], [(x0, 0), (x0, -.26), (x1, -.26), (x1, 0)], STONE)
    part.box(c - 1.75, c + 1.75, -.3, 0, 9.98, 10.15, STONE, "b")
    part.box(c - 1.75, c + 1.75, -.32, 0, 10.75, 10.92, STONE, "b")
    for i in range(12):
        p.baluster(part, c - 1.4 + 2.8 * i / 11, -.16, 10.15, 10.75, 6)
    for x in (c - 1.62, c + 1.62):
        part.box(x - .13, x + .13, -.3, 0, 10.15, 10.75, STONE, "b")
    h = k.Hole(c, 1.36, 15.8, 17.9)  # marco con orejas y volutas de la segunda
    k.architrave(part, h, 0, .24, .1, .14)
    for s in (-1, 1):
        k.console(part, c + s * .95, 16.4, 0, .55, .16, w=.2)
    k.string(part, [(0, 0), (c - 1.85, 0)], 9.55, .08, .24)
    k.string(part, [(c + 1.85, 0), (w, 0)], 9.55, .08, .24)
    k.string(part, [(0, 0), (c - 1.8, 0)], 10.5, .08, .2)
    k.string(part, [(c + 1.8, 0), (w, 0)], 10.5, .08, .2)
    k.cornice(part, [(0, 3), (0, 0), (w, 0), (w, 3)], 18.5, 19.5, .5, STONE, .45, True, .4)
    part.sweep([(0, 21.9), (.2, 22), (.28, 22.12), (.28, 22.3), (0, 22.34), (0, 22.55), (-.4, 22.56)], [(0, 3), (0, 0), (w, 0), (w, 3)], STONE, caps=False)
    # patio inglés con reja
    for x0, x1 in ((.15, c - 1.9), (c + 1.9, w - .15)):
        part.box(x0, x1, -1.75, -1.55, 4.2, 4.62, STONE, "d")
        k.railing(part, x0, x1, -1.65, 4.6, 1.35, .15, True)
    for x in (c - 1.95, c + 1.95):
        part.tube([(x, -1.7, 4.6), (x, -1.7, 7.0)], .05, "hierro", 6)
        p.blob(part, (x, -1.7, 7.25), .2, 1.2, 8, "cristal_farola")
    m.add(part, frame)
    floors = ((4.4, 9.9, 5.8, 8.6), (9.9, 14.9, 10.75, 13.75), (14.9, 19.0, 15.8, 17.9), (19.0, 22.5, 19.95, 21.25))
    plain(m, b, c_, floors, 3, rng, mat=BROWN, dress=0, w=1.2, cols=3)
    plain(m, c_, d_, floors, 5, rng, foot=2.5, mat=BROWN, dress=0, w=1.2, cols=3)
    blank(m, [d_, a], 3, 22.5, BROWN)
    deck(m, [a, b, c_, d_], 22.45)
    roof = Mesh()
    for x, y in ((3, 4), (10.8, 2.2), (16.2, 8)):
        k.chimney(roof, x, y, 22.3, 25.2, 2.6, .9, BROWN, 6)
    roof.box(6, 14.5, 6, 10.4, 22.3, 23.6, LEAD, "d")
    m.add(roof, frame)
    return m


def build(define, put):
    define("paymaster", paymaster(), shift())
    define("rusi", rusi(), shift())
    define("gwydyr_house", gwydyr(), shift())
