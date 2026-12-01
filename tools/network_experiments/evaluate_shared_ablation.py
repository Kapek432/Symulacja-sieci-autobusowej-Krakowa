"""Ocenia pełny DES i DES bez wspólnego składnika na zamrożonych dobach."""

import argparse
import json
import tempfile
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd

from krakbus.calib.leave_line_out import check_schedule, plan_frame
from krakbus.calib.registry import ModelRegistry
from krakbus.calib.snapshot import sha256, verify_snapshot
from krakbus.calib.summary import KEY
from krakbus.ingest.gtfs_versions import load_schedule
from krakbus.observed.events import index_schedule
from krakbus.sim.chronological import chronological_boundary, run_chronological
from krakbus.sim.network import build_network, select_trips
from krakbus.sim.noise import draw_noise
from krakbus.validation.ablations import transform_noise
from krakbus.validation.artifacts import completed_partition, open_run, write_partition
from krakbus.validation.shared import score_shared_segments

CONFIG = Path("configs/experiments/city-20261107")
PAIR_KEYS = ["service_date", "route_a", "route_b"]


def _read_day(static, root, day, source):
    feed = static / source["gtfs"]
    observed = root / "events" / f"{day}.parquet"
    if (
        sha256(feed) != source["gtfs_sha256"]
        or sha256(observed) != source["events_sha256"]
    ):
        raise ValueError(f"Zmienione wejścia dla {day}")
    with tempfile.TemporaryDirectory() as tmp:
        (Path(tmp) / feed.name).symlink_to(feed.resolve())
        net = build_network(
            index_schedule(load_schedule(Path(tmp))), day, "Europe/Warsaw"
        )
    plan = plan_frame(net)
    groups = plan.groupby("trip_id", sort=False)
    plan["next_sequence"] = groups.stop_sequence.shift(-1)
    plan["to_stop"] = groups.stop_id.shift(-1)
    events = pd.read_parquet(observed).assign(
        arr_good=lambda rows: rows.arr_ok, dep_good=lambda rows: rows.dep_ok
    )
    check_schedule(events, plan)
    return net, plan, events


def _arrival_support(net, observed):
    good = observed.arr_good & np.isfinite(observed.arr_delay_s)
    stop_rows = net.stop_times[KEY[1:]].reset_index(names="stop_row")
    return observed.loc[good, KEY[1:] + ["arr_delay_s"]].merge(
        stop_rows, on=KEY[1:], how="left", validate="many_to_one"
    )


def _arrival_metrics(predicted, observed):
    error = predicted - observed
    median, p90 = np.quantile(np.abs(predicted), [0.5, 0.9])
    return {
        "n": len(observed),
        "mae_s": float(np.abs(error).mean()),
        "bias_s": float(error.mean()),
        "median_abs_schedule_s": float(median),
        "p90_abs_schedule_s": float(p90),
    }


def _run_day(day, source, args, registry, pairs, centres, protocol):
    net, plan, observed = _read_day(args.static, args.m6, day, source)
    active = set(net.trips.route_id)
    day_pairs = pairs.loc[pairs.route_a.isin(active) & pairs.route_b.isin(active)]
    routes = set(day_pairs.route_a) | set(day_pairs.route_b)
    arrivals = _arrival_support(net, observed)
    if arrivals.empty or arrivals.stop_row.isna().any():
        raise ValueError(f"Brak pokrycia przyjazdów {day}")
    arrival_rows = arrivals.stop_row.to_numpy(int)
    observed_delay = arrivals.arr_delay_s.to_numpy(float)
    median, p90 = np.quantile(np.abs(observed_delay), [0.5, 0.9])
    gps_distribution = {
        "gps_median_abs_schedule_s": float(median),
        "gps_p90_abs_schedule_s": float(p90),
    }
    timetable = _arrival_metrics(np.zeros_like(observed_delay), observed_delay)
    gps = (
        observed.loc[
            observed.route_id.isin(routes),
            KEY + ["arr_delay_s", "dep_delay_s", "arr_good", "dep_good"],
        ]
        .assign(
            arr_delay_s=lambda x: x.arr_delay_s.where(x.arr_good),
            dep_delay_s=lambda x: x.dep_delay_s.where(x.dep_good),
        )
        .groupby(KEY, as_index=False)[["arr_delay_s", "dep_delay_s"]]
        .median()
    )
    local_plan = plan.loc[plan.route_id.isin(routes)]
    gps_scores = score_shared_segments(
        day_pairs, centres, local_plan, gps, gps, protocol
    )
    gps_scores = gps_scores.loc[
        gps_scores.window.eq(-1), PAIR_KEYS + ["n", "correlation", "status"]
    ]
    events = net.stop_times[KEY[1:]].assign(service_date=day)
    events = events.loc[
        events.trip_id.isin(net.trips.index[net.trips.route_id.isin(routes)])
    ]
    event_rows = events.index.to_numpy(int)

    cfg, _ = registry.resolve(sorted(active))
    model = replace(cfg.model, min_travel_s=1.0)
    selected = select_trips(net, None)
    for seed in protocol.seeds:
        key = f"day-{day}-s{seed}"
        if completed_partition(args.out, key):
            continue
        noise = draw_noise(net, model, seed)
        starts = chronological_boundary(net, selected, noise, model, None)
        metrics = [
            {
                "day": day,
                "seed": seed,
                "variant": "schedule",
                **timetable,
                **gps_distribution,
            }
        ]
        simulated = []
        for idx, (variant, current) in enumerate(
            (("full", noise), ("no_u", transform_noise(noise, "no_u")))
        ):
            delay = run_chronological(net, selected, current, model, starts)
            if not np.isfinite(delay).all():
                raise ValueError(f"Nieskończone czasy dla {day}/{seed}/{variant}")
            metrics.append(
                {
                    "day": day,
                    "seed": seed,
                    "variant": variant,
                    **_arrival_metrics(delay[arrival_rows], observed_delay),
                    **gps_distribution,
                }
            )
            # Silnik chronologiczny zachowuje rozkładowy czas postoju, więc oba
            # zdarzenia na przystanku mają to samo opóźnienie.
            d = delay[event_rows]
            simulated.append(
                events.assign(replication=idx, arr_delay_s=d, dep_delay_s=d)
            )
        scores = score_shared_segments(
            day_pairs, centres, local_plan, pd.concat(simulated), gps, protocol
        )
        scores = scores.loc[scores.window.eq(-1)].assign(
            variant=lambda x: x.replication.map({0: "full", 1: "no_u"}), seed=seed
        )
        scores = scores.merge(
            gps_scores, on=PAIR_KEYS, validate="many_to_one", suffixes=("", "_gps")
        )
        if len(scores) != 2 * len(gps_scores) or not scores.n.eq(scores.n_gps).all():
            raise ValueError(f"Różne komórki oceny dla {day}/{seed}")
        write_partition(
            args.out,
            key,
            {"shared.parquet": scores, "arrivals.parquet": pd.DataFrame(metrics)},
        )
    print(
        f"{day}: {len(arrivals)} przyjazdów, {gps_scores.status.eq('ok').sum()} par linii z korelacją",
        flush=True,
    )


def main():
    """Porównuje warianty na wspólnych kluczach i zapisuje partycję doby i ziarna."""
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("static", "m6", "graph", "out"):
        parser.add_argument(f"--{arg}", required=True, type=Path)
    args = parser.parse_args()
    path = CONFIG / "city-evaluation.json"
    manifest = json.loads(path.read_text())
    verify_snapshot(args.graph)
    if sha256(args.graph / "snapshot.json") != manifest["shared_graph_sha256"]:
        raise ValueError("Zmieniony graf par linii")
    pilot = json.loads((CONFIG / "disruptions.json").read_text())
    registry_path = args.m6 / "scaleout-remaining-v1/registry"
    verify_snapshot(registry_path)
    digest = sha256(registry_path / "snapshot.json")
    if digest != pilot["inputs_sha256"]["registry"]:
        raise ValueError("Zmieniony rejestr parametrów")
    registry = ModelRegistry.load(registry_path)
    pairs = pd.read_parquet(args.graph / "external-shared-pairs.parquet")
    centres = pd.read_parquet(args.graph / "training-centres.parquet")
    protocol = SimpleNamespace(
        **{k: manifest[k] for k in ("seeds", "min_n", "window_s")}
    )
    open_run(
        args.out,
        {
            "evaluation_sha256": sha256(path),
            "registry_sha256": digest,
            "arrival_metrics_version": 2,
        },
        resume=True,
    )
    for day, source in manifest["held_out"].items():
        _run_day(day, source, args, registry, pairs, centres, protocol)


if __name__ == "__main__":
    main()
