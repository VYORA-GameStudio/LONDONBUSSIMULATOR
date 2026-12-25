"""Interior provisional: pisos, escaleras, asientos, puesto y luces para que no se vea hueco.

El interior definitivo (fases D y E) sustituirá solo la colección «interior_provisional».
"""
import numpy as np

import surface as S
from meshes import Mesh, bend
from shell import lining_mesh

LOW, UP = 0.335, 2.515  # suelos; 0,335 es el escalón oficial de la puerta 3
SLAB = 0.105
WELL = 0.66  # semilongitud del paso de rueda


def deck(m, z, mat, y0, y1, x0=-9, x1=9, up=True, inset=0.07):
    """Losa horizontal recortada por la planta de la carrocería y por los pasos de rueda."""
    cuts = [c for a in (0.0, S.WHEELBASE) for c in (a - WELL, a - WELL + 1e-4, a + WELL, a + WELL + 1e-4) if z < 1 and y0 < c < y1]
    ys = np.unique(np.r_[np.linspace(y0, y1, 3 if y1 < 6.9 and y0 > -0.9 else 10), cuts])
    v = float(S.v_of_z(z))
    s = np.linspace(S.S_REAR_C, S.S_FRONT_C, 900)
    P = S.base(s, np.full_like(s, v))
    half = np.interp(ys, P[:, 1], P[:, 0]) - inset
    for a, w in ((0.0, 0.57), (S.WHEELBASE, 0.67)):
        if z < 1:
            half[(ys > a - WELL) & (ys < a + WELL)] = w
    V, f = [], []
    for y, h in zip(ys, half):
        V += [(max(x0, -h), y, z), (min(x1, h), y, z)]
    for i in range(len(ys) - 1):
        q = (2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2)
        f.append(q if up else q[::-1])
    m.add(V, f, mat)


def seat(m, x, y, z, back=1, driver=False):
    """Asiento mirando a +y (back=1) o a -y."""
    w = 0.215
    m.box((x - w, y - 0.20, z + 0.36), (x + w, y + 0.22, z + 0.46), "seat")
    b0, b1 = sorted((y - back * 0.20, y - back * 0.285))
    m.rbox((x - w, b0, z + 0.42), (x + w, b1, z + (1.18 if driver else 0.98)), "seat", 0.035)


def stairs(m, steps, w, side="wine"):
    """`steps`: [(centro, dirección de avance, z, huella, contrahuella)] como cajas macizas."""
    for c, d, z, run, rise in steps:
        hx, hy = (run / 2, w / 2) if abs(d[0]) > 0.5 else (w / 2, run / 2)
        lo, hi = (c[0] - hx, c[1] - hy, z - rise - 0.06), (c[0] + hx, c[1] + hy, z)
        m.box(lo, (hi[0], hi[1], z - 0.012), side)
        m.box((lo[0], lo[1], z - 0.012), hi, "floor")


def build(B, regions, detail=True):
    m = Mesh()
    C = "interior_provisional"
    deck(m, LOW, "floor", -2.42, 8.20)
    # techo bajo y suelo alto, con los huecos de las dos escaleras
    F0, F1, R1 = 5.05, 6.95, -1.02
    for z, mat, up in ((UP, "floor", True), (UP - SLAB, "trim", False)):
        deck(m, z, mat, R1, F0, up=up)
        deck(m, z, mat, F0, F1, x1=0.42, up=up)
        deck(m, z, mat, F1, 8.33, up=up)
    deck(m, 2.425, "trim", -2.50, R1, x1=-0.42, up=False)
    deck(m, 4.300, "trim", -1.6, 7.6, inset=0.40, up=False)
    m.box((0.40, F0, UP - SLAB), (0.42, F1, UP), "trim")
    m.box((-1.15, R1 - 0.02, UP - SLAB), (1.18, R1, UP), "trim")
    # escalera delantera: sube hacia delante pegada al lado del conductor
    n = 9
    rise = (UP - LOW) / n
    stairs(m, [((0.80, 5.02 + 0.205 * i), (0, 1), LOW + rise * (i + 1), 0.205, rise) for i in range(n - 1)], 0.72)
    m.add([(0.42, 4.90, LOW), (0.42, 6.75, 2.30), (0.42, 6.95, 2.30), (0.42, 6.95, LOW)], [(0, 1, 2, 3), (3, 2, 1, 0)], "wine")
    # escalera trasera: cruza de la acera al conductor y gira hacia delante
    n2, k = 10, 6
    rise = (UP - LOW) / n2
    st = [((-0.22 + 0.185 * i, -2.05), (1, 0), LOW + rise * (i + 1), 0.185, rise) for i in range(k)]
    st += [((0.80, -1.78 + 0.20 * i), (0, 1), LOW + rise * (k + 1 + i), 0.20, rise) for i in range(3)]
    stairs(m, st, 0.70)
    m.add([(-0.32, -1.68, LOW), (0.44, -1.68, 1.45), (0.44, -1.10, 2.40), (0.44, -1.10, LOW)], [(0, 1, 2, 3), (3, 2, 1, 0)], "wine")
    m.box((-1.10, R1 - 0.05, UP), (0.40, R1, UP + 0.95), "wine")
    # asientos: 40 arriba y 22 abajo, como el contrato
    if detail:
        cols = (-0.98, -0.53, 0.53, 0.98)
        up_rows = [(y, cols if not 4.6 < y < 7.0 else cols[:2]) for y in np.linspace(-0.55, 7.55, 12)]
        spots = [(x, y) for y, c in up_rows for x in c]
        for x, y in spots[:40]:
            seat(m, x, y, UP)
        ped = 0.16  # tarima de los asientos bajos
        low = [(x, y, 1) for y in (1.30, 2.12) for x in cols] + [(x, -0.62, 1) for x in cols] + [(x, 0.55, -1) for x in cols]
        low += [(0.98, 2.95, 1), (0.53, 2.95, 1), (0.98, 3.75, 1), (0.53, 3.75, 1), (-0.98, 5.08, 1), (-0.53, 5.08, 1)]
        for x, y, b in low[:22]:
            seat(m, x, y, LOW + (0.79 - 0.36 if abs(y) < 0.7 else ped if y < 2.5 else 0), b)
        for sg in (-1, 1):  # tarimas y cajones de los pasos de rueda
            b = lambda x0, x1, y0, y1, z0, z1, mat: m.box((min(sg * x0, sg * x1), y0, z0), (max(sg * x0, sg * x1), y1, z1), mat)
            b(0.30, 1.18, WELL, 2.45, LOW, LOW + ped, "floor")
            b(0.30, 0.55, -WELL, WELL, LOW, LOW + 0.38, "floor")
            b(0.30, 1.20, -WELL - 0.02, WELL + 0.02, 1.115, 1.13, "wine")
            b(0.555, 0.575, -WELL, WELL, LOW, 1.12, "wine")
            b(0.655, 0.675, S.WHEELBASE - WELL, S.WHEELBASE + WELL, LOW, 1.12, "wine")
            b(0.66, 1.20, S.WHEELBASE - WELL, S.WHEELBASE + WELL, 1.115, 1.13, "wine")
    # puesto de conducción, a la derecha
    seat(m, 0.62, 7.22, LOW + 0.18, 1, True)
    m.box((0.36, 6.95, LOW), (0.88, 7.45, LOW + 0.5), "dark")
    m.box((0.14, 6.86, LOW), (1.18, 6.90, 2.40), "wine")
    m.box((0.12, 6.90, LOW), (0.15, 7.85, 1.30), "dark")
    dash = [(7.72, 0.98), (7.84, 1.13), (8.02, 1.17), (8.20, 1.12), (8.32, 0.98)]
    V = [(x, y, z) for x in (0.02, 1.04) for y, z in [(7.72, LOW), *dash]]
    q = len(dash) + 1
    m.add(V, [(i, i + 1, q + i + 1, q + i) for i in range(q - 1)] + [tuple(range(q)), tuple(range(2 * q - 1, q - 1, -1))], "dark")
    a = np.linspace(0, 2 * np.pi, 21 if detail else 11)
    c, tl = np.array([0.62, 7.66, 1.20]), 0.45
    ring = [c + 0.225 * np.array([np.cos(t), np.sin(t) * np.cos(tl), np.sin(t) * np.sin(tl)]) for t in a]
    m.tube(ring, 0.014, "dark", 6 if detail else 4, cap=False)
    m.tube([c + (-0.22, 0, 0), c + (0.22, 0, 0)], 0.012, "dark", 4)
    m.tube([c, (0.62, 7.86, 0.98)], 0.03, "dark", 6)
    # barras
    if detail:
        for x, y in ((-0.55, 7.95), (-1.02, 6.70), (-0.35, 4.62), (-0.35, 3.30), (0.30, 4.55), (-0.32, 0.95), (0.32, 0.95), (-0.32, -0.92), (0.32, -0.92), (-0.98, -1.20)):
            m.tube([(x, y, LOW), (x, y, 2.41)], 0.0165, "pole", 7, cap=False)
        m.tube([(-0.28, -2.22, LOW), (-0.28, -2.22, 2.42)], 0.0165, "pole", 7, cap=False)
        rail = bend([(-0.28, -2.22, 1.25), (0.05, -2.28, 1.28), (0.80, -2.18, 2.25), (1.02, -1.75, 2.75)], 0.15, 3)
        m.tube(rail, 0.018, "pole", 7)
        m.tube(bend([(1.10, 4.95, 1.22), (1.12, 5.25, 1.45), (1.12, 6.55, 2.95), (1.10, 6.95, 3.10)], 0.15, 3), 0.018, "pole", 7)
        m.tube([(-1.02, 7.98, 2.92 + 0.42), (0, 8.20, 2.92 + 0.42), (1.02, 7.98, 2.92 + 0.42)], 0.015, "pole", 6)
        for x in (-0.36, 0.36):
            m.tube([(x, -0.8, 2.33), (x, 4.9, 2.33)], 0.0145, "pole", 6, cap=False)
    k = Mesh()
    for x in (-0.62, 0.62):
        k.add([(x - 0.045, y, 2.403) for y in (-0.9, 4.95)] + [(x + 0.045, y, 2.403) for y in (4.95, -0.9)], [(0, 1, 2, 3)], "light_saloon")
        k.add([(x - 0.045, y, 4.293) for y in (-1.2, 7.3)] + [(x + 0.045, y, 4.293) for y in (7.3, -1.2)], [(0, 1, 2, 3)], "light_saloon")
    k.add([(-0.85, -2.0, 2.418), (-0.85, -1.2, 2.418), (-0.75, -1.2, 2.418), (-0.75, -2.0, 2.418)], [(0, 1, 2, 3)], "light_saloon")
    B.object("interior_saloon", m.v, m.f, m.m, C, smooth=30)
    B.object("light_saloon", k.v, k.f, k.m, C)
    # cara interior de la carrocería, con los mismos huecos que los cristales
    v, nn, f, mats = lining_mesh(regions, detail)
    B.object("interior_lining", v, f, mats, C, n=nn)
