"""Audyt, smoke i pełny zamrożony eksperyment nowej linii S6."""

import argparse
import json
import logging
from dataclasses import asdict, replace
from importlib.metadata import version
from pathlib import Path

import numpy as np
import pandas as pd

from krakbus.calib.context import CalibrationContext
from krakbus.calib.snapshot import load_network, sha256, verify_snapshot
from krakbus.config import DEFAULT_CONFIG, ROOT
from krakbus.observed.manifest import atomic_write_bytes
from krakbus.scenarios.new_line_audit import audit_trajectory, resource_record
from krakbus.scenarios.new_line_budget import match_budget
from krakbus.scenarios.new_line_metrics import score_direct_relations
from krakbus.scenarios.new_line_noise import extend_base_noise, remap_new_line_noise
from krakbus.scenarios.new_line_profiles import (
    build_donor_profiles,
    load_new_line_design,
)
from krakbus.scenarios.new_line_schedule import assign_added_blocks, build_new_line
from krakbus.scenarios.protocol import read_yaml
from krakbus.scenarios.threshold_inputs import prepare_inputs
from krakbus.sim.chronological import run_chronological
from krakbus.sim.noise import draw_noise
from krakbus.validation.artifacts import completed_partition, open_run, write_partition

LOG = logging.getLogger(__name__)
RELATIONS = (
    ("10065", "7426"),
    ("7426", "11514"),
    ("11514", "9916"),
    ("9916", "10064"),
    ("10065", "11514"),
    ("11514", "10064"),
)


def _prepare(raw, settings):
    inputs, cfg, origins, _ = prepare_inputs(raw)
    if set(raw["calib_days"]) != set(inputs.split["calib"]):
        raise ValueError("niezgodne dni calib")
    base = replace(cfg.model, gamma=0, min_travel_s=settings["min_travel_s"])
    bundles = {}
    for label in settings["model_bundles"]:
        if label == "frequent":
            local = inputs.registry.groups["frequent"]
        else:
            if origins.get(label) != "route":
                raise ValueError("brak lokalnego modelu dawcy")
            local = base.routes[label]
        bundles[label] = replace(base, routes=base.routes | {raw["route_id"]: local})
    root = ROOT / raw["model"]["evaluation"]["path"]
    nets = {day: load_network(root, day) for day in raw["calib_days"]}
    profiles = build_donor_profiles(nets, raw["pieces"], bin_s=settings["bin_s"])
    sources = {}
    for name, spec in raw["model"].items():
        if isinstance(spec, dict) and "path" in spec:
            folder = ROOT / spec["path"]
            record = verify_snapshot(folder)
            sources[f"{name}/snapshot.json"] = folder / "snapshot.json"
            for filename in record["files"]:
                sources[f"{name}/{filename}"] = folder / filename
    return inputs, base, origins, bundles, profiles, sources


def _settings(config):
    raw = read_yaml(config)["scenarios"]
    s = dict(raw["new_line"])
    s.update(
        bootstrap_resamples=raw.get("bootstrap_resamples", 1000),
        confidence=raw.get("confidence", 0.95),
    )
    if (
        s["gamma"] != 0
        or s["min_travel_s"] <= 0
        or s["replications"] < 30
        or s["smoke_replications"] != 1
        or s["window_s"][0] >= s["window_s"][1]
        or not s["headways_s"]
        or any(h <= 0 or not isinstance(h, int) for h in s["headways_s"])
        or s["min_turnaround_s"] < 360
        or not 0 <= s["budget_tolerance"] < 1
        or not s["model_bundles"]
        or len(set(s["model_bundles"])) != len(s["model_bundles"])
    ):
        raise ValueError("niepoprawne ustawienia S6")
    return s


def _materialize(inputs, profiles, raw, bundles, settings):
    plans = {}
    resources = []
    tables = {}
    minimum = max(
        settings["min_turnaround_s"],
        *(m.routes.get(raw["route_id"], m).loop.l_min_s for m in bundles.values()),
    )
    for day in raw["days"]:
        net = inputs.networks[day]
        plans[day, "baseline", 0] = net
        tables[f"{day}-baseline-trips.parquet"] = net.trips.reset_index()
        tables[f"{day}-baseline-stops.parquet"] = net.stop_times
        tables[f"{day}-baseline-segments.parquet"] = net.segments.reset_index()
        resources.append(
            dict(day=day, offer="baseline", headway_s=0, **resource_record(net, ()))
        )
        for h in settings["headways_s"]:
            LOG.info("S6 plan %s odstęp %ss", day, h)
            new, lineage = build_new_line(net, profiles, raw, h)
            ids = tuple(lineage.loc[lineage.action.eq("inserted"), "trip_id"])
            new = assign_added_blocks(new, ids, minimum)
            cost = resource_record(new, ids)
            strengthening, other, match = match_budget(
                net, cost["occupied_hours"], raw, minimum
            )
            for offer, target, lin, record in [
                ("new_line", new, lineage, cost),
                (
                    "strengthening",
                    strengthening,
                    other,
                    resource_record(
                        strengthening,
                        tuple(other.loc[other.action.eq("inserted"), "trip_id"]),
                    ),
                ),
            ]:
                plans[day, offer, h] = target
                r = dict(day=day, offer=offer, headway_s=h, **record)
                if offer == "strengthening":
                    r.update(
                        relative_mismatch=match["relative_mismatch"],
                        budget_matched=match["budget_matched"],
                        every=json.dumps(match["every"], sort_keys=True),
                    )
                resources.append(r)
                tag = f"{day}-{offer}-{h}"
                tables[tag + "-trips.parquet"] = target.trips.reset_index()
                tables[tag + "-stops.parquet"] = target.stop_times
                tables[tag + "-segments.parquet"] = target.segments.reset_index()
                tables[tag + "-lineage.parquet"] = lin
    tables["resources.parquet"] = pd.DataFrame(resources)
    tables["profiles.parquet"] = profiles
    return plans, tables


def _score(net, delay, labels, settings):
    events = net.stop_times.copy()
    events[["dep_s", "arr_s"]] = events[["dep_s", "arr_s"]].add(delay, axis=0)
    measured = score_direct_relations(
        net.stop_times, events, RELATIONS, tuple(settings["window_s"])
    )
    planned = score_direct_relations(
        net.stop_times, net.stop_times, RELATIONS, tuple(settings["window_s"])
    )
    measured["state"] = "realized"
    planned["state"] = "scheduled"
    metrics = pd.concat([measured, planned], ignore_index=True).assign(**labels)
    route_rows = []
    travel = events.arr_s.shift(-1) - events.dep_s
    travel = travel.where(net.stop_times.seg_id.ge(0))
    first = net.trips.row_start.to_numpy(int)
    last = first + net.trips.n_rows.to_numpy(int) - 1
    durations = pd.Series(
        events.arr_s.to_numpy()[last] - events.dep_s.to_numpy()[first],
        index=net.trips.index,
    )
    for route, group in net.stop_times.assign(delay_s=delay).groupby(
        net.stop_times.trip_id.map(net.trips.route_id)
    ):
        route_rows.append(
            dict(
                route_id=str(route),
                mean_delay_s=float(group.delay_s.mean()),
                sigma_delay_s=float(group.delay_s.std(ddof=0)),
                p90_delay_s=float(group.delay_s.quantile(0.9)),
                mean_segment_travel_s=float(travel.loc[group.index].mean()),
                p90_segment_travel_s=float(travel.loc[group.index].quantile(0.9)),
                mean_trip_duration_s=float(
                    durations.loc[net.trips.route_id.astype(str).eq(str(route))].mean()
                ),
                p90_trip_duration_s=float(
                    durations.loc[
                        net.trips.route_id.astype(str).eq(str(route))
                    ].quantile(0.9)
                ),
                n_events=len(group),
                **labels,
            )
        )
    return metrics, pd.DataFrame(route_rows)


def run_new_line(
    output: Path,
    *,
    design: Path,
    config: Path,
    mode: str = "audit",
    resume: bool = False,
    smoke_reference: Path | None = None,
) -> Path:
    """Wykonuje niezmienne etapy eksperymentu S6 z kontrolą wspólnego baseline.

    Args:
        output: Nowy katalog artefaktu poza Gitem.
        design: YAML geometrii i źródeł.
        config: Konfiguracja z scenarios.new_line i bootstrapem.
        mode: audit (bez DES), smoke N=1/dzień albo full N=30/dzień.
        resume: Wznowienie przy identycznym kodzie, źródłach i ustawieniach.
        smoke_reference: Katalog zaliczonego smoke wymagany przed full.

    Returns:
        Katalog z run.json, niezmiennymi partycjami i checks.json po DES.

    Raises:
        ValueError: Zmienione źródła, tożsamość, niezgodny smoke lub chronologia.
    """
    if mode not in {"audit", "smoke", "full"}:
        raise ValueError("nieobsługiwany etap S6")
    if mode == "full" and smoke_reference is None:
        raise ValueError("full wymaga zgodnego smoke")
    settings = _settings(Path(config))
    raw = load_new_line_design(Path(design))
    raw["settings"] = settings
    inputs, base, origins, bundles, profiles, sources = _prepare(raw, settings)
    identity = {
        "revision": "S6-v1",
        "mode": mode,
        "settings": settings,
        "days": raw["days"],
        "inputs": inputs.fingerprints,
        "origins": origins,
        "models": {k: asdict(v) for k, v in bundles.items()},
        "config_sha": sha256(Path(config)),
        "design_sha": sha256(Path(design)),
        "code": {
            str(p.relative_to(ROOT)): sha256(p)
            for p in sorted((ROOT / "src/krakbus").rglob("*.py"))
        },
        "libraries": {
            name: version(name)
            for name in ["numpy", "pandas", "pyarrow", "PyYAML", "simpy", "matplotlib"]
        },
    }
    identity = json.loads(json.dumps(identity, sort_keys=True, allow_nan=False))
    if mode == "full":
        smoke_reference = Path(smoke_reference)
        old = json.loads((smoke_reference / "run.json").read_text())["identity"]
        checks = json.loads((smoke_reference / "checks.json").read_text())
        if (
            old["mode"] != "smoke"
            or any(v != old.get(k) for k, v in identity.items() if k != "mode")
            or not checks.get("complete")
            or checks.get("run_sha256") != sha256(smoke_reference / "run.json")
        ):
            raise ValueError("niezgodny albo niezaliczony smoke")
        for key in checks["partitions"]:
            if not completed_partition(smoke_reference, key):
                raise ValueError("niekompletny smoke")
        identity["smoke_reference_sha"] = sha256(smoke_reference / "run.json")
    output = Path(output)
    open_run(output, identity, resume=resume)
    if not completed_partition(output, "inputs"):
        sources = sources | {"config.yaml": Path(config), "design.yaml": Path(design)}
        write_partition(
            output,
            "inputs",
            {},
            sources=sources,
            expected_sources={k: sha256(p) for k, p in sources.items()},
        )
    plans, tables = _materialize(inputs, profiles, raw, bundles, settings)
    if not completed_partition(output, "plans"):
        write_partition(output, "plans", tables)
    if mode == "audit":
        return output
    replicas = (
        settings["replications"] if mode == "full" else settings["smoke_replications"]
    )
    completed = []
    maximum = 0.0
    for day in raw["days"]:
        original = inputs.networks[day]
        targets = [v for k, v in plans.items() if k[0] == day]
        bank_net = max(targets, key=lambda n: len(n.segments))
        horizon = max(
            float(n.stop_times[["arr_s", "dep_s"]].max().max()) for n in targets
        )
        old_keys = pd.MultiIndex.from_frame(
            original.stop_times[["trip_id", "stop_sequence"]]
        )
        for rep in range(replicas):
            key = f"{day}-{rep:04d}"
            completed.append(key)
            if completed_partition(output, key):
                record = pd.read_parquet(output / "partitions" / key / "audit.parquet")
                maximum = max(maximum, float(record.original_error_s.max()))
                continue
            LOG.info("S6 %s replikacja %s/%s", day, rep + 1, replicas)
            seed = CalibrationContext.day_seed(settings["base_seed"] + rep, day)
            old_noise = draw_noise(original, base, seed)
            bank = extend_base_noise(original, old_noise, bank_net, base, seed, horizon)
            reference = run_chronological(
                original, np.arange(len(original.trips)), old_noise, base, {}
            )
            scores = []
            route_scores = []
            audits = []
            for (date, offer, h), net in plans.items():
                if date != day:
                    continue
                selected_bundles = (
                    bundles.items() if offer == "new_line" else [("shared", base)]
                )
                for bundle, model in selected_bundles:
                    noise = remap_new_line_noise(
                        original, bank, net, model, seed, bank_network=bank_net
                    )
                    delay = (
                        reference
                        if offer == "baseline"
                        else run_chronological(
                            net, np.arange(len(net.trips)), noise, model, {}
                        )
                    )
                    audit = audit_trajectory(net, delay, model)
                    keys = pd.MultiIndex.from_frame(
                        net.stop_times[["trip_id", "stop_sequence"]]
                    )
                    error = float(
                        np.max(np.abs(delay[keys.get_indexer(old_keys)] - reference))
                    )
                    if error > 1e-6:
                        raise ValueError("chronologia: zmieniona trajektoria oryginału")
                    maximum = max(maximum, error)
                    labels = {
                        "day": day,
                        "rep": rep,
                        "offer": offer,
                        "headway_s": h,
                        "model": bundle,
                    }
                    measured, routes = _score(net, delay, labels, settings)
                    scores.append(measured)
                    route_scores.append(routes)
                    audits.append(dict(**labels, **audit, original_error_s=error))
            write_partition(
                output,
                key,
                {
                    "metrics.parquet": pd.concat(scores, ignore_index=True),
                    "routes.parquet": pd.concat(route_scores, ignore_index=True),
                    "audit.parquet": pd.DataFrame(audits),
                },
            )
    checks = {
        "complete": all(
            completed_partition(output, k) for k in ["inputs", "plans", *completed]
        ),
        "partitions": ["inputs", "plans", *completed],
        "original_trajectory_max_error_s": maximum,
        "run_sha256": sha256(output / "run.json"),
    }
    atomic_write_bytes(output / "checks.json", json.dumps(checks, indent=2).encode())
    return output


def main():
    """Obsługuje audyt, smoke i full S6 oraz kontrolowane wznowienie."""
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output", type=Path, required=True)
    p.add_argument(
        "--design", type=Path, default=ROOT / "docs/experiments/M5_S6_PROTOKOL.yaml"
    )
    p.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    p.add_argument("--mode", choices=["audit", "smoke", "full"], default="audit")
    p.add_argument("--resume", action="store_true")
    p.add_argument("--smoke-reference", type=Path)
    a = p.parse_args()
    logging.basicConfig(level=logging.INFO)
    run_new_line(
        a.output,
        design=a.design,
        config=a.config,
        mode=a.mode,
        resume=a.resume,
        smoke_reference=a.smoke_reference,
    )


if __name__ == "__main__":
    main()
