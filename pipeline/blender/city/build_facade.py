"""Casa corriente que comparten los edificios de relleno: un atlas de plantas, repetible a lo ancho, en cuatro acabados.

Franjas de abajo arriba, de dos vanos: bajo con puerta, bajo con ventanas, planta noble, planta tipo, ático, pizarra y
buhardilla con muestras lisas (piedra, plomo, muro y barro). `apps/muestra/src/houses.ts` elige la franja de cada planta.

blender -b --factory-startup --python-exit-code 1 -P build_facade.py -- <salida>
-> rojo.jpg, londres.jpg, estuco.jpg, portland.jpg, normal.jpg, rugosidad.jpg, luz.jpg
"""
import math
import os
import random
import sys

import bmesh
import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit as k  # noqa: E402
import parts as p  # noqa: E402
from mesh import Mesh, place  # noqa: E402
from parts import STONE, WALL  # noqa: E402

BAY, N, SIZE = 3.2, 2, (1024, 2048)
ROWS = (("puerta", 4.2), ("bajo", 4.2), ("noble", 4.0), ("tipo", 3.4), ("atico", 3.0), ("pizarra", 2.2), ("buhardilla", 1.8))
SLATE, LEAD, POT, LIT, BASE = "pizarra", "plomo", "barro", "encendida", "zocalo"
# color lineal del muro (dos ladrillos y junta), y del almohadillado del bajo
FINISH = {
    "rojo": (((.40, .115, .062), (.27, .070, .042), (.42, .36, .29)), (.66, .61, .52)),
    "londres": (((.47, .335, .17), (.33, .225, .115), (.37, .33, .27)), (.70, .67, .60)),
    "estuco": (((.80, .75, .63),) * 3, (.74, .69, .57)),
    "portland": (((.62, .58, .49), (.54, .505, .43), (.36, .33, .28)), (.52, .485, .41)),
}
TONE = {"blanco": (.80, .79, .75), "vidrio": (.035, .045, .055), LIT: (.035, .045, .055), "interior": (.02, .02, .022), "estor": (.50, .46, .38), "hierro": (.016, .016, .018),
        "puerta": (.012, .035, .028), LEAD: (.20, .21, .22), POT: (.42, .16, .075), "marco": (.03, .02, .015), "dorado": (.6, .42, .12)}


def lit(m, x0, x1, z0, z1, y):
    """Marca de ventana encendida, justo tras el vidrio: solo cuenta en la capa de luz."""
    m.face([(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)], LIT)


def ground(m, z, w, rng, with_door):
    """Bajo almohadillado con huecos en arco; con puerta de abanico y columnas en el primer vano."""
    h = ROWS[0][1]
    holes = [k.Hole(BAY * (i + .5), 1.3, z + .95, z + 2.75, .65) for i in range(N)]
    if with_door:
        holes[0] = k.Hole(BAY * .5, 1.25, z + .12, z + 2.45, .62)
    k.wall(m, 0, w, z, z + h - .35, 0, holes, BASE, .4, BASE, course=.42, joint=.035)
    for i, o in enumerate(holes):
        if with_door and i == 0:
            k.door(m, o, .22, rng)
            for s in (-1, 1):
                p.column(m, o.x + s * .95, -.28, z + .12, z + 3.12, .13, 14)
            m.sweep([(0, z + 3.12), (.42, z + 3.14), (.42, z + 3.3), (.5, z + 3.4), (.5, z + 3.5), (0, z + 3.56)], [(o.x - 1.07, .01), (o.x - 1.07, 0), (o.x + 1.07, 0), (o.x + 1.07, .01)], STONE)
            m.box(o.x - 1.2, o.x + 1.2, -.5, .1, z, z + .12, STONE, "b")
        else:
            k.light(m, o, .22, rng, 3, 4)
            k.archivolt(m, o, 0, .2, .07)
            m.box(o.x - .85, o.x + .85, -.16, 0, o.z0 - .16, o.z0, STONE, "b")
            k.panel(m, o.x - .65, o.x + .65, z + .3, z + .7, 0, STONE)
    m.sweep([(0, z), (.12, z), (.12, z + .22), (.04, z + .28), (0, z + .28)], [(0, 0), (w, 0)], STONE, caps=False)
    m.wall(0, w, z + h - .35, z + h, 0, [], STONE)
    m.sweep([(0, z + h - .36), (.08, z + h - .32), (.08, z + h - .2), (.2, z + h - .1), (.24, z + h - .02), (0, z + h)], [(0, 0), (w, 0)], STONE, caps=False)


def tile():
    m, rng = Mesh(), random.Random(12)
    w, z = BAY * N, 0
    xs = [BAY * (i + .5) for i in range(N)]
    ground(m, z, w, rng, True)
    z += ROWS[0][1]
    ground(m, z, w, rng, False)
    z += ROWS[1][1]
    # planta noble: frontones alternos y balcones de hierro
    holes = [k.Hole(x, 1.25, z + .5, z + 2.85) for x in xs]
    k.wall(m, 0, w, z, z + 4, 0, holes, WALL, .35)
    for i, h in enumerate(holes):
        k.light(m, h, .2, rng, 2, 4)
        k.architrave(m, h, 0, .2, .08, sill=False)
        for s in (-1, 1):
            k.console(m, h.x + s * .92, z + 3.2, 0, .5, .22)
        p.pediment(m, h.x, z + 3.2, 2.2, 0, .3, bool(i % 2))
        k.balconette(m, h.x, 1.9, z + .5, 0, .34, .8)
        for s in (-1, 1):
            k.console(m, h.x + s * .7, z + .4, 0, .34, .26)
    lit(m, xs[1] - .6, xs[1] + .6, z + .5, z + 2.85, .27)
    z += 4
    # planta tipo: guardapolvo con ménsulas y clave
    holes = [k.Hole(x, 1.15, z + .85, z + 2.65) for x in xs]
    k.wall(m, 0, w, z, z + 3.4, 0, holes, WALL, .32)
    for h in holes:
        k.light(m, h, .18, rng, 2, 4)
        k.architrave(m, h, 0, .17, .07)
        k.hood(m, h.x, 1.85, z + 2.86, 0, .22)
        k.panel(m, h.x - .55, h.x + .55, z + .3, z + .66, 0, STONE)
    k.string(m, [(0, 0), (w, 0)], z - .02, .08, .16)
    lit(m, xs[0] - .55, xs[0] + .55, z + .85, z + 2.65, .25)
    z += 3.4
    # ático: huecos bajos con orejas y arquitrabe de la cornisa
    holes = [k.Hole(x, 1.1, z + .7, z + 2.0) for x in xs]
    k.wall(m, 0, w, z, z + 3, 0, holes, WALL, .3)
    for h in holes:
        k.light(m, h, .18, rng, 2, 3)
        k.architrave(m, h, 0, .16, .06, .1)
        m.polygon([(h.x - .09, z + 1.98), (h.x + .09, z + 1.98), (h.x + .14, z + 2.28), (h.x - .14, z + 2.28)], -.13, 0, STONE)
    k.string(m, [(0, 0), (w, 0)], z - .02, .1, .2)
    m.wall(0, w, z + 2.62, z + 3, -.03, [], STONE)
    k.string(m, [(0, -.03), (w, -.03)], z + 2.56, .07, .12)
    z += 3
    m.wall(0, w, z, z + 2.2, 0, [], SLATE)
    z += 2.2
    # frente de buhardilla en los primeros 1,6 m; después, muestras lisas de 0,8 m
    m.wall(0, 1.6, z, z + 1.8, 0, [(.3, 1.3, z + .18, z + 1.36)], "blanco")
    p.window(m, .8, z + .18, z + 1.36, 1.0, .1, rng, 2, 3, "blanco")
    m.sweep([(0, z + 1.42), (.12, z + 1.48), (.16, z + 1.58), (0, z + 1.6)], [(0, 0), (1.6, 0)], "blanco", caps=False)
    for i, mat in enumerate((SLATE, SLATE, STONE, LEAD, WALL, POT)):
        m.wall(1.6 + .8 * i, 2.4 + .8 * i, z, z + 1.8, 0, [], mat)
    return m


def main():
    out = sys.argv[-1]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene, mats, m = bpy.context.scene, {}, tile()
    for name in m.names:
        mats[name] = bpy.data.materials.new(name)
        mats[name].use_nodes = True
    data = m.data("atlas", mats)
    span, high = BAY * N, sum(h for _, h in ROWS)
    for i in (-1, 0, 1):  # vecinos, para que la sombra de los bordes sea continua
        place(f"t{i}", data, scene.collection).location = (span * i, 0, 0)
    camera = bpy.data.cameras.new("c")
    eye = place("c", camera, scene.collection)
    eye.location, eye.rotation_euler = (span / 2, -8, high / 2), (math.pi / 2, 0, 0)
    camera.type, camera.sensor_fit, camera.ortho_scale = "ORTHO", "HORIZONTAL", span
    scene.camera = eye
    scene.render.engine, scene.cycles.samples, scene.cycles.use_denoising = "CYCLES", 40, False
    (scene.render.resolution_x, scene.render.resolution_y) = SIZE
    scene.render.pixel_aspect_y = (high / SIZE[1]) / (span / SIZE[0])  # la franja mide 6,4 x 22,8 m
    scene.render.image_settings.file_format, scene.render.image_settings.quality = "JPEG", 90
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

    def pattern(nodes, links, colors, width, height, mortar, offset=.5):
        """Aparejo de ladrillo, sillar o pizarra con variación de tono."""
        place_, split, join = nodes.new("ShaderNodeNewGeometry"), nodes.new("ShaderNodeSeparateXYZ"), nodes.new("ShaderNodeCombineXYZ")
        links.new(place_.outputs["Position"], split.inputs[0])
        links.new(split.outputs[0], join.inputs[0])
        links.new(split.outputs[2], join.inputs[1])
        brick = nodes.new("ShaderNodeTexBrick")
        links.new(join.outputs[0], brick.inputs["Vector"])
        for key, value in zip(("Color1", "Color2", "Mortar"), colors):
            brick.inputs[key].default_value = (*value, 1)
        brick.offset = offset
        for key, value in (("Scale", 1), ("Mortar Size", mortar), ("Brick Width", width), ("Row Height", height)):
            brick.inputs[key].default_value = value
        return brick.outputs["Color"]

    def color(finish):
        body, base = FINISH[finish]

        def value(key, nodes, links):
            shade, mix = nodes.new("ShaderNodeAmbientOcclusion"), nodes.new("ShaderNodeMix")
            shade.samples, shade.inputs["Distance"].default_value = 1, .9
            mix.data_type, mix.blend_type = "RGBA", "MULTIPLY"
            mix.inputs["Factor"].default_value = .8
            links.new(shade.outputs["AO"], mix.inputs[7])
            if key == WALL and finish != "estuco":
                size = (BAY / 14, 3.4 / 45, .006) if finish != "portland" else (BAY / 4, .4, .008)
                got = pattern(nodes, links, body, *size)
            elif key == SLATE:
                got = pattern(nodes, links, ((.115, .125, .145), (.075, .083, .10), (.03, .033, .04)), .32, .22, .012)
            else:
                rgb = {WALL: body[0], BASE: base, STONE: base if finish != "londres" else (.74, .71, .64)}.get(key) or TONE.get(key, (.5, .5, .5))
                got = nodes.new("ShaderNodeRGB").outputs[0]
                got.default_value = (*rgb, 1)
            # pátina, periódica a lo ancho: manchas suaves y churretes verticales
            noise, stretch, where, ramp, stain = (nodes.new(n) for n in ("ShaderNodeTexNoise", "ShaderNodeMapping", "ShaderNodeNewGeometry", "ShaderNodeMapRange", "ShaderNodeMix"))
            stretch.inputs["Scale"].default_value = (1.9634954, 0, .5)
            links.new(where.outputs["Position"], stretch.inputs[0])
            links.new(stretch.outputs[0], noise.inputs["Vector"])
            noise.inputs["Scale"].default_value, noise.inputs["Detail"].default_value = 1.6, 8
            ramp.inputs["From Min"].default_value, ramp.inputs["From Max"].default_value = .3, .7
            ramp.inputs["To Min"].default_value, ramp.inputs["To Max"].default_value = (.80, 1.08) if key in (WALL, BASE, STONE, SLATE, LEAD) else (1, 1)
            links.new(noise.outputs[0], ramp.inputs[0])
            stain.data_type, stain.blend_type, stain.inputs["Factor"].default_value = "RGBA", "MULTIPLY", 1
            links.new(got, stain.inputs[6])
            links.new(ramp.outputs[0], stain.inputs[7])
            links.new(stain.outputs[2], mix.inputs[6])
            return mix.outputs[2]
        return value

    def normal(_, nodes, links):
        geometry, split, join = nodes.new("ShaderNodeNewGeometry"), nodes.new("ShaderNodeSeparateXYZ"), nodes.new("ShaderNodeCombineXYZ")
        links.new(geometry.outputs["Normal"], split.inputs[0])
        for source, sign, target in ((0, .5, 0), (2, .5, 1), (1, -.5, 2)):
            half = nodes.new("ShaderNodeMath")
            half.operation, half.inputs[1].default_value, half.inputs[2].default_value = "MULTIPLY_ADD", sign, .5
            links.new(split.outputs[source], half.inputs[0])
            links.new(half.outputs[0], join.inputs[target])
        return join.outputs[0]
    glassy = ("vidrio", "interior", LIT)
    for name in FINISH:
        render(f"{name}.jpg", "Standard", color(name))
    render("normal.jpg", "Raw", normal)
    render("rugosidad.jpg", "Raw", lambda key, *_: (1, .12 if key in glassy else .4 if key in ("hierro", "puerta", "dorado") else .62 if key in (SLATE, LEAD) else .85, 0, 1))
    scene.render.resolution_percentage = 50
    see = data.copy()  # sin vidrio, para que se vea la marca de ventana encendida
    drop = [i for i, x in enumerate(see.materials) if x.name in ("vidrio", "estor", "interior")]
    b = bmesh.new()
    b.from_mesh(see)
    bmesh.ops.delete(b, geom=[f for f in b.faces if f.material_index in drop], context="FACES")
    b.to_mesh(see)
    for o in scene.objects:
        if o.type == "MESH":
            o.data = see
    render("luz.jpg", "Standard", lambda key, *_: (1, .62, .28, 1) if key == LIT else (0, 0, 0, 1))


main()
