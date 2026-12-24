"""Cuerpo central de la fachada: pórtico corintio de columnas pareadas, frontón, portada y ático con urnas."""
import math
import random

from mathutils import Matrix, Vector

import parts as p
from mesh import Mesh
from parts import DARK, OAK, RUSTIC, STONE, WALL
from treasury import (BAND, BAND_P, CAP_TOP, CENTER_CORNICE, CENTER_TOP, CORNICE, IMPOST, IMPOST_P, PLINTH, PORTICO, SIDE,
                      aedicule, attic_window, balustrade, base_wall, entablature, pedestal, teeth)

HALF, FRONT = PORTICO / 2, -1.9
PAIRS = (-6.4, -1.7, 1.7, 6.4)
PEAK = 26.7


def side(seed):
    """Cuerpo intermedio de 4 m entre ala y pórtico; X=0 en el lado del ala."""
    m, rng, w, x = Mesh(), random.Random(seed), SIDE, 2.45
    ground, mezz = (x - .6, x + .6, 2.3, 5.25), (x - .56, x + .56, 7.3, 9.0)
    base_wall(m, 0, w, 0, [ground, mezz])
    p.window(m, x, 2.3, 5.25, 1.2, .38, rng, 3, 6)
    p.window(m, x, 7.3, 9.0, 1.12, .38, rng, 3, 3)
    p.voussoirs(m, x, 5.25, 1.2, 0)
    m.box(x - .8, x + .8, -.15, .5, 2.12, 2.3, STONE, "b")
    line = [(0, 3), (0, 0), (w, 0)]
    flank = Mesh()
    flank.rustic(0, 3, .8, BAND - .28, 0, [], RUSTIC, .5)
    flank.rustic(0, 3, BAND, 9.47, 0, [], RUSTIC, .5)
    flank.wall(0, 3, IMPOST, 20.2, .35, [], WALL)
    m.add(flank, Matrix(((0, 1, 0, 0), (-1, 0, 0, 3), (0, 0, 1, 0), (0, 0, 0, 1))))
    for profile in (PLINTH, BAND_P, IMPOST_P):
        m.sweep(profile, line, STONE, caps=False, step=1.2)
    windows = [(x - .6, x + .6, 11.35, 14.4), (x - .575, x + .575, 17.45, 19.4)]
    m.wall(-.05, .4, IMPOST, 20.2, 3, [], WALL)  # cierra la esquina con el ala
    m.wall(.3, w, IMPOST, 20.2, .35, windows, WALL)
    for o in windows:
        m.reveal(o, .35, .4, STONE)
    aedicule(m, x, .35, rng, True, width=1.2)
    attic_window(m, x, .35, rng)
    p.pilaster(m, .62, 1.14, .05, .3, IMPOST, CAP_TOP)
    m.sweep(entablature(CAP_TOP, CORNICE, .95), [(.05, 3), (.05, .05), (w, .05)], STONE, caps=False, step=1.2)
    teeth(m, .1, w, .05, CAP_TOP, CORNICE, .95)
    return m


def flank_portico(m, sign):
    """Costado del basamento y retorno del pórtico (1,9 m)."""
    f = Mesh()
    f.rustic(0, -FRONT, .8, BAND - .28, 0, [], RUSTIC, .5)
    f.rustic(0, -FRONT, BAND, 9.47, 0, [], RUSTIC, .5)
    left = Matrix(((0, 1, 0, -HALF), (-1, 0, 0, 0), (0, 0, 1, 0), (0, 0, 0, 1)))
    m.add(f, left if sign < 0 else Matrix.Scale(-1, 4, (1, 0, 0)) @ left)


def tympanum(m, y):
    """Grupo escultórico del frontón: figuras esquemáticas en altorrelieve, simétricas y decrecientes."""
    def blob(x, z, rx, rz, depth, tilt=0.0):
        rows, n = [], 10
        for r, d in ((1, 0), (.92, .45), (.7, .8), (.4, .96), (.03, 1)):
            row = []
            for k in range(n):
                q = 2 * math.pi * k / n
                u, v = rx * r * math.cos(q), rz * r * math.sin(q)
                row.append((x + u * math.cos(tilt) - v * math.sin(tilt), y - depth * d, z + u * math.sin(tilt) + v * math.cos(tilt)))
            rows.append(row)
        m.grid(rows, STONE, close=True)
    base = CORNICE + .35
    figures = [(0, 1.0), (-1.15, .86), (1.2, .84), (-2.3, .72), (2.35, .7), (-3.4, .56), (3.4, .57), (-4.5, .42), (4.55, .41), (-5.6, .28), (5.6, .28)]
    for i, (x, s) in enumerate(figures):
        h, lean = 2.35 * s, -.28 * math.copysign(min(1, abs(x) / 3), x)
        blob(x, base + h * .3, .5 * s + .12, h * .32, .42, lean)
        blob(x + lean * -.5, base + h * .62, .3 * s + .05, h * .23, .5, lean)
        blob(x + lean * -.95, base + h * .92, .15 * s + .03, .19 * s + .03, .42)
        for side_ in (-1, 1):
            a = Vector((x + side_ * .24 * s, y - .4, base + h * .75))
            m.tube([a, a + Vector((side_ * .34 * s, -.12, -.3 * s)), a + Vector((side_ * (.62 if i % 2 else .3) * s, -.05, (.28 if i % 3 else -.75) * s))], .085 * s + .02, STONE, 6)
        for k in range(4):  # pliegues
            u = x + (k - 1.5) * .2 * s
            m.tube([(u, y - .4, base + h * .5), (u + .1 * s, y - .47, base + h * .28), (u + .02, y - .38, base + .02)], .05 * s + .01, STONE, 5)


def doorway(m, rng):
    """Portada: gran arco con guirnaldas y cabeza en la clave, frontón sobre dos columnas, jambas de granito y escalera."""
    y, spring, r = FRONT, 6.0, 2.25
    back = y + .55
    # machones almohadillados y muro del arco
    for s in (-1, 1):
        a, b = sorted((s * r, s * 2.95))
        m.rustic(a, b, .8, spring, y - .22, [], RUSTIC, .5)
        m.box(a, b, y - .3, y + .1, 0, .8, p.GRANITE, "bd")
        m.sweep([(0, spring - .25), (.1, spring - .2), (.14, spring), (-.2, spring)], [(a, y + .1), (a, y - .22), (b, y - .22), (b, y + .1)], STONE, caps=False)
        x = s * r
        face = [(x, y - .22, 0), (x, back, 0), (x, back, spring), (x, y - .22, spring)]
        m.face(face if s < 0 else face[::-1], STONE)
        side_ = s * 2.95
        face = [(side_, y - .22, spring), (side_, y, spring), (side_, y, 9.45), (side_, y - .22, 9.45)]
        m.face(face if s > 0 else face[::-1], STONE)
    p.spandrel(m, 0, spring, r, -2.95, 2.95, 9.45, y - .22, STONE, 22)
    p.arch(m, 0, spring, r, y - .22, .8, .48, 17, STONE, .06)
    fan = [(r * math.cos(math.pi * i / 16), back, spring + r * math.sin(math.pi * i / 16)) for i in range(17)]
    m.face(fan, WALL)
    p.head(m, 0, y - .3, 8.75, 1.35)
    for s in (-1, 1):
        p.garland(m, (s * .75, 9.05), (s * 2.2, 8.95), .55, y - .24, rng)
        p.garland(m, (s * 2.45, 8.95), (s * 2.6, 7.25), .05, y - .24, rng, .12)
        for cx in (.62, 2.35):
            for k in range(5):  # lazos
                q = math.pi * (.1 + .2 * k)
                m.tube([(s * cx, y - .3, 9.05), (s * cx + .2 * math.cos(q), y - .4, 9.05 + .16 * math.sin(q)), (s * cx + .27 * math.cos(q + .5), y - .28, 9.0 + .1 * math.sin(q))], .035, STONE, 5)
    # columnas y frontón
    for s in (-1, 1):
        c = s * 1.88
        m.box(c - .4, c + .4, y - 1.25, y - .3, 0, .95, p.GRANITE, "d")
        m.lathe([(.38, .95), (.38, 1.05), (.33, 1.1), (.36, 1.17), (.33, 1.25), (.28, 1.3), (.285, 2.6), (.27, 3.6), (.235, 4.55), (.27, 4.6), (.24, 4.66), (.24, 4.78), (.33, 4.92), (.36, 4.98), (.36, 5.08)], (c, y - .82), STONE, 22)
        plan = [(c - .33, y), (c - .33, y - 1.15), (c + .33, y - 1.15), (c + .33, y)]
        m.sweep([(-.1, 5.08), (0, 5.08), (0, 5.3), (.05, 5.33), (0, 5.36), (0, 5.52), (.08, 5.56), (.2, 5.62), (.24, 5.75), (-.3, 5.78)], plan, STONE, caps=False)
    m.box(-1.55, 1.55, y - .85, y - .3, 5.08, 5.72, STONE, "b")
    apex, w = 6.95, 2.55
    for s in (-1, 1):
        n = 10
        for i in range(n):
            a, b = s * w * (1 - i / n), s * w * (1 - (i + 1) / n)
            za, zb = 5.72 + (apex - 5.95) * (1 - abs(a) / w), 5.72 + (apex - 5.95) * (1 - abs(b) / w)
            prof = ((.8, -.12), (1.12, -.1), (1.16, 0), (1.32, .06), (1.36, .2), (0, .24))
            for (o0, h0), (o1, h1) in zip(prof, prof[1:]):
                quad = [(a, y - o0, za + h0), (b, y - o0, zb + h0), (b, y - o1, zb + h1), (a, y - o1, za + h1)]
                m.face(quad if s < 0 else quad[::-1], STONE if h1 < .22 else p.LEAD)
            t = (a + b) / 2
            zt = 5.72 + (apex - 5.95) * (1 - abs(t) / w)
            m.box(t - .06, t + .06, y - 1.1, y - .8, zt - .2, zt - .1, STONE, "bt")
    m.polygon([(-w, 5.72), (w, 5.72), (0, 6.8)], y - .85, y - .75, STONE)
    p.cartouche(m, 0, 6.12, y - .82, .95, .72)
    # granito, puerta y montante
    d = y + .25
    for s in (-1, 1):
        a, b = sorted((s * 1.2, s * 1.62))
        m.box(a, b, y - .3, d + .3, .6, 5.08, p.GRANITE, "b")
        a, b = sorted((s * 1.2, s * 1.34))
        m.box(a, b, y - .38, y - .28, .6, 4.9, p.GRANITE, "b")
        a, b = sorted((s * 1.6, s * r))
        m.box(a, b, y + .1, back, 0, 5.08, STONE, "b")
        a, b = sorted((s * .01, s * 1.2))
        m.box(a, b, d, d + .1, .6, 4.0, OAK, "b")
        for z0, z1 in ((.72, 1.25), (1.35, 2.05), (2.15, 2.55), (2.65, 3.3), (3.4, 3.88)):
            m.block(a + .14, b - .14, z0, z1, d - .035, OAK, .035)
            m.block(a + .26, b - .26, z0 + .1, z1 - .1, d - .06, OAK, .03)
    p.blob(m, (.16, d - .08, 1.75), .05)
    m.box(-1.2, 1.2, y - .3, d + .3, 4.62, 5.08, p.GRANITE, "b")
    m.box(-1.2, 1.2, d - .04, d + .1, 4.0, 4.14, OAK, "b")
    m.face([(-1.2, d + .04, 4.14), (1.2, d + .04, 4.14), (1.2, d + .04, 4.62), (-1.2, d + .04, 4.62)], p.GLASS)
    m.face([(-1.2, d + .5, 4.14), (1.2, d + .5, 4.14), (1.2, d + .5, 4.62), (-1.2, d + .5, 4.62)], DARK)
    m.face([(-3, d + .62, 0), (3, d + .62, 0), (3, d + .62, 6), (-3, d + .62, 6)], DARK)
    m.box(-r, r, y - .3, back, 5.72, 5.95, STONE, "b")
    for i in range(4):
        m.box(-1.48, 1.48, y - 1.55 + .3 * i, d, .15 * i, .15 * (i + 1), p.GRANITE, "bdlr")


def portico(seed):
    """X=0 en el eje de la fachada."""
    m, rng = Mesh(), random.Random(seed)
    ground = [(s * 5.2 - .6, s * 5.2 + .6, 2.3, 5.25) for s in (-1, 1)]
    mezz = [(s * 5.2 - .56, s * 5.2 + .56, 7.3, 9.0) for s in (-1, 1)]
    arch_hole = [(-2.4, 2.4, .5, BAND - .28), (-2.4, 2.4, BAND, 9.47)]
    low, high = ground + arch_hole[:1], mezz + arch_hole[1:]
    m.rustic(-HALF, HALF, .8, BAND - .28, FRONT, low, RUSTIC, .5)
    m.rustic(-HALF, HALF, BAND, 9.47, FRONT, high, RUSTIC, .5)
    for o in ground + mezz:
        m.reveal(o, FRONT, .5, STONE)
    for s in (-1, 1):
        flank_portico(m, s)
        x = s * 5.2
        p.window(m, x, 2.3, 5.25, 1.2, FRONT + .38, rng, 3, 6)
        p.window(m, x, 7.3, 9.0, 1.12, FRONT + .38, rng, 3, 3)
        p.voussoirs(m, x, 5.25, 1.2, FRONT)
        m.box(x - .8, x + .8, FRONT - .15, FRONT + .5, 2.12, 2.3, STONE, "b")
    outline = [(-HALF, .1), (-HALF, FRONT), (HALF, FRONT), (HALF, .1)]
    m.sweep(PLINTH, outline[:2] + [(-2.9, FRONT)], STONE, caps=False, step=1.2)
    m.sweep(PLINTH, [(2.9, FRONT)] + outline[2:], STONE, caps=False, step=1.2)
    m.sweep(BAND_P, outline[:2] + [(-2.9, FRONT)], STONE, caps=False, step=1.2)
    m.sweep(BAND_P, [(2.9, FRONT)] + outline[2:], STONE, caps=False, step=1.2)
    m.sweep(IMPOST_P, outline, STONE, caps=False, step=1.2)
    doorway(m, rng)
    # galería: suelo, fondo, techo y columnas
    back = 1.9
    m.face([(-HALF, FRONT + .5, IMPOST + .03), (HALF, FRONT + .5, IMPOST + .03), (HALF, back, IMPOST + .03), (-HALF, back, IMPOST + .03)], STONE)
    m.face([(-HALF, back, 20.1), (HALF, back, 20.1), (HALF, FRONT + .6, 20.1), (-HALF, FRONT + .6, 20.1)], STONE)
    r, bays = .86, (-4.05, 0, 4.05)
    m.wall(-HALF, HALF, IMPOST, 20.2, back, [(x - r, x + r, 11.0, 13.8 + r) for x in bays], WALL)
    for x in bays:  # serliana con arco, columnillas, clave y panel con guirnalda
        p.spandrel(m, x, 13.8, r, x - r, x + r, 13.8 + r, back, WALL)
        p.arch(m, x, 13.8, r, back, .4, .42, 9, STONE, .1)
        for s in (-1, 1):
            face = [(x + s * r, back, 11.0), (x + s * r, back + .4, 11.0), (x + s * r, back + .4, 13.8), (x + s * r, back, 13.8)]
            m.face(face if s < 0 else face[::-1], STONE)
            c = x + s * 1.12
            m.lathe([(.2, 11.0), (.2, 11.12), (.16, 11.2), (.16, 12.3), (.14, 13.3), (.2, 13.42), (.2, 13.5)], (c, back - .22), STONE, 12)
            m.box(c - .26, c + .26, back - .48, back, 13.5, 13.82, STONE, "b")
            m.box(c - .3, c + .3, back - .5, back, IMPOST, 11.0, STONE, "bd")
        p.window(m, x, 11.0, 13.8, 2 * r, back + .3, rng, 4, 5)
        fan = [(x + r * math.cos(math.pi * i / 12), back + .33, 13.8 + r * math.sin(math.pi * i / 12)) for i in range(13)]
        m.face(fan, p.GLASS)
        m.face([(a, back + .8, q) for a, _, q in fan], DARK)
        for i in range(1, 5):
            q = math.pi * i / 5
            m.tube([(x, back + .3, 13.85), (x + r * math.cos(q), back + .3, 13.8 + r * math.sin(q))], .025, p.FRAME, 4)
        for x0, x1, z0, z1 in ((-1.35, 1.35, 16.6, 16.75), (-1.35, 1.35, 18.75, 18.9), (-1.35, -1.2, 16.75, 18.75), (1.2, 1.35, 16.75, 18.75)):
            m.box(x + x0, x + x1, back - .08, back, z0, z1, STONE, "b")
        p.garland(m, (x - .8, 18.1), (x + .8, 18.1), .6, back, rng)
        p.cartouche(m, x, 18.0, back, .8, .6)
    for s in (-1, 1):
        x = s * (HALF - .02)
        face = [(x, back, IMPOST), (x, .35, IMPOST), (x, .35, 20.2), (x, back, 20.2)]
        m.face(face if s > 0 else face[::-1], WALL)
        p.pilaster(m, s * (HALF - .62), 1.1, .1, .4, IMPOST, CAP_TOP)
    for pair in PAIRS:
        for dx in (-.8, .8):
            if abs(pair) > 6:
                x = pair + dx + (.75 if pair > 0 else -.75)
            else:
                x = pair + dx
            p.column(m, x, FRONT + 1.02, IMPOST, CAP_TOP, .54, flutes=24)
    for x in (-4.05, 0, 4.05):
        balustrade(m, x - .92, x + .92, FRONT + .75, IMPOST, 1.0, ends=False)
    # entablamento y frontón
    y = FRONT + .5
    m.sweep(entablature(CAP_TOP, CORNICE, .95), [(-HALF, .1), (-HALF, y), (HALF, y), (HALF, .1)], STONE, caps=False, step=1.2)
    teeth(m, -HALF, HALF, y, CAP_TOP, CORNICE, .95)
    w, z = HALF + .95, CORNICE + .05
    m.polygon([(-w + .9, z), (w - .9, z), (0, PEAK - .75)], y + .12, y + .2, WALL)
    tympanum(m, y + .1)
    slope = (PEAK - z - .25) / w
    for s in (-1, 1):
        n = 14
        for i in range(n):
            a, b = s * w * (1 - i / n), s * w * (1 - (i + 1) / n)
            za, zb = z + slope * (w - abs(a)), z + slope * (w - abs(b))
            prof = ((-.12, -.45), (.12, -.42), (.18, -.3), (.6, -.22), (.8, -.2), (.8, 0), (.95, .1), (.95, .22), (-2.1, .3))
            for (o0, h0), (o1, h1) in zip(prof, prof[1:]):
                quad = [(a, y - o0, za + h0), (b, y - o0, zb + h0), (b, y - o1, zb + h1), (a, y - o1, za + h1)]
                m.face(quad if s < 0 else quad[::-1], STONE if h1 < .25 else p.LEAD)
            for k in range(2):
                t = a + (b - a) * (k + .5) / 2
                zt = z + slope * (w - abs(t))
                m.box(t - .13, t + .13, y - .55, y - .1, zt - .38, zt - .24, STONE, "bt")
    return m


def attic(seed):
    """Ático del cuerpo central: 25,6 m, óculos con corona, cornisa, balaustrada y urnas."""
    m, w = Mesh(), HALF + SIDE - .1
    y0, y1, z = .3, 1.0, CORNICE + .05
    for s in (-1, 1):
        a, b = sorted((s * (HALF - .4), s * w))
        c = (a + b) / 2 + s * .25
        m.rustic(a, b, z, 26.5, y0, [(c - .52, c + .52, 24.0, 25.7)], STONE, .42, 1.4, .03)
        ring = [(c + .5 * math.cos(2 * math.pi * k / 20), 24.85 + .82 * math.sin(2 * math.pi * k / 20)) for k in range(20)]
        m.face([(x, y0 + .4, q) for x, q in ring], DARK)
        m.grid([[(c + (.52 + r) * math.cos(2 * math.pi * k / 20), y0 - d, 24.85 + (.85 + r) * math.sin(2 * math.pi * k / 20)) for k in range(20)] for r, d in ((.32, 0), (.28, .1), (.05, .1), (-.04, 0), (-.04, -.45))], STONE, close=True)
        for k in range(10):  # corona de laurel
            q = 2 * math.pi * k / 10
            m.tube([(c + .72 * math.cos(q), y0 - .1, 24.85 + 1.05 * math.sin(q)), (c + .8 * math.cos(q + .3), y0 - .22, 24.85 + 1.13 * math.sin(q + .3)), (c + .72 * math.cos(q + .6), y0 - .1, 24.85 + 1.05 * math.sin(q + .6))], .11, STONE, 6)
        end = Mesh()
        end.rustic(0, 9, z, 26.5, 0, [], STONE, .42, 1.4, .03)
        left = Matrix(((0, 1, 0, -w), (-1, 0, 0, 9.3), (0, 0, 1, 0), (0, 0, 0, 1)))
        m.add(end, left if s < 0 else Matrix.Scale(-1, 4, (1, 0, 0)) @ left)
        inner = s * (HALF - .4)
        face = [(inner, y0, z), (inner, y1, z), (inner, y1, 26.5), (inner, y0, 26.5)]
        m.face(face if s < 0 else face[::-1], STONE)
    k = HALF - .4
    m.rustic(-k, k, z, 26.5, y1, [], STONE, .42, 1.4, .03)
    for x in (-5.2, 0, 5.2):
        m.box(x - .55, x + .55, y0 + .25, y1, z, 26.5, STONE, "bd")
    plan = [(-w, 9.3), (-w, y0), (-k, y0), (-k, y0 + .25), (k, y0 + .25), (k, y0), (w, y0), (w, 9.3)]
    m.sweep(entablature(26.45, CENTER_CORNICE, .6), plan, STONE, caps=False, step=1.2)
    t, h = CENTER_CORNICE + .05, CENTER_TOP - CENTER_CORNICE
    stops = (-w + .45, -k, -4.2, 0, 4.2, k, w - .45)
    yb = .75
    for a, b in zip(stops, stops[1:]):
        balustrade(m, a + .4, b - .4, yb, t, h, ends=False)
    for x in stops:
        pedestal(m, x, yb, t, h, .8)
        p.urn(m, x, yb, t + h, 2.2)
    for s in (-1, 1):
        for yy in (5.0, 9.0):
            pedestal(m, s * (w - .45), yy, t, h, .8)
            p.urn(m, s * (w - .45), yy, t + h, 2.2)
        rail = Mesh()
        balustrade(rail, .4, 3.85, 0, t, h, ends=False)
        balustrade(rail, 4.65, 7.85, 0, t, h, ends=False)
        m.add(rail, Matrix(((0, 1, 0, s * (w - .45)), (-1, 0, 0, 9.0), (0, 0, 1, 0), (0, 0, 0, 1))))
    m.face([(-w, y0, t), (w, y0, t), (w, 10, t), (-w, 10, t)], p.LEAD)
    m.lathe([(.12, t), (.1, t + 4), (.07, t + 11), (.12, t + 11.05), (.12, t + 11.2), (.01, t + 11.3)], (0, 6), "blanco", 10)
    return m
