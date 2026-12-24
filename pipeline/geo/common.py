"""Rutas, zona piloto y descarga prudente, comunes al procesado geográfico."""
import datetime
import http.client
import json
import pathlib
import time
import urllib.error
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "raw"  # no se sube a Git
PILOT = (529_800, 179_500, 530_400, 180_700)  # Trafalgar–Parliament Square, EPSG:27700
AGENT = "LondonBusSimulator-pipeline/0.1"


def fetch(url, data=None, headers=None, timeout=90):
    """Una petición; ante 429/503 o un corte espera y repite como mucho dos veces."""
    for attempt in range(3):
        request = urllib.request.Request(url, data=data, headers={"User-Agent": AGENT, **(headers or {})})
        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                return response.read()
        except urllib.error.HTTPError as error:
            if error.code not in (429, 503) or attempt == 2:
                raise
        except (http.client.IncompleteRead, ConnectionError, TimeoutError):
            if attempt == 2:
                raise
        time.sleep(20 * (attempt + 1))


def record(path, **info):
    """Guarda junto al dato su origen y la fecha de descarga."""
    info["downloaded"] = datetime.date.today().isoformat()
    path.with_name(path.name + ".source.json").write_text(json.dumps(info, indent=2, ensure_ascii=False))
