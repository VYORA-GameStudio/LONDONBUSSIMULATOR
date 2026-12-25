"""Materiales PBR del autobús. Solo Principled BSDF: exporta a glTF sin sombreadores propios."""
import bpy

# nombre: (color lineal, metal, rugosidad, extras)
SPEC = {
    "red": ((0.445, 0.0052, 0.0095), 0.0, 0.30, {"coat": 1.0}),
    "roof": ((0.72, 0.73, 0.72), 0.0, 0.42, {}),
    "black": ((0.0055, 0.0058, 0.0062), 0.0, 0.075, {}),
    "rubber": ((0.013, 0.013, 0.014), 0.0, 0.60, {}),
    "metal": ((0.60, 0.61, 0.62), 1.0, 0.20, {}),
    "glass": ((0.012, 0.019, 0.018), 0.0, 0.02, {"alpha": 0.50}),
    "lens": ((0.10, 0.11, 0.12), 0.0, 0.03, {"alpha": 0.10}),
    "tyre": ((0.020, 0.020, 0.021), 0.0, 0.86, {}),
    "rim": ((0.062, 0.017, 0.016), 0.0, 0.40, {}),
    "interior": ((1, 1, 1), 0.0, 0.70, {}),
    "plate": ((1, 1, 1), 0.0, 0.35, {}),
    "blind_front": ((1, 1, 1), 0.0, 0.12, {"emit": (1, 1, 1)}),
    "blind_side": ((1, 1, 1), 0.0, 0.12, {"emit": (1, 1, 1)}),
    "blind_rear": ((1, 1, 1), 0.0, 0.12, {"emit": (1, 1, 1)}),
    "light_head": ((0.85, 0.87, 0.9), 0.0, 0.12, {"emit": (1.0, 0.96, 0.88)}),
    "light_drl": ((0.85, 0.87, 0.9), 0.0, 0.12, {"emit": (0.92, 0.96, 1.0)}),
    "light_ind_L": ((0.80, 0.23, 0.012), 0.0, 0.14, {"emit": (1.0, 0.36, 0.02)}),
    "light_ind_R": ((0.80, 0.23, 0.012), 0.0, 0.14, {"emit": (1.0, 0.36, 0.02)}),
    "light_side": ((0.80, 0.23, 0.012), 0.0, 0.14, {"emit": (1.0, 0.36, 0.02)}),
    "light_tail": ((0.50, 0.006, 0.008), 0.0, 0.14, {"emit": (1.0, 0.03, 0.02)}),
    "light_brake": ((0.50, 0.006, 0.008), 0.0, 0.14, {"emit": (1.0, 0.03, 0.02)}),
    "light_fog": ((0.50, 0.006, 0.008), 0.0, 0.14, {"emit": (1.0, 0.03, 0.02)}),
    "light_reverse": ((0.78, 0.80, 0.80), 0.0, 0.14, {"emit": (1.0, 0.97, 0.92)}),
    "light_saloon": ((0.92, 0.90, 0.84), 0.0, 0.5, {"emit": (1.0, 0.90, 0.74)}),
}
ALIAS = {"plate_front": "plate", "plate_rear": "plate", "grille": "rubber", "mirror": "metal"}
# colores del interior en una sola textura de paleta: un material para todo
EMISSION = {"light_saloon": 0.6, "blind_front": 0.35, "blind_side": 0.35, "blind_rear": 0.35}
PALETTE = {
    "trim": (0.50, 0.46, 0.39),
    "wine": (0.115, 0.012, 0.016),
    "floor": (0.055, 0.042, 0.036),
    "seat": (0.155, 0.018, 0.024),
    "pole": (0.62, 0.40, 0.075),
    "dark": (0.020, 0.020, 0.022),
}
BODY_MAPS = ("red", "roof", "black", "rubber", "metal")  # llevan suciedad y oclusión
CLEAN_UV = (0.5, 0.493)  # punto limpio del mapa (cumbrera) para piezas sin UV propia


def palette_uv(name):
    return ((list(PALETTE).index(name) + 0.5) / len(PALETTE), 0.5)


def make(images=None):
    """Crea los materiales; `images` = {base, orm, palette, plate, blind_front, blind_side, blind_rear}."""
    images = images or {}
    mats = {}
    for name, (col, metal, rough, ex) in SPEC.items():
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        nt = m.node_tree
        b = nt.nodes["Principled BSDF"]
        b.inputs["Base Color"].default_value = (*col, 1)
        b.inputs["Metallic"].default_value = metal
        b.inputs["Roughness"].default_value = rough
        if "coat" in ex:
            b.inputs["Coat Weight"].default_value = ex["coat"]
            b.inputs["Coat Roughness"].default_value = 0.035
        if "alpha" in ex:
            b.inputs["Alpha"].default_value = ex["alpha"]
            m.surface_render_method = "BLENDED"
        if "emit" in ex:  # apagadas por defecto: el juego sube emissiveIntensity
            b.inputs["Emission Color"].default_value = (*ex["emit"], 1)
            b.inputs["Emission Strength"].default_value = EMISSION.get(name, 0.0)
        img = images.get({"interior": "palette"}.get(name, name)) or (images.get("base") if name in BODY_MAPS else None)
        if img:
            t = nt.nodes.new("ShaderNodeTexImage")
            t.image = img
            t.location = (-700, 300)
            mix = nt.nodes.new("ShaderNodeMix")
            mix.data_type, mix.blend_type = "RGBA", "MULTIPLY"
            mix.inputs[0].default_value = 1.0
            mix.inputs[7].default_value = (*col, 1)
            nt.links.new(t.outputs[0], mix.inputs[6])
            nt.links.new(mix.outputs[2], b.inputs["Base Color"])
            if name.startswith("blind"):
                nt.links.new(t.outputs[0], b.inputs["Emission Color"])
        m.use_backface_culling = name not in ("glass", "lens")
        m.diffuse_color = (*col, ex.get("alpha", 1))
        mats[name] = m
    return mats
