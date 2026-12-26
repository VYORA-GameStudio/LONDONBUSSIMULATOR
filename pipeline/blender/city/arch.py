"""Admiralty Arch (Aston Webb, 1906-1912): dos fachadas cóncavas con tres arcos de carruajes y dos pasos de peatones.

Planta: dos circunferencias ajustadas a la huella de Overture. Alzado de The Mall medido sobre una foto de 960 px (solo como referencia)
y sobre las alturas de LiDAR. El frente a Trafalgar Square y los costados son estimados: repiten el orden y los vanos del otro lado.
Las figuras de los pabellones (Thomas Brock, m. 1922) son una versión propia y simplificada.
Local: X a lo largo de la fachada, a la derecha visto desde The Mall; Y hacia Trafalgar Square; Z=0 en la calzada.
"""
import math
import random

from mathutils import Matrix, Vector

import goggs as g
import kit as k
import parts as p
from admiralty import gable, loop
from buckingham import GOLD, beast, jack, lantern
from county import inset, path, rail
from kit import Hole
from mesh import Mesh
from monuments import LETTERS, WIDTH, leafy, text
from parts import DARK, IRON, LEAD, RUSTIC, STONE, WALL, shift
from victoria import clay, drape, finish, seated

LETTERS.setdefault("Æ", [[(0, 0), (.5, 1), (1, 1)], [(.2, .36), (.55, .36)], [(.55, 1), (.55, 0), (1, 0)], [(.55, .52), (.9, .52)]])
LETTERS.setdefault(":", [[(.5, .18), (.5, .3)], [(.5, .66), (.5, .78)]])
WIDTH.update({"Æ": 1.0, ":": .16})
SLATE = "pizarra"
R1, R2, C2, TURN = 25.16, 26.1, (-4.86, 35.93), math.radians(10.9)
PLINTH, SPRING, NECK, CORN, HEAD, EAVE, PAR = 1.1, 5.8, 10.4, 12.2, 14.4, 15.3, 17.0
TOP, CROWN = 20.9, 22.3  # muro de la inscripción y bloques de los extremos
PITCH, SPAN, INNER, PAIR, HALF = 7.47, 5.75, 11.2, 15.5, 16.3  # arcos, columnas y final del centro, sobre la curva
GATE, FOOT, THICK = 13.35, 2.3, 1.0
BAY = 2.45
ROOFS = ([(18.8, -5.6), (22.5, -9.9), (25.2, -15.0), (26.6, -16.4), (28.6, -16.4), (30.0, -15.0), (45.6, 24.0), (45.5, 26.2), (43.9, 27.7), (27.6, 33.5), (25.1, 33.0), (23.5, 31.7), (20.9, 24.8), (17.0, 17.3), (15.5, 14), (15, -2)],
         [(-30.3, 17.9), (-43.6, 3.5), (-44.3, 1.8), (-43.7, 0.1), (-30.3, -16.2), (-27.8, -17.1), (-26.3, -16.6), (-25.3, -15.4), (-23.5, -11.6), (-18.9, -5.7), (-15, -3), (-15.5, 9.5), (-20.0, 12.3), (-26.4, 17.9), (-28.3, 18.8)])


def mall(s, y=0.0):
    return (R1 + y) * math.sin(s / R1), (R1 + y) * math.cos(s / R1) - R1


def square_(s, y=0.0):
    """Lado de Trafalgar Square: `s` crece hacia la derecha de quien lo mira desde la plaza."""
    return C2[0] + (R2 + y) * math.sin(TURN - s / R2), C2[1] - (R2 + y) * math.cos(TURN - s / R2)


def bend(m, side):
    m.verts = [(*side(x, y), z) for x, y, z in m.verts]
    return m


def lift(m):
    """Lleva el alzado a las alturas medidas después sobre la foto entera: calzada, arranque de arcos, cornisas y remate."""
    marks = ((-.6, -2.6), (0, 0), (5.8, 6.7), (8.7, 9.6), (10.4, 11.0), (12.2, 12.8), (15.3, 15.8), (60, 60.5))

    def at(z):
        for (a, c), (b, d) in zip(marks, marks[1:]):
            if z <= b:
                return c + (max(z, a) - a) * (d - c) / (b - a)
        return z
    m.verts = [(x, y, at(z)) for x, y, z in m.verts]
    return m


def chord(side, a, b):
    """Matriz que lleva un vano recto de ancho `BAY` a la cuerda entre `a` y `b`."""
    (ax, ay), (bx, by) = side(a), side(b)
    return Matrix.Translation((ax, ay, 0)) @ Matrix.Rotation(math.atan2(by - ay, bx - ax), 4, "Z") @ Matrix.Diagonal((math.hypot(bx - ax, by - ay) / BAY, 1, 1, 1))


def line(a, b, y, step=1.2):
    return [(a + x, q) for x, q in path(b - a, y, step)]


def shelf(m, a, b, y0, y1, z, up=False, mat=STONE, step=1.2):
    """Sofito o repisa entre dos planos paralelos, partido para poder curvarlo."""
    for (u, _), (v, _) in zip(line(a, b, 0, step), line(a, b, 0, step)[1:]):
        q = [(u, y0, z), (v, y0, z), (v, y1, z), (u, y1, z)]
        m.face(q if up else q[::-1], mat)


def parapet(m, a, b, y, n, z=EAVE, h=PAR - EAVE):
    """Antepecho con balaustres entre pedestales."""
    w = (b - a) / n
    m.wall(a, b, z, z + .55, y, [], WALL, 9 if p.Detail.far else 1.2)
    shelf(m, a, b, y, y + .35, z + .55, True)
    for i in range(n + 1):
        c = min(max(a + w * i, a + .3), b - .3)
        m.box(c - .3, c + .3, y - .06, y + .36, z, z + h + .04, STONE, "db")
        m.box(c - .36, c + .36, y - .12, y + .42, z + h + .04, z + h + .16, STONE, "b")
    for i in range(n):
        rail(m, a + w * i + .3, a + w * (i + 1) - .3, y + .15, z + .5, h - .5, (), .3)


def upper_cornice(m, run):
    k.cornice(m, run, HEAD, EAVE, .55, STONE, 0, False, .3)


def drums(m, x, y, r=.5):
    """Columna corintia adosada sobre pedestal."""
    m.box(x - .82, x + .82, y - .75, .1, -.6, PLINTH - .15, STONE, "db")
    m.box(x - .88, x + .88, y - .82, .1, PLINTH - .15, PLINTH, STONE, "db")
    if p.Detail.far:
        m.lathe([(r * 1.3, PLINTH), (r, PLINTH + .4), (r * .88, NECK - 1.1), (r * 1.3, NECK - .2), (r * 1.3, NECK)], (x, y), STONE, 8)
        return
    p.column(m, x, y, PLINTH, NECK, r, 18)


def great(m, x, y):
    """Dovelas escalonadas y clave tallada de un arco de carruajes."""
    r = SPAN / 2
    n, edge, w = 5 if p.Detail.far else 9, PITCH / 2 - .5, 1.05

    def joint(q):
        """Punto de la rosca, quiebro y final de la junta: radial junto al arco y horizontal hacia la columna."""
        c, v = math.cos(q), math.sin(q)
        far = min(r + w, edge / max(c, .01))
        return (r * c, SPRING + r * v), (far * c, SPRING + far * v), (edge, SPRING + far * v)
    for s in (-1, 1):
        for i in range(n):
            a, b = joint(math.pi / 2 * .93 * i / n + .004), joint(math.pi / 2 * .93 * (i + 1) / n - .004)
            low = [a[0], a[1], *([a[2]] if a[2][0] - a[1][0] > .02 else [])]
            up = [*([b[2]] if b[2][0] - b[1][0] > .02 else []), b[1], b[0]]
            ring = [(x + s * u, v) for u, v in low + up]
            m.polygon(ring if s > 0 else ring[::-1], y - .1, y + .03, RUSTIC)
    top = SPRING + r
    p.keystone(m, x, top - .12, NECK - .15, 1.0, y - .32, y)
    if not p.Detail.far:
        p.cartouche(m, x, top + .75, y - .32, 1.05, .85)


def centre(front):
    m, rng, far = Mesh(), random.Random(41 + front), p.Detail.far
    xs = [PITCH * i for i in (-1, 0, 1)]
    arches = [Hole(x, SPAN, -.6, SPRING, SPAN / 2) for x in xs]
    feet = [Hole(s * GATE, FOOT, -.6, 1.95, FOOT / 2) for s in (-1, 1)]
    low, high = [Hole(s * GATE, 1.1, 5.1, 7.2) for s in (-1, 1)], [Hole(s * GATE, 1.1, 8.4, 9.95) for s in (-1, 1)]
    k.wall(m, -INNER, INNER, -.6, NECK, 0, arches, RUSTIC, THICK, WALL, 1.4, .55, .035)
    for s in (-1, 1):
        a, b = sorted((s * INNER, s * HALF))
        k.wall(m, a, b, -.6, NECK, 0, [h for h in (*feet, *low, *high) if h.x * s > 0], RUSTIC, .3, STONE, 1.4, .55, .035)
    for h in low + high:
        k.light(m, h, .24, rng, 2, 4 if h in low else 3)
        if h in low:
            k.architrave(m, h, 0, .2, .1)
        else:
            k.architrave(m, h, 0, .18, .08, .1)
    for h in feet:
        p.arch(m, h.x, h.spring, FOOT / 2, 0, .01, .6, 9, RUSTIC, .12, .12)
        p.pediment(m, h.x, 3.75, 2.9, -.3, .3, True)
        for s in (-1, 1):
            k.console(m, h.x + s * 1.25, 3.75, 0, .7, .3, STONE, .3)
    for x in xs:
        great(m, x, 0)
    for x in (-PAIR, -INNER, -PITCH / 2, PITCH / 2, INNER, PAIR):
        drums(m, x, -.38)
    run = [(-HALF, 0), (-HALF, -.85), *line(-INNER + .9 - 1.8, -INNER + .9, -.85)[1:], *line(-INNER + .9, INNER - .9, -.6), *line(INNER - .9, HALF, -.85), (HALF, 0)]
    run = [q for i, q in enumerate(run) if not i or math.dist(q, run[i - 1]) > .02]
    k.cornice(m, run, NECK, CORN, .85, STONE, .6, False, .52)
    shelf(m, -HALF, HALF, -.85, 0, NECK)
    shelf(m, -HALF, HALF, -.85, 0, CORN + .04, True)
    # ático: tres ventanas sobre cada arco y una sobre cada paso
    wins = [Hole(x + q * 2.38, 1.0, 12.75, HEAD - .15) for x in xs for q in (-1, 0, 1)] + [Hole(s * GATE, 1.0, 12.75, HEAD - .15) for s in (-1, 1)]
    k.wall(m, -HALF, HALF, CORN, HEAD, 0, wins, WALL, .3)
    for h in wins:
        k.light(m, h, .22, rng, 2, 4)
    for x in xs:
        for q in (-.5, .5):
            c = x + q * 2.38
            m.rustic(c - .52, c + .52, CORN + .05, HEAD, -.14, [], RUSTIC, .44, 2, .035)
            m.box(c - .52, c + .52, -.12, 0, CORN, HEAD, STONE, "fbdt")
    for s in (-1, 1):
        c = s * PITCH / 2
        m.box(c - .72, c + .72, -.5, 0, CORN, CORN + 1.05, STONE, "db")
        m.box(c - .8, c + .8, -.58, 0, CORN + 1.05, CORN + 1.25, STONE, "b")
        m.box(c - .62, c + .62, -.3, 0, CORN + 1.25, HEAD, STONE, "db")
        for q in (-1.75, 1.75):
            c = s * GATE + q
            m.rustic(c - .75, c + .75, CORN + .05, HEAD, -.2, [], RUSTIC, .44, 2, .035)
            m.box(c - .75, c + .75, -.18, 0, CORN, HEAD, STONE, "fbdt")
    upper_cornice(m, [(-HALF, 0), (-HALF, -.35), *line(-HALF, -INNER, -.35)[1:], *line(-INNER, INNER, -.12), *line(INNER, HALF, -.35), (HALF, 0)])
    parapet(m, -INNER, INNER, 0, 9)
    # muro retranqueado de la inscripción
    m.wall(-INNER, INNER, EAVE, TOP - .5, .6, [], WALL, 9 if far else 1.2)
    shelf(m, -INNER, INNER, .3, .6, EAVE + .06, True, LEAD)
    k.cornice(m, line(-INNER, INNER, .6), 19.45, TOP - .15, .7, STONE, 0, False, .3)
    m.sweep([(.1, TOP - .15), (.1, TOP + .35), (-.6, TOP + .4)], line(-INNER, INNER, .6), STONE, caps=False)
    if front:
        text(m, ":ANNO:DECIMO:EDWARDI:SEPTIMI:REGIS:", 0, .6, 18.72, .54, DARK, .15, .012, True, 1.12)
        text(m, ":VICTORIÆ:REGINÆ:CIVES:GRATISSIMI:MDCCCCX:", 0, .6, 17.88, .54, DARK, .15, .012, True, 1.12)
    for s in (-1, 1):  # bloques macizos con cartela oval
        a, b = sorted((s * (INNER - .1), s * HALF))
        m.wall(a, b, EAVE, 21.2, -.1, [], WALL, 9 if far else 1.2)
        for c, turn in ((a, 1), (b, -1)):
            q = [(c, 5, EAVE), (c, -.1, EAVE), (c, -.1, 21.2), (c, 5, 21.2)]
            m.face(q if turn > 0 else q[::-1], WALL)
        ring = [(a, 5), (a, -.1), *line(a, b, -.1)[1:], (b, 5)]
        m.sweep([(0, EAVE), (.12, EAVE + .1), (.12, EAVE + .5), (0, EAVE + .6)], ring, STONE)
        m.sweep([(0, 19.0), (.1, 19.05), (.1, 19.2), (0, 19.25)], ring, STONE)
        k.cornice(m, ring, 20.2, 21.3, .75, STONE, 0, False, .3)
        m.sweep([(.05, 21.3), (.05, 21.9), (-.25, 21.95), (-.25, CROWN)], ring, STONE)
        shelf(m, a, b, .1, 5, CROWN - .01, True, LEAD)
        for u, v in zip(line(a, b, 5), line(a, b, 5)[1:]):
            m.face([(*v, EAVE), (*u, EAVE), (*u, CROWN), (*v, CROWN)], WALL)
        p.cartouche(m, s * 13.75, 17.9, -.12, 2.6, 2.2)
        if not far:
            k.swag(m, s * 13.75 - 1.2, s * 13.75 + 1.2, 16.6, -.12, STONE, .3, .11)
    return bend(m, mall if front else square_)


def tunnels():
    """Bóvedas que unen los dos frentes, con arcos fajones, rejas de la nave central y faroles en las laterales."""
    m, far = Mesh(), p.Detail.far
    n = 8 if far else 14

    def outline(x, half, spring, grow=0.0):
        r = half - grow
        return [(x - r, -.6), (x - r, spring * .5), *k.arc(x, spring, r, r, n), (x + r, spring * .5), (x + r, -.6)]

    def loft(x, half, spring, t0, t1, grow=0.0, mat=WALL):
        rows = []
        for t in ((t0, t1) if grow else [t0 + (t1 - t0) * i / 6 for i in range(7)]):
            row = []
            for a, z in outline(x, half, spring, grow):
                u, v = Vector(mall(a, THICK)), Vector(square_(-a, THICK))
                q = u.lerp(v, t)
                row.append((q.x, q.y, z))
            rows.append(row)
        for a, b in zip(rows, rows[1:]):
            m.grid([a, b], mat, flip=True)
        return rows
    for i in (-1, 0, 1):
        loft(PITCH * i, SPAN / 2, SPRING, 0, 1)
        for t in (.02, .34, .62, .94):
            ribs = [loft(PITCH * i, SPAN / 2, SPRING, t, t + .05, .16, STONE)]
            back = loft(PITCH * i, SPAN / 2, SPRING, t, t + .05)
            for a, b, f in ((ribs[0][0], back[0], True), (ribs[0][-1], back[-1], False)):
                m.grid([a, b], STONE, flip=f, smooth=False)
    for s in (-1, 1):
        loft(s * GATE, FOOT / 2, 1.95, -.08, 1.08)
        x, y = Vector(mall(s * PITCH, 4)).to_tuple()
        z = SPRING + SPAN / 2
        m.lathe([(.02, z - 2.2), (.02, z)], (x, y), IRON, 5)
        lantern(m, x, y, z - 3.7, 1.55)
    return m


def gates():
    """Verja de la nave central: dos hojas y montante con las armas reales, en dorado."""
    m, far, half = Mesh(), p.Detail.far, SPAN / 2 - .05
    n, beam = 13 if far else 29, 4.9
    m.box(-half, half, -.08, .08, beam, beam + .22, IRON)
    for i in range(1, n):
        x = -half + 2 * half * i / n
        thick = .035 if far else .02
        m.box(x - thick, x + thick, -.02, .02, .06, beam, IRON, "dt")
        r = math.sqrt(max(0, half ** 2 - x * x))
        if i % 2 == 0:
            m.box(x - thick, x + thick, -.02, .02, beam + .2, SPRING + r, IRON, "dt")
    for z in (.1, 1.3, 1.5, 4.3):
        m.box(-half, half, -.035, .035, z, z + .07, IRON)
    for x in (-half + .06, -.08, .08, half - .06):
        m.box(x - .07, x + .07, -.07, .07, 0, beam, IRON, "dt")
    m.tube([(half * math.cos(q), 0, SPRING + half * math.sin(q)) for q in (math.pi * i / 16 for i in range(17))], .07, IRON, 5)
    if far:
        m.lathe([(.02, 6.0), (.5, 6.3), (.6, 6.9), (.4, 7.4), (.02, 7.8)], (0, 0), GOLD, 8)
        return m
    for s in (-1, 1):
        for i in range(7):  # roleos de las hojas y del montante
            x = s * half * (i + .5) / 7
            m.tube([(x + (.18 - .13 * t) * math.cos(6.4 * t), -.03, 2.75 + s * .1 + (.42 - .3 * t) * math.sin(6.4 * t)) for t in (j / 10 for j in range(11))], .022, GOLD, 4)
            m.lathe([(.03, beam + .2), (.05, beam + .3), (.004, beam + .5)], (x, 0), GOLD, 5)
        for a, b, z in ((1.35, .5, 5.75), (1.9, .32, 6.4), (1.25, .3, 7.6)):
            m.tube([(s * a + s * b * (1 - .75 * t) * math.cos(6.6 * t), -.04, z + b * (1 - .75 * t) * math.sin(6.6 * t)) for t in (j / 14 for j in range(15))], .03, GOLD, 5)
        holder = Mesh()  # tenantes: león y unicornio
        beast(s > 0)(holder, 0)
        holder.names = [GOLD] * len(holder.names)
        m.add(holder, shift(s * .92, -.05, beam + .24) @ Matrix.Rotation(-s * .55, 4, "Z") @ Matrix.Diagonal((.92, .7, .92, 1)))
    shield = Mesh()
    shield.lathe([(.01, -.16), (.25, -.13), (.42, -.07), (.48, 0), (.42, .07), (.25, .13), (.01, .16)], (0, 0), GOLD, 20)
    m.add(shield, shift(0, -.1, 6.1) @ Matrix.Diagonal((1.05, 1, 1.35, 1)) @ Matrix.Rotation(math.pi / 2, 4, "X"))
    m.tube([(.62 * math.cos(q), -.12, 6.1 + .78 * math.sin(q)) for q in (2 * math.pi * i / 24 for i in range(25))], .07, GOLD, 6)
    m.lathe([(.26, 7.0), (.3, 7.1), (.34, 7.35), (.22, 7.6), (.05, 7.7), (.08, 7.8), (.01, 7.92)], (0, 0), GOLD, 12)
    return m


def bay(tall):
    """Vano de las alas: pilastra gigante y dos o tres plantas bajo la cornisa, más el ático."""
    m, rng, x = Mesh(), random.Random(47 + tall), BAY / 2
    if tall:  # ala izquierda desde The Mall: dos plantas altas
        ground, first, second = Hole(x, 1.08, 1.45, 4.75, .22, False), Hole(x, 1.05, 6.55, 9.95), None
    else:
        ground, first, second = Hole(x, 1.05, 1.45, 3.85), Hole(x, 1.05, 5.25, 7.3, .2, False), Hole(x, 1.0, 8.55, 9.95)
    holes = [h for h in (ground, first, second) if h]
    attic = Hole(x, 1.05, 12.7, HEAD - .05)
    k.wall(m, 0, BAY, PLINTH, NECK, 0, holes, WALL, .3)
    k.wall(m, 0, BAY, CORN, HEAD, 0, [attic], WALL, .3)
    for h in (*holes, attic):
        k.light(m, h, .22, rng, 3 if h is not attic else 2, 6 if h.spring - h.z0 > 3 else 4)
        if h is not attic:
            k.architrave(m, h, 0, .17, .07, .08 if h is second else 0) if not h.curve else k.archivolt(m, h, 0, .17, .07, False)
    hooded = ground if tall else first
    z = hooded.spring + hooded.rise + .3
    if p.Detail.far:
        m.box(x - .85, x + .85, -.3, 0, z, z + .3, STONE, "b")
    else:
        p.pediment(m, x, z, 1.45, -.1, .1, True)
        p.keystone(m, x, z - .4, z + .35, .4, -.3, 0)
        for s in (-1, 1):
            k.console(m, x + s * .68, z, 0, .5, .16, STONE, .2)
    z = 6.05 if tall else 4.35
    m.box(x - .62, x + .62, -.09, 0, z - .22, z + .22, STONE, "b")  # tablero bajo la ventana
    for s in (-1, 1):
        k.console(m, x + s * .5, z + .2, -.05, .42, .16, STONE, .2)
    m.box(x - .8, x + .8, -.22, 0, z + .24, z + .38, STONE, "b")
    m.sweep([(.12, CORN), (.12, CORN + .3), (0, CORN + .36)], [(0, 0), (BAY, 0)], STONE, caps=False)
    m.box(x - .72, x + .72, -.07, 0, attic.z0 - .12, attic.z0, STONE, "b")
    for a, b in ((0, .42), (BAY - .42, BAY)):
        q = [(b, 0), (b, -.24), (a, -.24)] if a else [(b, -.24), (b, 0)]
        plan = q[::-1] if a else [(a, -.24), *q]
        plan = [(a, 0), (a, -.24), (BAY, -.24)] if a else [(0, -.24), (b, -.24), (b, 0)]
        m.sweep([(.1, PLINTH), (.1, PLINTH + .2), (.05, PLINTH + .36), (.07, PLINTH + .44), (0, PLINTH + .5), (0, NECK - 1.2)], plan, STONE, caps=False)
        m.sweep([(0, NECK - 1.2), (.05, NECK - 1.15), (0, NECK - 1.1), (.03, NECK - .3), (.12, NECK - .2), (.12, NECK)], plan, STONE, caps=False)
    if not p.Detail.far:
        cap = Mesh()
        p.capital(cap, 0, -.24, NECK - 1.2, 1.2, 0, .84)
        m.add(cap)
    return m


def trim(side, a, b, n, edge):
    """Molduras corridas de un ala: zócalo, entablamento, cornisa y antepecho; `edge` son los paños lisos de los extremos."""
    m = Mesh()
    run = line(a, b, 0)
    m.sweep([(.4, -.6), (.4, .75), (.3, .85), (.3, PLINTH), (-.1, PLINTH)], run, STONE, caps=False)
    k.cornice(m, [(x, y - .26) for x, y in run], NECK, CORN, .85, STONE, .6, False, .52)
    shelf(m, a, b, -.26, 0, NECK)
    shelf(m, a, b, -.26, 0, CORN + .04, True)
    upper_cornice(m, run)
    parapet(m, a, b, 0, n)
    for u, v in edge:
        if v - u > .05:
            m.wall(u, v, PLINTH, NECK, 0, [], WALL, 1.2)
            m.wall(u, v, CORN, HEAD, 0, [], WALL, 1.2)
    return bend(m, side)


def basement():
    """Balaustrada baja que guarda el foso delante de las alas."""
    m = Mesh()
    m.box(0, 2.6, -.2, .2, -.6, .28, STONE, "dlr")
    rail(m, 0, 2.6, 0, .25, .85, (), .24)
    m.box(-.24, .24, -.26, .26, -.6, 1.22, STONE, "d")
    return m


def brock(gun):
    """Figura sentada en el nicho: la Navegación con un barco o la Artillería con un cañón (versión propia, simplificada)."""
    m, s = Mesh(), 2.15
    c = clay((-.75, -1.0, -.05), (.75, .5, 1.75))
    c.box((0, .1, .25), (.42, .3, .27), .05, .04)
    q = seated(c, 0, 0, 0, folds=13)
    for u in (-1, 1):
        c.limb([q(u * .17, .0, 1.08), q(u * .31, -.08, .84), q(u * .22, -.36, .72)], (.07, .062, .045), .03)
        drape(c, [(u * .16, .02, 1.12), (u * .3, .05, .8), (u * .4, -.12, .42), (u * .44, -.4, .05)], .09, .07)
    drape(c, [(-.19, -.06, 1.1), (0, -.17, .95), (.2, -.12, .7), (.34, -.2, .45)], .06, .05)
    drape(c, [(0, .1, 1.38), (.12, .16, 1.0), (.2, .16, .5)], .11, .06)
    c.cloth((0, .06, 1.0), (0, .2, .1), .3, .5, .5, 9, .03, .05)
    finish(m, c, STONE, s, [((0, -.03, 1.36), .25 if gun else -.25, "corto", None, 1.05)])
    seg = 6 if p.Detail.far else 14
    if gun:  # cañón de campaña con su rueda, al costado, y balas a los pies
        part = Mesh()
        part.lathe([(.02, -.82), (.06, -.78), (.05, -.7), (.17, -.66), (.18, -.45), (.155, -.42), (.15, 0), (.17, .02), (.17, .08), (.135, .1), (.115, .72), (.15, .76), (.15, .86), (.08, .87), (.07, .7)], (0, 0), STONE, seg)
        m.add(part, shift(.78, -1.05, .78) @ Matrix.Rotation(1.15, 4, "Y") @ Matrix.Rotation(.25, 4, "X"))
        wheel = Mesh()
        wheel.tube([(.42 * math.cos(a), 0, .42 * math.sin(a)) for a in (2 * math.pi * i / 18 for i in range(19))], .06, STONE, 6)
        for i in range(8):
            a = math.pi / 4 * i
            wheel.tube([(0, 0, 0), (.42 * math.cos(a), 0, .42 * math.sin(a))], .035, STONE, 4)
        m.add(wheel, shift(.66, -1.32, .48))
        for x, y, z in ((-.62, -1.5, .15), (-.34, -1.6, .15), (-.48, -1.55, .39)):
            p.blob(m, (x, y, z), .15, 1, seg, STONE)
    else:  # galera sobre las rodillas y globo a los pies
        hull = [[(x * 1.05, d * b * (1 - .75 * abs(x) ** 2.2), z + .16 * x * x) for x in (-.5, -.36, -.18, 0, .18, .36, .5)] for d, b, z in ((-1, .2, .3), (-1, .15, .08), (0, .02, 0), (1, .15, .08), (1, .2, .3))]
        ship = Mesh()
        ship.grid(hull, STONE)
        ship.grid(hull, STONE, flip=True)
        for x, h in ((-.26, .75), (.04, .95), (.32, .7)):
            ship.tube([(x, 0, .1), (x, 0, h)], .018, STONE, 5)
            for z0, w, t in ((.32, .2, .24), (.6, .15, .2)):
                if z0 + t < h + .05:
                    ship.grid([[(x + w * u, -.07 * (1 - u * u) - .02, z0 + t * v) for u in (-1, -.5, 0, .5, 1)] for v in (0, .5, 1)], STONE)
        m.add(ship, shift(0, -.98, 1.5))
        p.blob(m, (.8, -1.35, .36), .3, 1, seg + 4, STONE)
        m.tube([(.8 + .37 * math.cos(a), -1.35, .4 + .37 * math.sin(a)) for a in (2 * math.pi * i / 18 for i in range(19))], .035, STONE, 5)
    return m


def pavilion():
    """Testero de cada ala: almohadillado, nicho con figura y escudo, frontón, ático y pretil."""
    m, w, far = Mesh(), 6.1, p.Detail.far
    x, niche = w / 2, Hole(w / 2, 2.0, 1.9, 9.9)
    k.wall(m, 0, w, PLINTH, NECK, 0, [niche], RUSTIC, .55, STONE, 1.4, .55, .04)
    m.wall(niche.box[0], niche.box[1], 1.9, 9.9, .55, [], WALL, 2)
    m.box(x - .62, x + .62, .4, .55, 4.6, 7.2, WALL, "b")
    ring = [(0, 3), (0, 0), (w, 0), (w, .8)]  # el costado de fuera (x = w) lo cierra el paño lateral
    m.sweep([(.4, -.6), (.4, .75), (.3, .85), (.3, PLINTH), (-.1, PLINTH)], ring, STONE)
    for a, turn, back in ((0, 1, 4), (w, -1, .8)):  # costados del testero
        for z0, z1 in ((PLINTH, NECK), (CORN, EAVE)):
            q = [(a, back, z0), (a, 0, z0), (a, 0, z1), (a, back, z1)]
            m.face(q if turn > 0 else q[::-1], WALL)
    # peana y frontón curvo bajo la figura
    m.box(x - 1.25, x + 1.25, -.95, .55, 1.45, 1.9, STONE, "b")
    m.box(x - .55, x + .55, -.75, .1, -.6, 1.45, STONE, "db")
    p.pediment(m, x, 1.2, 2.3, -.85, .8, True)
    for s in (-1, 1):
        k.console(m, x + s * .95, 1.45, 0, .9, .8, STONE, .34)
    p.cartouche(m, x, 8.3, .4, 1.9, 1.6)
    if not far:  # corona y laurel alrededor del escudo
        m.lathe([(.2, 9.25), (.24, 9.32), (.24, 9.42), (.34, 9.62), (.24, 9.8), (.05, 9.86), (.07, 9.94), (.01, 10.02)], (x, .22), STONE, 12)
        for q in range(5):
            p.blob(m, (x + (q - 2) * .11, .22 - .24 * math.cos((q - 2) * .5), 9.5), .055, 1.2, 6)
        wreath = Mesh()
        leafy(wreath, .74, .15, STONE, 30)
        m.add(wreath, shift(x, .3, 8.25) @ Matrix.Diagonal((1.02, 1, 1.3, 1)))
        k.swag(m, x - .8, x + .8, 7.25, .42, STONE, .3, .12)
    k.cornice(m, ring, NECK, CORN, .85, STONE, .6, False, .52)
    m.face([(-.0, 0, CORN + .03), (w, 0, CORN + .03), (w, .8, CORN + .03), (0, 4, CORN + .03)], STONE)
    gable(m, x, CORN, w / 2 + .35, 1.95, -.05, .3)
    m.wall(0, w, CORN, EAVE, 0, [], WALL, 1.4)
    upper_cornice(m, ring)
    m.sweep([(.05, EAVE), (.05, 16.0), (-.05, 16.1), (-.05, 17.2), (.03, 17.25), (.03, 17.4), (-.5, 17.45)], ring, STONE)
    m.box(x - 1.6, x + 1.6, -.2, 3.6, EAVE, 18.2, STONE, "db")
    m.box(x - 1.75, x + 1.75, -.36, 3.75, 18.2, 18.5, STONE)
    k.panel(m, x - 1.35, x + 1.35, 16.3, 18.0, -.2)
    p.cartouche(m, x, 17.15, -.2, 1.3, 1.5)
    m.face([(.4, .4, 17.42), (w + .5, .4, 17.42), (w + .9, 3, 17.42), (.4, 3, 17.42)], LEAD)
    return m


def lamp():
    """Farola de cinco faroles delante de los pasos de peatones."""
    m = Mesh()
    m.lathe([(.42, 0), (.42, .25), (.3, .4), (.26, 1.0), (.32, 1.15), (.14, 1.4), (.1, 3.6), (.15, 3.7), (.085, 3.9), (.07, 5.9), (.13, 6.0)], (0, 0), IRON, 8 if p.Detail.far else 12)
    for a in range(4):
        c = math.pi / 2 * a + math.pi / 4
        o = Vector((math.cos(c), math.sin(c), 0))
        m.tube([o * .06 + Vector((0, 0, 5.0)), o * .5 + Vector((0, 0, 4.9)), o * .8 + Vector((0, 0, 5.2))], .035, IRON, 5)
        lantern(m, *(o * .8).to_tuple()[:2], 5.4, .8)
    lantern(m, 0, 0, 6.3, 1.0)
    return m


def link(length=15.3, w=6.0, base=-3, top=6.9):
    """Puente sobre Spring Gardens hasta el Old Admiralty. X hacia fuera del ala, Y a lo ancho."""
    m = Mesh()
    for turn in (0, 1):
        f = Mesh()
        h = Hole(length / 2 - .4, 9.4, base, 1.3, 3.0, False)
        win = Hole(2.0, .9, 4.4, 5.5)
        rng = random.Random(5)
        k.wall(f, 0, length, base, top - .9, 0, [h, win], WALL, .6, STONE, 1.4)
        k.light(f, win, .25, rng, 2, 2)
        k.architrave(f, win, 0, .14, .06)
        r = (4.7 ** 2 + 3 ** 2) / 6
        cz, q0, n = 4.3 - r, math.asin(4.7 / r), 15
        for i in range(n):  # dovelas radiales hasta la imposta
            a, b = -q0 + 2 * q0 * i / n, -q0 + 2 * q0 * (i + 1) / n
            deep = .95 if i % 2 else 1.25
            at = lambda q, rr: (h.x + rr * math.sin(q), cz + rr * math.cos(q))  # noqa: E731
            f.polygon([at(a + .004, r), at(b - .004, r), at(b - .004, r + deep), at(a + .004, r + deep)], -.09, .02, RUSTIC)
        k.cornice(f, [(0, 0), (length, 0)], top - 1.0, top, .4, STONE, 0, False, .35)
        f.sweep([(-.02, top), (-.02, top + .9), (.06, top + .95), (.06, top + 1.1), (-.35, top + 1.1), (-.35, top)], [(0, 0), (length, 0)], STONE, caps=False)
        m.add(f, shift() if not turn else shift(length, w) @ Matrix.Rotation(math.pi, 4, "Z"))
    arc = k.segment(length / 2 - .4, 1.3, 4.7, 3.0, 14)
    m.grid([[(x, .6, z) for x, z in arc], [(x, w - .6, z) for x, z in arc]], WALL, flip=True)
    for x, turn in ((arc[0][0], 1), (arc[-1][0], 0)):
        q = [(x, .6, base), (x, w - .6, base), (x, w - .6, 1.3), (x, .6, 1.3)]
        m.face(q if turn else q[::-1], WALL)
    m.face([(0, 0, top + .1), (length, 0, top + .1), (length, w, top + .1), (0, w, top + .1)], LEAD)
    return m


def bow(r=2.9):
    """Cuerpo redondo de escalera del costado (planta de Overture; alzado estimado)."""
    m, w = Mesh(), math.pi * 2.9
    rng = random.Random(3)
    holes = [Hole(w * t, .85, z, z + h) for t in (.2, .5, .8) for z, h in ((1.6, 2.2), (5.2, 2.2), (8.4, 1.4))]
    k.wall(m, 0, w, -.6, NECK, 0, holes, WALL, .25, STONE, .7)
    for h in holes:
        k.light(m, h, .18, rng, 2, 4)
    run = line(0, w, 0, .7)
    m.sweep([(.3, -.6), (.3, PLINTH - .1), (0, PLINTH)], run, STONE, caps=False)
    k.cornice(m, run, NECK, CORN, .7, STONE, 0, False, .52)
    m.sweep([(-.05, CORN), (-.05, CORN + .9), (.05, CORN + 1), (-.3, CORN + 1.05)], run, STONE, caps=False)
    m.verts = [(r - (r - y) * math.cos(x / r) - r, -(r - y) * math.sin(x / r), z) for x, y, z in m.verts]
    m.face([(r * math.cos(math.pi + math.pi * i / 12), r * math.sin(math.pi + math.pi * i / 12), CORN + .5) for i in range(13)], LEAD)
    return m


def flank_trim(w):
    m = Mesh()
    run = [(-.35, 0), (w + .35, 0)]  # se solapa con el paño vecino para cerrar la esquina
    m.sweep([(.4, -.6), (.4, .75), (.3, .85), (.3, PLINTH), (-.1, PLINTH)], run, STONE)
    k.cornice(m, [(x, -.26) for x, _ in run], NECK, CORN, .85, STONE, .6, False, .52)
    shelf(m, -.35, w + .35, -.26, 0, NECK, step=99)
    shelf(m, -.35, w + .35, -.26, 0, CORN + .04, True, step=99)
    upper_cornice(m, run)
    m.sweep([(0, EAVE), (0, PAR - .2), (.08, PAR - .15), (.08, PAR), (-.35, PAR + .05), (-.35, EAVE)], run, STONE)
    return m


def roofs():
    m = Mesh()
    outer = [mall(s) for s in range(-31, 32, 3)] + [(24.4, -19.0), (30.4, -19.0), (48.1, 25.2), (46.2, 28.9), (25.8, 36.1), (20.6, 32.1)] + [square_(s) for s in range(-35, 33, 3)] + [(-28.5, 22.7), (-47.7, 1.9), (-30.4, -19.0), (-24.4, -19.0)]
    plan = g.Plan((0, 1000), (100, 1000), 100)
    m.add(g.flat_roof(plan, [(x, 1000 - y) for x, y in outer], [], EAVE + .05), shift())
    for ring in ROOFS:
        area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(ring, ring[1:] + ring[:1]))
        ring = ring if area > 0 else ring[::-1]
        m.sweep([(.4, EAVE), (.4, EAVE + .5), (-2.2, 18.0), (-2.2, 18.2), (-2.4, 18.2)], ring, SLATE, closed=True)
        m.add(g.flat_roof(plan, [(x, 1000 - y) for x, y in inset(ring, 2.35)], [], 18.2), shift())
    # cubierta del centro, entre los dos muros de inscripción
    for a, b in zip(range(-15, 15, 3), range(-12, 18, 3)):
        q = [mall(a, 1.6), mall(b, 1.6), square_(-b, 1.6), square_(-a, 1.6)]
        m.face([(x, y, TOP + .3) for x, y in q], LEAD)
    for s in (-1, 1):
        q = [mall(s * HALF, 4.9), square_(-s * HALF, 4.9)]
        q = q if s > 0 else q[::-1]
        m.face([(*q[0], EAVE), (*q[1], EAVE), (*q[1], CROWN), (*q[0], CROWN)], WALL)
    for x, y, along in ((21, -2, True), (28.5, -8, True), (24, 20, True), (30, 28, False), (37, 9, True), (40, 24, False), (-21, 0, True), (-28, -8, True), (-37, 3, True), (-27, 12, True)):
        k.chimney(m, x, y, 17, 20.6, 2.4, 1.1, STONE, 4, along)
    x, y = mall(0, 4)
    m.lathe([(.35, TOP), (.3, TOP + .6), (.12, TOP + 1), (.1, 34), (.18, 34.1), (.02, 34.5)], (x, y), "blanco", 8)
    jack(m, x + .15, y, 31.2, 3.9, 1.95)
    return m


def build(define, put):
    exact, raw = define, g.Kit(define, put)

    def define(name, m, at):
        exact(name, lift(m), at)
    add = g.Kit(define, put)
    define("centro", centre(True), shift())
    define("centro_plaza", centre(False), shift())
    define("bovedas", tunnels(), shift())
    define("verja", gates(), shift(0, 4.2))
    # alas: vanos rectos sobre cuerdas de la curva
    for side, spans in ((mall, ((-33.3, -HALF, True), (HALF, 33.3, False))), (square_, ((-35.9, -HALF, False), (HALF, 32.4, True)))):
        for a, b, tall in spans:
            n = int((b - a - .4) / BAY)
            near = -HALF if a < 0 else HALF
            s = -1 if a < 0 else 1
            for i in range(n):
                u, v = sorted((near + s * BAY * i, near + s * BAY * (i + 1)))
                add("vano_alto" if tall else "vano_tres", (lambda t: lambda: bay(t))(tall), chord(side, u, v))
            end = near + s * BAY * n
            define(f"molduras_{'mall' if side is mall else 'plaza'}_{'i' if s < 0 else 'd'}", trim(side, a, b, n, [tuple(sorted((end, b if s > 0 else a)))]), shift())
            if side is mall:
                for i in range(4):
                    u = near + s * (1.9 + 3 * i + (0 if s > 0 else 2.6))
                    x, y = side(u, -2.3)
                    x1, y1 = side(u + 2.6, -2.3)
                    add("foso", basement, Matrix.Translation((x, y, 0)) @ Matrix.Rotation(math.atan2(y1 - y, x1 - x), 4, "Z"))
    for x, gun in ((-30.5, False), (24.4, True)):
        add("testero", pavilion, shift(x + (0 if gun else 6.1), -19.1, mirror=not gun))
        exact("artilleria" if gun else "navegacion", brock(gun), shift(x + 3.05, -19.1 + .15, 2.23))
    for s in (-1, 1):
        raw("farola", lamp, shift(*mall(s * 11.6, -3.6)))
    # costados: vanos rectos
    ends = [((30.5, -19.1), (48.2, 25.2)), ((48.2, 25.2), (46.3, 29.0)), ((46.3, 29.0), (25.8, 36.2)), ((25.8, 36.2), (20.7, 32.2)), ((-27.5, 23.1), (-28.5, 22.8)), ((-28.5, 22.8), (-47.8, 1.9)), ((-47.8, 1.9), (-30.5, -19.1))]
    for i, (a, b) in enumerate(ends):
        a, b = Vector(a), Vector(b)
        d = b - a
        at = Matrix.Translation((a.x, a.y, 0)) @ Matrix.Rotation(math.atan2(d.y, d.x), 4, "Z")
        lead = 4.0 if i in (0,) else 0
        define(f"costado_{i}", flank_trim(d.length), at)
        n = max(1, round((d.length - lead - (4 if i == 6 else 0)) / 2.75)) if d.length > 2 else 0
        w = (d.length - lead - (4 if i == 6 else 0)) / n if n else 0
        for j in range(n):
            add("vano_tres", lambda: bay(False), at @ shift(lead + w * j) @ Matrix.Diagonal((w / BAY, 1, 1, 1)))
        if lead or i == 6:
            m = Mesh()
            u = 0 if lead else d.length - 4
            for z0, z1 in ((PLINTH, NECK), (CORN, HEAD)):
                m.wall(u, u + 4, z0, z1, 0, [], WALL, 1.4)
            define(f"liso_{i}", m, at)
        if not n:
            m = Mesh()
            m.wall(0, d.length, PLINTH, HEAD, 0, [], WALL, 2)
            define(f"liso_{i}", m, at)
        if i == 0:
            exact("puente", link(), at @ shift(32.2, 0) @ Matrix.Rotation(-math.pi / 2, 4, "Z"))
            define("escalera", bow(), at @ shift(23.3 + 2.9, 0))
    define("cubiertas", roofs(), shift())
