"""Monumentos de Whitehall en su sitio. Uso:

blender -b --factory-startup --python-exit-code 1 -P build_monuments.py -- <sector.json> <texturas> <salida> <monuments|statues|parade> [f=rápido]
"""
import math
import os
import sys

import bpy
from mathutils import Matrix

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import monuments  # noqa: E402
import parade  # noqa: E402
import statues  # noqa: E402
import street  # noqa: E402
from build_treasury import bake, report  # noqa: E402
from materials import STONES, materials  # noqa: E402
from mesh import place  # noqa: E402


def main():
    path, textures, out, name, *fast = sys.argv[sys.argv.index("--") + 1:]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s, col = street.Sector(path), bpy.context.scene.collection
    mats, made, root = materials(textures, STONES[:1]), {}, bpy.data.objects.new({"monuments": "monumentos", "statues": "estatuas", "parade": "explanada"}[name], None)
    book = {"monuments": monuments, "statues": statues, "parade": parade}[name]
    marks = [q for q in s.data["monuments"] if q["id"] in getattr(book, "ALL", ()) or book is monuments and q["id"] not in statues.ALL + parade.ALL]
    for i, q in enumerate(marks):  # separados para que la oclusión de uno no manche a otro
        made[q["id"]] = [place(q["id"], getattr(book, q["id"])().data(q["id"], mats), col, Matrix.Translation((30 * i, 0, 0)))]
    report(made)
    bake(made, 8 if fast else 64, area=(-60, 30 * len(marks) + 60, -60, 60), walls={"piedra_lisa"})
    for q in marks:
        x, y = q["at"][0], street.NORTH - q["at"][1]
        obj = made[q["id"]][0]
        obj.matrix_world = Matrix.Translation((x, y, s.pavement([(x, y)])[0] - .02)) @ Matrix.Rotation(math.radians(q["turn"]), 4, "Z")
        if book is monuments:
            obj.parent = root
        else:  # sueltas: cada una cambia de detalle por su cuenta
            obj.location.y -= street.NORTH
    if book is monuments:
        col.objects.link(root)
        root.location.y = -street.NORTH
    os.makedirs(out, exist_ok=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(os.path.join(out, f"{name}.blend")), compress=True)
    export = lambda file: bpy.ops.export_scene.gltf(filepath=os.path.join(out, file), export_format="GLB", export_tangents=False, export_apply=True,  # noqa: E731
                                                    export_vertex_color="ACTIVE", export_all_vertex_colors=False, export_yup=True, export_image_format="NONE")
    if book is monuments:
        export("monuments.glb")
        return
    export("lod0.glb")  # las estatuas se cargan como un bloque de ciudad, con su versión lejana
    for (obj,) in made.values():
        less = obj.modifiers.new("lejos", "DECIMATE")
        less.ratio = .18
    export("lod1.glb")


main()
