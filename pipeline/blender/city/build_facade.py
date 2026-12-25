"""Fachada corriente que comparten los edificios de relleno: cuatro vanos por cuatro plantas, repetible, que se tiñe por edificio.

blender -b --factory-startup --python-exit-code 1 -P build_facade.py -- <salida>   -> color.jpg, normal.jpg, rugosidad.jpg
"""
import math
import os
import random
import sys

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit as k  # noqa: E402
from mesh import Mesh, place  # noqa: E402
from parts import STONE, WALL  # noqa: E402

BAY, FLOOR, N, SIZE = 3.2, 3.4, 4, 1024
TONE = {STONE: .86, WALL: .60, "blanco": .80, "vidrio": .10, "interior": .05, "estor": .62}


def tile():
    m, rng = Mesh(), random.Random(12)
    w = BAY * N
    for f in range(N):
        z = FLOOR * f
        holes = [k.Hole(BAY * (i + .5), 1.15, z + .85, z + 2.75) for i in range(N)]
        k.wall(m, 0, w, z, z + FLOOR, 0, holes, WALL, .3)
        for h in holes:
            k.light(m, h, .16, rng, 3, 4)
            k.architrave(m, h, 0, .16, .06)
        k.string(m, [(0, 0), (w, 0)], z + .02, .07, .16)
    return m


def main():
    out = sys.argv[-1]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene, mats, m = bpy.context.scene, {}, tile()
    for name in m.names:
        mats[name] = bpy.data.materials.new(name)
        mats[name].use_nodes = True
    data = m.data("tesela", mats)
    span, high = BAY * N, FLOOR * N
    for i in (-1, 0, 1):  # vecinos, para que la sombra de los bordes sea continua
        for j in (-1, 0, 1):
            place(f"t{i}{j}", data, scene.collection).location = (span * i, 0, high * j)
    camera = bpy.data.cameras.new("c")
    eye = place("c", camera, scene.collection)
    eye.location, eye.rotation_euler = (span / 2, -8, high / 2), (math.pi / 2, 0, 0)
    camera.type, camera.sensor_fit, camera.ortho_scale = "ORTHO", "HORIZONTAL", span
    scene.camera = eye
    scene.render.engine, scene.cycles.samples, scene.cycles.use_denoising = "CYCLES", 32, False
    scene.render.resolution_x = scene.render.resolution_y = SIZE  # píxel alargado: la tesela mide 12,8 x 13,6 m
    scene.render.pixel_aspect_y = high / span
    scene.render.image_settings.file_format, scene.render.image_settings.quality = "JPEG", 88
    os.makedirs(out, exist_ok=True)

    def render(name, transform, value):
        """Cada capa sale como emisión pura: `value(material, nodos, enlaces)` devuelve la salida o el color."""
        scene.view_settings.view_transform = transform
        for key, mat in mats.items():
            nodes, links = mat.node_tree.nodes, mat.node_tree.links
            nodes.clear()
            emit, end = nodes.new("ShaderNodeEmission"), nodes.new("ShaderNodeOutputMaterial")
            links.new(emit.outputs[0], end.inputs[0])
            got = value(key, nodes, links)
            if isinstance(got, tuple):
                emit.inputs[0].default_value = got
            else:
                links.new(got, emit.inputs[0])
        scene.render.filepath = os.path.join(out, name)
        bpy.ops.render.render(write_still=True)

    def color(key, nodes, links):
        tone = TONE.get(key, .7)
        shade, mix = nodes.new("ShaderNodeAmbientOcclusion"), nodes.new("ShaderNodeMix")
        shade.inputs["Distance"].default_value = 1
        mix.data_type, mix.blend_type = "RGBA", "MULTIPLY"
        mix.inputs["Factor"].default_value = .75
        mix.inputs[6].default_value = (tone, tone, tone, 1)
        links.new(shade.outputs["AO"], mix.inputs[7])
        if key == WALL:
            noise, ramp = nodes.new("ShaderNodeTexNoise"), nodes.new("ShaderNodeMapRange")
            noise.inputs["Scale"].default_value, noise.inputs["Detail"].default_value = 5, 9
            ramp.inputs["To Min"].default_value, ramp.inputs["To Max"].default_value = tone - .12, tone + .12
            links.new(noise.outputs[0], ramp.inputs[0])
            links.new(ramp.outputs[0], mix.inputs[6])
        return mix.outputs[2]

    def normal(_, nodes, links):
        geometry, split, join = nodes.new("ShaderNodeNewGeometry"), nodes.new("ShaderNodeSeparateXYZ"), nodes.new("ShaderNodeCombineXYZ")
        links.new(geometry.outputs["Normal"], split.inputs[0])
        for source, sign, target in ((0, .5, 0), (2, .5, 1), (1, -.5, 2)):
            half = nodes.new("ShaderNodeMath")
            half.operation, half.inputs[1].default_value, half.inputs[2].default_value = "MULTIPLY_ADD", sign, .5
            links.new(split.outputs[source], half.inputs[0])
            links.new(half.outputs[0], join.inputs[target])
        return join.outputs[0]
    render("color.jpg", "Standard", color)
    render("normal.jpg", "Raw", normal)
    render("rugosidad.jpg", "Raw", lambda key, *_: (1, .15 if key in ("vidrio", "interior") else .85, 0, 1))


main()
