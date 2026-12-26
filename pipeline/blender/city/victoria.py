"""Victoria Memorial (Thomas Brock, 1911; Brock murió en 1922) y pilares de las puertas de la plaza, de Aston Webb.

Documentado: 25 m de alto y 32 m de ancho; Victoria dorada sobre un globo con una palma; a sus pies, la Constancia y el Valor; dos águilas a
este y oeste; la reina en su trono hacia The Mall, la Maternidad hacia el palacio, la Justicia al noroeste y la Verdad al sureste; proas de barco
en la base; leones de bronce con Paz (rama de olivo) y Progreso (antorcha) hacia The Mall, Agricultura (hoz y gavilla) y Manufactura (martillo)
hacia el palacio; y dos fuentes con grupos de bronce. Planta de estanques y grupos, de Overture; cotas de plataforma, escalinatas y antepechos,
de LiDAR. Estimado: posturas exactas, rasgos, pliegues, relieves, número de peldaños y pilares de las puertas (sin sus figuras).
Local: X hacia el noroeste, frente hacia -Y (The Mall), Z=0 a 5,75 m ODN.
"""
import math

from mathutils import Matrix, Vector

import goggs as g
import kit as k
import parts as p
from mesh import Mesh
from parts import STONE, WALL, shift
from sculpt import Clay
from statues import diadem, head

GOLD, BRONZE, MARBLE = "dorado", "bronce_patina", "marmol"
CENTRE, U, V = (-842.5, 739.4), (-.5727, .8198), (.8198, .5727)
DECK, LAND = 1.85, .65  # plataforma y rellano
BASINS = [  # sureste y noroeste
    [(-827.4, 734.6), (-826.8, 737.8), (-826.9, 740.7), (-826.5, 741.6), (-825.6, 742.4), (-824.7, 742.8), (-817.3, 744.0), (-816.9, 737.1), (-817.9, 731.9), (-819.8, 727.0), (-822.8, 722.6), (-826.6, 718.9),
     (-831.8, 715.7), (-837.6, 713.8), (-843.7, 713.4), (-849.7, 714.4), (-855.4, 716.8), (-856.8, 717.8), (-852.7, 724.3), (-851.7, 725.0), (-849.5, 725.0), (-846.9, 723.9), (-843.2, 723.3), (-839.5, 723.6),
     (-837.7, 724.1), (-836.2, 721.9), (-835.3, 722.5), (-833.4, 722.3), (-831.7, 723.0), (-830.4, 724.4), (-829.8, 726.1), (-828.9, 726.8), (-830.4, 729.0), (-828.6, 731.6)],
    [(-850.4, 755.9), (-852.1, 756.2), (-853.8, 755.6), (-854.9, 754.6), (-855.5, 752.6), (-856.6, 751.9), (-855.1, 749.6), (-857.1, 746.4), (-858.3, 743.2), (-858.8, 738.0), (-859.0, 736.7), (-859.6, 735.8),
     (-860.7, 735.3), (-868.4, 734.2), (-868.9, 739.9), (-868.2, 745.5), (-866.3, 750.9), (-863.3, 755.7), (-859.2, 759.7), (-853.9, 763.0), (-847.9, 764.9), (-841.6, 765.3), (-835.5, 764.2), (-829.0, 761.1),
     (-833.1, 754.4), (-833.9, 753.6), (-835.0, 753.2), (-836.3, 753.4), (-838.5, 754.4), (-842.2, 755.1), (-846.0, 754.9), (-847.8, 754.3), (-849.3, 756.6)]]
GROUPS = {"paz": (-829, 761.1), "progreso": (-817.3, 744), "manufactura": (-868.4, 734.2), "agricultura": (-856.8, 717.8)}
# pilares de las puertas de la plaza: huellas reales de Overture, con la altura del LiDAR
PIERS = [(-834.9, 569.6), (-836.8, 574.0), (-846.1, 583.8), (-842.1, 580.1), (-823.9, 641.2), (-820.8, 643.6), (-803.5, 655.5), (-798.5, 659.1), (-784.8, 669.3), (-779.7, 672.7), (-758.1, 778.7)]


def local(q):
    dx, dy = q[0] - CENTRE[0], q[1] - CENTRE[1]
    return Vector((dx * U[0] + dy * U[1], -dx * V[0] - dy * V[1]))


def ring(m, profile, a0, a1, mat, n=24):
    """Perfil [(radio, z)] girado de a0 a a1 grados; 0 es -Y y crece hacia +X."""
    n = max(2, n // 3) if p.Detail.far else n
    at = lambda r, a: (r * math.sin(a), -r * math.cos(a))  # noqa: E731
    angles = [math.radians(a0 + (a1 - a0) * i / n) for i in range(n + 1)]
    m.grid([[(*at(r, a), z) for a in angles] for r, z in profile], mat, smooth=False)


def flight(r0, z0, r1, z1, n):
    """Perfil de una escalera del radio r0 (abajo) a r1 (arriba)."""
    out = [(r0, z0)]
    for i in range(n):
        z = z0 + (z1 - z0) * (i + 1) / n
        out += [(r0 + (r1 - r0) * i / n, z), (r0 + (r1 - r0) * (i + 1) / n, z)]
    return out


def terrace():
    """Plataforma, escalinatas, estanques y antepechos."""
    m = Mesh()
    n = (3, 4) if p.Detail.far else (4, 8)
    inner = [*((v, DECK + .03 - .002 * v) for v in (17, 13.4, 11, 8.7))]
    mall = [*flight(23.7, -.1, 22.2, LAND, n[0]), (18.6, LAND), *flight(18.6, LAND, 14.9, DECK, n[1]), *inner[1:]]
    palace = [*flight(28.3, -.1, 26.8, LAND, n[0]), (24.2, LAND)], [(24.2, LAND), (23.6, LAND), *flight(23.6, LAND, 19.9, DECK, n[1]), *inner]
    for turn, wide, stair in ((0, 22.4, mall), (180, 24, palace[0]), (180, 20.4, palace[1])):
        ring(m, stair, turn - wide, turn + wide, STONE, 20)
        for s in (-1, 1):  # costados
            a = math.radians(turn + wide * s)
            side = [(v * math.sin(a), -v * math.cos(a), z) for v, z in [*stair, (stair[-1][0], -.5), (stair[0][0], -.5)]]
            m.face(side if s > 0 else side[::-1], STONE)
    for a, b in ((22.4, 159.6), (200.4, 337.6)):
        ring(m, [(16.2 - 1.5 * i, DECK + .008 * i) for i in range(6)], a, b, STONE, 60)
    ring(m, [(8.9, DECK), *flight(8.8, DECK, 7.9, 2.55, 4), (4, 2.56)], 0, 360, MARBLE, 48)
    for outline in BASINS:
        basin(m, outline)
    return m


def basin(m, outline):
    """Muros y pretil de un estanque."""
    q = [local(v) for v in outline]
    q = q if sum(a.x * b.y - b.x * a.y for a, b in zip(q, q[1:] + q[:1])) > 0 else q[::-1]
    # tres tramos seguidos: muro de la plataforma, brazos de la escalinata y pretil exterior, con el agua a la derecha
    path = [tuple(v) for v in q[::-1]]
    kind = [0 if math.hypot(*a) < 21 and math.hypot(*b) < 21 else 2 if math.hypot(*a) > 21 and math.hypot(*b) > 21 else 1 for a, b in zip(path, path[1:] + path[:1])]
    first = next(i for i in range(len(kind)) if kind[i] != kind[i - 1])
    path, kind = path[first:] + path[:first], kind[first:] + kind[:first]
    i = 0
    profiles = (
        [(.05, -.9), (.05, .3), (.18, .36), (.18, .5), (.05, .56), (.05, 2.2), (.12, 2.28), (.3, 2.5), (.3, 2.72), (.1, 2.85), (-.75, 2.85), (-.75, 1.8)],
        [(.05, -.9), (.05, 2.0), (.14, 2.1), (.14, 2.3), (-.2, 2.42), (-1.0, 2.42), (-1.0, -.3)],
        [(.05, -.9), (.05, .1), (.12, .16), (.12, .34), (0, .42), (-.55, .42), (-.62, .34), (-.62, 0)])
    while i < len(kind):
        j = i
        while j < len(kind) and kind[j] == kind[i]:
            j += 1
        line = (path + path[:1])[i:j + 1]
        m.sweep(profiles[kind[i]], line, MARBLE)
        if kind[i] == 0:
            waves(m, line)
        i = j


def waves(m, line):
    """Greca de olas en relieve sobre el muro de las fuentes."""
    if p.Detail.far:
        return
    for a, b in zip(line, line[1:]):
        a, b = Vector(a), Vector(b)
        d = b - a
        n = max(1, round(d.length / .95))
        w, part = d.length / n, Mesh()
        for i in range(n):
            x = w * i
            crest = [(x + w * t, -.07, 1.0 + .62 * t ** 1.7) for t in (0, .25, .5, .75, .9)]
            curl = [(x + w * .82 + .3 * (1 - .75 * t) * math.cos(1.2 - 5.2 * t), -.08, 1.42 + .3 * (1 - .75 * t) * math.sin(1.2 - 5.2 * t)) for t in (k_ / 8 for k_ in range(9))]
            part.tube(crest + curl, lambda t: .05 + .05 * math.sin(math.pi * t), MARBLE, 5)
        m.add(part, Matrix.Translation((a.x, a.y, 0)) @ Matrix.Rotation(math.atan2(d.y, d.x), 4, "Z"))


# ---------------------------------------------------------------- pilón
def shaft_ring(half, cut=0.0):
    h = half
    if not cut:
        return [(-h, -h), (h, -h), (h, h), (-h, h)]
    c = h - cut
    return [(-c, -h), (c, -h), (c, -c), (h, -c), (h, c), (c, c), (c, h), (-c, h), (-c, c), (-h, c), (-h, -c), (-c, -c)]


def niche(m, y):
    """Hornacina con venera detrás de cada grupo."""
    r, z = 1.15, 8.0
    n = 8 if p.Detail.far else 18
    m.box(-r - .55, r + .55, y - .3, y, 4.4, z, MARBLE, "b")
    for i in range(n):
        a, b = math.pi * i / n, math.pi * (i + 1) / n
        at = lambda q, s, d: (s * math.cos(q), y - d, z + s * math.sin(q))  # noqa: E731
        for (s0, d0), (s1, d1) in (((r, .3), (r + .25, .36)), ((r + .25, .36), (r + .55, .3)), ((r + .55, .3), (r + .55, 0)), ((r - .05, .05), (r, .3)), ((.02, .02), (r - .05, .05))):
            m.face([at(a, s0, d0), at(a, s1, d1), at(b, s1, d1), at(b, s0, d0)], MARBLE)
        if not p.Detail.far and i % 2 == 0:
            m.tube([at(a + .09, .12, .06), at(a + .09, r - .1, .1)], .07, MARBLE, 4)
    if not p.Detail.far:
        for s in (-1, 1):
            k.panel(m, *sorted((s * (r + .12), s * (r + .45))), 5.2, 7.5, y - .3, MARBLE, .05, .03)
            k.string(m, [(s * (r + .3) - .32, y - .3), (s * (r + .3) + .32, y - .3)], 7.75, .1, .25, MARBLE)


def pylon():
    m = Mesh()
    # zócalo cuadrilobulado con cuatro proas de barco en las diagonales
    n = 24 if p.Detail.far else 72
    lobe = lambda a: 5.6 + .9 * math.cos(4 * a)  # noqa: E731
    base = [(lobe(2 * math.pi * i / n) * math.cos(2 * math.pi * i / n), lobe(2 * math.pi * i / n) * math.sin(2 * math.pi * i / n)) for i in range(n)]
    m.sweep([(.3, 2.5), (.3, 2.8), (.12, 2.95), (0, 3.05), (0, 3.75), (.14, 3.85), (.22, 4.0), (.22, 4.12), (-.2, 4.2)], base, MARBLE, closed=True)
    m.face([(x * .97, y * .97, 4.2) for x, y in base], MARBLE)
    for i in range(4):
        m.add(prow(), Matrix.Rotation(math.pi / 4 + math.pi / 2 * i, 4, "Z"))
    body = shaft_ring(2.2, .32)
    m.sweep([(.35, 4.1), (.35, 4.6), (.2, 4.75), (0, 4.95), (0, 10.3), (.1, 10.35), (.1, 10.5), (0, 10.6)], body, MARBLE, closed=True)
    m.sweep([(0, 10.6), (0, 11.35), (.12, 11.42), (.12, 11.6), (.02, 11.65), (.02, 12.45), (.15, 12.55), (.2, 12.7), (.62, 12.85), (.62, 13.0), (.72, 13.15), (.1, 13.3), (-.6, 13.35)], body, MARBLE, closed=True)
    for i in range(4):
        face = Mesh()
        niche(face, -2.2)
        if not p.Detail.far:
            for j in range(7):  # palmetas del friso
                x = -1.5 + .5 * j
                for q in range(-2, 3):
                    face.tube([(x, -2.24, 11.76), (x + .2 * math.sin(.5 * q), -2.26, 11.76 + .55 * math.cos(.5 * q))], lambda t: .035 + .03 * t, MARBLE, 4)
            for j in range(20):
                x = -2.0 + 4 * (j + .5) / 20
                face.box(x - .06, x + .06, -2.4, -2.2, 12.5, 12.66, MARBLE, "b")
        m.add(face, Matrix.Rotation(math.pi / 2 * i, 4, "Z"))
    # remate escalonado y dado que lleva el grupo dorado
    m.sweep([(0, 13.3), (0, 13.7), (-.25, 13.85), (-.25, 14.2), (-.55, 14.4)], shaft_ring(2.3), MARBLE, closed=True)
    m.box(-1.75, 1.75, -1.75, 1.75, 14.3, 14.8, MARBLE, "d")
    m.sweep([(.1, 14.8), (.1, 14.95), (0, 15.05), (0, 16.3), (.14, 16.4), (.14, 16.6), (-.3, 16.75)], shaft_ring(.95), MARBLE, closed=True)
    m.face([(-.7, -.7, 16.74), (.7, -.7, 16.74), (.7, .7, 16.74), (-.7, .7, 16.74)], MARBLE)
    m.lathe([(.62, 16.7), (.5, 16.95), (.42, 17.2)], (0, 0), GOLD, 8 if p.Detail.far else 20)
    m.lathe([(.78 * math.sin(t) + .01, 17.85 - .78 * math.cos(t)) for t in (math.pi * i / 10 for i in range(11))], (0, 0), GOLD, 10 if p.Detail.far else 26)
    return m


def prow():
    """Proa de galera que asoma en la diagonal del zócalo."""
    m = Mesh()
    rows = []
    for x, w, z0, z1 in ((4.2, .95, 2.6, 4.45), (5.4, .9, 2.6, 4.5), (6.3, .74, 2.62, 4.62), (7.0, .52, 2.68, 4.8), (7.6, .28, 2.8, 5.05), (8.0, .05, 2.95, 5.4)):
        rows.append([(x, -w, z1), (x, -w * 1.05, z1 - .5), (x, -w * .8, (z0 + z1) / 2 - .2), (x, 0, z0), (x, w * .8, (z0 + z1) / 2 - .2), (x, w * 1.05, z1 - .5), (x, w, z1)])
    m.grid(rows, MARBLE, flip=True, smooth=False)
    m.face([rows[i][0] for i in range(6)] + [rows[i][-1] for i in range(5, -1, -1)], MARBLE)
    if not p.Detail.far:
        for s in (-1, 1):
            m.tube([(4.4, s * 1.03, 4.0), (5.4, s * .97, 4.05), (6.3, s * .81, 4.17), (7.0, s * .59, 4.33), (7.6, s * .34, 4.56), (8.05, 0, 4.9)], .07, MARBLE, 5)
        m.tube([(7.85, 0, 5.0), (8.25, 0, 5.5), (8.12, 0, 5.9), (7.8, 0, 5.82)], lambda t: .16 - .08 * t, MARBLE, 6)
    return m


def eagle():
    """Águila con las alas abiertas sobre el frontón curvo."""
    m = Mesh()
    n = 8 if p.Detail.far else 20
    arc = [(1.95 * math.cos(math.pi * i / n), 13.35 + 1.35 * math.sin(math.pi * i / n)) for i in range(n + 1)]
    m.polygon(arc, -2.45, -1.7, MARBLE)
    if p.Detail.far:
        return m
    for s in (-1, 1):
        for row, (count, reach) in enumerate(((9, 1.0), (7, .7))):
            for i in range(count):
                a = math.radians(8 + i * 62 / count)
                r = 1.85 * reach
                tip = (s * r * math.cos(a), -2.5 - .05 * row, 13.6 + r * .72 * math.sin(a))
                m.tube([(s * .25, -2.52 - .06 * row, 13.95), ((s * .25 + tip[0]) / 2, -2.6 - .06 * row, (13.95 + tip[2]) / 2 + .1), tip], lambda t: .06 + .05 * math.sin(math.pi * t), MARBLE, 5)
    m.tube([(0, -2.5, 13.45), (0, -2.68, 13.85), (0, -2.75, 14.2)], lambda t: .3 - .08 * t, MARBLE, 9)
    p.blob(m, (0, -2.82, 14.42), .17, 1.05, 9)
    m.tube([(0, -2.95, 14.42), (0, -3.1, 14.36), (0, -3.12, 14.27)], lambda t: .07 - .05 * t, MARBLE, 5)
    return m


# ---------------------------------------------------------------- figuras
FINE = .03


def clay(low, high, voxel=FINE):
    return Clay(low, high, voxel * (2.2 if p.Detail.far else 1))


def finish(m, c, mat, scale, faces=()):
    c.rough(.003)
    c.into(m, mat, scale, (0, 0, 0), .8 if p.Detail.far else .5)
    for at, turn, style, crown, size in faces:
        if p.Detail.far:
            p.blob(m, tuple(v * scale for v in at), .13 * scale * size, 1.2, 6, mat)
        else:
            head(m, tuple(v * scale for v in at), scale * size, turn, style, None, mat, crown)
    return m


def neck(c, x, y, z):
    c.limb([(x, y + .02, z), (x, y, z + .13)], (.055, .05), .02)


def seated(c, x=0.0, y=0.0, z=0.0, robe=True, s=1.0, folds=11):
    """Figura sentada de 1,45 m: asiento a .5, hombros a 1.1; mira a -Y."""
    q = lambda *v: (x + v[0] * s, y + v[1] * s, z + v[2] * s)  # noqa: E731
    c.ball(q(0, 0, .85), (.19 * s, .14 * s, .26 * s), .05)
    c.limb([q(-.17, .01, 1.09), q(0, .015, 1.13), q(.17, .01, 1.09)], (.07 * s, .08 * s, .07 * s), .05)
    for k_ in (-1, 1):
        c.ball(q(k_ * .08, -.115, .97), (.07 * s, .06 * s, .065 * s), .04)
        c.limb([q(k_ * .1, .02, .58), q(k_ * .15, -.42, .62), q(k_ * .16, -.46, .1)], (.13 * s, .105 * s, .07 * s), .05)
        c.limb([q(k_ * .16, -.46, .06), q(k_ * .17, -.62, .04)], (.06 * s, .045 * s), .03)
    c.ball(q(0, .05, .56), (.27 * s, .2 * s, .17 * s), .06)
    if robe:
        c.cloth(q(0, -.3, .64), q(0, -.38, .0), .25 * s, .36 * s, .85, folds, .03 * s, .06)
        for i in range(5):  # pliegues entre las rodillas
            c.limb([q(-.12 + .06 * i, -.38, .6), q(-.1 + .05 * i, -.58, .3), q(-.16 + .08 * i, -.62, .03)], (.035 * s, .04 * s, .045 * s), .03)
    neck(c, x, y, z + 1.13 * s)
    return q


def standing(c, x=0.0, y=0.0, z=0.0, s=1.0, sway=.0, folds=10, hem=0.0):
    """Figura de pie con túnica: hombros a 1.475."""
    q = lambda *v: (x + v[0] * s, y + v[1] * s, z + v[2] * s)  # noqa: E731
    c.ball(q(0, 0, 1.32), (.185 * s, .13 * s, .2 * s), .05)
    c.limb([q(-.17, .012, 1.47), q(0, .015, 1.505), q(.17, .012, 1.47)], (.065 * s, .08 * s, .065 * s), .05)
    for k_ in (-1, 1):
        c.ball(q(k_ * .08, -.105, 1.36), (.07 * s, .06 * s, .065 * s), .04)
    c.cloth(q(0, 0, 1.2), q(sway, .03, hem), .16 * s, .29 * s, .82, folds, .028 * s, .05)
    c.limb([q(.05, -.05, .95), q(.09 + sway, -.2, .5), q(.08 + sway, -.12, .1)], (.13 * s, .1 * s, .08 * s), .06)
    neck(c, x, y, z + 1.5 * s)
    return q


def drape(c, points, r=.05, k_=.05):
    c.limb(points, [r * (1 - .35 * i / (len(points) - 1)) for i in range(len(points))], k_)


def queen():
    """La reina Victoria en el trono, con manto, cetro y orbe."""
    m, s = Mesh(), 2.85
    c = clay((-.75, -.95, -.04), (.75, .6, 1.75))
    c.box((0, .18, .75), (.48, .1, .78), .02, .03)  # trono
    c.box((0, -.02, .24), (.5, .32, .26), .02, .03)
    for q in (-1, 1):
        c.box((q * .43, -.1, .6), (.07, .32, .1), .02, .03)
        c.ball((q * .43, -.42, .66), (.085, .085, .085), .02)
        c.ball((q * .42, .18, 1.56), (.07, .07, .09), .02)
    q = seated(c, 0, -.05, 0, folds=13)
    c.cloth((0, -.3, .5), (0, -.5, 0), .34, .5, .8, 15, .03, .06)
    for k_ in (-1, 1):  # manto desde los hombros hasta la peana
        drape(c, [(k_ * .17, -.02, 1.12), (k_ * .33, -.1, .85), (k_ * .4, -.35, .5), (k_ * .48, -.62, .04)], .1, .07)
        c.limb([(k_ * .2, -.05, 1.05), (k_ * .33, -.16, .82), (k_ * .32, -.42, .72)], (.075, .062, .045), .03)
    c.ball((.32, -.47, .78), (.07, .07, .07), .01)
    c.limb([(.32, -.47, .84), (.32, -.47, .92)], (.018, .014), .005)
    c.limb([(0, .0, 1.45), (0, .06, 1.24), (0, .1, .95)], (.105, .14, .16), .05)  # velo
    finish(m, c, MARBLE, s, [((0, -.1, 1.38), 0, "corto", diadem, 1.08)])
    m.tube([(-.32 * s, -.46 * s, .5 * s), (-.36 * s, -.52 * s, 1.32 * s)], .028 * s, MARBLE, 6)
    p.blob(m, (-.362 * s, -.525 * s, 1.35 * s), .05 * s, 1.3, 7, MARBLE)
    return m


def virtue(kind):
    """Verdad, Justicia y Maternidad: figura central y dos acompañantes a los lados."""
    m, s = Mesh(), 2.45
    c = clay((-.95, -.95, -.04), (.95, .5, 2.15), .034)
    c.box((0, .06, .2), (.85, .4, .22), .03, .05)
    faces = []
    if kind == "maternidad":
        q = seated(c, 0, 0, .28)
        c.limb([(-.18, -.02, 1.36), (-.32, -.2, 1.12), (-.08, -.36, 1.05)], (.07, .06, .045), .03)
        c.limb([(.18, -.02, 1.36), (.33, -.14, 1.1), (.3, -.4, .98)], (.07, .06, .045), .03)
        c.limb([(-.06, -.3, 1.0), (.14, -.34, 1.1)], (.1, .085), .04)  # niño en el regazo
        c.limb([(-.06, -.32, .98), (-.24, -.46, .86)], (.07, .045), .03)
        faces += [((0, -.05, 1.63), .25, "melena", None, 1), ((.2, -.35, 1.26), -.4, "corto", None, .62)]
    else:
        q = standing(c, 0, .02, .3)
        up = kind == "verdad"
        c.limb([(-.18, 0, 1.77), (-.36, -.14, 1.6 if not up else 1.86), (-.4, -.32, 1.5 if not up else 2.02)], (.068, .055, .04), .03)
        c.limb([(.18, 0, 1.77), (.36, -.06, 1.5), (.32, -.3, 1.3)], (.068, .055, .04), .03)
        if up:  # espejo
            c.ball((-.41, -.36, 2.06), (.1, .03, .1), .01)
        faces.append(((0, -.02, 2.0), .15 if up else -.15, "melena", None if up else diadem, 1))
    del q
    for k_ in (-1, 1):  # acompañantes: niños en la Maternidad, genios en las otras
        t = .72 if kind == "maternidad" else .85
        standing(c, k_ * .58, -.16, .0, t, k_ * .05, 8)
        c.limb([(k_ * .58 - k_ * .12, -.16, 1.45 * t), (k_ * .36, -.24, 1.2 * t), (k_ * .22, -.28, 1.18 * t)], (.055, .045, .035), .03)
        c.limb([(k_ * .58 + k_ * .13, -.16, 1.45 * t), (k_ * .76, -.24, 1.15 * t), (k_ * .68, -.4, .95 * t)], (.055, .045, .035), .03)
        faces.append(((k_ * .58, -.18, 1.7 * t), -k_ * .5, "melena" if k_ > 0 else "corto", None, t))
        if kind != "maternidad":  # alas plegadas
            for i in range(4):
                drape(c, [(k_ * .62, -.02, 1.3), (k_ * (.7 + .05 * i), .1, 1.5 - .12 * i), (k_ * (.74 + .04 * i), .16, .95 - .16 * i)], .05, .03)
    finish(m, c, MARBLE, s, faces)
    if kind == "justicia":
        m.tube([(-.4 * s, -.34 * s, .5 * s), (-.4 * s, -.34 * s, 1.78 * s)], .024 * s, MARBLE, 6)
        m.box(-.5 * s, -.3 * s, -.36 * s, -.32 * s, 1.44 * s, 1.48 * s, MARBLE)
    return m


def victory():
    """Victoria alada, 5 m: el brazo derecho en alto, la palma en el izquierdo y la túnica al viento."""
    m, s = Mesh(), 2.75
    c = clay((-1.05, -.6, -.06), (1.05, 1.15, 2.35), .031)
    standing(c, 0, 0, 0, 1, .04, 11, .02)
    c.limb([(-.04, -.05, .95), (-.1, -.24, .5), (-.06, -.1, .04)], (.13, .1, .07), .06)
    for i in range(6):  # túnica arremolinada hacia atrás
        a = -.9 + .36 * i
        drape(c, [(.12 * math.sin(a), .08, 1.0), (.3 * math.sin(a), .28, .62), (.48 * math.sin(a) + .08, .48 + .06 * (i % 2), .25)], .08, .06)
    c.limb([(-.17, 0, 1.47), (-.36, -.08, 1.66), (-.42, -.14, 1.96)], (.062, .05, .036), .03)
    c.ball((-.43, -.15, 2.02), (.035, .035, .05), .015)
    c.limb([(.17, 0, 1.47), (.33, -.1, 1.28), (.24, -.3, 1.3)], (.062, .05, .036), .03)
    finish(m, c, GOLD, s, [((0, -.03, 1.71), -.2, "melena", diadem, 1.0)])
    # alas: cobertera y dos filas de plumas hacia arriba y atrás
    for k_ in (-1, 1):
        root = Vector((k_ * .1, .12, 1.42))
        count = 5 if p.Detail.far else 13
        for row, (reach, wide) in enumerate(((1.0, .1), (.68, .1), (.4, .11))):
            for i in range(count):
                t = i / (count - 1)
                a = math.radians(56 - 84 * t)
                length = reach * (1.12 - .5 * t ** 1.4)
                bend = root + Vector((k_ * .3 * reach * (1 - .3 * t), .26 * reach, .26 * reach * (1 - t)))
                tip = root + Vector((k_ * length * math.cos(a) * .8, .5 * reach + .12 * t, length * math.sin(a)))
                w = wide * (1.6 if p.Detail.far else 1)
                m.tube([tuple(v * s) for v in (root, bend, bend.lerp(tip, .6) + Vector((0, .02, .03)), tip)], lambda u: s * w * (.1 + .75 * math.sin(math.pi * (.12 + .8 * u))) * .62, GOLD, 4 if p.Detail.far else 5)  # noqa: B023
    # palma
    base = Vector((.24, -.32, 1.3))
    for i in range(5 if p.Detail.far else 9):
        a = -.7 + 1.4 * i / (4 if p.Detail.far else 8)
        tip = base + Vector((.12 + .3 * math.sin(a), -.03, .62 * math.cos(a)))
        m.tube([tuple(v * s) for v in (base, base.lerp(tip, .5) + Vector((0, -.05, .04)), tip)], lambda u: s * .022 * (1.1 - u), GOLD, 4)
    return m


def courage(kind):
    """El Valor, con maza, y la Constancia, con brújula, sentados a los pies de la Victoria."""
    m, s = Mesh(), 2.2
    c = clay((-.6, -.95, -.3), (.6, .4, 1.4), .032)
    c.box((0, .05, .22), (.33, .24, .3), .03, .05)
    seated(c, robe=kind == "constancia")
    if kind == "valor":  # torso desnudo, con el manto sobre las piernas
        c.ball((0, -.04, .98), (.21, .14, .16), .04)
        c.cloth((0, -.24, .66), (0, -.34, .08), .22, .3, .9, 9, .025, .05)
        c.limb([(-.19, 0, 1.08), (-.34, -.16, .84), (-.3, -.4, .72)], (.075, .062, .045), .03)
        c.limb([(-.3, -.42, 1.2), (-.3, -.42, .6), (-.32, -.44, -.1)], (.03, .045, .075), .01)
        c.limb([(.19, 0, 1.08), (.33, -.1, .8), (.2, -.4, .7)], (.075, .062, .045), .03)
    else:
        c.limb([(-.18, 0, 1.08), (-.3, -.18, .84), (-.08, -.42, .78)], (.066, .055, .04), .03)
        c.limb([(.18, 0, 1.08), (.32, -.12, .82), (.08, -.42, .74)], (.066, .055, .04), .03)
        c.ball((0, -.46, .78), (.11, .1, .04), .01)
    drape(c, [(-.14, .1, 1.1), (-.05, .2, .7), (-.1, .24, .1)], .1, .06)
    return finish(m, c, GOLD, s, [((0, -.05, 1.33), .1, "corto" if kind == "valor" else "melena", None, 1)])


def beast(c):
    """León de pie, avanzando hacia +X; cruz a .95."""
    c.limb([(-.62, 0, .74), (0, 0, .73), (.5, 0, .82)], (.24, .23, .29), .08)
    c.ball((-.62, 0, .7), (.25, .23, .28), .06)
    for i in range(16):  # melena
        a = 2.4 * i
        c.limb([(.72 - .05 * (i % 3), .16 * math.cos(a), 1.0 + .18 * math.sin(a)), (.56 - .08 * (i % 3), .29 * math.cos(a), .93 + .3 * math.sin(a))], (.085, .04), .02)
    c.ball((.86, 0, 1.06), (.17, .14, .16), .04)
    c.limb([(.92, 0, 1.03), (1.06, 0, .98)], (.09, .07), .03)
    for y, x0, x1 in ((.15, .5, .66), (-.15, .46, .36), (.15, -.62, -.72), (-.15, -.66, -.44)):
        c.limb([(x0, y, .66), (x0 + (.08 if x0 < 0 else -.02), y, .36), (x1, y, .07)], (.14, .085, .07), .04)
        c.limb([(x1, y, .05), (x1 + .13, y, .04)], (.075, .055), .03)
    c.limb([(-.84, 0, .8), (-1.02, .08, .5), (-1.0, .14, .2)], (.05, .035, .055), .02)


def group(kind):
    """León de bronce con su figura, sobre autobasa; mira a -Y, hacia fuera."""
    m, s = Mesh(), 1.72
    c = clay((-1.0, -1.25, -.04), (.85, 1.15, 2.35), .034)
    c.box((-.1, 0, -.01), (.85, 1.1, .05), 0, .02)
    with c.seen((.3, .05, 0), -math.pi / 2):
        beast(c)
    man = kind in ("progreso", "manufactura")
    if man:
        q = lambda *v: (v[0] - .38, v[1] - .1, v[2])  # noqa: E731
        c.ball(q(0, 0, 1.3), (.2, .135, .24), .05)
        c.limb([q(-.19, .01, 1.47), q(0, .015, 1.5), q(.19, .01, 1.47)], (.075, .085, .075), .05)
        for k_ in (-1, 1):
            c.limb([q(k_ * .09, 0, .95), q(k_ * .11, -.05 - .06 * k_, .5), q(k_ * .12, .02 - .1 * k_, .09)], (.115, .085, .065), .04)
            c.limb([q(k_ * .12, .02 - .1 * k_, .06), q(k_ * .14, -.14 - .1 * k_, .04)], (.06, .045), .03)
        c.ball(q(0, 0, 1.02), (.17, .13, .14), .05)
        if kind == "manufactura":  # delantal
            c.cloth(q(0, -.03, 1.15), q(0, -.06, .5), .17, .24, .8, 5, .01, .03)
        neck(c, -.38, -.1, 1.5)
    else:
        standing(c, -.38, -.1, 0)
    raised = kind == "progreso"
    hand = (-.72, -.3, 1.98) if raised else (-.7, -.42, 1.28)
    c.limb([(-.57, -.09, 1.46), (-.7, -.16, 1.62 if raised else 1.2), hand], (.07, .056, .042), .03)
    c.limb([(-.2, -.09, 1.46), (.02, -.12, 1.3), (.2, -.08, 1.16)], (.07, .056, .042), .03)  # la otra mano, sobre el león
    if kind == "agricultura":  # gavilla
        for i in range(7):
            c.limb([(-.72 + .02 * i, -.4, .1), (-.66 + .01 * i, -.4, .55), (-.78 + .05 * i, -.42, 1.0)], (.05, .03, .045), .02)
    finish(m, c, BRONZE, s, [((-.38, -.13, 1.71), .1, "corto" if man else "melena", None, 1)])
    at = Vector(hand) * s
    if raised:
        m.tube([tuple(at - Vector((0, 0, .3 * s))), tuple(at + Vector((0, 0, .16 * s)))], .03 * s, BRONZE, 6)
        for i in range(5):
            m.tube([tuple(at + Vector((0, 0, .15 * s))), tuple(at + Vector((.07 * s * math.cos(i * 1.26), .07 * s * math.sin(i * 1.26), .3 * s))), tuple(at + Vector((.02 * s, 0, (.4 + .04 * (i % 2)) * s)))], lambda u: s * .045 * (1.05 - u), BRONZE, 5)
    elif kind == "paz":
        m.tube([tuple(at), tuple(at + Vector((-.05 * s, -.1 * s, .3 * s))), tuple(at + Vector((-.16 * s, -.16 * s, .6 * s)))], .014 * s, BRONZE, 5)
        for i in range(10):
            b = at + Vector((-.016 * i * s, -.016 * i * s, .06 * i * s))
            m.tube([tuple(b), tuple(b + Vector(((.09 if i % 2 else -.09) * s, -.02 * s, .07 * s)))], lambda u: s * .026 * math.sin(math.pi * (u * .9 + .08)), BRONZE, 4)
    elif kind == "agricultura":
        m.tube([tuple(at + Vector((.18 * s * math.cos(q) - .15 * s, -.05 * s, .18 * s * math.sin(q) + .1 * s))) for q in (i * .45 - 1 for i in range(9))], .018 * s, BRONZE, 5)
    else:  # martillo apoyado en el suelo
        m.tube([tuple(at), (at.x, at.y, .3 * s)], .026 * s, BRONZE, 6)
        m.box(at.x - .2, at.x + .2, at.y - .12, at.y + .12, .16 * s, .32 * s, BRONZE)
    return m


def pedestal():
    m = Mesh()
    r = [(-1.75, -2.1), (1.55, -2.1), (1.55, 2.1), (-1.75, 2.1)]
    m.sweep([(.3, -.6), (.3, .5), (.16, .68), (0, .8), (0, 1.75), (.1, 1.85), (.22, 2.0), (.22, 2.16), (0, 2.25)], r, MARBLE, closed=True)
    m.face([(x, y, 2.25) for x, y in r], MARBLE)
    return m


def fountain(war=True):
    """Pareja de figuras recostadas sobre la fuente."""
    m, s = Mesh(), 1.75
    c = clay((-1.5, -.65, -.05), (1.5, .55, 1.5), .036)
    c.box((0, .05, .12), (1.4, .38, .2), .04, .08)
    faces = []
    for k_ in (-1, 1):
        c.limb([(k_ * .42, .04, .5), (k_ * .36, .0, .95)], (.19, .17), .06)
        c.limb([(k_ * .2, .0, 1.08), (k_ * .54, .0, 1.1)], (.07, .07), .05)
        c.limb([(k_ * .46, -.02, .46), (k_ * .86, -.22, .62), (k_ * 1.2, -.18, .34)], (.15, .11, .07), .05)
        c.limb([(k_ * .46, -.1, .4), (k_ * .92, -.32, .36), (k_ * 1.32, -.26, .3)], (.14, .1, .06), .05)
        for i in range(4):
            drape(c, [(k_ * .4, -.18, .5), (k_ * (.6 + .1 * i), -.36, .36 - .03 * i), (k_ * (.7 + .16 * i), -.42, .1)], .07, .05)
        c.limb([(k_ * .55, .0, 1.08), (k_ * .74, .06, .82), (k_ * .78, -.06, .5)], (.066, .055, .04), .03)
        c.limb([(k_ * .22, .0, 1.08), (k_ * .12, -.2, .92), (k_ * (.04 if war else .1), -.32, 1.02)], (.066, .055, .04), .03)
        neck(c, k_ * .37, 0, 1.13)
        faces.append(((k_ * .37, -.03, 1.34), -k_ * .45, "corto" if war and k_ > 0 else "melena", None, 1))
    c.ball((0, -.3, .75), (.16, .1, .24), .03)
    return finish(m, c, BRONZE, s, faces)


def basin_shell():
    """Venera bajo cada grupo de bronce, por la que cae el agua."""
    m = Mesh()
    n = 8 if p.Detail.far else 24
    rows = [[(r * math.cos(math.pi * (1 + i / n)) * 1.25, r * math.sin(math.pi * (1 + i / n)), z + (.05 if i % 2 else 0)) for i in range(n + 1)] for r, z in ((.3, .35), (1.0, .55), (1.5, .95), (1.6, 1.05), (1.45, 1.05), (.6, .85), (.02, .8))]
    m.grid(rows, MARBLE, smooth=False)
    m.box(-2.6, 2.6, -.35, 1.0, -.6, 2.5, MARBLE, "d")
    m.sweep([(0, 2.35), (.2, 2.5), (.2, 2.75), (0, 2.85)], [(-2.6, 1.0), (-2.6, -.35), (2.6, -.35), (2.6, 1.0)], MARBLE, caps=False)
    m.face([(-2.6, -.35, 2.85), (2.6, -.35, 2.85), (2.6, 1.0, 2.85), (-2.6, 1.0, 2.85)], MARBLE)
    return m


def gate_pier():
    """Pilar de piedra de las puertas de la plaza, de unos 5 m, con remate liso."""
    m, r, h = Mesh(), .95, 4.5
    q = [(-r, -r), (r, -r), (r, r), (-r, r)]
    m.sweep([(.2, -.6), (.2, .5), (.1, .62), (0, .7), (0, h - .8), (.06, h - .72), (.06, h - .6), (.2, h - .42), (.36, h - .3), (.36, h - .14), (.1, h), (-.5, h + .16)], q, STONE, closed=True)
    m.face([(x * .5, y * .5, h + .15) for x, y in q], STONE)
    face = Mesh()
    k.panel(face, -r + .22, r - .22, 1.0, h - 1.1, -r, STONE, .1, .04)
    k.swag(face, -r + .35, r - .35, h - 1.3, -r, STONE, .22, .08)
    if not p.Detail.far:
        for i in range(4):
            m.add(face, Matrix.Rotation(math.pi / 2 * i, 4, "Z"))
    p.urn(m, 0, 0, h + .1, 1.5)
    return m


def build(define, put):
    add = g.Kit(define, put)
    face = lambda a, r, z=0.0: Matrix.Rotation(a, 4, "Z") @ shift(0, -r, z)  # noqa: E731
    add("terraza", terrace, shift())
    add("pilon", pylon, shift())
    add("aguila", eagle, shift())
    add("aguila", eagle, face(math.pi, 0))
    add("reina", queen, face(0, 3.35, 4.2))
    # +X es el noroeste: la Justicia; -X, el sureste: la Verdad
    for name, a in (("justicia", math.pi / 2), ("maternidad", math.pi), ("verdad", -math.pi / 2)):
        add(name, lambda name=name: virtue(name), face(a, 3.2, 4.2))
    add("victoria", victory, shift(0, 0, 18.55))
    add("valor", lambda: courage("valor"), face(math.pi / 2, 1.2, 14.7))
    add("constancia", lambda: courage("constancia"), face(-math.pi / 2, 1.2, 14.7))
    for name, q in GROUPS.items():
        v = local(q)
        a = math.atan2(v.x, -v.y)
        out = 0 if v.y < 0 else math.pi
        at = Matrix.Translation((v.x, v.y, 0)) @ Matrix.Rotation(out + (a - out) * .35 if v.y < 0 else out, 4, "Z")
        add("pedestal", pedestal, at)
        add(name, lambda name=name: group(name), at @ shift(0, 0, 2.24))
    for s, name in ((-1, "marina_ejercito"), (1, "ciencia_arte")):
        a = s * math.pi / 2
        add("venera", basin_shell, face(a, 17.6))
        add(name, lambda s=s: fountain(s < 0), face(a, 17.2, 2.8))
    for q in PIERS:
        v = local(q)
        add("pilar_plaza", gate_pier, Matrix.Translation((v.x, v.y, -.45)))
