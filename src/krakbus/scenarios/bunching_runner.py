"""Wersjonowany eksperyment SimPy zbijania autobusów M5 #35."""

import argparse
import json
import logging
import time
from dataclasses import replace
from importlib.metadata import version
from pathlib import Path

import numpy as np
import pandas as pd

from krakbus.calib.context import CalibrationContext
from krakbus.calib.snapshot import sha256, verify_snapshot
from krakbus.config import DEFAULT_CONFIG, ROOT
from krakbus.scenarios.bunching_metrics import headway_cohort, measure_bunching
from krakbus.scenarios.protocol import read_yaml
from krakbus.scenarios.threshold_inputs import load_design, prepare_inputs
from krakbus.sim.chronological import chronological_boundary, run_chronological
from krakbus.sim.chronological_interactions import (
    InteractionDomainError,
    run_chronological_interactions,
)
from krakbus.sim.model import base_increments, trip_l_min
from krakbus.sim.network import chain_order, select_trips
from krakbus.sim.noise import draw_noise
from krakbus.validation.artifacts import completed_partition, open_run, write_partition

LOG = logging.getLogger(__name__)


def audit_interactions(net, selected, result, model, ends):
    """Sprawdza fizyczne czasy wszystkich wybranych trajektorii i brzegów.

    Args:
        net: Pełna sieć dnia z oryginalnym rozkładem [s].
        selected: Pozycje symulowanych kursów.
        result: InteractionDelays z rzeczywistymi zegarami [s].
        model: Parametry minimów jazdy i obrotu [s].
        ends: Bank końcowych opóźnień poprzedników [s] lub None.

    Returns:
        Słownik diagnostyk: liczba sprawdzonych zdarzeń/brzegów, minimalna jazda,
        udział jazdy na minimum, największe opóźnienie i błąd zgodności zegara [s].

    Raises:
        AssertionError: Niepełny przebieg, niespójny zegar, jazda, postój lub obrót.
    """
    tr, st = net.trips, net.stop_times
    first = tr.row_start.to_numpy(int)
    last = first + tr.n_rows.to_numpy(int) - 1
    rows = np.concatenate([np.arange(first[p], last[p] + 1) for p in selected])
    seg = np.concatenate([np.arange(first[p], last[p]) for p in selected])
    arr, dep = result.arrival_clock, result.departure_clock
    assert np.isfinite(arr[rows]).all() and np.isfinite(dep[rows]).all()
    np.testing.assert_allclose(
        arr[rows],
        st.arr_s.to_numpy()[rows] + result.arrival_delay[rows],
        atol=1e-6,
        rtol=0,
    )
    np.testing.assert_allclose(
        dep[rows],
        st.dep_s.to_numpy()[rows] + result.departure_delay[rows],
        atol=1e-6,
        rtol=0,
    )
    np.testing.assert_allclose(
        dep[rows] - arr[rows], (st.dep_s - st.arr_s).to_numpy()[rows], atol=1e-6, rtol=0
    )
    duration = arr[seg + 1] - dep[seg]
    assert np.all(duration >= model.min_travel_s - 1e-6)
    minimum = trip_l_min(net, model)
    order = chain_order(net, selected)
    linked = order.loc[order.prev_sel.ge(0)]
    p, q = linked.trip.to_numpy(int), linked.prev_sel.to_numpy(int)
    assert np.all(arr[first[p]] >= arr[last[q]] - 1e-6)
    assert np.all(dep[first[p]] >= arr[last[q]] + minimum[p] - 1e-6)
    checked = 0
    if ends is not None:
        for p in order.loc[order.prev_sel.lt(0), "trip"]:
            previous = tr.prev_trip.iloc[p]
            if previous in ends and np.isfinite(ends[previous]):
                available = tr.loc[previous, "end_s"] + ends[previous]
                assert arr[first[p]] >= available - 1e-6
                assert dep[first[p]] >= available + minimum[p] - 1e-6
                checked += 1
    return {
        "events_checked": len(rows),
        "boundary_checked": checked,
        "minimum_actual_travel_s": float(duration.min()),
        "floor_fraction": float(
            np.isclose(duration, model.min_travel_s, atol=1e-6, rtol=0).mean()
        ),
        "max_delay_s": float(result.arrival_delay[rows].max()),
        "max_clock_difference_s": float(
            abs(
                arr[rows] - st.arr_s.to_numpy()[rows] - result.arrival_delay[rows]
            ).max()
        ),
    }


def run_bunching(
    output, *, mode="smoke", resume=False, smoke_reference=None, design=None
):
    """Wykonuje audyt, smoke N=1 albo pełną sparowaną siatkę N=30.

    Args:
        output: Katalog nowego artefaktu, dane poza Gitem.
        mode: audit, smoke albo full.
        resume: Wznowienie wyłącznie przy identycznej tożsamości.
        design: Jawny YAML nowego skanu; None zachowuje projekt historyczny.
        smoke_reference: Zweryfikowany raport smoke wymagany dla full.

    Returns:
        Katalog run.json i niezmiennych partycji wejść, kohort, wymuszeń i wyników.

    Raises:
        ValueError: Niepoprawny etap, źródła, konfiguracja lub niezgodny smoke.
        AssertionError: Brak zgodności gamma=0 z C1 lub naruszenie chronologii.
    """
    if mode not in {"audit", "smoke", "full"}:
        raise ValueError("nieobsługiwany etap zbijania")
    output = Path(output)
    design = Path(design or ROOT / "docs/experiments/REZERWA_PROTOKOL.yaml")
    raw = load_design(design)
    config = read_yaml(DEFAULT_CONFIG)
    settings = dict(config["scenarios"]["bunching"])
    for key in ["bootstrap_resamples", "confidence"]:
        settings[key] = config["scenarios"][key]
    if (
        settings["m3_gamma_high"]
        != config["calibration"]["interaction_fit"]["gamma_bounds"]["high"]
    ):
        raise ValueError("zmieniony zakres M3")
    gammas = settings["gammas"]
    if (
        not gammas
        or gammas[0] != 0
        or len(set(gammas)) != len(gammas)
        or not np.isfinite(gammas).all()
        or min(gammas) < 0
        or settings["replications"] < 30
        or settings["smoke_replications"] != 1
        or set(settings["scopes"]) != {"route", "stop"}
        or settings["window_s"][1] <= settings["window_s"][0]
        or settings["bin_s"] <= 0
        or settings["min_events"] < 3
        or not 0 < settings["bunching_fraction"] < 1
        or settings["dense_route"] not in settings["routes"]
    ):
        raise ValueError("niepoprawna konfiguracja #35")
    inputs, cfg, origins, _ = prepare_inputs(raw)
    model = replace(cfg.model, min_travel_s=settings["min_travel_s"])
    reps = (
        settings["replications"] if mode == "full" else settings["smoke_replications"]
    )
    identity = {
        "revision": "M5-35-chronological-interactions-v1",
        "mode": mode,
        "settings": settings,
        "days": raw["days"],
        "replications_used": reps,
        "inputs": inputs.fingerprints,
        "origins": {r: origins[r] for r in settings["routes"]},
        "protocol_sha256": sha256(ROOT / "docs/experiments/ZBIJANIE_PROTOKOL.md"),
        "config_sha256": sha256(DEFAULT_CONFIG),
        "design_sha256": sha256(design),
        "code": {
            str(p.relative_to(ROOT)): sha256(p)
            for p in sorted((ROOT / "src/krakbus").rglob("*.py"))
        },
        "libraries": {
            name: version(name)
            for name in ["numpy", "pandas", "pyarrow", "PyYAML", "simpy", "matplotlib"]
        },
    }
    if mode == "full":
        if smoke_reference is None:
            raise ValueError("full wymaga zaliczonego smoke")
        smoke_reference = Path(smoke_reference)
        smoke = json.loads((smoke_reference / "run.json").read_text())["identity"]
        checks = json.loads((smoke_reference / "checks.json").read_text())
        for key in [
            "settings",
            "inputs",
            "origins",
            "protocol_sha256",
            "config_sha256",
            "design_sha256",
            "code",
            "days",
            "libraries",
        ]:
            if identity[key] != smoke[key]:
                raise ValueError(f"niezgodny smoke: {key}")
        if (
            smoke["mode"] != "smoke"
            or not checks["complete"]
            or checks["run_sha256"] != sha256(smoke_reference / "run.json")
        ):
            raise ValueError("niezaliczony smoke")
        identity["smoke_reference_sha256"] = sha256(smoke_reference / "run.json")
    open_run(output, identity, resume=resume)
    if not completed_partition(output, "inputs"):
        sources = {
            "config.yaml": DEFAULT_CONFIG,
            "protocol.md": ROOT / "docs/experiments/ZBIJANIE_PROTOKOL.md",
            "design.yaml": design,
        }
        for name, spec in raw["model"].items():
            if isinstance(spec, dict) and "path" in spec:
                root = ROOT / spec["path"]
                record = verify_snapshot(root)
                for path in record["files"]:
                    sources[f"{name}/{path}"] = root / path
                sources[f"{name}/snapshot.json"] = root / "snapshot.json"
        write_partition(
            output,
            "inputs",
            {},
            sources=sources,
            expected_sources={k: sha256(v) for k, v in sources.items()},
        )
    panels = {"corridor": settings["routes"], "dense": [settings["dense_route"]]}
    cohorts = {}
    for day in raw["days"]:
        for panel, routes in panels.items():
            cohort = headway_cohort(inputs.networks[day], routes, settings)
            cohorts[day, panel] = cohort
            key = f"cohort-{day}-{panel}"
            if not completed_partition(output, key):
                write_partition(
                    output, key, {"cohort.parquet": cohort.reset_index(names="row")}
                )
    if mode == "audit":
        return output
    for day in raw["days"]:
        net = inputs.networks[day]
        for rep in range(reps):
            keys = [f"{day}-{panel}-{rep:04d}" for panel in panels]
            if all(completed_partition(output, key) for key in keys):
                continue
            seed = CalibrationContext.day_seed(settings["base_seed"] + rep, day)
            noise = draw_noise(net, model, seed)
            increments = base_increments(net, noise, model)
            forcing = f"forcing-{day}-{rep:04d}"
            if not completed_partition(output, forcing):
                write_partition(
                    output,
                    forcing,
                    {
                        "increments.parquet": pd.DataFrame({"increment_s": increments}),
                        "delta.parquet": pd.DataFrame(
                            {"trip_id": net.trips.index, "delta_s": noise.delta}
                        ),
                    },
                )
            for panel, routes in panels.items():
                key = f"{day}-{panel}-{rep:04d}"
                if completed_partition(output, key):
                    continue
                start = time.monotonic()
                selected = select_trips(net, routes)
                ends = inputs.boundary.draw(net, routes, seed)
                starts = chronological_boundary(net, selected, noise, model, ends)
                reference = run_chronological(net, selected, noise, model, starts)
                active = np.isfinite(reference)
                rows, group_rows, demo, audits = [], [], [], []
                for scope in settings["scopes"]:
                    for gamma in gammas:
                        variant = replace(model, gamma=gamma)
                        labels = {
                            "service_date": day,
                            "panel": panel,
                            "scope": scope,
                            "gamma": gamma,
                            "replication": rep,
                            "seed": seed,
                        }
                        LOG.debug("#35 %s scope=%s gamma=%s", key, scope, gamma)
                        try:
                            result = run_chronological_interactions(
                                net,
                                selected,
                                increments,
                                noise.delta,
                                variant,
                                starts,
                                scope,
                                max_delay_s=settings["max_delay_s"],
                            )
                        except InteractionDomainError as error:
                            if gamma == 0:
                                raise
                            rows.append(
                                labels
                                | {
                                    "rejected": 1.0,
                                    "status": "outside_model_domain",
                                    "cv_h": np.nan,
                                    "close_fraction": np.nan,
                                    "mean_headway_s": np.nan,
                                    "first_found": np.nan,
                                    "restricted_first_s": np.nan,
                                    "outside_window_fraction": np.nan,
                                    "n_pairs": 0,
                                    "n_groups": int(
                                        cohorts[day, panel].group.nunique()
                                    ),
                                }
                            )
                            audits.append(
                                labels
                                | {
                                    "status": "outside_model_domain",
                                    "first_rejected_delay_s": error.delay_s,
                                }
                            )
                            continue
                        audit = audit_interactions(net, selected, result, variant, ends)
                        if gamma == 0:
                            diff = float(
                                abs(
                                    result.arrival_delay[active] - reference[active]
                                ).max()
                            )
                            np.testing.assert_allclose(
                                result.arrival_delay[active],
                                reference[active],
                                atol=1e-6,
                                rtol=0,
                            )
                            audit["baseline_max_difference_s"] = diff
                        values, groups = measure_bunching(
                            cohorts[day, panel], result.arrival_clock, settings
                        )
                        labels = {
                            "service_date": day,
                            "panel": panel,
                            "scope": scope,
                            "gamma": gamma,
                            "replication": rep,
                            "seed": seed,
                        }
                        rows.append(
                            values | labels | {"rejected": 0.0, "status": "valid"}
                        )
                        group_rows.append(groups.assign(**labels))
                        audits.append(audit | labels | {"status": "valid"})
                        if (
                            rep == 0
                            and day == raw["days"][0]
                            and panel == "dense"
                            and scope == "route"
                            and gamma in settings["demo_gammas"]
                        ):
                            indices = np.flatnonzero(active)
                            events = net.stop_times.iloc[indices].copy()
                            events["arr_clock_s"] = result.arrival_clock[indices]
                            events["dep_clock_s"] = result.departure_clock[indices]
                            demo.append(events.assign(**labels))
                tables = {
                    "samples.parquet": pd.DataFrame(rows),
                    "groups.parquet": pd.concat(group_rows, ignore_index=True),
                    "audit.parquet": pd.DataFrame(audits),
                }
                if demo:
                    tables["demo.parquet"] = pd.concat(demo, ignore_index=True)
                if mode == "full" and rep == 0:
                    expected = pd.read_parquet(
                        smoke_reference / "partitions" / key / "samples.parquet"
                    )
                    pd.testing.assert_frame_equal(tables["samples.parquet"], expected)
                tables["timing.parquet"] = pd.DataFrame(
                    [{"elapsed_before_write_s": time.monotonic() - start}]
                )
                write_partition(output, key, tables)
                LOG.info(
                    "#35 %s: %s wariantów, %.2f s",
                    key,
                    len(rows),
                    time.monotonic() - start,
                )
    return output


def main():
    """Uruchamia etap eksperymentu #35 ze sprawdzanym wznowieniem."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--design", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--mode", choices=["audit", "smoke", "full"], default="smoke")
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--smoke-reference", type=Path)
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO)
    run_bunching(
        args.output,
        mode=args.mode,
        resume=args.resume,
        smoke_reference=args.smoke_reference,
        design=args.design,
    )


if __name__ == "__main__":
    main()
