"""Bloque de los West Strand Improvements (John Nash y William Herbert, 1830-32), sede de Coutts desde 1904; centro rehecho por Frederick Gibberd (1974-78).

Local: metros de la cuadrícula británica con origen en ORIGIN, Y hacia el norte; Z en metros ODN. Cada fachada se compone recta, mirando a -Y,
y se coloca en su calle. Medido: planta de Overture, cornisas, torreones y cubiertas de LiDAR, y las cotas de cada planta sobre el alzado de 1979
del documento de LOM de 2022 (25,5 px por metro, contrastado con su planta y con el LiDAR). Ritmo y molduras, de sus fotografías.
Estimado: centro de William IV Street, reparto de tiendas, entrada acristalada por dentro de su línea y cubierta de vidrio del patio.
"""
import math
import random

from mathutils import Matrix, Vector

import kit
import parts as p
from mesh import Mesh
from parts import DARK, LEAD, STONE, shift
from playhouse import bend

ORIGIN = (215.0, 1570.0)
PAINT = "estuco"  # la fachada es de estuco pintado, liso y crema
BLACK, GLASS, IRON = "negro", "escaparate", "hierro"
DEEP = 11.0
BAY, END = 2.94, 4.1
# alturas sobre la cota de cada tramo: pilares, balcón, huecos, cornisa, ático y coronación
PIER, FLOOR = 4.85, 5.6
LOW, HIGH, ATTIC = (5.72, 8.6), (10.3, 12.0), (14.0, 15.1)
FRIEZE, CORNICE, TOP = 12.55, 13.9, 16.1
# centro, radio, giro del eje hacia la calle y cota de cada torreón
TOWERS = {"so": ((168.41, 1531.2), -90, 12.5), "se": ((179.31, 1531.45), -90, 12.5), "ne": ((265.95, 1607.4), 20, 12.75), "no": ((165.71, 1605.5), 135, 14.2)}
R, DRUM = 4.1, 3.4
SIDES = 7
ROOF = 32.2


def at(e, n):
    return e - ORIGIN[0], n - ORIGIN[1]


def street(a, b, along=0.0, z=0.0, stretch=1.0):
    """Coloca una pieza recta sobre la fachada que va de `a` a `b`, vista de izquierda a derecha."""
    (x0, y0), (x1, y1) = at(*a), at(*b)
    t = math.atan2(y1 - y0, x1 - x0)
    return Matrix.Translation((x0 + math.cos(t) * along, y0 + math.sin(t) * along, z)) @ Matrix.Rotation(t, 4, "Z") @ Matrix.Scale(stretch, 4, (1, 0, 0))


def rail(m, w, y, z, x0=0.0):
    """Baranda de fundición: roleos encadenados entre dos pletinas."""
    top = z + .82
    for lo, hi, t in ((top - .04, top, .03), (z + .08, z + .11, .02), (top - .17, top - .15, .015)):
        m.box(x0, x0 + w, y - t, y + t, lo, hi, IRON, "lr")
    n = max(1, round(w / (.5 if p.Detail.far else .25)))
    for i in range(n):
        c, s = x0 + w * (i + .5) / n, 1 if i % 2 else -1
        if p.Detail.far:
            m.box(c - .03, c + .03, y - .01, y + .01, z + .1, top, IRON, "lrtdb")
            continue
        curl = [(-.09, .16), (-.04, .11), (.05, .15), (.07, .27), (0, .37), (-.07, .47), (-.05, .59), (.04, .63), (.09, .58)]
        for (a, b), (d, e) in zip(curl, curl[1:]):
            m.face([(c + s * a, y, z + b - .017), (c + s * d, y, z + e - .017), (c + s * d, y, z + e + .017), (c + s * a, y, z + b + .017)], IRON)
        m.box(c + w / n / 2 - .012, c + w / n / 2 + .012, y - .012, y + .012, z + .1, top - .15, IRON, "td")
        m.face([(c, y, top - .165), (c + .045, y, top - .1), (c, y, top - .035), (c - .045, y, top - .1)], IRON)


def balcony(m, w, out=.7, x0=0.0):
    """Cornisa de la planta baja, que es el vuelo del balcón corrido, y su baranda."""
    m.sweep([(-.6, PIER), (.1, PIER), (.1, PIER + .14), (.16, PIER + .2), (.16, PIER + .34), (.42, PIER + .48), (out - .06, PIER + .54), (out, PIER + .6), (out, FLOOR - .03), (0, FLOOR)], [(x0, 0), (x0 + w, 0)], STONE, caps=False)
    rail(m, w, -out + .07, FLOOR, x0)


def shop(m, w, rng, kind):
    """Local de 1978 tras los pilares: escaparate con rótulo liso, o persiana y puertas de servicio."""
    back, head = .75, PIER - .75
    m.face([(0, back, head), (w, back, head), (w, back, PIER), (0, back, PIER)], DARK)
    m.face([(0, 0, PIER), (0, back, PIER), (w, back, PIER), (w, 0, PIER)], STONE)
    if kind == "persiana":
        m.face([(0, back, -2), (w, back, -2), (w, back, head), (0, back, head)], DARK)
        if not p.Detail.far:
            for i in range(9):
                m.box(.3, w - .3, back - .05, back, head - .2 - i * .32, head - .08 - i * .32, DARK, "blr")
        return
    m.face([(0, back - .04, -2), (w, back - .04, -2), (w, back - .04, .4), (0, back - .04, .4)], DARK)
    # luna, y detrás la tienda: fondo claro, que de noche se enciende, y expositores
    deep, a, b = back + 1.9, .3, w - .3
    m.face([(a, back, .4), (b, back, .4), (b, back, head), (a, back, head)], "vidrio")
    m.face([(a, deep, .4), (b, deep, .4), (b, deep, head), (a, deep, head)], "estor")
    for q in ([(a, back, .4), (b, back, .4), (b, deep, .4), (a, deep, .4)], [(a, back, head), (a, deep, head), (b, deep, head), (b, back, head)],
              [(a, back, .4), (a, deep, .4), (a, deep, head), (a, back, head)], [(b, back, .4), (b, back, head), (b, deep, head), (b, deep, .4)]):
        m.face(q, "madera")
    if p.Detail.far:
        return
    for x in (.32, w * .36, w * .64, w - .32):
        m.box(x - .035, x + .035, back - .07, back, .3, head, BLACK, "btd")
    m.box(.3, w - .3, back - .07, back, 2.55, 2.62, BLACK, "blr")
    for i in range(round(w / .8)):
        x = .75 + (w - 1.5) * i / max(1, round(w / .8) - 1) + rng.uniform(-.08, .08)
        h, d = rng.choice((.5, .8, 1.25, 1.7)), rng.uniform(.5, 1.3)
        m.box(x - .24, x + .24, back + d, back + d + .4, .4, .4 + h, rng.choice(("blanco", "madera", "gris")), "bd")
        if h < 1:
            m.box(x - .14, x + .14, back + d + .08, back + d + .32, .4 + h, .75 + h, rng.choice(("panel_rojo", "panel_azul", "blanco", "panel_amarillo")), "bd")


def pier(m, x, half=.42):
    m.box(x - half, x + half, -.06, .8, -2, .5, BLACK, "bdt")
    m.box(x - half + .04, x + half - .04, -.02, .8, .5, PIER - .22, STONE, "bdt")
    m.sweep([(0, PIER - .26), (.05, PIER - .2), (.05, PIER)], [(x - half + .04, .8), (x - half + .04, -.02), (x + half - .04, -.02), (x + half - .04, .8)], STONE, caps=False)


def ground(kind):
    """Dos vanos de planta baja, entre pilares."""
    m, rng = Mesh(), random.Random(len(kind))
    shop(m, 2 * BAY, rng, kind)
    pier(m, 0)
    return m


def sash(m, h, y, rng, rows):
    kit.light(m, h, y + .12, rng, 3 if h.w > .85 else 2, rows, BLACK)


def floors(m, w, rng, cornice=True):
    """Tres plantas de un vano corriente, con sus molduras."""
    c = w / 2
    a, b, d = kit.Hole(c, 1.12, *LOW), kit.Hole(c, 1.0, *HIGH), kit.Hole(c, .94, *ATTIC)
    kit.wall(m, 0, w, FLOOR - .05, FRIEZE, 0, [a, b], STONE, .26, STONE)
    kit.wall(m, 0, w, CORNICE - .02, TOP - .5, .05, [d], STONE, .26, STONE)
    for h, rows in ((a, 5), (b, 4), (d, 3)):
        sash(m, h, 0, rng, rows)
    for h, y in ((a, 0), (b, 0), (d, .05)):
        kit.architrave(m, h, y, .13, .05, sill=h is not a)
    kit.hood(m, c, 1.72, LOW[1] + .3, 0, .24, False)
    line = [(0, 0), (w, 0)]
    m.sweep([(0, FRIEZE - .02), (.05, FRIEZE), (.05, FRIEZE + .1), (0, FRIEZE + .12), (0, 13.1), (.08, 13.15), (.08, 13.24), (.3, 13.4), (.34, 13.55), (.5, 13.62), (.5, 13.76), (.56, CORNICE - .04), (.56, CORNICE), (-.05, CORNICE + .05)], line, STONE, caps=False)
    if not p.Detail.far:
        n = round(w / .24)
        for i in range(n):
            x = w * (i + .5) / n
            m.box(x - .06, x + .06, -.22, -.05, 13.24, 13.4, STONE, "bt")
    crown(m, line)


def crown(m, line):
    m.sweep([(-.05, TOP - .52), (.04, TOP - .48), (.04, TOP - .38), (.2, TOP - .22), (.24, TOP - .06), (.24, TOP), (-.35, TOP), (-.35, TOP - .55)], line, STONE, caps=False)


def bay():
    m = Mesh()
    floors(m, BAY, random.Random(5))
    balcony(m, BAY)
    return m


def order(m, xs, z0, z1, width=.62, y=0.0, cap=.75):
    for x in xs:
        if p.Detail.far:
            kit.shaft(m, x, y, z0, z1, width, .16, STONE, cap * .8)
        else:
            p.pilaster(m, x, width, y - .16, .16, z0, z1, cap)


def rosettes(m, xs, z, y=0.0):
    if not p.Detail.far:
        for x in xs:
            kit.rosette(m, x, z, y - .05, .13)


def end():
    """Testero de cada ala, junto al torreón: un hueco entre pilastras corintias, algo adelantado."""
    m, rng = Mesh(), random.Random(3)
    part = Mesh()
    floors(part, END, rng)
    balcony(part, END)
    order(part, (.42, END - .42), FLOOR, FRIEZE)
    rosettes(part, [END * (i + .5) / 6 for i in range(6)], 12.88)
    shop(part, END, rng, "vidrio")
    for x in (.4, END - .4):
        pier(part, x)
    part.box(.2, END - .2, .1, .7, TOP - .02, TOP + .5, STONE, "d")
    for x in (0, END):  # cantos del resalte
        part.face([(x, 0, -2), (x, .5, -2), (x, .5, TOP - .1), (x, 0, TOP - .1)], STONE)
    m.add(part, shift(0, -.28))
    return m


def centre():
    """Centro de Adelaide Street: tres vanos con arcos en el principal, pilastras gigantes pareadas y pórtico dórico."""
    m, rng = Mesh(), random.Random(8)
    w, gap = 14.6, 4.6
    xs = [w / 2 + (i - 1) * gap for i in range(3)]
    a = [kit.Hole(x, 1.25, FLOOR + .12, 8.55, .62) for x in xs]
    b = [kit.Hole(x, 1.05, 10.45, 12.05) for x in xs]
    d = [kit.Hole(x, .98, *ATTIC) for x in xs]
    kit.wall(m, 0, w, FLOOR - .05, FRIEZE, 0, [*a, *b], STONE, .28, STONE)
    kit.wall(m, 0, w, CORNICE - .02, TOP - .5, .05, d, STONE, .26, STONE)
    for h in a:
        sash(m, h, 0, rng, 4)
        kit.archivolt(m, h, 0, .26, .1)
    for h in b:
        sash(m, h, 0, rng, 4)
        kit.architrave(m, h, 0, .13, .05)
    for h in d:
        sash(m, h, .05, rng, 3)
        kit.architrave(m, h, .05, .13, .05)
    pairs = [x + s for x in (.75, *(xs[0] + gap / 2, xs[1] + gap / 2), w - .75) for s in (-.42, .42)]
    order(m, pairs, FLOOR, FRIEZE, .58)
    kit.cornice(m, [(0, .3), (0, 0), (w, 0), (w, .3)], FRIEZE, CORNICE, .56, STONE, 0, True, .45)
    crown(m, [(0, 0), (w, 0)])
    m.box(1.2, w - 1.2, .15, 1.2, TOP - .02, TOP + .95, STONE, "d")
    for x in (0, w):
        m.face([(x, 0, -2), (x, .5, -2), (x, .5, TOP - .1), (x, 0, TOP - .1)], STONE)
    # planta baja: huecos rectos tras columnas dóricas griegas pareadas
    lo = [kit.Hole(x, 1.5, -2, 3.7) for x in xs]
    kit.wall(m, 0, w, -2, PIER, .75, lo, STONE, .3, STONE)
    for i, h in enumerate(lo):
        m.face([(h.box[0], 1.05, -2), (h.box[1], 1.05, -2), (h.box[1], 1.05, 3.7), (h.box[0], 1.05, 3.7)], BLACK if i == 1 else GLASS)
        kit.architrave(m, kit.Hole(h.x, 1.5, .4, 3.7), .75, .16, .06, sill=False)
    m.face([(0, 0, PIER), (0, .75, PIER), (w, .75, PIER), (w, 0, PIER)], STONE)
    for x in pairs:
        m.lathe([(.36, -2), (.36, .35), (.34, .4), (.28, 4.1), (.3, 4.15), (.42, 4.42), (.42, 4.46)], (x, .3), STONE, 8 if p.Detail.far else 16)
        m.box(x - .44, x + .44, -.12, .72, 4.46, PIER, STONE, "b")
    balcony(m, w)
    return m


def flank():
    """Vano de enlace de William IV Street, a los lados del centro, con el paso de vehículos."""
    m, rng = Mesh(), random.Random(12)
    floors(m, 4.25, rng)
    balcony(m, 4.25)
    shop(m, 4.25, rng, "persiana")
    pier(m, 0)
    return m


def ring(radius):
    """Circunferencia como planta: avanza en sentido antihorario y el exterior queda fuera."""
    def on(s):
        t = s / radius
        return radius * math.cos(t), radius * math.sin(t), -math.sin(t), math.cos(t)
    return on


def curved(flat, radius):
    """Pieza de un lado del torreón, centrada en el eje X positivo."""
    return bend(flat, -math.pi * radius / SIDES, ring(radius), .9 if p.Detail.far else .46)


def tower_side():
    """Un séptimo del torreón: escaparate, principal, segundo y balaustrada."""
    m, rng = Mesh(), random.Random(21)
    w = 2 * math.pi * R / SIDES
    c = w / 2
    shop(m, w, rng, "vidrio")
    pier(m, 0)
    balcony(m, w)
    a, b = kit.Hole(c, 1.2, *LOW), kit.Hole(c, 1.05, *HIGH)
    kit.wall(m, 0, w, FLOOR - .05, FRIEZE, 0, [a, b], STONE, .26, STONE, .7)
    for h, rows in ((a, 5), (b, 4)):
        sash(m, h, 0, rng, rows)
        kit.architrave(m, h, 0, .15, .05, sill=h is b)
    kit.hood(m, c, 1.85, LOW[1] + .3, 0, .24, False)
    order(m, (0,), FLOOR, FRIEZE, .6)
    kit.cornice(m, [(0, 0), (w, 0)], FRIEZE, CORNICE, .72, STONE, 0, True, .5)
    rosettes(m, (w * .2, w * .5, w * .8), 13.05)
    kit.balustrade(m, (0, w), .1, CORNICE, 1.05, [0], .3)
    m.face([(0, .3, CORNICE + .02), (0, 0, CORNICE + .02), (w, 0, CORNICE + .02), (w, .3, CORNICE + .02)], LEAD)
    return m


def drum_side():
    """Un séptimo del cuerpo alto."""
    m, rng = Mesh(), random.Random(22)
    w = 2 * math.pi * DRUM / SIDES
    c, z0, z1 = w / 2, CORNICE, 19.1
    h = kit.Hole(c, 1.0, 16.1, 18.0)
    kit.wall(m, 0, w, z0, z1, 0, [h], STONE, .24, STONE, .7)
    sash(m, h, 0, rng, 4)
    kit.architrave(m, h, 0, .13, .05)
    kit.string(m, [(0, 0), (w, 0)], 15.55, .06, .14)
    kit.shaft(m, 0, 0, 15.7, z1 - .1, .46, .1, STONE, .3)
    m.sweep([(.1, z1 - .12), (.1, z1 + .1), (.04, z1 + .12), (.04, z1 + .5), (.16, z1 + .56), (.42, z1 + .72), (.46, z1 + .9), (.4, z1 + .94), (0, z1 + 1.0)], [(0, 0), (w, 0)], STONE, caps=False)
    return m


def cap():
    """Cúpula rebajada de plomo con costillas y su remate de acanto."""
    m = Mesh()
    base, n = 20.08, 14 if p.Detail.far else 42
    line = [(DRUM + .12, base), (2.7, base + .42), (1.7, base + .8), (.75, base + 1.0)]
    m.lathe(line, (0, 0), LEAD, n)
    if not p.Detail.far:
        for i in range(14):
            t = 2 * math.pi * i / 14
            m.tube([(r * math.cos(t), r * math.sin(t), z + .02) for r, z in line], .045, LEAD, 4)
    z = base + .95
    m.lathe([(.78, z), (.78, z + .12), (.52, z + .22), (.5, z + .9), (.68, z + 1.05), (.74, z + 1.12), (.74, z + 1.22), (.4, z + 1.34), (.02, z + 1.4)], (0, 0), STONE, 10 if p.Detail.far else 24)
    if not p.Detail.far:
        for i in range(10):
            t = 2 * math.pi * i / 10
            m.tube([(r * math.cos(t), r * math.sin(t), h) for r, h in ((.5, z + .25), (.56, z + .6), (.7, z + .92), (.8, z + .9))], .07, STONE, 5)
    m.lathe([(DRUM + .2, 13.98), (0, 13.98)], (0, 0), LEAD, n)
    return m


def link():
    """Paño entre los dos torreones del Strand, con el ático de tres arquillos."""
    m, rng = Mesh(), random.Random(31)
    w = 5.6
    c = w / 2
    a, b = kit.Hole(c, 1.2, *LOW), kit.Hole(c, 1.05, *HIGH)
    kit.wall(m, 0, w, FLOOR - .05, FRIEZE, 0, [a, b], STONE, .26, STONE)
    for h, rows in ((a, 5), (b, 4)):
        sash(m, h, 0, rng, rows)
        kit.architrave(m, h, 0, .15, .05, sill=h is b)
    kit.hood(m, c, 1.85, LOW[1] + .3, 0, .24, False)
    order(m, (c - 1.25, c + 1.25), FLOOR, FRIEZE, .5)
    kit.cornice(m, [(0, 0), (w, 0)], FRIEZE, CORNICE, .6, STONE, 0, True, .5)
    rosettes(m, (c - .7, c, c + .7), 13.05)
    kit.balustrade(m, (.6, w - .6), .1, CORNICE, 1.05, [], .3)
    small = [kit.Hole(c + d, .5, 16.2, 17.1, .25) for d in (-1.25, 0, 1.25)]
    kit.wall(m, -1, w + 1, CORNICE, 18.4, 1.5, small, STONE, .2, STONE)
    for i, h in enumerate(small):
        if i == 1:
            m.face([(x, 1.62, z) for x, z in [(h.box[0], h.z0), (h.box[1], h.z0), *h.curve[::-1]]], STONE)
        else:
            kit.light(m, h, 1.6, rng, 1, 3, BLACK)
        kit.archivolt(m, h, 1.5, .1, .05, key=False)
    m.sweep([(0, 18.2), (.12, 18.3), (.12, 18.45), (-.3, 18.45)], [(-1, 1.5), (w + 1, 1.5)], STONE, caps=False)
    m.face([(0, 0, CORNICE), (w, 0, CORNICE), (w, 1.5, CORNICE), (0, 1.5, CORNICE)], LEAD)
    m.face([(-1, 1.5, 18.42), (w + 1, 1.5, 18.42), (w + 1, 6, 18.42), (-1, 6, 18.42)], LEAD)
    shop(m, w, rng, "persiana")
    balcony(m, w)
    return m


def entrance():
    """Frente acristalado de Coutts, retranqueado entre las dos mitades del Strand."""
    m = Mesh()
    w, eave, z0 = 25.4, 26.6, DEEP
    y1, top = 2.6, ROOF + .1
    m.face([(0, 0, z0), (w, 0, z0), (w, 0, eave), (0, 0, eave)], "vidrio")
    m.face([(0, 0, eave), (w, 0, eave), (w, y1, top), (0, y1, top)], "vidrio")
    n = 6 if p.Detail.far else 17
    for i in range(n + 1):
        x = w * i / n
        m.box(x - .05, x + .05, -.14, 0, z0, eave, "aluminio", "bdt")
        m.tube([(x, -.05, eave), (x, y1 - .05, top)], .06, "aluminio", 4)
    for z in (16.9, 20.6, 24.2, eave):
        m.box(0, w, -.1, 0, z - .06, z + .06, "aluminio", "blr")
    if not p.Detail.far:
        for z in (15.0, 18.8, 22.4):
            m.box(0, w, -.05, 0, z - .025, z + .025, "aluminio", "blr")
        for k in (1, 2):
            m.box(0, w, y1 * k / 3 - .05, y1 * k / 3, eave + (top - eave) * k / 3 - .02, eave + (top - eave) * k / 3 + .06, "aluminio", "blr")
    # vestíbulo ovalado con dos puertas giratorias, como en la planta
    c, half, r = 6.9, 1.75, 1.15
    oval = [(c - half - r * math.sin(t), -r * math.cos(t)) for t in [math.pi * k / 8 for k in range(8, -1, -1)]] + [(c + half + r * math.sin(t), -r * math.cos(t)) for t in [math.pi * k / 8 for k in range(9)]]
    for (a, b), (d, e) in zip(oval, oval[1:]):
        m.face([(a, b, z0), (d, e, z0), (d, e, 15.5), (a, b, 15.5)], "vidrio")
    m.sweep([(0, 15.5), (.08, 15.5), (.08, 15.95), (0, 15.95)], oval, "aluminio", caps=False)
    m.face([(a, b, 15.95) for a, b in oval], "aluminio")
    return m


def inset(points, d):
    """Polígono convexo antihorario metido `d` metros."""
    out = []
    n = len(points)
    for i in range(n):
        (ax, ay), (bx, by), (cx, cy) = points[i - 1], points[i], points[(i + 1) % n]
        l1, l2 = math.dist((ax, ay), (bx, by)), math.dist((bx, by), (cx, cy))
        n1, n2 = (-(by - ay) / l1, (bx - ax) / l1), (-(cy - by) / l2, (cx - bx) / l2)
        k = d / (1 + n1[0] * n2[0] + n1[1] * n2[1])
        out.append((bx + (n1[0] + n2[0]) * k, by + (n1[1] + n2[1]) * k))
    return out


def frustum(m, points, d0, z0, d1, z1, mat, skip=()):
    lo, hi = inset(points, d0), inset(points, d1)
    for i in range(len(points)):
        j = (i + 1) % len(points)
        if i not in skip:
            m.face([(*lo[i], z0), (*lo[j], z0), (*hi[j], z1), (*hi[i], z1)], mat)
    return hi


PLAN = [at(164.8, 1534.4), at(184.0, 1531.2), at(265.2, 1601.7), at(262.4, 1609.9), at(163.0, 1609.1)]


def roofs():
    """Faldón de plomo tras el pretil, terraza, y el patio cubierto de vidrio del centro."""
    m = Mesh()
    frustum(m, PLAN, .3, 28.0, 2.0, 28.0, LEAD, (1,))
    # el faldón de la calle Strand se corta en la entrada acristalada
    hi = frustum(m, PLAN, 2.0, 28.0, 4.7, ROOF, LEAD, (1,))
    lo = inset(PLAN, 2.0)
    base = inset(PLAN, .3)
    run = lambda q, k: tuple(u + (v - u) * k for u, v in zip(q[1], q[2]))  # noqa: E731
    for a, b in ((0, .378), (.622, 1)):
        for q0, z0, q1, z1 in ((base, 28.0, lo, 28.0), (lo, 28.0, hi, ROOF)):
            m.face([(*run(q0, a), z0), (*run(q0, b), z0), (*run(q1, b), z1), (*run(q1, a), z1)], LEAD)
    m.face([(*q, ROOF) for q in hi], LEAD)
    mid = [at(174, 1552), at(186, 1547), at(219, 1578), at(222, 1597), at(173, 1600)]
    m.face([(*q, 33.1) for q in mid], LEAD)
    for a, b in zip(mid, mid[1:] + mid[:1]):
        m.face([(*a, ROOF - .1), (*b, ROOF - .1), (*b, 33.1), (*a, 33.1)], "panel_gris")
    # vidrio escalonado sobre el patio
    court = [at(178, 1559), at(186, 1556), at(215, 1583), at(214, 1592), at(179, 1593)]
    for d0, z0, d1, z1 in ((0, 33.1, 0, 33.7), (0, 33.7, 3.2, 34.9), (3.2, 34.9, 3.2, 35.5), (3.2, 35.5, 6.4, 36.5)):
        ring_ = frustum(m, court, d0, z0, d1, z1, "vidrio_claro")
        if p.Detail.far:
            continue
        a, b = inset(court, d0), inset(court, d1)
        for i in range(5):
            j = (i + 1) % 5
            n = max(2, round(math.dist(a[i], a[j]) / 2.2))
            for k in range(n):
                u, v = [tuple(s + (t - s) * k / n for s, t in zip(q[i], q[j])) for q in (a, b)]
                m.tube([(*u, z0 + .03), (*v, z1 + .03)], .05, "aluminio", 4)
            m.tube([(*a[i], z0 + .03), (*a[j], z0 + .03)], .06, "aluminio", 4)
    m.face([(*q, 36.5) for q in ring_], "vidrio_claro")
    for x, y, a, b, h in ((221, 1583, 4.2, 3.6, 36.3), (176.5, 1545, 3, 2.2, 34.0), (246, 1597, 3.4, 1.8, 33.6), (229, 1602, 5, 1.6, 33.4)):
        x, y = at(x, y)
        m.box(x - a, x + a, y - b, y + b, ROOF - .1, h, "panel_gris", "d")
    return m


STRAND = ((184.4, 1531.0), (215.4, 1557.6)), ((234.4, 1574.6), (265.5, 1602.0))
WILLIAM = (261.4, 1609.95), (169.8, 1609.1)
ADELAIDE = (162.95, 1601.7), (164.55, 1534.3)


def build(define, put):
    made = set()

    def paint(m):
        m.names = [PAINT if n == STONE else n for n in m.names]
        return m

    def lay(name, make, matrix):
        if name in made:
            put(name, matrix)
        else:
            made.add(name)
            define(name, paint(make()), matrix)

    walls = Mesh()

    def run(line, start, stop, count, z, first=0):
        """Tramo de `count` vanos corrientes entre dos distancias."""
        k = (stop - start) / count
        middle = lambda n: sorted(range(n), key=lambda i: abs(i - n // 2))  # noqa: E731 — la sombra se calcula en el primero: que no toque el testero
        for i in middle(count):
            lay("vano", bay, street(*line, start + i * k, z, k / BAY))
        for i in (2 * j for j in middle((count + 1) // 2)):
            kind = "persiana" if (i // 2 + first) % 4 == 2 else "vidrio"
            # un número impar de vanos acaba en medio local
            half = .5 if i == count - 1 else 1
            lay(f"local_{kind}", lambda kind=kind: ground(kind), street(*line, start + i * k, z, k / BAY * half))
        shut(line, stop, z)

    def shut(line, s, z):
        """Pilar que cierra un tramo."""
        m = Mesh()
        pier(m, 0)
        walls.add(m, street(*line, s, z))

    def side(line, s, z0, z1, depth):
        """Testero liso hacia dentro."""
        q = street(*line, s)
        walls.face([tuple(q @ Vector(c)) for c in ((0, 0, z0), (0, depth, z0), (0, depth, z1), (0, 0, z1))], STONE)

    # Strand: dos mitades de un testero y doce vanos
    for (a, b), z, flip in ((STRAND[0], 12.5, False), (STRAND[1], 12.7, True)):
        length = math.dist(a, b)
        if flip:
            lay("testero", end, street(a, b, length - END, z))
            run((a, b), 0, length - END, 12, z, 1)
            side((a, b), 0, DEEP, z + TOP, 6.5)
        else:
            lay("testero", end, street(a, b, 0, z))
            run((a, b), END, length, 12, z)
            side((a, b), length, DEEP, z + TOP, 6.5)
    lay("entrada", entrance, street((215.4, 1557.6), (234.4, 1574.6), 0) @ Matrix.Translation((0, 3.5, 0)))
    # William IV Street: de este a oeste
    length = math.dist(*WILLIAM)
    lay("testero", end, street(*WILLIAM, 0, 12.8))
    run(WILLIAM, END, 36.2, 11, 12.8, 2)
    lay("enlace", flank, street(*WILLIAM, 36.2, 12.85))
    lay("centro", centre, street(*WILLIAM, 40.45, 12.95) @ Matrix.Translation((0, -.3, 0)))
    lay("enlace", flank, street(*WILLIAM, 55.05, 12.85))
    run(WILLIAM, 59.3, length - END, 10, 13.5, 1)
    lay("testero", end, street(*WILLIAM, length - END, 13.5))
    # Adelaide Street: de norte a sur
    length = math.dist(*ADELAIDE)
    lay("testero", end, street(*ADELAIDE, 0, 13.8))
    run(ADELAIDE, END, 25.3, 7, 13.8, 3)
    lay("centro", centre, street(*ADELAIDE, 25.3, 13.35) @ Matrix.Translation((0, -.3, 0)))
    run(ADELAIDE, 39.9, length - END, 8, 12.7, 1)
    lay("testero", end, street(*ADELAIDE, length - END, 12.7))
    # torreones
    for name, (centre_, turn, z) in TOWERS.items():
        x, y = at(*centre_)
        base = Matrix.Translation((x, y, z))
        for step in sorted(range(-(SIDES // 2), SIDES // 2 + 1), key=abs):
            q = base @ Matrix.Rotation(math.radians(turn + 360 * step / SIDES), 4, "Z")
            if abs(step) < 3:
                lay("torreon", lambda: curved(tower_side(), R), q)
            lay("tambor", lambda: curved(drum_side(), DRUM), q)
        lay("cupula", cap, base)
        walls.lathe([(R - .3, z + PIER), (R - .3, z + CORNICE + .05), (0, z + CORNICE + .05)], (x, y), STONE, 14)
    lay("paño", link, street((171.05, 1530.0), (176.65, 1530.0), 0, 12.5))
    define("muros", paint(walls), shift())
    define("cubiertas", roofs(), shift())
