"""National Gallery (Wilkins, 1832-1838) y un volumen propio, simplificado, en el lugar del ala Sainsbury. Local: el de Trafalgar Square, con Z sobre el nivel del mar.

De Overture: planta y quiebros de la fachada. Del LiDAR de 1 m: pretiles (28,3), cúpula (40,3), torreones (36) y alturas de las cubiertas. De fotografías:
pórtico de ocho columnas con su podio, pórticos laterales de cuatro, pilastras pareadas, tipos de hueco, tambor con ventanas de celosía, escamas de plomo y
torreones de ocho lados. Estimado: molduras, interior del pórtico y lucernarios. La fachada se compone de una mitad y su reflejo.
"""
import math
import random

from mathutils import Matrix

import kit as k
import parts as p
from admiralty import gable
from mesh import Mesh
from monuments import text
from parts import DARK, LEAD, STONE, WALL, shift
from trafalgar import steps

AXIS = -.75
BASE, FLOOR, SILL, HEAD, MID, SILL2, HEAD2, NECK, CORN, TOP = 11.2, 15.6, 15.95, 18.55, 20.4, 21.4, 24.0, 25.2, 27.1, 28.35
# quiebros de la mitad oeste, de fuera al eje: (x, y)
PATH = [(-70.75, 125), (-70.75, 108), (-56.45, 108), (-56.45, 103), (-46.95, 103), (-46.95, 104.8), (-37.95, 104.8), (-37.95, 101.7), (-25.65, 101.7), (-25.65, 105), (-16.55, 105), (-16.55, 102.6), (-10.35, 102.6)]
BAYS = [(-70.75, -56.45, 108, (-67.5, -63.8, -59.9), (-69.9, -65.65)), (-56.45, -46.95, 103, (-51.7,), (-55.7, -54.0, -49.4, -47.7)), (-46.95, -37.95, 104.8, (-45.5, -42.45, -39.4), ()),
        (-25.65, -16.55, 105, (-24.1, -21.1, -18.1), ()), (-16.55, -10.35, 102.6, (-13.6,), (-15.8, -11.1))]
OUTLINE = [(-71.5, 125), (-71.5, 109), (70, 109), (70, 125.8), (62.5, 125.7), (62.5, 167.3), (60.4, 169.1), (6.7, 168.9), (6.8, 178.5), (-9.8, 178.4), (-28.5, 181.6), (-36.5, 185.3), (-36.4, 211.4), (-80.7, 211.2), (-80.7, 171.7), (-70.2, 171.7), (-72.8, 168.5), (-72.7, 151.8), (-69, 135.4), (-68.7, 125)]
SAINSBURY = [(-79.8, 134.7), (-80.9, 155.3), (-121.2, 152.6), (-119.1, 114.1), (-110.9, 86.9), (-92.7, 91.5), (-87.7, 96.2), (-83.6, 104.7), (-79.3, 110.5)]


def windows(m, x0, x1, y, xs, rng):
    """Muro con zócalo, ventanas bajas acristaladas y altas ciegas, recuadradas."""
    low = [k.Hole(x, 1.45, SILL, HEAD) for x in xs]
    high = [k.Hole(x, 1.25, SILL2, HEAD2) for x in xs]
    k.wall(m, x0, x1, BASE, FLOOR, y, [], STONE, 0, STONE, 2.2, .55, .02)
    k.wall(m, x0, x1, FLOOR, MID, y, low, WALL, .3, STONE, 1.6)
    k.wall(m, x0, x1, MID, NECK, y, high, WALL, .22, STONE, 1.6)
    for h in low:
        k.light(m, h, y + .08, rng, 3, 4)
        k.architrave(m, h, y, .2, .06, .08)
        k.hood(m, h.x, 2.2, HEAD + .32, y, .24, False)
    for h in high:
        a, b, c, d = h.box
        m.face([(a, y + .22, c), (b, y + .22, c), (b, y + .22, d), (a, y + .22, d)], WALL)
        k.architrave(m, h, y, .18, .05, .06)


def side_portico(m, rng):
    """Pórtico de cuatro columnas sobre basamentos, con la puerta entre ellos y el ático del asta."""
    a, b, y, back, c = -37.95, -25.65, 101.7, 105.2, -31.8
    door = k.Hole(c, 2.5, 12.6, 18.2)
    k.wall(m, a, b, BASE + 1.4, MID, back, [door], WALL, .5, STONE, 1.6)
    k.wall(m, a, b, MID, NECK, back, [], WALL, 0, STONE, 1.6)
    k.architrave(m, door, back, .3, .1, .12, sill=False)
    k.hood(m, c, 3.6, 18.55, back, .4)
    m.box(door.box[0], door.box[1], back + .45, back + .5, 12.6, 18.2, DARK, "b")
    for x in (c - .62, c + .62):
        m.box(x - .56, x + .56, back + .36, back + .44, 12.6, 16.6, "vidrio", "b")
    m.box(c - 1.3, c + 1.3, back - .1, back, 20.0, 20.3, STONE, "b")  # recuadro y hornacina altos
    niche = k.Hole(c, 1.3, 21.2, 24.2, .65)
    k.architrave(m, niche, back, .2, .08, 0)
    k.statue(m, c, back - .3, 21.3, 2.1)
    m.box(c - .75, c + .75, back - .6, back, 21.0, 21.25, STONE, "b")
    for q in (-1, 1):
        x0, x1 = sorted((c + q * 1.9, c + q * 6.15))
        m.box(x0, x1, y + .02, back, BASE + 1.2, FLOOR - .22, STONE, "db")
        m.box(x0 - .06, x1 + .06, y - .06, back, FLOOR - .22, FLOOR, STONE, "b")
        for dx in (2.75, 5.45):
            p.column(m, c + q * dx, y + .75, FLOOR, NECK, .52, 24, 20)
        p.pilaster(m, c + q * 5.45, 1.0, back - .18, .18, FLOOR, NECK, 1.15)
        k.wall(m, *sorted((c + q * 5.9, c + q * 6.15)), FLOOR, NECK, back - .4, [], WALL, 0)
    m.face([(a, back, NECK), (b, back, NECK), (b, y, NECK), (a, y, NECK)], STONE)  # techo
    m.box(-34.6, -29.0, y + .5, 107, TOP - .4, 29.5, STONE, "d")
    m.sweep([(0, 29.3), (.14, 29.4), (.14, 29.6), (-.3, 29.62)], [(-34.6, y + .5), (-29.0, y + .5), (-29.0, 107), (-34.6, 107)], STONE, closed=True)


def half():
    m, rng = Mesh(), random.Random(1838)
    for x0, x1, y, xs, pilasters in BAYS:
        windows(m, x0, x1, y, xs, rng)
        for x in pilasters:
            p.pilaster(m, x, 1.05, y - .2, .2, FLOOR, NECK, 1.15)
    side_portico(m, rng)
    for (ax, ay), (bx, by) in zip(PATH, PATH[1:]):  # retornos entre planos
        if ax == bx and ax not in (-37.95, -25.65):  # los pórticos laterales van abiertos
            m.face([(ax, ay, BASE), (bx, by, BASE), (bx, by, NECK), (ax, ay, NECK)], WALL)
    m.face([(-10.35, 102.6, FLOOR), (-10.35, 103.4, FLOOR), (-10.35, 103.4, NECK), (-10.35, 102.6, NECK)], WALL)
    m.face([(x, y, CORN + .02) for x, y in [*PATH[1:], (-10.35, 109.2), (-70.75, 109.2)]], LEAD)
    for run in (PATH[:7], PATH[9:]):
        k.string(m, run, FLOOR - .3, .1, .26)
    for z in (MID,):
        for run in (PATH[:7], PATH[9:]):
            k.string(m, run, z, .07, .2)
    k.cornice(m, PATH, NECK, CORN, .75, STONE, 0, True, .45)
    m.sweep([(.0, CORN - .05), (.0, TOP - .24), (.08, TOP - .18), (.08, TOP), (-.4, TOP), (-.4, CORN - .1)], PATH, STONE, caps=False)
    if not p.Detail.far:  # el pretil lleva tramos calados: aquí, el recuadro y los balaustres en relieve
        for (ax, ay), (bx, by) in zip(PATH, PATH[1:]):
            if ay == by and bx - ax > 6:
                n = max(1, round((bx - ax) / 4.6))
                for i in range(n):
                    x0, x1 = ax + (bx - ax) * i / n + .6, ax + (bx - ax) * (i + 1) / n - .6
                    m.box(x0, x1, ay - .012, ay, CORN + .3, TOP - .3, DARK, "b")
                    c = int((x1 - x0) / .3)
                    for j in range(c):
                        x = x0 + (x1 - x0) * (j + .5) / c
                        m.lathe([(.05, CORN + .3), (.1, CORN + .5), (.045, TOP - .3)], (x, ay - .02), STONE, 4)
    # antepecho de hierro del foso
    for a, b, y in ((-70.5, -57, 101.5), (-46.5, -38.6, 101.2), (-25, -17.2, 101.2)):
        k.railing(m, a, b, y, 12.6 if y > 101.4 else 12.9, 1.15, .16)
    return m


def portico():
    """Gran pórtico de ocho columnas sobre podio, con escaleras laterales, frontón e interior."""
    m, rng = Mesh(), random.Random(8)
    y, back, w = 94.8, 103.4, 10.35
    ground = 12.4
    m.sweep([(.16, ground - .6), (.16, ground + .5), (.03, ground + .62), (0, ground + .7), (0, FLOOR - .36), (.1, FLOOR - .3), (.16, FLOOR - .16), (.16, FLOOR), (-.4, FLOOR)], [(-w, back), (-w, y), (w, y), (w, back)], STONE)
    m.face([(-w, y, FLOOR), (w, y, FLOOR), (w, back + 1.5, FLOOR), (-w, back + 1.5, FLOOR)], "losa")
    xs = [-9.45 + 2.7 * i for i in range(8)]
    for x in xs:
        p.column(m, x, y + .95, FLOOR, NECK, .58, 28, 24)
    for q in (-1, 1):
        for yy in (y + 3.75, y + 6.4):
            p.column(m, q * 9.45, yy, FLOOR, NECK, .58, 28, 24)
        for x in (4.05, 6.75):
            p.pilaster(m, q * x, 1.05, back - .2, .2, FLOOR, NECK, 1.25)
        for x in (2.9,):
            p.pilaster(m, q * x, 1.0, back - .2, .2, FLOOR, NECK, 1.25)
    doors = [k.Hole(x, 2.0 if x else 2.6, FLOOR, 19.8 if x else 20.6) for x in (-5.4, 0, 5.4)]
    k.wall(m, -w, w, FLOOR, NECK, back, doors, WALL, .4, STONE, 1.6)
    for h in doors:
        k.architrave(m, h, back, .28, .1, .1, sill=False)
        k.hood(m, h.x, h.w + 1.1, h.box[3] + .4, back, .4)
        m.box(h.box[0], h.box[1], back + .36, back + .4, FLOOR, h.box[3], DARK, "b")
        for s in (-1, 1):
            m.box(h.x + s * h.w / 4 - h.w / 4 + .05, h.x + s * h.w / 4 + h.w / 4 - .05, back + .28, back + .36, FLOOR, h.box[3] - .9, "vidrio", "b")
    medal = Mesh()
    medal.lathe([(.78, 0), (.86, .08), (1.0, .08), (1.05, 0)], (0, 0), STONE, 24)
    m.add(medal, Matrix.Translation((0, back, 22.9)) @ Matrix.Rotation(math.pi / 2, 4, "X"))
    path = [(-w, back - .8), (-w, y), (w, y), (w, back - .8)]
    k.cornice(m, path, NECK, CORN, .75, STONE, 0, True, .45)
    m.face([(-w, back, NECK), (w, back, NECK), (w, y, NECK), (-w, y, NECK)], STONE)
    for i in range(7):  # vigas del techo
        x = -8.1 + 2.7 * i
        m.box(x - .3, x + .3, y + 1.4, back, NECK - .3, NECK, STONE, "t")
    text(m, "THE NATIONAL GALLERY", 0, y - .03, NECK + .43, .4, "dorado", narrow=.9)
    gable(m, 0, CORN - .1, w - .1, 1.95, y, back + 1.4 - y)
    # dos tramos laterales que suben hacia el eje, entre el podio y la fachada
    for q in (-1, 1):
        part = Mesh()
        steps(part, 95.9, 100.4, 0, 6.6, ground + .1, FLOOR, 20, "lr")
        # la subida, +Y local, va hacia el eje
        at = Matrix(((0, 1, 0, -w - 6.6), (-1, 0, 0, 196.3), (0, 0, 1, 0), (0, 0, 0, 1))) if q < 0 else Matrix(((0, -1, 0, w + 6.6), (1, 0, 0, 0), (0, 0, 1, 0), (0, 0, 0, 1)))
        m.add(part, at)
        x0, x1 = sorted((q * (w + 5.2), q * (w - .1)))
        m.box(x0, x1, y + .3, y + 1.1, ground - .6, FLOOR - .1, STONE, "d")  # pretil que tapa la escalera
        m.box(x0 - .08, x1 + .08, y + .22, y + 1.18, FLOOR - .1, FLOOR + .1, STONE, "")
        k.railing(m, x0, x1, 100.6, FLOOR, 1.0, .18)
    k.railing(m, -8.8, 8.8, y + .3, FLOOR, 1.05, .16)
    return m


def scales(m, c, r, z0, h, rows, n, mat):
    """Cúpula con escamas en resalte, alternadas hilada a hilada."""
    def at(a, t, out=0.0):
        rr = (r + out) * math.cos(t * math.pi / 2 * .965) ** .92
        return (c[0] + rr * math.cos(a), c[1] + rr * math.sin(a), z0 + (h + out) * math.sin(t * math.pi / 2 * .965))
    m.grid([[at(2 * math.pi * i / n, j / 14) for i in range(n)] for j in range(15)], mat, close=True)
    if p.Detail.far:
        return
    for j in range(rows):
        t0, t1 = j / rows * .93, (j + 1.35) / rows * .93
        for i in range(n):
            a, d = 2 * math.pi * (i + .5 * (j % 2)) / n, math.pi / n * .92
            q = [at(a, t0, .1), at(a + d * .75, t0 + (t1 - t0) * .22, .09), at(a + d, t0 + (t1 - t0) * .5, .06), at(a + d * .9, t1, .015), at(a - d * .9, t1, .015), at(a - d, t0 + (t1 - t0) * .5, .06), at(a - d * .75, t0 + (t1 - t0) * .22, .09)]
            m.face(q, mat)
            low = [at(a - d, t0 + (t1 - t0) * .5, 0), at(a - d * .75, t0 + (t1 - t0) * .22, 0), at(a, t0, 0), at(a + d * .75, t0 + (t1 - t0) * .22, 0), at(a + d, t0 + (t1 - t0) * .5, 0)]
            high = [q[5], q[6], q[0], q[1], q[2]]
            for u in range(4):
                m.face([low[u], low[u + 1], high[u + 1], high[u]], mat)


def lattice(m, x, z0, z1, w, y):
    """Hueco en arco con celosía."""
    h = k.Hole(x, w, z0, z1, w / 2)
    m.box(x - w / 2, x + w / 2, y - .01, y, z0, h.spring, DARK, "b")
    m.face([(x, y - .01, h.spring)] + [(a, y - .01, b) for a, b in h.curve[::-1]] if h.curve[0][0] > h.curve[-1][0] else [(x, y - .01, h.spring)] + [(a, y - .01, b) for a, b in h.curve], DARK)
    k.archivolt(m, h, y, .16, .06, False)
    if not p.Detail.far:
        for i in range(1, 4):
            m.box(x - w / 2 + w * i / 4 - .02, x - w / 2 + w * i / 4 + .02, y - .04, y - .01, z0, z1 - .15, STONE, "b")
        for i in range(1, 9):
            z = z0 + (h.spring + .2 - z0) * i / 9
            m.box(x - w / 2, x + w / 2, y - .04, y - .01, z - .02, z + .02, STONE, "b")


def round_wall(m, c, r, n, make, turn=0.0):
    for i in range(n):
        part = Mesh()
        make(part)
        m.add(part, Matrix.Translation((*c, 0)) @ Matrix.Rotation(turn + 2 * math.pi * i / n, 4, "Z") @ Matrix.Translation((0, -r, 0)))


def dome():
    m, c, seg = Mesh(), (0, 105.3), 24 if p.Detail.far else 64
    m.box(-8.8, 8.8, 100.6, 111.4, TOP - .8, 29.6, STONE, "d")
    m.lathe([(5.5, 29.4), (5.5, 29.9), (5.3, 30.05), (5.2, 30.1), (5.2, 33.7), (5.3, 33.8), (5.3, 34.0), (5.55, 34.2), (5.7, 34.35), (5.7, 34.55), (5.3, 34.7)], c, STONE, seg)
    round_wall(m, c, 5.21, 12, lambda q: lattice(q, 0, 30.7, 33.3, 1.0, 0))
    scales(m, c, 5.3, 34.65, 5.45, 13, 40, "plomo_claro")
    m.lathe([(1.0, 39.9), (1.0, 40.1), (.72, 40.2), (.68, 40.3), (.68, 41.7), (.9, 41.85), (.9, 41.98), (.6, 42.1), (.42, 42.5), (.16, 42.75), (.12, 42.95), (.2, 43.05), (.004, 43.35)], c, STONE, 16)
    round_wall(m, c, .7, 8, lambda q: q.box(-.13, .13, -.01, .0, 40.45, 41.5, DARK, "b"))
    return m


def turret():
    m = Mesh()
    m.box(-2.5, 2.5, -2.6, 2.6, TOP - .6, 29.4, STONE, "d")
    a0 = math.pi / 8
    oct_ = lambda r: [(r * math.cos(a0 + math.pi / 4 * i), r * math.sin(a0 + math.pi / 4 * i)) for i in range(8)]  # noqa: E731
    m.sweep([(.25, 29.3), (.25, 29.75), (0, 29.95), (0, 32.7), (.08, 32.8), (.08, 32.95), (.3, 33.1), (.3, 33.3), (-.2, 33.4)], oct_(1.85), STONE, closed=True)

    def face(q):
        q.box(-.4, .4, -.02, 0, 30.3, 32.3, DARK, "b")
        for i in range(1, 7):
            q.box(-.4, .4, -.05, -.02, 30.3 + 2 * i / 7 - .025, 30.3 + 2 * i / 7 + .025, STONE, "b")
        q.box(-.02, .02, -.05, -.02, 30.3, 32.3, STONE, "b")
        for s in (-1, 1):
            k.shaft(q, s * .6, 0, 29.95, 32.7, .2, .07, cap=.2)
    round_wall(m, (0, 0), 1.85 * math.cos(math.pi / 8), 8, face)
    m.lathe([(1.95, 33.35), (1.9, 33.8), (1.62, 34.5), (1.1, 35.1), (.45, 35.45), (.3, 35.5), (.3, 35.75), (.4, 35.85), (.1, 36.1), (.12, 36.25), (.004, 36.4)], (0, 0), "plomo_claro", 10 if p.Detail.far else 24)
    return m


def roofs():
    """Cuerpo trasero y lucernarios, con las alturas del LiDAR."""
    m = Mesh()
    k.body(m, OUTLINE, BASE, 28.4, WALL, LEAD, skip=(1,))
    
    def monitor(x0, x1, y0, y1, z, rise=1.8):
        m.box(x0, x1, y0, y1, 28.3, z - rise, WALL, "td")
        cx, cy, along = (x0 + x1) / 2, (y0 + y1) / 2, y1 - y0 > x1 - x0
        a, b = ((cx, y0 + rise), (cx, y1 - rise)) if along else ((x0 + rise, cy), (x1 - rise, cy))
        q = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
        v = lambda s: (*s, z - rise)  # noqa: E731
        A, B = (*a, z), (*b, z)
        faces = [(q[0], q[1], None, A), (q[1], q[2], B, A), (q[2], q[3], None, B), (q[3], q[0], A, B)] if along else [(q[0], q[1], B, A), (q[1], q[2], None, B), (q[2], q[3], A, B), (q[3], q[0], None, A)]
        for s, e, c, d in faces:
            m.face([v(s), v(e), *([c] if c else []), d], "vidrio_claro")
        if not p.Detail.far:
            for s, e, c, d in faces:
                if c is None:
                    continue
                n = max(2, round(math.dist(s, e) / 1.5))
                for i in range(n + 1):
                    t = i / n
                    lo = [s[j] + (e[j] - s[j]) * t for j in (0, 1)]
                    hi = [d[j] + (c[j] - d[j]) * t for j in (0, 1)]
                    m.tube([(*lo, z - rise + .03), (*hi, z + .03)], .035, "blanco", 3)
    for q in ((-68, -36, 111.5, 119, 30.9), (-34, -9, 111.5, 119, 30.7), (9, 34, 111.5, 122, 31.9), (36, 67, 111.5, 119, 31.9), (-67, -56.5, 126, 160, 33.4), (-54, -14, 126, 134, 30.7), (-54, -14, 137, 146, 31.4), (-54, -14, 150, 165, 30.8),
              (-11, 4.5, 124, 166, 32.5), (7, 22, 143, 166, 34.6), (24, 40, 146, 166, 33.2), (43, 57, 150, 166, 33.4), (58.5, 62, 127, 165, 34.0), (-78, -40, 176, 207, 29.9)):
        monitor(*q)
    m.lathe([(7.6, 28.3), (7.6, 35.2), (7.8, 35.4), (6.9, 36.0), (3.4, 37.9), (3.3, 38.6), (.01, 39.4)], (30.5, 138), "vidrio_claro", 8, flat=True)  # sala octogonal
    for q in (-1, 1):  # patios laterales del vestíbulo
        m.face([(q * 8.6 - .5, 113, 28.45), (q * 8.6 + .5, 113, 28.45), (q * 8.6 + .5, 122, 28.45), (q * 8.6 - .5, 122, 28.45)], DARK)
    return m


def wing():
    """Volumen del lugar del ala Sainsbury: piedra lisa, huecos bajos y pilastras de propia composición."""
    m, rng = Mesh(), random.Random(3)
    z0, neck, corn, top = 11.2, 26.2, 27.4, 28.6
    k.body(m, SAINSBURY, z0, neck, WALL, LEAD, skip=(4, 5, 6, 7))
    front = SAINSBURY[4:9]
    for i, ((ax, ay), (bx, by)) in enumerate(zip(front, front[1:])):
        length = math.hypot(bx - ax, by - ay)
        part = Mesh()
        holes = [k.Hole(length * (j + .5) / 4, 3.0, z0 + .6, 17.6) for j in range(4)] if i == 0 else [k.Hole(length / 2, length * .5, z0 + .6, 17.6)]
        k.wall(part, 0, length, z0, 18.6, 0, holes, WALL, .9, STONE, 1.6, .55, .02)
        k.wall(part, 0, length, 18.6, neck, 0, [], WALL, 0, STONE, 2.2, .55, .02)
        for h in holes:
            part.box(h.box[0], h.box[1], .8, .85, h.z0, h.box[3], "vidrio", "b")
            for j in range(1, 3):
                part.box(h.box[0] + h.w * j / 3 - .04, h.box[0] + h.w * j / 3 + .04, .72, .8, h.z0, h.box[3], "negro", "b")
        for x in ([length - 1, length - 4.6] if i == 0 else [.7, length - .7]):
            p.pilaster(part, x, 1.0, -.2, .2, 18.8, neck, 1.1)
        m.add(part, Matrix.Translation((ax, ay, 0)) @ Matrix.Rotation(math.atan2(by - ay, bx - ax), 4, "Z"))
    loop = SAINSBURY[2:] + SAINSBURY[:1]
    k.string(m, loop, 18.5, .22, .32)
    k.cornice(m, loop, neck, corn, .6, STONE, 0, False, .5)
    m.sweep([(0, corn - .05), (0, top), (-.4, top), (-.4, corn - .1)], loop, STONE, caps=False)
    m.face([(x, y, corn) for x, y in SAINSBURY], LEAD)
    m.lathe([(5.6, z0), (5.6, 26.4), (5.9, 26.6), (5.9, 27.0), (5.2, 27.2), (.01, 28.6)], (-75, 138), STONE, 28)  # rotonda de enlace
    return m


def lawn_wall():
    """Murete y verja del césped a ambos lados del pórtico."""
    m = Mesh()
    for a, b, z in ((-70, -40.5, 12.1), (-24.5, -18.5, 12.4), (18.5, 24.5, 12.7), (40.5, 70, 12.95)):
        m.box(a, b, 93.6, 94.0, z - .7, z + .45, STONE, "d")
        k.railing(m, a, b, 93.8, z + .45, .75, .18)
    return m


def build(define, put):
    at = shift(AXIS)
    define("mitad", half(), at)
    put("mitad", at @ Matrix.Diagonal((-1, 1, 1, 1)))
    define("portico", portico(), at)
    define("cupula", dome(), at)
    define("torreon", turret(), shift(AXIS - 51.7, 107.4))
    put("torreon", shift(AXIS + 51.7, 107.4))
    pole = Mesh()
    pole.lathe([(.1, 29.5), (.05, 38.5), (.1, 38.55), (.004, 38.75)], (-31.8, 104), "blanco", 8)
    define("asta", pole, at)
    define("cubiertas", roofs(), shift())
    define("ala_oeste", wing(), shift())
    define("cesped", lawn_wall(), shift())
