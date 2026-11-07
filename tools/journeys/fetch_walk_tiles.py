"""Pobierz historyczne dane OSM w partiach i sprawdź kompletność pokrycia."""

import argparse
import hashlib
import json
import logging
import ssl
from datetime import UTC, date, datetime
from pathlib import Path
from time import sleep
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

import certifi

log = logging.getLogger(__name__)
ENDPOINT = "https://overpass-api.de/api/interpreter"
MIRROR = "https://overpass.kumi.systems/api/interpreter"
TRANSIENT_STATUS = {429, 502, 503, 504}


def download(url):
    request = Request(
        url, headers={"User-Agent": "KrakbusWalkingAudit/0.1 (student research)"}
    )
    with urlopen(
        request, timeout=120, context=ssl.create_default_context(cafile=certifi.where())
    ) as response:
        return response.read()


def download_tile(endpoint, query):
    """Ponów pobranie pojedynczego kafelka po błędzie przejściowym."""
    alternate = MIRROR if endpoint == ENDPOINT else ENDPOINT
    attempts = ((endpoint, 0), (alternate, 10), (endpoint, 30))
    for index, (server, delay) in enumerate(attempts, start=1):
        if delay:
            sleep(delay)
        url = server + "?" + urlencode({"data": query})
        try:
            return download(url), url
        except (HTTPError, TimeoutError) as error:
            if isinstance(error, HTTPError) and error.code not in TRANSIENT_STATUS:
                raise
            if index == len(attempts):
                raise
            log.warning("Próba %d pobrania kafelka: %s. Ponawiam.", index, error)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tiles", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--dates", type=date.fromisoformat, nargs="+", required=True)
    parser.add_argument("--batch-size", type=int, default=8)
    parser.add_argument("--endpoint", default=ENDPOINT)
    parser.add_argument("--base", action="append", default=[], metavar="DATE=OSM_JSON")
    args = parser.parse_args()
    if args.batch_size <= 0:
        parser.error("Liczba kafelków w partii musi być dodatnia")
    tiles = sorted(
        {tuple(item["bounds_swne"]) for item in json.loads(args.tiles.read_text())}
    )
    if not tiles or any(
        not (-90 <= s < n <= 90 and -180 <= w < e <= 180) for s, w, n, e in tiles
    ):
        parser.error("Nieprawidłowe granice kafelków")
    bases = dict(item.split("=", 1) for item in args.base)
    manifest = {
        "tiles_sha256": hashlib.sha256(args.tiles.read_bytes()).hexdigest(),
        "parts": [],
        "merged": {},
    }

    def merge(raw, objects, label):
        response = json.loads(raw)
        if response.get("remark") or not isinstance(response.get("elements"), list):
            raise ValueError(
                f"Niepełna odpowiedź dla {label}: {response.get('remark')}"
            )
        for obj in response["elements"]:
            key = obj["type"], obj["id"]
            if key in objects and objects[key] != obj:
                raise ValueError(f"Niezgodna definicja {key} w {label}")
            objects[key] = obj

    for day in sorted(set(args.dates)):
        merged = {}
        base_path = bases.get(day.isoformat())
        if base_path is not None:
            raw = Path(base_path).read_bytes()
            merge(raw, merged, base_path)
            manifest["parts"].append(
                {
                    "date": day.isoformat(),
                    "base": base_path,
                    "sha256": hashlib.sha256(raw).hexdigest(),
                }
            )
        day_dir = args.output / day.isoformat()
        day_dir.mkdir(parents=True, exist_ok=True)
        batches = [
            (first, tiles[first : first + args.batch_size])
            for first in range(0, len(tiles), args.batch_size)
        ]
        while batches:
            first, boxes = batches.pop(0)
            selectors = (
                'way["highway"]',
                'node["barrier"]',
                'node["entrance"]',
                'node["highway"="elevator"]',
                'node["foot"]',
                'node["access"]',
            )
            body = "".join(
                f"{selector}({','.join(map(str, box))});"
                for box in boxes
                for selector in selectors
            )
            query = f'[out:json][timeout:90][date:"{day}T12:00:00Z"];({body});out body geom;'
            digest = hashlib.sha256(query.encode()).hexdigest()
            target = day_dir / f"{first:03}-{digest[:12]}.json"
            log.info(
                "%s kafelki %d–%d / %d", day, first + 1, first + len(boxes), len(tiles)
            )
            url = args.endpoint + "?" + urlencode({"data": query})
            record_path = target.with_suffix(".meta")
            if target.with_suffix(".split").exists() and len(boxes) > 1:
                middle = len(boxes) // 2
                batches[:0] = [
                    (first, boxes[:middle]),
                    (first + middle, boxes[middle:]),
                ]
                continue
            if target.exists() and record_path.exists():
                raw = target.read_bytes()
                record = json.loads(record_path.read_text())
                if record["sha256"] != hashlib.sha256(raw).hexdigest():
                    raise ValueError(f"Niezgodny SHA pobrania: {target}")
            else:
                try:
                    if len(boxes) == 1:
                        raw, url = download_tile(args.endpoint, query)
                    else:
                        raw = download(url)
                except (HTTPError, TimeoutError) as error:
                    if len(boxes) == 1:
                        raise
                    if isinstance(error, HTTPError) and error.code not in {
                        502,
                        503,
                        504,
                    }:
                        raise
                    middle = len(boxes) // 2
                    log.warning("%s. Dzielę partię od kafelka %d.", error, first + 1)
                    batches[:0] = [
                        (first, boxes[:middle]),
                        (first + middle, boxes[middle:]),
                    ]
                    # Znacznik pozwala wznowić pracę od mniejszych partii.
                    target.with_suffix(".split").touch()
                    continue
                record = {
                    "query": query,
                    "url": url,
                    "bbox_swne": boxes,
                    "retrieved_at_utc": datetime.now(UTC).isoformat(),
                    "sha256": hashlib.sha256(raw).hexdigest(),
                }
            merge(raw, merged, target)
            if not target.exists() or not record_path.exists():
                temp = target.with_suffix(".tmp")
                temp.write_bytes(raw)
                temp.replace(target)
                record_path.write_text(json.dumps(record, indent=2) + "\n")
            manifest["parts"].append(
                {"file": str(target.relative_to(args.output)), **record}
            )
        merged_path = day_dir / "osm.json"
        temp = merged_path.with_suffix(".tmp")
        temp.write_text(
            json.dumps({"elements": list(merged.values())}, ensure_ascii=False) + "\n"
        )
        temp.replace(merged_path)
        manifest["merged"][day.isoformat()] = {
            "elements": len(merged),
            "sha256": hashlib.sha256(merged_path.read_bytes()).hexdigest(),
        }
        log.info("%s: %d unikalnych elementów", day, len(merged))
    (args.output / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    main()
