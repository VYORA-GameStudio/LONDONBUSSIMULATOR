"""Tesela la carta con triangulación restringida y la proyecta sobre la carrocería.

Los vértices caen exactamente sobre la superficie y las normales salen de ella, no de los
triángulos: los reflejos son limpios aunque los recortes sean irregulares.
"""
from collections import defaultdict

import numpy as np
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt

import surface as S
from regions import refine

HALF_LEN = S.S_FRONT_C - S.S_REAR_C


def detached(obj):
    return obj == "void" or obj.startswith("door_")


def place(r, s, v):
    """Posición y normal de la zona r en los puntos (s, v)."""

    def f(ss, vv):
        P = S.base(ss, vv)
        n = S.normal(ss, vv)
        d = r.off + (r.disp(P, ss, vv) if r.disp else 0.0)
        return P + n * np.asarray(d)[..., None] if np.ndim(d) else P + n * d

    P = f(s, v)
    return P, (S.normal(s, v, f) if r.disp else S.normal(s, v))


def inside(poly, q):
    x, y = q[:, 0], q[:, 1]
    a, b = poly, np.roll(poly, -1, 0)
    c = np.zeros(len(q), bool)
    lo, hi = poly.min(0), poly.max(0)
    m = (x >= lo[0]) & (x <= hi[0]) & (y >= lo[1]) & (y <= hi[1])
    if not m.any():
        return c
    x, y = x[m], y[m]
    k = np.zeros(m.sum(), bool)
    for (x0, y0), (x1, y1) in zip(a, b):
        if y0 != y1:
            k ^= ((y0 > y) != (y1 > y)) & (x < (x1 - x0) * (y - y0) / (y1 - y0) + x0)
    c[m] = k
    return c


def samples(lo, hi, func, turn, maxlen, n=1500):
    """Reparte cortes para que la normal gire como mucho `turn` radianes entre dos."""
    t = np.linspace(lo, hi, n)
    N = func(t)
    a = np.r_[0, np.cumsum(np.arccos(np.clip((N[1:] * N[:-1]).sum(-1), -1, 1)).reshape(n - 1, -1).max(1) / turn + (hi - lo) / (n - 1) / maxlen)]
    k = int(np.ceil(a[-1]))
    return np.interp(np.linspace(0, a[-1], k + 1), a, t)


def grid(turn, maxlen):
    rows = np.unique(np.concatenate([samples(0.20, S.VMAX, lambda v: np.stack([S.normal(np.full_like(v, s), v) for s in (S.S2 + 3, S.S_REAR_C, S.S_FRONT_C)], 1), turn, maxlen)]))
    c = lambda s: np.stack([S.normal(s, np.full_like(s, v)) for v in (0.8, 1.9, 3.0, 3.9)], 1)
    r = samples(S.S_REAR_C, S.S2, c, turn * 0.8, maxlen)
    f = samples(S.S3, S.S_FRONT_C, c, turn * 0.8, maxlen)
    side = np.linspace(S.S2, S.S3, 9)[1:-1]
    half = np.r_[r, side, f]
    return half, rows


def mirror(s):
    """Simétrico de s respecto al plano longitudinal."""
    return (2 * S.S_REAR_C - s) % S.SMAX


def tessellate(regions, turn=0.11, maxlen=0.42, eps=0.0012, clear=0.014):
    pts, edges = [], []

    def add(c, closed=True):
        i = len(pts)
        pts.extend(map(tuple, c))
        n = len(c)
        edges.extend((i + j, i + (j + 1) % n) for j in range(n if closed else n - 1))

    polys = []
    for k, r in enumerate(regions):
        shifts = [0.0]
        if r.poly[:, 0].min() < 0:
            shifts.append(S.SMAX)
        if r.poly[:, 0].max() > S.SMAX:
            shifts.append(-S.SMAX)
        for d in shifts:
            p = r.poly + [d, 0]
            p[:, 1] = np.minimum(p[:, 1], S.VMAX + 0.3)
            low = np.where(p[:, 1] < S.VMAX, p[:, 1], S.VMAX)
            q = refine(np.c_[p[:, 0], low], eps=eps) if p[:, 1].max() < S.VMAX else p
            polys.append((k, q))
            add(q)
            for e in r.extra:
                add(refine(e + [d, 0], eps=eps))
    half, rows = grid(turn, maxlen)
    allS = np.unique(np.round(np.r_[half, mirror(half), 0.0, S.SMAX], 6))
    bottom = np.unique(np.r_[allS, samples(0, S.SMAX, lambda s: S.normal(s, np.full_like(s, 0.4)), turn, 0.3)])
    add(np.c_[bottom, S.skirt(bottom)], False)
    add(np.c_[allS, np.full(len(allS), S.VMAX)], False)
    for s in (0.0, S.SMAX, S.S_REAR_C, S.S_FRONT_C):
        add(np.array([[s, float(S.skirt(np.array([s]))[0])], [s, S.VMAX]]), False)
    # hileras en el techo y columnas en las esquinas: los triángulos no se saltan la curvatura
    for v in rows[(rows > S.v_of_z(3.93)) & (rows < S.VMAX - 0.02)]:
        add(np.c_[allS, np.full(len(allS), v)], False)
    for s in allS[(np.abs(allS - S.S_REAR_C) < S.LR - 0.25) | (np.abs(allS - S.S_FRONT_C) < S.LF - 0.25)]:
        add(np.array([[s, v] for v in np.r_[S.skirt(np.array([s]))[0] + 0.03, rows[(rows > 0.5) & (rows < S.v_of_z(3.93) + 0.05)]]]), False)
    # puntos interiores: rejilla según curvatura, sin acercarse a los contornos
    contour = []
    for a, b in edges:
        A, B = np.array(pts[a]), np.array(pts[b])
        n = max(1, int(np.linalg.norm(B - A) / 0.03))
        contour.append(A + (B - A) * (np.arange(n)[:, None] / n))
    contour = np.vstack(contour)
    flat = lambda s: S.S2 + 0.3 < s < S.S3 - 0.3 or s < S.S1 - 0.3 or s > S.S4 + 0.3
    cand = np.array([(s, v) for s in allS for v in rows if 0 < s < S.SMAX and v < S.VMAX - 0.01 and not (flat(s) and v < S.ZB - 0.2)])
    keep = np.ones(len(cand), bool)
    for i in range(0, len(cand), 400):
        d = cand[i : i + 400, None, :] - contour[None]
        keep[i : i + 400] = (d**2).sum(-1).min(1) > clear**2
    cand = cand[keep & (cand[:, 1] > S.skirt(cand[:, 0]) + 0.02)]
    pts.extend(map(tuple, cand))
    V, _, F, *_ = delaunay_2d_cdt([Vector(p) for p in pts], edges, [], 0, 1e-5, False)
    V = np.array([tuple(v) for v in V])
    F = np.array([f for f in F if len(f) == 3])
    c = V[F].mean(1)
    d1, d2 = V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]
    area = d1[:, 0] * d2[:, 1] - d1[:, 1] * d2[:, 0]
    F = np.where((area < 0)[:, None], F[:, ::-1], F)
    ok = (np.abs(area) > 1e-9) & (c[:, 0] > 0) & (c[:, 0] < S.SMAX) & (c[:, 1] < S.VMAX) & (c[:, 1] > S.skirt(c[:, 0]))
    F, c = F[ok], c[ok]
    owner = np.full(len(F), -1)
    for k, p in polys:
        owner[inside(p, c)] = k
    V[:, 0] = np.clip(V[:, 0], 0, S.SMAX)
    V[:, 1] = np.minimum(V[:, 1], S.VMAX)
    return V, F, owner, c


class Part:
    """Acumula la malla de un objeto."""

    def __init__(self):
        self.v, self.n, self.uv, self.f, self.m = [], [], [], [], []

    def add(self, P, N, UV, faces, mats):
        i = len(self.v)
        self.v.extend(P)
        self.n.extend(N)
        self.uv.extend(UV)
        self.f.extend(tuple(int(j) + i for j in f) for f in faces)
        self.m.extend(mats)


def body_uv(s, v, half):
    d = (s - S.S_REAR_C) if half else (S.S_REAR_C - s) % S.SMAX
    d = np.where(d > HALF_LEN + 1e-3, d - S.SMAX, d)
    return np.stack([0.003 + 0.994 * np.abs(d) / HALF_LEN, (0.5 if half else 0.0) + 0.003 + 0.494 * v / S.VMAX], -1)


def build(regions, **opt):
    """Devuelve {objeto: Part}."""
    from regions import Region

    V, F, owner, C = tessellate(regions, **opt)
    regions = list(regions) + [Region("paint", np.zeros((0, 2)), "red")]
    owner = np.where(owner < 0, len(regions) - 1, owner)
    half = (C[:, 0] > S.S_REAR_C) & (C[:, 0] < S.S_FRONT_C)
    parts = defaultdict(Part)
    pos = {}
    for k in np.unique(owner):
        r = regions[k]
        if r.obj == "void":
            continue
        for h in (False, True):
            m = (owner == k) & (half == h)
            if not m.any():
                continue
            idx, inv = np.unique(F[m], return_inverse=True)
            s, v = V[idx, 0], V[idx, 1]
            P, N = place(r, s, v)
            pos.update({(k, i): p for i, p in zip(idx, P)})
            if r.mat.startswith(("blind", "plate")):
                lo, hi = r.poly.min(0), r.poly.max(0)
                uv = (np.stack([s, v], -1) - lo) / (hi - lo)
                if r.mat.startswith("plate"):  # atlas: delantera arriba, trasera abajo
                    uv[:, 1] = uv[:, 1] / 2 + (0.5 if r.mat == "plate_front" else 0.0)
            else:
                uv = body_uv(s, v, h)
            parts[r.obj].add(P, N, uv, inv.reshape(-1, 3), [r.mat] * int(m.sum()))
    walls(regions, V, F, owner, C, half, parts, pos)
    return parts


def walls(regions, V, F, owner, C, half, parts, pos):
    """Cantos entre zonas con distinto relieve y bordes de las piezas sueltas."""
    adj = defaultdict(list)
    for t, f in enumerate(F):
        for j in range(3):
            a, b = int(f[j]), int(f[(j + 1) % 3])
            adj[(min(a, b), max(a, b))].append(t)
    for (a, b), ts in adj.items():
        if len(ts) != 2 or owner[ts[0]] == owner[ts[1]]:
            continue
        k = [int(owner[t]) for t in ts]
        r = [regions[i] for i in k]
        if r[0].obj != r[1].obj and (detached(r[0].obj) or detached(r[1].obj)):
            for i in (0, 1):
                if r[i].obj == "void":
                    continue
                n = S.normal(V[[a, b], 0], V[[a, b], 1])
                depth = r[i].back or (0.10 if r[1 - i].obj == "void" and r[i].name == "flare" else 0.045)
                top = np.array([pos[(k[i], a)], pos[(k[i], b)]])
                mat = r[i].wall or ("red" if r[i].name == "flare" else "rubber")
                quad(parts[r[i].obj], top, top - n * depth, C[ts[1 - i]] - C[ts[i]], V[[a, b]], half[ts[i]], mat, n)
            continue
        A = [np.array([pos[(k[i], a)], pos[(k[i], b)]]) for i in (0, 1)]
        n = S.normal(V[[a, b], 0], V[[a, b], 1])
        h = ((A[0] - A[1]) * n).sum(-1)
        if np.abs(h).max() < 3e-4:
            continue
        i = 0 if h.sum() > 0 else 1
        mat = r[1 - i].wall or (r[i].mat if r[i].mat in ("red", "metal") else "rubber")
        obj = r[i].obj if r[i].obj != "glass" else "body"
        quad(parts[obj if not obj.startswith(("blind", "plates")) else "body"], A[i], A[1 - i], C[ts[1 - i]] - C[ts[i]], V[[a, b]], half[ts[i]], mat, n)


def quad(part, top, low, toward, sv, h, mat, n):
    """Canto entre `top` y `low`, mirando hacia `toward` (dirección en la carta)."""
    e = top[1] - top[0]
    nn = np.cross(e, n.mean(0))
    L = np.linalg.norm(nn)
    if L < 1e-9:
        return
    nn /= L
    dsv = sv[1] - sv[0]
    # normal del canto en la carta: perpendicular a la arista, hacia la zona baja
    flip = (dsv[1] * toward[0] - dsv[0] * toward[1]) < 0
    if flip:
        nn = -nn
    uv = body_uv(sv[:, 0], sv[:, 1], h)
    f = [(0, 1, 2), (0, 2, 3)]
    P = np.array([top[0], top[1], low[1], low[0]])
    if np.cross(P[1] - P[0], P[2] - P[0]) @ nn < 0:
        f = [(0, 2, 1), (0, 3, 2)]
    if np.linalg.norm(P[3] - P[0]) < 1e-5:
        f = f[:1]
    part.add(P, [nn] * 4, uv[[0, 1, 1, 0]], f, [mat] * len(f))


def cut_z(v, n, tris, z0):
    """Parte los triángulos por un plano horizontal para que el cambio de color sea una línea limpia."""
    out, cache = [], {}

    def mid(a, b):
        k = (min(a, b), max(a, b))
        if k not in cache:
            t = (z0 - v[k[0]][2]) / (v[k[1]][2] - v[k[0]][2])
            v.append(v[k[0]] * (1 - t) + v[k[1]] * t)
            q = n[k[0]] * (1 - t) + n[k[1]] * t
            n.append(q / np.linalg.norm(q))
            cache[k] = len(v) - 1
        return cache[k]

    for t in tris:
        up = [v[i][2] > z0 for i in t]
        if all(up) or not any(up) or min(abs(v[i][2] - z0) for i in t) < 1e-5:
            out.append(t)
            continue
        k = next(i for i in range(3) if up[i] != up[(i + 1) % 3] and up[i] != up[(i + 2) % 3])
        a, b, c = t[k], t[(k + 1) % 3], t[(k + 2) % 3]
        ab, ca = mid(a, b), mid(a, c)
        out += [(a, ab, ca), (ab, b, c), (ab, c, ca)]
    return out


def lining_mesh(regions, detail=True):
    """Cara interior: chapa a 5 cm hacia dentro con los huecos de cristales, puertas y ruedas."""
    from layout import recess
    from regions import Region

    keep = [r for r in regions if r.obj == "glass" or r.obj == "void"]
    holes = [Region(r.name, r.poly, r.mat, obj="void", disp=r.disp, off=r.off) for r in keep]
    V, F, owner, C = tessellate(holes, turn=0.22 if detail else 0.5, maxlen=1.4, eps=0.006 if detail else 0.02, clear=0.05)
    m = owner < 0
    idx, inv = np.unique(F[m], return_inverse=True)
    P, N = S.base(V[idx, 0], V[idx, 1]), S.normal(V[idx, 0], V[idx, 1])
    v, n, f = list(P - N * (0.05 + recess(P))[:, None]), list(-N), [tuple(int(i) for i in t[::-1]) for t in inv.reshape(-1, 3)]
    for z0 in (1.33, 2.45, 3.2) if detail else ():
        f = cut_z(v, n, f, z0)
    z = [np.mean([v[i][2] for i in t]) for t in f]
    mats = ["wine" if a < 1.33 or 2.45 < a < 3.2 else "trim" for a in z]
    # marco entre el cristal y la cara interior
    adj = defaultdict(list)
    for t, q in enumerate(F):
        for j in range(3):
            a, b = int(q[j]), int(q[(j + 1) % 3])
            adj[(min(a, b), max(a, b))].append(t)
    for (a, b), ts in adj.items() if detail else ():
        if len(ts) == 2 and (owner[ts[0]] < 0) != (owner[ts[1]] < 0):
            t0, t1 = ts if owner[ts[0]] < 0 else ts[::-1]
            sv = V[[a, b]]
            r = holes[owner[t1]]
            if r.mat == "void":  # la puerta ya trae su propio canto
                continue
            top, nn = place(r, sv[:, 0], sv[:, 1])[0], S.normal(sv[:, 0], sv[:, 1])
            low = S.base(sv[:, 0], sv[:, 1])
            low = low - nn * (0.05 + recess(low))[:, None]
            top = top - nn * 0.002
            e = np.cross(top[1] - top[0], nn.mean(0))
            L = np.linalg.norm(e)
            if L < 1e-9:
                continue
            e /= L
            ds, tw = sv[1] - sv[0], C[t1] - C[t0]
            if ds[1] * tw[0] - ds[0] * tw[1] < 0:
                e = -e
            q = [top[0], top[1], low[1], low[0]]
            g = (0, 1, 2, 3) if np.cross(q[1] - q[0], q[2] - q[0]) @ e > 0 else (3, 2, 1, 0)
            i = len(v)
            v += q
            n += [e] * 4
            f.append(tuple(i + j for j in g))
            mats.append("dark")
    return v, n, f, mats
