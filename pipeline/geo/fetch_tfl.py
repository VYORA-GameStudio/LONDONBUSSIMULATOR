"""Descarga recorridos, paradas y horarios de las cuatro líneas y decide si representan una semana normal.

Uso: python fetch_tfl.py [--solo-prueba]
Se niega si hay Navidad o un festivo inglés cerca, y descarta la descarga entera si alguna línea falla o no
trae horario de laborable, sábado y domingo. --solo-prueba guarda igualmente, en una carpeta «prueba-…».
"""
import csv
import datetime
import json
import re
import shutil
import sys
import zoneinfo

from pyproj import Transformer

from common import RAW, fetch, record

LINES = ("24", "29", "139", "17")
API = "https://api.tfl.gov.uk/Line"
HOLIDAYS = "https://www.gov.uk/bank-holidays.json"
MARGIN = 7  # días a cada lado de un festivo
WEEK = {"laborable": r"monday|weekday|mon\b|friday", "sábado": r"saturday|\bsat\b", "domingo": r"sunday|\bsun\b"}


def reason_not_normal(day, holidays):
    """Motivo por el que ese día no representa una semana normal, o None. Fechas en datetime.date."""
    if (day.month, day.day) >= (12, 18) or (day.month, day.day) <= (1, 10):
        return "periodo navideño"
    if not any(h.year == day.year for h in holidays):
        return f"gov.uk no publica los festivos de {day.year}"
    near = [h.isoformat() for h in holidays if abs((h - day).days) <= MARGIN]
    return f"festivo cercano: {near[0]}" if near else None


def missing_days(schedules):
    """Tipos de día que faltan. «Daily» no basta: es lo que TfL publica también en días especiales."""
    text = " ; ".join(schedules).lower()
    return [day for day, pattern in WEEK.items() if not re.search(pattern, text)]


def check_line(line, route, timetables):
    problems = [f"{line}: recorrido válido un solo día ({s['name']})" for s in route["routeSections"] if s["validFrom"][:10] == s["validTo"][:10]]
    for direction, timetable in timetables.items():
        for number, r in enumerate(timetable["timetable"]["routes"], 1):
            names = [s["name"] for s in r["schedules"]]
            if lacking := missing_days(names):
                problems.append(f"{line} {direction}, horario {number} ({', '.join(names)}): falta {', '.join(lacking)}")
    return problems


def stops_csv(folder, path):
    """Paradas en orden de las cuatro líneas, con coordenadas WGS84 y EPSG:27700."""
    to_bng = Transformer.from_crs(4326, 27700, always_xy=True)
    with path.open("w", newline="", encoding="utf-8") as f:
        out = csv.writer(f, lineterminator="\n")
        out.writerow("linea sentido orden naptan nombre indicador lat lon bng_e bng_n".split())
        for line in LINES:
            for direction in ("outbound", "inbound"):
                data = json.loads((folder / f"{line}-{direction}.json").read_text())
                stops = {s["id"]: s for q in data["stopPointSequences"] for s in q["stopPoint"]}
                for order, code in enumerate(data["orderedLineRoutes"][0]["naptanIds"], 1):
                    s = stops[code]
                    e, n = to_bng.transform(s["lon"], s["lat"])
                    out.writerow([line, direction, order, code, s["name"], s.get("stopLetter", ""), s["lat"], s["lon"], round(e, 1), round(n, 1)])


def main():
    trial = "--solo-prueba" in sys.argv
    today = datetime.datetime.now(zoneinfo.ZoneInfo("Europe/London")).date()
    events = json.loads(fetch(HOLIDAYS))["england-and-wales"]["events"]
    reason = reason_not_normal(today, [datetime.date.fromisoformat(e["date"]) for e in events])
    if reason and not trial:
        sys.exit(f"{today}: {reason}. Estos horarios no servirían como semana normal.")
    final = RAW / "tfl" / (f"prueba-{today}" if trial else str(today))
    work = final.with_name(final.name + ".part")
    shutil.rmtree(work, ignore_errors=True)
    work.mkdir(parents=True)

    def save(name, url):
        data = json.loads(fetch(url))
        (work / f"{name}.json").write_text(json.dumps(data, ensure_ascii=False))
        return data

    problems = [reason] if reason else []
    for line in LINES:
        route = save(f"{line}-route", f"{API}/{line}/Route?serviceTypes=Regular")
        timetables = {}
        for direction in ("outbound", "inbound"):
            sequence = save(f"{line}-{direction}", f"{API}/{line}/Route/Sequence/{direction}?serviceTypes=Regular")
            stops = sequence["orderedLineRoutes"][0]["naptanIds"]
            timetables[direction] = save(f"{line}-{direction}-timetable", f"{API}/{line}/Timetable/{stops[0]}?direction={direction}")
            print(line, direction, len(stops), "paradas")
        problems += check_line(line, route, timetables)
    if problems:
        print("No representa una semana normal:", *problems, sep="\n  ")
        if not trial:
            shutil.rmtree(work)
            sys.exit("Descarga descartada.")
    stops_csv(work, work / "paradas.csv")
    record(work / "tfl", url=API, license="LicenseRef-TfL-Open-Data", attribution="Powered by TfL Open Data", normalWeek=not problems)
    shutil.rmtree(final, ignore_errors=True)
    work.rename(final)
    print("Guardado en", final)


if __name__ == "__main__":
    main()
