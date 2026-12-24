"""Prueba del flujo Blender -> glTF. NO genera activos del juego.

Uso: blender -b --factory-startup --python-exit-code 1 --python smoke_test.py -- <salida>
Comprueba: modelar, desplegar UV, crear LOD, retopologizar por vóxeles, exportar GLB
(con y sin Draco), reimportar y renderizar con Cycles en CPU.
"""
import math
import os
import sys

import bpy

out = os.path.abspath(sys.argv[sys.argv.index("--") + 1])
os.makedirs(out, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

bpy.ops.mesh.primitive_uv_sphere_add(segments=128, ring_count=64)
obj = bpy.context.object
mat = bpy.data.materials.new("prueba")
mat.use_nodes = True
bsdf = mat.node_tree.nodes["Principled BSDF"]
bsdf.inputs["Base Color"].default_value = (0.6, 0.01, 0.01, 1)
bsdf.inputs["Roughness"].default_value = 0.25
obj.data.materials.append(mat)
polys = len(obj.data.polygons)

bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.uv.smart_project()
bpy.ops.object.mode_set(mode="OBJECT")
assert obj.data.uv_layers, "sin UV"


def variant(name, x, kind, **props):
    o = obj.copy()
    o.data = obj.data.copy()
    o.name, o.location.x = name, x
    scene.collection.objects.link(o)
    bpy.context.view_layer.objects.active = o
    mod = o.modifiers.new("m", kind)
    for key, value in props.items():
        setattr(mod, key, value)
    bpy.ops.object.modifier_apply(modifier="m")
    return o


lod = variant("LOD1", 3, "DECIMATE", ratio=0.25)
retopo = variant("retopo", 6, "REMESH", mode="VOXEL", voxel_size=0.1)
assert len(lod.data.polygons) < polys, "la reducción no ha funcionado"
assert retopo.data.polygons, "la retopología está vacía"

sizes = {}
for draco in (False, True):
    path = os.path.join(out, f"prueba{'-draco' if draco else ''}.glb")
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", export_draco_mesh_compression_enable=draco)
    sizes[draco] = os.path.getsize(path)
assert sizes[True] < sizes[False], "Draco no ha comprimido"

before = set(bpy.data.objects)
bpy.ops.import_scene.gltf(filepath=os.path.join(out, "prueba.glb"))
back = [o for o in bpy.data.objects if o not in before and o.type == "MESH"]
assert len(back) == 3, f"reimportadas {len(back)} mallas, se esperaban 3"
for o in back:
    bpy.data.objects.remove(o)

cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
cam.location, cam.rotation_euler = (3, -14, 0), (math.pi / 2, 0, 0)
sun = bpy.data.objects.new("sol", bpy.data.lights.new("sol", "SUN"))
sun.data.energy, sun.rotation_euler = 3, (0.7, 0.3, 0)
for o in (cam, sun):
    scene.collection.objects.link(o)
scene.camera = cam
scene.render.engine = "CYCLES"
scene.cycles.samples = 16
scene.render.resolution_x, scene.render.resolution_y = 480, 270
scene.render.filepath = os.path.join(out, "prueba.png")
bpy.ops.render.render(write_still=True)
assert os.path.getsize(scene.render.filepath) > 1000, "render vacío"
print(f"SMOKE OK blender={bpy.app.version_string} polys={polys} lod={len(lod.data.polygons)} "
      f"retopo={len(retopo.data.polygons)} glb={sizes[False]} draco={sizes[True]}")
