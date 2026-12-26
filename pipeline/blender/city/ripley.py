"""Admiralty House (S. P. Cockerell, 1786-1788), Ripley Building (Thomas Ripley, 1723-1726) y la pantalla de Robert Adam (1759-1761).

Planta de Overture y alturas de LiDAR. De las fichas de Historic England salen las plantas, los materiales, los cinco vanos hacia la explanada, los tres
de Whitehall con el centro retranqueado y ventana veneciana, y el pórtico. No se ha podido ver ninguna foto: el dibujo de molduras, columnas,
hipocampos y verjas es estimado. Mismo origen que el Old Admiralty: X a lo largo de su fachada, Y hacia The Mall, Z=0 a 3,6 m sobre el mar.
"""
import math
import random

from mathutils import Matrix, Vector

import goggs as g
import kit as k
import parts as p
from admiralty import gable
from banqueting import ionic
from county import rail
from downing import flat_arch
from kit import Hole
from mesh import Mesh
from parts import DARK, IRON, LEAD, RUSTIC, STONE, WALL, shift
from victoria import clay

STOCK, BROWN, SLATE = "ladrillo_gris", "ladrillo_negro", "pizarra"  # el tono lo pone build_west
BAY = 3.36
# (arranque, alféizar, dintel) de cada planta, y cornisa y coronación
RIPLEY = ((1.6, 2.5, 5.1), (6.2, 7.2, 10.4), (11.4, 12.2, 14.3), 15.2, 16.4)
HOUSE = ((1.3, 2.2, 4.8), (5.9, 6.6, 9.9), (11.0, 11.9, 13.7), 14.9, 16.2)


def shell(m, w, xs, floors, brick, rng, hw=1.2, skip=(), y=0.0, order=True):
    """Paño de tres plantas de ladrillo con sótano, imposta, cornisa y antepecho de piedra."""
    (f0, a0, b0), (f1, a1, b1), (f2, a2, b2), corn, top = floors
    m.wall(0, w, -1.8, f0, y, [], STONE, 9)
    m.sweep([(0, f0 - .1), (.08, f0 - .04), (.08, f0 + .1), (0, f0 + .16)], [(0, y), (w, y)], STONE, caps=False)
    holes = [Hole(x, hw, a, b) for j, (a, b) in enumerate(((a0, b0), (a1, b1), (a2, b2))) for i, x in enumerate(xs) if (j, i) not in skip]
    k.wall(m, 0, w, f0, corn, y, holes, brick, .18, "blanco", 2.2)
    part = Mesh()
    for h in holes:
        k.light(part, h, .12, rng, 3, 4 if h.box[3] - h.z0 > 2 else 2)
        flat_arch(part, h, brick)
        part.box(h.box[0] - .1, h.box[1] + .1, -.1, .12, h.z0 - .14, h.z0, STONE, "b")
        if order and a1 - .1 < h.z0 < a1 + .1:  # planta noble: marco y guardapolvo
            k.architrave(part, h, 0, .17, .07)
            k.hood(part, h.x, hw + .75, b1 + .42, 0, .26)
    m.add(part, shift(0, y))
    m.sweep([(0, f1 - .15), (.09, f1 - .1), (.09, f1 + .16), (0, f1 + .22)], [(0, y), (w, y)], STONE, caps=False)
    k.cornice(m, [(0, y), (w, y)], corn - .3, corn + .5, .5, STONE, .5 if order else 0, False, .25)
    m.sweep([(-.03, corn + .5), (-.03, top - .12), (.06, top - .1), (.06, top), (-.35, top + .02), (-.35, corn)], [(0, y), (w, y)], brick if not order else STONE, caps=False)


def bay(floors, brick, order=True):
    m = Mesh()
    shell(m, BAY, [BAY / 2], floors, brick, random.Random(61 + order), order=order)
    return m


def corner(floors):
    """Cadena de sillares y vuelta de molduras en una esquina saliente."""
    m, turn = Mesh(), [(-.6, 0), (0, 0), (0, .6)]
    f0, f1, corn, top = floors[0][0], floors[1][0], floors[3], floors[4]
    n = round((corn - f0) / .42)
    for i in range(n):
        a, b = (.62, .4) if i % 2 else (.4, .62)
        z0, z1 = f0 + (corn - f0) * i / n + .012, f0 + (corn - f0) * (i + 1) / n - .012
        m.box(-a, .06, -.06, b, z0, z1, STONE, "l")
    m.box(-.6, .1, -.1, .6, -1.8, f0 + .1, STONE, "db")
    for z in (f1 - .15,):
        m.sweep([(0, z), (.1, z + .05), (.1, z + .32), (0, z + .38)], turn, STONE)
    k.cornice(m, turn, corn - .3, corn + .5, .51, STONE, 0, False, .25)
    m.sweep([(-.02, corn + .5), (-.02, top - .12), (.07, top - .1), (.07, top + .01), (-.35, top + .03)], turn, STONE)
    return m


def column(m, x, y, z0, z1, r, cap="jónico"):
    seg = 8 if p.Detail.far else 20
    m.box(x - r * 1.36, x + r * 1.36, y - r * 1.36, y + r * 1.36, z0, z0 + r * .4, STONE, "d")
    b, top = z0 + r * .4, z1 - r * (1.1 if cap == "jónico" else .75)
    shaft = [(r * (1 - .15 * t ** 1.8), b + r * .7 + (top - b - r * .7) * t) for t in (0, .33, .6, .8, 1)]
    m.lathe([(r * q, b + r * h) for q, h in ((1.3, 0), (1.34, .15), (1.16, .32), (1.2, .5), (1.05, .62))] + shaft, (x, y), STONE, seg)
    if cap == "jónico":
        ionic(m, x, y - r * .8, z1, r * 1.8, r * 1.5, 12)
        m.box(x - r * .95, x + r * .95, y - r * .8, y + r * .95, z1 - r * 1.1, z1, STONE, "f")
    else:
        m.lathe([(r * .86, top), (r * .95, top + r * .08), (r * .86, top + r * .16), (r * .86, top + r * .3), (r * 1.2, top + r * .5)], (x, y), STONE, seg)
        m.box(x - r * 1.28, x + r * 1.28, y - r * 1.28, y + r * 1.28, top + r * .5, z1, STONE)


def portico():
    """Pórtico gigante del patio: cuatro columnas jónicas muy esbeltas y frontón."""
    m, w, d = Mesh(), 13.6, 3.7
    z0, z1, z2 = 2.3, 14.9, 16.3
    for i in range(4):  # gradas a tres lados
        e = .32 * (4 - i)
        m.box(-e, w + e, -d - e, 0, z0 - .16 * (4 - i) - (1.8 if not i else 0), z0 - .16 * (3 - i), STONE, "db")
    for i in range(4):
        column(m, .95 + (w - 1.9) * i / 3, -d + .85, z0, z1, .56)
    for x in (.8, w - .8):
        m.sweep([(.08, z0), (.08, z0 + .35), (0, z0 + .45), (0, z1 - .4), (.08, z1 - .3), (.08, z1)], [(x - .45, 0), (x - .45, -.3), (x + .45, -.3), (x + .45, 0)], STONE, caps=False)
    ring = [(.3, 0), (.3, -d + .25), (w - .3, -d + .25), (w - .3, 0)]
    k.cornice(m, ring, z1, z2, .75, STONE, .55, False, .45)
    m.face([(.3, 0, z1), (w - .3, 0, z1), (w - .3, -d + .25, z1), (.3, -d + .25, z1)], STONE)
    gable(m, w / 2, z2, w / 2 + .15, 2.9, -d + .2, d - .2)
    m.face([(-.4, -d, z2 + .02), (w + .4, -d, z2 + .02), (w + .4, 0, z2 + .02), (-.4, 0, z2 + .02)], LEAD)
    # puerta central y farol
    k.architrave(m, Hole(w / 2, 1.7, z0, 5.6), -.03, .28, .12, 0, STONE, False)
    m.box(w / 2 - .85, w / 2 + .85, -.05, 0, z0, 5.6, "negro", "b")
    k.hood(m, w / 2, 2.6, 6.0, 0, .5)
    m.lathe([(.02, 9.5), (.02, z1)], (w / 2, -d / 2), IRON, 4)
    m.lathe([(.05, 8.5), (.24, 8.7), (.3, 9.3), (.1, 9.5)], (w / 2, -d / 2), "cristal_farola", 6, flat=True)
    return m


def hipped(w, d, z, rise=3.1, run=3.4, dormers=(), stacks=()):
    """Tejado de pizarra a cuatro aguas con azotea, buhardillas y chimeneas, sobre un rectángulo desde el origen."""
    m, e = Mesh(), .35
    plan = [(e, e), (w - e, e), (w - e, d - e), (e, d - e)]
    run = min(run, min(w, d) / 2 - e - .3)
    m.sweep([(0, z - 1.0), (0, z - .5), (-run, z + rise)], plan, SLATE, closed=True, caps=False)
    r = e + run
    m.face([(r, r, z + rise), (w - r, r, z + rise), (w - r, d - r, z + rise), (r, d - r, z + rise)], LEAD)
    rng = random.Random(7)
    for x, turn in dormers:
        part = Mesh()
        k.dormer(part, 0, 1.0, z - .1, 1.35, 1.7, rng, 2.4, "frontón", face="blanco")
        at = {0: shift(x), 1: shift(w, x) @ Matrix.Rotation(math.pi / 2, 4, "Z"), 2: shift(x, d) @ Matrix.Rotation(math.pi, 4, "Z"), 3: shift(0, x) @ Matrix.Rotation(-math.pi / 2, 4, "Z")}[turn]
        m.add(part, at)
    for x, y in stacks:
        k.chimney(m, x, y, z, z + rise + 2.2, 2.4, .95, STOCK, 5, False)
    return m


def venetian(m, x, z, y, rng):
    """Ventana veneciana: hueco central en arco entre dos estrechos."""
    mid = Hole(x, 1.5, z, z + 2.35, .75)
    side = [Hole(x + s * 1.6, .85, z, z + 2.35) for s in (-1, 1)]
    for h in (mid, *side):
        k.light(m, h, y + .1, rng, 3 if h is mid else 2, 4)
    for q in (-2.15, -1.0, 1.0, 2.15):
        m.lathe([(.17, z), (.13, z + .15), (.12, z + 2.05), (.18, z + 2.25)], (x + q, y - .1), STONE, 6 if p.Detail.far else 10)
    for a, b in ((-2.35, -.8), (.8, 2.35)):
        m.box(x + a, x + b, y - .28, y + .05, z + 2.25, z + 2.55, STONE, "b")
    k.archivolt(m, mid, y, .22, .1, True, STONE, False)
    m.box(x - 2.4, x + 2.4, y - .3, y + .1, z - .2, z, STONE, "b")
    return [mid, *side]


def whitehall_front():
    """Frente de Admiralty House a Whitehall: tres vanos separados, con el centro retranqueado."""
    m, rng, w, side = Mesh(), random.Random(63), 21.2, 7.2
    for x0 in (0, w - side):
        part = Mesh()
        shell(part, side, [side / 2], HOUSE, STOCK, rng, 1.3)
        m.add(part, shift(x0))
    mid, (a, b), y = Mesh(), (side, w - side), .9
    c, z = (b - a) / 2, HOUSE[1][1]
    shell(mid, b - a, [c], HOUSE, STOCK, rng, 1.3, {(0, 0), (1, 0)}, y)
    # la ventana y la puerta van en un cuerpo de piedra por delante del paño ciego
    holes = venetian(mid, c, z, y - .16, rng)
    k.wall(mid, c - 2.6, c + 2.6, z - .5, z + 3.6, y - .14, holes, STONE, .2)
    d = Hole(c, 1.5, 1.35, 4.2, .75)
    k.wall(mid, c - 1.7, c + 1.7, 1.3, 5.5, y - .14, [d], STONE, .2)
    k.door(mid, d, y, rng, "negro", (2, 3))
    k.archivolt(mid, d, y - .14, .2, .08, True)
    for s in (-1, 1):
        column(mid, c + s * 1.35, y - .55, 1.3, 4.6, .19, "dórico")
    k.cornice(mid, [(c - 1.7, y - .1), (c - 1.7, y - .8), (c + 1.7, y - .8), (c + 1.7, y - .1)], 4.6, 5.3, .22, STONE, 0, False, .4)
    mid.box(c - 1.7, c + 1.7, y - .8, y, 5.2, 5.32, STONE, "b")
    for i in range(3):
        mid.box(c - 1.9, c + 1.9, y - 1.9 + .34 * i, y, -.4 if not i else .7 + .2 * (i - 1), .9 + .2 * i, STONE, "db")
    m.add(mid, shift(a))
    for x, turn in ((a, 1), (b, 0)):  # costados del retranqueo
        q = [(x, 0, -1.8), (x, y, -1.8), (x, y, HOUSE[4]), (x, 0, HOUSE[4])]
        m.face(q if turn else q[::-1], STOCK)
    return m


def seahorse():
    """Caballo marino alado, echado sobre su cola de pez; mira a -X."""
    m = Mesh()
    c = clay((-1.0, -.5, -.05), (1.3, .5, 1.75))
    c.box((.1, 0, .05), (.85, .28, .06), .02, .01)
    c.limb([(-.15, 0, .3), (-.25, 0, .62), (-.32, 0, .92)], (.24, .23, .17), .06)  # pecho
    c.limb([(-.3, 0, .9), (-.42, 0, 1.2), (-.5, 0, 1.42)], (.17, .13, .1), .05)
    c.limb([(-.48, 0, 1.46), (-.66, 0, 1.36), (-.8, 0, 1.22)], (.105, .085, .06), .03)
    for s in (-1, 1):
        c.limb([(-.46, s * .05, 1.52), (-.45, s * .06, 1.64)], (.03, .012), .01)
        c.limb([(-.3, s * .13, .7), (-.62, s * .15, .72 + .1 * s), (-.7, s * .15, .42 + .12 * s)], (.09, .06, .05), .02)
        for i in range(5):  # alas
            c.limb([(-.12, s * .2, .78 + .03 * i), (.2 + .05 * i, s * .3, 1.0 + .1 * i), (.62 - .05 * i, s * .34, 1.02 + .13 * i)], (.07, .05, .02), .02)
    for i in range(7):  # crines
        c.ball((-.36 - .02 * i, 0, 1.02 + .075 * i), (.05, .035, .05), .02)
    c.limb([(-.12, 0, .32), (.35, .02, .3), (.78, 0, .28), (1.02, 0, .5), (.86, 0, .78), (.7, 0, .66)], (.25, .21, .15, .1, .07, .05), .05)
    for s in (-1, 1):
        c.limb([(.72, 0, .68), (.58, s * .16, .84)], (.05, .02), .02)
    c.rough(.003)
    c.into(m, STONE, 1.0, (0, 0, 0), .8 if p.Detail.far else .5)
    return m


GROUND = .95
COL0, COL1 = GROUND + .35, 5.0


def colonnade(w=11.9, n=6):
    """Columnata dórica ante un muro ciego con hornacinas."""
    m = Mesh()
    back = 2.0
    m.box(0, w, -.1, back, -1.2, COL0, STONE, "dblr")
    niches = [Hole(w * (i + .5) / (n - 1), .95, 1.9, 3.5, .475) for i in range(n - 1)]
    k.wall(m, 0, w, COL0, 5.2, back, niches, WALL, .4)
    for h in niches:
        m.face([(h.box[0], back + .4, h.box[2]), (h.box[1], back + .4, h.box[2]), (h.box[1], back + .4, h.box[3]), (h.box[0], back + .4, h.box[3])], STONE)
        k.archivolt(m, h, back, .13, .05, True)
    for i in range(n):
        column(m, .45 + (w - .9) * i / (n - 1), .45, COL0, COL1, .34, "dórico")
    k.cornice(m, [(0, .16), (w, .16)], COL1, 5.75, .42, STONE, .5, False, .5)
    m.face([(0, back, COL1), (w, back, COL1), (w, .16, COL1), (0, .16, COL1)], STONE)
    m.face([(0, .3, 5.77), (w, .3, 5.77), (w, 2.5, 5.77), (0, 2.5, 5.77)], LEAD)
    rail(m, 0, w, .45, 5.75, .85, [(w / (n - 1)) * i for i in range(1, n - 1)], .32)
    q = Mesh()
    q.wall(0, w, -1.2, 5.6, 0, [], WALL, 2)
    q.sweep([(0, 5.3), (.18, 5.4), (.18, 5.7), (-.2, 5.78)], [(0, 0), (w, 0)], STONE, caps=False)
    m.add(q, shift(w, 2.5) @ Matrix.Rotation(math.pi, 4, "Z"))
    return m


def lodge(w=7.1):
    """Pabellón extremo: pilastras pareadas, arco ciego y frontón con proa."""
    m, d, rng = Mesh(), 4.2, random.Random(65)
    h = Hole(w / 2, 1.7, 1.6, 3.7, .85)
    k.wall(m, 0, w, COL0, COL1, 0, [h], RUSTIC, .35, STONE, 1.4, .42, .025)
    k.light(m, h, .25, rng, 3, 4)
    k.archivolt(m, h, 0, .24, .1, True)
    ring = [(0, d), (0, 0), (w, 0), (w, d)]
    m.sweep([(.14, -1.2), (.14, COL0 - .1), (0, COL0)], ring, STONE)
    for x, turn in ((0, 1), (w, 0)):
        q = [(x, d, COL0), (x, 0, COL0), (x, 0, COL1), (x, d, COL1)]
        m.face(q if turn else q[::-1], WALL)
    m.face([(w, d, -1.2), (0, d, -1.2), (0, d, 5.75), (w, d, 5.75)], WALL)
    for x in (.45, 1.45, w - 1.45, w - .45):
        k.shaft(m, x, 0, COL0, COL1, .62, .16)
    k.cornice(m, [(a, b - (.16 if b < 1 else 0)) for a, b in ring], COL1, 5.75, .42, STONE, .5, False, .5)
    gable(m, w / 2, 5.75, w / 2 + .2, 1.45, -.2, d)
    if not p.Detail.far:  # proa de galera en el tímpano
        m.tube([(w / 2 - 1.1, -.3, 6.15), (w / 2 - .2, -.42, 6.05), (w / 2 + .6, -.42, 6.2), (w / 2 + 1.0, -.3, 6.6)], lambda t: .17 * (1 - .5 * t), STONE, 7)
        m.tube([(w / 2 - .2, -.4, 6.1), (w / 2 - .2, -.4, 6.85)], .04, STONE, 5)
    return m


def gateway(w=6.2):
    """Paso central: arco entre parejas de columnas y ático con los caballos marinos."""
    m, c = Mesh(), w / 2
    d, top = 2.5, 6.9
    h = Hole(c, 3.0, -1.2, 3.75, 1.5)
    for turn in (0, 1):
        f = Mesh()
        k.wall(f, 0, w, -1.2, 5.6, 0, [h], RUSTIC, d / 2, STONE, 1.4, .42, .025)
        k.archivolt(f, h, 0, .34, .1, True, STONE, False)
        f.wall(0, w, 5.6, top, .05, [], WALL, 2)
        m.add(f, shift(w, d) @ Matrix.Rotation(math.pi, 4, "Z") if turn else shift())
    for x in (.42, w - .42):
        m.box(x - .5, x + .5, -1.0, 0, -1.2, COL0, STONE, "db")
        column(m, x, -.45, COL0, COL1, .34, "dórico")
    ring = [(0, d), (0, -.8), (w, -.8), (w, d)]
    k.cornice(m, ring, COL1, 5.75, .42, STONE, .5, False, .5)
    m.face([(0, 0, COL1), (w, 0, COL1), (w, -.8, COL1), (0, -.8, COL1)], STONE)
    m.face([(0, -.8, 5.77), (w, -.8, 5.77), (w, .1, 5.77), (0, .1, 5.77)], STONE)
    for x, turn in ((0, 1), (w, 0)):
        q = [(x, d, -1.2), (x, 0, -1.2), (x, 0, top), (x, d, top)]
        m.face(q if turn else q[::-1], WALL)
    m.sweep([(.0, top - .1), (.2, top), (.2, top + .22), (-.4, top + .3)], [(0, 0), (w, 0), (w, d), (0, d)], STONE, closed=True)
    m.face([(.3, .3, top + .29), (w - .3, .3, top + .29), (w - .3, d - .3, top + .29), (.3, d - .3, top + .29)], LEAD)
    k.panel(m, c - 1.9, c + 1.9, 5.95, 6.7, .05)
    for i in range(1, 22):  # verja
        x = c - 1.5 + 3 * i / 22
        m.box(x - .018, x + .018, d / 2 - .018, d / 2 + .018, .95, 3.7, IRON, "d")
    for z in (1.1, 2.2, 3.6):
        m.box(c - 1.5, c + 1.5, d / 2 - .03, d / 2 + .03, z, z + .07, IRON)
    return m


def forecourt():
    """Tapia y puertas del antepatio de Admiralty House hacia Whitehall."""
    m = Mesh()
    w, gap = 24.6, (9.6, 14.0)
    for a, b in ((0, gap[0]), (gap[1], w)):
        for turn in (0, 1):
            f = Mesh()
            f.wall(0, b - a, -1.5, 3.6, 0, [], STOCK, 2)
            m.add(f, shift(a) if not turn else shift(b, .45) @ Matrix.Rotation(math.pi, 4, "Z"))
        m.box(a, b, -.08, .53, 3.6, 3.85, STONE)
        m.box(a, b, -.07, .52, -1.5, 1.2, STONE, "db")
    for x in (.35, gap[0], gap[1], w - .35):
        m.box(x - .5, x + .5, -.28, .73, -1.5, 4.3, STONE, "d")
        m.sweep([(0, 4.2), (.14, 4.3), (.14, 4.5), (-.5, 4.75)], [(x - .5, -.28), (x + .5, -.28), (x + .5, .73), (x - .5, .73)], STONE, closed=True)
    for x in gap:
        p.urn(m, x, .22, 4.7, 1.3)
    a, b = gap[0] + .5, gap[1] - .5
    n = 20
    for i in range(n + 1):
        x = a + (b - a) * i / n
        z = 3.0 + .5 * math.cos((i / n - .5) * math.pi)
        m.box(x - .018, x + .018, .2, .236, .75, z, IRON, "d")
        if not p.Detail.far:
            m.lathe([(.035, z), (.003, z + .2)], (x, .218), IRON, 4, flat=True)
    for z in (.9, 1.9, 2.8):
        m.box(a, b, .19, .25, z, z + .06, IRON)
    return m


def build(define, put):
    add = g.Kit(define, put)
    side = {"r": (RIPLEY, BROWN), "h": (HOUSE, STOCK)}

    def run(a, b, who, order=True, size=BAY):
        a, b = Vector(a), Vector(b)
        d = b - a
        n = max(1, round(d.length / size))
        at = Matrix.Translation((a.x, a.y, 0)) @ Matrix.Rotation(math.atan2(d.y, d.x), 4, "Z")
        for i in range(n):
            add(f"vano_{who}{'' if order else '_liso'}", lambda: bay(*side[who], order), at @ shift(d.length * i / n) @ Matrix.Diagonal((d.length / n / BAY, 1, 1, 1)))

    def turns(who, points):
        for (x, y), q in points:
            add(f"esquina_{who}", lambda: corner(side[who][0]), shift(x, y) @ Matrix.Rotation(math.pi / 2 * q, 4, "Z"))
    east = Matrix.Rotation(math.pi / 2, 4, "Z")
    # Ripley Building: fondo del patio y dos alas
    run((76.6, 19.4), (76.6, 42.7), "r")
    define("portico", portico(), shift(76.6, 23.9) @ east)
    run((106, 19.4), (76.6, 19.4), "r")
    run((106, 9.7), (106, 19.4), "r")
    run((76.6, 42.7), (105, 42.7), "r")
    run((105, 42.7), (105, 52.7), "r")
    run((105, 52.7), (99.1, 52.7), "r", False)
    run((99.1, 52.7), (99.1, 63.8), "r", False)
    run((99.1, 63.8), (76.6, 63.8), "r", False)
    run((97.6, 9.7), (106, 9.7), "r", False)
    turns("r", (((106, 9.7), 0), ((106, 19.4), 1), ((105, 42.7), 0), ((105, 52.7), 1)))
    define("tejado_sur", hipped(30.0, 9.7, RIPLEY[4], 3.0, 3.2, [(4 + 5.4 * i, 2) for i in range(5)] + [(4.85, 1)], [(6, 4.8), (17, 4.8), (26, 4.8)]), shift(76.0, 9.7))
    define("tejado_norte", hipped(29.0, 10.0, RIPLEY[4], 3.0, 3.2, [(4 + 5.4 * i, 0) for i in range(5)] + [(5, 1)], [(6, 5), (17, 5), (25, 5)]), shift(76.0, 42.7))
    define("tejado_anexo", hipped(23.1, 11.6, RIPLEY[4], 2.6, 3.4, (), [(6, 6), (18, 6)]), shift(76.0, 52.2))
    m = Mesh()  # faldón del fondo del patio, contra la cubierta del Old Admiralty
    m.face([(76.22, 19, 15.9), (76.22, 43, 15.9), (76.0, 43, 17.7), (76.0, 19, 17.7)], SLATE)
    for y in (22.5, 26.5, 31, 35.5, 39.5):
        part = Mesh()
        k.dormer(part, 0, 1.0, RIPLEY[4] - .1, 1.35, 1.7, random.Random(3), 2.4, "frontón", face="blanco")
        m.add(part, shift(76.6, y) @ east)
    define("tejado_fondo", m, shift())
    # Admiralty House
    x0, y0, x1, y1 = 72.9, -17.6, 97.6, 9.7
    run((x0, .3), (x0, y0), "h", size=3.6)
    run((x0, y0), (x1, y0), "h", False)
    run((x1, y0), (x1, -11.5), "h")
    define("frente_whitehall", whitehall_front(), shift(x1, -11.5) @ east)
    turns("h", (((x0, y0), 3), ((x1, y0), 0)))
    define("tejado_house", hipped(x1 - x0, y1 - y0, HOUSE[4], 3.9, 4.6, [(3.5 + 3.5 * i, 0) for i in range(6)] + [(4.5 + 6 * i, 3) for i in range(3)], [(6, 7), (18, 7), (6, 20), (18, 20)]), shift(x0, y0))
    define("antepatio", forecourt(), shift(112.9, -15.1) @ east)
    # pantalla de Adam
    for y in (9.8, 46.8):
        add("pabellon", lodge, shift(113.9, y) @ east)
    for y in (16.9, 34.9):
        add("columnata", colonnade, shift(113.3, y) @ east)
    define("paso", gateway(), shift(113.4, 28.75) @ east)
    for s in (-1, 1):
        add("hipocampo", seahorse, shift(112.2, 31.85 + s * 1.7, 7.15) @ east @ (Matrix.Rotation(math.pi, 4, "Z") if s > 0 else Matrix()))
