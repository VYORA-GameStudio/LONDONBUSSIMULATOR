"""Piezas que se repiten por toda la zona, con versión cercana y lejana; el navegador las reparte según el sector.

Uso: blender -b --factory-startup --python-exit-code 1 -P build_pieces.py -- <texturas> <salida>
"""
import os
import sys

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import props  # noqa: E402
import tree  # noqa: E402
from materials import STONES, TINTS, materials  # noqa: E402
from mesh import place  # noqa: E402
from parts import Detail  # noqa: E402


def foliage(mats):
    mat = bpy.data.materials.new("follaje")
    mat.use_nodes = True
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    shader, image = nodes["Principled BSDF"], nodes.new("ShaderNodeTexImage")
    image.image = bpy.data.images.load(os.path.join(TEXTURES, "follaje.png"))
    links.new(image.outputs[0], shader.inputs["Base Color"])
    cut = nodes.new("ShaderNodeMath")
    cut.operation, cut.inputs[1].default_value = "GREATER_THAN", .45
    links.new(image.outputs[1], cut.inputs[0])
    links.new(cut.outputs[0], shader.inputs["Alpha"])
    shader.inputs["Roughness"].default_value = .7
    mats["follaje"] = mat
    bark = bpy.data.materials.new("corteza")
    bark.use_nodes = True
    bark.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (.17, .15, .11, 1)
    bark.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = .9
    mats["corteza"] = bark
    return mat


def main():
    global TEXTURES
    TEXTURES, out = sys.argv[sys.argv.index("--") + 1:][:2]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    col, mats = bpy.context.scene.collection, materials(TEXTURES, (STONES[0], "ladrillo_gris"))
    leaf, at = foliage(mats), 0

    def show(name, *meshes):
        nonlocal at
        root = bpy.data.objects.new(name, None)
        root.location.x = at
        col.objects.link(root)
        for i, mesh in enumerate(meshes):
            place(f"{name}_{i}", mesh, col).parent = root
        at += 24 if name.startswith("arbol") else 6
        print("PIEZA", name, sum(len(p.vertices) - 2 for m in meshes for p in m.polygons))

    def plain(mesh, name):
        data = mesh.data(name, mats)
        data.color_attributes.new("Oclusion", "BYTE_COLOR", "CORNER")
        return data
    for far in (False, True):
        Detail.far, end = far, "lejos" if far else "cerca"
        for i, seed in enumerate((4, 9, 21)):
            wood, leaves, middle = tree.tree(seed, far=far)
            show(f"arbol{i}_{end}", plain(wood, f"tronco_{i}_{end}"), tree.leaf_mesh(leaves, middle, leaf))
        show(f"farola_{end}", plain(props.lamp(), f"farola_{end}"))
        show(f"delfin_{end}", plain(props.dolphin_lamp(), f"delfin_{end}"))
        show(f"verja_{end}", plain(props.park_fence(2.0), f"verja_{end}"))
        show(f"banco_{end}", plain(props.bench(), f"banco_{end}"))
        show(f"murete_{end}", plain(props.low_wall(2.0), f"murete_{end}"))
        wall = plain(props.garden_wall(2.0), f"tapia_{end}")
        for q in wall.polygons:
            if wall.materials[q.material_index].name.startswith("ladrillo"):
                for i in q.loop_indices:
                    wall.color_attributes["Oclusion"].data[i].color = (*(v * 1.15 for v in TINTS["ladrillo_gris"]), 1)
        show(f"tapia_{end}", wall)
        show(f"balaustrada_{end}", plain(props.stone_balustrade(2.0), f"balaustrada_{end}"))
    os.makedirs(out, exist_ok=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(os.path.join(out, "piezas.blend")), compress=True)
    bpy.ops.export_scene.gltf(filepath=os.path.join(out, "piezas.glb"), export_format="GLB", export_tangents=False,
                              export_vertex_color="ACTIVE", export_all_vertex_colors=False, export_yup=True)


main()
