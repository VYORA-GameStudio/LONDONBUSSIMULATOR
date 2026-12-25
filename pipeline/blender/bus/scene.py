"""Cielo y suelo sencillos para las imágenes de control (no se exportan)."""
import bpy


def sky(strength=1.35):
    w = bpy.data.worlds.new("cielo")
    bpy.context.scene.world = w
    w.use_nodes = True
    nt = w.node_tree
    nt.nodes.clear()
    out, bg = nt.nodes.new("ShaderNodeOutputWorld"), nt.nodes.new("ShaderNodeBackground")
    co, sep, ramp = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeSeparateXYZ"), nt.nodes.new("ShaderNodeValToRGB")
    e = ramp.color_ramp.elements
    e[0].position, e[0].color = 0.0, (0.13, 0.13, 0.135, 1)
    e[1].position, e[1].color = 1.0, (0.10, 0.22, 0.52, 1)
    # franja oscura de arbolado y edificios: da reflejos legibles en la pintura
    for p, c in ((0.497, (0.13, 0.13, 0.135, 1)), (0.500, (0.035, 0.040, 0.034, 1)), (0.545, (0.075, 0.085, 0.080, 1)), (0.575, (0.72, 0.78, 0.86, 1)), (0.68, (0.46, 0.60, 0.84, 1))):
        k = e.new(p)
        k.color = c
    mp = nt.nodes.new("ShaderNodeMapRange")
    mp.inputs[1].default_value, mp.inputs[2].default_value = -1, 1
    noise, add = nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeMath")
    noise.inputs["Scale"].default_value, noise.inputs["Detail"].default_value = 7.0, 5.0
    add.operation = "MULTIPLY_ADD"
    edge = nt.nodes.new("ShaderNodeMapRange")  # el ruido solo ondula la copa de los árboles
    for i, x in enumerate((0.502, 0.545, 0.0, 0.035)):
        edge.inputs[i + 1].default_value = x
    nt.links.new(co.outputs["Generated"], sep.inputs[0])
    nt.links.new(co.outputs["Generated"], noise.inputs["Vector"])
    nt.links.new(sep.outputs[2], mp.inputs[0])
    nt.links.new(mp.outputs[0], edge.inputs[0])
    nt.links.new(noise.outputs[0], add.inputs[0])
    nt.links.new(edge.outputs[0], add.inputs[1])
    nt.links.new(mp.outputs[0], add.inputs[2])
    nt.links.new(add.outputs[0], ramp.inputs[0])
    nt.links.new(ramp.outputs[0], bg.inputs[0])
    nt.links.new(bg.outputs[0], out.inputs[0])
    bg.inputs[1].default_value = strength
    col = bpy.data.collections.new("control")
    bpy.context.scene.collection.children.link(col)
    sun = bpy.data.lights.new("sol", "SUN")
    sun.energy, sun.angle, sun.color = 4.6, 0.03, (1, 0.95, 0.88)
    so = bpy.data.objects.new("sol", sun)
    so.rotation_euler = (0.80, -0.0, -2.55)
    col.objects.link(so)
    me = bpy.data.meshes.new("suelo")
    me.from_pydata([(-150, -150, 0), (150, -150, 0), (150, 150, 0), (-150, 150, 0)], [], [(0, 1, 2, 3)])
    g = bpy.data.objects.new("suelo", me)
    m = bpy.data.materials.new("suelo_control")
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (0.13, 0.13, 0.135, 1)
    b.inputs["Roughness"].default_value = 0.8
    me.materials.append(m)
    col.objects.link(g)
    sc = bpy.context.scene
    sc.view_settings.view_transform = "Khronos PBR Neutral"
    sc.view_settings.look = "None"
    return col


VIEWS = {  # nombre: (posición, objetivo, focal en mm)
    "1_frente": ((0.0, 24.0, 1.9), (0, 8.6, 2.2), 66),
    "2_trasera": ((0.0, -18.0, 1.9), (0, -2.6, 2.2), 66),
    "3_lateral_acera": ((-30.0, 3.0, 1.9), (0, 3.0, 2.2), 72),
    "4_lateral_conductor": ((30.0, 3.0, 1.9), (0, 3.0, 2.2), 72),
    "5_tres_cuartos_acera": ((-7.6, 16.2, 1.75), (-0.1, 4.7, 2.0), 40),
    "6_tres_cuartos_conductor": ((9.4, 14.8, 1.75), (0.1, 4.3, 2.0), 40),
    "7_tres_cuartos_trasera": ((-7.0, -10.2, 1.75), (0.0, 0.9, 2.05), 38),
    "8_detalle": ((-3.4, 11.2, 1.45), (-0.55, 7.9, 1.25), 42),
}


def cameras():
    from mathutils import Vector

    col = bpy.data.collections.get("control")
    for name, (p, t, f) in VIEWS.items():
        cam = bpy.data.cameras.new(name)
        cam.lens, cam.clip_end = f, 400
        o = bpy.data.objects.new(name, cam)
        o.location = p
        o.rotation_euler = (Vector(t) - Vector(p)).to_track_quat("-Z", "Y").to_euler()
        col.objects.link(o)
