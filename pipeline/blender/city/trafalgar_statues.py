"""Estatuas de Trafalgar Square y de la National Gallery. Local: frente hacia -Y; los grupos a caballo miran a +X.

Con detalle, solo las de autores muertos hace más de 70 años: Le Sueur (Carlos I, 1633), taller de Gibbons (Jacobo II, 1686), Houdon (Washington, vaciado de 1921),
Chantrey (Jorge IV, 1843), G. C. Adams (Napier, 1855) y Behnes (Havelock, 1861). El cuarto pedestal queda vacío, porque su obra cambia y es contemporánea,
y los bustos de almirantes (Wheeler, McMillan, Belsky) son neutros. De fotografías: postura, traje y letreros de Napier y Havelock. Lo demás es estimado.
"""
import math

from mathutils import Matrix

import parts as p
from mesh import Mesh
from monuments import around, frustum, horse, seat, text
from parts import GRANITE, STONE
from sculpt import Clay
from statues import HIGH, LOW, VOXEL, arm, cast, frock, head, plinth, ride, trousers, trunk

BRONZE, PALE = "bronce", "piedra_sillar"


def body(low=LOW, high=HIGH, voxel=VOXEL):
    return Clay(low, high, voxel * (2 if p.Detail.far else 1))


def tapered(m, w0, z0, w1, z1, mat=STONE):
    frustum(m, w0, w0, z0, w1, w1, z1, mat)


def boots(c, high=.5):
    for s in (-1, 1):
        c.limb([(s * .108, -.01, high), (s * .108, -.01, high - .06)], (.09, .085), .008)


def cloak(c, x0, x1, hem=.12, back=.2):
    """Capa que cuelga por detrás y de un hombro."""
    c.cloth((0, .07, 1.5), (0, back, hem), .19, .3, .62, 9, .026, .05, .5)
    for s, x in ((-1, x0), (1, x1)):
        c.limb([(s * .18, .03, 1.5), (s * x, .05, 1.1), (s * (x + .03), .1, .6), (s * x, .12, hem + .05)], (.06, .06, .055, .035), .05)


def napier():
    """General con capa, rollo en la mano derecha y sable; pedestal de granito en talud con letrero."""
    m, s = Mesh(), 1.92
    tapered(m, 2.5, -.1, 2.44, .52)
    tapered(m, 1.96, .52, 1.88, 1.72)
    tapered(m, 1.98, 1.72, 1.7, 1.86)
    tapered(m, 1.66, 1.86, 1.36, 4.3)
    m.box(-.71, .71, -.71, .71, 4.24, 4.42, STONE, "d")
    for i, (word, h) in enumerate((("CHARLES JAMES NAPIER", .105), ("GENERAL", .1), ("BORN", .1), ("MDCCLXXXII", .1), ("DIED", .1), ("MDCCCLIII", .1))):
        z = 3.72 - .25 * i
        text(m, word, 0, -.83 + (z - 1.86) * .0615, z, h, "negro", narrow=.72 if i == 0 else .85)
    for i, word in enumerate(("ERECTED BY PUBLIC SUBSCRIPTION", "THE MOST NUMEROUS CONTRIBUTORS", "BEING PRIVATE SOLDIERS")):
        text(m, word, 0, -.986 + (1.42 - .27 * i - .52) * .0334, 1.42 - .27 * i, .085, "negro", narrow=.72)
    c = body()
    trousers(c, .1, .09)
    trunk(c, .98)
    c.cloth((0, .0, 1.12), (0, .02, .72), .17, .215, .78, 7, .012, .03)
    boots(c, .48)
    cloak(c, .3, .24)
    c.limb([(-.19, -.02, 1.52), (.0, -.11, 1.55), (.2, -.03, 1.52)], (.045, .04, .045), .03)
    c.limb([(-.14, -.1, 1.5), (.04, -.165, 1.3), (.19, -.1, 1.08)], (.02, .02, .02), .006)
    arm(c, -1, (-.33, .0, 1.2), (-.33, -.2, 1.02), .006)
    c.limb([(-.37, -.32, .93), (-.3, -.16, 1.05)], (.028, .028), .006)
    arm(c, 1, (.32, -.03, 1.22), (.1, -.19, 1.33), .006)
    c.limb([(.24, -.02, 1.05), (.32, .1, .66), (.36, .2, .2)], (.022, .02, .016), .008)
    cast(m, c, s, 4.42, BRONZE, .4, .12, "melena", "completa")
    return m


def havelock():
    """Casaca corta, capa y espada; pedestal con cornisa y letrero."""
    m, s = Mesh(), 1.92
    tapered(m, 2.5, -.1, 2.44, .62)
    tapered(m, 1.9, .62, 1.84, 1.36)
    ring = lambda w: [(-w, -w), (w, -w), (w, w), (-w, w)]  # noqa: E731
    m.sweep([(.2, 1.36), (.2, 1.44), (.08, 1.56), (0, 1.62)], ring(.76), STONE, closed=True)
    tapered(m, 1.52, 1.62, 1.36, 3.9)
    m.sweep([(0, 3.88), (.04, 3.94), (.18, 4.04), (.18, 4.2), (.1, 4.28), (-.2, 4.3)], ring(.68), STONE, closed=True)
    m.box(-.6, .6, -.6, .6, 4.2, 4.42, BRONZE, "d")
    for i, (word, h, n) in enumerate((("TO", .07, .85), ("MAJOR GENERAL", .1, .8), ("SIR HENRY HAVELOCK", .1, .72), ("K C B", .09, .85), ("AND HIS BRAVE COMPANIONS", .06, .72), ("IN ARMS", .06, .8), ("DURING THE CAMPAIGN IN INDIA", .06, .68), ("1857", .07, .85))):
        z = 3.66 - .19 * i
        text(m, word, 0, -.762 + (z - 1.62) * .0351, z, h, "negro", narrow=n)
    c = body()
    trousers(c, .1, -.08)
    frock(c, .74, False)
    boots(c, .46)
    cloak(c, .25, .3, .1)
    c.limb([(-.15, -.09, 1.5), (.0, -.165, 1.3), (.17, -.11, 1.1)], (.02, .02, .02), .005)
    for z in (1.46, 1.38, 1.3, 1.22):
        c.ball((0, -.165, z), (.014, .012, .014), .003)
    arm(c, -1, (-.34, .04, 1.21), (-.2, -.15, 1.06), .004)
    arm(c, 1, (.32, .03, 1.19), (.3, -.1, .95), .004)
    c.limb([(.29, -.15, 1.0), (.31, -.1, .7), (.33, -.02, .1)], (.022, .02, .017), .008)
    cast(m, c, s, 4.42, BRONZE, .4, -.1, "corto", "patillas")
    return m


def pier(m, w, d, top):
    """Pedestal de granito de sir Charles Barry para los grupos de los extremos de la terraza."""
    ring = [(-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2)]
    m.sweep([(.34, -.2), (.34, .5), (.24, .6), (.24, .86), (.1, 1.0), (.04, 1.12), (0, 1.16), (0, top - .62), (.05, top - .56), (.09, top - .42), (.28, top - .3), (.28, top - .1), (.18, top)], ring, STONE, closed=True)
    e = .18
    m.face([(-w / 2 - e, -d / 2 - e, top), (w / 2 + e, -d / 2 - e, top), (w / 2 + e, d / 2 + e, top), (-w / 2 - e, d / 2 + e, top)], STONE)
    return m


def george():
    """Jorge IV con manto antiguo, sin silla, estribos ni botas."""
    m, s, top = pier(Mesh(), 3.9, 1.75, 4.45), 1.36, 4.45
    frustum(m, 3.4, 1.15, top, 3.3, 1.05, top + .12, BRONZE)
    c = body((-1.25, -.55, -.05), (1.3, .55, 2.95), .0245)
    c.limb([(-1.05, 0, -.02), (.62, 0, .05)], (.02, .02), 0)
    horse(c)
    c.limb([(-.86, 0, 1.6), (-1.05, 0, 1.42), (-1.12, .02, 1.0), (-1.08, .03, .5)], (.07, .11, .1, .04), .05)
    seat(c)
    for q in (-1, 1):
        c.limb([(-.1, q * .15, 1.72), (.14, q * .31, 1.5), (.02, q * .33, 1.12)], (.12, .085, .052), .03)
        c.limb([(.02, q * .33, 1.1), (.13, q * .34, 1.03)], (.044, .032), .02)
        for i in range(5):  # manto sobre la grupa
            t = i / 4
            c.limb([(-.16, q * .14, 2.2), (-.34 - .1 * t, q * (.2 + .06 * t), 1.86), (-.3 - .42 * t, q * .3, 1.42 - .1 * t)], (.05, .055, .03), .05)
    c.limb([(-.07, -.2, 2.24), (-.02, -.33, 2.0), (.2, -.3, 1.9)], (.072, .062, .042), .025)
    c.limb([(.12, -.3, 1.92), (.34, -.3, 1.9)], (.026, .026), .006)  # bastón de mando
    c.limb([(-.07, .21, 2.22), (-.1, .3, 1.95), (.17, .09, 1.87)], (.072, .062, .042), .025)
    c.limb([(-.02, .18, 2.3), (.06, 0, 2.18), (-.04, -.18, 2.28)], (.045, .045, .045), .03)
    c.limb([(-.06, 0, 2.27), (-.05, 0, 2.38)], (.065, .058), .02)
    ride(m, c, s, top + .1, .35, style="corto", mat=BRONZE)
    m.names = [BRONZE if n == "bronce_patina" else n for n in m.names]
    return m


def charles():
    """Carlos I con coraza y banda, descubierto, sobre pedestal de piedra de Portland con trofeos y esquinas redondeadas."""
    m, s, top = Mesh(), 1.12, 3.05
    for l, w, z0, z1 in ((5.0, 3.7, -.1, .16), (4.4, 3.1, .16, .34)):
        m.box(-l / 2, l / 2, -w / 2, w / 2, z0, z1, STONE, "d")
    line, n = [], 8
    for q in range(4):  # planta rectangular con los extremos curvos
        cx, cy, a0 = (1 if q in (0, 1) else -1) * 1.02, 0, (-90, 0, 90, 180)[q]
        line += [(cx + .78 * math.cos(math.radians(a0 + 90 * i / n)), cy + .78 * math.sin(math.radians(a0 + 90 * i / n))) for i in range(n)]
    m.sweep([(.3, .34), (.3, .62), (.22, .72), (.2, .82), (.05, .96), (0, 1.02), (0, top - .5), (.05, top - .44), (.08, top - .3), (.26, top - .2), (.26, top - .06), (.16, top)], line, PALE, closed=True)
    m.face([(x * 1.09, y * 1.2, top) for x, y in line], PALE)
    if not p.Detail.far:  # escudos y trofeos de los extremos y costados
        side = Mesh()
        p.cartouche(side, 0, 1.8, -.78, 1.05, 1.15)
        for q in (-1, 1):
            side.tube([(q * .95, -.8, 1.15), (q * .55, -.84, 1.6), (q * .8, -.84, 2.3)], .07, STONE, 6)
            side.tube([(q * .9, -.82, 2.3), (q * .5, -.85, 1.9), (q * .62, -.82, 1.25)], .05, STONE, 5)
        around(m, side)
    c = body((-1.25, -.55, -.05), (1.3, .55, 2.95), .0235)
    c.limb([(-1.05, 0, -.02), (.62, 0, .05)], (.02, .02), 0)
    horse(c)
    c.limb([(-.86, 0, 1.6), (-1.08, 0, 1.42), (-1.13, .02, .9), (-1.08, .03, .25)], (.07, .12, .11, .05), .05)
    seat(c)
    for i in range(9):  # crin larga a un lado
        t = i / 8
        c.limb([(.4 + .28 * t, -.04, 1.95 + .52 * t), (.42 + .24 * t, -.22, 1.75 + .42 * t), (.45 + .2 * t, -.2, 1.5 + .4 * t)], (.04, .045, .018), .01)
    for q in (-1, 1):
        c.limb([(-.1, q * .15, 1.72), (.22, q * .31, 1.5), (.27, q * .34, 1.1)], (.115, .088, .07), .03)
        c.limb([(.27, q * .34, 1.16), (.27, q * .34, 1.06)], (.086, .08), .01)
        c.limb([(.26, q * .34, 1.0), (.42, q * .35, .97)], (.05, .034), .02)
        c.ball((-.08, q * .22, 2.24), (.1, .08, .09), .01)  # hombreras
        for i in range(4):
            c.limb([(-.02 - .05 * i, q * (.16 + .02 * i), 1.9), (-.0 - .07 * i, q * (.26 + .015 * i), 1.7)], (.045, .04), .012)  # escarcelas
    c.limb([(.05, .17, 2.24), (.09, 0, 2.06), (-.0, -.18, 1.9)], (.03, .034, .03), .01)
    c.limb([(-.07, -.23, 2.22), (-.02, -.36, 1.99), (.24, -.33, 1.98)], (.082, .07, .046), .02)
    c.limb([(.24, -.33, 1.86), (.27, -.33, 2.2)], (.022, .022), .005)
    c.limb([(-.07, .23, 2.22), (-.1, .32, 1.95), (.17, .09, 1.87)], (.082, .07, .046), .02)
    c.limb([(-.16, .3, 1.72), (-.6, .4, 1.1)], (.02, .015), .006)
    c.limb([(-.06, 0, 2.27), (-.05, 0, 2.38)], (.075, .066), .02)
    ride(m, c, s, top, .35, style="melena", beard="perilla")
    return m


def james():
    """Jacobo II de emperador romano, con laurel y bastón."""
    m, s, top = Mesh(), 1.2, 1.75
    plinth(m, 1.05, top, STONE, ((.35, .14),), .3)
    text(m, "JACOBUS SECUNDUS", 0, -.53, 1.12, .07, "negro", narrow=.7)
    c = body()
    for q in (-1, 1):
        c.limb([(q * .09, 0, .8), (q * .11, -.03 * q, .5), (q * .12, .03 - .06 * q, .09)], (.095, .074, .05), .03)
        c.limb([(q * .12, .04 - .06 * q, .05), (q * .15, -.14 - .06 * q, .035)], (.052, .04), .03)
        c.limb([(q * .115, .0 - .03 * q, .4), (q * .115, .01 - .03 * q, .34)], (.078, .076), .008)
    trunk(c, 1.0)
    c.cloth((0, 0, 1.1), (0, .01, .68), .17, .235, .8, 16, .02, .02)
    cloak(c, .26, .3, .25, .16)
    arm(c, -1, (-.36, -.02, 1.22), (-.33, -.27, 1.12))
    c.limb([(-.33, -.3, 1.0), (-.33, -.3, 1.26)], (.022, .022), .005)
    arm(c, 1, (.36, .06, 1.24), (.21, .02, 1.02))

    def laurel(k):
        for i in range(12):
            a = math.pi * 2 * i / 12
            k.limb([(.092 * math.cos(a), .02 + .108 * math.sin(a), .072), (.1 * math.cos(a + .35), .02 + .118 * math.sin(a + .35), .1)], (.016, .008), .004)
    cast(m, c, s, top, BRONZE, .4, -.2, "corto", crown=laurel)
    return m


def washington():
    """Washington, de uniforme, con bastón y la mano izquierda sobre un haz de fasces."""
    m, s, top = Mesh(), 1.03, 1.35
    plinth(m, 1.1, top, STONE, ((.3, .14),), .28)
    text(m, "GEORGE WASHINGTON", 0, -.55, .82, .07, "negro", narrow=.68)
    c = body()
    trousers(c, .1, .08)
    frock(c, .62)
    boots(c, .44)
    arm(c, -1, (-.33, .02, 1.2), (-.33, -.17, 1.0))
    c.limb([(-.33, -.2, 1.0), (-.36, -.24, .02)], (.016, .012), .005)
    arm(c, 1, (.33, .03, 1.24), (.34, -.08, 1.08))
    for i in range(7):
        a = 2 * math.pi * i / 7
        c.limb([(.38 + .07 * math.cos(a), .03 + .07 * math.sin(a), .02), (.38 + .07 * math.cos(a), .03 + .07 * math.sin(a), 1.0)], (.034, .034), .006)
    cast(m, c, s, top, BRONZE, .4, .15, "peluca")
    return m


def bust():
    """Busto neutro de uniforme sobre repisa: no reproduce ningún original."""
    m = Mesh()
    m.box(-.36, .36, -.5, .1, -.32, 0, STONE, "")
    m.sweep([(0, -.62), (.08, -.4), (.16, -.32)], [(-.24, .1), (-.24, -.3), (.24, -.3), (.24, .1)], STONE)
    c = Clay((-.5, -.34, -.02), (.5, .3, .62), .02 * (2 if p.Detail.far else 1))
    c.ball((0, .02, .2), (.3, .17, .24), .04)
    c.limb([(-.28, .02, .32), (0, .03, .42), (.28, .02, .32)], (.11, .12, .11), .05)
    c.limb([(0, .02, .4), (0, .01, .56)], (.09, .085), .03)
    c.into(m, BRONZE, 1, (0, -.22, 0), .4)
    head(m, (0, -.24, .78), 1.35, 0, "corto", None, BRONZE)
    return m


FOURTH = (1.75, 3.9, 4.45)  # ancho, fondo y alto, como el de Jorge IV


def fourth():
    return pier(Mesh(), FOURTH[1], FOURTH[0], FOURTH[2])


TURN = Matrix.Rotation(-math.pi / 2, 4, "Z")  # de mirar a +X a mirar al sur
