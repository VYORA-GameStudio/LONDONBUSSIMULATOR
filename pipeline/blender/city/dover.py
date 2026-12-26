"""Dover House (James Paine, 1754-1758; Henry Holland, 1788-1792), sede de la Scotland Office. Z sobre el nivel del mar.

Local: X de sur a norte por la línea del muro de Whitehall, Y hacia Horse Guards Parade.
De Overture: planta del antecuerpo y del pórtico. Del LiDAR de 1 m: rotonda, alas, patios, tejado de la casa y tapia del jardín. De dos fotografías (2015-2023): orden y
puerta de Whitehall, medidos con la planta como referencia, y los cinco ejes del frente a la explanada. Estimado: linterna de la rotonda, costados, frente trasero de la casa
hacia Whitehall, planta baja tras la tapia y colocación exacta de chimeneas y astas.
"""
import math
import random

from mathutils import Matrix, Vector

import kit as k
import parts as p
from admiralty import gable
from canada import banner, deck, greek, rail, span
from mesh import Mesh
from kit import SLATE
from monuments import text, union
from parts import LEAD, STONE, WALL, shift

GROUND, PLINTH, NECK, CORN, TOP = 4.64, 5.6, 9.62, 10.85, 11.9
MID, FRONT, PITCH = 22.24, -4.02, 2.65  # eje y frente del pórtico, y paso de sus columnas
EDGE = [(0, -1.2), (11.46, -1.2), (11.46, 0), (33.78, 0), (33.78, -1.25), (41.12, -1.25), (41.12, 7.5)]
SINGLE = [MID + s * d for s in (-1, 1) for d in (6.45, 9.1)]  # columnas adosadas al muro
HOUSE = (10.95, 34.1, 18.75, 37.45)
EAVE = 18.4
SILL = 4.78  # umbral de la puerta


def ashlar(m, w, holes=(), y=0.0):
    k.wall(m, 0, w, GROUND - .3, PLINTH, y, [h for h in holes if h.z0 < PLINTH], STONE, .35, STONE, 2)
    k.wall(m, 0, w, PLINTH, NECK, y, list(holes), WALL, .35, STONE, 1.6, course=.41, joint=.022)
    m.box(0, w, y - .05, y, PLINTH - .12, PLINTH, STONE, "b")


def screen():
    """Muro ciego almohadillado, puerta, columnas adosadas, entablamento, urnas y balaustrada."""
    m = Mesh()
    for i, (a, b) in enumerate(zip(EDGE, EDGE[1:])):
        at, w = span(a, b)
        part = Mesh()
        if i != 2:
            ashlar(part, w)
        else:
            c, r, spring = MID - EDGE[2][0], .98, 7.62
            k.wall(part, 0, c - 1.75, GROUND - .3, PLINTH, 0, [], STONE, 0)
            k.wall(part, c + 1.75, w, GROUND - .3, PLINTH, 0, [], STONE, 0)
            for x0, x1 in ((0, c - 1.75), (c + 1.75, w)):
                k.wall(part, x0, x1, PLINTH, NECK, 0, [], WALL, 0, course=.41, joint=.022)
            door = k.Hole(c, 2 * r, SILL, spring, r)
            k.wall(part, c - 1.75, c + 1.75, GROUND - .3, NECK, 0, [door], WALL, .5, STONE, 1.6)
            p.arch(part, c, spring, r, 0, .3, .72, 11, STONE, .03)
            leaves(part, c, r, spring)
        m.add(part, at)
    # entablamento, con un quiebro sobre cada columna y otro para el pórtico
    path = EDGE[:3]
    for x in sorted((*SINGLE, MID)):
        q, y = (.44, -.98) if x != MID else (4.32, FRONT)
        path = [*path, (x - q, 0), (x - q, y), (x + q, y), (x + q, 0)]
    k.cornice(m, [*path, *EDGE[3:]], NECK, CORN, .4, STONE, 0, False, .42)
    for x in SINGLE:
        greek(m, x, -.55, GROUND - .02, NECK, .3, flute=0)
        m.face([(x - .44, 0, NECK), (x + .44, 0, NECK), (x + .44, -.98, NECK), (x - .44, -.98, NECK)], STONE)
        m.sweep([(0, CORN), (.06, CORN + .1), (0, CORN + .2), (0, TOP - .22), (.08, TOP - .14), (.08, TOP - .02), (-.4, TOP)], [(x - .42, -.92), (x + .42, -.92), (x + .42, .05), (x - .42, .05)], STONE, closed=True)
        p.urn(m, x, -.44, TOP - .02, 1.15)
    rail(m, [(0, -1.12), (11.38, -1.12), (11.38, .08), (MID - 4.5, .08)], CORN, TOP, every=3.6, blind=(1,))
    rail(m, [(MID + 4.5, .08), (33.86, .08), (33.86, -1.17), (41.04, -1.17), (41.04, 7.4)], CORN, TOP, every=3.6, blind=(1,))
    return m


def leaves(m, c, r, spring):
    """Puerta azul de dos hojas bajo un montante negro con filete dorado y luneta redonda."""
    y = .4
    for s in (-1, 1):
        a, b = sorted((c + s * .012, c + s * (r - .07)))
        m.box(a, b, y, y + .06, SILL, 7.42, "azul_puerta", "b")
        if not p.Detail.far:
            for lo, hi in ((4.95, 5.3), (5.45, 7.2)):
                k.panel(m, a + .13, b - .13, lo, hi, y, "azul_puerta", .05, .03)
            m.lathe([(.05, 5.72), (.03, 5.8), (.05, 5.86)], (c + s * .16, y - .05), "dorado", 8)
        m.box(min(c + s * r, c + s * (r - .07)), max(c + s * r, c + s * (r - .07)), y - .06, y + .06, SILL, spring, "negro", "b")
    m.box(c - r, c + r, y - .1, y + .06, 7.42, 7.72, "negro", "b")
    fan = [(c + r * math.cos(math.pi * i / 20), 7.62 + r * math.sin(math.pi * i / 20)) for i in range(21)]
    m.face([(x, y - .02, z) for x, z in fan[::-1]][::-1], "negro")
    text(m, "SCOTLAND OFFICE", c, y - .03, 7.755, .085, "dorado")
    hoop = lambda q, r0, mat: m.tube([(c + q * math.cos(2 * math.pi * i / 24), y - .04, 8.21 + q * math.sin(2 * math.pi * i / 24)) for i in range(25)], r0, mat, 5)  # noqa: E731
    m.polygon([(c + .2 * math.cos(2 * math.pi * i / 18), 8.21 + .2 * math.sin(2 * math.pi * i / 18)) for i in range(18)], y - .04, y - .02, "panel_amarillo")
    if not p.Detail.far:
        hoop(.24, .025, "dorado")
        hoop(.32, .014, "dorado")
        for s in (-1, 1):
            m.tube([(c + s * .42, y - .03, 7.95), (c + s * .8, y - .03, 7.95), (c + s * .46, y - .03, 8.42), (c + s * .42, y - .03, 7.95)], .011, "dorado", 4)
    m.box(c - r - .1, c + r + .1, -.35, y, GROUND - .1, SILL, STONE, "bd")


def portico():
    """Cuatro columnas jónicas lisas que pisan la acera, techo con casetones y frontón sin escultura."""
    m = Mesh()
    for i in range(4):
        greek(m, MID + PITCH * (i - 1.5), FRONT + .36, GROUND - .02, NECK, .3, flute=0)
    x0, x1 = MID - 4.32, MID + 4.32
    m.face([(x0, 0, NECK), (x1, 0, NECK), (x1, FRONT, NECK), (x0, FRONT, NECK)], STONE)
    for a, b, c, d in ((x0, x1, FRONT, FRONT + .62), (x0, x0 + .62, FRONT + .62, 0), (x1 - .62, x1, FRONT + .62, 0)):  # vigas por el interior
        m.box(a, b, c, d, NECK - .02, NECK + .02, STONE, "t")
    if not p.Detail.far:
        for x in (MID - 2.65, MID, MID + 2.65):
            for q in (.95, .7):
                m.sweep([(0, NECK), (0, NECK - .05), (-.07, NECK - .05), (-.07, NECK)], [(x - q, -2.0 - q * 1.3), (x + q, -2.0 - q * 1.3), (x + q, -2.0 + q * 1.3), (x - q, -2.0 + q * 1.3)], STONE, closed=True)
            m.lathe([(.005, NECK - .09), (.1, NECK - .07), (.22, NECK - .05), (.26, NECK)], (x, -2.0), STONE, 12)
    for x in (x0 + .37, x1 - .37):
        k.shaft(m, x, 0, GROUND, NECK, .72, .55, cap=.42)
    for x in (MID - 1.45, MID + 1.45):
        k.shaft(m, x, 0, GROUND, NECK, .5, .2, cap=.42)
    gable(m, MID, CORN - .1, 4.32, 1.42, FRONT, 4.3, mark=False)
    m.face([(x1, .2, CORN - .1), (x0, .2, CORN - .1), (MID, .2, CORN + 1.35)], WALL)
    m.polygon([(MID - .3, CORN + 1.2), (MID + .3, CORN + 1.2), (MID, CORN + 1.45)], FRONT - .25, FRONT + .1, STONE)
    y = -1.18
    for a, b, close in ((11.5, x0 + .02, 0), (x0 + .74, MID - 1.35, 1), (MID + 1.35, x1 - .74, 1), (x1 - .02, 33.76, 0)):
        k.railing(m, a, b, y, GROUND + .08, 1.35, .15, ends=-y if close else 0)
        m.box(a, b, y - .09, y + .09, GROUND - .1, GROUND + .08, STONE, "d")
    return m


def shed(m, x0, x1, y0, y1, eave, ridge, tail=True):
    """Ala baja de cubierta a dos aguas, con piñón liso al fondo."""
    c = (x0 + x1) / 2
    for q in ([(x0, y1, eave), (x0, y0, eave), (c, y0, ridge), (c, y1, ridge)], [(x1, y0, eave), (x1, y1, eave), (c, y1, ridge), (c, y0, ridge)]):
        m.face(q, SLATE)
    m.face([(x0, y0, eave), (x1, y0, eave), (c, y0, ridge)], WALL)
    if tail:
        m.face([(x1, y1, eave), (x0, y1, eave), (c, y1, ridge)], WALL)


def forebuilding():
    """Rotonda, alas y patios que quedan detrás del muro."""
    m, rng = Mesh(), random.Random(1788)
    box = lambda x0, x1, y0, y1, z0, z1, wall=WALL, roof=LEAD: k.body(m, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], z0, z1, wall, roof)  # noqa: E731
    deck(m, [(0, -1.2), (11.46, -1.2), (11.46, 0), (33.78, 0), (33.78, -1.25), (41.12, -1.25), (41.12, 3.4), (0, 3.4)], CORN)
    box(.1, 6.3, 3.3, 6.5, 4.4, CORN)
    box(6.3, 11.46, 3.3, 18.75, 4.4, CORN)
    box(6.3, 10.95, 18.75, 24, 4.4, 10.55)
    shed(m, 6.3, 11.46, 2.2, 18.7, CORN + .02, 12.15)
    box(33.6, 41.1, 3.3, 18.75, 4.4, CORN)
    shed(m, 34, 40.9, 2.2, 18.6, CORN + .02, 12.3)
    box(34.1, 38.2, 18.75, 35, 4.4, 10.4)
    box(34.1, 40.4, 21.6, 24.6, 10.3, 16.6)
    box(6.5, 10.95, 24, 37.2, 4.4, 16.1, "ladrillo_gris")
    box(11.46, 33.6, .6, 3.4, 4.4, CORN - .02)
    box(11.46, 16, 3.4, 10, 4.4, 6.85)
    box(28.2, 33.6, 8, 18.7, 4.4, 7.0)
    box(19.2, 25.1, 14.5, 18.75, 4.4, 13.55)
    m.face([(11.46, 3, 4.5), (33.6, 3, 4.5), (33.6, 18.75, 4.5), (11.46, 18.75, 4.5)], "losa")
    for x0, x1, y, z0, z1 in ((7.5, 10, 37.2, 9.2, 11.4), (7.5, 10, 37.2, 12.8, 14.4)):  # huecos del anexo sur a la explanada
        for x in (x0 + .3, x1 - .3):
            part = Mesh()
            h = k.Hole(0, 1.05, z0, z1)
            k.wall(part, -.7, .7, z0 - .2, z1 + .3, -.03, [h], "ladrillo_gris", .15, STONE, 2)
            k.light(part, h, .06, rng, 2, 4)
            m.add(part, Matrix.Translation((x, y, 0)) @ Matrix.Rotation(math.pi, 4, "Z"))
    # tambor con cornisa, cúpula de plomo y linterna
    c, seg = (22.2, 9.4), 24 if p.Detail.far else 64
    m.lathe([(6.4, 4.4), (6.4, 13.3), (6.46, 13.4), (6.46, 13.55), (6.7, 13.75), (6.7, 13.95), (6.35, 14.05)], c, STONE, seg)
    m.lathe([(6.35, 14.05), (6.1, 14.25), (5.3, 14.72), (4.2, 15.2), (3.0, 15.6), (1.9, 15.86), (1.35, 15.95)], c, LEAD, seg)
    if not p.Detail.far:
        for i in range(24):  # juntas alzadas del plomo
            a = 2 * math.pi * i / 24
            m.tube([(c[0] + r * math.cos(a), c[1] + r * math.sin(a), z + .03) for r, z in ((6.1, 14.25), (5.3, 14.72), (4.2, 15.2), (3.0, 15.6), (1.9, 15.86))], .035, LEAD, 4)
    m.lathe([(1.35, 15.9), (1.35, 16.15), (1.25, 16.2)], c, STONE, 16)
    m.lathe([(1.2, 16.18), (1.2, 16.95)], c, "vidrio_claro", 16)
    for i in range(12):
        a = 2 * math.pi * i / 12
        m.tube([(c[0] + 1.21 * math.cos(a), c[1] + 1.21 * math.sin(a), z) for z in (16.18, 16.98)], .035, k.WHITE, 4)
    m.lathe([(1.32, 16.95), (1.32, 17.03), (.7, 17.35), (.08, 17.5), (.08, 17.65), (.002, 17.72)], c, LEAD, 16)
    return m


def parade():
    """Frente a Horse Guards Parade: cinco ejes, con ventana veneciana bajo un arco ciego."""
    m, rng = Mesh(), random.Random(1755)
    w = HOUSE[1] - HOUSE[0]
    c = w / 2
    axes = [c + d for d in (-8.85, -5.25, 5.25, 8.85)]
    low = [k.Hole(x, 1.3, 5.3, 7.2) for x in (*axes, c - 1.3, c + 1.3)]
    k.wall(m, 0, w, 4.2, 7.85, 0, low, WALL, .4, STONE, 2, course=.45, joint=.035)
    for h in low:
        k.light(m, h, .28, rng, 2, 4)
    k.string(m, [(0, 0), (w, 0)], 7.8, .1, .24)
    main = [k.Hole(x, 1.45, 8.3, 11.5) for x in axes]
    arch = k.Hole(c, 3.9, 8.3, 12.15, 1.95)
    k.wall(m, 0, w, 7.85, 14.7, 0, [*main, arch], WALL, .32, STONE, 2, course=.4, joint=.016)
    for h in main:
        k.light(m, h, .2, rng, 2, 4)
        k.architrave(m, h, 0, .2, .07)
        p.pediment(m, h.x, 11.78, 2.15, 0, .3, False)
    m.face([(c - 1.95, .3, 12.0), (c + 1.95, .3, 12.0), *[(x, .3, z) for x, z in reversed(arch.curve)]], WALL)
    for x, hw in ((c - 1.42, .8), (c, 1.35), (c + 1.42, .8)):  # los tres huecos y sus pilastrillas
        h = k.Hole(x, hw, 8.3, 11.55)
        k.wall(m, h.box[0] - .01, h.box[1] + .01, 8.3, 12.0, .28, [h], STONE, .1, STONE, 3)
        k.light(m, h, .34, rng, 2, 4)
    for x in (-1.88, -.85, .85, 1.88):
        k.shaft(m, c + x, .28, 8.3, 11.6, .3 if abs(x) < 1 else .16, .14, cap=.2)
    m.sweep([(0, 11.58), (.05, 11.64), (.05, 11.8), (.2, 11.92), (.2, 12.0), (0, 12.08)], [(c - 1.95, .16), (c + 1.95, .16)], STONE)
    lunette = [(c + .95 * math.cos(math.pi * i / 16), 12.1 + .95 * math.sin(math.pi * i / 16)) for i in range(17)]
    m.polygon(lunette, .2, .3, STONE)
    k.archivolt(m, arch, 0, .2, .06, False, STONE, False)
    k.string(m, [(c - 2.5, 0), (c - 1.95, 0)], 12.05, .08, .2)
    k.string(m, [(c + 1.95, 0), (c + 2.5, 0)], 12.05, .08, .2)
    top = [k.Hole(x, 1.45, 15.25, 16.85) for x in (*axes, c)]
    k.wall(m, 0, w, 14.7, 17.35, 0, top, WALL, .3, STONE, 2, course=.4, joint=.016)
    for h in top:
        k.light(m, h, .2, rng, 2, 2)
        k.architrave(m, h, 0, .16, .05)
    return m


def house():
    """Los otros tres frentes, cornisa, balaustrada, tejado con buhardillas, chimeneas y astas."""
    m, rng = Mesh(), random.Random(3)
    x0, x1, y0, y1 = HOUSE
    ring = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    for i, (a, b) in enumerate(zip(ring, ring[1:] + ring[:1])):
        if i == 2:
            continue
        at, w = span(a, b)
        part = Mesh()
        xs = [w / 2 + d for d in ((-8.85, -5.25, 0, 5.25, 8.85) if i == 0 else ())]
        for z0, z1, lo, hi in ((4.2, 7.85, 0, 0), (7.85, 14.7, 11.4, 13.7), (14.7, 17.35, 15.25, 16.85)):
            holes = [k.Hole(x, 1.4, lo, hi) for x in xs if lo and (lo > 14 or abs(x - w / 2) > 3)]
            k.wall(part, 0, w, z0, z1, 0, holes, WALL, .3, STONE, 2.4)
            for h in holes:
                k.light(part, h, .2, rng, 2, 4 if lo < 14 else 2)
                k.architrave(part, h, 0, .16, .05)
        m.add(part, at)
    n = len(ring)
    loop = [((ring[2][0] + ring[3][0]) / 2, y1), ring[3], ring[0], ring[1], ring[2], ((ring[2][0] + ring[3][0]) / 2, y1)]
    k.cornice(m, loop, 17.3, EAVE, .5, STONE, .5, False, .3)
    inner = [(x0 + .1, y0 + .1), (x1 - .1, y0 + .1), (x1 - .1, y1 - .1), (x0 + .1, y1 - .1)]
    rail(m, inner, EAVE, 19.45, closed=True, every=3.9)
    deck(m, ring, EAVE - .02)
    base = [(x0 + 1.1, y0 + 1.1), (x1 - 1.1, y0 + 1.1), (x1 - 1.1, y1 - 1.1), (x0 + 1.1, y1 - 1.1)]
    flat = [(x0 + 4.4, y0 + 4.6), (x1 - 4.4, y0 + 4.6), (x1 - 4.4, y1 - 4.6), (x0 + 4.4, y1 - 4.6)]
    for i in range(n):
        j = (i + 1) % n
        m.face([(*base[i], 18.55), (*base[j], 18.55), (*flat[j], 21.5), (*flat[i], 21.5)], SLATE)
        m.tube([(*base[i], 18.6), (*flat[i], 21.55)], .09, LEAD, 5)
        m.face([(*base[j], 18.55), (*base[i], 18.55), (*base[i], EAVE), (*base[j], EAVE)][::-1], LEAD)
    m.face([(*q, 21.5) for q in flat], LEAD)
    m.sweep([(0, 21.42), (.12, 21.46), (.12, 21.6), (0, 21.62), (-.2, 21.52)], flat, LEAD, closed=True)
    w = x1 - x0
    for d in (-7.4, 0, 7.4):
        part = Mesh()
        k.dormer(part, w / 2 + d, 1.75, 19.3, 1.7, 1.3, rng, 2.4)
        m.add(part, span(ring[2], ring[3])[0])
        if d:
            back = Mesh()
            k.dormer(back, w / 2 + d, 1.75, 19.25, 1.5, 1.2, rng, 2.4)
            m.add(back, span(ring[0], ring[1])[0])
    for x, y, z, along in ((18.5, 24, 24.3, 0), (26.2, 24.5, 24.3, 0), (18.7, 32.4, 23.9, 0), (26.3, 32.4, 23.9, 0), (x0 + 1, 26, 23.6, 1), (x1 - 1, 31, 23.6, 1)):
        k.chimney(m, x, y, 18.6, z, 1.9, .95, STONE if not along else WALL, 4, bool(along))
    for x in (24.2, 26.2):
        m.lathe([(.09, 21.5), (.05, 31.3), (.1, 31.35), (.1, 31.5), (.004, 31.6)], (x, 33.6 if x > 25 else 33.2), "blanco", 8)
    return m


def saltire(u, v):
    """Cruz de San Andrés, en proporción 5:3."""
    x, y = u * 5, v * 3
    return "bandera_blanca" if min(abs(3 * x - 5 * y), abs(3 * x + 5 * y - 15)) / math.sqrt(34) < .3 else "bandera_celeste"


def garden():
    """Tapia del jardín a la explanada, cubierta de enredadera por fuera y recortada a 3,9 m de alto."""
    m = Mesh()
    line = [Vector(q) for q in ((37.2, 45.3), (5.7, 45.0), (5.9, 38.2))]
    rng = random.Random(9)
    for a, b in zip(line, line[1:]):
        at, w = span(a, b)
        part = Mesh()
        part.box(0, w, -.2, .2, 3.6, 6.9, WALL, "d")
        nx, nz = (3, 3) if p.Detail.far else (max(2, round(w / .3)), 12)
        bump = lambda i, j: 0 if p.Detail.far else .1 * math.sin(i * .7 + j * .9) + .07 * math.sin(i * 1.9 - j * .6)  # noqa: E731
        for s in (-1, 1):
            rows = []
            for j in range(nz + 1):
                t = j / nz
                lean = (.32 + .2 * min(1, t * 3)) if j < nz else .3
                rows.append([(w * i / nx, s * (lean + bump(i, j)), 3.8 + 4.1 * t + (.05 * rng.random() if j == nz else 0)) for i in range(nx + 1)])
            part.grid(rows, "enredadera", flip=s > 0)
            rows = [[(x, y, z) for x, y, z in rows[-1]], [(w * i / nx, 0, 7.98) for i in range(nx + 1)]]
            part.grid(rows, "enredadera", flip=s > 0)
        for x, s in ((0, -1), (w, 1)):
            q = [(x, -.45, 4), (x, .45, 4), (x, .4, 7.95), (x, -.4, 7.95)]
            part.face(q if s > 0 else q[::-1], "enredadera")
        m.add(part, at)
    return m


def build(define, put):
    define("muro", screen(), shift())
    define("portico", portico(), shift())
    define("rotonda", forebuilding(), shift())
    define("explanada", parade(), span((HOUSE[1], HOUSE[3]), (HOUSE[0], HOUSE[3]))[0])
    define("casa", house(), shift())
    define("tapia", garden(), shift())
    for name, paint, x, y in (("bandera", union, 26.2, 33.6), ("bandera_escocia", saltire, 24.2, 33.2)):
        flag = Mesh()
        banner(flag, 0, 0, 0, 3.0 if name == "bandera" else 2.5, 1.5, paint, 40, 20)
        define(name, flag, Matrix.Translation((x, y, 31.2)) @ Matrix.Rotation(.6, 4, "Z"))
