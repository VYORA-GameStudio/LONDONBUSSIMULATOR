"""Texturas propias generadas por script: suciedad, oclusión, paleta, rótulos y matrículas."""
import os

import bpy
import numpy as np

import surface as S
from materials import PALETTE

FONT = os.path.join(bpy.utils.system_resource("DATAFILES", path="fonts"), "Inter.woff2")  # OFL 1.1


def image(name, rgb, colorspace="sRGB"):
    """`rgb`: (alto, ancho, 3) con la fila 0 abajo, en valores de fichero 0..1."""
    h, w = rgb.shape[:2]
    im = bpy.data.images.new(name, w, h, alpha=False)
    im.colorspace_settings.name = colorspace
    px = np.ones((h, w, 4), np.float32)
    px[..., :3] = np.clip(rgb, 0, 1)
    im.pixels.foreach_set(px.ravel())
    im.update()
    return im


def srgb(c):
    c = np.clip(c, 0, 1)
    return np.where(c <= 0.0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - 0.055)


def noise(P, scale, seed):
    """Ruido de valor trilineal en 3D: no se nota el corte de la carta."""
    q = P * scale + 100.0
    i = np.floor(q).astype(np.int64)
    f = q - i
    f = f * f * (3 - 2 * f)

    def h(d):
        a = i + d
        n = (a[..., 0] * 374761393 + a[..., 1] * 668265263 + a[..., 2] * 2147483647 + seed * 144665) & 0xFFFFFFFF
        n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
        return ((n ^ (n >> 16)) & 0xFFFF) / 65535.0

    out = 0
    for x in (0, 1):
        for y in (0, 1):
            for z in (0, 1):
                w = np.where(x, f[..., 0], 1 - f[..., 0]) * np.where(y, f[..., 1], 1 - f[..., 1]) * np.where(z, f[..., 2], 1 - f[..., 2])
                out = out + w * h(np.array([x, y, z]))
    return out


def texel_positions(w, h):
    """Posición 3D de cada texel del mapa de carrocería (inversa de shell.body_uv)."""
    u = ((np.arange(w) + 0.5) / w - 0.003) / 0.994 * (S.S_FRONT_C - S.S_REAR_C)
    t = (np.arange(h // 2) + 0.5) / h
    v = np.clip((t - 0.003) / 0.494 * S.VMAX, 0, S.VMAX)
    U, V = np.meshgrid(u, v)
    return np.concatenate([S.base((S.S_REAR_C - U) % S.SMAX, V), S.base((S.S_REAR_C + U) % S.SMAX, V)])


def dirt(P):
    """Suciedad 0..1: salpicadura baja, estelas tras las ruedas y polvo en la trasera."""
    x, y, z = P[..., 0], P[..., 1], P[..., 2]
    n1, n2, n3 = noise(P, 1.6, 1), noise(P, 6.0, 2), noise(P, 23.0, 3)
    grain = 0.45 * n1 + 0.33 * n2 + 0.22 * n3
    low = np.clip((0.95 - z) / 0.75, 0, 1) ** 1.7
    d = low * (0.25 + 0.75 * grain) * 0.75
    for yc in (0.0, S.WHEELBASE):
        r = np.hypot(y - yc, z - 0.5)
        halo = np.clip(1 - np.abs(r - 0.60) / 0.16, 0, 1) * (z < 1.3)
        wake = np.clip(1 - (yc - y - 0.5) / 1.5, 0, 1) * (y < yc - 0.45) * np.clip((0.95 - z) / 0.6, 0, 1)
        d += (0.22 * halo + 0.30 * wake) * (0.3 + 0.7 * grain) * (np.abs(x) > 1.0)
    streak = noise(P * np.array([1, 1, 0.06]), 26.0, 5)
    d += np.clip(streak - 0.62, 0, 1) * 0.30 * np.clip((z - 0.4) / 1.5, 0, 1) * (z < 3.6)
    d += np.clip((-2.2 - y) / 0.4, 0, 1) * (0.05 + 0.13 * grain) * np.clip((2.6 - z) / 2, 0, 1)
    d += np.clip((z - 4.2) / 0.1, 0, 1) * 0.10 * n2 * (np.abs(x) > 0.05)
    return np.clip(d, 0, 0.8)


def body_maps(ao, w=2048, h=1024):
    """Color (multiplica a la pintura) y ORM: oclusión en R, rugosidad en G, metal en B."""
    P = texel_positions(w, h)
    d = dirt(P)[..., None]
    tint = 1 - d * (1 - np.array([0.40, 0.37, 0.33]))
    base = image("bus_body_base", srgb(tint))
    dd = dirt(P[1::2, 1::2])
    a = np.ones((h // 2, w // 2)) if ao is None else ao
    a = 0.12 + 0.88 * np.clip(a, 0, 1)
    rough = np.clip(0.42 + 0.58 * np.clip(dd * 1.5, 0, 1) + 0.05 * noise(P[1::2, 1::2], 3.0, 9), 0, 1)
    orm = image("bus_body_orm", np.stack([a, rough, np.ones_like(a)], -1), "Non-Color")
    return base, orm


def palette():
    c = srgb(np.array(list(PALETTE.values())))
    return image("bus_palette", np.repeat(np.repeat(c[None], 8, 0), 8, 1))


def text_image(name, w, h, bg, items):
    """Dibuja textos con geometría y una cámara ortográfica. items: (texto, x, y, alto, color, alinear)."""
    old = bpy.context.window.scene
    sc = bpy.data.scenes.new("rotulo")
    bpy.context.window.scene = sc
    font = bpy.data.fonts.load(FONT, check_existing=True)
    made = []

    def emit(col):
        m = bpy.data.materials.new("tmp")
        m.use_nodes = True
        nt = m.node_tree
        nt.nodes.clear()
        e, o = nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeOutputMaterial")
        e.inputs[0].default_value = (*col, 1)
        nt.links.new(e.outputs[0], o.inputs[0])
        made.append(m)
        return m

    for t, x, y, size, col, al, bold in items:
        c = bpy.data.curves.new("t", "FONT")
        c.body, c.font, c.size, c.align_x, c.align_y = t, font, size * 1.375, al, "CENTER"
        c.offset = bold
        c.materials.append(emit(col))
        o = bpy.data.objects.new("t", c)
        o.location = (x, y, 0)
        sc.collection.objects.link(o)
    me = bpy.data.meshes.new("bg")
    me.from_pydata([(-9, -9, -1), (99, -9, -1), (99, 99, -1), (-9, 99, -1)], [], [(0, 1, 2, 3)])
    me.materials.append(emit(bg))
    sc.collection.objects.link(bpy.data.objects.new("bg", me))
    cam = bpy.data.cameras.new("c")
    cam.type, cam.ortho_scale = "ORTHO", max(w / h, 1)
    co = bpy.data.objects.new("c", cam)
    co.location = (w / h / 2, 0.5, 5)
    sc.collection.objects.link(co)
    sc.camera = co
    sc.render.engine = "CYCLES"
    sc.cycles.samples, sc.cycles.use_denoising = 16, False
    sc.view_settings.view_transform = "Standard"
    sc.render.resolution_x, sc.render.resolution_y = w, h
    path = os.path.join(bpy.app.tempdir, name + ".png")
    sc.render.filepath = path
    sc.render.image_settings.file_format = "PNG"
    bpy.ops.render.render(write_still=True)
    raw = bpy.data.images.load(path)
    px = np.empty(w * h * 4, np.float32)
    raw.pixels.foreach_get(px)
    bpy.data.images.remove(raw)
    bpy.context.window.scene = old
    bpy.data.scenes.remove(sc)
    for m in made:
        bpy.data.materials.remove(m)
    return image(name, px.reshape(h, w, 4)[..., :3])


# Terminales de la 24 según las paradas de TfL (docs/preproduction/data): (texto, alto frontal, alto lateral)
DESTINATIONS = {"sur": ("Grosvenor Road", 0.38, 0.28), "norte": ("Royal Free Hospital", 0.315, 0.225)}


def blinds(way):
    """Rótulos frontal y lateral de un sentido."""
    ink, bg = (0.93, 0.93, 0.90), (0.0035, 0.0035, 0.004)
    text, front, side = DESTINATIONS[way]
    return {
        "blind_front": text_image(f"blind_front_{way}", 2048, 424, bg, [(text, 0.26, 0.49, front, ink, "LEFT", 0.004), ("24", 4.58, 0.49, 0.74, ink, "RIGHT", 0.012)]),
        "blind_side": text_image(f"blind_side_{way}", 1024, 280, bg, [("24", 0.18, 0.49, 0.56, ink, "LEFT", 0.010), (text, 1.16, 0.49, side, ink, "LEFT", 0.004)]),
    }


def signs():
    """Rótulos de la línea 24 y matrícula ficticia. Sin logotipos ni operador."""
    ink, bg = (0.93, 0.93, 0.90), (0.0035, 0.0035, 0.004)
    out = {
        **blinds("sur"),
        "blind_rear": text_image("blind_rear", 512, 512, bg, [("24", 0.5, 0.49, 0.60, ink, "CENTER", 0.010)]),
    }
    k = (0.004, 0.004, 0.004)
    a = text_image("p1", 1024, 219, (0.80, 0.80, 0.78), [("LBS 024", 2.338, 0.49, 0.70, k, "CENTER", 0.022)])
    b = text_image("p2", 1024, 219, (0.82, 0.54, 0.012), [("LBS 024", 2.338, 0.49, 0.70, k, "CENTER", 0.022)])
    px = []
    for im in (b, a):
        q = np.empty(1024 * 219 * 4, np.float32)
        im.pixels.foreach_get(q)
        px.append(q.reshape(219, 1024, 4)[..., :3])
        bpy.data.images.remove(im)
    out["plate"] = image("plate", np.concatenate(px))
    return out


def bake_ao(objects, w=1024, h=512, samples=48):
    """Oclusión horneada con Cycles sobre el mapa de carrocería."""
    im = bpy.data.images.new("ao_tmp", w, h, float_buffer=True)
    im.colorspace_settings.name = "Non-Color"
    im.pixels.foreach_set(np.ones(w * h * 4, np.float32))
    added = []
    for o in objects:
        for sl in o.material_slots:
            nt = sl.material.node_tree
            if any(n is nt.nodes.active and n.type == "TEX_IMAGE" and n.image == im for n in nt.nodes):
                continue
            n = nt.nodes.new("ShaderNodeTexImage")
            n.image = im
            nt.nodes.active = n
            added.append((nt, n))
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.samples = samples
    w0 = sc.world or bpy.data.worlds.new("ao")
    sc.world = w0
    w0.light_settings.distance = 1.2
    bpy.ops.object.select_all(action="DESELECT")
    for o in objects:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objects[0]
    bpy.ops.object.bake(type="AO", margin=6, use_clear=False)
    px = np.empty(w * h * 4, np.float32)
    im.pixels.foreach_get(px)
    for nt, n in added:
        nt.nodes.remove(n)
    bpy.data.images.remove(im)
    a = px.reshape(h, w, 4)[..., 0].copy()
    for _ in range(1):  # suaviza el grano sin cruzar los dos lados del mapa
        for half in (a[: h // 2], a[h // 2 :]):
            p = np.pad(half, 1, mode="edge")
            half[:] = (p[1:-1, 1:-1] * 4 + p[:-2, 1:-1] + p[2:, 1:-1] + p[1:-1, :-2] + p[1:-1, 2:]) / 8
    return a
