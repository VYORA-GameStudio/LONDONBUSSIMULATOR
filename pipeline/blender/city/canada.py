"""Canada House (Smirke, 1824-1827; revestida por Warwick en 1925) y el edificio de Sun Life al que está unida. Local: el de Trafalgar Square, con Z sobre el nivel del mar.

De Overture: planta y quiebros. Del LiDAR de 1 m: pretiles (33,4 el cuerpo central; 29,3 al sur; 27,8 al norte), patio y tejados. De fotografías: frente a la plaza con sus
cuatro columnas jónicas embebidas, huecos, áticos, balaustradas y pórtico de Cockspur Street. De la ficha 1217724 de Historic England: pórtico de seis columnas a Pall Mall East y
de cuatro a Cockspur Street. Estimado: molduras, frente de Pall Mall East detrás de las columnas y las fachadas de Sun Life a las dos calles.
"""
import math
import random

from mathutils import Matrix, Vector
from mathutils.geometry import tessellate_polygon

import kit as k
import parts as p
from admiralty import gable
from mesh import Mesh
from monuments import text
from parts import DARK, LEAD, STONE, WALL, shift
from trafalgar import steps

FOOT, FLOOR, NECK, CORN = 8.6, 11.0, 21.6, 24.6
# contorno a la calle, con el exterior a la derecha del avance: Cockspur Street, la plaza y Pall Mall East
SOUTH = [(-92.1, 13.5), (-87.9, 13.5), (-87.9, 12.1), (-75.3, 12.1), (-75.3, 13.5), (-71.7, 13.5)]
EAST = [(-71.7, 13.5), (-71.7, 18.1), (-70.95, 18.1), (-70.95, 23.2), (-72, 23.2), (-72, 28.65), (-70.95, 28.65), (-70.95, 53), (-72.05, 53), (-72.05, 59), (-70.95, 59), (-70.95, 64), (-72, 64), (-72, 68.9)]
NORTH = [(-72, 68.9), (-74.6, 68.9), (-74.6, 73), (-94.6, 73), (-94.6, 68.9), (-98.1, 68.9)]
PATH = SOUTH + EAST[1:] + NORTH[1:]
CENTRE = (32.6, 49.1)  # cuerpo central, sobre las columnas
SUN = [(-122, 26.9), (-92.1, 13.5), (-93.3, 47), (-99, 47.5), (-103, 53), (-101, 59), (-99.6, 68.5), (-128.2, 61)]


def street(v):
    """Cota de la acera de la plaza."""
    return 9.95 + (v - 13) * .0255


def span(a, b):
    """Matriz de la fachada que va de `a` a `b`, y su longitud."""
    return Matrix.Translation((*a, 0)) @ Matrix.Rotation(math.atan2(b[1] - a[1], b[0] - a[0]), 4, "Z"), math.dist(a, b)


def offset(path, d, closed=False):
    """Línea paralela; `d` positivo sale hacia la calle."""
    points, out = [Vector(q) for q in path], []
    for i, q in enumerate(points):
        a = (q - points[i - 1]).normalized() if closed or i else None
        b = (points[(i + 1) % len(points)] - q).normalized() if closed or i < len(points) - 1 else None
        a, b = a or b, b or a
        na, nb = Vector((a.y, -a.x)), Vector((b.y, -b.x))
        out.append(tuple(q + (na + nb) / max(.2, 1 + na.dot(nb)) * d))
    return out


def deck(m, outer, z, holes=(), mat=LEAD):
    loops = [[Vector((*q, z)) for q in ring] for ring in (outer, *holes)]
    points = [q for ring in loops for q in ring]
    for tri in tessellate_polygon(loops):
        a, b, c = (points[i] for i in tri)
        if (b - a).length * (c - a).length < 1e-6:
            continue
        m.face([a, b, c] if (b - a).cross(c - a).z > 0 else [a, c, b], mat)


def rail(m, path, z0, z1, closed=False, every=3.4, pitch=.36, pier=.55, blind=()):
    """Balaustrada ligera a lo largo de una línea; los tramos de `blind` van macizos."""
    m.sweep([(0, z0), (0, z0 + .2), (-.32, z0 + .2), (-.32, z0)], path, STONE, closed=closed, caps=False)
    m.sweep([(0, z1 - .2), (.07, z1 - .15), (.07, z1 - .03), (0, z1), (-.32, z1), (-.32, z1 - .2), (0, z1 - .2)], path, STONE, closed=closed, caps=False)
    for i, (a, b) in enumerate(zip(path, path[1:] + path[:1] if closed else path[1:])):
        at, length = span(a, b)
        part = Mesh()
        if i not in blind and length < 2.2:  # curvas: balaustres seguidos
            c = max(1, round(length / (pitch * (2 if p.Detail.far else 1))))
            for t in range(c):
                part.lathe([(.08, z0 + .2), (.055, z0 + .3), (.1, z0 + .5), (.05, z1 - .4), (.085, z1 - .2)], (length * (t + .5) / c, .16), STONE, 5)
        elif i in blind:
            part.box(0, length, 0, .32, z0 + .2, z1 - .2, STONE, "td")
        else:
            n = max(1, round(length / every))
            for j in range(n + 1):
                x = min(max(length * j / n, pier / 2), length - pier / 2)
                part.box(x - pier / 2, x + pier / 2, -.03, .34, z0 + .2, z1 - .2, STONE, "td")
            for j in range(n):
                x0, x1 = length * j / n + pier * (1 if j == 0 else .5), length * (j + 1) / n - pier * (1 if j == n - 1 else .5)
                c = int((x1 - x0) / (pitch * (2 if p.Detail.far else 1)))
                h = z1 - z0 - .4
                shape = ((.09, 0), (.09, 1)) if p.Detail.far else ((.085, 0), (.055, .1), (.1, .32), (.05, .72), (.06, .85), (.085, 1))
                for t in range(c):
                    part.lathe([(r, z0 + .2 + h * q) for r, q in shape], (x0 + (x1 - x0) * (t + .5) / c, .16), STONE, 4 if p.Detail.far else 6)
        m.add(part, at)


def greek(m, x, y, z0, z1, r, seg=20, back=True, flute=.055):
    """Columna jónica griega: basa ática, fuste estriado y capitel de volutas paralelas al frente; con `flute` 0, fuste liso."""
    far, cap = p.Detail.far, r * .95
    b = z0 + r * .3
    m.box(x - r * 1.36, x + r * 1.36, y - r * 1.36, y + r * 1.36, z0, b, STONE, "d")
    base = [(1.32, 0), (1.36, .12), (1.3, .25), (1.14, .32), (1.1, .42), (1.2, .5), (1.18, .62), (1.03, .7), (1, .8)]
    m.lathe([(r * q, b + r * h) for q, h in (base[::3] if far else base)], (x, y), STONE, 10 if far else 24)
    s, e = b + r * .8, z1 - cap
    rows, n = [], 10 if far else seg * 3
    for t in (0, .33, .66, 1) if not far else (0, 1):
        q = r * (1 - .15 * t ** 1.6)
        rows.append([(x + (q - (0 if far else (.0, flute, flute)[i % 3])) * math.cos(2 * math.pi * i / n), y + (q - (0 if far else (.0, flute, flute)[i % 3])) * math.sin(2 * math.pi * i / n), s + (e - s) * t) for i in range(n)])
    m.grid(rows, STONE, close=True, smooth=far or not flute)
    q = r * .85
    m.lathe([(q, e), (q * 1.06, e + .03), (q * 1.02, e + .07), (q * 1.25, e + cap * .45)], (x, y), STONE, 10 if far else 20)
    cz, cr, cx = e + cap * .42, cap * .44, r * 1.12
    d = r * .98
    m.box(x - cx, x + cx, y - d, y + d, e + cap * .5, e + cap * .84, STONE, "")
    m.sweep([(0, z1 - cap * .16), (.06, z1 - cap * .06), (.06, z1), (-.2, z1)], [(x - r * 1.25, y - d), (x + r * 1.25, y - d), (x + r * 1.25, y + d), (x - r * 1.25, y + d)], STONE, closed=True)
    for u in (-1, 1):
        m.tube([(x + u * cx, y - d + .02, cz), (x + u * cx, y - d * .3, cz), (x + u * cx, y + d * .3, cz), (x + u * cx, y + d - .02, cz)], lambda t: cr * (.72 if .2 < t < .8 else 1), STONE, 8 if far else 14)
        if far:
            continue
        for v in (-1, 1) if back else (-1,):
            coil = [(x + u * (cx + cr * (.95 - .82 * i / 17) * math.sin(i * .92)), y + v * (d + .015), cz + cr * (.95 - .82 * i / 17) * math.cos(i * .92)) for i in range(18)]
            m.tube(coil, lambda t: cr * .15 * (1 - .45 * t), STONE, 5)
            p.blob(m, (x + u * cx, y + v * (d + .02), cz), cr * .17, 1, 6)


def openings(m, x0, x1, xs, rng, y=0.0, low=(11.35, 14.7), high=(17.0, 20.9), w=1.4, guard=True):
    """Las dos plantas de un paño: ventanas de guillotina, con antepecho de hierro en la principal."""
    a, b = [k.Hole(x, w, *low) for x in xs], [k.Hole(x, w - .1, *high) for x in xs]
    k.wall(m, x0, x1, FOOT, 15.6, y, a, WALL, .34, STONE, 1.8)
    k.wall(m, x0, x1, 15.6, NECK, y, b, WALL, .34, STONE, 1.8)
    for h in a:
        k.light(m, h, y + .2, rng, 2, 4)
        k.architrave(m, h, y, .17, .05)
        k.hood(m, h.x, w + .7, low[1] + .32, y, .16, False)
    for h in b:
        k.light(m, h, y + .2, rng, 2, 4)
        k.architrave(m, h, y, .17, .05, sill=not guard)
        if guard:
            k.balconette(m, h.x, w + .1, high[0] - .02, y, .14, .85)


def antae(m, xs, y=0.0, z0=FLOOR, z1=NECK, w=.95):
    for x in xs:
        k.shaft(m, x, y, z0, z1, w, .12, cap=.55)


def leaf(m, x, z, y, r, mat):
    """Hoja de arce de once puntas."""
    half = [(0, 1), (.17, .68), (.36, .78), (.29, .3), (.58, .56), (.66, .42), (.98, .36), (.84, .1), (.94, -.02), (.5, -.36), (.55, -.52), (.05, -.45), (.05, -.95)]
    ring = [(x - a * r, y, z + b * r) for a, b in half] + [(x + a * r, y, z + b * r) for a, b in half[:0:-1]]
    for a, b in zip(ring, ring[1:] + ring[:1]):  # abanico desde el centro: el contorno es una estrella
        m.face([a, b, (x, y, z - .1 * r)], mat)


def arms(m, x, z, y, r):
    """Emblema dorado del friso: hoja de arce sobre disco."""
    m.polygon([(x + r * math.cos(2 * math.pi * i / 16), z + r * math.sin(2 * math.pi * i / 16)) for i in range(16)], y - .03, y, "dorado")
    leaf(m, x, z, y - .05, r * .8, STONE)


def plaza():
    """Frente a Trafalgar Square, de sur a norte."""
    m, rng = Mesh(), random.Random(1827)
    for (a, b), kind in zip(zip(EAST, EAST[1:]), ("one", "", "one", "", "three", "", "main", "", "three", "", "one", "", "one")):
        at, length = span(a, b)
        part = Mesh()
        if not kind:
            k.wall(part, 0, length, FOOT, NECK, 0, [], WALL, 0)
        elif kind == "one":
            openings(part, 0, length, [length / 2], rng)
            antae(part, (.48, length - .48))
        elif kind == "three":
            openings(part, 0, length, [length / 2 + d for d in (-1.75, 0, 1.75)], rng, w=1.15, guard=False)
            part.box(0, length, -.75, 0, 16.62, 16.85, STONE, "b")
            k.railing(part, .05, length - .05, -.68, 16.85, 1.0, .15)
            k.scrolls(part, .4, length - .4, 22.75, 23.35, -.02, STONE)
        else:
            c, w = length / 2, (CENTRE[1] - CENTRE[0]) / 2
            openings(part, 0, c - w, [(c - w) / 2], rng)
            openings(part, c + w, length, [(c + w + length) / 2], rng)
            openings(part, c - w, c + w, [c - 4.4, c, c + 4.4], rng, 1.7, w=1.7)
            antae(part, (.48, c - w - .48, c + w + .48, length - .48))
            for s in (-1, 1):
                part.face([(c + s * w, 0, FOOT), (c + s * w, 1.7, FOOT), (c + s * w, 1.7, NECK), (c + s * w, 0, NECK)][::-s], WALL)
                part.face([(c - w, .02, 10.95), (c + w, .02, 10.95), (c + w, 1.7, 10.95), (c - w, 1.7, 10.95)], STONE)
            part.face([(c - w, .02, FOOT), (c + w, .02, FOOT), (c + w, .02, 10.95), (c - w, .02, 10.95)], STONE)
            part.face([(c - w, 1.7, NECK), (c + w, 1.7, NECK), (c + w, 0, NECK), (c - w, 0, NECK)], STONE)
            for x in (-6.6, -2.2, 2.2, 6.6):
                greek(part, c + x, .78, 10.95, NECK, .62, back=False)
            text(part, "CANADA", c, -.03, 22.45, .62, "dorado")
            for s in (-1, 1):
                arms(part, c + s * 7, 22.75, -.03, .36)
        m.add(part, at)
    # zócalo y verja de los patios de servicio
    run = [(-69.4, 14.2), (-69.4, 68.4)]
    n = 11
    for i in range(n):
        a, b = (run[0][1] + (run[1][1] - run[0][1]) * j / n for j in (i, i + 1))
        at, length = span((-69.4, a), (-69.4, b))
        part, z = Mesh(), street((a + b) / 2)
        part.box(0, length, -.12, .12, z - .4, z + .16, STONE, "d")
        k.railing(part, 0, length, 0, z + .16, 1.15, .17)
        m.add(part, at)
    return m


def portico(m, length, n, pitch, depth, floor, ground, jamb, words, rng):
    """Pórtico de `n` columnas con su frontón; el frente del entablamento está en y=0 y las paredes laterales van de `jamb` al fondo."""
    c = length / 2
    xs = [c + pitch * (i - (n - 1) / 2) for i in range(n)]
    for x in xs:
        greek(m, x, .82, floor, NECK, .62)
    gaps = [(a + b) / 2 for a, b in zip(xs, xs[1:])]
    mid = len(gaps) // 2
    door = k.Hole(gaps[mid], 1.9, floor, floor + 4.6)
    low = [door if i == mid else k.Hole(x, 1.3, floor + .7, floor + 3.9) for i, x in enumerate(gaps)]
    high = [k.Hole(x, 1.3, 17.3, 20.6) for x in gaps]
    k.wall(m, 0, length, FOOT, 16.3, depth, low, WALL, .4, STONE, 1.8)
    k.wall(m, 0, length, 16.3, NECK, depth, high, WALL, .3, STONE, 1.8)
    for h in low:
        k.architrave(m, h, depth, .2, .07, sill=h is not door)
        if h is door:
            k.door(m, h, depth + .28, rng, panels=(2, 4))
            k.hood(m, h.x, 3.0, h.box[3] + .35, depth, .34)
        else:
            k.light(m, h, depth + .2, rng, 2, 4)
    for h in high:
        k.light(m, h, depth + .2, rng, 2, 4)
        k.architrave(m, h, depth, .16, .05)
    m.box(gaps[mid] - 1.5, gaps[mid] + 1.5, depth - .9, depth, 16.65, 16.85, STONE, "b")
    k.railing(m, gaps[mid] - 1.45, gaps[mid] + 1.45, depth - .84, 16.85, .95, .15, ends=.84)
    for x, s in ((0, 1), (length, -1)):
        q = [(x, jamb, FOOT), (x, depth, FOOT), (x, depth, NECK), (x, jamb, NECK)]
        m.face(q if s > 0 else q[::-1], WALL)
    m.box(0, length, -.05, depth, FOOT, floor, STONE, "db")
    count = max(2, round((floor - ground) / .16))
    steps(m, c - pitch * .5 - .3, c + pitch * .5 + .3, -.05 - .32 * count, -.05, ground, floor, count, "lr")
    m.face([(0, depth, NECK), (length, depth, NECK), (length, 0, NECK), (0, 0, NECK)], STONE)
    for x in xs:
        m.box(x - .42, x + .42, 1.35, depth, NECK - .28, NECK, STONE, "t")
    if words:
        text(m, words, c, -.03, 22.45, .58, "dorado")
        for s in (-1, 1):
            arms(m, c + s * (length / 2 - .9), 22.75, -.03, .34)
    gable(m, c, CORN - .12, length / 2 - .1, length * .13, 0, depth + .4, mark=False)
    m.face([(length, depth + .3, CORN - .1), (0, depth + .3, CORN - .1), (c, depth + .3, CORN + length * .13)], WALL)  # cierre trasero


def streets():
    """Frentes de Cockspur Street y Pall Mall East."""
    m, rng = Mesh(), random.Random(1925)
    for run, ground, floor, n, pitch, words in ((SOUTH, 10.0, 10.9, 4, 3.7, "CANADA"), (NORTH, 11.35, 12.1, 6, 3.72, "")):
        for i in (0, 4):
            at, length = span(run[i], run[i + 1])
            part = Mesh()
            openings(part, 0, length, [length / 2], rng, w=1.4 if length > 3 else 1.0)
            antae(part, (.4, length - .4), w=.75)
            m.add(part, at)
        at, length = span(run[2], run[3])
        part, jamb = Mesh(), abs(run[1][1] - run[2][1])
        portico(part, length, n, pitch, 3.0 if words else 4.1, floor, ground, jamb, words, rng)
        m.add(part, at)
    return m


def crown():
    """Zócalo, impostas, cornisa corrida, áticos y balaustradas."""
    m, rng = Mesh(), random.Random(7)
    for run in (SOUTH[:2], [*SOUTH[4:], *EAST[1:], NORTH[1]], NORTH[4:]):
        m.sweep([(.1, FOOT), (.1, FLOOR - .1), (0, FLOOR)], run, STONE, caps=False)
    x, (a, b) = EAST[6][0], CENTRE
    for run in (SOUTH[:2], [*SOUTH[4:], *EAST[1:7], (x, a)], [(x, b), *EAST[7:], NORTH[1]], NORTH[4:]):
        k.string(m, run, 15.75, .08, .2)
    k.cornice(m, PATH, NECK, CORN, .72, STONE, 0, False, .5)
    deck(m, [*PATH, (-98.1, 64.1), (-88.4, 64.1), (-88.4, 47.3), (-92.1, 47.3)], CORN - .05)
    low = [(-92.1, 13.5), (-71.7, 13.5), *EAST[1:7], (x, a)]
    high = [(x, b), *EAST[7:12], (-78, 64)]

    def attic(path, top, cut, sizes):
        """`sizes` da, por tramo, los huecos: (posiciones, ancho, alféizar, dintel); None es tramo con balaustrada ciega."""
        for (s, e), holes in zip(zip(path, path[1:]), sizes):
            at, length = span(s, e)
            part = Mesh()
            made = [k.Hole(length * t, w, lo, hi) for t, w, lo, hi in holes or ()]
            k.wall(part, 0, length, CORN - .1, cut, 0, made, WALL, .3, STONE, 1.8)
            for h in made:
                k.light(part, h, .18, rng, 2, 2)
                k.architrave(part, h, 0, .12, .04)
            if holes is None and length > 4:  # antepecho calado delante del paño rehundido
                part.box(.2, length - .2, -.04, 0, CORN + .75, cut - .6, DARK, "b")
                for j in range(int((length - 1.6) / .36) if not p.Detail.far else 0):
                    part.lathe([(.05, CORN + .75), (.095, CORN + 1.0), (.05, cut - .6)], (.95 + .36 * j, -.08), STONE, 4)
                for lo, hi in ((CORN + .5, CORN + .75), (cut - .6, cut - .35)):
                    part.box(.2, length - .2, -.12, 0, lo, hi, STONE, "b")
            m.add(part, at)
        m.sweep([(0, cut - .1), (.08, cut), (.3, cut + .12), (.3, cut + .26), (.1, cut + .34), (0, cut + .36), (-.4, cut + .36)], path, STONE, caps=False)
        rail(m, path, cut + .36, top)
    one, small = (1.1, 25.1, 26.95), (.95, 25.0, 25.95)
    attic(low, 29.35, 27.85, [[(t, *one) for t in (.1, .28, .5, .72, .9)], [(.5, *one)], [], [(.5, *one)], [], None, [], [(.5, *one)]])
    attic(high, 27.9, 26.35, [[(.5, *small)], [], None, [], [(.5, *small)], []])
    deck(m, [*low, (-84, a), (-92.1, a)], 28.0)
    deck(m, [*high, (-88.5, 64), (-88.5, b)], 26.55)
    m.face([(-88.5, 64, CORN), (-88.5, b, CORN), (-88.5, b, 26.55), (-88.5, 64, 26.55)][::-1], WALL)
    tail = [(-72, 64), (-72, 68.9), (-98.1, 68.9)]
    rail(m, tail, CORN + .05, 26.25)
    # cuerpo central de dos plantas
    block = [(x, a), (x, b), (-84, b), (-84, a)]
    for i, (s, e) in enumerate(zip(block, block[1:] + block[:1])):
        at, length = span(s, e)
        part = Mesh()
        xs = [length / 2 + d for d in (-4.4, 0, 4.4)] if i == 0 else []
        for z0, z1, lo, hi in ((CORN - .1, 29.0, 25.15, 27.95), (29.0, 31.7, 29.65, 31.1)):
            holes = [k.Hole(q, 1.4, lo, hi) for q in xs]
            k.wall(part, 0, length, z0, z1, 0, holes, WALL, .3, STONE, 1.8)
            for h in holes:
                k.light(part, h, .18, rng, 2, 4 if lo < 29 else 2)
                if lo < 29:
                    k.balconette(part, h.x, 1.45, lo, 0, .12, .7)
        for q in ([length / 2 + d for d in (-7.6, -2.2, 2.2, 7.6)] if i == 0 else ()):
            k.shaft(part, q, 0, CORN + .05, 28.7, .8, .06, cap=.3)
            part.box(q - .4, q + .4, -.05, 0, 29.4, 31.6, STONE, "bd")
        if i in (1, 3):  # óculo de radios de los costados
            ring = Mesh()
            ring.lathe([(.72, 0), (.8, .08), (.95, .08), (1.0, 0)], (0, 0), STONE, 20)
            part.add(ring, Matrix.Translation((length * .5, 0, 30.3)) @ Matrix.Rotation(math.pi / 2, 4, "X"))
            part.polygon([(length * .5 + .75 * math.cos(2 * math.pi * j / 16), 30.3 + .75 * math.sin(2 * math.pi * j / 16)) for j in range(16)], -.02, 0, DARK)
            for j in range(4):
                u, v = .72 * math.cos(math.pi * j / 4), .72 * math.sin(math.pi * j / 4)
                part.tube([(length * .5 - u, -.04, 30.3 - v), (length * .5 + u, -.04, 30.3 + v)], .035, "blanco", 4)
        m.add(part, at)
    for z in (28.95, 31.6):
        m.sweep([(0, z), (.1, z + .08), (.3, z + .2), (.3, z + .34), (.05, z + .42), (-.4, z + .42)], block, STONE, closed=True)
    rail(m, block, 32.0, 33.45, closed=True, every=4.4)
    deck(m, block, 32.05)
    m.box(-92, -84.2, 33, 46.5, 27.9, 32.6, WALL, "d")
    m.lathe([(.11, 32), (.06, 43), (.12, 43.05), (.12, 43.2), (.004, 43.35)], (-77.5, 40.85), "blanco", 8)
    return m


def banner(m, x, y, z, w, h, paint, nu=24, nv=12):
    """Bandera ondeando hacia +X desde un asta en (x, y); `z` es el borde alto y `paint(u, v)` da el material."""
    q = lambda u, v: (x + w * u * .97, y + .16 * math.sin(u * 7.5 + v * .7) * min(1, u * 3), z - h * v - .12 * h * u * u)  # noqa: E731
    for i in range(nu):
        for j in range(nv):
            f = [q(i / nu, (j + 1) / nv), q((i + 1) / nu, (j + 1) / nv), q((i + 1) / nu, j / nv), q(i / nu, j / nv)]
            mat = paint((i + .5) / nu, (j + .5) / nv)
            m.face(f, mat, True)
            m.face([(a, b + .012, c) for a, b, c in f[::-1]], mat, True)


def maple(u, v):
    """Bandera de Canadá: franjas de 1:2:1 y la hoja, a la resolución de la malla."""
    if u < .25 or u > .75:
        return "bandera_roja"
    a, b = abs(u - .5) * 2, .5 - v
    inside = a < max(0, .34 - abs(b - .02) * .85) or (a < .07 and -.4 < b < .4) or (abs(b - .1) < .07 and a < .3)
    return "bandera_roja" if inside else "bandera_blanca"


def white(m):
    """Sun Life lleva una piedra más clara: mismo mapa, otro tono de vértice."""
    m.names = ["piedra_bath" if n in (STONE, WALL) else n for n in m.names]
    return m


def sun_bay(w=4.1):
    m, rng = Mesh(), random.Random(1929)
    low = k.Hole(w / 2, 2.3, 10.6, 14.4)
    k.wall(m, 0, w, FOOT, 15.4, 0, [low], WALL, .5, STONE, 1.8, .62)
    k.light(m, low, .35, rng, 3, 3, "escaparate")
    tiers = ((15.4, 19.4, 16.0, 18.9), (19.4, 22.6, 20.0, 21.9), (24.5, 27.9, 25.3, 27.1))
    for z0, z1, lo, hi in tiers:
        holes = [k.Hole(w / 2 + s * .72, 1.0, lo, hi) for s in (-1, 1)]
        k.wall(m, 0, w, z0, z1, 0, holes, WALL, .3, STONE, 1.8)
        for h in holes:
            k.light(m, h, .2, rng, 2, 3, "escaparate")
        m.box(w / 2 - 1.35, w / 2 + 1.35, -.1, .1, lo - .14, lo, STONE, "b")
    return white(m)


def sun_rest():
    """Lo que no se repite del edificio de Sun Life: cornisas, cuerpo retranqueado, óculos y mansarda."""
    m = Mesh()
    for run in (SUN[:2], SUN[6:]):
        m.sweep([(.12, FOOT), (.12, 10.3), (0, 10.4)], run, STONE, caps=False)
        k.string(m, run, 15.3, .12, .3)
        k.cornice(m, run, 22.6, CORN, .7, STONE, 0, False, .45)
        m.sweep([(0, 27.8), (.25, 28.0), (.25, 28.2), (-.4, 28.25)], run, STONE, caps=False)
        rail(m, run, 28.25, 29.5)
    deck(m, SUN, 28.3)
    for i in range(1, 6):  # medianeras sobre el patio y la cubierta de Canada House
        (ax, ay), (bx, by) = SUN[i], SUN[i + 1]
        m.face([(ax, ay, 17), (bx, by, 17), (bx, by, 28.3), (ax, ay, 28.3)], WALL)
    m.face([(-98.1, 68.9, FOOT), (-99.6, 68.5, FOOT), (-99.6, 68.5, 28.3), (-98.1, 68.9, 28.3)], WALL)
    high = [(-120.8, 30.6), (-95.2, 19.2), (-94.4, 46), (-99.8, 47), (-104, 53), (-102, 59), (-102.4, 64.4), (-125.6, 58.4)]
    m.sweep([(0, 28), (0, 33), (0, 36.4), (.12, 36.5), (.4, 36.75), (.4, 37), (-.35, 37.05)], high, WALL, closed=True)
    rail(m, high, 37.05, 38.4, closed=True)
    ring = offset(high, -1.2, True)
    top = offset(high, -3.4, True)
    for (a, b), (c, d) in zip(zip(ring, ring[1:] + ring[:1]), zip(top, top[1:] + top[:1])):
        m.face([(*a, 37.1), (*b, 37.1), (*d, 43), (*c, 43)], "plomo_claro")
    deck(m, high, 37.08)
    deck(m, top, 43, mat="plomo_claro")
    m.box(-112, -104, 38, 48, 42.9, 45.6, "plomo_claro", "d")
    at, length = span(high[1], high[2])
    part = Mesh()
    for x in (length * t for t in (.2, .5, .8)):  # óculos ovalados
        oval = [(x + 1.75 * math.cos(2 * math.pi * j / 24), 34.3 + 1.1 * math.sin(2 * math.pi * j / 24)) for j in range(24)]
        part.polygon(oval, -.03, 0, DARK)
        part.tube([(a, -.02, b) for a, b in [*oval, oval[0]]], .08, STONE, 5)
    m.add(part, at)
    for run, n in ((high[:2], 7), (high[6:8], 6)):  # ventanas del cuerpo alto y buhardillas
        at, length = span(*run)
        part, rng = Mesh(), random.Random(4)
        for i in range(n):
            x = length * (i + .5) / n
            for lo, hi in ((29.6, 31.7), (33.2, 35.4)):
                part.box(x - .75, x + .75, -.02, 0, lo, hi, "vidrio", "b")
                part.box(x - .04, x + .04, -.05, -.02, lo, hi, "escaparate", "b")
                k.architrave(part, k.Hole(x, 1.5, lo, hi), 0, .16, .08)
            k.dormer(part, x, 1.7, 38.3, 1.7, 2.3, rng, 1.6, "plano", "escaparate", "plomo_claro")
        m.add(part, at)
    return white(m)


def build(define, put):
    define("plaza", plaza(), shift())
    define("calles", streets(), shift())
    define("coronacion", crown(), shift())
    flag = Mesh()
    banner(flag, 0, 0, 0, 3.6, 1.8, maple, 36, 18)
    define("bandera", flag, Matrix.Translation((-77.5, 40.85, 42.9)) @ Matrix.Rotation(-math.pi / 2.6, 4, "Z"))
    first = True
    for run, n in ((SUN[:2], 8), ((SUN[6], SUN[7]), 7)):
        at, length = span(*run)
        for i in range(n):
            q = at @ shift(length * i / n) @ Matrix.Diagonal((length / n / 4.1, 1, 1, 1))
            put("vano_sun", q) if not first else define("vano_sun", sun_bay(), q)
            first = False
    define("sun_life", sun_rest(), shift())
    well = Mesh()
    deck(well, [(-99, 47.2), (-88.3, 47.2), (-88.3, 64.2), (-101, 64.2), (-103.4, 53)], 17.9)
    for a, b in (((-88.5, 47.2), (-88.5, 64.2)), ((-88.4, 64.1), (-101, 64.1)), ((-99, 47.3), (-88.4, 47.3))):
        well.face([(*b, 17.8), (*a, 17.8), (*a, CORN), (*b, CORN)], WALL)
    define("patio", well, shift())
