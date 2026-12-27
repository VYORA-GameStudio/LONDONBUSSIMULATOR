"""Construye el interior detallado con una orden y lo ilumina.

  blender -b --factory-startup -P pipeline/blender/bus/build_interior.py [-- --quick --out RUTA]

Escribe assets-src/buses/player/interior.blend y un GLB sin comprimir en `--glb` (lo comprime pack.ts).
La luz del día que entra por los cristales se calcula con Cycles y se guarda en los colores de vértice.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import bpy  # noqa: E402
import numpy as np  # noqa: E402

import export  # noqa: E402
import layout  # noqa: E402
import saloon  # noqa: E402
import shell  # noqa: E402
import textures  # noqa: E402

ARGS = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
OUT = ARGS[ARGS.index("--out") + 1] if "--out" in ARGS else os.path.join(ROOT, "assets-src", "buses", "player")

# un solo material con paleta para todo lo liso
PALETTE = {
    "trim": (0.62, 0.59, 0.52), "wine": (0.110, 0.0085, 0.0140), "seam": (0.018, 0.004, 0.005), "grey": (0.115, 0.115, 0.112), "dark": (0.016, 0.015, 0.014),
    "dash": (0.050, 0.047, 0.043), "white": (0.74, 0.74, 0.70), "yellow": (0.72, 0.47, 0.012), "tread": (0.070, 0.036, 0.026), "button": (0.48, 0.010, 0.012), "green": (0.02, 0.22, 0.06), "cloth": (0.062, 0.062, 0.066),
}
# material: (color, metal, rugosidad, lado de la baldosa en m o None)
SPEC = {
    "bus_liso": ((1, 1, 1), 0.0, 0.48, None), "bus_tela": ((1, 1, 1), 0.0, 0.92, 0.36), "bus_suelo": ((1, 1, 1), 0.0, 0.82, 0.60),
    "bus_dorado": ((0.70, 0.43, 0.135), 0.55, 0.36, None), "bus_metal": ((0.72, 0.73, 0.74), 1.0, 0.16, None), "bus_pantalla": ((1, 1, 1), 0.0, 0.22, None),
    "bus_foco": ((1, 0.95, 0.86), 0.0, 0.5, None), "bus_claro": ((0.80, 0.86, 0.86), 0.0, 0.03, None),
}
MATERIAL = {"fabric": "bus_tela", "floor": "bus_suelo", "gold": "bus_dorado", "metal": "bus_metal", "lamp": "bus_foco", "clear": "bus_claro"}
SCREENS = {"screen_dials": (0, 0.5, 1, 1), "screen_radio": (0, 0, 0.5, 0.5), "screen_next": (0.5, 0.25, 1, 0.5), "screen_reader": (0.5, 0, 0.75, 0.25)}
LONGEST = {"bus_dorado": 0.9, "bus_pantalla": 9.0, "bus_foco": 9.0, "bus_metal": 9.0, "bus_claro": 9.0}


def moquette(n=512):
    """Tejido propio: abanicos en filas alternas con rayas finas. No reproduce la tela registrada de TfL."""
    y, x = (np.mgrid[0:n, 0:n] + 0.5) / n
    img = np.zeros((n, n, 3))
    red, coal, line = np.array([0.52, 0.022, 0.030]), np.array([0.045, 0.047, 0.050]), np.array([0.50, 0.40, 0.33])
    k = 4  # abanicos por baldosa
    best = np.full((n, n), -1.0)
    for row in range(-2, 2 * k + 2):  # cada fila tapa a la de encima
        cy = row / (2 * k)
        shift = 0.5 / k if row % 2 else 0
        dx = (x - shift + 0.5 / k) % (1 / k) - 0.5 / k
        d = np.hypot(dx, y - cy) * k / 0.5  # 1 = borde del abanico
        m = (d < 1) & (y >= cy)
        band = np.floor(d * 5).astype(int)
        col = np.where((band % 2 == 0)[..., None], red, coal)
        edge = np.minimum(np.abs(d * 5 - np.round(d * 5)), 1)
        col = np.where((edge < 0.085)[..., None], line, col)
        best = np.where(m, 1, best)
        img = np.where(m[..., None], col, img)
    rng = np.random.default_rng(7)
    weave = 0.86 + 0.14 * np.sin(x * n * np.pi / 2) * np.sin(y * n * np.pi / 2) + rng.normal(0, 0.05, (n, n))
    return textures.image("bus_tela", textures.srgb(img * weave[..., None]))


def speckle(n=512):
    """Suelo gris oscuro con motas."""
    rng = np.random.default_rng(3)
    img = np.full((n, n, 3), 0.048) * (1 + rng.normal(0, 0.10, (n, n, 1)))
    yy, xx = np.mgrid[0:n, 0:n]
    for _ in range(1500):
        cx, cy, r, c = *rng.uniform(0, n, 2), rng.uniform(0.7, 1.9), rng.uniform(0.10, 0.42)
        x0, y0 = int(cx) - 3, int(cy) - 3
        ii, jj = np.arange(y0, y0 + 7) % n, np.arange(x0, x0 + 7) % n
        g = np.hypot(np.arange(x0, x0 + 7) - cx, (np.arange(y0, y0 + 7) - cy)[:, None]) < r
        img[np.ix_(ii, jj)] = np.where(g[..., None], c * np.array([1, 1, 0.95]), img[np.ix_(ii, jj)])
    return textures.image("bus_suelo", textures.srgb(img * [1.06, 1.0, 0.95]))


def screens(w=1024):
    """Relojes, equipo de a bordo, próxima parada y lector: dibujos propios, sin marcas."""
    ink, amber, cyan = (0.85, 0.87, 0.88), (1.0, 0.42, 0.02), (0.10, 0.55, 0.75)
    items = []
    dials = [(0.25, "km/h", 100, 20, 6), (0.75, "x100", 30, 5, 7)]
    for cx, unit, top, step, _ in dials:
        items.append((unit, cx, 0.66, 0.020, ink, "CENTER", 0.0))
        for q in range(0, top + 1, step):
            a = np.radians(225 - 270 * q / top)
            items.append((str(q), cx + 0.150 * np.cos(a), 0.75 + 0.150 * np.sin(a), 0.027, ink, "CENTER", 0.001))
    items += [("24", 0.5, 0.80, 0.050, ink, "CENTER", 0.003), ("D", 0.5, 0.70, 0.050, (0.1, 0.7, 0.2), "CENTER", 0.003)]
    items += [("Línea 24", 0.03, 0.44, 0.040, ink, "LEFT", 0.002), ("En hora", 0.03, 0.36, 0.034, (0.1, 0.7, 0.2), "LEFT", 0.001), ("Salón", 0.03, 0.09, 0.028, ink, "LEFT", 0.0), ("Avisos", 0.20, 0.09, 0.028, ink, "LEFT", 0.0), ("Radio", 0.37, 0.09, 0.028, ink, "LEFT", 0.0)]
    items += [("24", 0.75, 0.375, 0.15, amber, "CENTER", 0.0)]
    items += [("OK", 0.625, 0.125, 0.09, (0.03, 0.10, 0.05), "CENTER", 0.002)]
    im = textures.text_image("bus_pantalla", w, w, (0.004, 0.005, 0.007), items)
    px = np.empty(w * w * 4, np.float32)
    im.pixels.foreach_get(px)
    bpy.data.images.remove(im)
    px = px.reshape(w, w, 4)[..., :3].copy()
    y, x = (np.mgrid[0:w, 0:w] + 0.5) / w

    def paint(mask, col):
        px[mask] = textures.srgb(np.array(col, float))

    for cx, _, top, step, needle in dials:
        dx, dy = x - cx, y - 0.75
        r = np.hypot(dx, dy)
        part = (225 - np.degrees(np.arctan2(dy, dx))) % 360 / 270 * top
        paint((r > 0.196) & (r < 0.200), cyan)
        for every, r0, half in ((step, 0.172, 0.0018), (step / 5, 0.182, 0.0010)):
            off = np.abs(part / every - np.round(part / every)) * every / top * 270 * np.pi / 180 * r
            paint((r > r0) & (r < 0.192) & (off < half) & (part <= top * 1.001), ink)
        a = np.radians(225 - 270 * needle / top)
        along, across = dx * np.cos(a) + dy * np.sin(a), np.abs(-dx * np.sin(a) + dy * np.cos(a))
        paint((along > -0.02) & (along < 0.165) & (across < 0.0030), (0.9, 0.05, 0.02))
        paint(r < 0.017, (0.03, 0.03, 0.03))
    for i, c in enumerate(((0.05, 0.35, 0.7), (0.05, 0.35, 0.7), (0.35, 0.05, 0.05))):  # botones de la pantalla
        x0 = 0.02 + 0.165 * i
        edge = (np.abs(x - x0 - 0.07) < 0.072) & (np.abs(y - 0.09) < 0.042)
        paint(edge & ~((np.abs(x - x0 - 0.07) < 0.069) & (np.abs(y - 0.09) < 0.039)), c)
    paint((y > 0.185) & (y < 0.205) & (x > 0.03) & (x < 0.47), (0.05, 0.06, 0.07))
    paint((y > 0.185) & (y < 0.205) & (x > 0.03) & (x < 0.30), cyan)
    read = (x > 0.5) & (x < 0.75) & (y < 0.25)
    dark = px.mean(-1) < 0.12
    paint(read & dark, (0.35, 0.50, 0.36))
    led = (x > 0.5) & (y > 0.25) & (y < 0.5)  # matriz de puntos
    g = ((x * w) % 8 - 4) ** 2 + ((y * w) % 8 - 4) ** 2 < 9
    px[led & ~g] *= 0.12
    return textures.image("bus_pantalla", px)


def refine(v, f, tag, limit, nr):
    """Parte las aristas largas sin abrir juntas, para que la luz por vértice tenga detalle. `nr`: normales por esquina."""
    v = np.asarray(v, float)
    for _ in range(9):
        e = np.sort(np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]), axis=1)
        uniq, inv = np.unique(e, axis=0, return_inverse=True)
        inv = inv.reshape(3, -1)
        length = np.linalg.norm(v[uniq[:, 0]] - v[uniq[:, 1]], axis=1)
        lim = np.zeros(len(uniq))
        np.maximum.at(lim, inv.ravel(), np.tile(limit[tag], 3))
        cut = length > lim
        if not cut.any():
            break
        ids = np.full(len(uniq), -1)
        ids[cut] = len(v) + np.arange(cut.sum())
        v = np.vstack([v, (v[uniq[cut, 0]] + v[uniq[cut, 1]]) / 2])
        F, T, R = [], [], []
        half = (nr + nr[:, [1, 2, 0]]) / 2
        for t, (a, b, c) in enumerate(f):
            m = [ids[inv[k, t]] for k in range(3)]
            n = sum(q >= 0 for q in m)
            at = {i: nr[t, k] for k, i in enumerate((a, b, c))} | {m[k]: half[t, k] for k in range(3) if m[k] >= 0}
            if n == 0:
                new = [(a, b, c)]
            elif n == 3:
                new = [(a, m[0], m[2]), (m[0], b, m[1]), (m[2], m[1], c), (m[0], m[1], m[2])]
            else:
                p = [a, b, c]
                k = next(i for i in range(3) if (m[i] >= 0 and n == 1) or (n == 2 and m[i] < 0))
                p, q = [p[(k + i) % 3] for i in range(3)], [m[(k + i) % 3] for i in range(3)]
                new = [(p[0], q[0], p[2]), (q[0], p[1], p[2])] if n == 1 else [(p[0], p[1], q[1]), (p[0], q[1], q[2]), (q[2], q[1], p[2])]
            F += new
            T += [tag[t]] * len(new)
            R += [[at[i] for i in q] for q in new]
        f, tag, nr = np.array(F), np.array(T), np.array(R)
    return v, f, tag, nr


def make(m, first, normals):
    names = list(dict.fromkeys(m.m))
    tri, tag = [], []
    for q, x in zip(m.f, m.m):
        for i in range(1, len(q) - 1):
            tri.append((q[0], q[i], q[i + 1]))
            tag.append(names.index(x))
    v, idx = np.unique(np.round(np.array(m.v), 5), axis=0, return_inverse=True)
    f = idx.ravel()[np.array(tri)]
    tag = np.array(tag)
    given = np.zeros((len(m.v), 3))
    given[first:] = normals
    nr = given[np.array(tri)]
    ok = (f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 2] != f[:, 0])
    ok &= np.linalg.norm(np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]), axis=1) > 1e-9
    f, tag, nr = f[ok], tag[ok], nr[ok]
    pieces, names = [n.partition("@")[2] for n in names], [n.partition("@")[0] for n in names]
    own = [MATERIAL.get(n, "bus_pantalla" if n in SCREENS else "bus_liso") for n in names]
    v, f, tag, nr = refine(v, f, tag, np.array([1.2 if n == "dark" else LONGEST.get(o, 0.46) for n, o in zip(names, own)]), nr)
    mats = {}
    images = {"bus_tela": moquette(), "bus_suelo": speckle(), "bus_pantalla": screens()}
    c = textures.srgb(np.array(list(PALETTE.values())))
    images["bus_liso"] = textures.image("bus_paleta", np.repeat(np.repeat(c[None], 8, 0), 8, 1))
    for name, (col, metal, rough, _) in SPEC.items():
        mt = mats[name] = bpy.data.materials.new(name)
        mt.use_nodes = True
        nt = mt.node_tree
        b = nt.nodes["Principled BSDF"]
        b.inputs["Base Color"].default_value = (*col, 1)
        b.inputs["Metallic"].default_value, b.inputs["Roughness"].default_value = metal, rough
        mt.use_backface_culling = name != "bus_claro"
        if name in images:
            t = nt.nodes.new("ShaderNodeTexImage")
            t.image = images[name]
            nt.links.new(t.outputs[0], b.inputs["Base Color"])
            if name == "bus_pantalla":
                nt.links.new(t.outputs[0], b.inputs["Emission Color"])
                b.inputs["Emission Strength"].default_value = 1.0
        if name == "bus_foco":
            b.inputs["Emission Color"].default_value, b.inputs["Emission Strength"].default_value = (*col, 1), 1.0
        if name == "bus_claro":
            b.inputs["Alpha"].default_value = 0.14
            mt.surface_render_method = "BLENDED"
    me = bpy.data.meshes.new("interior")
    me.from_pydata([tuple(p) for p in v], [], [tuple(int(i) for i in t) for t in f])
    used = list(SPEC)
    for n in used:
        me.materials.append(mats[n])
    me.polygons.foreach_set("material_index", [used.index(own[t]) for t in tag])
    # UV: baldosa en metros por el eje dominante, celda de paleta o recorte de pantalla
    P = v[f]
    N = np.abs(np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]))
    axis = N.argmax(1)
    uv = np.zeros((len(f), 3, 2))
    cells = list(PALETTE)
    for t, name in enumerate(names):
        s = tag == t
        if name in SCREENS:
            u0, v0, u1, v1 = SCREENS[name]
            k = np.flatnonzero(s)
            for g in np.split(k, np.flatnonzero(np.diff(k) > 1) + 1):  # cada pantalla es un cuadrilátero suelto
                q = P[g].reshape(-1, 3)
                c = q.mean(0)
                n = np.cross(P[g[0]][1] - P[g[0]][0], P[g[0]][2] - P[g[0]][0])
                r = np.cross((0, 0, 1), n)
                r /= np.linalg.norm(r)
                h = np.cross(n, r)
                h /= np.linalg.norm(h)
                a, b = (q - c) @ r, (q - c) @ h
                uv[g] = np.stack([u0 + (a - a.min()) / np.ptp(a) * (u1 - u0), v0 + (b - b.min()) / np.ptp(b) * (v1 - v0)], -1).reshape(-1, 3, 2)
        elif own[t] == "bus_liso":
            uv[s] = ((cells.index(name) + 0.5) / len(cells), 0.5)
        elif SPEC[own[t]][3]:
            for a, (i, j) in enumerate(((1, 2), (0, 2), (0, 1))):
                g = s & (axis == a)
                uv[g] = P[g][..., [i, j]] / SPEC[own[t]][3]
    kinds = ["", *saloon.PIVOTS]
    me.attributes.new("pieza", "INT", "FACE").data.foreach_set("value", [kinds.index(pieces[t]) for t in tag])
    me.uv_layers.new(name="UVMap").data.foreach_set("uv", uv.ravel())
    me.shade_smooth()
    me.set_sharp_from_angle(angle=np.radians(33))
    auto = np.empty(len(me.loops) * 3, np.float32)
    me.corner_normals.foreach_get("vector", auto)
    nr = nr.reshape(-1, 3)
    nr = np.where((np.abs(nr).sum(1) > 0.1)[:, None], nr, auto.reshape(-1, 3))
    me.normals_split_custom_set([tuple(q) for q in nr / np.linalg.norm(nr, axis=1, keepdims=True)])
    ob = bpy.data.objects.new("interior", me)
    bpy.context.scene.collection.objects.link(ob)
    return ob, images


def shell_object(regions):
    """La chapa con sus huecos, para que solo entre luz por donde hay cristal."""
    parts = shell.build(regions, turn=0.42, maxlen=1.6, eps=0.016, clear=0.07)
    V, F = [], []
    for k, p in parts.items():
        if k == "glass":
            continue
        for q, x in zip(p.f, p.m):
            if x != "glass":
                F.append(tuple(int(i) + len(V) for i in q))
        V += [tuple(q) for q in p.v]
    V += [(-60, -60, 0), (60, -60, 0), (60, 60, 0), (-60, 60, 0)]
    F.append(tuple(range(len(V) - 4, len(V))))
    me = bpy.data.meshes.new("caja")
    me.from_pydata(V, [], F)
    ob = bpy.data.objects.new("caja", me)
    bpy.context.scene.collection.objects.link(ob)
    m = bpy.data.materials.new("caja")
    m.use_nodes = True
    m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.22, 0.22, 0.22, 1)
    me.materials.append(m)
    return ob


def soften(p, n, e, r=0.17):
    """Media con los vértices vecinos que miran igual: quita el grano y las vetas de los triángulos finos."""
    from mathutils.kdtree import KDTree

    tree = KDTree(len(p))
    for i, q in enumerate(p):
        tree.insert(q, i)
    tree.balance()
    out = np.empty(len(p))
    for i, q in enumerate(p):
        near = tree.find_range(q, r)
        k = np.fromiter((j for _, j, _ in near), int, len(near))
        d = np.fromiter((x for _, _, x in near), float, len(near))
        w = (1.001 - d / r) * np.clip(n[k] @ n[i], 0, 1) ** 8
        out[i] = (e[k] * w).sum() / w.sum()
    return out


def light(ob, regions, samples):
    """Guarda en cada vértice la luz de un cielo blanco, con rebotes, relativa a la de la calle."""
    box = shell_object(regions)
    me = ob.data
    col = me.color_attributes.new("Luz", "FLOAT_COLOR", "CORNER")
    me.color_attributes.active_color = col
    sc = bpy.context.scene
    sc.world = bpy.data.worlds.new("cielo")
    sc.world.use_nodes = True
    sc.world.node_tree.nodes["Background"].inputs[0].default_value = (1, 1, 1, 1)
    sc.render.engine = "CYCLES"
    sc.cycles.samples, sc.cycles.use_denoising = samples, False
    sc.cycles.max_bounces = sc.cycles.diffuse_bounces = 4
    sc.render.bake.target = "VERTEX_COLORS"
    sc.render.bake.use_pass_color = False
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.bake(type="DIFFUSE", pass_filter={"DIRECT", "INDIRECT"})
    n = len(me.loops)
    px = np.empty(n * 4, np.float32)
    col.data.foreach_get("color", px)
    e = px.reshape(-1, 4)[:, :3].mean(1)
    vi, nr = np.empty(n, int), np.empty(n * 3, np.float32)
    me.loops.foreach_get("vertex_index", vi)
    me.corner_normals.foreach_get("vector", nr)
    key = np.c_[vi, np.round(nr.reshape(-1, 3) * 4).astype(int)]
    _, inv = np.unique(key, axis=0, return_inverse=True)
    inv = inv.ravel()
    e = (np.bincount(inv, e) / np.bincount(inv))
    first = np.unique(inv, return_index=True)[1]
    e = soften(np.array([me.vertices[i].co for i in vi[first]]), nr.reshape(-1, 3)[first], e)[inv]
    print("luz: percentiles 5/50/95 =", np.percentile(e, (5, 50, 95)).round(3))
    lum = np.clip(0.30 + 1.5 * np.clip(e, 0, 1) ** 0.65, 0, 1)  # el 0,30 es la luz de los focos del salón
    px = np.ones((n, 4), np.float32)
    px[:, :3] = lum[:, None]
    me.color_attributes.remove(col)
    out = me.color_attributes.new("Luz", "BYTE_COLOR", "CORNER")
    out.data.foreach_set("color", px.ravel())
    me.color_attributes.active_color = out
    bpy.data.objects.remove(box)


def split(ob):
    """Separa lo que se mueve o cambia: cada pieza sale con su nombre, su pivote y su eje."""
    import bmesh

    for k, (name, pivot) in enumerate([("interior", None), *saloon.PIVOTS.items()]):
        me = ob.data.copy()
        bm = bmesh.new()
        bm.from_mesh(me)
        kind = bm.faces.layers.int["pieza"]
        bmesh.ops.delete(bm, geom=[q for q in bm.faces if q[kind] != k], context="FACES")
        bm.to_mesh(me)
        bm.free()
        me.attributes.remove(me.attributes["pieza"])
        part = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(part)
        if pivot:
            part["pivote"], part["eje"] = [float(q) for q in pivot[0]], [float(q) for q in pivot[1]]
    bpy.data.objects.remove(ob)


def main():
    for coll in (bpy.data.objects, bpy.data.meshes, bpy.data.materials):
        for x in list(coll):
            coll.remove(x)
    regions = layout.build(1)
    ob, images = make(*saloon.build(regions))
    print("interior:", len(ob.data.polygons), "triángulos")
    count = np.bincount([p.material_index for p in ob.data.polygons], minlength=len(SPEC))
    print("  " + ", ".join(f"{k} {c}" for k, c in zip(SPEC, count)))
    light(ob, regions, 24 if "--quick" in ARGS else 160)
    ob.name = "todo"
    split(ob)
    os.makedirs(OUT, exist_ok=True)
    raw = ARGS[ARGS.index("--glb") + 1]
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.export_scene.gltf(filepath=raw, export_format="GLB", export_yup=True, export_tangents=False, export_animations=False, export_image_format="JPEG", export_image_quality=88,
                              export_extras=True, export_vertex_color="ACTIVE", export_all_vertex_colors=False)
    blend = os.path.join(OUT, "interior.blend")
    for im in images.values():
        im.pack()
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=blend, compress=True)
    for name in ("interior.blend", "interior.glb"):
        export.card(os.path.join(OUT, name))


if __name__ == "__main__":
    main()
