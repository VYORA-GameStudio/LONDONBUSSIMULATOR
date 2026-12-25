"""Construye los frentes oeste en módulos instanciados. Uso:

blender -b --factory-startup --python-exit-code 1 -P build_west.py -- <texturas> <salida> <foreign_office|cabinet_office>
"""
import math
import os
import sys

import bpy
from mathutils import Matrix

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import west as w  # noqa: E402
from build_treasury import bake, report  # noqa: E402
from materials import materials  # noqa: E402
from mesh import Mesh, place  # noqa: E402
from parts import STONE, WALL, Detail, shift  # noqa: E402


def foreign_office(define, put):
    wing = w.PAV + w.BAY * 0
    north = w.FO - w.PAV - w.WING
    xs = [wing + w.BAY * i for i in range(6)] + [north + w.BAY * i for i in range(6)]
    define("vano", w.fo_bay(), shift(xs[2]))
    for i, x in enumerate(xs):
        if i != 2:
            put("vano", shift(x))
    c = w.PAV + w.WING
    define("vano_central", w.fo_center(), shift(c + w.CBAY))
    put("vano_central", shift(c))
    put("vano_central", shift(c + 2 * w.CBAY))
    define("coronacion", w.fo_crown(), shift(c))
    define("pabellon", w.fo_pavilion(), shift())
    put("pabellon", shift(w.FO, mirror=True))
    define("cubiertas", w.fo_roof(), shift())
    # arco: de la esquina de Treasury (129,7; 214,4) a la del Foreign Office (131,2; 191,7), en el marco de la fachada
    a, b, o, t = (129.7, 214.4), (131.2, 191.7), (143.55, 192.5), (138.55, 94.0)
    ux, uz = (t[0] - o[0]) / w.FO, (t[1] - o[1]) / w.FO
    local = lambda q: ((q[0] - o[0]) * ux + (q[1] - o[1]) * uz, (q[0] - o[0]) * uz - (q[1] - o[1]) * ux)  # noqa: E731
    (ax, ay), (bx, by) = local(a), local(b)
    define("arco", w.link(math.hypot(bx - ax, by - ay)), Matrix.Translation((ax, ay, 0)) @ Matrix.Rotation(math.atan2(by - ay, bx - ax), 4, "Z"))


def cabinet_office(define, put):
    n, doors = 23, (5 + 1, 5 + 9)
    centre = [i for i in range(5, 18) if i not in doors]
    define("vano", w.co_bay(), shift(w.CB * centre[5]))
    for i in centre:
        if i != centre[5]:
            put("vano", shift(w.CB * i))
    define("vano_puerta", w.co_bay(False, True, 73), shift(w.CB * doors[0]))
    put("vano_puerta", shift(w.CB * doors[1]))
    ends = [0, 1, 2, 3, 4, 18, 19, 21, 22]
    define("vano_atico", w.co_bay(True, False, 74), shift(w.CB * 1))
    for i in ends:
        if i != 1:
            put("vano_atico", shift(w.CB * i))
    define("vano_atico_puerta", w.co_bay(True, True, 75), shift(w.CB * 20))
    define("columna", w.co_column(), shift(w.CB * 10))
    for i in range(6, 18):
        if i != 10:
            put("columna", shift(w.CB * i))
    define("columna_atico", w.co_column(True), shift(w.CB * 2))
    for i in (0, 1, 3, 4, 5, 18, 19, 20, 21, 22, n):
        put("columna_atico", shift(w.CB * i + (.42 if i == 0 else -.42 if i == n else 0)))
    define("extremos", w.co_ends(), shift())


def build(kind, textures, out, far, samples):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    Detail.far = Mesh.flat_blocks = far
    mats, col, made = materials(textures), bpy.context.scene.collection, {}

    def define(name, m, matrix):
        made[name] = [place(f"{name}_0", m.data(name, mats), col, matrix)]

    def put(name, matrix):
        made[name].append(place(f"{name}_{len(made[name])}", made[name][0].data, col, matrix))
    globals()[kind](define, put)
    report(made)
    bake(made, samples, walls={STONE, WALL})
    name = "lod1" if far else "lod0"
    if not far:
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.file.pack_all()
        bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(os.path.join(out, f"{kind}.blend")), compress=True)
    bpy.ops.export_scene.gltf(filepath=os.path.join(out, f"{name}.glb"), export_format="GLB", export_tangents=False,
                              export_vertex_color="ACTIVE", export_all_vertex_colors=False, export_yup=True, export_image_format="NONE")


def main():
    textures, out, kind, *fast = sys.argv[sys.argv.index("--") + 1:]
    os.makedirs(out, exist_ok=True)
    build(kind, textures, out, False, 6 if fast else 40)
    if not fast:
        build(kind, textures, out, True, 24)


if __name__ == "__main__":
    main()
