"""Queen Eleanor Memorial Cross (E. M. Barry y Thomas Earp, 1864-65), en la explanada de la estación de Charing Cross.

Local: centro del monumento, X hacia Villiers Street a la inversa del marco de la estación, frente a -Y (Strand), Z en metros ODN.
Medido en el LiDAR: sitio y ancho del pie. De dos fotografías consultadas: planta ochavada, tres cuerpos, ocho reinas bajo doseles,
ángeles arrodillados y aguja con cardinas. Altura de 21,3 m (los «70 pies» habituales), sin fuente oficial comprobada.
"""
import math

from mathutils import Matrix

import gothic as g
import kit
import parts as p
from mesh import Mesh
from parts import STONE, shift

RED = "arenisca"
BASE = 12.8


def steps():
    m = Mesh()
    for i, (r, h) in enumerate(((2.55, .22), (2.25, .44), (1.98, .66))):
        g.octa(m, 0, 0, [(r, BASE - (.6 if i == 0 else .1)), (r, BASE + h - .03), (r - .03, BASE + h), (r - .4, BASE + h)], "granito_rojo" if i == 2 else STONE)
    return m


def side_low():
    """Cara del cuerpo bajo: dos luces ciegas con escudo bajo un gablete, entre pináculos."""
    m = Mesh()
    r, z0 = 1.55, BASE + .66
    w = r * math.tan(math.pi / 8)
    m.sweep([(.22, z0), (.22, z0 + .35), (.08, z0 + .5), (0, z0 + .52)], [(-w, 0), (w, 0)], STONE, caps=False)
    m.wall(-w, w, z0 + .5, z0 + 5.2, 0, [(-w + .14, w - .14, z0 + .75, z0 + 4.1)], STONE, g.far() and 9 or 1)
    m.reveal((-w + .14, w - .14, z0 + .75, z0 + 4.1), 0, .16, STONE)
    m.face([(-w + .14, .16, z0 + .75), (w - .14, .16, z0 + .75), (w - .14, .16, z0 + 4.1), (-w + .14, .16, z0 + 4.1)], RED)
    for x in (-w + .16, 0, w - .16):
        m.box(x - .035, x + .035, .02, .16, z0 + .75, z0 + 3.4, STONE, "btd")
    for x in (-w / 2 + .07, w / 2 - .07):  # escudos de Inglaterra, León, Castilla y Ponthieu, sin labrar
        curve = g.pointed(x, w / 2 - .12, z0 + 3.3, .55)
        for (a, c), (b, d) in zip(curve, curve[1:]):
            m.face([(a, .03, c), (b, .03, d), (b, .03, z0 + 4.1), (a, .03, z0 + 4.1)], STONE)
        m.polygon([(x, z0 + 1.75), (x + .17, z0 + 2.0), (x + .19, z0 + 2.4), (x - .19, z0 + 2.4), (x - .17, z0 + 2.0)], .06, .17, STONE)
    # gablete con cardinas
    top = z0 + 5.35
    m.polygon([(-w + .1, z0 + 3.95), (-w + .2, z0 + 3.9), (0, top - .25), (w - .2, z0 + 3.9), (w - .1, z0 + 3.95), (0, top)], -.14, .02, STONE)
    if not g.far():
        for i in range(1, 5):
            for s in (-1, 1):
                g.crocket(m, s * (w - .1) * (1 - i / 5), -.1, z0 + 3.98 + (top - z0 - 3.9) * i / 5, .075)
    g.crocket(m, 0, -.08, top + .1, .13)
    m.sweep([(0, z0 + 5.0), (.1, z0 + 5.1), (.28, z0 + 5.35), (.28, z0 + 5.5), (.1, z0 + 5.55), (.1, z0 + 6.05), (.16, z0 + 6.1), (.16, z0 + 6.2), (-.5, z0 + 6.22)], [(-w - .02, 0), (w + .02, 0)], STONE, caps=False)
    if not g.far():  # antepecho calado
        for i in range(3):
            x = (i - 1) * w * .62
            m.polygon([(x - .13, z0 + 5.62), (x + .13, z0 + 5.62), (x + .13, z0 + 5.85), (x, z0 + 6.02), (x - .13, z0 + 5.85)], -.13, -.1, "interior")
    return m


def side_mid():
    """Cara del segundo cuerpo: arco apuntado con gablete sobre la estatua de la reina."""
    m = Mesh()
    r, z0 = 1.16, BASE + 6.86
    w = r * math.tan(math.pi / 8)
    curve = g.pointed(0, w - .1, z0 + 3.3, .75)
    for (a, c), (b, d) in zip(curve, curve[1:]):
        m.face([(a, 0, c), (b, 0, d), (b, 0, z0 + 4.4), (a, 0, z0 + 4.4)], STONE)
        m.face([(a, 0, c), (a, .4, c), (b, .4, d), (b, 0, d)], STONE)
    for s in (-1, 1):
        a, b = sorted((s * w, s * (w - .1)))
        m.box(a, b, 0, .3, z0, z0 + 4.4, STONE, "td")
    top = z0 + 5.25
    m.polygon([(-w, z0 + 3.45), (-w + .1, z0 + 3.4), (0, top - .28), (w - .1, z0 + 3.4), (w, z0 + 3.45), (0, top)], -.12, .02, STONE)
    if not g.far():
        for i in range(1, 5):
            for s in (-1, 1):
                g.crocket(m, s * w * (1 - i / 5), -.08, z0 + 3.5 + (top - z0 - 3.4) * i / 5, .06)
    g.crocket(m, 0, -.06, top + .08, .11)
    m.box(-.3, .3, .05, .62, z0 - .1, z0 + .5, STONE, "bd")
    kit.statue(m, 0, .36, z0 + .5, 2.15)
    if not g.far():  # toca y corona
        m.lathe([(.27, z0 + 1.95), (.2, z0 + 2.3), (.165, z0 + 2.5)], (0, .42), STONE, 10)
        m.lathe([(.14, z0 + 2.56), (.16, z0 + 2.7), (.13, z0 + 2.7)], (0, .34), STONE, 8)
    return m


def side_top():
    """Cara del tercer cuerpo: templete abierto."""
    m = Mesh()
    r, z0 = .66, BASE + 12.1
    w = r * math.tan(math.pi / 8)
    curve = g.pointed(0, w - .07, z0 + 2.2, .5)
    for (a, c), (b, d) in zip(curve, curve[1:]):
        m.face([(a, 0, c), (b, 0, d), (b, 0, z0 + 3.0), (a, 0, z0 + 3.0)], STONE)
        m.face([(a, 0, c), (a, .15, c), (b, .15, d), (b, 0, d)], STONE)
    for s in (-1, 1):
        a, b = sorted((s * w, s * (w - .07)))
        m.box(a, b, 0, .15, z0, z0 + 3.0, STONE, "td")
    top = z0 + 3.7
    m.polygon([(-w, z0 + 2.4), (0, top - .22), (w, z0 + 2.4), (0, top)], -.07, .01, STONE)
    g.crocket(m, 0, -.03, top + .06, .08)
    return m


def core():
    """Núcleos, molduras, pináculos, ángeles y aguja."""
    m = Mesh()
    z = BASE + 6.86
    g.octa(m, 0, 0, [(1.62, z - .02), (.52, z)], STONE)
    g.octa(m, 0, 0, [(.52, z - .1), (.52, z + 4.4)], RED)
    g.octa(m, 0, 0, [(1.16, z + 4.38), (1.24, z + 4.45), (1.24, z + 4.62), (.8, z + 4.8), (.74, z + 5.24), (.2, z + 5.26)], STONE)
    y = BASE + 12.1
    g.octa(m, 0, 0, [(.2, y), (.2, y + 3)], RED)
    g.octa(m, 0, 0, [(.66, y + 2.98), (.72, y + 3.05), (.72, y + 3.2), (.55, y + 3.3), (.1, y + 7.4), (.1, y + 7.5)], STONE)
    for i in range(8):
        a = math.pi / 8 + i * math.pi / 4
        c, s = math.cos(a), math.sin(a)
        low, mid, high = 1.55 / g.C8, 1.16 / g.C8, .66 / g.C8
        seg = 5 if g.far() else 8
        m.lathe([(.2, BASE + .66), (.2, BASE + 1.2), (.13, BASE + 1.3), (.13, z - .9), (.2, z - .8), (.2, z - .4)], (c * low, s * low), STONE, seg)
        g.spirelet(m, c * low, s * low, z - .4, 1.5, .13)
        m.lathe([(.13, z), (.1, z + .1), (.1, z + 3.2), (.15, z + 3.35), (.15, z + 3.6)], (c * mid, s * mid), STONE, seg)
        g.spirelet(m, c * mid * 1.04, s * mid * 1.04, z + 3.6, 2.2, .13)
        m.lathe([(.07, y), (.07, y + 2.9)], (c * high, s * high), STONE, seg)
        g.spirelet(m, c * high * 1.05, s * high * 1.05, y + 2.7, 1.25, .07)
        # ángel arrodillado sobre el antepecho: masa sin rasgos
        x, q, w = c * 1.42, s * 1.42, z - .03
        m.lathe([(.2, w), (.23, w + .16), (.15, w + .4), (.17, w + .62), (.07, w + .74), (.09, w + .86), (.01, w + .95)], (x, q), STONE, 6)
        if not g.far():
            t = Matrix.Translation((x, q, 0)) @ Matrix.Rotation(a + math.pi / 2, 4, "Z")
            wings = Mesh()
            for k in (-1, 1):
                wings.face([(k * .04, .1, w + .35), (k * .3, .2, w + .5), (k * .26, .22, w + .95), (k * .05, .12, w + .7)], STONE)
                wings.face([(k * .04, .1, w + .35), (k * .3, .2, w + .5), (k * .26, .22, w + .95), (k * .05, .12, w + .7)][::-1], STONE)
            m.add(wings, t)
            for k in range(1, 9):  # cardinas de la aguja
                f = k / 9
                rad = (.55 + (.1 - .55) * f) / g.C8
                g.crocket(m, c * rad, s * rad, y + 3.3 + 4.1 * f, .07 * (1.2 - .5 * f))
    e = y + 7.5
    p.blob(m, (0, 0, e + .12), .16, 1, 8)
    m.box(-.05, .05, -.05, .05, e, e + 1.45, STONE, "d")
    m.box(-.36, .36, -.05, .05, e + .82, e + .94, STONE)
    for x, v in ((-.36, e + .88), (.36, e + .88), (0, e + 1.45)):
        g.crocket(m, x, 0, v, .11)
    return m


def build(define, put):
    define("gradas", steps(), shift())
    define("nucleo", core(), shift())
    for name, make, r in (("cuerpo_bajo", side_low, 1.55), ("cuerpo_medio", side_mid, 1.16), ("templete", side_top, .66)):
        for i in range(8):
            q = Matrix.Rotation(i * math.pi / 4, 4, "Z") @ Matrix.Translation((0, -r, 0))
            put(name, q) if i else define(name, make(), q)
