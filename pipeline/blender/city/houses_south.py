"""Acera este, de Derby Gate a Bridge Street, y los dos frentes de Richmond House. Mismo convenio que houses.py."""
import math
import random

from mathutils import Matrix

import kit as k
import parts as p
from houses import AMBER, BATH, RED, SANDSTONE, STOCK, bay_window, even, lights, parapet, plinth
from kit import SLATE, STUCCO, Hole, side
from mesh import Mesh
from parts import GRANITE, LEAD, RUSTIC, STONE, WALL


# --- 47, antiguo Whitehall Club (C. O. Parnell, 1864-66): palacio veneciano, friso tallado, esquina ----------
def n47(w=13.2, deep=24.0):
    m, rng = Mesh(), random.Random(47)

    def front(f, x0, x1, n, doors):
        xs = [x0 + x for x in even(x1 - x0, n, .55)]
        holes = [Hole(x, 1.4, .1 if i in doors else 1.25, 3.1, .7) for i, x in enumerate(xs)]
        k.wall(f, x0, x1, 0, 4.7, 0, holes, RUSTIC, .45, STONE, course=.47, joint=.045)
        for i, h in enumerate(holes):
            if i in doors:
                k.door(f, h, .34, rng, "puerta", (2, 4))
            else:
                k.light(f, h, .32, rng, 2, 2, p.OAK)
                f.box(h.box[0] - .1, h.box[1] + .1, -.12, .2, 1.1, 1.25, STONE, "b")
            p.arch(f, h.x, h.spring, h.rise, 0, .02, .42, 5 if p.Detail.far else 9, STONE, .05)
            if not p.Detail.far:
                p.blob(f, (h.x, -.2, h.box[3] + .3), .17, 1.25, 9)  # máscara de la clave
        plinth(f, x0, x1, 0, .75, GRANITE, .12)
        k.cornice(f, [(x0, 0), (x1, 0)], 4.55, 5.35, .34, STONE, 0, True, .55)

        # planta noble: arcos sobre columnas exentas, con enjutas talladas
        holes = [Hole(x, 1.35, 6.15, 8.3, .675) for x in xs]
        k.wall(f, x0, x1, 5.3, 9.6, 0, holes, WALL, .35)
        for h in holes:
            k.light(f, h, .24, rng, 2, 2)
            k.archivolt(f, h, 0, .2, .1, True, STONE, False)
            for s in (-1, 1):
                c = h.x + s * (h.w / 2 + .17)
                f.box(c - .17, c + .17, -.34, 0, 5.35, 6.1, STONE, "bd")
                f.lathe([(.15, 6.1), (.15, 6.2), (.115, 6.26), (.11, 7.9), (.17, 8.1), (.17, 8.2)], (c, -.17), STONE, 6 if p.Detail.far else 12)
                f.box(c - .19, c + .19, -.36, 0, 8.18, 8.34, STONE, "b")
                k.rosette(f, h.x + s * .92, 9.1, 0, .15)
            for i in range(5):
                p.baluster(f, h.x + (i - 2) * .26, -.16, 5.5, 6.0, 7)
            f.box(h.x - .75, h.x + .75, -.3, .1, 5.98, 6.12, STONE, "b")
        k.string(f, [(x0, 0), (x1, 0)], 9.5, .2, .36)

        def third(h, i):
            k.architrave(f, h, 0, .18, .08, .07)
            p.pediment(f, h.x, h.box[3] + .2, h.w + .4, -.08, .08, i % 2 == 0)
        holes = [Hole(x, 1.15, 10.5, 12.35) for x in xs]
        k.wall(f, x0, x1, 9.8, 13.4, 0, holes, WALL, .3)
        for i, h in enumerate(holes):
            k.light(f, h, .2, rng, 1, 2)
            third(h, i)
        # friso muy tallado con óculos-ventana bajo la cornisa de modillones
        k.string(f, [(x0, 0), (x1, 0)], 13.35, .12, .24)
        holes = [Hole(x, 1.0, 13.95, 15.1) for x in xs]
        k.wall(f, x0, x1, 13.5, 15.5, 0, holes, STONE, .3)
        for h in holes:
            k.light(f, h, .2, rng, 1, 1)
            k.architrave(f, h, 0, .13, .06, 0, STONE, False)
        cuts = [x0 + .15, *[v for h in holes for v in (h.box[0] - .2, h.box[1] + .2)], x1 - .15]
        for a, b in zip(cuts[::2], cuts[1::2]):
            if b - a > .3:
                k.scrolls(f, a, b, 13.95, 14.55, 0, STONE)
                k.scrolls(f, a, b, 14.6, 15.15, 0, STONE, 1)
        k.cornice(f, [(x0, 0), (x1, 0)], 15.45, 17.2, .95, STONE, .5, True, .3)
        k.balustrade(f, (x0, x1), .1, 17.2, .95, [x0 + (x1 - x0) * i / 3 for i in (1, 2)])
        for x, s in ((x0, -1), (x1, 1)):
            for z0, z1 in ((5.4, 9.5), (9.9, 13.3)):
                k.quoins(f, x, s, z0, z1, 0, STONE, .4, .06)
    front(m, 0, w, 5, (2,))
    f = Mesh()
    front(f, -deep, 0, 9, (4,))
    m.add(f, side(w))
    # cubierta y chimeneas «venecianas» de piedra en las esquinas
    m.box(.05, w, .3, deep, 17.1, 17.3, LEAD, "d")
    k.body(m, [(3, 3), (w - .2, 3), (w - .2, deep - 1), (3, deep - 1)], 17.2, 21.8, STONE)
    k.string(m, [(3, deep - 1), (3, 3), (w - .2, 3)], 21.4, .25, .45)
    for i in range(4):
        x = 4.6 + i * 2.35
        m.box(x - .5, x + .5, 2.96, 3, 18.4, 20.4, p.DARK, "b")
        p.window(m, x, 18.4, 20.4, 1.0, 2.9, rng, 2, 2, k.WHITE)
    for x, y in ((1.1, 1.3), (w - 1.0, 1.3), (1.1, deep - 1.4)):
        venetian(m, x, y, 17.2, 6.2)
    return m


def venetian(m, x, y, z, h):
    """Chimenea de piedra con arcos ciegos y coronación acampanada."""
    s = .62
    plan = [(x - s, y - s), (x + s, y - s), (x + s, y + s), (x - s, y + s)]
    t = z + h
    m.sweep([(.1, z), (.1, z + .5), (0, z + .6), (0, t - 1.9), (.1, t - 1.8), (.1, t - 1.6), (0, t - 1.55), (0, t - .9), (.32, t - .45), (.4, t - .4), (.4, t - .15), (.1, t), (-s, t)], plan, STONE, closed=True, caps=False)
    if p.Detail.far:
        return
    for i in range(4):
        f = Mesh()
        for c in (-.28, .28):
            hole = Hole(c, .34, z + 1.0, t - 2.4, .17)
            k.ring(f, c, hole.spring, .17, .17, .06, -s - .05, .05, STONE, hole)
            f.box(c - .17, c + .17, -s - .012, -s, hole.z0, hole.spring, p.DARK, "b")
            for q in (-1, 1):
                f.box(*sorted((c + q * .17, c + q * .23)), -s - .05, -s, hole.z0, hole.spring, STONE, "b")
        m.add(f, Matrix.Translation((x, y, 0)) @ Matrix.Rotation(math.pi / 2 * i, 4, "Z"))


# --- paso entre los números 53 y 54: hueco real en la planta; el muro y la puerta son estimados -----------------
def passage(w=3.0):
    m, rng = Mesh(), random.Random(3)
    h = Hole(w / 2, 1.7, .05, 2.5, .45, False)
    k.wall(m, 0, w, 0, 11.5, 2.6, [h], STOCK, .3, STOCK)
    k.door(m, h, 2.8, rng)
    k.ring(m, h.x, h.spring, h.w / 2, h.rise, .24, 2.55, .06, RED, h)
    k.string(m, [(0, 2.6), (w, 2.6)], 11.4, .1, .3)
    for x, left, z in ((0, False, 17.2), (w, True, 16.3)):  # medianeras de las casas vecinas
        f = Mesh()
        f.wall(*((-11, -.05) if left else (.05, 11)), -.3, z, 0, [], STOCK, 2)
        # la cara mira al paso, al revés que en el resto
        m.add(f, Matrix.Translation((x, 0, 0)) @ (Matrix.Rotation(math.pi / 2, 4, "Z") if not left else Matrix.Rotation(-math.pi / 2, 4, "Z")))
    return m


# --- 45 y 46 (origen 1750-53, fachada c. 1860-70): cinco plantas y sótano, tres vanos, cornisa de modillones --
def _pair(m, w, rng, door_left):
    xs = even(w, 3, .3)
    d = 0 if door_left else 2
    holes = [Hole(x, 1.3, .15 if i == d else .95, 3.2, .3, False) for i, x in enumerate(xs)]
    k.wall(m, 0, w, 0, 4.1, 0, holes, STONE, .42, STONE, course=.45, joint=.028)
    for i, h in enumerate(holes):
        if i == d:
            k.door(m, h, .32, rng)
            for s in (-1, 1):
                k.shaft(m, h.x + s * .86, 0, .1, 3.7, .26, .2)
            k.hood(m, h.x, 2.3, 3.72, -.05, .3)
            m.box(h.x - .95, h.x + .95, -.75, .3, -.5, .12, STONE, "bd")
        else:
            k.light(m, h, .28, rng, 1, 2)
            k.ring(m, h.x, h.spring, h.w / 2, h.rise, .14, -.05, .05, STONE, h)
            m.box(h.box[0] - .08, h.box[1] + .08, -.12, .2, .82, .95, STONE, "b")
    k.string(m, [(0, 0), (w, 0)], 4.0, .16, .34)

    def noble(h, i):
        k.architrave(m, h, 0, .17, .08)
        p.pediment(m, h.x, h.box[3] + .19, h.w + .52, -.1, .1, i == 1)
        for s in (-1, 1):
            k.console(m, h.x + s * (h.w / 2 + .2), h.box[3] + .2, -.06, .36, .16)
    k.storey(m, w, 4.3, 8.0, xs, 1.1, 5.0, 7.1, WALL, rng, dress=noble, cols=1, rows=2)
    k.string(m, [(0, 0), (w, 0)], 4.72, .09, .16)
    k.string(m, [(0, 0), (w, 0)], 7.95, .1, .22)

    def second(h, i):
        k.architrave(m, h, 0, .16, .07)
        k.hood(m, h.x, h.w + .5, h.box[3] + .19, 0, .2, False)
    k.storey(m, w, 8.05, 11.2, xs, 1.08, 8.6, 10.45, WALL, rng, dress=second, cols=1, rows=2)
    k.storey(m, w, 11.2, 14.0, xs, 1.05, 11.65, 13.2, WALL, rng, dress=lambda h, i: k.architrave(m, h, 0, .15, .06, .05), cols=1, rows=2)
    k.string(m, [(0, 0), (w, 0)], 13.85, .1, .2)
    k.storey(m, w, 14.0, 16.1, xs, 1.0, 14.35, 15.6, WALL, rng, dress=lambda h, i: k.architrave(m, h, 0, .13, .05), cols=1, rows=2)
    k.cornice(m, [(0, 0), (w, 0)], 16.0, 17.6, .85, STONE, .55, True, .32)
    k.railing(m, .15, w - .15, -1.35, .12, 1.2, .14, True, 1.35)
    m.box(.05, w - .05, -1.45, 0, -.3, .12, STONE, "bd")
    m.box(.35, w - .35, -1.2, -.05, .1, .125, p.DARK, "bdfrl")
    return xs


def n46(w=7.6):
    m, rng = Mesh(), random.Random(46)
    xs = _pair(m, w, rng, True)
    # ático retranqueado de dos alturas: el LiDAR marca aquí 24-25 m a dos metros de la fachada
    parapet(m, 0, w, .15, 17.6, .55)
    k.mansard(m, 0, w, .8, 12, 17.7, 4.7, 1.5)
    k.mansard(m, .4, w - .4, 2.6, 11, 22.3, 2.6, 1.2)
    for x in xs:
        k.dormer(m, x, 1.0, 18.3, 1.35, 1.9, rng, 1.8, "curvo")
    k.dormer(m, w / 2, 2.8, 22.7, 1.6, 1.4, rng, 1.6, "plano")
    k.chimney(m, .5, 6, 18, 26.4, 3.2, .85, STOCK, 6, along=True)
    return m


def n45(w=7.6):
    m, rng = Mesh(), random.Random(45)
    xs = _pair(m, w, rng, False)
    parapet(m, 0, w, .15, 17.6, .55)
    k.mansard(m, 0, w, .8, 12, 17.7, 3.4, 2.3)
    for x in (xs[0], xs[2]):
        k.dormer(m, x, 1.1, 18.2, 1.3, 1.7, rng, 2.2)
    k.chimney(m, w - .5, 6, 17, 23.4, 3, .85, STOCK, 6, along=True)
    party(m, w, 13.2, 17.6)
    return m


def party(m, x, z0, z1, deep=10, mat=STOCK, left=False):
    """Medianera vista por encima de la casa vecina."""
    f = Mesh()
    f.wall(-deep if left else 0, 0 if left else deep, z0, z1, 0, [], mat, 3)
    m.add(f, side(x, left))


# --- 44 (c. 1753, reformada a principios del XIX): estuco, cuatro plantas, bajo acanalado, mansarda ----------
def n44(w=7.9):
    m, rng, xs = Mesh(), random.Random(44), even(7.9, 3, .35)
    holes = [Hole(xs[0], 1.15, .12, 2.5, .575), Hole(xs[1], 1.15, .8, 2.5, .575), Hole(xs[2], 1.15, .8, 2.5, .575)]
    k.wall(m, 0, w, 0, 3.75, 0, holes, STUCCO, .32, STUCCO, course=.375, joint=.022)
    k.door(m, holes[0], .24, rng)
    for h in holes[1:]:
        k.light(m, h, .2, rng, 3, 4)
        m.box(h.box[0] - .08, h.box[1] + .08, -.09, .1, .68, .8, STUCCO, "b")
    k.string(m, [(0, 0), (w, 0)], 3.7, .13, .24, STUCCO)

    def noble(h, i):
        k.architrave(m, h, 0, .14, .05, 0, STUCCO, False)
        k.hood(m, h.x, h.w + .55, h.box[3] + .17, 0, .2, True, STUCCO)
        k.balconette(m, h.x, h.w + .5, h.z0 - .02, 0, .34, .7)
    k.storey(m, w, 3.9, 7.4, xs, 1.1, 4.25, 6.6, STUCCO, rng, dress=noble, cols=3, rows=4, jamb=STUCCO)
    k.storey(m, w, 7.4, 10.3, xs, 1.08, 7.95, 9.65, STUCCO, rng, dress=lambda h, i: k.architrave(m, h, 0, .12, .04, 0, STUCCO), cols=3, rows=4, jamb=STUCCO)
    k.string(m, [(0, 0), (w, 0)], 7.35, .06, .16, STUCCO)
    k.storey(m, w, 10.3, 12.3, xs, 1.05, 10.65, 11.85, STUCCO, rng, dress=lambda h, i: k.architrave(m, h, 0, .11, .04, 0, STUCCO), cols=3, rows=2, jamb=STUCCO)
    k.cornice(m, [(0, 0), (w, 0)], 12.15, 12.75, .34, STUCCO, 0, False, .3)
    parapet(m, 0, w, .02, 12.7, .75, STUCCO, STUCCO)
    k.mansard(m, 0, w, .7, 10, 12.9, 4.2, 1.7)
    k.dormer(m, xs[0], .95, 13.6, 1.3, 1.75, rng, 1.9, "plano", face=STUCCO, cols=2)
    k.dormer(m, xs[2], .95, 13.6, 1.3, 1.75, rng, 1.9, "plano", face=STUCCO, cols=2)
    k.dormer(m, xs[1], .95, 13.6, 1.3, 1.75, rng, 1.9, "plano", face=STUCCO, cols=2)
    k.chimney(m, w - .5, 5, 12, 19.3, 3, .85, STOCK, 6, along=True)
    k.railing(m, xs[0] + .95, w - .1, -1.2, .1, 1.05, .13, False, 1.2)
    m.box(xs[0] + .9, w - .05, -1.28, 0, -.3, .1, STONE, "bd")
    m.box(xs[0] + 1.1, w - .25, -1.05, -.05, .08, .105, p.DARK, "bdfrl")
    return m


# --- 43 (c. 1753): ladrillo ocre grisáceo, tres plantas y tres vanos, portada dórica a la derecha -------------
def n43(w=7.8):
    m, rng, xs = Mesh(), random.Random(43), even(7.8, 3, .4)
    door = Hole(xs[2], 1.1, .15, 2.45, .55)
    holes = [Hole(x, 1.12, .95, 2.9) for x in xs[:2]] + [door]
    k.wall(m, 0, w, 0, 3.7, 0, holes, STOCK, .16, STUCCO)
    k.door(m, door, .12, rng, "puerta", (2, 3))
    for s in (-1, 1):  # tres cuartos de columna dórica y entablamento de madera
        c = door.x + s * .78
        m.box(c - .17, c + .17, -.36, 0, .1, .3, k.WHITE, "bd")
        m.lathe([(.15, .3), (.15, .36), (.125, .42), (.12, 1.4), (.1, 2.78), (.13, 2.84), (.13, 2.9)], (c, -.18), k.WHITE, 7 if p.Detail.far else 14)
        m.box(c - .16, c + .16, -.34, 0, 2.9, 3.02, k.WHITE, "b")
    k.cornice(m, [(door.x - .98, 0), (door.x - .98, -.3), (door.x + .98, -.3), (door.x + .98, 0)], 3.0, 3.5, .24, k.WHITE, .22, False, .5)
    m.box(door.x - .95, door.x + .95, -.8, .2, -.4, .14, STONE, "bd")

    def flat_arch(h, i):  # dintel de ladrillo aplantillado, más rojo
        n = 3 if p.Detail.far else 11
        for j in range(n):
            lo, hi = [h.x + h.w * (q / n - .5) for q in (j, j + 1)], [h.x + h.w * 1.32 * (q / n - .5) for q in (j, j + 1)]
            m.polygon([(lo[0] + .004, h.box[3]), (lo[1] - .004, h.box[3]), (hi[1] - .004, h.box[3] + .34), (hi[0] + .004, h.box[3] + .34)], -.012, .01, RED)
        m.box(h.box[0] - .06, h.box[1] + .06, -.07, .12, h.z0 - .1, h.z0, STONE, "b")
    for i, h in enumerate(holes[:2]):
        k.light(m, h, .1, rng, 3, 4)
        flat_arch(h, i)
    m.box(0, w, -.05, .01, 3.72, 3.98, STONE, "b")
    k.storey(m, w, 3.9, 7.4, xs, 1.1, 4.45, 6.55, STOCK, rng, dress=flat_arch, cols=3, rows=4, depth=.1, jamb=STUCCO)
    m.box(0, w, -.04, .01, 7.3, 7.5, STONE, "b")
    k.storey(m, w, 7.45, 10.6, xs, 1.08, 7.95, 9.6, STOCK, rng, dress=flat_arch, cols=3, rows=4, depth=.1, jamb=STUCCO)
    k.cornice(m, [(0, 0), (w, 0)], 10.3, 10.85, .3, STONE, 0, False, .3)
    parapet(m, 0, w, .02, 10.8, .85, STOCK)
    k.mansard(m, 0, w, .7, 9.9, 11.1, 4.4, 2.2, SLATE)
    for x in (xs[0], xs[1], xs[2]):
        k.dormer(m, x, 1.0, 12.0, 1.15, 1.55, rng, 2.2, "plano", face=k.WHITE, cols=2)
    k.chimney(m, .5, 5, 11, 18.4, 3, .85, STOCK, 6, along=True)
    k.railing(m, .1, xs[2] - 1.0, -1.15, .1, 1.05, .13, False, 1.15)
    m.box(.05, xs[2] - .95, -1.23, 0, -.3, .1, STONE, "bd")
    m.box(.25, xs[2] - 1.15, -1.0, -.05, .08, .105, p.DARK, "bdfrl")
    return m


# --- 41 y 42 (c. 1870-80): cuatro plantas, bajo alto con pilastras dóricas, balconcillos y cornisas curvadas --
def n41(w=13.5):
    m, rng, xs = Mesh(), random.Random(41), even(13.5, 5, .5)
    holes = [Hole(x, 1.45, .15 if i == 2 else 1.05, 3.95) for i, x in enumerate(xs)]
    k.wall(m, 0, w, 0, 4.7, 0, holes, STONE, .45)
    for i, h in enumerate(holes):
        if i == 2:
            k.door(m, h, .34, rng, "puerta", (2, 4))
            k.architrave(m, h, 0, .2, .1, .08, STONE, False)
            m.box(h.x - 1.2, h.x + 1.2, -.9, .3, -.5, .14, STONE, "bd")
        else:
            k.light(m, h, .3, rng, 1, 2)
            k.panel(m, h.box[0], h.box[1], .35, .92, 0)
            m.box(h.box[0] - .1, h.box[1] + .1, -.12, .2, .93, 1.05, STONE, "b")
    mids = [(a + b) / 2 for a, b in zip(xs, xs[1:])]
    for x in (.32, mids[0], mids[1] - .12, mids[2] + .12, mids[3], w - .32):
        k.shaft(m, x, 0, 0, 4.6, .52, .16)
    k.cornice(m, [(0, -.1), (w, -.1)], 4.55, 5.6, .42, STONE, 0, True, .6)

    def noble(h, i):
        k.architrave(m, h, 0, .18, .08, 0, STONE, False)
        p.pediment(m, h.x, h.box[3] + .2, h.w + .6, -.1, .1, False)
        for s in (-1, 1):
            k.console(m, h.x + s * (h.w / 2 + .22), h.box[3] + .21, -.07, .42, .18)
        k.balconette(m, h.x, h.w + .75, h.z0 - .02, 0, .42, .68)
    k.storey(m, w, 5.55, 9.6, xs, 1.25, 6.05, 8.45, WALL, rng, dress=noble, cols=1, rows=2)
    k.string(m, [(0, 0), (w, 0)], 9.75, .12, .24)

    def swept(h, i):  # cornisa de lados cóncavos sobre el dintel
        k.architrave(m, h, 0, .16, .07)
        z, half = h.box[3] + .18, h.w / 2 + .3
        n = 4 if p.Detail.far else 8
        line = [(h.x + half * (-1 + 2 * j / n), z + .3 * (1 - abs(-1 + 2 * j / n)) ** 1.8) for j in range(n + 1)]
        for (a0, c0), (a1, c1) in zip(line, line[1:]):
            m.face([(a0, -.07, z - .05), (a1, -.07, z - .05), (a1, -.07, c1), (a0, -.07, c0)], STONE)
            m.face([(a0, -.07, c0), (a1, -.07, c1), (a1, -.24, c1 + .06), (a0, -.24, c0 + .06)], STONE)
            m.face([(a0, -.24, c0 + .06), (a1, -.24, c1 + .06), (a1, -.24, c1 + .15), (a0, -.24, c0 + .15)], STONE)
            m.face([(a0, -.24, c0 + .15), (a1, -.24, c1 + .15), (a1, 0, c1 + .2), (a0, 0, c0 + .2)], STONE)
    k.storey(m, w, 9.8, 13.1, xs, 1.2, 10.4, 12.2, WALL, rng, dress=swept, cols=1, rows=2)
    k.storey(m, w, 13.1, 15.8, xs, 1.12, 13.6, 15.05, WALL, rng, dress=lambda h, i: k.architrave(m, h, 0, .15, .06, .05), cols=1, rows=2)
    k.string(m, [(0, 0), (w, 0)], 13.0, .1, .22)
    k.cornice(m, [(0, 0), (w, 0)], 15.7, 17.1, .72, STONE, .5, True, .36)
    k.balustrade(m, (0, w), .1, 17.1, .85, mids[:1] + mids[3:])
    for x, s in ((0, -1), (w, 1)):
        k.quoins(m, x, s, 5.65, 9.7, 0)
        k.quoins(m, x, s, 10.0, 12.95, 0)
    k.mansard(m, 0, w, .7, 13, 17.2, 4.0, 2.4)
    for x in (xs[0], xs[2], xs[4]):
        k.dormer(m, x, 1.1, 17.9, 1.5, 1.95, rng, 2.4)
    k.chimney(m, .5, 6, 11, 23.6, 3.2, .9, STOCK, 6, along=True)
    party(m, 0, 11.4, 17.2, left=True)
    for a, b in ((.1, xs[2] - 1.25), (xs[2] + 1.25, w - .1)):
        k.railing(m, a, b, -1.45, .14, 1.3, .16, True, 1.45)
        m.box(a - .08, b + .08, -1.55, 0, -.3, .14, STONE, "bd")
        m.box(a + .15, b - .15, -1.3, -.05, .12, .145, p.DARK, "bdfrl")
    return m


# --- 38 y 39 (c. 1870-80): bajo almohadillado en arquería con puerta central, marcos de orejas y frontones ----
def n38(w=17.2):
    m, rng, xs = Mesh(), random.Random(38), even(17.2, 5, .35)
    holes = [Hole(x, 1.95, .12 if i == 2 else 1.1, 3.35, .975) for i, x in enumerate(xs)]
    k.wall(m, 0, w, 0, 5.2, 0, holes, RUSTIC, .5, STONE, course=.52, joint=.045)
    for i, h in enumerate(holes):
        if i == 2:
            k.door(m, h, .4, rng, "puerta", (2, 4))
        else:
            k.light(m, h, .36, rng, 2, 2, p.OAK)
            m.box(h.box[0], h.box[1], .1, .4, .3, 1.1, STONE, "bd")
        p.arch(m, h.x, h.spring, h.rise, 0, .02, .62, 5 if p.Detail.far else 11, RUSTIC, .06)
        for s in (-1, 1):
            m.box(*sorted((h.x + s * h.w / 2, h.x + s * (h.w / 2 + .5))), -.1, .02, 3.2, 3.4, STONE, "b")
    plinth(m, 0, xs[2] - 1.05, 0, .8, STONE, .1)
    plinth(m, xs[2] + 1.05, w, 0, .8, STONE, .1)
    k.cornice(m, [(0, 0), (w, 0)], 5.1, 5.9, .36, STONE, 0, True, .5)

    def noble(h, i):
        k.architrave(m, h, 0, .2, .09, .12)
        p.pediment(m, h.x, h.box[3] + .24, h.w + .8, -.12, .12, i in (1, 3))
        for j in range(7):
            p.baluster(m, h.x + (j - 3) * .24, -.12, 5.95, 6.45, 7)
        m.box(h.x - 1.0, h.x + 1.0, -.27, .1, 6.42, 6.56, STONE, "b")
    k.storey(m, w, 5.85, 10.2, xs, 1.45, 6.6, 8.95, WALL, rng, dress=noble, cols=2, rows=2)
    k.string(m, [(0, 0), (w, 0)], 10.3, .14, .28)

    def second(h, i):
        k.architrave(m, h, 0, .18, .08, .1)
        k.hood(m, h.x, h.w + .62, h.box[3] + .24, 0, .22)
    k.storey(m, w, 10.2, 14.1, xs, 1.4, 11.1, 13.0, WALL, rng, dress=second, cols=2, rows=2)

    def third(h, i):
        k.architrave(m, h, 0, .16, .07, .09)
        p.keystone(m, h.x, h.box[3] - .02, h.box[3] + .34, .26, -.16, 0)
    k.storey(m, w, 14.1, 17.0, xs, 1.35, 14.6, 16.1, WALL, rng, dress=third, cols=2, rows=2)
    k.string(m, [(0, 0), (w, 0)], 14.0, .1, .22)
    k.cornice(m, [(0, 0), (w, 0)], 16.85, 18.35, .8, STONE, .62, True, .38)
    edges = [(a + b) / 2 for a, b in zip(xs, xs[1:])]
    k.balustrade(m, (0, w), .1, 18.35, .95, edges)
    for x in (.35, *edges, w - .35):
        k.shaft(m, x, 0, 10.6, 13.95, .5, .1, STONE, .4, "jonico")
        k.shaft(m, x, 0, 6.0, 10.3, .56, .12, STONE, .46, "jonico")
    k.mansard(m, 0, w, .8, 16, 18.4, 5.6, 3.4)
    for x in (xs[0], xs[1], xs[3], xs[4]):
        k.dormer(m, x, 1.3, 19.3, 1.6, 2.1, rng, 2.6, "curvo")
    for x in (.55, w - .55):
        k.chimney(m, x, 7, 18, 26.6, 3.4, .95, STOCK, 7, along=True)
    return m


# --- 37 (H. Cotton, 1874): un solo vano de seis plantas, arcos de medio punto y columnillas de arenisca roja --
def n37(w=4.3):
    m, rng, x = Mesh(), random.Random(37), 4.3 / 2
    k.shopfront(m, 0, w, 4.3, 0, rng, 1)
    levels = ((4.35, 8.2, 5.3, 6.9), (8.2, 12.0, 9.15, 10.75), (12.0, 15.7, 12.9, 14.45), (15.7, 19.2, 16.55, 18.0), (19.2, 22.4, 20.0, 21.25))
    for n, (z0, z1, lo, hi) in enumerate(levels):
        lancets = 2 if n < 2 else 3
        half = 2.9 / lancets / 2
        xs = [x + (i - (lancets - 1) / 2) * 2 * half for i in range(lancets)]
        hw = 2 * half - .26

        def arches(h, i):
            k.ring(m, h.x, h.spring, h.w / 2, h.rise, .13, -.08, .08, STONE, h)
            for t in range(1 if p.Detail.far else 5):  # dovelas alternas rojas
                q = math.pi * (t + .5) / 5
                m.polygon([(h.x + r * math.cos(a), h.spring + r * math.sin(a)) for r, a in ((h.w / 2 + .01, q + .16), (h.w / 2 + .01, q - .16), (h.w / 2 + .12, q - .16), (h.w / 2 + .12, q + .16))][::-1], -.095, -.05, SANDSTONE)
        k.storey(m, w, z0, z1, xs, hw, lo, hi, WALL, rng, rise=hw / 2, dress=arches, cols=1, rows=2, depth=.26)
        for i in range(lancets + 1):
            c = x + (i - lancets / 2) * 2 * half
            m.lathe([(.12, lo), (.12, lo + .1), (.085, lo + .16), (.08, hi - .26), (.13, hi - .08), (.13, hi)], (c, -.05), SANDSTONE, 6 if p.Detail.far else 12)
            m.box(c - .15, c + .15, -.2, .05, hi - .03, hi + .1, STONE, "b")
        m.box(.25, w - .25, -.16, .1, lo - .16, lo, STONE, "b")
        k.scrolls(m, .5, w - .5, z0 + .3, lo - .25, 0, STONE, n)
        k.string(m, [(0, 0), (w, 0)], z1 - .18, .12, .26)
        k.quoins(m, 0, -1, z0 + .1, z1 - .2, 0, STONE, .36, .05)
        k.quoins(m, w, 1, z0 + .1, z1 - .2, 0, STONE, .36, .05)
    k.cornice(m, [(0, 0), (w, 0)], 22.3, 23.5, .55, STONE, .36, False, .35)
    k.mansard(m, 0, w, .5, 13, 23.5, 3.2, 1.2)
    k.dormer(m, x, .7, 23.6, 2.2, 2.5, rng, 1.4, "frontón", cols=3)
    party(m, 0, 18, 23.6, 13, STOCK, True)
    k.chimney(m, .45, 6, 23, 28, 3, .8, STOCK, 5, along=True)
    return m


# --- 34-36 y 11-12 Bridge Street (c. 1900): esquina curva con cúpula, miradores someros, antepechos tallados --
def n34(w=10.7):
    m, rng, r = Mesh(), random.Random(34), 3.0
    straight, back = w, 10.6
    levels = ((4.6, 8.3, 5.75, 7.75), (8.3, 11.9, 9.4, 11.4), (11.9, 15.5, 13.05, 15.0), (15.5, 19.0, 16.6, 18.5), (19.0, 22.2, 19.95, 21.6))

    def plain(f, x0, x1, xs, oriel):
        k.shopfront(f, x0, x1, 4.55, 0, rng, max(2, round((x1 - x0) / 3.3)), 1)
        for n, (z0, z1, lo, hi) in enumerate(levels):
            flat = [x for x in xs if abs(x - oriel) > .3 or n > 3]
            holes = [Hole(x, 1.5, lo, hi) for x in flat]
            k.wall(f, x0, x1, z0, z1, 0, holes, WALL, .32)
            for i, h in enumerate(holes):
                k.light(f, h, .22, rng, 2, 2)
                lights(f, h, 0, STONE, 2)
                k.architrave(f, h, 0, .15, .06)
                apron(f, h.x, h.w + .3, lo, z0, n)
                if n in (2, 3):
                    balcony(f, h.x, 2.0, z0 + .32, 0)
                if n == 4:
                    p.pediment(f, h.x, hi + .15, h.w + .2, -.05, .05, i % 2 == 0)
            k.string(f, [(x0, 0), (x1, 0)], z1 - .16, .1, .22)
        bay_window(f, oriel, 2.9, [(a, b, c, d) for a, b, c, d in levels[:4]], rng, STONE, .42)
        k.cornice(f, [(x0, 0), (x1, 0)], 22.1, 23.4, .6, STONE, .5, True, .36)
        parapet(f, x0, x1, .05, 23.4, .8)

    def apron(f, x, width, lo, z0, n):
        f.box(x - width / 2, x + width / 2, -.1, 0, z0 + .32, lo - .14, STONE, "b")
        if n % 2 == 0:
            k.scrolls(f, x - width / 2 + .1, x + width / 2 - .1, z0 + .38, lo - .2, -.1, STONE, n)
        else:
            k.panel(f, x - width / 2 + .1, x + width / 2 - .1, z0 + .4, lo - .22, -.1)

    def balcony(f, x, width, z, y):
        f.box(x - width / 2, x + width / 2, -.62, y, z - .16, z, STONE, "b")
        for s in (-1, 1):
            k.console(f, x + s * (width / 2 - .2), z - .16, y, .5, .5)
        f.box(x - width / 2, x + width / 2, -.62, -.5, z + .62, z + .74, STONE, "")
        n = 7
        for i in range(n):
            p.baluster(f, x - width / 2 + .12 + (width - .24) * i / (n - 1), -.56, z, z + .64, 6)

    plain(m, 0, straight, [1.5, 5.35, 9.2], 5.35)
    f = Mesh()
    plain(f, r, r + back, [r + x for x in (1.05, 3.15, 5.3, 7.45, 9.55)], r + 5.3)
    turn = side(straight + r, False)  # Bridge Street: arranca tras la curva
    m.add(f, turn)
    # esquina curva de un vano
    cx, cy, n = straight, r, 5 if p.Detail.far else 9
    arc_at = lambda t, rad=r: (cx + rad * math.sin(t * math.pi / 2), cy - rad * math.cos(t * math.pi / 2))  # noqa: E731
    path = [arc_at(i / n) for i in range(n + 1)]
    chord = Matrix.Translation((cx, cy, 0)) @ Matrix.Rotation(math.pi / 4, 4, "Z")
    ground = Mesh()
    door = Hole(0, 1.7, .1, 3.5)
    for z0, z1, mat in ((0, 4.55, STONE), *((a, b, WALL) for a, b, _, _ in levels)):
        for (ax, ay), (bx, by) in zip(path, path[1:]):
            m.face([(ax, ay, z0), (bx, by, z0), (bx, by, z1), (ax, ay, z1)], mat)
    ground.box(-.95, .95, -r - .12, -r + .5, 0, 3.9, STONE, "bd")
    k.door(ground, door, -r - .2, rng, "escaparate", (2, 1))
    k.architrave(ground, door, -r - .12, .22, .12, .08, STONE, False)
    k.hood(ground, 0, 2.6, 3.8, -r - .12, .3)
    m.add(ground, chord)
    k.string(m, path, 4.3, .16, .3)
    f, shallow = Mesh(), Mesh()
    bay_window(shallow, 0, 2.7, [(a, b, c, d) for a, b, c, d in levels], rng, STONE, .5)
    f.add(shallow, Matrix.Translation((0, -r + .28, 0)))
    m.add(f, chord)
    for _, z1, _, _ in levels:
        k.string(m, path, z1 - .16, .1, .22)
    k.cornice(m, path, 22.1, 23.4, .6, STONE, 0, True, .36)
    # torreón y cúpula nervada con linterna
    c, seg = (cx - .1, cy + .1), 12 if p.Detail.far else 32
    m.lathe([(r + .05, 23.3), (r + .05, 24.0), (r - .2, 24.1), (r - .2, 26.2), (r + .12, 26.35), (r + .22, 26.55), (r + .22, 26.75), (r - .15, 26.85)], c, STONE, seg)
    for i in range(8):
        f = Mesh()
        h = Hole(0, .95, 24.5, 25.6, .3, False)
        f.box(-.48, .48, -r + .1, -r + .2, 24.5, 25.9, p.DARK, "b")
        p.window(f, 0, 24.5, 25.75, .95, -r + .08, rng, 2, 2, k.WHITE)
        k.architrave(f, Hole(0, .95, 24.5, 25.75), -r + .18, .14, .1)
        f.lathe([(.14, 24.1), (.14, 24.25), (.1, 24.32), (.1, 25.9), (.15, 26.05), (.15, 26.2)], (1.05, -r + .05), STONE, 6 if p.Detail.far else 10)
        m.add(f, Matrix.Translation((*c, 0)) @ Matrix.Rotation(math.pi / 4 * i, 4, "Z"))
    dome = [(2.85 * math.cos(q) ** .8 + .02, 26.85 + 4.1 * math.sin(q)) for q in (i / 12 * math.pi / 2 * .92 for i in range(13))]
    m.lathe(dome, c, LEAD, seg)
    for i in range(0 if p.Detail.far else 16):
        q = 2 * math.pi * i / 16
        m.tube([(c[0] + (a + .02) * math.cos(q), c[1] + (a + .02) * math.sin(q), b) for a, b in dome], .05, LEAD, 4)
    m.lathe([(.75, 30.75), (.75, 30.95), (.5, 31.0), (.5, 32.1), (.7, 32.2), (.7, 32.35), (.55, 32.5), (.3, 32.95), (.08, 33.2), (.06, 34.3), (.14, 34.4), (.01, 34.7)], c, LEAD, 8 if p.Detail.far else 16)
    # ático posterior con buhardillas
    k.mansard(m, 0, straight, .9, 13, 23.5, 3.5, 1.4)
    f = Mesh()
    k.mansard(f, r, r + back, .9, 12, 23.5, 3.5, 1.4)
    for x in (r + 1.7, r + 5.3, r + 8.9):
        k.dormer(f, x, 1.1, 23.9, 1.6, 2.1, rng, 1.6)
    m.add(f, turn)
    for x in (1.7, 5.35):
        k.dormer(m, x, 1.1, 23.9, 1.6, 2.1, rng, 1.6)
    k.chimney(m, .5, 6, 23, 29.5, 3, .9, STOCK, 6, along=True)
    return m


# --- vecino en Bridge Street: sin ficha; composición interpretada, solo anchura y altura medidas --------------
def bridge(w=12.1):
    m, rng, xs = Mesh(), random.Random(9), even(12.1, 5, .3)
    k.shopfront(m, 0, w, 4.6, 0, rng, 4, 2)
    levels = ((4.6, 8.4, 5.4, 7.6), (8.4, 11.9, 9.1, 11.0), (11.9, 15.2, 12.55, 14.3), (15.2, 17.8, 15.7, 17.1))
    for n, (z0, z1, lo, hi) in enumerate(levels):
        def dress(h, i, n=n):
            k.architrave(m, h, 0, .15, .06, .05 if n else 0)
            if n == 0:
                k.hood(m, h.x, h.w + .6, h.box[3] + .2, 0, .24)
        k.storey(m, w, z0, z1, xs, 1.25, lo, hi, WALL, rng, dress=dress, cols=2, rows=2)
        k.string(m, [(0, 0), (w, 0)], z1 - .15, .1, .2)
    k.cornice(m, [(0, 0), (w, 0)], 17.7, 18.9, .6, STONE, .5, False, .35)
    parapet(m, 0, w, .05, 18.9, .9)
    k.mansard(m, 0, w, .9, 13, 19, 3.2, 1.6)
    for x in xs[::2]:
        k.dormer(m, x, 1.15, 19.5, 1.4, 1.8, rng, 1.7)
    party(m, w, 0, 19.8, 15)
    k.chimney(m, w - .5, 6, 19, 25, 3, .85, STOCK, 6, along=True)
    return m


# --- Richmond Terrace, cabecera oeste (1819-24): bajo de Portland acanalado con arcos, ladrillo ámbar y Bath --
def terrace(w=21.1):
    m, rng, xs = Mesh(), random.Random(8), even(21.1, 7, .5)
    holes = [Hole(x, 1.3, 1.7, 3.6, .65) for x in xs]
    k.wall(m, 0, w, 0, 5.2, 0, holes, STONE, .35, STONE, course=.4, joint=.025)
    for h in holes:
        k.light(m, h, .22, rng, 3, 4)
        m.box(h.box[0] - .08, h.box[1] + .08, -.1, .1, 1.57, 1.7, STONE, "b")
    plinth(m, 0, w, 0, 1.0, STONE, .1)
    k.string(m, [(0, 0), (w, 0)], 5.1, .16, .34, STONE)

    def noble(h, i):
        k.architrave(m, h, 0, .17, .07, 0, BATH)
        k.hood(m, h.x, h.w + .6, h.box[3] + .2, 0, .24, True, BATH)
    k.storey(m, w, 5.4, 9.7, xs, 1.25, 6.0, 8.6, AMBER, rng, dress=noble, cols=3, rows=4, jamb=BATH)
    k.storey(m, w, 9.7, 13.0, xs, 1.22, 10.3, 12.1, AMBER, rng, dress=lambda h, i: k.architrave(m, h, 0, .16, .06, 0, BATH), cols=3, rows=4, jamb=BATH)
    k.string(m, [(0, 0), (w, 0)], 9.7, .08, .2, BATH)
    k.cornice(m, [(0, 0), (w, 0)], 12.9, 13.9, .55, BATH, .5, False, .35)
    parapet(m, 0, w, .05, 13.9, .95, BATH, BATH)
    k.mansard(m, .3, w - .3, 1.0, 14, 14.0, 4.4, 3.2, SLATE, (True, True))
    for s in (True, False):
        f = Mesh()
        a, b = (-10, 0) if s else (0, 10)
        f.wall(a, b, 0, 14.9, 0, [], AMBER, 2.5)
        k.string(f, [(a, 0), (b, 0)], 5.1, .16, .34, STONE)
        k.cornice(f, [(a, 0), (b, 0)], 12.9, 13.9, .55, BATH, .5, False, .35)
        for x in (a + 2.2, a + 5, a + 7.8):
            for z0, z1 in ((6.0, 8.6), (10.3, 12.1)):
                f.box(x - .62, x + .62, -.012, 0, z0, z1, p.DARK, "b")
                p.window(f, x, z0, z1, 1.24, -.06, rng, 3, 4, k.WHITE)
                k.architrave(f, Hole(x, 1.24, z0, z1), -.02, .16, .07, 0, BATH)
        m.add(f, side(w, s))
    for x in (3.5, w - 3.5):
        k.chimney(m, x, 5, 17, 21.5, 2.6, .9, AMBER, 6)
    k.railing(m, .1, w - .1, -1.5, .1, 1.2, .15, False, 1.5)
    m.box(.05, w - .05, -1.58, 0, -.3, .1, STONE, "bd")
    m.box(.25, w - .25, -1.35, -.1, .08, .105, p.DARK, "bdfrl")
    return m


# --- Richmond House (Whitfield, 1982-6): frente gótico-Tudor asimétrico al fondo del patio -------------------
def richmond(w=21.1):
    m, rng = Mesh(), random.Random(79)
    top = 18.2
    bays = [(1.4, 5.2), (6.0, 9.8), (10.6, 14.4), (15.2, 19.0)]
    m.wall(0, w, 0, top, 0, [], AMBER, 3)
    plinth(m, 0, w, 0, 1.1, STONE, .12)
    for z in (4.6, 9.0, 13.4, 16.9):
        m.box(0, w, -.05, .02, z, z + .32, STONE, "b")
    heights = (15.6, 17.4, 15.6, 13.2)
    for (a, b), h in zip(bays, heights):
        c, width = (a + b) / 2, b - a
        levels, z = [], 1.5
        while z < h - 2:
            levels.append((z, min(z + 3.9, h), z + 1.05, min(z + 3.9, h) - .45))
            z += 3.9
        bay_window(m, c, width, levels, rng, BATH if h < 14 else STONE, 1.15, False)
        q = 1.15 * .85
        m.sweep([(0, 0), (0, 1.5)], [(a, 0), (a + q, -1.15), (b - q, -1.15), (b, 0)], STONE, caps=False)
        for s in (-1, 1):  # pináculos
            x = c + s * (width / 2 - q)
            m.lathe([(.16, h - .1), (.16, h + .9), (.22, h + .95), (.2, h + 1.05), (.01, h + 2.1)], (x, -1.0), STONE, 4, flat=True)
    for x in (.7, 5.6, 10.2, 14.8, w - .9):  # contrafuertes verticales
        m.box(x - .28, x + .28, -.42, 0, 0, top + .4, AMBER, "bd")
        for z in (4.6, 9.0, 13.4):
            m.box(x - .32, x + .32, -.47, 0, z, z + .32, STONE, "b")
        m.lathe([(.36, top + .4), (.36, top + .6), (.24, top + .7), (.01, top + 2.3)], (x, -.2), STONE, 4, flat=True)
    door = Hole(c := 12.5, 1.8, .1, 2.6, .5, False)
    f = Mesh()
    f.box(c - 1.5, c + 1.5, -1.5, -1.1, 0, 3.9, STONE, "bd")
    k.door(f, door, -1.56, rng)
    k.ring(f, c, door.spring, .9, .5, .2, -1.62, .1, STONE, door)
    m.add(f)
    # almenado bajo y cubierta de plomo
    n = 14
    for i in range(n):
        x = w * (i + .5) / n
        m.box(x - .48, x + .48, -.05, .3, top, top + .75, STONE, "d")
    k.mansard(m, 0, w, .7, 12, top, 3.2, 2.2, LEAD, (True, True))
    # torres de escalera octogonales, con fajas de piedra
    for x, y, h, r in ((-.6, -.3, 20.5, 1.7), (w + 2.8, -4.6, 22.0, 2.1)):
        seg = 8
        z, k_ = 0, 0
        while z < h - .01:
            q = min(z + (1.35 if k_ % 2 == 0 else .3), h)
            m.lathe([(r + .03 * (k_ % 2), z), (r + .03 * (k_ % 2), q)], (x, y), AMBER if k_ % 2 == 0 else STONE, seg, flat=True)
            z, k_ = q, k_ + 1
        m.lathe([(r + .2, h - .1), (r + .25, h + .3), (r + .05, h + .4), (r * .75, h + 1.4), (.35, h + 3.0), (.08, h + 3.3), (.05, h + 4.6)], (x, y), LEAD, seg, flat=True)
        for i in range(seg):
            q = math.pi / 4 * (i + .5)
            f = Mesh()
            for j in range(3):
                f.box(-.17, .17, -r * math.cos(math.pi / 8) - .05, -r * math.cos(math.pi / 8), 4 + j * 5, 6.4 + j * 5, p.DARK, "b")
                k.panel(f, -.27, .27, 3.9 + j * 5, 6.5 + j * 5, -r * math.cos(math.pi / 8), STONE, .1, .1)
            m.add(f, Matrix.Translation((x, y, 0)) @ Matrix.Rotation(q, 4, "Z"))
    # fondo sur del patio, tras la torre
    f = Mesh()
    f.wall(0, 12, 0, top, 0, [], AMBER, 3)
    m.add(f, Matrix.Translation((w + 2.8, -4.6, 0)) @ Matrix.Rotation(math.pi / 2, 4, "Z"))
    return m
