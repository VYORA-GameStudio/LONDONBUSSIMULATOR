"""Estatuas de Whitehall, Parliament Square, el palacio, el puente y el hospital. Local: frente hacia -Y; los grupos a caballo miran a +X.

Con detalle, solo las de autores muertos hace más de 70 años: Westmacott (1856), Marochetti (1867), Noble (1876), Thornycroft (1885), Woolner
(1892), Raggi (1907), Saint-Gaudens (1907), Hamo Thornycroft (1925), Hampton (1929), Jones (1938), Gibbons (1721), Goscombe John (1952) y Bates (1899) con Poole (1928). Churchill (Roberts-Jones,
1996), Smuts (Epstein, 1959) y Seacole (Jennings) tienen derechos: solo sitio, nombre y figura neutra de diseño propio.
Documentado: Devonshire, 4 m sobre 5 m, con manto de la Jarretera; Cambridge, 7,6 m, de mariscal y con bastón; Ricardo I, 9 m, con yelmo coronado,
cota, sobreveste y espada en alto; Boudica, de pie con lanza y la otra mano alzada, dos hijas y dos caballos encabritados; Cromwell, espada, biblia
y león; Roberts, salacot, pelliza y caballo frenado; Wolseley, bicornio con plumas, sable y caballo casi en posición de firmes; Clayton, mármol, peluca y rollo; Canning, 3,56 m sobre 4,4 m. Del LiDAR: huella y altura de Boudica y Cromwell. Lo demás es estimado,
sin fotos: posturas exactas, pliegues, rasgos, molduras y relieves.
"""
import math

from mathutils import Matrix

from mesh import Mesh
from monuments import GOLD, around, boots, frustum, horse, seat, soldier, text
from parts import GRANITE, STONE
from sculpt import Clay

ALL = ("devonshire", "cambridge", "boudica", "richard", "cromwell", "clayton", "canning", "lincoln", "derby", "disraeli", "palmerston", "peel", "smuts", "churchill", "lloyd_george", "gandhi", "mandela", "fawcett", "seacole", "wolseley", "roberts")
BRONZE, MARBLE, RED = "bronce_patina", "marmol", "granito_rojo"
LOW, HIGH, VOXEL = (-.62, -.5, -.02), (.62, .56, 2.08), .0195


# ---------------------------------------------------------------- figura
def trousers(c, spread=.1, step=.06):
    for s in (-1, 1):
        y = -step * s
        c.limb([(s * .09, 0, .93), (s * spread, y * .6 - .015, .5), (s * (spread + .01), y + .02, .09)], (.105, .08, .068), .03)
        c.limb([(s * (spread + .01), y + .03, .05), (s * (spread + .035), y - .15, .035)], (.052, .042), .03)


def trunk(c, waist=1.08):
    c.ball((0, 0, 1.32), (.205, .135, .21), .05)
    c.limb([(-.18, .012, 1.475), (0, .015, 1.51), (.18, .012, 1.475)], (.073, .085, .073), .05)
    c.cloth((0, 0, 1.3), (0, 0, waist), .19, .172, .74, 5, .004, .05)


def frock(c, hem=.56, open_=True):
    """Levita victoriana hasta la rodilla, abierta sobre el chaleco."""
    trunk(c)
    c.cloth((0, .015, 1.14), (0, .03, hem), .172, .235, .76, 6, .012, .025)
    for s in (-1, 1):
        c.limb([(s * .075, -.085, 1.53), (s * .06, -.145, 1.36), (s * .03, -.165, 1.16)], (.024, .026, .012), .014)
        if open_:
            c.limb([(s * .03, -.165, 1.16), (s * .065, -.17, .85), (s * .1, -.165, hem + .02)], (.012, .014, .014), .012)
    c.limb([(-.03, -.115, 1.54), (.03, -.115, 1.54)], (.026, .026), .012)
    for z in (1.4, 1.3, 1.2):
        c.ball((0, -.158, z), (.01, .01, .01), .004)


def robe(c, hem=.05, train=.16, cape=True):
    """Manto de ceremonia hasta el suelo, abierto por delante, con esclavina."""
    c.cloth((0, .03, 1.5), (0, .08 + train * .5, hem), .2, .37, .8, 11, .03, .05, .7)
    for s in (-1, 1):
        c.limb([(s * .1, -.09, 1.52), (s * .15, -.17, 1.15), (s * .19, -.2, .6), (s * .23, -.19, hem + .03)], (.03, .035, .035, .035), .03)
        c.limb([(s * .2, .02, 1.44), (s * .33, .0, 1.05), (s * .36, .05, .55), (s * .38, .1, hem + .04)], (.06, .055, .05, .045), .06)
    if cape:
        c.cloth((0, .02, 1.52), (0, .03, 1.2), .15, .285, .72, 9, .012, .03)
    if train:
        c.limb([(-.2, .3, .06), (0, .4, .06), (.2, .3, .06)], (.05, .06, .05), .08)


def arm(c, s, elbow, hand, r=.0, mat=None):
    c.limb([(s * .215, .01, 1.465), elbow, hand], (.074 + r, .06 + r, .042 + r), .028)
    c.ball(tuple(b + (b - a) * .28 for a, b in zip(elbow, hand)), (.042, .042, .05), .02)


def head(m, at, scale, turn=0.0, style="corto", beard=None, mat=BRONZE, crown=None, nod=0.0, thin=.5):
    """Cabeza de malla fina, aparte del cuerpo: `at` es el centro del cráneo en el pedestal; mira a -Y girada `turn`."""
    c = Clay((-.19, -.2, -.36), (.19, .2, .27), .0088)
    c.ball((0, .02, .035), (.083, .1, .092), 0)
    c.ball((0, -.03, -.035), (.066, .068, .085), .03)  # cara
    c.limb([(-.03, -.066, -.098), (0, -.083, -.1), (.03, -.066, -.098)], (.024, .026, .024), .02)  # mentón
    for q in (-1, 1):
        c.limb([(q * .062, .0, -.05), (q * .045, -.045, -.088)], (.022, .022), .02)
        c.ball((q * .05, -.066, -.028), (.024, .02, .02), .015)  # pómulo
        c.limb([(q * .012, -.095, .03), (q * .055, -.078, .028)], (.013, .011), .012)  # ceja
        c.carve((q * .033, -.102, .006), (.021, .016, .013), .008)
        c.ball((q * .033, -.079, .005), (.0155, .0155, .012), .002)
        c.ball((q * .086, .008, -.005), (.012, .022, .034), .006)
    c.limb([(0, -.094, .025), (0, -.116, -.022)], (.0095, .0145), .008)  # nariz
    for q in (-1, 1):
        c.ball((q * .012, -.104, -.026), (.009, .011, .008), .004)
    c.limb([(-.022, -.09, -.06), (0, -.1, -.057), (.022, -.09, -.06)], (.006, .0085, .006), .005)
    c.limb([(-.018, -.09, -.074), (0, -.097, -.074), (.018, -.09, -.074)], (.007, .009, .007), .005)
    c.limb([(0, .045, -.05), (0, .03, -.19), (0, .02, -.3)], (.058, .06, .075), .03)  # cuello
    waves = lambda q, y, z, n, r: [c.ball((q * (.085 + .006 * math.sin(3 * i)), y + .012 * math.cos(2.3 * i), z - i * .03), (r, r * 1.25, r * .9), .012) for i in range(n)]  # noqa: E731
    if style in ("corto", "calvo"):
        if style == "corto":
            c.ball((0, .028, .066), (.093, .106, .077), .008)
            c.limb([(-.06, -.066, .088), (0, -.082, .1), (.065, -.06, .084)], (.018, .022, .017), .014)
        for q in (-1, 1):
            c.ball((q * .078, .035, .02), (.02, .05, .046), .012)
        c.ball((0, .098, -.0), (.065, .026, .058), .02)
    elif style in ("melena", "peluca"):
        big = 1.45 if style == "peluca" else 1
        c.ball((0, .035, .062), (.1, .112, .082 + .012 * big), .01)
        for q in (-1, 1):
            waves(q * (1.12 if big > 1 else 1), .0, .04, 9 if big > 1 else 7, .03 * big)
            waves(q * .8, .06, .02, 8, .036 * big)
            c.limb([(q * .012, -.075, .108), (q * .07, -.04, .07), (q * .092, -.0, .0)], (.016, .022, .02), .01)
        c.limb([(0, .1, .03), (0, .105, -.17)], (.07, .06), .03)
    if beard in ("completa", "bigote"):
        for q in (-1, 1):
            c.limb([(0, -.108, -.044), (q * .032, -.093, -.058)], (.012, .009), .004)
    if beard == "completa":
        for i in range(5):
            c.limb([(-.05 + .025 * i, -.066, -.082), (-.03 + .015 * i, -.088, -.165)], (.026, .014), .012)
        for q in (-1, 1):
            c.limb([(q * .082, -.01, -.01), (q * .066, -.045, -.085)], (.019, .026), .012)
    elif beard == "menton":  # sin bigote
        for i in range(4):
            c.limb([(-.036 + .024 * i, -.074, -.105), (-.024 + .016 * i, -.092, -.155)], (.02, .012), .01)
        for q in (-1, 1):
            c.limb([(q * .083, -.008, .0), (q * .058, -.05, -.095)], (.013, .019), .01)
    elif beard == "perilla":
        c.limb([(0, -.1, -.1), (0, -.108, -.15)], (.015, .006), .006)
        c.limb([(.01, -.09, .1), (.02, -.104, .062)], (.016, .009), .006)  # rizo
    elif beard == "patillas":
        for q in (-1, 1):
            c.limb([(q * .084, -.012, .02), (q * .074, -.03, -.06)], (.015, .026), .01)
    if crown:
        crown(c)
    ca, sa = math.cos(nod), math.sin(nod)
    raw = Mesh()
    c.into(raw, mat, 1.12 * scale, (0, 0, 0), thin)
    raw.verts = [(x, y * ca - z * sa, z * ca + y * sa) for x, y, z in raw.verts]
    m.add(raw, Matrix.Translation(at) @ Matrix.Rotation(turn, 4, "Z"))


def cast(m, c, scale, z, mat=BRONZE, thin=.55, turn=0.0, style="corto", beard=None, bend=(0, 0), **more):
    """Funde el cuerpo sobre el pedestal y le pone la cabeza."""
    c.rough(.003)
    c.into(m, mat, scale, (0, 0, z), thin)
    head(m, (bend[0], (-.02 + bend[1]) * scale, z + 1.7 * scale), scale, turn, style, beard, mat, **more)


def rod(m, a, b, r, scale, z, tip=None):
    """Pieza delgada (bastón, espada, lanza), en medidas de la figura."""
    at = lambda q: (q[0] * scale, q[1] * scale, q[2] * scale + z)  # noqa: E731
    m.tube([at(a), at(b)], r * scale, BRONZE, 6)
    if tip:
        m.lathe([(r * scale, b[2] * scale + z - .02), (r * 2.6 * scale, b[2] * scale + z + .1 * scale), (.002, b[2] * scale + z + tip * scale)], at(b)[:2], BRONZE, 6)


def plinth(m, w, z, mat, steps=(), base=.32, d=None, cap=.12):
    """Pedestal moldurado: gradas de granito, basa, dado y cornisa. `z` es la altura total."""
    d = d or w
    low = 0
    for grow, h in steps:
        m.box(-w / 2 - grow, w / 2 + grow, -d / 2 - grow, d / 2 + grow, low, low + h, STONE, "d")
        low += h
    ring = [(-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2)]
    m.sweep([(.2, low), (.2, low + base * .6), (.13, low + base * .75), (.1, low + base * .9), (0, low + base * 1.15), (0, z - .42),
             (.03, z - .38), (.05, z - .3), (cap + .03, z - .2), (cap + .05, z - .14), (cap + .05, z - .02), (cap, z)], ring, mat, closed=True)
    m.face([(-w / 2 - cap, -d / 2 - cap, z), (w / 2 + cap, -d / 2 - cap, z), (w / 2 + cap, d / 2 + cap, z), (-w / 2 - cap, d / 2 + cap, z)], mat)


def relief(m, w, h, y, z, seed=1, mounted=True, mat=BRONZE):
    """Plancha de bronce con un grupo esquemático en bajorrelieve; no reproduce la escena real."""
    c = Clay((-w / 2 - .02, -.12, -h / 2 - .02), (w / 2 + .02, .06, h / 2 + .02), .028)
    c.box((0, .03, 0), (w / 2, .035, h / 2), 0, .01)
    n = max(3, round(w / .34))
    for i in range(n):
        x, lean = -w / 2 + w * (i + .5) / n, .05 * math.sin(i * 2.4 + seed)
        s = h * (.92 + .06 * math.sin(i * 1.7 + seed))
        c.ball((x + lean, -.02, -h / 2 + s * .84), (.05 * h, .035, .062 * h), .01)
        c.limb([(x + lean, -.01, -h / 2 + s * .72), (x, -.01, -h / 2 + s * .45)], (.085 * h, .07 * h), .03)
        for q in (-1, 1):
            c.limb([(x, 0, -h / 2 + s * .45), (x + q * .07 * h + lean, 0, -h / 2 + s * .22), (x + q * .09 * h, 0, -h / 2 + .03)], (.05 * h, .04 * h, .03 * h), .02)
        q = 1 if (i + seed) % 2 else -1
        c.limb([(x + lean, -.02, -h / 2 + s * .7), (x + q * .13 * h, -.03, -h / 2 + s * .6), (x + q * .2 * h, -.02, -h / 2 + s * (.8 if i % 3 else .5))], (.036 * h, .03 * h, .024 * h), .02)
    if mounted:
        for q in (-1, 1):
            x = q * w * .2
            c.ball((x, -.015, -h * .1), (.2 * h, .045, .11 * h), .03)
            c.limb([(x + q * .14 * h, -.015, -h * .06), (x + q * .27 * h, -.015, h * .14), (x + q * .36 * h, -.015, h * .06)], (.07 * h, .05 * h, .03 * h), .03)
    c.into(m, mat, 1, (0, y, z), .6)


# ---------------------------------------------------------------- Whitehall
def devonshire():
    m = Mesh()
    top = 5.0
    plinth(m, 1.6, top, RED, ((.55, .18), (.32, .18)), .5)
    text(m, "SPENCER COMPTON", 0, -.8, 3.35, .115, GOLD, narrow=.85)
    text(m, "EIGHTH DUKE OF DEVONSHIRE", 0, -.8, 3.1, .085, GOLD, narrow=.7)
    c = Clay(LOW, HIGH, VOXEL)
    trousers(c, .1, .05)
    frock(c, .72)
    robe(c)
    arm(c, -1, (-.32, -.05, 1.2), (-.2, -.24, 1.1), .012)
    arm(c, 1, (.33, .03, 1.19), (.31, -.14, .97), .012)
    c.limb([(.16 * math.cos(a), -.045 - .13 * math.sin(a), 1.44 - .1 * math.sin(a)) for a in (math.pi * i / 8 for i in range(9))], (.014,) * 9, .006)  # collar
    c.ball((0, -.19, 1.3), (.022, .015, .03), .008)
    cast(m, c, 2.13, top, turn=.12, style="calvo", beard="completa")
    return m


def cambridge():
    """Mariscal de gala, bicornio con plumas y bastón."""
    m = Mesh()
    s, top = 1.18, 4.4
    m.box(-2.15, 2.15, -1.12, 1.12, 0, .22, GRANITE, "d")
    plinth(m, 3.1, top, GRANITE, base=.5, d=1.4, cap=.14)
    for q in (0, 1):
        side = Mesh()
        relief(side, 1.9, .95, -.72, 2.55, 2 + q, bool(q))
        m.add(side, Matrix.Rotation(math.pi * q, 4, "Z"))
    end = Mesh()
    text(end, "GEORGE", 0, -1.55, 2.95, .13, GOLD)
    text(end, "DUKE OF CAMBRIDGE", 0, -1.55, 2.72, .085, GOLD, narrow=.85)
    m.add(end, Matrix.Rotation(math.pi / 2, 4, "Z"))
    frustum(m, 2.7, .95, top, 2.6, .85, top + .1, BRONZE)
    c = Clay((-1.25, -.55, -.05), (1.3, .55, 2.95), .029)
    c.limb([(-1.0, 0, -.02), (.6, 0, .04)], (.02, .02), 0)
    horse(c)
    seat(c)
    for q in (-1, 1):
        c.limb([(-.1, q * .15, 1.72), (.12, q * .31, 1.55), (.03, q * .34, 1.2)], (.12, .085, .06), .03)
        c.limb([(.03, q * .34, 1.16), (.15, q * .35, 1.11)], (.052, .038), .02)
        c.ball((-.42, q * .2, 1.46), (.22, .1, .2), .02)  # sudadera
        c.limb([(-.08, q * .2, 2.31), (-.08, q * .27, 2.27)], (.03, .035), .01)  # charreteras
    c.limb([(-.06, -.21, 2.24), (.02, -.34, 1.98), (.2, -.33, 1.84)], (.072, .062, .045), .025)
    c.limb([(-.07, .21, 2.24), (-.08, .3, 1.96), (.18, .09, 1.87)], (.072, .062, .042), .025)
    c.limb([(-.04, .16, 2.3), (.08, 0, 2.05), (-.0, -.19, 1.85)], (.024, .026, .024), .01)  # banda
    c.limb([(-.2, .28, 1.7), (-.62, .36, 1.05)], (.018, .014), .006)  # sable
    c.limb([(-.06, 0, 2.28), (-.05, 0, 2.38)], (.06, .055), .02)
    ride(m, c, s, top + .1, style="calvo", beard="completa", crown=bicorne)
    rod(m, (.02, -.38, 1.7), (.42, -.3, 2.02), .024, s, top + .1)
    return m


def ride(m, c, s, top, detail=.5, **more):
    """Funde caballo y jinete; la cabeza mira a +X."""
    c.rough(.004)
    c.into(m, BRONZE, s, (0, 0, top), detail)
    front = Mesh()
    head(front, (0, .03 * s, 0), s, **more)
    m.add(front, Matrix.Translation((0, 0, top + 2.47 * s)) @ Matrix.Rotation(math.pi / 2, 4, "Z"))


def bicorne(c):
    """Bicornio de través a lo largo, con penacho."""
    c.ball((0, .02, .11), (.085, .175, .04), .01)
    c.ball((0, .03, .15), (.04, .13, .075), .015)
    for i in range(8):
        t = i / 7
        c.limb([(.0, -.06 + .2 * t, .21 - .05 * t * t), (.03 * (-1) ** i, -.02 + .2 * t, .235 - .12 * t)], (.022, .014), .01)


def helmet(c):
    """Yelmo coronado sobre el almófar."""
    for q in (-1, 1):
        c.limb([(q * .085, .02, .05), (q * .085, -.01, -.08), (q * .05, -.05, -.14)], (.03, .035, .035), .02)
    c.limb([(0, .08, .02), (0, .08, -.2)], (.075, .1), .03)
    c.ball((0, .015, .075), (.1, .115, .085), .006)
    ring = [(.103 * math.cos(a), .012 + .118 * math.sin(a)) for a in (2 * math.pi * i / 16 for i in range(17))]
    c.limb([(x, y, .062) for x, y in ring], (.014,) * 17, .004)
    for x, y in ring[:-1:2]:
        c.limb([(x, y, .07), (x * 1.08, y * 1.08, .14)], (.015, .009), .004)


# ---------------------------------------------------------------- Horse Guards Parade
def parade(name):
    """Pedestal de sillares de las dos estatuas de la explanada: huella de 3,1 x 1,9 m de Overture y cara alta a 3 m."""
    m = Mesh()
    for l, w, z0, z1 in ((4.5, 3.3, -.1, .1), (3.9, 2.7, .1, .24)):
        m.box(-l / 2, l / 2, -w / 2, w / 2, z0, z1, GRANITE, "d")
    ring = lambda l, w: [(-l / 2, -w / 2), (l / 2, -w / 2), (l / 2, w / 2), (-l / 2, w / 2)]  # noqa: E731
    m.sweep([(.23, .24), (.23, .66), (.17, .72), (.15, .8), (.05, .9), (0, .94)], ring(2.66, 1.48), STONE, closed=True)
    joint = lambda z: [(0, z - .008), (-.012, z), (0, z + .008)]  # noqa: E731
    m.sweep([(0, .94), *joint(1.42), *joint(1.95), (0, 2.36)], ring(2.66, 1.48), STONE, closed=True)
    m.sweep([(0, 2.36), (.05, 2.4), (.16, 2.46), (.16, 2.62), (.1, 2.66), (.04, 2.7), (-.03, 2.86), (-.1, 2.92), (-.1, 3.0)], ring(2.66, 1.48), STONE, closed=True)
    m.box(-1.23, 1.23, -.64, .64, 2.9, 3.0, STONE, "d")
    end = Mesh()
    text(end, name, 0, -1.33, 1.72, .17, GRANITE, narrow=.9)
    m.add(end, Matrix.Rotation(math.pi / 2, 4, "Z"))
    return m


def leg(c, top, joints, foot, thick=1.0):
    """Pata de caballo: de la articulación alta al casco, que mira a +X."""
    y = top[1]
    c.limb([top, *joints, (foot[0] - .05, y, foot[1] + .13)], [r * thick for r in (.19, .125, .072, .05)[:len(joints) + 1]] + [.045], .045)
    c.ball(joints[-1], (.068, .06, .075), .02)
    c.limb([(foot[0] - .05, y, foot[1] + .14), (foot[0], y, foot[1] + .03)], (.048, .06), .02)
    c.ball((foot[0] + .02, y, foot[1]), (.09, .072, .055), .02)


def charger(c, collected):
    """Devuelve los trazos finos (arreos y riendas), que van aparte. Caballo parado mirando a +X; `collected`: frenado, con el cuello arqueado y la cabeza metida."""
    c.ball((-.02, 0, 1.42), (.6, .27, .295), .08)
    c.ball((-.58, 0, 1.45), (.32, .28, .33), .1)
    c.ball((.47, 0, 1.45), (.27, .245, .34), .1)
    if collected:
        c.limb([(.42, 0, 1.6), (.64, 0, 1.98), (.86, 0, 2.18), (1.05, 0, 2.15)], (.27, .195, .145, .1), .07)
        ridge = [(.34, 0, 1.84), (.54, 0, 2.16), (.8, 0, 2.33), (1.06, 0, 2.27)]
        poll, nose, jaw = (1.1, 0, 2.14), (1.17, 0, 1.64), (1.07, 0, 2.0)
    else:
        c.limb([(.45, 0, 1.62), (.62, 0, 2.02), (.74, 0, 2.36)], (.265, .185, .12), .07)
        ridge = [(.36, 0, 1.84), (.46, 0, 2.1), (.56, 0, 2.32), (.7, 0, 2.5)]
        poll, nose, jaw = (.77, 0, 2.42), (1.05, 0, 2.0), (.82, 0, 2.27)
    c.limb(ridge, (.06, .055, .05, .045), .03)
    for i in range(12):  # crin a mechones, a la derecha
        t = i / 11 * 2.98
        a, b = ridge[int(t)], ridge[int(t) + 1]
        q = [u + (v - u) * (t % 1) for u, v in zip(a, b)]
        c.limb([(q[0], -.02, q[2]), (q[0] + .02, -.13, q[2] - .1), (q[0] + .05, -.165, q[2] - .24)], (.036, .034, .016), .006)
    mid = [(u + v) / 2 for u, v in zip(poll, nose)]
    c.limb([poll, mid, nose], (.115, .088, .066), .03)
    c.ball(jaw, (.1, .078, .125), .03)
    c.ball((nose[0] + .01, 0, nose[2] - .02), (.066, .068, .06), .02)
    dx, dz = nose[0] - poll[0], nose[2] - poll[2]
    on = lambda t, y, o=0.0: (poll[0] + dx * t - dz * o, y, poll[2] + dz * t + dx * o)  # noqa: E731
    tack = []
    for q in (-1, 1):
        ear = on(-.12, q * .06, .1)
        c.limb([ear, (ear[0] + .05, q * .075, ear[2] + .15)], (.036, .009), .015)
        c.ball(on(.3, q * .08, .05), (.025, .016, .02), .008)
        c.carve(on(1.03, q * .045, .05), (.016, .014, .018), .006)
        c.ball(on(.12, q * .075, .06), (.05, .03, .05), .02)  # arco de la ceja
        tack += [([on(-.02, q * .118, -.03), on(.45, q * .1, -.03), on(.86, q * .076, -.01)], .012),  # carrillera, muserola y frontalera
                 ([on(.62, 0, .09), on(.62, q * .068, .05), on(.62, q * .092, -.02), on(.62, q * .05, -.09)], .012),
                 ([on(.02, 0, .12), on(.02, q * .085, .07), on(.0, q * .118, -.02)], .012),
                 ([on(.8, q * .08, -.0), on(.98, q * .08, -.05)], .014),
                 (rein(c, on(.98, q * .08, -.05), (.2, q * .03, 1.93)), .011), (rein(c, on(.86, q * .078), (.2, q * .02, 1.97)), .011)]
        c.limb([(.44, q * .25, 1.8), (.68, q * .16, 1.5), (.74, 0, 1.42)], (.02, .02, .02), .006)  # petral
        c.limb([(-.12, q * .27, 1.6), (-.1, q * .25, 1.3), (-.1, 0, 1.13)], (.022, .022, .022), .006)  # cincha
    if collected:  # las cuatro patas frenando: manos por delante, pies retrasados
        leg(c, (.52, -.16, 1.36), ((.6, -.165, 1.05), (.76, -.17, .62)), (.98, .07))
        leg(c, (.5, .16, 1.36), ((.5, .165, 1.04), (.58, .17, .6)), (.62, .07))
        for y, f, h in ((-.17, -1.12, -1.02), (.17, -.5, -.62)):
            leg(c, (-.64, y, 1.36), ((-.7 if y < 0 else -.52, y, 1.06), (h, y, .58)), (f, .07), 1.18)
    else:
        for y, x in ((-.16, .5), (.16, .56)):
            leg(c, (.5, y, 1.36), ((x, y, 1.04), (x + .01, y, .62)), (x + .02, .07))
        for y, x in ((-.17, -.84), (.17, -.76)):
            leg(c, (-.62, y, 1.36), ((x + .24, y, 1.06), (x - .03, y, .58)), (x, .07), 1.18)
    c.limb([(-.82, 0, 1.6), (-.98, 0, 1.45), (-1.02, 0, 1.05), (-.99, 0, .62)], (.065, .09, .095, .03), .04)
    for i in range(5):
        c.limb([(-.97, -.05 + .025 * i, 1.4), (-1.06, -.08 + .04 * i, 1.0), (-1.02, -.05 + .025 * i, .62)], (.03, .032, .014), .015)
    return tack


def mounted_legs(c):
    """Silla, muslos, botas altas, estribos y espuelas."""
    c.ball((-.1, 0, 1.7), (.27, .225, .07), .03)
    c.limb([(-.36, 0, 1.76), (-.4, 0, 1.84)], (.12, .05), .03)
    for q in (-1, 1):
        c.ball((-.06, q * .24, 1.48), (.2, .05, .21), .02)
        c.limb([(-.1, q * .14, 1.74), (.14, q * .29, 1.56), (.04, q * .33, 1.24)], (.12, .09, .07), .03)
        c.limb([(.05, q * .33, 1.3), (.0, q * .345, .96)], (.076, .05), .015)
        c.limb([(.0, q * .345, .96), (.17, q * .36, .9)], (.052, .038), .02)
        c.limb([(.09, q * .36, .87), (.09, q * .36, 1.0)], (.03, .012), .004)
        c.limb([(-.05, q * .345, .97), (-.12, q * .345, .97)], (.014, .01), .004)


def skin(c, y, z):
    """Cara delantera de la figura en `y`, `z`."""
    j, k = (int(round((v - l) / c.h)) for v, l in zip((y, z), c.low[1:]))
    stop = int((.24 - c.low[0]) / c.h)  # sin llegar al cuello del caballo
    inside = [i for i in range(stop) if c.d[i, j, k] < 0]
    return c.low[0] + inside[-1] * c.h if inside else 0


def rein(c, bit, hand):
    """Rienda tensa que roza el cuello."""
    q, points = 1 if bit[1] > 0 else -1, []
    for t in (i / 8 for i in range(9)):
        x, y, z = (a + (b - a) * t for a, b in zip(bit, hand))
        i, k = int(round((x - c.low[0]) / c.h)), int(round((z - c.low[2]) / c.h))
        near = [abs(c.low[1] + j * c.h) for j in range(c.d.shape[1]) if c.d[i, j, k] < 0] if t < .95 else []
        points.append((x, q * max(abs(y), max(near, default=0) + .012), z))
    return points


def harness(m, tack, s, top):
    """Arreos y estribos, en tubo fino."""
    for q in (-1, 1):
        tack += [([(.0, q * .3, 1.62), (.05, q * .375, 1.3), (.09, q * .38, 1.03)], .012), ([(.09, q * .42, .88), (.09, q * .4, 1.02), (.09, q * .32, 1.02), (.09, q * .3, .88)], .014)]
    for points, r in tack:
        m.tube([(x * s, y * s, top + z * s) for x, y, z in points], r * s, BRONZE, 6)


def cocked(c):
    """Bicornio de general, a lo largo, con plumas de cisne caídas."""
    c.ball((0, .02, .085), (.092, .115, .05), .01)
    fan = [(-.205, .035), (-.13, .11), (-.03, .16), (.08, .165), (.17, .11), (.25, .03)]
    for q in (-1, 1):
        c.limb([(q * .03, y, z) for y, z in fan], (.018, .034, .04, .04, .034, .018), .02)
        c.limb([(q * .062, y * .96, .038 + .045 * (1 - (y / .24) ** 2)) for y in (-.19, -.09, .02, .13, .23)], (.018, .03, .034, .03, .018), .018)
    c.ball((0, .02, .1), (.05, .15, .06), .03)
    for i in range(16):
        a, t = 2.4 * i, i / 15
        y = -.09 + .2 * t
        c.limb([(.0, y, .178), (.05 * math.sin(a), y + .02, .212 - .03 * abs(t - .4)), (.085 * math.sin(a), y + .03 * math.cos(a), .14)], (.022, .024, .008), .006)


def roberts():
    """Lord Roberts, de campaña: salacot con velo, pelliza afgana abierta y la mano derecha en el muslo."""
    m, s, top = parade("ROBERTS"), 1.27, 3.0
    c = Clay((-1.3, -.55, -.12), (1.35, .55, 2.75), .02)
    c.ball((-.06, 0, -.02), (1.18, .4, .075), .02)  # terreno abrupto
    for i in range(14):
        a = 2.4 * i
        c.ball((.95 * math.cos(a) - .06, .3 * math.sin(a), .0), (.16, .1, .05 + .02 * (i % 3)), .03)
    tack = charger(c, True)
    seat(c)
    mounted_legs(c)
    c.cloth((-.1, 0, 1.98), (-.14, 0, 1.6), .17, .27, 1.05, 7, .015, .04)  # faldón de la pelliza
    for q in (-1, 1):
        edge = [(q * (.05 + .009 * i), 2.25 - .06 * i) for i in range(9)]
        edge = [(skin(c, y, z), y, z) for y, z in edge]
        for i, (x, y, z) in enumerate(edge):  # vuelta de piel
            c.ball((x + .012, y + .008 * (-1) ** i, z), (.036, .04, .04), .004)
        c.limb([(-.0, q * .1, 2.28), (-.1, q * .07, 2.33)], (.04, .045), .015)
        for z in (2.14, 1.99):  # bolsillos
            c.ball((skin(c, q * .14, z) + .004, q * .14, z), (.03, .036, .036), .002)
    for z in (2.2, 2.13, 2.06, 1.99, 1.92):  # alamares
        c.limb([(skin(c, y, z) + .01, y, z) for y in (-.045, 0, .045)], (.018, .022, .018), .002)
    c.limb([(-.08, -.2, 2.23), (-.2, -.36, 2.0), (-.0, -.32, 1.76)], (.088, .08, .055), .025)
    c.limb([(-.0, -.32, 1.76), (.08, -.3, 1.7)], (.045, .036), .012)
    c.limb([(-.08, .2, 2.23), (-.12, .33, 1.99), (.16, .1, 1.9)], (.088, .078, .05), .025)
    c.limb([(.16, .1, 1.9), (.22, .04, 1.9)], (.044, .036), .012)
    tack.append(([(-.1, .3, 1.76), (.12, .38, 1.36), (.3, .385, 1.03), (.42, .37, .74)], .022))  # sable al costado izquierdo
    c.limb([(-.06, 0, 2.27), (-.05, 0, 2.38)], (.062, .056), .02)
    ride(m, c, s, top + .06, .12, style="calvo", beard="bigote", crown=topee)
    harness(m, tack, s, top + .06)
    return m


def topee(c):
    """Salacot con turbante de gasa."""
    c.ball((0, .02, .115), (.112, .13, .105), .008)
    for r, z in ((.13, .075), (.127, .095), (.123, .115)):
        ring_ = [(r * math.cos(a) * .92, .02 + r * 1.06 * math.sin(a), z) for a in (2 * math.pi * i / 18 for i in range(19))]
        c.limb(ring_, (.013,) * 19, .003)
    rim = [(.15 * math.cos(a), .025 + .19 * math.sin(a), .058 - .03 * math.sin(a) ** 2) for a in (2 * math.pi * i / 22 for i in range(23))]
    c.limb(rim, (.017,) * 23, .012)
    inner_ = [(.125 * math.cos(a), .02 + .155 * math.sin(a), .064 - .02 * math.sin(a) ** 2) for a in (2 * math.pi * i / 22 for i in range(23))]
    c.limb(inner_, (.022,) * 23, .012)
    c.ball((0, .02, .222), (.022, .022, .016), .006)
    c.limb([(-.05, .17, .06), (0, .185, .05), (.05, .17, .06)], (.03, .03, .03), .02)


def wolseley():
    """Lord Wolseley de gala: bicornio con plumas, charreteras, banda y sable; el caballo, casi en posición de firmes."""
    m, s, top = parade("WOLSELEY"), 1.27, 3.0
    frustum(m, 2.44, .98, top, 2.36, .9, top + .1, BRONZE)
    c = Clay((-1.25, -.55, -.05), (1.3, .55, 2.95), .02)
    tack = charger(c, False)
    seat(c)
    mounted_legs(c)
    c.cloth((-.08, 0, 1.96), (-.12, 0, 1.66), .15, .23, 1.05, 6, .008, .04)
    for q in (-1, 1):
        c.ball((-.52, q * .2, 1.5), (.24, .11, .19), .015)  # sudadera
        c.ball((-.08, q * .215, 2.285), (.062, .055, .022), .008)
        for i in range(5):
            c.limb([(-.13 + .025 * i, q * .25, 2.28), (-.13 + .025 * i, q * .275, 2.21)], (.012, .008), .003)
        c.limb([(.0, q * .05, 2.285), (.01, q * .015, 2.27)], (.026, .026), .006)  # cuello
    c.limb([(-.06, -.19, 2.24), (-.12, -.32, 1.98), (.12, -.2, 1.86)], (.074, .064, .045), .025)
    c.limb([(.12, -.2, 1.86), (.2, -.14, 1.88)], (.042, .034), .01)
    c.limb([(-.06, .19, 2.24), (-.12, .3, 1.97), (.16, .08, 1.88)], (.074, .064, .044), .025)
    c.limb([(.16, .08, 1.88), (.22, .02, 1.89)], (.042, .034), .01)
    c.limb([(skin(c, y, z) + .008, y, z) for y, z in ((.13, 2.26), (.08, 2.18), (.02, 2.09), (-.05, 1.99), (-.11, 1.9))], (.036,) * 5, .002)  # banda
    for y, z, r in ((-.05, 2.2, .024), (-.1, 2.19, .024), (-.15, 2.17, .024), (-.1, 2.1, .042), (.1, 2.04, .042), (.05, 1.95, .042)):  # condecoraciones
        c.ball((skin(c, y, z), y, z), (.032, r, r), .001)
    for i in range(6):  # botones
        c.ball((skin(c, .0, 2.24 - .06 * i) + .006, .0, 2.24 - .06 * i), (.02, .02, .02), .001)
    tack.append(([(.0, .33, 1.84), (-.12, .35, 1.7), (-.36, .4, 1.28), (-.56, .4, .84)], .022))
    c.limb([(-.06, 0, 2.27), (-.05, 0, 2.38)], (.062, .056), .02)
    ride(m, c, s, top + .06, .12, style="calvo", beard="bigote", crown=cocked)
    harness(m, tack, s, top + .06)
    return m


# ---------------------------------------------------------------- palacio
def richard():
    """Ricardo I: el caballo piafa y el rey alza la espada."""
    m = Mesh()
    s, top = 1.42, 4.05
    m.box(-2.7, 2.7, -1.6, 1.6, 0, .25, GRANITE, "d")
    m.box(-2.45, 2.45, -1.35, 1.35, .25, .5, GRANITE, "d")
    plinth(m, 3.7, top, GRANITE, base=1.1, d=1.65, cap=.16)
    for q in (0, 1):
        side = Mesh()
        relief(side, 2.7, 1.2, -.85, 2.55, 5 + q)
        m.add(side, Matrix.Rotation(math.pi * q, 4, "Z"))
    frustum(m, 3.5, 1.25, top, 3.4, 1.15, top + .12, BRONZE)
    c = Clay((-1.35, -.62, -.05), (1.3, .6, 2.95), .031)
    c.limb([(-1.05, 0, -.02), (.62, 0, .05)], (.02, .02), 0)
    horse(c)
    c.limb([(-.86, 0, 1.6), (-1.08, 0, 1.45), (-1.15, .03, 1.0), (-1.1, .05, .45)], (.07, .11, .1, .04), .05)  # cola larga
    seat(c)
    for q in (-1, 1):
        c.limb([(-.1, q * .15, 1.72), (.22, q * .31, 1.5), (.27, q * .34, 1.12)], (.11, .08, .058), .03)
        c.limb([(.26, q * .34, 1.06), (.42, q * .35, 1.04)], (.05, .032), .02)
        for i in range(5):  # sobreveste sobre la grupa y el muslo
            t = i / 4
            c.limb([(-.12, q * .16, 1.98), (-.28 + .3 * t, q * .3, 1.62), (-.5 + .55 * t, q * .33, 1.2 + .05 * math.sin(5 * t))], (.05, .05, .03), .045)
    c.limb([(-.08 + .15 * math.cos(a), .2 * math.sin(a), 1.88) for a in (2 * math.pi * i / 12 for i in range(13))], (.024,) * 13, .008)
    c.limb([(-.08, -.2, 2.26), (-.02, -.4, 2.42), (.08, -.4, 2.72)], (.078, .064, .044), .025)  # brazo de la espada
    c.ball((.09, -.4, 2.79), (.045, .04, .05), .01)
    c.limb([(-.07, .21, 2.22), (-.05, .31, 1.95), (.2, .1, 1.87)], (.076, .064, .042), .025)
    c.limb([(-.06, 0, 2.28), (-.05, 0, 2.38)], (.085, .075), .03)
    ride(m, c, s, top + .12, beard="bigote", crown=helmet)
    rod(m, (.09, -.4, 2.62), (.09, -.4, 3.55), .02, s, top + .12)
    rod(m, (-.04, -.4, 2.86), (.22, -.4, 2.86), .02, s, top + .12)
    return m


def cromwell():
    m = Mesh()
    top = 4.0
    m.box(-2.0, 2.0, -2.2, 2.0, 0, .2, STONE, "d")
    m.box(-1.65, 1.65, -1.9, 1.65, .2, .42, STONE, "d")
    m.box(-1.0, 1.0, -1.85, -.75, .42, 1.25, STONE, "d")  # repisa del león
    frustum(m, 2.1, 2.1, .42, 1.9, 1.9, 1.25)
    frustum(m, 1.6, 1.6, 1.25, 1.36, 1.36, top - .32)
    ring = [(-.68, -.68), (.68, -.68), (.68, .68), (-.68, .68)]
    m.sweep([(0, top - .34), (.05, top - .3), (.17, top - .2), (.19, top - .1), (.19, top)], ring, STONE, closed=True)
    m.face([(-.87, -.87, top), (.87, -.87, top), (.87, .87, top), (-.87, .87, top)], STONE)
    face_ = Mesh()
    text(face_, "OLIVER CROMWELL", 0, 0, 0, .12, GRANITE, narrow=.85)
    tilt = math.atan2(.12, top - .32 - 1.25)
    m.add(face_, Matrix.Translation((0, -.745, 2.6)) @ Matrix.Rotation(-tilt, 4, "X"))
    lion(m, 1.25)
    c = Clay(LOW, HIGH, VOXEL)
    boots(c, [((s * .09, 0, .93), (s * .115, -.02 - s * .04, .52), (s * .12, .02 - s * .05, .1), (s * .15, -.16 - s * .05, .04)) for s in (-1, 1)], .02)
    for s in (-1, 1):  # vueltas de las botas
        c.cloth((s * .115, -.02 - s * .04, .63), (s * .118, -.02 - s * .04, .45), .125, .1, 1, 5, .006, .01)
    trunk(c)
    c.cloth((0, 0, 1.14), (0, .01, .66), .175, .27, .78, 8, .014, .025)  # coleto
    c.limb([(.2, -.02, 1.46), (.0, -.165, 1.25), (-.2, -.06, 1.02)], (.026, .026, .026), .008)
    c.limb([(-.09, -.09, 1.52), (0, -.14, 1.47), (.09, -.09, 1.52)], (.035, .04, .035), .015)  # valona
    arm(c, -1, (-.35, .02, 1.2), (-.33, -.2, 1.02), .01)
    arm(c, 1, (.34, .04, 1.18), (.22, -.17, 1.12), .004)
    c.box((.15, -.22, 1.22), (.085, .032, .115), .008, .012)  # biblia
    cast(m, c, 1.6, top, turn=-.1, style="melena", beard="bigote")
    rod(m, (-.33, -.25, 1.1), (-.37, -.34, .02), .013, 1.6, top)  # espada apoyada
    rod(m, (-.43, -.255, .97), (-.23, -.265, .97), .013, 1.6, top)
    return m


def lion(m, z):
    """León echado al pie del pedestal, mirando al frente."""
    c = Clay((-.95, -.45, -.02), (.95, .4, .85), .029)
    c.limb([(-.75, .1, .02), (.7, .05, .02)], (.05, .05), 0)
    c.limb([(-.6, .08, .24), (-.1, .08, .28), (.35, .02, .34)], (.22, .2, .23), .08)
    c.ball((.5, .0, .5), (.21, .2, .24), .06)
    for i in range(15):  # melena
        a = 2.4 * i
        c.limb([(.53 + .15 * math.cos(a), -.05 - .03 * (i % 3), .53 + .17 * math.sin(a)), (.52 + .25 * math.cos(a), .08 - .05 * (i % 3), .48 + .27 * math.sin(a))], (.06, .03), .02)
    c.ball((.56, -.14, .55), (.12, .13, .13), .04)
    c.limb([(.57, -.2, .52), (.58, -.29, .48)], (.075, .05), .03)
    for q in (-1, 1):
        c.limb([(.45 + q * .13, -.02, .2), (.5 + q * .13, -.36, .07)], (.1, .065), .04)
        c.ball((.52 + q * .1, -.05, .72), (.035, .02, .04), .015)
    c.ball((-.55, -.08, .2), (.2, .16, .19), .06)
    c.limb([(-.5, -.2, .09), (-.2, -.24, .06)], (.075, .055), .04)
    c.limb([(-.76, .1, .16), (-.86, -.1, .07), (-.6, -.28, .05)], (.035, .03, .045), .02)
    c.rough(.006, 3)
    c.into(m, BRONZE, 1, (0, -1.38, z), .4)


# ---------------------------------------------------------------- puente
def boudica():
    """Carro con dos caballos encabritados; la reina, de pie, y sus dos hijas, vestidas. Va hacia +X."""
    m = Mesh()
    s, top = 1.3, 2.95
    m.box(-3.2, 3.2, -2.55, 2.55, 0, .3, GRANITE, "d")
    ring = [(-2.75, -2.1), (2.75, -2.1), (2.75, 2.1), (-2.75, 2.1)]
    m.sweep([(.2, .3), (.2, .55), (.08, .72), (0, .8), (0, top - .5), (.05, top - .45), (.2, top - .3), (.22, top - .15), (.12, top)], ring, GRANITE, closed=True)
    m.face([(-2.87, -2.22, top), (2.87, -2.22, top), (2.87, 2.22, top), (-2.87, 2.22, top)], GRANITE)
    front = Mesh()
    for words, z, h in (("BOADICEA", 2.05, .2), ("QUEEN OF THE ICENI", 1.75, .13), ("WHO DIED AD", 1.5, .1)):
        text(front, words, 0, -2.75, z, h, GOLD)
    m.add(front, Matrix.Rotation(math.pi / 2, 4, "Z"))
    side = Mesh()
    text(side, "REGIONS CAESAR NEVER KNEW", 0, -2.1, 1.85, .16, GOLD, narrow=.9)
    text(side, "THY POSTERITY SHALL SWAY", 0, -2.1, 1.5, .16, GOLD, narrow=.9)
    around(m, side)
    c = Clay((-2.15, -1.2, -.04), (2.75, 1.2, 3.3), .037)
    c.box((-.1, 0, -.01), (1.95, .95, .04), 0, .02)
    c.limb([(-.2, 0, -.02), (.7, 0, .03), (1.5, 0, -.02)], (.08, .12, .08), .12)  # terreno bajo los caballos
    for y, up, turn in ((-.42, .62, -.1), (.42, .5, .1)):
        rearing(c, (.62, y, 1.12), up, turn)
    # carro: caja curva, lanza y yugo
    c.box((-1.05, 0, .66), (.52, .55, .045), .01, .02)
    for i in range(13):
        a = -math.pi * .62 + math.pi * 1.24 * i / 12
        x, y = -1.02 + .52 * math.cos(a), .56 * math.sin(a)
        c.limb([(x, y, .66), (x + .02, y * 1.03, 1.12 + .1 * math.cos(a))], (.05, .042), .05)
    c.limb([(-.5, 0, .64), (.3, 0, .86), (1.0, 0, 1.42)], (.05, .045, .04), .01)
    c.limb([(1.0, -.5, 1.62), (1.0, 0, 1.5), (1.0, .5, 1.62)], (.035, .04, .035), .01)
    for q in (-1, 1):
        c.limb([(-1.05, q * .5, .62), (-1.05, q * .98, .62)], (.05, .045), .01)
        c.limb([(-1.05, q * .8, .62), (-1.05, q * 1.0, .62)], (.1, .075), .01)
    # la reina: túnica, manto, lanza en la derecha y la izquierda alzada
    with c.seen((-1.02, 0, .7), math.pi / 2):
        c.cloth((0, 0, 1.2), (0, .05, .0), .15, .3, .8, 12, .028, .05)
        c.ball((0, 0, 1.32), (.175, .125, .19), .05)
        c.limb([(-.16, .01, 1.46), (0, .015, 1.5), (.16, .01, 1.46)], (.06, .075, .06), .04)
        c.limb([(.13, -.06, 1.5), (0, -.14, 1.3), (-.14, -.1, 1.1)], (.03, .035, .03), .02)
        for q in (-1, 1):  # manto al viento
            c.limb([(q * .15, .07, 1.47), (q * .3, .26, 1.1), (q * .36, .5, .75), (q * .3, .62, .5)], (.05, .07, .07, .04), .07)
        c.limb([(0, .1, 1.45), (0, .33, 1.05), (0, .58, .62)], (.07, .1, .06), .1)
        c.limb([(-.18, 0, 1.46), (-.38, -.08, 1.55), (-.47, -.14, 1.8)], (.058, .045, .032), .02)
        c.ball((-.48, -.15, 1.85), (.035, .035, .045), .015)
        c.limb([(.18, 0, 1.46), (.37, -.12, 1.58), (.46, -.22, 1.84)], (.058, .045, .032), .02)
        c.limb([(.46, -.22, 1.86), (.47, -.25, 1.98)], (.034, .016), .015)
        c.limb([(0, .02, 1.5), (0, 0, 1.62)], (.055, .05), .02)
    for q in (-1, 1):  # las hijas, agachadas a los lados
        with c.seen((-1.32, q * .36, .7), math.pi / 2 + q * .5):
            c.cloth((0, .02, .5), (0, .02, -.02), .16, .25, .95, 9, .02, .05)
            c.limb([(q * .06, -.05, .3), (q * .08, -.26, .38), (q * .08, -.24, .04)], (.1, .085, .06), .04)
            c.limb([(0, .03, .4), (0, -.05, .72)], (.13, .12), .05)
            c.limb([(-.13, -.05, .8), (.13, -.05, .8)], (.055, .055), .04)
            c.limb([(q * .15, -.05, .8), (q * .28, -.2, .66), (q * .2, -.36, .72)], (.05, .04, .03), .02)
            c.limb([(-q * .15, -.05, .8), (-q * .26, -.02, .6), (-q * .16, -.2, .5)], (.05, .04, .03), .02)
            c.limb([(0, -.05, .8), (0, -.06, .92)], (.05, .048), .02)
    c.rough(.004)
    c.into(m, BRONZE, s, (0, 0, top), .5)
    queen = Matrix.Translation((-1.02 * s, 0, top + .7 * s)) @ Matrix.Rotation(math.pi / 2, 4, "Z")
    part = Mesh()
    head(part, (0, -.02 * s, 1.7 * s), s, 0, "melena", crown=diadem)
    rod(part, (-.44, -.08, .5), (-.49, -.16, 2.5), .014, s, 0, .3)
    m.add(part, queen)
    for q in (-1, 1):
        part = Mesh()
        head(part, (0, -.07 * s, 1.0 * s), s * .92, q * .3, "melena")
        m.add(part, Matrix.Translation((-1.32 * s, q * .36 * s, top + .7 * s)) @ Matrix.Rotation(math.pi / 2 + q * .5, 4, "Z"))
    for q in (-1, 1):  # ruedas y guadañas
        y, r = q * .86 * s, .62 * s
        x, z = -1.05 * s, top + .62 * s
        m.tube([(x + r * math.cos(a), y, z + r * math.sin(a)) for a in (2 * math.pi * i / 28 for i in range(29))], .075, BRONZE, 6)
        for i in range(6):
            a = math.pi * i / 6 + .2
            m.tube([(x - r * math.cos(a), y, z - r * math.sin(a)), (x + r * math.cos(a), y, z + r * math.sin(a))], .035, BRONZE, 5)
        tip = [(x + .05, q * s, z), (x + .12, q * (s + .3), z - .02), (x + .3, q * (s + .62), z - .06), (x + .55, q * (s + .78), z - .1)]
        for a, b, wa, wb in zip(tip, tip[1:], (.07, .06, .045), (.06, .045, .004)):
            for up in (1, -1):
                quad = [(a[0], a[1], a[2] - wa), (b[0], b[1], b[2] - wb), (b[0], b[1], b[2] + wb), (a[0], a[1], a[2] + wa)]
                m.face([(x_, y_, z_ + up * .001) for x_, y_, z_ in (quad if up == 1 else quad[::-1])], BRONZE)
    return m


def diadem(c):
    c.limb([(.095 * math.cos(a), .03 + .115 * math.sin(a), .085) for a in (2 * math.pi * i / 14 for i in range(15))], (.01,) * 15, .003)
    c.ball((0, -.09, .11), (.014, .01, .03), .005)


def rearing(c, hip, up, turn):
    """Caballo encabritado sobre las patas traseras; `hip` es la grupa."""
    with c.seen(hip, turn, up):
        c.ball((.1, 0, .22), (.33, .27, .31), .08)
        c.ball((.62, 0, .24), (.58, .255, .29), .1)
        c.ball((1.06, 0, .26), (.27, .235, .33), .1)
        c.limb([(1.06, 0, .42), (1.25, 0, .82), (1.3, 0, 1.13)], (.26, .19, .125), .08)
        for i in range(5):  # crin revuelta
            t = i / 4
            c.limb([(1.02 + .22 * t, 0, .6 + .62 * t), (.86 + .22 * t, .05 * (-1) ** i, .72 + .6 * t)], (.06, .025), .04)
        c.limb([(1.28, 0, 1.2), (1.48, 0, 1.0), (1.56, 0, .8)], (.115, .088, .062), .04)
        c.ball((1.58, 0, .77), (.062, .066, .058), .02)
        for q in (-1, 1):
            c.limb([(1.27, q * .06, 1.27), (1.27, q * .08, 1.4)], (.036, .008), .02)
            knee = 1.52 + .05 * q
            c.limb([(1.1, q * .16, .2), (1.34, q * .17, .02), (knee, q * .17, .1 + .06 * q)], (.17, .11, .072), .05)
            c.limb([(knee, q * .17, .1 + .06 * q), (knee + .04, q * .17, -.24)], (.068, .043), .03)
            c.limb([(knee + .04, q * .17, -.24), (knee - .1, q * .17, -.36)], (.046, .056), .02)
            c.ball((knee - .13, q * .17, -.38), (.07, .06, .05), .02)
    ca, sa = math.cos(turn), math.sin(turn)
    at = lambda x, y, z: (hip[0] + x * ca - y * sa, hip[1] + x * sa + y * ca, z)  # noqa: E731
    for q in (-1, 1):
        d = .1 * q
        c.limb([at(.05, q * .15, hip[2] + .15), at(.18 + d, q * .17, hip[2] - .28), at(-.16 + d, q * .17, .52), at(-.02 + d, q * .17, .13)], (.24, .15, .068, .048), .05)
        c.ball(at(.05 + d, q * .17, .07), (.085, .07, .05), .02)
    c.limb([at(-.12, 0, hip[2] + .2), at(-.36, 0, hip[2] + .12), at(-.45, 0, hip[2] - .3)], (.07, .1, .03), .05)


# ---------------------------------------------------------------- hospital
def clayton():
    m = Mesh()
    top = 1.95
    plinth(m, 1.15, top, MARBLE, ((.35, .18),), .3)
    text(m, "ROBERT CLAYTON", 0, -.575, 1.2, .08, GRANITE)
    c = Clay(LOW, HIGH, VOXEL)
    trousers(c, .1, .07)
    trunk(c)
    c.cloth((0, .01, 1.14), (0, .02, .55), .172, .25, .78, 9, .014, .025)
    robe(c, .05, .08, False)
    arm(c, -1, (-.34, -.02, 1.2), (-.26, -.27, 1.12), .015)
    c.limb([(-.27, -.33, 1.03), (-.27, -.31, 1.25)], (.026, .026), .006)  # rollo
    arm(c, 1, (.35, .05, 1.2), (.24, -.12, 1.02), .015)
    c.limb([(-.02, -.13, 1.52), (0, -.17, 1.4), (.02, -.16, 1.3)], (.03, .035, .02), .012)  # corbatín
    cast(m, c, 1.15, top, MARBLE, turn=.1, style="peluca")
    return m


# ---------------------------------------------------------------- Parliament Square
def statesman(m, top, scale, name, c, w, **more):
    text(m, name, 0, -w / 2, top * .58, .145, GOLD, narrow=.85)
    cast(m, c, scale, top, **more)
    return m


def canning():
    """Toga a la antigua y rollo en la mano."""
    m = Mesh()
    plinth(m, 1.9, 4.4, GRANITE, ((.6, .2), (.3, .2)), .55)
    c = Clay(LOW, HIGH, VOXEL)
    trousers(c, .1, .08)
    trunk(c)
    c.cloth((0, .02, 1.42), (0, .06, .1), .19, .3, .8, 13, .028, .05, .4)
    for i in range(5):  # pliegues en bandolera
        t = i / 4
        c.limb([(.2 - .05 * t, -.02, 1.5 - .06 * t), (.02 - .02 * t, -.17 - .02 * t, 1.3 - .13 * t), (-.24, -.08, 1.08 - .17 * t)], (.028, .034, .026), .018)
    c.limb([(.24, -.04, 1.42), (.3, -.12, 1.0), (.29, -.1, .45)], (.055, .06, .035), .05)
    arm(c, -1, (-.34, .0, 1.2), (-.33, -.2, 1.0), 0)
    c.limb([(-.33, -.25, .88), (-.33, -.24, 1.1)], (.024, .024), .005)
    arm(c, 1, (.33, -.02, 1.2), (.16, -.2, 1.22), .015)
    return statesman(m, 4.4, 1.9, "GEORGE CANNING", c, 1.9, turn=.15, style="calvo")


def lincoln():
    """De pie ante el sillón, cabeza baja y mano en la solapa."""
    m = Mesh()
    top = 1.75
    plinth(m, 2.5, top, GRANITE, ((.5, .16),), .3, 2.9)
    text(m, "ABRAHAM LINCOLN", 0, -1.45, .95, .16, GOLD)
    s = 1.72
    c = Clay((-.62, -.55, -.02), (.62, .95, 2.08), .0215)
    trousers(c, .1, .1)
    frock(c, .5)
    arm(c, -1, (-.33, .08, 1.18), (-.16, .2, 1.0), .004)
    arm(c, 1, (.33, -.02, 1.18), (.1, -.2, 1.3), .004)
    c.box((0, .55, .46), (.36, .27, .05), .01, .02)  # sillón
    c.box((0, .82, .78), (.36, .045, .62), .01, .03)
    for q in (-1, 1):
        for y in (.33, .8):
            c.limb([(q * .31, y, .02), (q * .31, y, .46)], (.05, .042), .01)
        c.limb([(q * .34, .8, .78), (q * .34, .34, .76), (q * .34, .32, .48)], (.045, .055, .035), .015)
    cast(m, c, s, top, beard="menton", bend=(0, -.03), nod=-.28)
    return m


def derby():
    """Toga de canciller de Oxford; relieves de bronce en las cuatro caras del pedestal."""
    m = Mesh()
    top = 3.1
    plinth(m, 1.8, top, GRANITE, ((.6, .2), (.3, .2)), .42)
    for i in range(4):
        side = Mesh()
        relief(side, 1.25, .72, -.92, 1.42, i, False)
        if not i:
            text(side, "DERBY", 0, -.9, 2.25, .17, GOLD)
        m.add(side, Matrix.Rotation(math.pi / 2 * i, 4, "Z"))
    c = Clay(LOW, HIGH, VOXEL)
    trousers(c, .1, .06)
    frock(c, .62)
    robe(c, .06, .06, False)
    arm(c, -1, (-.36, -.02, 1.22), (-.28, -.28, 1.2), .03)
    arm(c, 1, (.35, .04, 1.2), (.3, -.16, 1.0), .03)
    c.limb([(.3, -.2, .88), (.3, -.18, 1.08)], (.022, .022), .005)
    cast(m, c, 1.62, top, turn=-.12, beard="patillas")
    return m


def disraeli():
    m = Mesh()
    plinth(m, 1.6, 3.0, RED, ((.7, .2), (.35, .2)), .42)
    c = Clay(LOW, HIGH, VOXEL)
    trousers(c, .09, .05)
    frock(c, .7)
    robe(c)
    arm(c, -1, (-.33, .02, 1.19), (-.3, -.16, 1.0), .012)
    arm(c, 1, (.33, .0, 1.19), (.17, -.22, 1.08), .012)
    c.limb([(.15 * math.cos(a), -.045 - .125 * math.sin(a), 1.44 - .09 * math.sin(a)) for a in (math.pi * i / 8 for i in range(9))], (.013,) * 9, .006)
    return statesman(m, 3.0, 1.52, "BEACONSFIELD", c, 1.6, beard="perilla", nod=-.1)


def palmerston():
    """Levita y abrigo al brazo."""
    m = Mesh()
    plinth(m, 1.6, 3.0, GRANITE, ((.6, .2), (.3, .2)), .42)
    c = Clay(LOW, HIGH, VOXEL)
    trousers(c, .1, .09)
    frock(c, .58)
    arm(c, -1, (-.34, .03, 1.2), (-.34, -.12, .95))
    rod(m, (-.345, -.16, 1.0), (-.37, -.27, .01), .012, 1.55, 3.0)  # bastón
    arm(c, 1, (.34, .03, 1.18), (.2, -.2, 1.12), .01)
    c.cloth((.3, -.05, 1.2), (.31, -.05, .62), .07, .11, 1.3, 5, .016, .03)
    return statesman(m, 3.0, 1.55, "PALMERSTON", c, 1.6, turn=.18, beard="patillas")


def peel():
    m = Mesh()
    plinth(m, 1.6, 3.0, RED, ((.6, .2), (.3, .2)), .42)
    c = Clay(LOW, HIGH, VOXEL)
    trousers(c, .1, -.08)
    frock(c, .56)
    arm(c, -1, (-.35, .06, 1.2), (-.19, -.09, 1.05))
    arm(c, 1, (.33, .02, 1.18), (.33, -.12, .95))
    c.limb([(.33, -.17, .83), (.33, -.15, 1.02)], (.022, .022), .005)
    return statesman(m, 3.0, 1.55, "PEEL", c, 1.6, turn=-.15)


# ---------------------------------------------------------------- con derechos de autor: figura neutra
def neutral(name, top, scale, w, mat=GRANITE):
    m = Mesh()
    plinth(m, w, top, mat, ((.4, .16),), .3)
    text(m, name, 0, -w / 2, top * .55, .16, GOLD)
    return m, scale


def civilian(skirt=False):
    c = Clay((-.5, -.4, -.02), (.5, .36, 2.08), .0205)
    if skirt:
        trunk(c)
        c.cloth((0, 0, 1.12), (0, .03, .03), .16, .33, .9, 10, .016, .04)
    else:
        trousers(c, .09, .0)
        frock(c, .6)
    for s in (-1, 1):
        arm(c, s, (s * .28, .02, 1.19), (s * .27, -.05, .95))
    return c


def smuts():
    m, scale = neutral("SMUTS", 2.2, 1.5, 1.4)
    soldier().into(m, BRONZE, scale, (0, 0, 2.2), .5)
    return m


def churchill():
    m, scale = neutral("CHURCHILL", 2.4, 1.9, 2.0)
    cast(m, civilian(), scale, 2.4)
    return m


def lloyd_george():
    """Bloque de pizarra que se ensancha hacia arriba."""
    m = Mesh()
    a, b, z = .62, .72, 2.2
    low, high = ([(-q, -q), (q, -q), (q, q), (-q, q)] for q in (a, b))
    for i in range(4):
        j = (i + 1) % 4
        m.face([(*low[i], 0), (*low[j], 0), (*high[j], z), (*high[i], z)], "basalto")
    m.face([(*q, z) for q in high], "basalto")
    for line, h in (("DAVID", 1.92), ("LLOYD GEORGE", 1.74)):
        text(m, line, 0, -.715, h, .12, GOLD, narrow=.85)
    cast(m, civilian(), 1.31, z)
    return m


def slab(name, w, z, step):
    """Pedestal bajo de caliza sobre una grada ancha."""
    m = Mesh()
    m.box(-w / 2 - step, w / 2 + step, -w / 2 - step, w / 2 + step, 0, .22, STONE, "d")
    m.box(-w / 2, w / 2, -w / 2, w / 2, .22, z, STONE, "d")
    text(m, name, 0, -w / 2 - .005, z - .28, .15, "negro", narrow=.72)
    return m


def gandhi():
    m = slab("MAHATMA GANDHI", 1.8, .72, .5)
    m.box(-.62, .62, -.62, .62, .72, .82, BRONZE, "d")
    cast(m, civilian(), 1.46, .82)
    return m


def mandela():
    m = slab("NELSON MANDELA", 2.4, 1.15, .12)
    m.lathe([(.85, 1.15), (.85, 1.2), (.002, 1.2)], (0, 0), BRONZE, 24)
    cast(m, civilian(), 1.46, 1.2)
    return m


def updo(c):
    """Pelo recogido en un moño bajo."""
    c.ball((0, .035, .06), (.102, .112, .085), .015)
    for q in (-1, 1):
        c.limb([(q * .015, -.078, .108), (q * .078, -.03, .06), (q * .09, .045, -.03), (q * .03, .11, -.06)], (.018, .028, .03, .03), .012)
    c.ball((0, .135, -.045), (.055, .045, .05), .015)


def fawcett():
    m, scale = neutral("", 1.5, 1.35, 1.7)
    text(m, "MILLICENT FAWCETT", 0, -.85, .78, .12, GOLD, narrow=.7)
    cast(m, civilian(True), scale, 1.5, crown=updo)
    return m


def seacole():
    m, scale = neutral("MARY SEACOLE", .7, 1.6, 1.7)
    cast(m, civilian(True), scale, .7)
    return m
