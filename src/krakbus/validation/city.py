"""Strumieniowe uruchomienia city: osobna niezmienna partycja doby i seeda."""

import logging
import time
from dataclasses import replace
from pathlib import Path

import numpy as np
import pandas as pd

from krakbus.calib.context import CalibrationContext
from krakbus.calib.summary import KEY
from krakbus.validation.artifacts import completed_partition, write_partition
from krakbus.validation.blocks import score_pairs, select_pairs
from krakbus.validation.loops import loop_pairs
from krakbus.validation.predict import simulate_variant
from krakbus.validation.shared import fit_centres, score_shared_segments
from krakbus.validation.uncertainty import summarize_days

logger = logging.getLogger(__name__)


def _metrics(scores, protocol):
    if scores.empty:
        return pd.DataFrame()
    rows = []
    for (day, variant, a, b), group in scores.groupby(
        ["service_date", "variant", "reference_a", "reference_b"], sort=True
    ):
        block = group.loc[group.kind.eq("block_only")].sort_values("replication")
        control = group.loc[group.kind.eq("control")]
        if block.empty:
            continue
        values, controls = [], []
        for row in block.itertuples(index=False):
            candidates = control.loc[control.replication.eq(row.replication)]
            values.append(row.correlation)
            controls.append(
                float(candidates.correlation.to_numpy().mean())
                if len(candidates)
                else np.nan
            )
        for metric, array in (
            ("block_only_r", values),
            ("control_mean_r", controls),
            ("block_excess_r", np.asarray(values) - controls),
        ):
            value = float(np.mean(array))
            rows.append(
                {
                    "service_date": day,
                    "route_id": a + "|" + b,
                    "variant": variant,
                    "cohort": protocol.cohort_for(day),
                    "model_mode": protocol.model_mode,
                    "metric": metric,
                    "value": value,
                    "n": int(block.n_windows.min()),
                    "n_controls": int(
                        control.route_a.str.cat(control.route_b, sep="|").nunique()
                    ),
                    "status": "ok" if np.isfinite(value) else "unavailable",
                }
            )
    return pd.DataFrame(rows)


def run_city(inputs, protocol, output: Path):
    """Uruchamia ocenę relacji między liniami dla całego miasta z wznawialnymi partycjami.

    Args:
        inputs: Zweryfikowane wejścia walidacji: sieci dzienne, obserwacje, trening i
            rejestr modeli.
        protocol: Zamrożony protokół dni, wariantów, seedów i progów liczebności.
        output: Docelowy katalog artefaktu lub plik wynikowy.

    Returns:
        Ścieżka partycji `blocks` z metrykami, podsumowaniami i diagnostyką.
    """
    evaluation_days = {d for _, days in protocol.cohorts for d in days}
    active = {
        str(route)
        for day, net in inputs.networks.items()
        if day in evaluation_days
        for route in net.trips.route_id.unique()
    }
    if active - set(protocol.routes):
        raise ValueError("scope city wymaga wszystkich aktywnych linii w protokole")
    if set(protocol.variants) != {"m3", "no_cross_route_blocks"}:
        raise ValueError("ocena city wymaga pary m3 / no_cross_route_blocks")
    graph_key = "block-graph"
    if not completed_partition(output, graph_key):
        training = {d: inputs.networks[d] for d in protocol.calibration_days}
        graph = select_pairs(training, inputs.training, protocol)
        external = (
            graph.loc[
                graph.shared_segment
                & ~graph.route_a.isin(inputs.registry.training_routes)
                & ~graph.route_b.isin(inputs.registry.training_routes)
            ]
            .sort_values(["route_a", "route_b"])
            .head(protocol.shared_pairs_limit)
        )
        write_partition(
            output,
            graph_key,
            {
                "pairs.parquet": graph,
                "external-shared-pairs.parquet": external,
                "training-centres.parquet": fit_centres(inputs.training),
            },
        )
    graph = pd.read_parquet(output / "partitions" / graph_key / "pairs.parquet")
    shared = pd.read_parquet(
        output / "partitions" / graph_key / "external-shared-pairs.parquet"
    )
    centres = pd.read_parquet(
        output / "partitions" / graph_key / "training-centres.parquet"
    )
    if completed_partition(output, "blocks"):
        return output / "partitions/blocks"
    observed = score_pairs(graph, inputs.plan, inputs.observed, protocol).assign(
        variant="observed"
    )
    observed_shared = score_shared_segments(
        shared, centres, inputs.plan, inputs.observed, inputs.observed, protocol
    ).assign(variant="observed")
    shared_scores = [observed_shared]
    observed_loops = loop_pairs(
        inputs.plan, inputs.observed, require_same_vehicle=True
    ).assign(variant="observed", replication=-1, source="observed")
    loop_scores = [observed_loops]
    scores, diagnostics = [observed], []
    cfg, origins = inputs.registry.resolve(protocol.routes)
    cfg = replace(cfg, boundary="observed")
    for variant in protocol.variants:
        for day in sorted(evaluation_days):
            net = inputs.networks[day]
            quality = inputs.observed.loc[inputs.observed.service_date.eq(day)]
            local_obs = quality
            local_obs = local_obs.loc[np.isfinite(local_obs.arr_delay_s)]
            local_plan = inputs.plan.loc[inputs.plan.service_date.eq(day)]
            for seed in protocol.seeds:
                key = f"city-{variant}-{day}-s{seed}"
                if not completed_partition(output, key):
                    start = time.perf_counter()
                    day_seed = CalibrationContext.day_seed(seed, day)
                    ends = inputs.boundary.draw(net, list(protocol.routes), day_seed)
                    events = simulate_variant(
                        net, cfg, list(protocol.routes), day_seed, ends, variant
                    ).assign(replication=seed)
                    supported = local_obs[KEY].merge(
                        events, on=KEY, how="left", validate="one_to_one"
                    )
                    if not np.isfinite(supported.arr_delay_s).all():
                        raise ValueError("city traci wymagane klucze obserwacji")
                    pair_scores = score_pairs(
                        graph, local_plan, supported, protocol
                    ).assign(variant=variant)
                    shared_result = score_shared_segments(
                        shared, centres, local_plan, events, quality, protocol
                    ).assign(variant=variant)
                    loops = (
                        loop_pairs(local_plan, events)
                        .merge(
                            observed_loops.loc[
                                observed_loops.service_date.eq(day), KEY
                            ],
                            on=KEY,
                            validate="one_to_one",
                        )
                        .assign(variant=variant, replication=seed, source="simulated")
                    )
                    diagnostic = pd.DataFrame(
                        [
                            {
                                "service_date": day,
                                "variant": variant,
                                "replication": seed,
                                "n_events": len(events),
                                "n_trips": events.trip_id.nunique(),
                                "n_vehicles": events.vehicle_id.nunique(),
                                "n_observed_arrivals": len(local_obs),
                                "elapsed_s": time.perf_counter() - start,
                                "n_route_models": sum(
                                    v == "route" for v in origins.values()
                                ),
                                "n_group_models": sum(
                                    v.startswith("group:") for v in origins.values()
                                ),
                            }
                        ]
                    )
                    write_partition(
                        output,
                        key,
                        {
                            "events.parquet": events,
                            "pairs.parquet": pair_scores,
                            "diagnostics.parquet": diagnostic,
                            "shared.parquet": shared_result,
                            "loops.parquet": loops,
                        },
                    )
                    logger.info("City: %s, %d zdarzeń", key, len(events))
                folder = output / "partitions" / key
                scores.append(pd.read_parquet(folder / "pairs.parquet"))
                diagnostics.append(pd.read_parquet(folder / "diagnostics.parquet"))
                shared_scores.append(pd.read_parquet(folder / "shared.parquet"))
                loop_scores.append(pd.read_parquet(folder / "loops.parquet"))
    scores = pd.concat(scores, ignore_index=True)
    metrics = _metrics(scores, protocol)
    summary = summarize_days(metrics, protocol) if not metrics.empty else pd.DataFrame()
    return write_partition(
        output,
        "blocks",
        {
            "scores.parquet": scores,
            "metrics.parquet": metrics,
            "summary.parquet": summary,
            "diagnostics.parquet": pd.concat(diagnostics, ignore_index=True),
            "shared.parquet": pd.concat(shared_scores, ignore_index=True),
            "loops.parquet": pd.concat(loop_scores, ignore_index=True),
        },
    )
