"""Superficie continua de la carrocería (solo numpy, sin Blender).

Todo el exterior se dibuja en una carta plana (s, v) y se proyecta sobre esta superficie:
  s  recorre el perímetro: lateral de acera, trasera, lateral del conductor, frente.
  v  sube desde el suelo; coincide con z hasta 3,15 m y después sigue la curva del techo.
Ejes: +y hacia el morro, +x lado del conductor (offside), z arriba, metros.
El origen está en el suelo, en el centro del eje trasero.
"""
import numpy as np

# Cotas oficiales (contrato TfL-Wrightbus, anexo de fabricación, rev. D)
FRONT, REAR, HALF, HEIGHT, WHEELBASE = 8.611, -2.621, 1.260, 4.420, 6.0
R_FRONT = 0.4748  # 315/60 R22,5
R_REAR = 0.4783  # 275/70 R22,5

# Estimadas con fotografía calibrada (véase docs/etapa-1/autobus.md)
W = 1.250  # semiancho de chapa; los pasos de rueda sobresalen hasta HALF
CROWN = 4.385  # techo sin el pod
ZB = 3.15  # donde empieza a cerrarse la sección
YR, YF = -0.95, 7.0  # límites del costado recto
Y0 = 2.70  # corte de la carta, en el costado de la acera


def _ray(a, p, q):
    """Punto de |X|^p + |Y|^q = 1 en la dirección a (radianes); suave en todo el arco."""
    a = np.asarray(a, float)
    c, s = np.abs(np.cos(a)), np.abs(np.sin(a))
    lo, hi = np.zeros_like(c), np.full_like(c, 1.6)
    for _ in range(46):
        m = (lo + hi) / 2
        big = (m * c) ** p + (m * s) ** q > 1
        hi = np.where(big, m, hi)
        lo = np.where(big, lo, m)
    r = (lo + hi) / 2
    return r * c, r * s


def _arc_table(sx, sy, p, q, n=1200):
    a = np.linspace(0, np.pi / 2, n)
    x, y = _ray(a, p, q)
    d = np.hypot(np.diff(x * sx), np.diff(y * sy))
    return a, np.r_[0, np.cumsum(d)]


_AV, _LV = _arc_table(W, CROWN - ZB, 2.6, 6.0)  # sección transversal
VMAX = ZB + _LV[-1]
_AR, _LR = _arc_table(W, YR - REAR, 4.8, 7.0)
_AF, _LF = _arc_table(W, FRONT - YF, 4.0, 7.0)
LR, LF = _LR[-1], _LF[-1]  # medio perímetro de cada extremo
S1 = Y0 - YR  # fin del costado de acera
S2 = S1 + 2 * LR  # fin de la trasera
S3 = S2 + (YF - YR)  # fin del costado del conductor
S4 = S3 + 2 * LF  # fin del frente
SMAX = S4 + (YF - Y0)
S_REAR_C, S_FRONT_C = S1 + LR, S3 + LF


def section(v):
    """v -> (fracción de semiancho 0..1, z)."""
    v = np.asarray(v, float)
    a = np.interp(v - ZB, _LV, _AV)
    x, y = _ray(a, 2.6, 6.0)
    up = v > ZB
    return np.where(up, x, 1.0), np.where(up, ZB + y * (CROWN - ZB), v)


_VT = np.linspace(0.0, VMAX, 2400)
_ZT = section(_VT)[1]


def v_of_z(z):
    return np.interp(z, _ZT, _VT)


def _front_profile():
    z = np.array([0.0, 0.30, 0.55, 0.85, 1.32, 1.88, 2.36, 2.85, 3.19, 3.53, 3.87, 4.12])
    y = np.array([8.585, 8.598, 8.609, 8.611, 8.601, 8.580, 8.562, 8.547, 8.505, 8.430, 8.340, 8.270])
    zz = np.linspace(0, 4.2, 841)
    yy = np.interp(zz, z, y)
    k = np.exp(-0.5 * (np.arange(-60, 61) / 22.0) ** 2)
    k /= k.sum()
    pad = np.r_[2 * yy[0] - yy[60:0:-1], yy, 2 * yy[-1] - yy[-2:-62:-1]]
    ys = np.convolve(pad, k, "valid")
    return zz, ys + (FRONT - ys.max())


_ZF, _YFP = _front_profile()


def front_y(z):
    base = np.interp(z, _ZF, _YFP) - YF
    h = np.clip((z - 3.87) / (CROWN - 3.87), 0, 1)
    return YF + base * (1 - h**2.3) ** (1 / 2.3)


def rear_y(z):
    low = 0.14 * np.clip((2.75 - z) / 2.45, 0, 1.2) ** 2.2
    h = np.clip((z - 2.75) / (CROWN - 2.75), 0, 1)
    return YR + (REAR - YR + low) * (1 - h**2.2) ** (1 / 2.2)


def _blend(v, a, b, lo, hi):
    t = np.clip((v - a) / (b - a), 0, 1)
    return lo + (hi - lo) * t * t * (3 - 2 * t)


def base(s, v):
    """Posición sobre la superficie sin relieve. Admite vectores."""
    s, v = np.broadcast_arrays(np.asarray(s, float) % SMAX, np.asarray(v, float))
    f, z = section(v)
    w = W * f
    x, y = np.empty_like(z), np.empty_like(z)
    near1, near2, off = s <= S1, s >= S4, (s >= S2) & (s <= S3)
    x[near1], y[near1] = -w[near1], Y0 - s[near1]
    x[near2], y[near2] = -w[near2], YF - (s[near2] - S4)
    x[off], y[off] = w[off], YR + s[off] - S2
    m = (s > S1) & (s < S2)
    if m.any():
        t = s[m] - S1
        side = np.where(t < LR, -1.0, 1.0)
        a = np.interp(np.where(t < LR, t, 2 * LR - t), _LR, _AR)
        cx, cy = _ray(a, _blend(v[m], 2.9, 4.7, 4.8, 2.3), _blend(v[m], 2.9, 4.7, 7.0, 2.4))
        x[m], y[m] = side * w[m] * cx, YR + (rear_y(z[m]) - YR) * cy
    m = (s > S3) & (s < S4)
    if m.any():
        t = s[m] - S3
        side = np.where(t < LF, 1.0, -1.0)
        a = np.interp(np.where(t < LF, t, 2 * LF - t), _LF, _AF)
        cx, cy = _ray(a, _blend(v[m], 3.0, 4.6, 4.0, 2.4), _blend(v[m], 3.0, 4.6, 7.0, 2.6))
        x[m], y[m] = side * w[m] * cx, YF + (front_y(z[m]) - YF) * cy
    return np.stack([x, y, z], -1)


def normal(s, v, func=base, h=2e-3):
    s, v = np.broadcast_arrays(np.asarray(s, float), np.asarray(v, float))
    vv = np.minimum(v, VMAX - 2.1 * h)
    ds = func(s + h, vv) - func(s - h, vv)
    dv = func(s, vv + h) - func(s, vv - h)
    n = np.cross(ds, dv)
    return n / np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-12)


# --------------------------------------------------------- vistas -> carta
def _tab(s0, s1, axis):
    """Tabla s -> coordenada a la altura de referencia (z = 1,5 m) para invertirla."""
    s = np.linspace(s0, s1, 6000)
    return s, base(s, np.full_like(s, 1.5))[:, axis]


def _solve(guess, v, axis, target, span):
    """Bisección de s para que la coordenada `axis` valga `target` a la altura v."""
    lo, hi = guess - span, guess + span
    flo = base(lo, v)[..., axis] - target
    for _ in range(44):
        m = (lo + hi) / 2
        fm = base(m, v)[..., axis] - target
        same = np.sign(fm) == np.sign(flo)
        lo, hi = np.where(same, m, lo), np.where(same, hi, m)
    return (lo + hi) / 2


def near(y, z):
    """Vista lateral de la acera (x < 0) -> (s, v). Continúa por las esquinas."""
    y, z = np.broadcast_arrays(np.asarray(y, float), np.asarray(z, float))
    v = v_of_z(z)
    s = np.where(y <= Y0, Y0 - y, SMAX - (y - Y0))
    out = s.copy()
    for m, c, e in ((y < YR, S1 + LR / 2, LR / 2), (y > YF, S4 - LF / 2, LF / 2)):
        if m.any():
            out[m] = _solve(np.full(m.sum(), c), v[m], 1, y[m], e)
    return np.stack([out, v], -1)


def off(y, z):
    """Vista lateral del conductor (x > 0) -> (s, v)."""
    y, z = np.broadcast_arrays(np.asarray(y, float), np.asarray(z, float))
    v = v_of_z(z)
    out = S2 + (y - YR)
    for m, c, e in ((y < YR, S2 - LR / 2, LR / 2), (y > YF, S3 + LF / 2, LF / 2)):
        if m.any():
            out[m] = _solve(np.full(m.sum(), c), v[m], 1, y[m], e)
    return np.stack([out, v], -1)


def front(x, z):
    x, z = np.broadcast_arrays(np.asarray(x, float), np.asarray(z, float))
    v = v_of_z(z)
    return np.stack([_solve(np.full(x.shape, S_FRONT_C), v, 0, x, LF), v], -1)


def rear(x, z):
    x, z = np.broadcast_arrays(np.asarray(x, float), np.asarray(z, float))
    v = v_of_z(z)
    return np.stack([_solve(np.full(x.shape, S_REAR_C), v, 0, x, LR), v], -1)


def skirt(s):
    """Altura del borde inferior; sube en los extremos por el ángulo de ataque de 7°."""
    y = base(s, np.full(np.shape(s), 0.5))[..., 1]
    up = lambda d: d * d * (3 - 2 * d)
    f = up(np.clip((y - 7.25) / (FRONT - 7.25), 0, 1)) * 0.088
    r = up(np.clip((-1.15 - y) / (2.55 - 1.15), 0, 1)) * 0.085
    return 0.240 + f + r
