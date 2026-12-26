"""Palacio de Buckingham: frente este de Aston Webb (1913), alas de Nash y Blore, y verja de la explanada.

Documentado: 108 x 120 m y 24 m de alto; frente en tres plantas con entresuelo y ático, pilastras corintias estriadas, balcón corrido
con balaustrada en la primera planta, cuerpos central y extremos con columnas entre pilastras y frontón, arco central entre dos puertas
adinteladas (Historic England 1239087). Ritmo 3:7:3:7:3 publicado y visible en las referencias. Planta de Overture; alturas de cada
cuerpo y remates, de LiDAR. Verja: trazado y centros de las tres puertas, de Overture; piezas de la Bromsgrove Guild (Historic England 1239251).
Estimado: molduras, dibujo de las rejas, escultura de los frontones y todos los frentes que no dan a la explanada.
Local: X a lo largo del frente, de sur a norte; exterior hacia -Y; Z=0 a 6,2 m ODN.
"""
import math
import random

from mathutils import Matrix, Vector

import goggs as g
import horseguards as hg
import kit as k
import parts as p
from county import rail
from kit import Hole
from mesh import Mesh
from sculpt import Clay
from monuments import union
from parts import DARK, LEAD, RUSTIC, STONE, WALL, shift

GOLD, IRON, BATH = "dorado", "negro", "piedra_bath"
FRONT, U, V = (-893.0, 639.4), (-.5727, .8198), (.8198, .5727)
LENGTH, BAY = 107.7, 4.4
END, MID0, MID1 = 13.5, 45.0, 63.8  # cuerpos salientes; el resto son dos alas de siete vanos
BASE, FLOOR, NECK, TOP, RAIL = 7.3, 8.0, 20.3, 22.6, 23.9
WING = 1.45  # retranqueo de las alas
# cuerpos: altura sobre la acera (mediana LiDAR) y planta real
PARTS = {
    "este": (23.9, [(-954.5, 727.8), (-973.9, 714.3), (-966.6, 703.4), (-959.7, 708.2), (-942.2, 683.2), (-943.5, 682.2), (-941.2, 679.1), (-942.4, 678.3), (-935.4, 668.5), (-934.5, 669.1), (-932.7, 666.5), (-931.4, 667.4), (-913.6, 642.1), (-920.3, 637.4), (-912.4, 625.8), (-893.0, 639.4), (-900.8, 650.5), (-901.9, 649.7), (-920.0, 675.5), (-918.0, 677.0), (-928.8, 692.3), (-930.7, 691.0), (-948.2, 716.0), (-946.9, 716.9)]),
    "norte": (18.3, [(-1037.5, 639.0), (-1015.5, 654.0), (-1023.1, 664.6), (-1000.2, 680.1), (-997.7, 676.7), (-992.1, 680.6), (-991.2, 679.3), (-985.4, 683.4), (-986.3, 684.7), (-979.5, 689.6), (-981.7, 692.9), (-966.6, 703.4), (-973.0, 712.9), (-1010.8, 686.3), (-1012.2, 688.3), (-1054.6, 658.7), (-1050.7, 653.2), (-1048.1, 654.9)]),
    "sur": (18.6, [(-913.8, 627.9), (-920.3, 637.4), (-935.7, 627.1), (-937.9, 630.2), (-956.2, 617.7), (-954.1, 614.6), (-975.9, 599.0), (-983.3, 609.8), (-1005.4, 594.3), (-994.3, 578.1), (-997.5, 576.0), (-993.5, 571.0), (-989.4, 574.0), (-982.8, 564.6), (-958.3, 581.6), (-947.2, 566.2), (-934.8, 574.9), (-941.6, 584.7), (-942.5, 584.1), (-955.4, 603.2), (-925.3, 623.9), (-923.4, 621.4)]),
    "oeste": (22.7, [(-1025.7, 639.1), (-1018.2, 644.3), (-1010.8, 632.9), (-1000.1, 640.5), (-1007.9, 651.2), (-1005.3, 652.9), (-1009.2, 658.5), (-1021.8, 649.5), (-1039.6, 637.6), (-1035.7, 632.1), (-1034.8, 632.9), (-1026.5, 621.5), (-1029.7, 616), (-1027.1, 610.1), (-1022, 608.5), (-1018.1, 610.1), (-1010.4, 599.0), (-1011.9, 598.0), (-1008.0, 592.3), (-977.7, 613.5), (-981.0, 618.4), (-983.5, 616.8), (-990.9, 627.2), (-991.9, 626.5), (-1001.9, 619.7), (-1018.2, 644.3)][:22] + [(-990.9, 627.2)]),
    "salon": (23.8, [(-946.4, 564.9), (-958.3, 581.6), (-988.2, 561.0), (-976.8, 543.9)]),
    "servicio": (8.4, [(-962.3, 515.5), (-968.1, 511.5), (-975.1, 522.5), (-964.8, 529.6), (-966.0, 531.2), (-961.6, 534.3), (-971.2, 547.5), (-976.8, 543.9), (-988.2, 561.0), (-982.8, 564.6), (-989.4, 574.0), (-995.2, 569.9), (-987.7, 559.3), (-999.1, 551.6), (-995.4, 546.4), (-999.0, 543.8), (-987.0, 527.1), (-988.8, 526.0), (-971.1, 500.5), (-958.0, 509.6)]),
    "sur_bajo": (13.3, [(-961.6, 524.7), (-932.4, 544.6), (-940.5, 555.8), (-946.4, 564.9), (-971.2, 547.5), (-961.6, 534.3), (-966.0, 531.2)]),
    "embajadores": (3.6, [(-936.5, 550.5), (-924.8, 558.7), (-935.7, 574.2), (-947.2, 566.2), (-946.4, 564.9), (-940.5, 555.8)]),
    "capilla": (9.0, [(-1010.0, 559.5), (-1002.7, 549.1), (-987.7, 559.3), (-995.2, 569.9)]),
    "enlace_sur": (8.3, [(-952.5, 599.0), (-948.1, 592.1), (-936.1, 600.4), (-933.6, 596.6), (-926.2, 601.4), (-928.8, 605.4), (-917.0, 613.6), (-911.9, 606.3), (-904.3, 595.5), (-898.8, 587.7), (-895.9, 587.8), (-888.7, 594.8), (-898.5, 608.8), (-903.1, 615.3), (-911.1, 626.8), (-912.4, 625.8), (-913.8, 627.9), (-923.4, 621.4), (-942.5, 612.1), (-939.6, 608.0)]),
    "enlace_norte": (7.1, [(-1001.5, 742.5), (-995.1, 740.0), (-988.4, 730.5), (-976.7, 714.0), (-983.9, 708.9), (-1008.7, 691.5), (-1007.0, 689.0), (-973.0, 712.9), (-973.9, 714.3), (-972.8, 715.1), (-981.4, 727.5), (-985.5, 733.7), (-995.1, 746.9)]),
}
FORECOURT = [(-889.7, 596.2), (-859.8, 616.2), (-862.6, 620.3), (-858.9, 623.8), (-856.4, 628.3), (-855.3, 631.2), (-854.4, 638.8), (-856.2, 643.5), (-851.7, 646.3), (-934.1, 764.7),
             (-939, 761.2), (-942.6, 763.2), (-947.2, 764.6), (-954.6, 764.7), (-958.5, 763.8), (-961.1, 762.7), (-964.5, 760.3), (-967.8, 765.1), (-995.1, 746.9)]
GATES = (6.55, 53.85, 101.1)  # centros sobre la verja, de Overture


def local(q):
    dx, dy = q[0] - FRONT[0], q[1] - FRONT[1]
    return Vector((dx * U[0] + dy * U[1], -dx * V[0] - dy * V[1]))


def side(a, b):
    """Marco de un tramo recorrido con el exterior a la derecha."""
    d = b - a
    return Matrix.Translation((a.x, a.y, 0)) @ Matrix.Rotation(math.atan2(d.y, d.x), 4, "Z"), d.length


def bathed(m):
    """La misma pieza en piedra de Bath, la de Nash."""
    m.names = [BATH if n in (STONE, WALL, RUSTIC) else n for n in m.names]
    out = Mesh()
    out.add(m)
    return out


# ---------------------------------------------------------------- frente este
def ground(m, x0, x1, y, holes, line, rng, course=.52):
    """Planta baja y entresuelo almohadillados, con zócalo y faja."""
    k.wall(m, x0, x1, .9, BASE, y, holes, RUSTIC, .45, course=course, joint=.05)
    m.sweep([(.16, -.6), (.16, .75), (.1, .82), (.1, .9), (0, .95)], line, STONE, caps=False)
    for h in holes:
        if h.w < 1.9 and h.z0 > .95:
            k.light(m, h, y + .32, rng, 3, 4 if h.spring - h.z0 > 1.5 else 2)
            m.box(h.x - h.w / 2 - .12, h.x + h.w / 2 + .12, y - .1, y + .1, h.z0 - .16, h.z0, STONE, "b")
            if h.spring - h.z0 > 1.5 and not p.Detail.far:
                p.keystone(m, h.x, h.spring - .02, h.spring + .62, .5, y - .16, y + .05)


def balcony(m, x0, x1, y, out=.85):
    """Balcón corrido: losa sobre ménsulas y balaustrada."""
    m.sweep([(0, BASE), (.12, BASE + .08), (.12, BASE + .2), (out * .7, BASE + .36), (out, BASE + .42), (out, FLOOR - .06), (0, FLOOR)], [(x0, y), (x1, y)], STONE)
    n = max(1, round((x1 - x0) / 1.1))
    if not p.Detail.far:
        for i in range(n):
            k.console(m, x0 + (x1 - x0) * (i + .5) / n, BASE + .4, y, .55, out * .75, STONE, .24)
    k.balustrade(m, (x0, x1), y - out + .2, FLOOR, .95, (), .32 if not p.Detail.far else .9, pier=.4)


def upper(m, x0, x1, y, xs, rng, back=.45, floor=FLOOR):
    """Plantas nobles entre el balcón y el entablamento: ventana con frontón, ventana con guardapolvo y hueco de ático."""
    holes = [Hole(x, w, lo, hi) for x in xs for w, lo, hi in ((1.45, 8.3, 11.75), (1.4, 14.0, 16.75), (1.35, 18.85, 19.6))]
    m.wall(x0, x1, floor, NECK, y, [h.box for h in holes], WALL, 8 if p.Detail.far else 2.2)
    for i, h in enumerate(holes):
        m.reveal(h.box, y, back, STONE)
        k.light(m, h, y + back - .1, rng, *((2, 3) if i % 3 == 0 else (3, 4) if i % 3 == 1 else (3, 1)))
        if i % 3 < 2:
            k.architrave(m, h, y, .2, .07, .06, sill=i % 3 == 1)
        else:
            k.panel(m, h.box[0] - .12, h.box[1] + .12, h.z0 - .12, h.spring + .12, y, STONE, .1, .05)
    for x in xs:
        p.pediment(m, x, 12.25, 2.0, y - .1, .15, False)
        k.hood(m, x, 2.1, 17.1, y, .3)
        if not p.Detail.far:
            for s in (-1, 1):
                k.console(m, x + s * .95, 12.28, y, .6, .2, STONE, .18)
    if not p.Detail.far:  # faja entre las dos plantas
        k.string(m, [(x0, y), (x1, y)], 13.35, .07, .16)


def fluted(m, x, y, width=1.05, depth=.3):
    """Pilastra corintia estriada sobre pedestal, de la primera planta al entablamento."""
    a, b = x - width / 2, x + width / 2
    m.box(a - .12, b + .12, y - .12, y + depth, FLOOR, FLOOR + 1.0, STONE, "bd")
    p.pilaster(m, x, width, y, depth, FLOOR + 1.0, NECK, 1.35)
    if p.Detail.far:
        return
    n = 6
    w = width / (2 * n + 1)
    for i in range(n + 1):  # filetes entre estrías
        m.box(a + 2 * w * i, a + 2 * w * i + w, y - .045, y, FLOOR + 1.75, NECK - 1.5, STONE, "bd")


def crown(m, line, out=1.05):
    k.cornice(m, line, NECK, TOP, out, STONE, .62, not p.Detail.far, .46)


def parapet(m, x0, x1, y, piers=()):
    k.balustrade(m, (x0, x1), y + .3, TOP, RAIL - TOP, piers, .34 if not p.Detail.far else 1.1, pier=.9)


def bay(gate=False):
    """Vano de ala; el cuarto de cada una lleva el arco de paso al patio."""
    m, rng, w, x = Mesh(), random.Random(21 + gate), BAY, BAY / 2
    line = [(0, 0), (w, 0)]
    if gate:
        h = Hole(x, 3.0, 0, 4.9, 1.5)
        ground(m, 0, w, 0, [h], [(0, 0), (x - 1.5, 0)], rng)
        m.sweep([(.16, -.6), (.16, .75), (.1, .82), (.1, .9), (0, .95)], [(x + 1.5, 0), (w, 0)], STONE, caps=False)
        for a, b in ((0, x - 1.5), (x + 1.5, w)):
            m.face([(a, 0, -.6), (b, 0, -.6), (b, 0, .95), (a, 0, .95)], RUSTIC)
        portal(m, h, 0)
    else:
        ground(m, 0, w, 0, [Hole(x, 1.45, 1.35, 3.85), Hole(x, 1.4, 5.1, 6.15)], line, rng)
    balcony(m, 0, w, 0)
    upper(m, 0, w, 0, [x], rng)
    crown(m, line)
    parapet(m, 0, w, 0)
    return m


def portal(m, h, y):
    """Arco con puertas de hierro y bronce dorado."""
    if not p.Detail.far:
        p.keystone(m, h.x, h.spring + h.rise - .05, BASE - .02, .7, y - .3, y + .05)
    a, b = h.box[:2]
    m.face([(a, y + 2.5, 0), (b, y + 2.5, 0), (b, y + 2.5, h.box[3]), (a, y + 2.5, h.box[3])], DARK)
    leaves(m, h, y + .9)


def leaves(m, h, y):
    """Reja de dos hojas: barrotes, roleos y medallones dorados."""
    a, b, _, top = h.box
    reach = lambda x: h.spring + (math.sqrt(max(0, (h.w / 2) ** 2 - (x - h.x) ** 2)) if h.rise else 0)  # noqa: E731
    n = 7 if p.Detail.far else 21
    for i in range(1, n):
        x = a + (b - a) * i / n
        m.box(x - .018, x + .018, y - .018, y + .018, .05, reach(x), IRON, "td")
    for z in (.1, 1.15, 2.7, h.spring):
        m.box(a, b, y - .03, y + .03, z - .045, z + .045, IRON)
    m.box(h.x - .07, h.x + .07, y - .05, y + .05, 0, top, IRON, "d")
    if p.Detail.far:
        return
    for s in (-1, 1):
        c = h.x + s * h.w / 4
        m.tube([(c + .34 * math.cos(q), y - .04, 1.95 + .44 * math.sin(q)) for q in (2 * math.pi * i / 16 for i in range(17))], .03, GOLD, 5)
        p.blob(m, (c, y - .04, 1.95), .16, 1.3, 8, GOLD)
        for z in (.62, 3.4, 4.2):
            for q in (-1, 1):
                m.tube([(c + q * (.3 - .24 * t) * math.cos(5 * t) + q * .1, y - .035, z + (.28 - .2 * t) * math.sin(5 * t)) for t in (i / 9 for i in range(10))], .02, GOLD, 4)


def returns(m, w, y, back, xs=(0, None)):
    """Costados del cuerpo saliente, hasta el plano del ala."""
    for x, s in ((0, -1), (w, 1)):
        for z0, z1, mat in ((-.6, BASE, RUSTIC), (BASE, NECK, WALL)):
            q = [(x, back, z0), (x, y, z0), (x, y, z1), (x, back, z1)]
            m.face(q if s < 0 else q[::-1], mat)


def attic(m, x0, x1, y0, y1, top):
    """Cuerpo macizo tras el frontón, con cornisa y cubierta de plomo."""
    ring = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    m.sweep([(0, TOP), (0, top - .7), (.1, top - .62), (.28, top - .4), (.28, top - .2), (0, top - .1), (-.4, top)], ring, WALL, closed=True)
    m.face([(x0 + .4, y0 + .4, top), (x1 - .4, y0 + .4, top), (x1 - .4, y1 - .4, top), (x0 + .4, y1 - .4, top)], LEAD)


def crest(m, w, y, rise, back, royal):
    """Frontón con su relieve: armas reales en el centro, cartela y roleos en los extremos."""
    top = Mesh()
    hg.pediment(top, w, 0, rise, back, LEAD, .02, 1.0)
    art = Mesh()
    if royal:
        hg.arms(art, 0, 0)
        top.add(art, Matrix.Translation((w / 2, 0, rise * .42)) @ Matrix.Diagonal((1.75, 1.6, 1.45, 1)))
    elif not p.Detail.far:
        p.cartouche(art, 0, 0, 0, 1.5, 1.2)
        for s in (-1, 1):
            k.scrolls(art, *sorted((s * .9, s * 3.4)), -.6, .35, 0, STONE, s > 0)
        top.add(art, Matrix.Translation((w / 2, 0, rise * .4)))
    m.add(top, shift(0, y, TOP + .1))


def front_floor(m, x0, x1, y, back, z):
    m.face([(x0, y, z), (x1, y, z), (x1, back, z), (x0, back, z)], STONE)


def pavilion():
    """Cuerpo extremo: tres vanos retirados tras dos columnas, entre pilastras pareadas, y frontón."""
    m, rng, w, c = Mesh(), random.Random(31), END, END / 2
    line = [(0, WING + .3), (0, 0), (w, 0), (w, WING + .3)]
    door = Hole(c, 1.5, 0, 3.3)
    holes = [Hole(x, 1.45, 1.35, 3.85) for x in (2.5, w - 2.5)] + [Hole(x, 1.4, 5.1, 6.15) for x in (2.5, c, w - 2.5)]
    ground(m, 0, w, 0, [*holes, Hole(c, 1.5, .9, 3.3)], line[:2] + [(c - .75, 0)], rng)
    m.sweep([(.16, -.6), (.16, .75), (.1, .82), (.1, .9), (0, .95)], [(c + .75, 0), (w, 0), (w, WING + .3)], STONE, caps=False)
    m.box(c - .72, c + .72, .3, .4, -.1, 3.3, "puerta", "b")
    m.box(c - 1.15, c - .8, -.35, .02, 0, 3.5, STONE, "bd")
    m.box(c + .8, c + 1.15, -.35, .02, 0, 3.5, STONE, "bd")
    k.hood(m, c, 2.7, 3.5, -.3, .3, False)
    returns(m, w, 0, WING + .3)
    balcony(m, 0, w, 0, 1.0)
    back = 1.7
    front_floor(m, 0, w, 0, back, FLOOR + .01)
    upper(m, 0, w, back, [3.7, c, w - 3.7], rng, .35)
    for x in (.7, 2.15, w - 2.15, w - .7):  # machones con pilastras
        fluted(m, x, .1, 1.1, 1.65)
    m.box(0, 2.75, .45, back + .1, FLOOR, NECK, WALL, "bdtl")
    m.box(w - 2.75, w, .45, back + .1, FLOOR, NECK, WALL, "bdtr")
    for x in (4.95, w - 4.95):
        m.box(x - .9, x + .9, -.72, 1.0, FLOOR, FLOOR + 1, STONE, "d")
        p.column(m, x, .15, FLOOR + 1, NECK, .6, 20, 0 if p.Detail.far else 20)
    m.face([(0, back, NECK), (w, back, NECK), (w, 0, NECK), (0, 0, NECK)], STONE)
    crown(m, line)
    crest(m, w, 0, 3.35, 3.4, False)
    attic(m, .3, w - .3, 3.2, 20, 27.6)
    return m


def centre():
    """Cuerpo central: el balcón, con sus tres huecos entre columnas, armas reales en el frontón y mástil."""
    m, rng, w, c = Mesh(), random.Random(41), MID1 - MID0, (MID1 - MID0) / 2
    y, back = -.95, WING + .3
    line = [(0, back), (0, y), (w, y), (w, back)]
    arch = Hole(c, 3.2, 0, 4.7, 1.6)
    doors = [Hole(c + s * 3.5, 1.6, 0, 3.4) for s in (-1, 1)]
    cut = [Hole(h.x, h.w, .9, h.spring, h.rise) for h in (arch, *doors)]
    windows = [Hole(x, 1.3, *q) for x in (2.4, w - 2.4) for q in ((1.35, 3.85), (5.1, 6.15))]
    ground(m, 0, w, y, [*cut, *windows], line[:2] + [(doors[0].box[0], y)], rng)
    for a, b in ((doors[0].box[1], arch.box[0]), (arch.box[1], doors[1].box[0])):
        m.sweep([(.16, -.6), (.16, .75), (.1, .82), (.1, .9), (0, .95)], [(a, y), (b, y)], STONE)
    m.sweep([(.16, -.6), (.16, .75), (.1, .82), (.1, .9), (0, .95)], [(doors[1].box[1], y), (w, y), (w, back)], STONE, caps=False)
    for h in doors:
        m.face([(h.box[0], y + 1.6, 0), (h.box[1], y + 1.6, 0), (h.box[1], y + 1.6, 3.4), (h.box[0], y + 1.6, 3.4)], DARK)
        leaves(m, h, y + .5)
    portal(m, arch, y)
    returns(m, w, y, back)
    balcony(m, 0, w, y, 1.5)
    wall = 1.35
    front_floor(m, 0, w, y, wall, FLOOR + .01)
    upper(m, 4.6, w - 4.6, wall, [c - 3.45, c, c + 3.45], rng, .35)
    for s in (-1, 1):  # machones: pilastras pareadas con cartela entre ellas
        a = lambda q: c + s * (c - q)  # noqa: E731, B023
        for q in (.75, 4.0):
            fluted(m, a(q), y + .1, 1.15, .6)
        x0, x1 = sorted((a(0), a(4.6)))
        m.wall(x0, x1, FLOOR, NECK, y + .45, [], WALL, 2)
        m.face([(a(4.6), y + .45, FLOOR), (a(4.6), wall, FLOOR), (a(4.6), wall, NECK), (a(4.6), y + .45, NECK)][::1 if s > 0 else -1], WALL)
        if not p.Detail.far:
            k.panel(m, a(2.4) - .75, a(2.4) + .75, 9.3, 14.6, y + .45, STONE, .12, .06)
            p.cartouche(m, a(2.4), 16.7, y + .45, 1.5, 1.2)
        x = c + s * 1.72
        m.box(x - .9, x + .9, y - .55, y + 1.2, FLOOR, FLOOR + 1, STONE, "d")
        p.column(m, x, y + .35, FLOOR + 1, NECK, .62, 20, 0 if p.Detail.far else 20)
    m.face([(0, wall, NECK), (w, wall, NECK), (w, y, NECK), (0, y, NECK)], STONE)
    crown(m, line)
    crest(m, w, y, 4.7, 4.6, True)
    attic(m, .3, w - .3, 3.4, 13, 28.0)
    m.lathe([(.35, 28), (.3, 28.6), (.12, 28.8), (.1, 34), (.06, 41.5), (.14, 41.6), (.02, 41.9)], (c, 7), "blanco", 8)
    jack(m, c + .12, 7, 38.9)
    return m


def jack(m, x, y, z, w=4.4, h=2.2):
    """Unión Jack ondeando."""
    nu, nv = (30, 15) if p.Detail.far else (36, 20)
    at = lambda u, v: (x + w * u, y + .32 * u ** .7 * math.sin(7 * u + 1.2 * v), z + h * (1 - v) - .25 * u * u)  # noqa: E731
    for i in range(nu):
        for j in range(nv):
            q = [at(i / nu, (j + 1) / nv), at((i + 1) / nu, (j + 1) / nv), at((i + 1) / nu, j / nv), at(i / nu, j / nv)]
            mat = union((i + .5) / nu, (j + .5) / nv)
            m.face(q, mat, True)
            m.face([(a, b + .01, c) for a, b, c in q[::-1]], mat, True)


def flank(w=22.0):
    """Costado de los pabellones: cuatro vanos sin orden, con cadenas de sillares."""
    m, rng = Mesh(), random.Random(51)
    xs = [w * t for t in (.14, .38, .62, .86)]
    line = [(0, 0), (w, 0)]
    ground(m, 0, w, 0, [Hole(x, *q) for x in xs for q in ((1.45, 1.35, 3.85), (1.4, 5.1, 6.15))], line, rng)
    m.sweep([(0, BASE), (.12, BASE + .08), (.12, BASE + .3), (.35, BASE + .45), (.35, FLOOR - .1), (0, FLOOR)], line, STONE, caps=False)
    upper(m, 0, w, 0, xs, rng)
    if not p.Detail.far:
        for x, s in ((0, -1), (w * .26, 1), (w * .74, -1), (w, 1)):
            k.quoins(m, x, s, FLOOR, NECK, 0, STONE, .5, .06, (.8, 1.2))
    crown(m, line)
    parapet(m, 0, w, 0, (w * .26, w * .5, w * .74))
    return m


# ---------------------------------------------------------------- alas de Nash y Blore
def nash():
    """Vano de las alas, de 18,4 m de alto: tres plantas en piedra de Bath."""
    m, rng, w, x = Mesh(), random.Random(61), BAY, BAY / 2
    holes = [Hole(x, *q) for q in ((1.4, 1.0, 3.7), (1.45, 6.5, 10.1), (1.35, 12.2, 14.1))]
    m.wall(0, w, -.6, 15.5, 0, [h.box for h in holes], WALL, 9)
    for h, rows in zip(holes, (3, 3, 2)):
        m.reveal(h.box, 0, .35, STONE)
        k.light(m, h, .25, rng, 2, rows)
    line = [(0, 0), (w, 0)]
    k.hood(m, x, 2.1, 10.5, 0, .28, False)
    k.string(m, line, 5.3, .16, .4)
    k.cornice(m, line, 15.4, 17.0, .75, STONE, .9, False, .45)
    rail(m, 0, w, .25, 17.0, 1.2, (), 1.1)
    return bathed(m)


def low():
    """Vano de los cuerpos bajos, de 7,6 m."""
    m, rng, w, x = Mesh(), random.Random(71), BAY, BAY / 2
    h = Hole(x, 1.5, 1.2, 4.4)
    m.wall(0, w, -.6, 5.6, 0, [h.box], WALL, 9)
    m.reveal(h.box, 0, .35, STONE)
    k.light(m, h, .25, rng, 2, 3)
    k.cornice(m, [(0, 0), (w, 0)], 5.5, 6.6, .5, STONE, 0, False, .45)
    rail(m, 0, w, .25, 6.6, 1.0, (), 1.1)
    return bathed(m)


def colonnade():
    """Galería dórica de Nash hacia la explanada, de 7,6 m."""
    m, w = Mesh(), BAY
    for x in (w * .25, w * .75):
        m.lathe([(.44, 0), (.42, 2), (.35, 5.0), (.36, 5.05), (.5, 5.25), (.5, 5.3)], (x, .5), STONE, 8 if p.Detail.far else 18)
        m.box(x - .52, x + .52, -.02, 1.02, 5.3, 5.5, STONE, "")
    m.face([(0, 2.6, -.6), (w, 2.6, -.6), (w, 2.6, 5.5), (0, 2.6, 5.5)], WALL)
    m.face([(0, 2.6, 5.5), (w, 2.6, 5.5), (w, 0, 5.5), (0, 0, 5.5)], STONE)
    m.face([(0, -.1, .02), (w, -.1, .02), (w, 2.6, .02), (0, 2.6, .02)], STONE)
    k.cornice(m, [(0, 0), (w, 0)], 5.5, 6.7, .5, STONE, .6, False, .5)
    rail(m, 0, w, .25, 6.7, .9, (), .55)
    return bathed(m)


def portico(w=15.5, h=20.0):
    """Pórtico de la entrada de honor, al fondo del patio."""
    m = Mesh()
    for i in range(6):
        x = w * (i + .5) / 6
        m.lathe([(.5, 0), (.45, 3), (.4, 6), (.55, 6.4)], (x, .7), STONE, 8 if p.Detail.far else 14)
        p.column(m, x, .7, 7.4, 15.6, .5, 14)
    m.box(0, w, 0, 9, 6.4, 7.4, STONE)
    k.cornice(m, [(0, 9), (0, 0), (w, 0), (w, 9)], 15.6, 17.4, .8, STONE, .7, False, .45)
    top = Mesh()
    hg.pediment(top, w, 0, 3.2, 14, "verdin", .02, .8)
    m.add(top, shift(0, 0, 17.4))
    m.face([(0, 5, 0), (w, 5, 0), (w, 5, 15.6), (0, 5, 15.6)], WALL)
    return bathed(m)


class Flat:
    """La planta ya está en el sistema local."""
    local = staticmethod(Vector)


def ranges(add):
    """Reviste cada cuerpo con sus vanos donde no lo tapa otro más alto, y lo cubre."""
    plans = {}
    for name, (h, q) in PARTS.items():
        ring = [local(v) for v in q]
        area = sum(a.x * b.y - b.x * a.y for a, b in zip(ring, ring[1:] + ring[:1]))
        plans[name] = (h, ring if area > 0 else ring[::-1])

    def inside(v, ring):
        hit = False
        for a, b in zip(ring, ring[1:] + ring[:1]):
            if (a.y > v.y) != (b.y > v.y) and v.x < (b.x - a.x) * (v.y - a.y) / (b.y - a.y) + a.x:
                hit = not hit
        return hit
    plain, roof = Mesh(), Mesh()
    for name, (h, ring) in plans.items():
        for a, b in zip(ring, ring[1:] + ring[:1]):
            at, length = side(a, b)
            if length < .4 or name == "este" and (a.y + b.y) / 2 < 2.5:
                continue
            out = at.to_3x3() @ Vector((0, -1, 0))
            forward = out.y < -.9
            if name == "este" and (forward or abs(out.x) > .9 and length > 15):
                continue  # el frente y sus costados llevan módulos propios
            n = max(1, round(length / BAY))
            for i in range(n):
                probe = at @ Vector((length * (i + .5) / n, -.8, 0))
                if any(o != name and u >= h - 1 and inside(probe, r) for o, (u, r) in plans.items()):
                    continue
                if length < 2.6 or h < 5:
                    x0, x1 = length * i / n, length * (i + 1) / n
                    plain.add(slab(x0, x1, h), at)
                    continue
                kind, make, tall = ("ala", nash, 18.2) if h > 12 else ("galeria", colonnade, 7.6) if forward and name.startswith("enlace") else ("bajo", low, 7.6)
                add(kind, make, at @ shift(length * i / n) @ Matrix.Diagonal((length / n / BAY, 1, h / tall, 1)))
        roof.add(g.flat_roof(Flat, [tuple(v) for v in ring], [], h - (1.0 if h > 5 else 0)))
    return plain, roof


def slab(x0, x1, h):
    m = Mesh()
    m.face([(x0, 0, -.6), (x1, 0, -.6), (x1, 0, h), (x0, 0, h)], BATH)
    m.face([(x1, .3, h - 1.2), (x0, .3, h - 1.2), (x0, .3, h), (x1, .3, h)], BATH)
    m.face([(x0, 0, h), (x1, 0, h), (x1, .3, h), (x0, .3, h)], BATH)
    return m


# ---------------------------------------------------------------- verja de la explanada
def fence():
    """Tramo de 2 m sobre zócalo de piedra: barrotes negros con puntas doradas y roleos."""
    m = Mesh()
    m.sweep([(.22, -.5), (.22, .3), (.14, .42), (.14, .5), (-.14, .5), (-.22, .3), (-.22, -.5)], [(0, 0), (2, 0)], STONE, caps=False)
    n = 5 if p.Detail.far else 13
    for i in range(n):
        x, thick = 2 * (i + .5) / n, .034 if p.Detail.far else .017
        m.box(x - thick, x + thick, -.017, .017, .5, 2.75, IRON, "td")
        if not p.Detail.far:
            m.lathe([(.034, 2.72), (.04, 2.8), (.002, 2.99)], (x, 0), GOLD, 4, flat=True)
    for z, mat in ((.68, IRON), (2.2, IRON), (2.6, GOLD)):
        m.box(0, 2, -.028, .028, z - .03, z + .03, mat)
    if not p.Detail.far:
        for i in range(4):
            m.tube([(.25 + .5 * i + .17 * math.cos(q), 0, 2.4 + .15 * math.sin(q)) for q in (2 * math.pi * j / 6 for j in range(7))], .016, GOLD, 3)
    return m


def pier(w, h, top=None):
    """Pilar de piedra de Portland con basa, recuadros y cornisa."""
    m, r = Mesh(), w / 2
    ring = [(-r, -r), (r, -r), (r, r), (-r, r)]
    m.sweep([(.16, -.5), (.16, .45), (.08, .56), (0, .62), (0, h - .72), (.05, h - .66), (.05, h - .56), (.12, h - .46), (.3, h - .3), (.3, h - .16), (.06, h), (-r + .01, h + .02)], ring, STONE, closed=True)
    if not p.Detail.far:
        face = Mesh()
        k.panel(face, -r + .2, r - .2, 1.0, h - 1.0, -r, STONE, .09, .04)
        if w > 1.3:
            k.swag(face, -r + .3, r - .3, h - 1.3, -r, STONE, .2, .08)
        for i in range(4):
            m.add(face, Matrix.Rotation(math.pi / 2 * i, 4, "Z"))
    if top:
        top(m, h)
    return m


def lantern(m, x, y, z, s=1.0):
    """Farol de seis lados con corona dorada."""
    m.lathe([(.04 * s, z - .3 * s), (.09 * s, z - .05 * s), (.13 * s, z)], (x, y), IRON, 6, flat=True)
    m.lathe([(.13 * s, z), (.25 * s, z + .5 * s)], (x, y), "cristal_farola", 6, flat=True)
    m.lathe([(.29 * s, z + .5 * s), (.27 * s, z + .56 * s), (.12 * s, z + .74 * s), (.03 * s, z + .8 * s)], (x, y), IRON, 6, flat=True)
    m.lathe([(.03 * s, z + .78 * s), (.07 * s, z + .85 * s), (.004, z + .97 * s)], (x, y), GOLD, 5)


def single(m, h):
    m.lathe([(.22, h), (.14, h + .12), (.05, h + .3), (.045, h + .75)], (0, 0), IRON, 8)
    lantern(m, 0, 0, h + 1.0, .95)


def candelabrum():
    """Cinco faroles sobre los pilares de las puertas."""
    m = Mesh()
    m.lathe([(.5, 0), (.5, .12), (.3, .3), (.18, .55), (.1, .8), (.14, 1.1), (.07, 1.3), (.06, 2.3)], (0, 0), IRON, 6 if p.Detail.far else 12)
    lantern(m, 0, 0, 2.6, 1.15)
    for i in range(4):
        a = math.pi / 4 + math.pi / 2 * i
        c, s = math.cos(a), math.sin(a)
        m.tube([(0, 0, 1.15), (.4 * c, .4 * s, 1.0), (.75 * c, .75 * s, 1.15), (.8 * c, .8 * s, 1.55)], .035, IRON, 5)
        lantern(m, .8 * c, .8 * s, 1.85, 1.05)
    return m


def beast(unicorn):
    """León o unicornio sentado, con el escudo entre las manos."""
    def top(m, h):
        c = Clay((-.5, -.75, -.04), (.5, .6, 2.0), .07 if p.Detail.far else .026)
        c.box((0, -.03, .04), (.42, .55, .07), .01, .01)
        c.limb([(0, .25, .32), (0, .16, .66), (0, .03, 1.0), (0, -.02, 1.2)], (.24, .2, .185, .13), .05)
        for s in (-1, 1):
            c.limb([(s * .17, .26, .34), (s * .25, -.02, .44), (s * .24, -.05, .16)], (.15, .1, .065), .03)
            c.limb([(s * .24, -.03, .13), (s * .25, -.27, .12)], (.055, .055), .02)
            c.limb([(s * .13, -.06, 1.06), (s * .2, -.24, .84), (s * .16, -.4, .78)], (.075, .055, .05), .02)
        for i in range(6):  # escudo apuntado
            c.box((0, -.43, .78 - .1 * i), (.19 - .006 * i * i, .03, .055), .015, .012)
        c.limb([(0, -.46, .74), (0, -.46, .4)], (.022, .015), .01)
        c.limb([(-.13, -.455, .62), (.13, -.455, .62)], (.02, .02), .01)
        if unicorn:
            c.limb([(0, .02, 1.12), (0, .0, 1.38), (0, -.08, 1.58)], (.15, .11, .1), .04)
            c.limb([(0, -.08, 1.6), (0, -.27, 1.5), (0, -.42, 1.38)], (.1, .075, .055), .02)
            for i in range(9):  # crines
                c.ball((0, .13 - .016 * i, 1.12 + .065 * i), (.035, .06, .05), .01)
            for s in (-1, 1):
                c.limb([(s * .06, -.04, 1.66), (s * .08, -.02, 1.78)], (.03, .012), .01)
        else:
            c.ball((0, -.1, 1.45), (.135, .15, .145), .02)
            c.limb([(0, -.2, 1.42), (0, -.3, 1.39)], (.075, .06), .02)
            c.limb([(0, -.22, 1.49), (0, -.34, 1.43)], (.032, .034), .01)
            for i in range(26):  # melena en dos capas
                a, lift = 2.4 * i, .1 * (i % 2)
                c.limb([(.13 * math.cos(a), -.05 + lift, 1.45 + .14 * math.sin(a)), (.25 * math.cos(a), .02 + lift, 1.38 + .23 * math.sin(a))], (.055, .022), .01)
            for i in range(9):
                a = -1.2 + .3 * i
                c.limb([(.12 * math.sin(a), -.1 * math.cos(a), 1.26), (.17 * math.sin(a), -.17 * math.cos(a), 1.02 + .04 * (i % 2))], (.055, .02), .01)
        c.into(m, STONE, 1.05, (0, 0, h), .55)
        if unicorn:
            m.tube([(0, -.22, h + 1.68), (0, -.44, h + 2.2)], lambda t: .032 * (1.05 - t), STONE, 6)
        else:
            m.lathe([(.1, h + 1.62), (.14, h + 1.74), (.09, h + 1.77), (.1, h + 1.82), (.01, h + 1.9)], (0, -.08), STONE, 8)
    return top


def gate(w=5.4):
    """Puerta de carruajes de dos hojas con copete dorado y armas."""
    m = Mesh()
    rise = lambda x: 3.5 + 1.1 * math.cos((x - w / 2) / w * math.pi) ** 2  # noqa: E731
    n = 9 if p.Detail.far else 34
    for i in range(n):
        x = w * (i + .5) / n
        thick = .04 if p.Detail.far else .02
        m.box(x - thick, x + thick, -.02, .02, .08, rise(x), IRON, "d")
        if not p.Detail.far:
            m.lathe([(.035, rise(x)), (.045, rise(x) + .08), (.002, rise(x) + .28)], (x, 0), GOLD, 4, flat=True)
    for z in (.15, 1.2, 1.4, 3.1, 3.3):
        m.box(0, w, -.035, .035, z - .035, z + .035, IRON)
    m.tube([(w * i / 24, 0, rise(w * i / 24) - .25) for i in range(25)], .04, GOLD, 5)
    for x in (.05, w / 2, w - .05):
        m.box(x - .06, x + .06, -.06, .06, 0, rise(x) + .1, IRON, "d")
    if p.Detail.far:
        return m
    for s in (-1, 1):
        c = w / 2 + s * w / 4
        m.tube([(c + .55 * math.cos(q), -.04, 2.25 + .62 * math.sin(q)) for q in (2 * math.pi * i / 20 for i in range(21))], .045, GOLD, 5)
        oval = Mesh()  # escudo ovalado de dos caras, con orla y corona
        oval.lathe([(.01, -.1), (.2, -.085), (.3, -.05), (.34, 0), (.3, .05), (.2, .085), (.01, .1)], (0, 0), GOLD, 18)
        m.add(oval, shift(c, 0, 2.25) @ Matrix.Diagonal((1, 1, 1.25, 1)) @ Matrix.Rotation(math.pi / 2, 4, "X"))
        for q in range(8):
            a = math.pi * (q + .5) / 4
            m.tube([(c + .36 * math.cos(a), 0, 2.25 + .44 * math.sin(a)), (c + .54 * math.cos(a), 0, 2.25 + .6 * math.sin(a))], .024, GOLD, 4)
        for q in range(5):
            p.blob(m, (c + (q - 2) * .11, 0, 2.96 + .05 * (2 - abs(q - 2))), .06, 1.2, 6, GOLD)
        for x in (c - 1.0, c + 1.0):
            for z in (1.85, 2.65):
                m.tube([(x + (.26 - .2 * t) * math.cos(6 * t), -.03, z + (.3 - .22 * t) * math.sin(6 * t)) for t in (i / 10 for i in range(11))], .022, GOLD, 4)
        for i in range(10):
            x = w / 2 + s * w / 20 * (i + .5)
            m.tube([(x + .1 * math.cos(q), 0, .75 + .3 * math.sin(q)) for q in (2 * math.pi * j / 8 for j in range(9))], .014, GOLD, 4)
    return m


def screen(add):
    """Verja completa: la línea recta con tres puertas y los dos remates curvos."""
    pts = [local(q) for q in FORECOURT]
    y = (pts[8].y + pts[9].y) / 2
    x0, x1 = pts[8].x, pts[9].x

    def fill(a, b, z=0.0):
        at, length = side(a, b)
        n = max(1, round(length / 2))
        for i in range(n):
            add("verja", fence, at @ shift(length * i / n, 0, z) @ Matrix.Diagonal((length / n / 2, 1, 1, 1)))
    posts = {}
    for c in GATES:
        for s in (-1, 1):
            posts[c + s * 3.55] = "farol"
            posts[c + s * 7.0] = "animal"
    cursor = sorted([x0, x1, *posts])
    for a, b in zip(cursor, cursor[1:]):  # pilares menores en los tramos largos
        if b - a > 12:
            n = round((b - a) / 7.5)
            posts.update({a + (b - a) * i / n: "menor" for i in range(1, n)})
    posts[x0], posts[x1] = "menor", "menor"
    for x, kind in posts.items():
        at = shift(x, y, -.35)
        if kind == "farol":
            add("pilar_puerta", lambda: pier(1.7, 5.0), at)
            add("candelabro", candelabrum, at @ shift(0, 0, 5.0))
        elif kind == "animal":
            horn = min(GATES, key=lambda c: abs(c - x)) < x  # el león, a la izquierda de quien mira el palacio
            add("pilar_unicornio" if horn else "pilar_leon", lambda horn=horn: pier(1.3, 3.9, beast(horn)), at)
        else:
            add("pilar_menor", lambda: pier(.85, 3.3, single), at)
    line = sorted(posts)
    half = {"farol": .85, "animal": .65, "menor": .42}
    for a, b in zip(line, line[1:]):
        if any(a < c < b for c in GATES):
            add("puerta", gate, shift(a + .85, y, -.35))
        else:
            fill(Vector((a + half[posts[a]], y)), Vector((b - half[posts[b]], y)), -.35)
    for run in (pts[:9], pts[9:]):
        for a, b in zip(run, run[1:]):
            fill(a, b, -.2)
        for q in run[1:-1:2]:
            add("pilar_menor", lambda: pier(.85, 3.3, single), shift(q.x, q.y, -.2))


def build(define, put):
    add = g.Kit(define, put)
    add("pabellon", pavilion, shift())
    add("pabellon", pavilion, shift(LENGTH - END))
    add("centro", centre, shift(MID0))
    for a, b in ((END, MID0), (MID1, LENGTH - END)):
        w = (b - a) / 7
        for i in range(7):
            at = shift(a + w * i, WING) @ Matrix.Diagonal((w / BAY, 1, 1, 1))
            add(*(("vano_arco", lambda: bay(True)) if i == 3 else ("vano", bay)), at)
            if i:
                add("pilastra", order, shift(a + w * i, WING))
    south, _ = side(Vector((0, 22)), Vector((0, 0)))
    north, _ = side(Vector((LENGTH, 0)), Vector((LENGTH, 22)))
    add("costado", flank, south)
    add("costado", flank, north)
    roof = Mesh()
    for x0, x1 in ((END + 1, MID0 - 1), (MID1 + 1, LENGTH - END - 1)):  # faldones de plomo tras la balaustrada
        ring = [(x0, 3.4), (x1, 3.4), (x1, 10.6), (x0, 10.6)]
        roof.sweep([(0, 22.8), (0, 23.3), (-1.6, 25.2), (-2, 25.3)], ring, LEAD, closed=True)
        roof.face([(x0 + 2, 5.4, 25.3), (x1 - 2, 5.4, 25.3), (x1 - 2, 8.6, 25.3), (x0 + 2, 8.6, 25.3)], LEAD)
    define("cubiertas", roof, shift())
    screen(add)


def build_ranges(define, put):
    """Alas de Nash y Blore, galerías y pórtico del patio: el mismo sistema local, en otro activo."""
    add = g.Kit(define, put)
    plain, roof = ranges(add)
    define("lisos", plain, shift())
    define("cubiertas", roof, shift())
    a, b = local((-982.0, 633.3)), local((-991.4, 647.2))
    at, length = side(a, b)
    if (at.to_3x3() @ Vector((0, -1, 0))).y > 0:
        at, length = side(b, a)
    define("portico", portico(length), at @ shift(0, -9))
    stack = lambda: bathed(chimneys())  # noqa: E731
    for a, b in (((-977, 703), (-1040, 658)), ((-925, 630), (-1000, 580))):  # chimeneas de las alas laterales
        a, b = local(a), local(b)
        for i in range(7):
            q = a.lerp(b, (i + .5) / 7)
            add("chimenea", stack, Matrix.Translation((q.x, q.y, 17.3)) @ Matrix.Rotation(math.pi / 2, 4, "Z"))


def order():
    """Pilastra entre dos vanos de ala."""
    m = Mesh()
    fluted(m, 0, -.3)
    return m


def chimneys():
    m = Mesh()
    k.chimney(m, 0, 0, 0, 3.0, 2.2, .9, STONE, 5)
    return m
