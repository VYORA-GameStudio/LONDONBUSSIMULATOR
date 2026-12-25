"""Blue Bridge, en St James's Park (Ministry of Works, 1957).

Local: X de la orilla norte a la sur, entre apoyos extremos; Y a lo ancho, centrado; Z en metros ODN.
Documentado: tres vanos de 10,67, 21,34 y 10,67 m, dos vigas de hormigón claro juntas, con cartelas y 356 mm de canto en el centro,
4,1 m de ancho y barandilla azul. Rasante, del LiDAR (campo `decks` del sector). Canto sobre las pilas, forma de estas y dibujo de la
barandilla, estimados.
"""
import json
import os

import parts as p
from mesh import Mesh
from parts import STONE, shift

SIDE, MAIN, HALF, END = 10.67, 21.34, 2.05, 3.0
LENGTH = 2 * SIDE + MAIN
PAINT = "azul_puente"
PIERS = (SIDE, SIDE + MAIN)
SECTOR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../../assets-src/sectors/parliament-street.json")
with open(SECTOR, encoding="utf-8") as f:
    LEVELS = json.load(f)["decks"][1]["levels"]


def top(x):
    """Rasante a `x` metros del primer apoyo, suavizada entre las medidas (Catmull-Rom)."""
    t = min(max((x + END) / (LENGTH + 2 * END), 0), 1) * (len(LEVELS) - 1)
    i = min(int(t), len(LEVELS) - 2)
    a, b, c, d = (LEVELS[min(max(k, 0), len(LEVELS) - 1)] for k in (i - 1, i, i + 1, i + 2))
    t -= i
    return b + .5 * t * (c - a + t * (2 * a - 5 * b + 4 * c - d + t * (3 * (b - c) + d - a)))


def depth(x):
    """Canto: 356 mm en el centro y en los estribos; crece en cartela hacia las pilas."""
    middle = abs(x - LENGTH / 2) / (MAIN / 2)
    if middle <= 1:
        return .356 + .42 * middle ** 2.3
    return .356 + .42 * max(0, 1 - (middle - 1) * MAIN / 2 / SIDE) ** 1.8


def deck():
    m = Mesh()
    n = 24 if p.Detail.far else 64
    xs = [LENGTH * i / n for i in range(n + 1)]
    for s in (-1, 1):  # dos vigas gemelas con junta central; el borde vuela sobre el alma
        rows = []
        for x in xs:
            z, low = top(x), top(x) - depth(x)
            rows.append([(x, s * y, h) for y, h in ((.012, z), (HALF - .16, z), (HALF - .15, z + .07), (HALF, z + .07), (HALF, z - .13), (HALF - .05, z - .16), (HALF - .42, low + .05), (HALF - .5, low), (.06, low), (.03, low + .03), (.012, z))])
        for a, b in zip(range(10), range(1, 11)):  # cada faceta por separado: aristas vivas a lo ancho y suaves a lo largo
            m.grid([[r[a] for r in rows], [r[b] for r in rows]], STONE, flip=s > 0)
    for x0, x1 in ((-END, 0), (LENGTH, LENGTH + END)):  # estribos
        a, b = top(x0), top(x1)
        for s in (-1, 1):
            y = s * HALF
            for lo, hi, da, db in ((HALF - .15, HALF, .07, .07),):
                m.face([(x0, s * lo, a + da), (x1, s * lo, b + db), (x1, s * hi, b + db), (x0, s * hi, a + da)][::s], STONE)
                m.face([(x0, s * lo, a), (x1, s * lo, b), (x1, s * lo, b + db), (x0, s * lo, a + da)][::s], STONE)
            m.face([(x0, y, .4), (x1, y, .4), (x1, y, b + .07), (x0, y, a + .07)][::-s], STONE)
        m.face([(x0, -HALF + .15, a), (x1, -HALF + .15, b), (x1, HALF - .15, b), (x0, HALF - .15, a)], STONE)
        x, side = (0, 1) if x0 < 0 else (LENGTH, -1)
        m.face([(x, -HALF, .4), (x, HALF, .4), (x, HALF, top(x) - .1), (x, -HALF, top(x) - .1)][::side], STONE)
    return m


def pier():
    """Dos patas esbeltas, una por viga, sobre una zapata que asoma del agua."""
    m = Mesh()
    head = top(SIDE) - depth(SIDE) + .03
    for s in (-1, 1):
        rows = []
        for z, half, w in ((.2, .1, .5), (1.2, .115, .56), (head - .28, .15, .7), (head, .24, .78)):
            y = s * .83
            rows.append([(-half, y - w, z), (half, y - w, z), (half, y + w, z), (-half, y + w, z)])
        m.grid(rows, STONE, close=True, smooth=False)
    m.box(-.42, .42, -1.65, 1.65, .1, 1.53, STONE, "d")
    return m


def railing():
    """Un lado: pies derechos cada 1,5 m, barrotes verticales y pasamanos ancho."""
    m, far = Mesh(), p.Detail.far
    total = LENGTH + 2 * END
    bays = round(total / 1.52)
    step = total / bays

    def bar(x0, x1, y, h0, h1, wide, skip="lr"):
        a, b = top(x0), top(x1)
        box = Mesh()
        box.box(x0, x1, y - wide, y + wide, 0, 1, PAINT, skip)
        box.verts = [(x, yy, (a if x == x0 else b) + (h1 if z else h0)) for x, yy, z in box.verts]
        m.add(box)
    for i in range(bays):
        x = -END + step * i
        bar(x, x + step, 0, 1.035, 1.075, .045)
        for h in (.13, .93):
            bar(x, x + step, 0, h, h + .035, .014)
        n = 5 if far else 13
        w = .014 if far else .0075
        for k in range(1, n):
            q = x + step * k / n
            z = top(q)
            m.box(q - w, q + w, -w, w, z + .15, z + .94, PAINT, "td")
    for i in range(bays + 1):
        x = -END + step * i
        z = top(x)
        m.box(x - .022, x + .022, -.03, .03, z + .06, z + 1.04, PAINT, "td")
        if not far:
            m.box(x - .06, x + .06, -.055, .055, z + .06, z + .085, PAINT, "d")
    return m


def build(define, put):
    define("tablero", deck(), shift())
    define("pila", pier(), shift(PIERS[0]))
    put("pila", shift(PIERS[1]))
    y = HALF - .075
    define("barandilla", railing(), shift(0, y))
    put("barandilla", shift(0, -y))
