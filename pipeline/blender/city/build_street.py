"""Monta la calle del sector y exporta .blend y GLB.

Uso: blender -b --factory-startup --python-exit-code 1 -P build_street.py -- <sector.json> <texturas> <salida>
"""
import math
import os
import random
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.geometry import delaunay_2d_cdt, tessellate_polygon

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import props  # noqa: E402
import street  # noqa: E402
from materials import GROUND, STONES, materials  # noqa: E402
from mesh import Mesh, place  # noqa: E402

PARK, UPPER = -170, 1151  # al oeste y al norte, el suelo va en park.glb
JUNCTION = (1070, 1127)  # interior del cruce de Horse Guards Avenue, entre líneas de detención
RED = (1, .43, .34)  # el asfalto de The Mall lleva óxido de hierro; tono estimado
WHITE, YELLOW, LINE = "pintura_blanca", "pintura_amarilla", "pintura_roja"


def markings(s):
    m = Mesh()
    paint = street.Paint(s, m)
    lanes = {lane["id"]: [(x, street.NORTH - z) for x, z in lane["points"]] for lane in s.data["lanes"]}
    crossings = [(y, x) for y, x in s.crossings]
    gaps = [(y - 6.2, y + 6.2) for y, _ in crossings] + [(655, 713), (781, 802), (903, 921)]
    axis = [(x, street.NORTH - z) for x, z in s.data["axis"]]
    zigzag = [(y - 18, y + 18) for y, _ in crossings[2:]]
    isles = [(min(p[1] for p in i) - 7, max(p[1] for p in i) + 7) for i in s.islands[3:6]]
    refuges = [(min(p[1] for p in i) - 1.5, max(p[1] for p in i) + 1.5) for i in s.islands[6:10]]
    paint.dashed(axis, .12, 4, 2, WHITE, gaps + zigzag + isles + refuges + [JUNCTION])
    for (lo, hi), isle in zip(isles, s.islands[3:6]):  # cebreado de aproximación a las isletas de los monumentos
        wide = max(p[0] for p in isle) - min(p[0] for p in isle)
        for end, sign in ((lo + 7, -1), (hi - 7, 1)):
            at = lambda t: float(np.interp(end + sign * t, [p[1] for p in axis], [p[0] for p in axis]))  # noqa: E731
            edge = lambda t, q: (at(t) + q * wide / 2 * (1 - t / 6.6) + q * .06, end + sign * t)  # noqa: E731
            for q in (-1, 1):
                paint.ribbon([edge(t, q) for t in (.4, 2.4, 4.4, 6.4)], .12, WHITE)
                for t in (.6, 1.6, 2.6, 3.6):  # galones con la punta hacia el tráfico
                    paint.ribbon([edge(t, q), (at(t + 1.3), end + sign * (t + 1.3))], .18, WHITE)
    for y, _ in crossings[2:]:
        zig(paint, axis, y, WHITE)
    for name in ("N0", "N1", "S0", "S1"):
        points = lanes[name]
        side = -1.55  # borde derecho del carril en el sentido de la marcha
        line = street.offset(street.resample(points, 1), side)
        if name == "N0":
            paint.dashed(line, .25, 1000, 0, WHITE, gaps + [(740, 772), (921, 1152), (560, 712)])
        else:
            paint.dashed(line, .1, 2, 4, WHITE, [(y - 6.2, y + 6.2) for y, _ in crossings] + [(560, 690), (782, 801), JUNCTION] + (isles if name[1] == "1" else []))
    # pasos: tacos blancos a ambos lados y línea de detención
    for n, (y, (x0, x1)) in enumerate(crossings):
        middle = np.interp(y, [p[1] for p in axis], [p[0] for p in axis]) if n > 1 else None
        for dy in (-1.6, 1.6):
            x = x0 + .3
            while x < x1 - .3:
                paint.quad([(x, y + dy - .05), (x + .1, y + dy - .05), (x + .1, y + dy + .05), (x, y + dy + .05)], WHITE)
                x += .42
        north = (x0 + .4, x1 - .3 if n == 0 else middle - .15 if middle else None)
        south = (x0 + .4 if n == 1 else middle + .15 if middle else None, x1 - .4)
        if north[1]:
            paint.ribbon(street.resample([(north[0], y - 3.1), (north[1], y - 3.1)], 1), .2, WHITE)
        if south[0]:
            paint.ribbon(street.resample([(south[0], y + 3.1), (south[1], y + 3.1)], 1), .2, WHITE)
    # doble línea amarilla junto a los bordillos de la avenida
    for run in avenue(s):
        probe = np.array([street.offset(run, .5)[len(run) // 2]])
        side = -1 if any(street.within(b, probe)[0] for b in s.blocks) else 1
        parts = [[]]
        for p in run:  # sin amarilla junto a los pasos del cruce ni en el vado de Horse Guards
            if any(min(math.dist(p, w[0]), math.dist(p, w[1])) < 3 for w in s.walks) or 1096.5 < p[1] < 1103.2 and p[0] < 125:
                parts.append([])
            else:
                parts[-1].append(p)
        for part in (q for q in parts if len(q) > 2):
            for d in (.22, .37):
                paint.dashed(street.offset(part, side * d), .075, 1000, 0, YELLOW, [(y - 5, y + 5) for y, _ in crossings] + [(748, 776), (822, 850)])
    for line in s.data["marks"]:  # eje de las demás calles
        STROKES[line["kind"]](paint, s, [(x, street.NORTH - z) for x, z in line["line"]])
    # dársenas pintadas y rótulos de calzada
    for lane, a, b, heading in (("N0", 749, 775, 1), ("S0", 823, 849, -1)):
        near, far = street.offset(lanes[lane], 1.5), street.offset(lanes[lane], -1.45)
        cut = lambda line: [p for p in street.resample(line, .5) if a <= p[1] <= b]  # noqa: E731
        paint.dashed(cut(far), .1, .6, .6, YELLOW)
        paint.dashed(cut(near), .1, .6, .6, YELLOW)
        for end in (0, -1):
            paint.ribbon(street.resample([cut(near)[end], cut(far)[end]][::1 if (end == 0) == (heading > 0) else -1], 1), .2, YELLOW)
        x = np.interp((a + b) / 2, *zip(*sorted((p[1], p[0]) for p in street.resample(lanes[lane], .5))))
        paint.text("BUS STOP", x, (a + b) / 2, heading, 2.6, 2.75, YELLOW)
    for y in (722, 868):
        x = np.interp(y, *zip(*sorted((p[1], p[0]) for p in street.resample(lanes["N0"], .5))))
        paint.text("BUS", x, y, 1, 2.6, 1.9, WHITE)
        paint.text("LANE", x, y + 4.4, 1, 2.6, 2.2, WHITE)
    # losa táctil en los rebajes
    for y, (x0, x1) in crossings:
        for x, sign in ((x0, -1), (x1, 1)):
            a, b = x + sign * .34, x + sign * 1.54
            if (abs(x - 151.7) < .1 or abs(x - 155.8) < .1):
                continue
            for i in range(4):
                for j in range(3):
                    u, v = sorted((a + (b - a) * j / 3, a + (b - a) * (j + 1) / 3))
                    w, z = y - 1.2 + .6 * i, y - .6 + .6 * i
                    paint.quad([(u, w), (v, w), (v, z), (u, z)], "tactil", .006, s.pavement)
    return m


def stroke(width, mark, gap, mat):
    return lambda paint, s, line: paint.dashed(street.resample(line, 1), width, mark, gap, mat)


def frame(a, b):
    """Ejes de avance y de izquierda, y punto de partida, para dibujar un símbolo de `a` hacia `b`."""
    d = math.dist(a, b)
    ux, uy = (b[0] - a[0]) / d, (b[1] - a[1]) / d
    return lambda u, v: (a[0] + ux * v - uy * u, a[1] + uy * v + ux * u)


def walk(paint, s, line):
    """Paso peatonal con semáforo: tacos blancos a los lados y losa táctil en los rebajes."""
    a, b = line
    at, n = frame(a, b), math.dist(a, b)
    for u in (-1.6, 1.6):
        for v in np.arange(.4, n - .3, .42):
            paint.quad([at(u + p, v + q) for p, q in ((.05, 0), (.05, .1), (-.05, .1), (-.05, 0))], WHITE)
    for start, sign in ((0, -1), (n, 1)):
        for i in range(4):
            for j in range(2):
                v0, v1 = sorted((start + sign * (.34 + .6 * j), start + sign * (.94 + .6 * j)))
                quad = [at(u, v) for u, v in ((1.2 - .6 * i, v0), (1.2 - .6 * i, v1), (.6 - .6 * i, v1), (.6 - .6 * i, v0))]
                if all(any(street.within(k, np.array([q]))[0] for k in s.blocks) for q in quad):
                    paint.quad(quad, "tactil", .006, s.pavement)


def bicycle(paint, s, line):
    """Símbolo de bicicleta de 1,7 m, con el sentido de `line`."""
    at = frame(*line)
    def draw(points, width=.06):
        for p, q in zip(points, points[1:]):
            paint.ribbon([at(*p), at(*q)], width, WHITE)
    for c in (-.34, .34):
        draw([(c + .23 * math.cos(math.pi * i / 5), .3 + .36 * math.sin(math.pi * i / 5)) for i in range(11)])
    draw([(-.34, .3), (-.16, .95), (.2, .95), (0, .3), (-.34, .3)])
    draw([(0, .3), (-.2, 1.12), (-.3, 1.12)])
    draw([(.34, .3), (.18, 1.2), (.32, 1.3)])


def grate(paint, s, line):
    at = frame(*line)
    paint.quad([at(u, v) for u, v in ((.2, 0), (.2, .5), (-.2, .5), (-.2, 0))][::-1], "hierro", .004)
    for i in range(5):
        paint.quad([at(u, v) for u, v in ((.15, .05 + .09 * i), (.15, .09 + .09 * i), (-.15, .09 + .09 * i), (-.15, .05 + .09 * i))][::-1], "interior", .007)


def cover(paint, s, line):
    at = frame(*line)
    paint.quad([at(u, v) for u, v in ((.34, 0), (.34, .7), (-.34, .7), (-.34, 0))][::-1], "granito", .004)
    for a, b in ((.02, .34), (.36, .68)):
        paint.quad([at(u, v) for u, v in ((.32, a), (.32, b), (-.32, b), (-.32, a))][::-1], "hierro", .007)


STROKES = {
    "eje": stroke(.12, 4, 2, WHITE), "carril": stroke(.1, 2, 4, WHITE), "bici_eje": stroke(.08, 1, 1.5, WHITE), "continua": stroke(.15, 1e4, 0, WHITE), "alto": stroke(.3, 1e4, 0, WHITE),
    "roja": lambda paint, s, line: len(line) > 1 and paint.ribbon(line, .075, LINE), "paso": walk, "bici": bicycle, "sumidero": grate, "registro": cover,
}


def avenue(s):
    """Tramos de bordillo de la calle principal, en el orden de su contorno."""
    ahead = lambda p: 100 < p[0] < 215 and 676 < p[1] < 1149  # noqa: E731
    for outline, _ in s.blocks:
        start = next((i for i, p in enumerate(outline) if not ahead(p)), 0)
        run = []
        for p in outline[start:] + outline[:start + 1]:
            if ahead(p):
                run.append(p)
            else:
                if len(run) > 3:
                    yield run
                run = []


def zig(paint, axis, y, mat):
    """Zigzag de aproximación al paso, a ambos lados."""
    for sign in (-1, 1):
        line, lo, hi = [], *sorted((y + sign * 6, y + sign * 18))
        run = [p for p in street.resample(axis, .5) if lo <= p[1] <= hi]
        for i in range(0, len(run) - 4, 4):
            a, b = run[i], run[i + 4]
            k = .14 if (i // 4) % 2 else -.14
            line += [(a[0] + k, a[1]), (b[0] + k, b[1] - .4)]
        paint.ribbon(line, .1, mat)


def lawns(s):
    """Césped real de Overture: tepe sobre la acera con encintado de granito; los caminos interiores son huecos."""
    m = Mesh()
    for q in s.data["greens"]:
        rings, borders = [], []
        for k, source in enumerate([q["outline"], *q.get("holes", [])]):
            line = street.resample([(x, street.NORTH - z) for x, z in source + source[:1]], 1.5 if len(source) < 40 else 3)[:-1]
            line = line if (street.signed(line) > 0) == (k == 0) else line[::-1]  # el césped queda siempre a la izquierda
            rings.append(line)
            borders.append(street.offset(line, .16, True))
        shape = (borders[0], borders[1:])
        xs, ys = zip(*rings[0])
        step = 2.2 if len(rings[0]) < 120 else 5
        grid = np.array([(x, y) for x in np.arange(min(xs), max(xs), step) for y in np.arange(min(ys), max(ys), step)])
        edge = np.array([p for r in borders for p in r])
        grid = grid[street.within(shape, grid)]
        if len(grid):
            grid = grid[np.min(np.hypot(*(grid[:, None] - edge[None]).transpose(2, 0, 1)), 1) > .8]
        coords, edges = [], []
        for r in borders:
            n, at = len(r), len(coords)
            coords += [Vector(p) for p in r]
            edges += [(at + i, at + (i + 1) % n) for i in range(n)]
        verts, _, faces, *_ = delaunay_2d_cdt(coords + [Vector(p) for p in grid], edges, [], 0, 1e-4)
        xy = np.array([tuple(v) for v in verts])
        h = s.pavement(xy) + .07
        inside = street.within(shape, np.array([xy[list(f)].mean(0) for f in faces]))
        for f, ok in zip(faces, inside):
            if ok:
                (ax, ay), (bx, by), (cx, cy) = xy[f[0]], xy[f[1]], xy[f[2]]
                f = f if (bx - ax) * (cy - ay) - (by - ay) * (cx - ax) > 0 else f[::-1]
                m.face([(*xy[i], h[i]) for i in f], "cesped", True)
        for line, inner in zip(rings, borders):
            low = s.pavement(np.array(line))
            top = low + .09
            outer = [[(x, y, z - .05) for (x, y), z in zip(line, low)], [(x, y, z) for (x, y), z in zip(line, top)], [(x, y, z) for (x, y), z in zip(inner, top)]]
            m.grid(outer, "granito_claro", close=True, smooth=False)
    return m


def beds(s):
    """Arriates de Queens Gardens: contorno real; las flores, en matas sueltas, y su color son estimados."""
    m, rng = Mesh(), random.Random(12)
    for q in s.data["beds"]:
        line = street.resample([(x, street.NORTH - z) for x, z in q["outline"] + q["outline"][:1]], 1.2)[:-1]
        line = line if street.signed(line) > 0 else line[::-1]
        low = s.pavement(np.array(line)) + .05
        inner = street.offset(line, .3, True)
        for (a, b), (c, d), e, f in zip(zip(line, line[1:] + line[:1]), zip(inner, inner[1:] + inner[:1]), low, np.roll(low, -1)):
            m.face([(*a, e), (*b, f), (*d, f + .16), (*c, e + .16)], "flor_hoja")
        for tri in tessellate_polygon([[Vector((*p, 0)) for p in inner]]):
            pts = [(*inner[i], low[i] + .16) for i in tri]
            up = (pts[1][0] - pts[0][0]) * (pts[2][1] - pts[0][1]) - (pts[1][1] - pts[0][1]) * (pts[2][0] - pts[0][0]) > 0
            m.face(pts if up else pts[::-1], "flor_hoja")
        xs, ys = zip(*inner)
        grid = np.array([(x + rng.uniform(-.14, .14), y + rng.uniform(-.14, .14)) for x in np.arange(min(xs), max(xs), .4) for y in np.arange(min(ys), max(ys), .4)])
        grid = grid[street.inside(inner, grid)]
        for (x, y), z in zip(grid, s.pavement(grid) + .18):
            r, h, turn = rng.uniform(.17, .24), rng.uniform(.13, .24), rng.uniform(0, 2)
            foot = [(x + r * math.cos(turn + 1.257 * i), y + r * math.sin(turn + 1.257 * i), z + h * .55) for i in range(5)]
            m.grid([foot, [(x, y, z + h)] * 5], "flor_hoja" if rng.random() < .15 else "flor_roja", close=True)
    return m


def quays(s):
    """Muros de ribera: paramento de granito hasta el agua y, en el Támesis, pretil corrido."""
    m = Mesh()
    border = [(x, street.NORTH - z) for x, z in s.data["outline"]]
    solids = [[(x, street.NORTH - z) for x, z in q] for q in s.data["solids"]]
    for q in s.data["water"]:
        if q["kind"] == "basin":  # sus muros van en el Victoria Memorial
            continue
        for k, source in enumerate([q["outline"], *q.get("holes", [])]):
            line = street.resample([(x, street.NORTH - z) for x, z in source + source[:1]], 5)
            line = line if (street.signed(line[:-1]) > 0) == (k == 0) else line[::-1]  # agua a la izquierda, tierra a la derecha
            p = np.array(line)
            ok = street.inside(border, p)
            back = np.array(street.offset(line, -1.2))
            top = s.pavement(back)
            river = q["kind"] == "river"
            crossed = street.inside(s.landing, back) | street.inside(s.landing, p)
            free = ok & ~crossed
            for solid in solids:
                free &= ~street.inside(solid, back)
            top = np.where(crossed, top - .4, top)  # bajo el arranque del puente no asoma nada
            for i in range(len(line) - 1):
                (ax, ay), (bx, by), d = line[i], line[i + 1], math.dist(line[i], line[i + 1])
                if not (ok[i] and ok[i + 1]) or d < .01:
                    continue
                nx, ny = (by - ay) / d, -(bx - ax) / d  # hacia tierra
                at = lambda x, y, out, z: (x + nx * out, y + ny * out, z)  # noqa: E731
                profile = [(-.06, None), (-.06, 0)]
                if river and free[i] and free[i + 1]:
                    profile = [(-.3, None), (-.12, -.35), (-.2, -.3), (-.2, -.08), (-.06, 0), (-.06, .72), (-.14, .78), (-.14, .98), (.1, 1.08), (.5, 1.08), (.5, .8), (.42, .74), (.42, -.1)]
                rows = [[at(x, y, out, q["level"] - 1.5 if z is None else h + z) for x, y, h in ((ax, ay, top[i]), (bx, by, top[i + 1]))] for out, z in profile]
                m.grid(rows, "granito_claro", smooth=False)
    return m


def along(line, step):
    """Puntos y rumbos repartidos por igual en una línea."""
    total = sum(math.dist(a, b) for a, b in zip(line, line[1:]))
    n = max(1, round(total / step))
    fine = street.resample(line, .1)
    return [(fine[round(i * (len(fine) - 1) / n)], fine[min(len(fine) - 1, round((i + 1) * (len(fine) - 1) / n))]) for i in range(n)], fine


def furnish(s, mats, col):
    shared, count = {}, {}

    def put(name, build, x, y, angle=0.0, scale=(1, 1, 1), z=None):
        if name not in shared:
            shared[name] = build().data(name, mats)
            shared[name].color_attributes.new("Oclusion", "BYTE_COLOR", "CORNER")
        h = s.pavement([(x, y)])[0] if z is None else z
        place(f"{name}_{count.setdefault(name, 0)}", shared[name], col, Matrix.Translation((x, y, h)) @ Matrix.Rotation(angle, 4, "Z") @ Matrix.Diagonal((*scale, 1)))
        count[name] += 1
    for b in s.data["barriers"]:
        line = [(x, street.NORTH - z) for x, z in b["line"]]
        if b["kind"] in ("verja", "murete", "tapia", "balaustrada"):  # se reparten en el navegador: build_pieces.py
            continue
        if b["kind"] == "bolardos":
            pairs, fine = along(line, 1.5)
            for a, _ in pairs:
                put("bolardo", props.bollard, *a)
            put("bolardo", props.bollard, *fine[-1])
        else:
            for a, c in along(line, 2.4)[0]:
                put("muro", lambda: props.wall_module(2.4), *a, math.atan2(c[1] - a[1], c[0] - a[0]), (math.dist(a, c) / 2.4, 1, 1), min(s.pavement([a])[0], s.pavement([c])[0]))
    for isle, data in zip(s.islands, s.data["islands"]):
        if data["fence"]:
            inner = street.offset(isle, .42 * (1 if sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(isle, isle[1:] + isle[:1])) > 0 else -1), True)
            for a, c in along(inner + inner[:1], 2.0)[0]:
                if not any(abs((a[1] + c[1]) / 2 - y) < 2.4 for y, _ in s.crossings):
                    put("valla", lambda: props.fence_module(2.0), *a, math.atan2(c[1] - a[1], c[0] - a[0]), (math.dist(a, c) / 2, 1, 1))
    for q in s.data["signals"]:
        walker = q.get("phase", "").startswith("walk")
        put("semaforo_peatonal" if walker else "semaforo", props.walk_signal if walker else props.signal, q["at"][0], street.NORTH - q["at"][1], {"S": 0, "E": math.pi / 2, "N": math.pi, "W": -math.pi / 2}[q["faces"]])
    for q in s.data["props"]:
        x, y = q["at"][0], street.NORTH - q["at"][1]
        if q["kind"] == "parada" and 140 < x < 180:
            put("parada", props.bus_stop, x, y, math.pi if x < 160 else 0)
            put("papelera", props.litter_bin, x + (-.4 if x < 160 else .4), y + 3.2)
        if q["kind"] == "parada" and 1085 < y:  # Whitehall y Horse Guards Avenue
            put("parada", props.bus_stop, x, y, 0 if x < 150 else math.pi / 2)
        if q["kind"] == "plano":
            put("plano", props.map_totem, x, y, math.radians(-15))
    print("MOBILIARIO", count)


def tint(mesh, s):
    """Color por vértice de la calzada y la acera: cuneta sucia y rodadas."""
    xy = np.array([v.co[:2] for v in mesh.vertices])
    d = s.edge(xy)
    layer = mesh.color_attributes.new("Oclusion", "BYTE_COLOR", "CORNER")
    shade = np.clip(.72 + .28 * np.clip(d / 1.2, 0, 1), 0, 1)
    tone = np.tile((1, .995, .98), (len(mesh.loops), 1))
    road = [i for i, m in enumerate(mesh.materials) if m.name == "asfalto"]
    middle = np.array([p.center[:2] for p in mesh.polygons])
    red = np.any([street.within(q, middle) for q in s.red], axis=0)
    for poly in mesh.polygons:
        if red[poly.index] and poly.material_index in road:
            tone[list(poly.loop_indices)] = RED
    loops = np.empty(len(mesh.loops), int)
    mesh.loops.foreach_get("vertex_index", loops)
    c = shade[loops]
    layer.data.foreach_set("color", np.c_[c[:, None] * tone, np.ones_like(c)].ravel())


def main():
    global TEXTURES
    path, TEXTURES, out = sys.argv[sys.argv.index("--") + 1:][:3]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s, col = street.Sector(path), bpy.context.scene.collection
    mats = materials(TEXTURES, GROUND + STONES[:1])
    ground = Mesh()
    street.surfaces(s, ground)
    for name, whole in (("suelo", ground), ("cesped", lawns(s)), ("arriates", beds(s)), ("riberas", quays(s)), ("marcas", markings(s))):
        for suffix, keep in (("", lambda x, y: x >= PARK and y <= UPPER), ("_parque", lambda x, y: x < PARK or y > UPPER)):
            part = whole.part(keep)
            if not part.faces:
                continue
            data = part.data(name + suffix, mats)
            if name == "suelo":
                tint(data, s)
            else:
                data.color_attributes.new("Oclusion", "BYTE_COLOR", "CORNER")
            place(name + suffix, data, col)
    furnish(s, mats, col)
    root = bpy.data.objects.new("calle", None)
    root.location.y = -street.NORTH
    for obj in list(col.objects):
        obj.parent = root
    col.objects.link(root)
    total = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in col.objects if o.data)
    print("TRIANGULOS en escena", total)
    os.makedirs(out, exist_ok=True)
    bpy.context.preferences.filepaths.save_version = 0
    for file in ("street", "park"):  # el parque va aparte: así ninguno de los dos pasa del límite de tamaño
        for obj in col.objects:
            obj.select_set(obj == root or obj.name.endswith("_parque") == (file == "park"))
        bpy.ops.export_scene.gltf(filepath=os.path.join(out, f"{file}.glb"), export_format="GLB", export_tangents=False, export_gpu_instances=True, use_selection=True,
                                  export_vertex_color="ACTIVE", export_all_vertex_colors=False, export_yup=True)
    bpy.ops.file.pack_all()
    everything = os.path.abspath(os.path.join(out, "todo.blend"))
    bpy.ops.wm.save_as_mainfile(filepath=everything)
    for file in ("street", "park"):
        bpy.ops.wm.open_mainfile(filepath=everything)
        for obj in list(bpy.data.objects):
            if obj.data and obj.name.endswith("_parque") != (file == "park"):
                bpy.data.objects.remove(obj)
        bpy.ops.outliner.orphans_purge(do_recursive=True)
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(os.path.dirname(everything), f"{file}.blend"), compress=True)
    os.remove(everything)


main()
