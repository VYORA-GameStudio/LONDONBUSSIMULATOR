"""Piezas clásicas del kit: ventanas, orden corintio, frontones, balaustradas, urnas y cartelas."""
import math

from mathutils import Matrix, Vector

from mesh import Mesh

STONE, WALL, RUSTIC, VERM = "piedra_lisa", "piedra_sillar", "piedra_rustica", "piedra_vermiculada"
FRAME, GLASS, DARK, BLIND, LEAD, OAK, IRON = "marco", "vidrio", "interior", "estor", "plomo", "roble", "hierro"
GRANITE = "granito"


class Detail:
    """far=True genera la versión lejana: misma silueta y huecos, sin talla menuda."""
    far = False


def window(m, x, z0, z1, width, y, rng, cols=3, rows=6, frame=FRAME, arch=False):
    """Ventana de guillotina hundida en y: marco, parteluces, vidrio y fondo con estor a altura variable."""
    a, b, t = x - width / 2, x + width / 2, 0.06
    for box in ((a, a + t, z0, z1), (b - t, b, z0, z1), (a, b, z0, z0 + 0.09), (a, b, z1 - t, z1)):
        m.box(box[0], box[1], y, y + 0.08, box[2], box[3], frame, "b")
    mid = (z0 + z1) / 2
    if Detail.far:
        cols = rows = 1
    m.box(a + t, b - t, y - 0.005, y + 0.05, mid - 0.03, mid + 0.03, frame, "blr")
    for i in range(1, cols):
        c = a + width * i / cols
        m.box(c - 0.014, c + 0.014, y + 0.02, y + 0.05, z0, z1, frame, "btd")
    for i in range(1, rows):
        c = z0 + (z1 - z0) * i / rows
        if abs(c - mid) > 0.05:
            m.box(a, b, y + 0.02, y + 0.05, c - 0.014, c + 0.014, frame, "blr")
    g = y + 0.045
    m.face([(a, g, z0), (b, g, z0), (b, g, z1), (a, g, z1)], GLASS)
    r = y + 0.55
    m.face([(a, r, z0), (b, r, z0), (b, r, z1), (a, r, z1)], DARK)
    m.reveal((a, b, z0, z1), y + 0.06, 0.5, DARK)
    if (drop := rng.choice((0, 0, 0.2, 0.35, 0.5, 1))) and not arch:
        k = y + 0.12
        m.face([(a, k, z1 - (z1 - z0) * drop), (b, k, z1 - (z1 - z0) * drop), (b, k, z1), (a, k, z1)], BLIND)


def baluster(m, x, y, z0, z1, seg=8):
    h = z1 - z0
    if Detail.far:
        m.lathe([(0.08, z0), (0.08, z1)], (x, y), STONE, 4)
        return
    shape = ((0.085, 0), (0.085, 0.07), (0.05, 0.1), (0.062, 0.16), (0.098, 0.3), (0.085, 0.44), (0.045, 0.68), (0.045, 0.78), (0.07, 0.83), (0.05, 0.88), (0.085, 0.93), (0.085, 1))
    m.lathe([(r, z0 + h * t) for r, t in shape], (x, y), STONE, seg)


def rail_profile(z, depth):
    d = depth / 2
    return [(d - 0.03, z), (d + 0.03, z + 0.05), (d + 0.06, z + 0.16), (d + 0.06, z + 0.24), (d, z + 0.28), (-d, z + 0.28)]


def _leaf(m, base, out, side, height, width, curl):
    """Hoja de acanto: sube pegada al cesto y la punta cae hacia fuera; borde lobulado y nervio."""
    if Detail.far:
        return
    up, rows = Vector((0, 0, 1)), []
    path = ((0, 0), (.02, .3), (.05, .58), (.2, .8), (.55, .95), (.9, .97), (1.08, .84))
    wide = (.82, 1.02, .9, 1.04, .84, .66, .16)
    for (o, h), w in zip(path, wide):
        rows.append([base + out * (.015 + curl * o + .03 * (abs(k) < .1) - .035 * (abs(k) > .9)) + side * (width * w / 2 * k) + up * (height * h - .03 * (abs(k) > .9)) for k in (-1, -.5, 0, .5, 1)])
    m.grid(rows, STONE)


def _volute(m, center, out, radius, depth):
    """Voluta de esquina en espiral, vista de canto."""
    if Detail.far:
        return
    up, points = Vector((0, 0, 1)), []
    for i in range(20):
        t = i / 19
        r, a = radius * (1 - 0.8 * t), math.pi * 1.15 - t * math.pi * 3.2
        points.append(center + out * (r * math.cos(a)) + up * (r * math.sin(a)))
    m.tube(points, lambda t: depth * (1 - 0.45 * t), STONE, 5)
    start = points[0]
    m.tube([start - out * radius * 0.9 - up * radius * 1.5, start - up * radius * 0.6 - out * radius * 0.25, start], depth * 0.9, STONE, 5)


def capital(m, x, y, z0, height, radius, pilaster=0.0):
    """Capitel corintio. Con `pilaster` (ancho) hace la versión plana adosada."""
    c = Vector((x, y, z0))
    leaves = height * 0.78
    if pilaster:
        half = pilaster / 2
        m.sweep([(0, z0), (0.02, z0 + 0.04), (0, z0 + 0.08), (0.02, z0 + leaves), (0.07, z0 + leaves + 0.03)], [(x - half, y + 0.25), (x - half, y), (x + half, y), (x + half, y + 0.25)], STONE, caps=False)
        front, sides = Vector((0, -1, 0)), ((Vector((-1, 0, 0)), -1), (Vector((1, 0, 0)), 1))
        for row, (n, h, shift) in enumerate(((3, 0.36, 0.0), (2, 0.6, 0.0))):
            for i in range(n):
                px = x + pilaster * ((i + 0.5) / n - 0.5)
                _leaf(m, Vector((px, y, z0 + 0.05)), front, Vector((1, 0, 0)), height * h, pilaster / 3 * 1.12, 0.13 + 0.04 * row)
        for normal, s in sides:
            _leaf(m, Vector((x + s * half, y + 0.12, z0 + 0.05)), normal, Vector((0, s, 0)), height * 0.42, 0.24, 0.12)
        corners = [Vector((s * 0.72, -0.72, 0)) for s in (-1, 1)]
        for k in corners:
            _volute(m, Vector((x + (half - 0.02) * (1 if k.x > 0 else -1), y + 0.02, z0 + leaves - 0.06)) + k * 0.13, k.normalized(), 0.15, 0.045)
        a = half + 0.13
        path = [(x - a, y + 0.25), (x - a, y - 0.13)] + [(x - a + 2 * a * t, y - 0.13 + 0.09 * math.sin(math.pi * t)) for t in (0.25, 0.5, 0.75)] + [(x + a, y - 0.13), (x + a, y + 0.25)]
    else:
        m.lathe([(radius, z0), (radius + 0.035, z0 + 0.03), (radius + 0.035, z0 + 0.07), (radius, z0 + 0.1), (radius * 0.98, z0 + leaves * 0.7), (radius * 1.18, z0 + leaves + 0.03)], (x, y), STONE, 20)
        for row, (h, turn) in enumerate(((0.36, 0), (0.62, math.pi / 8))):
            for i in range(8):
                a = turn + i * math.pi / 4
                out = Vector((math.cos(a), math.sin(a), 0))
                _leaf(m, c + out * radius * 0.96 + Vector((0, 0, 0.08)), out, Vector((-out.y, out.x, 0)), height * h, radius * 0.82, 0.15 + 0.05 * row)
        for i in range(4):
            a = math.pi / 4 + i * math.pi / 2
            out = Vector((math.cos(a), math.sin(a), 0))
            _volute(m, c + out * (radius * 1.3) + Vector((0, 0, leaves - 0.1)), out, 0.18, 0.055)
        s, path = radius * 1.36, []
        for i in range(4):  # ábaco de lados cóncavos
            a, b = math.pi * (0.25 + i * 0.5), math.pi * (0.75 + i * 0.5)
            p, q = Vector((math.cos(a), math.sin(a))) * s * 1.36, Vector((math.cos(b), math.sin(b))) * s * 1.36
            for t in (0, 0.25, 0.5, 0.75):
                v = p.lerp(q, t) * (1 - 0.13 * math.sin(math.pi * t))
                path.append((x + v.x, y + v.y))
    top = z0 + height
    profile = [(-0.05, top - height * 0.17), (0, top - height * 0.16), (0.02, top - height * 0.09), (0.045, top - height * 0.05), (0.045, top)]
    m.sweep(profile, path, STONE, closed=not pilaster, caps=False)


def column(m, x, y, z0, z1, radius, seg=28, flutes=0):
    """Columna corintia lisa con basa ática, éntasis y capitel."""
    cap = radius * 2.25
    if Detail.far:
        seg, flutes = 10, 0
    m.box(x - radius * 1.38, x + radius * 1.38, y - radius * 1.38, y + radius * 1.38, z0, z0 + 0.16, STONE, "d")
    r, b = radius, z0 + 0.16
    base = [(1.36, 0), (1.4, .05), (1.36, .12), (1.22, .15), (1.12, .2), (1.1, .25), (1.18, .29), (1.23, .33), (1.18, .38), (1.06, .4), (1.0, .5)]
    shaft = [(r * (1 - 0.14 * t ** 1.8), b + 0.5 + (z1 - cap - b - 0.5) * t) for t in (0.12, 0.3, 0.5, 0.7, 0.85, 1)]
    if flutes:
        m.lathe([(r * k, b + h) for k, h in base], (x, y), STONE, seg)
        n = flutes * 4
        rows = []
        for i, (radius_, z) in enumerate([(r, b + .5), (r, b + .62)] + shaft):
            cut = 0 if i == 0 else .045
            rows.append([(x + (radius_ - cut * (0, .7, 1, .7)[k % 4]) * math.cos(2 * math.pi * k / n), y + (radius_ - cut * (0, .7, 1, .7)[k % 4]) * math.sin(2 * math.pi * k / n), z) for k in range(n)])
        m.grid(rows, STONE, close=True, smooth=False)
    else:
        m.lathe([(r * k, b + h) for k, h in base] + shaft, (x, y), STONE, seg)
    capital(m, x, y, z1 - cap, cap, r * 0.86)


def pilaster(m, x, width, y, depth, z0, z1, cap=1.2):
    a, b = x - width / 2, x + width / 2
    plan = [(a, y + depth), (a, y), (b, y), (b, y + depth)]
    m.sweep([(0.11, z0), (0.11, z0 + .16), (0.09, z0 + .18), (0.11, z0 + .26), (0.05, z0 + .33), (0.07, z0 + .42), (0, z0 + .47)], plan, STONE, caps=False)
    h = z1 - cap
    zs = [z0 + 0.47 + (h - z0 - 0.47) * i / 7 for i in range(8)]
    m.sweep([(0, z) for z in zs], plan, STONE, caps=False)
    capital(m, x, y, h, cap, 0, width)


def pediment(m, x, z, width, y, depth, curved):
    """Frontón de ventana sobre ménsulas, triangular o curvo; z es la base."""
    half = width / 2
    m.sweep([(0, z), (0.05, z + 0.03), (0.09, z + 0.1), (0.17, z + 0.13), (0.17, z + 0.2)], [(x - half, y + depth), (x - half, y), (x + half, y), (x + half, y + depth)], STONE)
    rise, base, n = width * (0.24 if curved else 0.27), z + 0.2, 10 if curved else 2
    w = half + 0.17
    line = []
    for i in range(n + 1):
        t = -1 + 2 * i / n
        line.append((x + w * t, base + rise * (math.cos(t * math.pi / 2) ** 0.9 if curved and abs(t) < 1 else 1 - abs(t))))
    for (ax, az), (bx, bz) in zip(line, line[1:]):
        for (o0, h0), (o1, h1) in zip(((0, 0), (0.17, 0.05), (0.2, 0.17)), ((0.17, 0.05), (0.2, 0.17), (-depth, 0.19))):
            m.face([(ax, y - o0, az + h0), (bx, y - o0, bz + h0), (bx, y - o1, bz + h1), (ax, y - o1, az + h1)], STONE)
    m.face([(line[0][0], y, base)] + [(px, y + 0.02, pz) for px, pz in line[::-1]][:-1], STONE)
    keystone(m, x, z - 0.28, z + 0.2 + rise * 0.62, 0.3, y - 0.12, y + depth)


def keystone(m, x, z0, z1, width, y0, y1, mat=STONE):
    a, b = width * 0.36, width * 0.5
    m.polygon([(x - a, z0), (x + a, z0), (x + b, z1), (x - b, z1)], y0, y1, mat)


def voussoirs(m, x, z, width, y, height=0.75, n=7, mat=RUSTIC):
    """Dintel adovelado: cuñas que abren hacia arriba, con clave más saliente."""
    for i in range(n):
        lo = [x + width * (i / n - 0.5) * 1.0, x + width * ((i + 1) / n - 0.5) * 1.0]
        hi = [x + width * (i / n - 0.5) * 1.75, x + width * ((i + 1) / n - 0.5) * 1.75]
        mid = i == n // 2
        g = 0.012
        top = z + height * (1.12 if mid else 0.86 + 0.14 * (i % 2))
        m.polygon([(lo[0] + g, z), (lo[1] - g, z), (hi[1] - g, top), (hi[0] + g, top)], y - (0.13 if mid else 0.05), y + 0.05, mat)


def arch(m, x, z, radius, y, depth, width=0.55, n=15, mat=RUSTIC, project=0.05, jag=0.0):
    """Rosca de dovelas sobre un arco de medio punto con arranque en z, e intradós."""
    for i in range(n):
        a, b = math.pi * (1 - i / n), math.pi * (1 - (i + 1) / n)
        mid = i == n // 2
        g, w = 0.012, width * (1.25 if mid else 1) + (jag if i % 2 else 0)
        ring = lambda q, r: (x + r * math.cos(q), z + r * math.sin(q))  # noqa: E731
        outline = [ring(a - g, radius), ring((a + b) / 2, radius), ring(b + g, radius), ring(b + g / 2, radius + w), ring(a - g / 2, radius + w)]
        m.polygon(outline, y - project - (0.1 if mid else 0), y + 0.05, mat)
        p, q = ring(a, radius), ring(b, radius)
        m.face([(p[0], y, p[1]), (p[0], y + depth, p[1]), (q[0], y + depth, q[1]), (q[0], y, q[1])], STONE)


def spandrel(m, x, z, radius, x0, x1, z1, y, mat, n=16):
    """Relleno de muro entre un arco y el rectángulo que lo contiene."""
    for i in range(n):
        a, b = math.pi * (1 - i / n), math.pi * (1 - (i + 1) / n)
        p, q = (x + radius * math.cos(a), z + radius * math.sin(a)), (x + radius * math.cos(b), z + radius * math.sin(b))
        m.face([(p[0], y, p[1]), (q[0], y, q[1]), (q[0], y, z1), (p[0], y, z1)], mat)
    if x0 < x - radius:
        m.face([(x0, y, z), (x - radius, y, z), (x - radius, y, z1), (x0, y, z1)], mat)
        m.face([(x + radius, y, z), (x1, y, z), (x1, y, z1), (x + radius, y, z1)], mat)


def urn(m, x, y, z, h=2.2):
    s = h / 2.2
    if Detail.far:
        m.lathe([(r * s, z + t * s) for r, t in ((.26, 0), (.12, .3), (.4, .85), (.4, 1.1), (.1, 1.4), (.18, 1.65), (.01, 2.2))], (x, y), STONE, 6)
        return
    m.lathe([(r * s, z + t * s) for r, t in ((.26, 0), (.26, .1), (.15, .16), (.1, .3), (.13, .36), (.28, .5), (.38, .72), (.4, .92), (.33, .98), (.42, 1.06), (.42, 1.12), (.24, 1.2), (.17, 1.32), (.1, 1.4), (.16, 1.5), (.2, 1.62), (.13, 1.78), (.05, 1.9), (.09, 1.98), (.06, 2.12), (0.005, 2.2))], (x, y), STONE, 14)
    for a in range(4):  # asas y guirnalda
        q = a * math.pi / 2 + math.pi / 4
        o = Vector((math.cos(q), math.sin(q), 0))
        c = Vector((x, y, z))
        m.tube([c + o * (.36 * s) + Vector((0, 0, .7 * s)), c + o * (.56 * s) + Vector((0, 0, .85 * s)), c + o * (.52 * s) + Vector((0, 0, 1.08 * s)), c + o * (.36 * s) + Vector((0, 0, 1.1 * s))], .035 * s, STONE, 5)


def cartouche(m, x, z, y, h=1.15, w=0.8):
    """Cartela barroca sobre placa: óvalo abombado, marco enrollado y volutas."""
    m.box(x - w * .62, x + w * .62, y - .05, y, z - h * .62, z + h * .62, STONE, "b")
    if Detail.far:
        return
    f, n = y - .05, 16
    rows = []
    for r, d in ((1.0, 0.0), (.93, .07), (.8, .085), (.72, .03), (.62, .05), (.35, .1), (.02, .115)):
        rows.append([(x + w * .36 * r * math.cos(2 * math.pi * k / n), f - d, z + h * .4 * r * math.sin(2 * math.pi * k / n)) for k in range(n)])
    m.grid(rows, STONE, close=True)
    for sx in (-1, 1):
        for sz, r in ((1, .13), (-1, .1)):
            c = Vector((x + sx * w * .36, f - .04, z + sz * h * .36))
            m.tube([c + Vector((sx * r * (1 - .75 * t) * math.cos(6.5 * t + 1.6 * (sz < 0) * 2), -.03 * t, r * (1 - .75 * t) * math.sin(6.5 * t) * sz)) for t in (i / 9 for i in range(10))], .035, STONE, 5)
    m.tube([(x - w * .3, f - .05, z + h * .5), (x, f - .1, z + h * .42), (x + w * .3, f - .05, z + h * .5)], .05, STONE, 5)


def blob(m, c, r, squash=1.0, seg=6, mat=STONE):
    """Bulto redondeado de bajo coste para frutas, flores y cabezas."""
    x, y, z = c
    m.lathe([(r * math.sin(t), z - r * squash * math.cos(t)) for t in (.25, .9, 1.57, 2.25, 2.9)], (x, y), mat, seg)


def garland(m, start, end, sag, y, rng, size=.13):
    """Guirnalda de frutas colgada entre dos lazos (x, z)."""
    if Detail.far:
        return
    n = max(6, round(math.hypot(end[0] - start[0], end[1] - start[1]) * 1.25 / size))
    for i in range(n + 1):
        t = i / n
        x, z = start[0] + (end[0] - start[0]) * t, start[1] + (end[1] - start[1]) * t - sag * 4 * t * (1 - t)
        r = size * (.65 + .6 * math.sin(math.pi * t))
        for k in range(3):
            blob(m, (x + rng.uniform(-.7, .7) * r, y - r * .35 - rng.uniform(0, .5) * r, z + (k - 1) * r * .85), r * rng.uniform(.38, .72), rng.uniform(.7, 1.3), 5)


def head(m, x, y, z, h):
    """Cabeza con casco para la clave del arco."""
    s = h / 1.2
    m.box(x - .3 * s, x + .3 * s, y - .12, y + .3, z - .75 * s, z + .72 * s, STONE, "b")
    blob(m, (x, y - .32 * s, z), .27 * s, 1.35, 14)
    blob(m, (x, y - .28 * s, z + .24 * s), .32 * s, .95, 14)
    m.tube([(x, y - .62 * s, z + .1 * s), (x, y - .66 * s, z + .45 * s), (x, y - .4 * s, z + .68 * s), (x, y - .1, z + .66 * s)], .06 * s, STONE, 6)
    m.tube([(x, y - .56 * s, z + .1 * s), (x, y - .65 * s, z - .06 * s), (x, y - .56 * s, z - .09 * s)], .045 * s, STONE, 6)
    for k in (-1, 1):
        m.tube([(x + k * .13 * s, y - .5 * s, z - .16 * s), (x, y - .58 * s, z - .17 * s)], .03 * s, STONE, 5)
        m.tube([(x + k * .22 * s, y - .42 * s, z + .1 * s), (x + k * .06 * s, y - .57 * s, z + .08 * s)], .035 * s, STONE, 5)
        m.tube([(x + k * .28 * s, y - .3 * s, z + .15 * s), (x + k * .3 * s, y - .26 * s, z - .3 * s), (x + k * .18 * s, y - .25 * s, z - .62 * s)], lambda t: .1 * s * (1 - .5 * t), STONE, 6)


def shift(x=0, y=0, z=0, mirror=False):
    return Matrix.Translation((x, y, z)) @ (Matrix.Scale(-1, 4, (1, 0, 0)) if mirror else Matrix())
