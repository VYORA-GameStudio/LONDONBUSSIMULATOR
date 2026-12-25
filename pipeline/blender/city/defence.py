"""Ministry of Defence, Main Building (E. Vincent Harris, proyecto de 1913-1939, terminado en 1959).

Vanos y niveles contados sobre una fotografía aérea del ministerio (OGL); largos, de la planta de Overture; pabellones,
retranqueo del último piso y cubiertas, de LiDAR. Del flanco sur y el frente del río no hay foto: repiten los mismos módulos.
Local: X de norte (0) a sur, Z=0 en la acera, exterior hacia -Y.
"""
import math
import random

from mathutils import Matrix

import kit as k
import parts as p
from kit import Hole
from mesh import Mesh
from parts import GRANITE, LEAD, STONE, WALL

COPPER, STEEL = "cobre", "escaparate"
LENGTH = 161.1
PAV, WING, BAYS = 16.2, 32.4, 9
RECESS = .7  # las alas quedan detrás de los pabellones
SETBACK = 3.8  # retranqueo de la última planta de las alas
FIELD = 14.4  # módulo de cuatro vanos de los flancos
DEEP = 9.0  # fondo del ático de cada pabellón
PODIUM, TOP, ROOF, EAVES, RIDGE = 8.5, 26.0, 29.6, 38.4, 40.1
ROWS = (11.5, 14.8, 18.1, 21.4, 24.6)


def glazing(m, h, y, rng):
    k.light(m, h, y, rng, 4, 6 if h.z0 + 1.7 < h.spring else 3, STEEL)


def blocked(m, h, y):
    """Ventana «Gibbs»: jambas de bloques alternos, clave triple y guardapolvo."""
    a, b, c, d = h.box
    k.architrave(m, h, y, .2, .07)
    n = 4 if p.Detail.far else 5
    step = (d - c) / (2 * n - 1)
    for i in range(n):
        z = c + 2 * i * step
        for s0, s1 in ((a - .42, a), (b, b + .42)):
            m.box(s0, s1, y - .15, y, z, z + step, STONE, "b")
    for i in (-1, 0, 1):
        m.box(h.x + i * .3 - .13, h.x + i * .3 + .13, y - .17 - .05 * (i == 0), y, d - .02, d + .5 + .06 * (i == 0), STONE, "b")
    k.hood(m, h.x, h.w + 1.1, d + .52, y, .3, False)


def podium(m, x0, x1, xs, y, rng, gibbs):
    """Basamento: zócalo de granito, ventanas altas alternas y entreplanta."""
    m.box(x0, x1, y - .16, y + .1, 0, 1.0, GRANITE, "bd")
    m.box(x0, x1, y - .1, y + .1, 1.0, 1.18, STONE, "bd")
    low = [Hole(x, 1.4, 1.95, 5.05) for x in xs]
    high = [Hole(x, 1.3, 6.1, 7.6) for x in xs]
    k.wall(m, x0, x1, 1.1, 5.75, y, low, WALL, .42)
    k.wall(m, x0, x1, 5.75, PODIUM, y, high, WALL, .42)
    for i, h in enumerate(low):
        glazing(m, h, y + .34, rng)
        if gibbs(i):
            blocked(m, h, y)
        else:
            m.box(h.box[0] - .12, h.box[1] + .12, y - .1, y + .1, 1.8, 1.95, STONE, "b")
    for h in high:
        glazing(m, h, y + .34, rng)
        m.box(h.box[0] - .1, h.box[1] + .1, y - .07, y + .1, 5.98, 6.1, STONE, "b")


def shaft_wall(m, x0, x1, xs, y, rng, rows, z0, z1):
    """Paño liso con filas de ventanas de acero sin marco, como en el edificio."""
    levels = [z0] + [(a + b) / 2 for a, b in zip(rows, rows[1:])] + [z1]
    for z, a, b in zip(rows, levels, levels[1:]):
        holes = [Hole(x, 1.25, z - 1, z + 1) for x in xs]
        k.wall(m, x0, x1, a, b, y, holes, WALL, .38)
        for h in holes:
            glazing(m, h, y + .3, rng)
            m.box(h.box[0] - .08, h.box[1] + .08, y - .06, y + .1, z - 1.12, z - 1, STONE, "b")


def bands(m, path, top=TOP):
    """Cornisa del basamento e imposta bajo la última planta."""
    m.sweep([(0, PODIUM), (.08, PODIUM + .06), (.12, PODIUM + .2), (.34, PODIUM + .32), (.38, PODIUM + .5), (.1, PODIUM + .62), (0, PODIUM + .66)], path, STONE, caps=False)
    m.sweep([(0, top), (.06, top + .05), (.1, top + .2), (.26, top + .3), (.28, top + .42), (0, top + .5)], path, STONE, caps=False)


def entablature(m, path, z0, z1, out, mat=STONE):
    h = z1 - z0
    m.sweep([(0, z0), (.05, z0 + .02), (.05, z0 + .3 * h), (.1, z0 + .34 * h), (.1, z0 + .42 * h), (out * .8, z0 + .6 * h), (out * .8, z0 + .8 * h), (out, z0 + .9 * h), (out, z1), (-.4, z1 + .05)], path, mat, caps=False)


def seams(m, a, b, c, d, n):
    """Faldón de cobre a-b (alero) c-d (cumbrera) con juntas alzadas."""
    m.face([a, b, c, d], COPPER)
    if p.Detail.far:
        return
    mix = lambda u, v, t: tuple(i + (j - i) * t for i, j in zip(u, v))  # noqa: E731
    for i in range(1, n):
        m.tube([mix(a, b, i / n), mix(d, c, i / n)], .035, COPPER, 4)


def pavilion():
    """Pabellón de tres vanos: cuerpo, ático con ventanas de frontón y cubierta de cobre a dos aguas."""
    m, rng, w = Mesh(), random.Random(41), PAV
    xs = [w / 2 + 3.4 * i for i in (-1, 0, 1)]
    back = RECESS + .5
    podium(m, 0, w, xs, 0, rng, lambda i: i != 1)
    shaft_wall(m, 0, w, xs, 0, rng, ROWS, PODIUM, TOP)
    shaft_wall(m, 0, w, xs, 0, rng, (27.75,), TOP, ROOF - .7)
    for x, turn in ((0, 1), (w, -1)):  # costados hasta el ala y, arriba, del ático
        for z0, z1, y1 in ((0, TOP, back), (TOP, EAVES, DEEP)):
            q = [(x, y1, z0), (x, 0, z0), (x, 0, z1), (x, y1, z1)]
            m.face(q if turn > 0 else q[::-1], WALL)
    path = [(0, back), (0, 0), (w, 0), (w, back)]
    bands(m, path)
    ring = [(0, DEEP), (0, 0), (w, 0), (w, DEEP)]
    # faja manchada de verdín bajo el ático: agua que cae del vierteaguas de cobre
    m.sweep([(0, ROOF - .72), (.1, ROOF - .66), (.12, ROOF - .1)], ring, "verdin", caps=False)
    m.sweep([(.12, ROOF - .1), (.36, ROOF), (.38, ROOF + .16), (-.05, ROOF + .3)], ring, COPPER, caps=False)
    y = .25
    low, high = [Hole(x, 1.3, 30.3, 33.1) for x in xs], [Hole(x, 1.25, 34.75, 36.55) for x in xs]
    k.wall(m, 0, w, ROOF, 33.95, y, low, WALL, .4)
    k.wall(m, 0, w, 33.95, EAVES, y, high, WALL, .4)
    for h in low:
        glazing(m, h, y + .3, rng)
        k.architrave(m, h, y, .2, .07)
        k.hood(m, h.x, 2.1, 33.35, y, .26, True)
        if not p.Detail.far:
            a, b, z = h.x - 1.05, h.x + 1.05, 33.63
            m.face([(a, y - .06, z), (b, y - .06, z), (h.x, y - .06, z + .5)], STONE)
            for s0, s1 in ((a, h.x), (h.x, b)):
                za, zb = (z, z + .5) if s0 == a else (z + .5, z)
                q = [(s0, y - .24, za), (s1, y - .24, zb), (s1, y - .24, zb + .13), (s0, y - .24, za + .13)]
                m.face(q, STONE)
                m.face([q[3], q[2], (s1, y, zb + .13), (s0, y, za + .13)], STONE)
                m.face([(s0, y, za), (s1, y, zb), q[1], q[0]], STONE)
    for h in high:
        glazing(m, h, y + .3, rng)
        m.box(h.box[0] - .1, h.box[1] + .1, y - .08, y + .1, 34.6, 34.75, STONE, "b")
    for a, b in ((0, 1.7), (w - 1.7, w)):  # machones de esquina
        m.box(a, b, 0, y + .1, ROOF + .2, EAVES - .9, WALL, "bd")
    entablature(m, ring, EAVES - .95, EAVES, .62)
    # dos aguas con la cumbrera paralela a Whitehall y frontones en los costados
    e, c, o = EAVES + .02, DEEP / 2, .66
    seams(m, (-o, -o, e), (w + o, -o, e), (w + o, c, RIDGE), (-o, c, RIDGE), 26)
    seams(m, (w + o, DEEP + o, e), (-o, DEEP + o, e), (-o, c, RIDGE), (w + o, c, RIDGE), 26)
    for x, s in ((0, -1), (w, 1)):
        tri = [(x, DEEP, e), (x, 0, e), (x, c, RIDGE - .15)]
        m.face(tri if s < 0 else tri[::-1], WALL)
        for ya, yb in ((-o, c), (DEEP + o, c)):  # cornisas inclinadas del frontón
            q = [(x + s * o, ya, e - .05), (x + s * o, yb, RIDGE - .05), (x + s * o, yb, RIDGE - .42), (x + s * o, ya, e - .3)]
            under = [(x, ya, e - .3), (x, yb, RIDGE - .42), q[2], q[3]]
            for f in (q, under):
                m.face(f, STONE)
                m.face(f[::-1], STONE)
    m.lathe([(.09, RIDGE - .2), (.07, RIDGE + 4.5), (.045, RIDGE + 9)], (w / 2, c), "blanco", 8)
    m.lathe([(.12, RIDGE + 9), (.15, RIDGE + 9.12), (.02, RIDGE + 9.25)], (w / 2, c), "dorado", 8)
    return m


def wing():
    """Ala de nueve vanos con la última planta retranqueada."""
    m, rng, w, y = Mesh(), random.Random(42), WING, RECESS
    xs = [w / BAYS * (i + .5) for i in range(BAYS)]
    podium(m, 0, w, xs, y, rng, lambda i: i % 2 == 1)
    shaft_wall(m, 0, w, xs, y, rng, ROWS, PODIUM, TOP)
    bands(m, [(0, y), (w, y)])
    m.box(0, w, y, y + .4, TOP + .4, TOP + .75, STONE, "lrd")
    m.face([(0, y + .4, TOP + .5), (w, y + .4, TOP + .5), (w, y + SETBACK, TOP + .5), (0, y + SETBACK, TOP + .5)], LEAD)
    shaft_wall(m, 0, w, xs, y + SETBACK, rng, (27.85,), TOP + .4, 29.1)
    entablature(m, [(0, y + SETBACK), (w, y + SETBACK)], 29.0, 29.7, .3)
    return m


def flank(columns=False):
    """Flanco de cuatro vanos a haces; con `columns`, galería dórica en el ático (solo Horse Guards Avenue)."""
    m, rng, w, y = Mesh(), random.Random(43), FIELD, RECESS
    xs = [w / 4 * (i + .5) for i in range(4)]
    podium(m, 0, w, xs, y, rng, lambda i: i % 2 == 1)
    shaft_wall(m, 0, w, xs, y, rng, ROWS, PODIUM, TOP)
    shaft_wall(m, 0, w, xs, y, rng, (27.75,), TOP, ROOF)
    bands(m, [(0, y), (w, y)])
    entablature(m, [(0, y), (w, y)], ROOF - .1, ROOF + .55, .35)
    back = y + (2.2 if columns else 0)
    if columns:
        m.face([(0, y, ROOF + .55), (w, y, ROOF + .55), (w, back, ROOF + .55), (0, back, ROOF + .55)], LEAD)
    shaft_wall(m, 0, w, xs, back, rng, (32.6, 35.6), ROOF + .5, 37.4)
    if columns:
        for i in range(8):
            c = w / 8 * (i + .5)
            m.lathe([(.5, ROOF + .55), (.5, ROOF + .8), (.42, ROOF + .85), (.41, 33), (.35, 36.5), (.36, 36.6), (.48, 36.8), (.48, 37)], (c, y + .5), STONE, 8 if p.Detail.far else 20)
            m.box(c - .52, c + .52, y - .02, y + 1.02, 37, 37.2, STONE)
        m.box(0, w, y + .02, back + .1, 37.2, 37.5, STONE, "lrt")
    entablature(m, [(0, y), (w, y)], 37.2, EAVES, .62)
    d = PAV - .6  # el flanco es también el costado exterior de su cuerpo alto: cubierta completa y cara interior
    ridge = (d + y) / 2
    seams(m, (0, y - .66, EAVES + .02), (w, y - .66, EAVES + .02), (w, ridge, RIDGE - .3), (0, ridge, RIDGE - .3), 24)
    inner = Mesh()
    shaft_wall(inner, 0, w, xs, 0, rng, (32.6, 35.6), ROOF - 1.6, 37.4)
    entablature(inner, [(0, 0), (w, 0)], 37.2, EAVES, .5)
    seams(inner, (0, -.54, EAVES + .02), (w, -.54, EAVES + .02), (w, d - ridge, RIDGE - .3), (0, d - ridge, RIDGE - .3), 24)
    m.add(inner, p.shift(w, d) @ Matrix.Rotation(math.pi, 4, "Z"))
    return m


def corner():
    """Costado ciego de un pabellón, con las fajas que doblan la esquina."""
    m = Mesh()
    m.box(0, DEEP, -.14, .1, 0, 1.0, GRANITE, "bdl")
    k.wall(m, 0, DEEP, 1, TOP, 0, [], WALL)
    k.wall(m, 0, DEEP, TOP, ROOF, 0, [], WALL)
    m.face([(DEEP, 0, 0), (DEEP, RECESS + .1, 0), (DEEP, RECESS + .1, EAVES), (DEEP, 0, EAVES)], WALL)
    bands(m, [(0, 0), (DEEP, 0), (DEEP, RECESS)])
    return m


def crest():
    """Tramo de seis vanos de los cuerpos transversales: ático a los dos lados y cubierta de cobre."""
    m, rng, w, d = Mesh(), random.Random(44), 21.6, PAV - 1.2
    xs = [w / 6 * (i + .5) for i in range(6)]
    for turn in (0, 1):
        side = Mesh()
        shaft_wall(side, 0, w, xs, 0, rng, (32.6, 35.6), ROOF - 1.6, 37.4)
        entablature(side, [(0, 0), (w, 0)], 37.2, EAVES, .5)
        seams(side, (0, -.54, EAVES + .02), (w, -.54, EAVES + .02), (w, d / 2, RIDGE - .3), (0, d / 2, RIDGE - .3), 36)
        m.add(side, p.shift() if not turn else p.shift(w, d) @ Matrix.Rotation(math.pi, 4, "Z"))
    return m


def decks(outline, wells):
    """Azoteas entre los cuerpos altos y castilletes de instalaciones, con las alturas de LiDAR."""
    m = Mesh()
    m.face([(x, y, 29.5) for x, y in outline], LEAD)
    for x0, x1, y0, y1 in wells:
        m.box(x0, x1, y0, y1, 29.4, 30.9, STONE, "dt")
        m.face([(x0, y0, 30.9), (x1, y0, 30.9), (x1, y1, 30.9), (x0, y1, 30.9)], LEAD)
    return m


def forecourt(length):
    """Murete y verja del patio inglés, a dos metros y medio de la fachada."""
    m, y = Mesh(), -2.6
    m.box(0, length, y - .2, y + .2, -.3, .75, STONE, "d")
    m.box(0, length, y - .26, y + .26, .75, .9, STONE)
    k.railing(m, 0, length, y, .9, .75, .16, True)
    return m
