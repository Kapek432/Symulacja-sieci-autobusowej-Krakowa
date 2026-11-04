"""Import zweryfikowanej inwentaryzacji ZTP do konfiguracji wyposażenia Unity."""

import argparse
import copy
import hashlib
import json
import logging
import math
import re
from datetime import datetime
from pathlib import Path

import yaml

from krakbus.config import DEFAULT_CONFIG, ROOT

log = logging.getLogger(__name__)


def _count(attributes: dict, *keys: str) -> int:
    values = [attributes.get(key) for key in keys]
    for key, value in zip(keys, values, strict=True):
        if value is not None and (type(value) is not int or value < 0):
            raise ValueError(f"Niepoprawna liczba wyposażenia {key}: {value!r}")
    # Nie znamy sumy, gdy choć jedna kategoria jest nieznana; null nie jest zerem.
    return -1 if any(value is None for value in values) else sum(values)


def build_stop_equipment(
    settings: dict, probe: dict, response_sha256: str, *, max_distance_m: float
) -> dict:
    """Buduje konfigurację z jawnych powiązań GTFS/BusMan i zapisanej sondy ZTP.

    Args:
        settings: Konfiguracja Unity z listą `stops`; każdy wpis wymaga unikalnego
            `stop_id` i zweryfikowanego `source_stop_code`. Przesunięcia i orientacje
            pozostają umowne i są zachowywane.
        probe: Wynik sondy z `query_url`, `queried_at_utc` oraz `stops` zawierającymi
            kandydatów z `distance_m` i oryginalnymi `attributes` ZTP.
        response_sha256: Suma SHA-256 surowej odpowiedzi, zweryfikowanej przez klienta.
        max_distance_m: Maksymalna odległość zgodnego kodu ZTP od punktu eksportu,
            w metrach; nie jest dokładnością położenia wiaty.

    Returns:
        Nowa konfiguracja z pochodzeniem inwentaryzacji i licznikami wyposażenia.
        Brak liczby jest zapisywany jako -1; liczba wiat musi być znana. Kosze,
        ławki poza wiatą i gabloty obejmują sumy odpowiednich kategorii ZTP.

    Raises:
        ValueError: Gdy kod, odległość, licznik, data, hash lub kompletność wejścia
            nie pozwalają jednoznacznie przypisać wyposażenia.
    """
    if not math.isfinite(max_distance_m) or max_distance_m <= 0:
        raise ValueError("Próg odległości musi być dodatni i skończony")
    if not re.fullmatch(r"[0-9a-f]{64}", response_sha256):
        raise ValueError("Niepoprawny SHA-256 odpowiedzi")
    retrieved = probe.get("queried_at_utc", "")
    try:
        parsed = datetime.fromisoformat(retrieved)
        if parsed.utcoffset() is None:
            raise ValueError("Brak strefy czasu")
    except (TypeError, ValueError) as exc:
        raise ValueError("Brak poprawnej daty pobrania ze strefą czasu") from exc
    query_url = probe.get("query_url", "")
    if not query_url.startswith("https://") or "/query?" not in query_url:
        raise ValueError("Brak URL zapytania źródłowego")
    indexed = {}
    for row in probe.get("stops", []):
        if row["stop_id"] in indexed:
            raise ValueError(f"Powtórzony stop_id w sondzie: {row['stop_id']}")
        indexed[row["stop_id"]] = row
    result = copy.deepcopy(settings)
    result["schema_version"] = 2
    seen = set()
    source_codes, source_ids = set(), set()
    for item in result.get("stops", []):
        stop_id, code = item.get("stop_id"), item.get("source_stop_code")
        if not stop_id or stop_id in seen or not code:
            raise ValueError("Brak jednoznacznego powiązania stop_id/source_stop_code")
        seen.add(stop_id)
        candidates = [
            c
            for c in indexed.get(stop_id, {}).get("candidates", [])
            if c.get("attributes", {}).get("kod_busman") == code
        ]
        if len(candidates) != 1:
            raise ValueError(f"Brak jednoznacznego rekordu ZTP: {stop_id}/{code}")
        candidate = candidates[0]
        distance = candidate.get("distance_m", math.inf)
        if (
            not isinstance(distance, (int, float))
            or not math.isfinite(distance)
            or not 0 <= distance <= max_distance_m
        ):
            raise ValueError(f"Niezgodna odległość ZTP dla {stop_id}: {distance}")
        attrs = candidate["attributes"]
        object_id = attrs.get("OBJECTID")
        if (
            type(object_id) is not int
            or object_id in source_ids
            or code in source_codes
        ):
            raise ValueError(f"Nieunikalny lub niepoprawny rekord źródłowy: {code}")
        source_codes.add(code)
        source_ids.add(object_id)
        if attrs.get("Typ_przystanku") not in ("A", "TA"):
            raise ValueError(f"Rekord ZTP nie jest przystankiem autobusowym: {code}")
        shelters = _count(attrs, "Wiata_liczba")
        if shelters < 0:
            raise ValueError(f"Nieznana liczba wiat: {code}")
        item["variant"] = "shelter" if shelters else "pole"
        item["source_object_id"] = attrs.get("OBJECTID")
        item["equipment"] = {
            "shelters": shelters,
            "benches_outside": _count(
                attrs, "Ławki_poza_wiatą", "Ławki_inne_poza_wiatą"
            ),
            "bins": _count(attrs, "Kosze_przystankowe", "Kosz_inny"),
            "timetable_cases": _count(
                attrs,
                "Gablota_rozkładowa",
                "Dodatkowa_gablota",
                "Gablota_na_mapy",
                "Skrzynka_rozkładowa",
            ),
            "platform_surface": attrs.get("Nawierzchnia_peronu"),
            "tactile_paving": attrs.get("Pasy_medialne"),
            "platform_kerb": attrs.get("Krawężnik_peronowy"),
            "notes": attrs.get("Inne_konstukcje"),
            "source_edit_date_ms": attrs.get("EditDate")
            if attrs.get("EditDate") is not None
            else -1,
        }
    if not seen:
        raise ValueError("Pusta lista przystanków")
    result["inventory"] = {
        "provider": "ZTP Kraków",
        "source_url": query_url.split("/query?", 1)[0],
        "retrieved_at_utc": retrieved,
        "response_sha256": response_sha256,
    }
    result["placement_note"] = (
        "Liczby wyposażenia z ZTP; geometria, rozstaw i orientacja umowne."
    )
    return result


def main(argv: list[str] | None = None) -> None:
    """Sprawdza spójność sondy z surową odpowiedzią i zapisuje konfigurację Unity.

    Args:
        argv: Argumenty CLI; None pobiera je z bieżącego procesu. Wymagane są
            `--probe`, `--response` i jawne `--output`.
    """
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--probe", type=Path, required=True)
    parser.add_argument("--response", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument(
        "--settings",
        type=Path,
        default=ROOT / "unity/Assets/Resources/CityModels/stop_models.json",
    )
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    args = parser.parse_args(argv)
    raw_bytes = args.response.read_bytes()
    raw = json.loads(raw_bytes)
    probe = json.loads(args.probe.read_text(encoding="utf-8"))
    records = {f["attributes"]["OBJECTID"]: f for f in raw.get("features", [])}
    if "error" in raw or raw.get("exceededTransferLimit"):
        raise ValueError("Niepełna lub błędna surowa odpowiedź ZTP")
    for stop in probe.get("stops", []):
        for candidate in stop.get("candidates", []):
            attrs = candidate["attributes"]
            source = records.get(attrs.get("OBJECTID"), {})
            if (
                not source
                or attrs != source["attributes"]
                or candidate.get("geometry") != source.get("geometry")
            ):
                raise ValueError("Sonda nie jest zgodna z surową odpowiedzią ZTP")
            try:
                lat, lon = float(stop["lat"]), float(stop["lon"])
                x, y = float(source["geometry"]["x"]), float(source["geometry"]["y"])
                if not all(math.isfinite(v) for v in (lat, lon, x, y)) or not (
                    -90 <= lat <= 90
                    and -90 <= y <= 90
                    and -180 <= lon <= 180
                    and -180 <= x <= 180
                ):
                    raise ValueError("Niepoprawne współrzędne WGS84")
            except (KeyError, TypeError, ValueError) as exc:
                raise ValueError("Brak poprawnej geometrii sondy ZTP") from exc
            # Lokalna odległość w metrach; przeliczamy ją z geometrii, aby stara
            # wartość distance_m nie omijała kontroli zgodności punktów.
            candidate["distance_m"] = 6_371_000 * math.hypot(
                math.radians(x - lon) * math.cos(math.radians(lat)),
                math.radians(y - lat),
            )
    config = yaml.safe_load(args.config.read_text(encoding="utf-8"))
    result = build_stop_equipment(
        json.loads(args.settings.read_text(encoding="utf-8")),
        probe,
        hashlib.sha256(raw_bytes).hexdigest(),
        max_distance_m=config["unity_stop_equipment"]["match_max_distance_m"],
    )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    temp = args.output.with_name(args.output.name + ".tmp")
    temp.write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    temp.replace(args.output)
    log.info(
        "Zapisano wyposażenie %d przystanków: %s", len(result["stops"]), args.output
    )


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    main()
