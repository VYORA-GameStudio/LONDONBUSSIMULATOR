"""Luces, tapas y matrículas: discos que siguen la superficie de la carrocería."""
import numpy as np

import surface as S
from meshes import Mesh
from regions import front as F
from regions import near as N
from regions import off as O
from regions import rear as B


def disc(m, view, a, z, rings, n=20, ry=1.0, base=0.0):
    """Anillos concéntricos [(radio, altura, material del tramo siguiente)] pegados a la superficie."""
    s, v = view(np.array([a]), np.array([z]))[0]
    t = np.linspace(0, 2 * np.pi, n, endpoint=False)
    V, f, ms = [], [], []
    for r, h, _ in rings:
        if r == 0:
            q = np.array([[s, v]])
        else:
            q = np.stack([s + r * np.cos(t), v + r * ry * np.sin(t)], -1)
        V.append(S.base(q[:, 0], q[:, 1]) + S.normal(q[:, 0], q[:, 1]) * (h + base))
    start = np.cumsum([0] + [len(x) for x in V])
    for i in range(len(rings) - 1):
        for j in range(n):
            a0, a1 = start[i] + j, start[i] + (j + 1) % n
            if rings[i + 1][0] == 0:
                f.append((a0, a1, start[i + 1]))
            else:
                f.append((a0, a1, start[i + 1] + (j + 1) % n, start[i + 1] + j))
            ms.append(rings[i][2])
    m.add(np.vstack(V), f, ms)


def dome(r, h, mat, edge=-0.003):
    return [(r, edge, mat), (r, h * 0.45, mat), (r * 0.86, h * 0.8, mat), (r * 0.5, h, mat), (0, h * 1.05, mat)]


def headlamp(sg, bezel, detail):
    """Faro circular con aro de ocho LED; el alojamiento sobresale hacia la esquina."""
    s, v = F(np.array([sg * 1.01]), np.array([0.70]))[0]
    P, nrm = S.base(s, v), S.normal(s, v)
    ax = nrm + np.array([0, 1.15, 0.0])
    ax /= np.linalg.norm(ax)
    c = P + ax * 0.034
    u = np.cross(ax, (0, 0, 1))
    u /= np.linalg.norm(u)
    w = np.cross(u, ax)
    n = 32 if detail else 14
    t = np.linspace(0, 2 * np.pi, n, endpoint=False)
    ring = lambda r, d: c + ax * d + r * (np.cos(t)[:, None] * u + np.sin(t)[:, None] * w)
    # u apunta a -s o +s según el lado: el contorno en la carta debe girar igual
    du = np.sign(S.base(s + 0.01, v) @ u - S.base(s - 0.01, v) @ u)
    q = np.stack([s + du * 0.196 * np.cos(t), v + 0.196 * np.sin(t)], -1)
    surf = lambda k, h: S.base(s + (q[:, 0] - s) * k, v + (q[:, 1] - v) * k) + S.normal(s + (q[:, 0] - s) * k, v + (q[:, 1] - v) * k) * h
    L = [surf(1.0, -0.004), surf(0.97, 0.010) * 0.7 + ring(0.182, 0) * 0.3, surf(0.90, 0.02) * 0.25 + ring(0.170, 0.006) * 0.75, ring(0.152, 0.006), ring(0.148, 0.0), ring(0.145, -0.012), ring(0.139, -0.009), ring(0.066, -0.014), ring(0.056, 0.004), ring(0.043, -0.012)]
    mats = [bezel, bezel, bezel, "rubber", "rubber", "metal", "metal", "metal", "metal"]
    body, head, drl, lens = Mesh(), Mesh(), Mesh(), Mesh()

    def loft(m, rows, ms):
        k = len(t)
        f = [(i * k + j, i * k + (j + 1) % k, (i + 1) * k + (j + 1) % k, (i + 1) * k + j) for i in range(len(rows) - 1) for j in range(k)]
        # orientación hacia fuera
        V = np.vstack(rows)
        p = V[list(f[0])]
        if np.cross(p[1] - p[0], p[2] - p[0]) @ ax < 0:
            f = [x[::-1] for x in f]
        m.add(V, f, [ms[i] for i in range(len(rows) - 1) for _ in range(k)])

    loft(body, L, mats)
    loft(head, [ring(0.044, -0.012), ring(0.030, -0.001), ring(1e-4, 0.004)], ["light_head"] * 2)
    if detail:
        for i in range(8):
            a = 2 * np.pi * (i + 0.5) / 8
            cc = c - ax * 0.0105 + 0.102 * (np.cos(a) * u + np.sin(a) * w)
            tt = np.linspace(0, 2 * np.pi, 10, endpoint=False)
            rr = lambda r, d: cc + ax * d + r * (np.cos(tt)[:, None] * u + np.sin(tt)[:, None] * w)
            V = np.vstack([rr(0.0175, 0.0), rr(0.0145, 0.008), [cc + ax * 0.0105]])
            f = [(j, (j + 1) % 10, 10 + (j + 1) % 10, 10 + j) for j in range(10)] + [(10 + j, 10 + (j + 1) % 10, 20) for j in range(10)]
            if np.cross(V[1] - V[0], V[11] - V[0]) @ ax < 0:
                f = [x[::-1] for x in f]
            drl.add(V, f, "light_drl")
            V = np.vstack([rr(0.0245, 0.0005), rr(0.0170, 0.0015)])
            f = [(j, (j + 1) % 10, 10 + (j + 1) % 10, 10 + j) for j in range(10)]
            if np.cross(V[1] - V[0], V[11] - V[0]) @ ax < 0:
                f = [x[::-1] for x in f]
            body.add(V, f, "rubber")
        loft(lens, [ring(0.145, 0.001), ring(0.10, 0.010), ring(0.05, 0.0135), ring(1e-4, 0.0145)], ["lens"] * 3)
    else:
        loft(drl, [ring(0.115, -0.0145), ring(0.085, -0.0155)], ["light_drl"])
    return body, head, drl, lens


def build(B_, detail=True):
    n = 20 if detail else 8
    parts = {}
    part = lambda k: parts.setdefault(k, Mesh())
    for sg, bezel, side in ((1, "red", "R"), (-1, "black", "L")):
        body, head, drl, lens = headlamp(sg, bezel, detail)
        for k, x in ((f"headlamp_{side}", body), (f"light_head_{side}", head), ("light_drl", drl), ("light_lens", lens)):
            part(k).add(x.v, x.f, x.m)
    # frente: intermitentes bajos y luces de gálibo
    for sg, side in ((1, "R"), (-1, "L")):
        disc(part("fittings"), F, sg * 0.885, 0.440, [(0.048, -0.003, "rubber"), (0.046, 0.005, "rubber"), (0.040, 0.005, "rubber"), (0.038, 0.0, "rubber")], n)
        # lámpara ámbar al fondo, reflector y tapa transparente
        disc(part("fittings"), F, sg * 0.885, 0.440, [(0.038, 0.001, "metal"), (0.022, -0.004, "metal"), (0.013, -0.004, "metal")], n)
        disc(part(f"light_ind_{side}"), F, sg * 0.885, 0.440, dome(0.014, 0.006, f"light_ind_{side}"), 10 if detail else 6)
        if detail:
            disc(part("light_lens"), F, sg * 0.885, 0.440, dome(0.038, 0.011, "lens"), n)
        disc(part("light_drl"), F, sg * 1.085, 3.015, dome(0.021, 0.020, "light_drl"), 10 if detail else 6)
        view, y = (O, 6.91) if sg > 0 else (N, 6.42)
        disc(part("fittings"), view, y, 1.150, [(0.062, -0.002, "metal"), (0.058, 0.010, "metal"), (0.046, 0.013, "metal")], n, 0.58)
        disc(part(f"light_ind_{side}"), view, y, 1.150, [(0.047, 0.011, f"light_ind_{side}"), (0.030, 0.019, f"light_ind_{side}"), (0, 0.021, f"light_ind_{side}")], n, 0.55)
        # grupo trasero: intermitente, freno/posición y marcha atrás, más catadióptrico
        bz = "black" if sg < 0 else "red"
        for z, k in ((1.020, f"light_ind_{side}"), (0.808, "light_tail"), (0.596, "light_reverse")):
            disc(part("fittings"), B, sg * 0.873, z, [(0.088, -0.004, bz), (0.086, 0.008, bz), (0.079, 0.012, bz), (0.070, 0.008, bz), (0.060, 0.001, "rubber"), (0.054, 0.001, "rubber")], 24 if detail else 10)
            disc(part(k), B, sg * 0.873, z, dome(0.057, 0.020, k), n)
        disc(part("fittings"), B, sg * 0.873, 0.425, [(0.044, -0.003, bz), (0.042, 0.006, bz), (0.034, 0.006, bz), (0.033, 0.0, bz)], n)
        disc(part("light_side"), B, sg * 0.873, 0.425, dome(0.032, 0.008, "light_tail"), n)
        disc(part("light_tail"), B, sg * 0.70, 4.27, dome(0.030, 0.028, "light_tail"), 10 if detail else 6)
    disc(part("fittings"), B, 0.495, 0.530, [(0.062, -0.013, "rubber"), (0.060, 0.004, "rubber"), (0.052, 0.004, "rubber")], n)
    disc(part("light_fog_rear"), B, 0.495, 0.530, dome(0.050, 0.016, "light_fog"), n)
    # luz de freno alta: rendija centrada en la cúpula
    disc(part("fittings"), B, 0.0, 4.155, [(0.215, -0.003, "rubber"), (0.212, 0.006, "rubber"), (0.205, 0.007, "rubber")], n, 0.13)
    disc(part("light_brake_high"), B, 0.0, 4.155, dome(0.200, 0.010, "light_brake"), n, 0.09)
    # pilotos laterales ámbar y tapas redondas de emergencia
    if detail:
        amber = [(N, 6.50, 0.81), (N, 4.84, 1.11), (N, 4.84, 0.82), (N, 3.10, 1.10), (N, 3.10, 0.82), (N, 0.76, 0.82), (N, -1.60, 0.325), (O, 6.64, 0.82), (O, 4.30, 0.82), (O, 2.40, 0.83), (O, 0.68, 0.85), (O, -1.72, 0.88)]
        for view, y, z in amber:
            disc(part("light_side"), view, y, z, dome(0.038, 0.011, "light_side"), 12, 0.42)
        for view, y, z in ((N, 6.515, 1.095), (N, 3.00, 1.095), (N, -0.845, 1.105)):
            disc(part("fittings"), view, y, z, [(0.052, -0.002, "metal"), (0.051, 0.003, "metal"), (0.045, 0.0045, "metal"), (0, 0.0045, "metal")], 18)
        for view, y, z in ((O, 7.88, 2.875), (N, 7.88, 2.875)):
            disc(part("fittings"), view, y, z, [(0.034, -0.002, "metal"), (0.033, 0.022, "metal"), (0.026, 0.028, "rubber"), (0.017, 0.031, "black"), (0, 0.037, "black")], 14)
        for view, y, z in ((O, 6.88, 0.300), (O, 7.72, 0.330), (O, -1.68, 0.365), (O, 1.98, 0.62), (O, -1.70, 2.09), (O, -1.42, 1.93)):
            disc(part("fittings"), view, y, z, [(0.040, -0.002, "rubber"), (0.039, 0.002, "rubber"), (0, 0.003, "rubber")], 12, 0.5)
    # matrículas: pilotos de placa trasera
        for x in (-0.30, 0.345):
            disc(part("fittings"), B, x, 0.530, [(0.040, -0.013, "rubber"), (0.036, 0.012, "rubber"), (0, 0.017, "rubber")], 10, 0.95)
    for k, m in ((k, m) for k, m in parts.items() if m.f):
        B_.object(k, m.v, m.f, m.m, "luces" if k.startswith("light") else "accesorios", smooth=40)
