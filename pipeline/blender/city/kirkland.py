"""22-26 Whitehall (edificio Kirkland). Local: x = este − 530060, y = norte − 181255 (EPSG:27700), con Z sobre el nivel del mar.

De una fotografía de su fachada: bajo de piedra almohadillada; tres plantas de ladrillo rojo con guillotinas blancas, la primera con dinteles rebajados y clave; cornisa de piedra
con modillones sobre la tercera, solo entre los cuerpos salientes; ático de ladrillo, cornisa menor y mansarda de pizarra con buhardillas; testero sur con una columna de ventanas y
faldón de teja; reparto 1+3+6+3+1, portada de piedra en el centro con hueco monumental encima. *Building*: estructura de acero de los años treinta.
Del LiDAR de 1 m: cornisa a 25-26, azotea delantera a 29-30, cuerpo alto a 32-34 desde siete metros de la calle, y patio de luces.
Estimado: cotas de cada planta, molduras, dibujo de la portada, traseras y maquinaria.
"""
import random

from mathutils import Matrix

import kit as k
import parts as p
from canada import deck, rail, span
from charing import slope
from mesh import Mesh
from metropole import prism, well
from parts import STONE, WALL, shift

RED, WHITE = "ladrillo_rojo", "blanco"
A, B, LENGTH = (14.8, -21.8), (2.0, 19.3), 43.05
BASE, G, S1, S2, S3, S4, CORN = 4.5, 10.3, 14.0, 17.5, 21.6, 24.5, 25.3
FLAT, HIGH = 29.6, 33.0
FLOORS = ((G, S1, 10.95, 13.05), (S1, S2, 14.75, 16.75), (S2, S3, 18.2, 20.1), (S3, S4, 22.2, 23.9))
# tramos de sur a norte: clase, ancho, vanos y retranqueo
PARTS = (("e", 3.6, 1, .35), ("P", 9.0, 3, -.2), ("c", 17.85, 6, .15), ("P", 9.0, 3, -.2), ("e", 3.6, 1, .35))


def bays():
    out, x = [], 0
    for kind, width, n, y in PARTS:
        out += [(kind, i, x + width * i / n, width / n, y) for i in range(n)]
        x += width
    return out


def line():
    pts, x = [(0, 9.6)], 0
    for _, width, _, y in PARTS:
        pts += [(x, y), (x + width, y)]
        x += width
    return [*pts, (LENGTH, 9)]


def sash(m, h, rng, rows=4, key=False):
    k.light(m, h, .14, rng, 3 if h.w > 1.2 else 2, rows, WHITE)
    if h.rise:
        p.keystone(m, h.x, h.spring + h.rise - .06, h.spring + h.rise + .5, .3, -.07, 0)
    m.box(h.x - h.w / 2 - .12, h.x + h.w / 2 + .12, -.09, .1, h.z0 - .15, h.z0, STONE, "b")


def bay(w, kind, rng):
    """Vano de calle: `n` normal, `m` central de los cuerpos salientes, `x` bajo la portada."""
    m, c = Mesh(), w / 2
    holes = [] if kind == "x" else [k.Hole(c, 1.45, 6.2, 9.1)]
    if holes:
        k.wall(m, 0, w, BASE, G - .55, 0, holes, WALL, .45, STONE, 1.6, .46)
    for h in holes:
        k.light(m, h, .3, rng, 2, 4, WHITE)
        p.voussoirs(m, c, 9.1, 1.5, -.02, .5, 5, STONE)
        m.box(c - .85, c + .85, -.1, .1, 6.02, 6.2, STONE, "b")
    for i, (z0, z1, lo, hi) in enumerate(FLOORS):
        if kind == "x" and i == 0:
            continue  # lo cierra la portada
        main = kind == "m" and i == 0
        h = k.Hole(c, 1.2, lo - (.35 if main else 0), hi, .16 if i == 0 and not main else 0, False)
        k.wall(m, 0, w, z0, z1, 0, [h], RED, .24, RED, 1.6)
        sash(m, h, rng)
        if main:
            k.architrave(m, h, 0, .24, .09)
            k.hood(m, c, 2.0, hi + .34, 0, .3)
            m.box(c - .95, c + .95, -.1, 0, G + .1, lo - .47, STONE, "b")
    return m


def centre(m, c, y):
    """Portada de dos columnas y, encima, hueco de piedra con frontón curvo y cartela."""
    for s in (-1, 1):
        a, b = sorted((c + s * 1.95, c + s * 2.975))
        k.wall(m, a, b, BASE, G - .55, y, [], WALL, .3, STONE, 1.6, .46)
        a, b = sorted((c + s * 1.6, c + s * 2.975))
        m.wall(a, b, G, S1, y, [], RED, 2)
    h = k.Hole(c, 2.0, 5.0, 8.4)
    k.wall(m, c - 2.0, c + 2.0, BASE, 9.2, y - .12, [h], STONE, .7, STONE, 1.6)
    k.door(m, h, y + .45, random.Random(7), "roble", (2, 4))
    k.architrave(m, h, y - .12, .3, .1, sill=False)
    for s in (-1, 1):
        m.box(c + s * 1.75 - .34, c + s * 1.75 + .34, y - 1.1, y - .1, BASE, 5.3, STONE, "b")
        p.column(m, c + s * 1.75, y - .75, 5.3, 9.2, .25, 16)
        m.face([(c + s * 2, y - .12, BASE), (c + s * 2, y + .2, BASE), (c + s * 2, y + .2, 9.2), (c + s * 2, y - .12, 9.2)][::s], STONE)
    m.box(c - 1.2, c + 1.2, y - .9, y, BASE, 4.95, STONE, "b")
    m.box(c - 2.0, c + 2.0, y - .12, y + .1, 9.2, G, STONE)
    ring = [(c - 2.15, y), (c - 2.15, y - 1.1), (c + 2.15, y - 1.1), (c + 2.15, y)]
    k.cornice(m, ring, 9.2, G - .05, .3, STONE, .4)
    deck(m, ring, G)
    rail(m, ring, G, G + .75, every=9, pitch=.3)
    q = k.Hole(c, 1.5, G + .75, 12.15, .75)
    k.wall(m, c - 1.65, c + 1.65, G, 13.6, y - .14, [q], STONE, .4, STONE, 1.6)
    k.light(m, q, y + .15, random.Random(8), 2, 5, WHITE)
    k.archivolt(m, q, y - .14, .22, .08)
    for s in (-1, 1):
        k.shaft(m, c + s * 1.35, y - .14, G + .2, 13.05, .38, .12)
        m.face([(c + s * 1.65, y - .14, G), (c + s * 1.65, y, G), (c + s * 1.65, y, 13.6), (c + s * 1.65, y - .14, 13.6)][::s], STONE)
    p.pediment(m, c, 13.1, 3.3, y - .16, .25, True)
    p.cartouche(m, c, 13.65, y - .3, .85, .7)


def rear(m, a, b, z0, z1, mat=RED, pitch=3.3, blind=(), start=None):
    """Muro secundario con ventanas sencillas, de `a` a `b` con el exterior a la derecha."""
    at, w = span(a, b)
    part, rng, n = Mesh(), random.Random(int(w * 10)), max(1, round(w / pitch))
    rows = max(1, round((z1 - z0) / 3.6))
    h = (z1 - z0) / rows
    for j in range(rows):
        holes = [k.Hole(w * (i + .5) / n, 1.2, z0 + h * j + .9, z0 + h * j + 2.8) for i in range(n) if i not in blind and (start is None or z0 + h * j >= start)]
        if p.Detail.far:
            part.face([(0, 0, z0 + h * j), (w, 0, z0 + h * j), (w, 0, z0 + h * (j + 1)), (0, 0, z0 + h * (j + 1))], mat)
            for q in holes:
                part.box(q.x - .6, q.x + .6, -.02, 0, q.z0, q.spring, "vidrio_claro", "b")
            continue
        k.wall(part, 0, w, z0 + h * j, z0 + h * (j + 1), 0, holes, mat, .2, mat, 3)
        for q in holes:
            sash(part, q, rng, 4)
    m.add(part, at)


def roof():
    m, rng = Mesh(), random.Random(26)
    front = [(0, 6.9), (0, .4), (LENGTH, .4), (LENGTH, 6.9)]
    slope(m, front[1:3], [(.1, CORN + .1), (1.7, FLAT)])
    # el testero lleva faldón de teja entre dos limas de piedra; el del norte, contra el pub, igual
    for x, s in ((0, 1), (LENGTH, -1)):
        q = [(x, .5, CORN + .1), (x + s * 1.6, 2.1, FLAT), (x + s * 1.6, 6.9, FLAT), (x, 6.9, CORN + .1)]
        m.face(q[::-1] if s > 0 else q, RED)
        m.tube([(x + s * .02, .52, CORN + .1), (x + s * 1.6, 2.1, FLAT + .02)], .13, STONE, 5)
    m.face([(.1, .5, CORN + .1), (LENGTH - .1, .5, CORN + .1), (LENGTH - 1.6, 2.1, FLAT), (1.6, 2.1, FLAT)], "pizarra")
    for kind, _, x, w, _ in bays():
        k.dormer(m, x + w / 2, .7, CORN + .3, 1.5, 2.6, rng, 1.6, "plano", cols=2)
    deck(m, [(1.6, 2.1), (LENGTH - 1.6, 2.1), (LENGTH - 1.6, 7), (1.6, 7)], FLAT)
    m.box(1.6, LENGTH - 1.6, 2.05, 2.2, FLAT - .05, FLAT + .1, "plomo", "d")
    # cuerpo alto: delante, brazo del fondo y patio de luces abierto al norte
    top = [(-.4, 7), (LENGTH, 7), (LENGTH, 13), (32, 13), (32, 16.2), (42.1, 16.2), (41.5, 29.9), (18.8, 30.7), (18.1, 10.5), (-.4, 9.7)]
    deck(m, top, HIGH)
    m.sweep([(0, HIGH - .5), (.14, HIGH - .4), (.14, HIGH - .1), (0, HIGH), (0, HIGH + .7), (-.35, HIGH + .7), (-.35, HIGH)], top, STONE, closed=True, caps=False)
    rear(m, (-.4, 7), (LENGTH, 7), FLAT, HIGH, pitch=4)
    m.face([(-.4, 7, CORN - 1), (LENGTH, 7, CORN - 1), (LENGTH, 7, FLAT), (-.4, 7, FLAT)], RED)
    rear(m, (-.4, 9.7), (-.4, 7), BASE, HIGH, blind=(0,))
    rear(m, (LENGTH, 7), (LENGTH, 13), BASE, HIGH, start=19)
    for a, b in (((LENGTH, 13), (32, 13)), ((32, 13), (32, 16.2)), ((32, 16.2), (42.1, 16.2))):
        rear(m, a, b, 9.5, HIGH, "ladrillo_gris")
    rear(m, (42.1, 16.2), (41.5, 29.9), BASE, HIGH, "ladrillo_gris", start=19)
    rear(m, (41.5, 29.9), (18.8, 30.7), BASE, HIGH, "ladrillo_gris")
    rear(m, (18.8, 30.7), (18.1, 10.5), 21, HIGH, "ladrillo_gris")
    rear(m, (18.1, 10.5), (-.4, 9.7), 21, HIGH)
    # cuerpo bajo del sur, hacia el patio del Almirantazgo
    prism(m, [(3.9, 9.6), (18.2, 9.6), (18.8, 29.7), (11.8, 29.8), (10.8, 10.6), (3.9, 10.6)], 20, 23, "ladrillo_gris")
    rear(m, (18.8, 29.7), (11.8, 29.8), BASE, 20, "ladrillo_gris")
    rear(m, (11.8, 29.8), (10.8, 10.6), BASE, 20, "ladrillo_gris")
    rear(m, (10.8, 10.6), (3.9, 10.6), BASE, 20)
    deck(m, [(32, 13), (LENGTH, 13), (42.1, 16.2), (32, 16.2)], 9.5)
    for x, y, w, d, h in ((20.5, 18, 9, 7, 1.6), (6, 7.8, 8, 1.8, 1.3), (24, 8.4, 10, 3.2, 1.4)):
        prism(m, [(x, y), (x + w, y), (x + w, y + d), (x, y + d)], HIGH, HIGH + h, "aluminio", "aluminio")
    k.chimney(m, 3.4, 8.4, HIGH - 1, HIGH + 2.6, 2.6, .9, RED, 4)
    return m


def build(define, put):
    at = span(A, B)[0]
    made, trim = {}, Mesh()
    nominal = {"n": 3.0, "m": 3.0, "x": 2.975}
    for kind, i, x, w, y in bays():
        name = "m" if kind == "P" and i == 1 else "x" if kind == "c" and i in (2, 3) else "n"
        q = at @ shift(x, y) @ Matrix.Diagonal((w / nominal[name], 1, 1, 1))
        key = f"kirkland_{name}"
        put(key, q) if key in made else define(key, bay(nominal[name], name, random.Random(1930 + ord(name))), q)
        made[key] = True
    path = line()
    # testero sur: una columna de ventanas; el norte asoma sobre el pub
    for a, b in (((0, 9.6), (0, .35)), ((LENGTH, .35), (LENGTH, 7))):
        side, (to, w) = Mesh(), span(a, b)
        rng = random.Random(3)
        k.wall(side, 0, w, BASE, G - .55, 0, [], WALL, .3, STONE, 2, .46)
        for i, (z0, z1, lo, hi) in enumerate(FLOORS):
            h = k.Hole(w * .56, 1.45, lo, hi, .16 if i == 0 else 0, False)
            k.wall(side, 0, w, z0, z1, 0, [h], RED, .24, RED, 1.6)
            sash(side, h, rng)
        trim.add(side, to)
    for (ax, ay), (bx, by) in zip(path[2:-2], path[3:-1]):  # cantos de los cuerpos
        if ax == bx:
            q = [(ax, ay, BASE), (bx, by, BASE), (bx, by, S4), (ax, ay, S4)]
            trim.face(q, RED)
            trim.box(ax - .015, ax + .015, min(ay, by) - .01, max(ay, by), BASE, G - .5, WALL)
    trim.sweep([(0, G - .6), (.1, G - .55), (.1, G - .35), (.05, G - .3), (.22, G - .12), (.22, G), (0, G + .05), (0, G + .3), (.05, G + .32), (.05, G + .42), (0, G + .45)], path, STONE, caps=False)
    trim.sweep([(0, 5.6), (.09, 5.55), (.09, BASE)][::-1], path, STONE, caps=False)
    ends = [q for q in path if 3.5 < q[0] < LENGTH - 3.5][1:-1]
    k.cornice(trim, [(3.6, .3), *ends, (LENGTH - 3.6, .3)], 20.75, 21.65, .85, STONE, .5, True, .35)
    k.string(trim, path, S3 + .05, .06, .16)
    k.cornice(trim, path, S4 - .05, CORN, .5, STONE, 0, True, .3)
    trim.sweep([(-.05, CORN), (-.05, CORN + .12), (-.6, CORN + .12)], path, "plomo", caps=False)
    centre(trim, LENGTH / 2, .15)
    define("kirkland_fajas", trim, at)
    define("kirkland_cubierta", roof(), at)
