"""Piezas para casas urbanas: huecos con arco, molduras de ventana, cornisas, mansardas, chimeneas y rejas.

Mismo sistema local que mesh.py: X a lo largo, Z arriba, exterior hacia -Y.
"""
import math

from mathutils import Matrix

import parts as p
from mesh import Mesh
from parts import DARK, FRAME, GLASS, IRON, LEAD, STONE

SLATE, STUCCO, WHITE = "pizarra", "estuco", "blanco"


def arc(x, z, half, rise, n=12):
    """Puntos de izquierda a derecha de un arco (semielipse) con arranque en z."""
    return [(x - half * math.cos(math.pi * i / n), z + rise * math.sin(math.pi * i / n)) for i in range(n + 1)]


def segment(x, z, half, rise, n=8):
    """Arco rebajado: tramo de circunferencia."""
    r = (half * half + rise * rise) / (2 * rise)
    q = math.asin(min(1, half / r))
    return [(x + r * math.sin(-q + 2 * q * i / n), z + rise - r + r * math.cos(-q + 2 * q * i / n)) for i in range(n + 1)]


class Hole:
    """Hueco de fachada. `curve` son los puntos del arco (o None) y `box` el rectángulo que lo contiene."""

    def __init__(self, x, w, z0, z1, rise=0.0, round_=True):
        self.x, self.w, self.z0, self.spring, self.rise = x, w, z0, z1, rise
        n = 6 if p.Detail.far else 14
        self.curve = (arc(x, z1, w / 2, rise, n) if round_ else segment(x, z1, w / 2, rise, n // 2)) if rise else None
        self.box = (x - w / 2, x + w / 2, z0, z1 + rise)


def wall(m, x0, x1, z0, z1, y, holes, mat, depth=.25, jamb=STONE, cell=1.4, course=0.0, joint=.03):
    """Muro con huecos rectos o en arco, con sus derrames. Con `course` va almohadillado en hiladas de ese alto."""
    if course and not p.Detail.far:
        m.rustic(x0, x1, z0, z1, y, [h.box for h in holes], mat, course, 1.05, joint)
    else:
        m.wall(x0, x1, z0, z1, y, [h.box for h in holes], mat, 9 if p.Detail.far else cell)
    for h in holes:
        if not h.curve:
            m.reveal(h.box, y, depth, jamb)
            continue
        a, b, c, top = h.box
        e = y + depth
        m.face([(a, y, c), (a, e, c), (a, e, h.spring), (a, y, h.spring)], jamb)
        m.face([(b, y, h.spring), (b, e, h.spring), (b, e, c), (b, y, c)], jamb)
        m.face([(b, y, c), (b, e, c), (a, e, c), (a, y, c)], jamb)
        for (px, pz), (qx, qz) in zip(h.curve, h.curve[1:]):
            m.face([(px, y, pz), (qx, y, qz), (qx, y, top), (px, y, top)], mat)
            m.face([(px, y, pz), (px, e, pz), (qx, e, qz), (qx, y, qz)], jamb)


def storey(m, w, z0, z1, xs, hw, lo, hi, mat, rng, y=0.0, rise=0.0, round_=True, dress=None, cols=2, rows=2, frame=WHITE, depth=.22, course=0.0, x0=0.0, jamb=STONE):
    """Una planta: muro, huecos iguales en `xs`, carpintería y la decoración `dress(hueco, índice)`."""
    holes = [Hole(x, hw, lo, hi, rise, round_) for x in xs]
    wall(m, x0, w, z0, z1, y, holes, mat, depth + .1, jamb, course=course)
    for i, h in enumerate(holes):
        light(m, h, y + depth, rng, cols, rows, frame)
        if dress:
            dress(h, i)
    return holes


def light(m, h, y, rng, cols=2, rows=4, frame=WHITE):
    """Carpintería de un hueco; en los arcos añade montante curvo."""
    if not h.curve:
        p.window(m, h.x, h.z0, h.spring, h.w, y, rng, cols, rows, frame)
        return
    p.window(m, h.x, h.z0, h.spring, h.w, y, rng, cols, max(2, rows), frame, arch=True)
    m.box(h.box[0], h.box[1], y - .01, y + .06, h.spring - .04, h.spring + .04, frame, "b")
    m.face([(a, y + .045, c) for a, c in reversed(h.curve)], GLASS)
    m.face([(a, y + .5, c) for a, c in reversed(h.curve)], DARK)
    if not p.Detail.far:
        ring(m, h.x, h.spring, h.w / 2 - .06, h.rise - .06, .06, y - .0, .05, frame, h)
        if cols > 1:
            m.box(h.x - .016, h.x + .016, y + .01, y + .05, h.spring, h.spring + h.rise - .03, frame, "bd")


def ring(m, x, z, half, rise, width, y, proj, mat, hole=None, key=0.0):
    """Moldura plana que sigue un arco, saliente `proj` por delante de y+proj."""
    n = 6 if p.Detail.far else 14
    if hole is None or hole.curve is None or abs(hole.rise - hole.w / 2) < .01 or hole.rise >= hole.w / 2 * .75:
        inner, outer = arc(x, z, half, rise, n), arc(x, z, half + width, rise + width, n)
    else:
        inner = segment(x, z, half, rise, n)
        outer = segment(x, z, half + width, rise + width * .9, n)
    f, b = y, y + proj
    for (a, c), (d, e), (g, h), (i, j) in zip(inner, inner[1:], outer, outer[1:]):
        m.face([(a, f, c), (d, f, e), (i, f, j), (g, f, h)], mat)
        m.face([(g, f, h), (i, f, j), (i, b, j), (g, b, h)], mat)
        m.face([(a, b, c), (d, b, e), (d, f, e), (a, f, c)], mat)


def archivolt(m, h, y, width=.2, proj=.07, key=True, mat=STONE, legs=True):
    """Arquivolta en dos planos con clave e impostas."""
    ring(m, h.x, h.spring, h.w / 2, h.rise, width, y - proj, proj, mat, h)
    if not p.Detail.far:
        ring(m, h.x, h.spring, h.w / 2 + width * .7, h.rise + width * .7, width * .42, y - proj - .035, .04, mat, h)
    if legs:
        for s in (-1, 1):
            a, b = sorted((h.x + s * h.w / 2, h.x + s * (h.w / 2 + width)))
            m.box(a, b, y - proj, y, h.z0, h.spring, mat, "bdt")
            m.box(a - .03, b + .03, y - proj - .04, y, h.spring - .08, h.spring + .05, mat, "b")
    if key:
        top = h.spring + h.rise
        m.polygon([(h.x - .1, top - .05), (h.x + .1, top - .05), (h.x + .15, top + width + .1), (h.x - .15, top + width + .1)], y - proj - .08, y, mat)


def architrave(m, h, y, width=.16, proj=.06, ears=0.0, mat=STONE, sill=True):
    """Marco moldurado; `ears` ensancha las esquinas superiores."""
    a, b, c, d = h.box
    m.box(a - width, a, y - proj, y, c, d, mat, "bdt")
    m.box(b, b + width, y - proj, y, c, d, mat, "bdt")
    m.box(a - width - ears, b + width + ears, y - proj, y, d, d + width, mat, "b")
    if not p.Detail.far:  # segundo plano exterior
        t = width * .38
        for s0, s1 in ((a - width, a - width + t), (b + width - t, b + width)):
            m.box(s0, s1, y - proj - .03, y - proj, c, d, mat, "bdt")
        m.box(a - width - ears, b + width + ears, y - proj - .03, y - proj, d + width - t, d + width, mat, "b")
        if ears:
            for s0, s1 in ((a - width - ears, a - width), (b + width, b + width + ears)):
                m.box(s0, s1, y - proj, y, d - width * 1.3, d, mat, "bt")
    if sill:
        m.box(a - width - .05, b + width + .05, y - proj - .08, y + .1, c - .12, c, mat, "b")


def hood(m, x, width, z, y, out=.24, consoles=True, mat=STONE):
    """Guardapolvo horizontal con ménsulas."""
    a, b = x - width / 2, x + width / 2
    m.sweep([(0, z), (.05, z + .02), (out * .5, z + .07), (out * .8, z + .08), (out * .8, z + .15), (out, z + .2), (out, z + .23), (0, z + .28)], [(a, y + .01), (a, y), (b, y), (b, y + .01)], mat)
    if consoles:
        for s in (-1, 1):
            console(m, x + s * (width / 2 - .12), z, y, .42, out * .8, mat)


def console(m, x, z, y, h=.4, out=.2, mat=STONE, w=.16):
    """Ménsula en S vista de perfil, colgada bajo z."""
    if p.Detail.far:
        m.box(x - w / 2, x + w / 2, y - out * .8, y, z - h * .6, z, mat, "bt")
        return
    side = [(0, 0), (-out, 0), (-out * 1.02, -h * .2), (-out * .7, -h * .42), (-out * .45, -h * .6), (-out * .5, -h * .82), (-out * .22, -h), (0, -h)]
    l, r = [(x - w / 2, y + a, z + b) for a, b in side], [(x + w / 2, y + a, z + b) for a, b in side]
    m.face(l, mat)
    m.face(r[::-1], mat)
    for i in range(1, len(side) - 1):
        m.face([l[i + 1], r[i + 1], r[i], l[i]][::-1], mat)


def cornice(m, path, z0, z1, out, mat=STONE, brackets=.6, dentils=False, frieze=.5):
    """Entablamento: arquitrabe, friso y corona con modillones. `path` va de izquierda a derecha."""
    h = z1 - z0
    k = lambda t: z0 + h * t  # noqa: E731
    f = frieze
    profile = [(0, z0), (.05, k(.02)), (.05, k(.1)), (.09, k(.13)), (.02, k(.16)), (.02, k(f)), (.08, k(f + .04)), (.1, k(f + .1)),
               (out * .5, k(f + .22)), (out * .84, k(f + .23)), (out * .84, k(f + .36)), (out * .92, k(f + .4)), (out, z1 - h * .03), (out, z1), (-.3, z1 + .06)]
    m.sweep(profile, path, mat, caps=False)
    for (ax, ay), (bx, by) in zip(path, path[1:]):
        length = math.hypot(bx - ax, by - ay)
        turn = Matrix.Translation((ax, ay, 0)) @ Matrix.Rotation(math.atan2(by - ay, bx - ax), 4, "Z")
        part = Mesh()
        if brackets and length > .5:
            n = max(1, round(length / (brackets * (2 if p.Detail.far else 1))))
            for i in range(n):
                c = length * (i + .5) / n
                part.box(c - brackets * .16, c + brackets * .16, -out * .8, -.08, k(f + .1), k(f + .225), mat, "bt")
        if dentils and not p.Detail.far and length > .5:
            n = max(1, round(length / .17))
            for i in range(n):
                c = length * (i + .5) / n
                part.box(c - .045, c + .045, -.17, -.06, k(f - .02), k(f + .07), mat, "bt")
        m.add(part, turn)


def string(m, path, z, out=.1, h=.22, mat=STONE):
    m.sweep([(0, z), (out * .5, z + h * .15), (out, z + h * .5), (out, z + h * .85), (0, z + h)], path, mat, caps=False)


def quoins(m, x, side, z0, z1, y, mat=STONE, course=.34, proj=.05, wide=(.36, .55)):
    """Cadena de esquina a sillares largos y cortos. `side` -1 si x es el borde izquierdo."""
    n = max(2, round((z1 - z0) / course))
    h = (z1 - z0) / n
    for i in range(n):
        w = wide[i % 2]
        a, b = sorted((x, x - side * w))
        m.box(a, b, y - proj, y, z0 + i * h + .012, z0 + (i + 1) * h - .012, mat, "b")


def shaft(m, x, y, z0, z1, width, proj=.12, mat=STONE, cap=.35, order="dorico"):
    """Pilastra lisa con basa y capitel sencillos."""
    a, b = x - width / 2, x + width / 2
    plan = [(a, y), (a, y - proj), (b, y - proj), (b, y)]
    m.sweep([(.06, z0), (.06, z0 + .14), (.03, z0 + .2), (0, z0 + .26), (0, z1 - cap), (.03, z1 - cap + .03), (0, z1 - cap + .07), (0, z1 - .14), (.06, z1 - .1), (.09, z1 - .06), (.09, z1), (-.02, z1)], plan, mat, caps=False)
    if order == "jonico" and not p.Detail.far:
        for s in (-1, 1):
            c = (x + s * (width / 2 - .02), z1 - cap * .5)
            m.tube([(c[0] + r * math.cos(t) * s, y - proj - .02, c[1] + r * math.sin(t)) for t, r in ((i * .9, .13 - .014 * i) for i in range(8))], .032, mat, 5)


def panel(m, x0, x1, z0, z1, y, mat=STONE, t=.05, proj=.03):
    """Recuadro moldurado."""
    for a, b, c, d in ((x0, x1, z0, z0 + t), (x0, x1, z1 - t, z1), (x0, x0 + t, z0 + t, z1 - t), (x1 - t, x1, z0 + t, z1 - t)):
        m.box(a, b, y - proj, y, c, d, mat, "b")


def rosette(m, x, z, y, r, mat=STONE):
    if p.Detail.far:
        return
    n = 12
    rows = [[(x + r * k * math.cos(2 * math.pi * i / n), y - d - (.018 * (i % 2) if k > .5 else 0), z + r * k * math.sin(2 * math.pi * i / n)) for i in range(n)] for k, d in ((1, 0), (.95, .05), (.7, .03), (.5, .06), (.3, .04), (.02, .09))]
    m.grid(rows, mat, close=True)


def swag(m, x0, x1, z, y, mat=STONE, sag=.18, r=.05):
    if p.Detail.far:
        return
    n = 8
    m.tube([(x0 + (x1 - x0) * i / n, y - .05, z - sag * 4 * (i / n) * (1 - i / n)) for i in range(n + 1)], lambda t: r * (.5 + math.sin(math.pi * t)), mat, 6)


def scrolls(m, x0, x1, z0, z1, y, mat, seed=0):
    """Franja de roleos en relieve para frisos y fajas talladas."""
    if p.Detail.far:
        return
    h = z1 - z0
    n = max(1, round((x1 - x0) / (h * 1.5)))
    w = (x1 - x0) / n
    for i in range(n):
        s = 1 if (i + seed) % 2 else -1
        cx, cz = x0 + w * (i + .5), (z0 + z1) / 2
        m.tube([(cx + (h * .4 * (1 - .8 * t)) * math.cos(6.6 * t), y - .02, cz + s * (h * .4 * (1 - .8 * t)) * math.sin(6.6 * t)) for t in (k / 11 for k in range(12))], lambda t: h * .085 * (1.15 - t * .6), mat, 5)
        m.tube([(cx + h * .4, y - .01, cz), (cx + w * .4, y - .02, cz + s * h * .3), (cx + w * .52, y - .01, cz - s * h * .1)], h * .06, mat, 5)


def balustrade(m, path_x, y, z, height=1.0, piers=(), pitch=.27, mat=STONE, pier=.42):
    """Balaustrada de ático entre pedestales en las posiciones `piers`."""
    x0, x1 = path_x
    m.sweep([(.14, z), (.14, z + .16), (-.14, z + .16)], [(x0, y), (x1, y)], mat, caps=False)
    m.sweep([(.1, z + height - .2), (.15, z + height - .14), (.15, z + height - .03), (-.15, z + height)], [(x0, y), (x1, y)], mat, caps=False)
    marks = sorted({x0 + pier / 2, x1 - pier / 2, *piers})
    for c in marks:
        m.box(c - pier / 2, c + pier / 2, y - .17, y + .17, z, z + height + .04, mat, "d")
    for a, b in zip(marks, marks[1:]):
        a, b = a + pier / 2, b - pier / 2
        n = max(0, int((b - a) / pitch))
        for i in range(n):
            p.baluster(m, a + (b - a) * (i + .5) / n, y, z + .16, z + height - .2, 7)


def railing(m, x0, x1, y, z, height=1.1, pitch=.14, heavy=False, ends=0.0):
    """Reja de hierro con puntas; `ends` cierra los costados hasta la fachada."""
    runs = [((x0, y), (x1, y))]
    if ends:
        runs += [((x0, y + ends), (x0, y)), ((x1, y), (x1, y + ends))]
    for (ax, ay), (bx, by) in runs:
        length = math.hypot(bx - ax, by - ay)
        part, t = Mesh(), .014 if not heavy else .022
        part.box(0, length, -.02, .02, z + height - .17, z + height - .14, IRON)
        part.box(0, length, -.02, .02, z + .08, z + .11, IRON)
        n = max(1, round(length / (pitch * (3 if p.Detail.far else 1))))
        for i in range(n + 1):
            c = length * i / n
            thick = t * (2 if i % 8 == 0 else 1)
            part.box(c - thick, c + thick, -thick, thick, z, z + height - .06, IRON, "d")
            if not p.Detail.far:
                part.lathe([(thick * 1.9, z + height - .06), (.003, z + height + .05 * (1 + (i % 8 == 0)))], (c, 0), IRON, 4, flat=True)
        m.add(part, Matrix.Translation((ax, ay, 0)) @ Matrix.Rotation(math.atan2(by - ay, bx - ax), 4, "Z"))


def balconette(m, x, width, z, y, out=.32, h=.62):
    """Balconcillo de fundición con paneles de roleos."""
    a, b = x - width / 2, x + width / 2
    m.box(a - .04, b + .04, y - out - .04, y, z - .09, z, STONE, "b")
    for (q0, q1) in (((a, y - out), (b, y - out)), ((a, y), (a, y - out)), ((b, y - out), (b, y))):
        length = math.hypot(q1[0] - q0[0], q1[1] - q0[1])
        part = Mesh()
        part.box(0, length, -.018, .018, z + h - .04, z + h, IRON)
        part.box(0, length, -.012, .012, z + .04, z + .065, IRON)
        n = max(1, round(length / .3))
        for i in range(n + 1):
            part.box(length * i / n - .011, length * i / n + .011, -.011, .011, z, z + h, IRON, "td")
        if not p.Detail.far:
            for i in range(n):
                c, r = length * (i + .5) / n, min(length / n, h) * .36
                part.tube([(c + r * math.cos(2 * math.pi * k / 8), 0, z + h * .5 + r * 1.3 * math.sin(2 * math.pi * k / 8)) for k in range(9)], .011, IRON, 4)
        m.add(part, Matrix.Translation((*q0, 0)) @ Matrix.Rotation(math.atan2(q1[1] - q0[1], q1[0] - q0[0]), 4, "Z"))


def mansard(m, x0, x1, y0, y1, z, h, run=1.3, mat=SLATE, hips=(False, False)):
    """Faldón empinado hacia la calle y cubierta de plomo hasta y1. `hips` lo dobla también en los lados."""
    l, r = x0 + (run if hips[0] else 0), x1 - (run if hips[1] else 0)
    m.face([(x0, y0, z), (x1, y0, z), (r, y0 + run, z + h), (l, y0 + run, z + h)], mat)
    m.face([(l, y0 + run, z + h), (r, y0 + run, z + h), (r, y1, z + h + .35), (l, y1, z + h + .35)], LEAD)
    for x, top, hip, s in ((x0, l, hips[0], -1), (x1, r, hips[1], 1)):
        side = [(x, y0, z), (x, y1, z), (top, y1, z + h + .35), (top, y0 + run, z + h)]
        m.face(side[::-1] if s < 0 else side, mat if hip else "ladrillo_gris")
    m.box(l, r, y0 + run - .07, y0 + run + .1, z + h - .04, z + h + .09, LEAD, "d")


def dormer(m, x, y, z, w, h, rng, back=1.6, style="frontón", frame=WHITE, face=STONE, cols=2):
    """Buhardilla: frente con ventana y remate."""
    a, b = x - w / 2, x + w / 2
    hole = Hole(x, w - .36, z + .18, z + h - .2)
    wall(m, a, b, z, z + h, y, [hole], face, .12, face, 9)
    light(m, hole, y + .12, rng, cols, 4, frame)
    m.box(a, b, y, y + back, z, z + h, LEAD, "fbd")
    if style == "frontón":
        p.pediment(m, x, z + h, w - .1, y, .3, False)
    elif style == "curvo":
        p.pediment(m, x, z + h, w - .1, y, .3, True)
    else:
        m.box(a - .08, b + .08, y - .1, y + back, z + h, z + h + .1, LEAD, "bd")


def chimney(m, x, y, z0, z1, w=1.6, d=.75, mat="ladrillo_gris", pots=4, along=False):
    """Chimenea con coronación y cañones de barro."""
    a, b = (w, d) if not along else (d, w)
    plan = [(x - a / 2, y - b / 2), (x + a / 2, y - b / 2), (x + a / 2, y + b / 2), (x - a / 2, y + b / 2)]
    m.sweep([(0, z0), (0, z1 - .4), (.06, z1 - .36), (.06, z1 - .24), (.12, z1 - .2), (.12, z1 - .06), (.02, z1), (-min(a, b) / 2 + .01, z1 + .02)], plan, mat, closed=True, caps=False)
    for i in range(pots):
        t = (i + .5) / pots - .5
        c = (x + (0 if along else t * w * .85), y + (t * w * .85 if along else 0))
        m.lathe([(.13, z1), (.11, z1 + .45), (.14, z1 + .48), (.14, z1 + .58), (.09, z1 + .58)], c, "barro", 5 if p.Detail.far else 9)


def body(m, outline, z0, z1, wall_mat, roof=LEAD, skip=()):
    """Cuerpo trasero: muros lisos según la planta real [(x, y)] antihoraria y cubierta plana."""
    n = len(outline)
    for i in range(n):
        if i in skip:
            continue
        (ax, ay), (bx, by) = outline[i], outline[(i + 1) % n]
        m.face([(ax, ay, z0), (bx, by, z0), (bx, by, z1), (ax, ay, z1)], wall_mat)
    m.face([(x, y, z1) for x, y in outline], roof)


def statue(m, x, y, z, h=2.0, mat=STONE, seg=9):
    """Figura togada de pie sobre peana: masa y pliegues, sin rasgos."""
    s = h / 2
    m.box(x - .32 * s, x + .32 * s, y - .28 * s, y + .28 * s, z, z + .14 * s, mat, "d")
    if p.Detail.far:
        m.lathe([(.28 * s, z + .1), (.24 * s, z + 1.1 * s), (.3 * s, z + 1.5 * s), (.09 * s, z + 1.7 * s), (.12 * s, z + 1.85 * s), (.01, z + 2 * s)], (x, y), mat, 6)
        return
    rows = []
    for t, r, d in ((.14, .29, .05), (.5, .25, .05), (.9, .23, .035), (1.12, .22, .02), (1.35, .28, .015), (1.52, .27, .01), (1.62, .11, 0), (1.68, .075, 0)):
        rows.append([(x + (r + d * math.cos(k * 2.6)) * s * math.cos(2 * math.pi * k / 18), y + (r * .78 + d * math.cos(k * 2.6)) * s * math.sin(2 * math.pi * k / 18), z + t * s) for k in range(18)])
    m.grid(rows, mat, close=True)
    p.blob(m, (x, y - .02 * s, z + 1.83 * s), .125 * s, 1.25, seg)
    m.tube([(x - .24 * s, y - .02, z + 1.48 * s), (x - .36 * s, y - .1 * s, z + 1.15 * s), (x - .12 * s, y - .27 * s, z + 1.05 * s)], .065 * s, mat, 6)
    m.tube([(x + .24 * s, y - .02, z + 1.48 * s), (x + .34 * s, y - .06 * s, z + 1.15 * s), (x + .28 * s, y - .16 * s, z + .82 * s)], .065 * s, mat, 6)
    m.tube([(x - .2 * s, y - .16 * s, z + 1.5 * s), (x + .05 * s, y - .26 * s, z + 1.2 * s), (x + .24 * s, y - .2 * s, z + .75 * s), (x + .2 * s, y - .2 * s, z + .3 * s)], .06 * s, mat, 5)


def shopfront(m, x0, x1, z1, y, rng, bays, door=None, colour="escaparate", pier=STONE, stall=.55, fascia=.7):
    """Escaparate moderno entre pilastras, con zócalo, luna y rótulo liso sin marca."""
    w = (x1 - x0) / bays
    for i in range(bays):
        a, b = x0 + w * i + .22, x0 + w * (i + 1) - .22
        base = .05 if i == door else stall
        top = z1 - fascia
        m.reveal((a, b, 0, top), y, .4, pier)
        if base > .1:
            m.box(a, b, y + .2, y + .5, 0, base, p.GRANITE, "bd")
        for q0, q1, c0, c1 in ((a, a + .06, base, top), (b - .06, b, base, top), (a, b, base, base + .07), (a, b, top - .07, top), (a, b, 2.45, 2.51)):
            m.box(q0, q1, y + .28, y + .36, c0, c1, colour, "b")
        cuts = 2 if i == door else max(1, round((b - a) / 1.5))
        for k in range(1, cuts):
            c = a + (b - a) * k / cuts
            m.box(c - .025, c + .025, y + .29, y + .36, base, top, colour, "btd")
        m.face([(a, y + .33, base), (b, y + .33, base), (b, y + .33, top), (a, y + .33, top)], GLASS)
        m.reveal((a, b, base, top), y + .36, 1.6, DARK)
        m.face([(a, y + 1.96, base), (b, y + 1.96, base), (b, y + 1.96, top), (a, y + 1.96, top)], "estor" if rng.random() < .5 else DARK)
    for i in range(bays + 1):
        c = x0 + w * i
        a, b = max(x0, c - .22), min(x1, c + .22)
        m.box(a, b, y - .1, y + .1, 0, z1 - fascia, pier, "bd")
        m.box(a - .02, b + .02, y - .14, y + .1, 0, .3, pier, "bd")
        m.box(a - .02, b + .02, y - .14, y + .1, z1 - fascia - .18, z1 - fascia, pier, "b")
    m.box(x0, x1, y - .06, y + .1, z1 - fascia, z1 - .16, colour, "b")
    m.sweep([(.06, z1 - .16), (.14, z1 - .1), (.2, z1 - .06), (.2, z1), (0, z1 + .04)], [(x0, y), (x1, y)], pier, caps=True)


def door(m, h, y, rng, mat="puerta", panels=(2, 3), fan=True):
    """Puerta de cuarterones con montante."""
    a, b, c, d = h.box
    top = min(c + 2.35, h.spring)
    m.box(a, b, y, y + .06, c, top, mat, "b")
    if not p.Detail.far:
        for i in range(panels[0]):
            for k in range(panels[1]):
                w, q = (b - a) / panels[0], (top - c) / panels[1]
                panel(m, a + w * i + .09, a + w * (i + 1) - .09, c + q * k + .1, c + q * (k + 1) - .07, y, mat, .03, .022)
        p.blob(m, ((a + b) / 2 + .1, y - .05, c + 1.05), .045, 1, 7)
    if top < h.spring or h.curve:
        m.box(a, b, y - .03, y + .06, top, top + .1, mat, "b")
        outline = [(a, top + .1), (b, top + .1)] + (list(reversed(h.curve)) if h.curve else [(b, d), (a, d)])
        m.face([(u, y + .03, v) for u, v in outline], GLASS)
        m.face([(u, y + .3, v) for u, v in outline], "estor")
        if h.curve and not p.Detail.far:
            for i in range(1, 5):
                q = math.pi * i / 5
                m.tube([(h.x, y + .01, top + .1), (h.x + h.w * .5 * math.cos(q), y + .01, h.spring + h.rise * math.sin(q))], .014, WHITE, 4)


def side(width, left=True):
    """Matriz que lleva una fachada local a la cara lateral izquierda (o derecha) de una casa de ancho `width`.

    En la lateral izquierda X crece hacia la calle; en la derecha, alejándose de ella.
    """
    if left:
        return Matrix(((0, 1, 0, 0), (-1, 0, 0, 0), (0, 0, 1, 0), (0, 0, 0, 1)))
    return Matrix(((0, -1, 0, width), (1, 0, 0, 0), (0, 0, 1, 0), (0, 0, 0, 1)))
