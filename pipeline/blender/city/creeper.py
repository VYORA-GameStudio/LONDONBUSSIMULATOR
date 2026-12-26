"""Textura propia y repetible de enredadera (hoja de tres puntas, solapada hacia abajo). Una pieza cubre 4 x 4 m.

Uso: python creeper.py <carpeta>. Es neutra: el tono va en los vértices.
"""
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

from stone import N, SIZE, blur, noise, save

LEAF = ((0, .1), (.38, -.12), (.5, .22), (.27, .42), (.2, .62), (0, 1), (-.2, .62), (-.27, .42), (-.5, .22), (-.38, -.12))


def main(out):
    os.makedirs(out, exist_ok=True)
    rng = np.random.default_rng(1940)
    tone, high = Image.new("F", (N, N), .16), Image.new("F", (N, N), 0)
    a, b = ImageDraw.Draw(tone), ImageDraw.Draw(high)
    count = 7000
    for i in range(count):
        x, y, s = rng.uniform(0, N), rng.uniform(0, N), rng.uniform(.12, .24) * N / SIZE
        q, lit = rng.normal(0, .5), .30 + .34 * i / count + rng.normal(0, .06)
        pts = [(u * math.cos(q) - v * math.sin(q), u * math.sin(q) + v * math.cos(q)) for u, v in LEAF]
        for dx in (-N, 0, N):
            for dy in (-N, 0, N):
                if -s < x + dx < N + s and -s < y + dy < N + s:
                    p = [(x + dx + s * u, y + dy + s * v) for u, v in pts]
                    a.polygon(p, fill=lit, outline=lit * .72)
                    b.polygon(p, fill=.010 + .030 * i / count)
                    a.line([p[0], p[5]], fill=lit * 1.18, width=1)
    clouds = noise(1, 6, 1.2)
    face = blur(np.asarray(tone), .5) * (1 + .03 * clouds)
    color = np.dstack([face, face, face])
    save(out, "enredadera", blur(np.asarray(high), 1.1), color * 1.25, .72 + .04 * noise(40, 170, .4))


if __name__ == "__main__":
    main(sys.argv[1])
