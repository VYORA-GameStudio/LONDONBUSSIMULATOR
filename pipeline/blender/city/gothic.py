"""Piezas del gótico perpendicular del Palacio de Westminster (Barry y Pugin): vanos, paños calados, estribos, torrecillas y agujas.

Fachada local: X a lo largo, Z arriba y el exterior hacia -Y, como en `mesh.py`.
"""
import math

from mathutils import Matrix

from mesh import Mesh
from parts import DARK, GLASS, STONE, WALL, Detail

IRON_ROOF, GOLD = "teja_hierro", "dorado"
C8 = math.cos(math.pi / 8)


def far():
    return Detail.far


def octagon(x, y, r):
    """Ochavo con una cara hacia cada eje; `r` es la apotema."""
    return [(x + r / C8 * math.cos(math.pi / 8 + i * math.pi / 4), y + r / C8 * math.sin(math.pi / 8 + i * math.pi / 4)) for i in range(8)]


def octa(m, x, y, profile, mat=STONE):
    """Cuerpo ochavado de perfil [(apotema, z)], con aristas vivas."""
    for (r0, z0), (r1, z1) in zip(profile, profile[1:]):
        a, b = octagon(x, y, r0), octagon(x, y, r1)
        for i in range(8):
            j = (i + 1) % 8
            m.face([(*a[i], z0), (*a[j], z0), (*b[j], z1), (*b[i], z1)], mat)


def around(m, x, y, r, build, sides=8):
    """Repite una cara plana (centrada en X=0) alrededor de un cuerpo de apotema `r`."""
    for i in range(sides):
        f = Mesh()
        if build(f, i) is not False:
            m.add(f, Matrix.Translation((x, y, 0)) @ Matrix.Rotation(i * 2 * math.pi / sides, 4, "Z") @ Matrix.Translation((0, -r, 0)))


def crocket(m, x, y, z, s, mat=STONE):
    """Brote de cardina: un octaedro."""
    p = [(x + s, y, z), (x, y + s, z), (x - s, y, z), (x, y - s, z)]
    for a, b in zip(p, p[1:] + p[:1]):
        m.face([a, b, (x, y, z + s * 1.3)], mat)
        m.face([b, a, (x, y, z - s)], mat)


def spirelet(m, x, y, z, h, r, tip=STONE, rows=5):
    """Aguja conopial con cardinas y florón."""
    line = [(r, 0), (r * 1.12, .02), (r * 1.12, .06), (r * .9, .08), (r * .78, .2), (r * .56, .36), (r * .36, .52), (r * .2, .7), (r * .1, .86), (r * .07, .9)]
    octa(m, x, y, [(q, z + h * t) for q, t in line])
    knob = min(.32, r * .24)
    octa(m, x, y, [(r * .06, z + h * .9), (knob, z + h * .925), (knob, z + h * .95), (r * .05, z + h * .965), (.01, z + h)], tip)
    if far():
        return
    for i in range(8):
        q = math.pi / 8 + i * math.pi / 4
        for k in range(rows):
            t = .14 + .66 * k / max(1, rows - 1)
            (r0, t0), (r1, t1) = next((a, b) for a, b in zip(line, line[1:]) if a[1] <= t <= b[1])
            rr = (r0 + (r1 - r0) * (t - t0) / (t1 - t0)) / C8 + r * .05
            crocket(m, x + rr * math.cos(q), y + rr * math.sin(q), z + h * t, min(.26, r * .13))


def pointed(x, half, spring, rise, n=6):
    """Arco apuntado de cuatro centros, de izquierda a derecha: curvo en los riñones y con punta en la clave."""
    n = 3 if far() else n
    left = []
    for i in range(n):
        t = math.pi / 2 * (i / n) ** 1.15
        u = math.cos(t)
        left.append((x - half * u, spring + rise * (.58 * math.sin(t) + .42 * (1 - u))))
    return left + [(x, spring + rise)] + [(2 * x - a, b) for a, b in left[::-1]]


def bar(m, x0, x1, y0, y1, z0, z1, mat=STONE):
    m.box(x0, x1, y0, y1, z0, z1, mat, "btd")


def frame(m, x0, x1, z0, z1, y, t=.09, d=.06, mat=STONE):
    """Recuadro en resalte."""
    for a, b, c, e in ((x0, x0 + t, z0, z1), (x1 - t, x1, z0, z1), (x0 + t, x1 - t, z0, z0 + t), (x0 + t, x1 - t, z1 - t, z1)):
        m.box(a, b, y - d, y, c, e, mat, "b")


def light_head(m, x0, x1, z, y, d, mat=STONE):
    """Cabeza trilobulada de una luz: dos enjutas con una punta."""
    w, h = x1 - x0, (x1 - x0) * .75
    for s, a in ((1, x0), (-1, x1)):
        q = [(a, z), (a, z - h), (a + s * w * .1, z - h * .55), (a + s * w * .3, z - h * .5), (a + s * w * .26, z - h * .22), (a + s * w * .5, z)]
        q = [(b, y, c) for b, c in q]
        m.face(q if s < 0 else q[::-1], mat)


def panes(m, x0, x1, z0, z1, y, lights, transoms=(), depth=.3, heads=True):
    """Ventana de piedra de varias luces, hundida `depth`. Los travesaños repiten la cabeza trilobulada."""
    g = y + depth
    m.face([(x0, g, z0), (x1, g, z0), (x1, g, z1), (x0, g, z1)], GLASS)
    m.face([(x0, g + .25, z0), (x1, g + .25, z0), (x1, g + .25, z1), (x0, g + .25, z1)], DARK)
    w = (x1 - x0) / lights
    if far():
        for i in range(2, lights, 2):
            bar(m, x0 + w * i - .07, x0 + w * i + .07, y + .1, g, z0, z1)
        return
    for i in range(1, lights):
        t = .085 if i * 2 == lights else .055
        bar(m, x0 + w * i - t, x0 + w * i + t, g - .16, g, z0, z1)
    tops = [*transoms, z1]
    for z in tops:
        if z < z1:
            m.box(x0, x1, y + .1, g, z - .07, z + .07, STONE, "blr")
        for i in range(lights) if heads else ():
            light_head(m, x0 + w * i + .05, x0 + w * (i + 1) - .05, z - (.07 if z < z1 else 0), g - .06, .05)
    for z in (z0 + (b - z0) * k / 4 for b in tops[:1] for k in (1, 2, 3)):  # varillas de plomo
        m.box(x0, x1, g - .03, g, z - .012, z + .012, DARK, "blr")


def wall_with(m, x0, x1, z0, z1, y, holes, depth=.3, mat=STONE, cell=1.3):
    """Muro con huecos rectos (x0, x1, z0, z1) y sus derrames."""
    m.wall(x0, x1, z0, z1, y, holes, mat, 12 if far() else cell)
    for h in holes:
        m.reveal(h, y, depth, STONE)


def tracery(m, x, half, z0, spring, rise, y, x0, x1, top, lights, transoms=(), depth=.45, mat=STONE, crown=True, door=None):
    """Gran ventana apuntada en un paño de muro (x0..x1, z0..top): luces, travesaños, tracería y arquivolta. Con `door` es una puerta de ese material."""
    curve = pointed(x, half, spring, rise)
    apex = spring + rise
    m.wall(x0, x1, z0, top, y, [(x - half, x + half, z0, apex)], mat, 12 if far() else 1.4)
    g = y + depth
    for (ax, az), (bx, bz) in zip(curve, curve[1:]):
        m.face([(ax, y, az), (bx, y, bz), (bx, y, apex), (ax, y, apex)], mat)
        m.face([(ax, y, az), (ax, g, az), (bx, g, bz), (bx, y, bz)], STONE)
    m.face([(x - half, y, z0), (x - half, g, z0), (x - half, g, spring), (x - half, y, spring)], STONE)
    m.face([(x + half, y, spring), (x + half, g, spring), (x + half, g, z0), (x + half, y, z0)], STONE)
    m.face([(x - half, y, z0), (x + half, y, z0), (x + half, g, z0), (x - half, g, z0)], STONE)
    for d, name in (((0, door),) if door else ((0, GLASS), (.3, DARK))):
        m.face([(x - half, g + d, z0), (x + half, g + d, z0)] + [(a, g + d, b) for a, b in curve[::-1]], name)

    def height(q):
        """Altura del arco en la abscisa q."""
        for (ax, az), (bx, bz) in zip(curve, curve[1:]):
            if ax <= q <= bx and bx > ax:
                return az + (bz - az) * (q - ax) / (bx - ax)
        return spring
    w = 2 * half / lights
    for i in range(1, 0 if door else lights, 2 if far() else 1):
        q = x - half + w * i
        t = .075 if i % 3 else .11
        bar(m, q - t, q + t, max(y + .1, g - .2), g, z0, height(q))
    if far():
        return
    for z in () if door else transoms:
        m.box(x - half, x + half, max(y + .12, g - .18), g, z - .08, z + .08, STONE, "blr")
    for z in () if door else (*transoms, spring):
        for i in range(lights):
            light_head(m, x - half + w * i + .07, x - half + w * (i + 1) - .07, z - .06, g - .08, .05)
    # tracería: hileras de luces menores que siguen el arco
    for level in () if door else range(1, 5):
        z = spring + rise * level / 5
        for i in range(lights * 2):
            a, b = x - half + w * i / 2, x - half + w * (i + 1) / 2
            if height(a) > z + .1 and height(b) > z + .1:
                light_head(m, a + .04, b - .04, z, g - .08, .04)
                if i % 2:
                    bar(m, a - .035, a + .035, g - .1, g, z - rise / 5, z)
    if crown:
        ring = [(x - half, z0), *curve, (x + half, z0)]
        for w0, w1, d in ((0, .16, .05), (.16, .34, .12)):
            grow = [(a + (a - x) * w0 / half, b + (b > spring) * w0 * 1.3) for a, b in ring], [(a + (a - x) * w1 / half, b + (b > spring) * w1 * 1.3) for a, b in ring]
            for (p, q), (r, s) in zip(zip(*grow), list(zip(*grow))[1:]):
                m.face([(p[0], y - d, p[1]), (r[0], y - d, r[1]), (s[0], y - d, s[1]), (q[0], y - d, q[1])], STONE)
                m.face([(q[0], y - d, q[1]), (s[0], y - d, s[1]), (s[0], y, s[1]), (q[0], y, q[1])], STONE)


def band(m, x0, x1, z0, z1, y, n):
    """Faja tallada entre pisos: molduras y recuadros con escudos o cuadrifolios."""
    path = [(x0, y), (x1, y)]
    m.sweep([(0, z0), (.1, z0 + .04), (.12, z0 + .13), (.02, z0 + .2), (.02, z1 - .2), (.12, z1 - .12), (.16, z1 - .03), (0, z1)], path, STONE, caps=False)
    if far():
        return
    w, a, b = (x1 - x0) / n, z0 + .24, z1 - .24
    for i in range(n):
        c, s = x0 + w * (i + .5), min(w, b - a) * .42
        frame(m, c - w / 2 + .04, c + w / 2 - .04, a, b, y - .02, .06, .05)
        rows = [[(c + s * r * math.cos(q), y - .02 - d, (a + b) / 2 + s * r * math.sin(q)) for q in (2 * math.pi * k / 8 + .39 for k in range(8))] for r, d in ((.95, .0), (.8, .08), (.45, .03), (.03, .1))]
        m.grid(rows, STONE, close=True)


def strips(m, x0, x1, z0, z1, y, n, d=.06):
    """Paño de nervios verticales con cabezas trilobuladas."""
    if far():
        return
    w = (x1 - x0) / n
    for i in range(n + 1):
        bar(m, x0 + w * i - .035, x0 + w * i + .035, y - d, y, z0, z1)
    for i in range(n):
        light_head(m, x0 + w * i + .035, x0 + w * (i + 1) - .035, z1, y - d * .8, .03)


def parapet(m, x0, x1, z, y, n, h=1.5):
    """Antepecho calado con almenas rematadas en gablete."""
    m.sweep([(.1, z), (.14, z + .1), (.04, z + .16), (.04, z + h * .55), (.1, z + h * .6), (-.2, z + h * .62), (-.2, z)], [(x0, y), (x1, y)], STONE, caps=False)
    w = (x1 - x0) / n
    for i in range(n):
        c, s = x0 + w * (i + .5), w * .27
        m.polygon([(c - s, z + h * .6), (c + s, z + h * .6), (c + s, z + h * .95), (c, z + h * 1.35), (c - s, z + h * .95)], y - .06, y + .14, STONE, True)
        if not far():
            crocket(m, c, y + .04, z + h * 1.42, .1)
            frame(m, c - w * .42, c + w * .42, z + .2, z + h * .54, y - .04, .05, .05)


def buttress(m, x, z1, r=.52, y=-.12, top=6.6, bands=(6, 12.1, 17.6)):
    """Estribo ochavado con pináculo, entre vano y vano."""
    octa(m, x, y, [(r * 1.35, -2.5), (r * 1.35, .5), (r * 1.18, .7), (r * 1.18, 1.1), (r, 1.2)] + [q for b in bands for q in ((r, b), (r * 1.25, b + .08), (r * 1.25, b + .25), (r, b + .33), (r, b + 1), (r * 1.25, b + 1.05), (r * 1.25, b + 1.2), (r, b + 1.28))] + [(r, z1), (r * 1.3, z1 + .1), (r * 1.3, z1 + .3), (r * .88, z1 + .4), (r * .88, z1 + top * .42)])
    spirelet(m, x, y, z1 + top * .42, top * .58, r * .95, rows=4)
    if far():
        return
    for q in range(5, 8):  # solo las tres caras que se ven de frente
        a = math.pi / 8 + (q - .5) * math.pi / 4
        nx, ny = math.cos(a), math.sin(a)
        f = Mesh()
        for lo, hi in ((1.5, bands[0] - .3), *((b + 1.6, c - .3) for b, c in zip(bands, (*bands[1:], None)) if c), (z1 + .6, z1 + top * .4)):
            strips(f, -r * .38, r * .38, lo, hi, 0, 1, .04)
        m.add(f, Matrix.Translation((x + nx * r, y + ny * r, 0)) @ Matrix.Rotation(a + math.pi / 2, 4, "Z"))


def turret(m, x, y, r, levels, z1, open_=(), spire=8.0, tip=STONE, base=-2.5, slits=True):
    """Torrecilla ochavada: cuerpos entre fajas (`levels`), pisos abiertos (`open_`: z0, z1) y aguja."""
    prof = [(r * 1.12, base), (r * 1.12, 1.0), (r, 1.25)]
    for z in levels:
        prof += [(r, z - .1), (r * 1.08, z), (r * 1.08, z + .2), (r, z + .3)]
    stop = open_[0][0] if open_ else z1
    octa(m, x, y, prof + [(r, stop), (r * 1.1, stop + .1), (r * 1.1, stop + .3), (r * .94, stop + .4)])
    half = r * math.tan(math.pi / 8)
    if not far():
        marks = [1.4, *levels, stop]

        def dress(f, i):
            for lo, hi in zip(marks, marks[1:]):
                if hi - lo > 1.6:
                    strips(f, -half * .86, half * .86, lo + .5, hi - .25, 0, 2)
                    if slits and hi - lo > 3 and i % 2 == 0:
                        f.box(-half * .3, half * .3, -.045, 0, lo + 1, hi - .9, DARK, "bdtlr")
        around(m, x, y, r, dress)
    rr = r * .92
    for z0, top in open_:  # campanil: ocho pilares y arcos
        h = rr * math.tan(math.pi / 8)

        def bay(f, i, z0=z0 + .4, top=top, h=h):
            g = h * .62
            c = pointed(0, g, top - g * 1.7, g * 1.2, 3)
            f.wall(-h, h, z0, top, 0, [(-g, g, z0 + .5, top - g * .5)], STONE, 9)
            for (a, b), (d, e) in zip(c, c[1:]):
                f.face([(a, 0, b), (d, 0, e), (d, 0, top - g * .5), (a, 0, top - g * .5)], STONE)
            if not far():
                bar(f, -.05, .05, .03, .16, z0 + .5, top - g * .5)
            for s in (-1, 1):
                q = [(s * g, 0, z0 + .5), (s * g, .3, z0 + .5), (s * g, .3, top - g * 1.6), (s * g, 0, top - g * 1.6)]
                f.face(q if s < 0 else q[::-1], STONE)
        around(m, x, y, rr, bay)
        octa(m, x, y, [(rr * .7, z0 + .4), (rr * .7, z0 + .6), (.01, z0 + .62)], STONE)
        octa(m, x, y, [(rr, top), (rr * 1.12, top + .1), (rr * 1.12, top + .3), (rr * .92, top + .4)])
        if not far():
            for px, py in octagon(x, y, rr * 1.12):
                m.lathe([(.12, top + .2), (.1, top + 1), (.15, top + 1.05), (.01, top + 1.9)], (px, py), STONE, 4, flat=True)
        rr *= .86
    last = open_[-1][1] + .4 if open_ else z1
    spirelet(m, x, y, last, spire, rr * 1.02, tip, 7)


def roof(m, a, b, half, z0, z1, mat=IRON_ROOF, hips=(False, False), crest=True):
    """Cubierta a dos aguas sobre el eje a→b (plantas), con faldón opcional en cada extremo."""
    (ax, ay), (bx, by) = a, b
    length = math.hypot(bx - ax, by - ay)
    f = Mesh()
    s, t = half * .9 * hips[0], length - half * .9 * hips[1]
    f.face([(0, -half, z0), (length, -half, z0), (t, 0, z1), (s, 0, z1)], mat)
    f.face([(length, half, z0), (0, half, z0), (s, 0, z1), (t, 0, z1)], mat)
    f.face([(0, half, z0), (0, -half, z0), (s, 0, z1)], mat if hips[0] else STONE)
    f.face([(length, -half, z0), (length, half, z0), (t, 0, z1)], mat if hips[1] else STONE)
    if crest and not far():
        f.box(s, t, -.05, .05, z1 - .05, z1 + .22, mat, "d")
        n = int((t - s) / 1.2)
        for i in range(n):
            crocket(f, s + (t - s) * (i + .5) / n, 0, z1 + .36, .12, mat)
    m.add(f, Matrix.Translation((ax, ay, 0)) @ Matrix.Rotation(math.atan2(by - ay, bx - ax), 4, "Z"))


def prism(m, plan, z0, z1, mat=WALL, top=None):
    """Volumen liso de planta antihoraria, para lo que no se ve desde la calle."""
    for (ax, ay), (bx, by) in zip(plan, plan[1:] + plan[:1]):
        m.face([(ax, ay, z0), (bx, by, z0), (bx, by, z1), (ax, ay, z1)], mat)
    m.face([(x, y, z1) for x, y in plan], top or "plomo")
