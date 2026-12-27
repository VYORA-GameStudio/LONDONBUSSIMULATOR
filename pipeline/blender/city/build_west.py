"""Construye los frentes oeste en módulos instanciados. Uso:

blender -b --factory-startup --python-exit-code 1 -P build_west.py -- <texturas> <salida> <foreign_office|cabinet_office|defence|banqueting_house|horse_guards|parliament|parliament_towers|westminster_hall|abbey|st_margarets|treasury_south|treasury_west|treasury_towers|treasury_courts|foreign_office_rest|westminster_bridge|downing_street|county_hall|old_war_office|st_thomas|st_thomas_modern|duck_island|admiralty|citadel|admiralty_arch|admiralty_house|canada_house|south_africa_house|dover_house|charing_cross|whitehall_north|whitehall_south|hotel_metropole|hotel_victoria|whitehall_22|hotel_scotland_yard|liberal_club|whitehall_court|hungerford|embankment_place|station_hotel|eleanor_cross|embankment_station|playhouse>
"""
import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

BRICK = "ladrillo_rojo"
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import abbey as ab  # noqa: E402
import admiralty as navy  # noqa: E402
import arch  # noqa: E402
import ripley  # noqa: E402
import banqueting  # noqa: E402
import blue_bridge as blue  # noqa: E402
import bridge  # noqa: E402
import buckingham  # noqa: E402
import citadel as bunker  # noqa: E402
import county  # noqa: E402
import defence as d  # noqa: E402
import downing  # noqa: E402
import duck  # noqa: E402
import fco_rest  # noqa: E402
import goggs  # noqa: E402
import gwydyr  # noqa: E402
import horseguards as hg  # noqa: E402
import nelson  # noqa: E402
import st_margarets as sm  # noqa: E402
import parliament as pw  # noqa: E402
import thomas  # noqa: E402
import trafalgar  # noqa: E402
import gallery  # noqa: E402
import stmartin  # noqa: E402
import canada  # noqa: E402
import charing  # noqa: E402
import dover  # noqa: E402
import southafrica  # noqa: E402
import victoria  # noqa: E402
import war_office  # noqa: E402
import west as w  # noqa: E402
import whitehall  # noqa: E402
import metropole  # noqa: E402
import victoria_hotel  # noqa: E402
import kirkland  # noqa: E402
import liberal  # noqa: E402
import hungerford as crossing  # noqa: E402
import eleanor_cross as eleanor  # noqa: E402
import embankment_place as offices  # noqa: E402
import station_hotel as station  # noqa: E402
import embankment_station as underground  # noqa: E402
import playhouse as theatre  # noqa: E402
import west_strand as nash  # noqa: E402
import whitehall_court as court  # noqa: E402
import scotland_yard  # noqa: E402
from build_treasury import bake, report  # noqa: E402
from materials import STONES, TINTS, materials  # noqa: E402
from mesh import Mesh, place  # noqa: E402
from parts import RUSTIC, STONE, WALL, Detail, shift  # noqa: E402


def foreign_office(define, put):
    wing = w.PAV + w.BAY * 0
    north = w.FO - w.PAV - w.WING
    xs = [wing + w.BAY * i for i in range(6)] + [north + w.BAY * i for i in range(6)]
    define("vano", w.fo_bay(), shift(xs[2]))
    for i, x in enumerate(xs):
        if i != 2:
            put("vano", shift(x))
    c = w.PAV + w.WING
    define("vano_central", w.fo_center(), shift(c + w.CBAY))
    put("vano_central", shift(c))
    put("vano_central", shift(c + 2 * w.CBAY))
    define("coronacion", w.fo_crown(), shift(c))
    define("pabellon", w.fo_pavilion(), shift())
    put("pabellon", shift(w.FO, mirror=True))
    define("cubiertas", w.fo_roof(), shift())
    # arco: de la esquina de Treasury (129,7; 214,4) a la del Foreign Office (131,2; 191,7), en el marco de la fachada
    a, b, o, t = (129.7, 214.4), (131.2, 191.7), (143.55, 192.5), (138.55, 94.0)
    ux, uz = (t[0] - o[0]) / w.FO, (t[1] - o[1]) / w.FO
    local = lambda q: ((q[0] - o[0]) * ux + (q[1] - o[1]) * uz, (q[0] - o[0]) * uz - (q[1] - o[1]) * ux)  # noqa: E731
    (ax, ay), (bx, by) = local(a), local(b)
    define("arco", w.link(math.hypot(bx - ax, by - ay)), Matrix.Translation((ax, ay, 0)) @ Matrix.Rotation(math.atan2(by - ay, bx - ax), 4, "Z"))


def cabinet_office(define, put):
    n, doors = 23, (5 + 1, 5 + 9)
    centre = [i for i in range(5, 18) if i not in doors]
    define("vano", w.co_bay(), shift(w.CB * centre[5]))
    for i in centre:
        if i != centre[5]:
            put("vano", shift(w.CB * i))
    define("vano_puerta", w.co_bay(False, True, 73), shift(w.CB * doors[0]))
    put("vano_puerta", shift(w.CB * doors[1]))
    ends = [0, 1, 2, 3, 4, 18, 19, 21, 22]
    define("vano_atico", w.co_bay(True, False, 74), shift(w.CB * 1))
    for i in ends:
        if i != 1:
            put("vano_atico", shift(w.CB * i))
    define("vano_atico_puerta", w.co_bay(True, True, 75), shift(w.CB * 20))
    define("columna", w.co_column(), shift(w.CB * 10))
    for i in range(6, 18):
        if i != 10:
            put("columna", shift(w.CB * i))
    define("columna_atico", w.co_column(True), shift(w.CB * 2))
    for i in (0, 1, 3, 4, 5, 18, 19, 20, 21, 22, n):
        put("columna_atico", shift(w.CB * i + (.42 if i == 0 else -.42 if i == n else 0)))
    define("extremos", w.co_ends(), shift())


def defence(define, put):
    """Peine de cuatro cuerpos altos unidos por alas; los cuatro frentes comparten módulos."""
    o, t = (200.5, -88.3), (208.4, 72.6)
    ux, uz = (t[0] - o[0]) / d.LENGTH, (t[1] - o[1]) / d.LENGTH
    local = lambda q: ((q[0] - o[0]) * ux + (q[1] - o[1]) * uz, (q[0] - o[0]) * uz - (q[1] - o[1]) * ux)  # noqa: E731

    def front(a, b, size):
        """De los metros del módulo a un lado de la planta, visto desde fuera de izquierda a derecha."""
        (ax, ay), (bx, by) = local(a), local(b)
        length = math.hypot(bx - ax, by - ay)
        return Matrix.Translation((ax, ay, 0)) @ Matrix.Rotation(math.atan2(by - ay, bx - ax), 4, "Z") @ Matrix.Diagonal((length / size, 1, 1, 1)), length
    period, seen = d.PAV + d.WING, set()

    def add(name, make, matrix):
        put(name, matrix) if name in seen else define(name, make(), matrix)
        seen.add(name)
    west, _ = front(o, t, 4 * d.PAV + 3 * d.WING)
    east, _ = front((271.3, 74.5), (289.7, -85.6), 4 * d.PAV + 3 * d.WING)
    for side in (west, east):
        for i in range(4):
            add("pabellon", d.pavilion, side @ shift(period * i))
        for i in range(3):
            add("ala", d.wing, side @ shift(period * i + d.PAV))
    corner = d.DEEP
    for name, a, b, n in (("flanco_norte", (289.7, -85.6), o, 5), ("flanco_sur", t, (271.3, 74.5), 3)):
        (ax, ay), (bx, by) = local(a), local(b)
        length = math.hypot(bx - ax, by - ay)
        base = Matrix.Translation((ax, ay, 0)) @ Matrix.Rotation(math.atan2(by - ay, bx - ax), 4, "Z")
        step = (length - 2 * corner) / n
        for i in range(n):
            add(name, lambda: d.flank(name == "flanco_norte"), base @ shift(corner + step * i) @ Matrix.Diagonal((step / d.FIELD, 1, 1, 1)))
        # esquinas macizas bajo los pabellones
        add("esquina", d.corner, base)
        add("esquina", d.corner, base @ shift(length, mirror=True))
    for i in (1, 2):  # los cuerpos interiores van del pabellón de Whitehall a su pareja del río
        a = west @ Vector((period * i + d.PAV / 2, d.DEEP - .5, 0))
        b = east @ Vector((period * (3 - i) + d.PAV / 2, d.DEEP - .5, 0))
        run, n = (b - a).length, 2
        turn = Matrix.Translation(a) @ Matrix.Rotation(math.atan2(b.y - a.y, b.x - a.x), 4, "Z")
        for j in range(n):
            add("cuerpo", d.crest, turn @ shift(run * j / n, -(d.PAV - 1.2) / 2) @ Matrix.Diagonal((run / n / 21.6, 1, 1, 1)))
    ring, plan = [Vector(local(q)) for q in (o, t, (271.3, 74.5), (289.7, -85.6))], []
    for q, before, after in zip(ring, ring[-1:] + ring, ring[1:] + ring[:1]):  # planta metida hasta el retranqueo
        u, v = (q - before).normalized(), (after - q).normalized()
        plan.append(q + (v - u) * (d.RECESS + d.SETBACK + .1) / abs(u.cross(v)))
    rooms = [(period * i + d.PAV + 2, period * (i + 1) - 2, 13, 47 + 6 * (2 - i)) for i in range(3)]
    define("azoteas", d.decks(plan, rooms), shift())
    define("patio", d.forecourt(d.LENGTH), shift())


def banqueting_house(define, put):
    define("frente", banqueting.front(), shift())
    define("anexo", banqueting.annexe(), shift(-4.85, 5.3))


def horse_guards(define, put):
    """Simétrico respecto a X=C: cada pieza sur se refleja al norte."""
    c = hg.C
    define("centro", hg.centre(), shift(c - 6.15, 25.1))
    define("torrecilla", hg.turret(), shift(c, 37.2))
    west = lambda x, y: shift(x, y) @ Matrix.Rotation(math.pi, 4, "Z")  # noqa: E731
    define("frente_oeste", hg.rear(), west(c + 9.45, 47.8))
    # piezas simétricas del frente a la explanada: su borde norte y la línea de fachada
    for name, make, x, wide, y in (("torre_oeste", lambda: hg.tower(7.2, 7.1, True), 34.5, 7.2, 49.9), ("cuerpo_bajo", hg.lodge, 27.3, 16.8, 42.75), ("pabellon_oeste", hg.parade, 10.5, 13.1, 48.0)):
        define(name, make(), west(x, y))
        put(name, west(2 * c - x + wide, y))
    define("verja", hg.screen(), shift(c))
    for name, make, x, y in (("pabellon", hg.wing, 2.6, 0), ("galeria", hg.link, 10.3, 11.4), ("ala", hg.range_, 10.4, 20.7),
                             ("torre", hg.tower, 28.7, 20.7), ("garita", hg.sentry, c - 8.1, .3)):
        define(name, make(), shift(x, y))
        put(name, shift(2 * c - x, y, mirror=True))


def parliament(define, put):
    pw.palace(define, put)


def parliament_towers(define, put):
    pw.towers(define, put)


def westminster_hall(define, put):
    pw.westminster_hall(define, put)


def abbey(define, put):
    ab.abbey(define, put)


def st_margarets(define, put):
    sm.build(define, put)


treasury_south, treasury_west, treasury_towers, treasury_courts = goggs.south, goggs.west, goggs.towers, goggs.courts
westminster_bridge, foreign_office_rest, downing_street = bridge.build, fco_rest.build, downing.build
county_hall, old_war_office = county.build, war_office.build
st_thomas, st_thomas_modern = thomas.south_wing, thomas.modern
admiralty, citadel, admiralty_arch, admiralty_house = navy.build, bunker.build, arch.build, ripley.build
duck_island, blue_bridge = duck.build, blue.build
nelsons_column, trafalgar_square, national_gallery, st_martin = nelson.build, trafalgar.build, gallery.build, stmartin.build
canada_house, south_africa_house, dover_house, charing_cross = canada.build, southafrica.build, dover.build, charing.build
whitehall_north, whitehall_south = whitehall.build, gwydyr.build
hotel_metropole, hotel_victoria = metropole.build, victoria_hotel.build
whitehall_22, hotel_scotland_yard = kirkland.build, scotland_yard.build
liberal_club = liberal.build
whitehall_court = court.build
hungerford = crossing.build
embankment_place, station_hotel, eleanor_cross = offices.build, station.build, eleanor.build
embankment_station, playhouse = underground.build, theatre.build
west_strand = nash.build
buckingham_palace, buckingham_ranges, victoria_memorial = buckingham.build, buckingham.build_ranges, victoria.build

# caliza de Anston, más dorada que la de Portland; el sillar medieval es más claro
HONEY = {STONE: (1, .78, .51), WALL: (1, .82, .60), RUSTIC: (1, .80, .56)}
GOGGS = ("treasury_south", "treasury_west", "treasury_towers", "treasury_courts", "foreign_office_rest")
PALACE = ("buckingham_palace", "buckingham_ranges")
AREAS = {**{name: (-20, 120, -30, 240) for name in GOGGS}, "westminster_bridge": (-20, 270, -40, 40), "blue_bridge": (-10, 55, -12, 12), **{name: (-70, 180, -60, 190) for name in PALACE}, "victoria_memorial": (-40, 40, -40, 40), "nelsons_column": (-60, 60, -60, 60), "trafalgar_square": (-62, 62, -62, 105), "national_gallery": (-125, 75, 80, 215), "st_martin": (75, 150, 65, 125), "canada_house": (-135, -60, 5, 80), "south_africa_house": (70, 158, 5, 70), "dover_house": (-10, 50, -10, 55), "charing_cross": (-45, 100, -45, 70), "whitehall_north": (-90, 90, -90, 70), "whitehall_south": (-75, 65, -90, 85), "hotel_metropole": (-60, 75, -50, 50), "hotel_victoria": (-65, 60, -50, 45), "whitehall_22": (-45, 35, -45, 45), "hotel_scotland_yard": (-45, 45, -45, 50), "liberal_club": (-45, 60, -50, 50), "whitehall_court": (-45, 60, -80, 75), "hungerford": (-110, 370, -65, 40), "embankment_place": (-25, 95, -25, 200), "station_hotel": (-25, 95, -30, 85), "eleanor_cross": (-6, 6, -6, 6), "embankment_station": (-12, 42, -18, 40), "playhouse": (-18, 52, -14, 32), "west_strand": (-70, 75, -60, 60), "admiralty": (-60, 110, -40, 130), "citadel": (-30, 70, -20, 120), "admiralty_arch": (-65, 75, -45, 55), "admiralty_house": (55, 130, -35, 80), "downing_street": (-10, 150, -40, 60), "county_hall": (0, 140, -130, 116), "old_war_office": (15, 170, 5, 150), "st_thomas": (-50, 70, -250, 85), "st_thomas_modern": (-10, 175, -45, 240), "duck_island": (-25, 35, -20, 40), "parliament": (-20, 160, -270, 60), "parliament_towers": (-20, 160, -270, 60), "westminster_hall": (-40, 80, -140, 40), "abbey": (-20, 190, -70, 60), "st_margarets": (-20, 70, -40, 40)}
GREY = {STONE: (1, .92, .77), WALL: (1, .88, .70), RUSTIC: (1, .88, .70)}  # caliza de Reigate y Portland, remendada

WHITE = {STONE: (1, .97, .90), WALL: (1, .95, .86), RUSTIC: (1, .95, .86)}  # caliza de Portland
PORTLAND = {STONE: (.92, .90, .84), WALL: (.90, .87, .80), "ladrillo_gris": (.94, .68, .42)}
TONES = {"west_strand": {"estuco": (1.0, .93, .80)}, "embankment_station": {STONE: (.88, .86, .80), "ladrillo_rojo": (.56, .27, .19), "panel_azul": (.22, .27, .42)}, "playhouse": {STONE: (.90, .87, .79), RUSTIC: (.86, .83, .75), WALL: (.89, .86, .78), "ladrillo_gris": (.80, .64, .44), "ladrillo_rojo": (.62, .27, .17)},
         "embankment_place": {STONE: (.88, .87, .82), WALL: (.80, .71, .58), "ladrillo_rojo": (.62, .235, .15), "verdin": (.62, 1.0, .98), "panel_gris": (.62, .61, .58)}, "station_hotel": {STONE: (.90, .86, .76), RUSTIC: (.86, .81, .70), WALL: (.86, .81, .70), "ladrillo_gris": (.95, .60, .32), "estuco": (.86, .85, .80)}, "eleanor_cross": {STONE: (.70, .66, .58), "arenisca": (.62, .36, .28)},
         "admiralty_arch": WHITE, "whitehall_north": PORTLAND, "whitehall_south": PORTLAND, "hotel_metropole": PORTLAND, "hotel_victoria": PORTLAND, "liberal_club": PORTLAND, "whitehall_court": PORTLAND, "hungerford": {STONE: (.80, .78, .72), "verde_puente": (.92, .62, .80), "panel_gris": (.72, .70, .66), "ladrillo_rojo": (.62, .235, .15)}, "whitehall_22": {**PORTLAND, "ladrillo_rojo": (.55, .235, .16)}, "hotel_scotland_yard": {**PORTLAND, "ladrillo_rojo": (.60, .20, .12), "ladrillo_negro": (.30, .20, .145)}, "nelsons_column": {STONE: (.80, .76, .69), WALL: (.76, .73, .67)}, "national_gallery": {STONE: (.86, .82, .75), WALL: (.82, .77, .69)}, "st_martin": {STONE: (.84, .81, .74), WALL: (.80, .76, .68)}, "canada_house": {STONE: (.86, .78, .64), WALL: (.84, .74, .59), "piedra_bath": (.84, .82, .76)}, "south_africa_house": {STONE: (.88, .86, .80), WALL: (.86, .83, .76)}, "charing_cross": {STONE: (.90, .85, .74), WALL: (.87, .80, .68)}, "dover_house": {"enredadera": (.27, .40, .13), STONE: (.92, .88, .80), WALL: (.90, .85, .75), "ladrillo_gris": (1.0, .86, .58)}, "trafalgar_square": {STONE: (.84, .81, .75), WALL: (.82, .78, .71), "piedra_bath": (.92, .74, .47)}, "admiralty_house": {**WHITE, "ladrillo_gris": (1.0, .86, .58), "ladrillo_negro": (.95, .72, .5)}, "admiralty": {**WHITE, BRICK: TINTS[BRICK]}, "citadel": {STONE: (.62, .52, .39), "enredadera": (.27, .40, .13), RUSTIC: (.5, .45, .37)}, **{name: {} for name in GOGGS}, "victoria_memorial": {STONE: (1, .98, .94), WALL: (1, .98, .94)}, "buckingham_palace": WHITE, "buckingham_ranges": TINTS, "blue_bridge": {STONE: (.93, .96, 1)}, "westminster_bridge": {STONE: (.62, .63, .64), WALL: (.55, .56, .57)}, "abbey": GREY, "st_margarets": WHITE, "downing_street": TINTS, "duck_island": TINTS, "county_hall": {**WHITE, "teja": TINTS["teja"]}, "old_war_office": WHITE, "st_thomas": {**WHITE, BRICK: TINTS[BRICK]}, "st_thomas_modern": {**WHITE, "terracota_roja": TINTS["terracota_roja"]}}


def build(kind, textures, out, far, samples):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    Detail.far = Mesh.flat_blocks = far
    mats, col, made = materials(textures, (*STONES, *(("ladrillo_rojo", "ladrillo_negro", "ladrillo_gris") if kind in ("downing_street", "admiralty_house", "whitehall_north", "whitehall_south", "hotel_metropole", "hotel_victoria", "whitehall_22", "hotel_scotland_yard", "liberal_club", "whitehall_court") else ("teja",) if kind in ("county_hall", "duck_island") else ("ladrillo_rojo", "ladrillo_gris") if kind in ("station_hotel", "playhouse") else ("arenisca",) if kind == "eleanor_cross" else (BRICK,) if kind in ("st_thomas", "hungerford", "embankment_place", "embankment_station") else ("piedra_bath",) if kind == "buckingham_ranges" else ("losa", "granito_claro", "piedra_bath") if kind in ("trafalgar_square", "national_gallery", "st_martin", "canada_house", "south_africa_house") else ("terracota_roja",) if kind == "st_thomas_modern" else (BRICK,) if kind == "admiralty" else ("enredadera", "ladrillo_gris", "losa") if kind == "dover_house" else ("enredadera",) if kind == "citadel" else ()), "pizarra")), bpy.context.scene.collection, {}

    def define(name, m, matrix):
        made[name] = [place(f"{name}_0", m.data(name, mats), col, matrix)]

    def put(name, matrix):
        made[name].append(place(f"{name}_{len(made[name])}", made[name][0].data, col, matrix))
    globals()[kind](define, put)
    report(made)
    bake(made, samples, TONES.get(kind, HONEY) if kind in AREAS else (1, 1, 1), AREAS.get(kind, (-60, 220, -60, 130)), {STONE, WALL, "ladrillo_rojo", "ladrillo_negro"})
    name = "lod1" if far else "lod0"
    if not far:
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.file.pack_all()
        bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(os.path.join(out, f"{kind}.blend")), compress=True)
    bpy.ops.export_scene.gltf(filepath=os.path.join(out, f"{name}.glb"), export_format="GLB", export_tangents=False,
                              export_vertex_color="ACTIVE", export_all_vertex_colors=False, export_yup=True, export_image_format="AUTO" if kind == "citadel" and not far else "NONE")


def main():
    textures, out, kind, *fast = sys.argv[sys.argv.index("--") + 1:]
    os.makedirs(out, exist_ok=True)
    build(kind, textures, out, False, 6 if fast else 40)
    if not fast:
        build(kind, textures, out, True, 24)


if __name__ == "__main__":
    main()
