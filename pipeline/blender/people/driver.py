"""Conductor del autobús: cuerpo, ropa, pelo y esqueleto.

  blender -b --factory-startup -P pipeline/blender/people/driver.py -- human_base_meshes_bundle.blend salida.glb

El cuerpo parte de «GEO-body_male_realistic», de las Human Base Meshes de Blender Studio (CC0, obra de Dan Ulrich):
https://download.blender.org/demo/asset-bundles/human-base-meshes/ (v1.4.1). Ropa, pelo, zapatos, colores y esqueleto son propios.
Metros; mira hacia −Y, con los pies en z = 0. En el GLB queda mirando hacia +Z.
"""
import os
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Vector, noise

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
SOURCE, RAW = sys.argv[sys.argv.index("--") + 1 :][:2]

NAVY, TRIM, SHIRT, TROUSER = (0.016, 0.024, 0.052), (0.42, 0.018, 0.022), (0.62, 0.66, 0.70), (0.020, 0.021, 0.024)
SKIN, LIP, HAIR, SHOE, SOLE = (0.50, 0.265, 0.165), (0.40, 0.13, 0.10), (0.022, 0.013, 0.008), (0.010, 0.009, 0.009), (0.028, 0.027, 0.026)
WHITE, IRIS, PUPIL = (0.72, 0.70, 0.67), (0.10, 0.055, 0.025), (0.004, 0.004, 0.004)
CUFF, HEM, NECK = 0.905, 0.925, 1.425  # alturas en reposo: puño, bajo de la chaqueta y cuello

# articulaciones del lado izquierdo del cuerpo (x > 0), medidas en la malla en reposo
SPINE = [("cadera", (0, 0.005, 0.93), (0, 0.0, 1.06)), ("abdomen", (0, 0.0, 1.06), (0, 0.0, 1.21)), ("pecho", (0, 0.0, 1.21), (0, 0.015, 1.42)),
         ("cuello", (0, 0.015, 1.42), (0, -0.02, 1.50)), ("cabeza", (0, -0.02, 1.50), (0, -0.03, 1.68))]
SIDE = [("clavicula", "pecho", (0.025, -0.02, 1.385), (0.165, 0.005, 1.375)), ("brazo", "clavicula", (0.165, 0.005, 1.375), (0.283, 0.004, 1.105)),
        ("antebrazo", "brazo", (0.283, 0.004, 1.105), (0.376, -0.066, 0.885)), ("mano", "antebrazo", (0.376, -0.066, 0.885), (0.405, -0.098, 0.800)),
        ("muslo", "cadera", (0.092, -0.005, 0.90), (0.128, 0.004, 0.495)), ("pierna", "muslo", (0.128, 0.004, 0.495), (0.168, 0.056, 0.085)), ("pie", "pierna", (0.168, 0.056, 0.085), (0.186, -0.075, 0.025))]
FINGERS = {"indice": ((-0.126, 0.799), (-0.169, 0.747)), "corazon": ((-0.105, 0.791), (-0.147, 0.721)), "anular": ((-0.0886, 0.788), (-0.113, 0.716)), "menique": ((-0.0714, 0.789), (-0.0636, 0.723)), "pulgar": ((-0.118, 0.850), (-0.176, 0.811))}

ease = lambda t: np.clip(t, 0, 1) ** 2 * (3 - 2 * np.clip(t, 0, 1))  # noqa: E731


def body():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    with bpy.data.libraries.load(SOURCE) as (_, to):
        to.objects = ["GEO-body_male_realistic"]
    ob = bpy.data.objects["GEO-body_male_realistic"]
    bpy.context.scene.collection.objects.link(ob)
    ob.modifiers.clear()
    ob.location = (0, 0, 0)
    for o in list(bpy.data.objects):
        if o != ob:
            bpy.data.objects.remove(o)
    return ob


def coords(me):
    v = np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get("co", v)
    return v.reshape(-1, 3)


def skeleton(v):
    arm = bpy.data.objects.new("esqueleto", bpy.data.armatures.new("esqueleto"))
    bpy.context.scene.collection.objects.link(arm)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode="EDIT")
    eb = arm.data.edit_bones

    def bone(name, a, b, parent):
        e = eb.new(name)
        e.head, e.tail = a, b
        if parent:
            e.parent = eb[parent]

    last = None
    for name, a, b in SPINE:
        bone(name, a, b, last)
        last = name
    hand = v[(v[:, 0] > 0.34) & (v[:, 2] < 0.88)]

    def at(y, z):  # centro del dedo: media de lo que lo rodea
        near = np.hypot(hand[:, 1] - y, hand[:, 2] - z)
        q = hand[near < max(0.011, near.min() + 0.005)]
        return (float((q[:, 0].min() + q[:, 0].max()) / 2), y, z)

    for s, sg in (("L", 1), ("R", -1)):
        flip = lambda p: (p[0] * sg, p[1], p[2])  # noqa: E731
        for name, parent, a, b in SIDE:
            bone(f"{name}_{s}", flip(a), flip(b), parent if parent in ("pecho", "cadera") else f"{parent}_{s}")
        for name, (a, b) in FINGERS.items():
            m = tuple(np.array(a) * 0.52 + np.array(b) * 0.48)
            p, q, r = at(*a), at(*m), at(*b)
            bone(f"{name}1_{s}", flip(p), flip(q), f"mano_{s}")
            bone(f"{name}2_{s}", flip(q), flip(r), f"{name}1_{s}")
    bpy.ops.object.mode_set(mode="OBJECT")
    return arm


def bind(ob, arm):
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    arm.select_set(True)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.parent_set(type="ARMATURE_AUTO")


def hairline(v):
    """Cuánto queda cada punto por encima del nacimiento del pelo."""
    return v[:, 2] - np.interp(v[:, 1], (-0.135, -0.10, -0.080, -0.066, -0.052, -0.032, 0.0, 0.03, 0.07), (1.652, 1.634, 1.612, 1.560, 1.560, 1.590, 1.545, 1.500, 1.478))


def kind_of(c, arm_side):
    """Qué es cada punto: piel, pelo, camisa, chaqueta, pantalón o nada (pie, que lo sustituye el zapato)."""
    k = np.full(len(c), "chaqueta", object)
    k[~arm_side & (c[:, 2] < HEM)] = "pantalon"
    k[~arm_side & (c[:, 2] < 0.075)] = "nada"
    k[arm_side & (c[:, 2] < CUFF)] = "piel"
    k[(c[:, 2] > NECK + 0.10 * (c[:, 1] + 0.02)) & (np.abs(c[:, 0]) < 0.10)] = "piel"
    k[(k == "piel") & (c[:, 2] > 1.45) & (hairline(c) > 0.006) & (np.abs(c[:, 0]) < 0.095)] = "pelo"
    return k


def dress(ob):
    """Ropa y pelo sobre la propia piel: se suaviza, se separa del cuerpo y se arruga. Así no asoma nada al moverse."""
    me = ob.data
    names = {g.index: g.name for g in ob.vertex_groups}
    limb = np.array([sum(g.weight for g in v.groups if names[g.group].split("_")[0] not in ("cadera", "abdomen", "pecho", "cuello", "cabeza", "clavicula", "muslo", "pierna", "pie")) > 0.5 for v in me.vertices])
    v = coords(me)
    limb &= (np.abs(v[:, 0]) > 0.17)
    limb |= (np.abs(v[:, 0]) > 0.27) & (v[:, 2] < 1.0) & (v[:, 2] > 0.6)
    bm = bmesh.new()
    bm.from_mesh(me)
    tag = bm.verts.layers.int.new("brazo")
    for q, on in zip(bm.verts, limb):
        q[tag] = int(on)
    # cortes limpios donde cambia la prenda: puños, bajo y cuello
    def cut(at, normal, keep):
        geom = [f for f in bm.faces if keep(f.calc_center_median(), sum(q[tag] for q in f.verts) * 2 >= len(f.verts))]
        geom += list({e for f in geom for e in f.edges}) + list({q for f in geom for q in f.verts})
        out = bmesh.ops.bisect_plane(bm, geom=geom, plane_co=at, plane_no=normal, dist=0.0008)["geom_cut"]
        for q in out:
            if isinstance(q, bmesh.types.BMVert):
                q[tag] = int(abs(q.co.x) > 0.24)

    for z in (CUFF, CUFF + 0.020):
        cut((0, 0, z), (0, 0, 1), lambda c, on: on and c.z < 1.0)
    cut((0, 0, HEM), (0, 0, 1), lambda c, on: not on and 0.85 < c.z < 1.0)
    for drop in (0, 0.016):
        cut((0, -0.02, NECK - drop), (0, -0.10, 1), lambda c, on: not on and c.z > 1.33 and abs(c.x) < 0.2)
    group = lambda f: kind_of(np.array([f.calc_center_median()]), np.array([sum(q[tag] for q in f.verts) * 2 >= len(f.verts)]))[0]  # noqa: E731
    cloth = [f for f in bm.faces if group(f) in ("chaqueta", "pantalon")]
    edges = {e for f in cloth for e in f.edges}
    bmesh.ops.subdivide_edges(bm, edges=list(edges), cuts=1, use_grid_fill=True, smooth=0.4)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if group(f) == "nada"], context="FACES")
    bm.faces.ensure_lookup_table()
    kinds = np.array([group(f) for f in bm.faces], object)
    bm.verts.index_update()
    of = [set() for _ in bm.verts]
    for f, k in zip(bm.faces, kinds):
        for q in f.verts:
            of[q.index].add(k)
    soft = {"chaqueta": 16, "pantalon": 16}
    link = [[e.other_vert(q).index for e in q.link_edges] for q in bm.verts]
    p = np.array([q.co for q in bm.verts])
    rest = p.copy()
    inner = np.array([bool(o) and o <= {"chaqueta", "pantalon"} for o in of])
    limbs = np.array([q[tag] for q in bm.verts], bool)
    for _ in range(max(soft.values())):
        p = np.where(inner[:, None], p * 0.45 + 0.55 * np.array([p[n].mean(0) for n in link]), p)
    for q, c in zip(bm.verts, p):
        q.co = c
    bm.normal_update()
    n = np.array([q.normal for q in bm.verts])
    push = np.zeros(len(p))
    for i, o in enumerate(of):
        x, y, z = rest[i]
        if o & {"pelo", "piel"} and z > 1.45:
            up = hairline(rest[i : i + 1])[0]
            push[i] = 0.013 * ease(up / 0.045) + 0.0035 * ease(up / 0.02) * noise.noise(Vector((x * 60, y * 22, z * 60)))
        elif "chaqueta" in o:
            fold = noise.noise(Vector((x * 9 + 3, y * 9, z * 26))) * 0.6 + noise.noise(Vector((x * 22, y * 22, z * 40))) * 0.4
            bend = np.exp(-(((z - 1.10) / 0.10) ** 2)) if limbs[i] else np.exp(-(((z - 1.02) / 0.09) ** 2))
            push[i] = (0.019 if limbs[i] else 0.021) + (0.0035 + 0.006 * bend) * fold
            if limbs[i]:
                push[i] += 0.007 * ease((1.02 - z) / 0.1)
            if "piel" in o:
                push[i] = 0.012 if limbs[i] else 0.010
        elif "pantalon" in o:
            fold = noise.noise(Vector((x * 16, y * 12 + 9, z * 20)))
            knee = np.exp(-(((z - 0.50) / 0.09) ** 2)) + np.exp(-(((z - 0.12) / 0.06) ** 2))
            push[i] = 0.013 + 0.020 * ease((0.62 - z) / 0.5) + (0.003 + 0.006 * knee) * fold
    p = p + n * push[:, None]
    # por dentro del muslo la tela no cruza al otro lado
    mid = ~limbs & (rest[:, 2] < 0.84) & (np.abs(rest[:, 0]) > 0.004)
    p[mid, 0] = np.sign(rest[mid, 0]) * np.maximum(np.abs(p[mid, 0]), 0.004)
    for q, c in zip(bm.verts, p):
        q.co = c
    col = bm.loops.layers.float_color.new("Color")
    mat = {"piel": 0, "pelo": 1, "chaqueta": 1, "pantalon": 1}
    for f, k in zip(bm.faces, kinds):
        c = np.mean([rest[q.index] for q in f.verts], 0)
        f.material_index = mat[k]
        f.smooth = True
        for loop in f.loops:
            loop[col] = (*paint(k, rest[loop.vert.index], c, limbs[loop.vert.index]), 1)
    bm.to_mesh(me)
    bm.free()


def paint(k, p, c, limb):
    x, y, z = p
    if k == "chaqueta":
        if limb and c[2] < CUFF + 0.020:
            return np.array(TRIM)
        if not limb and c[2] > NECK - 0.016 + 0.10 * (c[1] + 0.02):
            return np.array(SHIRT)
        if not limb and abs(c[0]) < 0.007 and c[1] < 0:
            return np.array(SHIRT) * 0.35  # cremallera
        return np.array(NAVY) * (1 + 0.25 * noise.noise(Vector((x * 7, y * 7, z * 7))))
    if k == "pantalon":
        return np.array(TROUSER) * (1 + 0.25 * noise.noise(Vector((x * 8, y * 8, z * 8))))
    out = np.array(SKIN) * (1 + 0.10 * noise.noise(Vector((x * 25, y * 25, z * 25))))
    if z > 1.44:
        lip = ease(1.4 - ((x / 0.027) ** 2 + ((z - 1.5015) / 0.0085) ** 2)) * (y < -0.135)
        out = out * (1 - lip) + np.array(LIP) * lip
        brow = ease(1.6 - (((abs(x) - 0.032) / 0.021) ** 2 + ((z - 1.5915 - 0.10 * (0.032 - abs(abs(x) - 0.030))) / 0.0058) ** 2)) * (y < -0.09)
        out = out * (1 - 0.85 * brow) + np.array(HAIR) * 0.85 * brow
        up = ease((hairline(np.array([p]))[0] + 0.001) / 0.007) * (abs(x) < 0.088 or z > 1.60)
        out = out * (1 - up) + np.array(HAIR) * (1 + 0.5 * noise.noise(Vector((x * 90, y * 30, z * 90)))) * up
        beard = 0.30 * ease((1.523 - z) / 0.03) * ease((-0.02 - y) / 0.03) * ease((z - 1.452) / 0.02)
        out = out * (1 - beard) + np.array([0.20, 0.13, 0.10]) * beard
    elif limb:
        out = out * (1.0 - 0.12 * ease((0.76 - z) / 0.03))
    return out


def extra(name, verts, faces, colors, bone_weights, arm, mat):
    """Malla propia con pesos ya decididos."""
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(q) for q in verts], [], faces)
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    col = me.color_attributes.new("Color", "FLOAT_COLOR", "CORNER")
    col.data.foreach_set("color", np.array([(*colors[i], 1) for i in (loop.vertex_index for loop in me.loops)], np.float32).ravel())
    me.shade_smooth()
    for q in mat:
        me.materials.append(q)
    for bone, w in bone_weights.items():
        g = ob.vertex_groups.new(name=bone)
        for i, x in enumerate(np.broadcast_to(w, len(verts))):
            if x > 0:
                g.add([i], float(x), "REPLACE")
    ob.modifiers.new("esqueleto", "ARMATURE").object = arm
    ob.parent = arm
    return ob


def shoe(sg):
    """Zapato liso: secciones a lo largo del pie, con suela marcada."""
    t = np.array([0, 0.03, 0.09, 0.18, 0.30, 0.45, 0.60, 0.74, 0.86, 0.94, 0.985, 1.0])
    half = np.array([0.012, 0.026, 0.034, 0.037, 0.037, 0.039, 0.045, 0.049, 0.045, 0.034, 0.019, 0.006])
    top = np.array([0.060, 0.082, 0.100, 0.112, 0.110, 0.088, 0.068, 0.056, 0.049, 0.043, 0.036, 0.028])
    n = 20
    v, c = [], []
    for u, w, h in zip(t, half, top):
        y, x0 = 0.112 - 0.283 * u, 0.170 + 0.020 * u + 0.012 * np.sin(u * np.pi) * 0.5
        for a in np.linspace(0, 2 * np.pi, n, endpoint=False):
            s, k = np.sin(a), np.cos(a)
            low = s < -0.25
            z = 0.0 if s < -0.7 else (0.020 if low else 0.020 + (h - 0.020) * max(0, s + 0.25) / 1.25)
            wide = w * (1.06 if low else 1.0) * np.sign(k) * abs(k) ** (0.55 if low else 0.8)
            v.append((sg * (x0 + wide), y, z))
            c.append(SOLE if low else SHOE)
    f = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j)[:: -sg] for i in range(len(t) - 1) for j in range(n)]
    f += [tuple(range(n))[::sg], tuple((len(t) - 1) * n + j for j in range(n))[:: -sg]]
    return np.array(v), f, c


def eye(sg):
    v, c = [], []
    n, m, r = 20, 14, 0.0121
    o = np.array([sg * 0.0338, -0.1218, 1.5737])
    for i in range(m + 1):
        a = np.pi * i / m
        for j in range(n):
            b = 2 * np.pi * j / n
            d = np.array([np.sin(a) * np.cos(b), -np.cos(a), np.sin(a) * np.sin(b)])
            v.append(o + r * d)
            c.append(PUPIL if a < 0.25 else IRIS if a < 0.55 else WHITE)
    f = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(m) for j in range(n)]
    return np.array(v), f, c


def material(name, rough):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value = rough
    a = nt.nodes.new("ShaderNodeVertexColor")
    a.layer_name = "Color"
    nt.links.new(a.outputs[0], b.inputs["Base Color"])
    m.use_backface_culling = True
    return m


def join(name, parts):
    bpy.ops.object.select_all(action="DESELECT")
    for p in parts:
        p.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.join()
    parts[0].name = parts[0].data.name = name
    return parts[0]


def main():
    ob = body()
    arm = skeleton(coords(ob.data))
    bind(ob, arm)
    missing = [i for i, q in enumerate(ob.data.vertices) if not q.groups]
    print("vértices sin peso:", len(missing))
    mats = [material("piel", 0.52), material("ropa", 0.86)]
    ob.data.materials.clear()
    for m in mats:
        ob.data.materials.append(m)
    dress(ob)
    # los cuatro huesos que más pesan, para la gráfica
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.ops.object.vertex_group_limit_total(limit=4)
    bpy.ops.object.vertex_group_normalize_all()
    # la cabeza va aparte: en primera persona no se dibuja
    head = ob.copy()
    head.data = ob.data.copy()
    bpy.context.scene.collection.objects.link(head)
    for o, above in ((ob, False), (head, True)):
        bm = bmesh.new()
        bm.from_mesh(o.data)
        skin = lambda f: f.calc_center_median().z > 1.40 and abs(f.calc_center_median().x) < 0.11  # noqa: E731
        col = bm.loops.layers.float_color["Color"]
        shirt = lambda f: all(sum(abs(loop[col][i] - SHIRT[i]) for i in range(3)) < 0.01 for loop in f.loops)  # noqa: E731
        up = lambda f: skin(f) and (f.material_index == 0 or not (shirt(f) or f.calc_center_median().z < 1.45))  # noqa: E731
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if up(f) != above], context="FACES")
        bm.to_mesh(o.data)
        bm.free()
    eyes = [extra(f"ojo{sg}", *eye(sg), {"cabeza": 1.0}, arm, mats) for sg in (1, -1)]
    shoes = []
    for sg, s in ((1, "L"), (-1, "R")):
        o = extra(f"zapato_{s}", *shoe(sg), {f"pie_{s}": 1.0}, arm, mats)
        for q in o.data.polygons:
            q.material_index = 1
        shoes.append(o)
    head = join("cabeza_malla", [head, *eyes])
    ob = join("cuerpo_malla", [ob, *shoes])
    for o in (ob, head):
        bpy.context.view_layer.objects.active = o
        o.data.shade_smooth()
        c = o.data.color_attributes["Color"]
        o.data.color_attributes.active_color = c
        for a in [q for q in o.data.uv_layers]:
            o.data.uv_layers.remove(a)
        for a in [q.name for q in o.data.attributes if q.name in ("brazo", ".sculpt_mask", ".sculpt_face_set")]:
            o.data.attributes.remove(o.data.attributes[a])
        o.data.calc_loop_triangles()
        print(o.name, len(o.data.vertices), "vértices,", len(o.data.loop_triangles), "triángulos")
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(ROOT, "assets-src/people/driver.blend"), compress=True)
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.export_scene.gltf(filepath=RAW, export_format="GLB", export_yup=True, export_animations=False, export_skins=True, export_vertex_color="NAME", export_vertex_color_name="Color", export_all_vertex_colors=False, export_def_bones=False)


main()
