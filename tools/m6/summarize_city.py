"""Podsumowuje porównanie modeli na tych samych dniach, kursach i ziarnach."""

import json
import sys
from pathlib import Path

import pandas as pd

out = Path(sys.argv[1]).resolve() / "evaluation-v1"
protocol = json.loads((out / "protocol.json").read_text())
scores = []
correlations = []
for day in protocol["held_out"]:
    observed = pd.read_parquet(out / f"{day}-observed-shared.parquet")
    for seed in protocol["seeds"]:
        base = pd.read_parquet(out / f"{day}-baseline-s{seed}.parquet")
        new = pd.read_parquet(out / f"{day}-expanded-s{seed}.parquet")
        key = ["route_id", "n", "obs_median_abs_s", "obs_p90_abs_s"]
        both = base.merge(
            new, on=key, suffixes=("_base", "_new"), validate="one_to_one"
        )
        assert len(both) == len(base) == len(new)
        scores.append(both.assign(service_date=day, seed=seed))
        shared_key = ["service_date", "route_a", "route_b", "window", "n"]
        shared = observed[shared_key + ["correlation"]].rename(
            columns={"correlation": "observed_r"}
        )
        for phase in ("baseline", "expanded"):
            sample = pd.read_parquet(out / f"{day}-{phase}-s{seed}-shared.parquet")
            shared = shared.merge(
                sample[shared_key + ["correlation"]].rename(
                    columns={"correlation": f"{phase}_r"}
                ),
                on=shared_key,
                how="left",
                validate="one_to_one",
            )
        correlations.append(shared.assign(seed=seed))

all_scores = pd.concat(scores, ignore_index=True)
for metric in ["median", "p90"]:
    for label in ["base", "new"]:
        all_scores[f"{metric}_gap_{label}_s"] = (
            all_scores[f"sim_{metric}_abs_s_{label}"]
            - all_scores[f"obs_{metric}_abs_s"]
        ).abs()
all_scores.to_csv(out / "paired-scores.csv", index=False)
by_day = (
    all_scores.drop(columns="seed")
    .groupby(["service_date", "route_id"], as_index=False)
    .mean(numeric_only=True)
)
by_day.to_csv(out / "scores-by-day-route.csv", index=False)
city = by_day.loc[by_day.route_id.eq("__city__")]
paired = pd.concat(correlations, ignore_index=True)
paired.to_csv(out / "shared-correlations.csv", index=False)
valid = paired.dropna(subset=["observed_r", "baseline_r", "expanded_r"])
summary = {
    "days": sorted(protocol["held_out"]),
    "seeds": protocol["seeds"],
    "observed_arrivals": int(city.n.sum()),
    "city_daily_means": city.mean(numeric_only=True).drop("n").to_dict(),
    "shared_pairs": int(valid[["route_a", "route_b"]].drop_duplicates().shape[0]),
    "shared_paired_rows": len(valid),
    "mean_abs_correlation_gap": {
        phase: float((valid[f"{phase}_r"] - valid.observed_r).abs().mean())
        for phase in ("baseline", "expanded")
    }
    if len(valid)
    else None,
}
(out / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
print(json.dumps(summary, indent=2))
