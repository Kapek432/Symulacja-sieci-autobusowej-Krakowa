"""Wersjonowany audyt, smoke i pełne źródłowe kaskady M5 #34."""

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
from krakbus.scenarios.cascade_core import prepare_trace, sample_sources, trace_cascade
from krakbus.scenarios.fixed_grid import grid_audit, grid_delays
from krakbus.scenarios.protocol import read_yaml
from krakbus.scenarios.reserve_schedule import materialize_reserve
from krakbus.scenarios.threshold_inputs import (
    load_design,
    prepare_inputs,
    scenario_reference,
    scope_routes,
)
from krakbus.sim.network import select_trips
from krakbus.validation.artifacts import completed_partition, open_run, write_partition

LOG = logging.getLogger(__name__)
C4_SHA = "46db5477cb5bc86d3a8fb25dcbd6a148c03804582c13353cddbdd5d2f7be769f"


def run_cascades(
    output: Path, *, mode="smoke", resume=False, smoke_reference=None, design=None
):
    """Wykonuje odrębny etap #34 ze stałym panelem źródeł i tłem C4.

    Args:
        output: Nowy katalog uruchomienia #34 z tożsamością i partycjami.
        mode: audit (same panele), smoke (10 źródeł, N=1) albo full (100, N=30).
        resume: Czy sprawdzić tożsamość i pominąć ukończone partycje.
        design: Jawny YAML nowego skanu; None zachowuje projekt historyczny.
        smoke_reference: Poprawny raport smoke wymagany przed full; ten sam kod,
            konfiguracja, panele i dane, inne wyłącznie liczebności wykonania.

    Returns:
        Katalog paneli, wymuszeń, rozmiarów kaskad i kontroli. Raport statystyczny
        jest osobnym krokiem i dopiero on oznacza smoke jako zaliczony.

    Raises:
        ValueError: Brak danych, zmiana źródeł, niewystarczająca populacja lub smoke.
        AssertionError: Naruszenie chronologii, stałej dawki lub zgodności z C4.
    """
    if mode not in {"audit", "smoke", "full"}:
        raise ValueError("nieobsługiwany etap kaskad")
    design_path = Path(design or ROOT / "docs/experiments/REZERWA_PROTOKOL.yaml")
    raw = load_design(design_path)
    cfg_raw = read_yaml(DEFAULT_CONFIG)["scenarios"]
    settings = dict(cfg_raw["cascades"])
    settings.update(
        bootstrap_resamples=cfg_raw["bootstrap_resamples"],
        confidence=cfg_raw["confidence"],
    )
    settings["sources_used"] = (
        settings["sources_per_day"]
        if mode == "full"
        else settings["smoke_sources_per_day"]
    )
    settings["replications_used"] = (
        settings["replications"] if mode == "full" else settings["smoke_replications"]
    )
    previous, reference_sha = scenario_reference(
        raw, "c4", ROOT / "data/processed/scenarios/m5-full-fixed-c4-v2", C4_SHA
    )
    c4 = json.loads((previous / "run.json").read_text())["identity"]
    verification = json.loads(
        (previous / ("checks.json" if design else "verification.json")).read_text()
    )
    if (
        not verification["full_n_complete"]
        or verification["run_sha256"] != reference_sha
    ):
        raise ValueError("nieukończona referencja C4")
    inputs, cfg, origins, accepted = prepare_inputs(raw)
    if inputs.fingerprints != c4["inputs"]:
        raise ValueError("inne wejścia niż C4")
    model = replace(cfg.model, min_travel_s=1.0)
    record = verify_snapshot(previous / "partitions/inputs")
    sources = {name: previous / "partitions/inputs" / name for name in record["files"]}
    expected = dict(record["files"])
    for name, path in [
        ("cascade-protocol.md", ROOT / "docs/experiments/KASKADY_PROTOKOL.md"),
        ("cascade-config.yaml", DEFAULT_CONFIG),
        ("cascade-design.yaml", design_path),
        ("c4-run.json", previous / "run.json"),
        (
            "c4-verification.json",
            previous / ("checks.json" if design else "verification.json"),
        ),
    ]:
        sources[name] = path
        expected[name] = sha256(path)
    identity = {
        "revision": "M5-34-single-source-v1",
        "mode": mode,
        "settings": settings,
        "days": raw["days"],
        "inputs": inputs.fingerprints,
        "origins": origins,
        "sources": expected,
        "noise_seeds": c4["seeds"],
        "code": {
            str(p.relative_to(ROOT)): sha256(p)
            for p in sorted((ROOT / "src/krakbus").rglob("*.py"))
        },
        "libraries": {
            name: version(name) for name in ["numpy", "pandas", "pyarrow", "PyYAML"]
        },
    }
    if mode == "full":
        if smoke_reference is None:
            raise ValueError("full wymaga zaliczonego smoke")
        smoke_reference = Path(smoke_reference)
        smoke = json.loads((smoke_reference / "run.json").read_text())["identity"]
        checks = json.loads((smoke_reference / "checks.json").read_text())
        if (
            smoke["mode"] != "smoke"
            or not checks["smoke_passed"]
            or smoke["code"] != identity["code"]
            or smoke["sources"] != identity["sources"]
        ):
            raise ValueError("niezgodny lub niezaliczony smoke")
        identity["smoke_reference_sha"] = sha256(smoke_reference / "run.json")
    open_run(output, identity, resume=resume)
    if not completed_partition(output, "inputs"):
        write_partition(
            output, "inputs", {}, sources=sources, expected_sources=expected
        )
    variants_by_day = {}
    panels = {}
    populations = []
    panel_tables = {}
    for day in raw["days"]:
        net = inputs.networks[day]
        variants = {
            m: materialize_reserve(net, model, m)[0] for m in settings["factors"]
        }
        variants_by_day[day] = variants
        for scope in raw["scopes"]:
            active = set(net.trips.route_id.astype(str))
            routes = scope_routes(raw, scope, active, accepted)
            panel, pop = sample_sources(
                net,
                variants[1.0],
                routes,
                seed=settings["source_seeds"][scope],
                count=settings["sources_per_day"],
                window=settings["source_window_s"],
            )
            panel["model_origin"] = panel.route_id.map(origins)
            panels[day, scope] = (routes, panel)
            panel_tables[f"{day}-{scope}.parquet"] = panel
            populations.append(pop | {"scope": scope, "service_date": day})
    panel_tables["populations.parquet"] = pd.DataFrame(populations)
    if not completed_partition(output, "panels"):
        write_partition(output, "panels", panel_tables)
    if mode == "audit":
        (output / "checks.json").write_text(
            json.dumps(
                {
                    "audit_passed": True,
                    "panels": len(panels),
                    "sampled_sources": sum(p["sampled_courses"] for p in populations),
                },
                indent=2,
            )
            + "\n"
        )
        return output
    for day in raw["days"]:
        net = inputs.networks[day]
        variants = variants_by_day[day]
        for rep in range(settings["replications_used"]):
            wanted = [f"{scope}-{day}-{rep:04d}" for scope in raw["scopes"]]
            if all(completed_partition(output, k) for k in wanted):
                continue
            forcing_key = f"forcing-{day}-{rep:04d}"
            ref = previous / "partitions" / forcing_key
            forcing_record = verify_snapshot(ref)
            if not completed_partition(output, forcing_key):
                write_partition(
                    output,
                    forcing_key,
                    {},
                    sources={name: ref / name for name in forcing_record["files"]},
                    expected_sources=forcing_record["files"],
                )
            increments = pd.read_parquet(
                ref / "increments.parquet"
            ).increment_s.to_numpy(float)
            delta = pd.read_parquet(ref / "delta.parquet").delta_s.to_numpy(float)
            day_seed = CalibrationContext.day_seed(c4["seeds"][rep], day)
            for scope in raw["scopes"]:
                key = f"{scope}-{day}-{rep:04d}"
                if completed_partition(output, key):
                    continue
                start = time.monotonic()
                routes, panel = panels[day, scope]
                selected = select_trips(net, routes)
                ends = inputs.boundary.draw(net, routes, day_seed)
                prepared = prepare_trace(net, variants, selected, model)
                baseline, _ = grid_delays(
                    net,
                    variants,
                    selected,
                    increments,
                    delta,
                    ends,
                    model,
                    np.zeros(len(net.stop_times), bool),
                    [0],
                )
                baseline_audit = grid_audit(
                    net, variants, selected, baseline, set(), model, ends
                )
                selected_panel = panel.iloc[: settings["sources_used"]]
                samples = []
                oracles = []
                for source in selected_panel.itertuples(index=False):
                    rows, effects = trace_cascade(
                        net,
                        variants,
                        selected,
                        baseline[:, 0],
                        increments,
                        delta,
                        model,
                        source.row,
                        amplitude=settings["amplitude_s"],
                        thresholds=settings["thresholds_s"],
                        origins=origins,
                        prepared=prepared,
                    )
                    rows = rows.assign(
                        source_index=source.source_index,
                        trip_id=source.trip_id,
                        stop_sequence=source.stop_sequence,
                        source_route=source.route_id,
                        source_origin=source.model_origin,
                        source_row=source.row,
                        control_dep_s=source.control_dep_s,
                    )
                    samples.append(rows)
                    if source.source_index == 0:
                        zero, _ = trace_cascade(
                            net,
                            variants,
                            selected,
                            baseline[:, 0],
                            increments,
                            delta,
                            model,
                            source.row,
                            amplitude=0,
                            thresholds=settings["thresholds_s"],
                            prepared=prepared,
                        )
                        assert zero["size"].eq(0).all()
                    if mode == "smoke" and source.source_index in [
                        0,
                        settings["sources_used"] - 1,
                    ]:
                        hit = np.zeros(len(net.stop_times), bool)
                        hit[source.row] = True
                        full, _ = grid_delays(
                            net,
                            variants,
                            selected,
                            increments,
                            delta,
                            ends,
                            model,
                            hit,
                            [0, settings["amplitude_s"]],
                        )
                        grid_audit(
                            net, variants, selected, full, {source.trip_id}, model, ends
                        )
                        expected = full[:, 1] - full[:, 0]
                        reconstructed = np.zeros_like(expected)
                        for p, effect in effects.items():
                            first = (
                                source.row + 1
                                if net.trips.index[p] == source.trip_id
                                else prepared["first"][p]
                            )
                            reconstructed[:, first : prepared["last"][p] + 1] = effect[
                                :, None
                            ]
                        active = prepared["selected_mask"][prepared["row_trip"]]
                        np.testing.assert_allclose(
                            reconstructed[:, active],
                            expected[:, active],
                            atol=1e-6,
                            rtol=0,
                        )
                        oracles.append(
                            {
                                "source_index": source.source_index,
                                "max_abs_difference_s": float(
                                    abs(
                                        reconstructed[:, active] - expected[:, active]
                                    ).max()
                                ),
                            }
                        )
                samples = pd.concat(samples, ignore_index=True)
                if mode == "full" and rep == 0:
                    ref_samples = pd.read_parquet(
                        smoke_reference / "partitions" / key / "samples.parquet"
                    )
                    cols = ["source_index", "factor", "threshold_s"]
                    joined = samples.loc[
                        samples.source_index.lt(settings["smoke_sources_per_day"])
                    ].merge(
                        ref_samples,
                        on=cols,
                        suffixes=("_full", "_smoke"),
                        how="outer",
                        indicator=True,
                        validate="one_to_one",
                    )
                    assert joined["_merge"].eq("both").all()
                    for column in [
                        "size",
                        "indirect_size",
                        "lines",
                        "capacity",
                        "boundary_limited",
                        "effective_dose_s",
                    ]:
                        np.testing.assert_allclose(
                            joined[f"{column}_full"].astype(float),
                            joined[f"{column}_smoke"].astype(float),
                            atol=1e-6,
                            rtol=0,
                        )
                tables = {
                    "samples.parquet": samples,
                    "baseline-audit.parquet": baseline_audit,
                    "timing.parquet": pd.DataFrame(
                        [
                            {
                                "elapsed_before_write_s": time.monotonic() - start,
                                "zero_control_passed": True,
                            }
                        ]
                    ),
                }
                if oracles:
                    tables["oracle.parquet"] = pd.DataFrame(oracles)
                labels = {
                    "scope": scope,
                    "service_date": day,
                    "replication": rep,
                    "seed": day_seed,
                }
                write_partition(
                    output,
                    key,
                    {name: frame.assign(**labels) for name, frame in tables.items()},
                )
                LOG.info(
                    "#34 %s: %s źródeł, %.2f s",
                    key,
                    len(selected_panel),
                    time.monotonic() - start,
                )
    return output


def main():
    """Uruchamia audyt, smoke lub pełne pary źródłowe #34."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--design", type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--mode", choices=["audit", "smoke", "full"], default="smoke")
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--smoke-reference", type=Path)
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO)
    run_cascades(
        args.output,
        mode=args.mode,
        resume=args.resume,
        smoke_reference=args.smoke_reference,
        design=args.design,
    )


if __name__ == "__main__":
    main()
