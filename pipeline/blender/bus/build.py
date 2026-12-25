"""Construye el New Routemaster completo con una orden.

  blender -b --factory-startup -P pipeline/blender/bus/build.py [-- --quick --only-lod0 --out RUTA]

Escribe assets-src/buses/player/new_routemaster.blend y exterior.glb, el LOD1 y sus fichas.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import bpy  # noqa: E402

import export  # noqa: E402
import fittings  # noqa: E402
import interior  # noqa: E402
import layout  # noqa: E402
import lights  # noqa: E402
import materials  # noqa: E402
import meshes  # noqa: E402
import shell  # noqa: E402
import surface as S  # noqa: E402
import textures  # noqa: E402
import wheels  # noqa: E402

ARGS = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
OUT = ARGS[ARGS.index("--out") + 1] if "--out" in ARGS else os.path.join(ROOT, "assets-src", "buses")

# canto exterior de cada hoja (y sobre la chapa); recorridos en docs/etapa-1/autobus.md
DOOR_PIVOT = {
    "door_front_a": 7.905, "door_front_b": 6.655,
    "door_middle_a": 4.585, "door_middle_b": 3.325,
    "door_rear_a": -1.085, "door_rear_b": -1.90,
}


def clean():
    for coll in (bpy.data.objects, bpy.data.meshes, bpy.data.materials, bpy.data.images, bpy.data.collections, bpy.data.curves):
        for x in list(coll):
            coll.remove(x)


def bodywork(B, regions, detail):
    opt = {} if detail else dict(turn=0.42, maxlen=1.6, eps=0.016, clear=0.07)
    parts = shell.build(regions, **opt)
    names = {"body": "exterior", "glass": "exterior", "plates": "rotulos"}
    parents, obs = {}, {}
    for k in sorted(parts):
        p = parts[k]
        col = names.get(k, "puertas" if k.startswith("door") else "rotulos")
        origin, parent = (0, 0, 0), None
        if k in DOOR_PIVOT:
            origin = tuple(S.base(S.near(DOOR_PIVOT[k], 1.0)[0], 1.0) * [1, 1, 0] + [0, 0, 0.335])
            if k == "door_rear_b":  # la hoja curva gira sobre la jamba trasera
                origin = (*max((tuple(q) for q in p.v), key=lambda q: q[0])[:2], 0.335)
            group = k[:-2]
            if group != "door_middle":
                if group not in parents:
                    parents[group] = B.empty(group, origin, "puertas")
                parent = parents[group]
        obs[k] = B.object(k, p.v, p.f, p.m, col, uv=p.uv, n=p.n, origin=origin, parent=parent)
    return obs


def make(detail, images):
    clean()
    B = meshes.Builder(materials.make(images() if images else None), bpy.context.scene.collection)
    regions = layout.build(detail)
    obs = bodywork(B, regions, detail)
    wheels.build(B, detail)
    lights.build(B, detail)
    fittings.build(B, detail)
    interior.build(B, regions, detail)
    return B, obs


def main():
    quick = "--quick" in ARGS
    store = {}

    def images():
        store.update(textures.signs(), palette=textures.palette())
        store["base"], store["orm"] = textures.body_maps(None)
        return store

    B, obs = make(1, images)
    if not quick:
        ao = textures.bake_ao([o for k, o in obs.items() if k == "body" or k.startswith("door")])
        old = store["orm"]
        base2, store["orm"] = textures.body_maps(ao)
        bpy.data.images.remove(base2)
        bpy.data.images.remove(old)
        store["orm"].name = "bus_body_orm"
    pngs = export.encode(store)
    os.makedirs(os.path.join(OUT, "player"), exist_ok=True)
    os.makedirs(os.path.join(OUT, "lod1"), exist_ok=True)
    north = os.path.join(OUT, "player", "norte")
    os.makedirs(north, exist_ok=True)
    signs = []
    for k, im in textures.blinds("norte").items():
        signs.append(os.path.join(north, k + ".jpg"))
        export.save(im, signs[-1], "JPEG", (im.size[0] // 2, im.size[1] // 2))
        bpy.data.images.remove(im)
    glb = os.path.join(OUT, "player", "exterior.glb")
    export.glb(glb, pngs)
    export.report(glb)
    blend = os.path.join(OUT, "player", "new_routemaster.blend")
    export.save_blend(blend, store)
    files = [glb, blend, *signs]
    if "--only-lod0" not in ARGS:
        make(0, None)
        lod = os.path.join(OUT, "lod1", "exterior.glb")
        export.glb(lod, pngs, half=True)
        export.report(lod)
        files.append(lod)
    for f in files:
        export.card(f)


if __name__ == "__main__":
    main()
