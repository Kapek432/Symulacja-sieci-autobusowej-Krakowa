"""Współzmienność przyrostów opóźnień na wspólnych odcinkach końcowego TEST."""

import argparse
import json
import logging
from concurrent.futures import ProcessPoolExecutor, as_completed
from dataclasses import replace
from pathlib import Path

import numpy as np
import pandas as pd
from extended_test_inputs import build_network, evaluation_index, reuse_prior_days

from krakbus.calib.context import CalibrationContext
from krakbus.calib.fit import exclusive_run
from krakbus.calib.leave_line_out import plan_frame
from krakbus.calib.registry import ModelRegistry
from krakbus.calib.snapshot import sha256, verify_snapshot
from krakbus.calib.summary import KEY
from krakbus.config import ROOT
from krakbus.logger import setup_logging
from krakbus.observed.manifest import atomic_write_bytes
from krakbus.validation.artifacts import (
    completed_partition,
    open_run,
    runtime_fingerprint,
    write_partition,
)
from krakbus.validation.inputs import _observation
from krakbus.validation.predict import simulate_variant
from krakbus.validation.shared import segment_increments

logger = logging.getLogger(__name__)
SETTINGS = {
    "window_s": 900,
    "min_cells": 30,
    "min_windows": 10,
    "min_calib_days": 3,
    "min_residual_df": 10,
    "min_centre_n": 30,
}
VARIANTS = ("m3", "no_u")
_CACHE = {}


def pair_statistics(x, y, segments, windows):
    """Korelacja i kowariancja [s²] przed i po centrowaniu w odcinku doby.

    Stałe i małe próby zachowują NaN. Kontrola within pomija singletony odcinków,
    a kowariancję dzieli przez N minus liczbę oszacowanych średnich odcinków.
    """
    x, y = np.asarray(x, float), np.asarray(y, float)
    segments, windows = np.asarray(segments), np.asarray(windows)
    if (
        not (len(x) == len(y) == len(segments) == len(windows))
        or not np.isfinite(np.r_[x, y]).all()
    ):
        raise ValueError("niezgodne lub nieskończone komórki pary")
    _, codes = np.unique(segments, return_inverse=True)
    counts = np.bincount(codes)
    keep = counts[codes] >= 2
    residual_x = x - (np.bincount(codes, weights=x) / counts)[codes]
    residual_y = y - (np.bincount(codes, weights=y) / counts)[codes]
    outputs = []
    for label, a, b, mask, df in [
        ("calib_centred", x, y, np.ones(len(x), bool), len(x) - 1),
        (
            "within_segment",
            residual_x[keep],
            residual_y[keep],
            keep,
            int(keep.sum()) - int((counts >= 2).sum()),
        ),
    ]:
        n, nw = len(a), len(np.unique(windows[mask]))
        record = {
            "method": label,
            "n_cells": n,
            "n_windows": nw,
            "n_segments": len(np.unique(segments[mask])),
            "residual_df": df,
            "correlation": np.nan,
            "covariance_s2": np.nan,
        }
        if (
            n < SETTINGS["min_cells"]
            or nw < SETTINGS["min_windows"]
            or df < SETTINGS["min_residual_df"]
        ):
            record["status"] = "insufficient_support"
        else:
            ac, bc = a - a.mean(), b - b.mean()
            xx, yy, xy = ac @ ac, bc @ bc, ac @ bc
            if xx <= 1e-12 or yy <= 1e-12:
                record["status"] = "constant"
            else:
                record.update(
                    status="ok",
                    correlation=float(np.clip(xy / np.sqrt(xx * yy), -1, 1)),
                    covariance_s2=float(xy / df),
                )
        outputs.append(record)
    return outputs


def choose_pairs(support):
    """Kwalifikuje wszystkie pary z co najmniej trzema dostatecznie pokrytymi dobami CALIB."""
    eligible = support.loc[
        support.n_cells.ge(SETTINGS["min_cells"])
        & support.n_windows.ge(SETTINGS["min_windows"])
    ]
    result = (
        eligible.groupby(["route_a", "route_b"])
        .agg(n_calib_days=("day", "nunique"), n_calib_cells=("n_cells", "sum"))
        .reset_index()
    )
    return (
        result.loc[result.n_calib_days.ge(SETTINGS["min_calib_days"])]
        .sort_values(["route_a", "route_b"])
        .reset_index(drop=True)
    )


def adjacency(plan):
    """Dodaje rzeczywistą kolejną pozycję GTFS, bez przeskakiwania brakujących obserwacji."""
    plan = plan.sort_values(KEY).copy()
    group = plan.groupby(["service_date", "trip_id"], sort=False)
    plan["next_sequence"] = group.stop_sequence.shift(-1)
    plan["to_stop"] = group.stop_id.shift(-1)
    return plan


def cell_layout(increments):
    """Mapuje obserwowane przejazdy na komórki odcinek/okno/linia."""
    columns = ["stop_id", "to_stop", "window", "route_id"]
    keys = pd.MultiIndex.from_frame(increments[columns])
    codes, unique = pd.factorize(keys, sort=True)
    cells = unique.to_frame(index=False)
    cells.columns = columns
    cells["cell_id"] = np.arange(len(cells))
    return cells, codes, np.bincount(codes)


def cooccurrences(cells):
    """Dobiera tylko te same skierowane odcinki w tych samych planowych oknach."""
    joined = cells.merge(
        cells, on=["stop_id", "to_stop", "window"], suffixes=("_a", "_b")
    )
    return joined.loc[joined.route_id_a.lt(joined.route_id_b)].rename(
        columns={"route_id_a": "route_a", "route_id_b": "route_b"}
    )


def fit_centres(root):
    """Mediany route/segment/hour z CALIB, z jawnym fallbackiem do mediany banku."""
    bank = pd.read_parquet(root / "baselines/increments.parquet")
    centres = (
        bank.groupby(["route_id", "stop_id", "to_stop", "hour"])
        .increment.agg(center_s="median", n="size")
        .reset_index()
    )
    return centres.loc[centres.n.ge(SETTINGS["min_centre_n"])], float(
        bank.increment.median()
    )


def prepare(root, output):
    """Zamraża dobór par i centra wyłącznie z CALIB przed oceną korelacji TEST."""
    if completed_partition(output, "calib-support"):
        return
    meta = verify_snapshot(root / "baselines")["metadata"]
    verify_snapshot(root / "local-training")
    centres, fallback = fit_centres(root)
    support = []
    for day in meta["calibration_days"]:
        source = root / "local-training"
        plan = adjacency(
            pd.read_parquet(
                source / "plan.parquet", filters=[("service_date", "==", day)]
            )
        )
        events = pd.read_parquet(
            source / "observed.parquet", filters=[("service_date", "==", day)]
        )
        inc = segment_increments(plan, events)
        inc["window"] = (inc.dep_s // SETTINGS["window_s"]).astype(int)
        cells, _, _ = cell_layout(inc)
        shared = cooccurrences(cells)
        counts = (
            shared.groupby(["route_a", "route_b"])
            .agg(n_cells=("window", "size"), n_windows=("window", "nunique"))
            .reset_index()
            .assign(day=day)
        )
        support.append(counts)
        logger.info("CALIB %s: %d par", day, len(counts))
    support = pd.concat(support, ignore_index=True)
    pairs = choose_pairs(support)
    if pairs.empty:
        raise ValueError("brak kwalifikujących się par CALIB")
    write_partition(
        output,
        "calib-support",
        {
            "pairs.parquet": pairs,
            "support.parquet": support,
            "centres.parquet": centres,
            "fallback.parquet": pd.DataFrame({"center_s": [fallback]}),
        },
    )


def _init_worker(root, output):
    root, output = Path(root), Path(output)
    path = output / "partitions/calib-support"
    _CACHE.update(
        index=evaluation_index(root),
        registry=ModelRegistry.load(root / "selected-model/models"),
        pairs=pd.read_parquet(path / "pairs.parquet"),
        centres=pd.read_parquet(path / "centres.parquet"),
        fallback=float(pd.read_parquet(path / "fallback.parquet").center_s.iloc[0]),
    )


def score_layout(increments):
    """Ustala stałe wspólne komórki oraz centra dla GPS i obu wariantów."""
    inc = increments.merge(
        _CACHE["centres"],
        on=["route_id", "stop_id", "to_stop", "hour"],
        how="left",
        validate="many_to_one",
    )
    missing = inc.center_s.isna()
    inc["centre_fallback"] = missing
    inc["center_s"] = inc.center_s.fillna(_CACHE["fallback"])
    inc["window"] = (inc.dep_s // SETTINGS["window_s"]).astype(int)
    cells, codes, counts = cell_layout(inc)
    shared = cooccurrences(cells).merge(
        _CACHE["pairs"][["route_a", "route_b"]],
        on=["route_a", "route_b"],
        validate="many_to_one",
    )
    layouts = {}
    for (a, b), frame in shared.groupby(["route_a", "route_b"], sort=True):
        segment = pd.factorize(pd.MultiIndex.from_frame(frame[["stop_id", "to_stop"]]))[
            0
        ]
        layouts[(a, b)] = (
            frame.cell_id_a.to_numpy(int),
            frame.cell_id_b.to_numpy(int),
            segment,
            frame.window.to_numpy(int),
        )
    return inc, cells, codes, counts, layouts


def score_values(values, codes, counts, layouts, variant, seed):
    """Ocenia oba profile na niezmienionych komórkach GPS, bez puli niezależnych seedów."""
    means = np.bincount(codes, weights=values, minlength=len(counts)) / counts
    rows = []
    for (a, b), (left, right, segments, windows) in layouts.items():
        for row in pair_statistics(means[left], means[right], segments, windows):
            rows.append(
                {"route_a": a, "route_b": b, "variant": variant, "seed": seed, **row}
            )
    # Pary bez wspólnej komórki nadal mają jawny brak wyniku.
    absent = _CACHE["pairs"].loc[
        [
            tuple(v) not in layouts
            for v in _CACHE["pairs"][["route_a", "route_b"]].itertuples(
                index=False, name=None
            )
        ]
    ]
    for pair in absent.itertuples(index=False):
        for row in pair_statistics([], [], np.array([], int), np.array([], int)):
            rows.append(
                {
                    "route_a": pair.route_a,
                    "route_b": pair.route_b,
                    "variant": variant,
                    "seed": seed,
                    **row,
                }
            )
    return pd.DataFrame(rows)


def evaluate_day(root, output, day, cohort, seeds):
    """Odtwarza pełną sieć i kontroluje błędy każdego modelu względem głównego TEST."""
    from run_final_distributions import verify_errors
    from run_final_selection import score_stream

    root, output = Path(root), Path(output)
    net = build_network(_CACHE["index"], day, "Europe/Warsaw")
    plan = adjacency(plan_frame(net))
    raw = pd.read_parquet(root / "cohort-inputs/events" / (day + ".parquet"))
    observed = _observation(raw, plan_frame(net))
    gps_events = observed[KEY + ["arr_delay_s", "dep_delay_s"]]
    increments = segment_increments(plan, gps_events)
    inc, cells, codes, counts, layouts = score_layout(increments)
    centres = inc.center_s.to_numpy(float)
    scores = [
        score_values(
            inc.increment_s.to_numpy(float) - centres, codes, counts, layouts, "gps", -1
        )
    ]
    keys = pd.MultiIndex.from_frame(inc[KEY])
    next_keys = pd.MultiIndex.from_frame(
        inc[KEY].assign(stop_sequence=inc.next_sequence.to_numpy())
    )
    arrivals = observed.loc[
        np.isfinite(observed.arr_delay_s), KEY + ["route_id", "arr_delay_s"]
    ]
    routes = sorted(net.trips.route_id.astype(str).unique())
    cfg, _ = _CACHE["registry"].resolve(routes)
    cfg = replace(cfg, boundary="zero")
    checks = []
    for variant in VARIANTS:

        def frames(variant=variant):
            for i, seed in enumerate(seeds):
                forecast = simulate_variant(
                    net,
                    cfg,
                    routes,
                    CalibrationContext.day_seed(seed, day),
                    None,
                    variant,
                )
                if forecast.duplicated(KEY).any():
                    raise ValueError("duplikaty prognoz")
                indexed = forecast.set_index(KEY)
                values = indexed.arr_delay_s.reindex(next_keys).to_numpy(
                    float
                ) - indexed.dep_delay_s.reindex(keys).to_numpy(float)
                if not np.isfinite(values).all():
                    raise ValueError("utrata odcinków GPS")
                scores.append(
                    score_values(
                        values - centres, codes, counts, layouts, variant, seed
                    )
                )
                atomic_write_bytes(
                    output / ("progress-" + day + ".json"),
                    json.dumps({"variant": variant, "completed_seeds": i + 1}).encode(),
                )
                yield forecast

        mean, rep = score_stream(arrivals, frames(), seeds)
        path = root / "comparison-test/partitions" / day
        measured = pd.concat([mean.assign(replication=-1), rep]).assign(variant=variant)
        expected = pd.concat(
            [
                pd.read_parquet(path / "mean-forecast.parquet").assign(replication=-1),
                pd.read_parquet(path / "replications.parquet"),
            ]
        )
        expected = expected.loc[expected.variant.eq(variant)]
        identity = ["service_date", "route_id", "variant", "replication"]
        measured = measured.set_index(identity).sort_index()
        expected = expected.set_index(identity).sort_index()
        if not measured.index.equals(expected.index):
            raise ValueError("różne klucze oceny względem TEST")
        checks.append(
            {
                "variant": variant,
                "max_error_s": verify_errors(measured, expected),
                "n_arrivals": len(arrivals),
            }
        )
    scores = pd.concat(scores, ignore_index=True).assign(day=day, cohort=cohort)
    write_partition(
        output,
        day,
        {
            "scores.parquet": scores,
            "reproduction.parquet": pd.DataFrame(checks),
            "coverage.parquet": pd.DataFrame(
                [
                    {
                        "n_segments_observed": len(inc),
                        "n_cells": len(cells),
                        "centre_fallback_n": int(inc.centre_fallback.sum()),
                    }
                ]
            ),
        },
    )
    return day


def run(root, output, jobs, prepare_only=False):
    """Wznawia przygotowanie CALIB i niezależne osiem dób bez ponownego fitu."""
    reference_path = root / "comparison-test/run.json"
    reference = json.loads(reference_path.read_text())["identity"]
    for name, digest in reference["runtime"].items():
        if sha256(ROOT / name) != digest:
            raise ValueError("zmieniony kod głównego TEST")
    for name in ("raw-inputs", "cohort-inputs", "baselines", "selected-model"):
        verify_snapshot(root / name)
    for folder, key in [
        ("raw-inputs", "raw"),
        ("cohort-inputs", "cohorts"),
        ("baselines", "baselines"),
    ]:
        if sha256(root / folder / "snapshot.json") != reference[key]:
            raise ValueError("zmienione wejście głównego TEST: " + folder)
    if (
        sha256(root / "selected-model/snapshot.json")
        != reference["model_selection_sha256"]
    ):
        raise ValueError("inny model niż TEST")
    identity = {
        "days": reference["days"],
        "seeds": reference["seeds"],
        "variants": list(VARIANTS),
        "reference_run_sha256": sha256(reference_path),
        "baselines_sha256": sha256(root / "baselines/snapshot.json"),
        "training_sha256": sha256(root / "local-training/snapshot.json"),
        "model_sha256": reference["model_selection_sha256"],
        "settings": SETTINGS,
        "runtime": runtime_fingerprint(
            ROOT,
            extra_files=(
                "tools/calibration/run_final_shared.py",
                "tools/calibration/run_final_selection.py",
                "tools/calibration/run_final_distributions.py",
            ),
        ),
        "numpy": np.__version__,
        "pandas": pd.__version__,
    }
    with exclusive_run(output):
        open_run(output, identity, resume=True)
        reuse_prior_days(
            root,
            output,
            identity,
            (
                "seeds",
                "variants",
                "settings",
                "training_sha256",
                "baselines_sha256",
                "model_sha256",
                "numpy",
                "pandas",
            ),
        )
        prepare(root, output)
        if prepare_only:
            atomic_write_bytes(
                output / "progress.json",
                json.dumps({"status": "calib_prepared"}).encode(),
            )
            return
        pending = [d for d in reference["days"] if not completed_partition(output, d)]

        def progress(status):
            atomic_write_bytes(
                output / "progress.json",
                json.dumps(
                    {
                        "status": status,
                        "completed_days": sum(
                            completed_partition(output, d) for d in reference["days"]
                        ),
                        "planned_days": len(reference["days"]),
                    }
                ).encode(),
            )

        progress("running")
        with ProcessPoolExecutor(
            max_workers=jobs,
            initializer=_init_worker,
            initargs=(str(root), str(output)),
        ) as pool:
            futures = [
                pool.submit(
                    evaluate_day,
                    str(root),
                    str(output),
                    d,
                    reference["days"][d],
                    reference["seeds"],
                )
                for d in pending
            ]
            try:
                for future in as_completed(futures):
                    logger.info("Ukończono %s", future.result())
                    progress("running")
            except BaseException:
                progress("failed")
                for future in futures:
                    future.cancel()
                raise
        progress("complete")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT / "data/processed/final-v1")
    parser.add_argument("--out", type=Path)
    parser.add_argument("--jobs", type=int, choices=[1, 2], default=2)
    parser.add_argument("--prepare-only", action="store_true")
    args = parser.parse_args()
    setup_logging("INFO")
    run(
        args.root.resolve(),
        args.out or args.root / "comparison-shared-test-v2",
        args.jobs,
        args.prepare_only,
    )
