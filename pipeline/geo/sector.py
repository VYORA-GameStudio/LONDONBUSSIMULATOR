"""Genera el sector «parliament-street» a partir de Overture, LiDAR, alturas y ajustes revisables.

Uso: python sector.py. Necesita antes fetch_lidar.py, y fetch_overture.py y building_heights.py con --zona westminster.
Salida: assets-src/sectors/parliament-street.json, en coordenadas de escena (X este, Z sur, Y metros ODN).
"""
import json
import pathlib

import numpy as np
import pyarrow.parquet as pq
import shapely
from pyproj import Transformer
from rasterio.features import geometry_mask
from rasterio.transform import from_origin

import around
import charing_cross
import hungerford
import trafalgar_square as square
from building_heights import raster
from common import RAW, ROOT

HERE = pathlib.Path(__file__).resolve().parent
OUT = ROOT / "assets-src" / "sectors" / "parliament-street.json"
FORMAT, CELL = 1, 10
AREA, EAST_EDGE = (-170, 340, 720, 1151), 800  # zona con suelo: de St James's Park a la orilla de Lambeth
FAR = (-360, 190, 860, 1480)  # edificios que se ven más allá
NORTH = (-240, 1380, 330, 1660)  # y los de alrededor de Trafalgar Square
STRAND = (330, 1480, 760, 1760)  # y los que cierran el Embankment al otro lado del puente de Hungerford
PARK, WEST, MARGIN = "St. James's Park", -985, 45  # el parque se suma entero al suelo, con sus dos avenidas; se camina hasta WEST, junto al palacio
GROUND = (-1130, 340, EAST_EDGE, 1641)  # rejilla del terreno
NORTHERN = shapely.Polygon([(-200, 1140), (150, 1140), (132, 1200), (112, 1262), (98, 1300), (80, 1320), (80, 1370), (-95, 1370), (-95, 1300), (-200, 1300)]).union(square.place(square.REACH)).union(shapely.Polygon([(100, 1340), (160, 1312), (262, 1290), (262, 1402), (190, 1452), (120, 1478), (100, 1420)])).union(shapely.Polygon([(98, 1190), (210, 1190), (282, 1225), (282, 1262), (262, 1300), (160, 1312), (98, 1342)])).union(shapely.Polygon([(255, 1212), (302, 1232), (338, 1256), (352, 1298), (346, 1334), (262, 1362), (255, 1300)]))  # The Mall con Admiralty Arch, Whitehall hasta el Ripley Building, Northumberland Avenue y Whitehall Place con Great Scotland Yard, hasta rodear el Corinthia
NORTHERN = NORTHERN.union(shapely.Polygon([(276, 1140), (470, 1140), (478, 1285), (350, 1300), (330, 1285), (276, 1240)]))  # Whitehall Gardens y Victoria Embankment, frente al National Liberal Club
NORTHERN = NORTHERN.union(hungerford.REACH).union(charing_cross.REACH)
E0, N0, DN = 530_000, 180_000, 179_000
PHASES = {"lateral": "side", "peatones": "walk", "peatones-lateral": "walk-side", "peatones-todo": "walk-all"}  # fases del cruce de Horse Guards Avenue
LANE = 3.1  # Whitehall se estrecha a 18,5 m al norte: seis carriles de 3,1 m


# Palacio de Buckingham. Ejes: U a lo largo del frente este, de sur a norte; V hacia The Mall, según la planta de Overture
MEMORIAL, FRONT = (-842.5, 739.4), (-893.0, 639.4)
AXIS_U, AXIS_V = (-.5727, .8198), (.8198, .5727)
# explanada tras la verja: quiebros reales de Overture (valla eda51220), cerrada contra el palacio
FORECOURT = [(-889.7, 596.2), (-859.8, 616.2), (-862.6, 620.3), (-858.9, 623.8), (-856.4, 628.3), (-855.3, 631.2), (-854.4, 638.8), (-856.2, 643.5), (-851.7, 646.3), (-890.4, 703.2), (-934.1, 764.7),
             (-939, 761.2), (-942.6, 763.2), (-947.2, 764.6), (-954.6, 764.7), (-958.5, 763.8), (-961.1, 762.7), (-964.5, 760.3), (-967.8, 765.1), (-995.1, 746.9), (-972.8, 715.1), (-911.1, 626.8)]
PALACE = "2f30b3f5"
# Victoria Memorial, en metros desde su centro hacia The Mall (+) y hacia el palacio (-), medido en el LiDAR: la escalinata del palacio
# arranca casi cinco metros más afuera. Cada tramo sube 0,6 m a un rellano y 1,2 m a la plataforma
PLATFORM, STEPS = 7.6, [5.85, 6.15, 6.4, 6.4, 6.4, 6.4, 6.7, 7, 7.3, 7.6]
MALL_STAIR, PALACE_STAIR = (23.9, 14.9), (-28.6, -19.6)


def beside(centre, u, v):
    """Punto a `u` metros hacia el norte del frente y `v` hacia The Mall."""
    return centre[0] + AXIS_U[0] * u + AXIS_V[0] * v, centre[1] + AXIS_U[1] * u + AXIS_V[1] * v


def scene(points):
    """De los ajustes (este-530000, norte-179000) a la escena."""
    return [[round(x, 2), round(N0 - DN - y, 2)] for x, y in points]


def layer(name, box):
    to_bng = Transformer.from_crs(4326, 27700, always_xy=True)
    for row in pq.read_table(RAW / "overture" / "westminster" / f"{name}.parquet").to_pylist():
        shape = shapely.transform(shapely.from_wkb(row["geometry"]), lambda a: np.column_stack(to_bng.transform(a[:, 0], a[:, 1])))
        shape = shapely.transform(shape, lambda a: a - (E0, DN))
        if shape.intersects(box):
            yield row, shape


def fill(z, polygon, corner, value):
    """Cambia las celdas de 1 m cubiertas por un polígono."""
    if polygon.is_empty:
        return
    mask = geometry_mask([polygon], z.shape, from_origin(corner[0], corner[1], 1, 1), invert=True)
    z[mask] = value[mask] if isinstance(value, np.ndarray) else value


def ground(box, wet):
    """Terreno LiDAR suavizado (sigma 8 m) en malla de 10 m: rasante sin coches ni ruido.

    El agua no cuenta y en el puente manda la superficie, porque el modelo de terreno lo elimina.
    """
    x0, y0, x1, y1 = box
    pad = 40
    z, _ = raster("lidar_composite_dtm", (E0 + x0 - pad, DN + y0 - pad, E0 + x1 + pad, DN + y1 + pad))
    z = np.where(np.isfinite(z) & (z > -5), z, np.nan)
    corner, window = (x0 - pad, y1 + pad), (E0 + x0 - pad, DN + y0 - pad, E0 + x1 + pad, DN + y1 + pad)
    surface, _ = raster("lidar_composite_last_return_dsm", window)
    deck = around.bridge_deck(9)
    fill(z, wet, corner, np.nan)
    fill(z, square.place(square.COURT.buffer(2)), corner, np.nan)  # el recinto hundido no debe rebajar las calles de alrededor
    fill(z, charing_cross.footprint(), corner, np.nan)  # bajo la estación el modelo de terreno no es calle
    fill(z, shapely.Point(MEMORIAL).buffer(28.5), corner, 5.7)  # la plataforma del monumento no debe levantar la calzada de alrededor
    centre = [np.nanmedian(surface[int(corner[1] - y) - 3:int(corner[1] - y) + 4, int(x - corner[0])]) for x, y in ((x, 664.5 - (x - 341) / 50) for x in range(290, x1))]
    centre = np.convolve(np.pad(centre, 10, "edge"), np.ones(21) / 21, "valid")  # sin farolas ni autobuses
    for x, h in zip(range(290, x1), centre):  # a lo ancho, algo más que el tablero, para que la malla de 10 m no caiga en los bordes
        band = shapely.box(x, 628, x + 1, 696)
        approach = shapely.box(x, 652, x + 1, 680) if x < 341 else shapely.box(x, 636, x + 1, 688)
        fill(z, band.intersection(wet.union(deck)) if 341 <= x < 580 else approach, corner, float(h))
    z = np.where(z < 2.2, 2.2, z)  # sótanos y pasos inferiores
    valid = np.isfinite(z)
    kernel = np.exp(-0.5 * (np.arange(-24, 25) / 8) ** 2)

    def smooth(a):
        a = np.apply_along_axis(np.convolve, 0, a, kernel, "same")
        return np.apply_along_axis(np.convolve, 1, a, kernel, "same")
    weight = smooth(valid.astype(float))
    z = np.where(weight > 1e-4, smooth(np.where(valid, z, 0)) / np.maximum(weight, 1e-6), 4.6)  # en medio del río no hay suelo
    nx, ny = int((x1 - x0) // CELL) + 1, int((y1 - y0) // CELL) + 2
    rows = []
    for j in range(ny):  # de norte (Z menor) a sur
        row = int(round(pad + j * CELL))
        rows.append([round(float(z[min(row, z.shape[0] - 1), pad + i * CELL]), 3) for i in range(nx)])
    return {"x": x0, "z": N0 - DN - y1, "cell": CELL, "columns": nx, "rows": ny, "heights": [h for r in rows for h in r]}


def canopy(area, clear, known):
    """Árboles que no están en Overture: las copas que el LiDAR ve a más de 6 m del suelo, de mayor a menor y separadas 9 m."""
    x0, y0, x1, y1 = (int(v) for v in area.bounds)
    window = (E0 + x0, DN + y0, E0 + x1, DN + y1)
    tall = raster("lidar_composite_last_return_dsm", window)[0] - raster("lidar_composite_dtm", window)[0]
    seen = np.array(sorted(np.argwhere(np.nan_to_num(tall) > 6).tolist(), key=lambda q: -tall[q[0], q[1]]))
    points = np.c_[x0 + seen[:, 1] + .5, y1 - seen[:, 0] - .5]
    points = points[shapely.contains_xy(area, points) & ~shapely.contains_xy(clear, points)]
    for u, v in known:
        points = points[(points[:, 0] - u) ** 2 + (points[:, 1] - v) ** 2 > 81]
    out = []
    while len(points):
        out.append(tuple(points[0].tolist()))
        points = points[((points - points[0]) ** 2).sum(1) > 81]
    return out


def round_off(points):
    """Redondea quiebros (Chaikin, dos vueltas): un autobús no gira en un vértice."""
    for _ in range(2):
        new = [points[0]]
        for (ax, ay), (bx, by) in zip(points, points[1:]):
            new += [(ax * .75 + bx * .25, ay * .75 + by * .25), (ax * .25 + bx * .75, ay * .25 + by * .75)]
        points = new + [points[-1]]
    return points


def lanes(config):
    """Carriles por la izquierda: hacia el norte al oeste del eje, hacia el sur al este."""
    axis, out = shapely.LineString(config["eje"]), []
    n = config["carriles_por_sentido"]
    for name, side, reverse in (("N", 1, False), ("S", -1, True)):
        for i in range(n):  # 0 = junto al bordillo
            line = axis.offset_curve(side * LANE * (n - i - 0.5))
            points = list(line.coords)
            if (points[0][1] > points[-1][1]) != reverse:
                points = points[::-1]
            access = config["accesos"].get(f"{name}{i}", {})
            points = round_off(access.get("antes", []) + points + access.get("despues", []))
            pieces = [points]
            if i == n - 1:  # el carril interior se interrumpe ante las isletas de los monumentos
                cut = shapely.LineString(points).difference(shapely.union_all([shapely.box(0, a, 400, b) for a, b in config["carriles_cortados"]]))
                pieces = [list(g.coords) for g in getattr(cut, "geoms", [cut]) if g.length > 15]
            for k, points in enumerate(pieces):
                out.append({"id": f"{name}{i}" + (f".{k}" if k else ""), "points": scene(points), "width": LANE, "speedLimit": 20 * 0.44704, "kind": "bus" if name == "N" and i == 0 else "general",
                            "left": f"{name}{i - 1}" if i else None, "right": f"{name}{i + 1}" if i < n - 1 else None, "next": [], "origin": "estimado"})
    return out


def signals(config, blocks):
    """Báculos junto al bordillo, a la izquierda de la línea de detención de cada sentido (posición estimada)."""
    kerbs = shapely.union_all([shapely.LineString(b["bordillo"]) for b in blocks] + [shapely.LinearRing(i["borde"]) for i in config["isletas"][:1]])
    out = []
    for n, c in enumerate(config["pasos"]):
        for name, back in (("N", -3.4), ("S", 3.4)):  # hacia el norte se frena al sur del paso
            y = c["y"] + back
            hits = shapely.LineString([(c["x"][0] - 4, y), (c["x"][1] + 4, y)]).intersection(kerbs)
            xs = sorted(g.x for g in getattr(hits, "geoms", [hits]) if g.geom_type == "Point")
            if n == 1 and name == "N" or n == 0 and name == "S" or not xs:
                continue  # a cada lado de la isleta solo circula un sentido
            west, east = xs[0] - .55, xs[-1] + .55
            for x in (west, east):
                near = (x == west) == (name == "N")
                out.append({"at": scene([(x, y if near else c["y"] - back * .55)])[0], "faces": "S" if name == "N" else "N", "crossing": n, "origin": "estimado"})
    return out


# frente modelado: origen y final de la fachada, fondo que ocupa el activo, altura del resto
FRONTS = {
    "cabinet-office": ("4ba48ae7", (131.9, 78.7), (127.5, -11), 17, 20.4),
}
LINK = "228aa57f"  # arco de King Charles Street, dentro del activo foreign-office
FOREIGN = {"at": (143.55, 192.5), "toward": (138.55, 94), "base": 4.42, "origin": "real+estimado"}
TREASURY = {"at": (132, 309.5), "toward": (138.5, 212.9), "base": 5.05, "origin": "real+estimado"}
# Government Offices Great George Street, Foreign Office, Ministerio de Defensa, Banqueting House, Horse Guards, el Palacio de Westminster con Westminster Hall, la Abadía con su sala capitular y la Weston Tower, y St Margaret's, enteros
WHOLE = ("39703200", "6524eaae", "91155e67", "ec63d77c", "f128b9c9", "43b76f03", "48128811", "d95f1a7c", "2d22e8da", "1efcdd91", "4c97bee5", "358eb2c0", "5ee0a505", "b0aa5388", "c8f9e960", "ec5956c2", "4e1fe087", "10ae7fe0",
         "cd5df908", "a90765bf", "97d5c937", "408f5d8f",
         "24a8d48c", "973001ee", "7f9bf0c8", "5fab6880",  # y Downing Street 10, 11 y 12, y la plataforma del London Eye
         "5706f8cd", "1ffa65a7", "30384bd6", "22a4d794", "42c71e34", "ae0b967e", "2a75065b", "06df4ffa",  # National Gallery con el ala Sainsbury, St Martin-in-the-Fields con su cripta, la Columna de Nelson, Canada House con Sun Life y South Africa House
         "34f9744d",  # Dover House
         "096156c4", "3d4b231f",  # Grand Buildings y Trafalgar Buildings
         "e45d0a8d", "7edf2897", "7a7a8447", "ce82e1a4", "9a313f4a", "f09a4cb3",  # banco Drummonds con su vecino, Trafalgar Theatre, The Old Shades, Whitehall House y 55 Whitehall
         "f3f72ea9", "7bf98297", "c4175666",  # 36 Whitehall, RUSI y Gwydyr House
         "ed18b3d3", "a22d0b37",  # antiguos Hotel Victoria y Hotel Metropole (Corinthia)
         charing_cross.CODE, charing_cross.PLAYHOUSE, charing_cross.ARIA, charing_cross.UNDERGROUND, charing_cross.NASH,
         "235b1c38", "a54c572d", "595ee7bb",  # Old Admiralty Building, Admiralty Citadel y Admiralty Arch
         "38a99856", "80df7839", "adbe5ea0",  # County Hall con su terraza y Old War Office
         PALACE, "d711565b", "0d66f518", "123e5f89", "d1032f3a", "0d3016a5", "23166628", "5db66eb3", "a4e59ecb", "50c8443b", "e3b44eb9", "75783360")  # hospital St Thomas'
PENDING = {}  # monumentos que tendrán modelo propio: hasta entonces, volumen liso y no la fachada corriente
FOUNTAIN = shapely.Point(-53.9, 1150).buffer(4.4)  # la huella de la Citadel llega hasta la fuente de la Royal Naval Division
NAVY = ((-20.4, 1155.5), (.9736, .22827))  # Old Admiralty Building: arranque y dirección de su fachada a la explanada
# contorno del modelo: el pabellón y el ala del este están en Overture dentro de la huella de Ripley Building
ADMIRALTY = shapely.Polygon([(NAVY[0][0] + x * NAVY[1][0] - y * NAVY[1][1], NAVY[0][1] + x * NAVY[1][1] + y * NAVY[1][0]) for x, y in (
    (-30.3, 8), (-23, 3.4), (-13.6, 3.4), (-13.6, 0), (72.5, 0), (72.5, 10.7), (76.5, 10.7), (76.5, 62.5), (69.4, 62.5), (69.4, 95), (-31, 95))])


def navy(ring):
    """Del origen común del Old Admiralty, Admiralty House y el Ripley Building a (este, norte)."""
    return [(NAVY[0][0] + x * NAVY[1][0] - y * NAVY[1][1], NAVY[0][1] + x * NAVY[1][1] + y * NAVY[1][0]) for x, y in ring]


# Ripley Building, Admiralty House, pantalla de Adam y piezas menores de Overture: las sustituye `ripley.py`, con estas plantas
RIPLEY = ("f06a7b26", "eeb77dd5", "05214573", "65795b77", "ab1056ed", "999b5f54", "a249d0b1", "bfd98c73", "ea3ceb02", "ee25afa8")
RIPLEY_PLAN = [navy([(a, c), (b, c), (b, d), (a, d)]) for a, b, c, d in ((72.5, 106, 9.7, 19.4), (76.5, 105, 42.7, 52.7), (76.5, 99.1, 52.7, 63.8), (76.4, 80.6, 23.9, 37.5), (72.9, 97.6, -17.6, 9.7),
                                                                                (110.8, 113.9, 9.8, 30.3), (110.8, 113.9, 33.4, 53.9), (112.4, 113, -15.1, 9.6))]
# Admiralty Arch: origen en el eje de su fachada a The Mall y dirección de esa fachada; mismas circunferencias que `arch.py`
ARCH = ((-32.02, 1302.4), (.57761, -.81631))


def arch(x, y):
    return ARCH[0][0] + x * ARCH[1][0] - y * ARCH[1][1], ARCH[0][1] + x * ARCH[1][1] + y * ARCH[1][0]


def archway(at, half, out):
    """Paso bajo el Arco entre las dos fachadas curvas, prolongado `out` metros por cada lado."""
    def mall(s, r):
        return arch(r * np.sin(s / 25.16), r * np.cos(s / 25.16) - 25.16)

    def square(s, r):
        return arch(-4.86 + r * np.sin(.1902 + s / 26.1), 35.93 - r * np.cos(.1902 + s / 26.1))
    left, right = ([mall(s, 25.16 - out), mall(s, 25.16), square(s, 26.1), square(s, 26.1 - out)] for s in (at - half, at + half))
    return shapely.Polygon([*left, *right[::-1]])


ARCHWAYS = [archway(x, 2.8, 2.5) for x in (-7.47, 0, 7.47)]
MOUTH = shapely.union_all([shapely.LineString([(254.7, 1158), (249.8, 1137), (248, 1129), (245, 1121), (242.5, 1113)]).buffer(3.6, cap_style="flat"),
                           shapely.Polygon([(249.6, 1125), (248.9, 1120.1), (251.5, 1114), (235, 1112), (239.3, 1122.5), (243, 1127)]),
                           shapely.Polygon([(252, 1114.6), (285, 1107.1), (299, 1103.6), (315, 1097.8), (326, 1094.3), (326, 1086.3), (315, 1088.8), (300, 1092.6), (275, 1098.9), (249, 1104.7)])])  # Whitehall Court hasta Horse Guards Avenue, entre sus bordillos de Overture, y empalme de la avenida con el tramo del Embankment
FOOTWAYS = [archway(x, 1.1, 2.5) for x in (-13.35, 13.35)]
VENT = [(-121.3, 1191.6), (-119.4, 1184.2), (-115.8, 1185.1), (-117.7, 1192.5)]  # torre exenta de la Citadel: planta de LiDAR, porque la de Overture va desplazada
# tapia del jardín de Dover House y sus cuatro columnas exentas, que en Overture son un rectángulo macizo
DOVER = [[(72.88, 1040.99), (77.61, 1009.39), (84.81, 1010.6), (84.69, 1011.49), (78.48, 1010.42), (73.87, 1041.13)], [(124.96, 1028.75), (124.84, 1029.58), (124.01, 1029.46), (124.13, 1028.63)], [(124.59, 1031.37), (124.48, 1032.2), (123.64, 1032.09), (123.76, 1031.26)], [(124.23, 1034.0), (124.11, 1034.83), (123.28, 1034.71), (123.39, 1033.88)], [(123.86, 1036.62), (123.74, 1037.45), (122.91, 1037.34), (123.03, 1036.5)]]
PASSAGE = [(94.4, -93.9), (57.4, -85.2)]  # nave central de Horse Guards, abierta de Whitehall a la explanada
SKIP = ("London Eye", "31a19235", "Victoria Memorial", "Art and Science", "Naval and Military Power", "7f116f1b", "2d4d99f7", "0bb42f7e")  # el último es el paso del hotel de Charing Cross sobre Villiers Street, que va con su modelo; la noria y Duck Island Cottage ya son activos; el Victoria Memorial y el Guards Memorial no son edificios, y el viaducto de Lambeth va con el puente
# Duck Island Cottage, en (este, norte): pabellones corregidos con LiDAR y eje y semiancho de la galería sobre el canal
COTTAGE = [[(-127.09, 890.36), (-125.2, 893.2), (-120.18, 889.74), (-121.99, 887), (-123.3, 885.21), (-125.48, 886.65), (-124.26, 888.49)], [(-117.09, 884.09), (-119.68, 880.17), (-115.47, 877.39), (-112.87, 881.31), (-114.46, 882.35), (-112.97, 884.61), (-114.34, 885.52), (-115.84, 883.27)]]
DECKS = [([(-121.09, 888.37), (-115.08, 884.4)], 1.36, [2.45])]
# Blue Bridge: apoyos extremos en planta, y rasante del LiDAR cada 3,04 m con 3 m de estribo a cada lado, que enlazan con el suelo suavizado
BLUE = [(-481.15, 822.73), (-466.43, 782.67)]
RISE = [2.615, 2.77, 2.86, 2.925, 2.98, 3.015, 3.04, 3.053, 3.057, 3.053, 3.04, 3.015, 2.98, 2.925, 2.86, 2.81, 2.81]
DECKS.append(([(-482.19, 825.54), (-465.39, 779.86)], 2.05, RISE))
# Victoria Memorial: plataforma alta y dos escalinatas, hacia The Mall y hacia el palacio
DECKS.append(([beside(MEMORIAL, 0, -15.4), beside(MEMORIAL, 0, MALL_STAIR[1] + .1)], 13, [PLATFORM]))
DECKS.append(([beside(MEMORIAL, 0, PALACE_STAIR[1] - .1), beside(MEMORIAL, 0, -15.3)], 6.4, [PLATFORM]))
DECKS += [([beside(MEMORIAL, 0, v) for v in ends], 9.2, STEPS) for ends in (MALL_STAIR, PALACE_STAIR)]
CORE = shapely.Point(MEMORIAL).buffer(7.9)  # pilón con sus proas; en las esquinas, los cuatro leones
LIONS = {"paz": (-829, 761.1), "progreso": (-817.3, 744), "manufactura": (-868.4, 734.2), "agricultura": (-856.8, 717.8)}
EAST = ("0633de32", "dccaee7a", "cd6ee9df", "7a00d152", "c0fe1c26", "2f8b9151")
# cuerpos lisos tras las fachadas de la acera este: norte, sur, oeste, este y altura (bajo el antepecho)
BODIES = [(116.2, 134.7, 188, 198, 13.6), (131.6, 152, 203.9, 222, 17.6), (159.2, 166.1, 183.6, 196, 12), (166.3, 180.7, 183.4, 197, 16.4), (184.1, 195.9, 183.2, 194.5, 16), (196.1, 206.8, 183, 194.2, 17.3),
          (207, 211.2, 182.7, 200, 16), (224.8, 236.3, 181.8, 203.5, 16.9), (236.5, 251.5, 181.2, 203.5, 17.2), (251.7, 259.4, 180.7, 203.5, 12.3), (259.6, 267.1, 180.4, 203.5, 10.6),
          (267.4, 280.7, 180.1, 203, 16.8), (280.9, 298.1, 179.6, 203, 18), (298.3, 302.4, 179.3, 203, 22.8), (302.6, 314.5, 181, 190.9, 23), (302.6, 314.5, 191, 201.8, 18.6)]


def without_modelled(buildings):
    """Quita los edificios que ya son activos y deja su parte trasera como volumen. Devuelve también sus plantas."""
    plan = {b["id"][:8]: shapely.Polygon(b["outline"]) for b in buildings}
    done = {code for code, *_ in FRONTS.values()} | {LINK, "e8b13135", "ecfaf79d", *WHOLE, *EAST, *RIPLEY}
    solids = []

    def add(name, shape, height):
        shape = max(getattr(shape, "geoms", [shape]), key=lambda g: g.area)
        keep.append({"id": name, "outline": [[round(x, 2), round(z, 2)] for x, z in shape.exterior.simplify(.15).coords[:-1]], "height": height, "origin": "estimado"})
    # por debajo de 1,5 m no hay edificio: son obras o cubiertas a ras de suelo
    keep = [b for b in buildings if b["id"][:8] not in done and b["height"] >= 1.5]
    for name, (code, a, b, depth, height) in FRONTS.items():
        strip = shapely.LineString([a, b]).buffer(depth, cap_style="square")
        add(f"{name}-resto", plan[code].difference(strip), height)
        solids.append(plan[code].intersection(strip))
    for i, (z0, z1, x0, x1, height) in enumerate(BODIES):
        add(f"este-cuerpo-{i}", shapely.box(x0, z0, x1, z1), height)
    add("richmond-resto", plan[EAST[0]].difference(shapely.box(178, 100, 222, 153)).difference(shapely.box(178, 153, 197.5, 183)), 18.5)
    solids += [plan[c].difference(shapely.LineString(PASSAGE).buffer(1.6, cap_style="flat")) if plan[c].intersects(shapely.LineString(PASSAGE)) else plan[c] for c in (*EAST, *WHOLE)]
    under = shapely.union_all([shapely.Polygon(scene(g.exterior.coords)) for g in (*ARCHWAYS, *FOOTWAYS)])
    solids = [s.difference(under) if s.intersects(under) else s for s in solids]
    solids += [shapely.Polygon(scene(q)) for q in (*RIPLEY_PLAN, *COTTAGE, ADMIRALTY.exterior.coords[:-1], VENT, CORE.exterior.simplify(.3).coords[:-1], *(shapely.Point(p).buffer(2.1, 3).exterior.coords[:-1] for p in LIONS.values()), DOVER[0], *(g.exterior.coords[:-1] for g in (*square.obstacles(), *hungerford.solids(), *charing_cross.solids())))]
    out = [[[round(x, 2), round(z, 2)] for x, z in g.exterior.simplify(.1).coords[:-1]] for s in solids for g in getattr(s, "geoms", [s]) if g.area > 5]
    out += [[[round(x, 2), round(z, 2)] for x, z in scene(q)] for q in DOVER[1:]]
    return keep, out


def main():
    config = json.loads((HERE / "parliament_street.json").read_text())
    cross = config["cruce"]
    old, core = shapely.box(*config["limites"]), shapely.box(*AREA)
    park = max((g for r, s in layer("land_use", core) if (r["names"] or {}).get("primary") == PARK for g in around.polygons(s)), key=lambda g: g.area)
    strip = park.buffer(MARGIN).intersection(shapely.box(-795, GROUND[1], AREA[0], 1200))
    strip = shapely.Polygon(max(around.polygons(strip), key=lambda g: g.area).exterior).simplify(.5)
    palace = max((g for r, s in layer("building", shapely.Point(-930, 690)) if r["id"][:8] == PALACE for g in around.polygons(s)), key=lambda g: g.area)
    rond = shapely.union_all([palace.buffer(14).convex_hull, shapely.Point(MEMORIAL).buffer(132), shapely.Polygon(FORECOURT)]).convex_hull
    box = shapely.union_all([core, strip, rond, NORTHERN, shapely.Polygon([(-862, 548), (-745, 548), (-780, 640), (-860, 640)])])  # todo el suelo modelado
    box = shapely.Polygon(box.exterior)
    heights = {r["id"]: r for r in json.loads((ROOT / "data" / "build" / "heights-westminster.json").read_text())}
    wide = shapely.union_all([shapely.box(*FAR), shapely.box(*NORTH), shapely.box(*STRAND), strip.buffer(170), rond.buffer(130)])
    buildings = []
    for row, shape in layer("building", wide):
        if (row["names"] or {}).get("primary") in SKIP or row["id"][:8] in SKIP:
            continue
        data = heights.get(row["id"], {})
        height, state = data.get("p50"), data.get("state")
        if height is None or state == "sin dato":
            height, origin = row.get("height"), "estimado"
        else:
            origin = "real" if state == "fiable" else "estimado"
        shape = shape.difference(FOUNTAIN)
        for part in getattr(shape, "geoms", [shape]):
            if height and part.area > 25:
                buildings.append({"id": row["id"], "outline": scene(part.exterior.simplify(0.15).coords[:-1]), "height": round(float(height), 1), "origin": origin})
    river = shapely.union_all([shapely.Polygon(scene(g.exterior.coords), [scene(h.coords) for h in g.interiors]) for _, g in around.water(layer, wide)]).buffer(5).buffer(-5)
    afloat = lambda q: q.intersection(river).area > .3 * q.area  # barcos, embarcaderos y Duck Island Cottage  # noqa: E731
    buildings = [b for b in buildings if b["id"][:8] in WHOLE or not afloat(shapely.Polygon(b["outline"]).buffer(0))]
    buildings, solids = without_modelled(buildings)
    for b in buildings:
        if b["id"][:8] in PENDING:
            b["pending"] = PENDING[b["id"][:8]]
    flip = lambda shape: shapely.transform(shape, lambda q: np.c_[q[:, 0], N0 - DN - q[:, 1]])  # noqa: E731
    solid = flip(shapely.union_all([shapely.Polygon(s).buffer(0) for s in [*solids, *(b["outline"] for b in buildings)]]))
    pools = around.water(layer, shapely.box(-900, 155, 1100, 1900))
    pools = [q for q in pools if q[1].centroid.y < 1400]  # las fuentes de la plaza van aparte, con su cota
    arched = shapely.Polygon([arch(*q) for q in ((-55, -28), (52, -28), (52, 42), (-55, 42))])
    fore = max(around.polygons(shapely.Polygon(FORECOURT).difference(palace.buffer(.1))), key=lambda g: g.area)
    wet = shapely.union_all([g for _, g in pools])
    land = box.difference(wet.difference(around.landing(around.BRIDGE_HALF)))
    road, axes, _ = around.carriageway(config, layer, box, solid, wet)
    around_it = shapely.Point(MEMORIAL)
    road = shapely.union_all([road, around_it.buffer(39)]).buffer(1.5).buffer(-1.5).difference(around_it.buffer(29.3))
    road = shapely.union_all([road, fore.buffer(-.4).difference(solid.buffer(1.2))])
    tracks = around.cycleways(layer, box)
    road, splits = around.rework(road, tracks, solid)
    road = shapely.union_all([road, *ARCHWAYS, MOUTH]).difference(shapely.union_all(FOOTWAYS))
    road = shapely.union_all([road, road.buffer(1).buffer(-1).intersection(MOUTH.buffer(4))])  # solo aquí: cerrar toda la calzada borraría los separadores del carril bici
    paint = around.strokes(road, tracks, splits, layer, shapely.union_all([core, square.place(square.REACH), hungerford.REACH, charing_cross.REACH])) + square.strokes(road, layer)
    paint += [("eje", shapely.LineString([arch(s * 3.73, -4), arch(s * 3.6, -34)])) for s in (-1, 1)]  # separan los carriles que entran en cada arco
    paint.append(("paso", shapely.LineString(hungerford.WALK)))
    props, court = [], square.place(square.COURT)
    kinds = {"traffic_signals": "semaforo", "street_lamp": "farola", "bus_stop": "parada", "fire_hydrant": "hidrante"}
    drowned = shapely.union_all([wet, around.bridge_deck(16), court.buffer(1.6)])  # las farolas del puente van en su modelo
    for row, shape in layer("infrastructure", box):
        if row["class"] in kinds and shape.geom_type == "Point" and not shape.within(drowned) and not (shape.within(road) and shape.distance(shapely.Point(MEMORIAL)) < 45) and (row["class"] == "street_lamp" or shape.within(old)):
            props.append({"kind": kinds[row["class"]], "at": scene(shape.coords)[0], "origin": "real"})
    props.append({"kind": "plano", "at": scene([(144.4, 1108)])[0], "origin": "real"})  # tótem con el plano de la zona
    known = [(p["at"][0], N0 - DN - p["at"][1]) for p in props if p["kind"] == "farola"]
    props += [{"kind": "farola", "at": scene([p])[0], "origin": "estimado"} for p in around.lamps(road, land, shapely.union_all([solid, around.GATE, fore, shapely.Point(MEMORIAL).buffer(28)]), known, json.loads((HERE / "lamps.json").read_text()))]
    inland = box.buffer(-1)
    former = around.water(layer, shapely.box(-900, 155, 795, 1445))  # el río de antes de ampliarlo: sus farolas no se mueven
    props += [{"kind": "delfin", "at": scene([p])[0], "origin": "estimado"} for p in around.dolphins(pools, solid, former) if inland.contains(shapely.Point(p))]
    decks = [(shapely.LineString(line).buffer(half, cap_style="flat"), line, levels) for line, half, levels in DECKS] + square.decks() + hungerford.decks()
    clear = shapely.union_all([solid.buffer(.8), *(g.buffer(1) for g, *_ in decks), court.buffer(1.5), road.difference(around.KEEP), wet])
    for row, shape in layer("land", box):
        if row["class"] == "tree" and shape.geom_type == "Point" and not shape.within(clear):
            props.append({"kind": "arbol", "at": scene(shape.coords)[0], "origin": "real"})
    grown = [N0 - DN - p["at"][1] for p in props if p["kind"] == "arbol"], [p["at"][0] for p in props if p["kind"] == "arbol"]
    props += [{"kind": "arbol", "at": scene([p])[0], "origin": "real+estimado"} for p in canopy(rond.intersection(box).buffer(-3), shapely.union_all([clear, fore, palace]).buffer(2.5), list(zip(grown[1], grown[0])))]
    paths = shapely.union_all([s for r, s in layer("segment", box) if r["class"] in ("footway", "path", "pedestrian")])
    for row, shape in layer("infrastructure", strip):
        if row["class"] == "bench" and shape.geom_type == "Point" and not shape.within(clear):
            near = shapely.ops.nearest_points(shape, paths)[1]  # el banco mira al camino más cercano
            turn = round(float(np.degrees(np.arctan2(near.x - shape.x, shape.y - near.y))))
            props.append({"kind": "banco", "at": scene(shape.coords)[0], "turn": turn, "origin": "real+estimado"})
    walls = flip(shapely.union_all([shapely.Polygon(s) for s in solids]).buffer(3.4, join_style="mitre"))
    kept = []
    for row, shape in layer("land_use", old):  # césped de la calle ajustada: se conserva
        if row["class"] == "grass" and shape.geom_type == "Polygon":
            kept += around.polygons(shape.difference(walls).intersection(old).intersection(around.KEEP), 20)
    lawns = kept + around.greens(layer, box, road, solid, wet, around.KEEP)
    ring = lambda r: scene(r.coords[:-1])  # noqa: E731
    area = lambda g: {"outline": ring(g.exterior), **({"holes": [ring(h) for h in g.interiors]} if g.interiors else {})}  # noqa: E731
    greens = [{**area(g), "origin": "real"} for g in lawns]
    plots = around.blocks(road, land)
    blocks = [{"id": f"manzana-{i}", **area(g), "origin": "real+estimado"} for i, g in enumerate(plots)]
    parade = shapely.Polygon(around.PARADE).intersection(box).difference(shapely.union_all([road.buffer(.4), solid.buffer(.5), *lawns]))
    x0, y0, x1, y1 = WEST, AREA[1], EAST_EDGE, GROUND[3] - 1
    mall = shapely.union_all([s for r, s in layer("segment", box) if (r["names"] or {}).get("primary") in around.REDS and r["class"] in around.WIDTH]).buffer(16).union(shapely.Point(MEMORIAL).buffer(52)).union(fore.buffer(38).difference(shapely.box(-1000, 500, -845, 603)))
    data = {
        "format": FORMAT, "id": "parliament-street", "crs": "EPSG:27700", "originEasting": E0, "originNorthing": N0,
        "bounds": [x0, N0 - DN - y1, x1, N0 - DN - y0],
        "outline": ring(box.exterior),
        "ground": ground(GROUND, wet),
        "blocks": blocks,
        "islands": [{"outline": scene(i["borde"]), "fence": i.get("valla", False), "origin": i["origen"]} for i in config["isletas"]],
        "axis": scene(config["eje"]),
        "lanes": lanes(config),
        "crossings": [{"z": round(N0 - DN - c["y"], 2), "x": c["x"], "signals": c["semaforo"], "origin": "real"} for c in config["pasos"]]
        + [{"z": round(N0 - DN - cross["paso"]["y"], 2), "x": cross["paso"]["x"], "signals": True, "stops": {k: round(N0 - DN - y, 2) for k, y in cross["paso"]["alto"].items()}, "origin": "real"}],
        "signals": signals(config, config["manzanas"]) + [{"at": scene([at])[0], "faces": faces, "crossing": phase, "origin": "estimado"} for at, faces, phase in around.SIGNALS]
        + [{"at": scene([q["en"]])[0], "faces": q["mira"], "crossing": len(config["pasos"]), **({"phase": PHASES[q["fase"]]} if "fase" in q else {}), "origin": "estimado"} for q in cross["baculos"]],
        "drops": [scene(q) for q in cross["rebajes"]],
        "barriers": [{"kind": m["tipo"], "line": scene(m["linea"]), "origin": m.get("origen", "real")} for m in config["muros"]]
        + [{"kind": kind, "line": scene(g.coords), "origin": "real"} for kind, g in around.fences(layer, box, road, solid.union(shapely.Point(MEMORIAL).buffer(29)), wet) if not g.within(arched) and not g.within(square.place(square.MODELLED))],  # la balaustrada del foso ya va en el modelo

        "marks": [{"kind": "eje", "line": scene(g.coords)} for g in axes] + [{"kind": kind, "line": scene(g.coords)} for kind, g in paint]
        + [{"kind": kind, "line": scene(q)} for kind, group in (("paso", cross["pasos"]), ("alto", cross["altos"]), ("eje", [cross["eje"]])) for q in group],
        "red": [area(g) for g in around.polygons(road.intersection(mall).simplify(.1), 50)],
        "beds": [area(g) for g in around.beds(layer, box, lawns)],
        "gravel": [area(g) for g in around.polygons(parade, 100)],
        "water": [{"kind": kind, **area(g), "level": {"river": 3.15, "lake": 1.46, "basin": 5.5}[kind], "origin": "real"} for kind, g in pools] + [{"kind": "basin", **area(square.place(square.basin(c))), "level": square.WATER, "clear": True, "origin": "real"} for c in square.BASINS],
        "bridge": scene(around.BRIDGE[1:3]),
        "decks": [{**area(g), "axis": scene(line), "levels": levels, "origin": "real+estimado"} for g, line, levels in decks],
        "courts": [area(court)],
        "props": props,
        "greens": greens,
        "monuments": [{"id": q["id"], "at": scene([q["en"]])[0], "turn": q["giro"], "origin": q["origen"]} for q in config["monumentos"]],
        "buildings": buildings,
        "solids": [*solids, ring(fore.simplify(.1).exterior), scene([arch(*q) for q in ((-3, 3.9), (3, 3.9), (3, 4.5), (-3, 4.5))])],  # con la verja cerrada del arco central
        "landmarks": [{"id": "goggs", "asset": "buildings/treasury", **TREASURY},
                      *({"id": f"goggs-{part}", "asset": f"buildings/treasury_{part}", **TREASURY} for part in ("south", "west", "towers", "courts")),
                      {"id": "east", "asset": "buildings/east", "at": [182, 159], "toward": [182, 260], "base": 4.4, "origin": "real+estimado"},
                      {"id": "foreign-office", "asset": "buildings/foreign_office", **FOREIGN},
                      {"id": "foreign-office-rest", "asset": "buildings/foreign_office_rest", **FOREIGN},
                      {"id": "westminster-bridge", "asset": "buildings/westminster_bridge", "at": scene(around.BRIDGE[1:3])[0], "toward": scene(around.BRIDGE[1:3])[1], "base": 0, "origin": "real+estimado"},
                      {"id": "downing-street", "asset": "buildings/downing_street", "at": [0, 72.3], "toward": [100, 72.3], "base": 5.15, "origin": "real+estimado"},
                      {"id": "county-hall", "asset": "buildings/county_hall", "at": [600, 200], "toward": [700, 200], "base": 4.55, "origin": "real+estimado"},
                      {"id": "old-war-office", "asset": "buildings/old_war_office", "at": [100, -100], "toward": [200, -100], "base": 4.35, "origin": "real+estimado"},
                      *({"id": name.replace("_", "-"), "asset": f"buildings/{name}", "at": [600, 600], "toward": [700, 600], "base": 5.0, "origin": "real+estimado"} for name in ("st_thomas", "st_thomas_modern")),
                      {"id": "statues", "asset": "buildings/statues", "at": [0, 0], "toward": [100, 0], "base": 0, "origin": "real+estimado"},
                      {"id": "parade", "asset": "buildings/parade", "at": [0, 0], "toward": [100, 0], "base": 0, "origin": "real+estimado"},
                      {"id": "admiralty", "asset": "buildings/admiralty", "at": scene([NAVY[0]])[0], "toward": scene([(NAVY[0][0] + 90 * NAVY[1][0], NAVY[0][1] + 90 * NAVY[1][1])])[0], "base": 3.6, "origin": "real+estimado"},
                      {"id": "citadel", "asset": "buildings/citadel", "at": scene([(-100, 1140)])[0], "toward": scene([(0, 1140)])[0], "base": 4, "origin": "real+estimado"},
                      {"id": "admiralty-house", "asset": "buildings/admiralty_house", "at": scene([NAVY[0]])[0], "toward": scene([(NAVY[0][0] + 90 * NAVY[1][0], NAVY[0][1] + 90 * NAVY[1][1])])[0], "base": 3.6, "origin": "real+estimado"},
                      {"id": "admiralty-arch", "asset": "buildings/admiralty_arch", "at": scene([ARCH[0]])[0], "toward": scene([arch(80, 0)])[0], "base": 7.5, "origin": "real+estimado"},
                      {"id": "nelsons-column", "asset": "buildings/nelsons_column", "at": scene([square.ORIGIN])[0], "toward": scene([square.at(90, 0)])[0], "base": 9.3, "origin": "real+estimado"},
                      {"id": "trafalgar-square", "asset": "buildings/trafalgar_square", "at": scene([square.ORIGIN])[0], "toward": scene([square.at(90, 0)])[0], "base": 0, "origin": "real+estimado"},
                      {"id": "national-gallery", "asset": "buildings/national_gallery", "at": scene([square.ORIGIN])[0], "toward": scene([square.at(90, 0)])[0], "base": 0, "origin": "real+estimado"},
                      {"id": "st-martin", "asset": "buildings/st_martin", "at": scene([square.ORIGIN])[0], "toward": scene([square.at(90, 0)])[0], "base": 0, "origin": "real+estimado"},
                      {"id": "canada-house", "asset": "buildings/canada_house", "at": scene([square.ORIGIN])[0], "toward": scene([square.at(90, 0)])[0], "base": 0, "origin": "real+estimado"},
                      {"id": "south-africa-house", "asset": "buildings/south_africa_house", "at": scene([square.ORIGIN])[0], "toward": scene([square.at(90, 0)])[0], "base": 0, "origin": "real+estimado"},
                      {"id": "dover-house", "asset": "buildings/dover_house", "at": [123.4, -10.51], "toward": [117.15, -55.08], "base": 0, "origin": "real+estimado"},
                      {"id": "charing-cross", "asset": "buildings/charing_cross", "at": [100, -380], "toward": [200, -380], "base": 0, "origin": "real+estimado"},
                      {"id": "whitehall-north", "asset": "buildings/whitehall_north", "at": [100, -280], "toward": [200, -280], "base": 0, "origin": "real+estimado"},
                      {"id": "whitehall-south", "asset": "buildings/whitehall_south", "at": [130, -90], "toward": [230, -90], "base": 0, "origin": "real+estimado"},
                      {"id": "hotel-metropole", "asset": "buildings/hotel_metropole", "at": [260, -290], "toward": [360, -290], "base": 0, "origin": "real+estimado"},
                      {"id": "hotel-victoria", "asset": "buildings/hotel_victoria", "at": [160, -330], "toward": [260, -330], "base": 0, "origin": "real+estimado"},
                      {"id": "whitehall-22", "asset": "buildings/whitehall_22", "at": [60, -255], "toward": [160, -255], "base": 0, "origin": "real+estimado"},
                      {"id": "hotel-scotland-yard", "asset": "buildings/hotel_scotland_yard", "at": [135, -265], "toward": [235, -265], "base": 0, "origin": "real+estimado"},
                      {"id": "liberal-club", "asset": "buildings/liberal_club", "at": [300, -245], "toward": [400, -245], "base": 0, "origin": "real+estimado"},
                      {"id": "whitehall-court", "asset": "buildings/whitehall_court", "at": [280, -170], "toward": [380, -170], "base": 0, "origin": "real+estimado"},
                      {"id": "hungerford", "asset": "buildings/hungerford", "at": scene([hungerford.ORIGIN])[0], "toward": scene([hungerford.at(100, 0)])[0], "base": 0, "origin": "real+estimado"},
                      {"id": "embankment-place", "asset": "buildings/embankment_place", "at": scene([charing_cross.at(69.8, 0)])[0], "toward": scene([charing_cross.at(0, 0)])[0], "base": 0, "origin": "real+estimado"},
                      {"id": "station-hotel", "asset": "buildings/station_hotel", "at": scene([charing_cross.at(69.8, 0)])[0], "toward": scene([charing_cross.at(0, 0)])[0], "base": 0, "origin": "real+estimado"},
                      *({"id": name, "asset": f"buildings/{name.replace('-', '_')}", "at": scene([at])[0], "toward": scene([to])[0], "base": 0, "origin": "real+estimado"} for name, (at, to) in charing_cross.NEIGHBOURS.items()),
                      {"id": "eleanor-cross", "asset": "buildings/eleanor_cross", "at": scene([charing_cross.at(*charing_cross.CROSS)])[0], "toward": scene([charing_cross.at(0, -18.7)])[0], "base": 0, "origin": "real+estimado"},
                      {"id": "duck-island", "asset": "buildings/duck_island", "at": [-121.84, 112.76], "toward": [-38.44, 167.96], "base": 2.35, "origin": "real+estimado"},
                      {"id": "blue-bridge", "asset": "buildings/blue_bridge", "at": scene(BLUE)[0], "toward": scene(BLUE)[1], "base": 0, "origin": "real+estimado"},
                      {"id": "buckingham-palace", "asset": "buildings/buckingham_palace", "at": scene([FRONT])[0], "toward": scene([beside(FRONT, 107.7, 0)])[0], "base": 6.2, "origin": "real+estimado"},
                      {"id": "buckingham-ranges", "asset": "buildings/buckingham_ranges", "at": scene([FRONT])[0], "toward": scene([beside(FRONT, 107.7, 0)])[0], "base": 6.2, "origin": "real+estimado"},
                      {"id": "victoria-memorial", "asset": "buildings/victoria_memorial", "at": scene([MEMORIAL])[0], "toward": scene([beside(MEMORIAL, 10, 0)])[0], "base": 5.75, "origin": "real+estimado"},
                      {"id": "london-eye", "asset": "landmarks/london_eye", "at": [602.3, 57.2], "toward": [612.56, -42.27], "base": 0, "origin": "real+estimado"},
                      {"id": "cabinet-office", "asset": "buildings/cabinet_office", "at": FRONTS["cabinet-office"][1], "toward": FRONTS["cabinet-office"][2], "base": 3.95, "origin": "real+estimado"},
                      {"id": "defence", "asset": "buildings/defence", "at": [200.5, -88.3], "toward": [208.4, 72.6], "base": 4.2, "origin": "real+estimado"},
                      {"id": "banqueting-house", "asset": "buildings/banqueting_house", "at": [153.77, -83.5], "toward": [161, -47], "base": 4.35, "origin": "real+estimado"},
                      {"id": "horse-guards", "asset": "buildings/horse_guards", "at": [121.9, -55.1], "toward": [102.5, -138.3], "base": 4.28, "origin": "real+estimado"},
                      {"id": "abbey", "asset": "buildings/abbey", "at": [1.5, 503.7], "toward": [160, 513], "base": 4.6, "origin": "real+estimado"},
                      {"id": "st-margarets", "asset": "buildings/st_margarets", "at": [100.9, 454.8], "toward": [149, 452.8], "base": 4.9, "origin": "real+estimado"},
                      *({"id": name.replace("_", "-"), "asset": f"buildings/{name}", "at": [200, 400], "toward": [300, 400], "base": 4.5, "origin": "real+estimado"} for name in ("westminster_hall", "parliament", "parliament_towers")),
                      {"id": "elizabeth-tower", "asset": "landmarks/elizabeth_tower", "at": scene([[271.7, 640.8]])[0], "toward": scene([[281.7, 639.9]])[0], "base": 4.4, "origin": "real+estimado"}],
        "sources": [
            {"name": "Overture Maps", "license": "ODbL-1.0", "use": "plantas, bordillos, mobiliario, ejes"},
            {"name": "Environment Agency LiDAR", "license": "OGL-UK-3.0", "use": "terreno y alturas"},
        ],
    }
    counts = {}
    for group in ("blocks", "islands", "lanes", "crossings", "signals", "barriers", "props", "greens", "monuments", "buildings"):
        for item in data[group]:
            counts.setdefault(group, {}).setdefault(item["origin"], 0)
            counts[group][item["origin"]] += 1
    data["provenance"] = counts
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")))
    print(json.dumps(counts, ensure_ascii=False), OUT.stat().st_size)


if __name__ == "__main__":
    main()
