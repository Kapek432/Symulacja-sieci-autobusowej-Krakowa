"""Zestawia błędy przyjazdów i korelacji dla dwóch wariantów DES."""

import argparse
import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from krakbus.calib.snapshot import sha256
from krakbus.validation.artifacts import completed_partition

KEYS = ["service_date", "route_a", "route_b"]
VARIANTS = ["full", "no_u"]


def _load(results, protocol, digest):
    identity = json.loads((results / "run.json").read_text())["identity"]
    if identity["evaluation_sha256"] != digest:
        raise ValueError("Niezgodna tożsamość przebiegu")
    shared, arrivals = [], []
    for day in protocol["held_out"]:
        for seed in protocol["seeds"]:
            key = f"day-{day}-s{seed}"
            if not completed_partition(results, key):
                raise ValueError(f"Brak zweryfikowanej replikacji {key}")
            source = results / "partitions" / key
            shared.append(pd.read_parquet(source / "shared.parquet"))
            arrivals.append(pd.read_parquet(source / "arrivals.parquet"))
    return (
        pd.concat(shared, ignore_index=True),
        pd.concat(arrivals, ignore_index=True),
        identity,
    )


def _interval(series, draws):
    lower, upper = np.quantile(series[draws].mean(axis=1), [0.025, 0.975])
    return [float(series.mean()), float(lower), float(upper)]


def _summarize(shared, arrivals, seeds):
    gps = shared[KEYS + ["n_gps", "correlation_gps", "status_gps"]].drop_duplicates()
    if gps.duplicated(KEYS).any():
        raise ValueError("Wynik GPS zależy od wariantu albo ziarna")
    eligible = gps[gps.status_gps.eq("ok")].set_index(KEYS)
    if eligible.empty:
        raise ValueError("Brak par linii z wystarczającym pokryciem GPS")
    correlations = shared.pivot(
        index=KEYS + ["seed"], columns="variant", values="correlation"
    )
    support = eligible.index.to_frame(index=False).merge(
        pd.DataFrame({"seed": seeds}), how="cross"
    )
    correlations = correlations.reindex(pd.MultiIndex.from_frame(support))[VARIANTS]
    correlations = correlations.join(eligible[["correlation_gps"]], on=KEYS)
    if not np.isfinite(correlations.to_numpy()).all():
        raise ValueError("Brak skończonej korelacji na wspólnym pokryciu")
    errors = correlations[VARIANTS].sub(correlations.correlation_gps, axis=0).abs()
    means = correlations.groupby(KEYS).mean().join(eligible[["n_gps"]])
    means = means.join(errors.groupby(KEYS).mean().add_prefix("error_"))

    mae = arrivals.pivot(index=["day", "seed"], columns="variant", values="mae_s")[
        VARIANTS
    ]
    counts = (
        arrivals[["day", "seed", "n"]].drop_duplicates().set_index(["day", "seed"]).n
    )
    if counts.index.has_duplicates or len(mae) != len(seeds) * arrivals.day.nunique():
        raise ValueError("Niezgodne pokrycie MAE")
    by_seed = (
        mae.mul(counts, axis=0)
        .groupby("seed")
        .sum()
        .div(counts.groupby("seed").sum(), axis=0)
    )
    draws = np.random.default_rng(37).integers(0, len(seeds), size=(5000, len(seeds)))
    error_by_seed = errors.groupby("seed").mean().loc[seeds]
    by_seed = by_seed.loc[seeds]
    day_mae = mae.groupby("day").mean().join(counts.groupby("day").first())
    day_errors = errors.groupby("service_date").mean()
    summary = {
        "n_arrivals": int(day_mae.n.sum()),
        "n_pair_days": len(means),
        "n_shared_cells": int(eligible.n_gps.sum()),
        "correlation_error": error_by_seed.mean().to_dict(),
        "correlation_error_full_minus_no_u_ci95": _interval(
            (error_by_seed.full - error_by_seed.no_u).to_numpy(), draws
        ),
        "arrival_mae_s": by_seed.mean().to_dict(),
        "arrival_mae_full_minus_no_u_ci95_s": _interval(
            (by_seed.full - by_seed.no_u).to_numpy(), draws
        ),
        "pair_days": means.reset_index().to_dict("records"),
        "gps_support": gps.to_json(orient="records"),
        "daily_mae": day_mae.reset_index().to_dict("records"),
        "daily_correlation_error": day_errors.reset_index().to_dict("records"),
    }
    summary["gps_support"] = json.loads(summary["gps_support"])
    return summary, means


def _plot(means, output):
    rows = means.reset_index()
    y = np.arange(len(rows))
    labels = [
        f"{pd.Timestamp(row.service_date):%d.%m}  {row.route_a} / {row.route_b}  (n={row.n_gps})"
        for row in rows.itertuples()
    ]
    fig, ax = plt.subplots(figsize=(8.5, 0.27 * len(rows) + 1.25), layout="constrained")
    ax.scatter(rows.correlation_gps, y, color="black", marker="|", s=90, label="GPS")
    ax.scatter(rows.full, y + 0.16, color="#16648c", s=22, label="Pełny DES")
    ax.scatter(
        rows.no_u,
        y - 0.16,
        color="#b45426",
        marker="D",
        s=22,
        label="DES bez wspólnych zakłóceń",
    )
    ax.set(yticks=y, yticklabels=labels, xlim=(-1, 1), xlabel="Korelacja Pearsona")
    ax.invert_yaxis()
    ax.axvline(0, color="#aaaaaa", lw=0.8)
    ax.grid(alpha=0.2)
    fig.legend(loc="outside upper center", ncols=3, fontsize=9)
    fig.savefig(output, dpi=180)
    plt.close(fig)


def main():
    """Odczytuje zweryfikowane replikacje i zapisuje wykres oraz liczby do raportu."""
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("protocol", "results", "summary", "figure"):
        parser.add_argument(f"--{arg}", required=True, type=Path)
    args = parser.parse_args()
    protocol = json.loads(args.protocol.read_text())
    shared, arrivals, identity = _load(args.results, protocol, sha256(args.protocol))
    summary, means = _summarize(shared, arrivals, protocol["seeds"])
    args.figure.parent.mkdir(parents=True, exist_ok=True)
    _plot(means, args.figure)
    args.summary.write_text(
        json.dumps({**identity, **summary}, indent=2, allow_nan=False) + "\n"
    )
    for name, value in summary.items():
        if not isinstance(value, list) or name.endswith(("ci95", "ci95_s")):
            print(name, value)


if __name__ == "__main__":
    main()
