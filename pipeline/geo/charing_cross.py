"""Planta de la estación de Charing Cross y suelo de su entorno, en el marco de `pipeline/blender/city/embankment_place.py`.

`u` corre a lo ancho, de Hungerford Lane (0) a Villiers Street (69,8); `v`, a lo largo, del Strand (0) al río (183).
"""
import shapely

ORIGIN, U, V = (190.2, 1461.5), (.639, .7692), (.7692, -.639)
WIDTH = 69.8
CROSS, CROSS_RADIUS = (34.1, -18.7), 2.6  # Eleanor Cross, según LiDAR
# suelo nuevo: el Strand hasta pasado Villiers Street, la explanada de la estación, Villiers Street, Craven Street y Embankment Place
REACH = shapely.Polygon([(100, 1420), (100, 1512), (168, 1530), (262, 1612), (300, 1575), (318, 1538), (345, 1500), (385, 1440), (400, 1420), (388, 1400), (350, 1330), (262, 1290), (190, 1400)])
# las tres calles que rodean el bloque de Nash
REACH = REACH.union(shapely.Polygon([(129, 1490), (129, 1574), (143, 1576), (140, 1622), (215, 1628), (285, 1630), (306, 1600), (285, 1550), (200, 1480)]))
CODE = "f9a9f980"
# vecinos con modelo propio: código de Overture, origen y un punto hacia el que crece su eje X
PLAYHOUSE, ARIA, UNDERGROUND, NASH = "6c1344d6", "22af4cfb", "c71d401f", "4644514a"
NEIGHBOURS = {"playhouse": ((300.1, 1346.6), (319.9, 1330.5)), "west-strand": ((215, 1570), (225, 1570)), "embankment-station": ((411.9, 1353.5), (420.514, 1371.55))}


def at(u, v):
    return ORIGIN[0] + U[0] * u + V[0] * v, ORIGIN[1] + U[1] * u + V[1] * v


def footprint():
    """Rectángulo de la estación con sus pórticos."""
    return shapely.Polygon([at(-1, -2.5), at(WIDTH + 1, -2.5), at(WIDTH + 1, 183), at(-1, 183)])


def solids():
    """Pies del pedestal de Eleanor Cross; el edificio entra entero con su planta de Overture."""
    return [shapely.Point(at(*CROSS)).buffer(CROSS_RADIUS, 2)]
