"""Publikuje pełną ocenę nowych prognoz przestrzennych i lokalnych dopasowań."""

import json

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from krakbus.calib.snapshot import sha256, verify_snapshot
from krakbus.config import ROOT
from krakbus.validation.artifacts import completed_partition


def main():
    """Sprawdza wspólną próbę, zapisuje metryki, kontrasty i wykres RMSE."""
    root = ROOT / "data/processed/scheduled-start-refit-v1"
    runs = {"loo": root / "loo-evaluation-v1", "local": root / "loo-post-fit-v1"}
    freeze = verify_snapshot(root / "leave-line-out/predictions")
    summaries = []
    daily = []
    files = {}
    identities = {}
    for label, run in runs.items():
        if not completed_partition(run, "compare"):
            raise ValueError("Nieukończona ocena " + label)
        identity = json.loads((run / "run.json").read_text())["identity"]
        if identity["protocol"]["seeds"] != freeze["metadata"]["seeds"]:
            raise ValueError("Inne ziarna prognoz")
        identities[label] = identity
        for name in [
            "metrics",
            "summary",
            "slopes",
            "positions",
            "hours",
            "mc",
            "loops",
        ]:
            path = run / "partitions/compare" / (name + ".parquet")
            files[str(path.relative_to(ROOT))] = sha256(path)
            if name == "summary":
                summaries.append(pd.read_parquet(path).assign(fit=label))
            if name == "metrics":
                daily.append(pd.read_parquet(path).assign(fit=label))
    table = pd.concat(daily, ignore_index=True)
    keys = ["service_date", "route_id", "metric", "variant"]
    left = table.loc[table.fit.eq("loo")].set_index(keys).sort_index()
    right = table.loc[table.fit.eq("local")].set_index(keys).sort_index()
    if not left.index.equals(right.index) or not left.n.equals(right.n):
        raise ValueError("Różna próba przed i po lokalnym dopasowaniu")
    schedule = table.loc[table.variant.eq("schedule")].pivot(
        index=["service_date", "route_id", "metric"], columns="fit", values="value"
    )
    np.testing.assert_allclose(schedule.loo, schedule.local, equal_nan=True)
    rng = np.random.default_rng(1421)
    contrasts = []
    joined = left.loc[
        left.index.get_level_values("variant") == "m3", ["value", "n"]
    ].join(right[["value"]], rsuffix="_local")
    for (route, metric), rows in joined.reset_index().groupby(["route_id", "metric"]):
        rows = rows.loc[np.isfinite(rows.value) & np.isfinite(rows.value_local)]
        if rows.empty:
            continue
        delta = (rows.value_local - rows.value).to_numpy()
        draws = rng.integers(len(rows), size=(1000, len(rows)))
        low, high = np.quantile(delta[draws].mean(axis=1), [0.025, 0.975])
        contrasts.append(
            {
                "route_id": route,
                "metric": metric,
                "local_minus_loo": float(delta.mean()),
                "ci_low": float(low),
                "ci_high": float(high),
                "n_days": len(rows),
            }
        )
    summary = pd.concat(summaries, ignore_index=True)
    absolute = summary.loc[summary.comparison.eq("absolute")]
    rmse = absolute.loc[absolute.metric.eq("rmse_s")].copy()
    rmse["name"] = np.where(rmse.variant.eq("schedule"), "schedule", rmse.fit)
    values = rmse.pivot_table(index="route_id", columns="name", values="value")
    dest = ROOT / "docs/benchmarks"
    dest.mkdir(exist_ok=True)
    summary.to_csv(dest / "scheduled-refit-loo-metrics.csv", index=False)
    pd.DataFrame(contrasts).to_csv(
        dest / "scheduled-refit-loo-contrasts.csv", index=False
    )
    table.to_csv(dest / "scheduled-refit-loo-daily.csv", index=False)
    values.to_csv(dest / "scheduled-refit-loo-rmse.csv")
    fig, ax = plt.subplots(figsize=(10, 5), layout="constrained")
    x = np.arange(len(values))
    width = 0.25
    for offset, (name, label, color) in enumerate(
        [
            ("schedule", "Rozkład", "#888888"),
            ("loo", "DES bez danych danej linii", "#156d83"),
            ("local", "DES po lokalnym dopasowaniu", "#bb7424"),
        ]
    ):
        bars = ax.bar(
            x + (offset - 1) * width, values[name], width, label=label, color=color
        )
        ax.bar_label(bars, fmt="%.0f", fontsize=9, padding=3)
    ax.set_xticks(x, values.index)
    ax.set_xlabel("Linia")
    ax.set_ylabel("RMSE średniej prognozy przyjazdu [s]")
    ax.set_ylim(0, values.max().max() * 1.25)
    ax.set_title(
        "Przenoszenie DES na inne linie po korekcie startów\nTe same 3 doby i 3 zamrożone ziarna; średnia z dobowych RMSE"
    )
    ax.legend(fontsize=9)
    ax.grid(axis="y", alpha=0.2)
    ax.set_axisbelow(True)
    figure = ROOT / "docs/figures/network-experiments/scheduled-refit-loo.png"
    fig.savefig(figure, dpi=180)
    plt.close(fig)
    n = int(
        left.reset_index()
        .loc[lambda d: d.metric.eq("rmse_s") & d.variant.eq("m3"), "n"]
        .sum()
    )
    payload = {
        "arrivals": n,
        "days": identities["loo"]["protocol"]["cohorts"],
        "seeds": identities["loo"]["protocol"]["seeds"],
        "frozen_predictions_sha256": sha256(
            root / "leave-line-out/predictions/snapshot.json"
        ),
        "registry_sha256": sha256(
            ROOT / "configs/calib/scheduled-start-v2/snapshot.json"
        ),
        "sources": files,
        "run_sha256": {k: sha256(v / "run.json") for k, v in runs.items()},
        "rmse_s": values.to_dict(orient="index"),
        "local_minus_loo": contrasts,
        "note": "RMSE of ensemble-mean predictions, then equal weights per day. Same arrival support and three frozen seeds. Three-day intervals are descriptive; no parameter selection on validation.",
    }
    (dest / "scheduled-refit-loo.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
    )
    print(values.to_string())


if __name__ == "__main__":
    main()
