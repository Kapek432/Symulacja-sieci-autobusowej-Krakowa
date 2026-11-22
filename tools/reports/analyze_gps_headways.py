"""Liczy krótkie odstępy między przyjazdami w zwykłych dobach końcowego TEST."""

import argparse
import json
import sys
from itertools import pairwise
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from krakbus.calib.leave_line_out import check_schedule, plan_frame
from krakbus.calib.snapshot import sha256
from krakbus.calib.summary import KEY, normalize
from krakbus.config import ROOT
from krakbus.ingest.gtfs_versions import load_schedule
from krakbus.observed.events import index_schedule
from krakbus.scenarios.bunching_metrics import headway_cohort
from krakbus.sim.network import build_network


def count_pairs(frame, clock, vehicle, fraction):
    """Liczy pary różnych pojazdów według kolejności przyjazdu w każdej grupie."""
    pairs = adjacent_pairs(frame, clock, vehicle, fraction)
    return pairs.groupby("route_id").short.agg(pairs="size", short="sum")


def adjacent_pairs(frame, clock, vehicle, fraction):
    """Zwraca pary z identyfikatorami obu zdarzeń i flagą krótkiego odstępu."""
    ordered = frame.sort_values(["group", clock, "trip_id"])
    previous = ordered.groupby("group", sort=False)
    gaps = previous[clock].diff()
    eligible = gaps.notna() & ordered[vehicle].ne(previous[vehicle].shift())
    pairs = ordered.loc[eligible, ["route_id", "trip_id", "stop_sequence"]].copy()
    pairs["previous_trip"] = previous.trip_id.shift()[eligible]
    pairs["previous_sequence"] = previous.stop_sequence.shift()[eligible].astype(int)
    pairs["short"] = gaps[eligible] < fraction * ordered.loc[eligible, "h0_s"]
    return pairs


def summarize_persistence(plan, complete, short_pairs):
    """Śledzi te same dwa kursy na sąsiednich przystankach wspólnej trasy."""
    times = plan.sort_values(["trip_id", "stop_sequence"])
    events = zip(times.trip_id, times.stop_sequence, strict=True)
    next_stop, previous_stop = {}, {}
    for first, second in pairwise(events):
        if first[0] == second[0]:
            next_stop[first] = second
            previous_stop[second] = first

    group_by_event = complete.set_index(["trip_id", "stop_sequence"])["group"].to_dict()
    short_by_pair = {
        tuple(
            sorted(
                ((r.trip_id, r.stop_sequence), (r.previous_trip, r.previous_sequence))
            )
        ): r.route_id
        for r in short_pairs.itertuples()
    }

    def step(pair, links):
        # Wspólna grupa potwierdza ten sam przystanek, kierunek i przedział,
        # a pełne pokrycie pozwala również stwierdzić, że parę rozdzielił inny autobus.
        first, second = (links.get(event) for event in pair)
        group = group_by_event.get(first)
        if group is None or group != group_by_event.get(second):
            return None
        return (first, second)

    rows = []
    for pair, route in short_by_pair.items():
        before = step(pair, previous_stop)
        after = step(pair, next_stop)
        later = step(after, next_stop) if after is not None else None
        rows.append(
            (
                route,
                1,
                before is not None,
                before in short_by_pair,
                after is not None,
                after in short_by_pair,
                later is not None,
                after in short_by_pair and later in short_by_pair,
            )
        )
    return (
        pd.DataFrame(
            rows,
            columns=[
                "route_id",
                "short",
                "previous_evaluable",
                "previous_short",
                "next_evaluable",
                "next_short",
                "two_next_evaluable",
                "two_next_short",
            ],
        )
        .groupby("route_id")
        .sum()
    )


def prepare_headways(net, events, settings):
    """Łączy grupy według planu z przyjazdami po kontroli jakości."""
    plan = plan_frame(net)
    check_schedule(events, plan)
    observed, _ = normalize(events, "obs")
    valid = observed.loc[
        np.isfinite(observed.arr_delay_s) & observed.vehicle_id.notna()
    ]
    routes = set(net.trips.route_id.astype(str))
    cohort = headway_cohort(net, routes, settings).assign(service_date=net.service_date)
    joined = cohort.merge(
        valid[KEY + ["arr_delay_s", "vehicle_id"]],
        on=KEY,
        how="left",
        validate="one_to_one",
    )
    joined["actual_s"] = joined.arr_s + joined.arr_delay_s
    joined["observed"] = joined.actual_s.notna()
    joined["complete"] = joined.groupby("group")["observed"].transform("all")
    return plan, observed, joined


def summarize_day(net, events, settings):
    """Porównuje GPS i rozkład na pełnych grupach oraz mierzy pokrycie GPS."""
    plan, _, joined = prepare_headways(net, events, settings)
    routes = set(net.trips.route_id.astype(str))
    coverage = (
        joined.groupby("route_id")
        .agg(
            planned_arrivals=("trip_id", "size"),
            observed_arrivals=("observed", "sum"),
            complete_arrivals=("complete", "sum"),
        )
        .reindex(sorted(routes))
        .rename_axis("route_id")
    )
    complete = joined.loc[joined.complete]
    fraction = settings["bunching_fraction"]
    gps_pairs = adjacent_pairs(complete, "actual_s", "vehicle_id", fraction)
    gps = gps_pairs.groupby("route_id").short.agg(pairs="size", short="sum")
    schedule = count_pairs(complete, "arr_s", "block_key", fraction)
    available = count_pairs(
        joined.loc[joined.observed], "actual_s", "vehicle_id", fraction
    )
    daily = (
        coverage.join(gps.add_prefix("gps_"))
        .join(schedule.add_prefix("gtfs_"))
        .join(available.add_prefix("available_gps_"))
        .fillna(0)
        .astype(int)
        .reset_index()
    )
    persistence = summarize_persistence(plan, complete, gps_pairs.loc[gps_pairs.short])
    return daily, persistence.reset_index()


def verified_test_inputs(root):
    """Sprawdza zgodność migawek i archiwów GTFS z końcową oceną."""
    cohort = root / "cohort-inputs"
    raw = root / "raw-inputs"
    cohorts = json.loads((cohort / "snapshot.json").read_text())
    raw_manifest = json.loads((raw / "snapshot.json").read_text())
    sources = json.loads((root / "comparison-test/run.json").read_text())["identity"]
    if sources["cohorts"] != sha256(cohort / "snapshot.json") or sources[
        "raw"
    ] != sha256(raw / "snapshot.json"):
        raise ValueError("Źródła analizy różnią się od końcowego TEST")
    static_files = {
        name: checksum
        for name, checksum in raw_manifest["files"].items()
        if name.startswith("static/")
    }
    if static_files.keys() != {
        f"static/{p.name}" for p in (raw / "static").glob("*.zip")
    }:
        raise ValueError("Zestaw rozkładów GTFS różni się od migawki")
    for name, checksum in static_files.items():
        if sha256(raw / name) != checksum:
            raise ValueError(f"Zmieniony plik rozkładu: {name}")
    return cohorts, sources


def analyze(root, output, persistence_output=None):
    """Zapisuje dobowe wyniki według linii z zamrożonych przyjazdów i rozkładów."""
    cohorts, _ = verified_test_inputs(root)
    cohort = root / "cohort-inputs"
    days = cohorts["metadata"]["cohorts"]["test"]
    settings = yaml.safe_load((ROOT / "configs/config.yaml").read_text())["scenarios"][
        "bunching"
    ]
    index = index_schedule(load_schedule(root / "raw-inputs/static"))
    results, persistence_results = [], []
    for day in days:
        name = f"events/{day}.parquet"
        if sha256(cohort / name) != cohorts["files"][name]:
            raise ValueError(f"Zmienione obserwacje dla {day}")
        print(f"Analiza odstępów: {day}", file=sys.stderr, flush=True)
        net = build_network(index, day, "Europe/Warsaw")
        events = pd.read_parquet(cohort / name)
        daily, persistence = summarize_day(net, events, settings)
        results.append(daily.assign(service_date=day))
        persistence_results.append(persistence.assign(service_date=day))
    pd.concat(results, ignore_index=True).to_csv(output, index=False)
    if persistence_output is not None:
        pd.concat(persistence_results, ignore_index=True).to_csv(
            persistence_output, index=False
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--persistence-output", type=Path)
    args = parser.parse_args()
    analyze(args.root, args.output, args.persistence_output)
