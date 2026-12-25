"""Monta el London Eye y exporta .blend y GLB. La rueda es una pieza aparte, centrada en su eje, para que gire en el navegador.

Uso: blender -b --factory-startup --python-exit-code 1 -P build_eye.py -- <salida>
"""
import os
import sys

import bpy
from mathutils import Matrix

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import eye  # noqa: E402
from materials import materials  # noqa: E402
from mesh import place  # noqa: E402


def main():
    out = sys.argv[sys.argv.index("--") + 1]
    os.makedirs(out, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats, col, total = materials("", ()), bpy.context.scene.collection, 0
    for name, make, z in (("rueda", eye.wheel, eye.AXLE), ("soporte", eye.support, 0), ("embarcadero", eye.landing, 0)):
        data = make().data(name, mats)
        total += sum(len(p.vertices) - 2 for p in data.polygons)
        place(name, data, col, Matrix.Translation((0, 0, z)))
    print("TRIANGULOS", total)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(os.path.join(out, "london_eye.blend")), compress=True)
    bpy.ops.export_scene.gltf(filepath=os.path.join(out, "london_eye.glb"), export_format="GLB", export_tangents=False, export_yup=True)


main()
