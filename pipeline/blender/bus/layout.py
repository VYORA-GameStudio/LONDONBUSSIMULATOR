"""Reparto del exterior: qué zona va en cada sitio. Cotas en metros, estimadas salvo aviso."""
import numpy as np

import surface as S
from regions import H, OTOP, SILL, TOP, USILL, UTOP, Region, arch_outline, chart, circle, line, rect, rounded, spline
from regions import front as F
from regions import near as N
from regions import off as O
from regions import rear as B

SM = lambda t: np.clip(t, 0, 1) ** 2 * (3 - 2 * np.clip(t, 0, 1))


def lower_screen(P, s, v):
    """La luna baja se mete bajo la visera roja y muere en los montantes."""
    return -0.006 - 0.066 * SM((P[..., 2] - 1.0) / 1.36) * SM((P[..., 1] - 8.20) / 0.30)


def upper_screen(P, s, v):
    return -0.005 - 0.045 * SM((P[..., 1] - 7.75) / 0.45) * (0.55 + 0.45 * SM((3.84 - P[..., 2]) / 0.5))


def recess(P):
    """Cuánto se hunden las lunas delanteras respecto a la chapa; la cara interior las sigue."""
    z = P[..., 2]
    a = -lower_screen(P, None, None) * SM((z - 0.85) / 0.1) * SM((2.62 - z) / 0.12)
    b = -upper_screen(P, None, None) * SM((z - 3.05) / 0.12) * SM((4.10 - z) / 0.1)
    return np.maximum(a, b)


def arch(yc):
    def f(P, s, v):
        y, z = P[..., 1] - yc, P[..., 2]
        d = 0.655 - np.hypot(y, z - 0.545)
        return (S.HALF - S.W) * SM(d / 0.030)

    return f


def side_windows(R, view, y0, y1, z0, z1, pillars, obj="glass", w=0.045, r=0.045, up=False):
    """Vidrios transparentes entre pilares negros."""
    ed = [y0, *[q for p in sorted(pillars) for q in (p - w, p + w)], y1]
    for i in range(0, len(ed), 2):
        if ed[i + 1] - ed[i] > 0.08:
            R(chart(view, rect(ed[i], z0, ed[i + 1], z1, r)), "glass", obj=obj, off=-0.004)


def build(detail=1):
    out = []

    def R(poly, mat, **k):
        out.append(Region(k.pop("name", f"r{len(out)}"), np.asarray(poly), mat, **k))

    seam = lambda view, pts, w=0.007: R(line(view, pts, w), "rubber", off=-0.006) if detail else None

    # ---- techo claro entre los largueros
    R(np.array([(S.Y0 - a, v) if side == 0 else (S.S2 + a - S.YR, v) for side, a, v in [(0, 6.93, 4.62), (0, -0.90, 4.62), (0, -0.90, 6), (0, 6.93, 6)]]), "roof", name="roof_near")
    R(np.array([(S.S2 + a - S.YR, v) for a, v in [(-0.90, 4.62), (6.93, 4.62), (6.93, 6), (-0.90, 6)]]), "roof", name="roof_off")

    # ---- acera: ventanas bajas, altas y puertas
    R(chart(N, rect(4.60, SILL, 6.64, TOP)), "black", off=-0.004)
    R(chart(N, rect(-1.09, SILL, 3.30, TOP)), "black", off=-0.004)
    side_windows(R, N, 5.42, 6.53, 1.395, 2.02, [])
    R(chart(N, rect(5.52, 2.075, 6.40, 2.315)), "blind_side", obj="blind_side", off=-0.004)
    side_windows(R, N, 4.70, 5.32, 1.395, 2.32, [])
    side_windows(R, N, -0.60, 3.24, 1.395, 2.32, [2.13, 0.84])
    arcend = [(-0.76, UTOP), (-0.95, 3.965), (-1.09, 3.90), (-1.185, 3.78), (-1.245, 3.62), (-1.275, 3.45), (-1.28, USILL)]
    R(chart(N, np.vstack([[(7.72, USILL), (7.62, UTOP)], spline(arcend, 0.07)])), "black", off=-0.005)
    side_windows(R, N, -0.64, 6.93, 3.375, 3.925, [5.87, 4.60, 3.25, 2.13, 0.85])
    q = [(-0.88, 3.925), (-1.02, 3.885), (-1.11, 3.80), (-1.17, 3.66), (-1.20, 3.50), (-1.205, 3.375)]
    R(chart(N, np.vstack([[(-0.88, 3.375)], spline(q, 0.08)])), "glass", obj="glass", off=-0.005)

    # ---- conductor: banda diagonal de la escalera, ventanas bajas y altas
    R(chart(O, rect(-0.72, SILL, 4.70, OTOP)), "black", off=-0.004)
    lo = [(4.55, SILL), (4.82, SILL), (5.02, 1.36), (5.17, 1.44), (5.31, 1.57), (5.88, 2.22), (6.60, 3.04), (6.72, 3.17), (6.84, 3.265), (6.99, 3.303), (7.12, USILL)]
    hi = [(6.86, UTOP), (6.70, 3.972), (6.52, 3.92), (6.36, 3.81), (5.90, 3.285), (5.18, 2.465), (5.04, 2.32), (4.88, 2.225), (4.66, OTOP)]
    R(chart(O, np.vstack([spline(lo, 0.14), [(7.62, USILL), (7.62, UTOP)], spline(hi, 0.14), [(4.55, OTOP)]])), "black", off=-0.004)
    side_windows(R, O, -0.65, 4.70, 1.395, 2.135, [0.95, 2.17, 3.32])
    # vidrios de la escalera: tres paños entre los travesaños del piso y la cintura alta
    def slant(z, z0, y0, k=1.139):
        return y0 + (z - z0) / k

    low = lambda z: slant(z, 1.57, 5.31) - 0.075
    top = lambda z: slant(z, 2.465, 5.18) + 0.075
    R(chart(O, rounded([(4.82, 1.395), (5.12, 1.42), (low(2.39), 2.39), (4.98, 2.39), (4.82, 2.17)], [0.04, 0.12, 0.04, 0.10, 0.08])), "glass", obj="glass", off=-0.004)
    R(chart(O, rounded([(top(2.45) + 0.02, 2.45), (low(2.45), 2.45), (low(3.27), 3.27), (top(3.27), 3.27)], 0.04)), "glass", obj="glass", off=-0.004)
    R(chart(O, rounded([(top(3.345), 3.345), (7.07, 3.375), (7.07, 3.925), (6.62, 3.925)], [0.04, 0.04, 0.04, 0.16])), "glass", obj="glass", off=-0.004)
    # ventanas altas, inclinadas en el extremo delantero y continuas con la trasera
    R(chart(O, [(-1.2, USILL), (4.88, USILL), (5.47, UTOP), (-1.2, UTOP)]), "black", off=-0.005)
    side_windows(R, O, -0.53, 4.80, 3.375, 3.925, [1.03, 2.27, 3.40])
    R(chart(O, rounded([(4.90, 3.40), (5.35, 3.925), (4.90, 3.925)], 0.03)), "glass", obj="glass", off=-0.005)

    # ---- frente: luna alta envolvente, rótulo y luna baja asimétrica
    band = lambda z0, z1, y=7.60: np.vstack([O(np.full(1, y), np.full(1, z0)), F(np.linspace(1.18, -1.18, 40), np.full(40, z0)), N(np.full(1, y), np.full(1, z0)), N(np.full(1, y), np.full(1, z1)), F(np.linspace(-1.10, 1.10, 40), np.full(40, z1)), O(np.full(1, y), np.full(1, z1))])
    R(band(USILL, UTOP), "black", disp=upper_screen)
    a0, a1 = 3.385, 3.935
    cx = np.linspace(0.985, -0.985, 24)
    R(np.vstack([F(cx, np.full(24, a0)), F(cx[::-1] * 0.955, np.full(24, a1))]), "glass", obj="glass", disp=upper_screen)
    for view, sg in ((O, 1), (N, -1)):
        t = np.linspace(0, 1, 12)
        lower = np.vstack([F(sg * np.linspace(1.065, 1.16, 5), np.full(5, a0)), view(np.linspace(8.02, 7.76, 5), np.full(5, a0))])
        upper = np.vstack([view(np.linspace(7.66, 7.86, 5), np.full(5, a1)), F(sg * np.linspace(1.10, 1.015, 5), np.full(5, a1))])
        R(np.vstack([lower, upper]), "glass", obj="glass", disp=upper_screen)
        R(chart(view, rounded([(7.09 + 0.09 * (sg > 0), 3.375), (7.67, 3.375), (7.575, 3.925), (7.09 + 0.09 * (sg > 0), 3.925)], 0.03)), "glass", obj="glass", disp=upper_screen)
    # borde rojo/negro: baja en curva del lado del conductor a la acera
    s0, s1 = float(O(np.array([7.98]), 1.3)[0, 0]), float(N(np.array([7.985]), 0.4)[0, 0])
    red = spline([(s0 - 0.35, SILL), (s0, SILL - 0.004), *F(np.array([1.11, 0.52, 0.0, -0.53, -0.98]), np.array([1.262, 1.030, 0.845, 0.646, 0.487])), (s1, 0.352), (s1 + 0.3, 0.33)], 0.10)
    red = red[(red[:, 0] >= s0) & (red[:, 0] <= s1)]
    R(np.vstack([[(s0, SILL)], red, [(s1, 0.33), (s1, TOP), (s0, TOP)]]), "black", disp=lower_screen, name="lower_black")
    # ventanilla del conductor: cuña negra que apunta hacia atrás
    R(chart(O, rounded([(6.23, SILL), (8.00, SILL), (8.00, TOP), (7.16, TOP)], [0.03, 0, 0, 0.13])), "black", off=-0.004)
    R(chart(O, rect(7.24, 1.575, 7.90, 2.20, 0.03)), "glass", obj="glass", off=-0.004)
    R(chart(O, rect(7.24, 1.395, 7.90, 1.535, 0.02)), "glass", obj="glass", off=-0.004)
    R(chart(O, rounded([(7.24, 2.235), (7.90, 2.235), (7.90, 2.335), (7.27, 2.335)], 0.02)), "glass", obj="glass", off=-0.004)
    R(chart(O, rect(7.555, 1.575, 7.585, 2.20)), "rubber", off=0.004)
    # paño transparente bajo: sigue la curva y se aplana hacia la acera
    i0, i1 = float(O(np.array([8.08]), 1.4)[0, 0]), float(N(np.array([8.08]), 1.2)[0, 0])
    edge = F(np.array([1.10, 0.95, 0.70, 0.45, 0.30]), np.array([1.335, 1.262, 1.155, 1.058, 1.005]))
    pts = np.vstack([[(i0, 1.45)], [(i0 + 0.04, 1.385)], edge, F(np.array([0.17, 0.0]), np.array([0.972, 0.966])), F(np.linspace(-0.2, -1.1, 8), np.full(8, 0.966)), [(i1 - 0.03, 0.97), (i1, 1.0)], [(i1, 2.27), (i1 - 0.04, 2.31)], F(np.linspace(-1.12, 1.12, 20), np.full(20, 2.31)), [(i0 + 0.04, 2.31), (i0, 2.27)]])
    R(pts, "glass", obj="glass", disp=lower_screen, name="windscreen")
    seam(F, [(0.27, 0.935), (0.0, 0.930), (-0.6, 0.930), (-1.19, 0.930)], 0.006)
    R(chart(F, rect(-0.985, 2.505, 0.985, 2.990, 0.055)), "black", off=-0.012, wall="rubber")
    R(chart(F, rect(-0.90, 2.565, 0.90, 2.935)), "blind_front", obj="blind_front", off=-0.012)
    seam(F, [(0.525, 0.30), (0.525, 1.022)], 0.008)
    seam(F, [(-0.525, 0.30), (-0.525, 0.925)], 0.008)
    R(chart(F, rounded([(-0.36, 0.395), (0.36, 0.395), (0.325, 0.565), (-0.325, 0.565)], 0.02)), "red", off=-0.010)
    R(chart(F, rect(-0.26, 0.425, 0.26, 0.535)), "plate_front", obj="plates", off=-0.004)

    # ---- trasera: puerta en la esquina y cristal que sube con la escalera
    lowb = [(-0.93, 0.352), (-0.80, 0.372), (-0.65, 0.418), (-0.52, 0.492), (-0.42, 0.585), (-0.345, 0.70), (0.25, 1.645), (0.62, 2.245), (0.86, 2.60)]
    upb = [(0.93, 3.685), (0.70, 3.505), (0.33, 3.225), (-0.10, 2.905), (-0.42, 2.675), (-0.60, 2.545), (-0.75, 2.450), (-0.87, 2.405), (-0.985, TOP)]
    cl, cu = chart(B, np.vstack([spline(lowb, 0.09), [(0.90, 2.655)]]))[:-1], chart(B, spline(upb, 0.09))
    cu = cu[: np.argmin(np.abs(cu[:, 0] - B(np.array([-0.985]), TOP)[0, 0])) + 1]
    cl = cl[: np.argmax(cl[:, 0]) + 1]
    w = O(np.array([-2.02, -1.72, -1.45]), np.array([3.17, 3.275, 3.305]))
    t = O(np.array([-1.35, -1.72, -2.0]), np.array([3.980, 3.945, 3.865]))
    mid = spline(np.vstack([cl[-3:], w, [(S.S2 + 0.12, S.v_of_z(H(USILL)))]]), 0.09)[4:]
    upm = spline(np.vstack([[(S.S2 + 0.12, S.v_of_z(H(UTOP)))], t, cu[:3]]), 0.09)
    k = int(np.argmin(np.abs(upm - cu[0]).sum(1)))
    R(np.vstack([[(S.S1 + S.LR - 1.12, 0.352)], cl[:-2], mid, upm[:k], cu, [(S.S1 + S.LR - 1.12, float(H(TOP)))]]), "black", off=-0.004, name="rear_black")
    out[-1].extra = []
    R(chart(B, np.vstack([[(-0.86, 1.155), (-0.24, 1.155)], spline([(-0.17, 1.163), (-0.085, 1.205), (-0.01, 1.315), (0.085, 1.475), (0.245, 1.735), (0.55, 2.230), (0.618, 2.34)], 0.12), [(-0.86, 2.34)]])), "glass", obj="glass", off=-0.004)
    g = B(np.array([0.665, 0.865, 1.00]), np.array([2.415, 2.72, 2.915]))
    g2 = O(np.array([-2.05, -1.75, -1.45]), np.array([3.27, 3.345, 3.372]))
    g3 = O(np.array([-1.40, -1.75, -1.98]), np.array([3.920, 3.885, 3.815]))
    g4 = B(np.array([0.86, 0.68, 0.33, -0.10, -0.42, -0.56]), np.array([3.55, 3.405, 3.14, 2.82, 2.59, 2.49]))
    e = [(S.S2 + 0.28, S.v_of_z(H(3.375)))], [(S.S2 + 0.28, S.v_of_z(H(3.925)))]
    R(np.vstack([spline(np.vstack([g, g2, e[0]]), 0.12), spline(np.vstack([e[1], g3, g4]), 0.12), B(np.array([-0.60]), 2.415)]), "glass", obj="glass", off=-0.004)
    seam(B, [(-0.90, 0.697), (0.67, 0.697)], 0.006)
    seam(B, [(0.67, 0.30), (0.67, 1.57), (0.93, 1.98), (1.10, 2.185)], 0.007)
    R(chart(B, rounded([(-0.335, 0.435), (0.625, 0.435), (0.60, 0.635), (-0.25, 0.635)], 0.03)), "red", off=-0.010)
    R(chart(B, rect(-0.235, 0.475, 0.285, 0.586)), "plate_rear", obj="plates", off=-0.004)
    seam(O, [(-0.72, OTOP), (-1.45, OTOP), (-2.30, OTOP)], 0.007)
    seam(O, [(-0.72, 0.28), (-0.72, OTOP)], 0.007)
    seam(N, [(-1.05, TOP + 0.012), (-1.05, USILL - 0.01)], 0.007)

    # ---- faldones y registros
    for view, y0, y1 in ((N, 4.66, 5.42), (N, 0.62, 3.27), (N, -1.03, -0.60), (O, 0.60, 5.42), (O, 6.60, 7.98), (O, -0.70, -0.60)):
        seam(view, [(y0, 1.0), (y1, 1.0)])
    seam(O, [(6.72, 0.925), (7.98, 0.925)], 0.012)
    for view, y, z in ((N, 5.45, 1.32), (N, 2.12, 1.0), (N, 0.99, 1.0), (O, 0.98, 1.0), (O, 2.08, 1.0), (O, 3.32, 1.0), (O, 5.25, 1.0), (O, 6.72, 1.0), (O, 7.99, 1.325)):
        seam(view, [(y, 0.20), (y, z)])
    seam(O, [(6.98, USILL - 0.005), (6.98, 2.0 + 0.40)], 0.004)

    # ---- pasos de rueda
    for view in (N, O):
        for yc in (0.0, S.WHEELBASE):
            R(chart(view, arch_outline(yc, "out", 0, 26 if detail else 12)), "red", disp=arch(yc), name="flare", extra=[chart(view, arch_outline(yc, "out", -0.030, 26 if detail else 12))])
            R(chart(view, arch_outline(yc, "in", 0, 26 if detail else 12)), "void", obj="void")

    # ---- puertas (hojas separadas de la carrocería)
    def leaf(view, y0, y1, z0, z1, obj, off, mid=None):
        R(chart(view, rect(y0, z0, y1, z1)), "rubber", obj=obj, off=off, back=0.035, wall="rubber")
        R(chart(view, rect(min(y0, y1) + 0.055, z0 + 0.13, max(y0, y1) - 0.055, z1 - 0.075, 0.03)), "glass", obj=obj, off=off)

    R(chart(N, rect(6.60, 0.335, 8.015, TOP)), "rubber", off=-0.002)
    R(chart(N, rect(6.65, 0.347, 7.910, 2.340)), "void", obj="void")
    leaf(N, 7.262, 7.905, 0.352, 2.335, "door_front_a", -0.014)
    leaf(N, 6.655, 7.250, 0.352, 2.335, "door_front_b", -0.014)
    R(chart(N, rect(3.27, 0.300, 4.64, TOP)), "rubber", off=-0.002)
    R(chart(N, rect(3.32, 0.325, 4.590, 2.340)), "void", obj="void")
    leaf(N, 3.960, 4.585, 0.330, 2.335, "door_middle_a", -0.006)
    leaf(N, 3.325, 3.950, 0.330, 2.335, "door_middle_b", -0.006)
    sr = float(B(np.array([-0.925]), 1.5)[0, 0])
    sf = float(N(np.array([-1.035]), 1.5)[0, 0])
    sm = float(N(np.array([-1.875]), 1.5)[0, 0])
    box = lambda a, b, z0, z1, r=0.0: rounded([(a, z0), (b, z0), (b, z1), (a, z1)], r)
    R(box(sf, sr, 0.352, H(TOP)), "rubber", off=-0.002)
    R(box(sf + 0.045, sr - 0.070, 0.367, 2.315), "void", obj="void")
    for a, b, o in ((sf + 0.05, sm - 0.006, "door_rear_a"), (sm + 0.006, sr - 0.075, "door_rear_b")):
        R(box(a, b, 0.372, 2.310), "rubber", obj=o, off=-0.014, back=0.035, wall="rubber")
        R(box(a + 0.05, b - 0.05, 0.50, 2.24, 0.03), "glass", obj=o, off=-0.014)
    for poly in (chart(N, rect(6.62, 0.318, 7.96, 0.343)), chart(N, rect(3.29, 0.283, 4.62, 0.308)), box(sf + 0.01, sr + 0.02, 0.334, 0.360)):
        R(poly, "metal", off=0.002)

    # ---- rejillas: marco y fondo hundido; las lamas son piezas aparte
    if detail:
        for name, view, z in GRILLES:
            z = np.array(z)
            c = z.mean(0)
            R(chart(view, rounded(z, 0.03)), "red", off=0.004)
            R(chart(view, rounded(c + (z - c) * GRILLE_IN(z), 0.02)), "grille", off=-0.045, wall="red", name=name)
    return out


GRILLES = [
    ("grille_near", N, [(-1.225, 2.505), (-1.955, 2.515), (-1.930, 3.105), (-1.225, 3.110)]),
    ("grille_rear", B, [(-0.995, 2.515), (-0.760, 2.505), (-0.415, 2.875), (-0.400, 3.390), (-0.985, 3.405)]),
    ("grille_off_tall", O, [(-0.895, 0.455), (-1.665, 0.455), (-1.665, 1.700), (-0.895, 1.700)]),
    ("grille_off_low", O, [(1.055, 0.265), (1.945, 0.265), (1.945, 0.790), (1.055, 0.790)]),
]


def GRILLE_IN(z):
    e = np.ptp(z, axis=0)
    return 1 - 0.075 / e
