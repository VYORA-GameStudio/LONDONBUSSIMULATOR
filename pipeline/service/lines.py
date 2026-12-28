"""Líneas 24, 29, 139 y 17: paradas en orden y trazado dentro de la zona, de la API abierta de TfL.

  python pipeline/service/lines.py [carpeta con las respuestas ya descargadas]

Escribe assets-src/service/lines.json. No necesita clave ni pago.
"""
import json
import math
import re
import sys
import urllib.request
from pathlib import Path

import numpy as np
from pyproj import Transformer

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "assets-src" / "service" / "lines.json"
LINES = ("24", "29", "139", "17")
BNG = Transformer.from_crs(4326, 27700, always_xy=True)

SHORT = {"Stn": "Station", "Sq": "Square", "Rd": "Road", "Gdns": "Gardens", "Grd": "Ground", "H M": "HM", "Waes": "WAES"}


def tidy(name):
    """Nombre completo, sin abreviaturas ni espacios dobles."""
    name = re.sub(r"Cannon St\b", "Cannon Street", name)
    for a, b in SHORT.items():
        name = re.sub(rf"\b{a}\b", b, name)
    return " / ".join(re.sub(r"\s+", " ", p).strip() for p in name.split("/"))


def fetch(line, way, cache):
    file = cache and cache / f"{line}-{way}.json"
    if file and file.exists():
        return json.loads(file.read_text())
    with urllib.request.urlopen(f"https://api.tfl.gov.uk/Line/{line}/Route/Sequence/{way}?serviceTypes=Regular", timeout=30) as r:
        return json.load(r)


def scene(lon, lat):
    e, n = BNG.transform(lon, lat)
    return round(e - 530000, 1), round(180000 - n, 1)


def point(path, at, d):
    i = max(0, min(len(path) - 2, int(np.searchsorted(at, d)) - 1))
    t = (d - at[i]) / ((at[i + 1] - at[i]) or 1)
    return [round(float(a + t * (b - a)), 1) for a, b in zip(path[i], path[i + 1])]


def within(sector, p, margin):
    """Dentro de lo modelado, con ese margen por los cuatro lados."""
    x0, z0, x1, z1 = sector["bounds"]
    ring = sector["outline"]

    def on(x, z):
        hit = False
        for (ax, az), (bx, bz) in zip(ring, ring[1:] + ring[:1]):
            if (az > z) != (bz > z) and x < (bx - ax) * (z - az) / (bz - az) + ax:
                hit = not hit
        return hit and x0 < x < x1 and z0 < z < z1

    return all(on(p[0] + a, p[1] + b) for a, b in ((-margin, 0), (margin, 0), (0, -margin), (0, margin)))


def main():
    cache = Path(sys.argv[1]) if len(sys.argv) > 1 else None
    sector = json.loads((ROOT / "assets-src/sectors/parliament-street.json").read_text())
    services = []
    for line in LINES:
        for way in ("outbound", "inbound"):
            data = fetch(line, way, cache)
            path = [scene(*q) for q in json.loads(data["lineStrings"][0])[0]]
            at = [0.0]
            for a, b in zip(path, path[1:]):
                at.append(at[-1] + math.dist(a, b))
            stops, last = [], 0
            for s in data["stopPointSequences"][0]["stopPoint"]:
                p = scene(s["lon"], s["lat"])
                best = (1e9, 0.0, 0)
                for i in range(last, len(path) - 1):  # la parada, sobre el trazado y siempre después de la anterior
                    (ax, az), (bx, bz) = path[i], path[i + 1]
                    d2 = (bx - ax) ** 2 + (bz - az) ** 2 or 1
                    t = min(1, max(0, ((p[0] - ax) * (bx - ax) + (p[1] - az) * (bz - az)) / d2))
                    d = math.dist(p, (ax + t * (bx - ax), az + t * (bz - az)))
                    if d < best[0] - 0.5 and (at[i] + t * (at[i + 1] - at[i])) - (stops[-1]["along"] if stops else 0) < 2500:
                        best = (d, at[i] + t * (at[i + 1] - at[i]), i)
                last = best[2]
                stops.append({"id": s["id"], "name": tidy(s["name"]), **({"letter": s["stopLetter"]} if re.fullmatch(r"[A-Z]{1,2}\d?", s.get("stopLetter", "")) else {}), "at": p, "along": round(best[1], 1)})
            for q in stops:
                if within(sector, q["at"], 14):
                    q["zone"] = True
            # tramo del trazado que cae en lo modelado, de cuatro en cuatro metros en los extremos
            walk = [a for a in np.arange(0, at[-1], 4) if within(sector, point(path, at, a), 6)]
            part = None
            if walk:
                a, b = walk[0], walk[-1]
                inner = [p for p, d in zip(path, at) if a < d < b]
                part = {"from": round(float(a), 1), "points": [point(path, at, a), *inner, point(path, at, b)]}
            services.append({"line": line, "way": way, "to": stops[-1]["name"], "stops": stops, "path": part})
            print(line, way, len(stops), "paradas;", sum("zone" in s for s in stops), "en la zona;", round(at[-1] / 1000, 1), "km")
    OUT.write_text(json.dumps({"checkedOn": "2026-12-27", "source": "Powered by TfL Open Data", "services": services}, ensure_ascii=False, separators=(",", ":")) + "\n")


if __name__ == "__main__":
    main()
