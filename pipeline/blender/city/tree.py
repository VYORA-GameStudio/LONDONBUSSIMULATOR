"""Plátano de sombra (Platanus x hispanica) procedural propio; la textura de follaje sale de ground.py."""
import math
import random

from mathutils import Matrix, Vector

from mesh import Mesh

BARK, LEAF = "corteza", "follaje"


def tree(seed, height=19.0, far=False):
    """Con `far`, la misma silueta con pocas tarjetas grandes y solo el tronco y las ramas maestras."""
    m, rng, tips = Mesh(), random.Random(seed), []

    def branch(start, direction, length, radius, level):
        points, d, p = [start], direction.normalized(), start.copy()
        n = 6 if level == 0 else 4
        for _ in range(n):
            wobble = .07 if level == 0 else .22
            d = (d + Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-.3, .8))) * wobble).normalized()
            p = p + d * length / n
            points.append(p.copy())
        if not far or level < 2:
            m.tube(points, lambda t: radius * (1 - .45 * t) * (1 + (.5 * max(0, 1 - t * 9) if level == 0 else 0)), BARK, (5 if far else 9) if level == 0 else 3 if far else 5)
        if level == 3:
            tips.extend(points[2:])
            return
        count = (6, 4, 3)[level]
        for i in range(count):
            t = (.55 + .45 * i / (count - 1)) if level == 0 else (.35 + .65 * i / (count - 1))
            at = points[min(n, round(t * n))]
            a = i * 2.4 + rng.uniform(-.4, .4)
            tilt = rng.uniform(.55, 1.0)
            out = Vector((math.cos(a), math.sin(a), 0))
            branch(at, d * math.cos(tilt) + out * math.sin(tilt) + Vector((0, 0, .15)), length * rng.uniform(.52, .68), radius * .5, level + 1)
    branch(Vector((0, 0, -.1)), Vector((0, 0, 1)), height * .46, .3, 0)
    middle = sum(tips, Vector()) / len(tips)
    leaves = []
    for tip in tips[::2] if far else tips:
        for _ in range(1 if far else 3):
            c = tip + Vector((rng.gauss(0, .7), rng.gauss(0, .7), rng.gauss(0, .55)))
            size = rng.uniform(1.7, 2.5) if far else rng.uniform(.8, 1.3)
            spin = Matrix.Rotation(rng.uniform(0, 6.28), 4, "Z") @ Matrix.Rotation(rng.uniform(.2, 1.35), 4, "X") @ Matrix.Rotation(rng.uniform(0, 6.28), 4, "Z")
            leaves.append((c, [c + spin @ Vector((x * size, y * size, 0)) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]))
    return m, leaves, middle


def leaf_mesh(leaves, middle, material):
    """Tarjetas de follaje con normales esféricas: la copa se ilumina como un volumen."""
    import bpy
    mesh = bpy.data.meshes.new("copa")
    mesh.from_pydata([p for _, q in leaves for p in q], [], [tuple(range(4 * i, 4 * i + 4)) for i in range(len(leaves))])
    uv = mesh.uv_layers.new(name="UVMap").data
    for i in range(len(leaves)):
        for k, c in enumerate(((0, 0), (1, 0), (1, 1), (0, 1))):
            uv[4 * i + k].uv = c
    color = mesh.color_attributes.new("Oclusion", "BYTE_COLOR", "CORNER")
    normals = []
    top = max((c - middle).length for c, _ in leaves)
    for i, (c, q) in enumerate(leaves):
        depth = min(1, (c - middle).length / top)
        for k, p in enumerate(q):
            normals.append((p - middle + Vector((0, 0, 1.2))).normalized())
            v = .28 + .72 * depth ** 1.5 * (.75 + .25 * max(0, (p - middle).normalized().z + .4))
            color.data[4 * i + k].color = (v, v, v, 1)
    mesh.normals_split_custom_set(normals)
    mesh.materials.append(material)
    return mesh
