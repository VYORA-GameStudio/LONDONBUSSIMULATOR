"""Superficie de la calle a partir del sector: calzada, bordillos, aceras y marcas viales.

Entrada en escena (X este, Z sur, Y arriba); en Blender, (X, NORTH - Z, Y).
"""
import json
import math

import numpy as np
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt

KERB, KERB_W = .125, .3
NORTH = 1000  # en Blender, Y = NORTH - Z: coincide con norte - 179000, como en los ajustes


class Sector:
    def __init__(self, path):
        with open(path, encoding="utf-8") as f:
            self.data = json.load(f)
        g = self.data["ground"]
        self.grid = np.array(g["heights"]).reshape(g["rows"], g["columns"])
        self.g = g
        flip = lambda pts: [(x, NORTH - z) for x, z in pts]  # noqa: E731
        self.blocks = [(smooth(flip(b["kerb"])), flip(b["outline"])[len(b["kerb"]):]) for b in self.data["blocks"]]
        self.islands = [smooth(flip(i["outline"]), True) for i in self.data["islands"]]
        self.crossings = [(NORTH - c["z"], c["x"]) for c in self.data["crossings"]]
        lines = [np.array(k) for k, _ in self.blocks] + [np.array(i + i[:1]) for i in self.islands]
        self.a = np.vstack([k[:-1] for k in lines])
        self.b = np.vstack([k[1:] for k in lines])

    def base(self, p):
        """Rasante suavizada de LiDAR en puntos (n, 2)."""
        p = np.atleast_2d(p)
        u = np.clip((p[:, 0] - self.g["x"]) / self.g["cell"], 0, self.g["columns"] - 1.001)
        v = np.clip((NORTH - p[:, 1] - self.g["z"]) / self.g["cell"], 0, self.g["rows"] - 1.001)
        i, j = u.astype(int), v.astype(int)
        s, t = u - i, v - j
        h = self.grid
        return (h[j, i] * (1 - s) + h[j, i + 1] * s) * (1 - t) + (h[j + 1, i] * (1 - s) + h[j + 1, i + 1] * s) * t

    def edge(self, p):
        """Distancia al bordillo más cercano."""
        p = np.atleast_2d(np.asarray(p, float))
        out = np.empty(len(p))
        ab = self.b - self.a
        ll = (ab ** 2).sum(1)
        for k in range(0, len(p), 2000):
            q = p[k:k + 2000, None]
            t = np.clip(((q - self.a) * ab).sum(2) / ll, 0, 1)
            out[k:k + 2000] = np.sqrt((((self.a + ab * t[..., None]) - q) ** 2).sum(2).min(1))
        return out

    def road(self, p):
        return self.base(p) + .018 * np.minimum(self.edge(p), 9)

    def rise(self, p):
        """Altura del bordillo: se rebaja en los pasos para peatones."""
        p = np.atleast_2d(np.asarray(p, float))
        h = np.full(len(p), KERB)
        for y, (x0, x1) in self.crossings:
            near = (p[:, 0] > x0 - 4) & (p[:, 0] < x1 + 4)
            t = np.clip((np.abs(p[:, 1] - y) - 1.5) / 1.1, 0, 1)
            h = np.where(near, np.minimum(h, .008 + (KERB - .008) * t), h)
        return h

    def pavement(self, p):
        d = self.edge(p)
        fade = np.clip(d / 1.6, 0, 1)  # la rampa del rebaje se absorbe en 1,6 m
        return self.base(p) + self.rise(p) * (1 - fade) + KERB * fade + .012 * np.minimum(d, 9)


def smooth(points, closed=False, rounds=2):
    for _ in range(rounds):
        out = [] if closed else [points[0]]
        pairs = list(zip(points, points[1:] + points[:1] if closed else points[1:]))
        for (ax, ay), (bx, by) in pairs:
            out += [(ax * .8 + bx * .2, ay * .8 + by * .2), (ax * .2 + bx * .8, ay * .2 + by * .8)]
        points = out if closed else out + [points[-1]]
    return resample(points + points[:1], .9)[:-1] if closed else resample(points, .9)


def resample(points, step):
    out = [points[0]]
    for (ax, ay), (bx, by) in zip(points, points[1:]):
        n = max(1, round(math.hypot(bx - ax, by - ay) / step))
        out += [(ax + (bx - ax) * i / n, ay + (by - ay) * i / n) for i in range(1, n + 1)]
    kept = [out[0]]
    for p in out[1:-1]:
        if math.dist(p, kept[-1]) > step * .5:
            kept.append(p)
    return kept + [out[-1]]


def offset(points, d, closed=False):
    """Paralela a la izquierda (d > 0) del avance."""
    out, n = [], len(points)
    for i, p in enumerate(points):
        a = points[i - 1] if i or closed else p
        b = points[(i + 1) % n] if i < n - 1 or closed else p
        dx, dy = b[0] - a[0], b[1] - a[1]
        length = math.hypot(dx, dy) or 1
        out.append((p[0] - dy / length * d, p[1] + dx / length * d))
    return out


def inside(poly, p):
    x, y, hit = p[:, 0], p[:, 1], np.zeros(len(p), bool)
    for (ax, ay), (bx, by) in zip(poly, poly[1:] + poly[:1]):
        if ay != by:
            hit ^= ((ay > y) != (by > y)) & (x < (bx - ax) * (y - ay) / (by - ay) + ax)
    return hit


def surfaces(sector, m):
    """Malla única triangulada con los bordillos como aristas; cada triángulo va a calzada, bordillo o acera."""
    x0, z0, x1, z1 = sector.data["bounds"]
    y0, y1 = NORTH - z1, NORTH - z0
    coords, edges = [], []

    def ring(points, closed):
        start = len(coords)
        coords.extend(points)
        edges.extend((start + i, start + i + 1) for i in range(len(points) - 1))
        if closed:
            edges.append((start + len(points) - 1, start))
    outlines, inners = [], []
    for kerb, rest in sector.blocks:
        poly = kerb + rest
        area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(poly, poly[1:] + poly[:1]))
        side = 1 if area > 0 else -1
        inner = offset(kerb, side * KERB_W)
        outlines.append(poly)
        inners.append(inner + rest)
        ring(kerb, False)
        ring(inner, False)
    for isle in sector.islands:
        area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(isle, isle[1:] + isle[:1]))
        inner = offset(isle, KERB_W * .6 * (1 if area > 0 else -1), True)
        outlines.append(isle)
        inners.append(inner)
        ring(isle, True)
        ring(inner, True)
    ring([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], True)
    grid = [(x, y) for x in np.arange(x0 + 1, x1, 2.5) for y in np.arange(y0 + 1, y1, 2.5) if 125 < x < 185 or (x + y) % 10 < 2.4]
    grid = np.array(grid)
    grid = grid[sector.edge(grid) > .7]
    coords.extend(map(tuple, grid))
    verts, _, faces, *_ = delaunay_2d_cdt([Vector(c) for c in coords], edges, [], 0, 1e-4)
    v = np.array([(a.x, a.y) for a in verts])
    f = np.array([t for t in faces if len(t) == 3])
    c = v[f].mean(1)
    block, core = np.zeros(len(c), bool), np.zeros(len(c), bool)
    for poly, inner in zip(outlines, inners):
        block |= inside(poly, c)
        core |= inside(inner, c)
    core &= block
    d = sector.edge(v)
    road, pave = sector.road(v), sector.pavement(v)
    signed = np.cross(np.c_[v[f[:, 1]] - v[f[:, 0]], np.zeros(len(f))], np.c_[v[f[:, 2]] - v[f[:, 0]], np.zeros(len(f))])[:, 2]
    f = np.where((signed < 0)[:, None], f[:, ::-1], f)
    for mask, z, mat in ((~block, road, "asfalto"), (block & ~core, pave, "granito_claro"), (core, pave, "losa")):
        used, index = np.unique(f[mask], return_inverse=True)
        base = len(m.verts)
        m.verts += [(v[i, 0], v[i, 1], z[i]) for i in used]
        for tri in index.reshape(-1, 3):
            m.faces.append(tuple(int(base + i) for i in tri))
            m.mats.append(m._mat(mat))
            m.smooth.append(True)
    # cara vertical del bordillo, con canto redondeado y 5 cm bajo la calzada
    for line, closed in [(k, False) for k, _ in sector.blocks] + [(i, True) for i in sector.islands]:
        p = np.array(line)
        top, low = sector.pavement(p), sector.base(p)
        rows = [[(x, y, h - .05) for (x, y), h in zip(line, low)], [(x, y, h) for (x, y), h in zip(line, top)]]
        probe = np.array([offset(line, .05, closed)[len(line) // 2]])
        is_block = any(inside(poly, probe)[0] for poly in outlines)
        m.grid(rows, "granito_claro", close=closed, flip=is_block, smooth=False)
    return d


class Paint:
    """Marcas viales termoplásticas: cintas apoyadas 5 mm sobre la calzada."""

    def __init__(self, sector, mesh):
        self.s, self.m = sector, mesh

    def quad(self, points, mat, lift=.005, ground=None):
        z = (ground or self.s.road)(np.array(points)) + lift
        self.m.face([(x, y, h) for (x, y), h in zip(points, z)], mat)

    def ribbon(self, line, width, mat, lift=.005):
        left, right = offset(line, width / 2), offset(line, -width / 2)
        z = self.s.road(np.array(left + right)) + lift
        n = len(line)
        for i in range(n - 1):
            pts = right + left
            zz = np.r_[z[n:], z[:n]]
            quad = (i, i + 1, n + i + 1, n + i)
            self.m.face([(pts[k][0], pts[k][1], zz[k]) for k in quad], mat)

    def dashed(self, line, width, mark, gap, mat, skip=()):
        line = resample(line, .5)
        travelled = 0.0
        run = []
        for a, b in zip(line, line[1:]):
            phase = travelled % (mark + gap)
            ok = phase < mark and not any(lo < a[1] < hi for lo, hi in skip)
            if ok:
                run.append(a)
            elif len(run) > 1:
                self.ribbon(run, width, mat)
                run = []
            else:
                run = []
            travelled += math.dist(a, b)
        if len(run) > 1:
            self.ribbon(run, width, mat)

    def text(self, word, x, y, heading, height, width, mat):
        """Letras alargadas de trazo propio, legibles en el sentido de la marcha (heading: 1 norte, -1 sur)."""
        step = width / len(word)
        for i, letter in enumerate(word):
            for stroke in GLYPHS.get(letter, ()):
                pts = [(x + heading * ((i + .5) * step - width / 2 + (u - .5) * step * .6), y + heading * (v - .5) * height) for u, v in stroke]
                for a, b in zip(pts, pts[1:]):
                    dx, dy = b[0] - a[0], b[1] - a[1]
                    ln = math.hypot(dx, dy)
                    t = step * .075 + .1 * abs(dx) / ln  # en el asfalto los trazos transversales son más gruesos
                    nx, ny, ex, ey = -dy / ln * t, dx / ln * t, dx / ln * step * .07, dy / ln * step * .07
                    self.quad([(a[0] - ex - nx, a[1] - ey - ny), (b[0] + ex - nx, b[1] + ey - ny), (b[0] + ex + nx, b[1] + ey + ny), (a[0] - ex + nx, a[1] - ey + ny)], mat)


GLYPHS = {
    "B": [[(0, 0), (0, 1), (.8, 1), (1, .88), (1, .65), (.8, .53), (0, .53)], [(.8, .53), (1, .4), (1, .12), (.8, 0), (0, 0)]],
    "U": [[(0, 1), (0, .14), (.25, 0), (.75, 0), (1, .14), (1, 1)]],
    "S": [[(1, .85), (.75, 1), (.25, 1), (0, .86), (0, .66), (.25, .54), (.75, .47), (1, .34), (1, .14), (.75, 0), (.25, 0), (0, .15)]],
    "L": [[(0, 1), (0, 0), (1, 0)]], "A": [[(0, 0), (.5, 1), (1, 0)], [(.2, .35), (.8, .35)]], "N": [[(0, 0), (0, 1), (1, 0), (1, 1)]],
    "E": [[(1, 1), (0, 1), (0, 0), (1, 0)], [(0, .52), (.8, .52)]], "T": [[(0, 1), (1, 1)], [(.5, 1), (.5, 0)]],
    "O": [[(.25, 0), (0, .15), (0, .85), (.25, 1), (.75, 1), (1, .85), (1, .15), (.75, 0), (.25, 0)]], "P": [[(0, 0), (0, 1), (.8, 1), (1, .87), (1, .6), (.8, .48), (0, .48)]],
}
