"""Ruedas: neumático con canales, llanta, tuercas y buje. Medidas de neumático oficiales."""
import numpy as np

import surface as S
from meshes import Mesh

RIM = 0.2858  # llanta de 22,5 pulgadas


def tyre_profile(R, half, grooves=True):
    """(desplazamiento hacia fuera, radio) desde el talón interior al exterior."""
    side = [(0.72, RIM - 0.004), (0.84, RIM + 0.012), (0.955, RIM + 0.048), (0.985, RIM + 0.052), (1.0, RIM + 0.075), (0.985, RIM + 0.079), (1.0, (R + RIM) / 2 + 0.004), (0.965, R - 0.045), (0.90, R - 0.020), (0.80, R - 0.005)]
    tread = []
    g, d = 0.0055, 0.011
    for c in (0.56, 0.19, -0.19, -0.56) if grooves else ():
        c *= half
        tread += [(c + g, R - 0.0008), (c + g * 0.7, R - d), (c - g * 0.7, R - d), (c - g, R - 0.0008)]
    if grooves:
        tread[7:7] = []
        tread.insert(8, (0.0, R))
    else:
        tread = [(0.0, R)]
    out = [(x * half, r) for x, r in side]
    return [(-x, r) for x, r in out] + [(x, r) for x, r in tread[::-1]] + out[::-1]


def wheel(front, sign, seg=44, detail=True):
    """Rueda con el eje en el origen; `sign` = lado (-1 acera). Las traseras son gemelas."""
    m = Mesh()
    R = S.R_FRONT if front else S.R_REAR
    half = 0.1575 if front else 0.1375
    m.lathe(tyre_profile(R, half, detail), seg, "tyre", axis=0, sign=sign)
    h = half
    if front:
        rim = [(0.76 * h, RIM - 0.008), (0.80 * h, RIM + 0.012), (0.77 * h, RIM + 0.014), (0.70 * h, RIM - 0.004), (0.045, RIM - 0.016), (0.040, 0.262), (0.082, 0.232), (0.094, 0.206)]
        ring, hub = 0.104, [(0.104, 0.140), (0.118, 0.136), (0.132, 0.118), (0.134, 0.074), (0.156, 0.066), (0.160, 0.040), (0.160, 0.0)]
    else:
        rim = [(0.76 * h, RIM - 0.008), (0.80 * h, RIM + 0.012), (0.77 * h, RIM + 0.014), (0.70 * h, RIM - 0.004), (0.02, RIM - 0.016), (-0.075, 0.262), (-0.100, 0.236), (-0.090, 0.206)]
        ring, hub = -0.080, [(-0.080, 0.140), (0.010, 0.134), (0.030, 0.112), (0.034, 0.066), (0.052, 0.060), (0.054, 0.036), (0.054, 0.0)]
    m.lathe(rim, seg, "rim", axis=0, sign=sign)
    m.lathe([(rim[-1][0], 0.206), (ring, 0.204), (ring, 0.140)], seg, "metal", axis=0, sign=sign)
    m.lathe(hub, 24 if detail else 10, "rubber", axis=0, sign=sign)
    if not front:
        inner = tyre_profile(R, half, False)
        m.add(*_shift(inner, seg // 2, sign, -0.310), "tyre")
    m.lathe([(-0.8 * h, RIM), (-0.8 * h, 0.0)], 16, "rubber", axis=0, sign=sign)
    if detail:
        for i in range(10):
            a = 2 * np.pi * (i + 0.5) / 10
            c = (0, 0.171 * np.cos(a), 0.171 * np.sin(a))
            k = Mesh().lathe([(ring, 0.0165), (ring + 0.005, 0.0165), (ring + 0.005, 0.0125), (ring + 0.021, 0.0120), (ring + 0.024, 0.0)], 6, "metal", c, 0, sign)
            m.add(k.v, k.f, k.m)
            r0 = 0.247 if front else 0.250
            x = 0.0635 if front else -0.0870
            c = (0, r0 * np.cos(a + 0.31), r0 * np.sin(a + 0.31))
            k = Mesh().lathe([(x, 0.017), (x + 0.0025, 0.0)], 8, "rubber", c, 0, sign)
            m.add(k.v, k.f, k.m)
    return m


def _shift(prof, seg, sign, dx):
    k = Mesh().lathe([(x + dx, r) for x, r in prof], seg, "tyre", axis=0, sign=sign)
    return k.v, k.f


def build(B, detail=True):
    seg = 44 if detail else 20
    for name, sign, y in (("FL", -1, S.WHEELBASE), ("FR", 1, S.WHEELBASE), ("RL", -1, 0.0), ("RR", 1, 0.0)):
        front = name[0] == "F"
        x = sign * ((1.222 - 0.1575) if front else (1.222 - 0.1375))
        o = np.array([x, y, S.R_FRONT if front else S.R_REAR])
        m = wheel(front, sign, seg, detail)
        parent = B.empty(f"steer_{name}", o, "ruedas") if front else None
        B.object(f"wheel_{name}", np.array(m.v) + o, m.f, m.m, "ruedas", origin=o, smooth=35, parent=parent)
