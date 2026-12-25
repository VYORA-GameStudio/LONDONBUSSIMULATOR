"""Construye la fachada en módulos instanciados, hornea la oclusión en vértices y exporta .blend y GLB.

Uso: blender -b --factory-startup --python-exit-code 1 -P build_treasury.py -- <texturas> <salida>
"""
import os
import sys

import bpy
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import treasury as t  # noqa: E402
import treasury_center as tc  # noqa: E402
from materials import materials  # noqa: E402
from mesh import Mesh, place  # noqa: E402
from parts import Detail, LEAD, STONE, shift  # noqa: E402

def roofs():
    m, mid = Mesh(), t.LENGTH / 2
    # cuerpo y cubiertas (lisas: solo visibles desde arriba)
    m.box(t.TOWER - .3, t.LENGTH - t.TOWER + .3, 3.1, 17, 21.5, t.CORNICE + .03, LEAD, "fd")
    for a, b in ((t.TOWER + 1, mid - 13), (mid + 13, t.LENGTH - t.TOWER - 1)):
        y0, y1, z, h = 4.6, 15, t.CORNICE + .03, 3.2
        m.sweep([(0, z), (-2.4, z + h), (-5.2, z + h + .3)], [(a, y0), (b, y0), (b, y1), (a, y1)], LEAD, closed=True)
        for x in ((a + b) / 2 - 6, (a + b) / 2 + 6):
            m.box(x - 1.1, x + 1.1, 3.4, 4.7, z, z + 2.7, STONE, "d")
            m.sweep([(0, z + 2.7), (.16, z + 2.8), (.16, z + 3.0), (-.3, z + 3.15)], [(x - 1.1, 3.4), (x + 1.1, 3.4), (x + 1.1, 4.7), (x - 1.1, 4.7)], STONE, closed=True)
    return m


def assemble(mats):
    """Devuelve {módulo: [objetos]}; las repeticiones comparten malla."""
    col, L = bpy.context.scene.collection, t.LENGTH
    made = {}

    def put(name, matrix, obj=None):
        mesh = made[name][0].data
        made[name].append(place(f"{name}_{len(made[name])}", mesh, col, matrix))

    def define(name, m, matrix):
        made[name] = [place(f"{name}_0", m.data(name, mats), col, matrix)]
    define("torre", t.tower(3), shift())
    put("torre", shift(L, mirror=True))
    x0, w = t.TOWER, t.BAY
    curved = [x0, x0 + 2 * w, x0 + 4 * w]
    tri = [x0 + w, x0 + 3 * w, x0 + 5 * w]
    define("vano_curvo", t.bay(True, 11), shift(curved[1]))
    define("vano_recto", t.bay(False, 29), shift(tri[1]))
    define("columna", t.support("columna"), shift(x0 + 3 * w))
    define("pilastra", t.support("pilastra"), shift(x0 + w))
    define("cuerpo_lateral", tc.side(5), shift(x0 + t.WING))
    define("portico", tc.portico(17), shift(L / 2))
    define("atico", tc.attic(23), shift(L / 2))
    define("cubiertas", roofs(), shift())
    put("cuerpo_lateral", shift(L - x0 - t.WING, mirror=True))
    put("pilastra", shift(L - x0 - w))
    for i in (2, 4, 5):
        put("columna", shift(x0 + i * w))
    for i in (2, 3, 4, 5):
        put("columna", shift(L - x0 - i * w))
    for name, xs, skip in (("vano_curvo", curved, 1), ("vano_recto", tri, 1)):
        for i, x in enumerate(xs):
            if i != skip:
                put(name, shift(x))
            put(name, shift(L - x, mirror=True))
    return made


def bake(made, samples, tint=(1, 1, 1), area=(-60, 160, -60, 40), walls=()):
    """Oclusión ambiental en vértices, con todo el edificio y el suelo como obstáculos.

    `tint` da tono a todo, o por material si es un diccionario. En los paños de los materiales
    `walls`, los vértices suelen quedar bajo marcos y molduras: no deben oscurecer todo el paño.
    """
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device, scene.cycles.samples = "CPU", samples
    scene.world = bpy.data.worlds.new("mundo")
    scene.world.light_settings.distance = 5
    ground = Mesh()
    x0, x1, y0, y1 = area
    ground.face([(x0, y0, 0), (x1, y0, 0), (x1, y1, 0), (x0, y1, 0)], STONE)
    floor = place("suelo", ground.data("suelo", {STONE: bpy.data.materials[STONE]}), scene.collection)
    scene.render.bake.target = "VERTEX_COLORS"
    for objects in made.values():
        mesh = objects[0].data
        layer = mesh.color_attributes.new("Oclusion", "BYTE_COLOR", "CORNER")
        mesh.color_attributes.active_color = layer
        bpy.ops.object.select_all(action="DESELECT")
        objects[0].select_set(True)
        bpy.context.view_layer.objects.active = objects[0]
        bpy.ops.object.bake(type="AO")
        names = [m.name for m in mesh.materials]
        for poly in mesh.polygons:  # suciedad: los rincones se oscurecen, sin llegar a negro
            corners = [layer.data[i] for i in poly.loop_indices]
            top = max(c.color[0] for c in corners)
            low_limit = .7 if names[poly.material_index] in walls and poly.area > .1 and abs(poly.normal.z) < .1 else .22
            tone = tint.get(names[poly.material_index], (1, 1, 1)) if isinstance(tint, dict) else tint
            for item in corners:  # un vértice enterrado en otra pieza no debe manchar la cara visible
                a = max(item.color[0], .55 * top, low_limit)
                item.color = (*(k * (low + (1 - low) * a) for k, low in zip(tone, (.2, .19, .17))), 1)
    bpy.data.objects.remove(floor)


def report(made):
    total = unique = 0
    for name, objects in made.items():
        n = sum(len(p.vertices) - 2 for p in objects[0].data.polygons)
        unique, total = unique + n, total + n * len(objects)
        print(f"MODULO {name}: {n} triángulos x {len(objects)}")
    print(f"TOTAL único {unique}, en escena {total}")


def build(textures, out, far, samples):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    Detail.far = Mesh.flat_blocks = far
    made = assemble(materials(textures))
    report(made)
    bake(made, samples)
    name = "lod1" if far else "lod0"
    if not far:
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.file.pack_all()
        bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(os.path.join(out, "treasury.blend")), compress=True)
    bpy.ops.export_scene.gltf(filepath=os.path.join(out, f"{name}.glb"), export_format="GLB", export_tangents=False,
                              export_vertex_color="ACTIVE", export_all_vertex_colors=False, export_yup=True,
                              export_image_format="NONE" if far else "AUTO")


def main():
    textures, out = sys.argv[sys.argv.index("--") + 1:][:2]
    os.makedirs(out, exist_ok=True)
    build(textures, out, False, 48)
    build(textures, out, True, 32)


if __name__ == "__main__":
    main()
