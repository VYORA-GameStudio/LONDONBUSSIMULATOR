"""Frentes oeste: Foreign Office (G. G. Scott, 1861-75), arco de King Charles Street y Cabinet Office (C. Barry, 1844-47).

Vanos contados y niveles medidos sobre fotografías; largos y salientes, de la planta de Overture; alturas, de LiDAR.
Local: X de sur (0) a norte, Z=0 en la acera, exterior hacia -Y.
"""
import math
import random

from mathutils import Matrix

import kit as k
import parts as p
from kit import Hole, side
from mesh import Mesh
from parts import GRANITE, LEAD, OAK, RUSTIC, STONE, VERM, WALL

GRANITO = "granito_rojo"

# ---------------------------------------------------------------- Foreign Office
FO = 98.63  # largo total
PAV, WING, MID = 11.7, 27.9, 19.43
BAY, CBAY = WING / 6, MID / 3
YW, YC = .95, -.6  # paramento de alas y del cuerpo central respecto a los pabellones
L1, L2, TOP, PAR = 9.9, 16.55, 24.0, 25.6
ORDERS = ((10.95, 15.4, 11.05, 13.55, 13.95), (17.35, 21.95, 17.35, 20.0, 20.5))  # base y capitel, hueco inferior, arranque


def fo_base(m, x0, x1, y, xs, w=1.35, door=None):
    """Basamento almohadillado con dos filas de ventanas."""
    low = [Hole(x, w, .15 if x == door else 1.9, 4.75) for x in xs]
    high = [Hole(x, w - .1, 6.7, 8.45) for x in xs]
    k.wall(m, x0, x1, .9, 5.75, y, low, RUSTIC, .5, STONE, course=.54, joint=.045)
    k.wall(m, x0, x1, 5.95, 9.0, y, high, RUSTIC, .5, STONE, course=.51, joint=.045)
    m.box(x0, x1, y - .06, y + .02, 5.72, 5.97, STONE, "b")
    rng = random.Random(int(x0 * 7 + x1 * 13 + y * 5) & 0xffff)
    for h in low:
        if h.x == door:
            k.door(m, h, y + .36, rng, "roble", (2, 4))
        else:
            k.light(m, h, y + .34, rng, 2, 4, OAK)
            m.box(h.box[0] - .2, h.box[1] + .2, y - .14, y + .1, 1.72, 1.9, STONE, "b")
        p.voussoirs(m, h.x, 4.75, h.w, y, .72, 3 if p.Detail.far else 7)
    for h in high:
        k.light(m, h, y + .34, rng, 2, 2, OAK)
        m.box(h.box[0] - .15, h.box[1] + .15, y - .1, y + .1, 6.55, 6.7, STONE, "b")
        p.keystone(m, h.x, 8.43, 8.98, .3, y - .14, y + .05)


FO_PLINTH = [(.16, -.6), (.16, .8), (.1, .9), (0, .95)]


def fo_moulds(m, path, plinth=True):
    """Molduras corridas, balaustrada aparte."""
    if plinth:
        m.sweep(FO_PLINTH, path, STONE, caps=False)
    k.cornice(m, path, 8.95, 10.05, .5, STONE, 0, True, .5)
    m.sweep([(.12, 10.05), (.12, 10.85), (.17, 10.9), (.17, 10.98), (0, 11.0)], path, STONE, caps=False)
    k.cornice(m, path, 15.4, 16.6, .62, STONE, 0, True, .45)
    m.sweep([(.12, 16.6), (.12, 17.2), (.17, 17.25), (.17, 17.33), (0, 17.36)], path, STONE, caps=False)
    k.cornice(m, path, 21.95, TOP, 1.0, STONE, .62, True, .42)


def fo_window(m, x, y, rng, level, wall=(None, None), w=2.18):
    """Ventana tripartita con columnillas de granito bajo arco: luneta de vidrio arriba, tímpano con busto abajo."""
    base, cap, lo, hi, spring = ORDERS[level]
    x0, x1 = wall
    r, z0, z1 = w / 2, (10.0, 16.6)[level], (15.5, 22.1)[level]
    hole = Hole(x, w, lo, spring, r)
    k.wall(m, x0, x1, z0, z1, y, [hole], WALL, .5)
    lower = Hole(x, w, lo, hi)
    k.light(m, lower, y + .38, rng, 3, 3, OAK)
    m.box(x - r, x + r, y + .12, y + .5, hi, spring, STONE, "b")  # dintel macizo
    m.box(x - r, x + r, y + .06, y + .3, spring - .12, spring, STONE, "b")
    for s in (-1, 1):
        c = x + s * w * .27
        m.lathe([(.11, lo), (.11, lo + .12), (.075, lo + .2), (.07, hi - .28), (.12, hi - .06), (.12, hi)], (c, y + .22), GRANITO, 5 if p.Detail.far else 10)
        m.box(c - .13, c + .13, y + .1, y + .4, hi - .05, hi + .05, STONE, "b")
    if level:
        m.face([(a, y + .42, c) for a, c in reversed(hole.curve)], p.GLASS)
        m.face([(a, y + .9, c) for a, c in reversed(hole.curve)], p.DARK)
        for q in (-.36, 0, .36):
            m.box(x + q - .02, x + q + .02, y + .38, y + .43, spring, spring + math.sqrt(1 - (q / r) ** 2) * r, OAK, "btd")
    else:
        m.face([(a, y + .2, c) for a, c in reversed(hole.curve)], STONE)
        bust(m, x, y + .2, spring + .08, .82)
        for s in (-1, 1):
            k.scrolls(m, *sorted((x + s * .36, x + s * .95)), spring + .06, spring + .5, y + .2, STONE, s)
            if not p.Detail.far:  # figuras recostadas de las enjutas
                m.tube([(x + s * (r + .5), y - .03, spring + .55), (x + s * (r + .22), y - .1, spring + .95), (x + s * (r - .1), y - .08, spring + 1.22)], lambda t: .13 * (1.1 - .6 * t), STONE, 6)
                p.blob(m, (x + s * (r - .22), y - .07, spring + 1.3), .1, 1.15, 7)
        for i in range(8):  # antepecho calado
            p.baluster(m, x - .95 + 1.9 * (i + .5) / 8, y - .06, 10.15, 10.72, 6)
    k.archivolt(m, Hole(x, w, spring, spring, r), y, .26, .1, True, STONE, False)
    for s in (-1, 1):
        a, b = sorted((x + s * r, x + s * (r + .3)))
        m.box(a, b, y - .12, y, lo - .1, spring - .1, STONE, "b")
        m.box(a - .04, b + .04, y - .17, y, spring - .12, spring + .06, STONE, "b")


def bust(m, x, y, z, h):
    if p.Detail.far:
        return
    m.lathe([(.16 * h, z), (.12 * h, z + .12 * h), (.36 * h, z + .34 * h), (.34 * h, z + .46 * h), (.13 * h, z + .56 * h), (.1 * h, z + .62 * h)], (x, y), STONE, 10)
    p.blob(m, (x, y - .04, z + .8 * h), .16 * h, 1.3, 9)


def fo_pier(m, x, y, width=.62):
    """Pilastra en las dos plantas nobles, con su resalte."""
    for level in (0, 1):
        base, cap = ORDERS[level][:2]
        if level:
            p.pilaster(m, x, width, y - .16, .2, base, cap, .8)
        else:
            k.shaft(m, x, y, base, cap, width, .18, STONE, .42, "jonico")


def fo_bay():
    """Vano de ala: 4,65 m con media pareja de pilastras a cada lado."""
    m, rng, w = Mesh(), random.Random(61), BAY
    fo_base(m, 0, w, YW, [w / 2])
    for level in (0, 1):
        fo_window(m, w / 2, YW, rng, level, (0, w))
    for x in (.52, w - .52):
        fo_pier(m, x, YW)
    fo_moulds(m, [(0, YW), (w, YW)])
    k.balustrade(m, (.7, w - .7), YW + .25, TOP + .05, PAR - TOP, (), .25)
    for a, b in ((0, .75), (w - .75, w)):
        m.box(a, b, YW + .06, YW + .46, TOP + .05, PAR, STONE, "d")
    m.box(0, w, YW + .02, YW + .5, PAR - .02, PAR + .1, STONE, "d")
    return m


def fo_center():
    """Vano central, más ancho, con pareja separada y puerta en el eje (la puerta es interpretada)."""
    m, rng, w = Mesh(), random.Random(62), CBAY
    fo_base(m, 0, w, YC, [w / 2 - 1.55, w / 2 + 1.55], 1.3)
    for level in (0, 1):
        fo_window(m, w / 2, YC, rng, level, (0, w), 2.5)
    for x in (.55, 1.65, w - 1.65, w - .55):
        fo_pier(m, x, YC)
    k.balustrade(m, (1.2, w - 1.2), YC + .25, TOP + .05, PAR - TOP, (), .25)
    for a, b in ((0, 1.25), (w - 1.25, w)):
        m.box(a, b, YC + .02, YC + .5, TOP + .05, PAR + .1, STONE, "d")
    return m


def fo_crown():
    """Grupos escultóricos sobre el cuerpo central y sus costados."""
    m = Mesh()
    for i in range(4):
        x = CBAY * i + (.62 if i == 0 else -.62 if i == 3 else 0)
        k.statue(m, x, YC + .25, PAR + .1, 2.7)
    c = MID / 2
    m.sweep([(.1, PAR), (.1, PAR + .2), (0, PAR + .28), (0, PAR + 1.5), (.14, PAR + 1.6), (.18, PAR + 1.75), (-.4, PAR + 1.85)], [(c - 1.5, YC + .1), (c + 1.5, YC + .1), (c + 1.5, YC + 1.1), (c - 1.5, YC + 1.1)], STONE, closed=True)
    p.cartouche(m, c, PAR + .95, YC + .1, 1.0, .8)
    k.statue(m, c, YC + .6, PAR + 1.85, 3.0)
    for s in (-1, 1):
        k.statue(m, c + s * 1.05, YC + .45, PAR + 1.85, 1.9)
    fo_moulds(m, [(0, YW + .1), (0, YC), (MID, YC), (MID, YW + .1)])
    for left in (True, False):
        f, d = Mesh(), YW - YC
        f.wall(-d if left else 0, 0 if left else d, .9, PAR, 0, [], WALL, 2)
        m.add(f, Matrix.Translation((0, YC, 0)) @ side(MID, left))
    return m


def fo_face(m, rng):
    """Cara de pabellón: ventana central, nichos con estatua y rondeles de granito entre pilastras."""
    w, c = PAV, PAV / 2
    fo_base(m, 0, w, 0, [1.75, c, w - 1.75], 1.3)
    for level in (0, 1):
        base, cap, lo, hi, spring = ORDERS[level]
        fo_window(m, c, 0, rng, level, (2.6, w - 2.6))
        z0, z1 = (10.0, 16.6)[level], (15.5, 22.1)[level]
        for x in (1.75, w - 1.75):
            n = Hole(x, .95, base + .12, base + 2.2, .475)
            k.wall(m, 0 if x < c else w - 2.6, 2.6 if x < c else w, z0, z1, 0, [n], WALL, .45)
            m.face([(n.box[0], .45, n.z0), (n.box[1], .45, n.z0), (n.box[1], .45, n.spring)] + [(a, .45, q) for a, q in reversed(n.curve)][1:], STONE)
            k.ring(m, x, n.spring, .475, .475, .12, -.05, .05, STONE, n)
            k.statue(m, x, .12, n.z0, 2.1)
            seg = 8 if p.Detail.far else 20
            disc = [(x + .36 * math.cos(2 * math.pi * i / seg), -.03, spring + .55 + .36 * math.sin(2 * math.pi * i / seg)) for i in range(seg)]
            m.face(disc, GRANITO)
            m.grid([[(x + r * math.cos(2 * math.pi * i / seg), y, spring + .55 + r * math.sin(2 * math.pi * i / seg)) for i in range(seg)] for r, y in ((.52, 0), (.5, -.08), (.38, -.08), (.36, -.03))], STONE, close=True)
        for x in (c - 1.95, c + 1.95):  # orden menor junto a la ventana
            k.shaft(m, x, 0, base, spring, .4, .12, STONE, .3)
    for x in (.62, 2.88, w - 2.88, w - .62):
        fo_pier(m, x, 0, .7)
    k.balustrade(m, (.02, w - .02), .3, TOP + .05, PAR - TOP, (2.2, w - 2.2), .25, pier=1.2)


def fo_pavilion():
    """Pabellón sur; el norte es su reflejo. Cara a la calle y cara a King Charles Street, mansarda truncada de plomo."""
    m, rng, w = Mesh(), random.Random(63), PAV
    fo_face(m, rng)
    f = Mesh()
    fo_face(f, rng)
    m.add(f, Matrix.Translation((0, w, 0)) @ side(w))
    back = Mesh()
    back.wall(-w - 4.6, -w, .9, TOP, 0, [], WALL, 2.5)
    m.add(back, side(w))
    inner = Mesh()
    inner.wall(0, YW, .9, TOP, 0, [], WALL, 2)
    m.add(inner, side(w, False))
    fo_moulds(m, [(0, w + 4.6), (0, 0), (w, 0), (w, YW + .2)])
    z = TOP + .1
    m.sweep([(0, z), (0, z + .6), (-1.1, z + 5.0), (-1.0, z + 5.15), (-6, z + 5.3)], [(.9, .9), (w - .9, .9), (w - .9, w), (.9, w)], LEAD, closed=True, caps=False)
    m.box(.5, w, .5, 17, z - .1, z, LEAD, "d")
    return m


def fo_roof():
    m = Mesh()
    a, b = PAV, FO - PAV
    m.box(a, b, YW + .5, 17, TOP - .5, TOP + .1, LEAD, "fd")
    m.sweep([(0, TOP + .1), (-2.6, TOP + 2.6), (-5.6, TOP + 2.8)], [(a, 2.2), (b, 2.2), (b, 14.5), (a, 14.5)], LEAD, closed=True, caps=False)
    for i in range(7):
        x = a + (b - a) * (i + .5) / 7
        k.chimney(m, x, 4.6, TOP, TOP + 4.6, 2.0, .95, STONE, 5)
    return m


# ---------------------------------------------------------------- arco de King Charles Street (Brydon)
def link(w=22.8, d=5.6):
    m, rng = Mesh(), random.Random(64)
    spans = ((4.1, 1.75, 3.75), (w / 2, 2.35, 3.15), (w - 4.1, 1.75, 3.75))
    holes = [Hole(x, 2 * r, 0, z, r) for x, r, z in spans]
    k.wall(m, 0, w, .02, 6.45, 0, holes, RUSTIC, d, STONE, course=.5, joint=.045)
    small = [Hole(x, 1.25, 6.9, 8.5) for x in (1.6, spans[0][0], (spans[0][0] + w / 2) / 2, w / 2, (spans[2][0] + w / 2) / 2, spans[2][0], w - 1.6)]
    k.wall(m, 0, w, 6.45, 9.35, 0, small, RUSTIC, .4, STONE, course=.5, joint=.045)
    for h in small:
        k.light(m, h, .3, rng, 3, 3, OAK)
        m.box(h.box[0] - .12, h.box[1] + .12, -.1, .1, 6.75, 6.9, STONE, "b")
        p.voussoirs(m, h.x, 8.5, h.w, 0, .5, 3 if p.Detail.far else 5)
    for h in holes:
        p.arch(m, h.x, h.spring, h.rise, 0, .02, .8, 7 if p.Detail.far else 15, VERM, .08, .25)
        p.head(m, h.x, -.12, h.box[3] + .42, .95)
        for s in (-1, 1):  # jambas vermiculadas
            for i in range(int(h.spring / .5)):
                q = .75 if i % 2 else .5
                m.box(*sorted((h.x + s * h.w / 2, h.x + s * (h.w / 2 + q))), -.07, .02, .02 + i * .5, .5 + i * .5, VERM, "b")
        gate(m, h, .9)
        # fondo hacia King Charles Street
    m.sweep([(0, 9.35), (.05, 9.4), (.05, 9.62), (.12, 9.68), (.12, 9.76), (.34, 9.85), (.4, 9.9), (.4, 10.12), (.3, 10.25), (-.6, 10.3)], [(0, 0), (w, 0)], STONE, caps=False)
    n = max(1, round(w / .3))
    for i in range(0 if p.Detail.far else n):
        c = w * (i + .5) / n
        m.box(c - .08, c + .08, -.28, -.1, 9.7, 9.84, STONE, "bt")
    k.balustrade(m, (0, w), .2, 10.25, 1.35, [w * i / 6 for i in range(1, 6)], .27)
    m.box(0, w, .3, d, 10.1, 10.3, LEAD, "d")
    back = Mesh()
    k.wall(back, 0, w, 0, 11.5, 0, [Hole(w - h.x, h.w, 0, h.spring, h.rise) for h in holes], RUSTIC, .1)
    m.add(back, Matrix(((-1, 0, 0, w), (0, -1, 0, d), (0, 0, 1, 0), (0, 0, 0, 1))))
    return m


def gate(m, h, y):
    """Cancela de hierro: barrotes, paneles con coronas de laurel y remate, sin cifra real."""
    w, a = h.w, h.box[0]
    n = max(4, round(w / (.45 if p.Detail.far else .15)))
    for i in range(n + 1):
        x = a + w * i / n
        top = 3.1 if i % 4 else 3.45
        m.box(x - .014, x + .014, y - .014, y + .014, .08, top, p.IRON, "d")
    for z in (.1, 1.0, 2.15, 3.0):
        m.box(a, a + w, y - .03, y + .03, z, z + .07, p.IRON)
    for x in (a + .06, h.x, a + w - .06):
        m.box(x - .05, x + .05, y - .05, y + .05, 0, 3.6, p.IRON, "d")
    if p.Detail.far:
        return
    for s in (-1, 1):
        c = h.x + s * w / 4
        for r in (.36, .27):
            m.tube([(c + r * math.cos(2 * math.pi * i / 14), y - .03, 2.6 + r * math.sin(2 * math.pi * i / 14)) for i in range(15)], .028, p.IRON, 5)
        m.tube([(c - .5, y, 3.1), (c - .2, y, 3.36), (c, y, 3.52), (c + .2, y, 3.36), (c + .5, y, 3.1)], .025, p.IRON, 5)
        k.rosette(m, c, 2.6, y - .02, .2, p.IRON)


# ---------------------------------------------------------------- Cabinet Office
CO = 89.8
CB = CO / 23
CP = CB * 5


CO_PLINTH = [(.16, -.5), (.16, .6), (.08, .72), (0, .75)]
CO_BAND = [(0, 4.7), (.05, 4.74), (.05, 5.12), (.12, 5.2), (.2, 5.3), (.2, 5.42), (.05, 5.5), (.05, 5.75), (-.4, 5.76)]


def co_entablature(m, x0, x1, y, breaks, path=None):
    """Entablamento de friso tallado que resalta sobre cada columna."""
    z = [13.4, 13.9, 14.55, 15.5]
    prof = [(0, z[0]), (.03, z[0] + .02), (.03, z[0] + .2), (.07, z[0] + .22), (.07, z[1] - .08), (.13, z[1]), (.03, z[1] + .03), (.03, z[2]), (.1, z[2] + .05), (.1, z[2] + .2), (.3, z[2] + .33),
            (.62, z[2] + .4), (.62, z[2] + .62), (.7, z[2] + .7), (.76, z[3] - .06), (.76, z[3]), (-.5, z[3] + .05)]
    if path:
        m.sweep(prof, path, STONE, caps=False)
        return z
    path = [] if x0 in breaks else [(x0, y)]
    for b in breaks:
        path += [] if b == x0 else [(b - .42, y), (b - .42, y - .42)]
        path += [(b, y - .42)] if b in (x0, x1) else []
        path += [] if b == x1 else [(b + .42, y - .42), (b + .42, y)]
    path += [] if x1 in breaks else [(x1, y)]
    clean = [path[0]]
    for q in path[1:]:
        if math.hypot(q[0] - clean[-1][0], q[1] - clean[-1][1]) > .01:
            clean.append(q)
    m.sweep(prof, clean, STONE, caps=False)
    return z


def co_bay(attic=False, door=False, seed=71):
    """Vano de 3,9 m con la columna acanalada en su borde izquierdo."""
    m, rng, w, c = Mesh(), random.Random(seed), CB, CB / 2
    y = -.35 if attic else 0
    # basamento
    h = Hole(c, 1.35, .2 if door else 1.65, 4.25)
    k.wall(m, 0, w, .7, 4.75, y, [h], STONE, .5, STONE, course=.45, joint=.05)
    k.architrave(m, h, y, .24, .1, 0, STONE, False)
    if door:
        k.door(m, h, y + .36, rng, "puerta", (2, 4), False)
        m.box(c - 1.2, c + 1.2, y - 1.6, y + .3, -.4, .1, STONE, "bd")
        m.box(c - 1.1, c + 1.1, y - .9, y + .3, .1, .2, STONE, "bd")
    else:
        k.light(m, h, y + .32, rng, 3, 4)
        m.box(c - .95, c + .95, y - .16, y + .1, 1.48, 1.65, STONE, "b")
    m.sweep(CO_PLINTH, [(0, y), (w, y)] if not door else [(0, y), (c - .95, y)], STONE, caps=False)
    if door:
        m.sweep(CO_PLINTH, [(c + .95, y), (w, y)], STONE, caps=False)
    # pilastra almohadillada bajo la columna y faja de grecas
    for x0, x1 in ((0, .46), (w - .46, w)):
        k.wall(m, x0, x1, .7, 4.75, y - .3, [], STONE, .1, STONE, course=.45, joint=.05)
        m.face([(x1, y - .3, .7), (x1, y, .7), (x1, y, 4.75), (x1, y - .3, 4.75)] if x0 == 0 else [(x0, y, .7), (x0, y - .3, .7), (x0, y - .3, 4.75), (x0, y, 4.75)], STONE)
        m.box(x0, x1, y - .4, y, -.4, .72, STONE, "bd")
    path = [(0, y - .3), (.46, y - .3), (.46, y), (w - .46, y), (w - .46, y - .3), (w, y - .3)]
    m.sweep(CO_BAND, path, STONE, caps=False)
    if not p.Detail.far:
        for i in range(12):  # greca
            x = .6 + (w - 1.2) * (i + .5) / 12
            m.box(x - .085, x + .085, y - .075, y - .04, 4.84, 4.88, STONE, "b")
            m.box(x - .085, x - .05, y - .075, y - .04, 4.88, 5.02, STONE, "b")
            m.box(x - .01, x + .085, y - .075, y - .04, 5.0, 5.04, STONE, "b")
    # cuerpo noble acanalado
    one, two = Hole(c, 1.2, 6.55, 8.95), Hole(c, 1.2, 10.9, 13.05)
    k.wall(m, 0, w, 5.75, 13.45, y, [one, two], STONE, .4, STONE, course=.44, joint=.035)
    for hole, r in ((one, 4), (two, 4)):
        k.light(m, hole, y + .28, rng, 3, r)
        k.architrave(m, hole, y, .2, .09, 0, STONE, False)
    k.hood(m, c, 2.35, 9.25, y - .02, .4)
    for s in (-1, 1):  # ménsulas largas
        k.console(m, c + s * .97, 9.27, y - .02, .75, .28, STONE, .17)
    m.box(c - .95, c + .95, y - .34, y, 6.4, 6.55, STONE, "b")
    m.box(c - .95, c + .95, y - .3, y, 5.76, 5.88, STONE, "b")
    for i in range(7):
        p.baluster(m, c - .78 + 1.56 * i / 6, y - .18, 5.88, 6.4, 6)
    m.box(c - .78, c + .78, y - .1, y, 10.0, 10.72, STONE, "b")
    k.panel(m, c - .72, c - .3, 10.08, 10.62, y - .1)
    k.panel(m, c + .3, c + .72, 10.08, 10.62, y - .1)
    k.rosette(m, c, 10.36, y - .1, .24)
    m.box(c - .9, c + .9, y - .16, y, 10.72, 10.9, STONE, "b")
    # entablamento, friso y coronación
    z = co_entablature(m, 0, w, y, (0, w))
    k.scrolls(m, .5, w - .5, z[1] + .08, z[2] - .04, y - .03, STONE, seed)
    n = 5 if p.Detail.far else 9
    for i in range(n):
        x = .5 + (w - 1) * (i + .5) / n
        m.box(x - .09, x + .09, y - .55, y - .1, z[2] + .2, z[2] + .4, STONE, "bt")
    for i in range(0 if p.Detail.far else 20):
        x = .46 + (w - .92) * (i + .5) / 20
        m.box(x - .045, x + .045, y - .17, y - .08, z[2] + .07, z[2] + .18, STONE, "bt")
    if attic:
        a = Hole(c, 1.0, 16.75, 18.2)
        k.wall(m, 0, w, 15.5, 18.85, y + .1, [a], STONE, .3, STONE, course=.42, joint=.03)
        k.light(m, a, y + .3, rng, 3, 2)
        k.architrave(m, a, y + .1, .18, .08)
        k.cornice(m, [(0, y + .06), (w, y + .06)], 18.45, 19.1, .42, STONE, .3, False, .3)
        k.balustrade(m, (.35, w - .35), y + .3, 19.1, 1.15, (), .25, pier=.1)
    else:
        k.balustrade(m, (.35, w - .35), y + .2, 15.55, 1.25, (), .25, pier=.1)
    return m


def co_column(attic=False):
    """Columna corintia adosada, resalte, pedestal y jarrón."""
    m = Mesh()
    y = -.35 if attic else 0
    p.column(m, 0, y - .1, 5.75, 13.42, .37, 24, 18)
    m.box(-.42, .42, y - .42, y, 13.36, 13.42, STONE, "")
    s = .34
    if attic:
        for z0, z1 in ((15.5, 18.5),):
            k.shaft(m, 0, y + .1, z0, z1, .62, .16, STONE, .3)
            for i in range(0 if p.Detail.far else 6):  # colgante tallado
                p.blob(m, (.03 * (-1) ** i, y - .1, z0 + .75 + i * .32), .13 - .008 * i, 1.0, 7)
        z, h = 19.1, 1.35
    else:
        z, h = 15.55, 1.45
    plan = [(-s, y + .2 - s), (s, y + .2 - s), (s, y + .2 + s), (-s, y + .2 + s)]
    m.sweep([(.07, z - .05), (.07, z + .18), (0, z + .24), (0, z + h - .22), (.08, z + h - .14), (.08, z + h), (-s, z + h + .03)], plan, STONE, closed=True, caps=False)
    k.panel(m, -.2, .2, z + .4, z + h - .4, y + .2 - s, STONE, .04, .025)
    c = (0, y + .2)
    m.lathe([(r, z + h + t) for r, t in ((.2, 0), (.2, .06), (.08, .14), (.1, .2), (.27, .38), (.3, .52), (.24, .62), (.29, .67), (.12, .78), (.09, .86), (.14, .95), (.1, 1.08), (.05, 1.18), (.01, 1.32))], c, STONE, 6 if p.Detail.far else 12)
    return m


def co_ends():
    """Costados, cubierta, chimeneas y balaustrada del foso."""
    m = Mesh()
    for left in (True, False):
        f = Mesh()
        a, b = (-18, 0) if left else (0, 18)
        xs = [a + 18 * (i + .5) / 4 for i in range(4)]
        rng = random.Random(72)
        for z0, z1, spans in ((.7, 4.75, (1.65, 4.25)), (5.75, 9.7, (6.55, 8.95)), (9.7, 13.45, (10.9, 13.05)), (15.5, 18.85, (16.75, 18.2))):
            holes = [Hole(x, 1.2, *spans) for x in xs]
            k.wall(f, a, b, z0, z1, 0, holes, STONE, .4, STONE, course=.45 if z0 < 5 else 0, joint=.045)
            for h in holes:
                k.light(f, h, .28, rng, 3, 4)
                k.architrave(f, h, 0, .2, .09)
        f.wall(*((-.02, .32) if left else (-.32, .02)), .7, 4.75, 0, [], STONE)
        k.balustrade(f, (a, b), .3, 19.1, 1.15, [a + 4.5 * i for i in (1, 2, 3)], .25)
        m.add(f, Matrix.Translation((0, -.35, 0)) @ side(CO, left))

        def corner(y, x=0 if left else CO, s=1 if left else -1, back=left):  # moldura que dobla la esquina
            path = [(x, 17.65), (x, y), (x + .02 * s, y)]
            return path if back else path[::-1]
        m.sweep(CO_PLINTH, corner(-.75), STONE, caps=False)
        m.sweep(CO_BAND, corner(-.65), STONE, caps=False)
        co_entablature(m, 0, 0, 0, (), corner(-.77))
        k.cornice(m, corner(-.29), 18.45, 19.1, .42, STONE, .3, False, .3)
    for x0, x1, z in ((CP, CO - CP, 15.5), (0, CP, 19.1), (CO - CP, CO, 19.1)):
        m.box(x0 + .05, x1 - .05, .3, 17.5, z - .5, z + .05, LEAD, "fd")
    for x, left in ((CP, False), (CO - CP, True)):  # costados del ático que asoman sobre las alas
        f = Mesh()
        f.wall(*((-17, 0) if left else (0, 17)), 15.5, 19.1, 0, [], STONE, 3)
        k.balustrade(f, (-10, 0) if left else (0, 10), .3, 19.1, 1.15, (), .3)
        m.add(f, Matrix.Translation((x if left else 0, -.2, 0)) @ side(x, left) if not left else Matrix.Translation((x, -.2, 0)) @ side(0, True))
    m.sweep([(0, 15.5), (-3, 18.2), (-6, 18.4)], [(CP, 3), (CO - CP, 3), (CO - CP, 16), (CP, 16)], LEAD, closed=True, caps=False)
    for i in range(6):
        k.chimney(m, CP + (CO - 2 * CP) * (i + .5) / 6, 5, 15.5, 20.4, 2.2, .95, STONE, 5)
    # balaustrada baja delante del foso, interrumpida ante las puertas
    for a, b in ((.4, CP + CB * .1), (CP + CB * 3.0, CP + CB * 9.0), (CP + CB * 10.2, CO - CP + CB * 1.9), (CO - CP + CB * 3.2, CO - .4)):
        m.box(a, b, -2.75, -2.25, -.4, .38, STONE, "d")
        n = max(1, round((b - a) / 3.2))
        k.balustrade(m, (a, b), -2.5, .38, .85, [a + (b - a) * i / n for i in range(1, n)], .26, pier=.5)
        m.box(a + .2, b - .2, -2.25, -.45, .02, .05, p.DARK, "bdfrl")
    return m
