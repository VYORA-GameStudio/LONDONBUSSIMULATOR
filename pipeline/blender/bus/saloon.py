"""Interior detallado del New Routemaster: asientos, barras, escaleras, revestimientos y puesto de conducción.

Se ve desde dentro o al lado del autobús; más lejos basta el interior sencillo de `interior.py`.
Reparto y acabados, de fotografías (docs/etapa-1/autobus.md). Las medidas son estimadas.
"""
import numpy as np

import surface as S
from interior import LOW, SLAB, UP, WELL, deck
from meshes import Mesh, bend
from shell import lining_mesh

F0, F1, R1 = 5.05, 6.95, -1.02  # huecos de escalera: delantero (F0..F1) y trasero (detrás de R1)
RISE_BACK = 1.09  # alto de la baranda de los asientos
AISLE, WALL = 0.312, 1.178


def slab(m, a, b, mat, r=0.012):
    m.rbox(a, b, mat, r)


def loose(m, part, name):
    """Añade `part` como pieza aparte, para poder moverla: su material lleva detrás «@pieza»."""
    m.add(part.v, part.f, [f"{q}@{name}" for q in part.m])


# pivote y eje de lo que se mueve, y sitio de las pantallas que dibuja el juego
TILT = np.radians(26)
WHEEL = np.array([0.62, 7.650, 1.195])
PIVOTS = {
    "volante": (WHEEL, (0.0, -np.sin(TILT), np.cos(TILT))),
    "acelerador": (np.array([0.70, 7.99, 0.60]), (1.0, 0.0, 0.0)), "freno": (np.array([0.56, 7.99, 0.60]), (1.0, 0.0, 0.0)),
    "puerta_cabina": (np.array([0.132, 6.90, 1.2]), (0.0, 0.0, 1.0)),
    "pantalla_reloj": None, "pantalla_equipo": None, "pantalla_siguiente": None,
}


def pad(m, w, d, h, r, mat, crown=0.012, hollow=0.0):
    """Almohadilla de canto redondo: ancho 2w en x, fondo d en y, grueso h en z."""
    ex = np.r_[-w, -w + r * .3, -w + r, -w * .35, 0, w * .35, w - r, w - r * .3, w]
    ey = np.r_[0, r * .3, r, d * .35, d * .65, d - r, d - r * .3, d]
    fall = lambda t: r * (1 - np.sqrt(np.clip(1 - np.clip(1 - t / r, 0, 1) ** 2, 0, 1)))  # noqa: E731
    X, Y = np.meshgrid(ex, ey, indexing="ij")
    Z = h - np.maximum(fall(w - np.abs(X)), fall(np.minimum(Y, d - Y))) + crown * (1 - (X / w) ** 2) - hollow * np.exp(-((X / (w * .62)) ** 2))
    n, k = len(ex), len(ey)
    v = [tuple(p) for p in np.stack([X, Y, Z], -1).reshape(-1, 3)]
    f = [(i * k + j, (i + 1) * k + j, (i + 1) * k + j + 1, i * k + j + 1) for i in range(n - 1) for j in range(k - 1)]
    loop = [i * k for i in range(n)] + [(n - 1) * k + j for j in range(1, k)] + [i * k + k - 1 for i in range(n - 2, -1, -1)] + [j for j in range(k - 2, 0, -1)]
    base = len(v)
    v += [(v[i][0], v[i][1], 0.0) for i in loop]
    c = len(loop)
    f += [(base + i, base + (i + 1) % c, loop[(i + 1) % c], loop[i]) for i in range(c)]
    m.add(v, f, mat)


def place(src, m, at, back=1, tilt=None):
    """Copia `src` en su sitio; `tilt` lo inclina antes en torno a x (grados)."""
    v = np.array(src.v)
    if tilt:
        a = np.radians(tilt)
        c, s = np.cos(a), np.sin(a)
        v = np.c_[v[:, 0], v[:, 1] * c - v[:, 2] * s, v[:, 1] * s + v[:, 2] * c]
    v[:, :2] *= back
    m.add(v + np.array(at), src.f, src.m)


def make_seat():
    """Plaza mirando a +y, con el suelo en z=0 y el centro del cojín en el origen."""
    out = Mesh()
    cushion = Mesh()
    pad(cushion, 0.2125, 0.43, 0.085, 0.035, "fabric", crown=0.006, hollow=0.014)
    place(cushion, out, (0, -0.21, 0.395), tilt=3)
    rest = Mesh()
    pad(rest, 0.2125, 0.60, 0.060, 0.032, "fabric", crown=0.004, hollow=0.016)
    v = np.array(rest.v)  # tumbada -> de pie, con el tejido hacia delante
    out.add(np.c_[v[:, 0], -0.262 + v[:, 2] - v[:, 1] * 0.13, 0.43 + v[:, 1]], [q[::-1] for q in rest.f], rest.m)
    shell = [(-0.268, 0.36), (-0.350, 1.035), (-0.338, 1.045), (-0.262, 1.045), (-0.200, 0.395), (0.205, 0.415), (0.205, 0.385), (-0.18, 0.352)]
    k = len(shell)
    V = [(x, y, z) for x in (-0.2165, 0.2165) for y, z in shell]
    out.add(V, [(i, (i + 1) % k, k + (i + 1) % k, k + i) for i in range(k)] + [(3, 2, 1, 0, 7), (0 + k, 1 + k, 2 + k, 3 + k, 7 + k), (3, 7, 4), (3 + k, 4 + k, 7 + k), (4, 7, 6, 5), (4 + k, 5 + k, 6 + k, 7 + k)], "grey")
    return out


SEAT = make_seat()


def bench(m, side, y, z, back=1, pole=None, leg=True, stop=False):
    """Pareja de asientos con su baranda; `pole`: altura del techo si nace una barra del codo."""
    for x in (0.53, 0.975):
        place(SEAT, m, (side * x, y, z), back)
    yb = y - back * 0.335
    top = z + RISE_BACK
    m.tube(bend([(side * 1.185, yb, z + 0.80), (side * 1.185, yb, top), (side * (AISLE - 0.005), yb, top), *([] if pole else [(side * (AISLE - 0.005), yb, z + 0.42)])], 0.06, 4), 0.0125, "dark", 6)
    if pole:
        gx = side * (AISLE - 0.005)
        m.tube([(gx, yb, z + 0.40), (gx, yb, top - 0.05)], 0.0145, "dark", 7, cap=False)
        m.tube([(side * 0.42, yb, top), (gx + side * 0.012, yb, top)], 0.0195, "gold", 8)
        m.tube([(gx, yb, top - 0.09), (gx, yb, top + 0.07)], 0.0225, "gold", 8)
        m.tube(bend([(gx, yb, top + 0.02), (gx, yb, top + 0.34), (side * 0.425, yb, pole)], 0.30, 5), 0.0165, "gold", 8, cap=False)
        m.tube([(side * 0.4225, yb, pole - 0.10), (side * 0.4255, yb, pole + 0.01)], 0.021, "gold", 8, cap=False)
        if stop:
            button(m, (gx, yb - 0.018, top + 0.16), (0, -1))
            button(m, (gx, yb + 0.018, top + 0.16), (0, 1))
    if leg:
        m.box((side * 0.40 - 0.028, y - 0.20, z), (side * 0.40 + 0.028, y + 0.10, z + 0.37), "dark")
        m.box((side * 0.40 - 0.07, y - 0.24, z), (side * 0.40 + 0.07, y + 0.14, z + 0.018), "dark")


def button(m, at, facing):
    """Pulsador de parada: aro oscuro y botón rojo."""
    ax, sg = (0, facing[0]) if facing[0] else (1, facing[1])
    m.lathe([(0.0, 0.027), (0.012, 0.027), (0.014, 0.024)], 10, "dark", at, ax, sg)
    m.lathe([(0.010, 0.022), (0.019, 0.019), (0.021, 0.0)], 10, "button", at, ax, sg)


def contour(z, inset, y0, y1=99.0, n=60):
    """Planta de la cara interior a la altura z, del lado de la acera al del conductor, por el frente."""
    s = np.linspace(S.S3 - 4.0, S.S4 + (S.YF - S.Y0) - 0.05, 900)
    v = np.full_like(s, float(S.v_of_z(z)))
    P = S.base(s, v) - S.normal(s, v) * inset
    P[:, 2] = z
    P = P[(P[:, 1] >= y0) & (P[:, 1] <= y1)][::-1]
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    t = np.linspace(0, d[-1], n)
    return np.stack([np.interp(t, d, P[:, i]) for i in range(3)], -1)


def ledge(m, z0, z1, y0, depth, mat, x0=-9, x1=9, n=26):
    """Repisa acolchada que sigue la curva del frente."""
    a, b = contour(z1, 0.045, y0, n=n), contour(z0, 0.045, y0, n=n)
    keep = (a[:, 0] >= x0) & (a[:, 0] <= x1)
    a, b = a[keep], b[keep]
    c = np.array([0, S.YF, 0])
    inward = (c - a) * [1, 1, 0]
    inward /= np.linalg.norm(inward, axis=1, keepdims=True)
    rows = [a, a + inward * (depth - 0.03), a + inward * depth - [0, 0, 0.012], a + inward * depth - [0, 0, 0.06], a + inward * (depth - 0.06) - [0, 0, 0.10]]
    foot = a + inward * (depth - 0.06)
    foot[:, 2] = z0
    rows.append(foot)
    k = len(a)
    V = np.vstack(rows)
    m.add(V, [(r * k + i, (r + 1) * k + i, (r + 1) * k + i + 1, r * k + i + 1) for r in range(len(rows) - 1) for i in range(k - 1)], mat)
    return a, inward


def steps(m, st, w, side="wine"):
    """Peldaños ranurados con canto blanco y amarillo. st: (centro, avance, z, huella, contrahuella)."""
    for c, d, z, run, rise in st:
        d = np.array([*d, 0.0])
        u = np.array([-d[1], d[0], 0.0])
        o = np.array([c[0], c[1], z])

        def strip(a, b, z1, mat, z0=None):
            lo = np.minimum(o + d * a - u * w / 2, o + d * b + u * w / 2)
            hi = np.maximum(o + d * a - u * w / 2, o + d * b + u * w / 2)
            lo[2], hi[2] = z0 if z0 is not None else z1 - 0.012, z1
            m.box(lo, hi, mat)

        strip(-run / 2, run / 2, z - 0.012, side, z - rise - 0.05)
        strip(-run / 2, -run / 2 + 0.014, z + 0.001, "white")
        strip(-run / 2 + 0.014, -run / 2 + 0.056, z, "yellow")
        strip(-run / 2 + 0.056, run / 2 + 0.01, z - 0.002, "tread")
        for t in np.arange(-run / 2 + 0.070, run / 2 - 0.004, 0.019):
            strip(t, t + 0.010, z + 0.002, "tread", z - 0.002)


def reader(m, at, face):
    """Lector de billetes en una barra: cápsula granate con pantalla y disco amarillo, sin marcas."""
    x, y, z = at
    ax = np.array([face[0], face[1], 0.0])
    u = np.array([-ax[1], ax[0], 0.0])
    p = Mesh()
    prof = [(-0.150, 0.0), (-0.148, 0.030), (-0.10, 0.055), (0.02, 0.066), (0.13, 0.062), (0.165, 0.040), (0.175, 0.0)]
    p.lathe(prof, 14, "wine", axis=2)
    v = np.array(p.v)
    q = np.array(at) + ax * (0.052 + v[:, 1:2] * 0.85) + u * v[:, 0:1] * 1.05 + np.array([0, 0, 1.0]) * v[:, 2:3]
    m.add(q, p.f, p.m)
    front = np.array(at) + ax * 0.112
    quad = lambda a, b, c, d, off, mat: m.add([front + ax * off + u * s + np.array([0, 0, t]) for s, t in ((a, c), (b, c), (b, d), (a, d))], [(0, 1, 2, 3)], mat)  # noqa: E731
    quad(-0.040, 0.040, 0.030, 0.125, -0.002, "dark")
    quad(-0.032, 0.032, 0.040, 0.115, 0.0, "screen_reader")
    a = np.linspace(0, 2 * np.pi, 19)[:-1]
    for r, off, mat in ((0.050, -0.004, "dark"), (0.045, -0.002, "yellow")):
        m.add([front + ax * off + u * r * np.cos(t) + np.array([0, 0, -0.045 + r * np.sin(t)]) for t in a], [tuple(range(18))], mat)


def spot(m, x, y, z, slope=0.0, r=0.034):
    """Foco empotrado que mira hacia abajo; `slope` lo inclina con el techo curvo."""
    k, a = 12, np.linspace(0, 2 * np.pi, 13)[:-1]
    ring = lambda q, dz: [(x + q * np.cos(t), y + q * np.sin(t), z - dz + slope * q * np.cos(t)) for t in a]  # noqa: E731
    V = ring(r * 1.32, 0.0) + ring(r * 1.16, 0.006) + ring(r, 0.004)
    m.add(V, [(i, (i + 1) % k, k + (i + 1) % k, k + i)[::-1] for i in range(k)] + [(k + i, k + (i + 1) % k, 2 * k + (i + 1) % k, 2 * k + i)[::-1] for i in range(k)], "white")
    m.add(ring(r, 0.004), [tuple(range(k))[::-1]], "lamp")


def roof_z(x, y=3.0, inset=0.05):
    v = np.linspace(S.ZB, S.VMAX, 200)
    P = S.base(np.full_like(v, S.S2 + y - S.YR), v)
    return np.interp(np.abs(x), P[::-1, 0], P[::-1, 2]) - inset


def ceilings(m):
    # techo alto: paño central entre dos ranuras, junquillo granate y focos en la curva
    z = float(roof_z(0.40)) - 0.012
    y0, y1 = -0.95, 7.45
    m.box((-0.405, y0, z), (0.405, y1, z + 0.02), "trim")
    for sg in (-1, 1):
        a, b = sorted((sg * 0.405, sg * 0.445))
        m.box((a, y0, z + 0.004), (b, y1, z + 0.02), "dark")
        x0, x1 = 0.855, 0.915
        q = [(sg * x0, float(roof_z(x0)) - 0.002), (sg * (x0 + 0.006), float(roof_z(x0)) - 0.024), (sg * (x1 - 0.006), float(roof_z(x1)) - 0.024), (sg * x1, float(roof_z(x1)) - 0.002)]
        V = [(x, y, w) for y in (y0, 7.2) for x, w in q]
        f = [(i, i + 1, 5 + i, 4 + i) for i in range(3)]
        m.add(V, f if sg < 0 else [t[::-1] for t in f], "wine")
        for y in np.arange(-0.55, 7.2, 0.735):
            for x in (0.64, 1.04):
                spot(m, sg * x, y, float(roof_z(x)) - 0.010, sg * float(roof_z(x + 0.02) - roof_z(x - 0.02)) / 0.04)
        for y in (0.4, 3.9):  # rejillas del aire
            m.box((sg * 0.50, y, float(roof_z(0.5)) - 0.030), (sg * 0.78, y + 0.42, float(roof_z(0.78)) + 0.01), "trim", 0.008)
            for i in range(9):
                m.box((sg * 0.53, y + 0.03 + i * 0.041, float(roof_z(0.5)) - 0.034), (sg * 0.75, y + 0.052 + i * 0.041, float(roof_z(0.5)) - 0.028), "dark")
    for y in np.arange(0.5, 7.4, 1.47):
        m.box((-0.405, y, z - 0.0015), (0.405, y + 0.006, z + 0.002), "seam")
    # techo bajo
    z = UP - SLAB
    for sg in (-1, 1):
        a, b = sorted((sg * 0.415, sg * 0.445))
        front = F1 + 1.0 if sg < 0 else F0
        m.box((a, R1 + 0.05, z - 0.002), (b, front - 0.1, z + 0.01), "dark")
        a, b = sorted((sg * 0.86, sg * 0.93))
        m.box((a, R1 + 0.02, z - 0.030), (b, front - 0.05, z + 0.01), "wine", 0.012)
        for y in np.arange(-0.60, front - 0.2, 0.735):
            for x in (0.62, 1.04):
                spot(m, sg * x, y, z - 0.001)
    for y in np.arange(0.3, 7.9, 1.47):
        m.box((-0.415, y, z - 0.0015), (0.415, y + 0.006, z + 0.002), "seam")
    for x, y in ((-0.62, 5.6), (-0.62, 6.35), (-0.2, 7.3), (-0.7, 7.3), (-0.85, -1.4), (-0.85, -1.95)):
        spot(m, x, y, z - 0.001 if y > R1 else 2.424)
    m.box((-0.18, 5.8, z - 0.02), (0.18, 6.3, z + 0.01), "trim", 0.01)


def walls(m):
    """Repisa de las ventanas, zócalo, juntas y pilares."""
    for z, y0, y1, gaps in ((1.345, -0.60, 3.22, ()), (3.335, -0.60, 7.55, ())):
        for sg in (-1, 1):
            ends = (y0, y1 if sg < 0 or z > 3 else F0 - 0.30)
            if z > 3 and sg > 0:
                ends = (y0, F0)
            m.box((sg * 1.150, ends[0], z - 0.030), (sg * 1.200, ends[1], z), "wine", 0.012)
            for y in np.arange(ends[0] + 0.2, ends[1], 1.225):  # juntas verticales del panel
                lo = LOW if z < 2 else UP
                m.box((sg * 1.193, y, lo + 0.12), (sg * 1.203, y + 0.006, z - 0.03), "seam")
    for z, y0, y1 in ((UP, -0.95, 7.4),):
        for sg in (-1, 1):
            m.box((sg * 1.165, y0, z), (sg * 1.205, y1 if sg < 0 else F0, z + 0.10), "dark", 0.01)
    for sg in (-1, 1):
        m.box((sg * 1.165, WELL, LOW), (sg * 1.205, 3.25, LOW + 0.10), "dark", 0.01)


def upper(m):
    ceiling = float(roof_z(0.40)) - 0.01
    rows = np.linspace(-0.55, 7.55, 12)
    for i, y in enumerate(rows):
        for sg in (-1, 1):
            if sg > 0 and 4.6 < y < 7.0:
                continue
            bench(m, sg, y, UP, pole=ceiling if i % 2 == 0 else None, stop=i % 4 == 0)
    # frente: repisa acolchada, baranda oscura y pantalla de próxima parada
    ledge(m, UP, UP + 0.77, 7.75, 0.20, "wine")
    bar = contour(UP + 0.92, 0.13, 7.80, n=22)
    m.tube(bar, 0.0125, "dark", 7)
    for i in (3, 8, 13, 18):
        m.tube([bar[i] - [0, 0, 0.16], bar[i]], 0.011, "gold", 7)
    slab(m, (-0.26, 7.62, 4.035), (0.26, 7.70, 4.165), "trim")
    m.add([(-0.20, 7.617, 4.058), (0.20, 7.617, 4.058), (0.20, 7.617, 4.142), (-0.20, 7.617, 4.142)], [(0, 1, 2, 3)], "screen_next@pantalla_siguiente")
    # hueco delantero: antepecho granate con pasamanos dorado, abierto por delante
    h = UP + 0.92
    slab(m, (0.385, F0 - 0.06, UP - SLAB), (0.425, F1 - 0.12, h), "wine")
    slab(m, (0.385, F0 - 0.06, UP - SLAB), (1.19, F0 - 0.02, h), "wine")
    for z in (UP + 0.30, UP + 0.62):  # juntas
        m.box((0.383, F0, z), (0.3855, F1 - 0.14, z + 0.006), "seam")
        m.box((0.40, F0 - 0.0625, z), (1.18, F0 - 0.0595, z + 0.006), "seam")
    rail = bend([(1.16, F0 - 0.04, h + 0.05), (0.405, F0 - 0.04, h + 0.05), (0.405, F1 - 0.10, h + 0.05), (0.405, F1 - 0.10, UP + 0.30)], 0.10, 5)
    m.tube(rail, 0.0175, "gold", 9)
    for x, y in ((0.80, F0 - 0.04), (0.405, 5.55), (0.405, 6.35)):
        m.tube([(x, y, h - 0.01), (x, y, h + 0.05)], 0.011, "gold", 7)
    # testero trasero: el volumen de la mecánica a la izquierda y el antepecho de la escalera
    slab(m, (-1.19, R1 - 0.75, UP), (0.02, R1, UP + 0.95), "wine", 0.02)
    m.box((-1.12, R1 - 0.73, UP + 0.95), (0.0, R1 - 0.02, float(roof_z(0.95)) + 0.02), "trim", 0.03)
    slab(m, (0.02, R1 - 0.045, UP - SLAB), (0.42, R1 - 0.005, UP + 0.95), "wine")
    m.box((-1.0, R1 - 0.001, UP + 0.47), (0.36, R1 + 0.0015, UP + 0.476), "seam")
    m.tube(bend([(0.03, R1 - 0.025, UP + 1.03), (0.42, R1 - 0.025, UP + 1.03), (0.42, R1 - 0.025, UP + 0.05)], 0.08, 5), 0.0175, "gold", 9)
    m.tube([(1.12, R1 + 0.03, UP + 1.0), (1.12, R1 + 0.03, UP + 1.75)], 0.0165, "gold", 8)


def lower(m):
    top = UP - SLAB
    ped = 0.16
    for y in (1.30, 2.12):
        for sg in (-1, 1):
            bench(m, sg, y, LOW + ped, pole=top if y < 2 else None, stop=y < 2)
    for sg in (-1, 1):
        bench(m, sg, -0.62, LOW + 0.43, leg=False)
        bench(m, sg, 0.55, LOW + 0.43, -1, pole=top, leg=False)
    for y in (2.95, 3.75):
        bench(m, 1, y, LOW, pole=top if y < 3 else None, stop=True)
    bench(m, -1, 5.08, LOW, pole=top)
    for sg in (-1, 1):  # tarimas y cajones de los pasos de rueda
        b = lambda x0, x1, y0, y1, z0, z1, mat, r=0.0: m.box((min(sg * x0, sg * x1), y0, z0), (max(sg * x0, sg * x1), y1, z1), mat, r)  # noqa: E731, B023
        b(0.30, 1.20, WELL, 2.45, LOW, LOW + ped, "floor")
        b(0.296, 0.32, WELL, 2.452, LOW + ped - 0.045, LOW + ped + 0.002, "yellow")
        b(0.30, 1.20, 2.448, 2.452, LOW + ped - 0.045, LOW + ped + 0.002, "yellow")
        b(0.30, 0.58, -WELL, WELL, LOW, LOW + 0.40, "wine", 0.012)
        b(0.30, 1.20, -0.15, 0.10, LOW + 0.40, LOW + 0.44, "floor")
        b(0.30, 1.20, -WELL - 0.3, WELL + 0.02, 1.10, 1.13, "wine", 0.01)
        b(0.555, 0.575, -WELL, WELL, LOW, 1.12, "wine")
    # paso de rueda delantero de la acera: cajón con repisa y barandilla
    y0, y1 = S.WHEELBASE - WELL, S.WHEELBASE + WELL
    m.box((-1.20, y0, LOW), (-0.655, y1, 1.13), "wine", 0.025)
    m.tube(bend([(-0.70, y0 + 0.08, 1.13), (-0.70, y0 + 0.08, 1.22), (-0.70, y1 - 0.08, 1.22), (-0.70, y1 - 0.08, 1.13)], 0.05, 4), 0.0145, "gold", 8)
    for z in (0.62, 0.90):
        m.box((-0.6545, y0 + 0.03, z), (-0.6525, y1 - 0.03, z + 0.006), "seam")
    # escaleras
    n = 9
    rise = (UP - LOW) / n
    steps(m, [((0.80, 5.02 + 0.205 * i), (0, 1), LOW + rise * (i + 1), 0.205, rise) for i in range(n - 1)], 0.74)
    side = [(4.90, LOW), (4.90, LOW + 0.60), (6.42, UP - SLAB), (6.88, UP - SLAB), (6.88, LOW)]
    k = len(side)
    m.add([(x, y, z) for x in (0.385, 0.42) for y, z in side], [tuple(range(k)), tuple(range(2 * k - 1, k - 1, -1))] + [((i + 1) % k, i, k + i, k + (i + 1) % k) for i in range(k)], "wine")
    for z in (0.80, 1.25, 1.70):
        m.box((0.383, max(4.93, 4.93 + (z - 0.935) * 1.10), z), (0.3855, 6.85, z + 0.006), "seam")
    m.tube(bend([(0.36, 4.86, LOW), (0.36, 4.86, 1.20), (0.36, 6.30, 2.32)], 0.18, 5), 0.0175, "gold", 9)
    m.tube(bend([(1.11, 4.86, LOW + 0.02), (1.11, 4.86, 1.25), (1.11, 5.20, 1.48), (1.11, 6.60, 3.02), (1.11, 6.95, 3.30)], 0.18, 5), 0.0175, "gold", 9)
    n2, k = 10, 6
    rise = (UP - LOW) / n2
    st = [((-0.22 + 0.185 * i, -2.05), (1, 0), LOW + rise * (i + 1), 0.185, rise) for i in range(k)]
    st += [((0.80, -1.78 + 0.20 * i), (0, 1), LOW + rise * (k + 1 + i), 0.20, rise) for i in range(3)]
    steps(m, st, 0.72)
    side = [(-0.32, LOW), (-0.32, LOW + 0.45), (0.44, 1.75), (0.44, LOW)]
    m.add([(x, y, z) for y in (-1.70, -1.665) for x, z in side], [(0, 1, 2, 3)[::-1], (4, 5, 6, 7)] + [(i, (i + 1) % 4, 4 + (i + 1) % 4, 4 + i)[::-1] for i in range(4)], "wine")
    m.tube(bend([(-0.34, -1.72, LOW), (-0.34, -1.72, 1.22), (0.44, -1.72, 2.16), (0.44, -1.10, 2.95), (0.44, -1.04, 3.40)], 0.14, 5), 0.0175, "gold", 9)
    m.tube(bend([(-0.28, -2.36, LOW), (-0.28, -2.36, 1.28), (0.80, -2.24, 2.25), (1.04, -1.75, 2.80), (1.04, -1.2, 3.35)], 0.16, 5), 0.0175, "gold", 9)
    # mamparo bajo tras los asientos de cola
    slab(m, (-1.19, -0.98, LOW), (-0.38, -0.94, 1.50), "wine")
    m.add([(x, -0.96, z) for x, z in ((-1.17, 1.50), (-0.40, 1.50), (-0.40, 2.05), (-1.17, 2.05))], [(0, 1, 2, 3)], "clear")
    m.tube([(-0.36, -0.96, LOW), (-0.36, -0.96, top)], 0.0165, "gold", 8, cap=False)
    m.box((0.40, -0.98, LOW), (1.19, -0.94, top), "wine", 0.01)
    # barras de las plataformas, con pulsador; en tres, lector de billetes
    for x, y, face in ((-0.42, 7.62, None), (-0.34, 4.62, (1, 0)), (-0.34, 3.28, None), (0.33, 4.62, None), (-0.98, -1.20, None), (-0.28, -2.30, None)):
        m.tube([(x, y, LOW), (x, y, top if y > R1 else 2.424)], 0.0175, "gold", 9, cap=False)
        m.lathe([(0, 0.040), (0.012, 0.038), (0.022, 0.019)], 12, "gold", (x, y, LOW), 2, 1)
        button(m, (x, y - 0.019, LOW + 1.16), (0, -1))
    reader(m, (-0.34, 4.62, LOW + 1.18), (-1, 0))
    reader(m, (-0.42, 7.62, LOW + 1.18), (-1, 0))
    reader(m, (-0.98, -1.20, LOW + 1.18), (0, -1))
    # zona de sillas de ruedas y carritos: respaldo y barandilla corrida
    slab(m, (-1.18, 2.52, LOW + 0.45), (-0.80, 2.60, LOW + 1.30), "grey", 0.03)
    m.tube(bend([(1.13, 4.05, 1.18), (1.09, 4.10, 1.18), (1.09, 4.72, 1.18), (1.13, 4.77, 1.18)], 0.03, 3), 0.0145, "gold", 8)
    # frente de la acera, bajo la luna
    ledge(m, LOW, 0.955, 7.93, 0.16, "dark", x1=0.02, n=30)
    m.tube(contour(1.06, 0.12, 8.06, n=20)[:10], 0.0125, "gold", 7)
    # pantalla de próxima parada, colgada en el pasillo
    slab(m, (-0.24, 4.74, 2.23), (0.24, 4.80, 2.385), "dark")
    m.add([(-0.20, 4.737, 2.262), (0.20, 4.737, 2.262), (0.20, 4.737, 2.346), (-0.20, 4.737, 2.346)], [(0, 1, 2, 3)], "screen_next@pantalla_siguiente")


def cab(m):
    """Puesto de conducción a la derecha: mamparas, salpicadero envolvente, volante, mandos y butaca."""
    fl = LOW + 0.18
    m.box((0.14, 6.90, LOW), (1.18, 8.30, fl), "floor")
    slab(m, (0.12, 6.86, LOW), (1.19, 6.90, 2.40), "wine")
    m.box((0.155, 6.899, fl), (1.18, 6.906, 2.39), "dark")
    # puerta del puesto: panel bajo y pantalla transparente con marco
    door = Mesh()
    slab(door, (0.115, 6.90, LOW), (0.15, 7.88, 1.28), "wine")
    door.box((0.149, 6.92, fl), (0.153, 7.86, 1.26), "dark")
    door.add([(0.132, y, z) for y, z in ((6.92, 1.28), (7.86, 1.28), (7.86, 2.20), (7.70, 2.34), (6.92, 2.34))], [(0, 1, 2, 3, 4)], "clear")
    door.tube(bend([(0.132, 6.92, 1.28), (0.132, 7.87, 1.28), (0.132, 7.87, 2.22), (0.132, 7.70, 2.36), (0.132, 6.92, 2.36)], 0.06, 4), 0.011, "dark", 6)
    door.box((0.150, 7.74, 1.12), (0.172, 7.84, 1.16), "metal", 0.004)
    loose(m, door, "puerta_cabina")
    # salpicadero: perfil por secciones a lo ancho, pegado a la luna
    xs = np.r_[0.05, np.linspace(0.16, 1.12, 13)]
    front = [float(S.base(*S.front(np.array([x]), np.array([1.05]))[0])[1]) - 0.085 for x in xs]
    rows = []
    for x, yf in zip(xs, front):
        w = np.exp(-(((x - 0.62) / 0.24) ** 4))  # la visera del cuadro sube delante del volante
        side = np.clip((x - 0.90) / 0.2, 0, 1) ** 2 * 0.30  # y por la derecha se acerca a la ventanilla
        lip = 7.84 - side
        rows.append([(x, lip + 0.10, fl), (x, lip + 0.02, 0.86), (x, lip - 0.015, 0.93), (x, lip, 0.975), (x, lip + 0.07 + 0.05 * w, 1.02 + 0.115 * w), (x, lip + 0.085 + 0.05 * w, 1.045 + 0.125 * w), (x, max(yf - 0.10, lip + 0.22), 1.045 + 0.055 * w), (x, yf, 0.99)])
    k = len(rows[0])
    V = [p for r in rows for p in r]
    m.add(V, [(i * k + j, (i + 1) * k + j, (i + 1) * k + j + 1, i * k + j + 1) for i in range(len(rows) - 1) for j in range(k - 1)], "dash")
    m.add(rows[0], [tuple(range(k)), tuple(range(k))[::-1]], "dash")
    # cuadro: dos relojes y pantalla central
    c0, c1 = np.array([0.62, 7.853, 0.992]), np.array([0.62, 7.950, 1.128])
    up = (c1 - c0) / np.linalg.norm(c1 - c0)
    nrm = np.cross((1, 0, 0), up)
    mid = (c0 + c1) / 2 + nrm * 0.004
    quad = lambda o, u, v, a, b, mat: m.add([o - u * a - v * b, o + u * a - v * b, o + u * a + v * b, o - u * a + v * b], [(0, 1, 2, 3)], mat)  # noqa: E731
    X = np.array([1.0, 0, 0])
    quad(mid, X, up, 0.165, 0.0825, "screen_dials@pantalla_reloj")
    frame = [mid + X * a + up * b + nrm * 0.004 for a, b in ((-0.17, -0.086), (0.17, -0.086), (0.17, 0.086), (-0.17, 0.086), (-0.17, -0.086))]
    m.tube(frame, 0.005, "dark", 5)
    # teclas a los lados del cuadro y mandos de puertas en colores
    for sg in (-1, 1):
        for i in range(5):
            for j in range(2):
                p = np.array([0.62 + sg * (0.225 + 0.036 * i), 7.872 + 0.032 * j - max(0, sg * (0.225 + 0.036 * i) - 0.28) * 0.35, 1.004 + 0.022 * j])
                mat = "button" if (sg, i, j) == (-1, 4, 1) else "grey"
                m.box(p - [0.014, 0.011, 0.004], p + [0.014, 0.011, 0.013], mat, 0.003)
    for i, mat in enumerate(("green", "button", "green", "button", "yellow")):
        m.lathe([(0, 0.013), (0.012, 0.012), (0.014, 0.0)], 10, mat, (0.225 + 0.042 * i, 7.93, 1.032), 2, 1)
    # pantalla del equipo de a bordo y emisora
    stand = np.array([0.205, 8.02, 1.045])
    m.tube([stand, stand + [0, 0, 0.06]], 0.012, "dark", 7)
    v = np.array([0.0, 0.30, 0.954])
    nn = np.array([0.0, -0.954, 0.30])
    c = stand + [0, 0, 0.165]
    q = Mesh()
    q.rbox((-0.165, -0.114, -0.014), (0.165, 0.114, 0.014), "dark", 0.008)
    m.add([c + X * a + v * b + nn * d for a, b, d in q.v], q.f, q.m)
    quad(c + nn * 0.0150, X, v, 0.150, 0.100, "screen_radio@pantalla_equipo")
    # volante, con dos radios anchos, y columna
    tl, c, wheel = TILT, WHEEL, Mesh()
    e1, e2 = np.array([1.0, 0, 0]), np.array([0, np.cos(tl), np.sin(tl)])
    ax = np.cross(e1, e2)
    a = np.linspace(0, 2 * np.pi, 33)
    wheel.tube([c + 0.222 * (np.cos(t) * e1 + np.sin(t) * e2) for t in a], 0.0155, "dark", 9, cap=False)
    hub = Mesh()
    hub.rbox((-0.075, -0.060, -0.045), (0.075, 0.060, 0.006), "dash", 0.018)
    wheel.add([c + e1 * p + e2 * q_ + ax * (r - 0.012) for p, q_, r in hub.v], hub.f, hub.m)
    for sg, dy in ((-1, 0.0), (1, 0.0), (0, -1.0)):
        d = np.array([sg, dy])
        s = Mesh()
        s.rbox((0.05, -0.022, -0.008), (0.215, 0.022, 0.004), "grey", 0.005)
        wheel.add([c + e1 * (p * d[0] - q_ * d[1]) + e2 * (p * d[1] + q_ * d[0]) + ax * (r - 0.010) for p, q_, r in s.v], s.f, s.m)
    loose(m, wheel, "volante")
    m.tube([c - ax * 0.03, c + np.array([0, 0.16, -0.20]), (0.62, 7.98, fl)], 0.042, "dark", 10)
    for sg in (-1, 1):  # palancas de luces y limpiaparabrisas
        m.tube([c - ax * 0.075, c - ax * 0.070 + e1 * sg * 0.17 + e2 * 0.03], 0.008, "dark", 6)
        m.tube([c - ax * 0.070 + e1 * sg * 0.15 + e2 * 0.026, c - ax * 0.070 + e1 * sg * 0.195 + e2 * 0.034], 0.0115, "grey", 7)
    # pedales
    for x, w, name in ((0.70, 0.035, "acelerador"), (0.56, 0.045, "freno")):
        q = Mesh()
        q.rbox((-w, -0.06, -0.008), (w, 0.10, 0.008), f"grey@{name}", 0.004)
        m.add([np.array([x, 7.94, fl + 0.10]) + [p, r * 0.75 - t * 0.66, r * 0.66 + t * 0.75] for p, r, t in q.v], q.f, q.m)
    # consola derecha: selector de marcha y freno de estacionamiento
    slab(m, (0.98, 6.95, fl), (1.185, 7.62, 1.02), "dash", 0.025)
    for i, mat in enumerate(("button", "grey", "grey", "green")):
        slab(m, (1.035, 7.36 - i * 0.055, 1.015), (1.095, 7.40 - i * 0.055, 1.032), mat, 0.004)
    m.tube([(1.07, 7.52, 1.01), (1.07, 7.54, 1.09)], 0.009, "metal", 7)
    m.lathe([(-0.02, 0.0), (-0.014, 0.016), (0.006, 0.020), (0.022, 0.0)], 10, "yellow", (1.07, 7.545, 1.10), 2, 1)
    # butaca con cabecero, reposabrazos, base neumática y cinturón
    x, y = 0.62, 7.29
    m.box((x - 0.17, y - 0.20, fl), (x + 0.17, y + 0.20, fl + 0.05), "dark", 0.01)
    for i in range(5):  # fuelle
        w = 0.15 - 0.012 * (i % 2)
        m.box((x - w, y - w, fl + 0.05 + 0.045 * i), (x + w, y + w, fl + 0.095 + 0.045 * i), "dark", 0.012)
    q = Mesh()
    pad(q, 0.245, 0.47, 0.115, 0.05, "cloth", 0.004, 0.02)
    place(q, m, (x, y - 0.21, fl + 0.29), tilt=4)
    m.box((x - 0.235, y - 0.21, fl + 0.265), (x + 0.235, y + 0.22, fl + 0.31), "dark", 0.012)
    for w, d, h, z, off in ((0.235, 0.58, 0.10, 0.40, 0.0), (0.135, 0.19, 0.085, 1.01, -0.085)):
        q = Mesh()
        pad(q, w, d, h, 0.045, "cloth", 0.006, 0.018)
        v = np.array(q.v)
        m.add(np.c_[x + v[:, 0], y - 0.27 + off + v[:, 2] - v[:, 1] * 0.13, fl + z + v[:, 1]], [t[::-1] for t in q.f], q.m)
        m.add([(x + sx * w * 0.97, y - 0.272 + off - zz * 0.13 + dy, fl + z + zz) for dy in (-0.045, 0.004) for sx in (-1, 1) for zz in (0.015, d - 0.01)], [(0, 1, 3, 2), (0, 4, 5, 1), (2, 3, 7, 6), (1, 5, 7, 3), (0, 2, 6, 4)], "dark")
    for sg in (-1, 1):
        m.box((x + sg * 0.262 - 0.025, y - 0.24, fl + 0.60), (x + sg * 0.262 + 0.025, y + 0.10, fl + 0.645), "dark", 0.015)
    m.tube([(x + 0.245, y - 0.30, fl + 0.92), (x + 0.250, y - 0.15, fl + 0.36)], 0.010, "button", 4)
    # visera, luz y espejo del salón
    slab(m, (0.24, 8.02, 2.13), (1.02, 8.05, 2.36), "dark", 0.01)
    m.box((0.18, 7.0, 2.36), (1.18, 8.2, 2.41), "dark")
    spot(m, 0.62, 7.4, 2.359)
    slab(m, (0.05, 8.12, 2.12), (0.23, 8.145, 2.27), "metal", 0.01)


def build(regions):
    """Malla completa y, para las caras del revestimiento (las últimas), sus normales por vértice."""
    m = Mesh()
    deck(m, LOW, "floor", -2.42, 8.20)
    for z, mat, up in ((UP, "floor", True), (UP - SLAB, "trim", False)):
        deck(m, z, mat, R1, F0, up=up)
        deck(m, z, mat, F0, F1, x1=0.42, up=up)
        deck(m, z, mat, F1, 8.33, up=up)
    deck(m, 2.425, "trim", -2.50, R1, x1=-0.42, up=False)
    m.box((0.40, F0, UP - SLAB), (0.42, F1, UP), "trim")
    m.box((-1.15, R1 - 0.02, UP - SLAB), (1.18, R1, UP), "trim")
    ceilings(m)
    walls(m)
    upper(m)
    lower(m)
    cab(m)
    v, n, f, mats = lining_mesh(regions, True)
    for i, q in enumerate(f):  # el puesto va en gris oscuro
        c = np.mean([v[j] for j in q], axis=0)
        if mats[i] == "wine" and c[1] > 6.9 and c[0] > 0.1 and c[2] < 1.6:
            mats[i] = "dash"
    first = len(m.v)
    m.add(v, f, mats)
    return m, first, np.array(n)
