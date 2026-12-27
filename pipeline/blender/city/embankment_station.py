"""Estación de metro de Embankment (H. W. Ford, 1914): edificio bajo de ladrillo y piedra con dos entradas.

Local: X a lo largo de Victoria Embankment hacia el norte, Y hacia dentro (Villiers Street queda en Y=26,7), Z en metros ODN.
Medido en Overture y LiDAR: planta, cubiertas, linterna y extensión de la marquesina. Documentado: autor, fecha, estilo neogeorgiano,
simetría, ladrillo con piedra y dos entradas. El dibujo de las fachadas es estimado: no se ha podido consultar ninguna foto.
"""
import math
import random

from mathutils import Matrix

import kit
import parts as p
from mesh import Mesh
from parts import LEAD, STONE, shift

BRICK, GLASS = "ladrillo_rojo", "escaparate"
BASE, GROUND, HEAD, SPRING, FRIEZE, ROOF, TOP = 3.6, 4.6, 7.7, 8.25, 9.75, 10.0, 11.0


def front(w, side, n, wide, canopy, seed):
    """Entrada simétrica: `n` huecos centrales con luneto, orden dórico y cuerpos laterales de ladrillo de ancho `side`."""
    m, rng = Mesh(), random.Random(seed)
    span = (w - 2 * side) / n
    xs = [side + span * (i + .5) for i in range(n)]
    doors = [kit.Hole(x, wide, BASE, HEAD) for x in xs]
    fans = [kit.Hole(x, wide, SPRING - .1, SPRING, min(wide / 2, 1.18)) for x in xs]
    kit.wall(m, side, w - side, BASE, SPRING - .15, 0, doors, STONE, 1.2, STONE)
    kit.wall(m, side, w - side, SPRING - .15, FRIEZE, 0, fans, STONE, .3, STONE)
    for h in doors:
        a, b, z0, z1 = h.box
        m.face([(a, 1.2, z0), (b, 1.2, z0), (b, 1.2, z1), (a, 1.2, z1)], "interior")
        m.box(a, b, .9, 1.0, 7.1, HEAD, "panel_gris", "b")
    for h in fans:
        kit.archivolt(m, h, 0, .2, .08)
        m.face([(x, .2, z) for x, z in [(h.box[0], h.z0), (h.box[1], h.z0), *reversed(h.curve)]], GLASS)
        if not p.Detail.far:
            for k in range(1, 6):
                t = math.pi * k / 6
                m.tube([(h.x + .3 * math.cos(t), .16, h.z0 + .3 * math.sin(t)), (h.x + wide / 2 * math.cos(t), .16, h.z0 + (h.rise + .1) * math.sin(t))], .025, "blanco", 4)
            kit.ring(m, h.x, h.z0, .3, .3, .05, .13, .05, "blanco")
    for i in range(n + 1):
        kit.shaft(m, side + span * i, 0, GROUND, FRIEZE, .62, .2, STONE, .32)
    for x0, s in ((0, 1), (w - side, -1)):  # cuerpos laterales
        c = x0 + side / 2
        hole = kit.Hole(c, min(1.3, side * .5), 5.9, 8.4)
        kit.wall(m, x0, x0 + side, BASE, FRIEZE, .12, [hole], BRICK, .25, STONE)
        kit.light(m, hole, .25, rng, 3, 4)
        kit.architrave(m, hole, .12, .15, .07)
        p.keystone(m, c, 8.4, 8.85, .3, 0, .12)
        m.sweep([(.1, BASE), (.1, 5.2), (.03, 5.3), (0, 5.32)], [(x0, .12), (x0 + side, .12)], STONE, caps=False)
        edge = 0 if s > 0 else w
        kit.quoins(m, edge, -s, 5.35, FRIEZE - .05, .12, STONE, .42, .06, (.4, .62))
    path = [(0, 0), (w, 0)]
    kit.cornice(m, path, FRIEZE - .15, 10.45, .5, STONE, 0, True, .42)
    m.sweep([(0, 10.45), (0, TOP - .15), (.08, TOP - .12), (.08, TOP), (-.35, TOP)], path, STONE)
    # paño central del pretil, algo más alto
    c0, c1 = side + span * (n // 2), side + span * (n // 2 + 1)
    m.box(c0, c1, -.08, .3, 10.45, TOP + .45, STONE, "d")
    m.box(c0 - .08, c1 + .08, -.16, .38, TOP + .45, TOP + .58, STONE)
    if canopy:
        a, b, out = side - .5, w - side + .5, canopy
        m.box(a, b, -out, 0, 7.78, 7.86, "panel_gris", "b")
        m.box(a, b, -out - .03, -out + .05, 7.62, 8.02, "panel_azul", "")
        m.box(a - .03, a + .05, -out, 0, 7.62, 8.02, "panel_azul", "fb")
        m.box(b - .05, b + .03, -out, 0, 7.62, 8.02, "panel_azul", "fb")
        k = round((b - a) / 2.4)
        for i in range(k + 1):
            x = a + .1 + (b - a - .2) * i / k
            m.tube([(x, -out + .15, 8.0), (x, 0, 9.4)], .02, "hierro", 4)
    return m


def lantern():
    m = Mesh()
    a, b, c, d, z = 12.8, 19.2, 3.0, 9.4, 13.0
    m.box(a, b, c, d, ROOF, z, "blanco", "dt")
    for q, w in ((shift(a, c), b - a), (Matrix.Translation((b, c, 0)) @ Matrix.Rotation(math.pi / 2, 4, "Z"), d - c), (Matrix.Translation((b, d, 0)) @ Matrix.Rotation(math.pi, 4, "Z"), b - a), (Matrix.Translation((a, d, 0)) @ Matrix.Rotation(-math.pi / 2, 4, "Z"), d - c)):
        part = Mesh()
        n = 5
        for i in range(n):
            x0, x1 = w * i / n + .12, w * (i + 1) / n - .12
            part.box(x0, x1, -.03, 0, ROOF + .9, z - .25, GLASS, "b")
        m.add(part, q)
    e, r = .3, 1.6
    low = [(a - e, c - e), (b + e, c - e), (b + e, d + e), (a - e, d + e)]
    high = [(a + r, c + r), (b - r, c + r), (b - r, d - r), (a + r, d - r)]
    for i in range(4):
        k = (i + 1) % 4
        m.face([(*low[i], z), (*low[k], z), (*high[k], z + .62), (*high[i], z + .62)], LEAD)
    m.face([(*q, z + .62) for q in high], LEAD)
    m.face([(*q, z) for q in low[::-1]], "blanco")
    return m


def body():
    """Muros lisos y azoteas: el cuerpo principal, el bajo del norte y el que queda bajo la escalera del puente."""
    m = Mesh()
    main = [(2.2, .1), (24.4, .1), (24.4, 23.6), (4.7, 23.6), (3.4, 17.7)]
    for i, (a, b) in enumerate(zip(main, main[1:] + main[:1])):
        if i == 2:
            continue  # frente a Villiers Street
        if i != 0:
            m.face([(*a, BASE), (*b, BASE), (*b, 10.6), (*a, 10.6)], BRICK)
        else:
            m.face([(2.2, .1, BASE), (8, .1, BASE), (8, .1, 10.6), (2.2, .1, 10.6)], BRICK)
    m.sweep([(0, 10.5), (.1, 10.55), (.1, 10.7), (-.3, 10.7)], main, STONE, closed=True, caps=False)
    m.face([(x, y, ROOF) for x, y in main], LEAD)
    inner = [(2.4, .3), (24.2, .3), (24.2, 23.4), (4.9, 23.4), (3.6, 17.7)]
    for a, b in zip(inner[1:] + inner[:1], inner):
        m.face([(*a, ROOF), (*b, ROOF), (*b, 10.7), (*a, 10.7)], BRICK)
    low = [(24.4, 1.8), (28.3, 1.8), (28.8, 22.7), (24.4, 22.7)]
    kit.body(m, low, BASE, 8.6, BRICK, LEAD, (3,))
    m.sweep([(0, 8.4), (.08, 8.45), (.08, 8.62), (-.25, 8.62)], low[:3] + [(24.4, 22.7)], STONE, caps=False)
    for x, y, s in ((6, 8, 1.6), (6, 15, 1.4), (21.6, 14, 1.5)):  # maquinaria de azotea
        m.box(x - s, x + s, y - .8, y + .8, ROOF, ROOF + 1.1, "panel_gris", "d")
    # testeros del cuerpo que avanza hacia Villiers Street
    for x, s in ((12.4, 1), (20.9, -1)):
        q = [(x, 23.6), (x, 26.7)]
        a, b = q if s < 0 else q[::-1]
        m.face([(*a, BASE), (*b, BASE), (*b, TOP), (*a, TOP)], BRICK)
    m.face([(12.4, 23.5, ROOF + .1), (20.9, 23.5, ROOF + .1), (20.9, 26.6, ROOF + .1), (12.4, 26.6, ROOF + .1)], LEAD)
    # quiosco junto a la entrada del río
    kiosk = [(7.4, -4.7), (11.0, -4.9), (10.9, 0), (7.3, 0)]
    kit.body(m, kiosk, BASE, 6.8, STONE, LEAD, (2,))
    m.sweep([(0, 6.5), (.15, 6.6), (.15, 6.85), (-.2, 6.85)], [kiosk[3], *kiosk[:3]], STONE, caps=False)
    m.box(7.7, 10.7, -4.94, -4.7, 5.5, 6.4, GLASS, "b")
    return m


def build(define, put):
    define("frente_rio", front(16.4, 2.6, 3, 2.7, 2.9, 3), shift(8.0, 0))
    west = Matrix.Translation((24.4, 23.6, 0)) @ Matrix.Rotation(math.pi, 4, "Z")
    define("frente_villiers", front(8.5, .75, 3, 1.8, 1.8, 4), Matrix.Translation((20.9, 26.7, 0)) @ Matrix.Rotation(math.pi, 4, "Z"))
    wing = Mesh()
    rng = random.Random(8)
    for x0, x1 in ((0, 3.5), (12.0, 19.6)):  # alas de ladrillo a los lados
        n = max(1, round((x1 - x0) / 3))
        holes = [kit.Hole(x0 + (x1 - x0) * (i + .5) / n, 1.3, 6.2, 8.7) for i in range(n)]
        kit.wall(wing, x0, x1, BASE, 10.6, -.06, holes, BRICK, .25, STONE)
        for h in holes:
            kit.light(wing, h, .1, rng, 3, 4)
            kit.architrave(wing, h, -.06, .15, .07)
        wing.sweep([(.1, BASE), (.1, 5.6), (0, 5.7)], [(x0, -.06), (x1, -.06)], STONE, caps=False)
        kit.string(wing, [(x0, -.06), (x1, -.06)], 9.6, .16, .3)
    define("alas_villiers", wing, west)
    define("linterna", lantern(), shift())
    define("cuerpo", body(), shift())
