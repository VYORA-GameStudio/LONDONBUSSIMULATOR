"""Monumentos de Whitehall en su sitio. Uso:

blender -b --factory-startup --python-exit-code 1 -P build_monuments.py -- <sector.json> <texturas> <salida> [f=rápido]
"""
import math
import os
import sys

import bpy
from mathutils import Matrix

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import monuments  # noqa: E402
import street  # noqa: E402
from build_treasury import bake, report  # noqa: E402
from materials import STONES, materials  # noqa: E402
from mesh import place  # noqa: E402


def main():
    path, textures, out, *fast = sys.argv[sys.argv.index("--") + 1:]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s, col = street.Sector(path), bpy.context.scene.collection
    mats, made, root = materials(textures, STONES[:1]), {}, bpy.data.objects.new("monumentos", None)
    marks = s.data["monuments"]
    for i, q in enumerate(marks):  # separados para que la oclusión de uno no manche a otro
        made[q["id"]] = [place(q["id"], getattr(monuments, q["id"])().data(q["id"], mats), col, Matrix.Translation((30 * i, 0, 0)))]
    report(made)
    bake(made, 8 if fast else 64, area=(-60, 260, -60, 60), walls={"piedra_lisa"})
    col.objects.link(root)
    for q in marks:
        x, y = q["at"][0], street.NORTH - q["at"][1]
        obj = made[q["id"]][0]
        obj.matrix_world = Matrix.Translation((x, y, s.pavement([(x, y)])[0] - .02)) @ Matrix.Rotation(math.radians(q["turn"]), 4, "Z")
        obj.parent = root
    root.location.y = -street.NORTH
    os.makedirs(out, exist_ok=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(os.path.join(out, "monuments.blend")), compress=True)
    bpy.ops.export_scene.gltf(filepath=os.path.join(out, "monuments.glb"), export_format="GLB", export_tangents=False,
                              export_vertex_color="ACTIVE", export_all_vertex_colors=False, export_yup=True, export_image_format="NONE")


main()
