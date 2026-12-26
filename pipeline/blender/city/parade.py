"""Monumentos de Horse Guards Parade: Kitchener, mortero de Cádiz, cañón turco, Royal Naval Division, Guards Memorial y Mountbatten.

Local: frente hacia -Y, salvo las dos piezas de artillería, que miran a +X. Sin derechos vigentes: Kitchener (Tweed, † 1933), el mortero y las cureñas
(Royal Carriage Department) y la fuente (Lutyens, † 1944). Del Guards Memorial es libre la arquitectura (Bradshaw, † 1943); los bronces de Ledward
(† 1960) y el Mountbatten de Belsky († 2000) tienen derechos: figuras neutras de diseño propio y planchas lisas.
Medido: huellas de Overture; alturas de LiDAR donde las hay. Fuentes y estimaciones, en docs/etapa-1/referencias.md.
"""
import math
import random

from mathutils import Matrix

from mesh import Mesh
from monuments import boots, face, frustum, soldier, text, tunic
from parts import GRANITE, STONE
from sculpt import Clay
from statues import BRONZE, head

ALL = ("kitchener", "cadiz", "turkish", "naval", "guards", "mountbatten")
DARK, IRON, WATER = "bronce_negro", "negro", "agua_estanque"
ring = lambda l, w: [(-l / 2, -w / 2), (l / 2, -w / 2), (l / 2, w / 2), (-l / 2, w / 2)]  # noqa: E731


def slab(m, l, w, z0, z1, mat=STONE):
    m.box(-l / 2, l / 2, -w / 2, w / 2, z0, z1, mat, "d")


def turned(m, part, a):
    m.add(part, Matrix.Rotation(a, 4, "Z"))


def posts(m, l, w, nx, ny):
    """Postes de hierro con dos cadenas."""
    points = [(-l / 2 + l * i / nx, -w / 2) for i in range(nx)] + [(l / 2, -w / 2 + w * i / ny) for i in range(ny)]
    points += [(-x, -y) for x, y in points]
    for i, (x, y) in enumerate(points):
        m.box(x - .045, x + .045, y - .045, y + .045, -.1, 1.02, IRON, "d")
        u, v = points[(i + 1) % len(points)]
        for z in (.88, .48):
            m.tube([(x + (u - x) * t, y + (v - y) * t, z - .5 * t * (1 - t)) for t in (0, .25, .5, .75, 1)], .014, IRON, 4)


# ---------------------------------------------------------------- Kitchener
def hair(c):
    """Pelo corto con la raya al medio."""
    for q in (-1, 1):
        c.ball((q * .024, .024, .066), (.07, .1, .07), .003)
    c.ball((0, .05, .045), (.09, .085, .08), .01)


def kitchener():
    """De campaña, descubierto, en un pedestal bajo ante una pantalla de piedra pegada al muro del jardín del n.º 10."""
    m, z = Mesh(), 1.12
    slab(m, 3.5, 2.9, -.1, .16)
    slab(m, 3.0, 2.6, .16, .32)
    m.box(-1.5, 1.5, .95, 1.4, .32, 2.86, STONE, "d")
    m.sweep([(0, 2.62), (.04, 2.68), (.1, 2.76), (.1, 2.9), (0, 3.0), (-.1, 3.04)], [(-1.5, .95), (1.5, .95), (1.5, 1.4), (-1.5, 1.4)], STONE, closed=True)
    m.box(-1.42, 1.42, 1.03, 1.32, 2.9, 3.04, STONE, "d")
    for q in (-1, 1):  # pilastras de la pantalla
        m.box(q * 1.27 - .17, q * 1.27 + .17, .88, .95, .32, 2.62, STONE, "db")
    m.sweep([(.1, .32), (.1, .42), (.04, .48), (0, .54), (0, z - .1), (.04, z - .06), (.04, z)], ring(1.42, 1.3), STONE, closed=True)
    slab(m, 1.42, 1.3, z - .1, z)
    text(m, "KITCHENER", 0, -.65, .8, .13, GRANITE)
    text(m, "1850 - 1916", 0, -.65, .64, .08, GRANITE, serif=False)
    c = Clay((-.46, -.36, -.02), (.46, .32, 1.75), .0142)
    for s in (-1, 1):  # calzón y botas altas
        c.limb([(s * .085, 0, .95), (s * .125, -.01, .74), (s * .118, -.03 - .02 * s, .5)], (.1, .11, .072), .02)
        c.limb([(s * .118, -.03 - .02 * s, .52), (s * .125, .0 - .02 * s, .36), (s * .13, .03 - .03 * s, .1)], (.076, .078, .054), .012)
        c.limb([(s * .12 + .078 * math.cos(a), -.028 - .02 * s + .08 * math.sin(a), .49 + .015 * math.sin(a)) for a in (math.pi * i / 6 for i in range(13))], (.014,) * 13, .002)  # vuelta de la bota
        c.limb([(s * .13, .035 - .03 * s, .05), (s * .155, -.07 - .03 * s, .05), (s * .18, -.16 - .03 * s, .035)], (.05, .052, .04), .02)
    c.ball((0, 0, 1.36), (.2, .13, .19), .03)
    c.limb([(.066 * math.cos(a), .012 + .062 * math.sin(a), 1.555 - .012 * math.sin(a)) for a in (math.pi * i / 6 for i in range(13))], (.022,) * 13, .004)  # cuello
    c.limb([(-.17, .01, 1.475), (0, .015, 1.52), (.17, .01, 1.475)], (.07, .08, .07), .04)
    c.cloth((0, 0, 1.36), (0, 0, 1.06), .19, .166, .74, 5, .004, .03)
    c.cloth((0, 0, 1.1), (0, .012, .76), .17, .262, .74, 8, .016, .008)
    c.limb([(.176 * math.cos(a), .128 * math.sin(a), 1.09) for a in (2 * math.pi * i / 20 for i in range(21))], (.026,) * 21, .002)
    front = lambda x, h: next(c.low[1] + j * c.h for j in range(c.d.shape[1]) if c.d[round((x - c.low[0]) / c.h), j, round((h - c.low[2]) / c.h)] < 0)  # noqa: E731
    for q in (-1, 1):
        c.box((q * .165, .01, 1.525), (.045, .03, .012), .004, .008)  # hombreras
        for x, h, w, l in ((.092, 1.33, .05, .052), (.125, .915, .062, .07)):  # bolsillos con su cartera
            y = front(q * x, h)
            c.box((q * x, y + .004, h), (w, .024, l), .002, .006)
            c.box((q * x, y - .008, h + l * .72), (w + .008, .024, .02), .001, .005)
        c.limb([(q * .065, front(q * .05, 1.5) + .004, 1.53), (q * .012, front(q * .012, 1.4) - .002, 1.4)], (.03, .018), .004)
    belt = [(-.13 + .27 * t, 1.47 - .37 * t) for t in (i / 8 for i in range(9))]
    c.limb([(x, front(x, h) - .004, h) for x, h in belt], (.021,) * 9, .001)
    for h in (1.38, 1.29, 1.2, 1.02):
        c.ball((0, front(0, h) - .004, h), (.016, .012, .016), .001)
    c.limb([(-.215, .01, 1.465), (-.285, .035, 1.2), (-.262, -.06, .98)], (.072, .06, .041), .02)
    c.ball((-.262, -.085, .915), (.034, .042, .055), .014)
    c.limb([(-.262, -.1, .9), (-.265, -.135, .8), (-.25, -.13, .72)], (.022, .026, .014), .008)  # guantes
    c.limb([(.215, .01, 1.465), (.345, .05, 1.23), (.24, -.07, 1.06)], (.072, .06, .041), .02)
    c.ball((.205, -.1, 1.045), (.045, .034, .036), .012)
    c.limb([(.235, .0, 1.05), (.25, .06, .8), (.29, .2, .22)], (.015, .017, .014), .004)  # sable
    c.limb([(.225, -.02, 1.1), (.23, -.07, 1.13), (.235, -.05, 1.05)], (.012, .012, .012), .004)
    c.rough(.002)
    c.into(m, BRONZE, 1.55, (0, 0, z), .05)
    head(m, (0, -.03, z + 1.7 * 1.55), 1.55, -.18, "calvo", "bigote", crown=hair, thin=.1)
    return m


# ---------------------------------------------------------------- mortero de Cádiz
def rock(m, l, w, z0, z1, mat):
    """Lecho de lajas: hiladas irregulares sobre un macizo."""
    slab(m, l - .12, w - .12, z0, z1 - .02, mat)
    r, n = random.Random(12), 9
    for i in range(n):
        a, b = z0 + (z1 - z0) * i / n, z0 + (z1 - z0) * (i + 1) / n
        for side, span, out in ((0, l, w / 2), (1, w, l / 2), (2, l, w / 2), (3, w, l / 2)):
            t = -span / 2
            while t < span / 2 - .05:
                u = min(span / 2, t + r.uniform(.12, .4))
                d = r.uniform(-.045, .02)
                part = Mesh()
                part.box(t, u, -out - d, -out + .14, a + .004, b - r.uniform(0, .03), mat, "b")
                turned(m, part, side * math.pi / 2)
                t = u


def monster(c):
    """Bestia alada echada, con la cabeza alta y las fauces abiertas; mira a +X."""
    c.ball((-.45, 0, .42), (.5, .4, .4), .1)
    c.ball((.25, 0, .42), (.42, .36, .38), .15)
    neck = [(.42, 0, .5), (.66, 0, .82), (.72, 0, 1.12), (.74, 0, 1.3)]
    c.limb(neck, (.33, .25, .2, .19), .08)
    for i in range(9):  # anillos de la garganta
        t = i / 8
        x, z = .72 + .25 * math.sin(math.pi * t) * .5 + .02, .38 + .8 * t
        c.limb([(x - .04, -.17 + .05 * t, z), (x + .07 - .05 * t, 0, z - .03), (x - .04, .17 - .05 * t, z)], (.045, .055, .045), .012)
    c.ball((.78, 0, 1.4), (.24, .2, .19), .05)
    c.limb([(.85, 0, 1.47), (1.08, 0, 1.55), (1.25, 0, 1.6)], (.15, .12, .085), .04)  # hocico
    c.ball((1.29, 0, 1.64), (.06, .08, .055), .02)
    c.limb([(.82, 0, 1.26), (1.02, 0, 1.16), (1.16, 0, 1.17)], (.12, .09, .065), .04)  # mandíbula
    c.carve((1.1, 0, 1.36), (.2, .1, .085), .02)
    c.limb([(.92, 0, 1.3), (1.08, 0, 1.3), (1.2, 0, 1.36)], (.045, .04, .018), .015)  # lengua
    for q in (-1, 1):
        for i in range(5):  # dientes
            x = 1.0 + .055 * i
            c.limb([(x, q * .075, 1.47 + .02 * i), (x + .01, q * .07, 1.4 + .02 * i)], (.017, .006), .004)
            c.limb([(x, q * .065, 1.22), (x + .01, q * .06, 1.29)], (.015, .006), .004)
        c.ball((.93, q * .13, 1.53), (.045, .035, .035), .01)
        c.limb([(.84, q * .12, 1.6), (.98, q * .13, 1.6)], (.035, .025), .015)
        c.limb([(.7, q * .15, 1.52), (.56, q * .24, 1.66), (.42, q * .27, 1.78)], (.065, .05, .012), .02)  # oreja
        for i in range(6):  # barba y melena
            c.limb([(.72 - .02 * i, q * (.14 + .02 * (i % 2)), 1.32 - .05 * i), (.62 - .03 * i, q * (.23 + .02 * (i % 2)), 1.2 - .07 * i)], (.05, .012), .015)
        c.limb([(.2, q * .33, .5), (.5, q * .45, .3), (.72, q * .38, .14)], (.2, .15, .1), .05)  # brazo
        c.limb([(.72, q * .38, .12), (1.02, q * .35, .1)], (.1, .1), .03)
        for k in (-1, 0, 1):
            c.limb([(1.0, q * .35 + k * .07, .13), (1.16, q * .35 + k * .085, .11), (1.24, q * .35 + k * .09, .03)], (.05, .042, .01), .01)
        c.ball((-.55, q * .4, .4), (.33, .17, .34), .05)  # muslo
        c.limb([(-.35, q * .46, .2), (-.05, q * .5, .08)], (.11, .08), .03)
        for k in (-1, 0, 1):
            c.limb([(-.08, q * .5 + k * .05, .1), (.08, q * .5 + k * .06, .03)], (.038, .01), .008)
        root, tip = (.05, q * .3, .8), (-.55, q * .62, 1.62)
        c.limb([root, (-.02, q * .5, 1.3), (-.18, q * .56, 1.6), tip], (.1, .075, .05, .02), .03)  # ala
        ends = [tip, (-.72, q * .62, 1.38), (-.78, q * .6, 1.12), (-.7, q * .5, .86)]
        for a, b in zip(ends, ends[1:]):
            for t in (0, .33, .67):
                e = [u + (v - u) * t for u, v in zip(a, b)]
                e = (e[0] + .12 * math.sin(math.pi * t), e[1], e[2])
                c.limb([(-.04, q * .5, 1.2), ((e[0] - .04) / 2, q * .57, (e[2] + 1.2) / 2 + .03), e], (.035, .05, .022), .03)
        for r_, h in ((.32, .3), (.26, .62), (.2, .95)):  # colas escamadas, enroscadas hasta el fogón
            c.limb([(-.95 + r_ * math.cos(a) * .5, q * (.22 + r_ * .45 * math.sin(a)), h + .05 * a) for a in (math.pi * k / 5 - 1.6 for k in range(11))], (.085,) * 11, .012)
        for i in range(26):  # escamas
            a = 2.4 * i
            c.ball((-.55 + .3 * math.cos(a) * math.sqrt(i / 26), q * .545, .4 + .31 * math.sin(a) * math.sqrt(i / 26)), (.05, .03, .045), .004)


def cadiz():
    m, z = Mesh(), 1.14
    slab(m, 3.6, 2.2, -.1, .24, STONE)
    rock(m, 2.79, 1.37, .24, z, DARK)
    side = Mesh()
    side.box(-.95, .95, -.76, -.62, .42, 1.0, DARK, "b")
    for i, words in enumerate(("DEVICTIS A WELLINGTON DUCE", "PROPE SALAMANCAM GALLIS", "SOLUTAQUE EXINDE GADIUM OBSIDIONE")):
        text(side, words, 0, -.76, .83 - .15 * i, .07, BRONZE, serif=False, narrow=.62)
    turned(m, side, math.pi)
    other = Mesh()
    other.box(-.95, .95, -.76, -.62, .42, 1.0, DARK, "b")
    for i, words in enumerate(("TO COMMEMORATE", "THE RAISING OF THE SIEGE OF CADIZ", "IN CONSEQUENCE OF THE GLORIOUS VICTORY", "OBTAINED BY THE DUKE OF WELLINGTON")):
        text(other, words, 0, -.76, .87 - .125 * i, .062, BRONZE, serif=False, narrow=.66)
    m.add(other)
    c = Clay((-.6, -.2, -.42), (.6, .2, .55), .019)  # plumas del Príncipe de Gales
    for x, h in ((0, .46), (-.24, .3), (.24, .3)):
        c.limb([(x * .3, 0, -.05), (x * .8, -.02, h * .55), (x * 1.05, -.05, h)], (.05, .1, .09), .02)
        c.limb([(x * 1.05, -.05, h), (x * 1.2, -.14, h - .03), (x * 1.22, -.15, h - .13)], (.09, .06, .03), .02)
        for t in (.25, .45, .65, .85):
            for q in (-1, 1):
                c.limb([(x * (.3 + .75 * t), -.05, h * t), (x * (.3 + .75 * t) + q * .1, -.06, h * t + .05)], (.022, .012), .006)
    c.box((0, 0, -.1), (.17, .07, .045), .01, .02)
    for q in (-1, 1):
        c.limb([(q * .1, -.02, -.18), (q * .3, -.06, -.22), (q * .42, -.03, -.08)], (.05, .055, .04), .01)
    front = Mesh()
    c.into(front, DARK, 1, (0, -1.42, .72), .3)
    turned(m, front, math.pi / 2)
    c = Clay((-1.4, -.78, -.03), (1.42, .78, 1.92), .024)
    monster(c)
    c.rough(.004)
    c.into(m, DARK, .95, (0, 0, z), .22)
    gun = Mesh()
    gun.lathe([(0, -.05), (.2, -.03), (.3, .06), (.33, .2), (.33, .55), (.35, .57), (.35, .64), (.31, .67), (.31, 1.1), (.29, 1.13), (.29, 1.62), (.35, 1.65), (.35, 1.78), (.27, 1.79), (.27, 1.84), (0, 1.86)], (0, 0), DARK, 26)
    gun.lathe([(.265, 1.845), (.25, 1.87), (0, 1.875)], (0, 0), "verdin", 26)
    m.add(gun, Matrix.Translation((-.62, 0, 1.4)) @ Matrix.Rotation(.52, 4, "Y"))
    posts(m, 4.4, 3.12, 4, 3)
    return m


# ---------------------------------------------------------------- cañón turco
def wheel(r, y):
    w = Mesh()
    n = 28
    tyre = [(r * math.cos(2 * math.pi * i / n), y, r * math.sin(2 * math.pi * i / n)) for i in range(n + 1)]
    for off in (-.045, .045):
        w.tube([(x, y + off, z) for x, _, z in tyre], .055, DARK, 6)
    w.tube([(x * .93, y, z * .93) for x, _, z in tyre], .05, DARK, 6)
    for i in range(12):
        a = 2 * math.pi * i / 12
        w.tube([(.1 * math.cos(a), y, .1 * math.sin(a)), (r * .93 * math.cos(a), y, r * .93 * math.sin(a))], .034, DARK, 6)
    w.tube([(0, y - .17, 0), (0, y + .17, 0)], .13, DARK, 12)
    w.tube([(0, y - .22, 0), (0, y + .22, 0)], .07, DARK, 10)
    return w


def turkish():
    """Cañón otomano de 1524 sobre la cureña inglesa de 1802, con un cocodrilo en la gualdera."""
    m, axle, r = Mesh(), 1.0, .72
    slab(m, 5.2, 2.7, -.1, .28, STONE)
    for y in (-.66, .66):
        m.add(wheel(r, y), Matrix.Translation((.55, 0, axle)))
    m.tube([(.55, -.8, axle), (.55, .8, axle)], .07, DARK, 8)
    m.box(.42, .68, -.5, .5, axle - .12, axle + .12, DARK)
    for q in (-1, 1):  # gualderas, del eje a la contera
        path = [(1.0, axle + .22, .3), (.55, axle + .3, .34), (-.3, axle + .1, .36), (-1.2, .8, .3), (-2.15, .42, .2)]
        rows = [[(x, q * y, z + dz) for x, z, dz in ((x, z, d * h) for (x, z, h) in path)] for y, d in ((.24, -.5), (.24, .5), (.36, .5), (.36, -.5), (.24, -.5))]
        m.grid(rows, DARK, smooth=False, flip=q < 0)
        for x, z, h in (path[0], path[-1]):
            m.box(x - .02, x + .02, min(q * .24, q * .36), max(q * .24, q * .36), z - h / 2, z + h / 2, DARK)
    barrel = Mesh()  # dieciséis caras, molduras y boca acampanada
    barrel.lathe([(0, -.32), (.06, -.31), (.09, -.25), (.06, -.18), (.1, -.13), (.24, -.08), (.27, 0), (.27, .1), (.24, .13), (.235, 1.0), (.26, 1.02), (.26, 1.1), (.22, 1.13),
                  (.205, 2.3), (.225, 2.32), (.225, 2.39), (.19, 2.42), (.17, 3.7), (.2, 3.74), (.215, 3.86), (.215, 3.95), (.12, 3.955), (.11, 3.6), (0, 3.59)], (0, 0), BRONZE, 16)
    m.add(barrel, Matrix.Translation((-1.35, 0, 1.36)) @ Matrix.Rotation(math.pi / 2 - .07, 4, "Y"))
    m.tube([(.45, -.34, 1.48), (.45, .34, 1.48)], .075, BRONZE, 10)  # muñones
    c = Clay((-1.15, -.36, -.1), (1.2, .36, .42), .02)
    c.limb([(-.95, .08, .05), (-.55, -.04, .1), (.0, 0, .14), (.45, 0, .13)], (.03, .085, .14, .12), .03)
    c.limb([(.45, 0, .14), (.72, 0, .14), (1.08, 0, .09)], (.11, .09, .05), .03)
    for q in (-1, 1):
        c.ball((.58, q * .065, .22), (.035, .03, .03), .01)
        for x, d in ((.3, .12), (-.3, -.1)):
            c.limb([(x, q * .1, .12), (x + d * .4, q * .25, .1), (x + d, q * .27, .0)], (.055, .045, .035), .02)
    for i in range(17):
        x = -.85 + .08 * i
        for q in (-1, 1):
            c.limb([(x, q * .035, .12 + .13 * math.sin(math.pi * (i + 2) / 20)), (x - .03, q * .04, .19 + .13 * math.sin(math.pi * (i + 2) / 20))], (.026, .008), .008)
    croc = Mesh()
    c.into(croc, DARK, .82, (0, 0, 0), .25)
    m.add(croc, Matrix.Translation((-1.45, 0, .82)) @ Matrix.Rotation(-.4, 4, "Y"))
    m.box(-2.3, -1.95, -.22, .22, .28, .5, DARK, "d")
    m.box(-1.75, -1.2, -.24, .24, .55, .74, DARK)
    return m


# ---------------------------------------------------------------- Royal Naval Division
def naval():
    """Fuente de Lutyens en la esquina de la terraza: pila baja, pedestal, taza circular y obelisco."""
    m, z = Mesh(), 1.25
    l = 5.2
    slab(m, l, l, -.2, z - .14)
    m.sweep([(.0, z - .22), (.06, z - .18), (.06, z)], ring(l, l), STONE, closed=True)
    m.box(-l / 2 - .06, l / 2 + .06, -l / 2 - .06, l / 2 + .06, z - .1, z, STONE, "d")
    for a in (0, -math.pi / 2):  # balaustrada en los dos bordes que dan a la explanada
        side, y = Mesh(), -l / 2 + .2
        side.box(-l / 2, l / 2, y - .17, y + .17, z, z + .16, STONE, "d")
        side.box(-l / 2, l / 2, y - .19, y + .19, z + .8, z + .96, STONE)
        for x in (-l / 2 + .2, l / 2 - .2, 0):
            side.box(x - .24, x + .24, y - .22, y + .22, z, z + 1.02, STONE, "d")
        for i in range(12):
            x = (-2.05 + .33 * i) if i < 6 else (.4 + .33 * (i - 6))
            side.lathe([(.07, z + .16), (.1, z + .34), (.045, z + .6), (.07, z + .8)], (x, y), STONE, 7)
        turned(m, side, a)
    m.lathe([(1.95, z), (1.95, z + .16), (1.88, z + .2), (1.95, z + .3), (1.92, z + .42), (1.72, z + .42), (1.7, z + .26), (0, z + .26)], (.35, .35), STONE, 40, True)
    m.lathe([(1.71, z + .34), (0, z + .34)], (.35, .35), WATER, 40)
    top = Mesh()
    for w, a, b in ((1.5, z + .26, z + .5), (1.24, z + .5, z + 1.25), (1.4, z + 1.25, z + 1.36)):
        slab(top, w, w, a, b)
    top.lathe([(.55, z + 1.36), (.75, z + 1.42), (1.15, z + 1.6), (1.4, z + 1.84), (1.5, z + 2.02), (1.5, z + 2.12), (1.36, z + 2.12), (1.25, z + 1.9), (0, z + 1.84)], (0, 0), STONE, 40, True)
    top.lathe([(1.34, z + 2.04), (0, z + 2.04)], (0, 0), WATER, 40)
    slab(top, .96, .96, z + 1.85, z + 2.62)
    top.sweep([(0, z + 2.55), (.05, z + 2.6), (.05, z + 2.7), (0, z + 2.76)], ring(.96, .96), STONE, closed=True)
    frustum(top, .84, .84, z + 2.62, .56, .56, z + 5.7)
    frustum(top, .56, .56, z + 5.7, .02, .02, z + 6.05)
    for i in range(4):
        side = Mesh()
        c = Clay((-.2, -.2, -.2), (.2, .12, .2), .016)  # cabeza de león
        for k in range(12):
            a = 2 * math.pi * k / 12
            c.limb([(.08 * math.cos(a), 0, .08 * math.sin(a)), (.16 * math.cos(a), .03, .16 * math.sin(a))], (.045, .02), .01)
        c.ball((0, -.04, .01), (.09, .08, .09), .02)
        c.limb([(0, -.08, .0), (0, -.14, -.03)], (.05, .04), .02)
        c.carve((0, -.17, -.07), (.03, .04, .02), .006)
        c.into(side, STONE, 1, (0, -.5, z + 2.36), .4)
        side.tube([(0, -.64, z + 2.29), (0, -.8, z + 2.2), (0, -.88, z + 2.04)], .013, WATER, 5)
        c = Clay((-.24, -.08, -.32), (.24, .06, .32), .018)  # escudo con ancla, en lugar de las insignias
        c.ball((0, 0, 0), (.21, .035, .28), 0)
        c.limb([(0, -.035, -.14), (0, -.035, .15)], (.02, .02), .004)
        c.limb([(-.09, -.03, .08), (.09, -.03, .08)], (.016, .016), .004)
        c.limb([(-.12, -.025, -.06), (-.07, -.035, -.14), (0, -.035, -.17), (.07, -.035, -.14), (.12, -.025, -.06)], (.012, .02, .024, .02, .012), .004)
        c.into(side, STONE, .85, (0, -.375, z + 3.3), .4)
        turned(top, side, i * math.pi / 2)
    m.add(top, Matrix.Translation((.35, .35, 0)))
    return m


# ---------------------------------------------------------------- Guards Memorial
def guardsman():
    """Soldado de 1918 en descanso con el fusil, de diseño propio: no copia las figuras de Ledward."""
    c = Clay((-.5, -.42, -.02), (.5, .36, 2.05), .0225)
    boots(c, [((s * .09, 0, .92), (s * .13, -.02, .5), (s * .16, .03, .1), (s * .21, -.16, .04)) for s in (-1, 1)], .03)
    tunic(c, .8, 1.1, .235)
    for q in (-1, 1):
        c.limb([(q * .12, -.13, 1.46), (q * .08, -.17, 1.12)], (.02, .02), .005)
        c.box((q * .11, -.17, 1.03), (.065, .035, .05), .008, .012)
    c.limb([(-.22, .01, 1.47), (-.3, .03, 1.2), (-.26, -.17, 1.05)], (.076, .062, .044), .025)
    c.limb([(.22, .01, 1.47), (.29, .03, 1.18), (.26, -.03, .93)], (.076, .062, .044), .025)
    c.limb([(-.27, -.21, .03), (-.27, -.2, .55), (-.27, -.2, 1.02)], (.035, .03, .026), .006)  # fusil
    c.limb([(-.27, -.2, 1.0), (-.27, -.19, 1.24)], (.014, .012), .004)
    face(c, 0, -.02, 1.7)
    c.ball((0, .0, 1.82), (.125, .14, .07), .006)
    c.ball((0, .0, 1.79), (.19, .205, .018), .008)
    return c


def guards():
    """Cenotafio de los Guardias: huella de Overture, cornisa a 5,6 m del LiDAR y remate a 9,3 m, de la proporción de una foto."""
    m = Mesh()
    slab(m, 14.0, 11.4, -.1, .1)
    slab(m, 9.6, 7.7, .1, 1.12)
    for q in (-1, 1):
        for y in (-1, 1):
            m.box(min(q * 3.75, q * 5.65), max(q * 3.75, q * 5.65), min(y * 3.02, y * 4.45), max(y * 3.02, y * 4.45), .1, 1.3, STONE, "d")
    m.sweep([(.0, 1.12), (0, 1.55), (-.12, 1.7), (-.12, 1.9), (-.28, 2.12), (-.3, 2.15)], ring(7.0, 5.4), STONE, closed=True)
    slab(m, 6.4, 4.8, 1.12, 2.2)
    slab(m, 4.7, 3.2, 2.2, 4.62)
    for x in (-1, 1):
        for y in (-1, 1):  # machones de esquina
            m.box(min(x * 1.75, x * 2.45), max(x * 1.75, x * 2.45), min(y * 1.05, y * 1.7), max(y * 1.05, y * 1.7), 2.2, 4.62, STONE, "d")
    m.sweep([(.0, 4.5), (.06, 4.56), (.06, 4.66), (.24, 4.74), (.24, 5.02), (0, 5.02)], ring(4.9, 3.4), STONE, closed=True)
    for l, w, a, b in ((5.3, 3.8, 4.75, 5.02), (4.75, 3.3, 5.02, 5.3), (4.2, 2.85, 5.3, 5.58)):
        slab(m, l, w, a, b)
    frustum(m, 3.7, 2.5, 5.58, 2.7, 1.8, 9.2)
    frustum(m, 2.7, 1.8, 9.2, 2.56, 1.66, 9.3)
    plate = Mesh()
    plate.box(-1.3, 1.3, -1.68, -1.58, 2.95, 4.35, BRONZE, "b")
    plate.box(-1.22, 1.22, -1.695, -1.6, 3.03, 4.27, DARK, "b")
    turned(m, plate, math.pi)
    for q in (-1, 1):
        plate = Mesh()
        plate.box(-.72, .72, -2.44, -2.34, 2.95, 4.35, BRONZE, "b")
        plate.box(-.64, .64, -2.455, -2.35, 3.03, 4.27, DARK, "b")
        turned(m, plate, q * math.pi / 2)
    c = guardsman()
    c.rough(.003)
    one = Mesh()
    c.into(one, BRONZE, 2.21 / 1.9, (0, 0, 0), .35)
    for i in range(5):
        m.add(one, Matrix.Translation((-1.92 + .96 * i, -2.02, 2.2)))
        c_x = -1.92 + .96 * i
        m.box(c_x - .3, c_x + .3, -2.78, -2.6, 1.3, 1.86, STONE, "b")  # sillar de la insignia
    # inscripción de Kipling († 1936), al frente; el paño se inclina con el obelisco
    lines = ("TO THE GLORY OF GOD", "AND IN THE MEMORY OF THE", "OFFICERS WARRANT OFFICERS", "NON COMMISSIONED OFFICERS &", "GUARDSMEN OF HIS MAJESTY'S", "REGIMENTS OF FOOT GUARDS", "WHO GAVE THEIR LIVES FOR THEIR",
             "KING AND COUNTRY DURING THE", "GREAT WAR 1914-1918")
    slope = math.atan2(.35, 3.62)
    front = Mesh()
    for i, words in enumerate(lines):
        text(front, words, 0, 0, 2.65 - .24 * i, .13, GRANITE, serif=False, narrow=.82)
    for x0, x1, z0, z1 in ((-.05, .05, 2.95, 3.4), (-.17, .17, 3.17, 3.27)):
        front.box(x0, x1, -.02, .02, z0, z1, STONE)
    for x in (-1, 1):
        for h in (3.08, 3.2, 3.32):
            front.box(min(x * .28, x * 1.15), max(x * .28, x * 1.15), -.006, .02, h - .015, h + .015, GRANITE)
    lean = Matrix.Translation((0, -1.25, 5.58)) @ Matrix.Rotation(-slope, 4, "X")
    m.add(front, lean)
    back = Mesh()
    for x0, x1, z0, z1 in ((-.05, .05, 2.95, 3.4), (-.17, .17, 3.17, 3.27)):
        back.box(x0, x1, -.02, .02, z0, z1, STONE)
    m.add(back, Matrix.Rotation(math.pi, 4, "Z") @ lean)
    wall = Mesh()
    text(wall, "THIS MONUMENT", 0, 0, .42, .11, GRANITE, serif=False, narrow=.85)
    text(wall, "WAS ERECTED BY THEIR FRIENDS AND COMRADES", 0, 0, .2, .11, GRANITE, serif=False, narrow=.85)
    m.add(wall, lean)
    return m


# ---------------------------------------------------------------- Mountbatten
def mountbatten():
    m, z = Mesh(), .72
    for i in range(4):
        slab(m, 5.0 - .7 * i, 5.0 - .7 * i, -.1 if not i else .18 * i, .18 * (i + 1))
    m.sweep([(.12, z), (.12, z + .16), (.04, z + .24), (0, z + .3), (0, 2.3), (.06, 2.36), (.06, 2.5)], ring(1.6, 1.5), STONE, closed=True)
    slab(m, 1.6, 1.5, 2.3, 2.5)
    text(m, "THE EARL MOUNTBATTEN", 0, -.75, 1.85, .085, GRANITE, narrow=.8)
    text(m, "OF BURMA", 0, -.75, 1.65, .085, GRANITE, narrow=.8)
    text(m, "1900 - 1979", 0, -.75, 1.45, .085, GRANITE, narrow=.8)
    soldier().into(m, BRONZE, 2.7 / 1.9, (0, 0, 2.5), .5)
    return m
