"""Porównuje ukończony refit DES z kontrolą reguły i modelami odniesienia."""

import argparse
import json
import time
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd
import yaml

from krakbus.calib.registry import ModelRegistry
from krakbus.calib.snapshot import sha256, verify_snapshot
from krakbus.calib.summary import KEY
from krakbus.config import ROOT, load_config
from krakbus.sim.chronological import chronological_boundary, run_chronological
from krakbus.sim.network import select_trips
from krakbus.sim.noise import draw_noise
from krakbus.validation.ablations import transform_noise
from krakbus.validation.artifacts import completed_partition, open_run, write_partition
from krakbus.validation.baselines import fit_baselines, predict_baseline

VARIANTS = (
    "schedule",
    "legacy",
    "rule_only",
    "refit",
    "no_u",
    "ar",
    "empirical",
    "gps",
)


def final_registry(root):
    """Wybiera końcowy rejestr dopiero po ukończeniu kolejki i potrzebnych retry."""
    result_file = root / "routes/result.json"
    if not result_file.exists():
        raise ValueError("Kalibracja wszystkich linii jeszcze trwa")
    result = json.loads(result_file.read_text())
    if (
        result.get("status") != "complete"
        or result.get("failed")
        or result.get("blocked_batch")
        or result.get("retry_attempt")
    ):
        raise ValueError("Kalibracja wymaga dokończenia lub retry")
    registry = Path(result["registry"])
    record = verify_snapshot(registry)
    protocol = json.loads((root / "protocol.json").read_text())
    raw = yaml.safe_load((registry / "global.yaml").read_text())
    if (
        raw["model"].get("not_before_schedule") is not True
        or raw["model"].get("min_travel_s") != 1.0
        or raw["calibration"]["training_snapshot_sha256"] != protocol["snapshot_sha256"]
    ):
        raise ValueError("Końcowa kalibracja ma inną regułę lub dane")
    execution = json.loads((root / "routes/execution/run.json").read_text())["identity"]
    planned = {r for routes in execution["batches"].values() for r in routes}
    outcomes = pd.read_csv(root / "routes/outcomes.csv", dtype={"route_id": str})
    if planned - set(outcomes.route_id):
        raise ValueError("Kalibracja nie objęła wszystkich zaplanowanych linii")
    last = outcomes.groupby("route_id", sort=False).tail(1)
    if last.status.isin(["failed", "crashed"]).any():
        raise ValueError("Kalibracja zawiera nierozwiązane niepowodzenia")
    return registry, record


def refit_delays(net, model, seed):
    """Porównuje nowy model i ablację u przy identycznych pozostałych losowaniach."""
    if not model.not_before_schedule or model.min_travel_s != 1.0:
        raise ValueError("Ocena wymaga nowej reguły startu i minimum jazdy 1 s")
    selected = select_trips(net, None)
    noise = draw_noise(net, model, seed)
    starts = chronological_boundary(net, selected, noise, model, None)
    for name, current in [("refit", noise), ("no_u", transform_noise(noise, "no_u"))]:
        delay = run_chronological(net, selected, current, model, starts)
        if not np.isfinite(delay).all() or np.any(
            delay[net.trips.row_start.to_numpy(int)] < 0
        ):
            raise ValueError("Nieskończone czasy lub przedwczesne początki kursów")
        yield name, delay


def controls(root, evaluation):
    """Sprawdza zgodność ukończonej kontroli z tymi samymi modelami i źródłami."""
    folder = root / "start-rule-controls"
    identity = json.loads((folder / "run.json").read_text())["identity"]
    protocol = json.loads((root / "protocol.json").read_text())
    if identity["registry_sha256"] != protocol["legacy_registry_sha256"] or identity[
        "evaluation_sha256"
    ] != sha256(root / "evaluation-spec/snapshot.json"):
        raise ValueError("Kontrola ma inne modele lub dni")
    for name, checksum in identity["code"].items():
        if name.startswith("src/krakbus/sim/") and sha256(ROOT / name) != checksum:
            raise ValueError("Silnik różni się od zapisanej kontroli: " + name)
    for name, checksum in identity["helpers"].items():
        if (
            name.endswith(
                ("evaluate_model_comparison.py", "evaluate_shared_ablation.py")
            )
            and sha256(ROOT / name) != checksum
        ):
            raise ValueError("Inne liczenie wspólnej próby kontroli")
    for day in evaluation["held_out"]:
        if not completed_partition(folder, day):
            raise ValueError("Nieukończona kontrola " + day)
    return folder, identity


def summarize(output, evaluation):
    """Agreguje wspólne obserwacje i sparowane różnice, losując całe doby."""
    frames = []
    for day in evaluation["held_out"]:
        if not completed_partition(output, day):
            raise ValueError("Nieukończona ocena " + day)
        frame = pd.read_parquet(output / "partitions" / day / "scores.parquet")
        if set(frame.variant) != set(VARIANTS):
            raise ValueError("Niepełne warianty " + day)
        counts = frame.pivot(index="route", columns=["variant", "seed"], values="n")
        if counts.isna().any().any() or counts.nunique(axis=1).ne(1).any():
            raise ValueError("Różne próby modeli " + day)
        for variant in VARIANTS:
            expected = (
                {-1} if variant in ("gps", "schedule") else set(evaluation["seeds"])
            )
            if set(frame.loc[frame.variant.eq(variant), "seed"]) != expected:
                raise ValueError("Niepełne ziarna " + variant)
        frames.append(frame)
    scores = pd.concat(frames, ignore_index=True)
    daily = scores.groupby(["day", "route", "variant"], as_index=False).mean(
        numeric_only=True
    )
    city = daily.loc[daily.route.eq("__city__")]
    n = city.loc[city.variant.eq("gps")].set_index("day").n
    mae = city.pivot(index="day", columns="variant", values="mae_s")
    weights = n.reindex(mae.index).to_numpy()
    indices = np.random.default_rng(20261111).integers(len(mae), size=(5000, len(mae)))
    results = {}
    for variant, rows in city.groupby("variant"):
        result = {
            "mae_s": float(np.average(rows.mae_s, weights=rows.n)),
            "rmse_s": float(np.sqrt(np.average(rows.mse_s2, weights=rows.n))),
            "mean_daily_p90_abs_schedule_s": float(rows.p90_s.mean()),
        }
        if variant != "gps":
            for reference in ("schedule", "rule_only"):
                delta = (mae[variant] - mae[reference]).to_numpy()
                boot = np.average(delta[indices], weights=weights[indices], axis=1)
                result["delta_vs_" + reference + "_mae_s"] = float(
                    np.average(delta, weights=weights)
                )
                result["delta_vs_" + reference + "_ci95_days_s"] = np.quantile(
                    boot, [0.025, 0.975]
                ).tolist()
        results[variant] = result
    routes = []
    for (route, variant), rows in daily.loc[daily.route.ne("__city__")].groupby(
        ["route", "variant"]
    ):
        routes.append(
            {
                "route": route,
                "variant": variant,
                "n": int(rows.n.sum()),
                "mae_s": float(np.average(rows.mae_s, weights=rows.n)),
                "rmse_s": float(np.sqrt(np.average(rows.mse_s2, weights=rows.n))),
            }
        )
    pd.DataFrame(routes).to_csv(output / "routes.csv", index=False)
    result = {
        "identity": json.loads((output / "run.json").read_text())["identity"],
        "days": list(evaluation["held_out"]),
        "arrivals": int(n.sum()),
        "route_count": daily.loc[daily.route.ne("__city__"), "route"].nunique(),
        "models": results,
        "mae_by_day_s": mae.to_dict(orient="index"),
        "arrivals_by_day": n.astype(int).to_dict(),
        "note": "All models use identical observations. Five-day bootstrap is descriptive; model parameters selected on training only. Historical-control scores are reused after runtime/input checks.",
    }
    (output / "summary.json").write_text(
        json.dumps(result, indent=2, ensure_ascii=False) + "\n"
    )
    return result


def main():
    from evaluate_model_comparison import _score, _training
    from evaluate_shared_ablation import _arrival_support, _read_day

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--root", type=Path, default=ROOT / "data/processed/scheduled-start-refit-v1"
    )
    parser.add_argument(
        "--m6", type=Path, default=ROOT / "data/processed/m6-20261107-v1"
    )
    parser.add_argument("--out", type=Path)
    parser.add_argument("--wait", action="store_true")
    args = parser.parse_args()
    root = args.root.resolve()
    if args.wait:
        print("Waiting for completed route fits", flush=True)
        while not (root / "routes/result.json").exists():
            progress = json.loads((root / "progress.json").read_text())
            if progress.get("status") == "failed":
                raise ValueError("Kalibracja zatrzymana: " + progress.get("error", ""))
            time.sleep(15)
    registry_path, record = final_registry(root)
    registry = ModelRegistry.load(registry_path)
    protocol = json.loads((root / "protocol.json").read_text())
    snapshot = Path(protocol["snapshot"])
    verify_snapshot(snapshot)
    if sha256(snapshot / "snapshot.json") != protocol["snapshot_sha256"]:
        raise ValueError("Inne dane treningowe")
    verify_snapshot(root / "evaluation-spec")
    evaluation = json.loads((root / "evaluation-spec/city-evaluation.json").read_text())
    if set(protocol["training_days"]) & set(evaluation["held_out"]):
        raise ValueError("Nakładanie dni treningu i oceny")
    control, control_identity = controls(root, evaluation)
    output = args.out.resolve() if args.out else root / "model-comparison-v1"
    code = {
        str(p.relative_to(ROOT)): sha256(p)
        for p in sorted((ROOT / "src").rglob("*.py"))
    }
    open_run(
        output,
        {
            "registry_sha256": sha256(registry_path / "snapshot.json"),
            "training_sha256": protocol["snapshot_sha256"],
            "evaluation_sha256": sha256(root / "evaluation-spec/snapshot.json"),
            "control_identity": control_identity,
            "code": code,
            "script": sha256(Path(__file__)),
            "min_training_n": 30,
            "accepted_routes": record["metadata"]["accepted_routes"],
        },
        resume=True,
    )
    settings = SimpleNamespace(
        calibration_days=protocol["training_days"],
        seeds=evaluation["seeds"],
        min_training_n=30,
        model_mode="post_route_fit",
    )
    fitted = fit_baselines(
        _training(snapshot, protocol["training_days"]), registry.assignments, settings
    )
    static = load_config().data.raw_dir / "static"
    for day, source in evaluation["held_out"].items():
        if completed_partition(output, day):
            continue
        net, _, observed = _read_day(static, args.m6, day, source)
        arrivals = _arrival_support(net, observed)
        if arrivals.empty or arrivals.stop_row.isna().any():
            raise ValueError("Brak wspólnej próby " + day)
        arrivals["route_id"] = arrivals.trip_id.map(net.trips.route_id)
        rows = arrivals.stop_row.to_numpy(int)
        old = pd.read_parquet(control / "partitions" / day / "scores.parquet")
        if int(old.loc[old.route.eq("__city__"), "n"].iloc[0]) != len(arrivals):
            raise ValueError("Kontrola używa innej próby " + day)
        scores = [old]
        routes = sorted(net.trips.route_id.unique())
        cfg, _ = registry.resolve(routes)
        starts = [pd.read_parquet(control / "partitions" / day / "starts.parquet")]
        first = net.trips.row_start.to_numpy(int)
        new_starts = []
        for seed in evaluation["seeds"]:
            for name, delay in refit_delays(net, cfg.model, seed):
                scores.append(_score(arrivals, name, seed, delay[rows]).assign(day=day))
                new_starts.append(
                    {
                        "day": day,
                        "variant": name,
                        "seed": seed,
                        "n_starts": len(first),
                        "n_early": int((delay[first] < 0).sum()),
                        "n_early_over60": int((delay[first] < -60).sum()),
                    }
                )
        starts.append(pd.DataFrame(new_starts))
        baseline_protocol = SimpleNamespace(
            **vars(settings),
            routes=routes,
            cohorts=(("held_out", (day,)),),
            cohort_for=lambda _: "held_out",
        )
        for name in ("ar", "empirical"):
            forecasts = predict_baseline(
                fitted, name, SimpleNamespace(networks={day: net}), baseline_protocol
            )
            for seed, frame in forecasts.groupby("replication", sort=True):
                values = arrivals[KEY[1:]].merge(
                    frame[KEY[1:] + ["arr_delay_s"]],
                    on=KEY[1:],
                    how="left",
                    validate="many_to_one",
                )
                scores.append(
                    _score(
                        arrivals, name, int(seed), values.arr_delay_s.to_numpy()
                    ).assign(day=day)
                )
        write_partition(
            output,
            day,
            {
                "scores.parquet": pd.concat(scores, ignore_index=True),
                "starts.parquet": pd.concat(starts, ignore_index=True),
            },
        )
        print(day, "complete", len(arrivals), "arrivals", flush=True)
    result = summarize(output, evaluation)
    print(
        json.dumps(
            {"arrivals": result["arrivals"], "models": result["models"]}, indent=2
        ),
        flush=True,
    )


if __name__ == "__main__":
    main()
