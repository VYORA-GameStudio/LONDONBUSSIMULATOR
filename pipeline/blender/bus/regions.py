"""Zonas de la carrocería: contornos de cristales, puertas, juntas y rejillas sobre la carta (s, v).

Cada zona se describe en la vista natural (lateral, frontal o trasera) en metros. La última
zona que contiene un punto manda. Las cotas de este fichero son estimadas con fotografía.
"""
from dataclasses import dataclass, field
from typing import Callable

import numpy as np

import surface as S

# Alturas en «metros de foto»: H() las lleva a la escala oficial de 4.420 mm (ver autobus.md)
SILL, TOP, OTOP = 1.33, 2.385, 2.195  # ventanas bajas: base, techo acera, techo conductor
USILL, UTOP = 3.31, 3.985  # ventanas altas
EPS = 0.0012  # flecha máxima admitida al trocear un contorno


@dataclass
class Region:
    name: str
    poly: np.ndarray  # contorno (n, 2) en la carta
    mat: str
    obj: str = "body"
    off: float = 0.0  # relieve constante, m (negativo hacia dentro)
    disp: Callable | None = None  # relieve suave f(P, s, v)
    back: float = 0.0  # canto hacia dentro en el borde del objeto
    wall: str | None = None  # material de los cantos
    extra: list = field(default_factory=list)  # líneas interiores para teselar


def H(z):
    z = np.asarray(z, float)
    return z - 0.0195 * np.maximum(z - 0.9, 0)


def near(y, z):
    return S.near(y, H(z))


def off(y, z):
    return S.off(y, H(z))


def front(x, z):
    return S.front(x, H(z))


def rear(x, z):
    return S.rear(x, H(z))


# ------------------------------------------------------------------ geometría 2D
def rounded(pts, radii, step=0.35):
    """Polígono con esquinas redondeadas. `radii`: número o lista por vértice."""
    pts = [np.array(p, float) for p in pts]
    n = len(pts)
    r = [radii] * n if np.isscalar(radii) else radii
    out = []
    for i in range(n):
        a, b, c = pts[i - 1], pts[i], pts[(i + 1) % n]
        if r[i] <= 0:
            out.append(b)
            continue
        u, w = (a - b) / np.linalg.norm(a - b), (c - b) / np.linalg.norm(c - b)
        ang = np.arccos(np.clip(u @ w, -1, 1))
        d = min(r[i] / np.tan(ang / 2), 0.49 * np.linalg.norm(a - b), 0.49 * np.linalg.norm(c - b))
        rr = d * np.tan(ang / 2)
        ctr = b + (u + w) / np.linalg.norm(u + w) * rr / np.sin(ang / 2)
        p0, p1 = b + u * d - ctr, b + w * d - ctr
        a0 = np.arctan2(p0[1], p0[0])
        da = (np.arctan2(p1[1], p1[0]) - a0 + np.pi) % (2 * np.pi) - np.pi
        k = max(2, int(np.ceil(abs(da) / step)))
        out += [ctr + rr * np.array([np.cos(a0 + da * t / k), np.sin(a0 + da * t / k)]) for t in range(k + 1)]
    return np.array(out)


def rect(a0, b0, a1, b1, r=0.0):
    return rounded([(a0, b0), (a1, b0), (a1, b1), (a0, b1)], r)


def circle(a, b, r, n=20, ry=None):
    t = np.linspace(0, 2 * np.pi, n, endpoint=False)
    return np.stack([a + r * np.cos(t), b + (ry or r) * np.sin(t)], -1)


def spline(pts, step=0.08):
    """Catmull-Rom centrípeta por los puntos dados."""
    p = np.array(pts, float)
    p = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
    out = []
    for i in range(1, len(p) - 2):
        a, b, c, d = p[i - 1 : i + 3]
        k = max(2, int(np.linalg.norm(c - b) / step))
        for t in np.arange(k) / k:
            t0, t1 = 0, np.linalg.norm(b - a) ** 0.5
            t2 = t1 + np.linalg.norm(c - b) ** 0.5
            t3 = t2 + np.linalg.norm(d - c) ** 0.5
            u = t1 + (t2 - t1) * t
            A1 = (t1 - u) / (t1 - t0) * a + (u - t0) / (t1 - t0) * b
            A2 = (t2 - u) / (t2 - t1) * b + (u - t1) / (t2 - t1) * c
            A3 = (t3 - u) / (t3 - t2) * c + (u - t2) / (t3 - t2) * d
            B1 = (t2 - u) / (t2 - t0) * A1 + (u - t0) / (t2 - t0) * A2
            B2 = (t3 - u) / (t3 - t1) * A2 + (u - t1) / (t3 - t1) * A3
            out.append((t2 - u) / (t2 - t1) * B1 + (u - t1) / (t2 - t1) * B2)
    out.append(p[-2])
    return np.array(out)


# ------------------------------------------------------------- vista -> carta
def unwrap(c):
    c = c.copy()
    for i in range(1, len(c)):
        while c[i, 0] - c[i - 1, 0] > S.SMAX / 2:
            c[i, 0] -= S.SMAX
        while c[i, 0] - c[i - 1, 0] < -S.SMAX / 2:
            c[i, 0] += S.SMAX
    return c


def refine(c, closed=True, eps=EPS):
    """Trocea los tramos hasta que la cuerda se pegue a la superficie."""
    out = []
    n = len(c)
    for i in range(n if closed else n - 1):
        a, b = c[i], c[(i + 1) % n]
        k = 1
        while k < 64:
            t = np.linspace(0, 1, k + 1)[:, None]
            q = a + (b - a) * t
            P, M = S.base(q[:, 0], q[:, 1]), S.base((q[:-1, 0] + q[1:, 0]) / 2, (q[:-1, 1] + q[1:, 1]) / 2)
            if np.linalg.norm((P[:-1] + P[1:]) / 2 - M, axis=1).max() < eps:
                break
            k *= 2
        out += [a + (b - a) * t for t in np.arange(k) / k]
    if not closed:
        out.append(c[-1])
    return np.array(out)


def chart(view, pts, step=0.12):
    """Lleva un contorno de una vista a la carta, troceando para no perder las curvas."""
    pts = np.array(pts, float)
    out = []
    for i in range(len(pts)):
        a, b = pts[i], pts[(i + 1) % len(pts)]
        curved = view in (front, rear) or max(a[0], b[0]) > S.YF or min(a[0], b[0]) < S.YR or max(a[1], b[1]) > S.ZB
        k = max(1, int(np.ceil(np.linalg.norm(b - a) / step))) if curved else 1
        out += [a + (b - a) * t / k for t in range(k)]
    out = np.array(out)
    return unwrap(view(out[:, 0], out[:, 1]))


def line(view, pts, width=0.007, step=0.12):
    """Junta: franja estrecha a lo largo de una polilínea de la vista."""
    pts = np.array(pts, float)
    seg = np.concatenate([np.linspace(pts[i], pts[i + 1], max(1, int(np.ceil(np.linalg.norm(pts[i + 1] - pts[i]) / step))) + 1)[(1 if i else 0) :] for i in range(len(pts) - 1)])
    c = unwrap(view(seg[:, 0], seg[:, 1]))
    keep = [0]
    for i in range(1, len(c) - 1):  # quita puntos alineados
        u, w = c[i] - c[keep[-1]], c[i + 1] - c[i]
        if abs(u[0] * w[1] - u[1] * w[0]) > 2e-5 * 1 or np.linalg.norm(u) > 0.3 and view in (front, rear):
            keep.append(i)
    c = c[keep + [len(c) - 1]]
    t = np.gradient(c, axis=0)
    t /= np.linalg.norm(t, axis=1, keepdims=True)
    n = np.stack([-t[:, 1], t[:, 0]], -1) * width / 2
    return np.vstack([c + n, (c - n)[::-1]])


# ---------------------------------------------------------------- pasos de rueda
def arch_outline(yc, which, lift=0.0, n=30):
    """Contorno del hueco (`in`) o de la aleta (`out`), hasta por debajo de la chapa."""
    c, r = ((0.480, 0.560) if which == "in" else (0.545, 0.655))
    r += lift
    t = np.linspace(-0.62, np.pi + 0.62, n)
    p = np.stack([yc + r * np.cos(t), c + r * np.sin(t)], -1)
    p = p[p[:, 1] > 0.10]
    return np.vstack([[p[0, 0], 0.05], p, [p[-1, 0], 0.05]])
