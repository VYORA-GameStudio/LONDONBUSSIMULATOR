"""Escultura por volúmenes fundidos: elipsoides, miembros y telas con pliegues, convertidos en malla con OpenVDB."""
from contextlib import contextmanager

import numpy as np
import openvdb


class Clay:
    """Campo de distancias. Se añaden piezas y cada una se funde con lo anterior en un radio `k`."""

    def __init__(self, low, high, voxel):
        self.low, self.h = np.array(low, float), voxel
        shape = np.ceil((np.array(high) - self.low) / voxel).astype(int) + 1
        axes = [self.low[i] + voxel * np.arange(shape[i]) for i in range(3)]
        self.x, self.y, self.z = np.meshgrid(*axes, indexing="ij")
        self.d = np.full(shape, 9.0)

    def join(self, d, k):
        if k <= 0:
            self.d = np.minimum(self.d, d)
            return
        t = np.clip(.5 + .5 * (self.d - d) / k, 0, 1)
        self.d = self.d * (1 - t) + d * t - k * t * (1 - t)

    @contextmanager
    def seen(self, at=(0, 0, 0), turn=0.0, pitch=0.0):
        """Modela en otro sistema: origen en `at`, girado `turn` sobre Z y con el morro (+X local) levantado `pitch`."""
        old = self.x, self.y, self.z
        x, y, z = self.x - at[0], self.y - at[1], self.z - at[2]
        ca, sa = np.cos(turn), np.sin(turn)
        x, y = x * ca + y * sa, y * ca - x * sa
        ca, sa = np.cos(pitch), np.sin(pitch)
        self.x, self.y, self.z = x * ca + z * sa, y, z * ca - x * sa
        yield self
        self.x, self.y, self.z = old

    def ball(self, c, r, k=.03, turn=0.0, tilt=0.0):
        """Elipsoide de semiejes `r`; `turn` gira sobre Z y `tilt` inclina en el plano X-Z local."""
        x, y, z = self.x - c[0], self.y - c[1], self.z - c[2]
        ca, sa = np.cos(turn), np.sin(turn)
        x, y = x * ca + y * sa, y * ca - x * sa
        ca, sa = np.cos(tilt), np.sin(tilt)
        x, z = x * ca + z * sa, z * ca - x * sa
        q = np.sqrt((x / r[0]) ** 2 + (y / r[1]) ** 2 + (z / r[2]) ** 2)
        g = np.sqrt((x / r[0] ** 2) ** 2 + (y / r[1] ** 2) ** 2 + (z / r[2] ** 2) ** 2)
        self.join(q * (q - 1) / np.maximum(g, 1e-6), k)

    def carve(self, c, r, k=.01):
        """Vacía un elipsoide."""
        body, self.d = self.d, np.full(self.d.shape, 9.0)
        self.ball(c, r, 0)
        hole, self.d = -self.d, body
        t = np.clip(.5 - .5 * (self.d - hole) / k, 0, 1)
        self.d = self.d * (1 - t) + hole * t + k * t * (1 - t)

    def limb(self, points, radii, k=.03):
        """Miembro de tramos cónicos."""
        best = None
        for a, b, ra, rb in zip(points, points[1:], radii, radii[1:]):
            a, b = np.array(a, float), np.array(b, float)
            v = b - a
            t = np.clip(((self.x - a[0]) * v[0] + (self.y - a[1]) * v[1] + (self.z - a[2]) * v[2]) / v.dot(v), 0, 1)
            d = np.sqrt((self.x - a[0] - v[0] * t) ** 2 + (self.y - a[1] - v[1] * t) ** 2 + (self.z - a[2] - v[2] * t) ** 2) - ra - (rb - ra) * t
            best = d if best is None else np.minimum(best, d)
        self.join(best, k)

    def cloth(self, top, bottom, r0, r1, flat=.7, folds=7, depth=.02, k=.03, phase=0.0):
        """Faldón o manga colgante: tronco de cono aplastado con pliegues que crecen hacia el borde."""
        a, b = np.array(top, float), np.array(bottom, float)
        t = np.clip((self.z - a[2]) / (b[2] - a[2]), 0, 1)
        x, y = self.x - a[0] - (b[0] - a[0]) * t, (self.y - a[1] - (b[1] - a[1]) * t) / flat
        angle = np.arctan2(y, x)
        r = r0 + (r1 - r0) * t + depth * (.25 + .75 * t) * np.sin(folds * angle + phase + 1.3 * np.sin(4 * self.z + phase))
        d = (np.hypot(x, y) - r) * min(flat, 1)
        self.join(np.maximum(d, np.maximum(self.z - a[2], b[2] - self.z)), k)

    def box(self, c, r, k=.0, round_=.02):
        q = [np.abs(v - o) - s + round_ for v, o, s in zip((self.x, self.y, self.z), c, r)]
        out = np.sqrt(sum(np.maximum(v, 0) ** 2 for v in q)) + np.minimum(np.maximum(np.maximum(*q[:2]), q[2]), 0) - round_
        self.join(out, k)

    def rough(self, amount, seed=1):
        """Superficie modelada a pegotes."""
        r = np.random.default_rng(seed)
        for _ in range(3):
            f, p = r.uniform(18, 42, 3), r.uniform(0, 6, 3)
            self.d = self.d + amount / 3 * np.sin(f[0] * self.x + p[0] + 2 * np.sin(9 * self.z)) * np.sin(f[1] * self.y + p[1]) * np.sin(f[2] * self.z + p[2] + 2 * np.sin(7 * self.x))

    def into(self, m, mat, scale=1.0, at=(0, 0, 0), adaptivity=.25):
        grid = openvdb.FloatGrid(1.0)
        grid.copyFromArray(np.clip(self.d / self.h, -3, 3))
        points, tris, quads = grid.convertToPolygons(0.0, adaptivity)
        base = len(m.verts)
        m.verts += [tuple(p) for p in (points * self.h + self.low) * scale + np.array(at)]
        index = m._mat(mat)
        for f in [*tris.tolist(), *quads.tolist()]:
            m.faces.append(tuple(base + i for i in reversed(f)))
            m.mats.append(index)
            m.smooth.append(True)
