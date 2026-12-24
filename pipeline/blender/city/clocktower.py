"""Elizabeth Tower. Niveles y planta: OpenStreetMap 3D (vía Overture) y LiDAR. Tracería y ornamento: estimados.

Eje de la torre en el origen, Z=0 en el suelo. Una cara mira a -Y y se repite girada cuatro veces.
"""
import math

import parts as p
from mesh import Mesh
from parts import DARK, STONE

IRON_ROOF, GOLD, DIAL, BLUE = "teja_hierro", "dorado", "esfera", "azul_prusia"
SHAFT, CLOCK, BELFRY, EAVES, LANTERN, SPIRE, TOP = 48.5, 60.5, 61.2, 65.8, 73.6, 77.4, 96.0
CENTER, RADIUS = 56.0, 3.5
W, WC, WB = 6.05, 6.65, 5.75  # semianchos del fuste, del cuerpo del reloj y del campanario


def square(h):
    return [(-h, -h), (h, -h), (h, h), (-h, h)]


def lancet(m, x, z0, spring, half, y, depth, frame_top, mat=STONE, fill=DARK, foil=True, n=5):
    """Hueco apuntado con enjutas hasta frame_top. Arcos de radio igual al vano, como en el gótico perpendicular."""
    left = [(x - half + 2 * half * (1 - math.cos(math.pi / 3 * i / n)), spring + 2 * half * math.sin(math.pi / 3 * i / n) * .82) for i in range(n + 1)]
    curve = left + [(2 * x - a, b) for a, b in left[-2::-1]]
    for (ax, az), (bx, bz) in zip(curve, curve[1:]):
        m.face([(ax, y, az), (bx, y, bz), (bx, y, frame_top), (ax, y, frame_top)], mat)
        m.face([(ax, y, az), (ax, y + depth, az), (bx, y + depth, bz), (bx, y, bz)], mat)
    for s in (-1, 1):
        a = x + s * half
        face = [(a, y, z0), (a, y + depth, z0), (a, y + depth, spring), (a, y, spring)]
        m.face(face if s < 0 else face[::-1], mat)
    m.face([(x - half, y + depth, z0), (x + half, y + depth, z0)] + [(a, y + depth, b) for a, b in curve[::-1]], fill)
    if foil:  # lóbulos: dos puntas bajo el arco
        for s in (-1, 1):
            m.polygon([(x + s * half * .98, spring - half * .1), (x + s * half * .35, spring + half * .45), (x + s * half * .75, spring + half * .8)][::s], y + depth * .35, y + depth * .6, mat)


def panels(m, x0, x1, z0, z1, y, count, slits=()):
    """Paño de tracería: maineles, arquillos ciegos y ventanas estrechas."""
    w = (x1 - x0) / count
    for i in range(count + 1):
        c = x0 + w * i
        m.box(c - .09, c + .09, y - .2, y, z0, z1, STONE, "btd")
        m.box(c - .035, c + .035, y - .29, y - .2, z0, z1, STONE, "btd")
    for i in range(count):
        c, half = x0 + w * (i + .5), w / 2 - .09
        spring = z1 - half * 1.95
        slit = i in slits
        lancet(m, c, z0, spring, half, y, .26, z1, fill=STONE)
        if slit:
            m.box(c - half * .42, c + half * .42, y + .1, y + .259, z0 + .7, spring - .15, STONE, "bf")
            m.face([(c - half * .36, y + .2, z0 + .8), (c + half * .36, y + .2, z0 + .8), (c + half * .36, y + .2, spring - .25), (c - half * .36, y + .2, spring - .25)], DARK)


def shields(m, x0, x1, z, y, n, size, gold=False):
    for i in range(n):
        x = x0 + (x1 - x0) * (i + .5) / n
        s = size / 2
        m.polygon([(x - s, z - s), (x + s, z - s), (x + s, z + s), (x - s, z + s)], y - .07, y, STONE)
        rows = [[(x + s * r * math.cos(q), y - .07 - d, z + s * r * math.sin(q)) for q in (2 * math.pi * k / 8 + .39 for k in range(8))] for r, d in ((.86, 0), (.78, .06), (.5, .02), (.03, .07))]
        m.grid(rows, GOLD if gold else STONE, close=True)


def pinnacle(m, x, y, z, h, r):
    m.lathe([(r, z), (r, z + h * .35), (r * 1.25, z + h * .37), (r * 1.25, z + h * .41), (r * .8, z + h * .43), (r * .08, z + h * .93), (r * .3, z + h * .95), (.005, z + h)], (x, y), STONE, 8, flat=True)
    for k in range(4):
        q = math.pi / 4 + k * math.pi / 2
        for t in (.55, .68, .8):
            rr = r * (.8 - .72 * (t - .43) / .5)
            p.blob(m, (x + rr * math.cos(q), y + rr * math.sin(q), z + h * t), r * .17, 1, 5)


def dial(m, y):
    """Esfera de 7 m: vidrio opalino, tracería de hierro azul, minutero y números romanos."""
    c, n = CENTER, 60
    ring = lambda r, k, d=0.0: (r * math.cos(2 * math.pi * k / n), y - d, c + r * math.sin(2 * math.pi * k / n))  # noqa: E731
    m.face([ring(3.3, k) for k in range(n)], DIAL)

    def band(r0, r1, d, mat):
        m.grid([[ring(r1, k, 0) for k in range(n)], [ring(r1, k, d) for k in range(n)], [ring(r0, k, d) for k in range(n)], [ring(r0, k, 0) for k in range(n)]], mat, close=True, smooth=False)
    band(3.28, 3.62, .16, GOLD)
    band(3.2, 3.29, .06, BLUE)
    band(2.86, 2.92, .04, BLUE)
    band(1.98, 2.06, .04, BLUE)
    band(.98, 1.03, .04, BLUE)
    band(.0001, .3, .05, BLUE)

    def bar(a, r0, r1, w, d=.03, mat=BLUE, side=0.0):
        """Barra radial; a en radianes desde las doce, horario; `side` la desplaza de través."""
        s, k = math.sin(a), math.cos(a)
        pts = [(r0, -w + side), (r0, w + side), (r1, w + side), (r1, -w + side)]
        m.face([(r * s + t * k, y - d, c + r * k - t * s) for r, t in pts][::-1], mat)
    for i in range(60):
        a = 2 * math.pi * i / 60
        bar(a, 2.92, 3.2, .05 if i % 5 == 0 else .018)
        if i % 5 == 0:
            bar(a, 2.92, 3.2, .1, .035, GOLD)
    for i in range(24):
        bar(2 * math.pi * i / 24, .3, 1.98, .014)
    for i in range(48):
        bar(2 * math.pi * (i + .5) / 48, 1.03, 1.98, .008)
    numerals = ("XII", "I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X", "XI")
    for hour, text in enumerate(numerals):
        a, widths = 2 * math.pi * hour / 12, [{"I": .13, "V": .3, "X": .3}[t] for t in text]
        at = -sum(widths) / 2
        for letter, w in zip(text, widths):
            mid = at + w / 2
            if letter == "I":
                bar(a, 2.12, 2.8, .036, .035, BLUE, mid)
            else:
                s, k = math.sin(a), math.cos(a)
                for sign in (-1, 1):
                    lo, hi = (-sign * .1, sign * .1) if letter == "X" else (0, sign * .1)
                    t = .036 if sign < 0 else .016
                    pts = [(2.12, mid + lo - t), (2.12, mid + lo + t), (2.8, mid + hi + t), (2.8, mid + hi - t)]
                    m.face([(r * s + u * k, y - .035 - .002 * sign, c + r * k - u * s) for r, u in pts][::-1], BLUE)
            at += w


def face():
    m = Mesh()
    # basamento y fuste
    y = -W
    levels = [7.2 + (SHAFT - 7.2) * i / 8 for i in range(9)]
    m.wall(-W, W, 0, 7.2, y - .25, [], STONE, 1.6)
    for x in (-3.4, 0, 3.4):
        lancet(m, x, 1.6, 4.4, .8, y - .26, .3, 6.2, fill=STONE)
    for lo, hi in zip(levels, levels[1:]):
        panels(m, -4.55, 4.55, lo + .75, hi - .05, y, 7, (1, 3, 5))
        shields(m, -4.5, 4.5, lo + .42, y - .02, 7, .5)
    m.wall(-4.6, 4.6, 7.2, SHAFT, y + .27, [], STONE, 2.5)
    # cuerpo del reloj
    y = -WC
    m.wall(-WC, WC, SHAFT + 1.4, CLOCK, y + .1, [], STONE, 1.0)
    m.wall(-WC + .5, WC - .5, SHAFT - .1, SHAFT + 1.45, -W + .02, [], STONE)
    for i in range(11):  # ménsulas del vuelo
        x = -5.5 + 1.1 * i
        m.polygon([(x - .2, SHAFT + 1.45), (x - .12, SHAFT + .4), (x + .12, SHAFT + .4), (x + .2, SHAFT + 1.45)], y + .08, -W, STONE)
    shields(m, -5.0, 5.0, SHAFT + 2.3, y + .1, 12, .7)
    q = 4.2
    for a, b, c, d in ((-q - .35, q + .35, CENTER - q - .3, CENTER - q), (-q - .35, q + .35, CENTER + q - .3, CENTER + q), (-q - .35, -q, CENTER - q, CENTER + q - .3), (q, q + .35, CENTER - q, CENTER + q - .3)):
        m.box(a, b, y - .12, y + .1, c, d, STONE, "b")
        m.box(a + .1, b - .1, y - .16, y - .12, c + .1, d - .1, GOLD, "b")
    m.face([(-q, y + .04, CENTER - q), (q, y + .04, CENTER - q), (q, y + .04, CENTER + q - .3), (-q, y + .04, CENTER + q - .3)], STONE)
    for sx in (-1, 1):  # enjutas doradas
        for sz in (-1, 1):
            cx, cz = sx * 3.35, CENTER - .12 + sz * 3.22
            rows = [[(cx + r * math.cos(t), y + .04 - d, cz + r * math.sin(t)) for t in (2 * math.pi * k / 12 for k in range(12))] for r, d in ((.62, 0), (.56, .08), (.4, .03), (.22, .1), (.02, .12))]
            m.grid(rows, GOLD, close=True)
            for dx, dz, r in ((-.98, -.05, .2), (.05, -.98, .2), (-.62, -.62, .24), (.42, -.62, .13), (-.62, .42, .13)):
                x, z = cx + sx * dx, cz + sz * dz
                m.grid([[(x + q * math.cos(t), y + .04 - d, z + q * math.sin(t)) for t in (2 * math.pi * k / 8 for k in range(8))] for q, d in ((r, 0), (r * .85, .05), (r * .5, .015), (.02, .06))], GOLD, close=True)
    dial(m, y)
    for s in (-1, 1):  # paños laterales a la esfera
        a, b = sorted((s * 4.7, s * 5.7))
        panels(m, a, b, SHAFT + 3.0, CENTER, y, 2)
        panels(m, a, b, CENTER + .3, CLOCK - .6, y, 2)
    # campanario
    y = -WB
    w = 2 * WB / 7.6
    m.wall(-WB, WB, BELFRY - .3, BELFRY + .2, y, [], STONE)
    for i in range(7):
        x = (i - 3) * w
        lancet(m, x, BELFRY + .2, EAVES - 1.7, w / 2 - .13, y, .6, EAVES - .3)
        for j in range(8):  # lamas
            z = BELFRY + .5 + j * .36
            m.face([(x - w / 2 + .13, y + .3, z), (x + w / 2 - .13, y + .3, z), (x + w / 2 - .13, y + .55, z + .2), (x - w / 2 + .13, y + .55, z + .2)], p.LEAD)
    for i in range(8):
        x = (i - 3.5) * w
        m.box(x - .13, x + .13, y - .02, y + .6, BELFRY + .2, EAVES - .3, STONE, "btd")
        m.box(x - .07, x + .07, y - .22, y - .02, BELFRY - .2, EAVES + .2, STONE, "bd")
    shields(m, -5.2, 5.2, BELFRY - .55, -WC + .35, 14, .5, True)
    # buhardillas en dos filas
    slope = (5.45 - 2.95) / (LANTERN - EAVES)
    for z, count, size in ((67.0, 4, .62), (69.6, 3, .55)):
        yr = -(5.45 - slope * (z - EAVES))
        for i in range(count):
            x = (i - (count - 1) / 2) * 1.95
            m.box(x - size, x + size, yr - .35, yr + .9, z - .5, z + .75, IRON_ROOF, "bd")
            lancet(m, x, z - .4, z + .1, size * .62, yr - .37, .12, z + .75, mat=GOLD)
            for s in (-1, 1):
                quad = [(x + s * (size + .1), yr - .45, z + .7), (x, yr - .45, z + 1.45), (x, yr + 1.2, z + 1.45), (x + s * (size + .1), yr + 1.0, z + .7)]
                m.face(quad if s > 0 else quad[::-1], IRON_ROOF)
            m.face([(x - size, yr - .36, z + .74), (x + size, yr - .36, z + .74), (x, yr - .36, z + 1.4)], GOLD)
            p.blob(m, (x, yr - .4, z + 1.55), .12, 1.4, 6)
    # linterna
    y, w = -2.75, 5.5 / 5
    for i in range(5):
        lancet(m, (i - 2) * w, LANTERN + .3, SPIRE - 1.4, w / 2 - .09, y, .35, SPIRE - .3, mat=GOLD)
        m.box((i - 2) * w - w / 2 - .09, (i - 2) * w - w / 2 + .09, y - .1, y + .3, LANTERN, SPIRE - .3, IRON_ROOF, "btd")
    return m


def core():
    m = Mesh()
    band = lambda h, z, out, t: m.sweep([(0, z), (out * .5, z + t * .15), (out, z + t * .4), (out, z + t * .75), (0, z + t)], square(h), STONE, closed=True, step=2)  # noqa: E731
    m.sweep([(.7, 0), (.7, .9), (.42, 1.2), (.3, 1.25)], square(W), STONE, closed=True, step=2)
    band(W, 6.7, .5, .7)
    for i in range(1, 8):
        band(W, 7.2 + (SHAFT - 7.2) * i / 8 - .06, .34, .3)
    for sx in (-1, 1):
        for sy in (-1, 1):
            x, y = sx * (W - .72), sy * (W - .72)
            # estribos ochavados en las esquinas, con anillos
            prof = [(1.25, 0), (1.25, 7), (1.02, 7.5)]
            for i in range(1, 9):
                z = 7.2 + (SHAFT - 7.2) * i / 8
                prof += [(1.02, z - .1), (1.16, z), (1.16, z + .16), (1.0, z + .28)]
            m.lathe(prof, (x, y), STONE, 8, flat=True)
            for k in range(8):
                q = 2 * math.pi * (k + .5) / 8
                m.tube([(x + 1.0 * math.cos(q), y + 1.0 * math.sin(q), 7.5), (x + 1.0 * math.cos(q), y + 1.0 * math.sin(q), SHAFT)], .07, STONE, 4)
            c = WC - .55
            m.lathe([(.5, SHAFT), (.95, SHAFT + 1.4), (.95, SHAFT + 1.9), (.82, SHAFT + 2.1), (.82, CLOCK - .8), (1.0, CLOCK - .6), (1.0, CLOCK + .5), (.7, CLOCK + .7)], (sx * c, sy * c), STONE, 8, flat=True)
            pinnacle(m, sx * c, sy * c, CLOCK + .6, 6.4, .62)
            pinnacle(m, sx * 2.95, sy * 2.95, LANTERN, 3.6, .22)
    band(W, SHAFT - .1, .55, .6)
    band(WC - .05, SHAFT + 1.3, .3, .35)
    band(WC - .05, SHAFT + 2.75, .22, .25)
    band(WC - .05, CLOCK - .35, .4, .5)
    m.sweep([(0, CLOCK), (0, CLOCK + .9), (-.3, CLOCK + .9)], square(WC - .2), STONE, closed=True, step=2)
    band(WB, EAVES - .35, .35, .45)
    # tejado de hierro fundido a tramos, con aristas y crestería doradas
    rows, n = [], 11
    for i in range(n):
        t, u = i / n, (i + 1) / n
        d = lambda k: 5.45 + (2.95 - 5.45) * k  # noqa: E731
        rows += [(d(t) - 5.45 + .05, EAVES + (LANTERN - EAVES) * t), (d(u) - 5.45 + .05, EAVES + (LANTERN - EAVES) * u - .06), (d(u) - 5.45, EAVES + (LANTERN - EAVES) * u - .05)]
    m.sweep(rows, square(5.45), IRON_ROOF, closed=True)
    m.sweep([(0, LANTERN - .3), (.4, LANTERN), (.4, LANTERN + .16), (-.4, LANTERN + .18)], square(2.95), GOLD, closed=True)
    m.box(-2.3, 2.3, -2.3, 2.3, LANTERN, SPIRE, DARK, "d")
    m.sweep([(0, SPIRE - .3), (.35, SPIRE), (.35, SPIRE + .2), (0, SPIRE + .3)], square(2.8), GOLD, closed=True)
    prof = [(0, SPIRE + .2)] + [(-2.8 + 2.8 * (1 - t) ** 1.18 + .1 * t, SPIRE + .2 + (90.2 - SPIRE) * t) for t in (i / 12 for i in range(1, 13))]
    m.sweep(prof, square(2.8), IRON_ROOF, closed=True)
    for sx in (-1, 1):
        for sy in (-1, 1):
            m.tube([(sx * 5.5, sy * 5.5, EAVES), (sx * 2.98, sy * 2.98, LANTERN)], .11, GOLD, 5)
            for i in range(10):
                t = (i + .5) / 10
                r = 5.55 - 2.52 * t
                p.blob(m, (sx * r, sy * r, EAVES + (LANTERN - EAVES) * t), .13, 1.3, 5)
            m.tube([(sx * (2.8 + a), sy * (2.8 + a), z) for a, z in prof], .075, GOLD, 5)
    m.lathe([(.12, 90), (.16, 90.4), (.42, 90.9), (.42, 91.3), (.14, 91.7), (.09, 92.6), (.3, 92.9), (.3, 93.2), (.07, 93.5), (.05, TOP)], (0, 0), GOLD, 10)
    m.box(-.55, .55, -.05, .05, 94.6, 94.75, GOLD)
    m.box(-.05, .05, -.55, .55, 94.6, 94.75, GOLD)
    return m


def hand(length, width, tail):
    """Aguja centrada en el eje, apuntando a las doce."""
    m = Mesh()
    m.polygon([(-width * .5, -tail), (width * .5, -tail), (width * .8, 0), (width * .35, length * .8), (width * .5, length * .86), (0, length), (-width * .5, length * .86), (-width * .35, length * .8), (-width * .8, 0)], -.03, .03, BLUE, True)
    return m
