"""South Africa House (Herbert Baker, 1931-1933). Local: el de Trafalgar Square, con Z sobre el nivel del mar.

De Overture: la planta entera. Del LiDAR de 1 m: pretiles (29,0 y 35,9), retranqueo de las dos plantas altas, cuerpo central saliente a la plaza y patios.
De la ficha 1066238 de Historic England: trece huecos a la plaza con tres en el cuerpo central, frontón alto con el Goede Hoop y escudos debajo, zócalo de granito y pantalla
curva de columnas corintias en la esquina. De fotografías: la esquina entera, el frente al Strand con sus arcos, huecos de friso y columnas altas.
Estimado: cuerpo central de la plaza, frente a Duncannon Street, extremo este y molduras. Los relieves son composición propia y la figura de la hornacina, neutra.
"""
import math
import random

from mathutils import Matrix, Vector

import kit as k
import parts as p
from admiralty import gable
from canada import banner, deck, offset, rail, span
from mesh import Mesh
from monuments import text
from parts import DARK, LEAD, STONE, WALL, shift

FOOT, SOCLE, BAND, NECK, CORN, TOP = 8.6, 12.7, 24.3, 26.4, 27.65, 29.0
EAVE, ROOF = 34.6, 35.95
W0, W1 = Vector((89.6, 61.7)), Vector((76.7, 17.9))  # frente a la plaza, de norte a sur
S0 = Vector((81.6, 11.6))
STRAND = [(81.6, 11.6), (98.3, 15.2), (114.4, 21.1), (121.7, 24.1), (140.5, 35.1), (150.2, 41.4)]
NORTH = [(150.3, 46.4), (144.8, 48.6), (109.2, 57.2), (89.6, 61.7)]
WELLS = [[(95.5, 38.5), (99.5, 38.5), (99.5, 45.5), (95.5, 45.5)], [(108, 38), (117, 41), (116.5, 47), (108, 47)]]
D = (W1 - W0).normalized()
OUT = Vector((D.y, -D.x))
LENGTH, MID, HALF, JUT = (W1 - W0).length, (W1 - W0).length / 2, 6.3, .6


def west(s, out=0.0):
    return tuple(W0 + D * s + OUT * out)


WEST = [west(0), west(MID - HALF), west(MID - HALF, JUT), west(MID + HALF, JUT), west(MID + HALF), west(LENGTH)]
CORNER, CHORD = span(tuple(W1), tuple(S0))
RAD = 5.0  # la pantalla: cuerda de 8 m y flecha de 2 m
BOW = [((CHORD / 2) + RAD * math.sin(a), 3 - RAD * math.cos(a)) for a in (math.radians(-53.1 + 106.2 * i / 14) for i in range(15))]
EAST = [(150.2 + 1.2 * math.sin(math.radians(q)) * 1.0, 43.9 - 2.5 * math.cos(math.radians(q))) for q in (30, 60, 90, 120, 150)]
RING = [*WEST, *(tuple((CORNER @ Vector((x, y, 0))).xy) for x, y in BOW[1:-1]), *STRAND, *EAST, *NORTH[:-1]]


def arched(m, w, xs, rng, y=0.0):
    """Las tres plantas bajo la cornisa: arcos, ventanas altas y huecos del friso."""
    z0 = SOCLE - .1
    low = [k.Hole(x, 1.35, 13.3, 16.1, .675) for x in xs]
    mid = [k.Hole(x, 1.3, 18.6, 22.0) for x in xs]
    top = [k.Hole(x, 1.2, 24.75, 26.1) for x in xs]
    k.wall(m, 0, w, FOOT, z0 + .1, y - .12, [], "granito_claro", 0, "granito_claro", 2.4, .7, .02)
    k.wall(m, 0, w, z0, 17.8, y, low, WALL, .4, STONE, 1.8, .62, .02)
    k.wall(m, 0, w, 17.8, BAND, y, mid, WALL, .34, STONE, 1.8)
    k.wall(m, 0, w, BAND, NECK, y, top, WALL, .3, STONE, 1.8)
    for h in low:
        k.light(m, h, y + .25, rng, 2, 4, "escaparate")
        if not p.Detail.far:
            p.keystone(m, h.x, 16.72, 17.3, .34, y - .1, y + .05)
    for h in mid:
        k.light(m, h, y + .22, rng, 2, 5, "escaparate")
        k.architrave(m, h, y, .14, .04)
    for h in top:
        k.light(m, h, y + .18, rng, 2, 2, "escaparate")
        for s in (-1, 1):
            k.shaft(m, h.x + s * 1.02, y, BAND + .3, NECK, .36, .08, cap=.2)


def plain(m, w, xs, rng):
    """Frente de Duncannon Street: huecos rectos, sin orden."""
    k.wall(m, 0, w, FOOT, SOCLE, -.12, [], "granito_claro", 0, "granito_claro", 2.4, .7, .02)
    for z0, z1, lo, hi in ((SOCLE - .1, 17.4, 13.6, 16.4), (17.4, 21.4, 18.2, 20.7), (21.4, NECK, 22.4, 24.7)):
        holes = [k.Hole(x, 1.3, lo, hi) for x in xs]
        k.wall(m, 0, w, z0, z1, 0, holes, WALL, .34, STONE, 1.8)
        for h in holes:
            k.light(m, h, .22, rng, 2, 4, "escaparate")
            m.box(h.box[0] - .1, h.box[1] + .1, -.1, .1, lo - .14, lo, STONE, "b")


def attic(m, w, xs, rng):
    """Dos plantas sobre la cornisa; y=0 es ya su plano, retranqueado."""
    for z0, z1, lo, hi in ((CORN - .2, 31.3, 28.75, 30.6), (31.3, EAVE, 31.95, 34.0)):
        holes = [k.Hole(x, 1.25, lo, hi) for x in xs]
        k.wall(m, 0, w, z0, z1, 0, holes, WALL, .3, STONE, 1.8)
        for h in holes:
            k.light(m, h, .18, rng, 2, 3, "escaparate")
            m.box(h.box[0] - .1, h.box[1] + .1, -.09, .1, lo - .13, lo, STONE, "b")


# plano del ático: retranqueo de cada tramo y frente cóncavo de la esquina
def upper_ring():
    back = {"w": 1.2, "s0": 2.0, "s": 1.1, "n": .9}
    inset = lambda a, b, d: ((a := Vector(a)) + (n := Vector(((b[1] - a.y), -(b[0] - a.x))).normalized() * -d), Vector(b) - a, n)  # noqa: E731

    def meet(one, two):
        (a, d, _), (b, e, _) = one, two
        return a + d * ((b - a).cross(e) / d.cross(e))
    w, s0 = inset(tuple(W0), tuple(W1), back["w"]), inset(STRAND[0], STRAND[1], back["s0"])
    mid, inward = (W1 + S0) / 2, -(OUT + Vector((.21, -.977))).normalized()
    cut = (mid + inward * 5.4, S0 - W1, None)
    a, b = meet(w, cut), meet(cut, s0)
    s = [inset(p0, p1, back["s"]) for p0, p1 in zip(STRAND[1:], STRAND[2:])]
    side = (Vector(STRAND[1]), s0[2], None)
    n = [inset(p0, p1, back["n"]) for p0, p1 in zip(NORTH, NORTH[1:])]
    end = (Vector((147.6, 43)), Vector((-.1, 1)), None)
    chord = [a + (b - a) * t + inward * .55 * math.sin(math.pi * t) for t in (i / 8 for i in range(9))]
    ring = [meet(n[-1], w), *chord, meet(s0, side), meet(side, s[0]), *(meet(u, v) for u, v in zip(s, s[1:])), meet(s[-1], end), meet(end, n[0]), *(meet(u, v) for u, v in zip(n, n[1:]))]
    return [tuple(q) for q in ring]


UPPER = upper_ring()  # 0 a 1, la plaza; 1 a 9, la esquina; 9 a 10, primer tramo del Strand


def ship(m, x, z, y, s):
    """El Goede Hoop en relieve: casco, tres palos y velas hinchadas. Composición propia."""
    hull = [(-1.0, .34), (-.86, .02), (.62, 0), (1.0, .42), (.72, .3), (-.5, .22), (-.62, .5), (-1.02, .56)]
    m.polygon([(x + a * s, z + b * s) for a, b in hull], y - .12, y, STONE)
    for i, (at, h) in enumerate(((-.55, 1.15), (.05, 1.4), (.55, 1.1))):
        m.tube([(x + at * s, y - .05, z + .2 * s), (x + at * s, y - .05, z + h * s)], .03 * s, STONE, 5)
        for lo, hi, w in ((.42, .72, .25), (.78, h - .12, .18)):
            rows = [[(x + (at + w * u) * s, y - .05 - .13 * s * math.cos(u * 1.3) * math.sin(math.pi * (.15 + .7 * v)), z + (lo + (hi - lo) * v) * s) for u in (-1, -.5, 0, .5, 1)] for v in (0, .33, .66, 1)]
            m.grid(rows, STONE)
    for i in range(4):  # olas
        m.tube([(x + (-1.3 + .65 * i + .16 * j) * s, y - .05, z + (-.06 + .05 * math.sin(j * 1.57)) * s) for j in range(5)], .05 * s, STONE, 5)


def shield(m, x, z, y, h):
    w = h * .42
    ring = [(x - w, z + h * .5), (x - w, z - h * .1), (x - w * .6, z - h * .36), (x, z - h * .5), (x + w * .6, z - h * .36), (x + w, z - h * .1), (x + w, z + h * .5)]
    m.polygon(ring, y - .1, y, STONE)
    k.panel(m, x - w * .7, x + w * .7, z - h * .12, z + h * .4, y - .1, STONE, .04, .04)


def beasts(m, x, z, y, s):
    """Relieve del friso: dos antílopes afrontados, esquemáticos y propios."""
    for q in (-1, 1):
        P = lambda a, b: (x + q * a * s, y - .05, z + b * s)  # noqa: E731,B023
        m.tube([P(.95, .72), P(.6, .78), P(.32, .8)], lambda t: s * (.17 - .02 * t), STONE, 7)
        m.tube([P(.36, .84), P(.2, 1.1), P(.12, 1.24)], lambda t: s * (.12 - .05 * t), STONE, 6)
        m.tube([P(.16, 1.24), P(.0 + .02, 1.14)], .06 * s, STONE, 6)
        for a in (.9, .8, .42, .32):
            m.tube([P(a, .7), P(a + .03, .36), P(a, .02)], lambda t: s * (.06 - .03 * t), STONE, 5)
        m.tube([P(.16, 1.3), P(.24, 1.5), P(.14, 1.66)], lambda t: s * (.03 - .02 * t), STONE, 5)


def order(m, x, z0, z1, r, y):
    """Columna corintia; de lejos, sin talla."""
    p.column(m, x, y, z0, z1, r, 22)


def runs(length, pitch=3.35):
    n = max(1, round(length / pitch))
    return [length * (i + .5) / n for i in range(n)]


def strand():
    m, rng = Mesh(), random.Random(1933)
    for i, (a, b) in enumerate(zip(STRAND, STRAND[1:])):
        at, length = span(a, b)
        part = Mesh()
        xs = runs(length - (1.5 if i == 0 else 0))
        if i == 0:
            xs = [x + 1.5 for x in xs]
        arched(part, length, xs, rng)
        if i == 0:
            beasts(part, .85, 24.75, 0, .85)
            k.quoins(part, 0, -1, SOCLE, BAND, 0, STONE, .5, .06, (.7, 1.0))
        for x in ((length - .02,) if i < 2 else ()):
            k.quoins(part, x, 1, SOCLE, BAND, 0, STONE, .5, .05, (.5, .7))
        if i == 1:  # centro: balcón y tres relieves
            c = length / 2
            part.box(c - 1.5, c + 1.5, -1.0, 0, 18.0, 18.25, STONE, "b")
            k.railing(part, c - 1.45, c + 1.45, -.92, 18.25, 1.0, .16, ends=.9)
            for d in (-1.2, 1.2):
                k.console(part, c + d, 18.0, 0, .8, .7, STONE, .3)
            for d in (-1.7, 1.7):
                beasts(part, c + d, 22.55, 0, .75)
        m.add(part, at)
    # extremo redondeado
    end = [STRAND[-1], *EAST, NORTH[0]]
    for z0, z1, d, mat in ((FOOT, SOCLE, .12, "granito_claro"), (SOCLE, NECK, 0, WALL)):
        m.sweep([(d, z0), (d, z1)], end, mat, caps=False)
    at, length = span(EAST[1], EAST[3])
    part = Mesh()
    for lo, hi in ((13.6, 16.4), (18.2, 20.9), (22.6, 24.6)):
        part.box(length / 2 - .55, length / 2 + .55, -.34, -.28, lo, hi, "vidrio", "b")
        k.architrave(part, k.Hole(length / 2, 1.1, lo, hi), -.28, .14, .1)
    m.add(part, at)
    return m


def plaza():
    """Trece huecos: cinco, tres en el cuerpo central y cinco."""
    m, rng = Mesh(), random.Random(13)
    for i in (0, 4):
        at, length = span(WEST[i], WEST[i + 1])
        part = Mesh()
        gap = 1.5 if i == 4 else .3  # hacia la esquina queda el machón de la hornacina
        xs = [(length - gap) * (j + .5) / 5 + (0 if i == 4 else gap) for j in range(5)]
        arched(part, length, xs, rng)
        if i == 4:
            x = length - .8
            k.quoins(part, length, 1, SOCLE, 23.6, 0, STONE, .5, .06, (.35, .5))
            beasts(part, x, 24.75, 0, .85)
            part.box(x - .62, x + .62, -.42, 0, 13.0, 13.4, STONE, "b")
            k.statue(part, x, -.2, 13.4, 2.7)
        m.add(part, at)
    for i in (1, 3):
        at, length = span(WEST[i], WEST[i + 1])
        part = Mesh()
        part.wall(0, length, FOOT, CORN, 0, [], WALL)
        m.add(part, at)
    at, w = span(WEST[2], WEST[3])
    part, c = Mesh(), w / 2
    xs = [c + d for d in (-3.9, 0, 3.9)]
    arched(part, w, xs, rng)
    for x in (c - 5.75, c - 1.95, c + 1.95, c + 5.75):
        p.pilaster(part, x, .95, -.22, .22, 17.9, BAND, 1.15)
    part.box(c - 5.2, c + 5.2, -1.15, 0, 17.72, 17.98, STONE, "b")
    rail(part, [(c - 5.2, 0), (c - 5.2, -1.15), (c + 5.2, -1.15), (c + 5.2, 0)], 17.98, 19.0, pier=.4)
    for x in (c - 4.9, c - 1.95, c + 1.95, c + 4.9):
        k.console(part, x, 17.72, 0, .85, .85, STONE, .34)
    # cuerpo alto: cuatro columnas embebidas, escudos y frontón con el barco
    y = .5
    holes = [k.Hole(x, 1.5, lo, hi) for x in xs for lo, hi in ((28.5, 30.4), (31.2, 32.9))]
    k.wall(part, 0, w, CORN - .1, EAVE - .9, y, holes, WALL, .3, STONE, 1.8)
    for h in holes:
        k.light(part, h, y + .2, rng, 2, 3, "escaparate")
        k.architrave(part, h, y, .13, .04)
    for x in (c - 5.75, c - 1.95, c + 1.95, c + 5.75):
        order(part, x, CORN + .05, EAVE - .9, .36, y - .05)
    k.cornice(part, [(0, 4), (0, y - .35), (w, y - .35), (w, 4)], EAVE - .9, EAVE + .15, .5, STONE, 0, False, .5)
    for x, s in ((0, 1), (w, -1)):
        q = [(x, y, CORN - .1), (x, 4, CORN - .1), (x, 4, EAVE), (x, y, EAVE)]
        part.face(q[::-1] if s > 0 else q, WALL)
    if not p.Detail.far:
        for x in xs:
            shield(part, x, 30.83, y, .62)
        ship(part, c, EAVE + .42, y - .37, 1.05)
    gable(part, c, EAVE + .1, w / 2 - .1, 2.1, y - .35, 6, mark=False)
    m.add(part, at)
    return m


def duncannon():
    m, rng = Mesh(), random.Random(9)
    for a, b in zip(NORTH, NORTH[1:]):
        at, length = span(a, b)
        part = Mesh()
        plain(part, length, runs(length, 3.45), rng)
        m.add(part, at)
    return m


def screen():
    """La esquina: podio curvo de granito, cuatro columnas corintias y el muro de la puerta detrás."""
    m, rng, c, back = Mesh(), random.Random(4), CHORD / 2, .75
    m.sweep([(.3, FOOT), (.3, 11.6), (.2, 11.8), (.2, SOCLE - .25), (.34, SOCLE - .2), (.34, SOCLE)], BOW, "granito_claro", caps=False)
    inner = [(0, back), (CHORD, back)]
    for z, up in ((SOCLE, True), (BAND, False)):
        ring = [*BOW, *inner[::-1]]
        m.face([(x, y, z) for x, y in (ring if up else ring[::-1])], STONE)
    ring = offset(BOW, .34)
    for (a, b), (d, e) in zip(zip(ring, ring[1:]), zip(BOW, BOW[1:])):
        m.face([(*a, SOCLE), (*b, SOCLE), (*e, SOCLE), (*d, SOCLE)], STONE)
    door = k.Hole(c, 1.9, SOCLE, 17.0, .95)
    high = k.Hole(c, 1.7, 19.4, 22.3, .5)
    sides = [k.Hole(c + s * 2.5, 1.0, lo, hi) for s in (-1, 1) for lo, hi in ((13.4, 16.6), (19.6, 22.4))]
    k.wall(m, 0, CHORD, SOCLE - .1, 18.7, back, [door, *(h for h in sides if h.z0 < 15)], WALL, .5, STONE, 1.6, .62, .02)
    k.wall(m, 0, CHORD, 18.7, BAND, back, [high, *(h for h in sides if h.z0 > 15)], WALL, .4, STONE, 1.6)
    for x, s in ((0, 1), (CHORD, -1)):
        q = [(x, 0, SOCLE), (x, back, SOCLE), (x, back, BAND), (x, 0, BAND)]
        m.face(q if s > 0 else q[::-1], WALL)
    k.light(m, door, back + .35, rng, 4, 6, "bronce")
    k.archivolt(m, door, back, .3, .1)
    p.cartouche(m, c, 18.55, back - .05, 1.0, .8)
    k.light(m, high, back + .25, rng, 4, 5, "escaparate")
    for h in sides:
        k.light(m, h, back + .25, rng, 2, 4, "escaparate")
    for a in (-41, -15.5, 15.5, 41):
        q = math.radians(a)
        order(m, c + 4.45 * math.sin(q), SOCLE, BAND, .52, 3 - 4.45 * math.cos(q))
    # rótulo del friso, doblado con la curva
    words = Mesh()
    text(words, "SUID-AFRIKA", 0, 0, 25.15, .62, STONE, thick=.13)
    bent = [((RAD + .006 - y) * math.sin(x / RAD), -(RAD + .006 - y) * math.cos(x / RAD), z) for x, y, z in words.verts]
    words.verts = [(c + x, 3 + y, z) for x, y, z in bent]
    words.names = [DARK]
    m.add(words)
    return m


def belts():
    """Cornisas, impostas, balaustradas y cubiertas, corridas por todo el contorno."""
    m = Mesh()
    n = len(RING)
    m.sweep([(.2, FOOT), (.2, 11.2), (.12, 11.35)], RING, "granito_claro", closed=True)
    skip = range(len(WEST) - 1, len(WEST) + len(BOW) - 2)  # la pantalla lleva su propio podio
    line = RING[skip.stop:] + RING[:skip.start + 1]
    k.string(m, line, SOCLE - .08, .16, .3)
    k.string(m, line, 17.68, .08, .22)
    m.sweep([(0, BAND - .1), (.06, BAND - .02), (.06, BAND + .16), (.14, BAND + .24), (.14, BAND + .32), (0, BAND + .36)], RING, STONE, closed=True)
    m.sweep([(0, BAND + .3), (0, NECK)], RING[skip.start:skip.stop + 1], STONE, caps=False)
    m.sweep([(0, NECK - .02), (.1, NECK + .08), (.12, NECK + .3), (.3, NECK + .42), (.66, NECK + .5), (.66, NECK + .72), (.8, NECK + .8), (.86, CORN - .14), (.86, CORN - .04), (0, CORN + .04), (-.4, CORN + .04)], RING, STONE, closed=True)
    if not p.Detail.far:
        for a, b in zip(RING, RING[1:] + RING[:1]):  # modillones
            at, length = span(a, b)
            part = Mesh()
            c = round(length / .62)
            for i in range(c):
                x = length * (i + .5) / c
                part.box(x - .1, x + .1, -.6, -.1, NECK + .32, NECK + .5, STONE, "bt")
            m.add(part, at)
    rail(m, RING, CORN + .04, TOP, closed=True, blind={i for i in (1, 3)})
    deck(m, RING, CORN)
    # ático
    m.sweep([(0, EAVE - .1), (.08, EAVE), (.4, EAVE + .16), (.5, EAVE + .3), (.5, EAVE + .4), (-.4, EAVE + .45)], UPPER, STONE, closed=True)
    m.sweep([(0, 31.05), (.06, 31.1), (.06, 31.3), (0, 31.35)], UPPER, STONE, closed=True)
    rail(m, UPPER, EAVE + .45, ROOF, closed=True)
    deck(m, UPPER, EAVE + .47, [w for w in WELLS])
    for w in WELLS:
        m.sweep([(0, 9), (0, EAVE + 1.0), (-.3, EAVE + 1.0), (-.3, EAVE + .4)], w[::-1], WALL, closed=True)
        deck(m, w, 9.1)
    for a, b, c, d, z in ((90, 96, 31, 36, 39.4), (89.5, 94, 40, 47, 38.4), (124, 137, 42, 46.5, 38.2), (103, 107, 47, 52, 38.6)):  # casetones de cubierta
        m.box(a, b, c, d, EAVE + .4, z, WALL, "d")
        m.box(a - .15, b + .15, c - .15, d + .15, z, z + .15, LEAD, "")
    return m


def top():
    """Las dos plantas del ático, por todo el contorno."""
    m, rng = Mesh(), random.Random(35)
    for i, (a, b) in enumerate(zip(UPPER, UPPER[1:] + UPPER[:1])):
        at, length = span(a, b)
        part = Mesh()
        if 1 <= i < 9:  # esquina cóncava: tres ejes repartidos en ocho tramos
            k.wall(part, 0, length, CORN - .2, EAVE, 0, [], WALL)
        elif length < 2.4:
            k.wall(part, 0, length, CORN - .2, EAVE, 0, [], WALL)
        else:
            xs = runs(length)
            if i == 0:  # el cuerpo central tapa los suyos
                xs = [x for x in xs if abs(x - (MID + 0)) > HALF + .7]
            attic(part, length, xs, rng)
            if i == 11:  # tres ejes entre cuatro columnas, sobre el Strand
                c = length / 2
                for x in (c - 5.02, c - 1.67, c + 1.67, c + 5.02):
                    order(part, x, CORN + .05, EAVE - .05, .34, -.2)
                k.railing(part, c - 4.9, c + 4.9, -.34, CORN + .1, 1.4, .2)
        m.add(part, at)
    # huecos de la esquina, sobre la cuerda cóncava
    for j in (2, 4.5, 7):
        i = int(j)
        a, b = Vector(UPPER[i]), Vector(UPPER[i + 1])
        c = a.lerp(b, .5 if j != 4.5 else 0) if j != 4.5 else Vector(UPPER[5])
        d = (b - a).normalized() if j != 4.5 else (Vector(UPPER[9]) - Vector(UPPER[1])).normalized()
        part = Mesh()
        for lo, hi in ((28.75, 30.6), (31.9, 34.0)):
            part.box(-.8, .8, -.1, .1, lo, hi, "vidrio", "b")
            for x in (-.27, .27):
                part.box(x - .02, x + .02, -.13, -.1, lo, hi, "escaparate", "b")
            for t in (.33, .66):
                part.box(-.8, .8, -.13, -.1, lo + (hi - lo) * t - .02, lo + (hi - lo) * t + .02, "escaparate", "b")
            k.architrave(part, k.Hole(0, 1.6, lo, hi), -.06, .17, .12)
            if not p.Detail.far:
                p.keystone(part, 0, hi + .02, hi + .45, .34, -.28, 0)
        m.add(part, Matrix.Translation((*c, 0)) @ Matrix.Rotation(math.atan2(d.y, d.x), 4, "Z"))
    for i, s in ((1, -1), (9, 1)):  # cadenas de las dos aristas
        for a, b, side in ((UPPER[i - 1], UPPER[i], 1), (UPPER[i], UPPER[i + 1], -1)):
            at, length = span(a, b)
            part = Mesh()
            k.quoins(part, length if side > 0 else 0, side, CORN, EAVE, 0, STONE, .45, .05, (.55, .8))
            m.add(part, at)
    return m


def colours(u, v):
    """Bandera de Sudáfrica, a la resolución de la malla: proporción 3:2 en quinceavos de alto."""
    x, y = u * 1.5, abs(v - .5)
    d = (y - (.5 - x)) / math.sqrt(2) if x < .5 else 9  # distancia a la diagonal de la Y
    lane = min(y, abs(d)) if x < .5 else y
    inside = x < .5 and y < .5 - x - .001  # triángulo del asta
    if lane < 1 / 10:
        return "verde_puente"
    if lane < 1 / 6:
        return "panel_amarillo" if inside else "bandera_blanca"
    return "negro" if inside else "bandera_roja" if v < .5 else "bandera_azul"


def build(define, put):
    define("strand", strand(), shift())
    define("plaza", plaza(), shift())
    define("duncannon", duncannon(), shift())
    define("pantalla", screen(), CORNER)
    define("cornisas", belts(), shift())
    define("atico", top(), shift())
    mast = Mesh()
    mast.lathe([(.3, CORN), (.3, CORN + .7), (.13, CORN + .9), (.07, 41.6), (.13, 41.65), (.13, 41.8), (.004, 41.95)], (CHORD / 2, .4), "blanco", 8)
    define("asta", mast, CORNER)
    flag = Mesh()
    banner(flag, 0, 0, 0, 2.7, 1.8, colours, 30, 20)
    define("bandera", flag, CORNER @ Matrix.Translation((CHORD / 2, .4, 41.5)) @ Matrix.Rotation(.5, 4, "Z"))
