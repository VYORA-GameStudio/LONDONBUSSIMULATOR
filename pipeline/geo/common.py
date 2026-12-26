"""Rutas, zona piloto y descarga prudente, comunes al procesado geográfico."""
import datetime
import http.client
import json
import pathlib
import sys
import time
import urllib.error
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "raw"  # no se sube a Git
# Zonas en EPSG:27700: oeste, sur, este, norte. «piloto» incluye entero el Palacio de Westminster.
ZONES = {"piloto": (529_800, 179_300, 530_400, 180_700),
         "westminster": (529_000, 179_150, 530_800, 180_800)}  # añade St James's Park, el Támesis, el puente, la orilla de Lambeth y Trafalgar Square
AGENT = "LondonBusSimulator-pipeline/0.1"
RETRY = (404, 429, 500, 502, 503, 504)  # el servicio LiDAR da 404 pasajeros en teselas que existen


def zone(argv):
    """Zona elegida con --zona NOMBRE (por defecto, piloto): nombre y límites."""
    name = argv[argv.index("--zona") + 1] if "--zona" in argv else "piloto"
    if name not in ZONES:
        raise SystemExit(f"Zona desconocida: {name}. Hay: {', '.join(ZONES)}")
    return name, ZONES[name]


def fetch(url, data=None, headers=None, timeout=90, attempts=4, wait=15):
    """Una petición; ante errores pasajeros o cortes espera cada vez más y repite."""
    for attempt in range(1, attempts + 1):
        delay = wait * attempt
        try:
            request = urllib.request.Request(url, data=data, headers={"User-Agent": AGENT, **(headers or {})})
            with urllib.request.urlopen(request, timeout=timeout) as response:
                return response.read()
        except urllib.error.HTTPError as error:
            if error.code not in RETRY or attempt == attempts:
                raise
            after = error.headers.get("Retry-After", "") if error.headers else ""
            reason = f"HTTP {error.code}"
            delay = min(300, max(delay, int(after))) if after.isdigit() else delay
        except (http.client.HTTPException, OSError) as error:  # URLError es OSError
            if attempt == attempts:
                raise
            reason = repr(error)
        print(f"  intento {attempt} de {attempts}: {reason}; espera {delay} s", file=sys.stderr, flush=True)
        time.sleep(delay)


def write(path, data):
    """Escritura atómica: o queda el fichero entero o no queda."""
    path.parent.mkdir(parents=True, exist_ok=True)
    part = path.with_name(path.name + ".part")
    try:
        part.write_bytes(data)
        part.replace(path)
    finally:
        part.unlink(missing_ok=True)


def record(path, **info):
    """Guarda junto al dato su origen y la fecha de descarga."""
    info["downloaded"] = datetime.date.today().isoformat()
    path.with_name(path.name + ".source.json").write_text(json.dumps(info, indent=2, ensure_ascii=False))
