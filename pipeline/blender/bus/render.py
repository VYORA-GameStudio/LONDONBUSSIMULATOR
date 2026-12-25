"""Imágenes de control desde el .blend: blender -b FICHERO -P render.py -- SALIDA [ancho] [muestras] [vistas]"""
import sys

import bpy

a = sys.argv[sys.argv.index("--") + 1 :]
sc = bpy.context.scene
w = int(a[1]) if len(a) > 1 else 1200
sc.render.engine = "CYCLES"
sc.cycles.samples = int(a[2]) if len(a) > 2 else 48
sc.cycles.use_denoising = True
sc.cycles.max_bounces, sc.cycles.transparent_max_bounces = 6, 12
sc.render.resolution_x, sc.render.resolution_y = w, int(w * 0.6)
for o in sorted((o for o in sc.objects if o.type == "CAMERA"), key=lambda o: o.name):
    if len(a) > 3 and o.name[0] not in a[3]:
        continue
    sc.camera = o
    sc.render.filepath = f"{a[0]}/{o.name}.png"
    bpy.ops.render.render(write_still=True)
