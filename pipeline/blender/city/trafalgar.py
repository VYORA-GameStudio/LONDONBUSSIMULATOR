"""Trafalgar Square (Barry, 1840-1845; fuentes de Lutyens, 1937-1939; escalinata de Foster, 2003). Local: eje de la Columna de Nelson en el origen,
X al este a lo largo de la National Gallery, Y hacia ella y Z en metros sobre el nivel del mar.

De Overture: muros, estanques, cuarto pedestal, farolas, bancos y líneas de bolardos. Del LiDAR de 1 m: cota del recinto, de la terraza, de los
rellanos y arranque de cada tramo de escalera, pretiles y altura de los pedestales. De fotografías: balaustrada de la terraza, perfil de las fuentes, bolardos con
cadena y farolas. Estimado: despiece del pavimento, número de peldaños, molduras, barandillas y puertas de la terraza. Los bronces de las fuentes
(Wheeler, McMillan) tienen derechos y no están; tampoco los surtidores.
"""
import math
import os

import numpy as np
from mathutils import Matrix, Vector
from mathutils.geometry import delaunay_2d_cdt

import kit as k
import parts as p
import street
import trafalgar_statues as figures
from mesh import Mesh
from parts import DARK, IRON, STONE, WALL, shift

SECTOR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "assets-src", "sectors", "parliament-street.json")
ORIGIN, U, V = np.array((19.0, 1419.5)), np.array((.96145, .27498)), np.array((-.27498, .96145))
FLAG, BAND, WATER, BLUE = "losa", "granito_claro", "agua_estanque", "azulejo_azul"
SOUTH, NORTH_, LANDING, CORNER = 9.44, 9.5, 10.25, 11.3  # solera al sur y al norte, rellano central y de esquina
WEST = [(-51.5, 13), (-51.7, 27.7), (-51.9, 44.7), (-52, 61.4), (-51.9, 62.6), (-50.9, 65.1), (-49.6, 67), (-47.9, 68.6), (-46.4, 69.6), (-44.7, 70.3), (-42.5, 70.6), (-41, 70.7)]
EAST = [(51, 13), (51.4, 28.5), (51.9, 45.5), (52.2, 56.7), (52.3, 62.2), (52.2, 63.4), (51.6, 65.2), (50.4, 67.5), (48.7, 69.2), (46.8, 70.3), (44.6, 71.1), (41.9, 71.3), (40.4, 71.4)]
LEFT, RIGHT = [(-41, 62.2), (-39.5, 61.2), (-13.4, 61.3), (-13.4, 71.4)], [(12.8, 71.4), (12.8, 61.5), (39.4, 61.9), (40.4, 62.6)]
FOUNTAINS = [(-25, 34.4), (25.5, 34.7)]
DOORS = (-26.8, 26.6)
LAMPS = [(-51.7, 27.7), (-51.9, 44.7), (-52, 61.4), (-39.6, 70.9), (-31.2, 61.25), (-22.3, 61.25), (-13.4, 61.3), (-13.4, 71.2), (12.8, 71.3), (12.8, 61.5), (22, 61.6), (31, 61.75), (39.2, 71.6), (52.3, 62.2), (51.9, 45.5), (51.4, 28.5)]
BENCHES = [(-50.4, 30.7), (-50.6, 39.8), (-50.6, 48.7), (50.8, 31.5), (50.8, 40.5), (51.1, 49.4)]
ALONG = [(-33.6, 59.9), (-20.5, 59.9), (19.4, 60.3), (32.8, 60.5)]
CHAINS = [[(-51.3, 10.5), (-42.2, 10.6)], [(-38.7, 10.7), (-16.7, 10.7)], [(16.6, 11.1), (38.3, 11.3)], [(41.9, 11.3), (50.6, 11.4)],
          [(-16.6, 16.2), (-12.9, 16.3), (-11.7, 18.5), (-10.8, 20), (-9, 22.1), (-6, 23.9), (-2.6, 24.7), (1.5, 25), (4.8, 24.3), (8.1, 22.6), (11, 19.7), (13.3, 16.4), (17, 16.5)],
          [(-16.8, -12.2), (-16.6, 10.7)], [(16.7, -12.5), (16.5, 11.1)]]


class Levels:
    """Cotas de la acera del sector en coordenadas de la plaza."""
    sector = None

    @classmethod
    def pavement(cls, points):
        cls.sector = cls.sector or street.Sector(SECTOR)
        q = np.atleast_2d(np.asarray(points, float))
        return cls.sector.pavement(ORIGIN + q[:, :1] * U + q[:, 1:2] * V)


def floor_at(v):
    return SOUTH + (NORTH_ - SOUTH) * max(0, min(1, (v - 13) / 47))


def lobed(centre, grow=0.0, n=10):
    """Contorno del estanque: cuadrado con un semicírculo en cada lado, antihorario."""
    x, y = centre
    a, r = 9.2 + grow, 5.7 + grow
    out, half = [], math.asin((a - 8.5) / r)
    for q in range(4):
        turn, c, s = q * math.pi / 2, math.cos(q * math.pi / 2), math.sin(q * math.pi / 2)
        reach = math.pi / 2 - half
        arc = [(8.5 + r * math.cos(-reach + 2 * reach * i / n), r * math.sin(-reach + 2 * reach * i / n)) for i in range(n + 1)]
        out += [(x + u * c - v * s, y + u * s + v * c) for u, v in [*arc, (a, a)]]
    return out


def paving(m, outer, holes, bands, height, step=3.0):
    """Pavimento plano triangulado; cada triángulo toma el material de la franja que lo cubre."""
    coords, edges = [], []

    def ring(points):
        start = len(coords)
        coords.extend(points)
        edges.extend((start + i, start + (i + 1) % len(points)) for i in range(len(points)))
    for r in (outer, *holes, *bands):
        ring(r)
    xs, ys = zip(*outer)
    grid = np.array([(x, y) for x in np.arange(min(xs) + 1, max(xs), step) for y in np.arange(min(ys) + 1, max(ys), step)])
    coords.extend(map(tuple, grid[street.inside(outer, grid)]))
    verts, _, faces, *_ = delaunay_2d_cdt([Vector(c) for c in coords], edges, [], 0, 1e-4)
    v, f = np.array([(a.x, a.y) for a in verts]), np.array([t for t in faces if len(t) == 3])
    c = v[f].mean(1)
    keep, band = street.inside(outer, c), np.zeros(len(c), bool)
    for h in holes:
        keep &= ~street.inside(h, c)
    for b in bands:
        band |= street.inside(b, c)
    base = len(m.verts)
    m.verts += [(x, y, height(x, y)) for x, y in v]
    for t, on in zip(f[keep], band[keep]):
        (ax, ay), (bx, by), (cx, cy) = v[t]
        t = t if (bx - ax) * (cy - ay) - (by - ay) * (cx - ax) > 0 else t[::-1]
        m.faces.append(tuple(int(base + i) for i in t))
        m.mats.append(m._mat(BAND if on else FLAG))
        m.smooth.append(True)


def rect(a, b, c, d):
    return [(a, c), (b, c), (b, d), (a, d)]


def floor():
    m = Mesh()
    outer = [(-52.2, 13), (51.8, 13), (52.4, 57.4), (42.3, 57.4), (42.3, 62), (12.6, 62), (12.6, 60.6), (-13.2, 60.6), (-13.2, 62), (-42.4, 62), (-42.4, 57.4), (-52.3, 57.4)]
    # el borde sur toca la acera del sector; de ahí sube o baja hasta la solera en dos metros
    xs = np.linspace(-52.2, 51.8, 53)
    edge = Levels.pavement([(x, 13) for x in xs])

    def height(x, y):
        t = min(1, (y - 13) / 2)
        return float(np.interp(x, xs, edge)) * (1 - t) + floor_at(y) * t
    outer = [(float(x), 13.0) for x in xs[:-1]] + outer[1:]
    pools = [lobed(c, .1) for c in FOUNTAINS]
    bands = [rect(-13.3, -12.1, 14, 60.6), rect(11.5, 12.7, 14, 60.6), rect(-49.6, -48.4, 14, 57.2), rect(48.4, 49.6, 14, 57.2), rect(-48.4, -13.3, 54.4, 55.6), rect(12.7, 48.4, 54.4, 55.6), rect(-12.1, 11.5, 54.4, 55.6),
             rect(-48.4, -13.3, 15, 16.2), rect(12.7, 48.4, 15, 16.2), rect(-12.1, 11.5, 33.8, 35), rect(-.9, .3, 35, 54.4)]
    paving(m, outer, pools, bands, height)
    return m


def steps(m, x0, x1, y0, y1, z0, z1, n, side=""):
    """Peldaños que suben hacia +Y, con el frente biselado."""
    d, h, cut = (y1 - y0) / n, (z1 - z0) / n, max(1, round((x1 - x0) / 4))
    rows = []
    for i in range(n):
        y, z = y0 + d * i, z0 + h * i
        rows += [(y, z), (y - .02, z + h - .05), (y - .02, z + h - .012), (y, z + h)]
    rows.append((y1, z1))
    xs = [x0 + (x1 - x0) * i / cut for i in range(cut + 1)]
    m.grid([[(x, y, z) for x in xs] for y, z in rows], BAND, smooth=False)
    for x, flag in ((x0, "l"), (x1, "r")):
        if flag in side:
            for i in range(n):
                q = [(x, y0 + d * i, z0 - .3), (x, y1, z0 - .3), (x, y1, z0 + h * (i + 1)), (x, y0 + d * i, z0 + h * (i + 1))]
                m.face(q[::-1] if flag == "l" else q, STONE)


def handrail(m, x, runs):
    """Pasamanos de acero sobre montantes: `runs` son los puntos (y, z) del suelo."""
    m.tube([(x, y, z + .92) for y, z in runs], .025, "gris", 6)
    for (ay, az), (by, bz) in zip(runs, runs[1:]):
        n = max(1, round(math.hypot(by - ay, bz - az) / 1.6))
        for i in range(n + 1):
            t = i / n
            y, z = ay + (by - ay) * t, az + (bz - az) * t
            m.box(x - .018, x + .018, y - .018, y + .018, z, z + .92, "gris", "td")


def stairs():
    m = Mesh()
    top = float(Levels.pavement([(-.3, 71.6)])[0])
    steps(m, -13.1, 12.5, 60.6, 63.0, NORTH_, LANDING, 5)
    m.face([(-13.1, 63, LANDING), (12.5, 63, LANDING), (12.5, 64.4, LANDING), (-13.1, 64.4, LANDING)], BAND)
    steps(m, -13.1, 12.5, 64.4, 71.4, LANDING, top, 14)
    for x in (-5.2, 4.6):
        handrail(m, x, [(60.5, NORTH_), (63, LANDING), (64.4, LANDING), (71.3, top)])
    for s, inner, outer in ((-1, -42.4, -52.3), (1, 42.3, 52.4)):  # esquinas
        a, b = sorted((inner, outer))
        steps(m, a, b, 57.4, 63, NORTH_, CORNER, 12)
        wall = [q for q in (WEST if s < 0 else EAST) if q[1] > 62.5]
        edge = -44 if s < 0 else 43.4
        ring = [(edge, 63.0), (outer, 63.0), *wall, (edge, wall[-1][1])]
        paving(m, ring, [], [], lambda x, y: CORNER, 2.5)
        side = Mesh()  # peldaños que suben hacia el centro
        high = float(Levels.pavement([(s * 39.8, 67)])[0])
        end = 70.8 if s < 0 else 71.5
        steps(side, -end if s < 0 else 63.2, -63.2 if s < 0 else end, 0, 3.05, CORNER, high, 6)
        m.add(side, climb(s, edge))
    return m


def climb(s, edge):
    """Lleva +Y de los peldaños hacia el eje de la plaza y X a lo largo del muro."""
    if s < 0:  # sube hacia +X: X local = -Y de la plaza
        return Matrix(((0, 1, 0, edge), (-1, 0, 0, 0), (0, 0, 1, 0), (0, 0, 0, 1)))
    return Matrix(((0, -1, 0, edge), (1, 0, 0, 0), (0, 0, 1, 0), (0, 0, 0, 1)))


# ---------------------------------------------------------------- muros
def barrier(m, line, inner, profile, mat=WALL, foot=None):
    """Muro por una línea con la solera a la derecha del avance si `inner` es 1; perfil de (saliente, referencia, cota)."""
    line = street.resample(line, 1.6)
    q = np.array(line)
    side = np.array(street.offset(line, 1.3 * inner))  # acera de fuera
    high = Levels.pavement(side)
    low = np.array([foot(x, y) for x, y in line]) if foot else np.array([floor_at(y) for _, y in line])
    rows = []
    for d, ref, z in profile:
        off = street.offset(line, -d * inner)
        rows.append([(x, y, (low if ref == "lo" else high)[i] + z) for i, (x, y) in enumerate(off)])
    m.grid(rows if inner > 0 else [r[::-1] for r in rows], mat, smooth=False)
    for end in (0, -1):
        f = [r[end] for r in rows]
        m.face(f if (end == 0) == (inner > 0) else f[::-1], mat)
    return high


PARAPET = [(.14, "lo", -.4), (.14, "lo", .42), (.02, "lo", .54), (.02, "hi", -.2), (.12, "hi", -.12), (.12, "hi", .02), (.02, "hi", .08), (.02, "hi", .78), (.12, "hi", .84), (.12, "hi", .97), (0, "hi", 1.0),
           (-.36, "hi", 1.0), (-.48, "hi", .97), (-.48, "hi", .84), (-.38, "hi", .78), (-.38, "hi", .16), (-.46, "hi", .1), (-.46, "hi", -.3)]


def foot_level(x, y):
    """Solera, escalera de esquina o rellano al pie de los muros laterales."""
    return floor_at(y) if y < 57.4 else CORNER if y > 63 else NORTH_ + (CORNER - NORTH_) * (y - 57.4) / 5.6


def terrace_wall(line, doors):
    """Muro de la terraza con zócalo, imposta y balaustrada entre pedestales, y la vuelta de la escalinata."""
    m = Mesh()
    for (ax, ay), (bx, by) in zip(line, line[1:]):
        length = math.hypot(bx - ax, by - ay)
        at = Matrix.Translation((ax, ay, 0)) @ Matrix.Rotation(math.atan2(by - ay, bx - ax), 4, "Z")
        part = Mesh()
        out = Vector(((by - ay) / length, -(bx - ax) / length))
        high = float(Levels.pavement([((ax + bx) / 2 - out.x * 1.5, (ay + by) / 2 - out.y * 1.5)])[0])
        low = LANDING - .8 if abs(bx - ax) < 1 else CORNER - .3 if length < 3 else NORTH_
        gaps = [(d - ax) * (1 if bx > ax else -1) for d in doors if min(ax, bx) < d < max(ax, bx)]
        holes = [k.Hole(g, 2.3, low, low + 2.15) for g in gaps] if length > 5 and abs(bx - ax) > 1 else []
        k.wall(part, 0, length, low - .3 if not holes else low, high - .2, 0, holes, WALL, .5, STONE, 1.6, .46, .02)
        for h in holes:
            part.box(h.box[0], h.box[1], .4, .5, low, low + 2.15, DARK, "b")
            part.box(h.box[0] + .08, h.box[1] - .08, .34, .4, low, low + 2.05, "vidrio", "b")
            k.architrave(part, h, 0, .2, .05, 0, STONE, False)
        cuts = [0, *(v for h in holes for v in h.box[:2]), length]
        for a, b in zip(cuts[::2], cuts[1::2]):
            part.sweep([(.14, low - .3), (.14, low + .42), (0, low + .54)], [(a, 0), (b, 0)], STONE)
        part.sweep([(0, high - .22), (.12, high - .14), (.12, high + .02), (-.42, high + .03), (-.42, high - .4)], [(0, 0), (length, 0)], STONE)
        n = max(1, round(length / 4.4))
        k.balustrade(part, (0, length), .16, high + .02, .98, [length * i / n for i in range(1, n)], .3, STONE, .46)
        m.add(part, at)
    return m


def walls():
    m = Mesh()
    barrier(m, WEST, 1, PARAPET, foot=foot_level)
    barrier(m, EAST, -1, PARAPET, foot=foot_level)
    for line in (LEFT, RIGHT):
        for x, y in (line[0], line[-1], *line[1:3]):
            z = float(Levels.pavement([(x, y + (1.6 if y < 65 else .8))])[0])
            m.box(x - .34, x + .34, y - .34, y + .34, 9.3, z + 1.1, STONE, "d")
            m.box(x - .4, x + .4, y - .4, y + .4, z + 1.1, z + 1.22, STONE, "")
    for s, x, y in ((-1, -41, 62.2), (1, 40.4, 62.6)):  # cierre junto a los pedestales, al sur de los peldaños de esquina
        a, b = sorted((x, -44.2 if s < 0 else 43.6))
        z = float(Levels.pavement([(s * 39, 64)])[0])
        m.box(a, b, 62.55, 63.2, 9.4, z + .9, STONE, "d")
        m.box(a - .05, b + .05, 62.49, 63.26, z + .9, z + 1.0, STONE, "")
    return m


# ---------------------------------------------------------------- fuentes
def fountain(centre):
    """Estanque lobulado con pretil de granito, fuente baja de dos tazas y pedestales de los grupos, sin sus bronces."""
    m = Mesh()
    z = floor_at(centre[1])
    ring = lobed(centre, .1)
    m.sweep([(.5, z - .1), (.5, z + .1), (.34, z + .16), (.34, z + .34), (.44, z + .42), (.44, z + .52), (.36, z + .56), (-.2, z + .56), (-.26, z + .5), (-.26, z - .4)], ring, BAND, closed=True)
    paving_ = lobed(centre, -.15)
    m.face([(x, y, z - .32) for x, y in paving_], BLUE)
    x, y = centre
    seg = 20 if p.Detail.far else 56
    m.lathe([(3.3, z - .32), (3.3, z + .5), (3.48, z + .62), (3.52, z + .8), (3.36, z + .95), (3.3, z + 1.3), (3.4, z + 1.44), (3.62, z + 1.56), (3.66, z + 1.76), (3.5, z + 1.86), (3.2, z + 1.86), (3.1, z + 1.7), (1.3, z + 1.62)], centre, "piedra_bath", seg)
    m.lathe([(1.3, z + 1.6), (1.2, z + 1.9), (.8, z + 2.15), (.62, z + 2.5), (.72, z + 2.75), (1.5, z + 3.05), (2.05, z + 3.3), (2.2, z + 3.5), (2.2, z + 3.62), (2.08, z + 3.66), (1.96, z + 3.5), (.4, z + 3.36), (.3, z + 3.62), (.12, z + 3.7)], centre, "piedra_bath", seg, cap=True)
    m.lathe([(3.12, z + 1.79), (1.25, z + 1.79)], centre, WATER, seg)
    m.lathe([(1.99, z + 3.56), (.3, z + 3.56)], centre, WATER, seg)
    for i in range(16):  # caños de bronce en la taza
        a = 2 * math.pi * i / 16
        p.blob(m, (x + 3.56 * math.cos(a), y + 3.56 * math.sin(a), z + 1.1), .1, 1, 6, figures.BRONZE)
    for s in (-1, 1):  # basas de los grupos de bronce
        c = (x + s * 10.9, y)
        m.lathe([(1.25, z - .32), (1.25, z + .3), (1.1, z + .42), (1.02, z + .46)], c, BAND, 8, flat=True, cap=True)
    return m


# ---------------------------------------------------------------- mobiliario
def lamp(tall=3.3):
    """Farola sobre pretil: columna de hierro con basa, travesaño y farol de seis lados."""
    m = Mesh()
    seg = 5 if p.Detail.far else 10
    m.lathe([(.2, 0), (.2, .1), (.13, .2), (.13, .5), (.09, .6), (.07, .75), (.05, tall - .5), (.075, tall - .42), (.05, tall - .3), (.07, tall)], (0, 0), IRON, seg)
    m.tube([(-.32, 0, tall - .42), (.32, 0, tall - .42)], .016, IRON, 5)
    m.lathe([(.11, tall), (.25, tall + .6)], (0, 0), "cristal_farola", 6, flat=True)
    for i in range(6):
        a = math.pi / 3 * i
        m.tube([(.115 * math.cos(a), .115 * math.sin(a), tall), (.255 * math.cos(a), .255 * math.sin(a), tall + .6)], .013, IRON, 4)
    m.lathe([(.29, tall + .6), (.27, tall + .66), (.13, tall + .85), (.14, tall + .92), (.04, tall + 1.0), (.05, tall + 1.06), (.004, tall + 1.2)], (0, 0), IRON, 6, flat=True)
    return m


def bude():
    """Pilar cilíndrico de granito con el gran farol octogonal de bronce."""
    m = Mesh()
    seg = 12 if p.Detail.far else 32
    m.lathe([(1.12, -.4), (1.12, .3), (1.0, .42), (.92, .5), (.9, 2.4), (.98, 2.46), (1.08, 2.6), (1.08, 2.76), (.9, 2.86)], (0, 0), STONE, seg, cap=True)
    m.lathe([(.62, 2.86), (.62, 3.0), (.42, 3.1), (.32, 3.3), (.38, 3.42)], (0, 0), figures.BRONZE, 8, flat=True)
    m.lathe([(.38, 3.42), (.68, 4.3)], (0, 0), "cristal_farola", 8, flat=True)
    for i in range(8):
        a = math.pi / 4 * i
        m.tube([(.39 * math.cos(a), .39 * math.sin(a), 3.4), (.7 * math.cos(a), .7 * math.sin(a), 4.32)], .03, figures.BRONZE, 5)
        p.blob(m, (.74 * math.cos(a), .74 * math.sin(a), 4.46), .07, 1.6, 5, figures.BRONZE)
    m.lathe([(.78, 4.3), (.78, 4.4), (.6, 4.5), (.45, 4.75), (.2, 4.92), (.2, 5.0), (.26, 5.06), (.1, 5.2), (.004, 5.45)], (0, 0), figures.BRONZE, 8, flat=True)
    if not p.Detail.far:  # puerta y ventanillos del pilar
        for a in (0, 2.1, 4.2):
            part = Mesh()
            part.box(-.05, .05, -.93, -.86, 1.3, 1.85, DARK, "b")
            m.add(part, Matrix.Rotation(a, 4, "Z"))
    return m


def bollard():
    m = Mesh()
    m.lathe([(.15, 0), (.15, .08), (.1, .14), (.085, .8), (.12, .84), (.12, .9), (.085, .94), (.1, 1.02), (.06, 1.1), (.01, 1.12)], (0, 0), "negro", 6 if p.Detail.far else 10)
    m.lathe([(.122, .855), (.122, .885)], (0, 0), "dorado", 6 if p.Detail.far else 10)
    return m


def chains(stands):
    m, n = Mesh(), 2 if p.Detail.far else 6
    for (ax, ay, az), (bx, by, bz) in stands:
        m.tube([(ax + (bx - ax) * t, ay + (by - ay) * t, az + (bz - az) * t + .87 - .5 * t * (1 - t)) for t in (i / n for i in range(n + 1))], .016, "negro", 3 if p.Detail.far else 4)
    return m


def bench():
    m = Mesh()
    m.box(-1.6, 1.6, -.27, .27, .36, .48, STONE, "")
    for x in (-1.15, 1.15):
        m.box(x - .18, x + .18, -.21, .21, 0, .36, STONE, "td")
    return m


def build(define, put):
    def clean(m):
        m.names = [figures.BRONZE if n == "bronce_patina" else n for n in m.names]
        return m
    here = lambda x, y: float(Levels.pavement([(x, y)])[0])  # noqa: E731
    define("solera", floor(), shift())
    define("escaleras", stairs(), shift())
    define("muros", walls(), shift())
    define("terraza_oeste", terrace_wall(LEFT[1:], DOORS[:1]), shift())
    define("terraza_este", terrace_wall(RIGHT[:3], DOORS[1:]), shift())
    for i, c in enumerate(FOUNTAINS):
        define("fuente", fountain(c), shift()) if not i else put("fuente", shift(FOUNTAINS[1][0] - FOUNTAINS[0][0], FOUNTAINS[1][1] - FOUNTAINS[0][1]))
    for i, (x, y) in enumerate(LAMPS):
        level = here(x + math.copysign(1.3 if abs(x) > 45 else 0, x), y + (1.4 if y > 60.5 and abs(x) < 45 and y < 65 else 0)) + (1.0 if abs(x) > 45 else 1.22 if y < 65 or abs(x) < 14 else .98)
        at = shift(x + math.copysign(.2 if abs(x) > 45 else 0, x), y + (.16 if y < 65 and abs(x) < 45 and abs(x) > 14 else 0), level)
        define("farola", lamp(), at) if not i else put("farola", at)
    for i, (x, y) in enumerate(((-51.2, 11.4), (50.7, 11.8))):
        define("farol", bude(), shift(x, y, here(x, y))) if not i else put("farol", shift(x, y, here(x, y)))
    spots, spans = [], []
    for line in CHAINS:
        line = street.resample(line, 2.05)
        z = Levels.pavement(line)
        posts = [(x, y, floor_at(y) if y > 15 else float(h)) for (x, y), h in zip(line, z)]
        spots += posts
        spans += list(zip(posts, posts[1:]))
    for i, q in enumerate(spots):
        define("bolardo", bollard(), shift(*q)) if not i else put("bolardo", shift(*q))
    define("cadenas", chains(spans), shift())
    seats = [(x, y, math.pi / 2) for x, y in BENCHES] + [(x, y, 0) for x, y in ALONG]
    for i, (x, y, a) in enumerate(seats):
        at = shift(x, y, floor_at(y)) @ Matrix.Rotation(a, 4, "Z")
        define("banco", bench(), at) if not i else put("banco", at)
    for i, (x, y) in enumerate(((16.9, 61.55), (22, 61.6), (35.2, 61.8))):
        define("busto", figures.bust(), shift(x, y - .1, 11.15)) if not i else put("busto", shift(x, y - .1, 11.15))
    side = Matrix.Rotation(math.pi / 2, 4, "Z")
    define("cuarto_pedestal", figures.fourth(), shift(-40.85, 59.1, NORTH_) @ side)
    define("jorge", clean(figures.george()), shift(40.75, 59.35, NORTH_) @ figures.TURN)
    for name, make, x, y, a in (("napier", figures.napier, -40.4, 10.8, 0), ("havelock", figures.havelock, 40.1, 11.3, 0), ("carlos", figures.charles, 6.4, -50.3, -math.pi / 2), ("jacobo", figures.james, -52.3, 97.6, 0), ("washington", figures.washington, 50.6, 97.4, 0)):
        define(name, clean(make()), shift(x, y, here(x, y)) @ Matrix.Rotation(a, 4, "Z"))
