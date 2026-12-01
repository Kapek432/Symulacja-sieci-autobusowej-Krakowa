"""Przygotowuje wspólną paczkę GPS i DES dla dwóch scen Unity M6."""

import argparse
import json
import shutil
import sys
import tempfile
from pathlib import Path

import pandas as pd

from krakbus.calib.snapshot import sha256
from krakbus.ingest.raw import window_dates
from krakbus.viz.geo import ORIGIN_LAT, ORIGIN_LON

# Samodzielny eksporter GPS ma ten sam kontrakt, którego używa porównanie linii 179.
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "unity"))
from export_gps_positions import TZ, build, load_schedule, load_vp

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--replay", type=Path, required=True, help="Katalog eksportu DES.")
parser.add_argument("--raw", type=Path, default=Path("data/raw_A"))
parser.add_argument(
    "--out", type=Path, default=Path("unity/Assets/StreamingAssets/data/m6_city")
)
args = parser.parse_args()

replay = args.replay.resolve()
raw = args.raw.resolve()
sim = replay / "city-m6-replay.jsonl"
sim_header = sim.with_suffix(".meta.json")
network = replay / "network.json"
meta = json.loads(sim_header.read_text())
day = meta["service_date"]
gtfs = raw / "static" / Path(meta["gtfs"]).name
if sha256(sim) != meta["sha256"] or sha256(network) != meta["network_sha256"]:
    raise ValueError("Niezgodne skróty replayu DES lub sieci.")
run = json.loads((replay / "run.json").read_text())
if sha256(gtfs) != run["gtfs_sha256"]:
    raise ValueError("Rozkład GPS musi być identyczny z rozkładem DES.")
start = pd.Timestamp(meta["t_min"], unit="s", tz="UTC").floor("s")
end = pd.Timestamp(meta["t_max"], unit="s", tz="UTC").ceil("s")
with tempfile.TemporaryDirectory(prefix="krakbus-m6-gps-") as work:
    view = Path(work) / "vehicle_positions"
    view.mkdir()
    for date in window_dates(day):
        partition = raw / "vehicle_positions" / f"date={date}"
        if partition.is_dir():
            (view / partition.name).symlink_to(partition, target_is_directory=True)
    gps = load_vp(view.parent, start, end, meta["routes"])
gps = build(gps, load_schedule(gtfs, set(gps.trip_id)))
gps = gps.loc[gps.service_date.eq(day)].sort_values(["vehicle_id", "t"])
if gps.empty:
    raise ValueError(f"Brak dopasowanych pozycji GPS dla doby {day}.")
# Zachowujemy próbki na granicach kursu i przerwy. Pomiędzy nimi wystarcza
# do pokazu po jednej próbce na 30 s. Czasy GPS pozostają oryginalne.
vehicle = gps.groupby("vehicle_id", sort=False)
period = gps.t // 30
keep = ~gps.assign(period=period).duplicated(["vehicle_id", "period"])
for shift in (-1, 1):
    keep |= gps.trip_id.ne(vehicle.trip_id.shift(shift))
    keep |= (gps.t - vehicle.t.shift(shift)).abs().gt(120)
gps = gps.loc[keep]
assert gps.service_date.unique().tolist() == [day]
assert (gps.t - gps.sim_time_s).unique().tolist() == [
    int(pd.Timestamp(day, tz=TZ).timestamp())
]

destination = args.out.resolve()
destination.parent.mkdir(parents=True, exist_ok=True)
if destination.exists():
    raise FileExistsError(f"Podaj nowy katalog paczki: {destination}")
with tempfile.TemporaryDirectory(prefix=".m6-city-", dir=destination.parent) as work:
    package = Path(work) / "bundle"
    package.mkdir()
    for path in (network, sim, sim_header):
        shutil.copyfile(path, package / path.name)
    positions = package / "obs-city.jsonl"
    gps.to_json(positions, orient="records", lines=True, force_ascii=False)
    header = {
        "schema_version": 1,
        "run_id": f"obs_city_{day}",
        "source": "obs",
        "service_date": day,
        "gtfs": gtfs.name,
        "origin": {"lat": ORIGIN_LAT, "lon": ORIGIN_LON},
        "t_min": int(gps.t.min()),
        "t_max": int(gps.t.max()),
        "rows": len(gps),
        "vehicles": int(gps.vehicle_id.nunique()),
        "routes": sorted(gps.route_id.unique()),
        "sha256": sha256(positions),
    }
    positions.with_suffix(".meta.json").write_text(json.dumps(header, indent=2) + "\n")
    package.rename(destination)
print(f"{destination}: {len(gps)} pozycji GPS, {header['vehicles']} pojazdów.")
