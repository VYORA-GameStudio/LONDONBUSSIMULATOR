"""Pruebas sin red: servidor simulado para los fallos de descarga, y reglas de fechas y alturas."""
import ast
import contextlib
import datetime
import email.message
import io
import json
import math
import pathlib
import sys
import tempfile
import unittest
import urllib.error
import zipfile
from unittest import mock

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import building_heights
import charing_cross
import common
import fetch_lidar
import fetch_tfl
import hungerford


def http_error(code):
    return urllib.error.HTTPError("u", code, "x", email.message.Message(), None)


def tile(content=b"datos"):
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as z:
        z.writestr("a.tif", content)
    return buffer.getvalue()


class Fetch(unittest.TestCase):
    def attempts(self, *answers):
        with mock.patch("urllib.request.urlopen", side_effect=answers) as opened, mock.patch("time.sleep"):
            try:
                return common.fetch("http://x"), opened.call_count
            except OSError as error:
                return error, opened.call_count

    def test_repite_los_errores_pasajeros(self):
        for failure in (*map(http_error, common.RETRY), urllib.error.URLError("dns"), TimeoutError(), ConnectionResetError()):
            with self.subTest(failure=failure):
                self.assertEqual(self.attempts(failure, io.BytesIO(b"ok")), (b"ok", 2))

    def test_no_insiste_si_es_definitivo_ni_sin_fin(self):
        self.assertEqual(self.attempts(http_error(403))[1], 1)
        self.assertEqual(self.attempts(*[http_error(502)] * 9)[1], 4)


class Lidar(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = pathlib.Path(folder.name)
        self.expected = [(p, t) for p in fetch_lidar.PRODUCTS for t in fetch_lidar.tile_names(common.ZONES["piloto"])]

    def run_with(self, tiles, *flags):
        """Ejecuta el descargador; `tiles` da la respuesta de cada tesela. Devuelve (mensaje de error o None, salida)."""
        def fetch(url, *_):
            if url.endswith("/search"):
                return json.dumps({"results": [{"product": {"id": p}, "tile": {"id": t}, "year": {"id": "2022"}, "resolution": {"id": "1"},
                                                "uri": f"{p}/{t}"} for (p, t) in tiles]}).encode()
            data = tiles[tuple(url.split("/"))]
            if isinstance(data, Exception):
                raise data
            return data
        out = io.StringIO()
        with (mock.patch.object(fetch_lidar, "RAW", self.root), mock.patch.object(fetch_lidar, "MANIFESTS", self.root / "m"),
              mock.patch.object(fetch_lidar, "fetch", fetch), mock.patch("time.sleep"),
              mock.patch.object(sys, "argv", ["x", *flags]), contextlib.redirect_stdout(out)):
            try:
                fetch_lidar.main()
            except SystemExit as stop:
                return str(stop), out.getvalue()
        return None, out.getvalue()

    def test_teselas_esperadas(self):
        self.assertEqual(fetch_lidar.tile_names(common.ZONES["piloto"]), ["TQ2575", "TQ2580", "TQ3075", "TQ3080"])
        self.assertEqual(fetch_lidar.tile_names((530_000, 180_000, 535_000, 185_000)), ["TQ3080"])

    def test_completa_reanuda_y_detecta_cambios(self):
        tiles = {k: tile() for k in self.expected}
        self.assertIsNone(self.run_with(tiles, "--fijar")[0])
        error, out = self.run_with(tiles)
        self.assertIsNone(error)
        self.assertIn("8 de 8", out)
        next((self.root / "lidar").glob("*.zip")).write_bytes(tile(b"otros"))
        self.assertIn("no coincide con el manifiesto", self.run_with(tiles)[0])

    def test_un_fallo_no_detiene_al_resto_y_siempre_acaba_en_error(self):
        first = self.expected[0]
        for bad in (None, http_error(404), tile()[:40], b"<html>", b"PK\x03\x04roto"):
            with self.subTest(bad=bad):
                tiles = {k: tile() for k in self.expected}
                if bad is None:
                    del tiles[first]
                else:
                    tiles[first] = bad
                error, out = self.run_with(tiles, "--fijar")
                self.assertIn("1 problema", error)
                self.assertIn("7 de 8", out)
                self.assertFalse((self.root / "m").exists())
                self.assertEqual(len(list((self.root / "lidar").glob("*.zip"))), 7)

    def test_escritura_interrumpida_no_deja_restos(self):
        path = self.root / "a.zip"
        with mock.patch.object(pathlib.Path, "replace", side_effect=OSError("disco lleno")), self.assertRaises(OSError):
            common.write(path, b"x")
        self.assertEqual(list(self.root.iterdir()), [])


class Tfl(unittest.TestCase):
    def test_fechas(self):
        d = datetime.date
        holidays = [d(2027, 1, 1), d(2027, 3, 26), d(2027, 3, 29), d(2027, 5, 3)]
        for day in (d(2026, 12, 24), d(2027, 1, 10), d(2027, 3, 20), d(2027, 5, 10), d(2028, 2, 1)):
            self.assertIsNotNone(fetch_tfl.reason_not_normal(day, holidays), day)
        for day in (d(2027, 1, 11), d(2027, 2, 9), d(2027, 5, 11)):
            self.assertIsNone(fetch_tfl.reason_not_normal(day, holidays), day)

    def test_tipos_de_dia(self):
        self.assertEqual(fetch_tfl.missing_days(["Daily"]), ["laborable", "sábado", "domingo"])
        self.assertEqual(fetch_tfl.missing_days(["Monday to Friday", "Saturday", "Sunday"]), [])
        self.assertEqual(fetch_tfl.missing_days(["Monday to Thursday", "Friday", "Saturday"]), ["domingo"])


class Heights(unittest.TestCase):
    def test_clasifica(self):
        self.assertEqual(building_heights.classify(np.full(100, 20.0)), ("fiable", 20, 20))
        self.assertEqual(building_heights.classify(np.r_[np.zeros(85), np.full(15, 7.5)])[0], "dudoso")  # construido tras el vuelo
        self.assertEqual(building_heights.classify(np.r_[np.full(80, 12.0), np.full(20, 65.0)])[0], "dudoso")  # grúa o torre
        self.assertEqual(building_heights.classify(np.zeros(100))[0], "sin_dato")
        self.assertEqual(building_heights.classify(np.full(100, np.nan))[0], "sin_dato")


class Sector(unittest.TestCase):
    def test_separadores_del_carril_bici(self):
        """Puente de Westminster y Embankment: medio metro de ancho que un suavizado de la calzada puede borrar."""
        path = pathlib.Path(__file__).resolve().parents[3] / "assets-src" / "sectors" / "parliament-street.json"
        length = 0
        for block in json.loads(path.read_text())["blocks"]:
            sides = list(zip(block["outline"], block["outline"][1:] + block["outline"][:1]))
            area, border = abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in sides)) / 2, sum(math.dist(a, b) for a, b in sides)
            if 2 * area / border < .6:
                length += border / 2
        self.assertGreater(length, 550)

    def test_pasarelas_como_el_modelo(self):
        """El suelo pisable de las pasarelas y sus escaleras usa los mismos números que el modelo de Blender."""
        source = (pathlib.Path(__file__).resolve().parents[2] / "blender" / "city" / "hungerford.py").read_text()
        values = {t.id: n.value for n in ast.parse(source).body if isinstance(n, ast.Assign) for t in n.targets if isinstance(t, ast.Name)}
        self.assertEqual(list(ast.literal_eval(values["STAIRS"]).values()), hungerford.STAIRS)
        self.assertEqual(ast.literal_eval(values["FLIGHTS"]), hungerford.FLIGHTS)
        for n in ast.parse(source).body:
            if isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Tuple) and isinstance(n.value, ast.Tuple):
                values.update(zip([q.id for q in n.targets[0].elts], n.value.elts))
        for name in ("DECK", "UP", "DOWN", "HALF"):
            self.assertEqual(ast.literal_eval(values[name]), getattr(hungerford, name))

    def test_estacion_como_el_modelo(self):
        """El ancho del hotel es el mismo en los datos y en Blender, y la cruz queda delante de él."""
        source = (pathlib.Path(__file__).resolve().parents[2] / "blender" / "city" / "station_hotel.py").read_text()
        names = next(n for n in ast.parse(source).body if isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Tuple) and n.targets[0].elts[0].id == "WIDTH")
        self.assertEqual(ast.literal_eval(names.value)[0], charing_cross.WIDTH)
        u, v = charing_cross.CROSS
        self.assertTrue(0 < u < charing_cross.WIDTH and v < 0)


if __name__ == "__main__":
    unittest.main()
