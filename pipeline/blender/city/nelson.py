"""Columna de Nelson (Railton, 1840-1843; estatua de E. H. Baily; leones de E. Landseer, 1867). Local: eje en el origen, X este, frente a Whitehall en -Y.

Documentado: 51,59 m del arranque a la punta del sombrero (medición de 2006), estatua de unos 5,5 m en arenisca, fuste estriado de granito de Dartmoor,
capitel corintio de bronce, cuatro relieves de bronce de 5,5 m de lado y leones de 6,1 m de largo. De Overture y del LiDAR: planta de la plataforma y de los
pedestales de los leones, y cotas de sus gradas. Estimado: molduras, reparto de alturas del pedestal y del fuste, postura exacta y contenido de los
relieves, que aquí son grupos esquemáticos y no reproducen las escenas.
"""
import math

import numpy as np
from mathutils import Matrix, Vector

import parts as p
from mesh import Mesh
from monuments import frustum
from parts import STONE, WALL
from sculpt import Clay
from statues import HIGH, LOW, VOXEL, arm, cast, trousers, trunk
from victoria import clay

BRONZE = "bronce"  # patina oscura
DECK, STEP, PLINTH, BASE, SHAFT, CAP, HEAD, FEET, TOP = 1.7, 3.4, 5.0, 13.0, 14.9, 39.6, 43.2, 46.1, 51.6
HALF, DIE = 8.5, 3.15


def square(h):
    return [(-h, -h), (h, -h), (h, h), (-h, h)]


def ringed(m, profile, half, mat=STONE):
    """Moldura corrida alrededor de un cuadrado."""
    m.sweep(profile, square(half), mat, closed=True)


def recess(m, x0, x1, z0, z1, y, d=.07, b=.09):
    """Recuadro rehundido con bisel en un muro que mira a -Y."""
    q = [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]
    i = [(x0 + b, z0 + b), (x1 - b, z0 + b), (x1 - b, z1 - b), (x0 + b, z1 - b)]
    for k in range(4):
        n = (k + 1) % 4
        m.face([(q[k][0], y, q[k][1]), (q[n][0], y, q[n][1]), (i[n][0], y + d, i[n][1]), (i[k][0], y + d, i[k][1])], STONE)
    m.face([(u, y + d, v) for u, v in i], WALL)


def panelled(m, x0, x1, z0, z1, y, n, gap=.42):
    """Paño de granito con recuadros rehundidos."""
    lo, hi, w = z0 + gap, z1 - gap * .8, (x1 - x0) / n
    m.wall(x0, x1, z0, lo, y, [], STONE, 2)
    m.wall(x0, x1, hi, z1, y, [], STONE, 2)
    for i in range(n):
        a, b = x0 + w * i, x0 + w * (i + 1)
        m.wall(a, a + gap, lo, hi, y, [], STONE, 2)
        m.wall(b - gap, b, lo, hi, y, [], STONE, 2)
        recess(m, a + gap, b - gap, lo, hi, y)


def platform():
    """Plataforma con los cuatro espolones diagonales de los leones, y gradas hasta el pedestal."""
    m = Mesh()
    reach, w = 16.7, 1.47  # punta del espolón, desde el eje, y semiancho
    near = HALF * math.sqrt(2) - w  # donde el espolón deja la plataforma
    for q in range(4):
        side = Mesh()
        inner = HALF - w * math.sqrt(2)
        panelled(side, -inner, inner, .25, DECK - .2, -HALF, 4)
        turn = Matrix.Rotation(math.pi / 2 * q, 4, "Z")
        m.add(side, turn)
        spur, long = Mesh(), reach - near
        for s in (0, 1):  # costados
            f = Mesh()
            panelled(f, 0, long, .25, DECK - .2, -w, 2, .3)
            spur.add(f, Matrix.Translation((near, 0, 0)) if not s else Matrix.Translation((reach, 0, 0)) @ Matrix.Rotation(math.pi, 4, "Z"))
        f = Mesh()
        panelled(f, -w, w, .25, DECK - .2, 0, 1, .3)
        spur.add(f, Matrix.Translation((reach, 0, 0)) @ Matrix.Rotation(math.pi / 2, 4, "Z"))
        spur.face([(near - .1, -w, DECK), (reach, -w, DECK), (reach, w, DECK), (near - .1, w, DECK)], STONE)
        m.add(spur, turn @ Matrix.Rotation(-math.pi / 4, 4, "Z"))
    # contorno común: zócalo y albardilla con las doce esquinas
    ring, c = [], math.sqrt(.5)
    for q in range(4):
        a = math.pi / 2 * q - math.pi * .75  # espolón suroeste primero
        u, v = Vector((math.cos(a), math.sin(a))), Vector((-math.sin(a), math.cos(a)))
        ring += [tuple(u * near - v * w), tuple(u * reach - v * w), tuple(u * reach + v * w), tuple(u * near + v * w)]
    m.sweep([(.16, -.6), (.16, .12), (.06, .22), (0, .27)], ring, STONE, closed=True)
    m.sweep([(0, DECK - .22), (.07, DECK - .16), (.1, DECK - .1), (.1, DECK - .02), (.07, DECK), (-.05, DECK + .001)], ring, STONE, closed=True)
    m.face([(x, y, DECK) for x, y in square(HALF - .02)], STONE)
    for i in range(4):  # gradas altas
        h = 5.35 - .45 * i
        m.box(-h, h, -h, h, DECK + (STEP - DECK) * i / 4, DECK + (STEP - DECK) * (i + 1) / 4, STONE, "d")
    return m


def sailor(c, x, z, h, lean=0.0, stride=.12, arms=((.3, -.2), (-.3, -.3)), pose="pie", y=-.1):
    """Marinero en relieve: `arms` son los desplazamientos de cada mano respecto a su hombro, en alturas de figura."""
    q = lambda u, v, d=0.0: (x + u * h, y + d * h, z + v * h)  # noqa: E731
    hip = {"pie": .5, "rodilla": .3, "sentado": .16}[pose]
    top = (lean, hip + .3)
    c.limb([q(0, hip), q(lean * .45, hip + .13), q(*top)], (.075 * h, .072 * h, .098 * h), .03)
    c.limb([q(top[0] - .085, top[1] + .01), q(top[0] + .085, top[1] + .01)], (.045 * h, .045 * h), .02)
    c.limb([q(*top), q(top[0] * 1.12, top[1] + .08)], (.036 * h, .034 * h), .01)
    c.ball(q(top[0] * 1.2 + .005, top[1] + .125, -.02), (.05 * h, .055 * h, .064 * h), .008)
    for k, (s, (dx, dz)) in enumerate(zip((-1, 1), arms)):
        a, b = (top[0] + s * .095, top[1]), (top[0] + s * .095 + dx, top[1] + dz)
        side = 1 if dx * dz < 0 else -1
        elbow = ((a[0] + b[0]) / 2 + .05 * side * abs(dz), (a[1] + b[1]) / 2 - .05)
        c.limb([q(*a, -.02), q(*elbow, -.06), q(*b, -.07)], (.038 * h, .032 * h, .026 * h), .012)
    if pose == "pie":
        for s in (-1, 1):
            c.limb([q(s * .04, hip), q(s * (.05 + stride * .5) + .02, hip * .52, -.03), q(s * (.05 + stride), .03)], (.062 * h, .046 * h, .033 * h), .015)
            c.limb([q(s * (.05 + stride), .025), q(s * (.05 + stride) + .06, .015, -.02)], (.03 * h, .024 * h), .01)
    elif pose == "rodilla":
        c.limb([q(-.03, hip), q(-.05, .04, -.03), q(-.26, .03)], (.062 * h, .05 * h, .032 * h), .015)
        c.limb([q(.04, hip), q(.2, .28, -.05), q(.2, .03, -.03)], (.062 * h, .05 * h, .035 * h), .015)
    else:
        for s, u in ((-1, .36), (1, .42)):
            c.limb([q(0, hip - .06), q(u * .55, .1 + .07 * (s > 0), -.04), q(u, .04, -.02)], (.062 * h, .048 * h, .034 * h), .015)


def battle(kind):
    """Relieve de cubierta de propia composición: grupo central, combatientes, cañón, velas y jarcia."""
    m = Mesh()
    c = Clay((-2.76, -.42, -.03), (2.76, .1, 5.53), .042 if not p.Detail.far else .07)
    c.box((0, .05, 2.75), (2.72, .06, 2.75), 0, .01)
    c.box((0, -.06, .1), (2.72, .16, .12), .02, .02)
    s = 1 if kind else -1  # la segunda composición va invertida
    for x, lean in ((-1.55, .1), (1.35, -.06)):  # palos, vergas y velas
        c.limb([(s * x, -.02, 1.6), (s * (x + lean), -.02, 5.4)], (.12, .08), .02)
        for z, w in ((3.55, 1.05), (4.75, .8)):
            c.ball((s * x, -.03, z - .42), (w * .92, .11, .46), .05)
            c.limb([(s * (x - w), -.05, z - .08), (s * (x + w), -.05, z + .1)], (.055, .055), .01)
            for i in range(6):  # paño con bolsas
                u = x - w * .85 + w * 1.7 * i / 5
                c.limb([(s * u, -.03, z - .05), (s * (u + .05), -.11, z - .42), (s * (u + .02), -.05, z - .8)], (.05, .08, .04), .05)
        for i in range(5):
            c.limb([(s * (x + lean * .8), -.03, 4.7), (s * (x - 1.0 + .5 * i), -.05, 2.3)], (.02, .024), .006)
    for i in range(6):
        c.limb([(s * (-.62 + .22 * i), -.04, 2.35), (s * (-.42 + .15 * i), -.04, 5.3)], (.02, .017), .005)
        c.limb([(s * -.62, -.05, 2.7 + .42 * i), (s * .6, -.05, 2.72 + .42 * i)], (.016, .016), .005)
    # segundo término
    for i, (x, h, lean, arms) in enumerate(((-2.2, 1.9, .05, ((.1, .3), (.2, .05))), (-1.25, 2.0, -.06, ((-.18, .22), (.2, -.12))), (-.3, 2.0, .04, ((.05, -.25), (.2, .2))), (.75, 1.95, -.05, ((-.2, .1), (.12, .3))), (1.7, 2.0, .06, ((-.1, -.2), (.24, .12))), (2.35, 1.85, -.08, ((-.24, .15), (.02, -.3))))):
        sailor(c, s * x, .95, h, s * lean, .07, [(s * a, b) for a, b in arms], "pie", -.05)
    # primer término: un herido en brazos de sus compañeros, artilleros y caídos
    h = 2.15
    for x, lean, stride, arms, pose in ((-2.2, .12, .1, ((.25, .1), (.22, -.02)), "pie"), (-1.0, .16, .06, ((.2, -.22), (.16, -.28)), "rodilla"), (.95, -.17, .12, ((-.22, -.2), (-.3, -.22)), "pie"), (1.7, -.05, .05, ((-.2, .02), (.1, -.3)), "rodilla"), (2.3, -.08, .12, ((-.28, .2), (-.05, -.28)), "pie")):
        sailor(c, s * x, .2, h, s * lean, stride, [(s * a, b) for a, b in arms], pose, -.19)
    c.limb([(s * -.75, -.26, .75), (s * -.25, -.28, .98), (s * .25, -.27, 1.02), (s * .55, -.26, 1.22)], (.12, .16, .2, .13), .04)
    c.ball((s * .72, -.27, 1.45), (.12, .12, .14), .01)
    c.limb([(s * -.75, -.26, .75), (s * -1.2, -.24, .34)], (.12, .08), .02)
    c.limb([(s * .45, -.3, 1.15), (s * .1, -.36, .72), (s * -.02, -.36, .5)], (.075, .06, .05), .015)
    c.limb([(s * -1.95, -.3, .62), (s * -1.35, -.33, .8)], (.17, .12), .01)  # cañón
    for x in (-1.95, -1.62):
        c.ball((s * x, -.33, .36), (.16, .05, .16), .01)
    for i in range(5):
        c.limb([(s * (.2 + .32 * i), -.3, .27), (s * (.34 + .32 * i), -.33, .33 + .06 * (i % 2)), (s * (.5 + .32 * i), -.28, .26)], (.05, .07, .05), .03)
    c.rough(.004, 3 + kind)
    c.into(m, BRONZE, 1, (0, 0, 0), .8)
    return m


def pedestal():
    m = Mesh()
    ringed(m, [(.62, STEP - .02), (.62, STEP + .55), (.5, STEP + .66), (.5, STEP + .9), (.3, STEP + 1.05), (.34, STEP + 1.18), (.16, STEP + 1.36), (0, STEP + 1.6), (0, BASE - 2.3)], DIE)
    lo, hi = PLINTH + .1, PLINTH + 5.6
    for q in range(4):
        face, y = Mesh(), -DIE - .01
        for a, b, c, d in ((-2.85, 2.85, lo - .1, lo + .06), (-2.85, 2.85, hi - .06, hi + .1), (-2.85, -2.69, lo + .06, hi - .06), (2.69, 2.85, lo + .06, hi - .06)):
            face.box(a, b, y - .16, y, c, d, BRONZE, "b")
        m.add(face, Matrix.Rotation(math.pi / 2 * q, 4, "Z"))
    z = BASE - 2.3
    ringed(m, [(0, z), (.08, z + .06), (.08, z + .2), (.02, z + .26), (.02, z + 1.0), (.12, z + 1.08), (.16, z + 1.22), (.5, z + 1.36), (.52, z + 1.62), (.62, z + 1.72), (.62, z + 1.8), (.1, z + 2.0), (-.6, BASE), (-1.6, BASE)], DIE)
    if not p.Detail.far:
        for q in range(4):  # dentellones del friso
            face = Mesh()
            for i in range(17):
                x = -DIE + .2 + (2 * DIE - .4) * i / 16
                face.box(x - .09, x + .09, -DIE - .36, -DIE - .1, z + 1.16, z + 1.34, STONE, "b")
            m.add(face, Matrix.Rotation(math.pi / 2 * q, 4, "Z"))
    m.face([(x, y, BASE) for x, y in square(1.7)], STONE)
    return m


def column():
    """Basa ática, fuste de 24 estrías con éntasis, capitel de bronce y cipo cilíndrico."""
    m, r, far = Mesh(), 1.525, p.Detail.far
    m.box(-2.15, 2.15, -2.15, 2.15, BASE - .05, BASE + .55, STONE, "d")
    seg = 16 if far else 48
    m.lathe([(2.1, BASE + .55), (2.14, BASE + .72), (2.08, BASE + .9), (1.86, BASE + .98), (1.72, BASE + 1.12), (1.72, BASE + 1.2), (1.86, BASE + 1.3), (1.92, BASE + 1.42), (1.84, BASE + 1.55), (1.66, BASE + 1.62), (1.62, BASE + 1.72), (r, SHAFT)], (0, 0), STONE, seg)
    n, rows = 24 * (1 if far else 4), []
    for i in range(12):
        t = i / 11
        z = SHAFT + (CAP - SHAFT) * t
        radius, deep = r * (1 - .135 * t ** 1.7), 0 if i in (0, 11) or far else .085
        rows.append([((radius - deep * (0, .75, 1, .75)[k % 4]) * math.cos(2 * math.pi * k / n), (radius - deep * (0, .75, 1, .75)[k % 4]) * math.sin(2 * math.pi * k / n), z) for k in range(n)])
    rows.insert(1, [(x, y, SHAFT + .3) for x, y, _ in rows[1]])
    rows.insert(-1, [(x, y, CAP - .3) for x, y, _ in rows[-2]])
    m.grid(rows, STONE, close=True, smooth=far)
    k_, cap = 3.7, Mesh()
    p.capital(cap, 0, 0, 0, (HEAD - CAP) / k_, r * .865 / k_)
    cap.names = [BRONZE if q == STONE else q for q in cap.names]
    m.add(cap, Matrix.Translation((0, 0, CAP)) @ Matrix.Scale(k_, 4))
    m.box(-1.3, 1.3, -1.3, 1.3, HEAD - .05, HEAD + .35, STONE, "d")
    m.lathe([(1.22, HEAD + .35), (1.22, HEAD + .55), (1.08, HEAD + .7), (1.05, FEET - .75), (1.14, FEET - .6), (1.3, FEET - .5), (1.3, FEET - .3), (1.12, FEET - .2)], (0, 0), STONE, seg, cap=True)
    m.lathe([(1.0, FEET - .21), (1.0, FEET)], (0, 0), STONE, seg, cap=True)
    return m


def hat(c):
    """Bicornio puesto de través, con escarapela y diamante."""
    c.ball((0, .015, .085), (.115, .118, .05), .01)
    fan = [(-.23, .05), (-.15, .125), (-.05, .185), (.05, .185), (.15, .125), (.23, .05)]
    for y in (-.045, .06):
        c.limb([(x, y, z) for x, z in fan], (.02, .036, .042, .042, .036, .02), .015)
    c.ball((0, .01, .12), (.15, .05, .07), .03)
    c.ball((.04, -.09, .15), (.03, .014, .036), .006)


def admiral():
    """Nelson: casaca de vicealmirante, manga derecha vacía prendida al pecho, mano izquierda en la espada y cabo adujado detrás."""
    m, s = Mesh(), 2.68
    c = Clay(LOW, HIGH, VOXEL * (2 if p.Detail.far else 1))
    trousers(c, .09, .07)
    trunk(c, .98)
    c.ball((0, .005, 1.0), (.165, .125, .14), .06)
    for q in (-1, 1):
        for i in range(4):  # faldones hasta media pierna
            a = .12 + .2 * i
            c.limb([(q * .14, .02 + .03 * i, 1.12), (q * (.2 - .03 * i), .03 + .05 * i, .85), (q * (.21 - .035 * i), .05 + .055 * i, .56 - .02 * a)], (.06, .05, .042), .05)
        c.limb([(q * .07, -.09, 1.53), (q * .085, -.14, 1.36), (q * .075, -.15, 1.14)], (.028, .036, .02), .012)  # solapas
        c.limb([(q * .15, -.02, 1.53), (q * .235, .0, 1.51)], (.03, .045), .01)  # charreteras
        for i in range(5):
            c.limb([(q * .235, -.05 + .025 * i, 1.5), (q * .262, -.055 + .028 * i, 1.43)], (.012, .01), .004)
        c.limb([(q * .1, .01, .34), (q * .1, .0, .3)], (.082, .08), .01)
    for i in range(6):
        c.ball((0, -.152 + .002 * i, 1.12 + .062 * i), (.011, .01, .011), .003)
    c.limb([(-.03, -.12, 1.53), (.03, -.12, 1.44)], (.03, .022), .01)
    for x, z in ((.1, 1.37), (.1, 1.29), (.135, 1.33), (.065, 1.33)):  # órdenes sobre el pecho
        c.ball((x, -.155, z), (.022, .01, .022), .004)
    c.limb([(-.215, .01, 1.465), (-.3, .0, 1.22), (-.12, -.16, 1.2)], (.074, .062, .034), .028)  # manga vacía
    arm(c, 1, (.33, .02, 1.2), (.29, -.12, .98))
    c.limb([(.3, -.16, 1.0), (.33, -.05, .78), (.35, .1, .22)], (.026, .024, .02), .008)
    c.limb([(.26, -.15, 1.0), (.34, -.17, 1.0)], (.014, .014), .004)
    for i in range(4):  # cabo adujado
        ring = [((.2 - .015 * i) * math.cos(a), .27 + (.17 - .012 * i) * math.sin(a), .035 + .055 * i) for a in (2 * math.pi * k / 14 for k in range(15))]
        c.limb(ring, (.034,) * 15, .006)
    cast(m, c, s, 0, STONE, .5, 0, "corto", None, crown=hat)
    return m


def lion():
    """León echado con las manos extendidas, mirando a +X; 6,1 m de largo."""
    m, s = Mesh(), 1.8
    c = clay((-1.72, -.82, -.02), (1.84, .82, 1.92), .0245 * 1.3)
    c.limb([(-1.12, 0, .5), (-.4, 0, .56), (.5, 0, .68)], (.4, .37, .43), .1)
    c.ball((-1.2, 0, .46), (.42, .43, .44), .08)
    c.ball((-.5, 0, .38), (.6, .4, .32), .08)
    for i in range(4):  # costillar y pliegue del ijar
        for q in (-1, 1):
            c.limb([(-.15 - .14 * i, q * .3, .84), (-.2 - .14 * i, q * .42, .55), (-.12 - .14 * i, q * .4, .28)], (.03, .045, .03), .05)
    c.limb([(.42, 0, .8), (.6, 0, 1.2), (.7, 0, 1.44)], (.47, .42, .33), .08)
    c.ball((.62, 0, .5), (.42, .4, .5), .08)
    # cabeza
    c.ball((.84, 0, 1.5), (.27, .215, .245), .03)
    c.limb([(.92, 0, 1.45), (1.17, 0, 1.36)], (.17, .128), .04)
    c.limb([(.88, 0, 1.6), (1.1, 0, 1.5), (1.2, 0, 1.44)], (.095, .085, .07), .03)  # caña de la nariz
    c.ball((1.265, 0, 1.44), (.045, .082, .05), .012)
    c.limb([(.88, 0, 1.24), (1.14, 0, 1.19)], (.12, .085), .02)  # mandíbula
    c.limb([(1.1, 0, 1.16), (1.12, 0, 1.06)], (.07, .035), .02)  # mechón del mentón
    for q in (-1, 1):
        c.ball((1.17, q * .075, 1.36), (.105, .072, .075), .015)  # belfos
        c.limb([(1.0, q * .15, 1.27), (1.2, q * .09, 1.275), (1.27, 0, 1.3)], (.012, .012, .012), .004)
        c.limb([(.99, q * .15, 1.67), (1.1, q * .07, 1.62)], (.05, .04), .02)  # ceja
        c.carve((1.085, q * .12, 1.565), (.045, .035, .026), .012)
        c.ball((1.06, q * .108, 1.56), (.03, .03, .024), .004)
        c.ball((.93, q * .17, 1.43), (.12, .07, .12), .03)  # pómulo
        c.carve((1.29, q * .04, 1.43), (.022, .02, .016), .006)
        c.ball((.72, q * .235, 1.68), (.05, .065, .085), .02)  # oreja
        c.carve((.765, q * .245, 1.685), (.03, .035, .05), .01)
    # melena: masa del cuello y del pecho, puntas en el borde y mechones largos que nacen en la cara y caen ondulando
    for q in (-1, 1):
        c.ball((.52, q * .2, 1.08), (.36, .3, .56), .06)
        c.ball((.72, q * .15, .78), (.3, .25, .46), .06)
    c.ball((.64, 0, 1.62), (.26, .3, .24), .06)
    for i in range(19):
        a = 2 * math.pi * i / 19 - math.pi / 2
        y, h = math.cos(a), math.sin(a)
        x, z, k_ = .34 + .5 * max(0, -h) ** 2, .95 + (.78 if h > 0 else .5) * h, .035 * math.sin(2.7 * i)
        c.limb([(x + .12, y * .4, z + .1), (x + .02, y * .52 + k_, z - .03), (x - .04, y * .5 - k_, z - .2)], (.12, .09, .015), .03)
    fx, fz = c.x - 1.0, c.z - 1.5
    far_, angle = np.sqrt(fx ** 2 + c.y ** 2 + fz ** 2), np.arctan2(c.y, -fz - .95 * np.maximum(0, .97 - c.x))  # hacia atrás, el pelo cae
    mane = np.clip((far_ - .27) / .1, 0, 1) * np.clip((1.36 - far_) / .15, 0, 1) * np.clip((1.06 - c.x) / .08, 0, 1) * np.clip((c.x - .1) / .12, 0, 1) * np.clip((c.z - .3) / .1, 0, 1)
    c.d = c.d + mane * (.034 * np.sin(23 * angle + 2.2 * np.sin(5.5 * far_ + 2 * np.sin(3 * angle))) + .014 * np.sin(41 * angle + 3 * np.sin(7 * far_ + angle)) + .02 * np.clip((far_ - .5) / .2, 0, 1) * np.sin(58 * angle + 2.5 * np.sin(8 * far_ + 5 * angle)))
    for q in (-1, 1):
        c.limb([(.5, q * .36, .5), (.62, q * .4, .22), (1.05, q * .36, .17), (1.5, q * .32, .13)], (.2, .17, .135, .115), .05)
        c.ball((1.6, q * .32, .115), (.2, .15, .125), .03)
        for k in range(4):
            c.limb([(1.62, q * .32 - .105 + .07 * k, .15), (1.78, q * .32 - .11 + .073 * k, .06)], (.045, .036), .012)
        c.ball((-1.0, q * .38, .42), (.42, .2, .38), .05)
        c.limb([(-.75, q * .52, .16), (-.95, q * .56, .12), (-.35, q * .6, .1)], (.12, .115, .09), .04)
        c.ball((-.24, q * .6, .09), (.17, .115, .1), .03)
        for k in range(3):
            c.limb([(-.2, q * .6 - .065 + .065 * k, .11), (-.07, q * .6 - .07 + .07 * k, .05)], (.04, .032), .01)
    c.limb([(-1.55, .05, .42), (-1.66, .3, .16), (-1.45, .62, .08), (-1.0, .72, .07), (-.62, .74, .07)], (.075, .06, .05, .045, .04), .03)
    for i in range(5):
        c.limb([(-.66, .72 + .01 * i, .08), (-.38, .66 + .035 * i, .06)], (.05, .02), .015)
    c.box((.05, 0, .0), (1.62, .7, .05), .02, .02)
    c.rough(.006, 5)
    c.into(m, BRONZE, s, (-.15, 0, 0), .8 if p.Detail.far else .45)
    return m


def build(define, put):
    define("plataforma", platform(), Matrix())
    define("pedestal", pedestal(), Matrix())
    define("columna", column(), Matrix())
    for q in range(4):
        at = Matrix.Rotation(math.pi / 2 * q, 4, "Z") @ Matrix.Translation((0, -DIE - .02, PLINTH + .1))
        define(f"relieve_{q}", battle(q), at) if q < 2 else put(f"relieve_{q - 2}", at)
    define("nelson", admiral(), Matrix.Translation((0, 0, FEET)))
    beast = lion()
    for i in range(4):
        at = Matrix.Rotation(-math.pi / 4 + math.pi / 2 * i, 4, "Z") @ Matrix.Translation((13.3, 0, DECK))
        define("leon", beast, at) if not i else put("leon", at)
