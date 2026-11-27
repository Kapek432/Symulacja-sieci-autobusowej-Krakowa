"""Eksportuje lokalną mapę rozkładowych tras dla panelu wyników TEST."""

import argparse
import json
import logging
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

from krakbus.calib.snapshot import sha256
from krakbus.config import ROOT
from krakbus.ingest.gtfs_versions import load_schedule
from krakbus.logger import setup_logging
from krakbus.viz.geo import to_xz
from krakbus.viz.polyline import simplify

logger = logging.getLogger(__name__)
OUTPUT = ROOT / "docs/benchmarks/final-v1"
STATIC = ROOT / "data/processed/final-v1-extended-test/raw-inputs/static"
OSM = ROOT / "data/osm/city"
CITY = ROOT / "unity/Assets/StreamingAssets/data/city_krakow/city.json"


def _project(coordinates):
    points = np.asarray(coordinates, dtype=float)
    x, z = to_xz(points[:, 1], points[:, 0])
    return np.column_stack((x, -z))


def _line(points, tolerance):
    return simplify(points, tolerance).round().astype(int).ravel().tolist()


def _zip_table(archive, name, fields):
    with archive.open(name + ".txt") as stream:
        return pd.read_csv(stream, dtype=str, usecols=fields)


def _publish_json(path, header, rows_key, rows):
    # Każdą trasę lub obiekt zapisujemy w osobnym wierszu do przeglądania zmian.
    opening = json.dumps(header, ensure_ascii=False, allow_nan=False)
    entries = (
        json.dumps(row, ensure_ascii=False, separators=(",", ":")) for row in rows
    )
    path.write_text(
        opening[:-1] + f',\n"{rows_key}":[\n' + ",\n".join(entries) + "\n]}\n",
        encoding="utf-8",
    )


def _daily_patterns(schedule, dates, routes):
    calendar = schedule.calendar
    trips = schedule.trips.loc[schedule.trips.route_id.isin(routes)].copy()
    daily = {
        day: trips.loc[
            trips.service_id.isin(
                calendar.loc[calendar.date.eq(day.replace("-", "")), "service_id"]
            )
        ].copy()
        for day in dates
    }
    ids = set(pd.concat(daily.values()).trip_id)
    times = schedule.stop_times.loc[schedule.stop_times.trip_id.isin(ids)].copy()
    times["sequence"] = times.stop_sequence.astype(int)
    sequences = (
        times.sort_values("sequence").groupby("trip_id", sort=False).stop_id.agg(tuple)
    )
    for day, active in daily.items():
        active["stops"] = active.trip_id.map(sequences)
        active["direction_id"] = active.direction_id.fillna("")
        # Rozróżniamy warianty o tej samej łamanej i innej kolejności przystanków.
        grouping = ["route_id", "direction_id", "shape_id", "gtfs_stamp", "stops"]
        counts = active.groupby(grouping, dropna=False).size().rename("n").reset_index()
        daily[day] = counts.sort_values(
            ["n", *grouping[:4]],
            ascending=[False, True, True, True, False],
            kind="stable",
        ).drop_duplicates(["route_id", "direction_id"])
    return daily


def _trip_geometries(static, chosen):
    result = {}
    for stamp, patterns in chosen.groupby("gtfs_stamp", sort=True):
        with zipfile.ZipFile(static / f"GTFS_KRK_A_{stamp}.zip") as archive:
            shapes = _zip_table(
                archive,
                "shapes",
                [
                    "shape_id",
                    "shape_pt_lat",
                    "shape_pt_lon",
                    "shape_pt_sequence",
                ],
            )
            stops = _zip_table(
                archive,
                "stops",
                [
                    "stop_id",
                    "stop_name",
                    "stop_lat",
                    "stop_lon",
                ],
            ).set_index("stop_id")
        shapes = shapes.loc[shapes.shape_id.isin(patterns.shape_id)].copy()
        shapes["sequence"] = shapes.shape_pt_sequence.astype(int)
        lines = {
            key: _line(_project(frame[["shape_pt_lon", "shape_pt_lat"]]), 8)
            for key, frame in shapes.sort_values("sequence").groupby("shape_id")
        }
        stop_ids = sorted({stop for ids in patterns.stops for stop in ids})
        stop_rows = stops.loc[stop_ids]
        stop_points = _project(stop_rows[["stop_lon", "stop_lat"]]).round().astype(int)
        named_stops = dict(
            zip(
                stop_ids,
                (
                    [name, *point.tolist()]
                    for name, point in zip(
                        stop_rows.stop_name, stop_points, strict=True
                    )
                ),
                strict=True,
            )
        )
        for row in patterns.itertuples(index=False):
            line = lines.get(row.shape_id, [])
            if len(line) < 4 or len(row.stops) < 2:
                raise ValueError(
                    f"Brak geometrii GTFS {stamp}, linia {row.route_id}, kształt {row.shape_id}"
                )
            result[(stamp, row.shape_id, row.stops)] = (
                line,
                [named_stops[stop] for stop in row.stops],
            )
    return result


def publish_routes(static, panel_data, output):
    """Zapisuje główne warianty GTFS dla wszystkich dni i linii z panelu.

    Dla każdego kierunku wybiera przebieg i listę przystanków z największą
    liczbą planowych kursów. Do deduplikacji między dobami używa geometrii i
    nazw, gdyż identyfikatory GTFS mogą się zmienić między wersjami.

    Args:
        static: Katalog ZIP z zamrożonymi wersjami GTFS.
        panel_data: Ścieżka test-panel.json z datami i ocenionymi liniami.
        output: Ścieżka wynikowa test-route-map.json.

    Raises:
        ValueError: Gdy którejś ocenionej parze linia-doba brakuje geometrii.
    """
    panel = json.loads(panel_data.read_text())
    observed = {(row["service_date"], row["route_id"]) for row in panel["rows"]}
    dates = sorted(panel["days"])
    schedule = load_schedule(static, ["trip_id", "stop_sequence", "stop_id"])
    daily = _daily_patterns(schedule, dates, {route for _, route in observed})
    chosen = pd.concat(daily.values(), ignore_index=True).drop_duplicates(
        ["gtfs_stamp", "shape_id", "stops"]
    )
    geometries = _trip_geometries(static, chosen)
    days = {}
    patterns = []
    identities = {}
    for day, frame in daily.items():
        routes = {}
        for row in frame.sort_values(["route_id", "direction_id"]).itertuples(
            index=False
        ):
            line, stops = geometries[(row.gtfs_stamp, row.shape_id, row.stops)]
            pattern = {"direction": row.direction_id, "line": line, "stops": stops}
            identity = json.dumps(pattern, ensure_ascii=False, separators=(",", ":"))
            if identity not in identities:
                identities[identity] = len(patterns)
                patterns.append(pattern)
            routes.setdefault(row.route_id, []).append(identities[identity])
        days[day] = routes
    missing = observed - {
        (day, route) for day, routes in days.items() for route in routes
    }
    if missing:
        raise ValueError(f"Pary linia-doba bez geometrii GTFS: {sorted(missing)}")
    versions = {
        version: sha256(static / f"GTFS_KRK_A_{version}.zip")
        for version in schedule.versions
    }
    _publish_json(
        output,
        {
            "schema_version": 1,
            "test_summary_sha256": panel["test_summary_sha256"],
            "gtfs_sha256": versions,
            "days": days,
        },
        "patterns",
        patterns,
    )
    logger.info(
        "Zapisano %d przebiegów dla %d ocenionych par linia-doba",
        len(patterns),
        len(observed),
    )


def publish_basemap(osm, city, output):
    """Eksportuje uproszczone drogi, wodę i granicę miasta ze snapshotu OSM.

    Args:
        osm: Katalog features.geojson i metadanych snapshot.json.
        city: Metadane miasta z geometrią granicy administracyjnej.
        output: Ścieżka pliku panel-basemap.json objętego licencją ODbL.

    Raises:
        ValueError: Gdy dane podkładu i granicy pochodzą z różnych snapshotów.
    """
    metadata = json.loads((osm / "snapshot.json").read_text())
    geometry = osm / "features.geojson"
    boundary = json.loads(city.read_text())["boundary"]
    if (
        sha256(geometry) != metadata["features_sha256"]
        or boundary["pbf_sha256"] != metadata["pbf_sha256"]
    ):
        raise ValueError("Niezgodny snapshot podkładu OpenStreetMap")
    roads = {"motorway", "trunk", "primary", "secondary", "tertiary"}
    rows = []
    for feature in json.loads(geometry.read_text())["features"]:
        shape = feature["geometry"]
        tags = feature["properties"].get("tags", {})
        if tags.get("water") == "river" and shape["type"] in {
            "Polygon",
            "MultiPolygon",
        }:
            polygons = (
                [shape["coordinates"]]
                if shape["type"] == "Polygon"
                else shape["coordinates"]
            )
            for polygon in polygons:
                rows.extend(
                    ["water-area", _line(_project(ring), 10)] for ring in polygon
                )
        if shape["type"] != "LineString":
            continue
        highway = tags.get("highway", "").removesuffix("_link")
        kind = (
            "water"
            if tags.get("waterway") == "river"
            else "road"
            if highway in roads
            else None
        )
        if kind:
            rows.append([kind, _line(_project(shape["coordinates"]), 14)])
    for polygon in boundary["geometry"]["coordinates"]:
        rows.extend(["boundary", _line(_project(ring), 28)] for ring in polygon)
    west, south, east, north = metadata["bbox_wgs84"]
    edges = (
        _project([[west, north], [east, south]]).round().astype(int).ravel().tolist()
    )
    _publish_json(
        output,
        {
            "schema_version": 1,
            "attribution": "© OpenStreetMap contributors",
            "license": "https://opendatacommons.org/licenses/odbl/1-0/",
            "source_sha256": metadata["features_sha256"],
            "bounds": edges,
        },
        "lines",
        rows,
    )
    logger.info("Zapisano podkład z %d obiektami OSM", len(rows))


def main():
    """Generuje oba pliki mapy bez uruchamiania symulacji."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--static", type=Path, default=STATIC)
    parser.add_argument("--panel-data", type=Path, default=OUTPUT / "test-panel.json")
    parser.add_argument("--osm", type=Path, default=OSM)
    parser.add_argument("--city", type=Path, default=CITY)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    args = parser.parse_args()
    setup_logging()
    args.output.mkdir(parents=True, exist_ok=True)
    publish_routes(args.static, args.panel_data, args.output / "test-route-map.json")
    publish_basemap(args.osm, args.city, args.output / "panel-basemap.json")


if __name__ == "__main__":
    main()
