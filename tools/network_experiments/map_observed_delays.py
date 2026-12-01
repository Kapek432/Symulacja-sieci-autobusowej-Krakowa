"""Rysuje trasy trzech najbardziej spóźnionych linii i badane pary przystanków."""

import argparse
import json
import zipfile
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from evaluate_shared_ablation import _read_day
from matplotlib.collections import LineCollection
from matplotlib.lines import Line2D

from krakbus.calib.snapshot import sha256
from krakbus.viz.geo import to_xz

COLORS = {"301": "#146493", "204": "#d85d18", "307": "#27824b"}
# Pary odpowiadają pięciu przykładom w raporcie, w jego kolejności.
PAIRS = (
    ("301", "9667", "17734"),
    ("301", "18434", "8195"),
    ("204", "8526", "18409"),
    ("307", "8887", "14017"),
    ("307", "13225", "8887"),
)


def _xy(coordinates):
    points = np.asarray(coordinates)
    return np.column_stack(to_xz(points[:, 1], points[:, 0])) / 1000


def _background(path):
    geometry = json.loads(path.read_text())
    roads, rivers = [], []
    major = {"motorway", "trunk", "primary", "secondary", "tertiary"}
    for feature in geometry["features"]:
        tags = feature["properties"].get("tags", {})
        shape = feature["geometry"]
        if shape["type"] != "LineString":
            continue
        if tags.get("highway", "").replace("_link", "") in major:
            roads.append(_xy(shape["coordinates"]))
        if tags.get("waterway") == "river":
            rivers.append(_xy(shape["coordinates"]))
    return roads, rivers


def _draw(ax, roads, rivers, boundary, paths):
    ax.set_facecolor("#f6f5f0")
    ax.add_collection(
        LineCollection(roads, colors="#d9dbd6", linewidths=0.65, zorder=1)
    )
    ax.add_collection(
        LineCollection(rivers, colors="#abcddc", linewidths=1.6, zorder=2)
    )
    ax.add_collection(
        LineCollection(boundary, colors="#8e9293", linewidths=0.8, linestyles="--")
    )
    for route, lines in paths.items():
        ax.add_collection(
            LineCollection(
                lines,
                colors=COLORS[route],
                linewidths=3.0 if route == "301" else 1.8,
                linestyles="solid" if route == "301" else "--",
                alpha=0.8,
                zorder=3,
            )
        )
    ax.set_aspect("equal")
    ax.set_xticks([])
    ax.set_yticks([])


def main():
    """Weryfikuje wejścia z rankingu i zapisuje mapę oraz pochodzenie jej geometrii."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--figure", type=Path, default=Path("docs/figures/network-experiments/gps-delay-map.png")
    )
    args = parser.parse_args()
    evaluation_path = Path("configs/experiments/city-20261107/city-evaluation.json")
    evaluation = json.loads(evaluation_path.read_text())
    ranking_protocol = json.loads(
        Path("configs/experiments/gps-delay-ranking.json").read_text()
    )
    if sha256(evaluation_path) != ranking_protocol["evaluation_sha256"]:
        raise ValueError("Zmienione źródła rankingu")
    day = "2026-10-28"
    source = evaluation["held_out"][day]
    root = Path("data/processed/m6-20261107-v1")
    static = Path("data/raw_A/static")
    net, plan, _ = _read_day(static, root, day, source)
    with zipfile.ZipFile(static / source["gtfs"]) as archive:
        trips = pd.read_csv(archive.open("trips.txt"), dtype=str)
        shapes = pd.read_csv(archive.open("shapes.txt"), dtype={"shape_id": str})
        stops = pd.read_csv(
            archive.open("stops.txt"), dtype={"stop_id": str}
        ).set_index("stop_id")
    active = trips.loc[
        trips.trip_id.isin(net.trips.index) & trips.route_id.isin(COLORS)
    ]
    paths = {}
    for route in COLORS:
        ids = active.loc[active.route_id.eq(route), "shape_id"].unique()
        selected = shapes.loc[shapes.shape_id.isin(ids)].sort_values(
            "shape_pt_sequence"
        )
        paths[route] = [
            np.column_stack(to_xz(frame.shape_pt_lat, frame.shape_pt_lon)) / 1000
            for _, frame in selected.groupby("shape_id")
        ]
        if not paths[route]:
            raise ValueError(f"Brak geometrii {route}")
    adjacency = plan.sort_values(["trip_id", "stop_sequence"])
    adjacency = adjacency.assign(
        next_stop=adjacency.groupby("trip_id").stop_id.shift(-1)
    )
    segments = pd.read_csv(
        "docs/benchmarks/gps-delay-segments.csv",
        dtype={
            "route_id": str,
            "stop_id": str,
            "to_stop": str,
        },
    )
    points = []
    for number, (route, first, last) in enumerate(PAIRS, 1):
        matches = adjacency.loc[
            adjacency.route_id.eq(route)
            & adjacency.stop_id.eq(first)
            & adjacency.next_stop.eq(last)
        ]
        if matches.empty:
            raise ValueError(f"Brak pary {first}/{last} na {route} w dobie mapy")
        data = stops.loc[[first, last]]
        coordinates = np.column_stack(to_xz(data.stop_lat, data.stop_lon)) / 1000
        score = segments.loc[
            segments.route_id.eq(route)
            & segments.stop_id.eq(first)
            & segments.to_stop.eq(last)
        ]
        if len(score) != 1:
            raise ValueError("Niejednoznaczna para w wynikach")
        points.append(
            {
                "id": number,
                "route": route,
                "stops": [first, last],
                "names": data.stop_name.tolist(),
                "xy": coordinates.tolist(),
                "median_gain_s": float(score.median_gain_s.iloc[0]),
            }
        )
    osm = Path("data/osm/city/features.geojson")
    city = Path("unity/Assets/StreamingAssets/data/city_krakow/city.json")
    roads, rivers = _background(osm)
    area = json.loads(city.read_text())["boundary"]["geometry"]
    polygons = (
        area["coordinates"] if area["type"] == "MultiPolygon" else [area["coordinates"]]
    )
    boundary = [_xy(polygon[0]) for polygon in polygons]
    fig = plt.figure(figsize=(13, 10), layout="constrained")
    grid = fig.add_gridspec(2, 3, height_ratios=[2, 1])
    overview = fig.add_subplot(grid[0, :])
    _draw(overview, roads, rivers, boundary, paths)
    all_xy = np.concatenate([line for lines in paths.values() for line in lines])
    low, high = all_xy.min(axis=0) - 1.5, all_xy.max(axis=0) + 1.5
    overview.set(
        xlim=(low[0], high[0]),
        ylim=(low[1], high[1]),
        title="Trasy linii z największym średnim spóźnieniem",
    )
    for point in points:
        middle = np.mean(point["xy"], axis=0)
        overview.scatter(
            *middle,
            s=150,
            facecolor="white",
            edgecolor=COLORS[point["route"]],
            linewidth=1.8,
            zorder=5,
        )
        overview.text(
            *middle,
            str(point["id"]),
            ha="center",
            va="center",
            weight="bold",
            fontsize=9,
            zorder=6,
        )
    overview.scatter(0, 0, marker="*", c="#444444", s=60, zorder=5)
    overview.annotate(
        "Rynek Główny", (0, 0), xytext=(-80, 6), textcoords="offset points", fontsize=9
    )
    for stop, label in (
        ("18409", "Wieliczka"),
        ("17734", "Podłęże"),
        ("14017", "Michałowice"),
    ):
        location = stops.loc[stop]
        xy = np.array(to_xz(location.stop_lat, location.stop_lon)) / 1000
        overview.annotate(
            label,
            xy,
            xytext=(12, 10),
            textcoords="offset points",
            fontsize=10,
            weight="bold",
        )
    overview.plot(
        [low[0] + 1, low[0] + 6], [low[1] + 0.7] * 2, color="#444444", linewidth=3
    )
    overview.text(low[0] + 3.5, low[1] + 1, "5 km", ha="center", fontsize=9)
    overview.annotate(
        "N",
        xy=(high[0] - 1, high[1] - 0.5),
        xytext=(high[0] - 1, high[1] - 3),
        ha="center",
        arrowprops={"arrowstyle": "->"},
    )
    handles = [
        Line2D([0], [0], color=color, lw=3, label=f"Linia {route}")
        for route, color in COLORS.items()
    ]
    handles.append(Line2D([0], [0], color="#8e9293", ls="--", label="Granica Krakowa"))
    overview.legend(handles=handles, loc="lower right", fontsize=9)
    for col, route in enumerate(COLORS):
        ax = fig.add_subplot(grid[1, col])
        _draw(ax, roads, rivers, boundary, paths)
        local = [point for point in points if point["route"] == route]
        coordinates = np.concatenate([point["xy"] for point in local])
        centre = (coordinates.min(axis=0) + coordinates.max(axis=0)) / 2
        radius = np.ptp(coordinates, axis=0).max() / 2 + 0.8
        lo, hi = centre - radius, centre + radius
        ax.set(
            xlim=(lo[0], hi[0]),
            ylim=(lo[1], hi[1]),
            title=f"Linia {route} - wskazane odcinki",
        )
        for idx, point in enumerate(local):
            a, b = np.asarray(point["xy"])
            ax.annotate(
                "",
                xy=b,
                xytext=a,
                arrowprops={"arrowstyle": "->", "color": "#222222", "lw": 2},
                zorder=6,
            )
            ax.scatter(
                [a[0], b[0]], [a[1], b[1]], s=25, c="white", edgecolor="black", zorder=5
            )
            ax.annotate(
                str(point["id"]),
                (a + b) / 2,
                xytext=(10, 10 + idx * 8),
                textcoords="offset points",
                bbox={"boxstyle": "circle", "fc": "white", "ec": COLORS[route]},
                arrowprops={"arrowstyle": "-", "color": COLORS[route]},
                zorder=8,
            )
    fig.supxlabel(
        "Przebiegi GTFS z 28.10.2026. Numery wskazują pary przystanków opisane w tabeli. Podkład © OpenStreetMap contributors.",
        fontsize=9,
    )
    fig.savefig(args.figure, dpi=180)
    plt.close(fig)
    record = {
        "geometry_day": day,
        "gtfs": source["gtfs"],
        "gtfs_sha256": source["gtfs_sha256"],
        "osm_sha256": sha256(osm),
        "city_sha256": sha256(city),
        "segments_sha256": sha256(Path("docs/benchmarks/gps-delay-segments.csv")),
        "script_sha256": sha256(Path(__file__)),
        "figure_sha256": sha256(args.figure),
        "active_shapes_by_route": {route: len(lines) for route, lines in paths.items()},
        "points": points,
    }
    Path("docs/benchmarks/gps-delay-map.json").write_text(
        json.dumps(record, indent=2, ensure_ascii=False) + "\n"
    )


if __name__ == "__main__":
    main()
