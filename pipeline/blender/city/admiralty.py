"""Old Admiralty Building o Admiralty Extension (Leeming & Leeming, 1894-1905): ladrillo rojo y piedra de Portland, con cúpulas de cobre.

Frente a la explanada, medido sobre una foto frontal de 2006 (500 px, solo como referencia) y ajustado a la planta de Overture y a la altura de cornisa,
cumbrera, torres y cúpula central del LiDAR. Los frentes norte, oeste y este repiten el vano corriente: no se ha visto ninguna foto de ellos.
Local: X a lo largo de la fachada desde (-20,4; 1155,5), Y hacia dentro, Z=0 a 3,6 m sobre el mar.
"""
import math
import random

from mathutils import Matrix, Vector

import goggs as g
import kit as k
import parts as p
from county import court, floors, giant, inset, path, rail
from kit import Hole
from mesh import Mesh
from parts import DARK, IRON, LEAD, RUSTIC, STONE, WALL, shift

BRICK, COPPER, SLATE = "ladrillo_rojo", "verdin", "pizarra"
S1, G, SILL, MID, NECK, CORN, PAR, ROOF = 2.25, 6.9, 8.35, 12.9, 15.9, 17.3, 17.9, 21.3
BAY, PAV, MIDDLE, R, SET = 2.7, 16.0, 28.6, 7.0, 3.4
WEST, NORTH = -30.3, 94.7
RING = [(-13.6, SET), (-13.6, 0), (72.5, 0), (72.5, 10.7), (76.5, 10.7), (76.5, 62.5), (69.4, 62.5), (69.4, NORTH), (WEST, NORTH)]
BOW = [(WEST + R - R * math.cos(a), SET + R - R * math.sin(a)) for a in (math.pi / 2 * i / 5 for i in range(6))]
YARDS = [[(2.5, 11.9), (16, 11.9), (16, 30), (19.5, 34), (41.7, 34), (45.2, 30), (45.2, 11.5), (57.7, 11), (57.7, 63), (12.8, 63), (12.8, 58), (2.5, 58)],
         [(-17.4, 19.5), (-9.9, 19.5), (-9.9, 42.5), (-17.4, 42.5)], [(-17.4, 51.2), (-9.9, 51.2), (-9.9, 73.9), (-17.4, 73.9)],
         [(4.6, 75), (23.1, 75), (23.1, 82.4), (4.6, 82.4)], [(37.4, 75), (48.6, 75), (48.6, 82.4), (37.4, 82.4)], [(25.3, 13), (35.4, 13), (35.4, 24), (25.3, 24)]]


def base(m, w, y, rng, xs, step=0, hw=1.15):
    """Semisótano y planta baja de piedra."""
    line = path(w, y, step)
    m.sweep([(.2, -1.5), (.2, .45), (.1, .55)], line, STONE, caps=False)
    cell = 1 if step else 1.5
    low, high = [Hole(x, hw * .82, .75, 1.75) for x in xs], [Hole(x, hw, 3.2, 6.05) for x in xs]
    m.wall(0, w, .4, S1, y, [h.box for h in low], WALL, 9 if p.Detail.far else cell)
    if step or p.Detail.far:
        m.wall(0, w, S1, G, y, [h.box for h in high], WALL, 9 if p.Detail.far else cell)
    else:
        m.rustic(0, w, S1, G, y, [h.box for h in high], RUSTIC, .52, 1.1, .018)
    for h in low + high:
        m.reveal(h.box, y, .3, STONE)
        k.light(m, h, y + .24, rng, 2, 2 if h in low else 4)
    m.sweep([(0, S1 - .2), (.12, S1 - .14), (.12, S1 + .08), (0, S1 + .16)], line, STONE, caps=False)
    m.sweep([(0, G - .25), (.1, G - .2), (.1, G - .05), (.18, G), (.18, G + .14), (0, G + .2)], line, STONE, caps=False)
    for h in high:
        p.keystone(m, h.x, 6.05, 6.55, .34, y - .09, y + .05) if not p.Detail.far else None


def blocks(m, h, y, wide=.27):
    """Marco de sillares alternos."""
    if p.Detail.far:
        k.architrave(m, h, y, wide * .8, .07)
        return
    a, b, c, d = h.box
    n = max(3, round((d - c) / .34))
    for i in range(n):
        q, z = wide * (1.25 if i % 2 else .8), c + (d - c) * i / n
        m.box(a - q, a, y - (.1 if i % 2 else .06), y, z, c + (d - c) * (i + 1) / n, STONE, "b")
        m.box(b, b + q, y - (.1 if i % 2 else .06), y, z, c + (d - c) * (i + 1) / n, STONE, "b")
    m.box(a - wide, b + wide, y - .08, y, d, d + .3, STONE, "b")


def upper(m, w, y, rng, xs, step=0, hood=True, mat=BRICK, hw=1.2):
    line = path(w, y, step)
    one, two = [Hole(x, hw, SILL + .1, 11.05) for x in xs], [Hole(x, hw * .95, MID + .2, 15.0) for x in xs]
    m.wall(0, w, G + .1, NECK, y, [h.box for h in one + two], mat, 9 if p.Detail.far else 1 if step else 2.4)
    for h in one + two:
        m.reveal(h.box, y, .26, STONE)
        k.light(m, h, y + .2, rng, 2, 4)
    for h in one:
        if hood:
            blocks(m, h, y)
            p.pediment(m, h.x, 11.38, hw + .55, y - .05, .1, False)
        else:
            k.architrave(m, h, y, .2, .07)
    for h in two:
        blocks(m, h, y, .24) if hood else k.architrave(m, h, y, .2, .07)
    for z in (SILL - .12, MID - .05):
        m.sweep([(0, z), (.1, z + .05), (.1, z + .2), (0, z + .24)], line, STONE, caps=False)


def crown(m, w, y, step=0, parapet=True):
    line = path(w, y, step)
    k.cornice(m, line, NECK, CORN, .85, STONE, .62, False, .45)
    if parapet:
        m.sweep([(-.05, CORN), (-.05, PAR - .12), (.05, PAR - .08), (.05, PAR), (-.3, PAR + .03), (-.3, CORN)], line, STONE, caps=False)


def dormer(m, x, rng, y=.75):
    if p.Detail.far:
        m.box(x - .6, x + .6, y, y + 1.4, PAR - .3, 19.2, STONE, "db")
        return
    k.dormer(m, x, y, PAR - .25, 1.3, 1.55, rng, 1.9, "curvo")


def bay(hood=True):
    m, rng, w = Mesh(), random.Random(31 + hood), BAY
    base(m, w, 0, rng, [w / 2])
    upper(m, w, 0, rng, [w / 2], hood=hood)
    crown(m, w, 0)
    dormer(m, w / 2, rng)
    return m


def quoin(m, x, side, y):
    m.box(min(x, x - side * .95), max(x, x - side * .95), y - .1, y, G + .1, NECK, STONE, "bdt")
    if not p.Detail.far:
        k.quoins(m, x, side, G + .2, NECK, y - .1, STONE, .45, .05, (.8, 1.0))


def flank(m, w, y, deep, sides=(-1, 1), mat=STONE):
    """Costados de un cuerpo saliente."""
    for s in sides:
        a = 0 if s < 0 else w
        q = [(a, deep, -1.5), (a, y, -1.5), (a, y, NECK), (a, deep, NECK)]
        m.face(q if s < 0 else q[::-1], mat)


def gable(m, x, z, half, rise, y, back, mark=True):
    """Frontón triangular grande con cornisa inclinada."""
    m.face([(x - half, y, z), (x + half, y, z), (x, y, z + rise)], WALL)
    slope = math.atan2(rise, half)
    for s in (-1, 1):
        rake = Mesh()
        length = math.hypot(rise, half) + .5
        rake.sweep([(0, -.12), (.12, -.05), (.12, .08), (.5, .18), (.62, .22), (.62, .4), (-back, .46)], [(0, 0), (length, 0)], STONE)
        if s > 0:  # el tramo derecho baja: se construye de la cumbre hacia fuera
            at = Matrix.Translation((x, y, z + rise)) @ Matrix.Rotation(slope, 4, "Y") @ shift(-.05)
        else:
            at = Matrix.Translation((x - half, y, z)) @ Matrix.Rotation(-slope, 4, "Y") @ shift(-.45)
        m.add(rake, at)
    c, v = math.cos(slope), math.sin(slope)  # cierra la junta de la cumbre
    m.polygon([(x - .46 * v, z + rise + .46 * c), (x, z + rise + .2), (x + .46 * v, z + rise + .46 * c), (x, z + rise + .46 / c)], y - .62, y + back, STONE)
    if mark and not p.Detail.far:
        p.cartouche(m, x, z + rise * .42, y, rise * .55, 1.0)


def pavilion():
    """Pabellón con pórtico jónico de cuatro columnas y frontón, bajo la torre."""
    m, rng, w, x = Mesh(), random.Random(33), PAV, PAV / 2
    xs = [x - 6.05, x - 3.07, x, x + 3.07, x + 6.05]
    base(m, w, 0, rng, xs)
    upper(m, w, 0, rng, xs, hood=False)
    k.cornice(m, [(0, 5), (0, 0), (w, 0), (w, 5)], NECK, CORN, .85, STONE, .62, False, .45)
    m.box(0, w, -.02, .3, CORN - .1, PAR, STONE, "d")
    for s in (-1, 1):
        quoin(m, x + s * x, s, 0)
    flank(m, w, 0, 5)
    out = 1.0
    for i in range(4):
        c = x - 4.6 + 3.07 * i
        if p.Detail.far:
            m.box(c - .62, c + .62, -out, 0, -1.5, G, RUSTIC, "db")
        else:
            m.rustic(c - .62, c + .62, .5, G, -out, [], RUSTIC, .52, 1.3, .03)
            m.box(c - .62, c + .62, -out + .03, 0, -1.5, G, STONE, "dbf")
            m.box(c - .72, c + .72, -out - .1, 0, -1.5, .5, STONE, "db")
        m.box(c - .72, c + .72, -out - .1, 0, G - .1, G + .18, STONE, "b")
        giant(m, c, -out + .5, G + .18, NECK, .46)
    for i in (0, 1, 2):  # guardapolvos de la planta noble
        p.pediment(m, x + (i - 1) * 3.07, 11.35, 1.75, -.05, .1, True)
    a, b = x - 5.3, x + 5.3
    k.cornice(m, [(a, .3), (a, -out), (b, -out), (b, .3)], NECK, CORN, .85, STONE, .62, False, .45)
    m.face([(a, 0, NECK), (b, 0, NECK), (b, -out, NECK), (a, -out, NECK)], STONE)
    gable(m, x, CORN, 5.9, 2.15, -out - .05, 2.5)
    m.face([(a - .5, -out, CORN + .02), (b + .5, -out, CORN + .02), (b + .5, 1, CORN + .02), (a - .5, 1, CORN + .02)], LEAD)
    return m


def square(r):
    return [(-r, -r), (r, -r), (r, r), (-r, r)]


def tower():
    """Torre cuadrada: campanario de tres huecos por cara, ático y cúpula de cuatro paños de cobre."""
    m, far, r = Mesh(), p.Detail.far, 4.55
    m.box(-r - .15, r + .15, -r - .15, r + .15, CORN - .5, 19.4, WALL, "db")
    m.sweep([(.15, 19.3), (.3, 19.4), (.3, 19.6), (0, 19.75)], square(r), STONE, closed=True)
    for i in range(4):
        f = Mesh()
        holes = [Hole(r + q * 1.75, 1.2, 20.0, 23.1) for q in (-1, 0, 1)]
        k.wall(f, 0, 2 * r, 19.5, 24.2, 0, holes, WALL, .6)
        f.face([(1, .6, 19.8), (2 * r - 1, .6, 19.8), (2 * r - 1, .6, 23.4), (1, .6, 23.4)], DARK)
        for q in (-1.5, -.5, .5, 1.5):  # columnillas
            f.lathe([(.27, 20), (.22, 20.25), (.19, 22.6), (.3, 22.9), (.3, 23.1)], (r + q * 1.75, -.12), STONE, 5 if far else 12)
        for a in (0, 2 * r - 1.1):  # machones
            f.box(a, a + 1.1, -.28, .02, 19.6, 24.2, STONE, "b")
            if not far:
                p.cartouche(f, a + .55, 22.3, -.28, 1.3, .7)
                k.swag(f, a + .15, a + .95, 21.3, -.28)
        f.box(1.1, 2 * r - 1.1, -.1, 0, 23.1, 23.5, STONE, "b")
        panels = [Hole(r + q * 1.75, .95, 25.2, 25.75) for q in (-1, 0, 1)]
        f.wall(0, 2 * r, 24.7, 26.1, .1, [h.box for h in panels], WALL, 9)
        for h in panels:
            f.reveal(h.box, .1, .2, STONE)
            f.face([(h.box[0], .3, h.box[2]), (h.box[1], .3, h.box[2]), (h.box[1], .3, h.box[3]), (h.box[0], .3, h.box[3])], DARK)
        m.add(f, Matrix.Rotation(math.pi / 2 * i, 4, "Z") @ shift(-r, -r))
    k.cornice(m, loop(square(r + .28)), 23.7, 24.9, .75, STONE, .55, False, .4)
    m.sweep([(-.1, 26.0), (.12, 26.05), (.2, 26.2), (.2, 26.35), (-.4, 26.4)], square(r), STONE, closed=True)
    # cúpula: semilado según la altura
    n = 5 if far else 12
    half = [(1.45 + (r - .15 - 1.45) * math.cos(math.pi / 2 * i / n) ** .8, 26.35 + 4.3 * math.sin(math.pi / 2 * i / n)) for i in range(n + 1)]
    for i in range(4):
        f = Mesh()
        f.grid([[(-h, -h, z), (0, -h, z), (h, -h, z)] for h, z in half], COPPER)
        for q in ((-1, 1) if far else (-1, -.78, -.56, -.34, -.12, .12, .34, .56, .78)):
            thick = .11 if abs(q) == 1 else .055
            f.tube([(q * h, -h - .01, z) for h, z in half], thick, COPPER, 4)
        m.add(f, Matrix.Rotation(math.pi / 2 * i, 4, "Z"))
    m.sweep([(0, 30.4), (.25, 30.6), (.25, 30.8), (-.1, 30.95), (-.15, 31.6), (.3, 31.85), (.42, 32.05), (.42, 32.2), (-1.0, 32.45)], square(1.35), COPPER, closed=True)
    m.box(-.4, .4, -.4, .4, 32.4, 32.8, COPPER, "d")
    m.lathe([(.12, 32.7), (.07, 41.5), (.14, 41.6), (.02, 41.9)], (0, 0), "blanco", 6)
    for x, y in square(r + .3):
        p.urn(m, x, y, PAR, 2.0)
    return m


def loop(ring):
    """Recorrido cerrado que empieza a media fachada, para que todas las esquinas lleven inglete."""
    mid = tuple((a + b) / 2 for a, b in zip(ring[-1], ring[0]))
    return [mid, *ring, mid]


def turret(m, x, rng):
    """Cuerpo extremo del centro: pareja de columnas y torrecilla con dos arcos."""
    w, y = 5.6, -.6
    part = Mesh()
    base(part, w, y, rng, [w / 2])
    upper(part, w, y + .35, rng, [w / 2], hood=False, mat=WALL)
    flank(part, w, y, 3)
    p.pediment(part, w / 2, 11.35, 1.9, y + .3, .1, True)
    for c in (.75, w - .75):
        giant(part, c, y - .15, G + .2, NECK, .42)
        part.box(c - .62, c + .62, y - .65, y, G - .2, G + .2, STONE, "b")
        part.box(c - .55, c + .55, y - .55, y, -1.5, G - .2, RUSTIC, "db")
    if not p.Detail.far:
        rail(part, 1.35, w - 1.35, y - .35, G + .2, .95)
    k.cornice(part, [(0, 1), (0, y - .55), (w, y - .55), (w, 1)], NECK, CORN, .85, STONE, .62, False, .45)
    part.face([(0, y + .35, NECK), (w, y + .35, NECK), (w, y - .55, NECK), (0, y - .55, NECK)], STONE)
    part.box(.1, w - .1, y - .35, 4.4, CORN - .1, 19.3, WALL, "db")
    ring = [(.2, y - .25), (w - .2, y - .25), (w - .2, 4.3), (.2, 4.3)]
    holes = [Hole(w / 2 + q * .72, .72, 19.6, 21, .36) for q in (-1, 1)]
    k.wall(part, .2, w - .2, 19.2, 22.4, y - .25, holes, WALL, .5)
    part.box(1, w - 1, y + .25, y + .3, 19.3, 21.6, DARK, "b")
    for a, b in ((ring[1], ring[2]), (ring[2], ring[3]), (ring[3], ring[0])):
        part.face([(*a, 19.2), (*b, 19.2), (*b, 22.4), (*a, 22.4)], WALL)
    for c in (.55, w - .55):
        part.box(c - .32, c + .32, y - .37, y - .25, 19.3, 22.3, STONE, "b")
    part.sweep([(0, 19.2), (.15, 19.3), (.15, 19.5), (0, 19.6)], ring, STONE, closed=True)
    k.cornice(part, loop(ring), 21.9, 22.9, .6, STONE, .5, False, .35)
    part.sweep([(-.15, 22.9), (-.15, 24.2), (.05, 24.3), (.05, 24.45), (-.5, 24.5)], ring, STONE, closed=True)
    part.face([(a, b, 24.48) for a, b in inset(ring, .4)], LEAD)
    p.pediment(part, w / 2, 24.1, 2.3, y - .22, .4, True)
    m.add(part, shift(x))


def oculus(m, x, z, r, y):
    n = 8 if p.Detail.far else 18
    turn = lambda q, rr: (x + rr * math.cos(2 * math.pi * q / n), z + rr * math.sin(2 * math.pi * q / n))  # noqa: E731
    m.face([(a, y - .02, b) for a, b in (turn(i, r) for i in range(n))], DARK)
    for r0, r1, o0, o1 in ((r, r + .06, .02, .14), (r + .06, r + .24, .14, .14), (r + .24, r + .28, .14, 0)):
        for i in range(n):
            (a, b), (c, d), (e, f), (h, j) = turn(i, r0), turn(i + 1, r0), turn(i + 1, r1), turn(i, r1)
            m.face([(a, y - o0, b), (c, y - o0, d), (e, y - o1, f), (h, y - o1, j)], STONE)


def centre():
    """Centro: cinco vanos entre columnas jónicas, dos torrecillas, ático de óculos y triple portada."""
    m, rng, w, q = Mesh(), random.Random(35), 17.4, 3.48
    mid = Mesh()
    xs = [q * (i + .5) for i in range(5)]
    base(mid, w, 0, rng, [xs[0], xs[4]])
    one, two = [Hole(x, 1.5, SILL + .1, 11.3) for x in xs], [Hole(x, 2.3, MID + .2, 15.1) for x in xs]
    mid.wall(0, w, G + .1, NECK, .5, [h.box for h in one + two], BRICK, 9 if p.Detail.far else 2)
    for h in one:
        mid.reveal(h.box, .5, .3, STONE)
        k.light(mid, h, .72, rng, 2, 4)
        blocks(mid, h, .5, .3)
        p.pediment(mid, h.x, 11.55, 2.0, .42, .1, True)
    for h in two:
        mid.reveal(h.box, .5, .3, STONE)
        k.light(mid, h, .72, rng, 3, 3)
        k.architrave(mid, h, .5, .18, .08)
        for s in (-1, 1):
            mid.box(h.x + s * .42 - .1, h.x + s * .42 + .1, .42, .75, h.z0, h.spring, STONE, "bdt")
    mid.sweep([(0, MID - .05), (.1, MID), (.1, MID + .15), (0, MID + .19)], path(w, .5, 0), STONE, caps=False)
    mid.face([(0, 0, G + .18), (w, 0, G + .18), (w, .5, G + .18), (0, .5, G + .18)], STONE)
    for i in range(6):
        c = min(max(q * i, .45), w - .45)
        giant(mid, c, .05, G + .2, NECK, .42)
    k.cornice(mid, path(w, -.35, 0), NECK, CORN, .85, STONE, .62, False, .45)
    mid.face([(0, .5, NECK), (w, .5, NECK), (w, -.35, NECK), (0, -.35, NECK)], STONE)
    rail(mid, 0, w, -.2, CORN + .02, 1.75, [q * i for i in range(1, 5)], .42)
    mid.box(0, w, .9, 4.2, CORN - .1, 22.0, WALL, "dlr")  # ático retirado
    for x in xs:
        oculus(mid, x, 20.4, .42, .9)
        if not p.Detail.far:
            k.swag(mid, x - 1.0, x + 1.0, 21.5, .86, STONE, .25, .07)
    for i in range(6):
        c = min(max(q * i, .3), w - .3)
        mid.box(c - .3, c + .3, .7, .9, CORN, 22, STONE, "b")
        if 0 < i < 5:
            p.urn(mid, c, 1.1, 22.45, 1.0)
    mid.sweep([(0, 21.7), (.12, 21.8), (.45, 22.05), (.45, 22.3), (-.4, 22.45)], path(w, .75, 0), STONE, caps=False)
    porch(mid, w / 2)
    m.add(mid, shift(5.6))
    turret(m, 0, rng)
    turret(m, MIDDLE - 5.6, rng)
    m.face([(0, .2, CORN + .05), (MIDDLE, .2, CORN + .05), (MIDDLE, 5.8, CORN + .05), (0, 5.8, CORN + .05)], LEAD)
    m.lathe([(.2, 22), (.17, 25), (.1, 36), (.2, 36.1), (.02, 36.5)], (MIDDLE / 2, 3), "blanco", 8)
    return m


def porch(m, x):
    """Portada saliente: arco central, dos puertas y columnas fajadas, con balcón."""
    d, half = 2.3, 5.25
    side = [(-3.75, 1.35), (3.75, 1.35)]
    holes = [Hole(x, 3.0, -.2, 4.15, 1.5)] + [Hole(x + a, b, -.2, 3.3) for a, b in side]
    k.wall(m, x - half, x + half, -1.5, G - .2, -d, holes, RUSTIC, 1.4, course=.52, joint=.025)
    for s in (-1, 1):
        a = x + s * half
        f = [(a, 0, -1.5), (a, -d, -1.5), (a, -d, G - .2), (a, 0, G - .2)]
        m.face(f if s < 0 else f[::-1], WALL)
    k.archivolt(m, holes[0], -d, .42, .12)
    p.keystone(m, x, 5.5, 6.6, .7, -d - .3, -d)
    for h in holes:  # túnel en sombra con reja
        a, b, c, e = h.box
        m.face([(a, -d + 1.4, c), (b, -d + 1.4, c), (b, -d + 1.4, e), (a, -d + 1.4, e)], DARK)
        if not p.Detail.far:
            n = round(h.w / .19)
            for i in range(1, n):
                m.box(a + h.w * i / n - .015, a + h.w * i / n + .015, -d + .7, -d + .73, 0, min(e, 4.1), IRON, "bd")
            m.box(a, b, -d + .69, -d + .75, 1.2, 1.28, IRON, "b")
    for a in (-4.8, -2.25, 2.25, 4.8):  # columnas fajadas
        rows = [(.42, -1.5)]
        for i in range(8 if not p.Detail.far else 0):
            z = .2 + .66 * i
            rows += [(.36, z), (.36, z + .3), (.47, z + .32), (.47, z + .62), (.36, z + .64)]
        m.lathe([*rows, (.36, 5.7), (.5, 5.9), (.5, 6.1)], (x + a, -d - .35), STONE, 6 if p.Detail.far else 14)
    ring = [(x - half, 0), (x - half, -d - .6), (x + half, -d - .6), (x + half, 0)]
    m.face([(x - half, -d, 6.1), (x + half, -d, 6.1), (x + half, -d - .6, 6.1), (x - half, -d - .6, 6.1)], STONE)
    k.cornice(m, ring, 6.1, 7.3, .45, STONE, 0, True, .45)
    m.face([(a, b, 7.32) for a, b in ring[1:3] + ring[3:] + ring[:1]], STONE)
    rail(m, x - half, x + half, -d - .4, 7.32, 1.15, [x - 2.25, x + 2.25])
    for a in (-half + .2, half - .2):
        m.box(x + a - .2, x + a + .2, -d - .4, 0, 7.3, 8.45, STONE, "d")
    if not p.Detail.far:  # escudo y grupos sobre el balcón
        p.cartouche(m, x, 8.5, -d - .55, 1.7, 1.5)
        for s in (-1, 1):
            m.tube([(x + s * .8, -d - .5, 8.9), (x + s * 1.6, -d - .5, 8.75), (x + s * 2.1, -d - .5, 8.45)], .16, STONE, 7)


def lodge():
    """Acceso lateral bajo, con frontón y puerta de roble."""
    m, w, d, z = Mesh(), 3.4, 2.6, 3.5
    h = Hole(w / 2, 1.5, -.1, 2.9)
    k.wall(m, 0, w, -1.5, z, -d, [h], RUSTIC, .4, course=.44)
    m.box(h.box[0], h.box[1], -d + .3, -d + .38, -.1, 2.9, p.OAK, "b")
    for a, s in ((0, -1), (w, 1)):
        f = [(a, 0, -1.5), (a, -d, -1.5), (a, -d, z), (a, 0, z)]
        m.face(f if s < 0 else f[::-1], WALL)
    k.cornice(m, [(0, 0), (0, -d), (w, -d), (w, 0)], z - .4, z + .1, .3, STONE, 0, False, .3)
    gable(m, w / 2, z + .1, 1.75, .8, -d, d)
    return m


def drum():
    """Esquina redonda: un cuarto de circunferencia con tres vanos y columnas."""
    w, step = math.pi / 2 * R, .8
    m, rng, q = Mesh(), random.Random(37), math.pi / 6 * R
    xs = [q * (i + .5) for i in range(3)]
    base(m, w, 0, rng, xs, step)
    upper(m, w, .1, rng, xs, step, hood=False)
    crown(m, w, -.35, step)
    line = path(w, 0, step)
    for (a, _), (b, _) in zip(line, line[1:]):
        m.face([(a, .1, NECK), (b, .1, NECK), (b, -.35, NECK), (a, -.35, NECK)], STONE)
    for i in range(4):
        giant(m, min(max(q * i, .2), w - .2), -.05, G + .2, NECK, .4)
    m.verts = [((R - y) * math.sin(x / R), R - (R - y) * math.cos(x / R), z) for x, y, z in m.verts]
    return m


def wing():
    """Ala corta entre la esquina redonda y el pabellón."""
    w = -13.6 - (WEST + R)
    m, rng = Mesh(), random.Random(38)
    xs = [w * t for t in (.23, .52, .81)]
    base(m, w, 0, rng, xs)
    upper(m, w, 0, rng, xs, hood=False)
    crown(m, w, 0)
    for x in xs:
        dormer(m, x, rng)
    quoin(m, 0, -1, 0)
    return m


def corner():
    """Arista saliente entre dos frentes: cadena de sillares y vuelta de zócalo, imposta, cornisa y antepecho."""
    m = Mesh()
    turn = [(-.7, 0), (0, 0), (0, .7)]
    m.box(-.7, .08, -.08, .7, -1.5, G, STONE, "bdt")
    m.box(-.7, .1, -.1, .7, G, NECK, STONE, "bdt")
    m.sweep([(.21, -1.5), (.21, .45), (.08, .55)], turn, STONE)
    for z in (S1 - .06, G - .02, MID + .08):
        m.sweep([(.08, z - .16), (.2, z - .1), (.2, z + .13), (.08, z + .2)], turn, STONE)
    k.cornice(m, turn, NECK, CORN, .86, STONE, 0, False, .46)
    m.box(-.69, .5, -.5, .69, NECK + .6, CORN - .15, STONE, "bdtu")
    m.sweep([(-.05, CORN), (-.04, PAR - .12), (.06, PAR - .08), (.06, PAR), (-.3, PAR + .04), (-.3, CORN)], turn, STONE)
    return m


def kerb(w=3.5):
    """Antepecho de piedra del foso, a lo largo de la explanada."""
    m = Mesh()
    m.box(0, w, -.14, .14, -1.2, .62, STONE, "dlr")
    m.box(0, w, -.2, .2, .62, .76, STONE, "lr")
    m.box(-.32, .32, -.32, .32, -1.2, 1.0, STONE, "d")
    m.sweep([(0, .95), (.08, 1.0), (.08, 1.12), (-.25, 1.2)], square(.32), STONE, closed=True)
    m.face([(a, b, 1.18) for a, b in square(.12)], STONE)
    return m


def lamp():
    """Farol de tres brazos sobre el antepecho."""
    m = Mesh()
    m.lathe([(.2, 1.1), (.09, 1.3), (.13, 1.6), (.06, 1.8), (.05, 2.9)], (0, 0), IRON, 8)
    for a in range(3):
        c = (.38 * math.cos(2.1 * a), .38 * math.sin(2.1 * a))
        m.tube([(0, 0, 2.5), (c[0], c[1], 2.4), (c[0], c[1], 2.65)], .025, IRON, 5)
        m.lathe([(.06, 2.65), (.13, 2.8), (.13, 2.95), (.02, 3.08)], c, "cristal_farola", 8)
    m.lathe([(.06, 2.9), (.15, 3.05), (.15, 3.25), (.02, 3.4)], (0, 0), "cristal_farola", 8)
    return m


def northern():
    """Torrecilla de la esquina hacia The Mall, con cupulín (dibujo estimado; tamaño y altura de LiDAR)."""
    m, w, d = Mesh(), 7.0, 5.6
    rng = random.Random(39)
    ring = [(0, 0), (w, 0), (w, d), (0, d)]
    base(m, w, 0, rng, [w / 2 - 1.5, w / 2 + 1.5])
    upper(m, w, 0, rng, [w / 2 - 1.5, w / 2 + 1.5], hood=False)
    flank(m, w, 0, d)
    for s in (-1, 1):
        quoin(m, w / 2 + s * w / 2, s, 0)
    k.cornice(m, [(0, d), *ring[:3]], NECK, CORN, .85, STONE, .62, False, .45)
    m.sweep([(0, CORN - .1), (0, 23.6), (.12, 23.7), (.5, 24.1), (.5, 24.4), (-.6, 24.6)], ring, WALL, closed=True)
    m.face([(a, b, 24.55) for a, b in inset(ring, .5)], LEAD)
    c, r = (w / 2, d / 2), 2.3
    m.lathe([(r + .2, 24.5), (r + .2, 25), (r - .1, 25.1)], c, STONE, 24)
    n = 8
    side = 2 * r * math.tan(math.pi / n)
    for i in range(n):
        f, h = Mesh(), Hole(side / 2, .95, 25.7, 28, .47)
        k.wall(f, 0, side, 25, 29, 0, [h], WALL, .4)
        f.face([(0, .4, 25), (side, .4, 25), (side, .4, 29), (0, .4, 29)], DARK)
        f.lathe([(.22, 25), (.17, 25.3), (.15, 28.4), (.24, 28.8)], (0, -.1), STONE, 5 if p.Detail.far else 9)
        m.add(f, shift(*c) @ Matrix.Rotation(2 * math.pi * i / n, 4, "Z") @ shift(-side / 2, -r))
    m.lathe([(r, 28.8), (r + .15, 28.9), (r + .5, 29.2), (r + .5, 29.45), (r, 29.6)], c, STONE, 24)
    m.lathe([(r + .05, 29.5), (r, 30.2), (r * .86, 31.2), (r * .58, 32.2), (.5, 32.8), (.5, 33.4), (.62, 33.5), (.25, 34), (.05, 34.6), (.02, 35.5)], c, COPPER, 12 if p.Detail.far else 28)
    return m


def rotunda():
    """Cúpula central, sobre la biblioteca: diámetro y altura de LiDAR, dibujo estimado."""
    m, far, r = Mesh(), p.Detail.far, 5.3
    m.lathe([(r + .5, ROOF - .3), (r + .5, 22.4), (r + .2, 22.6)], (0, 0), STONE, 40)
    n = 16
    side = 2 * r * math.tan(math.pi / n)
    for i in range(n):
        f, h = Mesh(), Hole(side / 2, 1.0, 23.4, 26, .5)
        k.wall(f, 0, side, 22.5, 27.4, 0, [h], WALL, .35)
        k.light(f, h, .25, random.Random(i), 2, 3)
        f.box(-.2, .2, -.22, .05, 22.6, 27.4, STONE, "bd")
        m.add(f, Matrix.Rotation(2 * math.pi * i / n, 4, "Z") @ shift(-side / 2, -r))
    m.lathe([(r, 27.2), (r + .3, 27.4), (r + .7, 27.8), (r + .7, 28.1), (r - .1, 28.3)], (0, 0), STONE, 48)
    prof = [(r * math.cos(math.pi / 2 * t) ** .9, 28.2 + 5.2 * math.sin(math.pi / 2 * t)) for t in (0, .12, .25, .38, .5, .62, .74, .84)]
    m.lathe(prof, (0, 0), COPPER, 24 if far else 48)
    for i in range(0 if far else 16):
        a = 2 * math.pi * i / 16
        m.tube([(q * math.cos(a), q * math.sin(a), z + .02) for q, z in prof], .07, COPPER, 4)
    top = prof[-1]
    m.lathe([(top[0] + .1, top[1] - .1), (top[0] + .1, top[1] + .3), (1, top[1] + .4), (.95, top[1] + 1.7), (1.2, top[1] + 1.8), (.9, top[1] + 2.3), (.15, top[1] + 2.9), (.02, top[1] + 4)], (0, 0), COPPER, 16)
    return m


def build(define, put):
    add = g.Kit(define, put)

    def run(a, b, name="vano", make=bay, size=BAY):
        a, b = Vector(a), Vector(b)
        d = b - a
        n = max(1, round(d.length / size))
        at = Matrix.Translation((a.x, a.y, 0)) @ Matrix.Rotation(math.atan2(d.y, d.x), 4, "Z")
        for i in range(n):
            add(name, make, at @ shift(d.length * i / n) @ Matrix.Diagonal((d.length / n / size, 1, 1, 1)))
    # frente a la explanada
    define("centro", centre(), shift(16, -.6))
    for x in (-13.6, 56.5):
        add("pabellon", pavilion, shift(x))
        add("torre", tower, shift(x + PAV / 2, 6.6))
        add("acceso", lodge, shift(x + (PAV - 1.2 if x < 0 else -2.2)))
    for a, b in ((2.4, 16), (44.6, 56.5)):
        n, w = 5, (b - a) / 5
        for i in range(n):
            add("vano", bay, shift(a + w * i) @ Matrix.Diagonal((w / BAY, 1, 1, 1)))
    define("ala", wing(), shift(WEST + R, SET))
    define("esquina", drum(), shift(WEST, SET + R) @ Matrix.Rotation(-math.pi / 2, 4, "Z"))
    for i, x in enumerate((-13.6 + 3.5 * i for i in range(25))):
        if not (22 < x + 1.75 < 38.6) and not (2.3 < x + 1.75 < 6 or 53 < x + 1.75 < 58.5):
            add("antepecho", kerb, shift(x, -4.1))
            if i % 3 == 0:
                add("farol", lamp, shift(x, -4.1))
    # los demás frentes repiten el vano corriente
    plain = ("vano_sencillo", lambda: bay(False))
    for a, b in (((72.5, 5), RING[3]), *zip(RING[5:7], RING[6:8]), (RING[8], (WEST, SET + R))):  # al este lo cierra el Ripley Building (ripley.py)
        run(a, b, *plain)
    run((62.4, NORTH), (-17.2, NORTH), *plain)
    run((-24.2, NORTH), (WEST, NORTH), *plain)
    for x in (69.4, -17.2):
        add("torrecilla", northern, shift(x, NORTH + 1.2) @ Matrix.Rotation(math.pi, 4, "Z"))
    for q, turn in ((RING[8], 2),):
        add("canto", corner, shift(*q) @ Matrix.Rotation(math.pi / 2 * turn, 4, "Z"))
    # cubiertas
    ring = [*BOW[1:], *RING]
    m = Mesh()
    m.sweep([(-.3, CORN + .1), (-.7, CORN + .35), (-3.6, ROOF - .1), (-3.6, ROOF + .12), (-4, ROOF + .12), (-4, ROOF)], ring, SLATE, closed=True)
    for x, y in ((-20, 9), (-8, 13.5), (8, 6), (13, 6), (47, 6), (53, 6), (67, 14), (73, 30), (73, 50), (-26, 30), (-26, 48), (-26, 66), (0, 90), (15, 90), (30, 90), (45, 90), (66, 75)):
        k.chimney(m, x, y, ROOF - 2, 24.6, 2.6, 1.0, STONE, 5, x < -20 or x > 60)
    define("tejados", m, shift())
    plan = g.Plan((0, 1000), (100, 1000), 100)
    scene = lambda v: (v[0], 1000 - v[1])  # noqa: E731
    define("azotea", g.flat_roof(plan, [scene(v) for v in inset(ring, 3.8)], [[scene(v) for v in q] for q in YARDS], ROOF), shift())
    for q in YARDS:
        g.wrap(add, plan, [scene(v) for v in q], "vano_patio", lambda: court(ROOF, 5.2), 5.2)
    define("patios", floors(YARDS), shift(0, 0, 1.2))
    define("cupula", rotunda(), shift(30.5, 69.5))
