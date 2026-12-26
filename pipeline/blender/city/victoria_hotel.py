"""Northumberland House, 8 Northumberland Avenue, antiguo Hotel Victoria (Isaacs y Florence, 1882-87).
Local: x = este − 530160, y = norte − 181330 (EPSG:27700), con Z sobre el nivel del mar.

De la ficha 1225350 de Historic England: seis plantas y dos más de buhardillas de piedra en mansarda, 21 ventanas de largo, pabellones más altos en centro y extremos,
planta baja almohadillada con gran portada en arco, dos puertas secundarias, mirador central de tres plantas con cariátides y ventanas ovales, pilastras corintias
gigantes en centro y pabellones, entablamentos sobre la baja y la cuarta, ático de arcos pareados y triples, y balcones de hierro en la primera y de piedra en la tercera.
Del LiDAR de 1 m: reparto 3+6+3+6+3 (pabellones a 42,7-44,3), faldón a 38,5, azotea a 40, alas y patios traseros.
Estimado: cotas de planta, dibujo de cada hueco, rejas, traseras y el cuerpo bajo del extremo este. Las cariátides son figuras propias sin rasgos.
"""
import math
import random

from mathutils import Matrix

import kit as k
import parts as p
from canada import deck, rail, span
from charing import louvre
from mesh import Mesh
from metropole import prism, stack
from parts import LEAD, STONE, WALL, shift

SLATE = "pizarra"
BASE, G, S1, S2, S3, S4, ATT, TOP = 5.2, 12.6, 17.0, 20.8, 24.2, 27.3, 28.4, 31.9
RIDGE, ROOF = 38.4, 40.0
OUT = .4
LENGTH = 99.3
# desde el extremo este: cuerpo bajo, pabellón, seis vanos, centro, seis vanos y pabellón
PARTS = [("e", 5.0, 1), ("P", 13.0, 3), ("b", 26.0, 6), ("C", 13.0, 3), ("b", 29.0, 6), ("P", 13.3, 3)]


def bay(w, kind, rng):
    m, c = Mesh(), w / 2
    tall = kind in "PC"
    if kind == "D":  # puerta secundaria
        h = k.Hole(c, 1.9, 6.9, 10.2, .95)
    else:
        h = k.Hole(c, 2.1 if kind != "e" else 1.7, 8.0, 10.3, .8 if kind != "e" else .5)
    k.wall(m, 0, w, BASE, G - 1.0, 0, [h], WALL, .5, STONE, 1.6, .5)
    m.box(0, w, 0, .3, G - 1.0, G, WALL, "b")
    if kind == "D":
        k.door(m, h, .4, rng, "roble", (2, 4))
    else:
        k.light(m, h, .32, rng, 3, 3)
        m.box(c - 1.25, c + 1.25, -.14, 0, 7.8, 8.0, STONE, "b")
    k.archivolt(m, h, 0, .24, .1)
    wide = 1.65 if kind != "e" else 1.4
    for i, (z0, z1, lo, hi) in enumerate(((G, S1, 13.0, 16.0), (S1, S2, 17.7, 19.9), (S2, S3, 21.3, 23.4), (S3, S4, 24.8, 26.6))):
        h = k.Hole(c, wide, lo, hi)
        k.wall(m, 0, w, z0, z1, 0, [h], WALL, .4, STONE, 1.6)
        k.light(m, h, .3, rng, 3, 2)
        k.architrave(m, h, 0, .2, .09, sill=i in (1, 3))
        if i == 0:
            p.pediment(m, c, hi + .28, wide + .9, 0, .34, tall)
        elif i == 1:
            k.hood(m, c, wide + .7, hi + .24, 0, .24, True)
        elif i == 2:
            k.hood(m, c, wide + .5, hi + .2, 0, .2, False)
        else:
            p.keystone(m, c, hi, hi + .4, .34, -.12, 0)
    n = 3 if tall else 2
    pitch = 1.12
    holes = [k.Hole(c + (i - (n - 1) / 2) * pitch, .84, 29.0, 30.3, .42) for i in range(n)]
    k.wall(m, 0, w, S4, TOP - .5, 0, holes, WALL, .34, STONE, 1.6)
    for h in holes:
        k.light(m, h, .25, rng, 2, 2)
        k.archivolt(m, h, 0, .12, .07, legs=False)
    for i in range(n + 1):
        k.shaft(m, c + (i - n / 2) * pitch, 0, 28.9, 30.35, .2, .1, cap=.18)
    m.box(c - n * pitch / 2 - .2, c + n * pitch / 2 + .2, -.16, 0, 28.75, 28.95, STONE, "b")
    return m


def dormers(w, rng):
    """Dos plantas de buhardillas de piedra."""
    m, c = Mesh(), w / 2
    k.dormer(m, c, .35, TOP + .05, 2.5, 2.9, rng, 1.6, "frontón", cols=3)
    k.dormer(m, c, 1.35, 35.4, 1.5, 1.9, rng, 1.5, "curvo")
    return m


def front():
    """Vanos de derecha del plano a izquierda: (clase, x inicial, ancho)."""
    out, x = [], 0
    for kind, width, n in PARTS:
        for i in range(n):
            out.append((kind, x + width * i / n, width / n))
        x += width
    return out


def line(top=False):
    """Línea de fachada con los quiebros de los tres pabellones."""
    pts, x = [(0, 0)], 0
    for kind, width, _ in PARTS:
        if kind in "PC":
            pts += [(x, 0), (x, -OUT), (x + width, -OUT), (x + width, 0)]
        x += width
    return pts[:-1] if pts[-1][0] >= LENGTH - .01 else pts


def centre(m, x, w):
    """Portada y mirador de tres plantas del vano central, con cariátides."""
    c, y = x + w / 2, -OUT
    # portada: dos columnas a cada lado, arco y escudo neutro
    h = k.Hole(c, 2.7, 6.75, 9.6, 1.35)
    m.box(c - 2.15, c + 2.15, y - .5, y, BASE, 6.7, "granito", "b")
    m.box(c - 1.35, c + 1.35, y - .2, y + .1, 6.7, 9.7, "roble", "b")
    k.ring(m, c, 9.6, 1.35, 1.35, .42, y - .3, .3, STONE, h, .3)
    m.polygon([(c - 1.35 * math.cos(math.pi * i / 14), 9.6 + 1.35 * math.sin(math.pi * i / 14)) for i in range(15)][::-1], y - .2, y + .05, "vidrio_claro")
    for i in range(1, 6):
        t = math.pi * i / 6
        m.tube([(c, y - .23, 9.6), (c + 1.33 * math.cos(t), y - .23, 9.6 + 1.33 * math.sin(t))], .035, "blanco", 4)
    for s in (-1, 1):
        for q in (1.62, 2.1):
            p.column(m, c + s * q, y - .55, 6.7, 11.3, .2, 14)
    m.box(c - 2.4, c + 2.4, y - .85, y, 11.3, 11.6, STONE, "b")
    p.cartouche(m, c, 11.75, y - .8, 1.0, .8)
    # mirador
    a = 1.85
    bow = [(c - a, y), (c - a * .84, y - .7), (c - a * .34, y - 1.1), (c + a * .34, y - 1.1), (c + a * .84, y - .7), (c + a, y)]
    m.sweep([(-.3, G - .9), (.0, G - .5), (.2, G - .15), (.2, G + .05), (0, G + .1), (0, G + .7)], bow, STONE, caps=False)
    for i, (z0, z1) in enumerate(((G, S1), (S1, S2), (S2, S3))):
        lo, hi = z0 + .7, z1 - .7
        for (ax, ay), (bx, by) in zip(bow, bow[1:]):
            m.face([(ax, ay + .07, lo), (bx, by + .07, lo), (bx, by + .07, hi), (ax, ay + .07, hi)], p.GLASS)
            for t in (.5,) if abs(bx - ax) > .8 else ():
                qx, qy = ax + (bx - ax) * t, ay + (by - ay) * t
                m.box(qx - .035, qx + .035, qy, qy + .06, lo, hi, "blanco", "tdb")
        for j, (qx, qy) in enumerate(bow):
            if i == 1 and 0 < j < 5:
                k.statue(m, qx, qy - .1, lo - .05, hi - lo + .05)
            else:
                m.box(qx - .11, qx + .11, qy - .1, qy + .12, lo, hi, STONE, "td")
        m.sweep([(0, hi), (.05, hi + .1), (.05, hi + .35), (.24, hi + .5), (.24, hi + .66), (0, hi + .72), (0, z1 + (.7 if i < 2 else .1)), (-1.6, z1 + (.7 if i < 2 else .1))], bow, STONE, caps=False)
    rail(m, bow, S3 + .1, S3 + .95, every=9, pitch=.3)
    for s in (-1, 1):  # ventanas ovales a los lados del mirador
        for z in (S1 + 2.0, S2 + 1.7):
            eye = Mesh()
            eye.lathe([(.3, 0), (.34, .1), (.46, .12), (.52, .04), (.52, -.05)], (0, 0), STONE, 18)
            m.add(eye, Matrix.Translation((c + s * 2.02, y - .02, z)) @ Matrix.Diagonal((.55, 1, 1.3, 1)) @ Matrix.Rotation(math.pi / 2, 4, "X"))
            m.polygon([(c + s * 2.02 + .17 * math.cos(math.pi * i / 8), z + .4 * math.sin(math.pi * i / 8)) for i in range(16)], y - .04, y, "vidrio_claro")


def back(m, a, b, z0, z1, pitch=3.4):
    """Muro trasero de ladrillo claro con ventanas sencillas, de `a` a `b` con la calle a la derecha."""
    at, w = span(a, b)
    part, rng, n = Mesh(), random.Random(int(w * 10)), max(1, round(w / pitch))
    rows = max(1, int((z1 - z0) / 3.8))
    h = (z1 - z0) / rows
    if p.Detail.far:
        part.face([(0, 0, z0), (w, 0, z0), (w, 0, z1), (0, 0, z1)], "ladrillo_gris")
    for j in range(0 if p.Detail.far else rows):
        holes = [k.Hole(w * (i + .5) / n, 1.15, z0 + h * j + 1.0, z0 + h * j + 3.0) for i in range(n)]
        k.wall(part, 0, w, z0 + h * j, z0 + h * (j + 1), 0, holes, "ladrillo_gris", .25, STONE, 4)
        for q in holes:
            k.light(part, q, .15, rng, 2, 2)
            part.box(q.x - .7, q.x + .7, -.08, 0, q.z0 - .14, q.z0, STONE, "b")
    m.add(part, at)


def wing(m, x0, x1, y0, y1, z, sides="lrb"):
    """Ala trasera: cubierta plana y muros con ventanas en los lados pedidos."""
    q = {"l": ((x0, y1), (x0, y0)), "r": ((x1, y0), (x1, y1)), "b": ((x1, y1), (x0, y1))}
    for s, (a, b) in q.items():
        if s in sides:
            back(m, a, b, BASE, z)
    deck(m, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], z)
    m.sweep([(0, z - .3), (.15, z - .2), (.15, z), (.15, z + .5), (-.2, z + .5), (-.2, z)], [(x0, y0), (x0, y1), (x1, y1), (x1, y0)][::-1], STONE, caps=False)


def roof():
    m, rng = Mesh(), random.Random(21)
    x = 0
    for kind, width, _ in PARTS:
        a, b = x, x + width
        x = b
        if kind == "e":
            deck(m, [(a, 0), (b, 0), (b, 12), (a, 12)], 32.4)
            rail(m, [(a, 0), (b, 0)], TOP + .02, TOP + .95, every=2.5, pitch=.45)
            back(m, (0, 12), (0, 0), BASE, TOP)
            back(m, (5, 12), (0, 12), BASE, 32.4)
        elif kind == "b":
            rail(m, [(a, 0), (b, 0)], TOP + .02, TOP + .8, every=4.4, pitch=.45)
            for (y0, z0), (y1, z1) in zip(((.3, TOP), (1.0, 35.2), (2.4, RIDGE)), ((1.0, 35.2), (2.4, RIDGE), (5.5, ROOF))):
                m.face([(a, y0, z0), (b, y0, z0), (b, y1, z1), (a, y1, z1)], SLATE)
        else:
            y, peak = -OUT, 44.2 if kind == "C" else 42.9
            q = [(a, y), (b, y), (b, 13), (a, 13)]
            louvre(m, q, TOP + .05, peak, 3.2, ())
            for s in (-1, 1):
                k.dormer(m, (a + b) / 2 + s * 4.1, y - .1, TOP + .05, 2.3, 3.0, rng, 1.6, "frontón", cols=2)
            k.dormer(m, (a + b) / 2, y - .22, TOP + .05, 3.0, 3.6, rng, 1.8, "curvo", cols=3)
            for s in (-1, 0, 1):
                k.dormer(m, (a + b) / 2 + s * 3.4, y + .25, 36.0, 1.3, 1.7, rng, 1.8, "curvo")
            for q0 in ((a + .7), (b - .7)):
                stack(m, shift(q0, 4.2), 0, 0, 35, peak + 2.2, 3.0, 1.1)
                p.urn(m, q0, y + .5, TOP + .1, 1.9)
    deck(m, [(5, 5.4), (LENGTH, 5.4), (LENGTH, 16), (5, 16)], ROOF)
    m.face([(5, 0, 32.4), (5, 16, 32.4), (5, 16, ROOF), (5, 0, ROOF - 4)][::-1], WALL)
    prism(m, [(LENGTH, -OUT), (LENGTH, 16), (LENGTH - .3, 16), (LENGTH - .3, -OUT)], BASE, ROOF - 5)
    back(m, (LENGTH, 16), (71, 16), BASE, ROOF)
    for a, b in ((25, 20), (41, 39)):
        back(m, (a, 16), (b, 16), BASE, ROOF)
    prism(m, [(41, 16), (71, 16), (71, 15.8), (41, 15.8)], 34.5, ROOF, "ladrillo_gris", None)
    wing(m, 5, 20, 16, 34, 43.0)
    wing(m, 25, 39, 16, 31, 40.0)
    wing(m, 25, 39, 31, 44.4, 37.3)
    wing(m, 41, 68, 16, 28, 34.6)
    wing(m, 0, 5, 12, 31, 27.1, "lb")
    prism(m, [(41, 28), (61, 28), (51, 34), (41, 38)], BASE, 14.2, "ladrillo_gris")
    for x0, y0, w, d, h in ((7, 20, 8, 9, 1.6), (27, 20, 9, 5, 1.4), (46, 19, 12, 5, 1.6), (24, 9, 8, 4, 1.5), (66, 9, 10, 4, 1.5)):  # maquinaria de azotea
        z = 43.0 if x0 == 7 else 34.6 if x0 == 46 else 40.0
        prism(m, [(x0, y0), (x0 + w, y0), (x0 + w, y0 + d), (x0, y0 + d)], z, z + h, "aluminio", "aluminio")
    return m


def build(define, put):
    at, _ = span((46.2, 1.1), (-49.4, 27.9))
    made, trim = {}, Mesh()
    nominal = {"e": 5.0, "b": 4.4, "P": 4.35, "C": 4.35, "D": 4.4}
    bays = front()
    for i, (kind, x, w) in enumerate(bays):
        name = "D" if i in (6, 16) else kind
        y = -OUT if kind in "PC" else 0
        q = at @ shift(x, y) @ Matrix.Diagonal((w / nominal[name], 1, 1, 1))
        key = f"victoria_{'P' if name == 'C' else name}"
        if key in made:
            put(key, q)
        else:
            made[key] = True
            define(key, bay(nominal[name], name, random.Random(1882 + ord(name))), q)
        if kind == "b":
            key = "victoria_buhardilla"
            put(key, q) if key in made else define(key, dormers(4.4, random.Random(4)), q)
            made[key] = True
        if kind in "PC":  # pilastras corintias de cuatro plantas
            for s in ([x + .32] if bays[i - 1][0] != kind else [x]) + ([x + w - .32] if i + 1 == len(bays) or bays[i + 1][0] != kind else []):
                p.pilaster(trim, s, .62, y - .2, .2, G + .1, S4 - .15, 1.0)
    path = line()
    trim.sweep([(.0, G - 1.05), (.1, G - 1.0), (.1, G - .75), (.05, G - .7), (.05, G - .35), (.42, G - .2), (.5, G - .08), (.5, G + .02), (0, G + .08)], path, STONE, caps=False)
    k.string(trim, path, S1 - .2, .12, .28)
    k.cornice(trim, path, S4 - .1, ATT + .15, .8, STONE, .73, True, .45)
    k.cornice(trim, path, TOP - .6, TOP + .05, .6, STONE, 0, True, .35)
    for i, (kind, x, w) in enumerate(bays):
        y = -OUT if kind in "PC" else 0
        if i == 11 or kind == "e":
            continue
        k.balconette(trim, x + w / 2, w - 1.1 if kind in "PC" else w - .5, G + .1, y, .55, .85)
        trim.box(x + .55, x + w - .55, y - .6, y, S2 + .15, S2 + .35, STONE, "b")  # balcón de piedra de la tercera
        rail(trim, [(x + .55, y - .02), (x + .55, y - .6), (x + w - .55, y - .6), (x + w - .55, y - .02)], S2 + .35, S2 + 1.1, every=9, pitch=.34)
    x = 0
    for kind, width, _ in PARTS:  # cantos de los pabellones
        if kind in "PC":
            for q, s in ((x, -1), (x + width, 1)):
                f = [(q, -OUT, BASE), (q, .3, BASE), (q, .3, TOP), (q, -OUT, TOP)]
                trim.face(f if s > 0 else f[::-1], WALL)
        x += width
    centre(trim, bays[11][1], bays[11][2])
    define("victoria_fajas", trim, at)
    define("victoria_cubierta", roof(), at)
