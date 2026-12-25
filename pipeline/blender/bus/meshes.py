"""Utilidades de malla: de listas a objetos de Blender, cuerpos de revolución, tubos y cajas."""
import bpy
import numpy as np
from mathutils import Vector

from materials import ALIAS, CLEAN_UV, PALETTE, palette_uv


class Builder:
    def __init__(self, mats, root):
        self.mats, self.root, self.cols = mats, root, {}

    def collection(self, name):
        if name not in self.cols:
            c = bpy.data.collections.new(name)
            self.root.children.link(c)
            self.cols[name] = c
        return self.cols[name]

    def object(self, name, v, f, m, col, uv=None, n=None, origin=(0, 0, 0), smooth=None, parent=None):
        """`m`: material o lista por cara. `n`: normales por vértice. `smooth`: ángulo en grados."""
        o = np.array(origin, float)
        me = bpy.data.meshes.new(name)
        me.from_pydata([tuple(p) for p in np.asarray(v, float) - o], [], [tuple(int(i) for i in q) for q in f])
        raw = [m] * len(f) if isinstance(m, str) else list(m)
        names = ["interior" if x in PALETTE else ALIAS.get(x, x) for x in raw]
        used = list(dict.fromkeys(names))
        for x in used:
            me.materials.append(self.mats[x])
        me.polygons.foreach_set("material_index", [used.index(x) for x in names])
        if uv is not None:
            layer = me.uv_layers.new(name="UVMap")
            li = np.empty(len(me.loops), int)
            me.loops.foreach_get("vertex_index", li)
            layer.data.foreach_set("uv", np.asarray(uv, float)[li].ravel())
        else:
            layer = me.uv_layers.new(name="UVMap")
            cells = [palette_uv(x) if x in PALETTE else CLEAN_UV for x in raw]
            layer.data.foreach_set("uv", [c for q, u in zip(f, cells) for _ in q for c in u])
        if n is not None:
            me.polygons.foreach_set("use_smooth", [True] * len(f))
            me.normals_split_custom_set_from_vertices([tuple(x) for x in n])
        elif smooth is not None:
            me.shade_smooth()
            me.set_sharp_from_angle(angle=np.radians(smooth))
        if n is None:
            me.validate()
        me.update()
        ob = bpy.data.objects.new(name, me)
        ob.location = o
        if parent:
            ob.parent = parent
            ob.location = o - np.array(parent.location)
        self.collection(col).objects.link(ob)
        return ob

    def empty(self, name, origin, col):
        ob = bpy.data.objects.new(name, None)
        ob.empty_display_size = 0.2
        ob.location = origin
        self.collection(col).objects.link(ob)
        return ob


class Mesh:
    """Acumulador sencillo para piezas hechas a mano."""

    def __init__(self):
        self.v, self.f, self.m = [], [], []

    def add(self, v, f, m):
        i = len(self.v)
        self.v += [tuple(map(float, p)) for p in v]
        self.f += [tuple(int(j) + i for j in q) for q in f]
        self.m += [m] * len(f) if isinstance(m, str) else list(m)
        return self

    def box(self, a, b, m, bevel=0.0):
        (x0, y0, z0), (x1, y1, z1) = np.minimum(a, b), np.maximum(a, b)
        if bevel:
            return self.rbox((x0, y0, z0), (x1, y1, z1), m, bevel)
        v = [(x, y, z) for z in (z0, z1) for y in (y0, y1) for x in (x0, x1)]
        return self.add(v, [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)], m)

    def rbox(self, a, b, m, r):
        """Caja achaflanada (26 caras)."""
        a, b = np.array(a, float), np.array(b, float)
        r = min(r, (b - a).min() * 0.45)
        v, idx = [], {}
        for ix in (0, 1):
            for iy in (0, 1):
                for iz in (0, 1):
                    c = np.where([ix, iy, iz], b - r, a + r)
                    s = np.where([ix, iy, iz], 1, -1)
                    for ax in range(3):
                        p = c.copy()
                        p[ax] += s[ax] * r
                        idx[(ix, iy, iz, ax)] = len(v)
                        v.append(p)
        f = []
        for ax in range(3):
            o1, o2 = [i for i in range(3) if i != ax]
            for s in (0, 1):
                q = []
                for u, w in ((0, 0), (1, 0), (1, 1), (0, 1)):
                    k = [0, 0, 0]
                    k[ax], k[o1], k[o2] = s, u, w
                    q.append(idx[(*k, ax)])
                f.append(q)
            for u in (0, 1):  # aristas paralelas a ax
                for w in (0, 1):
                    k0, k1 = [0, 0, 0], [0, 0, 0]
                    k0[o1] = k1[o1] = u
                    k0[o2] = k1[o2] = w
                    k1[ax] = 1
                    f.append([idx[(*k0, o1)], idx[(*k1, o1)], idx[(*k1, o2)], idx[(*k0, o2)]])
        for ix in (0, 1):
            for iy in (0, 1):
                for iz in (0, 1):
                    f.append([idx[(ix, iy, iz, ax)] for ax in range(3)])
        v = np.array(v)
        c = (a + b) / 2
        out = []
        for q in f:
            p = v[q]
            n = np.cross(p[1] - p[0], p[2] - p[0])
            out.append(q if n @ (p.mean(0) - c) > 0 else q[::-1])
        return self.add(v, out, m)

    def lathe(self, prof, n, m, center=(0, 0, 0), axis=0, sign=1):
        """Revolución de [(distancia al centro en el eje, radio), ...]; `m` puede ser lista por tramo."""
        prof = np.array(prof, float)
        t = np.arange(n) / n * 2 * np.pi
        k = len(prof)
        P = np.zeros((k, n, 3))
        u, w = [(1, 2), (2, 0), (0, 1)][axis]
        P[..., axis] = sign * prof[:, None, 0]
        P[..., u] = prof[:, None, 1] * np.cos(t)
        P[..., w] = prof[:, None, 1] * np.sin(t)
        f, ms = [], []
        for i in range(k - 1):
            for j in range(n):
                a, b = i * n + j, i * n + (j + 1) % n
                q = (a, b, b + n, a + n) if sign > 0 else (a, a + n, b + n, b)
                if prof[i, 1] < 1e-6:
                    q = tuple(x for x in q if x != b)
                elif prof[i + 1, 1] < 1e-6:
                    q = tuple(x for x in q if x != b + n)
                f.append(q)
                ms.append(m if isinstance(m, str) else m[i])
        return self.add(P.reshape(-1, 3) + np.array(center), f, ms)

    def tube(self, path, r, m, n=8, cap=True):
        """Tubo por una polilínea, con marco de transporte paralelo."""
        p = np.array(path, float)
        T = np.gradient(p, axis=0)
        T /= np.linalg.norm(T, axis=1, keepdims=True)
        u = np.cross(T[0], (0, 0, 1) if abs(T[0][2]) < 0.9 else (1, 0, 0))
        u /= np.linalg.norm(u)
        a = np.arange(n) / n * 2 * np.pi
        V = []
        for i in range(len(p)):
            u = u - T[i] * (u @ T[i])
            u /= np.linalg.norm(u)
            w = np.cross(T[i], u)
            V.append(p[i] + r * (np.cos(a)[:, None] * u + np.sin(a)[:, None] * w))
        f = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(len(p) - 1) for j in range(n)]
        if cap:
            f += [tuple(range(n))[::-1], tuple((len(p) - 1) * n + j for j in range(n))]
        return self.add(np.vstack(V), f, m)

    def mirrored(self):
        """Copia reflejada en x."""
        o = Mesh()
        o.add([(-x, y, z) for x, y, z in self.v], [f[::-1] for f in self.f], self.m)
        return o

    def moved(self, d):
        o = Mesh()
        o.add([tuple(np.add(p, d)) for p in self.v], self.f, self.m)
        return o


def bend(pts, r, n=5):
    """Redondea las esquinas de una polilínea 3D."""
    pts = [Vector(p) for p in pts]
    out = [pts[0]]
    for a, b, c in zip(pts, pts[1:], pts[2:]):
        u, w = (a - b).normalized(), (c - b).normalized()
        d = min(r, (a - b).length * 0.45, (c - b).length * 0.45)
        p, q = b + u * d, b + w * d
        out += [p * (1 - t) ** 2 + b * 2 * t * (1 - t) + q * t * t for t in (i / n for i in range(n + 1))]
    return [tuple(p) for p in out + [pts[-1]]]
