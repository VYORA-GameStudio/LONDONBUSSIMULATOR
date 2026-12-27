"""Exportación a GLB, incrustación de texturas y fichas de licencia."""
import json
import os
import struct

import bpy
import numpy as np

import scene
from materials import BODY_MAPS, EMISSION

TITLES = {
    "new_routemaster.blend": "Autobús del jugador, fuente editable de Blender",
    "exterior.glb": "Autobús del jugador, exterior",
    "interior.blend": "Interior del autobús del jugador, fuente editable de Blender",
    "interior.glb": "Autobús del jugador, interior y puesto de conducción",
    "blind_front.jpg": "Rótulo frontal de la 24 hacia el norte",
    "blind_side.jpg": "Rótulo lateral de la 24 hacia el norte",
}


def save(im, path, fmt, size=None):
    w, h = im.size
    px = np.empty(w * h * 4, np.float32)
    im.pixels.foreach_get(px)
    c = bpy.data.images.new("tmp_save", w, h, alpha=False)
    c.colorspace_settings.name = im.colorspace_settings.name
    c.pixels.foreach_set(px)
    if size:
        c.scale(*size)
    c.file_format = fmt
    c.save(filepath=path, quality=88)
    bpy.data.images.remove(c)


def encode(images):
    """Bytes de cada textura a tamaño completo y a la mitad (LOD1)."""
    out = {}
    for k, im in images.items():
        fmt = "PNG" if k in ("palette", "plate") else "JPEG"
        for half in (False, True):
            p = os.path.join(bpy.app.tempdir, f"{k}_{half}.{fmt.lower()}")
            size = (im.size[0] // 2, im.size[1] // 2) if half and k != "palette" else None
            save(im, p, fmt, size)
            with open(p, "rb") as f:
                out[(k, half)] = (f.read(), "image/png" if fmt == "PNG" else "image/jpeg")
    return out


def glb(path, pngs, half=False):
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.export_scene.gltf(
        filepath=path, export_format="GLB", use_selection=False, export_yup=True, export_apply=True,
        export_animations=False, export_cameras=False, export_lights=False, export_image_format="NONE",
        export_texcoords=True, export_normals=True, export_tangents=False, export_extras=False)
    patch(path, pngs, half)


def patch(path, pngs, half):
    """Añade texturas y factores al GLB: un único resultado, sin depender del exportador."""
    raw = open(path, "rb").read()
    n = struct.unpack_from("<I", raw, 12)[0]
    g = json.loads(raw[20 : 20 + n])
    body = bytearray(raw[20 + n + 8 :])
    for k in ("images", "textures", "samplers"):
        g.pop(k, None)
    g["samplers"] = [{"magFilter": 9729, "minFilter": 9987, "wrapS": 33071, "wrapT": 33071}]
    g["images"], g["textures"], ids = [], [], {}

    def tex(k):
        if k not in ids:
            data, mime = pngs[(k, half)]
            while len(body) % 4:
                body.append(0)
            g["bufferViews"].append({"buffer": 0, "byteOffset": len(body), "byteLength": len(data)})
            body.extend(data)
            g["images"].append({"name": k, "mimeType": mime, "bufferView": len(g["bufferViews"]) - 1})
            g["textures"].append({"sampler": 0, "source": len(g["images"]) - 1})
            ids[k] = len(g["textures"]) - 1
        return {"index": ids[k]}

    for m in g["materials"]:
        name = m["name"].split(".")[0]
        pbr = m.setdefault("pbrMetallicRoughness", {})
        if name in BODY_MAPS:
            pbr["baseColorTexture"] = tex("base")
            pbr["metallicRoughnessTexture"] = tex("orm")
            m["occlusionTexture"] = tex("orm")
            pbr["roughnessFactor"] = min(1.0, pbr.get("roughnessFactor", 1.0) / 0.44)
        elif name in ("interior", "plate") or name.startswith("blind"):
            t = tex({"interior": "palette"}.get(name, name))
            pbr["baseColorTexture"] = t
            pbr.pop("baseColorFactor", None)
            if name.startswith("blind"):
                m["emissiveTexture"] = t
                m["emissiveFactor"] = [EMISSION[name]] * 3
                m.get("extensions", {}).pop("KHR_materials_emissive_strength", None)
        if not m.get("extensions", True):
            m.pop("extensions")
    used = {e for m in g["materials"] for e in m.get("extensions", {})}
    g["extensionsUsed"] = sorted(used)
    g["asset"]["copyright"] = "Equipo LONDON BUS SIMULATOR (LicenseRef-LBS-Original)"
    while len(body) % 4:
        body.append(0)
    g["buffers"] = [{"byteLength": len(body)}]
    js = json.dumps(g, separators=(",", ":"), ensure_ascii=False).encode()
    js += b" " * (-len(js) % 4)
    with open(path, "wb") as f:
        f.write(struct.pack("<III", 0x46546C67, 2, 28 + len(js) + len(body)))
        f.write(struct.pack("<II", len(js), 0x4E4F534A) + js)
        f.write(struct.pack("<II", len(body), 0x004E4942) + body)


def report(path):
    tri = {}
    for o in bpy.context.scene.objects:
        if o.type == "MESH":
            o.data.calc_loop_triangles()
            tri[o.name] = len(o.data.loop_triangles)
    print(f"{path}: {sum(tri.values())} triángulos, {os.path.getsize(path) / 1048576:.2f} MB")
    print("  " + ", ".join(f"{k} {v}" for k, v in sorted(tri.items(), key=lambda x: -x[1])[:16]))


def save_blend(path, images):
    for im in images.values():
        im.pack()
    scene.sky()
    scene.cameras()
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=path, compress=True)


def card(path):
    name = os.path.basename(path)
    title = TITLES[name] + (" (LOD1)" if "lod1" in path else "")
    data = {
        "title": title, "author": "Equipo LONDON BUS SIMULATOR", "source": "propio", "license": "LicenseRef-LBS-Original", "checkedOn": "2026-12-27" if name.startswith("interior") else "2026-12-24",
        "notes": ("Tela, suelo y pantallas son dibujos propios: no reproducen la tapicería ni las marcas de TfL. " if name.startswith("interior") else "") + "Geometría y texturas generadas por pipeline/blender/bus. Rótulos dibujados con la fuente Inter (SIL OFL 1.1) incluida en Blender; solo se guarda la imagen. Fotografías usadas como guía visual, sin copiarlas: docs/etapa-1/autobus.md.",
    }
    with open(path + ".license.json", "w", encoding="utf8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.write("\n")
