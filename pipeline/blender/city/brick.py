"""Texturas propias y repetibles de ladrillo a la flamenca y de pizarra. Una pieza cubre 4 x 4 m.

Uso: python brick.py <carpeta>. El ladrillo es neutro: el tono (rojo, ocre o ámbar) va en los vértices.
"""
import os
import sys

import numpy as np

from stone import N, SIZE, blur, noise, save

rng = np.random.default_rng(1896)


def units(courses, edges_of):
    """Distancia a la junta (m), índice aleatorio por pieza y posición vertical dentro de la hilada."""
    v = np.arange(N) / N * courses
    row, u = v.astype(int), np.arange(N) / N
    dy = np.minimum(v % 1, 1 - v % 1) * SIZE / courses
    dist, tone = np.empty((N, N)), np.empty((N, N))
    for r in range(courses):
        edges = np.sort(np.asarray(edges_of(r)) % 1)
        d = np.abs(u[:, None] - edges[None])
        dx = np.minimum(d, 1 - d).min(1) * SIZE
        t = rng.normal(0, 1, len(edges))[np.searchsorted(edges, u) % len(edges)]
        rows = row == r
        dist[rows], tone[rows] = np.minimum(dx[None], dy[rows][:, None]), t
    return dist, tone, v % 1


def main(out):
    os.makedirs(out, exist_ok=True)
    clouds, mottle, grain = noise(1, 6, 1.2), noise(8, 60, 1), noise(120, 500, .3)
    soot = np.clip(.10 + .06 * noise(3, 90, .8, .12) + .06 * clouds, 0, .4)[..., None]

    # 54 hiladas de 74 mm; tizón y soga alternos
    pairs = 12
    dist, tone, _ = units(54, lambda r: [(i + (r % 2) * .5) / pairs + e for i in range(pairs) for e in (-1 / 6 / pairs, 1 / 6 / pairs)])
    joint = blur(np.clip(1.5 - dist / .005, 0, 1), .6)
    face = .60 + .055 * tone + .03 * mottle + .03 * grain + .02 * clouds
    color = np.dstack([face * 1.02, face, face * .97]) * (1 - joint[..., None]) + np.array([.66, .66, .66]) * joint[..., None]
    save(out, "ladrillo", .0009 * grain + .0008 * mottle - .005 * joint + .0008 * tone, color * (1 - soot), .88 + .04 * grain)

    # pizarra: 20 hiladas de 20 cm, cada una montando sobre la inferior
    dist, tone, v = units(20, lambda r: [(i + (r % 2) * .5 + rng.uniform(-.05, .05)) / 16 for i in range(16)])
    joint = blur(np.clip(1.4 - dist / .004, 0, 1), .6)
    face = .30 + .03 * tone + .015 * mottle + .012 * grain + .02 * clouds
    color = np.dstack([face * .96, face, face * 1.07]) * (1 - .55 * joint[..., None])
    save(out, "pizarra", .010 * v + .0006 * mottle - .004 * joint, color, .58 + .05 * mottle)


if __name__ == "__main__":
    main(sys.argv[1])
