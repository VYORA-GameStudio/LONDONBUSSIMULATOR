"""Construye la Elizabeth Tower. Uso: blender -b --factory-startup --python-exit-code 1 -P build_clocktower.py -- <texturas> <salida>"""
import math
import os
import sys

import bpy
from mathutils import Matrix

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import clocktower as c  # noqa: E402
from build_treasury import bake, report  # noqa: E402
from materials import materials  # noqa: E402
from mesh import place  # noqa: E402
from parts import STONE  # noqa: E402

HONEY = (1.0, .87, .66)  # caliza de Anston, más dorada que la de Portland


def main():
    textures, out = sys.argv[sys.argv.index("--") + 1:][:2]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats, col = materials(textures, (STONE,)), bpy.context.scene.collection
    face, made = c.face().data("cara", mats), {}
    turn = [Matrix.Rotation(math.pi / 2 * k, 4, "Z") for k in range(4)]
    made["cara"] = [place(f"cara_{k}", face, col, turn[k]) for k in range(4)]
    made["nucleo"] = [place("nucleo", c.core().data("nucleo", mats), col)]
    bake(made, 32, HONEY)
    for name, args, y in (("aguja_hora", (2.65, .24, .6), .14), ("aguja_minuto", (3.2, .15, 1.0), .22)):
        mesh = c.hand(*args).data(name, mats)
        mesh.color_attributes.new("Oclusion", "BYTE_COLOR", "CORNER")
        made[name] = [place(f"{name}_{k}", mesh, col, turn[k] @ Matrix.Translation((0, -c.WC - y, c.CENTER))) for k in range(4)]
    report(made)
    os.makedirs(out, exist_ok=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(os.path.join(out, "elizabeth_tower.blend")), compress=True)
    bpy.ops.export_scene.gltf(filepath=os.path.join(out, "elizabeth_tower.glb"), export_format="GLB", export_tangents=False,
                              export_vertex_color="ACTIVE", export_all_vertex_colors=False, export_yup=True)


main()
