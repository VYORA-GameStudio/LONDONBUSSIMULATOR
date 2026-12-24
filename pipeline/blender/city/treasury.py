"""Fachada a Parliament Street de las Government Offices Great George Street (arq. J. M. Brydon).

Planta: huella real de Overture (escalones de 2 m entre torres, alas y pórtico). Alturas: LiDAR
para cornisas y remates; niveles intermedios y vanos medidos por fotogrametría sobre foto (estimado).
Local: X de sur (0) a norte (96,8), Z=0 en la acera, exterior hacia -Y; Y=0 es el paramento de las torres.
"""
import math
import random

from mathutils import Matrix

import parts as p
from mesh import Mesh
from parts import RUSTIC, STONE, VERM, WALL, shift

LENGTH, TOWER, WING, SIDE, PORTICO = 96.8, 8.7, 26.9, 4.0, 17.6
BAY = WING / 6
BAND, IMPOST, CAP_TOP, CORNICE, PARAPET = 6.85, 10.2, 20.1, 22.8, 24.5
TOWER_CORNICE, TOWER_TOP = 31.4, 34.3
CENTER_CORNICE, CENTER_TOP = 27.6, 29.2

PLINTH = [(0.14, 0), (0.14, 0.75), (0.1, 0.82), (0, 0.86)]
BAND_P = [(0, BAND - 0.3), (0.06, BAND - 0.26), (0.13, BAND - 0.1), (0.13, BAND), (0, BAND + 0.03)]
IMPOST_P = [(0, 9.45), (0.05, 9.48), (0.05, 9.72), (0.12, 9.78), (0.26, 9.88), (0.3, 9.93), (0.3, 10.08), (0.24, IMPOST), (-1.3, IMPOST + 0.03)]


def entablature(z0, z1, out):
    h = z1 - z0
    k = lambda t: z0 + h * t  # noqa: E731
    return [(-0.4, z0), (0, z0), (0, k(.09)), (.035, k(.095)), (.035, k(.19)), (.07, k(.195)), (.07, k(.27)), (.14, k(.31)), (0.02, k(.32)), (0.02, k(.58)), (.09, k(.6)),
            (.12, k(.63)), (.12, k(.72)), (.24, k(.75)), (out * .55, k(.77)), (out * .82, k(.775)), (out * .82, k(.87)), (out * .9, k(.9)), (out, k(.98)), (out, z1), (-0.5, z1 + .05)]


def teeth(m, x0, x1, y, z0, z1, out):
    """Dentículos y ménsulas bajo la corona, en un tramo recto."""
    h, n = z1 - z0, 0 if p.Detail.far else max(1, round((x1 - x0) / 0.36))
    for i in range(n):
        c = x0 + (x1 - x0) * (i + .5) / n
        m.box(c - .1, c + .1, y - .23, y - .1, z0 + h * .64, z0 + h * .72, STONE, "bt")
    n = max(1, round((x1 - x0) / 0.9))
    for i in range(n):
        c = x0 + (x1 - x0) * (i + .5) / n
        m.box(c - .14, c + .14, y - out * .78, y - .15, z0 + h * .7, z0 + h * .775, STONE, "bt")


def balustrade(m, x0, x1, y, z, height, ends=True, pier=.55):
    a, b = (x0 + pier, x1 - pier) if ends else (x0, x1)
    m.sweep([(.2, z), (.2, z + .22), (.13, z + .26), (-.13, z + .26), (-.2, z)], [(a, y), (b, y)], STONE, caps=False, step=1.2)
    n = max(1, round((b - a) / .34))
    for i in range(n):
        p.baluster(m, a + (b - a) * (i + .5) / n, y, z + .26, z + height - .28)
    m.sweep(p.rail_profile(z + height - .28, .3), [(a, y), (b, y)], STONE, caps=False, step=1.2)
    if ends:
        for c in (x0 + pier / 2, x1 - pier / 2):
            pedestal(m, c, y, z, height, pier)


def pedestal(m, x, y, z, height, w):
    s = w / 2
    plan = [(x - s, y - s), (x + s, y - s), (x + s, y + s), (x - s, y + s)]
    h = z + height
    m.sweep([(.05, z), (.05, z + .2), (0, z + .25), (0, h - .3), (.05, h - .24), (.1, h - .12), (.1, h), (-s, h + .04)], plan, STONE, closed=True)


def aedicule(m, x, y, rng, curved, z0=11.35, z1=14.4, width=1.25, cols=3):
    """Ventana principal con antepecho, jambas, frontón y vano."""
    p.window(m, x, z0, z1, width, y + .32, rng, cols, 6)
    for s in (-1, 1):
        c = x + s * (width / 2 + .3)
        m.box(c - .16, c + .16, y - .2, y, z0 - .75, z1 + .12, STONE, "bd")
        m.box(c - .2, c + .2, y - .26, y, z0 - .12, z0 + .02, STONE, "b")
        m.box(c - .2, c + .2, y - .27, y, z1 - .1, z1 + .14, STONE, "b")
        m.box(c - .14, c + .14, y - .36, y, z1 + .14, z1 + .42, STONE, "b")
    m.sweep([(0, z0), (.08, z0), (.08, z0 + .0), (.05, z1), (0, z1)], [(x - width / 2 - .14, y), (x - width / 2, y)], STONE, caps=False)
    m.box(x - width / 2 - .46, x + width / 2 + .46, y - .22, y, z1 + .12, z1 + .44, STONE, "b")
    p.pediment(m, x, z1 + .44, width + .9, y - .22, .22, curved)
    n = 5
    for i in range(n):
        p.baluster(m, x + (width + .1) * ((i + .5) / n - .5), y - .1, z0 - .72, z0 - .12, 8)
    m.box(x - width / 2 - .3, x + width / 2 + .3, y - .26, y + .32, z0 - .12, z0, STONE, "b")


def attic_window(m, x, y, rng, scroll=True):
    z0, z1, w = 17.45, 19.4, 1.15
    p.window(m, x, z0, z1, w, y + .3, rng, 3, 4)
    a, b = x - w / 2, x + w / 2
    for box in ((a - .2, a, z0 - .05, z1 + .22), (b, b + .2, z0 - .05, z1 + .22), (a - .2, b + .2, z1, z1 + .22)):
        m.box(box[0], box[1], y - .09, y, box[2], box[3], STONE, "b")
    m.box(a - .32, b + .32, y - .2, y + .3, z0 - .2, z0 - .05, STONE, "b")
    for s in (-1, 1):
        m.box(x + s * .62 - .1, x + s * .62 + .1, y - .15, y, z0 - .48, z0 - .2, STONE, "b")
        if scroll:
            m.tube([(x + s * (w / 2 + .32 + .12 * math.sin(4.2 * t) * (1 - .4 * t)), y - .06, z0 + 1.25 * (1 - t)) for t in (i / 8 for i in range(9))], .06, STONE, 5)
    p.keystone(m, x, z1 - .04, z1 + .36, .3, y - .16, y)


def base_wall(m, x0, x1, y, openings, corner=None, course=.5):
    """Dos plantas almohadilladas con imposta. Los huecos llevan z0,z1 absolutos."""
    low = [o for o in openings if o[2] < BAND]
    high = [o for o in openings if o[2] > BAND]
    m.rustic(x0, x1, .8, BAND - .28, y, low, RUSTIC, course, 1.25, corner=corner, corner_width=1.3)
    m.rustic(x0, x1, BAND, 9.47, y, high, RUSTIC, course, 1.25, corner=corner, corner_width=1.3)
    for o in openings:
        m.reveal(o, y, .5, STONE)


def bay(curved, seed):
    """Vano de ala: 4,48 m; paramento bajo en y=2, alto en y=3."""
    m, rng, w, x = Mesh(), random.Random(seed), BAY, BAY / 2
    ground, mezz = (x - .62, x + .62, 2.3, 5.25), (x - .58, x + .58, 7.3, 9.0)
    base_wall(m, 0, w, 2, [ground, mezz])
    p.window(m, x, ground[2], ground[3], 1.24, 2.38, rng, 3, 6)
    p.window(m, x, mezz[2], mezz[3], 1.16, 2.38, rng, 3, 3)
    p.voussoirs(m, x, 5.25, 1.24, 2)
    m.box(x - .85, x + .85, 1.85, 2.5, 2.12, 2.3, STONE, "b")
    line = [(0, 2), (w, 2)]
    for profile in (PLINTH, BAND_P, IMPOST_P):
        m.sweep(profile, line, STONE, caps=False, step=1.2)
    windows = [(x - .625, x + .625, 11.35, 14.4), (x - .575, x + .575, 17.45, 19.4)]
    m.wall(0, w, IMPOST, 20.2, 3, windows, WALL)
    for o in windows:
        m.reveal(o, 3, .4, STONE)
    aedicule(m, x, 3, rng, curved)
    attic_window(m, x, 3, rng, False)
    m.sweep(entablature(CAP_TOP, CORNICE, .95), [(0, 2.25), (w, 2.25)], STONE, caps=False, step=1.2)
    teeth(m, 0, w, 2.25, CAP_TOP, CORNICE, .95)
    m.face([(0, 3, 20.1), (0, 2.6, 20.1), (w, 2.6, 20.1), (w, 3, 20.1)][::-1], STONE)
    balustrade(m, .42, w - .42, 2.55, CORNICE + .05, PARAPET - CORNICE, ends=False)
    return m


def support(kind):
    m = Mesh()
    if kind == "columna":
        p.column(m, 0, 2.72, IMPOST, CAP_TOP, .52)
    else:
        p.pilaster(m, 0, 1.04, 2.72, .3, IMPOST, CAP_TOP)
    p.cartouche(m, 0, 8.2, 2.0)
    pedestal(m, 0, 2.55, CORNICE + .05, PARAPET - CORNICE, .84)
    return m


def tower_order(m, rng):
    """Cara de torre hasta la cornisa principal."""
    w, x, r = TOWER, TOWER / 2, 1.08
    arch_box, mezz = (x - r, x + r, 1.0, 4.2 + r), (x - .56, x + .56, 7.3, 9.0)
    top = BAND - .28
    m.rustic(0, w, .8, top, 0, [(x - r - .02, x + r + .02, .8, top)], RUSTIC, .5, 1.25, corner=VERM, corner_width=1.6)
    m.rustic(0, w, BAND, 9.47, 0, [mezz], RUSTIC, .5, 1.25, corner=VERM, corner_width=1.6)
    p.spandrel(m, x, 4.2, r, x - r, x + r, top, .02, RUSTIC)
    p.arch(m, x, 4.2, r, 0, .7, .75, 13, jag=.25)
    p.cartouche(m, x, 5.95, -.12, .75, .6)
    for s in (-1, 1):
        a = x + s * r
        face = [(a, 0, .8), (a, .7, .8), (a, .7, 4.2), (a, 0, 4.2)]
        m.face(face if s < 0 else face[::-1], STONE)
        m.box(*sorted((x + s * r, x + s * (r + .32))), -.06, .1, 4.02, 4.26, STONE, "b")
    p.window(m, x, 1.0, 4.2, 2 * r, .6, rng, 4, 6)
    m.box(x - r, x + r, .55, .75, 4.16, 4.34, p.FRAME, "b")
    fan = [(x + r * math.cos(math.pi * i / 12), .65, 4.2 + r * math.sin(math.pi * i / 12)) for i in range(13)]
    m.face(fan, p.GLASS)
    m.face([(a, 1.1, c) for a, _, c in fan], p.DARK)
    for i in range(1, 5):
        q = math.pi * i / 5
        m.tube([(x, .62, 4.25), (x + r * math.cos(q), .62, 4.2 + r * math.sin(q))], .02, p.FRAME, 4)
    m.reveal(mezz, 0, .5, STONE)
    p.window(m, x, 7.3, 9.0, 1.12, .38, rng, 3, 3)
    for s in (-1, 1):
        p.cartouche(m, x + s * 2.05, 8.2, 0)
    windows = [(x - .66, x + .66, 11.35, 14.4), (x - .575, x + .575, 17.45, 19.4)]
    m.wall(.3, w - .3, IMPOST, 20.2, .35, windows, WALL)
    for o in windows:
        m.reveal(o, .35, .4, STONE)
    aedicule(m, x, .35, rng, False, width=1.32)
    attic_window(m, x, .35, rng)
    for c in (.62, 1.9, w - 1.9, w - .62):
        p.pilaster(m, c, 1.12, .05, .3, IMPOST, CAP_TOP)


def tower_attic(m, rng):
    w, x, z = TOWER, TOWER / 2, CORNICE + .05
    m.wall(.25, w - .25, 24.6, 29.9, .55, [(x - .72, x + .72, 24.9, 28.72)], WALL)
    p.spandrel(m, x, 28.0, .72, x - .72, x + .72, 28.72, .55, WALL)
    p.arch(m, x, 28.0, .72, .55, .4, .3, 9, STONE, .06)
    p.arch(m, x, 28.0, 1.35, .55, .02, .38, 11, STONE, .16, .16)
    p.window(m, x, 24.9, 28.0, 1.44, .95, rng, 3, 5)
    fan = [(x + .72 * math.cos(math.pi * i / 10), .98, 28 + .72 * math.sin(math.pi * i / 10)) for i in range(11)]
    m.face(fan, p.GLASS)
    m.face([(a, 1.4, c) for a, _, c in fan], p.DARK)
    for s in (-1, 1):
        c = x + s * 1.04
        m.lathe([(.2, 24.62), (.2, 24.75), (.16, 24.82), (.16, 26), (.14, 27.4), (.2, 27.5), (.2, 27.6)], (c, .38), STONE, 12)
        m.box(c - .26, c + .26, .12, .56, 27.6, 28.0, STONE, "b")
    for i in range(6):
        p.baluster(m, x + (i - 2.5) * .24, .4, 23.75, 24.5)
    m.box(x - .9, x + .9, .2, .6, 24.5, 24.62, STONE, "b")
    for c in (.75, 1.85, w - 1.85, w - .75):
        p.pilaster(m, c, .92, .28, .28, 24.6, 29.75, .75)


def tower(seed):
    """Torre completa. Fachadas nobles: este (frente) y la lateral de X=0; ático a cuatro caras."""
    m, rng, w = Mesh(), random.Random(seed), TOWER
    center = Matrix.Translation((w / 2, w / 2, 0))
    turn = lambda k: center @ Matrix.Rotation(-math.pi / 2 * k, 4, "Z") @ center.inverted()  # noqa: E731
    for k in range(2):
        face = Mesh()
        tower_order(face, rng)
        m.add(face, turn(k))
    for k in range(4):
        face = Mesh()
        tower_attic(face, rng)
        teeth(face, 0, w, .05, CAP_TOP, CORNICE, .95)
        teeth(face, .3, w - .3, .28, 29.75, TOWER_CORNICE, .7)
        balustrade(face, 1.75, w - 1.75, .75, TOWER_CORNICE + .05, 1.55, ends=False)
        m.add(face, turn(k))
    # las caras interiores asoman poco sobre las alas: muro liso
    for k in (2, 3):
        face = Mesh()
        face.wall(0, w, 0, 20.2, .05, [], WALL, 2.5)
        m.add(face, turn(k))
    square = lambda i: [(i, i), (w - i, i), (w - i, w - i), (i, w - i)]  # noqa: E731
    line = [(0, w), (0, 0), (w, 0), (w, 2.6)]
    for profile in (PLINTH, BAND_P, IMPOST_P):
        m.sweep(profile, line, STONE, caps=False, step=1.2)
    m.sweep(entablature(CAP_TOP, CORNICE, .95), square(.05), STONE, closed=True, caps=False, step=1.2)
    z = CORNICE + .05
    m.sweep([(.1, z), (.1, z + .5), (0, z + .6), (0, 24.45), (.06, 24.5), (.06, 24.62), (-.4, 24.64)], square(.25), STONE, closed=True, caps=False, step=1.2)
    m.sweep(entablature(29.75, TOWER_CORNICE, .7), square(.28), STONE, closed=True, caps=False, step=1.2)
    t = TOWER_CORNICE + .05
    m.box(.7, w - .7, .7, w - .7, t - .2, t + .02, p.LEAD, "d")
    for cx in (1.15, w - 1.15):
        for cy in (1.15, w - 1.15):
            s, plan = .75, None
            plan = [(cx - s, cy - s), (cx + s, cy - s), (cx + s, cy + s), (cx - s, cy + s)]
            m.sweep([(.1, t), (.1, t + .25), (0, t + .3), (0, t + .8), (.03, t + .82), (.03, t + 1.0), (0, t + 1.02), (0, t + 1.75), (.1, t + 1.85), (.16, t + 1.98), (.16, t + 2.1), (-.05, t + 2.18)], plan, STONE, closed=True, caps=False)
            for k in range(4):
                g = Mesh()
                g.polygon([(-.88, t + 2.12), (.88, t + 2.12), (0, t + 2.62)], -.86, 0, STONE)
                g.polygon([(-.3, t + .35), (.3, t + .35), (.3, t + .75), (-.3, t + .75)], -.8, -.7, STONE)
                m.add(g, Matrix.Translation((cx, cy, 0)) @ Matrix.Rotation(math.pi / 2 * k, 4, "Z"))
            m.sweep([(0, t + 2.1), (-.42, t + 2.83), (-.42, t + 2.86)], plan, STONE, closed=True, caps=False)
            m.box(cx - .33, cx + .33, cy - .33, cy + .33, t + 2.8, TOWER_TOP, STONE, "d")
    return m
