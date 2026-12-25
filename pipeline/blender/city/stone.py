"""Texturas propias y repetibles de piedra de Portland. Una pieza de textura cubre 4 x 4 m.

Uso: python stone.py <carpeta>. Escribe color, rugosidad (canal G) y normal (OpenGL) en JPEG.
Aspecto artístico basado en observación de fotografías; ninguna fotografía entra en la textura.
"""
import os
import sys

import numpy as np
from PIL import Image

N, SIZE = 1024, 4.0
rng = np.random.default_rng(1909)


def noise(low, high, power=1.0, stretch=1.0):
    """Ruido periódico con energía entre `low` y `high` ciclos por pieza."""
    f = np.fft.fftfreq(N, 1 / N)
    fx, fy = np.meshgrid(f * stretch, f)
    r = np.hypot(fx, fy)
    band = np.where((r >= low) & (r <= high), 1 / np.maximum(r, 1) ** power, 0)
    out = np.fft.ifft2(np.fft.fft2(rng.standard_normal((N, N))) * band).real
    return out / out.std()


def blur(a, sigma):
    f = np.fft.fftfreq(N)
    fx, fy = np.meshgrid(f, f)
    return np.fft.ifft2(np.fft.fft2(a) * np.exp(-2 * (np.pi * sigma) ** 2 * (fx ** 2 + fy ** 2))).real


def ashlar(courses, per_course):
    """Distancia a la junta (m) e índice de sillar, a matajunta y con anchos algo irregulares."""
    v = np.arange(N) / N * courses
    row = v.astype(int)
    dy = np.minimum(v % 1, 1 - v % 1) * SIZE / courses
    dist, tone = np.empty((N, N)), np.empty((N, N))
    u = np.arange(N) / N
    for r in range(courses):
        edges = np.sort((np.arange(per_course) + (r % 2) * .5 + rng.uniform(-.09, .09, per_course)) / per_course % 1)
        d = np.abs(u[:, None] - edges[None])
        dx = np.minimum(d, 1 - d).min(1) * SIZE
        values = rng.normal(0, 1, per_course)
        t = values[np.searchsorted(edges, u) % per_course]
        rows = row == r
        dist[rows] = np.minimum(dx[None], dy[rows][:, None])
        tone[rows] = t
    return dist, tone


def worms():
    """Vermiculado por reacción-difusión (Gray-Scott) en malla periódica."""
    n = 256
    seeds = np.kron(rng.random((n // 8, n // 8)) < .3, np.ones((8, 8)))
    u, v = 1 - .5 * seeds, .3 * seeds
    lap = lambda a: sum(np.roll(a, s, x) for s in (1, -1) for x in (0, 1)) - 4 * a  # noqa: E731
    for _ in range(4500):
        q = u * v * v
        u += .16 * lap(u) - q + .055 * (1 - u)
        v += .08 * lap(v) + q - (.055 + .062) * v
    assert v.std() > .01, "el vermiculado no ha formado patrón"
    v = np.asarray(Image.fromarray(np.tile(v, (2, 2)).astype(np.float32)).resize((N, N), Image.BICUBIC))
    return np.clip((v - v.mean()) / v.std(), -1.2, 1.2)


def save(out, name, height, color, rough):
    s = N / SIZE
    gx = (np.roll(height, -1, 1) - np.roll(height, 1, 1)) * s / 2
    gy = (np.roll(height, -1, 0) - np.roll(height, 1, 0)) * s / 2
    normal = np.dstack([-gx, gy, np.ones_like(gx)])  # fila 0 arriba: +V es -fila
    normal /= np.linalg.norm(normal, axis=2, keepdims=True)
    rm = np.dstack([np.ones_like(rough), np.clip(rough, 0, 1), np.zeros_like(rough)])
    for suffix, data in (("color", np.clip(color, 0, 1)), ("normal", normal * .5 + .5), ("rugosidad", rm)):
        Image.fromarray((data * 255 + .5).astype(np.uint8)).save(os.path.join(out, f"{name}_{suffix}.jpg"), quality=88, subsampling=0 if suffix == "normal" else 2)


def main(out):
    os.makedirs(out, exist_ok=True)
    clouds, mottle = noise(1, 6, 1.2), noise(8, 60, 1)
    grain, streak = noise(120, 500, .3), noise(3, 90, .8, .12)
    shells = np.clip(noise(40, 170, .4) - 2.1, 0, 1.5)
    pits = blur(np.clip(noise(90, 300, .2) - 2.4, 0, 1), .8)

    def base(tone=0.0, dirt=1.0):
        light = .66 + .02 * clouds + .014 * mottle + .012 * grain + .02 * tone + .04 * shells - .16 * pits
        warm = np.dstack([light * 1.0, light * .974, light * .918])
        soot = np.clip(.13 + .07 * streak + .06 * clouds, 0, .5)[..., None] * dirt
        return warm * (1 - soot) + np.array([.42, .41, .385]) * soot

    fine = .0004 * grain - .003 * pits + .0008 * shells + .0005 * mottle
    rough = .82 + .03 * mottle + .02 * grain
    save(out, "piedra_lisa", fine, base(), rough)

    dist, tone = ashlar(8, 4)
    joint = np.clip(1 - dist / .008, 0, 1)
    joint = blur(joint, .8)
    color = base(tone) * (1 - .38 * joint[..., None])
    halo = np.exp(-dist / .05)[..., None]
    save(out, "piedra_sillar", fine - .004 * joint, color * (1 - .05 * halo), rough)

    save(out, "piedra_rustica", fine * 1.4 + .0016 * noise(20, 90, .8), base(0, 1.7), rough + .04)

    w = worms()
    depth = np.clip(.5 - .6 * w, 0, 1)
    color = base(0, 1.6) * (1 - .3 * depth[..., None])
    save(out, "piedra_vermiculada", fine - .012 * depth, color, rough + .06)


if __name__ == "__main__":
    main(sys.argv[1])
