"""Descarga recorridos, paradas y horarios de las cuatro líneas desde la API de TfL.

Uso: python fetch_tfl.py [--permitir-festivos]
Se niega en periodos de horario especial (Navidad) y si la validez publicada es de un solo día.
"""
import datetime
import json
import sys

from common import RAW, fetch, record

LINES = ("24", "29", "139", "17")
API = "https://api.tfl.gov.uk/Line"


def special_period(day):
    return (day.month, day.day) >= (12, 19) or (day.month, day.day) <= (1, 10)


def one_day_sections(route):
    return [s["name"] for s in route["routeSections"] if s["validFrom"][:10] == s["validTo"][:10]]


def main():
    today = datetime.date.today()
    force = "--permitir-festivos" in sys.argv
    if special_period(today) and not force:
        sys.exit(f"{today}: periodo navideño, los horarios no son los habituales. Repite a partir del 11 de enero.")
    out = RAW / "tfl" / today.isoformat()
    out.mkdir(parents=True, exist_ok=True)

    def save(name, url):
        data = json.loads(fetch(url))
        (out / f"{name}.json").write_text(json.dumps(data, ensure_ascii=False))
        return data

    for line in LINES:
        route = save(f"{line}-route", f"{API}/{line}/Route?serviceTypes=Regular")
        if (odd := one_day_sections(route)) and not force:
            sys.exit(f"Línea {line}: horario válido un solo día ({odd}). No se toma como normal.")
        for direction in ("outbound", "inbound"):
            sequence = save(f"{line}-{direction}", f"{API}/{line}/Route/Sequence/{direction}?serviceTypes=Regular")
            stops = sequence["orderedLineRoutes"][0]["naptanIds"]
            timetable = save(f"{line}-{direction}-timetable", f"{API}/{line}/Timetable/{stops[0]}?direction={direction}")
            names = [s["name"] for s in timetable["timetable"]["routes"][0]["schedules"]]
            print(line, direction, len(stops), "paradas; horarios:", ", ".join(names))
    record(out / "tfl", url=API, license="LicenseRef-TfL-Open-Data", attribution="Powered by TfL Open Data")


if __name__ == "__main__":
    main()
