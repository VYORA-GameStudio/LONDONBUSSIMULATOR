"""Charing Cross Hotel (E. M. Barry, 1863-65), con las dos plantas altas rehechas hacia 1953.

Marco de la estación: X de Villiers Street (0) a Hungerford Lane (69,8); Y del Strand (0) al río; Z en metros ODN.
Medido en el LiDAR: fondo de las alas, terraza (19,4), cornisa alta (41) y pabellones (45). De una fotografía de los años sesenta
consultada: ritmo de trece vanos entre pabellones, orden de plantas, bandas de ladrillo y piedra, y pórtico con mirador.
Paso cubierto al anexo de 1878, al otro lado de Villiers Street. Estimado: fachadas a Villiers Street y a Hungerford Lane, planta baja actual y el pórtico de Villiers Street, tomado del otro.
"""
import math
import random

from mathutils import Matrix

import kit
import parts as p
from mesh import Mesh
from parts import DARK, LEAD, RUSTIC, STONE, WALL, shift

BRICK, STUCCO, SHOP = "ladrillo_gris", "estuco", "escaparate"
WIDTH, FRONT, PAV = 69.8, 2.5, 12.4
BAY = (WIDTH - 2 * PAV) / 13
GROUND, TERRACE = 12.75, 19.4
DEEP = 7.0  # la calle baja hacia el río: los muros llegan hasta aquí
CORNICE, TOP, HIGH = 35.9, 41.0, 45.0
SIDE = 62.0  # fondo del ala de Villiers Street


def pilasters(m, xs, z0, z1, y, width=.26, proj=.14):
    for x in xs:
        kit.shaft(m, x, y, z0, z1, width, proj, STONE, .3)


def upper(m, x0, x1, groups, rng, y=0.0):
    """Las cuatro plantas de ladrillo y las dos de estuco. `groups` son [(centro, huecos por planta)]."""
    dual = [(c + d, .62 if n == 1 else .92) for c, n in groups for d in ((-.48, .48) if n == 1 else [(i - (n - 1) / 2) * 1.62 for i in range(n)])]
    single = [c + (i - (n - 1) / 2) * 1.75 for c, n in groups for i in range(n)]
    # principal: arcos entre pilastras
    holes = [kit.Hole(x, 1.15, 20.1, 22.55, .575) for x in single]
    kit.wall(m, x0, x1, TERRACE - .3, 24.3, y, holes, BRICK, .32, STONE)
    for h in holes:
        kit.light(m, h, y + .22, rng, 2, 3)
        kit.archivolt(m, h, y, .17, .07)
        kit.hood(m, h.x, 1.75, 23.55, y, .2, False)
    pilasters(m, [x + s * .86 for x in single for s in (-1, 1)], TERRACE, 23.6, y, .2)
    # entresuelo: huecos bajos pareados
    for lo, hi, z0, z1, cap in ((25.15, 26.7, 24.3, 27.45, False), (28.25, 30.7, 27.45, 31.75, True), (32.45, 34.15, 31.75, 34.7, False)):
        holes = [kit.Hole(x, hw, lo, hi) for x, hw in dual]
        kit.wall(m, x0, x1, z0, z1, y, holes, BRICK, .3, STONE)
        for h in holes:
            kit.light(m, h, y + .2, rng, 1, 2 if hi - lo < 2 else 3)
            if not p.Detail.far:
                kit.architrave(m, h, y, .1, .05, sill=False)
        for c, n in groups:
            half = 1.02 if n == 1 else (n - 1) * .81 + .52
            m.box(c - half, c + half, y - .16, y + .05, lo - .16, lo, STONE, "b")
            pilasters(m, [c - half + .04, c, c + half - .04] if n == 1 else [c - half + (2 * half) * i / n for i in range(n + 1)], lo, hi + .22, y, .16, .1)
            m.box(c - half - .06, c + half + .06, y - .12, y, hi + .2, hi + .36, STONE, "b")
            if cap:
                kit.hood(m, c, 2 * half + .3, hi + .36, y, .26)
    path = [(x0, y), (x1, y)]
    for z in (24.2, 27.3, 31.6):  # fajas de piedra entre plantas
        kit.string(m, path, z, .16, .34)
        m.box(x0, x1, y - .05, y, z - .5, z, STONE, "bt")
    if not p.Detail.far:  # hiladas de piedra en el ladrillo
        for z in (29.1, 33.2):
            free = sorted([x0, x1, *(v for c, n in groups for v in (c - (1.1 if n == 1 else n * .81 + .3), c + (1.1 if n == 1 else n * .81 + .3)))])
            for a, b in zip(free[::2], free[1::2]):
                if b - a > .12:
                    m.box(a, b, y - .02, y, z, z + .22, STONE, "b")
    kit.cornice(m, path, 34.6, CORNICE, .72, STONE, .58, True, .42)
    # plantas de 1953: estuco liso
    for z0, z1, lo, hi in ((CORNICE, 38.35, 36.5, 37.95), (38.35, TOP, 38.95, 40.2)):
        holes = [kit.Hole(x, .95, lo, hi) for c, n in groups for x in ([c] if n == 1 else [c + (i - (n - 1) / 2) * 1.75 for i in range(n)])]
        kit.wall(m, x0, x1, z0, z1, y + .3, holes, STUCCO, .22, STUCCO, 2)
        for h in holes:
            kit.light(m, h, y + .46, rng, 2, 2)
            m.box(h.box[0] - .08, h.box[1] + .08, y + .22, y + .32, lo - .09, lo, STUCCO, "b")
        kit.string(m, [(x0, y + .3), (x1, y + .3)], z1 - .2, .12, .24, STUCCO)
    m.face([(x0, y + .3, TOP + .02), (x1, y + .3, TOP + .02), (x1, y + .6, TOP + .02), (x0, y + .6, TOP + .02)], LEAD)


def bay(seed, base=DEEP, arcade=True):
    """Vano corriente. Con `arcade`, la planta baja sale 2,5 m bajo la terraza; sin él, tiendas a paño."""
    m, rng = Mesh(), random.Random(seed)
    y = -FRONT if arcade else 0.0
    hole = kit.Hole(BAY / 2, 2.3, base if not arcade else GROUND, 16.4, .95, True)
    kit.wall(m, 0, BAY, base if not arcade else GROUND, 18.3, y, [hole], RUSTIC, .55, STONE, 1.6, .5)
    if arcade:
        m.box(0, BAY, y, y + .55, base, GROUND, STONE, "bdlr")
    kit.archivolt(m, hole, y, .22, .08)
    g = y + .5
    a, b = hole.box[:2]
    m.face([(x, g, z) for x, z in [(a, hole.z0), (b, hole.z0), *reversed(hole.curve)]], SHOP)
    if not p.Detail.far:
        for x in (a + .04, a + .75, BAY / 2 + .4, b - .04):
            m.box(x - .04, x + .04, g - .08, g, hole.z0, 16.4, "marco", "btd")
        for z in (15.4, 16.4):
            m.box(a, b, g - .09, g, z - .05, z + .05, "marco", "blr")
    m.sweep([(0, 18.3), (.08, 18.4), (.08, 18.7), (.2, 18.8), (.34, 18.95), (.34, 19.15), (-.4, 19.2)], [(0, y), (BAY, y)], STONE, caps=False)
    if arcade:
        m.face([(0, y, 19.18), (BAY, y, 19.18), (BAY, 0, 19.18), (0, 0, 19.18)], LEAD)
        kit.balustrade(m, (0, BAY), y + .1, 19.15, 1.05, pitch=.3)
    upper(m, 0, BAY, [(BAY / 2, 1)], rng)
    return m


def pavilion(seed, base=DEEP, plain=False):
    """Pabellón de esquina: tres huecos agrupados, cadenas de piedra y ático retranqueado."""
    m, rng = Mesh(), random.Random(seed)
    c = PAV / 2
    if plain:
        holes = [kit.Hole(c + 3.7 * i, 2.3, base, 16.4, .95) for i in (-1, 0, 1)]
        kit.wall(m, 0, PAV, base, 18.3, 0, holes, RUSTIC, .55, STONE, 1.6, .5)
        for h in holes:
            kit.archivolt(m, h, 0, .22, .08)
            m.face([(x, .5, z) for x, z in [(h.box[0], h.z0), (h.box[1], h.z0), *reversed(h.curve)]], SHOP)
        m.sweep([(0, 18.3), (.08, 18.4), (.08, 18.7), (.34, 18.95), (.34, 19.15), (0, 19.2)], [(0, 0), (PAV, 0)], STONE, caps=False)
    else:
        m.wall(0, PAV, base, TERRACE, 0, [], WALL, 2)
    upper(m, 0, PAV, [(c, 3)], rng)
    for x, s in ((0, -1), (PAV, 1)):
        for z0, z1 in ((TERRACE, 24.2), (24.6, 27.2), (27.7, 31.5), (32, 34.5)):
            kit.quoins(m, x, s, z0, z1, 0, STONE, .42, .06, (.7, 1.05))
    # ático de los pabellones
    a, b, y = 1.2, PAV - 1.2, 1.5
    holes = [kit.Hole(c + 1.75 * i, .95, 42.1, 43.6) for i in (-1, 0, 1)]
    kit.wall(m, a, b, TOP, HIGH - .3, y, holes, STUCCO, .22, STUCCO, 2)
    for h in holes:
        kit.light(m, h, y + .16, rng, 2, 2)
    kit.string(m, [(a, y + 5), (a, y), (b, y), (b, y + 5)], HIGH - .45, .2, .4, STUCCO)
    return m


def porch():
    """Pórtico de carruajes, con arco, frontón rebajado, balaustrada y mirador de cinco arcos bajo cúpula de plomo."""
    m, rng = Mesh(), random.Random(5)
    c, y0, y1 = PAV / 2, -4.9, 0.0
    front = Mesh()
    hole = kit.Hole(c, 4.4, GROUND, 15.4, 1.75)
    kit.wall(front, 0, PAV, GROUND, 18.3, 0, [hole], RUSTIC, .9, STONE, 1.6, .5)
    kit.archivolt(front, hole, 0, .35, .12)
    for x in (1.1, 2.7, PAV - 2.7, PAV - 1.1):
        kit.shaft(front, x, 0, GROUND, 18.2, .62, .22, STONE, .5)
    m.add(front, shift(0, y0))
    for x, turn in ((0, -1), (PAV, 1)):
        side = Mesh()
        w = y1 - y0
        gap = kit.Hole(w / 2, 2.5, GROUND, 15.6, 1.25)
        kit.wall(side, 0, w, GROUND, 18.3, 0, [gap], RUSTIC, .7, STONE, 1.6, .5)
        kit.archivolt(side, gap, 0, .25, .08)
        m.add(side, Matrix.Translation((x, y1 if turn < 0 else y0, 0)) @ Matrix.Rotation(turn * math.pi / 2, 4, "Z"))
    m.box(.02, PAV - .02, y0 + .02, y1, DEEP, GROUND + .02, STONE, "bd")
    m.face([(0, y1, 18.1), (PAV, y1, 18.1), (PAV, y0, 18.1), (0, y0, 18.1)], "estuco")
    door = kit.Hole(c, 3, GROUND, 16)
    m.box(door.box[0], door.box[1], -.12, 0, GROUND, 16, SHOP, "b")
    plan = [(0, y1), (0, y0), (PAV, y0), (PAV, y1)]
    m.sweep([(0, 18.3), (.08, 18.4), (.08, 18.7), (.2, 18.8), (.4, 18.95), (.4, 19.15), (-.4, 19.2)], plan, STONE, caps=False)
    p.pediment(m, c, 17.95, 5.6, y0 - .25, .5, True)
    m.face([(0, y0, 19.18), (PAV, y0, 19.18), (PAV, y1, 19.18), (0, y1, 19.18)], LEAD)
    for q, length in ((shift(0, y0 + .15), PAV), (Matrix.Translation((.15, y1, 0)) @ Matrix.Rotation(-math.pi / 2, 4, "Z"), y1 - y0), (Matrix.Translation((PAV - .15, y0, 0)) @ Matrix.Rotation(math.pi / 2, 4, "Z"), y1 - y0)):
        rail = Mesh()
        kit.balustrade(rail, (0, length), 0, 19.15, 1.05, [length / 2] if length > 8 else [], .3)
        m.add(rail, q)
    # mirador
    ring = [(c - 3.5, 0), (c - 3.5, -1.2), (c - 2.4, -2.3), (c + 2.4, -2.3), (c + 3.5, -1.2), (c + 3.5, 0)]
    for (ax, ay), (bx, by) in zip(ring, ring[1:]):
        w = math.hypot(bx - ax, by - ay)
        part, n = Mesh(), 3 if w > 3 else 1
        holes = [kit.Hole(w * (i + .5) / n, .95, 20.0, 21.75, .47) for i in range(n)]
        kit.wall(part, 0, w, 19.18, 23.1, 0, holes, STONE, .2)
        for h in holes:
            kit.light(part, h, .12, rng, 1, 2)
            kit.archivolt(part, h, 0, .1, .05)
        for x in [w * i / n for i in range(n + 1)]:
            kit.shaft(part, x, 0, 19.2, 22.6, .2, .1, STONE, .25)
        m.add(part, Matrix.Translation((ax, ay, 0)) @ Matrix.Rotation(math.atan2(by - ay, bx - ax), 4, "Z"))
    m.sweep([(0, 22.8), (.1, 22.9), (.3, 23.1), (.3, 23.3), (.05, 23.35)], ring, STONE, caps=False)
    m.sweep([(.05, 23.35), (-.15, 23.85), (-.6, 24.25), (-1.2, 24.45), (-2.2, 24.55)], ring, LEAD, caps=False)
    return m


def tall(m, a, b, z0, z1, mat):
    m.face([(*a, z0), (*b, z0), (*b, z1), (*a, z1)], mat)


def bulk():
    """Trasdós liso de las alas hacia la cubierta de vías, azoteas y chimeneas."""
    m = Mesh()
    deep = 17.2
    inner = [((WIDTH - 10.6, 21.6), (WIDTH - 10.6, deep)), ((WIDTH - 10.6, deep), (deep, deep)), ((deep, deep), (deep, SIDE))]
    for a, b in inner:
        tall(m, b, a, GROUND, CORNICE, BRICK)
        tall(m, b, a, CORNICE, TOP, STUCCO)
    for (ax, ay), (bx, by) in inner:  # ventanas corridas que solo se ven desde arriba
        n = round(math.hypot(bx - ax, by - ay) / 3.4)
        if p.Detail.far:
            continue
        for i in range(n):
            t = (i + .5) / n
            x, y = ax + (bx - ax) * t, ay + (by - ay) * t
            for z in (27.4, 30.6, 33.4, 36.5, 39):
                if abs(ay - by) < .1:
                    m.box(x - .5, x + .5, y, y + .05, z, z + 1.5, SHOP, "f")
                elif ax < 30:
                    m.box(x, x + .05, y - .5, y + .5, z, z + 1.5, SHOP, "l")
                else:
                    m.box(x - .05, x, y - .5, y + .5, z, z + 1.5, SHOP, "r")
    z = TOP + .02
    m.face([(.6, 3.1, z), (WIDTH - .6, 3.1, z), (WIDTH - .6, deep, z), (.6, deep, z)], LEAD)
    m.face([(.6, deep, z), (deep, deep, z), (deep, SIDE, z), (.6, SIDE, z)], LEAD)
    m.face([(WIDTH - 10.6, deep, z), (WIDTH - .6, deep, z), (WIDTH - .6, 21.6, z), (WIDTH - 10.6, 21.6, z)], LEAD)
    for x0, x1, y0, y1 in ((1.7, 11.1, 4.2, 15), (WIDTH - 11.1, WIDTH - 1.7, 4.2, 20), (1.7, deep, 37.5, 60.7)):  # áticos altos
        m.box(x0, x1, y0, y1, TOP, HIGH, STUCCO, "dt")
        m.face([(x0, y0, HIGH), (x1, y0, HIGH), (x1, y1, HIGH), (x0, y1, HIGH)], LEAD)
        m.box(x0 - .12, x1 + .12, y0 - .12, y1 + .12, HIGH - .3, HIGH + .05, STUCCO, "dt")
    # testeros
    for a, b in (((deep, SIDE), (0, SIDE)), ((WIDTH, 21.6), (WIDTH - 10.6, 21.6))):
        low = 5.0 if a[0] < 30 else 8.0
        tall(m, a, b, low, CORNICE, BRICK)
        tall(m, a, b, CORNICE, TOP, STUCCO)
    for x, y in ((9, 27), (9, 36), (24, 13), (46, 13)):
        kit.chimney(m, x, y, TOP, TOP + 2.6, 2.2, .9, STUCCO, 5, True)
    return m


def bridge():
    """Paso cubierto de 1878 al anexo, sobre Villiers Street. Sitio, ancho y cumbrera del LiDAR; el dibujo es estimado."""
    m = Mesh()
    a, b, y0, y1, z0, eave, top = -10.5, .1, 12.9, 16.1, 18.6, 21.5, 22.9
    green, n = "verde_puente", 6
    m.face([(a, y1, z0), (b, y1, z0), (b, y0, z0), (a, y0, z0)], green)
    bend = [(y0 - .15 + (y1 - y0 + .3) * i / 8, eave + (top - eave) * math.sin(math.pi * i / 8)) for i in range(9)]
    for (p0, h0), (p1, h1) in zip(bend, bend[1:]):
        m.face([(a, p0, h0), (b, p0, h0), (b, p1, h1), (a, p1, h1)], LEAD)
    for side in (0, 1):
        q = Matrix.Translation((a, y0, 0)) if side == 0 else Matrix.Translation((b, y1, 0)) @ Matrix.Rotation(math.pi, 4, "Z")
        w, wall = b - a, Mesh()
        d = w / n
        openings = [(d * i + .2, d * (i + 1) - .2, z0 + 1.15, eave - .35) for i in range(n)]
        wall.wall(0, w, z0, eave, 0, openings, green)
        for o in openings:
            wall.reveal(o, 0, .1, green)
            wall.face([(o[0], .1, o[2]), (o[1], .1, o[2]), (o[1], .1, o[3]), (o[0], .1, o[3])], SHOP)
            if not p.Detail.far:
                c = (o[0] + o[1]) / 2
                wall.box(c - .03, c + .03, .02, .1, o[2], o[3], green, "btd")
                wall.box(o[0] - .02, o[1] + .02, -.04, 0, z0 + .3, z0 + .95, green, "b")
        wall.box(0, w, -.12, 0, z0, z0 + .16, green, "b")
        wall.box(0, w, -.15, 0, eave - .14, eave, green, "b")
        m.add(wall, q)
    return m


def build(define, put):
    # el frente se lee desde el Strand de Villiers Street (izquierda) a Hungerford Lane
    base = shift(0, FRONT)
    kinds = [bay(11 + i) for i in range(2)]
    for i in range(13):
        q, k = base @ shift(PAV + BAY * i), i % 2
        define(f"vano_{k}", kinds[k], q) if i < 2 else put(f"vano_{k}", q)
    define("pabellon", pavilion(21), base)
    put("pabellon", base @ shift(WIDTH - PAV))
    define("portico", porch(), base)
    put("portico", base @ shift(WIDTH - PAV))
    # ala de Villiers Street: la calle baja, así que el zócalo llega más hondo
    side = Matrix.Translation((0, SIDE, 0)) @ Matrix.Rotation(-math.pi / 2, 4, "Z")
    run = SIDE - FRONT
    n = 10
    k = (run - 2 * PAV) / n / BAY
    define("pabellon_lateral", pavilion(31, DEEP, True), side)
    put("pabellon_lateral", side @ shift(run - PAV))
    define("vano_lateral", bay(41, DEEP, False), side @ shift(PAV) @ Matrix.Diagonal((k, 1, 1, 1)))
    for i in range(1, n):
        put("vano_lateral", side @ shift(PAV + BAY * k * i) @ Matrix.Diagonal((k, 1, 1, 1)))
    west = Matrix.Translation((WIDTH, FRONT, 0)) @ Matrix.Rotation(math.pi / 2, 4, "Z")
    put("pabellon_lateral", west)
    k = (21.6 - FRONT - PAV) / 2 / BAY
    for i in range(2):
        put("vano_lateral", west @ shift(PAV + BAY * k * i) @ Matrix.Diagonal((k, 1, 1, 1)))
    define("trasdos", bulk(), shift())
    define("puente", bridge(), shift())
