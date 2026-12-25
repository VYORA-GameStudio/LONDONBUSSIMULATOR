"""Horse Guards (proyecto de William Kent, obra de Vardy y Robinson, 1750-1759).

Vanos y proporciones contados sobre una fotografía aérea del ministerio (OGL); plantas de Overture y alturas de LiDAR.
Local: X de sur (0) a norte sobre la línea de Whitehall, exterior hacia -Y, eje de simetría en X=C. El frente a Horse Guards Parade
sale de la ficha de Historic England y de dos fotos pequeñas de Commons: ritmo y alturas medidos sobre ellas; molduras, estimadas.
"""
import math
import random

from mathutils import Matrix

import kit as k
import parts as p
from kit import Hole
from mesh import Mesh
from parts import DARK, IRON, LEAD, RUSTIC, STONE, WALL

SLATE = "pizarra"
C = 44.0
STRING, SILL, CORNICE = 5.0, 5.75, 13.1  # imposta, antepecho del principal y cornisa común
ATTIC, PEAK = 17.0, 19.2  # torres
WING_TOP = 10.2
GLYPHS = {"I": [((0, 0), (0, 1))], "V": [((-.045, 1), (0, 0)), ((.045, 1), (0, 0))], "X": [((-.045, 0), (.045, 1)), ((-.045, 1), (.045, 0))]}


def turn(x, y, side):
    """Lleva una fachada local a otra orientación: 'n' mira al norte (+X), 's' al sur, 'o' al oeste."""
    angle = {"e": 0, "n": math.pi / 2, "s": -math.pi / 2, "o": math.pi}[side]
    return Matrix.Translation((x, y, 0)) @ Matrix.Rotation(angle, 4, "Z")


def recess(m, x, w, spring, z0, y, depth, mat, x0, x1, z1, course=.45):
    """Paño con nicho de medio punto sin fondo; devuelve el plano del fondo."""
    h = Hole(x, w, z0, spring, w / 2)
    k.wall(m, x0, x1, z0, z1, y, [h], mat, depth, course=course, joint=.03)
    return h, y + depth


def arched(m, x, x0, x1, z1, y, rng, w=2.3, glass=1.2, door=False, course=.42, leaf="blanco"):
    """Planta baja: ventana (o puerta) de medio punto dentro de un arco rehundido."""
    h, b = recess(m, x, w, 2.35, 0, y, .32, RUSTIC, x0, x1, z1, course)
    inner = Hole(x, glass, .1 if door else 1.15, 2.45, glass / 2)
    outer = h.box
    k.wall(m, outer[0], outer[1], 0, outer[3], b, [inner], WALL, .3, cell=2)
    if door:
        k.door(m, inner, b + .18, rng, leaf, (2, 3))
    else:
        k.light(m, inner, b + .2, rng, 3, 4)
        m.box(x - glass / 2 - .1, x + glass / 2 + .1, b - .08, b + .05, 1.02, 1.15, STONE, "b")
    m.box(x - .15, x + .15, y - .1, y + .05, 2.35 + w / 2 - .06, 2.35 + w / 2 + .42, STONE, "b")


def string(m, path, z=STRING):
    m.sweep([(0, z - .05), (.06, z), (.1, z + .22), (.03, z + .26), (.03, z + .62), (.12, z + .66), (.12, z + .75), (0, z + .78)], path, STONE, caps=False)


def crown(m, path, z=CORNICE, out=.5):
    k.cornice(m, path, z - .75, z, out, brackets=.42, frieze=.2)


def noble(m, x, x0, x1, y, rng, niche=False, balusters=True, hood=True, z1=10.35, sill=6.35, top=8.75, spring=8.35, pediment=False):
    """Planta principal: ventana con guardapolvo, o con frontón dentro de un gran nicho (`niche`)."""
    b = y
    z0 = STRING + .75
    if niche:
        h, b = recess(m, x, 3.0, spring, z0, y, .4, WALL, x0, x1, z1)
        hole = Hole(x, 1.25, sill, top - .15)
        k.wall(m, h.box[0], h.box[1], z0, h.box[3], b, [hole], WALL, .3, cell=2)
        k.ring(m, x, spring, 1.5, 1.5, .22, y - .05, .05, STONE)
        m.box(x - .16, x + .16, y - .14, y + .05, spring + 1.45, spring + 1.95, STONE, "b")
    else:
        hole = Hole(x, 1.25, sill, top)
        k.wall(m, x0, x1, z0, z1, y, [hole], WALL, .3, course=.45, joint=.018)
    k.light(m, hole, b + .2, rng, 3, 5)
    k.architrave(m, hole, b, .2, .08)
    if niche:
        gable(m, x, hole.box[3] + .28, 1.95, b)
    elif pediment:
        gable(m, x, hole.box[3] + .25, 2.05, b, .28, .55)
    elif hood:
        k.hood(m, x, 2.0, hole.box[3] + .3, b, .3)
    if balusters:
        m.box(x - .95, x + .95, y - .1, b + .05, sill - .2, sill - .08, STONE, "b")
        for i in range(6):
            p.baluster(m, x - .55 + 1.1 * i / 5, y - .02 if not niche else b - .1, z0, sill - .2, 6)
        for s in (-1, 1):
            m.box(x + s * .8 - .12, x + s * .8 + .12, y - .08 if not niche else b - .2, b + .05, z0, sill - .2, STONE, "bdt")


def venetian(m, x, x0, x1, y, rng, w=3.5, z1=CORNICE - .7):
    """Ventana veneciana inscrita en un gran arco rehundido, con balaustres ciegos bajo el antepecho."""
    z0, sill, bar, spring = STRING + .75, 6.5, 8.9, 9.35
    h, b = recess(m, x, w, spring, z0, y, .38, WALL, x0, x1, z1)
    side = w / 2 - .56  # eje de los huecos laterales
    mid, sides = Hole(x, 1.3, sill, spring, .65), [Hole(x + s * side, .5, sill, bar) for s in (-1, 1)]
    k.wall(m, h.box[0], h.box[1], z0, h.box[3], b, [sides[0], mid, sides[1]], WALL, .28, cell=2)
    k.light(m, mid, b + .18, rng, 4, 5)
    for q in sides:
        k.light(m, q, b + .18, rng, 1, 5)
        m.sweep([(0, bar), (.08, bar + .02), (.08, bar + .14), (.12, bar + .16), (.12, bar + .3), (.24, bar + .38), (.24, bar + .45), (0, bar + .47)],
                [(q.x - .3, b + .02), (q.x - .3, b), (q.x + .34, b), (q.x + .34, b + .02)] if q.x < x else [(q.x - .34, b + .02), (q.x - .34, b), (q.x + .3, b), (q.x + .3, b + .02)], STONE)
        for e in (-.36, .36):  # pilastrillas a los lados de cada hueco
            m.box(q.x + e - .1, q.x + e + .1, b - .09, b + .02, sill, bar, STONE, "bd")
    k.ring(m, x, spring, .65, .65, .2, b - .09, .09, STONE)
    k.ring(m, x, spring, w / 2, w / 2, .24, y - .05, .05, STONE)
    m.box(x - .15, x + .15, y - .13, y + .05, spring + w / 2 - .05, spring + w / 2 + .42, STONE, "b")
    m.box(x - w / 2 + .02, x + w / 2 - .02, b - .16, b + .05, sill - .18, sill, STONE, "b")
    for a, width, n in ((x, 1.3, 7), (x - side, .5, 3), (x + side, .5, 3)):
        for i in range(n):
            p.baluster(m, a - width / 2 + width * (i + .5) / n, b - .06, z0, sill - .18, 6)


def pediment(m, w, z, rise, back, roof=LEAD, y=.02, out=.5):
    """Frontón de remate con cornisa inclinada; la cubierta sigue hasta `back`."""
    c = w / 2
    m.face([(0, y, z), (w, y, z), (c, y, z + rise)], WALL)
    for s in (-1, 1):
        a = c + s * (c + out)
        for (y0, d0), (y1, d1) in (((.02, -.3), (-.2, -.24)), ((-.2, -.24), (-.42, -.2)), ((-.42, -.2), (-out, .02)), ((-out, .02), (-out, .16)), ((-out, .16), (back, .2))):
            q = [(a, y0, z + d0 + .1), (c, y0, z + rise + d0 + .25), (c, y1, z + rise + d1 + .25), (a, y1, z + d1 + .1)]
            m.face(q if s < 0 else q[::-1], STONE if y1 < 1 else roof)


def foot(m, path):
    """Zócalo que baja hasta el suelo de la explanada, unos 30 cm más bajo que el patio."""
    m.sweep([(.1, -.9), (.1, .42), (0, .48)], path, STONE, caps=False)


def gable(m, x, z, w, y, out=.24, rise=None):
    """Frontón triangular."""
    h, rise = w / 2, rise or w * .24
    m.sweep([(0, z), (out * .4, z + .05), (out, z + .08), (out, z + .16), (0, z + .18)], [(x - h, y + .05), (x - h, y), (x + h, y), (x + h, y + .05)], STONE)
    m.face([(x - h, y - .02, z + .16), (x + h, y - .02, z + .16), (x, y - .02, z + .16 + rise)], STONE)
    for s in (-1, 1):
        a, b = (x + s * (h + out), z + .14), (x, z + .16 + rise)
        for (y0, d0), (y1, d1) in (((-.02, -.02), (-out, .02)), ((-out, .02), (-out, .14)), ((-out, .14), (.1, .16))):
            q = [(a[0], y + y0, a[1] + d0), (b[0], y + y0, b[1] + d0), (b[0], y + y1, b[1] + d1), (a[0], y + y1, a[1] + d1)]
            m.face(q if s < 0 else q[::-1], STONE)


def small(m, x, x0, x1, z0, z1, lo, hi, y, rng, framed=True, w=1.2):
    """Ventana menor, casi cuadrada."""
    holes = [Hole(q, w, lo, hi) for q in (x if isinstance(x, (list, tuple)) else [x])]
    k.wall(m, x0, x1, z0, z1, y, holes, WALL, .3, course=.45, joint=.018)
    for h in holes:
        k.light(m, h, y + .2, rng, 3, 3 if hi - lo < 1.6 else 5)
        if framed:
            k.architrave(m, h, y, .2, .07)


def tower_face(m, w, rng, full=True, lower=True, parade=False):
    """Cara de torre: arco, nicho con frontón, ventana cuadrada y ático."""
    x = w / 2
    if lower and parade and full:  # hacia la explanada: arco ciego y veneciana, sin ventana en la segunda planta
        h, b = recess(m, x, 2.5, 2.35, 0, 0, .3, RUSTIC, 0, w, STRING, .42)
        m.face([(q, b, z) for q, z in ((h.box[0], -.05), (h.box[1], -.05), (h.box[1], h.box[3]), (h.box[0], h.box[3]))], WALL)
        venetian(m, x, 0, w, 0, rng, 3.3)
    elif lower:
        if full:
            arched(m, x, 0, w, STRING, 0, rng)
            noble(m, x, 0, w, 0, rng, True)
        else:
            k.wall(m, 0, w, 0, STRING, 0, [], RUSTIC, course=.42, joint=.04)
            noble(m, x, 0, w, 0, rng, False, False, False)
    if lower and not (parade and full):
        small(m, x, 0, w, 10.35, CORNICE - .7, 10.75, 11.95, 0, rng)
    small(m, x, 0, w, CORNICE, ATTIC, 14.45, 15.6, .12, rng, False, 1.1)


def tower(w=5.8, d=6.9, parade=False):
    """Torre de esquina del cuerpo central: tres plantas, ático y cubierta de pizarra a cuatro aguas."""
    m, rng = Mesh(), random.Random(1750)
    for side, x, y, length, full in (("e", 0, 0, w, True), ("n", w, 0, d, False), ("s", 0, d, d, False), ("o", w, d, w, False)):
        f = Mesh()
        tower_face(f, length, rng, full, side != "o", parade)
        m.add(f, turn(x, y, side))
    plan = [(0, d), (0, 0), (w, 0), (w, d)]
    if parade:
        foot(m, plan)
    else:
        m.box(-.12, w + .12, -.12, d, -.4, .5, STONE, "bdt")
    string(m, plan)
    crown(m, plan)
    inner = [(.12, .12), (w - .12, .12), (w - .12, d - .12), (.12, d - .12)]
    m.sweep([(0, ATTIC - .1), (.08, ATTIC), (.3, ATTIC + .12), (.34, ATTIC + .3), (-.1, ATTIC + .5)], inner, STONE, closed=True, caps=False)
    c, e = (w / 2, d / 2), ATTIC + .42
    corners = [(-.1, -.1), (w + .1, -.1), (w + .1, d + .1), (-.1, d + .1)]
    for a, b in zip(corners, corners[1:] + corners[:1]):
        m.face([(*a, e), (*b, e), (*c, PEAK)], SLATE)
        m.tube([(*a, e + .03), (*c, PEAK + .03)], .07, LEAD, 5)
    return m


def centre():
    """Cuerpo central de 12,3 m: tres arcos, tres ventanas, frontón con las armas reales y sus dos enlaces."""
    m, rng, w = Mesh(), random.Random(1753), 12.3
    c = w / 2
    pitch = 3.95
    arches = [Hole(c - pitch, 1.65, 0, 2.7, .825), Hole(c, 3.75, 0, 2.2, 1.875), Hole(c + pitch, 1.65, 0, 2.7, .825)]
    k.wall(m, 0, w, 0, STRING, 0, arches, RUSTIC, 1.0, RUSTIC, course=.42, joint=.045)
    for h in arches:
        a, b, _, top = h.box
        for s in (a, b):  # impostas
            m.box(s - .12, s + .12, -.07, .9, h.spring - .16, h.spring, STONE, "b")
        if h.w < 2:
            m.box(h.x - .75, h.x + .75, -.07, .05, top + .35, top + .95, STONE, "b")
        else:
            m.box(h.x - .24, h.x + .24, -.32, .05, top - .15, STRING, STONE, "b")
    passage(m, arches, rear_arches(c))
    noble(m, c - pitch, 0, 2.2 + 2.15, 0, rng)
    noble(m, c, 2.2 + 2.15, w - 4.35, 0, rng, True)
    noble(m, c + pitch, w - 4.35, w, 0, rng)
    small(m, [c - pitch, c, c + pitch], 0, w, 10.35, CORNICE - .7, 10.75, 11.95, 0, rng)
    for x, side in ((0, "s"), (w, "n")):  # costados del resalte
        f = Mesh()
        for z0, z1, mat in ((0, STRING, RUSTIC), (STRING + .75, CORNICE - .7, WALL)):
            k.wall(f, 0, 2.55, z0, z1, 0, [], mat, course=.45, joint=.03)
        m.add(f, turn(x, 2.55 if side == "s" else 0, side))
    plan = [(0, 2.55), (0, 0), (w, 0), (w, 2.55)]
    string(m, plan)
    crown(m, plan)
    pediment(m, w, CORNICE, 2.75, 9)
    arms(m, c, CORNICE + .95)
    # enlaces retranqueados con las torres
    for x0, x1 in ((-3.35, 0), (w, w + 3.35)):
        x = (x0 + x1) / 2
        arched(m, x, x0, x1, STRING, 2.5, rng, 1.75, 1.15, True)
        noble(m, x, x0, x1, 2.5, rng, False, False, False)
        small(m, x, x0, x1, 10.35, CORNICE - .7, 10.75, 11.95, 2.5, rng, False)
        string(m, [(x0, 2.5), (x1, 2.5)])
        crown(m, [(x0, 2.5), (x1, 2.5)])
        k.balustrade(m, (x0, x1), 2.8, CORNICE, 1.25, (), .27, pier=.3)
        m.face([(x0, 4.4, CORNICE + .3), (x1, 4.4, CORNICE + .3), (x1, 6.4, CORNICE + 2.1), (x0, 6.4, CORNICE + 2.1)], SLATE)
    for x in (-.35, w + .35):  # chimeneas altas a los lados del frontón
        for y in (4.4, 10.0):
            k.chimney(m, x, y, CORNICE, CORNICE + 5.4, 1.0, .8, STONE, 1)
    for x, s in ((-1.9, -1), (w + 1.9, 1)):
        m.lathe([(.06, CORNICE + 2), (.04, CORNICE + 9.5), (.01, CORNICE + 9.6)], (x, 11), "blanco", 7)
    # azotea del cuerpo central y frente de respeto a la Parade
    m.face([(-3.4, 2.6, CORNICE + .1), (w + 3.4, 2.6, CORNICE + .1), (w + 3.4, 23, CORNICE + .1), (-3.4, 23, CORNICE + .1)], LEAD)
    return m


def rear_arches(c):
    """Los tres arcos del pasadizo hacia la explanada, más juntos que los del patio."""
    return [Hole(c - 3.53, 1.6, 0, 2.55, .8), Hole(c, 3.3, 0, 2.4, 1.65), Hole(c + 3.53, 1.6, 0, 2.55, .8)]


def passage(m, front, back, y0=.96, y1=22.54):
    """Tres naves abovedadas de lado a lado, con arcos fajones; interior estimado."""
    stops = [y0 + (y1 - y0) * i / 5 for i in range(6)]
    for a, b in zip(front, back):
        def outline(y, shrink=.02):  # un poco más estrecha que el arco, para que no se abran rendijas
            t = (y - y0) / (y1 - y0)
            pts = [(q.x + (q.w / 2 - shrink) * u, q.spring + (q.rise - shrink) * v) for q in (a, b) for u, v in [(-math.cos(math.pi * i / 12), math.sin(math.pi * i / 12)) for i in range(13)]]
            mix = [(u0 * (1 - t) + u1 * t, v0 * (1 - t) + v1 * t) for (u0, v0), (u1, v1) in zip(pts[:13], pts[13:])]
            return [(mix[0][0], -.9), *mix, (mix[-1][0], -.9)]
        for ya, yb in zip(stops, stops[1:]):
            m.grid([[(x, y, z) for x, z in outline(y)] for y in (ya, yb)], WALL, smooth=False)
        for y in stops[1:-1]:
            lo, hi, out = outline(y, .1), outline(y, .1), outline(y)
            m.grid([[(x, y - .3, z) for x, z in out], [(x, y - .3, z) for x, z in lo], [(x, y + .3, z) for x, z in hi], [(x, y + .3, z) for x, z in out]], STONE, smooth=False)


def arms(m, x, z):
    """Armas reales entre dos soportes, en relieve esquemático."""
    p.cartouche(m, x, z, -.05, 1.35, 1.1)
    if p.Detail.far:
        for s in (-1, 1):
            m.box(x + s * 1.15 - .5, x + s * 1.15 + .5, -.2, .02, z - .6, z + .2, STONE, "b")
        return
    for q in range(5):  # corona
        p.blob(m, (x + (q - 2) * .13, -.18, z + .82 + .06 * (2 - abs(q - 2))), .075, 1.1, 6)
    for s in (-1, 1):
        body = [(x + s * .62, -.16, z + .32), (x + s * .95, -.2, z + .02), (x + s * 1.35, -.18, z - .3), (x + s * 1.75, -.12, z - .52)]
        m.tube(body, lambda t: .2 - .07 * t, STONE, 7)
        p.blob(m, (x + s * .62, -.24, z + .52), .19, 1.1, 9)
        for a, b in (((.8, .2), (.5, -.12)), ((1.0, -.02), (.72, -.42)), ((1.4, -.3), (1.1, -.62)), ((1.65, -.46), (1.45, -.68))):
            m.tube([(x + s * a[0], -.22, z + a[1]), (x + s * b[0], -.26, z + b[1])], .065, STONE, 5)
        m.tube([(x + s * 1.75, -.12, z - .5), (x + s * 2.1, -.12, z - .3), (x + s * 1.95, -.12, z - .02)], .045, STONE, 5)


def turret():
    """Torrecilla ochavada del reloj: basamento, cuerpo de lunetos con volutas, reloj, cúpula, linterna y veleta."""
    m = Mesh()

    def octagon(r):
        return [(r / math.cos(math.pi / 8) * math.cos(math.pi / 8 + i * math.pi / 4), r / math.cos(math.pi / 8) * math.sin(math.pi / 8 + i * math.pi / 4)) for i in range(8)]

    def faces(r, build):
        for i in range(8):
            f = Mesh()
            build(f, i, r * math.tan(math.pi / 8))
            m.add(f, Matrix.Rotation(i * math.pi / 4, 4, "Z") @ Matrix.Translation((0, -r, 0)))

    def ring(r, profile, mat=STONE):
        m.sweep(profile, octagon(r), mat, closed=True, caps=False)

    def lunette(z, w):
        def build(f, i, h):
            hole = Hole(0, w, z, z, w / 2)
            top = z + 1.45
            k.wall(f, -h, h, z - .85, top, 0, [hole] if i % 2 == 0 else [], WALL, .25, cell=2)
            if i % 2 == 0:
                f.face([(a, .2, b) for a, b in hole.curve[::-1]], p.GLASS)
                f.face([(a, .5, b) for a, b in hole.curve[::-1]], DARK)
                k.ring(f, 0, z, w / 2, w / 2, .12, -.05, .05, STONE)
                for s in (-.22, .22):
                    f.box(s * w - .03, s * w + .03, .12, .19, z, z + w * .42, "blanco", "b")
                f.box(-w / 2 - .1, w / 2 + .1, -.07, .05, z - .1, z, STONE, "b")
        return build
    faces(3.75, lunette(14.5, 1.5))
    ring(3.75, [(0, 15.95), (.08, 16.0), (.26, 16.1), (.26, 16.25), (-.3, 16.3)])
    faces(3.45, lunette(17.1, 1.5))
    for i in range(8):  # ménsulas en las aristas
        f = Mesh()
        f.polygon([(0, 16.25), (.62, 16.25), (.62, 16.6), (.34, 16.95), (.2, 17.6), (.32, 18.15), (.3, 18.5), (0, 18.5)], -.24, .24, STONE, True)
        m.add(f, Matrix.Rotation(math.pi / 8 + i * math.pi / 4, 4, "Z") @ Matrix.Translation((3.55, 0, 0)))
    ring(3.45, [(0, 18.5), (.1, 18.55), (.32, 18.68), (.32, 18.82), (-.4, 18.9)])

    def clock(f, i, h):
        f.wall(-h, h, 18.85, 23.35, 0, [], WALL, 1.5)
        f.box(-h, h, -.06, .05, 18.85, 19.5, STONE, "bd")
        if i in (0, 4):
            dial(f, 0, 21.4)
        elif i % 2 == 0 or not p.Detail.far:
            ox, r = 0, .5
            curve = [(ox + r * .8 * math.cos(t), 21.55 + r * 1.1 * math.sin(t)) for t in (2 * math.pi * q / 18 for q in range(18))]
            f.face([(a, -.015, b) for a, b in curve], DARK)
            f.tube([(a, -.04, b) for a, b in curve + curve[:1]], .06, STONE, 5)
    faces(3.1, clock)
    for i in range(8):  # pilastras de arista con voluta al pie
        f = Mesh()
        f.polygon([(0, 18.85), (.5, 18.85), (.46, 19.2), (.2, 19.6), (.12, 20.1), (.12, 23.1), (0, 23.1)], -.3, .3, STONE, True)
        m.add(f, Matrix.Rotation(math.pi / 8 + i * math.pi / 4, 4, "Z") @ Matrix.Translation((3.3, 0, 0)))
    ring(3.1, [(0, 23.1), (.14, 23.15), (.2, 23.3), (.46, 23.42), (.46, 23.58), (.05, 23.75)])
    dome = [(3.12, 23.7), (3.12, 24.1), (3.0, 24.6), (2.72, 25.2), (2.25, 25.75), (1.75, 26.1), (1.6, 26.2)]
    for (r0, z0), (r1, z1) in zip(dome, dome[1:]):
        a, b = octagon(r0), octagon(r1)
        for i in range(8):
            j = (i + 1) % 8
            m.face([(*a[i], z0), (*a[j], z0), (*b[j], z1), (*b[i], z1)], LEAD)
    for i in range(8):
        m.tube([(*octagon(r)[i], z) for r, z in dome[1:]], .06, LEAD, 5)
    ring(1.5, [(.15, 26.15), (.2, 26.3), (.2, 26.5), (0, 26.55)])

    def lantern(f, i, h):
        if i % 2 == 0:
            k.wall(f, -h, h, 26.5, 28.75, 0, [Hole(0, h * 1.5, 26.75, 27.8, h * .75)], STONE, .3)
        else:
            f.wall(-h, h, 26.5, 28.75, 0, [], STONE)
            f.box(-h * .55, h * .55, -.02, 0, 26.85, 28.2, DARK, "b")
    faces(1.38, lantern)
    m.lathe([(.42, 27.0), (.38, 27.15), (.26, 27.5), (.2, 27.75), (.02, 27.85)], (0, 0), "bronce", 12)
    ring(1.38, [(0, 28.7), (.1, 28.75), (.28, 28.88), (.28, 29.0), (0, 29.05)])
    cap = [(1.4, 29.0), (1.34, 29.4), (1.1, 29.8), (.7, 30.1), (.25, 30.3), (.12, 30.45)]
    for (r0, z0), (r1, z1) in zip(cap, cap[1:]):
        a, b = octagon(r0), octagon(r1)
        for i in range(8):
            j = (i + 1) % 8
            m.face([(*a[i], z0), (*a[j], z0), (*b[j], z1), (*b[i], z1)], LEAD)
    m.lathe([(.12, 30.4), (.07, 30.6), (.07, 30.75), (.3, 31.0), (.36, 31.25), (.28, 31.5), (.07, 31.7), (.05, 33.2), (.12, 33.3), (.01, 33.45)], (0, 0), "dorado", 12)
    m.polygon([(-.55, 32.45), (.15, 32.4), (1.1, 32.3), (.85, 32.6), (1.15, 32.95), (.15, 32.85), (-.55, 32.6)], -.02, .02, "dorado", True)
    return m


def dial(f, x, z, r=1.13):
    """Esfera de 7 pies y 5 pulgadas, sobre la piedra, con cifras y agujas doradas (parada a las diez y diez)."""
    n = 16 if p.Detail.far else 48
    pts = lambda q: [(x + q * math.cos(2 * math.pi * i / n), z + q * math.sin(2 * math.pi * i / n)) for i in range(n)]  # noqa: E731
    f.face([(a, -.05, b) for a, b in pts(r)], STONE)
    for q in (r, r * .7):
        f.tube([(a, -.06, b) for a, b in pts(q) + pts(q)[:1]], .02, "dorado", 4)
    numerals = ("XII", "I", "II", "III", "IIII", "V", "VI", "VII", "VIII", "IX", "X", "XI")
    for i, word in enumerate(numerals):
        if p.Detail.far and i % 3:
            continue
        t = math.pi / 2 - i * math.pi / 6
        ux, uz, tx, tz = math.cos(t), math.sin(t), math.sin(t), -math.cos(t)
        strokes, cursor = [], 0.0
        for letter in word:
            wide = .045 if letter == "I" else .11
            strokes += [(cursor + wide / 2, stroke) for stroke in GLYPHS[letter]]
            cursor += wide
        for off, ((a0, b0), (a1, b1)) in strokes:
            q = []
            for a, b in ((a0, b0), (a1, b1)):
                s, h = off + a - cursor / 2, r * .75 + b * r * .2
                q.append((x + ux * h + tx * s, -.065, z + uz * h + tz * s))
            f.tube(q, .014, "dorado", 4)
    for angle, length, wide in ((math.pi / 2 + math.pi / 3 - .09, .58, .05), (math.pi / 2 - math.pi / 3, .92, .035)):
        ux, uz = math.cos(angle), math.sin(angle)
        hand = [(x - ux * .15 + uz * wide, -.09, z - uz * .15 - ux * wide), (x + ux * length, -.09, z + uz * length), (x - ux * .15 - uz * wide, -.09, z - uz * .15 + ux * wide)]
        f.face(hand, "dorado")
        f.face(hand[::-1], "dorado")


def wing():
    """Pabellón sur de Whitehall (26,1 × 11,4 m); el norte es su reflejo. Siete vanos, con los tres centrales en resalte."""
    m, rng, w, d = Mesh(), random.Random(1751), 26.1, 11.4
    a, b, out = 7.6, 18.7, .5
    parts = [(0, a, 0, 2), (a, b, -out, 3), (b, w, 0, 2)]

    def level(f, x0, x1, y, n, centre=False):
        step = (x1 - x0) / n
        for i in range(n):
            x, lo, hi = x0 + step * (i + .5), x0 + step * i, x0 + step * (i + 1)
            arched(f, x, lo, hi, STRING, y, rng, 2.4)
            mid = centre and i == n // 2
            noble(f, x, lo, hi, y, rng, False, mid, mid, WING_TOP - .7, 6.35, 8.85)
    for x0, x1, y, n in parts:
        level(m, x0, x1, y, n, n == 3)
    for x, s in ((a, "s"), (b, "n")):
        f = Mesh()
        for z0, z1, mat in ((0, STRING, RUSTIC), (STRING + .75, WING_TOP - .7, WALL)):
            f.wall(0, out, z0, z1, 0, [], mat)
        m.add(f, turn(x, 0 if s == "s" else -out, s))
    north, south, rear = Mesh(), Mesh(), Mesh()
    level(north, 0, d, 0, 3, True)
    level(south, 0, d, 0, 3)
    for z0, z1 in ((0, STRING), (STRING + .75, WING_TOP - .7)):
        rear.wall(0, w, z0, z1, 0, [], WALL, 4)
    m.add(north, turn(w, 0, "n"))
    m.add(south, turn(0, d, "s"))
    m.add(rear, turn(w, d, "o"))
    plan = [(0, 0), (a, 0), (a, -out), (b, -out), (b, 0), (w, 0), (w, d), (0, d)]
    for profile in ([(0, STRING - .05), (.06, STRING), (.1, STRING + .22), (.03, STRING + .26), (.03, STRING + .62), (.12, STRING + .66), (.12, STRING + .75), (0, STRING + .78)],
                    [(0, WING_TOP - .75), (.05, WING_TOP - .6), (.12, WING_TOP - .5), (.4, WING_TOP - .3), (.5, WING_TOP - .12), (.5, WING_TOP), (-.3, WING_TOP + .08)]):
        m.sweep(profile, plan, STONE, closed=True, caps=False)
    m.sweep([(.1, -.4), (.1, .5), (0, .56)], plan, STONE, closed=True, caps=False)
    # cubierta de pizarra a cuatro aguas con limas de plomo; cumbrera a 13,6 m (LiDAR)
    z, r = WING_TOP + .05, 13.7
    q = [(-.2, -.2, z), (w + .2, -.2, z), (w + .2, d + .2, z), (-.2, d + .2, z)]
    e, f = (d / 2, d / 2, r), (w - d / 2, d / 2, r)
    for face in ([q[0], q[1], f, e], [q[1], q[2], f], [q[2], q[3], e, f], [q[3], q[0], e]):
        m.face(face, SLATE)
    for u, v in ((q[0], e), (q[3], e), (q[1], f), (q[2], f), (e, f)):
        m.tube([(c0, c1, c2 + .04) for c0, c1, c2 in (u, v)], .09, LEAD, 5)
    for x in (w * .3, w * .7):
        k.dormer(m, x, 2.0, WING_TOP + 1.1, 1.5, 1.35, rng, 2.2, "plano", "blanco", STONE, 3)
    for x in (w * .4, w * .6):
        k.chimney(m, x, d / 2, 12.6, 16.2, 1.5, .8, STONE, 3)
    m.lathe([(.06, 11.5), (.04, 19), (.01, 19.1)], (w - 1.6, 3.2), "blanco", 7)
    # verja del foso en la acera
    k.railing(m, .2, w - .2, -2.0, .0, 1.5, .14, True, 1.5)
    return m


def link():
    """Cuerpo entre el pabellón y el edificio central: galería de arcos con balaustrada hacia el patio y paso retranqueado."""
    m, rng, d, w = Mesh(), random.Random(1803), 9.3, 18.4
    f = Mesh()
    holes = [Hole(d * (i + .5) / 3, 2.3, 0, 2.35, 1.15) for i in range(3)]
    k.wall(f, 0, d, 0, STRING, 0, holes, RUSTIC, .6, RUSTIC, course=.42, joint=.045)
    f.face([(0, 2.6, 0), (d, 2.6, 0), (d, 2.6, STRING), (0, 2.6, STRING)], WALL)
    string(f, [(0, 0), (d, 0)])
    k.balustrade(f, (0, d), .3, STRING + .75, .95, [d / 3, 2 * d / 3], .27)
    f.face([(0, 0, STRING + .7), (d, 0, STRING + .7), (d, 3.4, STRING + .7), (0, 3.4, STRING + .7)], LEAD)
    for i in range(3):  # cuerpo alto de 1803-1805
        noble(f, d * (i + .5) / 3, d * i / 3, d * (i + 1) / 3, 3.3, rng, False, False, False, WING_TOP - .5, 6.35, 8.6)
    k.cornice(f, [(0, 3.3), (d, 3.3)], WING_TOP - .6, WING_TOP, .3, brackets=0)
    m.add(f, turn(w, 0, "n"))
    m.face([(0, 0, WING_TOP), (w - 3.3, 0, WING_TOP), (w - 3.3, d, WING_TOP), (0, d, WING_TOP)], LEAD)
    g = Mesh()
    small(g, [d * (i + .5) / 3 for i in range(3)], 0, d, 0, WING_TOP, 6.35, 8.6, 0, rng, False)
    m.add(g, turn(0, d, "s"))
    return m


def range_():
    """Ala trasera de tres plantas (18,4 × 17 m), vista por encima de los cuerpos bajos."""
    m, rng, w, d = Mesh(), random.Random(1755), 18.4, 17.0
    for side, x, y, length, n in (("e", 0, 0, w, 5), ("s", 0, d, d, 6), ("o", w, d, w, 5)):
        f = Mesh()
        xs = [length * (i + .5) / n for i in range(n)]
        f.wall(0, length, 0, STRING + .78, 0, [], RUSTIC, 4)
        if side == "o":  # hacia la explanada, medidas sobre la foto
            xs = [length * (i + .5) / n for i in range(n)]
            small(f, xs, 0, length, STRING + .75, 8.7, 6.3, 7.75, 0, rng, False)
            f.sweep([(0, 8.68), (.07, 8.72), (.07, 8.9), (0, 8.94)], [(0, 0), (length, 0)], STONE, caps=False)
            small(f, xs, 0, length, 8.9, CORNICE - .7, 10.3, 11.95, 0, rng, False)
        else:
            small(f, xs, 0, length, STRING + .75, 10.35, 6.35, 8.75, 0, rng, False)
            small(f, xs, 0, length, 10.35, CORNICE - .7, 10.75, 11.95, 0, rng, False)
        crown(f, [(0, 0), (length, 0)])
        m.add(f, turn(x, y, side))
    m.face([(0, 0, CORNICE), (w, 0, CORNICE), (w, d, CORNICE), (0, d, CORNICE)], LEAD)
    m.sweep([(-1, CORNICE), (-4.5, CORNICE + 1.3)], [(0, 0), (w, 0), (w, d), (0, d)], SLATE, closed=True, caps=False)
    m.face([(4.5, 4.5, CORNICE + 1.3), (w - 4.5, 4.5, CORNICE + 1.3), (w - 4.5, d - 4.5, CORNICE + 1.3), (4.5, d - 4.5, CORNICE + 1.3)], LEAD)
    for x, y in ((3, 1.6), (9, 1.6), (15, 1.6), (6, 12), (12, 12), (15.5, 14.5)):
        k.chimney(m, x, y, CORNICE, CORNICE + 3.4, 1.9, .85, STONE, 4)
    return m


def parade():
    """Pabellón extremo (13,1 × 16,2 m) con su frontón a la explanada: veneciana entre dos ventanas con frontón, las tres en arcos."""
    m, rng, w, d = Mesh(), random.Random(1756), 13.1, 16.2
    c, bay, top = w / 2, w / 3, CORNICE - .7
    for i in range(3):
        x, lo, hi = bay * (i + .5), bay * i, bay * (i + 1)
        arched(m, x, lo, hi, STRING, 0, rng, 2.3, 1.7 if i == 1 else 1.1, i == 1, leaf="puerta")
        if i == 1:
            venetian(m, x, lo, hi, 0, rng, 3.3)
        else:
            noble(m, x, lo, hi, 0, rng, True, z1=top, spring=9.35)
    for side, x, y, length in (("n", w, 0, d), ("s", 0, d, d), ("o", w, d, w)):  # costados y trasera, estimados
        f, n = Mesh(), 4 if side != "o" else 3
        xs = [length * (i + .5) / n for i in range(n)]
        if side == "o":
            f.wall(0, length, 0, STRING, 0, [], WALL, 4)
        else:
            for i in range(n):
                arched(f, xs[i], length * i / n, length * (i + 1) / n, STRING, 0, rng, 2.1, 1.1)
        small(f, xs, 0, length, STRING + .75, 9.6, 6.35, 8.75, 0, rng, side != "o")
        small(f, xs, 0, length, 9.6, top, 10.5, 11.7, 0, rng, False)
        m.add(f, turn(x, y, side))
    plan = [(0, d), (0, 0), (w, 0), (w, d)]
    foot(m, plan)
    string(m, [(w, d), *plan])
    crown(m, [(w, d), *plan])
    pediment(m, w, CORNICE, 2.9, d / 2, SLATE)
    back = Mesh()
    pediment(back, w, CORNICE, 2.9, d / 2, SLATE)
    m.add(back, turn(w, d, "o"))
    for y in (d * .4, d * .72):
        k.chimney(m, c, y, CORNICE + 2.2, CORNICE + 4.8, 1.5, .8, STONE, 3)
    return m


def lodge(w=16.8, d=5.1):
    """Cuerpo bajo entre pabellón y torre: cuatro ventanas en arco y puerta en el centro."""
    m, rng, bay = Mesh(), random.Random(1758), w / 5
    for i in range(5):
        arched(m, bay * (i + .5), bay * i, bay * (i + 1), STRING, 0, rng, 2.5 if i == 2 else 2.0, 1.6 if i == 2 else 1.1, i == 2, leaf="puerta")
    foot(m, [(0, 0), (w, 0)])
    string(m, [(0, 0), (w, 0)])
    m.face([(0, 0, STRING + .72), (w, 0, STRING + .72), (w, d, STRING + .9), (0, d, STRING + .9)], LEAD)
    return m


def rear(w=18.9):
    """Cuerpo central hacia la explanada: cinco vanos, los tres del centro en resalte sobre el pasadizo, y balaustrada de ático."""
    m, rng, c, a, b, out = Mesh(), random.Random(1757), w / 2, w / 2 - 5.2, w / 2 + 5.2, .8
    top, pitch = CORNICE - .7, 3.53
    arches = rear_arches(c)
    k.wall(m, a, b, 0, STRING, -out, arches, RUSTIC, 1.0, RUSTIC, course=.42, joint=.045)
    for h in arches:
        lo, hi, _, crest = h.box
        for s in (lo, hi):
            m.box(s - .11, s + .11, -out - .07, -out + .05, h.spring - .16, h.spring, STONE, "bdt")
            m.box(s - .02, s + .02, -out, .2, -.9, 0, WALL, "bd")
        m.box(h.x - .2, h.x + .2, -out - .16, -out + .05, crest - .08, min(crest + .6, STRING), STONE, "b")
    for x, lo, hi, y in ((a / 2, 0, a, 0), (c - pitch, a, c - 1.9, -out), (c + pitch, c + 1.9, b, -out), ((b + w) / 2, b, w, 0)):
        if not y:
            arched(m, x, lo, hi, STRING, 0, rng, 2.2, 1.2)
        noble(m, x, lo, hi, y, rng, False, True, False, pediment=True)
        small(m, x, lo, hi, 10.35, top, 10.8, 11.95, y, rng)
    venetian(m, c, c - 1.9, c + 1.9, -out, rng, 3.5)
    for x, side in ((a, "s"), (b, "n")):
        f = Mesh()
        for z0, z1, mat in ((0, STRING, RUSTIC), (STRING + .75, top, WALL)):
            k.wall(f, 0, out, z0, z1, 0, [], mat, course=.45, joint=.03)
        m.add(f, turn(x, 0 if side == "s" else -out, side))
    plan = [(0, 0), (a, 0), (a, -out), (b, -out), (b, 0), (w, 0)]
    gaps = [a, *[q for h in arches for q in h.box[:2]], b]
    for lo, hi in zip(gaps[::2], gaps[1::2]):  # el zócalo se corta en los tres arcos
        m.box(lo, hi, -out - .1, -out + .02, -.9, .42, STONE, "bd")
    for lo, hi in ((0, a), (b, w)):
        foot(m, [(lo, 0), (hi, 0)])
    string(m, plan)
    crown(m, plan)
    k.balustrade(m, (a, b), -.45, CORNICE, 1.25, [c - 1.75, c + 1.75], .27, pier=.4)
    for lo, hi in ((0, a), (b, w)):
        k.balustrade(m, (lo, hi), .3, CORNICE, 1.25, (), .27, pier=.3)
    return m


def sentry(w=3.9, d=3.7):
    """Garita para centinela a caballo: arco, impostas, frontón y cubierta a dos aguas."""
    m, x = Mesh(), w / 2
    h = Hole(x, 1.95, 0, 2.35, .975)
    for side, ox, oy, length, holes in (("e", 0, 0, w, [h]), ("n", w, 0, d, []), ("s", 0, d, d, []), ("o", w, d, w, [Hole(x, 1.5, 0, 2.2)])):
        f = Mesh()
        k.wall(f, 0, length, 0, 3.75, 0, holes, WALL, .35, course=.42, joint=.025)
        m.add(f, turn(ox, oy, side))
    k.archivolt(m, h, 0, .22, .05, True)
    plan = [(0, 0), (w, 0), (w, d), (0, d)]
    m.sweep([(.08, -.4), (.08, .42), (0, .47)], [(x + .98, 0), (w, 0), (w, d), (0, d), (0, 0), (x - .98, 0)], STONE, caps=False)
    m.sweep([(0, 3.7), (.05, 3.74), (.08, 3.86), (.26, 3.95), (.28, 4.08), (0, 4.12)], plan, STONE, closed=True, caps=False)
    z, r, e = 4.08, 5.25, .3
    for y, back in ((0, False), (d, True)):
        tri = [(0, y, z), (w, y, z), (x, y, r - .12)]
        m.face(tri[::-1] if back else tri, WALL)
    for s in (-1, 1):
        q = [(x + s * (x + e), -e, z), (x, -e, r), (x, d + e, r), (x + s * (x + e), d + e, z)]
        m.face(q if s > 0 else q[::-1], SLATE)
        m.face([(a, b, c - .12) for a, b, c in (q[::-1] if s > 0 else q)], STONE)
        for y in (-e, d + e):
            a, b = (x + s * (x + e), y), (x, y)
            f = [(*a, z - .12), (*b, r - .12), (*b, r + .02), (*a, z + .02)]
            m.face(f, STONE)
            m.face(f[::-1], STONE)
        m.tube([(x + s * (x + e), -e, z + .02), (x, -e, r + .02)], .06, LEAD, 5)
    m.tube([(x, -e, r + .02), (x, d + e, r + .02)], .07, LEAD, 5)
    m.face([(.35, .35, .02), (w - .35, .35, .02), (w - .35, d - .35, .02), (.35, d - .35, .02)], "granito")
    for ox, oy, side, length in ((.35, .35, "n", d - .7), (w - .35, d - .35, "s", d - .7), (.35, d - .35, "e", w - .7)):  # interior
        f = Mesh()
        f.wall(0, length, 0, 3.6, 0, [(.8, 2.4, 0, 2.2)] if side == "e" else [], WALL)  # el paso trasero queda abierto
        m.add(f, turn(ox, oy, side))
    m.face([(.35, .35, 3.6), (.35, d - .35, 3.6), (w - .35, d - .35, 3.6), (w - .35, .35, 3.6)], WALL)
    return m


def screen():
    """Verja del patio entre pabellones: dos paños altos, pilares de hierro con farol y hojas abiertas. X=0 en el eje."""
    m = Mesh()
    for s in (-1, 1):
        a, b = sorted((s * 8.1, s * 15.2))
        k.railing(m, a, b, 1.2, 0, 2.7, .15, True)
        x = s * 1.95
        for dx, dy in ((-.32, -.32), (.32, -.32), (.32, .32), (-.32, .32)):
            m.box(x + dx - .05, x + dx + .05, 1.2 + dy - .05, 1.2 + dy + .05, 0, 2.55, IRON, "d")
        for z in (.05, 1.25, 2.4):
            m.box(x - .37, x + .37, .83, 1.57, z, z + .1, IRON)
        if not p.Detail.far:
            for q in (-.16, 0, .16):  # barrotes de las cuatro caras
                for u, v in ((q, -.32), (q, .32), (-.32, q), (.32, q)):
                    m.box(x + u - .018, x + u + .018, 1.2 + v - .018, 1.2 + v + .018, .1, 2.45, IRON, "td")
        m.lathe([(.34, 2.5), (.2, 2.62), (.1, 2.8), (.07, 3.2), (.16, 3.28), (.2, 3.32)], (x, 1.2), IRON, 8)
        m.lathe([(.17, 3.32), (.27, 3.95)], (x, 1.2), "cristal_farola", 6, flat=True)
        m.lathe([(.31, 3.95), (.2, 4.12), (.08, 4.22), (.1, 4.3), (.01, 4.42)], (x, 1.2), IRON, 6, flat=True)
        leaf = Mesh()  # hojas abiertas hacia el patio
        k.railing(leaf, 0, 1.8, 0, .08, 2.6, .15, True)
        m.add(leaf, Matrix.Translation((x - s * .34, 1.5, 0)) @ Matrix.Rotation(math.pi / 2 - s * .06, 4, "Z"))
        m.add(leaf, Matrix.Translation((s * 4.05, 1.5, 0)) @ Matrix.Rotation(math.pi / 2 + s * .06, 4, "Z"))
    return m
