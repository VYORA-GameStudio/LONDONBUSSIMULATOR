"""Planta del puente de Hungerford y de las pasarelas Golden Jubilee, en el marco de `pipeline/blender/city/hungerford.py`.

`s` corre a lo largo de la vía desde la torre norte de Brunel hacia Lambeth y `o` a lo ancho, hacia aguas abajo.
"""
import shapely

ORIGIN, AXIS = (448.0, 1326.0), (187 / 206.247, -87 / 206.247)
DECK, HALF, UP, DOWN = 12.0, 2.35, -42.3, 7.8
FLIGHTS = 9  # partes iguales de cada escalera; la quinta es el rellano
# arranque y llegada, semiancho y cota del pie: los mismos números que el modelo
STAIRS = [((-62.4, -43.0), (-41.0, -41.4), 1.7, 5.6), ((-36.9, 23.7), (-37.2, 10.2), 1.9, 4.75), ((282.4, -60.5), (282.4, -44.7), 1.8, 5.55), ((281.4, 26.0), (281.4, 10.2), 1.8, 5.2)]
# suelo nuevo: el Embankment con la boca de Northumberland Avenue, el río bajo el puente y la orilla de Lambeth
REACH = shapely.Polygon([(330, 1280), (346, 1334), (330, 1345), (355, 1400), (388, 1432), (520, 1432), (800, 1310), (800, 1100), (460, 1100)])

WALK = [(394.6, 1281.6), (400.2, 1301.2)]  # paso real de la boca de Northumberland Avenue


def at(s, o):
    return ORIGIN[0] + AXIS[0] * s - AXIS[1] * o, ORIGIN[1] + AXIS[1] * s + AXIS[0] * o


def plan(s0, s1, o0, o1):
    return shapely.Polygon([at(s0, o0), at(s1, o0), at(s1, o1), at(s0, o1)])


def disc(s, o, r):
    return shapely.Point(at(s, o)).buffer(r, 3)


def decks():
    """[(planta, eje, cotas)]: las dos pasarelas con sus rellanos y las cuatro escaleras, que solapan un poco con ellos."""
    out = [(shapely.LineString([at(a, o), at(b, o)]).buffer(HALF, cap_style="flat"), [at(a, o), at(b, o)], [DECK]) for a, b, o in ((-41.2, 284.3, UP), (-39.2, 283.3, DOWN))]
    for a, b, half, foot in STAIRS:
        rise = [round(foot + (DECK - foot) * (min(k, 4) + max(0, k - 5)) / (FLIGHTS - 1), 3) for k in range(FLIGHTS + 1)]
        a, b = at(*a), at(*b)
        run = shapely.LineString([a, b]).length
        ux, uy = (b[0] - a[0]) / run, (b[1] - a[1]) / run
        longer = shapely.LineString([(a[0] - .3 * ux, a[1] - .3 * uy), (b[0] + .3 * ux, b[1] + .3 * uy)])
        out.append((longer.buffer(half, cap_style="flat"), [a, b], rise))
    return out


def solids():
    """Lo que corta el paso a pie: pilares, soportes de la vía, zócalos de los mástiles en A y viaducto de Lambeth."""
    out = [plan(-6.7, 6.7, -39.3, 5.1), plan(307.4, 414, -32.7, -2.0), plan(-104, -101.4, -35.2, 17.2)]
    for s, south, north in ((-35, -33.23, 5.17), (-69, -34.13, 11.25)):
        out += [disc(s, south + 1.4 + (north - south - 2.8) * i / 4, 1.3) for i in range(5)]
    out += [disc(-10, o + side * 5, 1.3) for o in (UP, DOWN) for side in (-1, 1)]
    return out
