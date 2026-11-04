"""Zapisuje publiczną inwentaryzację ZTP dla przystanków demonstracyjnych.

To sonda badawcza: zapisuje kandydatów i odległości, nie zmienia konfiguracji
Unity ani nie deklaruje historycznej zgodności wyposażenia z dniem replayu.
"""

import argparse
import json
import logging
import math
from datetime import UTC, datetime
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[2]
SERVICE = (
    "https://services-eu1.arcgis.com/svTzSt3AvH7sK6q9/arcgis/rest/services/"
    "Przystanki_Komunikacji_Miejskiej_w_Krakowie/FeatureServer/0"
)
FIELDS = (
    "OBJECTID,kod_busman,Nazwa_przystanku_nr,Typ_przystanku,"
    "Geometria_przystanku,Nawierzchnia_peronu,Pasy_medialne,"
    "Krawężnik_peronowy,Wiata_liczba,Ławki_poza_wiatą,"
    "Kosze_przystankowe,Kosz_inny,Ławki_inne_poza_wiatą,"
    "Gablota_rozkładowa,Dodatkowa_gablota,Gablota_na_mapy,Skrzynka_rozkładowa,Inne_konstukcje,"
    "EditDate,validFrom,validUntil"
)
EARTH_R = 6_371_000
log = logging.getLogger(__name__)


def _targets(network_path, models_path):
    network = json.loads(network_path.read_text(encoding="utf-8"))
    models = json.loads(models_path.read_text(encoding="utf-8"))
    variants = {s["stop_id"]: s["variant"] for s in models["stops"]}
    origin = network["meta"]["origin"]
    targets = []
    for stop in network["stops"]:
        if stop["stop_id"] not in variants:
            continue
        targets.append(
            stop
            | {
                "lat": origin["lat"] + math.degrees(stop["z"] / EARTH_R),
                "lon": origin["lon"]
                + math.degrees(
                    stop["x"] / (EARTH_R * math.cos(math.radians(origin["lat"])))
                ),
                "demo_variant": variants[stop["stop_id"]],
            }
        )
    if len(targets) != len(variants):
        raise ValueError("Nie wszystkie przystanki demonstracyjne są w sieci")
    return targets


def _distance(stop, feature):
    # Ta sama lokalna aproksymacja co w eksporcie Unity; wynik w metrach.
    dx = (
        math.radians(feature["geometry"]["x"] - stop["lon"])
        * EARTH_R
        * math.cos(math.radians(stop["lat"]))
    )
    dy = math.radians(feature["geometry"]["y"] - stop["lat"]) * EARTH_R
    return math.hypot(dx, dy)


def main():
    """Pobiera kandydatów ZTP i zapisuje surową odpowiedź oraz opis dopasowania."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument(
        "--network",
        type=Path,
        default=ROOT / "unity/Assets/StreamingAssets/data/network.json",
    )
    parser.add_argument(
        "--models",
        type=Path,
        default=ROOT / "unity/Assets/Resources/CityModels/stop_models.json",
    )
    args = parser.parse_args()
    targets = _targets(args.network, args.models)
    # Ucieczka apostrofów dotyczy literałów SQL, urlencode koduje całe zapytanie URL.
    names = sorted({s["name"].replace("'", "''") for s in targets})
    where = " OR ".join(f"Nazwa_przystanku_nr LIKE '{name}%'" for name in names)
    query = (
        SERVICE
        + "/query?"
        + urlencode(
            {
                "f": "json",
                "where": where,
                "outFields": FIELDS,
                "outSR": 4326,
                "returnGeometry": "true",
            }
        )
    )
    request = Request(
        query, headers={"User-Agent": "KrakbusReferenceAudit/0.1 (student research)"}
    )
    with urlopen(request, timeout=25) as response:
        raw = json.load(response)
    if "error" in raw:
        raise RuntimeError(f"API ZTP: {raw['error']}")
    if raw.get("exceededTransferLimit"):
        raise RuntimeError("Niepełna odpowiedź ZTP - wymagana paginacja")
    rows = []
    for stop in targets:
        candidates = [
            f
            for f in raw.get("features", [])
            if f["attributes"]["Nazwa_przystanku_nr"].startswith(stop["name"] + " ")
            and f["attributes"]["Typ_przystanku"] in ("A", "TA")
            and f.get("geometry")
        ]
        candidates.sort(key=lambda f: _distance(stop, f))
        rows.append(
            stop
            | {
                "candidates": [
                    {
                        "distance_m": round(_distance(stop, f), 3),
                        "attributes": f["attributes"],
                        "geometry": f["geometry"],
                    }
                    for f in candidates
                ]
            }
        )
    args.output.mkdir(parents=True, exist_ok=True)
    (args.output / "response.json").write_text(
        json.dumps(raw, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    summary = {
        "queried_at_utc": datetime.now(UTC).isoformat(),
        "query_url": query,
        "stops": rows,
    }
    (args.output / "candidates.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    for row in rows:
        nearest = row["candidates"][0] if row["candidates"] else None
        log.info("%s %s: %s", row["stop_id"], row["name"], nearest)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    main()
