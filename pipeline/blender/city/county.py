"""County Hall (Ralph Knott, 1911-1933): frente al río con la media luna de columnas, tejado empinado, chimeneas y aguja.

Medido: planta de Overture; aleros, cumbrera, chimeneas, patios y aguja (58 m ODN), de LiDAR. Documentado: seis plantas, barroco eduardiano y
media luna con columnas hacia el río (Survey of London). Órdenes, grandes arcos, tejado, cobres y chimeneas, sobre tres fotos del informe municipal
«Draft Lambeth Site Allocations DPD, SA2 Evidence» (Lambeth, 2022). Estimado: número exacto de vanos, molduras, patios y despiece de la aguja.
Local: X este, Y norte, Z=0 en el paseo; las coordenadas de la planta son (este, norte) de la escena.
"""
import math
import random

from mathutils import Matrix, Vector

import goggs as g
import kit as k
import parts as p
from banqueting import ionic
from kit import Hole
from mesh import Mesh
from parts import DARK, GRANITE, LEAD, RUSTIC, STONE, WALL, shift

TILE, COPPER = "teja", "cobre"
PLAN = g.Plan((600, 200), (700, 200), 100)
at_plan = lambda q: (q[0], 1000 - q[1])  # noqa: E731
BAY = 4.7
PODIUM, NECK, CORNICE, EAVES, RIDGE = 4.6, 18.3, 20.6, 21.3, 31.0
DECK = 4.1  # terraza de la media luna, de LiDAR
C, R, FROM, TO = (608.3, 797.7), 29.3, math.radians(63.9), math.radians(-66.6)  # media luna: centro, radio y extremos
ARC = [(C[0] + R * math.cos(a), C[1] + R * math.sin(a)) for a in (FROM + (TO - FROM) * i / 14 for i in range(15))]
SOUTH = [(606.7, 686.8), (683.2, 674)]
EAST = [(683.2, 674), (701, 750), (717, 819.5), (734.2, 894.3)]
NORTH = [(734.2, 894.3), (629.3, 911.7)]
WEST_N = [(629.3, 911.7), (622.2, 840.5), (617.7, 841), (616.4, 826.3), ARC[0]]
WEST_S = [ARC[-1], (611.4, 773.4), (609.1, 757), (614.6, 756.3), (606.7, 686.8)]
OUTLINE = [*SOUTH, *EAST[1:], *NORTH[1:], *WEST_N[1:-1], *ARC, *WEST_S[1:-1]]
YARDS = [[(646.6, 889.7), (713, 878.7), (707, 857.7), (645.4, 867.7)], [(647.4, 855.7), (698.6, 846.7), (695.4, 825.7), (645.4, 833.7)],
         [(650, 819.7), (701, 812.7), (692, 769.7), (669, 767.7), (651, 785.7)], [(636, 760.7), (680, 754.7), (673, 721.7), (633, 726.7)], [(623, 716.7), (677, 706.7), (673, 690.7), (622, 698.7)]]
CHIMNEYS = [(658, 903), (635, 899), (725, 883), (633, 877), (724, 877), (631, 866), (719, 860), (716, 849), (627, 843), (712, 831), (710, 820), (705, 801), (698, 774), (652, 767),
            (666, 765), (618, 757), (696, 753), (691, 743), (617, 733), (687, 725), (617, 722), (634, 722), (668, 716), (685, 714), (614, 700), (680, 696), (628, 691), (664, 686)]


def giant(m, x, y, z0, z1, r):
    """Columna jónica de dos plantas, adosada."""
    seg = 8 if p.Detail.far else 12
    m.box(x - r * 1.36, x + r * 1.36, y - r * 1.36, y + r, z0, z0 + .2, STONE, "db")
    b = z0 + .2
    m.lathe([(r * q, b + h) for q, h in ((1.32, 0), (1.36, .08), (1.2, .18), (1.1, .24), (1.2, .34), (1, .5))] + [(r * (1 - .14 * t ** 1.8), b + .5 + (z1 - b - 1) * t) for t in (.2, .45, .7, 1)], (x, y), STONE, seg)
    ionic(m, x, y - r * .8, z1, r * 1.75, r * 1.4, 8)


def rail(m, x0, x1, y, z, height=.9, piers=(), pitch=.36):
    """Balaustrada ligera para remates altos."""
    k.balustrade(m, (x0, x1), y, z, height, piers, 1e3, pier=.3)
    n = max(1, int((x1 - x0) / (pitch * (2 if p.Detail.far else 1))))
    for i in range(n):
        c = x0 + (x1 - x0) * (i + .5) / n
        m.lathe([(.05, z + .15), (.1, z + .15 + (height - .35) * .35), (.045, z + height - .2)], (c, y), STONE, 3 if p.Detail.far else 5)


def path(w, y, step):
    n = max(1, round(w / step)) if step else 1
    return [(w * i / n, y) for i in range(n + 1)]


def top(m, w, y, step=0):
    line = path(w, y, step)
    k.cornice(m, line, NECK, CORNICE, 1.0, STONE, .78, False, .42)
    m.sweep([(-.05, CORNICE), (-.05, EAVES), (-.5, EAVES + .05)], line, STONE, caps=False)


def joints(m, w, z0, z1, y, holes, step=.62):
    """Hiladas de la sillería: líneas finas que se cortan en los huecos."""
    if p.Detail.far:
        return
    for i in range(1, int((z1 - z0) / step)):
        z, x = z0 + step * i, 0
        cuts = sorted((h.box[0] - .2, h.box[1] + .2) for h in holes if h.box[2] - .15 < z < h.box[3] + .15)
        for a, b in (*cuts, (w, w)):
            if a > x:
                m.face([(x, y - .004, z), (a, y - .004, z), (a, y - .004, z + .05), (x, y - .004, z + .05)], "panel_gris")
            x = b


def bay():
    """Vano corriente: muro de hiladas marcadas y cinco filas de ventanas, como en las fotos."""
    m, rng, w = Mesh(), random.Random(21), BAY
    m.sweep([(.16, -1.5), (.16, .8), (0, 1)], path(w, 0, 0), GRANITE, caps=False)
    holes = [Hole(w / 2, q, a, b) for q, a, b in ((1.5, 1.5, 3.7), (1.5, 5.2, 7.4), (1.6, 9.4, 12.3), (1.5, 13.4, 15.5), (1.4, 16.3, 17.8))]
    k.wall(m, 0, w, 1, NECK, 0, holes, WALL, .45, cell=5)
    for h in holes:
        k.light(m, h, .35, rng, 3, 3)
        if not p.Detail.far:
            p.keystone(m, h.x, h.box[3], h.box[3] + .45, .4, -.07, .05)
    joints(m, w, 1, NECK, 0, holes)
    m.sweep([(0, PODIUM - .2), (.14, PODIUM), (.14, PODIUM + .3), (0, PODIUM + .4)], path(w, 0, 0), STONE, caps=False)
    top(m, w, 0)
    return m


def great_arch(w=2 * BAY):
    """Cuerpo de extremo: gran hueco de medio punto rehundido, con ventana tripartita."""
    m, rng, x, y = Mesh(), random.Random(22), w / 2, -.7
    m.sweep([(.16, -1.5), (.16, .8), (0, 1)], path(w, y, 0), GRANITE, caps=False)
    arch = Hole(x, 4.4, 5.6, 14.0, 2.2)
    holes = [arch, *(Hole(x + s * 1.5, 1.1, 1.5, 3.7) for s in (-1, 0, 1))]
    k.wall(m, 0, w, 1, NECK, y, holes, WALL, 1.1, cell=5)
    joints(m, w, 1, NECK, y, holes)
    for h in holes[1:]:
        k.light(m, h, y + .4, rng, 2, 3)
    k.light(m, arch, y + 1.0, rng, 3, 5)
    k.archivolt(m, arch, y, .5, .16)
    for s in (-1, 1):
        m.box(x + s * .75 - .17, x + s * .75 + .17, y + .5, y + 1.0, 5.6, 14, STONE, "tdb")
        m.face([(x + s * w / 2, 1, -1.5), (x + s * w / 2, y, -1.5), (x + s * w / 2, y, EAVES), (x + s * w / 2, 1, EAVES)][::-s], WALL)
    m.box(x - 2.2, x + 2.2, y + .55, y + 1.05, 9.6, 10.9, STONE, "blr")
    m.box(x - 2.2, x + 2.2, y + .55, y + 1.05, 13.8, 14.2, STONE, "blr")
    top(m, w, y)
    m.face([(0, y, EAVES), (w, y, EAVES), (w, 1, EAVES), (0, 1, EAVES)], STONE)
    k.dormer(m, x, 1.2, EAVES + .3, 2.6, 2.6, rng, 2.0, "curvo", face=COPPER, cols=3)
    return m


def corner():
    """Esquina donde se encuentran dos grandes arcos: el muro y la cornisa dan la vuelta."""
    m, r = Mesh(), .7
    line = [(-r, .02), (-r, -r), (.02, -r)]
    m.sweep([(.16, -1.5), (.16, .8), (0, 1)], line, GRANITE, caps=False)
    m.sweep([(0, 1), (0, NECK)], line, WALL, caps=False)
    k.cornice(m, line, NECK, CORNICE, 1.0, STONE, .78, False, .42)
    m.sweep([(-.05, CORNICE), (-.05, EAVES), (-.5, EAVES + .05)], line, STONE, caps=False)
    m.face([(-r, -r, EAVES), (1, -r, EAVES), (1, 1, EAVES), (-r, 1, EAVES)], STONE)
    return m


def crescent(w, step):
    """Vano de la media luna: columnas gigantes desde la terraza, cornisa y ático."""
    m, rng, x, high_ = Mesh(), random.Random(33), w / 2, 17.0
    m.wall(0, w, -.5, high_, 0, [(x - .85, x + .85, DECK + .15, 7.9), (x - .8, x + .8, 9.4, 12.2), (x - .75, x + .75, 13.4, 15.6)], WALL, 1.2)
    holes = [Hole(x, 1.7, DECK + .15, 7.9), Hole(x, 1.6, 9.4, 12.2), Hole(x, 1.5, 13.4, 15.6)]
    for h in holes:
        m.reveal(h.box, 0, .4, STONE)
        k.light(m, h, .3, rng, 3, 4)
        k.architrave(m, h, 0, .22, .08)
    joints(m, w, DECK, high_, 0, holes, .9)
    giant(m, 0, -.75, DECK, high_, .68)
    line = path(w, -1.3, step)
    k.cornice(m, line, high_, high_ + 2.9, 1.0, STONE, .78, False, .42)
    for (a, _), (b, _) in zip(line, line[1:]):
        m.face([(a, 0, high_), (b, 0, high_), (b, -1.3, high_), (a, -1.3, high_)], STONE)
        m.face([(a, -1.4, high_ + 2.92), (b, -1.4, high_ + 2.92), (b, .1, high_ + 2.95), (a, .1, high_ + 2.95)], STONE)
    att = Hole(x, 1.5, 21.0, 23.0)
    m.wall(0, w, high_ + 2.9, 24.2, 0, [att.box], WALL, 1.2)
    m.reveal(att.box, 0, .3, STONE)
    k.light(m, att, .2, rng, 3, 2)
    m.sweep([(0, 23.7), (.3, 24), (.3, 24.3), (-2.2, 24.4)], path(w, 0, step), STONE, caps=False)
    return m


def concave(m):
    m.verts = [((R + y) * math.sin(x / R), -R + (R + y) * math.cos(x / R), z) for x, y, z in m.verts]
    return m


def cheek(column):
    """Extremos de la media luna: vuelta del entablamento y del ático, y la columna que cierra la fila."""
    m, e = Mesh(), -.7
    line = [(e, 1), (e, -1.3), (.02, -1.3)]
    m.face([(e, -1.3, 17), (e, 1, 17), (.02, 1, 17), (.02, -1.3, 17)], STONE)
    k.cornice(m, line, 17, 19.9, 1.0, STONE, .78, False, .42)
    m.face([(e, -1.4, 19.92), (.02, -1.4, 19.92), (.02, 1, 19.95), (e, 1, 19.95)], STONE)
    m.box(e, .02, 0, 2.2, 19.9, 24.35, WALL, "db")
    m.sweep([(0, 23.7), (.3, 24), (.3, 24.3), (-.6, 24.4)], [(e, 2.2), (e, 0), (.02, 0)], STONE, caps=False)
    if column:
        giant(m, 0, -.75, DECK, 17, .68)
    return m


def dormers():
    m, rng = Mesh(), random.Random(5)
    k.dormer(m, 0, .8, EAVES + .3, 1.9, 2.3, rng, 2.0, "plano", face=COPPER, cols=2)
    return m


def court(top_=RIDGE, size=5.8):
    """Vano de patio, sin adornos."""
    m, rng, detail = Mesh(), random.Random(7), p.Detail.far
    p.Detail.far = True  # los patios solo se ven desde el aire
    holes = [Hole(size / 2, 1.5, z, z + 2.2) for z in (1.6, 5.4, 10.4, 14.8, 19, 23) if z + 3 < top_]
    m.wall(0, size, -1.5, top_, 0, [h.box for h in holes], WALL, 6)
    for h in holes:
        m.reveal(h.box, 0, .25, STONE)
        a, b, z0, z1 = h.box
        m.face([(a, .2, z0), (b, .2, z0), (b, .2, z1), (a, .2, z1)], rng.choice((DARK, DARK, p.BLIND)))
        for bar in ((h.x - .04, h.x + .04, z0, z1), (a, b, z1 - .9, z1 - .82)):
            m.face([(bar[0], .17, bar[2]), (bar[1], .17, bar[2]), (bar[1], .17, bar[3]), (bar[0], .17, bar[3])], "blanco")
    m.sweep([(0, top_ - .5), (.3, top_ - .3), (.3, top_), (-.3, top_ + .1)], [(0, 0), (size, 0)], STONE, caps=False)
    p.Detail.far = detail
    return m


def inset(ring, d):
    """Contorno antihorario retirado `d` hacia dentro, con los mismos ingletes que `Mesh.sweep`."""
    out, q = [], [Vector(v) for v in ring]
    for i, v in enumerate(q):
        a, b = (v - q[i - 1]).normalized(), (q[(i + 1) % len(q)] - v).normalized()
        na, nb = Vector((a.y, -a.x)), Vector((b.y, -b.x))
        out.append(tuple(v - (na + nb) / max(.2, 1 + na.dot(nb)) * d))
    return out


def floors(rings):
    """Suelo de los patios, medio dedo por encima de la acera."""
    m = Mesh()
    for q in rings:
        area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(q, q[1:] + q[:1]))
        m.face([(x, y, .3) for x, y in (q if area > 0 else q[::-1])], STONE)
    return m


def fleche():
    """Aguja de cobre verde: basa cuadrada, cuerpo con arcos, dos templetes menguantes y remate."""
    m, sq = Mesh(), lambda r: [(-r, -r), (r, -r), (r, r), (-r, r)]
    m.box(-3.0, 3.0, -3.0, 3.0, RIDGE - 1, 34, COPPER, "db")
    m.sweep([(0, 33.8), (.3, 34), (.3, 34.3), (-.8, 34.5)], sq(3.0), COPPER, closed=True)
    for r, z0, z1, arch in ((2.2, 34.4, 40.6, 2.0), (1.6, 41.2, 45.2, 1.4)):
        for i in range(4):
            f, h = Mesh(), Hole(r, arch, z0 + 1, z1 - .9 - arch / 2, arch / 2)
            k.wall(f, 0, 2 * r, z0, z1, 0, [h], COPPER, .35, COPPER, cell=9)
            f.face([(0, .6, z0), (2 * r, .6, z0), (2 * r, .6, z1), (0, .6, z1)], DARK)
            for x in (.22, 2 * r - .22):
                f.box(x - .2, x + .2, -.16, .05, z0, z1, COPPER, "bd")
            m.add(f, Matrix.Rotation(math.pi / 2 * i, 4, "Z") @ Matrix.Translation((-r, -r, 0)))
        m.sweep([(0, z1 - .1), (.2, z1), (.5, z1 + .25), (.5, z1 + .5), (-.5, z1 + .7)], sq(r), COPPER, closed=True)
    m.lathe([(1.5, 45.8), (1.45, 46.6), (1.1, 47.5), (.7, 48.1), (.6, 49.4), (.72, 49.6), (.35, 50.4), (.14, 51.4), (.24, 51.7), (.05, 52), (.03, 53)], (0, 0), COPPER, 8 if p.Detail.far else 14)
    return m


def roofs():
    """Tejado empinado hasta la azotea, chimeneas de piedra y cubiertas bajas de los patios."""
    m = Mesh()
    ring = [(x - 600, y - 800) for x, y in OUTLINE]
    m.sweep([(-.4, EAVES), (-5, RIDGE - .1), (-5, RIDGE + .15), (-5.4, RIDGE + .15), (-5.4, RIDGE)], ring, TILE, closed=True)
    for x, y in CHIMNEYS:  # cañones de piedra de esquinas redondeadas, con anillo y corona
        r = 1.15
        m.lathe([(r + .25, RIDGE - 5), (r + .25, RIDGE + .8), (r, RIDGE + 1.1), (r, 36.9), (r + .28, 37.1), (r + .28, 37.5), (r + .05, 37.6), (r + .05, 38.3), (r + .2, 38.4), (r + .2, 38.6), (.02, 38.65)], (x + 3 - 600, y + .7 - 800), STONE, 8 if p.Detail.far else 14)
    for (x, y), r, z, seg in (((678, 876), 10.5, 24.5, 24), ((667, 794.5), 14.5, 19, 8), ((655, 740.7), 17.5, 2.6, 28)):
        m.lathe([(r, -1.5), (r, z)], (x - 600, y - 800), WALL, seg, flat=True)
        m.lathe([(r + .4, z - .1), (r + .4, z + .3), (r * .5, z + 2.1), (r * .3, z + 2.2), (r * .3, z + 3), (.02, z + 3.6)], (x - 600, y - 800), LEAD, seg, flat=seg == 8)
    return m


def terrace():
    """Terraza ante la media luna: planta y altura medidas; arcos y balaustrada, estimados."""
    m, rng, z = Mesh(), random.Random(9), DECK
    ring = [(x - 600, y - 800) for x, y in ARC]
    m.face([(x, y, z) for x, y in [(13.5, 20.9), (8.4, -24.3), *ring[::-1]]], STONE)
    a, b = Vector((13.5, 20.9)), Vector((8.4, -24.3))
    w, n = (b - a).length, 13
    bay_ = w / n
    f = Mesh()
    f.sweep([(.14, -1.5), (.14, .5), (0, .65)], [(0, 0), (w, 0)], GRANITE)
    for i in range(n):
        x, h = bay_ * (i + .5), Hole(bay_ * (i + .5), 1.7, .75, 2.3, .85)
        k.wall(f, bay_ * i, bay_ * (i + 1), .6, z - .3, 0, [h], RUSTIC, .5, course=0 if p.Detail.far else .5)
        k.light(f, h, .4, rng, 3, 2)
        if not p.Detail.far:
            p.arch(f, x, 2.3, .85, 0, .08, .4, 7)
        rail(f, bay_ * i, bay_ * (i + 1), .2, z, 1.0)
    f.sweep([(0, z - .35), (.16, z - .2), (.16, z), (-.5, z + .01)], [(0, 0), (w, 0)], STONE)
    m.add(f, Matrix.Translation((a.x, a.y, 0)) @ Matrix.Rotation(math.atan2(b.y - a.y, b.x - a.x), 4, "Z"))
    for p0, p1 in ((ring[0], (13.5, 20.9)), ((8.4, -24.3), ring[-1])):  # costados hasta los pabellones
        m.face([(*p0, -1.5), (*p1, -1.5), (*p1, z), (*p0, z)], WALL)
    return m


def build(define, put):
    add = g.Kit(define, put)
    fr = lambda a, b: PLAN.frame(at_plan(a), at_plan(b))  # noqa: E731

    def run(a, b, arches):
        """Reparte vanos corrientes y grandes arcos; `arches` son posiciones relativas (0 a 1) de estos."""
        at, length = fr(a, b)
        size = 2 * BAY
        spots = [min(max(t * length - size / 2, 0), length - size) for t in arches] if length > size + 1 else []
        x = 0
        for start in (*spots, length):
            n = round((start - x) / BAY) or (start - x > 1.2)
            w = (start - x) / n if n else 0
            for i in range(n):
                here = at @ shift(x + w * i)
                add("vano", bay, here @ Matrix.Diagonal((w / BAY, 1, 1, 1)))
                add("buhardillas", dormers, here @ shift(w / 2))
            if start < length:
                add("gran_arco", great_arch, at @ shift(start))
            x = start + size
    run(*SOUTH, (0, 1))
    for i, (a, b) in enumerate(zip(EAST, EAST[1:])):
        run(a, b, ((0,), (.5,), (1,))[i])
    run(*NORTH, (0, 1))
    run(*WEST_N[:2], (0,))
    run(*WEST_N[1:3], ())
    run(*WEST_N[2:4], (.5,))
    run(*WEST_N[3:], ())
    run(*WEST_S[:2], ())
    run(*WEST_S[1:3], (.5,))
    run(*WEST_S[2:4], ())
    run(*WEST_S[3:], (1,))
    for a, b in (SOUTH, EAST[:2], NORTH, WEST_N[:2]):
        add("esquina", corner, fr(a, b)[0])
    n = 15
    step = (FROM - TO) / n
    for i in range(n):
        a = FROM - step * i
        at = Matrix.Translation((C[0] + R * math.cos(a) - 600, C[1] + R * math.sin(a) - 800, 0)) @ Matrix.Rotation(a - math.pi / 2, 4, "Z")
        add("media_luna", lambda: concave(crescent(R * step, .8)), at)
    for q in YARDS:
        g.wrap(add, PLAN, [at_plan(v) for v in q], "vano_patio", court, 5.8)
    first = Matrix.Translation((C[0] + R * math.cos(FROM) - 600, C[1] + R * math.sin(FROM) - 800, 0)) @ Matrix.Rotation(FROM - math.pi / 2, 4, "Z")
    last = Matrix.Translation((C[0] + R * math.cos(TO) - 600, C[1] + R * math.sin(TO) - 800, 0)) @ Matrix.Rotation(TO - math.pi / 2, 4, "Z")
    add("costado", lambda: cheek(False), first)
    add("costado_columna", lambda: cheek(True), last @ shift(mirror=True))
    define("patios", floors([[(x - 600, y - 800) for x, y in q] for q in YARDS]), shift())
    define("azotea", g.flat_roof(PLAN, [at_plan(v) for v in inset(OUTLINE, 5.2)], [[at_plan(v) for v in q] for q in YARDS], RIDGE), shift())
    define("tejados", roofs(), shift())
    define("aguja", fleche(), shift(43.9, -1.5))
    define("terraza", terrace(), shift())
