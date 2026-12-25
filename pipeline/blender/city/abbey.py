"""Abadía de Westminster (1245-1517; torres de Hawksmoor, 1745; portada norte de Scott y Pearson, 1884-1892), sala capitular y Weston Tower.

Marco: X hacia el este por el eje de la nave desde la fachada oeste, Y hacia el norte y Z=0 en la calle.
Planta de Overture y alturas de LiDAR; la portada norte y el costado de la nave se compusieron sobre una fotografía.
"""
import math

from mathutils import Matrix

import gothic as g
import kit as k
from mesh import Mesh
from parliament import plain
from parts import DARK, GLASS, STONE, WALL

LEAD, SLATE = "plomo", "pizarra"
AISLE, VESSEL, NAVE = 13.0, 7.0, (13.0, 70.0)  # semianchos y tramo de nave visible
LOW, EAVES, RIDGE = 20.4, 32.6, 41.8  # antepecho de las naves laterales, de la central y cumbrera
CROSS, ARM, FRONT = 84.0, 14.0, 31.6  # eje del crucero, semiancho con naves y plano de la portada norte


def face(a, b, u=0.0, v=0.0, sx=1.0):
    """Fachada de `a` a `b` con el exterior a la derecha del avance."""
    (ax, ay), (bx, by) = a, b
    return Matrix.Translation((ax, ay, 0)) @ Matrix.Rotation(math.atan2(by - ay, bx - ax), 4, "Z") @ Matrix.Translation((u, -v, 0)) @ Matrix.Diagonal((sx, 1, 1, 1))


def crenel(m, x0, x1, z, y, n, h=1.6, t=.4):
    """Antepecho almenado con su imposta."""
    m.sweep([(0, z - .3), (.2, z - .15), (.22, z), (.05, z + .1), (.05, z + h * .55), (-t, z + h * .55), (-t, z)], [(x0, y), (x1, y)], STONE, caps=False)
    w = (x1 - x0) / n
    for i in range(n):
        c = x0 + w * (i + .5)
        m.box(c - w * .29, c + w * .29, y - .05, y + t, z + h * .55, z + h, WALL, "d")
        m.box(c - w * .32, c + w * .32, y - .11, y + t + .06, z + h, z + h + .12, STONE)


def extrude_x(m, x, w, outline, mat):
    """Perfil [(y, z)] extruido a lo ancho, centrado en x."""
    a, b = x - w / 2, x + w / 2
    m.face([(a, y, z) for y, z in outline], mat)
    m.face([(b, y, z) for y, z in outline[::-1]], mat)
    for (y0, z0), (y1, z1) in zip(outline, outline[1:] + outline[:1]):
        m.face([(b, y0, z0), (b, y1, z1), (a, y1, z1), (a, y0, z0)], mat)


def flyer(m, x, y0, y1, z0, z1, drop=3.6, w=.7, mat=WALL):
    """Arbotante de la base exterior (y0, z0) al muro (y1, z1), con intradós curvo y albardilla."""
    n = 4 if g.far() else 9
    under = []
    for i in range(n + 1):
        t = i / n
        under.append((y0 + (y1 - y0) * t, z0 - drop + (z1 - .5 - z0 + drop) * math.sin(math.pi / 2 * t) ** .75))
    for (ya, za), (yb, zb) in zip(under, under[1:]):
        ta, tb = (z0 + (z1 - z0) * (q - y0) / (y1 - y0) for q in (ya, yb))
        for s in (-1, 1):
            q = [(x + s * w / 2, ya, za), (x + s * w / 2, yb, zb), (x + s * w / 2, yb, tb), (x + s * w / 2, ya, ta)]
            m.face(q if s > 0 else q[::-1], mat)
        m.face([(x - w / 2, ya, za), (x - w / 2, yb, zb), (x + w / 2, yb, zb), (x + w / 2, ya, za)], mat)
        m.face([(x - w / 2 - .08, ya, ta), (x + w / 2 + .08, ya, ta), (x + w / 2 + .08, yb, tb), (x - w / 2 - .08, yb, tb)], STONE)


def pyramid(m, x, y, z, half, h, mat=STONE):
    q = [(x - half, y - half), (x + half, y - half), (x + half, y + half), (x - half, y + half)]
    for (ax, ay), (bx, by) in zip(q, q[1:] + q[:1]):
        m.face([(ax, ay, z), (bx, by, z), (x, y, z + h)], mat)


def gablet(m, x, y0, y1, z, half, h, mat=STONE, back=SLATE):
    """Remate a dos aguas que corre hacia el fondo, con florón."""
    m.polygon([(x - half, z), (x + half, z), (x, z + h)], y0, y0 + .18, STONE)
    for s in (-1, 1):
        q = [(x + s * half, y0 + .1, z), (x + s * half, y1, z), (x, y1, z + h), (x, y0 + .1, z + h)]
        m.face(q if s > 0 else q[::-1], back)
    if not g.far():
        g.crocket(m, x, y0 + .1, z + h + .25, .22, mat)


def niche(m, x, y, z, h=3.0, w=1.0, figure=True):
    """Hornacina con gablete y figura neutra."""
    m.box(x - w / 2, x + w / 2, y - .02, y, z, z + h * .8, DARK if g.far() else STONE, "b")
    if g.far():
        return
    for s in (-1, 1):
        m.lathe([(.1, z), (.08, z + .15), (.08, z + h * .72), (.13, z + h * .78)], (x + s * w * .5, y - .3), STONE, 6)
    m.box(x - w * .6, x + w * .6, y - .42, y, z - .25, z, STONE, "b")
    c = g.pointed(x, w * .44, z + h * .72, w * .55, 3)
    top = z + h * .78 + w * .55
    for (a, b), (d, e) in zip(c, c[1:]):
        m.face([(a, y - .36, b), (d, y - .36, e), (d, y - .36, top), (a, y - .36, top)], STONE)
    m.polygon([(x - w * .62, top), (x + w * .62, top), (x, top + w * 1.1)], y - .4, y, STONE)
    g.crocket(m, x, y - .3, top + w * 1.2, .14)
    if figure:
        k.statue(m, x, y - .2, z, h * .72, STONE, 6)


def clerestory(w, y=0.0, z0=20.0):
    """Tramo alto de la nave central: ventana de dos luces con rosetón y antepecho."""
    m = Mesh()
    g.tracery(m, w / 2, 1.5, z0 + 2.6, 28.2, 2.9, y, 0, w, EAVES, 2, (), .5, WALL)
    m.wall(0, w, z0, z0 + 2.6, y, [], WALL, 2)
    if not g.far():
        ring_of(m, w / 2, 29.1, .62, y + .4)
    m.sweep([(0, 28), (.1, 28.05), (.1, 28.2), (0, 28.3)], [(0, y), (.2, y)], STONE, caps=False)
    crenel(m, 0, w, EAVES, y, 3)
    return m


def ring_of(m, x, z, r, y, foils=5):
    """Óculo lobulado de la tracería."""
    n = 16
    for rr, t in ((r, .09),):
        pts = [(x + rr * math.cos(2 * math.pi * i / n), y, z + rr * math.sin(2 * math.pi * i / n)) for i in range(n + 1)]
        m.tube(pts, t, STONE, 4)
    for i in range(foils):
        q = 2 * math.pi * i / foils + math.pi / 2
        m.polygon([(x + r * math.cos(q + d) * s, z + r * math.sin(q + d) * s) for d, s in ((-.2, 1), (.2, 1), (0, .5))], y - .04, y + .05, STONE)


def nave_bay(w, depth=6.0):
    """Tramo completo del costado: nave lateral, triforio, arbotante y claristorio."""
    m, c = Mesh(), w / 2
    m.wall(0, w, -2, 4.6, 0, [], WALL, 2)
    g.tracery(m, c, 1.45, 4.6, 9.4, 2.7, 0, 0, w, 12.8, 2, (), .55, WALL)
    g.tracery(m, c, 1.85, 14.2, 15.0, 3.4, 0, 0, w, LOW - .3, 3, (), .5, WALL)
    m.wall(0, w, 12.8, 14.2, 0, [], WALL, 2)
    if not g.far():
        ring_of(m, c, 10.3, .58, .42)
        for x, z in ((c - .7, 15.3), (c + .7, 15.3), (c, 16.6)):
            ring_of(m, x, z, .58, .4)
    for z in (4.0, 13.2):
        m.sweep([(0, z), (.16, z + .06), (.2, z + .2), (0, z + .4)], [(0, 0), (w, 0)], STONE, caps=False)
    m.sweep([(.5, -2), (.5, .5), (.3, .8), (.3, 1.6), (0, 2)], [(0, 0), (w, 0)], STONE, caps=False)
    crenel(m, 0, w, LOW, 0, 3)
    m.face([(0, .3, LOW + .3), (w, .3, LOW + .3), (w, depth, LOW + 1.9), (0, depth, LOW + 1.9)], LEAD)
    m.add(clerestory(w, depth))
    # estribo escalonado, con hornacina, remate y pináculo
    m_steps = ((-2, 5, 4.2), (5, 12.6, 3.7), (12.6, 19.2, 3.1), (19.2, 23.6, 2.5))
    for i, (z0, z1, d) in enumerate(m_steps):
        m.box(-.8, .8, -d, 0, z0, z1, WALL, "bdt")
        if i < 3:
            e = m_steps[i + 1][2]
            m.face([(-.8, -d, z1), (.8, -d, z1), (.8, -e, z1 + .9), (-.8, -e, z1 + .9)], SLATE)
    niche(m, 0, -2.5, 19.8, 2.9, 1.0)
    gablet(m, 0, -2.6, 0, 23.6, .9, 2.0)
    m.box(-.62, .62, -.5, .75, 21, 28.6, WALL, "dt")
    m.sweep([(0, 28.4), (.14, 28.5), (.14, 28.75), (0, 28.8)], [(-.62, -.5), (.62, -.5), (.62, .75), (-.62, .75)], STONE, closed=True, caps=False)
    pyramid(m, 0, .12, 28.8, .66, 3.6, SLATE)
    g.crocket(m, 0, .12, 32.4, .24)
    flyer(m, 0, .7, depth, 26.6, 30.6)
    return m


def rose(m, x, z, r, y, x0, x1, z0, z1, petals=16, depth=.6):
    """Rosetón con radios, lóbulos y corona, en un paño x0..x1, z0..z1."""
    n = 24 if g.far() else 48
    at = lambda q, rr, d=0.0: (x + rr * math.cos(q), y + d, z + rr * math.sin(q))  # noqa: E731
    m.wall(x0, x1, z0, z1, y, [(x - r, x + r, z - r, z + r)], WALL, 9 if g.far() else 1.4)
    for i in range(n):
        a, b = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n

        def out(q):
            s = r / max(abs(math.cos(q)), abs(math.sin(q)))
            return at(q, s)
        m.face([at(a, r), out(a), out(b), at(b, r)], WALL)
        m.face([at(a, r), at(b, r), at(b, r, depth), at(a, r, depth)], STONE)
    for d, mat in ((depth, GLASS), (depth + .3, DARK)):
        m.face([at(2 * math.pi * i / n, r, d) for i in range(n)], mat)
    for rr, t in ((r + .15, .2), (r * .92, .1), (r * .42, .13), (r * .14, .12)):
        m.tube([at(2 * math.pi * i / n, rr, depth * (.0 if rr > r else .7)) for i in range(n + 1)], t, STONE, 4)
    for i in range(petals):
        q = 2 * math.pi * i / petals
        m.tube([at(q, r * .42, depth * .7), at(q, r * .8, depth * .7)], .085, STONE, 4)
        if g.far():
            continue
        h = math.pi / petals
        m.tube([at(q + h + h * math.cos(t), r * (.8 + .11 * math.sin(t)), depth * .7) for t in (math.pi * j / 6 for j in range(7))], .07, STONE, 4)
        if i % 2 == 0:
            m.tube([at(q, r * .14, depth * .7), at(q, r * .42, depth * .7)], .07, STONE, 4)
            m.tube([(x + r * .31 * math.cos(q + h) + r * .1 * math.cos(t), y + depth * .7, z + r * .31 * math.sin(q + h) + r * .1 * math.sin(t)) for t in (2 * math.pi * j / 8 for j in range(9))], .05, STONE, 4)


def porch(m, c, half, spring, rise, base, apex, wide, yf, doors=2):
    """Portada abocinada bajo gablete: arquivoltas, columnillas, tímpano y puertas."""
    curve = [(c - half, 0), *g.pointed(c, half, spring, rise, 9), (c + half, 0)]
    top = lambda x: base + (apex - base) * (1 - abs(x - c) / wide)  # noqa: E731
    for s in (-1, 1):  # machones y faldones a los lados del arco
        a, b = sorted((c + s * half, c + s * wide))
        m.face([(a, yf, -2), (b, yf, -2), (b, yf, top(b)), (a, yf, top(a))], WALL)
    for (ax, az), (bx, bz) in zip(curve[1:-1], curve[2:-1]):
        m.face([(ax, yf, az), (bx, yf, bz), (bx, yf, top(bx)), (ax, yf, top(ax))], WALL)
    orders = 2 if g.far() else 5
    step = min(.32, half * .1)
    deep = (-yf - .3) / orders
    for i in range(orders):  # arquivoltas
        r0, r1 = 1 - step * i / half, 1 - step * (i + 1) / half
        y0, y1 = yf + deep * i, yf + deep * (i + 1)
        p0, p1 = ([(c + (x - c) * r, z if z <= spring else spring + (z - spring) * r) for x, z in curve] for r in (r0, r1))
        for (a, b), (d, e), (p, q), (r, s) in zip(p0, p0[1:], p1, p1[1:]):
            m.face([(a, y0, b), (a, y1, b), (d, y1, e), (d, y0, e)], STONE)
            m.face([(a, y1, b), (p, y1, q), (r, y1, s), (d, y1, e)], STONE)
        if not g.far():
            m.tube([(x, y1 - .06, z) for x, z in p0[1:-1]], .09, STONE, 5)
            for s in (-1, 1):
                m.lathe([(.16, .4), (.16, .6), (.1, .7), (.1, spring - .5), (.2, spring - .1), (.2, spring + .05)], (c + s * half * r0 - s * .12, y1 - .08), STONE, 8)
    r = 1 - step * orders / half
    back = [(c + (x - c) * r, -.3, z if z <= spring else spring + (z - spring) * r) for x, z in curve]
    m.face(back, STONE)
    q = half * r
    for i in range(doors):
        a, b = c - q + 2 * q * i / doors + .14, c - q + 2 * q * (i + 1) / doors - .14
        m.box(a, b, -.42, -.3, 0, spring * .78, "roble", "bd")
        if not g.far():
            for j in range(1, 6):
                m.box(a + (b - a) * j / 6 - .02, a + (b - a) * j / 6 + .02, -.46, -.42, 0, spring * .78, "roble", "btd")
            for zz in (.8, spring * .55):
                m.box(a + .05, b - .05, -.47, -.42, zz, zz + .09, "hierro", "b")
    m.box(c - q, c + q, -.5, -.3, spring * .78, spring * .88, STONE, "b")
    if not g.far():
        n = max(3, round(q * 2.4))
        for i in range(n):  # figuras neutras del tímpano
            k.statue(m, c - q * .8 + 1.6 * q * i / max(1, n - 1), -.45, spring * .9, 1.0, STONE, 5)
    for s in (-1, 1):  # albardilla y cardinas
        a, b = (c + s * wide, base), (c, apex)
        m.tube([(a[0], yf - .02, a[1]), (b[0], yf - .02, b[1])], .2, STONE, 5)
        for i in range(0 if g.far() else 9):
            t = (i + .5) / 9
            g.crocket(m, a[0] + (b[0] - a[0]) * t, yf, a[1] + (b[1] - a[1]) * t + .28, .2)
        f = [(c + s * wide, yf, base), (c + s * wide, 0, base), (c, 0, apex), (c, yf, apex)]
        m.face(f if s > 0 else f[::-1], SLATE)
    g.octa(m, c, yf, [(.12, apex), (.1, apex + .7), (.38, apex + .8), (.38, apex + 1), (.1, apex + 1.15), (.01, apex + 1.7)])
    if not g.far():
        ring_of(m, c, spring + rise + (apex - spring - rise) * .32, (apex - spring - rise) * .2, yf - .03, 3)


def tower_buttress(m, x, w, d, top, tiers, spire):
    """Contrafuerte de la portada: hornacinas superpuestas con gablete y remate ochavado."""
    marks = [-2, *tiers, top]
    for i, (z0, z1) in enumerate(zip(marks, marks[1:])):
        e = d - .45 * i
        m.box(x - w / 2, x + w / 2, -e, 1, z0, z1, WALL, "bdt")
        m.face([(x - w / 2, -e, z1), (x + w / 2, -e, z1), (x + w / 2, -e + .45, z1 + .5), (x - w / 2, -e + .45, z1 + .5)], STONE)
        if i:
            niche(m, x, -e, z0 + .9, min(3.2, (z1 - z0) * .6), w * .55)
            gablet(m, x, -e - .35, -e + .9, z1 - 1.2, w * .5, 2.2)
            for s in (-1, 1):
                if not g.far():
                    m.lathe([(.12, z0 + .6), (.09, z0 + .8), (.09, z1 - 1.6), (.16, z1 - 1.3)], (x + s * w * .46, -e - .05), STONE, 6)
    r, h = w * .5, spire[0]
    y = -d * .28
    g.octa(m, x, y, [(r, top - .5), (r, top + h - .5), (r * 1.16, top + h - .3), (r * 1.16, top + h), (r * .95, top + h + .1)])
    if spire[2]:  # corona de gabletes
        g.around(m, x, y, r * 1.04, lambda f, i: f.polygon([(-r * .4, top + h), (r * .4, top + h), (0, top + h + r * 1.3)], -.05, .1, STONE))
        g.around(m, x, y, r, lambda f, i: g.strips(f, -r * .36, r * .36, top + .3, top + h - .6, 0, 1))
    g.octa(m, x, y, [(r * .95, top + h + .1), (.05, top + h + spire[1])], SLATE)
    g.crocket(m, x, y, top + h + spire[1] + .1, .25)


def north_front():
    """Portada del crucero norte, de 28 m: triple portal, galerías, rosetón y gablete."""
    m, w = Mesh(), 2 * ARM
    c, inner = w / 2, 7.4
    bays = ((.6, c - inner), (c - inner, c + inner), (c + inner, w - .6))
    porch(m, c, 3.7, 5.6, 5.0, 7.6, 16.6, 6.3, -3.6)
    for a, b in (bays[0], bays[2]):
        porch(m, (a + b) / 2, 1.85, 4.6, 2.9, 6.6, 11.6, 3.2, -3.3, 1)
    m.wall(0, w, -2, 11.4, 0, [], WALL, 3)
    for i, (a, b) in enumerate(bays):
        mid, n = (a + b) / 2, 3 if i == 1 else 1
        # orden de lancetas bajo arcos
        span = (b - a) / n
        for j in range(n):
            q = a + span * (j + .5)
            g.tracery(m, q, .62 if n > 1 else .75, 12.2, 15.2, 1.5, .5, a + span * j, a + span * (j + 1), 18.4, 1, (), .5, WALL)
        m.wall(a, b, 11.4, 12.2, .5, [], WALL, 3)
        if n == 1:
            for s in (-1, 1):
                niche(m, mid + s * 1.7, .5, 12.4, 2.7, .8)
        else:
            for s in (-1, 1):
                for u in (.12, .3):
                    m.lathe([(.14, 11.6), (.1, 11.9), (.1, 15.6), (.18, 15.9)], (mid + s * (span / 2 + u), .35), STONE, 6)
        # galería de arquillos
        n = 8 if i == 1 else 4
        span = (b - a) / n
        g.wall_with(m, a, b, 18.4, 21.9, 0, [(a + span * j + .2, a + span * (j + 1) - .2, 18.9, 21.2) for j in range(n)], .7, STONE)
        m.face([(a, .7, 18.9), (b, .7, 18.9), (b, .7, 21.2), (a, .7, 21.2)], DARK)
        for j in range(n):
            if not g.far():
                g.light_head(m, a + span * j + .2, a + span * (j + 1) - .2, 21.2, .1, .1)
                ring_of(m, a + span * (j + .5), 20.55, .2, .15, 3)
        for z in (18.3, 21.8):
            m.sweep([(0, z), (.2, z + .08), (.24, z + .25), (0, z + .4)], [(a, 0), (b, 0)], STONE, caps=False)
    m.wall(0, w, 11.4, 18.4, .52, [(.6, w - .6, 11.4, 18.4)], WALL, 4)
    # rosetón y gablete
    a, b = bays[1]
    rose(m, c, 27.4, 4.95, .4, a, b, 22.2, EAVES)
    if not g.far():
        for sx in (-1, 1):
            for sz in (-1, 1):
                ring_of(m, c + sx * 5.6, 27.4 + sz * 4.0, .72, .36, 4)
    g.band(m, a, b, EAVES - .1, EAVES + 1.3, .3, 16)
    apex, z0 = 44.4, EAVES + 1.3
    m.polygon([(a + .4, z0), (b - .4, z0), (c, apex)], .3, .9, WALL, True)
    for s in (-1, 1):
        x0 = c + s * (inner - .2)
        m.tube([(x0, .25, z0), (c, .25, apex + .2)], .26, STONE, 5)
    if not g.far():
        for x, z, r in ((c, 41.2, 1.0), (c - 1.55, 38.6, 1.25), (c + 1.55, 38.6, 1.25), (c, 36.1, 1.0), (c - 3.6, 35.7, 1.0), (c + 3.6, 35.7, 1.0)):
            ring_of(m, x, z, r, .24, 4)
        for i in range(17):
            x = c + (i - 8) * .74
            m.box(x - .05, x + .05, .16, .3, z0, min(35.4, apex - abs(x - c) * 1.45), STONE, "bd")
    g.octa(m, c, .5, [(.2, apex), (.16, apex + 1), (.6, apex + 1.2), (.6, apex + 1.5), (.15, apex + 1.7), (.02, apex + 2.8)])
    # naves laterales: antepecho y arbotantes en el plano de la fachada
    for s, (a, b) in ((-1, bays[0]), (1, bays[2])):
        crenel(m, a, b, 22, .2, 3)
        f = Mesh()
        flyer(f, 0, .6, 6.0, 26.2, 32.2, 3.4, .8)
        m.add(f, Matrix.Translation((c + s * (inner + 6), .9, 0)) @ Matrix.Rotation(math.pi / 2 * s, 4, "Z"))
    for s in (-1, 1):
        tower_buttress(m, c + s * inner, 2.1, 4.2, 33.4, (7.4, 16, 24.6), (6.4, 9.6, True))
        tower_buttress(m, c + s * (ARM - .9), 2.4, 4.0, 26.4, (7.4, 16), (5.2, 6.2, False))
    return m


def south_front():
    """Hastial sur, casi oculto por el claustro. Simplificado y estimado."""
    m, w = Mesh(), 2 * ARM
    c = w / 2
    m.wall(0, w, -2, 21, 0, [], WALL, 6)
    crenel(m, 0, w, 21, 0, 12)
    rose(m, c, 27, 4.8, .1, c - 7, c + 7, 21, EAVES)
    m.polygon([(c - 7, EAVES), (c + 7, EAVES), (c, RIDGE + 1.4)], .1, .7, WALL, True)
    for s in (-1, 1):
        g.octa(m, c + s * 7.2, .4, [(1.3, -2), (1.3, 37), (1.5, 37.2), (1.5, 37.6), (1.2, 37.7), (.05, 43)], WALL)
        g.octa(m, c + s * 13.4, .4, [(1.2, -2), (1.2, 25), (1.4, 25.2), (1.4, 25.6), (1.1, 25.7), (.05, 30)], WALL)
    return m


def tower_face(half=5.4):
    """Una cara de las torres occidentales (68,7 m): gótico de Hawksmoor con frontón y reloj."""
    m = Mesh()
    a = half
    m.wall(-a, a, -2, 8, 0, [], WALL, 3)
    g.tracery(m, 0, 1.9, 8, 14, 3, 0, -a, a, 19.6, 3, (), .7, WALL)
    g.band(m, -a, a, 19.6, 21, 0, 9)
    g.tracery(m, 0, 1.7, 22.2, 27.8, 2.7, 0, -a, a, 32, 3, (), .7, WALL)
    m.wall(-a, a, 21, 22.2, 0, [], WALL, 3)
    g.band(m, -a, a, 32, 33.4, 0, 9)
    m.wall(-a, a, 33.4, 42.2, 0, [], WALL, 2)
    # reloj bajo frontón partido
    m.sweep([(0, 40.6), (.5, 40.9), (.6, 41.3), (0, 41.5)], [(-3.3, 0), (3.3, 0)], STONE)
    n = 24
    m.polygon([(1.75 * math.cos(2 * math.pi * i / n), 37.6 + 1.75 * math.sin(2 * math.pi * i / n)) for i in range(n)], -.2, 0, STONE)
    m.polygon([(1.5 * math.cos(2 * math.pi * i / n), 37.6 + 1.5 * math.sin(2 * math.pi * i / n)) for i in range(n)], -.24, -.2, "azul_prusia")
    for i in range(0 if g.far() else 12):
        q = math.pi * i / 6
        m.box(1.28 * math.cos(q) - .06, 1.28 * math.cos(q) + .06, -.27, -.24, 37.54 + 1.28 * math.sin(q), 37.66 + 1.28 * math.sin(q), "dorado", "b")
    m.box(-.05, .05, -.28, -.24, 37.6, 38.7, "dorado", "b")
    m.box(0, .8, -.28, -.24, 37.55, 37.65, "dorado", "b")
    m.polygon([(-3.4, 41.5), (3.4, 41.5), (0, 43.6)], -.45, 0, STONE)
    # campanario con dos lancetas de lamas
    for s in (-1, 1):
        x0, x1 = sorted((0, s * a))
        g.tracery(m, s * 1.75, 1.05, 45.2, 52.6, 2, 0, x0, x1, 56.2, 1, (), .7, WALL, door=DARK)
        for i in range(0 if g.far() else 12):
            m.box(s * 1.75 - 1, s * 1.75 + 1, .25, .65, 45.5 + .62 * i, 45.6 + .62 * i, "plomo", "b")
    m.wall(-a, a, 42.2, 45.2, 0, [], WALL, 2)
    g.band(m, -a, a, 56.2, 57.6, 0, 9)
    crenel(m, -a, a, 58, 0, 5, 2.0)
    return m


def tower_corner():
    """Machón de esquina con recuadros y pináculo."""
    m = Mesh()
    prof = [(1.5, -2), (1.5, 1), (1.3, 1.4)]
    for z in (19.6, 32, 43.4, 56.2):
        prof += [(1.3, z), (1.5, z + .1), (1.5, z + .5), (1.25, z + .7)]
    g.octa(m, 0, 0, prof + [(1.25, 60.4), (1.5, 60.6), (1.5, 61), (1.1, 61.1)], WALL)
    g.spirelet(m, 0, 0, 61.1, 7.6, 1.05, rows=6)
    if not g.far():
        g.around(m, 0, 0, 1.25, lambda f, i: [g.strips(f, -.44, .44, a, b, 0, 1) for a, b in ((21, 31.4), (33.4, 42.8), (45, 55.6))] and None)
    return m


def west_end():
    """Fachada oeste entre torres: gran ventana de siete luces y porche. No se ve desde la calle."""
    m, w = Mesh(), 2 * 6.4
    m.wall(0, w, -2, 9, 0, [], WALL, 3)
    porch(m, w / 2, 2.4, 4.2, 3, 6.2, 9, 4.4, -1.6)
    g.band(m, 0, w, 9, 10.4, 0, 10)
    g.tracery(m, w / 2, 4.2, 10.8, 22, 5.4, 0, 0, w, 29.4, 7, (14.6, 18.4), .8, WALL)
    m.wall(0, w, 10.4, 10.8, 0, [], WALL, 3)
    g.band(m, 0, w, 29.4, 31, 0, 10)
    crenel(m, 0, w, 31.2, 0, 6)
    m.polygon([(0, 31.2), (w, 31.2), (w / 2, RIDGE + .5)], 2, 2.6, WALL, True)
    return m


def chapel(r, n_sides=8):
    """Capilla radial ochavada, de dos pisos de ventanas."""
    m = Mesh()
    h = r * math.tan(math.pi / 8)

    def side(f, i):
        f.wall(-h, h, -2, 3.8, 0, [], WALL, 2)
        g.tracery(f, 0, min(1.25, h * .55), 3.8, 8.6, 2.1, 0, -h, h, 12, 2, (), .5, WALL)
        f.wall(-h, h, 12, 13.6, 0, [], WALL, 2)
        g.tracery(f, 0, min(1.3, h * .55), 13.6, 15.2, 2.2, 0, -h, h, LOW, 3, (), .5, WALL)
        for z in (3.2, 12.6):
            f.sweep([(0, z), (.16, z + .06), (.2, z + .2), (0, z + .4)], [(-h, 0), (h, 0)], STONE, caps=False)
        crenel(f, -h, h, LOW, 0, 3)
    g.around(m, 0, 0, r, side)
    m.face([(x, y, LOW + .4) for x, y in g.octagon(0, 0, r)], LEAD)
    for x, y in g.octagon(0, 0, r):
        a = math.atan2(y, x)
        f = Mesh()
        for z0, z1, d in ((-2, 5, 1.9), (5, 12.6, 1.5), (12.6, 20, 1.1)):
            f.box(-.5, .5, -d, 0, z0, z1, WALL, "bdt")
            f.face([(-.5, -d, z1), (.5, -d, z1), (.5, -d + .5, z1 + .8), (-.5, -d + .5, z1 + .8)], SLATE)
        f.box(-.45, .45, -.8, .2, 20, 23.4, WALL, "bd")
        pyramid(f, 0, -.3, 23.4, .52, 2.6, SLATE)
        m.add(f, Matrix.Translation((x, y, 0)) @ Matrix.Rotation(a + math.pi / 2, 4, "Z"))
    return m


# --- Capilla de Enrique VII ---------------------------------------------------------------------------------

LADY, L0, L1, LH = 11.2, 125.0, 147.2, 6.4


def lady_bay(w):
    """Tramo bajo: zócalo de recuadros, mirador de luces menudas y antepecho calado."""
    m = Mesh()
    m.wall(0, w, -2, 12.2, 0, [], STONE, 2.5)
    m.sweep([(.55, -2), (.55, .7), (.3, 1), (.3, 2.5), (.4, 2.6), (.4, 2.8), (0, 3)], [(0, 0), (w, 0)], STONE, caps=False)
    g.band(m, 0, w, 1.0, 2.5, -.3, 6)
    plan = [(1.05, 0), (w * .36, -1.05), (w * .64, -1.05), (w - 1.05, 0)]
    for (ax, ay), (bx, by) in zip(plan, plan[1:]):
        f, length = Mesh(), math.hypot(bx - ax, by - ay)
        g.wall_with(f, 0, length, 2.6, 11.2, 0, [(.1, length - .1, 3.6, 10.4)], .2, STONE)
        g.panes(f, .1, length - .1, 3.6, 10.4, 0, 3, (5.3, 7.0, 8.7), .2)
        g.strips(f, .05, length - .05, 2.7, 3.5, 0, 4)
        g.parapet(f, 0, length, 11.2, 0, 2, 1.2)
        m.add(f, face((ax, ay), (bx, by)))
    m.face([(x, y, 11.3) for x, y in plan], LEAD)
    g.strips(m, .5, 1.0, 3.2, 11.8, 0, 1)
    g.strips(m, w - 1.0, w - .5, 3.2, 11.8, 0, 1)
    g.parapet(m, 0, w, 12.2, 0, 4, 1.4)
    m.face([(0, .2, 12.6), (w, .2, 12.6), (w, 5, 13.6), (0, 5, 13.6)], LEAD)
    return m


def lady_clerestory(w):
    m = Mesh()
    g.tracery(m, w / 2, w * .36, 14.6, 18.6, 2.6, 0, 0, w, 21.8, 5 if w > 5 else 3, (16.4,), .4)
    m.wall(0, w, 13, 14.6, 0, [], STONE, 2)
    g.band(m, 0, w, 21.8, 23, 0, 6)
    g.parapet(m, 0, w, 23, 0, 4, 1.4)
    return m


def lady_turret():
    """Torrecilla ochavada con hornacinas, cupulín conopial y arbotante calado."""
    m = Mesh()
    r = 1.12
    prof = [(r * 1.25, -2), (r * 1.25, .8), (r * 1.1, 1.1), (r * 1.1, 2.7), (r, 2.9)]
    for z in (7.2, 11.6, 15.6):
        prof += [(r, z), (r * 1.14, z + .1), (r * 1.14, z + .35), (r, z + .45)]
    g.octa(m, 0, 0, prof + [(r, 18), (r * 1.2, 18.2), (r * 1.2, 18.6), (r * 1.02, 18.7)])
    if not g.far():
        def dress(f, i):
            for a, b in ((3.1, 7), (12.2, 15.3), (16.2, 17.8)):
                g.strips(f, -.42, .42, a, b, 0, 2)
            if i in (0, 1, 7):
                niche(f, 0, 0, 8.2, 2.5, .62, False)
        g.around(m, 0, 0, r, dress)
    line = [(r * 1.02, 18.7), (r * 1.12, 19.3), (r * .98, 20.2), (r * .62, 21), (r * .3, 21.7), (.1, 22.7), (.3, 22.9), (.3, 23.1), (.01, 23.8)]
    g.octa(m, 0, 0, line)
    if not g.far():
        for i in range(8):
            q = math.pi / 8 + i * math.pi / 4
            for rr, z in ((r * 1.18, 19.6), (r * .92, 20.6), (r * .5, 21.4)):
                g.crocket(m, rr * math.cos(q), rr * math.sin(q), z, .15)
    flyer(m, 0, .8, 4.9, 15.4, 19.4, 2.6, .45, STONE)
    return m


def lady_ring(radius_x, radius_y):
    pts = [(L1 + radius_x * math.cos(math.radians(a)), radius_y * math.sin(math.radians(a))) for a in (90, 54, 18, -18, -54, -90)]
    return pts[::-1]


def roofs():
    """Cubiertas de plomo, linterna del crucero y rellenos."""
    m = Mesh()
    g.roof(m, (11, 0), (108, 0), VESSEL + .1, EAVES + .1, RIDGE, LEAD, (False, True), False)
    g.roof(m, (CROSS, -31.5), (CROSS, 32.4), VESSEL + .1, EAVES + .1, RIDGE, LEAD, (False, False), False)
    apse = [(108 + 7.2 * math.cos(math.radians(a)), 7.2 * math.sin(math.radians(a))) for a in (90, 54, 18, -18, -54, -90)]
    for a, b in zip(apse, apse[1:]):
        m.face([(*b, EAVES + .1), (*a, EAVES + .1), (106, 0, RIDGE)], LEAD)
    # linterna baja del crucero
    h = 7.7
    q = [(CROSS - h, -h), (CROSS + h, -h), (CROSS + h, h), (CROSS - h, h)]
    for a, b in zip(q, q[1:] + q[:1]):
        f, w = Mesh(), 2 * h
        holes = [(w / 2 + s * 3.4 - 1, w / 2 + s * 3.4 + 1, 38.6, 42.2) for s in (-1, 1)]
        g.wall_with(f, 0, w, 33, 43.4, 0, holes, .4, WALL)
        for o in holes:
            g.panes(f, *o, 0, 2, (), .4)
        crenel(f, 0, w, 43.6, 0, 7)
        m.add(f, face(a, b))
    pyramid(m, CROSS, 0, 44.4, h - .4, 4.8, LEAD)
    for x, y in q:
        g.octa(m, x, y, [(.9, 33), (.9, 45.4), (1.05, 45.6), (1.05, 46), (.05, 48.4)], WALL)
    # girola: relleno bajo entre las capillas
    n = [(91, 13.4), (101, 13.6), (101, 19), (112, 19), (124, 11), (126, 6)]
    plan = [(x, -y) for x, y in n] + n[::-1]
    g.prism(m, plan, -2, LOW - .4, WALL, LEAD)
    g.prism(m, [(69, -AISLE), (78, -AISLE), (78, AISLE), (69, AISLE)], -2, LOW + .4, WALL, LEAD)  # rincones del crucero
    # cuerpo de la capilla de Enrique VII
    hall = [(L0 - 2, -LH + .7), (L1, -LH + .7), *[(x - .7, y * .9) for x, y in lady_ring(6.2, LH)[1:-1]], (L1, LH - .7), (L0 - 2, LH - .7)]
    g.prism(m, hall, 12, 22.9, STONE, LEAD)
    for (ax, ay), (bx, by) in zip(lady_ring(6, LH - .2), lady_ring(6, LH - .2)[1:]):
        m.face([(ax, ay, 23.2), (bx, by, 23.2), (L1, 0, 24.6)], LEAD)
    f = [(L0 - 2, -LH, 23.2), (L1, -LH, 23.2), (L1, 0, 24.6), (L0 - 2, 0, 24.6)]
    m.face(f, LEAD)
    m.face([(x, -y, z) for x, y, z in f][::-1], LEAD)
    # interior de las torres occidentales
    for s in (-1, 1):
        g.prism(m, [(2.6, s * 11.8 - 3.9), (10.4, s * 11.8 - 3.9), (10.4, s * 11.8 + 3.9), (2.6, s * 11.8 + 3.9)], 0, 58.2, WALL, LEAD)
    return m


def chapter_house():
    """Sala capitular ochavada, con cubierta apuntada y arbotantes. Planta y alturas de LiDAR; detalle estimado."""
    m, r = Mesh(), 9.6
    h = r * math.tan(math.pi / 8)

    def side(f, i):
        f.wall(-h, h, -2, 6.6, 0, [], WALL, 3)
        g.tracery(f, 0, 2.6, 6.6, 13.4, 3.8, 0, -h, h, 19, 4, (), .6, WALL)
        g.band(f, -h, h, 19, 20.2, 0, 6)
        crenel(f, -h, h, 20.4, 0, 4)
    g.around(m, 0, 0, r, side)
    g.octa(m, 0, 0, [(r - .3, 21), (.2, 35), (.5, 35.3), (.02, 37)], LEAD)
    for x, y in g.octagon(0, 0, r):
        f = Mesh()
        f.box(-.9, .9, -1.6, 0, -2, 20, WALL, "bd")
        g.octa(f, 0, -.7, [(.75, 20), (.75, 23), (.9, 23.2), (.05, 27)])
        f.box(-.8, .8, -8.4, -6, -2, 12, WALL, "bdt")
        gablet(f, 0, -8.5, -6, 12, .95, 1.8)
        flyer(f, 0, -6, -1.5, 11.4, 16.6, 3, .8)
        m.add(f, Matrix.Translation((x, y, 0)) @ Matrix.Rotation(math.atan2(y, x) + math.pi / 2, 4, "Z"))
    return m


def weston_tower():
    """Weston Tower (Ptolemy Dean, 2018): estrella de plomo y vidrio con cubierta en punta. Planta real; alzado estimado."""
    m, n = Mesh(), 16
    star = lambda r0, r1: [((r0 if i % 2 else r1) * math.cos(2 * math.pi * i / n), (r0 if i % 2 else r1) * math.sin(2 * math.pi * i / n)) for i in range(n)]  # noqa: E731
    plan = star(3.1, 4.3)
    for (ax, ay), (bx, by) in zip(plan, plan[1:] + plan[:1]):
        f, w = Mesh(), math.hypot(bx - ax, by - ay)
        g.wall_with(f, 0, w, -2, 18.6, 0, [(.35, w - .3, a, a + 4.6) for a in (2, 7.4, 12.8)], .15, LEAD)
        for a in (2, 7.4, 12.8):
            g.panes(f, .35, w - .3, a, a + 4.6, 0, 2, (a + 2.3,), .15, heads=False)
        m.add(f, face((ax, ay), (bx, by)))
    top = star(3.5, 4.8)
    for a, b in zip(top, top[1:] + top[:1]):
        m.face([(*a, 18.6), (*b, 18.6), (0, 0, 23.4)], LEAD)
        m.face([(*b, 18.6), (*a, 18.6), (0, 0, 18.5)], LEAD)
    m.lathe([(.12, 23), (.08, 24.6), (.01, 25)], (0, 0), LEAD, 5)
    return m


def abbey(define, put):
    n = 10
    step = (NAVE[1] - NAVE[0]) / n
    define("nave", nave_bay(step), face((NAVE[1], AISLE), (NAVE[0], AISLE)))
    for i in range(1, n):
        put("nave", face((NAVE[1], AISLE), (NAVE[0], AISLE), step * i))
    define("nave_lisa", plain(lambda: nave_bay(step)), face((NAVE[0], -AISLE), (NAVE[1], -AISLE)))
    for i in range(1, n):
        put("nave_lisa", face((NAVE[0], -AISLE), (NAVE[1], -AISLE), step * i))
    # brazos del crucero
    n, length = 3, FRONT - AISLE
    arm = length / n
    make = lambda: nave_bay(arm, ARM - VESSEL)  # noqa: E731
    for j, (a, b, name) in enumerate((((CROSS - ARM, FRONT), (CROSS - ARM, AISLE), "brazo"), ((CROSS + ARM, AISLE), (CROSS + ARM, FRONT), "brazo"),
                                      ((CROSS - ARM, -AISLE), (CROSS - ARM, -FRONT), "brazo_liso"), ((CROSS + ARM, -FRONT), (CROSS + ARM, -AISLE), "brazo_liso"))):
        for i in range(n):
            if i == 0 and j in (0, 2):
                define(name, make() if j == 0 else plain(make), face(a, b))
            else:
                put(name, face(a, b, arm * i))
    # claristorio del presbiterio y del ábside
    a, b, n = (108, VESSEL), (CROSS + 7.6, VESSEL), 3
    step = (a[0] - b[0]) / n
    define("claristorio", clerestory(step, 0, 19), face(a, b))
    for i in range(1, n):
        put("claristorio", face(a, b, step * i))
    for i in range(n):
        put("claristorio", face((b[0], -VESSEL), (a[0], -VESSEL), step * i))
    # rincones entre la nave y el crucero
    for s in (-1, 1):
        for p, q in (((CROSS - 7, s * 7), (NAVE[1], s * 7)), ((CROSS - 7, s * AISLE), (CROSS - 7, s * 7)), ((CROSS + 7, s * 7), (CROSS + 7, s * AISLE))):
            p, q = (p, q) if s > 0 else (q, p)
            put("claristorio", face(p, q, 0, 0, math.dist(p, q) / step))
    ring = [(108 + 7 * math.cos(math.radians(q)), 7 * math.sin(math.radians(q))) for q in (-90, -54, -18, 18, 54, 90)]
    for p, q in zip(ring, ring[1:]):
        put("claristorio", face(p, q, 0, 0, math.dist(p, q) / step))
    define("portada_norte", north_front(), face((CROSS + ARM, FRONT), (CROSS - ARM, FRONT)))
    define("hastial_sur", south_front(), face((CROSS - ARM, -FRONT - .4), (CROSS + ARM, -FRONT - .4)))
    # torres occidentales
    first = True
    for s in (-1, 1):
        core = Matrix.Translation((6.5, s * 11.8, 0))
        for i in range(4):
            q = core @ Matrix.Rotation(math.pi / 2 * i, 4, "Z")
            f, c = q @ Matrix.Translation((0, -5.4, 0)), q @ Matrix.Translation((5.2, -5.2, 0))
            if first:
                define("torre", tower_face(), f)
                define("torre_esquina", tower_corner(), c)
            else:
                put("torre", f)
                put("torre_esquina", c)
            first = False
    define("oeste", west_end(), face((.8, 6.4), (.8, -6.4)))
    define("capilla_radial", chapel(6.6), Matrix.Translation((107.4, 14.2, 0)))
    for x, y in ((107.4, -14.2), (117.6, 9.2), (117.6, -9.2)):
        put("capilla_radial", Matrix.Translation((x, y, 0)))
    # capilla de Enrique VII
    n = 4
    step = (L1 - L0) / n
    sides = [(face((L1, LADY), (L0, LADY), step * i), 1) for i in range(n)] + [(face((L0, -LADY), (L1, -LADY), step * i), 1) for i in range(n)]
    out = lady_ring(10.8, LADY)
    sides += [(face(p, q, 0, 0, math.dist(p, q) / step), 0) for p, q in zip(out, out[1:])]
    define("enrique_bajo", lady_bay(step), sides[0][0])
    for matrix, _ in sides[1:]:
        put("enrique_bajo", matrix)
    high = [face((L1, LH), (L0, LH), step * i) for i in range(n)] + [face((L0, -LH), (L1, -LH), step * i) for i in range(n)]
    ring = lady_ring(6.2, LH)
    high += [face(p, q, 0, 0, math.dist(p, q) / step) for p, q in zip(ring, ring[1:])]
    define("enrique_alto", lady_clerestory(step), high[0])
    for matrix in high[1:]:
        put("enrique_alto", matrix)
    spots = [(L0 + step * i, s * LADY, math.pi if s > 0 else 0) for s in (1, -1) for i in range(n)]
    spots += [(x, y, math.atan2(y, x - L1) + math.pi / 2) for x, y in out]
    for i, (x, y, q) in enumerate(spots):
        matrix = Matrix.Translation((x, y, 0)) @ Matrix.Rotation(q, 4, "Z")
        define("enrique_torrecilla", lady_turret(), matrix) if i == 0 else put("enrique_torrecilla", matrix)
    define("cubiertas", roofs(), Matrix())
    define("sala_capitular", plain(chapter_house), Matrix.Translation((104.6, -40.5, 0)))
    define("weston", weston_tower(), Matrix.Translation((104.2, -25.2, 0)))
