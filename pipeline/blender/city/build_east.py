"""Construye la acera este de Parliament Street, casa a casa, y la exporta en dos niveles de detalle.

Uso: blender -b --factory-startup --python-exit-code 1 -P build_east.py -- <texturas> <salida> [casas separadas por comas]
El origen es (este 182, sur 159) de la escena; X local va al sur e Y local al este.
"""
import math
import os
import sys

import bpy
from mathutils import Matrix

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import houses as a  # noqa: E402
import houses_south as b  # noqa: E402
from build_treasury import bake, report  # noqa: E402
from kit import STUCCO  # noqa: E402
from materials import BRICKS, STONES, TINTS, materials  # noqa: E402
from mesh import Mesh, place  # noqa: E402
from parts import GRANITE, STONE, WALL, Detail  # noqa: E402

E0, S0 = 182.0, 159.0
# función, esquina norte y esquina sur de la fachada (este, sur) según Overture, cota de acera respecto a la base
ROW = {
    "n85": (a.n85, (182.35, 159.0), (182.2, 166.2), 0.14),
    "n54": (a.n54, (182.2, 166.2), (181.7, 180.9), 0),
    "paso": (b.passage, (181.7, 180.9), (181.6, 183.9), .02),
    "n53": (a.n53, (181.6, 183.9), (181.6, 196.0), 0.01),
    "n49": (a.n49, (181.6, 196.0), (181.35, 206.9), 0.14),
    "n48": (a.n48, (181.3, 206.9), (181.0, 212.6), 0.24),
    "n47": (b.n47, (180.3, 223.2), (179.8, 236.4), 0.35),
    "n46": (b.n46, (179.8, 236.4), (179.55, 244.0), 0.42),
    "n45": (b.n45, (179.55, 244.0), (179.3, 251.6), 0.5),
    "n44": (b.n44, (179.3, 251.6), (179.0, 259.5), 0.51),
    "n43": (b.n43, (179.0, 259.5), (178.7, 267.3), 0.49),
    "n41": (b.n41, (178.7, 267.3), (178.3, 280.8), 0.22),
    "n38": (b.n38, (178.3, 280.8), (177.8, 298.2), 0.37),
    "n37": (b.n37, (177.8, 298.2), (177.7, 302.5), 0.8),
    "n34": (b.n34, (177.7, 302.5), (177.6, 313.2), 1.05),
    "bridge": (b.bridge, (191.0, 316.3), (203.1, 315.9), 1.45),
    "terrace": (b.terrace, (186.7, 114.9), (186.4, 136.0), -0.18),
    "richmond": (b.richmond, (202.55, 131.3), (202.3, 152.4), -0.01),
}


def build(textures, out, far, samples, only):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    Detail.far = Mesh.flat_blocks = far
    mats, col, made = materials(textures, STONES + BRICKS), bpy.context.scene.collection, {}
    for name, (make, (e0, s0), (e1, s1), z) in ROW.items():
        if only and name not in only:
            continue
        length = math.hypot(e1 - e0, s1 - s0)
        matrix = Matrix.Translation((s0 - S0, e0 - E0, z)) @ Matrix.Rotation(math.atan2(e1 - e0, s1 - s0), 4, "Z")
        house = make(length)
        if name != "paso":
            house.box(0, length, -.02, .3, -.7, .02, GRANITE)  # la acera no es horizontal
        made[name] = [place(name, house.data(name, mats), col, matrix)]
    report(made)
    bake(made, samples, TINTS, (-70, 190, -30, 60), {STONE, WALL, STUCCO, *BRICKS})
    name = "lod1" if far else "lod0"
    if not far:
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.file.pack_all()
        bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(os.path.join(out, "east.blend")), compress=True)
    bpy.ops.export_scene.gltf(filepath=os.path.join(out, f"{name}.glb"), export_format="GLB", export_tangents=False,
                              export_vertex_color="ACTIVE", export_all_vertex_colors=False, export_yup=True,
                              export_image_format="NONE" if far else "AUTO")


def split(out):
    """Parte la fuente editable en dos ficheros: al norte y al sur de Derby Gate."""
    whole = os.path.abspath(os.path.join(out, "east.blend"))
    north = {name for name, (_, _, (_, south), _) in ROW.items() if south < 215}
    for name, keep in (("east_north", north), ("east_south", set(ROW) - north)):
        bpy.ops.wm.open_mainfile(filepath=whole)
        for thing in list(bpy.data.objects):
            if thing.name not in keep:
                bpy.data.objects.remove(thing)
        bpy.ops.outliner.orphans_purge(do_recursive=True)
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(os.path.dirname(whole), f"{name}.blend"), compress=True)


def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    textures, out = args[:2]
    only = args[2].split(",") if len(args) > 2 else None
    os.makedirs(out, exist_ok=True)
    build(textures, out, False, 8 if only else 40, only)
    if not only:
        split(out)
        build(textures, out, True, 24, None)


if __name__ == "__main__":
    main()
