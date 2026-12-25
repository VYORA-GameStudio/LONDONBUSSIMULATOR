"""London Eye (Marks Barfield, 1999): rueda en voladizo sobre el Támesis. Interpretación propia, sin marcas.

Documentado: 120 m de diámetro, 32 cápsulas, 64 radios y 16 cables de giro, eje de 23 m, dos patas inclinadas unos 65 grados y seis tirantes.
Medido en LiDAR: plano y centro de la rueda, cota del eje, puntos de apoyo de las patas, plataforma y pantalán.
Estimado: celosía de la llanta, forma y herrajes de las cápsulas, anclaje de los tirantes, plataforma y pantalán.
Local: X a lo largo de la rueda, hacia el norte; -Y hacia tierra; Z en metros ODN.
"""
import math

from mathutils import Matrix, Vector

from mesh import Mesh

AXLE, RIM, INNER, HALF = 73.5, 60.0, 55.6, 2.9
POD, POD_R, POD_L = 63.2, 2.0, 4.0
STEEL, LIGHT, GLASS, DARK, CABLE, CONCRETE = "acero_blanco", "luz_noria", "vidrio", "negro", "gris", "granito"
APEX, FOOT, ANCHOR = Vector((0, -7.5, 72.6)), Vector((12.8, -37.2, 4.6)), Vector((0, -71, 5.2))


def polar(r, a, y=0.0):
    return (r * math.sin(a), y, r * math.cos(a))


def hoop(m, r, y, thick, mat, n=128, seg=6):
    rows = []
    for i in range(seg):
        q = 2 * math.pi * i / seg
        rows.append([polar(r + thick * math.cos(q), 2 * math.pi * k / n, y + thick * math.sin(q)) for k in range(n)])
    m.grid(rows + rows[:1], mat, close=True)


def capsule():
    """Ovoide de vidrio de 8 x 4 m en el sentido del eje, con sus dos aros. Al ser de revolución puede girar con la rueda."""
    m, n = Mesh(), 16
    prof = [(POD_R * math.sin(math.acos(max(-1, min(1, t))) ) ** .8, POD_L * t) for t in (-1, -.94, -.8, -.55, -.2, .2, .55, .8, .94, 1)]
    rows = [[(r * math.cos(2 * math.pi * k / n), y, r * math.sin(2 * math.pi * k / n)) for k in range(n)] for r, y in prof]
    m.grid(rows, GLASS, close=True, flip=True)
    for r, y in prof[1:-1]:  # costillas
        if abs(y) in (POD_L * .55, POD_L * .8, POD_L * .94):
            m.grid([[((r + d) * math.cos(2 * math.pi * k / n), y + e, (r + d) * math.sin(2 * math.pi * k / n)) for k in range(n)] for d, e in ((0, -.05), (.05, 0), (0, .05))], STEEL, close=True, flip=True)
    for y in (-1.5, 1.5):  # aros de giro
        ring = [[((POD_R + d) * math.cos(2 * math.pi * k / 24), y + e, (POD_R + d) * math.sin(2 * math.pi * k / 24)) for k in range(24)] for d, e in ((0, -.16), (.16, -.16), (.16, .16), (0, .16))]
        m.grid(ring, STEEL, close=True, flip=True, smooth=False)
    return m


def wheel():
    """Llanta triangular, cápsulas, radios y buje, con el centro en el origen: gira entera."""
    m = Mesh()
    for y in (-HALF, HALF):
        hoop(m, RIM, y, .3, LIGHT)
    hoop(m, INNER, 0, .36, STEEL)
    n = 64
    for i in range(n):
        a, b, c = (2 * math.pi * (i + k) / n for k in (0, .5, 1))
        for y in (-HALF, HALF):
            m.tube([polar(RIM, a, y), polar(INNER, b), polar(RIM, c, y)], .13, STEEL, 4)
        m.tube([polar(RIM, a, -HALF), polar(RIM, a, HALF)], .13, STEEL, 4)
        m.tube([polar(RIM, a, -HALF), polar(RIM, c, HALF)], .09, STEEL, 3)
    for i in range(64):  # radios, alternos a uno y otro disco del buje
        a = 2 * math.pi * i / 64
        m.tube([polar(2.3, a, 3.8 if i % 2 else -3.8), polar(INNER, a)], .055, CABLE, 3)
    for i in range(16):  # cables de giro, tangentes al buje
        a = 2 * math.pi * (i + .5) / 16
        m.tube([polar(2.3, a + (1.3 if i % 2 else -1.3), 0), polar(INNER, a)], .055, CABLE, 3)
    turn = Matrix.Rotation(math.pi / 2, 4, "X")  # el torno gira en Z; aquí el eje es Y
    hub = Mesh()
    hub.lathe([(.9, -4.6), (2.6, -4.5), (2.6, -3.6), (1.7, -3.3), (1.55, 0), (1.7, 3.3), (2.6, 3.6), (2.6, 4.5), (.9, 4.6)], (0, 0), STEEL, 28)
    m.add(hub, turn)
    pod = capsule()
    for i in range(32):
        a = 2 * math.pi * (i + .25) / 32
        at = Matrix.Rotation(a, 4, "Y") @ Matrix.Translation((0, 0, POD))
        m.add(pod, at)
        for y in (-1.5, 1.5):  # herraje entre los aros y los tubos exteriores
            for s in (-1, 1):
                q = [at @ Vector((s * .9, y, -1.9)), at @ Vector((s * 1.5, HALF * (1 if y > 0 else -1), RIM - POD))]
                m.tube(q, .14, STEEL, 4)
    return m


def support():
    m = Mesh()
    turn = Matrix.Translation((0, 0, AXLE)) @ Matrix.Rotation(math.pi / 2, 4, "X")
    axle = Mesh()  # eje de 23 m: +Z del torno pasa a -Y, hacia tierra
    axle.lathe([(.01, -8.5), (.75, -8.4), (.95, -5), (1.05, 0), (1.05, 6), (1.3, 7), (1.3, 13.2), (.9, 14.4), (.01, 14.5)], (0, 0), STEEL, 20)
    m.add(axle, turn)
    for s in (-1, 1):
        foot = Vector((FOOT.x * s, FOOT.y, FOOT.z))
        m.tube([APEX.lerp(foot, t / 12) for t in range(13)], lambda t: .62 + .75 * math.sin(math.pi * min(1, .08 + .92 * t)) ** .8, STEEL, 18)
        m.box(foot.x - 2.2, foot.x + 2.2, foot.y - 2.2, foot.y + 2.2, 3.6, 5.5, CONCRETE, "d")
        m.lathe([(1.2, 5.5), (1.2, 5.8), (.8, 6.1), (.7, 7)], (foot.x, foot.y), DARK, 14)
    for i in range(6):
        x = (i - 2.5)
        m.tube([APEX + Vector((x * .22, -3.5, .6)), ANCHOR + Vector((x * .95, 0, .5))], .07, CABLE, 4)
    m.box(-4.2, 4.2, ANCHOR.y - 1.8, ANCHOR.y + 1.6, 4, 5.75, CONCRETE, "d")
    return m


def rail(m, a, b, z0, z1, h=1.1):
    """Barandilla de vidrio con pasamanos, de `a` a `b` en planta."""
    d = math.dist(a, b)
    part, n = Mesh(), max(1, round(d / 2))
    za, zb = z0, z1
    at = lambda t: za + (zb - za) * t  # noqa: E731
    for i in range(n):
        t0, t1 = i / n, (i + 1) / n
        x0, x1 = d * t0, d * t1
        part.face([(x0 + .05, 0, at(t0) + .1), (x1 - .05, 0, at(t1) + .1), (x1 - .05, 0, at(t1) + h - .06), (x0 + .05, 0, at(t0) + h - .06)], GLASS)
        part.tube([(x0, 0, at(t0) + h), (x1, 0, at(t1) + h)], .035, "gris", 4)
        part.box(x0 - .03, x0 + .03, -.03, .03, at(t0), at(t0) + h, "gris", "d")
    m.add(part, Matrix.Translation((a[0], a[1], 0)) @ Matrix.Rotation(math.atan2(b[1] - a[1], b[0] - a[0]), 4, "Z"))


def landing():
    """Plataforma de embarque con sus rampas, y pantalán en el río."""
    m, top = Mesh(), 8.2
    x0, x1, y0, y1 = -20, 20, -15, -2
    m.box(x0, x1, y0, y1, top - .5, top, "gris")
    for x in range(-18, 19, 6):
        for y in (-13.5, -8):
            m.lathe([(.28, 3), (.28, top - .5)], (x, y), STEEL, 10)
    for s in (-1, 1):
        a, b = 20 * s, 32 * s  # rampa hasta el paseo
        quad = [(a, y0, top), (b, y0, 5.2), (b, -8.5, 5.2), (a, -8.5, top)]
        m.face(quad if s > 0 else quad[::-1], "gris")
        for y, flip in ((y0, s > 0), (-8.5, s < 0)):
            side = [(a, y, 4.4), (b, y, 4.4), (b, y, 5.2), (a, y, top)]
            m.face(side if flip else side[::-1], STEEL)
            rail(m, (a, y), (b, y), top, 5.2)
        rail(m, (a, -8.5), (a, y1), top, top)
        for k in range(3):  # marquesinas
            x = s * (13.5 + 3 * k)
            m.lathe([(.09, top), (.09, top + 3)], (x, -12.5), STEEL, 8)
        m.sweep([(0, top + 3), (.1, top + 3.1), (0, top + 3.25)], [(min(s * 11, s * 21), y0 + .3), (max(s * 11, s * 21), y0 + .3), (max(s * 11, s * 21), -9.5), (min(s * 11, s * 21), -9.5)], STEEL, closed=True)
        xs = sorted((s * 11, s * 21))
        m.face([(xs[0], y0 + .3, top + 3.25), (xs[1], y0 + .3, top + 3.25), (xs[1], -9.5, top + 3.25), (xs[0], -9.5, top + 3.25)], STEEL)
        m.face([(xs[0], y0 + .3, top + 3), (xs[0], -9.5, top + 3), (xs[1], -9.5, top + 3), (xs[1], y0 + .3, top + 3)], STEEL)
    rail(m, (x0, y0), (x1, y0), top, top)
    m.box(-31, 39, 43, 54, 2.2, 4.4, DARK, "d")  # pantalán flotante
    m.box(-30.6, 38.6, 43.4, 53.6, 4.4, 4.5, "gris", "d")
    for x in range(-27, 38, 9):
        for y in (45.5, 51.5):
            m.lathe([(.12, 4.5), (.12, 8.6)], (x, y), STEEL, 8)
    m.sweep([(0, 8.6), (.3, 8.75), (.1, 9.0), (-4, 9.5)], [(-29, 44), (37, 44), (37, 53), (-29, 53)], STEEL, closed=True)
    for x in (-29, 37):  # brazos que lo sujetan a la orilla
        m.box(x - 1.2, x + 1.2, 1.5, 43, 4.3, 4.7, "gris")
        for q in (-1.15, 1.15):
            rail(m, (x + q, 1.5), (x + q, 43), 4.7, 4.7)
    return m
