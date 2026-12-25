"""Duck Island Cottage, en el extremo este del lago de St James's Park (John Burges Watson, 1840-41).

Local: origen en la esquina sureste del pabellón de la isla; X hacia el pabellón de tierra, Y hacia el noreste, Z=0 en el suelo.
Planta de Overture, corregida 1,7 m con el LiDAR, que da también las cumbreras. La composición sale de la ficha 1235670 de Historic
England y del grabado de 1841 y la foto de hacia 1910 que publica Tim Knox en «The London Gardener» 1 (1995): faldones en los
piñones, tableros tallados, remates altos, crestería, chimeneas con capuchón a dos aguas, celosías de rombos y galería-puente de
troncos con porche hacia el noreste. Número y medidas de los huecos, tallas y colores, estimados.
"""
import math
import random

from mathutils import Matrix

import kit as k
import parts as p
from kit import Hole
from mesh import Mesh
from parts import DARK, STONE, shift

WALL, TILE, BAND, TIMBER, BARK, BOARD = "estuco", "teja", "teja_curva", "marco", "corteza", "madera"
FLOOR, EAVE, RIDGE = .1, 2.35, 4.1


def spin(x, y, degrees):
    return Matrix.Translation((x, y, 0)) @ Matrix.Rotation(math.radians(degrees), 4, "Z")


def casement(m, h, y, rng):
    """Ventana de dos hojas con celosía de plomo en rombos y guardapolvo de madera."""
    a, b, c, d = h.box
    k.light(m, h, y + .12, rng, 1, 1, TIMBER)
    m.box(h.x - .035, h.x + .035, y + .09, y + .16, c, d, TIMBER, "b")
    k.architrave(m, h, y, .1, .05, mat=TIMBER, sill=False)
    m.box(a - .16, b + .16, y - .12, y + .1, c - .1, c, STONE, "b")
    m.box(a - .2, b + .2, y - .16, y + .02, d + .1, d + .16, TIMBER, "b")
    if p.Detail.far:
        return
    step, lean = .2, 1.35
    for s in (-1, 1):  # rombos: rectas inclinadas recortadas a cada hoja
        for u0, u1 in ((a + .05, h.x - .035), (h.x + .035, b - .05)):
            q = u0 - (d - c) / lean if s > 0 else u0
            while q < (u1 if s > 0 else u1 + (d - c) / lean):
                at = lambda z: q + s * (z - c) / lean  # noqa: B023, E731
                zs = sorted((c + s * (u - q) * lean for u in (u0, u1)))
                lo, hi = max(c + .06, zs[0]), min(d - .05, zs[1])
                if hi - lo > .04:
                    r = .007
                    m.face([(at(lo) - r, y + .1, lo), (at(lo) + r, y + .1, lo), (at(hi) + r, y + .1, hi), (at(hi) - r, y + .1, hi)], "plomo")
                q += step


def side(length, openings, rng):
    """Paño de una planta con zócalo; `openings` son (x, ancho, 'v' o 'p')."""
    m = Mesh()
    holes = [Hole(x, w, FLOOR if kind == "p" else .95, 2.0 if kind == "p" else 2.02) for x, w, kind in openings]
    k.wall(m, 0, length, -1, EAVE, 0, holes, WALL, .22, WALL, cell=1)
    for h, (_, _, kind) in zip(holes, openings):
        if kind == "p":
            a, b, c, d = h.box
            m.box(a, b, .12, .18, c, d, TIMBER, "b")
            for i in range(0 if p.Detail.far else 5):
                m.box(a + (b - a) * (i + .5) / 5 - .012, a + (b - a) * (i + .5) / 5 + .012, .1, .13, c, d, "puerta", "b")
            k.architrave(m, h, 0, .11, .06, mat=TIMBER, sill=False)
        else:
            casement(m, h, 0, rng)
    edges = [0, *[q for h, o in zip(holes, openings) if o[2] == "p" for q in (h.box[0] - .1, h.box[1] + .1)], length]
    for a, b in zip(edges[::2], edges[1::2]):
        m.box(a, b, -.06, .02, -1, .38, STONE, "bd")
    return m


def scallops(m, a, b, y, drop, n):
    """Tablero tallado de `a` a `b` [(x, z)]: canto superior recto y ondas con gota por debajo."""
    if p.Detail.far:
        n = 1
    dx, dz = (b[0] - a[0]) / n, (b[1] - a[1]) / n
    for i in range(n):
        x, z = a[0] + dx * i, a[1] + dz * i
        low = [(0, .55), (.12, .6), (.25, .95), (.4, 1), (.5, 1.35), (.6, 1), (.75, .95), (.88, .6), (1, .55)] if n > 1 else [(0, .85), (1, .85)]
        pts = [(x + dx * t, z + dz * t - drop * f) for t, f in low] + [(x + dx, z + dz), (x, z)]
        m.polygon(pts if dx > 0 else pts[::-1], y - .045, y, TIMBER, True)


CREST = Mesh()
CREST.polygon([(-.1, 0), (.1, 0), (.1, .03), (.045, .06), (.06, .1), (0, .17), (-.06, .1), (-.045, .06), (-.1, .03)], -.015, .015, BAND, True)


def stack(m, x, y, z0, z1, w=.62, d=.5):
    """Chimenea enfoscada con boca abierta a los lados y capuchón de teja a dos aguas."""
    plan = [(x - w / 2, y - d / 2), (x + w / 2, y - d / 2), (x + w / 2, y + d / 2), (x - w / 2, y + d / 2)]
    m.sweep([(0, z0), (0, z1), (.07, z1 + .05), (.07, z1 + .13), (-.25, z1 + .14)], plan, WALL, closed=True, caps=False)
    for px, py in plan:
        sx, sy = (1 if px < x else -1), (1 if py < y else -1)
        m.box(*sorted((px, px + .12 * sx)), *sorted((py, py + .12 * sy)), z1 + .13, z1 + .5, WALL, "td")
    m.box(x - w / 2 + .1, x + w / 2 - .1, y - d / 2 + .1, y + d / 2 - .1, z1 + .13, z1 + .5, DARK, "td")
    e, t = .12, z1 + .48
    top = t + .34
    for s in (-1, 1):
        q = [(x - w / 2 - e, y + s * (d / 2 + e), t), (x + w / 2 + e, y + s * (d / 2 + e), t), (x + w / 2 + e, y, top), (x - w / 2 - e, y, top)]
        m.face(q if s < 0 else q[::-1], TILE)
        m.face([(a, b, c - .04) for a, b, c in (q[::-1] if s < 0 else q)], TIMBER)
        side = [(x + s * w / 2, y - d / 2, t), (x + s * w / 2, y + d / 2, t), (x + s * w / 2, y, top - .06)]
        m.face(side if s > 0 else side[::-1], WALL)
    m.tube([(x - w / 2 - e, y, top), (x + w / 2 + e, y, top)], .04, BAND, 5)


class Roof:
    """Cubierta a dos aguas sobre un cuerpo de `length` × `width`, con la cumbrera en X y faldón en los piñones."""

    def __init__(self, length, width, ridge, eave=EAVE, over=.42, hips=(True, True), clip=.34):
        self.length, self.width, self.ridge, self.eave, self.over, self.hips = length, width, ridge, eave, over, hips
        self.pitch = (ridge - eave) / (width / 2)
        self.cut = ridge - (ridge - eave) * clip  # arranque del faldón
        self.run = (ridge - self.cut) * .75
        self.low = eave - over * self.pitch

    def ends(self, z):
        t = max(0, (z - self.cut) / (self.ridge - self.cut))
        out = self.over + self.run
        return (-self.over + out * t if self.hips[0] else 0), (self.length + self.over - out * t if self.hips[1] else self.length)

    def slope(self, z, lift=0.0):
        return (z - self.eave) / self.pitch, z + lift

    def tiles(self):
        """Una vertiente: hiladas solapadas y, cada cinco, dos de teja redondeada más clara, que hacen el dibujo."""
        m, far = Mesh(), p.Detail.far
        n = 2 if far else max(4, round((self.ridge - self.low) / .125))
        cuts = sorted({self.low, self.cut, self.ridge} if far else {self.low + (self.ridge - self.low) * i / n for i in range(n + 1)})
        for i, (a, b) in enumerate(zip(cuts, cuts[1:])):
            (l0, r0), (l1, r1) = self.ends(a), self.ends(b)
            (y0, z0), (y1, z1) = self.slope(a, 0 if far else .035), self.slope(b)
            m.face([(l0, y0, z0), (r0, y0, z0), (r1, y1, z1), (l1, y1, z1)], TILE)
            if far:
                continue
            m.face([(l0, y0, z0 - .035), (r0, y0, z0 - .035), (r0, y0, z0), (l0, y0, z0)], TILE)
            for (ea, eb), s in (((l0, l1), 1), ((r0, r1), -1)):  # canto de cada hilada en el borde
                q = [(ea, y0, z0 - .06), (ea, y0, z0), (eb, y1, z1), (eb, y1, z1 - .06)]
                m.face(q if s > 0 else q[::-1], TILE)
            if i % 6 in (3, 4) and i < n - 2:
                w = (r0 - l0) / max(1, round((r0 - l0) / .19))
                for q in range(round((r0 - l0) / w)):
                    x = l0 + w * (q + (.5 if i % 2 else 0))
                    if x + w > r1 + .01 or x < l1 - .01:
                        continue
                    at = lambda u, t: (x + w * u, y0 + (y1 - y0) * t - .012, z0 + (z1 - z0) * t + .014)  # noqa: B023, E731
                    m.face([at(.03, 0), at(.2, -.38), at(.5, -.55), at(.8, -.38), at(.97, 0), at(.97, .9), at(.03, .9)], BAND)
        (l0, r0), (l1, r1), (l2, r2) = self.ends(self.low), self.ends(self.cut), self.ends(self.ridge)
        (y0, z0), (y1, z1), (y2, z2) = (self.slope(z, -.07) for z in (self.low, self.cut, self.ridge))
        for q in ([(l1, y1, z1), (r1, y1, z1), (r0, y0, z0), (l0, y0, z0)], [(l2, y2, z2), (r2, y2, z2), (r1, y1, z1), (l1, y1, z1)]):
            m.face(q, TIMBER)  # cara inferior
        m.box(l0, r0, y0 - .03, y0, z0 - .05, z0 + .1, TIMBER, "b")
        return m

    def gable(self):
        """Piñón visto de frente, en X de 0 a `width`: paño, tableros tallados y faldón."""
        m, w, o = Mesh(), self.width, self.over
        inset = (self.cut - self.eave) / self.pitch
        m.face([(0, 0, self.eave), (w, 0, self.eave), (w - inset, 0, self.cut), (inset, 0, self.cut)], WALL)
        foot, top = (-o, self.low), (inset, self.cut)
        n = max(2, round(math.dist(foot, top) / .24))
        scallops(m, foot, top, -o, .2, n)
        scallops(m, (w - top[0], top[1]), (w - foot[0], foot[1]), -o, .2, n)
        scallops(m, top, (w - inset, self.cut), -o, .2, max(2, round((w - 2 * inset) / .24)))
        rows = 1 if p.Detail.far else 5
        for i in range(rows):  # faldón
            a, b = i / rows, (i + 1) / rows
            q = [(inset + (w / 2 - inset) * t, -o + (o + self.run) * t, self.cut + (self.ridge - self.cut) * t) for t in (a, b)]
            lift = 0 if rows == 1 else .035
            m.face([(q[0][0], q[0][1], q[0][2] + lift), (w - q[0][0], q[0][1], q[0][2] + lift), (w - q[1][0], q[1][1], q[1][2]), q[1]], TILE)
            if lift:
                m.face([q[0], (w - q[0][0], *q[0][1:]), (w - q[0][0], q[0][1], q[0][2] + lift), (q[0][0], q[0][1], q[0][2] + lift)], TILE)
            m.tube([q[0], q[1]], .06, BAND, 5)
            m.tube([(w - q[0][0], *q[0][1:]), (w - q[1][0], *q[1][1:])], .06, BAND, 5)
        m.box(inset, w - inset, -o - .02, -o + .08, self.cut - .05, self.cut + .05, TIMBER, "b")
        r = self.ridge
        m.lathe([(.05, r), (.05, r + .12), (.1, r + .2), (.05, r + .29), (.035, r + .42), (.075, r + .5), (.03, r + .58), (.022, r + .9), (.05, r + .96), (.016, r + 1.03), (.004, r + 1.45)], (w / 2, self.run), TIMBER, 5 if p.Detail.far else 8)
        for s in (-1, 1):  # canes en los aleros
            m.box(w / 2 + s * (w / 2 + .02) - .05, w / 2 + s * (w / 2 + .02) + .05, -o, .05, self.eave - .16, self.eave - .04, TIMBER)
        return m

    def build(self, m):
        half = self.tiles()
        m.add(half)
        m.add(half, Matrix.Translation((0, self.width, 0)) @ Matrix.Scale(-1, 4, (0, 1, 0)))
        a, b = self.ends(self.ridge)
        m.tube([(a, self.width / 2, self.ridge + .02), (b, self.width / 2, self.ridge + .02)], .085, BAND, 6)
        n = 0 if p.Detail.far else round((b - a) / .24)
        for i in range(n):  # tejas de cresta
            x = a + (b - a) * (i + .5) / n
            m.add(CREST, Matrix.Translation((x, self.width / 2, self.ridge + .08)))
        if self.hips[0]:
            m.add(self.gable(), spin(0, self.width, -90))
        if self.hips[1]:
            m.add(self.gable(), spin(self.length, 0, 90))


def body(length, width, ridge, rng, front=None, right=None, back=None, left=None, hips=(True, True), wall=None):
    """Cuerpo rectangular con su cubierta. Cada lado lleva su lista de huecos; `None` lo omite."""
    m = Mesh()
    wall = wall or length
    for openings, size, at in ((front, wall, spin(0, 0, 0)), (right, width, spin(length, 0, 90)), (back, wall, spin(wall, width, 180)), (left, width, spin(0, width, -90))):
        if openings is not None:
            m.add(side(size, openings, rng), at)
    Roof(length, width, ridge, hips=hips).build(m)
    return m


def island():
    """Pabellón de la isla, la vivienda del guarda: cuerpo principal y ala con piñón hacia el lago."""
    m, rng = Mesh(), random.Random(1841)
    m.add(body(6.1, 3.3, RIDGE, rng, [(1.5, 1.0, "v")], [(1.7, .85, "p")], [(1.2, 1.0, "v"), (3.1, .85, "p"), (4.8, 1.0, "v")], [(1.65, 1.2, "v")]), shift(-6.1, -.3))
    m.add(body(3.8, 2.6, 3.75, rng, [(1.1, .8, "v")], None, [(1.1, .8, "v")], [(1.3, 1.3, "v")], (True, False), 2.2), spin(-.5, -2.5, 90))
    stack(m, -3.6, 1.35, 3.4, 4.75)
    return m


def land():
    """Pabellón de tierra, el salón de la sociedad ornitológica, con el frente a Horse Guards Road."""
    m, rng = Mesh(), random.Random(1840)
    m.add(body(4.7, 5.05, RIDGE, rng, [(1.25, 1.1, "v"), (3.4, 1.1, "v")], [(1.2, .85, "v"), (4.25, .9, "p")], [(2.35, 1.2, "v")], [(1.5, 1.0, "v"), (3.55, 1.0, "v")]), spin(10.75, -4.7, 90))
    stack(m, 8.22, -1.5, 3.4, 4.8)
    return m


def trunk(m, x, y, z0, z1, rng, r=.095):
    """Pie derecho de tronco sin labrar, con muñones de rama."""
    n = 3 if p.Detail.far else 7
    pts = [(x + rng.uniform(-.035, .035) * (0 < i < n - 1), y + rng.uniform(-.035, .035) * (0 < i < n - 1), z0 + (z1 - z0) * i / (n - 1)) for i in range(n)]
    m.tube(pts, lambda t: r * (1.18 - .3 * t + .05 * math.sin(9 * t + x)), BARK, 5 if p.Detail.far else 9)
    if not p.Detail.far:
        for _ in range(3):
            z, q = rng.uniform(z0 + .8, z1 - .4), rng.uniform(0, 6.28)
            m.tube([(x, y, z), (x + .17 * math.cos(q), y + .17 * math.sin(q), z + .07)], lambda t: .04 - .012 * t, BARK, 6)


def branch(m, a, b, r, rng, bow=.03):
    """Rama entre dos puntos, algo torcida."""
    mid = [(u + v) / 2 + rng.uniform(-bow, bow) for u, v in zip(a, b)]
    m.tube([a, mid, b], lambda t: r * (1.1 - .2 * t), BARK, 4 if p.Detail.far else 6)


def lattice(m, a, b, z0=FLOOR, z1=2.05, step=.24):
    """Celosía de listones en rombo entre dos puntos de la planta, con bastidor."""
    d = math.dist(a, b)
    f, h = Mesh(), z1 - z0
    for box in ((0, d, z0, z0 + .07), (0, d, z1 - .07, z1), (0, d, 1.0, 1.06)):
        f.box(box[0], box[1], -.03, .03, box[2], box[3], BARK)
    q = -h
    while q < d + h and not p.Detail.far:
        for s in (-1, 1):
            t0, t1 = (max(0, -q), min(h, d - q)) if s > 0 else (max(0, q - d), min(h, q))
            if t1 - t0 > .08:
                f.tube([(q + s * t0, .012 * s, z0 + t0), (q + s * t1, .012 * s, z0 + t1)], .013, BARK, 4)
        q += step
    m.add(f, spin(*a, math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))))


def gallery(length=8.9, width=2.72):
    """Galería-puente de troncos sobre el canal que une los pabellones, con entrada por el extremo de tierra."""
    m, rng = Mesh(), random.Random(41)
    roof = Roof(length, width, 2.98, 2.12, .3, (False, True), .4)
    roof.build(m)
    n = 1 if p.Detail.far else round(length / .16)
    for i in range(n):  # tablazón
        a, b = length * i / n, length * (i + 1) / n
        m.box(a + .006, b - .006, 0, width, FLOOR - .06, FLOOR, BOARD, "" if n > 1 else "d")
    for y in (.15, width / 2, width - .15):
        m.box(0, length, y - .09, y + .09, FLOOR - .3, FLOOR - .06, BARK, "t")
    posts = [.18, 1.95, 3.72, 5.5, 7.15, 8.72]
    for y, face in ((.13, -1), (width - .13, 1)):
        xs = [x for x in posts if y > 1 or x < 5.6]  # al sur, la mitad de tierra la cierra el otro pabellón
        branch(m, (0, y, 2.06), (xs[-1] + .15, y, 2.06), .075, rng, .02)
        for x in xs:
            trunk(m, x, y, -1.1, 2.08, rng)
        for a, b in zip(xs, xs[1:]):
            for s, x in ((1, a), (-1, b)):  # tornapuntas curvas que forman el arco
                m.tube([(x, y, 1.42), (x + s * .16, y, 1.72), (x + s * .52, y, 2.02)], .042, BARK, 4 if p.Detail.far else 6)
            if y > 1 and a in (5.5, 7.15):
                continue  # la entrada y la celosía
            for z in (.32, .98):
                branch(m, (a, y, z), (b, y, z), .04, rng, .02)
            half = (b - a) / 3
            for i in range(3):  # antepecho de ramas cruzadas
                branch(m, (a + half * i, y, .32), (a + half * (i + 1), y, .98), .026, rng)
                branch(m, (a + half * i, y, .98), (a + half * (i + 1), y, .32), .026, rng)
    m.box(5.62, 7.03, width, width + .45, -.6, FLOOR - .03, STONE, "d")
    lattice(m, (7.2, width - .13), (8.72, width - .13))
    lattice(m, (8.72, .13), (8.72, width - .13))
    porch = Mesh()  # piñón sobre la entrada
    Roof(1.75, 2.05, 3.0, 2.12, .26, (True, False), .02).build(porch)
    m.add(porch, spin(5.3, width + .12, -90))
    return m


def build(define, put):
    define("pabellon_isla", island(), shift())
    define("pabellon_tierra", land(), shift())
    define("galeria", gallery(), shift())
