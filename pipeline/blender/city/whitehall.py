"""Piezas comunes de los edificios de Whitehall y tres del lado este: 55 Whitehall con 3-8 Whitehall Place, Whitehall House y The Old Shades.
Local: x = este − 530100, y = norte − 181280 (EPSG:27700), con Z sobre el nivel del mar.

De Overture: plantas. Del LiDAR de 1 m: azoteas, retranqueos y rasantes, corrigiendo 3 m de desfase entre las dos fuentes.
55 Whitehall, ficha 1066106 de Historic England: J. W. Murray, 1909; cinco plantas, basamento almohadillado, tres vanos centrales tras columnata jónica, portada con frontón curvo partido y ático con tres óculos.
3-8 Whitehall Place, misma ficha: C. E. Mee, 1951-52; clasicismo desnudo de cinco plantas, ático retranqueado y alas algo salientes, con dos plantas de vidrio de 2003-04. Las tallas de James Woodford no se copian.
Whitehall House, ficha 1066105: Treadwell y Martin, 1904; seis plantas y ático, tres vanos, mirador de tres plantas, ventana tripartita, pilares y linterna octogonal con aguja de cobre.
The Old Shades, ficha 1267004: los mismos, 1898; cuatro plantas, dos huecos, frontispicio alto con volutas. Medidas de una foto de Wikipedia.
Reparto de ventanas de los dos primeros y todo lo que no citan las fichas: estimado.
"""
import math
import random

from mathutils import Matrix

import kit as k
import parts as p
from canada import deck, greek, offset, rail, span
from charing import slope
from mesh import Mesh
from parts import DARK, LEAD, STONE, WALL, shift

BROWN = "ladrillo_gris"


def local(ring, e=100, n=1280):
    return [(round(x - e, 3), round(y - n, 3)) for x, y in ring]


def spread(length, n, edge=0.0):
    return [edge + (length - 2 * edge) * (i + .5) / n for i in range(n)]


def windows(m, x0, x1, z0, z1, xs, lo, hi, rng, w=1.2, mat=WALL, y=0.0, dress=.15, cols=2, rows=4, course=0.0, rise=0.0, depth=.26, cell=1.3, frame="blanco", gaps=()):
    """Paño de una planta: muro y huecos iguales, con marco de `dress` metros y repisa. Devuelve los huecos."""
    holes = [k.Hole(x, w, lo, hi, rise, False) for x in xs]
    k.wall(m, x0, x1, z0, z1, y, [*holes, *gaps], mat, depth + .1, STONE if mat in (WALL, STONE) else mat, cell, course)
    for h in holes:
        k.light(m, h, y + depth, rng, cols, rows, frame)
        if dress and not rise:
            k.architrave(m, h, y, dress, .06)
        m.box(h.x - w / 2 - .14, h.x + w / 2 + .14, y - .1, y + .1, lo - .13, lo, STONE, "b")
    return holes


def plain(m, a, b, floors, n, rng, foot=3.5, **more):
    """Frente secundario entre dos puntos: `floors` es [(suelo, techo, alféizar, dintel)]."""
    at, length = span(a, b)
    part = Mesh()
    part.face([(0, 0, foot), (length, 0, foot), (length, 0, floors[0][0]), (0, 0, floors[0][0])], more.get("mat", WALL))
    for z0, z1, lo, hi in floors:
        windows(part, 0, length, z0, z1, spread(length, n), lo, hi, rng, **more)
    m.add(part, at)


def blank(m, points, z0, z1, mat):
    for a, b in zip(points, points[1:]):
        at, length = span(a, b)
        part = Mesh()
        part.wall(0, length, z0, z1, 0, [], mat, 9 if p.Detail.far else 3)
        m.add(part, at)


def gable(m, x0, x1, z, rise, y, back, t=.34, tympanum=STONE):
    """Frontón triangular: tímpano en `y` y cornisas inclinadas en dos planos."""
    c, e = (x0 + x1) / 2, .4
    m.polygon([(x0, z), (x1, z), (c, z + rise)], y, back, tympanum)
    m.box(x0 - e, x1 + e, y - .34, back, z - .02, z + .2, STONE, "b")
    for out, a, b in ((.24, 0, .62), (.42, .5, 1)):
        for s in (-1, 1):
            end = c + s * ((x1 - x0) / 2 + e)
            line = [(end, z + t * a), (c, z + rise + t * a), (c, z + rise + t * b), (end, z + t * b)]
            m.polygon(line if s < 0 else line[::-1], y - out, back, STONE)


def broken(m, x, z, w, y, out=.55, open_=.34):
    """Frontón curvo partido, con cartela en el hueco."""
    r, n = w / 2, 6
    m.box(x - r - .1, x + r + .1, y - out, y, z, z + .2, STONE, "b")
    for s in (-1, 1):
        for g, (lo, hi) in ((out, (.86, 1)), (out * .8, (.62, .86))):
            outer = [(x + s * r * math.cos(q), z + .2 + r * .62 * math.sin(q)) for q in (math.pi / 2 * (1 - open_) * i / n for i in range(n + 1))]
            for (ax, az), (bx, bz) in zip(outer, outer[1:]):
                f = lambda px, pz, t: (x + (px - x) * (.8 + .2 * t), z + .2 + (pz - z - .2) * (.72 + .28 * t))  # noqa: E731
                quad = [f(ax, az, lo), f(ax, az, hi), f(bx, bz, hi), f(bx, bz, lo)]
                m.polygon(quad if s < 0 else quad[::-1], y - g, y, STONE)
    p.cartouche(m, x, z + .95, y - .12, 1.5, 1.1)


def oculus(m, x, z, r, y):
    """Óculo con marco moldurado y claves en los cuatro ejes."""
    n = 10 if p.Detail.far else 24
    at = Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.pi / 2, 4, "X")
    eye = Mesh()
    eye.lathe([(r * .9, -.02), (r * .94, .1), (r * 1.08, .12), (r * 1.2, .08), (r * 1.26, .0)], (0, 0), STONE, n)
    m.add(eye, at)
    m.face([(x + r * .95 * math.cos(2 * math.pi * i / n), y - .015, z + r * .95 * math.sin(2 * math.pi * i / n)) for i in range(n)], "vidrio_claro")
    for a, b in ((0, 1), (0, -1), (1, 0), (-1, 0)):
        c, d = x + a * r * 1.14, z + b * r * 1.14
        m.box(c - .13, c + .13, y - .17, y, d - .17, d + .17, STONE, "b")
    m.box(x - .03, x + .03, y - .04, y, z - r * .9, z + r * .9, "blanco", "b")
    m.box(x - r * .9, x + r * .9, y - .04, y, z - .03, z + .03, "blanco", "b")


# ---------------------------------------------------------------- 55 Whitehall y 3-8 Whitehall Place
NW, NE, SW, SE = local([(105.2, 1225.7), (169.9, 1254.5), (117.0, 1199.1), (181.8, 1227.9)])
MURRAY = 21.0  # fondo del cuerpo de Murray
F55 = ((10.2, 13.8, 10.9, 13.1), (13.8, 17.2, 14.5, 16.5), (17.2, 20.4, 17.8, 19.7))


def along(a, b, d):
    t = d / math.dist(a, b)
    return a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t


def murray(length, front):
    """Alzado de 1909. El frente lleva la columnata; el costado repite los vanos laterales."""
    m, rng = Mesh(), random.Random(1909 + front)
    c, half = length / 2, 6.3
    xs = [2.5, 6.1, c - 4, c, c + 4, length - 6.1, length - 2.5] if front else spread(length, 5, .6)
    ground = [k.Hole(x, 1.5, 5.9, 8.9, .3, False) for x in xs if not (front and x == c)]
    if front:
        ground.append(k.Hole(c, 2.2, 4.6, 7.6, 1.1))
    k.wall(m, 0, length, 4, 10.2, -.12, ground, WALL, .5, STONE, 1.5, .52, .045)
    for h in ground:
        if h.w > 2:
            k.door(m, h, .3, rng, "roble", (2, 4))
            for s in (-1, 1):
                m.box(c + s * 1.75 - .28, c + s * 1.75 + .28, -.5, -.1, 4.2, 8.9, STONE, "bd")
                k.shaft(m, c + s * 1.75, -.5, 4.7, 8.9, .46, .1)
            broken(m, c, 8.9, 4.4, -.12, .75)
        else:
            k.light(m, h, .22, rng, 2, 4)
            p.keystone(m, h.x, 9.2, 9.85, .42, -.24, -.1)
    parts = [(0, c - half, 0.0), (c - half, c + half, 1.7), (c + half, length, 0.0)] if front else [(0, length, 0.0)]
    for i, (z0, z1, lo, hi) in enumerate(F55):
        for x0, x1, y in parts:
            holes = windows(m, x0, x1, z0, z1, [x for x in xs if x0 < x < x1], lo, hi, rng, 1.35, y=y, dress=.18)
            for h in holes:
                if i == 0:
                    (p.pediment if y == 0 else k.hood)(m, h.x, hi + .22, 2.1, y, .28, False)
    if front:  # tres vanos centrales tras cuatro columnas, con pilastras en los extremos del hueco
        for s in (-1, 1):
            side = [(c + s * half, 0, 10.2), (c + s * half, 1.7, 10.2), (c + s * half, 1.7, 20.4), (c + s * half, 0, 20.4)]
            m.face(side if s < 0 else side[::-1], STONE)
        m.box(c - half, c + half, -.12, 1.75, 10.0, 10.2, STONE, "bd")
        for i in range(4):
            greek(m, c - 6 + 4 * i, .42, 10.2, 20.4, .5, 20, True, 0)
        if not p.Detail.far:
            for i in range(3):
                k.balustrade(m, (c - 5.4 + 4 * i, c - 2.6 + 4 * i), .3, 10.2, .95, pitch=.34, pier=.2)
    for x in (.45, (c - half - .45) if front else length - .45, *((c + half + .45, length - .45) if front else ())):
        k.shaft(m, x, 0, 10.4, 20.4, .8, .14, cap=.6, order="jonico")
    attic = xs[:2] + xs[-2:] if front else xs
    windows(m, 0, length, 22.2, 26, attic, 23.1, 25.2, rng, 1.25, dress=.16)
    if front:
        for x in xs[2:5]:
            oculus(m, x, 24.1, .72, 0)
            for s in (-1, 1):
                k.swag(m, *sorted((x + s * .9, x + s * 1.6)), 24.7, 0, sag=.3)
    for x in (.45, length - .45):
        k.shaft(m, x, 0, 22.3, 26, .8, .1, cap=.3)
    return m


MEE = ((4.4, 9.2, 5.3, 8.1), (9.2, 13.1, 10.1, 12.5), (13.1, 17, 13.9, 16.3), (17, 20.7, 17.7, 19.9), (20.7, 24.2, 21.3, 23.2))


def mee(length, entrance):
    """Clasicismo desnudo de 1951-52: huecos sin moldura y alas que avanzan 40 cm."""
    m, rng = Mesh(), random.Random(1951 + entrance)
    wing = length * .23
    for x0, x1, n, y in ((0, wing, 3, 0.0), (wing, length - wing, 7, .4), (length - wing, length, 3, 0.0)):
        xs = [x0 + v for v in spread(x1 - x0, n)]
        for i, (z0, z1, lo, hi) in enumerate(MEE):
            gate = entrance and i < 2 and n == 7
            row = [x for j, x in enumerate(xs) if not (gate and j == 3)]
            windows(m, x0, x1, z0, z1, row, lo, hi, rng, 1.45, y=y, dress=0 if i else .14, cols=2, rows=4 if i < 3 else 3, course=.6 if i == 0 else 0)
            if gate and i:  # entrada con escudo neutro
                c = xs[3]
                m.box(c - 1.5, c + 1.5, y - .3, y, 4.2, 8.7, STONE, "bd")
                m.box(c - 1.05, c + 1.05, y - .33, y - .2, 4.4, 7.6, "roble", "bd")
                m.box(c - 1.8, c + 1.8, y - .55, y, 8.7, 9.0, STONE, "b")
                p.cartouche(m, c, 10.7, y - .05, 2.2, 1.6)
    for x, s in ((wing, 1), (length - wing, -1)):
        side = [(x, 0, 4), (x, .4, 4), (x, .4, 24.4), (x, 0, 24.4)]
        m.face(side if s > 0 else side[::-1], WALL)
    path = [(0, 0), (wing, 0), (wing, .4), (length - wing, .4), (length - wing, 0), (length, 0)]
    k.string(m, path, 9.1, .16, .34)
    m.sweep([(0, 24.1), (.1, 24.2), (.1, 24.5), (.5, 24.65), (.5, 25), (-1.4, 25.05)], path, STONE, caps=False)
    windows(m, .9, length - .9, 25, 27.4, spread(length, 15, .9), 25.5, 26.9, rng, 1.3, y=1.3, dress=0, rows=2)
    m.sweep([(0, 27.3), (.12, 27.36), (.12, 27.6), (-.4, 27.62)], [(.9, 1.3), (length - .9, 1.3)], STONE, caps=False)
    return m


def glasshouse(m, ring, z0, z1, pitch=1.6):
    """Planta añadida de vidrio con montantes finos y alero."""
    n = len(ring)
    for i in range(n):
        at, length = span(ring[i], ring[(i + 1) % n])
        part, bays = Mesh(), max(1, round(length / pitch / (3 if p.Detail.far else 1)))
        part.face([(0, 0, z0), (length, 0, z0), (length, 0, z1 - .3), (0, 0, z1 - .3)], "vidrio_claro")
        for j in range(bays + 1):
            x = length * j / bays
            part.box(x - .05, x + .05, -.12, .02, z0, z1 - .3, "aluminio", "btd")
        part.box(0, length, -.08, .02, z0, z0 + .25, "aluminio", "b")
        m.add(part, at)
    m.sweep([(0, z1 - .3), (.45, z1 - .28), (.45, z1 - .05), (0, z1)], ring, "aluminio", closed=True, caps=False)
    deck(m, ring, z1)


def fifty_five(define):
    a, b = NW, SW
    at, w = span(a, b)
    south, north = along(SW, SE, MURRAY), along(NW, NE, MURRAY)
    define("murray_frente", murray(w, True), at)
    side, d = span(SW, south)
    define("murray_costado_sur", murray(d, False), side)
    m = Mesh()
    m.add(murray(d, False), span(north, NW)[0])
    line = [north, NW, SW, south]
    m.sweep([(.12, 10), (.24, 10.1), (.24, 10.3), (0, 10.42)], line, STONE, caps=False)
    k.cornice(m, line, 20.4, 22.2, .9, STONE, .6, True, .46)
    k.cornice(m, line, 25.8, 26.5, .45, STONE, 0, False, .4)
    rail(m, line, 26.5, 27.5, every=3.9, pitch=.42)
    deck(m, [NW, SW, south, north], 26.9)
    blank(m, [south, north], 26, 27.6, WALL)
    # ampliación de 1951-52
    long, _ = span(south, SE)
    size = math.dist(south, SE)
    define("mee_whitehall_place", mee(size, True), long)
    define("mee_norte", mee(math.dist(NE, north), False), span(NE, north)[0])
    plain(m, SE, NE, MEE, 7, random.Random(3), w=1.45, dress=0)
    m.sweep([(0, 24.1), (.1, 24.2), (.1, 24.5), (.5, 24.65), (.5, 25), (-1.4, 25.05)], [SE, NE], STONE, caps=False)
    ring = [south, SE, NE, north]
    inner = offset(ring, -1.3, True)
    blank(m, [inner[1], inner[2]], 25, 27.5, WALL)
    blank(m, [inner[3], inner[0]], 25, 27.5, WALL)
    deck(m, inner, 27.5)
    glasshouse(m, offset(ring, -2.6, True), 27.5, 30.5)
    glasshouse(m, offset(ring, -5, True), 30.5, 34.1)
    for t, u in ((.2, .3), (.5, .6), (.75, .35)):  # maquinaria de azotea
        x, y = (south[i] + (SE[i] - south[i]) * t + (north[i] - south[i]) * u for i in (0, 1))
        box = Mesh()
        box.box(-3.4, 3.4, -2.2, 2.2, 34, 36.6, "aluminio", "d")
        m.add(box, Matrix.Translation((x, y, 0)) @ Matrix.Rotation(math.atan2(SE[1] - south[1], SE[0] - south[0]), 4, "Z"))
    define("whitehall_place_cubiertas", m, shift())


# ---------------------------------------------------------------- The Old Shades
def cross(m, c, lo, hi, w, y, rng, head=0.0, heavy=.1):
    """Ventana de mainel y travesaño de piedra con vidrio emplomado; con `head`, dos arcos rebajados."""
    if head:
        holes = [k.Hole(c + s * (w / 4 + heavy / 4), w / 2 - heavy / 2, lo, hi, head, False) for s in (-1, 1)]
    else:
        holes = [k.Hole(c, w, lo, hi)]
    for h in holes:
        k.light(m, h, y + .24, rng, 2 if head else 4, 6, "blanco")
    if not head:
        m.box(c - heavy / 2, c + heavy / 2, y + .02, y + .3, lo, hi, STONE, "btd")
        mid = lo + (hi - lo) * .6
        m.box(c - w / 2, c + w / 2, y + .02, y + .3, mid - heavy / 2, mid + heavy / 2, STONE, "b")
    m.box(c - w / 2 - .12, c + w / 2 + .12, y - .12, y + .1, lo - .14, lo, STONE, "b")
    return holes


def ogee(m, c, z, w, y, rise=.55):
    """Guardapolvo conopial."""
    if p.Detail.far:
        return
    line = [(c + s * w / 2 * t, y - .07, z + rise * v) for s, row in ((-1, ((1, -.5), (1, 0), (.8, .3), (.45, .42), (.15, .62), (0, 1))), (1, ((.15, .62), (.45, .42), (.8, .3), (1, 0), (1, -.5)))) for t, v in row]
    m.tube(line, .06, STONE, 5)


def shades():
    """Fachada de 5 m; las cotas salen de la foto: 64 píxeles por metro."""
    m, rng = Mesh(), random.Random(1898)
    c, w = 2.51, 5.02
    pub = k.Hole(c, 4.1, 4.5, 8.35)
    k.wall(m, 0, w, 4.3, 9.6, 0, [pub], STONE, .5, STONE, 1.2)
    for x in (.23, w - .23):  # pilastras oscuras del pub
        m.box(x - .2, x + .2, -.12, 0, 4.4, 7.7, "granito", "bd")
        k.console(m, x, 8.5, -.02, .8, .28, w=.36)
    m.box(.46, w - .46, .1, .3, 7.1, 8.35, "roble", "b")  # celosía alta acristalada
    for i in range(9):
        x = .56 + 3.9 * i / 8
        m.box(x - .035, x + .035, .04, .12, 7.15, 8.3, "madera", "b")
    for z in (7.15, 7.7, 8.25):
        m.box(.5, w - .5, .04, .12, z - .035, z + .035, "madera", "b")
    m.box(.46, w - .46, .02, .3, 6.95, 7.15, "roble", "b")
    m.box(1.5, 3.5, .12, .3, 5.4, 6.95, "vidrio_claro", "b")
    m.box(1.45, 3.55, .05, .3, 4.4, 5.4, "roble", "b")
    for x in (1.0, 4.03):  # puertas laterales de arco bajo
        m.box(x - .52, x + .52, .14, .3, 4.4, 6.95, "roble" if x > 2 else DARK, "b")
        k.ring(m, x, 6.45, .5, .3, .1, .05, .1, "madera")
    for x in (1.5, 2.5, 3.5):
        m.box(x - .05, x + .05, .02, .16, 4.4, 6.95, "madera", "b")
    m.box(.5, w - .5, -.16, .05, 8.55, 9.25, STONE, "b")  # rótulo en blanco
    m.box(.62, w - .62, -.19, -.1, 8.66, 9.14, "granito", "b")
    k.string(m, [(0, 0), (w, 0)], 9.4, .2, .25)
    rows = ((9.6, 12.5, 9.85, 11.6, 0), (12.5, 15.15, 12.8, 14.6, 0), (15.15, 17.0, 15.65, 16.6, .2))
    for z0, z1, lo, hi, head in rows:
        holes = [h for x in (1.72, 3.3) for h in cross(m, x, lo, hi, 1.14, 0, rng, head)]
        k.wall(m, 0, w, z0, z1, 0, holes, STONE, .34, STONE, 1.2)
        for x in (1.72, 3.3):
            if not head:
                k.architrave(m, k.Hole(x, 1.14, lo, hi), 0, .09, .06, sill=False)
            if z0 < 10:
                ogee(m, x, hi + .2, 1.34, 0)
    k.string(m, [(.9, 0), (w - .9, 0)], 12.4, .12, .2)
    for x in (1.72, 3.3):
        k.scrolls(m, x - .6, x + .6, 14.8, 15.4, 0, STONE)
        p.garland(m, (x - .5, 17.35), (x + .5, 17.35), .2, 0, rng, .1)
    m.tube([(.95, -.12, 17.0), (1.1, -.2, 17.25), (1.7, -.28, 17.55), (2.3, -.22, 17.3), (c, -.2, 17.2), (2.72, -.22, 17.3), (3.3, -.28, 17.55), (3.9, -.2, 17.25), (4.05, -.12, 17.0)], .09, STONE, 6)
    half = [(2.5, 17.0), (2.5, 17.7), (2.28, 18.35), (1.85, 18.8), (1.3, 19.15), (.92, 19.6), (.66, 20.2), (.5, 20.9), (.45, 21.3)]
    outline = [(c - x, z) for x, z in half] + [(c + x, z) for x, z in half[::-1]]
    m.polygon(outline[::-1], 0, .42, STONE, True)
    m.tube([(x, .1, z + .03) for x, z in outline], .1, STONE, 6)
    for x in (c - 2.25, c + 2.25):  # volutas de arranque
        eye = Mesh()
        eye.lathe([(.01, .22), (.14, .24), (.2, .16), (.34, .2), (.42, .1), (.42, -.3)], (0, 0), STONE, 8 if p.Detail.far else 16)
        m.add(eye, Matrix.Translation((x, 0, 17.05)) @ Matrix.Rotation(math.pi / 2, 4, "X"))
    k.scrolls(m, c - .5, c + .5, 19.3, 20.3, 0, STONE)
    m.sweep([(0, 21.2), (.12, 21.3), (.12, 21.45), (.04, 21.5), (.04, 21.65), (.16, 21.8), (.05, 21.95), (-.25, 22)], [(c - .45, .42), (c - .45, 0), (c + .45, 0), (c + .45, .42)], STONE, caps=False)
    for x in (.12, .95, c, w - .95, w - .12):  # pináculos y espina central
        z = 18.7 if .5 < x < 4.5 else 17.7
        if x == c:
            m.box(x - .05, x + .05, -.08, 0, 17.3, 20.4, STONE, "b")
            continue
        m.box(x - .08, x + .08, -.14, .06, z - 1.4, z, STONE, "bd")
        p.blob(m, (x, -.06, z + .18), .16, 1.2, 8)
    for s in (0, w):
        m.face([(s, 0, 4), (s, 9, 4), (s, 9, 17.4), (s, 0, 17.4)][::1 if s else -1], BROWN)
    m.face([(0, .4, 17.0), (w, .4, 17.0), (w, 1.5, 17.45), (0, 1.5, 17.45)], LEAD)
    m.box(0, w, 1.5, 13, 4.4, 17.45, BROWN, "fd")
    m.face([(0, 1.5, 17.46), (w, 1.5, 17.46), (w, 13, 17.46), (0, 13, 17.46)], LEAD)
    return m


# ---------------------------------------------------------------- Whitehall House
def pier(m, x, z0, z1, r=.13):
    """Haz de tres baquetones."""
    if p.Detail.far:
        m.box(x - .3, x + .3, -.2, 0, z0, z1, STONE, "bd")
        return
    for dx, dy, q in ((-.24, -.02, r), (0, -.12, r * 1.25), (.24, -.02, r)):
        m.lathe([(q * 1.5, z0), (q * 1.4, z0 + .3), (q, z0 + .45), (q, z1 - .3), (q * 1.4, z1 - .15), (q * 1.4, z1)], (x + dx, dy), STONE, 8)


def house():
    m, rng = Mesh(), random.Random(1904)
    w = math.dist((86.1, 1272.0), (90.6, 1261.5))
    c, a, b = w / 2, 1.75, w - 1.75
    levels = (10.2, 13.4, 16.6, 19.5, 22.3, 25.2)
    shop = [k.Hole(a, 2.3, 4.5, 7.7, .75, False), k.Hole((3.2 + w) / 2, w - 4, 4.3, 9.6)]
    k.wall(m, 0, w, 4.3, 10.2, 0, shop, "granito", .5, "granito", 1.6)
    k.door(m, shop[0], .4, rng, "roble", (2, 4))
    k.archivolt(m, shop[0], 0, .16, .08, False, "granito")
    front = Mesh()
    k.shopfront(front, 3.6, w - .4, 5.0, 0, rng, 3, 1, "escaparate", "granito")
    m.add(front, shift(0, 0, 4.6))
    m.sweep([(0, 9.9), (.2, 10), (.2, 10.2), (0, 10.3)], [(0, 0), (w, 0)], STONE, caps=False)
    for i, (z0, z1) in enumerate(zip(levels, levels[1:])):
        lo, hi = z0 + .55, z1 - .75
        holes = [h for x in (a, b) for h in cross(m, x, lo, hi, 1.5, 0, rng)]
        if i >= 3:  # gran ventana tripartita sobre el mirador
            holes += [h for d in (-1.25, 0, 1.25) for h in cross(m, c + d, lo, hi + .15, 1.05, 0, rng)]
        else:
            holes.append(k.Hole(c, 3.7, z0 + .02, z1 - .02))
        k.wall(m, 0, w, z0, z1, 0, holes, STONE, .34, STONE, 1.5)
        for x in (a, b):
            k.architrave(m, k.Hole(x, 1.5, lo, hi), 0, .1, .06, sill=False)
        if i in (1, 3):
            k.scrolls(m, a - .75, a + .75, z1 - .55, z1 - .12, 0, STONE)
            k.scrolls(m, b - .75, b + .75, z1 - .55, z1 - .12, 0, STONE)
    # mirador de tres plantas
    r = 2.05
    bow = [(c - r, 0), (c - r * .78, -.62), (c - r * .28, -.98), (c + r * .28, -.98), (c + r * .78, -.62), (c + r, 0)]
    m.sweep([(-1.2, 9.2), (-.55, 9.5), (-.1, 10.1), (.1, 10.35), (.1, 10.5), (0, 10.55)], bow, STONE, caps=False)
    for z0, z1 in zip(levels, levels[1:4]):
        m.sweep([(0, z0 + .3), (0, z0 + .75)], bow, STONE, caps=False)
        m.sweep([(0, z1 - .55), (0, z1), (.08, z1 + .08), (.08, z1 + .2), (0, z1 + .3)], bow, STONE, caps=False)
        for (ax, ay), (bx, by) in zip(bow, bow[1:]):
            at, length = span((ax, ay), (bx, by))
            part = Mesh()
            p.window(part, length / 2, z0 + .75, z1 - .55, length - .12, .08, rng, 3, 6)
            part.box(0, length, 0, .14, z0 + 1.75, z0 + 1.87, STONE, "b")
            m.add(part, at)
        for x, y in bow:
            m.box(x - .08, x + .08, y - .05, y + .12, z0 + .7, z1 - .5, STONE, "td")
    m.sweep([(0, 19.8), (.14, 19.9), (.14, 20.1), (0, 20.15), (0, 20.7), (.08, 20.75), (.08, 20.9), (-.18, 20.95)], bow, STONE, caps=False)
    m.face([(x, y, 20.2) for x, y in bow], LEAD)
    for x in (.32, c - 2.45, c + 2.45, w - .32):
        pier(m, x, 10.3, 26.4)
        p.urn(m, x, -.05, 26.4, 1.3)
    k.cornice(m, [(0, 0), (w, 0)], 25.2, 26.2, .4, STONE, 0, False, .5)
    for x in (a, b):  # balconcillos y tejadillos piramidales de los lados
        k.balconette(m, x, 1.9, 22.8, 0, .42, .75)
        q = [(x - 1.35, -.1), (x + 1.35, -.1), (x + 1.35, 2.6), (x - 1.35, 2.6)]
        for i in range(4):
            m.face([(*q[i], 26.2), (*q[(i + 1) % 4], 26.2), (*q[(i + 1) % 4], 27.6), (*q[i], 27.6)], STONE)
            m.face([(*q[i], 27.6), (*q[(i + 1) % 4], 27.6), (x, 1.25, 31)], "pizarra")
        m.lathe([(.12, 30.9), (.16, 31.2), (.03, 31.4), (.02, 32.2)], (x, 1.25), LEAD, 6)
        for d in (-.45, .45):
            m.box(x + d - .3, x + d + .3, -.13, 0, 26.45, 27.4, "vidrio_claro", "b")
    m.face([(0, .2, 26.2), (w, .2, 26.2), (w, 2.6, 30.6), (0, 2.6, 30.6)], "pizarra")
    for x in (c - 1.35, c + 1.35):
        k.dormer(m, x, .3, 26.2, 1.8, 2.7, rng, 1.8, "curvo", cols=3)
    for x in (0, w):
        side = [(x, 0, 4), (x, 15, 4), (x, 15, 28.4), (x, 5, 28.4), (x, 2.6, 30.6), (x, 0, 26.2)]
        m.face(side if x else side[::-1], BROWN)
    m.face([(0, 2.6, 30.6), (w, 2.6, 30.6), (w, 5, 28.4), (0, 5, 28.4)], "pizarra")
    m.face([(0, 5, 28.4), (w, 5, 28.4), (w, 15, 28.4), (0, 15, 28.4)], LEAD)
    m.face([(w, 15, 4), (0, 15, 4), (0, 15, 28.4), (w, 15, 28.4)], BROWN)
    # linterna octogonal con aguja de cobre
    m.lathe([(1.15, 30), (1.15, 30.9), (1.3, 31), (1.3, 31.15), (1, 31.2)], (c, 2.9), LEAD, 8, True)
    for i in range(8):
        t = 2 * math.pi * (i + .5) / 8
        part = Mesh()
        for j in range(5):
            part.box(-.34, .34, -.05, .05, 31.35 + .3 * j, 31.47 + .3 * j, "blanco", "b")
        m.add(part, Matrix.Translation((c + .88 * math.cos(t), 2.9 + .88 * math.sin(t), 0)) @ Matrix.Rotation(t + math.pi / 2, 4, "Z"))
        t = 2 * math.pi * i / 8
        x, y = c + .98 * math.cos(t), 2.9 + .98 * math.sin(t)
        m.box(x - .07, x + .07, y - .07, y + .07, 31.2, 33, "blanco", "td")
    m.lathe([(.7, 31.2), (.7, 33)], (c, 2.9), DARK, 8, True)
    m.lathe([(1.2, 32.95), (1.25, 33.1), (.95, 33.3), (.5, 33.9), (.22, 34.9), (.05, 36.2), (.04, 37.2)], (c, 2.9), "cobre", 8, True)
    m.box(c - .5, c + .35, 2.88, 2.92, 36.8, 36.9, "dorado")
    m.polygon([(c + .3, 36.65), (c + .7, 36.85), (c + .3, 37.05)], 2.88, 2.92, "dorado", True)
    return m


# tonos casi iguales que comparten material: el bloque no puede pasar de 24
SAME = {"marco": "escaparate", "bronce": "escaparate", "negro": "escaparate", "plomo_claro": "plomo", "panel_amarillo": "dorado", "madera": "roble"}


def build(define_, put):
    import drummonds

    def define(name, m, matrix):
        lean = Mesh()
        m.mats = [lean._mat(SAME.get(m.names[i], m.names[i])) for i in m.mats]
        m.names = lean.names
        define_(name, m, matrix)
    fifty_five(define)
    a, b = local([(84.1, 1276.6), (86.1, 1272.0)])
    define("old_shades", shades(), span(a, b)[0])
    a, b = local([(86.1, 1272.0), (90.6, 1261.5)])
    define("whitehall_house", house(), span(a, b)[0])
    drummonds.build(define, put)
