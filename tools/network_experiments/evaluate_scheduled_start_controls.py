"""Oddziela efekt reguły startu od refitu na pięciu zamrożonych dniach oceny."""

import argparse
import json
from dataclasses import replace
from pathlib import Path

import numpy as np
import pandas as pd

from krakbus.calib.registry import ModelRegistry
from krakbus.calib.snapshot import sha256, verify_snapshot
from krakbus.config import ROOT, load_config
from krakbus.sim.chronological import chronological_boundary, run_chronological
from krakbus.sim.network import select_trips
from krakbus.sim.noise import draw_noise
from krakbus.validation.artifacts import completed_partition, open_run, write_partition


def control_delays(net, fitted_model, seed):
    """Porównuje reguły na tych samych starych parametrach i tych samych losowaniach."""
    legacy = replace(fitted_model, min_travel_s=1.0, not_before_schedule=False)
    selected = select_trips(net, None)
    noise = draw_noise(net, legacy, seed)
    starts = chronological_boundary(net, selected, noise, legacy, None)
    for name, model in [
        ("legacy", legacy),
        ("rule_only", replace(legacy, not_before_schedule=True)),
    ]:
        delay = run_chronological(net, selected, noise, model, starts)
        if name == "rule_only" and np.any(delay[net.trips.row_start.to_numpy(int)] < 0):
            raise ValueError("Nowa reguła dopuściła przedwczesny początek kursu")
        yield name, delay


def summarize(output, evaluation):
    """Agreguje kompletną próbę, z zachowaniem sparowania i wag liczby przyjazdów."""
    frames = []
    for day in evaluation["held_out"]:
        if not completed_partition(output, day):
            raise ValueError("Nieukończona doba " + day)
        frame = pd.read_parquet(output / "partitions" / day / "scores.parquet")
        city = frame.loc[frame.route.eq("__city__")]
        for variant in ["legacy", "rule_only"]:
            if set(city.loc[city.variant.eq(variant), "seed"]) != set(
                evaluation["seeds"]
            ):
                raise ValueError("Brak replikacji " + variant)
        if city.n.nunique() != 1:
            raise ValueError("Różna próba wariantów")
        frames.append(frame)
    scores = pd.concat(frames, ignore_index=True)
    city = (
        scores.loc[scores.route.eq("__city__")]
        .groupby(["day", "variant"], as_index=False)
        .mean(numeric_only=True)
    )
    counts = city.loc[city.variant.eq("gps")].set_index("day").n
    results = {}
    for variant, rows in city.groupby("variant"):
        results[variant] = {
            "mae_s": float(np.average(rows.mae_s, weights=rows.n)),
            "rmse_s": float(np.sqrt(np.average(rows.mse_s2, weights=rows.n))),
            "mean_daily_p90_abs_schedule_s": float(rows.p90_s.mean()),
        }
    paired = city.loc[city.variant.isin(["legacy", "rule_only"])].pivot(
        index="day", columns="variant", values="mae_s"
    )
    delta = (paired.rule_only - paired.legacy).to_numpy()
    weights = counts.reindex(paired.index).to_numpy()
    rng = np.random.default_rng(20261111)
    indices = rng.integers(len(paired), size=(5000, len(paired)))
    bootstrap = np.average(delta[indices], weights=weights[indices], axis=1)
    payload = {
        "identity": json.loads((output / "run.json").read_text())["identity"],
        "days": list(evaluation["held_out"]),
        "arrivals": int(counts.sum()),
        "models": results,
        "delta_rule_only_vs_legacy_mae_s": float(np.average(delta, weights=weights)),
        "delta_ci95_days_s": np.quantile(bootstrap, [0.025, 0.975]).tolist(),
        "note": "Effect of start rule at unchanged old parameters. This is not the result of refitting. Day bootstrap is descriptive for five fixed days; no seasonal claim.",
    }
    (output / "summary.json").write_text(
        json.dumps(payload, indent=2, ensure_ascii=False) + "\n"
    )
    return payload


def main():
    from evaluate_model_comparison import _score
    from evaluate_shared_ablation import _arrival_support, _read_day

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--root", type=Path, default=ROOT / "data/processed/scheduled-start-refit-v1"
    )
    parser.add_argument(
        "--m6", type=Path, default=ROOT / "data/processed/m6-20261107-v1"
    )
    args = parser.parse_args()
    root = args.root.resolve()
    protocol = json.loads((root / "protocol.json").read_text())
    spec = root / "evaluation-spec"
    verify_snapshot(spec)
    evaluation = json.loads((spec / "city-evaluation.json").read_text())
    if set(protocol["training_days"]) & set(evaluation["held_out"]):
        raise ValueError("Nakładanie treningu i oceny")
    old = Path(protocol["legacy_registry"])
    verify_snapshot(old)
    if sha256(old / "snapshot.json") != protocol["legacy_registry_sha256"]:
        raise ValueError("Zmieniony stary rejestr")
    registry = ModelRegistry.load(old)
    static = load_config().data.raw_dir / "static"
    output = root / "start-rule-controls"
    code = {
        str(p.relative_to(ROOT)): sha256(p)
        for p in sorted((ROOT / "src").rglob("*.py"))
    }
    helpers = {
        str(Path(name).resolve().relative_to(ROOT)): sha256(Path(name))
        for name in [
            __file__,
            str(Path(__file__).with_name("evaluate_model_comparison.py")),
            str(Path(__file__).with_name("evaluate_shared_ablation.py")),
        ]
    }
    open_run(
        output,
        {
            "registry_sha256": protocol["legacy_registry_sha256"],
            "evaluation_sha256": sha256(spec / "snapshot.json"),
            "code": code,
            "helpers": helpers,
            "parameter_refit": False,
            "min_travel_s": 1.0,
        },
        resume=True,
    )
    for day, source in evaluation["held_out"].items():
        if completed_partition(output, day):
            continue
        net, _, observed = _read_day(static, args.m6, day, source)
        arrivals = _arrival_support(net, observed)
        if arrivals.empty or arrivals.stop_row.isna().any():
            raise ValueError("Brak wspólnej próby " + day)
        arrivals["route_id"] = arrivals.trip_id.map(net.trips.route_id)
        rows = arrivals.stop_row.to_numpy(int)
        cfg, _ = registry.resolve(sorted(net.trips.route_id.unique()))
        scores = [
            _score(arrivals, "gps", -1, arrivals.arr_delay_s.to_numpy()),
            _score(arrivals, "schedule", -1, np.zeros(len(arrivals))),
        ]
        starts = []
        first = net.trips.row_start.to_numpy(int)
        for seed in evaluation["seeds"]:
            for name, delay in control_delays(net, cfg.model, seed):
                scores.append(_score(arrivals, name, seed, delay[rows]))
                starts.append(
                    {
                        "day": day,
                        "variant": name,
                        "seed": seed,
                        "n_starts": len(first),
                        "n_early": int((delay[first] < 0).sum()),
                        "n_early_over60": int((delay[first] < -60).sum()),
                    }
                )
        write_partition(
            output,
            day,
            {
                "scores.parquet": pd.concat(scores, ignore_index=True).assign(day=day),
                "starts.parquet": pd.DataFrame(starts),
            },
        )
        print(day, "complete", len(arrivals), "arrivals", flush=True)
    result = summarize(output, evaluation)
    print(
        json.dumps(
            {
                "arrivals": result["arrivals"],
                "models": result["models"],
                "delta_mae_s": result["delta_rule_only_vs_legacy_mae_s"],
            },
            indent=2,
        ),
        flush=True,
    )


if __name__ == "__main__":
    main()
