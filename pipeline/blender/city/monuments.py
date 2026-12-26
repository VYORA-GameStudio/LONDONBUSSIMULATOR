"""Monumentos de Whitehall. Local: X a lo largo, frente hacia -Y, Z=0 en el suelo.

Medidas publicadas: Cenotafio, 35 pies de alto y unos 15 x 9 en la base; Mujeres de la II Guerra Mundial, 6,7 x 4,9 x 1,8 m;
Slim, unos 3 m. Del Cenotafio (Lutyens, 1920) y de Haig (Hardiman, 1937), ya sin derechos, el resto de proporciones sale de
fotografías. De las esculturas recientes solo se toman el sitio, el tamaño y el nombre.
"""
import math

from mathutils import Matrix

from mesh import Mesh
from parts import GRANITE, STONE
from sculpt import Clay

BRONZE, DARK_BRONZE, GOLD = "bronce", "bronce_negro", "dorado"
BLUE, RED, WHITE, SKY = "bandera_azul", "bandera_roja", "bandera_blanca", "bandera_celeste"

O = [(.5, 0), (.2, .08), (0, .3), (0, .7), (.2, .92), (.5, 1), (.8, .92), (1, .7), (1, .3), (.8, .08), (.5, 0)]
LETTERS = {
    "A": [[(0, 0), (.5, 1), (1, 0)], [(.2, .36), (.8, .36)]], "B": [[(0, 0), (0, 1), (.65, 1), (.85, .88), (.85, .65), (.65, .53), (0, .53)], [(.65, .53), (.95, .4), (.95, .14), (.7, 0), (0, 0)]],
    "C": [[(1, .84), (.75, 1), (.4, 1), (.1, .82), (0, .5), (.1, .18), (.4, 0), (.75, 0), (1, .16)]], "D": [[(0, 0), (0, 1), (.55, 1), (.9, .82), (1, .5), (.9, .18), (.55, 0), (0, 0)]],
    "E": [[(.85, 1), (0, 1), (0, 0), (.85, 0)], [(0, .52), (.7, .52)]], "F": [[(.85, 1), (0, 1), (0, 0)], [(0, .52), (.7, .52)]],
    "G": [[(1, .84), (.75, 1), (.4, 1), (.1, .82), (0, .5), (.1, .18), (.4, 0), (.75, 0), (1, .14), (1, .45), (.65, .45)]], "H": [[(0, 0), (0, 1)], [(1, 0), (1, 1)], [(0, .52), (1, .52)]],
    "I": [[(.5, 0), (.5, 1)]], "K": [[(0, 0), (0, 1)], [(.9, 1), (0, .42)], [(.3, .6), (1, 0)]], "L": [[(0, 1), (0, 0), (.85, 0)]], "M": [[(0, 0), (.12, 1), (.5, .2), (.88, 1), (1, 0)]],
    "N": [[(0, 0), (0, 1), (1, 0), (1, 1)]], "O": [O], "P": [[(0, 0), (0, 1), (.65, 1), (.88, .87), (.88, .6), (.65, .47), (0, .47)]], "Q": [O, [(.6, .28), (1, -.06)]], "R": [[(0, 0), (0, 1), (.65, 1), (.88, .87), (.88, .62), (.65, .49), (0, .49)], [(.5, .49), (1, 0)]],
    "S": [[(.92, .85), (.7, 1), (.3, 1), (.06, .86), (.06, .66), (.3, .54), (.7, .47), (.95, .34), (.95, .14), (.7, 0), (.28, 0), (.02, .15)]], "T": [[(0, 1), (1, 1)], [(.5, 1), (.5, 0)]],
    "U": [[(0, 1), (0, .25), (.2, 0), (.8, 0), (1, .25), (1, 1)]], "V": [[(0, 1), (.5, 0), (1, 1)]], "W": [[(0, 1), (.25, 0), (.5, .85), (.75, 0), (1, 1)]],
    "J": [[(.8, 1), (.8, .22), (.6, 0), (.25, 0), (0, .2)]], "Z": [[(0, 1), (1, 1), (0, 0), (1, 0)]], "-": [[(.1, .45), (.9, .45)]], "'": [[(.5, 1), (.4, .76)]],
    "&": [[(1, 0), (.25, .72), (.25, .9), (.42, 1), (.6, .9), (.58, .7), (.08, .36), (.08, .14), (.3, 0), (.6, 0), (1, .4)]],
    "0": [O], "1": [[(.2, .8), (.5, 1), (.5, 0)]], "2": [[(.05, .8), (.25, 1), (.7, 1), (.92, .82), (.88, .6), (0, 0), (.95, 0)]], "3": [[(.05, .9), (.3, 1), (.7, 1), (.9, .8), (.7, .55), (.4, .55)], [(.7, .55), (.95, .28), (.7, 0), (.3, 0), (.02, .14)]],
    "4": [[(.72, 0), (.72, 1), (0, .3), (1, .3)]], "5": [[(.88, 1), (.15, 1), (.08, .55), (.6, .6), (.95, .35), (.7, 0), (.25, 0), (.02, .12)]], "6": [[(.85, .95), (.4, .85), (.06, .4), (.2, .05), (.55, 0), (.92, .2), (.8, .52), (.4, .55), (.08, .3)]],
    "7": [[(0, 1), (1, 1), (.35, 0)]], "8": [[(.5, .54), (.12, .74), (.25, .97), (.5, 1), (.78, .95), (.88, .74), (.5, .54), (.04, .3), (.2, .04), (.5, 0), (.82, .04), (.96, .3), (.5, .54)]], "9": [[(.15, .05), (.6, .15), (.94, .6), (.8, .95), (.45, 1), (.08, .8), (.2, .48), (.6, .45), (.92, .7)]],
    "X": [[(0, 0), (1, 1)], [(0, 1), (1, 0)]], "Y": [[(0, 1), (.5, .45), (1, 1)], [(.5, .45), (.5, 0)]],
}
WIDTH = {"I": .22, "M": .95, "W": 1.05, "O": .85, "G": .82, "C": .78, "E": .55, "F": .55, "L": .55, "S": .58, "R": .62, "P": .6, "Q": .85, "B": .6, " ": .4, "J": .45, "-": .45, "'": .2, "1": .4, **{c: .6 for c in "02345678"}, "9": .6}


def text(m, words, x, y, z, height, mat, thick=.09, out=.004, serif=True, narrow=1.0):
    """Línea centrada en `x`, con base en `z`, sobre un plano que mira a -Y."""
    gap = height * .26 * narrow
    widths = [height * narrow * WIDTH.get(c, .72) for c in words]
    at = x - (sum(widths) + gap * (len(words) - 1)) / 2
    t, step = height * thick / 2, 0
    for c, w in zip(words, widths):
        for stroke in LETTERS.get(c, ()):
            points = [(at + u * w, z + v * height) for u, v in stroke]
            for a, b in zip(points, points[1:]):
                step = (step + 1) % 7
                lift = out + step * .0005  # los trazos se solapan: cada uno en su plano
                dx, dz = b[0] - a[0], b[1] - a[1]
                n = math.hypot(dx, dz)
                ex, ez, nx, nz = dx / n * t * .8, dz / n * t * .8, -dz / n * t, dx / n * t
                m.face([(a[0] - ex - nx, y - lift, a[1] - ez - nz), (b[0] + ex - nx, y - lift, b[1] + ez - nz), (b[0] + ex + nx, y - lift, b[1] + ez + nz), (a[0] - ex + nx, y - lift, a[1] - ez + nz)], mat)
            if serif and c not in "OCGSQ":
                for q in (points[0], points[-1]):
                    if q[1] < z + .01 or q[1] > z + height - .01:
                        m.box(q[0] - t * 2.4, q[0] + t * 2.4, y - out, y, q[1] - t * .4, q[1] + t * .4, mat, "b")
        at += w + gap


def around(m, part):
    """La misma pieza en las dos caras opuestas."""
    m.add(part)
    m.add(part, Matrix.Rotation(math.pi, 4, "Z"))


def frustum(m, l0, w0, z0, l1, w1, z1, mat=STONE):
    a = [(-l0 / 2, -w0 / 2, z0), (l0 / 2, -w0 / 2, z0), (l0 / 2, w0 / 2, z0), (-l0 / 2, w0 / 2, z0)]
    b = [(-l1 / 2, -w1 / 2, z1), (l1 / 2, -w1 / 2, z1), (l1 / 2, w1 / 2, z1), (-l1 / 2, w1 / 2, z1)]
    for i in range(4):
        j = (i + 1) % 4
        m.face([a[i], a[j], b[j], b[i]], mat)
    m.face(b, mat)


# ---------------------------------------------------------------- Cenotafio
def leafy(m, r, tube, mat=STONE, seg=44):
    """Corona de laurel en el plano X-Z, centrada en el origen."""
    ring = lambda q, s: (q * math.cos(s), q * math.sin(s))  # noqa: E731
    rows = []
    for i in range(seg):
        s = 2 * math.pi * i / seg
        rows.append([(*ring(r + tube * .8 * math.cos(a), s), tube * .8 * math.sin(a)) for a in (2 * math.pi * k / 10 for k in range(10))])
    m.grid([[(x, -d, z) for x, z, d in row] for row in rows + rows[:1]], mat, close=True)
    for i in range(seg):
        for k in range(5):
            s, a = 2 * math.pi * (i + (k % 2) * .5) / seg, math.pi * (.08 + .21 * k)
            x, z = ring(r + tube * math.cos(a), s)
            y = -tube * math.sin(a)
            step = 2 * math.pi * r / seg * .85
            tx, tz = -math.sin(s) * step, math.cos(s) * step
            ox, oz = math.cos(s) * step * .42 * math.sin(a), math.sin(s) * step * .42 * math.sin(a)
            tip = (x + tx, y * 1.22, z + tz)
            m.face([(x - ox, y, z - oz), tip, (x - tx * .25, y * 1.02, z - tz * .25)], mat)
            m.face([(x + ox, y, z + oz), (x - tx * .25, y * 1.02, z - tz * .25), tip], mat)


def union(u, v):
    """Unión Jack en proporción 2:1; `u` del asta al vuelo, `v` de arriba abajo."""
    x, y = u * 60, v * 30
    if abs(y - 15) < 3 or abs(x - 30) < 3:
        return RED
    if abs(y - 15) < 5 or abs(x - 30) < 5:
        return WHITE
    d = min(abs(x - 2 * y), abs(60 - x - 2 * y)) / math.sqrt(5)
    return RED if d < 1 else WHITE if d < 3 else BLUE


def ensign(field, cross=False, roundel=False):
    def paint(u, v):
        if u < .5 and v < .5:
            return union(u * 2, v * 2)
        if roundel:
            r = math.hypot((u - .75) * 2, v - .5)
            return RED if r < .1 else WHITE if r < .2 else BLUE if r < .3 else field
        if cross and (abs(v - .5) < .06 or abs(u - .5) < .03):
            return RED
        return field
    return paint


def flag(m, x, y, paint):
    """Bandera caída junto a su asta dorada."""
    m.lathe([(.05, 1.9), (.06, 1.96), (.035, 2.02), (.05, 2.1), (.03, 2.16), (.027, 6.45), (.05, 6.5), (.05, 6.56), (.03, 6.6), (.06, 6.68), (.03, 6.74), (.075, 6.84), (.075, 6.92), (.03, 7.0), (.045, 7.06), (.005, 7.12)], (x, y), GOLD, 10)
    m.tube([(x, y, 4.2), (x, y + .3, 4.2)], .025, GOLD, 6)
    nu, nv = 32, 20

    def at(u, v):
        fold = math.sin(u * 9 + v * 1.4)
        return (x + .05 + .42 * u ** .6 * (.75 + .3 * fold) - .14 * v * (1 - u), y - .03 - .16 * u ** .5 * (.4 + .6 * math.cos(u * 9 + v * 1.4 + .6)) - .05 * math.sin(v * 7) * u, 6.35 - 1.55 * v * (1 - .6 * u) - 2.35 * u ** 1.15)
    for i in range(nu):
        for j in range(nv):
            q = [at(i / nu, (j + 1) / nv), at((i + 1) / nu, (j + 1) / nv), at((i + 1) / nu, j / nv), at(i / nu, j / nv)]
            mat = paint((i + .5) / nu, (j + .5) / nv)
            m.face(q, mat, True)
            m.face([(a, b + .006, c) for a, b, c in reversed(q)], mat, True)


def cenotaph():
    m = Mesh()
    for i, (l, w) in enumerate(((7.0, 4.75), (6.3, 4.05), (5.6, 3.35))):  # tres escalones
        m.box(-l / 2, l / 2, -w / 2, w / 2, .15 * i, .15 * (i + 1), STONE, "d")
    m.add(pylon(), Matrix.Translation((0, 0, .45)))
    return m


def pylon():
    m = Mesh()
    L, W = 4.57, 2.6
    frustum(m, L, W, 0, L - .02, W - .02, .72)
    frustum(m, L - .1, W - .1, .72, L - .14, W - .14, 1.72)
    ring = lambda l, w: [(-l / 2, -w / 2), (l / 2, -w / 2), (l / 2, w / 2), (-l / 2, w / 2)]  # noqa: E731
    l, w = 4.12, 2.2
    m.sweep([(.2, 1.7), (.25, 1.76), (.2, 1.83), (.13, 1.86), (.1, 1.94), (.04, 1.99), (.02, 2.06), (0, 2.08)], ring(l, w), STONE, closed=True)
    m.box(-l / 2 - .2, l / 2 + .2, -w / 2 - .2, w / 2 + .2, 1.68, 1.75, STONE, "d")
    # paños con retallos: largo y ancho inferior, cota, largo y ancho superior, cota
    for a in ((l, w, 2.05, 4.07, 2.15, 5.72), (3.98, 2.06, 5.72, 3.92, 2.0, 7.55), (3.8, 1.9, 7.55, 3.77, 1.87, 8.35), (3.6, 1.72, 8.35, 3.58, 1.7, 8.85)):
        frustum(m, *a)
    # sarcófago con su moldura, tapa y corona
    m.sweep([(.0, 8.85), (.09, 8.88), (.09, 8.97), (.03, 9.05), (0, 9.08)], ring(3.4, 1.55), STONE, closed=True)
    frustum(m, 3.4, 1.55, 8.85, 3.36, 1.51, 9.85)
    for sx in (-1, 1):
        m.box(sx * 1.35 - .32, sx * 1.35 + .32, -.8, .8, 9.1, 9.82, STONE, "td")
    m.sweep([(0, 9.78), (.05, 9.84), (.05, 9.9), (.18, 10.02), (.22, 10.08), (.22, 10.16)], ring(3.38, 1.53), STONE, closed=True)
    m.box(-1.9, 1.9, -.975, .975, 10.1, 10.17, STONE, "d")
    for sx in (-1, 1):
        m.box(sx * 1.05 - .3, sx * 1.05 + .3, -.45, .45, 10.17, 10.38, STONE, "d")
    crown = Mesh()
    leafy(crown, .5, .16)
    m.add(crown, Matrix.Translation((0, 0, 10.3)) @ Matrix.Rotation(-math.pi / 2, 4, "X"))
    end = Mesh()  # testeros: corona colgada de dos rosetas con sus cintas
    part = Mesh()
    leafy(part, .62, .16)
    end.add(part, Matrix.Translation((0, -.05, 6.72)))
    for s in (-1, 1):
        end.add(rose(), Matrix.Translation((s * .84, 0, 7.4)))
        end.tube([(s * .84, -.04, 7.4), (s * .62, -.05, 7.05)], .018, STONE, 5)
        end.tube([(s * .84, -.03, 7.35), (s * .86, -.03, 6.5), (s * .84, -.03, 5.76)], .018, STONE, 5)
        end.tube([(s * .86, .065 - .16, 5.7), (s * .86, -.1, 5.25), (s * .8, -.1, 5.15)], .016, STONE, 5)
    for x in (-.06, .06):
        end.tube([(x, -.1, 5.72), (x, -.1, 4.85), (x + .06, -.1, 4.72)], .016, STONE, 5)
    for words, z in (("THE", 3.62), ("GLORIOUS", 3.3), ("DEAD", 2.98)):
        text(end, words, 0, -.055, z, .2, GRANITE, .1)
    end_n, end_s = Mesh(), Mesh()
    for e, year in ((end_n, "XIX"), (end_s, "XIV")):
        e.add(end)
        text(e, "MCM", 0, .06, 8.05, .17, GRANITE, .1)
        text(e, year, 0, .06, 7.75, .17, GRANITE, .1)
    m.add(end_s, Matrix.Translation((1.98, 0, 0)) @ Matrix.Rotation(math.pi / 2, 4, "Z"))
    m.add(end_n, Matrix.Translation((-1.98, 0, 0)) @ Matrix.Rotation(-math.pi / 2, 4, "Z"))
    side = Mesh()
    m_box = (-1.15, 1.15, -1.3, -1.05, 1.72, 1.93)
    side.box(*m_box, STONE, "bd")
    west, east = Mesh(), Mesh()
    for mesh, year, flags in ((west, "XXXIX", (ensign(SKY, roundel=True), union, ensign(RED))), (east, "XLV", (ensign(BLUE), union, ensign(WHITE, True)))):
        mesh.add(side)
        text(mesh, "MCM", 0, -.945, 8.05, .2, GRANITE, .1)
        text(mesh, year, 0, -.945, 7.72, .2, GRANITE, .1)
        for i, paint in enumerate(flags):
            flag(mesh, -.85 + .85 * i, -1.27, paint)
    m.add(west)
    m.add(east, Matrix.Rotation(math.pi, 4, "Z"))
    return m


def rose():
    m = Mesh()
    m.lathe([(.12, 0), (.12, .05), (.09, .06), (.07, .035), (.045, .035), (.045, .07), (.005, .08)], (0, 0), STONE, 16)
    out = Mesh()
    out.add(m, Matrix.Rotation(math.pi / 2, 4, "X"))
    return out


# ---------------------------------------------------------------- Mujeres de la II Guerra Mundial
def women():
    """Solo el volumen y el rótulo: los relieves de John W. Mills (2005) tienen derechos de autor y no se reproducen."""
    m, l, w, h = Mesh(), 4.9, 1.8, 6.7
    m.box(-l / 2 - .03, l / 2 + .03, -w / 2 - .03, w / 2 + .03, 0, .12, DARK_BRONZE, "d")
    frustum(m, l, w, 0, l - .16, w - .2, 6.35, DARK_BRONZE)
    frustum(m, l - .16, w - .2, 6.35, l * .5, .1, h, DARK_BRONZE)
    for z in (1.28, 2.05, 2.75, 5.75):  # juntas de las planchas
        s = .013 * z
        m.sweep([(0, z - .006), (.004, z), (0, z + .006)], [(-l / 2 + s, -w / 2 + s * 1.2), (l / 2 - s, -w / 2 + s * 1.2), (l / 2 - s, w / 2 - s * 1.2), (-l / 2 + s, w / 2 - s * 1.2)], DARK_BRONZE, closed=True)
    side = Mesh()
    text(side, "THE WOMEN OF WORLD WAR II", 0, -w / 2 + .02, 1.62, .3, GOLD, .15, .02, False, .68)
    around(m, side)
    return m


# ---------------------------------------------------------------- mariscales
def face(c, x, y, z, turn=0.0, moustache=False, size=1.16):
    """Cabeza con centro en (x, y, z), mirando a -Y girada `turn`. Las estatuas la llevan algo mayor que el natural."""
    s, k, q = math.sin(turn) * size, math.cos(turn) * size, size
    at = lambda a, b, h: (x + a * k + b * s, y - b * k + a * s, z + h * q)  # b: hacia delante  # noqa: E731
    big = lambda *v: tuple(i * q for i in v)  # noqa: E731
    c.ball(at(0, 0, .025), big(.08, .1, .105), .02, turn)
    c.limb([at(0, .03, -.02), at(0, .06, -.075)], big(.064, .042), .03)
    c.limb([at(0, .1, .02), at(0, .124, -.022)], big(.011, .018), .012)
    c.limb([at(-.04, .09, .046), at(0, .1, .04), at(.04, .09, .046)], big(.014, .012, .014), .01)
    c.limb([at(-.022, .098, -.062), at(.022, .098, -.062)], big(.012, .012), .008)
    for e in (-1, 1):
        c.ball(at(.045 * e, .07, -.012), big(.026, .022, .022), .02, turn)
        c.ball(at(.083 * e, -.005, 0), big(.012, .022, .034), .008, turn)
    if moustache:
        c.limb([at(-.036, .092, -.044), at(0, .11, -.034), at(.036, .092, -.044)], big(.011, .015, .011), .006)
    c.limb([(x, y + .02, z - .17), (x, y + .01, z - .05)], big(.06, .056), .03)


def tunic(c, skirt=.86, belt=1.1, flare=.235):
    c.ball((0, 0, 1.33), (.21, .135, .2), .05)
    c.limb([(-.19, .01, 1.475), (0, .015, 1.51), (.19, .01, 1.475)], (.075, .085, .075), .05)
    c.cloth((0, 0, 1.3), (0, 0, belt), .19, .175, .72, 5, .006, .05)
    c.cloth((0, 0, belt + .03), (0, .01, skirt), .178, flare, .74, 7, .012, .02)
    c.limb([(.15 * math.cos(a) * 1.18, .118 * math.sin(a) * 1.08, belt) for a in (2 * math.pi * i / 14 for i in range(15))], (.022,) * 15, .006)
    for s in (-1, 1):  # bolsillos y solapas
        c.box((s * .1, -.135, 1.36), (.05, .02, .055), .015, .012)
        c.box((s * .13, -.15, skirt + .12), (.06, .025, .07), .02, .012)
        c.limb([(s * .06, -.09, 1.53), (s * .015, -.14, 1.38)], (.02, .014), .012)
    c.limb([(0, -.142, 1.4), (0, -.145, skirt + .02)], (.009, .009), .008)


def boots(c, legs, breeches=0.0):
    """Piernas con botas altas; `breeches` ensancha el muslo."""
    for hip, knee, ankle, toe in legs:
        mid = tuple((a + b) / 2 for a, b in zip(hip, knee))
        c.limb([hip, mid, knee], (.112, .105 + breeches, .08), .03)
        c.limb([knee, (knee[0], knee[1] + .01, knee[2] - .16), ankle], (.078, .078, .056), .025)
        c.limb([ankle, (ankle[0] + (toe[0] - ankle[0]) * .5, ankle[1] + (toe[1] - ankle[1]) * .5, .05), toe], (.058, .054, .046), .03)
        c.limb([(ankle[0], ankle[1] + .03, .045), ankle], (.048, .058), .02)


def soldier():
    """Oficial en posición de firmes, de diseño propio y común a los tres pedestales de Raleigh Green.

    No copia la postura ni los rasgos de las estatuas reales, de Nemon (1980) y Roberts-Jones (1990 y 1993): tienen derechos de autor.
    """
    c = Clay((-.5, -.4, -.02), (.5, .36, 2.08), .0165)
    boots(c, [((s * .09, 0, .92), (s * .095, -.02, .5), (s * .09, .03, .1), (s * .12, -.17, .04)) for s in (-1, 1)], .03)
    tunic(c, .84, 1.12, .23)
    for s in (-1, 1):
        c.limb([(s * .22, .01, 1.47), (s * .285, .02, 1.18), (s * .265, -.04, .93)], (.075, .062, .044), .025)
        c.ball((s * .262, -.055, .86), (.035, .045, .06), .02)
    face(c, 0, -.02, 1.7)
    c.ball((0, 0, 1.86), (.155, .16, .042), .012)
    c.limb([(0, 0, 1.78), (0, 0, 1.84)], (.112, .115), .01)
    c.ball((0, -.145, 1.775), (.08, .055, .013), .008)
    c.rough(.004)
    return c


def marshal(lines):
    m = Mesh()
    m.box(-.95, .95, -.75, .75, 0, 1.18, STONE, "d")
    m.box(-.55, .55, -.5, .5, 1.18, 1.27, BRONZE, "d")
    for words, z, h in lines:
        text(m, words, 0, -.75, z, h, GRANITE)
    soldier().into(m, BRONZE, 1.55, (0, 0, 1.27))
    return m


def slim():
    return marshal((("FIELD MARSHAL", .92, .11), ("THE VISCOUNT", .75, .11), ("SLIM", .5, .16)))


def alanbrooke():
    return marshal((("FIELD MARSHAL", .92, .11), ("THE VISCOUNT", .75, .11), ("ALANBROOKE", .5, .16)))


def montgomery():
    return marshal((("FIELD MARSHAL", .92, .11), ("THE VISCOUNT", .75, .11), ("MONTGOMERY", .5, .16)))


# ---------------------------------------------------------------- a caballo
def horse(c):
    """Caballo al paso, mirando a +X, con riendas y sin jinete."""
    c.ball((-.02, 0, 1.42), (.62, .27, .3), .08)
    c.ball((-.6, 0, 1.45), (.32, .28, .33), .1)
    c.ball((.47, 0, 1.45), (.27, .24, .34), .1)
    c.limb([(.45, 0, 1.62), (.6, 0, 2.02), (.7, 0, 2.36)], (.27, .205, .135), .09)
    c.limb([(.42, 0, 1.85), (.52, 0, 2.2), (.68, 0, 2.47)], (.07, .06, .045), .05)  # crin
    c.limb([(.71, 0, 2.42), (.88, 0, 2.17), (.92, 0, 1.95)], (.115, .09, .068), .04)
    c.ball((.75, 0, 2.27), (.115, .08, .14), .04, 0, .3)
    c.ball((.94, 0, 1.93), (.066, .07, .06), .02)
    for q in (-1, 1):
        c.limb([(.72, q * .06, 2.5), (.75, q * .075, 2.63)], (.036, .008), .02)
        c.ball((.84, q * .075, 2.3), (.025, .014, .018), .01)
        c.limb([(.88, q * .06, 1.99), (.6, q * .17, 1.95), (.22, q * .1, 1.86)], (.013, .013, .013), .005)  # riendas
        c.limb([(.78, q * .1, 2.42), (.86, q * .078, 2.02)], (.014, .014), .005)
        c.limb([(.5, q * .24, 1.75), (.74, q * .1, 1.45), (.76, 0, 1.4)], (.016, .016, .016), .006)
    for y, foot, hock, stifle in ((-.17, (-.98, .07), (-.88, .57), (-.66, 1.08)), (.17, (-.72, .07), (-.72, .56), (-.52, 1.06))):
        c.limb([(stifle[0] - .02, y, stifle[1] + .25), (stifle[0], y, stifle[1]), (hock[0] + .1, y, hock[1] + .22), (hock[0], y, hock[1]), (foot[0] - .02, y, foot[1] + .13)], (.23, .17, .095, .066, .045), .05)
        c.limb([(foot[0] - .02, y, foot[1] + .13), (foot[0] + .06, y, foot[1])], (.05, .06), .02)
        c.ball((foot[0] + .07, y, foot[1] - .02), (.085, .07, .05), .02)
    c.limb([(.45, -.16, 1.4), (.38, -.17, 1.1), (.35, -.17, .68), (.33, -.17, .28)], (.17, .12, .066, .044), .05)
    c.ball((.35, -.17, .67), (.065, .06, .07), .02)
    c.limb([(.33, -.17, .28), (.4, -.17, .1)], (.052, .058), .02)
    c.ball((.42, -.17, .05), (.085, .07, .05), .02)
    c.limb([(.5, .16, 1.38), (.68, .17, 1.15), (1.05, .17, 1.08)], (.17, .11, .07), .05)
    c.limb([(1.05, .17, 1.08), (.96, .17, .76)], (.068, .042), .03)
    c.limb([(.96, .17, .76), (.8, .17, .72)], (.046, .058), .02)
    c.ball((.77, .17, .71), (.05, .07, .08), .02)
    c.limb([(-.84, 0, 1.56), (-.95, 0, 1.35), (-.97, 0, 1.05), (-.95, 0, .85)], (.07, .09, .08, .03), .05)


def seat(c):
    """Tronco del jinete."""
    c.ball((-.08, 0, 1.78), (.19, .2, .13), .05)
    c.ball((-.08, 0, 2.08), (.135, .19, .2), .06)
    c.limb([(-.08, -.15, 2.24), (-.08, 0, 2.29), (-.08, .15, 2.24)], (.075, .08, .075), .05)


# ---------------------------------------------------------------- Haig
def haig():
    """Estatua ecuestre: el caballo mira a +X. Tamaño total, estimado."""
    m = Mesh()
    s, top = 1.5, 2.6
    for l, w, z0, z1 in ((5.2, 2.7, 0, .3), (4.7, 2.2, .3, .62)):
        m.box(-l / 2, l / 2, -w / 2, w / 2, z0, z1, STONE, "d")
    frustum(m, 4.3, 1.8, .62, 4.2, 1.7, top - .3)
    ring = [(-2.1, -.85), (2.1, -.85), (2.1, .85), (-2.1, .85)]
    m.sweep([(0, top - .32), (.05, top - .28), (.16, top - .2), (.18, top - .1), (.18, top)], ring, STONE, closed=True)
    m.box(-2.27, 2.27, -1.02, 1.02, top - .06, top - .002, STONE, "d")
    side = Mesh()
    text(side, "FIELD MARSHAL EARL HAIG", 0, -.88, 1.35, .15, GRANITE)
    around(m, side)
    frustum(m, 3.5, 1.15, top, 3.4, 1.05, top + .16, BRONZE)
    c = Clay((-1.25, -.55, -.05), (1.3, .55, 2.72), .024)
    c.limb([(-1.05, 0, -.02), (.62, 0, .05)], (.02, .02), 0)
    horse(c)
    seat(c)
    for q in (-1, 1):
        c.limb([(-.1, q * .15, 1.72), (.12, q * .31, 1.55), (.03, q * .34, 1.2)], (.12, .085, .058), .03)
        c.limb([(.03, q * .34, 1.16), (.14, q * .35, 1.11)], (.05, .038), .02)
        c.limb([(.05, q * .36, 1.08), (.02, q * .35, 1.55)], (.012, .012), .004)
        for i, (x, z) in enumerate(((-.86, 1.27), (-.74, 1.19), (-.62, 1.14), (-.5, 1.11), (-.38, 1.1), (-.26, 1.12), (-.16, 1.16))):  # capote caído a los lados de la grupa
            c.limb([(-.17, q * .13, 2.24), (-.25 + x * .28, q * .3, 1.75), (x, q * .335, z)], (.05, .05, .034), .055)
    c.ball((-.42, 0, 1.75), (.27, .25, .1), .08, 0, -.45)
    c.limb([(-.11, -.21, 2.22), (-.26, -.31, 1.93), (-.1, -.36, 1.74)], (.072, .064, .042), .025)
    c.limb([(-.16, -.38, 1.7), (.0, -.38, 1.8)], (.024, .024), .006)
    c.limb([(-.07, .21, 2.22), (-.1, .29, 1.95), (.17, .08, 1.86)], (.072, .064, .042), .025)
    head = Clay.__new__(Clay)
    head.__dict__.update(c.__dict__, x=-c.y, y=-(c.x + 0.0))
    face(head, 0, .04, 2.46, 0, True, 1.1)
    c.d = head.d
    c.limb([(-.02, -.07, 2.3), (.02, 0, 2.22), (-.02, .07, 2.3)], (.03, .025, .03), .02)
    c.rough(.004)
    c.into(m, BRONZE, s, (0, 0, top + .16), .22)
    m.tube([(-.05 * s, 0, top + .16), (-.05 * s, 0, top + .16 + 1.2 * s)], .035, BRONZE, 8)
    return m
