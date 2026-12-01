"""Odtwarza uzupełniające kontrole geometrii i postojów audytu S6.

Uruchomienie z katalogu repozytorium: uv run --group geodata python
 tools/geodata/audit_arena_street_checks.py. Wymaga zachowanych lokalnych źródeł
s6-street-recon, planów s6-full oraz uzupełnienia missing-via-ways.json.
Nie pobiera danych, nie zmienia konfiguracji S6 i nie uruchamia DES.
"""

import hashlib
import json
import shutil
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd
from shapely.geometry import LineString

from krakbus.viz.geo import to_xz

matplotlib.use("Agg")
import matplotlib.pyplot as plt

r = Path.cwd()
old = r / "data/processed/scenarios/s6-street-recon-20261105-v1"
p = r / "data/processed/scenarios/s6-street-final-20261105-v1"
p.mkdir(exist_ok=True)
objects = json.loads((old / "osm-history.json").read_text())["elements"]
ways = {x["id"]: x for x in objects if x["type"] == "way"}
extra = p / "missing-via-ways.json"
if extra.exists():
    ways.update(
        {
            x["id"]: x
            for x in json.loads(extra.read_text())["elements"]
            if x["type"] == "way"
        }
    )


def _xy(w):
    g = w["geometry"]
    return np.column_stack(to_xz([a["lat"] for a in g], [a["lon"] for a in g]))


shapes = {}
for f in json.loads((old / "donor-shapes.geojson").read_text())["features"]:
    co = np.asarray(f["geometry"]["coordinates"])
    shapes[f["properties"]["piece"]] = LineString(
        np.column_stack(to_xz(co[:, 1], co[:, 0]))
    )
rows = []
chains = {}
for rel in objects:
    if rel["type"] != "relation" or not any(
        m["type"] == "way" and m["role"] == "via" for m in rel["members"]
    ):
        continue
    members = rel["members"]
    ids = [
        m["ref"]
        for role in ["from", "via", "to"]
        for m in members
        if m["role"] == role and m["type"] == "way"
    ]
    coords = []
    missing = [wid for wid in ids if wid not in ways]
    if missing:
        for piece in shapes:
            rows.append(
                {
                    "relation_id": rel["id"],
                    "piece": piece,
                    "chain": ids,
                    "missing_ways": missing,
                    "status": "missing_chain_geometry",
                }
            )
        continue
    for i, wid in enumerate(ids):
        w = ways[wid]
        co = _xy(w)
        if i == 0:
            shared = set(w["nodes"]) & set(ways[ids[1]]["nodes"])
            assert len(shared) == 1
            target = next(iter(shared))
            assert target in [w["nodes"][0], w["nodes"][-1]]
            if w["nodes"][0] == target:
                co = co[::-1]
        else:
            assert (
                min(
                    np.linalg.norm(co[0] - coords[-1][-1]),
                    np.linalg.norm(co[-1] - coords[-1][-1]),
                )
                < 0.01
            )
            if np.linalg.norm(co[-1] - coords[-1][-1]) < 0.01:
                co = co[::-1]
        coords.append(co)
    chains[rel["id"]] = coords
    # Ograniczony test geometrii, bez wnioskowania o formalnym dopuszczeniu.
    for piece, path in shapes.items():
        approach = LineString(coords[0])
        a = approach.interpolate(max(0, approach.length - 3))
        b = approach.interpolate(approach.length)
        entry = np.asarray(b.coords[0])
        s = path.project(b)
        u = np.asarray(b.coords[0]) - np.asarray(a.coords[0])
        v = np.asarray(
            path.interpolate(min(path.length, s + 1)).coords[0]
        ) - np.asarray(path.interpolate(max(0, s - 3)).coords[0])
        dot = float(u @ v / (np.linalg.norm(u) * np.linalg.norm(v)))
        entry_distance = path.distance(b)
        samples = []
        for wid, co in zip(ids[1:], coords[1:]):
            road = LineString(co)
            for offset in np.linspace(
                0, road.length, max(3, int(np.ceil(road.length / 2)) + 1)
            ):
                pt = road.interpolate(offset)
                s = path.project(pt)
                u = np.asarray(
                    road.interpolate(min(road.length, offset + 1)).coords[0]
                ) - np.asarray(road.interpolate(max(0, offset - 1)).coords[0])
                v = np.asarray(
                    path.interpolate(min(path.length, s + 1)).coords[0]
                ) - np.asarray(path.interpolate(max(0, s - 1)).coords[0])
                denom = np.linalg.norm(u) * np.linalg.norm(v)
                cos = float(u @ v / denom) if denom else 0
                samples.append(
                    {
                        "way": wid,
                        "distance_m": path.distance(pt),
                        "cosine": cos,
                        "x": pt.x,
                        "z": pt.y,
                    }
                )
        witness = max(samples, key=lambda a: a["distance_m"])
        opposite = [a for a in samples if a["distance_m"] <= 20 and a["cosine"] < -0.7]
        status = (
            "entry_not_followed_in_source_geometry"
            if entry_distance > 20 or dot < 0.5
            else "chain_diverges_from_source_geometry"
            if witness["distance_m"] > 20 or opposite
            else "needs_manual_review"
        )
        rows.append(
            {
                "relation_id": rel["id"],
                "restriction": rel["tags"].get("restriction"),
                "piece": piece,
                "chain": ids,
                "entry_distance_m": entry_distance,
                "entry_cosine": dot,
                "largest_offset": witness,
                "opposite_direction_samples": len(opposite),
                "status": status,
            }
        )
assert len(rows) == 80
(p / "via-way-geometric-review.json").write_text(
    json.dumps(
        {
            "method": {
                "spacing_max_m": 2,
                "entry_tolerance_m": 20,
                "entry_min_cosine": 0.5,
                "opposite_cosine": -0.7,
                "scope": "source geometry screening only; not legal/vehicle clearance proof",
            },
            "rows": rows,
        },
        ensure_ascii=False,
        indent=2,
    )
    + "\n"
)
print(
    "restriction screening",
    pd.Series([x["status"] for x in rows]).value_counts().to_dict(),
)
interesting = json.loads((old / "via-way-review.json").read_text())
fig, axes = plt.subplots(2, 4, figsize=(16, 8))
for ax, ref in zip(axes.flat, interesting):
    coords = chains[ref["relation_id"]]
    co = np.vstack(coords)
    centre = (co.min(axis=0) + co.max(axis=0)) / 2
    half = max(35, float(np.ptp(co, axis=0).max()) / 2 + 12)
    for piece in ref["candidate_pieces"]:
        line = shapes[piece]
        a = np.asarray(line.coords)
        ax.plot(a[:, 0], a[:, 1], color="#2674ad", lw=2, label="GTFS")
    for i, a in enumerate(coords):
        ax.plot(
            a[:, 0],
            a[:, 1],
            color="#bd4141",
            lw=1.5,
            ls="--",
            label="Zakazany łańcuch" if i == 0 else None,
        )
        if len(a) > 1:
            line = LineString(a)
            b = line.interpolate(line.length * 0.6)
            c = line.interpolate(line.length * 0.4)
            ax.annotate(
                "",
                xy=b.coords[0],
                xytext=c.coords[0],
                arrowprops={"arrowstyle": "->", "color": "#bd4141"},
            )
    ax.set(
        xlim=(centre[0] - half, centre[0] + half),
        ylim=(centre[1] - half, centre[1] + half),
        title=f"Relacja OSM {ref['relation_id']}",
    )
    ax.set_aspect("equal")
    ax.grid(alpha=0.2)
    ax.tick_params(labelsize=7)
fig.suptitle("S6 - geometria trasy i wieloodcinkowe zakazy manewrów")
fig.text(
    0.5,
    0.015,
    "Niebieski: przebieg GTFS. Czerwony przerywany: kierunkowy łańcuch zakazu OSM. Kontrola geometrii, bez dopuszczenia operacyjnego.",
    ha="center",
    fontsize=10,
)
fig.tight_layout(rect=[0, 0.035, 1, 0.95])
fd = r / "docs/figures/arena-service-followup"
fd.mkdir(exist_ok=True)
fig.savefig(fd / "zakazy-wieloodcinkowe.png", dpi=145)
plt.close(fig)
# Pełny przedział między kursami: zamknięcia przed otwarciami w tej samej sekundzie.
presence = []
root = r / "data/processed/scenarios/s6-full-v1/partitions/plans"
for day in ["2026-10-06", "2026-10-08", "2026-10-14"]:
    for tag in ["baseline", "new_line-600", "new_line-900", "new_line-1200"]:
        trips = pd.read_parquet(root / f"{day}-{tag}-trips.parquet").set_index(
            "trip_id"
        )
        stops = pd.read_parquet(root / f"{day}-{tag}-stops.parquet").sort_values(
            "stop_sequence"
        )
        first = stops.groupby("trip_id").first().stop_id.astype(str)
        last = stops.groupby("trip_id").last().stop_id.astype(str)
        for terminal in ["7423", "11514"]:
            events = {}
            for tid, t in trips.iterrows():
                prev = t.prev_trip
                if (
                    pd.isna(prev)
                    or prev not in trips.index
                    or first[tid] != terminal
                    or last[prev] != terminal
                ):
                    continue
                a, b = float(trips.loc[prev, "end_s"]), float(t.start_s)
                if a >= b:
                    continue
                events[a] = events.get(a, 0) + 1
                events[b] = events.get(b, 0) - 1
            count = peak = 0
            previous = None
            over = excess = 0
            for time, delta in sorted(events.items()):
                if previous is not None:
                    over += (time - previous) if count > 2 else 0
                    excess += (time - previous) * max(0, count - 2)
                count += delta
                peak = max(peak, count)
                previous = time
            assert count == 0
            presence.append(
                {
                    "day": day,
                    "offer": tag,
                    "terminal": terminal,
                    "peak_presence": peak,
                    "minutes_above_two": over / 60,
                    "excess_vehicle_minutes_above_two": excess / 60,
                }
            )
pd.DataFrame(presence).to_csv(p / "terminal-demand.csv", index=False)
print(pd.DataFrame(presence).query("day=='2026-10-14'").to_string(index=False))
assert (fd / "dworzec-124-screen.png").exists(), (
    "Brak zachowanego zrzutu przekazanego przez użytkownika"
)
meta = {
    "screen": {
        "source": "user attachment, received 2026-11-05",
        "visible": "124 towards Os. Podwawelskie; Dworzec Główny Wschód 01",
        "unknown": "URL and timetable validity date not visible",
        "status": "supports current stop label, not historical equivalence 82=01",
    },
    "figures": {
        f.name: hashlib.sha256(f.read_bytes()).hexdigest()
        for f in sorted(fd.glob("*.png"))
    },
    "attribution": "GTFS MPK/KMK; OSM © OpenStreetMap contributors, ODbL 1.0; screenshot supplied by user",
}
(fd / "sources.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n")
# Dwa przypadki wymagają obejrzenia rozjazdu na ostatnim łączniku.
manual = []
for row in rows:
    if row["status"] != "needs_manual_review":
        continue
    assert row["relation_id"] in [13936980, 13936985]
    assert row["piece"] == "east-out"
    assert row["largest_offset"]["way"] == 217157711
    assert abs(row["largest_offset"]["cosine"]) < 0.1
    manual.append(
        {
            "relation_id": row["relation_id"],
            "piece": row["piece"],
            "resolution": "source_geometry_continues_on_Lema_instead_of_final_median_connector",
            "final_connector_way": 217157711,
            "endpoint_heading_cosine": row["largest_offset"]["cosine"],
            "scope": "manual geometric interpretation; not operating permission",
        }
    )
assert len(manual) == 2
(p / "manual-via-review.json").write_text(
    json.dumps(manual, ensure_ascii=False, indent=2) + "\n"
)

# Korekta geometrii pozostaje osobnym eksportem; plan i wyniki S6-v1 są wejściami.
segments = json.loads((old / "segments-candidate-roundabout.geojson").read_text())
base_routes = json.loads((old / "route.geojson").read_text())
for feature in base_routes["features"]:
    props = feature["properties"]
    coords = []
    for piece in props["source_pieces"]:
        for edge in segments["features"]:
            if edge["properties"]["piece"] != piece:
                continue
            addition = edge["geometry"]["coordinates"]
            if coords:
                assert np.allclose(coords[-1], addition[0], rtol=0, atol=1e-10)
                coords.extend(addition[1:])
            else:
                coords.extend(addition)
    feature["geometry"]["coordinates"] = coords
    props.update(
        geometry_version="s6-street-v2-audit",
        status="recommended_project_geometry_not_operational_approval",
        roundabout_correction="8296-7503 only; plus 23.42 m on return",
        dworzec_stop_policy="retain historical 17840/461-82; screenshot supports location 01, equivalence unconfirmed",
        terminal_capacity="unconfirmed; between-course presence is not platform occupancy",
        tunnel_and_warszawska="accepted by user for project on 2026-11-05",
        schedule_and_simulation="unchanged S6-v1; no new DES results",
    )
(p / "route-street-v2.geojson").write_text(
    json.dumps(base_routes, ensure_ascii=False) + "\n"
)
(p / "segments-street-v2.geojson").write_text(
    json.dumps(segments, ensure_ascii=False) + "\n"
)
inputs = [
    old / "osm-history.json",
    old / "donor-shapes.geojson",
    old / "via-way-review.json",
    old / "segments-candidate-roundabout.geojson",
    p / "missing-via-ways.json",
]
inputs += sorted(root.glob("*-*-trips.parquet"))
inputs += sorted(root.glob("*-*-stops.parquet"))
(p / "input-sources.json").write_text(
    json.dumps(
        {
            str(f.relative_to(r)): hashlib.sha256(f.read_bytes()).hexdigest()
            for f in inputs
        },
        indent=2,
    )
    + "\n"
)
script_copy = p / "analyse.py"
if Path(__file__).resolve() != script_copy.resolve():
    shutil.copyfile(__file__, script_copy)
manifest = {
    f.name: hashlib.sha256(f.read_bytes()).hexdigest()
    for f in sorted(p.iterdir())
    if f.is_file() and f.name != "manifest-sha256.json"
}
(p / "manifest-sha256.json").write_text(json.dumps(manifest, indent=2) + "\n")
