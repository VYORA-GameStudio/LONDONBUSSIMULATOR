"""Mobiliario urbano propio: farola, semáforo, bolardo, muro de seguridad, valla y poste de parada (sin marcas)."""
import math

import parts as p
from mesh import Mesh
from parts import STONE

BLACK, GOLD, GREY, LENS, LAMP, RED = "negro", "dorado", "gris", "lente", "cristal_farola", "rojo_senal"


def lamp():
    """Farola de fundición con farol acristalado, 8,2 m."""
    m, far = Mesh(), p.Detail.far
    seg = lambda n: max(5, n // 3) if far else n  # noqa: E731
    m.lathe([(.3, 0), (.3, .12), (.25, .16), (.24, .5), (.27, .56), (.22, .62), (.19, .7), (.18, 1.3), (.21, 1.36), (.21, 1.42), (.13, 1.5), (.1, 1.7)], (0, 0), BLACK, seg(16))
    m.lathe([(.1, 1.7), (.115, 1.74), (.115, 1.8), (.085, 1.86), (.075, 4.2), (.095, 4.24), (.095, 4.32), (.07, 4.38), (.055, 6.7)], (0, 0), BLACK, seg(14))
    m.lathe([(.118, 1.74), (.13, 1.77), (.118, 1.8)], (0, 0), GOLD, seg(14))
    m.lathe([(.055, 6.7), (.12, 6.76), (.12, 6.82), (.06, 6.9), (.07, 7.02), (.17, 7.12), (.19, 7.16)], (0, 0), GOLD, seg(14))
    m.lathe([(.19, 7.16), (.31, 7.85)], (0, 0), LAMP, seg(8), flat=True)
    for k in range(0 if far else 8):
        a = 2 * math.pi * k / 8
        c, s = math.cos(a), math.sin(a)
        m.tube([(.195 * c, .195 * s, 7.15), (.32 * c, .32 * s, 7.86)], .013, BLACK, 4)
        m.tube([(.35 * c, .35 * s, 7.88), (.35 * c, .35 * s, 8.0)], .018, GOLD, 4)
    m.lathe([(.32, 7.84), (.37, 7.88), (.36, 7.93), (.24, 8.06), (.13, 8.16), (.15, 8.2), (.07, 8.27), (.04, 8.36), (.055, 8.42), (.005, 8.52)], (0, 0), BLACK, seg(16))
    if far:
        return m
    m.tube([(-.42, 0, 6.45), (.42, 0, 6.45)], .022, BLACK, 6)
    for s in (-1, 1):
        p_ = [(s * .06, 0, 6.05), (s * .2, 0, 6.12), (s * .3, 0, 6.28), (s * .4, 0, 6.42)]
        m.tube(p_, .016, BLACK, 5)
        m.lathe([(.005, 6.41), (.035, 6.45), (.005, 6.49)], (s * .43, 0), GOLD, 8)
    return m


def dolphin_lamp():
    """Farola del Embankment (G. Vulliamy, 1870): dos peces enroscados a un fuste estriado, con globo. Interpretación propia."""
    m, far = Mesh(), p.Detail.far
    m.sweep([(.1, 1.05), (.1, 1.2), (0, 1.26), (0, 1.75), (.08, 1.8), (.08, 1.92), (-.34, 1.95)], [(-.38, -.38), (.38, -.38), (.38, .38), (-.38, .38)], STONE, closed=True)
    m.lathe([(.3, 1.92), (.28, 2.0), (.12, 2.12), (.09, 2.3), (.075, 4.0), (.13, 4.06), (.06, 4.14), (.05, 4.3), (.16, 4.4), (.2, 4.46)], (0, 0), BLACK, 6 if far else 14)
    n = 7 if far else 26
    for s in (0, math.pi):  # cabeza abajo, cola enroscada hacia arriba
        line = [((.36 - .25 * t) * math.cos(s + 5.2 * t), (.36 - .25 * t) * math.sin(s + 5.2 * t), 2.12 + 1.75 * t ** .8) for t in (i / n for i in range(n + 1))]
        m.tube(line, lambda t: .17 * (1 - t) ** .7 + .03, BLACK, 4 if far else 8)
        if not far:
            p.blob(m, (line[0][0] * 1.05, line[0][1] * 1.05, 2.15), .2, mat=BLACK)
            x, y, z = line[-1]
            m.tube([(x * 2.2, y * 2.2, z + .22), (x, y, z), (x * 2.0, y * 2.0, z - .12)], .035, BLACK, 5)
    m.lathe([(.16, 4.44), (.26, 4.6), (.29, 4.76), (.25, 4.94), (.13, 5.06)], (0, 0), LAMP, 8 if far else 16)
    m.lathe([(.14, 5.05), (.1, 5.1), (.05, 5.16), (.06, 5.24), (.005, 5.32)], (0, 0), BLACK, 5 if far else 12)
    return m


def park_fence(length):
    """Verja de parque de hierro, 1,25 m, con puntas."""
    m, far = Mesh(), p.Detail.far
    m.box(-.03, .03, -.03, .03, 0, 1.4, BLACK, "d")
    for z in (.16, 1.1):
        m.box(.03, length - .03, -.018, .018, z - .02, z + .02, BLACK, "lr")
    n = 5 if far else round(length / .125)
    w = .016 if far else .008
    for i in range(1, n):
        x = length * i / n
        m.box(x - w, x + w, -w, w, .16, 1.28, BLACK, "d")
    return m


def bench():
    """Banco de parque de listones con costados de fundición, 1,8 m (modelo estimado); de frente a -Y."""
    m, far = Mesh(), p.Detail.far
    slats = [(-.24 + .098 * i, .43 - .008 * i, .042, .014) for i in range(5)] + [(.2 + .022 * i, .52 + .1 * i, .014, .038) for i in range(4)]
    for y, z, dy, dz in slats[::2] if far else slats:
        m.box(-.9, .9, y - dy, y + dy, z - dz, z + dz, "madera")
    for x in (-.78, .78) if far else (-.78, 0, .78):
        m.box(x - .025, x + .025, -.27, -.21, 0, .42, BLACK, "td")
        m.box(x - .025, x + .025, .17, .23, 0, .9, BLACK, "d")
        m.box(x - .025, x + .025, -.27, .2, .36, .41, BLACK)
    for x in (-.78, .78):  # reposabrazos
        m.box(x - .03, x + .03, -.27, .22, .62, .65, BLACK)
        m.box(x - .02, x + .02, -.26, -.22, .41, .62, BLACK, "td")
    return m


def low_wall(length):
    """Muro bajo de piedra con albardilla (altura estimada)."""
    m = Mesh()
    m.box(0, length, -.17, .17, -.3, .82, STONE, "tdlr")
    m.box(0, length, -.23, .23, .82, .96, STONE, "lr")
    return m


def garden_wall(length):
    """Tapia de ladrillo del jardín de Downing Street: 3 m, altura media del LiDAR; aparejo y albardilla estimados."""
    m = Mesh()
    m.box(0, length, -.2, .2, -.3, 2.86, "ladrillo_gris", "tdlr")
    m.box(0, length, -.24, .24, .0, .42, "ladrillo_gris", "dlr")
    m.box(0, length, -.27, .27, 2.86, 3.0, STONE, "lr")
    return m


def stone_balustrade(length):
    """Balaustrada de piedra de Queens Gardens, 1,05 m, con un dado en cada tramo (dibujo estimado)."""
    m, far = Mesh(), p.Detail.far
    m.box(0, length, -.2, .2, -.3, .2, STONE, "dlr")
    m.sweep([(.13, .82), (.2, .88), (.2, .99), (-.2, 1.05), (-.2, .88), (-.13, .82)], [(0, 0), (length, 0)], STONE, caps=False)
    m.box(-.22, .22, -.24, .24, -.3, 1.12, STONE, "d")
    n = 4 if far else 7
    for i in range(n):
        x = .3 + (length - .6) * i / (n - 1)
        m.lathe([(.07, .2), (.115, .38), (.05, .62), (.08, .82)] if not far else [(.08, .2), (.08, .82)], (x, 0), STONE, 4 if far else 7)
    return m


def signal():
    """Semáforo británico de tres luces y silueta peatonal; mira hacia -Y."""
    m = Mesh()
    m.lathe([(.075, 0), (.075, .02), (.057, .03), (.057, 3.55), (.03, 3.6), (.002, 3.62)], (0, 0), BLACK, 14)
    m.lathe([(.0585, 1.65), (.0585, 1.8)], (0, 0), "blanco", 14)
    y = -.12
    # pantalla con borde blanco, caja, viseras y lentes
    m.box(-.29, .29, y - .012, y, 2.22, 3.5, BLACK)
    for a, b, c, d in ((-.29, .29, 3.455, 3.5), (-.29, .29, 2.22, 2.265), (-.29, -.245, 2.265, 3.455), (.245, .29, 2.265, 3.455)):
        m.box(a, b, y - .018, y - .012, c, d, "blanco", "b")
    m.box(-.15, .15, y - .16, y + .07, 2.36, 3.36, BLACK)
    for z in (3.18, 2.86, 2.54):
        ring = [(.108 * math.cos(2 * math.pi * k / 18), .108 * math.sin(2 * math.pi * k / 18)) for k in range(18)]
        m.face([(a, y - .165, z + b) for a, b in ring], LENS)
        rows = []
        for depth in (0.0, 1.0):  # visera: tubo con el vientre recortado
            rows.append([(.122 * math.cos(q), y - .16 - depth * (.06 + .15 * max(0, .35 + .65 * math.sin(q))), z + .122 * math.sin(q)) for q in (2 * math.pi * k / 18 for k in range(18))])
        m.grid(rows, BLACK, close=True)
        m.grid([[(x * .97, yy, z + (zz - z) * .97) for x, yy, zz in r] for r in rows], BLACK, close=True, flip=True)
    for z in (2.42, 3.3):
        m.box(-.03, .03, y, .06, z - .03, z + .03, BLACK)
    # pulsador para peatones
    m.box(-.075, .075, -.15, -.05, .95, 1.22, GREY)
    m.box(-.055, .055, -.158, -.15, 1.11, 1.2, BLACK, "b")
    m.box(-.022, .022, -.17, -.15, 1.0, 1.045, "boton", "b")
    return m


def walk_signal():
    """Semáforo de peatones: cabeza de dos luces y pulsador; mira hacia -Y."""
    m = Mesh()
    m.lathe([(.075, 0), (.075, .02), (.05, .03), (.05, 2.72), (.03, 2.76), (.002, 2.78)], (0, 0), BLACK, 12)
    m.lathe([(.0515, 1.65), (.0515, 1.8)], (0, 0), "blanco", 12)
    m.box(-.15, .15, -.28, -.05, 2.09, 2.67, BLACK)
    for z in (2.52, 2.24):
        m.face([(.092 * math.cos(q), -.285, z + .092 * math.sin(q)) for q in (2 * math.pi * k / 16 for k in range(16))], LENS)
        m.box(-.13, .13, -.38, -.28, z + .105, z + .118, BLACK)
        for x in (-.13, .118):
            m.box(x, x + .012, -.38, -.28, z - .03, z + .118, BLACK)
    m.box(-.075, .075, -.15, -.045, .95, 1.22, GREY)
    m.box(-.055, .055, -.158, -.15, 1.11, 1.2, BLACK, "b")
    m.box(-.022, .022, -.17, -.15, 1.0, 1.045, "boton", "b")
    return m


def map_totem():
    """Tótem con el plano de la zona; diseño neutro, sin marcas ni rótulos."""
    m = Mesh()
    m.box(-.4, .4, -.09, .09, 0, .12, GREY)
    m.box(-.36, .36, -.07, .07, .12, 2.3, BLACK)
    for y0, y1 in ((-.076, -.07), (.07, .076)):
        m.box(-.3, .3, y0, y1, .85, 1.75, "blanco")
        m.box(-.3, .3, y0, y1, 1.95, 2.15, GREY)
    return m


def bollard():
    m = Mesh()
    m.lathe([(.14, 0), (.14, .06), (.115, .1), (.105, .16), (.1, .62), (.125, .65), (.125, .7), (.1, .73), (.095, .82), (.13, .86), (.135, .9), (.115, .97), (.06, 1.02), (.002, 1.035)], (0, 0), BLACK, 14)
    m.lathe([(.127, .66), (.127, .69)], (0, 0), "blanco", 14)
    return m


def wall_module(length):
    """Muro bajo de seguridad en piedra con balaustres, como el de la acera real (diseño estimado)."""
    m, h, n = Mesh(), 1.05, max(1, round(length / .3))
    line = [(0, .2), (0, -.2), (length, -.2), (length, .2), (0, .2)]
    m.sweep([(.05, -.3), (.05, .22), (0, .27), (0, .3), (-.2, .3)], line[:-1], STONE, closed=True)
    for i in range(n):
        p.baluster(m, length * (i + .5) / n, 0, .3, h - .22, 8)
    m.sweep([(-.2, h - .22), (0, h - .22), (.05, h - .17), (.05, h - .05), (0, h), (-.2, h + .02)], line[:-1], STONE, closed=True)
    for x in (.18, length - .18):
        m.box(x - .18, x + .18, -.16, .16, .3, h - .22, STONE, "td")
    return m


def fence_module(length):
    """Valla peatonal negra de barrotes, 1 m."""
    m = Mesh()
    m.box(-.025, .025, -.025, .025, 0, 1.05, BLACK, "d")
    for z in (.12, .98):
        m.box(.025, length - .025, -.018, .018, z - .018, z + .018, BLACK, "lr")
    n = max(1, round(length / .12))
    for i in range(1, n):
        x = length * i / n
        m.box(x - .006, x + .006, -.006, .006, .13, .97, BLACK, "td")
    return m


def bus_stop():
    """Poste de parada con bandera ficticia: ni roundel ni nombres de operador."""
    m = Mesh()
    m.lathe([(.06, 0), (.045, .03), (.045, 3.3), (.03, 3.34), (.002, 3.35)], (0, 0), GREY, 12)
    m.box(.06, .62, -.02, .02, 2.72, 3.22, RED)
    m.box(.06, .62, -.022, .022, 2.5, 2.7, "blanco")
    m.box(.12, .56, -.024, .024, 2.93, 3.01, "blanco")
    m.box(-.2, .2, -.075, -.045, 1.15, 1.85, GREY)
    m.box(-.17, .17, -.08, -.075, 1.19, 1.81, "blanco", "b")
    return m


def litter_bin():
    m = Mesh()
    m.lathe([(.27, 0), (.27, .08), (.25, .1), (.25, .85), (.28, .88), (.28, .95), (.2, .97), (.2, .8)], (0, 0), BLACK, 18)
    m.lathe([(.252, .7), (.252, .74)], (0, 0), GOLD, 18)
    return m
