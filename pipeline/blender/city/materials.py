"""Materiales PBR estándar compartidos (válidos en WebGL y WebGPU, sin sombreadores propios)."""
import os

import bpy

from mesh import UV_SPAN

STONES = ("piedra_lisa", "piedra_sillar", "piedra_rustica", "piedra_vermiculada")
BRICKS = ("ladrillo_rojo", "ladrillo_gris", "ladrillo_ambar", "terracota", "piedra_bath", "arenisca", "ladrillo_negro", "teja", "terracota_roja", "pizarra")
SOURCE = {"ladrillo_rojo": "ladrillo", "ladrillo_gris": "ladrillo", "ladrillo_ambar": "ladrillo", "ladrillo_negro": "ladrillo", "teja": "ladrillo", "terracota": "piedra_lisa", "terracota_roja": "piedra_lisa", "piedra_bath": "piedra_lisa", "arenisca": "piedra_lisa"}  # comparten imagen
TINTS = {  # tono lineal que se hornea en los vértices
    "ladrillo_rojo": (.80, .25, .15), "ladrillo_gris": (.66, .52, .34), "ladrillo_ambar": (.95, .62, .30),
    "terracota": (.98, .62, .33), "piedra_bath": (1, .84, .58), "arenisca": (.72, .30, .20), "ladrillo_negro": (.058, .06, .066), "teja": (.21, .105, .07), "terracota_roja": (.60, .17, .07),
}
GROUND = ("asfalto", "losa", "grava", "granito_claro", "tactil", "cesped")

PLAIN = {  # color lineal, metal, rugosidad
    "acero_blanco": ((.74, .76, .78), 0, .38), "luz_noria": ((.74, .76, .78), 0, .38),
    "plomo_claro": ((.155, .168, .17), .15, .6), "vidrio_claro": ((.2, .24, .26), .1, .3), "aluminio": ((.62, .64, .65), .6, .35), "esfera_azul": ((.035, .13, .22), 0, .35), "azulejo_azul": ((.07, .30, .38), 0, .3), "azulejo": ((.70, .68, .61), 0, .28), "panel_gris": ((.42, .44, .45), 0, .5), "panel_rojo": ((.5, .05, .04), 0, .5), "panel_amarillo": ((.75, .45, .04), 0, .5), "panel_azul": ((.04, .16, .42), 0, .5), "agua_estanque": ((.03, .06, .07), 0, .08),
    "bronce_patina": ((.235, .185, .130), .3, .5), "marmol": ((.56, .54, .49), 0, .45), "bronce": ((.13, .098, .070), .45, .48), "bronce_negro": ((.070, .068, .072), .4, .48),
    "bandera_azul": ((.006, .012, .09), 0, .8), "bandera_roja": ((.50, .008, .016), 0, .8), "bandera_blanca": ((.72, .72, .70), 0, .8), "bandera_celeste": ((.10, .32, .50), 0, .8),
    "cobre": ((.20, .40, .30), 0, .7), "verdin": ((.36, .46, .39), 0, .85),
    "marco": ((.030, .014, .010), 0, .45), "interior": ((.012, .013, .015), 0, .9), "estor": ((.42, .39, .33), 0, .9),
    "plomo": ((.16, .17, .18), .3, .55), "roble": ((.028, .010, .005), 0, .32), "hierro": ((.02, .02, .022), .8, .4), "granito": ((.10, .10, .095), 0, .5), "blanco": ((.75, .75, .73), 0, .4),
    "pintura_blanca": ((.62, .62, .58), 0, .7), "pintura_amarilla": ((.62, .36, .03), 0, .7), "pintura_roja": ((.33, .03, .025), 0, .75),
    "negro": ((.012, .012, .013), .2, .32), "dorado": ((.75, .5, .16), 1, .3), "gris": ((.35, .36, .37), .5, .4), "lente": ((.02, .02, .02), 0, .15),
    "cristal_farola": ((.8, .78, .7), 0, .25), "rojo_senal": ((.55, .02, .02), 0, .35), "teja_hierro": ((.075, .085, .09), .35, .5), "teja_clara": ((.34, .36, .37), .2, .5), "azul_prusia": ((.008, .018, .05), .2, .35), "esfera": ((.82, .82, .76), 0, .35), "boton": ((.8, .55, .02), 0, .4),
    "teja_curva": ((.25, .105, .06), 0, .75), "corteza": ((.085, .058, .038), 0, .9), "madera": ((.19, .145, .10), 0, .8),
    "flor_roja": ((.36, .012, .018), 0, .8), "flor_hoja": ((.05, .115, .03), 0, .9),
    "basalto": ((.13, .12, .135), 0, .55), "azul_puerta": ((.012, .045, .24), 0, .28), "azul_puente": ((.10, .30, .50), 0, .42),
    "verde_puerta": ((.008, .075, .055), 0, .3), "cobre_nuevo": ((.42, .19, .10), .7, .4),
    "verde_puente": ((.055, .15, .085), 0, .45), "estuco": ((.66, .64, .57), 0, .62), "puerta": ((.012, .02, .016), 0, .22), "escaparate": ((.022, .024, .026), .2, .38), "rotulo": ((.10, .012, .012), 0, .3), "barro": ((.36, .15, .07), 0, .85), "granito_rojo": ((.21, .105, .085), 0, .3),
}


def materials(folder, textured=STONES):
    out = {}
    for name in textured:
        mat = bpy.data.materials.new(name)
        mat.use_nodes = True
        nodes, links = mat.node_tree.nodes, mat.node_tree.links
        shader = nodes["Principled BSDF"]
        uv, mapping = nodes.new("ShaderNodeUVMap"), nodes.new("ShaderNodeMapping")
        uv.uv_map = "UVMap"
        mapping.inputs["Scale"].default_value = (UV_SPAN / 4, UV_SPAN / 4, 1)  # la textura cubre 4 m
        links.new(uv.outputs[0], mapping.inputs[0])

        def image(kind, data=False):
            node = nodes.new("ShaderNodeTexImage")
            node.image = bpy.data.images.load(os.path.join(folder, f"{SOURCE.get(name, name)}_{kind}.jpg"), check_existing=True)
            node.image.colorspace_settings.name = "Non-Color" if data else "sRGB"
            links.new(mapping.outputs[0], node.inputs[0])
            return node
        color, tint, mix = image("color"), nodes.new("ShaderNodeVertexColor"), nodes.new("ShaderNodeMix")
        tint.layer_name = "Oclusion"
        mix.data_type, mix.blend_type = "RGBA", "MULTIPLY"
        mix.inputs["Factor"].default_value = 1
        links.new(color.outputs[0], mix.inputs[6])
        links.new(tint.outputs[0], mix.inputs[7])
        links.new(mix.outputs[2], shader.inputs["Base Color"])
        split, normal = nodes.new("ShaderNodeSeparateColor"), nodes.new("ShaderNodeNormalMap")
        links.new(image("rugosidad", True).outputs[0], split.inputs[0])
        links.new(split.outputs["Green"], shader.inputs["Roughness"])
        links.new(image("normal", True).outputs[0], normal.inputs["Color"])
        links.new(normal.outputs[0], shader.inputs["Normal"])
        out[name] = mat
    for name, (color, metal, rough) in PLAIN.items():
        mat = bpy.data.materials.new(name)
        mat.use_nodes = True
        shader = mat.node_tree.nodes["Principled BSDF"]
        shader.inputs["Base Color"].default_value = (*color, 1)
        shader.inputs["Metallic"].default_value, shader.inputs["Roughness"].default_value = metal, rough
        out[name] = mat
    glass = bpy.data.materials.new("vidrio")
    glass.use_nodes = True
    shader = glass.node_tree.nodes["Principled BSDF"]
    shader.inputs["Base Color"].default_value = (.03, .04, .045, 1)
    shader.inputs["Roughness"].default_value, shader.inputs["Alpha"].default_value = .04, .5
    out["vidrio"] = glass
    return out
