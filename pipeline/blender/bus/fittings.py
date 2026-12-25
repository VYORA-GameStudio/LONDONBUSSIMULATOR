"""Accesorios: rejillas, retrovisores, limpiaparabrisas, defensa de ramas, pod y bajos."""
import numpy as np

import surface as S
from layout import GRILLE_IN, GRILLES
from meshes import Mesh, bend
from regions import H, chart, rounded
from shell import inside

MIRROR_X = 1.485  # 2.970 mm de ancho con espejos: cota oficial


def on(view, a, z, h=0.0):
    s, v = view(np.array([a], float), np.array([z], float))[0]
    return S.base(s, v) + S.normal(s, v) * h


def louvres(m, view, poly, pitch=0.0365):
    """Lamas inclinadas que siguen la superficie dentro del hueco de la rejilla."""
    poly = np.array(poly)
    c = poly.mean(0)
    q = chart(view, rounded(c + (poly - c) * GRILLE_IN(poly), 0.02))
    v0, v1 = q[:, 1].min(), q[:, 1].max()
    n = int((v1 - v0) / pitch)
    for i in range(n):
        v = v0 + (i + 0.5) * (v1 - v0) / n
        s = np.linspace(q[:, 0].min() - 0.01, q[:, 0].max() + 0.01, 500)
        k = inside(q, np.stack([s, np.full_like(s, v)], -1))
        if not k.any():
            continue
        a, b = s[k][0] - 0.004, s[k][-1] + 0.004
        t = np.linspace(a, b, 2 if S.S2 + 0.05 < a and b < S.S3 else 6)
        e = (v1 - v0) / n
        rows = [(v + e * 0.62, -0.036), (v - e * 0.10, 0.0025), (v - e * 0.24, 0.0025), (v - e * 0.24, -0.012)]
        V = np.vstack([S.base(t, vv) + S.normal(t, vv) * h for vv, h in rows])
        w = len(t)
        f = [(r * w + j, (r + 1) * w + j, (r + 1) * w + j + 1, r * w + j + 1) for r in range(3) for j in range(w - 1)]
        m.add(V, f, "red")


def mirror(sg, detail=True):
    """Cabeza de espejo y brazo de doble tubo. La cabeza llega justo a la cota oficial."""
    m = Mesh()
    n = 8 if detail else 5
    if sg < 0:  # acera: delante de la luna, se ve a través del parabrisas
        c, tilt = np.array([-(MIRROR_X - 0.098), 8.735, 2.165]), 0.10
        root = [on(N_, 7.90, 2.61, 0.03), on(N_, 7.93, 2.50, 0.03)]
        e = np.array([-1.395, 8.72, 2.575])
        m.tube(bend([root[0], (-1.36, 8.05, H(2.62)), (-1.375, 8.55, 2.585), e, (-1.395, 8.735, 2.20)], 0.07, 4 if detail else 2), 0.014, "rubber", n)
        m.tube(bend([root[1], (-1.355, 8.05, H(2.51)), (-1.375, 8.50, 2.475), (-1.392, 8.715, 2.44)], 0.06, 4 if detail else 2), 0.012, "rubber", n)
        box = (on(N_, 7.90, 2.555))
    else:
        c, tilt = np.array([MIRROR_X - 0.098, 7.905, 2.105]), -0.12
        root = [on(O_, 7.86, 2.655, 0.03), on(O_, 7.86, 2.49, 0.03)]
        m.tube(bend([root[0], (1.35, 7.95, H(2.655)), (1.385, 7.985, 2.55), (1.387, 7.985, 2.13)], 0.05, 4 if detail else 2), 0.014, "rubber", n)
        m.tube(bend([root[1], (1.345, 7.95, H(2.49)), (1.382, 7.985, 2.455)], 0.03, 3 if detail else 2), 0.012, "rubber", n)
        box = (on(O_, 7.86, 2.57))
    m.rbox(box + np.array([-0.030, -0.045, -0.115]), box + np.array([0.030, 0.045, 0.115]), "rubber", 0.012)
    # cabeza: caja redondeada, más gruesa por detrás, con espejo en la cara posterior
    k = Mesh()
    w, h = 0.098, 0.215
    p = rounded([(-w, -h), (w, -h), (w, h), (-w, h)], 0.035, 0.55 if detail else 1.6)
    rows = [(1.0, 0.0), (1.0, 0.045), (0.80, 0.088), (0.45, 0.10)]
    V = np.vstack([np.c_[p[:, 0] * (a if a == 1 else a), np.full(len(p), d), p[:, 1] * (a if a == 1 else (a + 1) / 2)] for a, d in rows])
    q = len(p)
    f = [(i * q + j, i * q + (j + 1) % q, (i + 1) * q + (j + 1) % q, (i + 1) * q + j) for i in range(3) for j in range(q)]
    f.append(tuple(3 * q + j for j in range(q)))
    k.add(V, f, "rubber")
    g = p * 0.93
    k.add(np.r_[np.c_[p[:, 0], np.zeros(q), p[:, 1]], np.c_[g[:, 0], np.full(q, 0.002), g[:, 1]]], [(j + q, (j + 1) % q + q, (j + 1) % q, j) for j in range(q)], "rubber")
    k.add(np.c_[g[:, 0], np.full(q, 0.002), g[:, 1]], [tuple(range(q))], "mirror")
    a = tilt
    R = np.array([[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1]])
    V = np.array(k.v) @ R.T
    ext = np.abs(V[:, 0] * sg).max() if sg > 0 else -V[:, 0].min()
    c[0] = sg * (MIRROR_X - (V[:, 0].max() if sg > 0 else ext))
    m.add(V + c, k.f, k.m)
    return m, box


def wiper(x0, length, detail=True):
    """Brazo colgado bajo la visera; escobilla en reposo, horizontal en lo alto de la luna."""
    m = Mesh()
    pivot = np.array([x0, on(F_, x0, 2.40)[1] - 0.015, H(2.385)])
    xe = x0 - 0.50
    glass = lambda x, z: on(F_, x, z)[1] - 0.062
    a = np.array([xe, glass(xe, 2.27) + 0.050, H(2.275)])
    n = 6 if detail else 4
    m.tube([pivot, pivot * [0.62, 0, 0.62] + a * [0.38, 0, 0.38] + [0, max(pivot[1], a[1]) + 0.01, 0], a], 0.009, "rubber", n)
    m.lathe([(-0.02, 0.0), (-0.02, 0.022), (0.02, 0.022), (0.02, 0.0)], 10, "rubber", pivot, 2)
    xs = np.linspace(xe + length * 0.52, xe - length * 0.48, 9 if detail else 4)
    blade = np.array([(x, glass(x, 2.262) + 0.026, H(2.262)) for x in xs])
    m.tube(blade, 0.008, "rubber", 4)
    if detail:
        m.tube(blade[2:7] + [0, 0.016, 0.004], 0.007, "rubber", 4)
    return m, pivot


def deflector(detail=True):
    """Tubo negro que protege de las ramas la esquina alta de la acera."""
    n = 8 if detail else 5
    m = Mesh()
    top, low = on(N_, 7.20, 4.085, 0.035), on(N_, 7.20, 3.262, 0.035)
    ct, cl = on(F_, -1.06, 4.03, 0.07), on(F_, -1.13, 3.262, 0.055)
    side = lambda z: [on(N_, y, z, 0.035) for y in (7.45, 7.75)] + [on(N_, 8.02, z, 0.055)]
    mid = [on(F_, -1.10, z, 0.085) for z in (3.80, 3.55)]
    path = bend([top, *side(4.075), ct, *mid, cl, *side(3.262)[::-1], low], 0.06, 3 if detail else 2)
    m.tube(path, 0.0135, "rubber", n)
    for y, z in ((7.22, 4.085), (7.75, 4.075), (7.22, 3.262), (7.75, 3.262)):
        p = on(N_, y, z)
        m.box(p + [-0.036, -0.018, -0.012], p + [0.01, 0.018, 0.012], "rubber")
    return m


def crown(x):
    return S.ZB + (S.CROWN - S.ZB) * (1 - np.minimum(np.abs(x) / S.W, 0.999) ** 2.6) ** (1 / 6.0)


def pod(detail=True):
    """Tapa clara del equipo de aire. Su cumbre es la altura oficial, 4.420 mm."""
    m = Mesh()
    y0, y1, w = 1.05, 5.05, 0.62
    ys = y0 + (y1 - y0) * np.r_[0, 0.03, 0.09, 0.16, 0.35, 0.62, 0.635, 0.64, 0.90, 0.955, 1.0]
    xs = w * np.r_[-1, -0.97, -0.88, -0.55, 0, 0.55, 0.88, 0.97, 1]
    step = lambda t: np.clip(t, 0, 1) ** 2 * (3 - 2 * np.clip(t, 0, 1))
    V = []
    for y in ys:
        for x in xs:
            e = step((w - abs(x)) / 0.09) * step(min((y - y0) / 0.55, (y1 - y) / 0.20))
            flat = S.HEIGHT - (0.012 if y < y0 + (y1 - y0) * 0.637 else 0.0) - 0.016 * (x / w) ** 2
            V.append((x, y, crown(x) - 0.004 + max(0, flat - crown(x) + 0.004) * e))
    k = len(xs)
    f = [(i * k + j, i * k + j + 1, (i + 1) * k + j + 1, (i + 1) * k + j) for i in range(len(ys) - 1) for j in range(k - 1)]
    mats = ["black" if (ys[i] > 3.6 and ys[i + 1] < 4.7 and abs(xs[j] + xs[j + 1]) / 2 < 0.4) else "roof" for i in range(len(ys) - 1) for j in range(k - 1)]
    m.add(V, f, mats)
    return m


def under(detail=True):
    """Bajos, pasos de rueda interiores y faldillas."""
    m = Mesh()
    s = np.linspace(0, S.SMAX, 200 if detail else 90, endpoint=False)
    v = S.skirt(s) + 0.035
    P = S.base(s, v) - S.normal(s, v) * 0.03
    P[:, 2] = np.maximum(P[:, 2], 0.30)
    for yc in (0.0, S.WHEELBASE):  # deja libres las ruedas
        k = (np.abs(P[:, 1] - yc) < 0.70) & (np.abs(P[:, 0]) > 0.6)
        P[k, 0] = np.sign(P[k, 0]) * 0.58
    c = len(P)
    m.add(np.vstack([P, [(0, 3, 0.30)]]), [((i + 1) % c, i, c) for i in range(c)], "rubber")
    n = 14 if detail else 7
    for sg in (-1, 1):
        for yc in (0.0, S.WHEELBASE):
            t = np.linspace(-0.55, np.pi + 0.55, n)
            r = 0.590
            x0, x1 = sg * 1.19, sg * (0.60 if yc == 0 else 0.68)
            a = np.stack([np.full(n, x0), yc + r * np.cos(t), 0.49 + r * np.sin(t)], -1)
            b = a.copy()
            b[:, 0] = x1
            f = [(i, i + 1, n + i + 1, n + i) for i in range(n - 1)] + [tuple(range(n, 2 * n))]
            f = f if sg > 0 else [q[::-1] for q in f]
            m.add(np.vstack([a, b]), f, "rubber")
            yb = yc - 0.635
            m.box((sg * 0.86, yb - 0.008, 0.155), (sg * 1.205, yb + 0.008, 0.42), "rubber")
    # travesaños y depósito a la vista bajo la chapa
    m.box((-0.45, -2.1, 0.20), (0.45, -0.75, 0.31), "rubber")
    m.box((-0.95, 1.0, 0.205), (-0.35, 2.4, 0.31), "rubber")
    m.box((-0.62, 5.93, 0.17), (0.62, 6.07, 0.30), "rubber")
    m.box((-0.75, -0.09, 0.22), (0.75, 0.09, 0.52), "rubber")
    return m


from regions import front as F_  # noqa: E402
from regions import near as N_  # noqa: E402
from regions import off as O_  # noqa: E402


def blind_rear(B):
    """Número de línea en la luna trasera alta: plano con UV 0-1, detrás del cristal."""
    x0, x1, z0, z1, y = 0.17, 0.60, H(2.47), H(2.88), -2.500
    v = [(x0, y + 0.0, z0), (x1, y, z0), (x1, y + 0.045, z1), (x0, y + 0.045, z1)]
    B.object("blind_rear", v, [(0, 1, 2, 3)], "blind_rear", "rotulos", uv=[(0, 0), (1, 0), (1, 1), (0, 1)])
    k = Mesh().box((x0 - 0.03, y + 0.05, z0 - 0.03), (x1 + 0.03, y + 0.11, z1 + 0.03), "rubber")
    B.object("blind_rear_case", k.v, k.f, k.m, "rotulos")


def steps(B):
    """Umbrales de las puertas: su cara superior está a la altura oficial de escalón."""
    ends = lambda y0, y1: (N_(np.array([y0]), 1.0)[0, 0], N_(np.array([y1]), 1.0)[0, 0])
    s3 = (S.S1 + 0.13, S.S_REAR_C - 1.0)
    for name, (a, b), z in (("step_1", ends(7.89, 6.67), 0.315), ("step_2", ends(4.57, 3.34), 0.315), ("step_3", s3, 0.335)):
        t = np.linspace(a, b, 14 if name == "step_3" else 3)
        P, n = S.base(t, np.full_like(t, z)), S.normal(t, np.full_like(t, z))
        P[:, 2], n[:, 2] = z, 0.0
        rows = [P - n * 0.016 - [0, 0, 0.022], P - n * 0.016, P - n * 0.050, P - n * 0.105]
        k = len(t)
        f = [(r * k + j, r * k + j + 1, (r + 1) * k + j + 1, (r + 1) * k + j) for r in range(3) for j in range(k - 1)]
        m = [x for x in ("metal", "pole", "metal") for _ in range(k - 1)]
        B.object(name, np.vstack(rows), f, m, "puertas", smooth=30)


def build(B, detail=True):
    steps(B)
    blind_rear(B)
    put = lambda name, m, col="accesorios", **k: B.object(name, m.v, m.f, m.m, col, smooth=k.pop("smooth", 40), **k)
    if detail:
        g = Mesh()
        for _, view, z in GRILLES:
            louvres(g, view, z)
        put("grilles", g, "exterior", smooth=20)
    for sg, name in ((-1, "mirror_L"), (1, "mirror_R")):
        m, o = mirror(sg, detail)
        put(name, m, origin=o)
    for name, x in (("wiper_R", 0.78), ("wiper_L", -0.07)):
        m, o = wiper(x, 0.86, detail)
        put(name, m, origin=o)
    put("branch_deflector", deflector(detail))
    put("roof_pod", pod(detail), "exterior", smooth=50)
    put("underbody", under(detail), "exterior", smooth=30)
