"""Texturas propias de suelo: asfalto, losa de York y granito. Uso: python ground.py <carpeta>."""
import math
import os
import random
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

import stone
from stone import N, SIZE, ashlar, blur, noise, save


def cells(count):
    """Áridos: distancia a la semilla más cercana en una malla periódica, y tono de cada piedra."""
    r = stone.rng
    seeds, tone = (np.indices((count, count)).transpose(1, 2, 0) + r.random((count, count, 2))) / count, r.random((count, count))
    y, x = np.indices((N, N)) / N
    best, pick = np.full((N, N), 9.0), np.zeros((N, N))
    ci, cj = (y * count).astype(int), (x * count).astype(int)
    for di in (-1, 0, 1):
        for dj in (-1, 0, 1):
            i, j = (ci + di) % count, (cj + dj) % count
            dy, dx = np.abs(seeds[i, j, 0] - y), np.abs(seeds[i, j, 1] - x)
            d = np.hypot(np.minimum(dy, 1 - dy), np.minimum(dx, 1 - dx)) * count
            near = d < best
            best, pick = np.where(near, d, best), np.where(near, tone[i, j], pick)
    return best, pick


def foliage_texture(folder):
    """Ramillete de hojas lobuladas con transparencia, 512 px."""
    rng, n = random.Random(8), 1024
    image = Image.new("RGBA", (n, n), (52, 74, 26, 0))
    draw = ImageDraw.Draw(image)
    for i in range(150):
        r = n * .5 * math.sqrt(rng.random()) * .86
        a = rng.uniform(0, 2 * math.pi)
        cx, cy, s, turn = n / 2 + r * math.cos(a), n / 2 + r * math.sin(a), rng.uniform(44, 74), rng.uniform(0, 6.28)
        pts = []
        for k in range(20):  # cinco lóbulos picudos
            q = 2 * math.pi * k / 20
            lobe = (1, .72, .5, .72)[k % 4] * (.55 if 9 <= k <= 11 else 1)
            pts.append((cx + s * lobe * math.cos(q + turn), cy + s * lobe * math.sin(q + turn)))
        light = .55 + .45 * i / 150
        g = rng.uniform(.88, 1.12) * light
        draw.polygon(pts, fill=(int(88 * g), int(118 * g), int(42 * g), 255))
        for k in (0, 4, 8, 12, 16):
            draw.line([(cx, cy), pts[k]], fill=(int(112 * g), int(140 * g), int(66 * g), 255), width=3)
    base = Image.new("RGBA", (n, n), (52, 74, 26, 255))
    color = Image.alpha_composite(base, image).filter(ImageFilter.GaussianBlur(.6))
    color.putalpha(image.getchannel("A"))
    color.resize((512, 512), Image.LANCZOS).save(os.path.join(folder, "follaje.png"))


def main(out):
    foliage_texture(out)
    d, tone = cells(300)
    lump = np.clip(1 - d * 1.35, 0, 1) ** .6
    wear, patch, streak = noise(1, 5, 1.2), noise(6, 40, 1), noise(2, 60, .8, 6)
    grey = .046 + .075 * tone ** 2 * lump + .0025 * wear + .0035 * patch + .0012 * streak
    crack = np.abs(noise(2, 24, 1.1))
    crack = blur(np.where(crack < .012, 1.0, 0), .7) * (wear > .9)
    asphalt = np.dstack([grey, grey * 1.0, grey * .99]) * (1 - .5 * crack[..., None])
    save(out, "asfalto", .0022 * lump - .002 * crack, asphalt ** (1 / 1.9), .88 - .12 * tone * lump - .02 * wear)

    dist, tone = ashlar(6, 5)  # hiladas de 67 cm
    joint = blur(np.clip(1 - dist / .006, 0, 1), .7)
    clouds, mottle, grain = noise(1, 7, 1.1), noise(10, 70, 1), noise(110, 500, .3)
    gum = blur((stone.rng.random((N, N)) < .00006).astype(float), 3.2)
    gum = np.clip(gum / max(gum.max(), 1e-6), 0, 1)
    light = .47 + .035 * tone + .02 * clouds + .015 * mottle + .012 * grain - .16 * joint - .09 * gum
    slab = np.dstack([light, light * .972, light * .905])
    save(out, "losa", .0004 * grain + .0012 * tone * (1 - joint) + .0005 * mottle - .0035 * joint, slab, .78 + .03 * mottle - .06 * gum)

    d, tone = cells(420)
    speck = np.where(tone > .8, .1, np.where(tone < .22, -.16, 0)) * np.clip(1.4 - d, 0, 1)
    v = np.arange(N) / N * SIZE
    seam = np.clip(1 - np.minimum(v % 1, 1 - v % 1) / .006, 0, 1)[None, :]
    light = .5 + speck + .02 * clouds + .012 * grain - .2 * seam
    save(out, "granito_claro", .0006 * grain - .004 * seam, np.dstack([light, light * .985, light * .96]), .68 + .05 * mottle)

    # césped segado: briznas cortas, calvas suaves y franjas apenas visibles
    blade, tuft, bare = noise(140, 560, .2), noise(24, 120, .8), noise(1, 6, 1.2)
    light = np.clip(.5 + .16 * blade + .09 * tuft + .05 * bare, .1, 1)
    dry = np.clip(.28 + .12 * bare + .08 * tuft, 0, 1)
    grass = np.dstack([light * (.36 + .22 * dry), light * (.52 + .03 * dry), light * (.17 + .08 * dry)])
    save(out, "cesped", .006 * blade + .004 * tuft, grass, .93 + .03 * blade)
    for kind in ("color", "normal", "rugosidad"):  # el ruido fino comprime mal: con 640 px basta y pesa diez veces menos
        file = os.path.join(out, f"cesped_{kind}.jpg")
        Image.open(file).resize((640, 640), Image.LANCZOS).save(file, quality=80)

    # gravilla compactada de Horse Guards Parade: tono arena, casi lisa
    light = .6 + .05 * grain + .012 * mottle + .012 * clouds
    save(out, "grava", .0009 * grain + .0002 * mottle, np.dstack([light, light * .87, light * .7]), .93 + .03 * grain)
    for kind in ("color", "normal", "rugosidad"):
        file = os.path.join(out, f"grava_{kind}.jpg")
        Image.open(file).resize((512, 512), Image.LANCZOS).save(file, quality=80)

    # pavimento táctil de botones: 400 mm con 6 x 6 botones
    u = np.arange(N) / N * SIZE / (.4 / 6)
    du, dv = np.meshgrid((u % 1 - .5) * .0667, (u % 1 - .5) * .0667)
    r = np.hypot(du, dv)
    button = np.clip((.0145 - r) / .004, 0, 1)
    tile = np.arange(N) / N * SIZE / .4
    edge = np.clip(1 - np.minimum(tile % 1, 1 - tile % 1) * .4 / .005, 0, 1)
    seam = np.maximum(edge[None], edge[:, None])
    light = .62 + .05 * mottle * .5 + .05 * button - .22 * seam + .02 * clouds
    save(out, "tactil", .005 * button - .003 * seam, np.dstack([light * .78, light * .42, light * .36]), .82 + .02 * mottle)

    for kind in ("color", "normal", "rugosidad"):
        file = os.path.join(out, f"tactil_{kind}.jpg")
        Image.open(file).resize((512, 512), Image.LANCZOS).save(file, quality=82)


if __name__ == "__main__":
    main(sys.argv[1])
