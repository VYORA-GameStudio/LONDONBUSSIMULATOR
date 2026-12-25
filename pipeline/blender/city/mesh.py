"""Constructor de mallas para arquitectura: molduras, muros con huecos, sillares y piezas torneadas.

Fachada local: X a lo largo, Z hacia arriba y el exterior hacia -Y. Metros. UV por caja, a escala constante.
"""
import math

import bpy
from mathutils import Matrix, Vector

UV_SPAN = 128  # metros que caben en 0..1: así las UV se cuantizan a 16 bits (2 mm)


class Mesh:
    flat_blocks = False  # versión lejana: sillares sin bisel

    def __init__(self):
        self.verts, self.faces, self.mats, self.names, self.smooth = [], [], [], [], []

    def _mat(self, name):
        if name not in self.names:
            self.names.append(name)
        return self.names.index(name)

    def face(self, points, mat, smooth=False):
        base = len(self.verts)
        self.verts += [tuple(p) for p in points]
        self.faces.append(tuple(range(base, base + len(points))))
        self.mats.append(self._mat(mat))
        self.smooth.append(smooth)

    def grid(self, rows, mat, close=False, flip=False, smooth=True):
        """Une filas de puntos con el mismo número de elementos; comparte vértices para suavizar."""
        base, n = len(self.verts), len(rows[0])
        for row in rows:
            self.verts += [tuple(p) for p in row]
        m = self._mat(mat)
        for r in range(len(rows) - 1):
            for c in range(n if close else n - 1):
                a, b = base + r * n + c, base + r * n + (c + 1) % n
                quad = (a, b, b + n, a + n)
                self.faces.append(quad[::-1] if flip else quad)
                self.mats.append(m)
                self.smooth.append(smooth)

    def box(self, x0, x1, y0, y1, z0, z1, mat, skip=""):
        """Caja; `skip` omite caras no visibles: f(rente) b(atrás) l r t(echo) d(ebajo)."""
        p = lambda x, y, z: (x, y, z)  # noqa: E731
        sides = {
            "f": [p(x0, y0, z0), p(x1, y0, z0), p(x1, y0, z1), p(x0, y0, z1)],
            "b": [p(x1, y1, z0), p(x0, y1, z0), p(x0, y1, z1), p(x1, y1, z1)],
            "l": [p(x0, y1, z0), p(x0, y0, z0), p(x0, y0, z1), p(x0, y1, z1)],
            "r": [p(x1, y0, z0), p(x1, y1, z0), p(x1, y1, z1), p(x1, y0, z1)],
            "t": [p(x0, y0, z1), p(x1, y0, z1), p(x1, y1, z1), p(x0, y1, z1)],
            "d": [p(x0, y1, z0), p(x1, y1, z0), p(x1, y0, z0), p(x0, y0, z0)],
        }
        for key, points in sides.items():
            if key not in skip:
                self.face(points, mat)

    def sweep(self, profile, path, mat, closed=False, caps=True, step=0.0):
        """Barre un perfil [(saliente, z)] por una línea en planta [(x, y)], con ingletes en las esquinas.

        El exterior queda a la derecha del avance: de izquierda a derecha para una fachada hacia -Y.
        """
        if step:
            dense = []
            ends = path + path[:1] if closed else path
            for (ax, ay), (bx, by) in zip(ends, ends[1:]):
                n = max(1, round(math.hypot(bx - ax, by - ay) / step))
                dense += [(ax + (bx - ax) * i / n, ay + (by - ay) * i / n) for i in range(n)]
            path = dense if closed else dense + [path[-1]]
        points = [Vector(p) for p in path]
        n, rows = len(points), []
        for i, p in enumerate(points):
            before = (p - points[i - 1]).normalized() if closed or i else None
            after = (points[(i + 1) % n] - p).normalized() if closed or i < n - 1 else None
            before, after = before or after, after or before
            na, nb = Vector((before.y, -before.x)), Vector((after.y, -after.x))
            miter = (na + nb) / max(0.2, 1 + na.dot(nb))
            rows.append([(p.x + miter.x * d, p.y + miter.y * d, z) for d, z in profile])
        for i in range(n if closed else n - 1):
            a, b = rows[i], rows[(i + 1) % n]
            for j in range(len(profile) - 1):
                self.face([a[j], b[j], b[j + 1], a[j + 1]], mat)
        if caps and not closed:
            self.face(rows[0][::-1], mat)
            self.face(rows[-1], mat)

    def lathe(self, profile, center, mat, seg=16, flat=False, cap=False):
        x, y = center
        rows = [[(x + r * math.cos(2 * math.pi * k / seg), y + r * math.sin(2 * math.pi * k / seg), z) for k in range(seg)] for r, z in profile]
        if flat:
            for a, b in zip(rows, rows[1:]):
                self.grid([a, b], mat, close=True)
        else:
            self.grid(rows, mat, close=True)
        if cap:
            self.face(rows[-1], mat)

    def wall(self, x0, x1, z0, z1, y, openings, mat, cell=1.1):
        """Muro liso con huecos (x0, x1, z0, z1[, 'arco']), dividido para que la oclusión tenga resolución."""
        def cuts(lo, hi, marks):
            values = sorted({lo, hi, *(m for m in marks if lo < m < hi)})
            out = []
            for a, b in zip(values, values[1:]):
                n = max(1, math.ceil((b - a) / cell - 1e-6))
                out += [a + (b - a) * i / n for i in range(n)]
            return out + [hi]
        xs = cuts(x0, x1, [v for o in openings for v in o[:2]])
        zs = cuts(z0, z1, [v for o in openings for v in o[2:4]])
        for a, b in zip(xs, xs[1:]):
            for c, d in zip(zs, zs[1:]):
                mx, mz = (a + b) / 2, (c + d) / 2
                if not any(o[0] < mx < o[1] and o[2] < mz < o[3] for o in openings):
                    self.face([(a, y, c), (b, y, c), (b, y, d), (a, y, d)], mat)

    def reveal(self, opening, y, depth, mat):
        """Jambas, dintel y alféizar de un hueco rectangular."""
        a, b, c, d = opening[:4]
        e = y + depth
        self.face([(a, y, c), (a, e, c), (a, e, d), (a, y, d)], mat)
        self.face([(b, y, d), (b, e, d), (b, e, c), (b, y, c)], mat)
        self.face([(a, y, d), (a, e, d), (b, e, d), (b, y, d)], mat)
        self.face([(b, y, c), (b, e, c), (a, e, c), (a, y, c)], mat)

    def rustic(self, x0, x1, z0, z1, y, openings, mat, course=0.54, length=1.25, joint=0.035, corner=None, corner_width=0.0):
        """Sillares con junta biselada. `corner` da otro material (vermiculado) a los extremos."""
        rows = max(1, round((z1 - z0) / course))
        h = (z1 - z0) / rows
        bands = []
        for r in range(rows):  # las hiladas se parten justo en dinteles y alféizares
            c, d = z0 + r * h, z0 + (r + 1) * h
            marks = sorted({z for o in openings for z in o[2:4] if c + 0.001 < z < d - 0.001})
            bands += [(r, a, b) for a, b in zip([c, *marks], [*marks, d])]
        for r, c, d in bands:
            blocked = sorted((o[0], o[1]) for o in openings if o[2] < (c + d) / 2 < o[3])
            spans, cursor = [], x0
            for a, b in blocked:
                if a > cursor + 0.01:
                    spans.append((cursor, a))
                cursor = max(cursor, b)
            if cursor < x1 - 0.01:
                spans.append((cursor, x1))
            for a, b in spans:
                n = max(1, round((b - a) / length))
                w = (b - a) / n
                shift = w / 2 if r % 2 and n > 1 else 0
                edges = [a] + [a + w * i + shift for i in range(0 if shift else 1, n)] + [b]
                for e, f in zip(edges, edges[1:]):
                    ends = corner and ((e - x0 < corner_width and a == x0) or (x1 - f < corner_width and b == x1))
                    self.block(e, f, c, d, y, corner if ends else mat, joint)

    def block(self, x0, x1, z0, z1, y, mat, joint=0.035):
        if self.flat_blocks:
            self.face([(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)], mat)
            return
        o, j = y + joint, min(joint, (z1 - z0) / 2.5, (x1 - x0) / 2.5)
        inner = [(x0 + j, y, z0 + j), (x1 - j, y, z0 + j), (x1 - j, y, z1 - j), (x0 + j, y, z1 - j)]
        outer = [(x0, o, z0), (x1, o, z0), (x1, o, z1), (x0, o, z1)]
        self.face(inner, mat)
        for i in range(4):
            k = (i + 1) % 4
            self.face([outer[i], outer[k], inner[k], inner[i]], mat)

    def polygon(self, outline, y0, y1, mat, back=False):
        """Pieza plana de contorno [(x, z)] antihorario visto de frente, extruida de y0 (delante) a y1."""
        self.face([(x, y0, z) for x, z in outline], mat)
        if back:
            self.face([(x, y1, z) for x, z in outline[::-1]], mat)
        for (ax, az), (bx, bz) in zip(outline, outline[1:] + outline[:1]):
            self.face([(ax, y1, az), (bx, y1, bz), (bx, y0, bz), (ax, y0, az)], mat)

    def tube(self, points, radius, mat, seg=6):
        """Tubo por una línea 3D; `radius` puede ser número o función de 0..1."""
        points = [Vector(p) for p in points]
        rows, up = [], Vector((0, 0, 1))
        for i, p in enumerate(points):
            t = (points[min(i + 1, len(points) - 1)] - points[max(i - 1, 0)]).normalized()
            a = t.cross(up if abs(t.dot(up)) < 0.95 else Vector((0, 1, 0))).normalized()
            b = a.cross(t)
            r = radius(i / (len(points) - 1)) if callable(radius) else radius
            rows.append([p + (a * math.cos(q) + b * math.sin(q)) * r for q in (2 * math.pi * k / seg for k in range(seg))])
        self.grid(rows, mat, close=True, flip=True)
        self.face(rows[0], mat)
        self.face(rows[-1][::-1], mat)

    def add(self, other, matrix=None):
        base = len(self.verts)
        matrix = matrix or Matrix()
        flip = matrix.determinant() < 0
        self.verts += [tuple(matrix @ Vector(v)) for v in other.verts]
        for f, m, s in zip(other.faces, other.mats, other.smooth):
            f = tuple(base + i for i in f)
            self.faces.append(f[::-1] if flip else f)
            self.mats.append(self._mat(other.names[m]))
            self.smooth.append(s)

    def part(self, keep):
        """Las caras cuyo centro cumple `keep(x, y)`; las dos mitades de un corte comparten posiciones, así que no se abren."""
        out, index = Mesh(), {}
        out.names = list(self.names)
        for f, m, s in zip(self.faces, self.mats, self.smooth):
            if keep(sum(self.verts[i][0] for i in f) / len(f), sum(self.verts[i][1] for i in f) / len(f)):
                for i in f:
                    if i not in index:
                        index[i] = len(out.verts)
                        out.verts.append(self.verts[i])
                out.faces.append(tuple(index[i] for i in f))
                out.mats.append(m)
                out.smooth.append(s)
        return out

    def data(self, name, materials):
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(self.verts, [], self.faces)
        for n in self.names:
            mesh.materials.append(materials[n])
        mesh.polygons.foreach_set("material_index", self.mats)
        mesh.polygons.foreach_set("use_smooth", self.smooth)
        uv = mesh.uv_layers.new(name="UVMap").data
        for poly in mesh.polygons:
            n = poly.normal
            axis = max(range(3), key=lambda i: abs(n[i]))
            for li in poly.loop_indices:
                x, y, z = mesh.vertices[mesh.loops[li].vertex_index].co
                a, b = ((y, z), (x, z), (x, y))[axis]
                uv[li].uv = (a / UV_SPAN + 0.5, b / UV_SPAN + 0.5)
        mesh.validate()
        return mesh


def place(name, data, collection, matrix=None):
    obj = bpy.data.objects.new(name, data)
    if matrix is not None:
        obj.matrix_world = matrix
    collection.objects.link(obj)
    return obj
