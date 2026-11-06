"""Pobranie jednego historycznego wycinka OSM do audytu dojść."""

import argparse
import hashlib
import json
import math
import ssl
from datetime import UTC, date, datetime
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen

import certifi


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--date", type=date.fromisoformat, required=True)
    parser.add_argument(
        "--bbox", nargs=4, type=float, required=True, metavar=("S", "W", "N", "E")
    )
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    south, west, north, east = args.bbox
    if not all(math.isfinite(x) for x in args.bbox) or not (
        -90 <= south < north <= 90 and -180 <= west < east <= 180
    ):
        parser.error("Niepoprawny bbox S W N E")
    args.output.mkdir(parents=True, exist_ok=False)
    bbox = ",".join(map(str, args.bbox))
    query = f'[out:json][timeout:45][date:"{args.date}T12:00:00Z"];(way["highway"]({bbox});node["barrier"]({bbox});node["entrance"]({bbox});node["highway"="elevator"]({bbox}););out body geom;'
    url = "https://overpass-api.de/api/interpreter?" + urlencode({"data": query})
    (args.output / "query.ql").write_text(query + "\n")
    record = {
        "url": url,
        "query": query,
        "retrieved_at_utc": datetime.now(UTC).isoformat(),
        "bbox": args.bbox,
        "routing_ready": False,
    }
    try:
        request = Request(
            url, headers={"User-Agent": "KrakbusWalkingAudit/0.1 (student research)"}
        )
        with urlopen(
            request,
            timeout=55,
            context=ssl.create_default_context(cafile=certifi.where()),
        ) as response:
            raw = response.read()
            record["status"] = response.status
        data = json.loads(raw)
        if (
            data.get("remark")
            or not isinstance(data.get("elements"), list)
            or not data["elements"]
        ):
            raise ValueError(data.get("remark", "Pusta lub niepełna odpowiedź OSM"))
        (args.output / "osm.json").write_bytes(raw)
        record.update(
            sha256=hashlib.sha256(raw).hexdigest(),
            bytes=len(raw),
            objects=len(data["elements"]),
        )
    except Exception as error:
        record["failure"] = str(error)
        raise
    finally:
        (args.output / "request.json").write_text(
            json.dumps(record, ensure_ascii=False, indent=2) + "\n"
        )


if __name__ == "__main__":
    main()
