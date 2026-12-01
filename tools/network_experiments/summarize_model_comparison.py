"""Zestawia błędy przyjazdów i duże odchylenia z rozszerzonego porównania modeli."""

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

from krakbus.calib.snapshot import sha256
from krakbus.validation.artifacts import completed_partition

PROTOCOL = Path("configs/experiments/city-20261107/city-evaluation.json")
VARIANTS = ("schedule", "ar", "empirical", "base", "full", "no_u", "gps")
LABELS = {
    "schedule": "Rozkład",
    "ar": "AR",
    "empirical": "Empiryczny",
    "full": "Pełny DES",
    "no_u": "DES bez wspólnych zakłóceń",
    "gps": "GPS",
}


def _weighted(group, metric):
    return float(np.average(group[metric], weights=group.n))


def _plot(results, path):
    import matplotlib.pyplot as plt

    fig, (errors, tails) = plt.subplots(1, 2, figsize=(10.6, 4), layout="constrained")
    for axis, variants, metric, title in (
        (
            errors,
            tuple(name for name in LABELS if name != "gps"),
            "mae_s",
            "Błąd przyjazdu względem GPS",
        ),
        (
            tails,
            tuple(LABELS),
            "mean_daily_p90_abs_schedule_s",
            "Duże odchylenia od rozkładu",
        ),
    ):
        bars = axis.barh(
            [LABELS[name] for name in variants],
            [results[name][metric] / 60 for name in variants],
            color=["#16648c" if name != "gps" else "#535353" for name in variants],
        )
        axis.bar_label(bars, fmt="%.2f", padding=4, fontsize=8)
        axis.invert_yaxis()
        axis.margins(x=0.15)
        axis.set_title(title)
        axis.grid(axis="x", alpha=0.2)
    errors.set_xlabel("Średni błąd bezwzględny [min]")
    tails.set_xlabel("Średnia z dobowych 90. percentyli [min]")
    fig.savefig(path, dpi=180)
    plt.close(fig)


def main():
    """Agreguje pełne partycje po ziarnach i dobach i zapisuje wyniki dla każdej linii."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path)
    parser.add_argument("summary", type=Path)
    parser.add_argument("--figure", type=Path)
    parser.add_argument("--routes", type=Path)
    args = parser.parse_args()
    manifest = json.loads((args.run / "run.json").read_text())
    if manifest["identity"]["evaluation"] != sha256(PROTOCOL):
        raise ValueError("Niezgodny protokół oceny")
    protocol = json.loads(PROTOCOL.read_text())
    days = list(protocol["held_out"])
    frames = []
    for day in days:
        if not completed_partition(args.run, day):
            raise ValueError(f"Nieukończona doba {day}")
        frame = pd.read_parquet(args.run / "partitions" / day / "scores.parquet")
        for variant in VARIANTS:
            rows = frame.loc[frame.variant.eq(variant)]
            expected = (
                {-1} if variant in ("gps", "schedule") else set(protocol["seeds"])
            )
            if set(rows.seed) != expected:
                raise ValueError(f"Brak powtórzeń {day}/{variant}")
        counts = frame.pivot(index="route", columns=["variant", "seed"], values="n")
        if counts.isna().any().any() or counts.nunique(axis=1).ne(1).any():
            raise ValueError(f"Różna próba modeli dla {day}")
        frames.append(frame)
    scores = pd.concat(frames, ignore_index=True)
    daily = scores.groupby(["day", "route", "variant"], as_index=False).mean(
        numeric_only=True
    )
    city = daily.loc[daily.route.eq("__city__")]
    route_daily = daily.loc[daily.route.ne("__city__")]
    routes = {
        route: {
            "n": int(group.loc[group.variant.eq("gps"), "n"].sum()),
            "mae_s": {
                variant: round(_weighted(rows, "mae_s"), 4)
                for variant, rows in group.loc[group.variant.ne("gps")].groupby(
                    "variant"
                )
            },
            "rmse_s": {
                variant: round(np.sqrt(_weighted(rows, "mse_s2")), 4)
                for variant, rows in group.loc[group.variant.ne("gps")].groupby(
                    "variant"
                )
            },
        }
        for route, group in route_daily.groupby("route")
    }
    per_day = city.pivot(index="day", columns="variant", values="mae_s")
    counts = city.loc[city.variant.eq("gps")].set_index("day").n.reindex(per_day.index)
    # Losujemy całe doby, zachowując zależności między zdarzeniami i modelami.
    rng = np.random.default_rng(20261110)
    index = rng.integers(len(days), size=(5000, len(days)))
    weights = counts.to_numpy()[index]
    results = {}
    for variant, group in city.groupby("variant"):
        result = {"mean_daily_p90_abs_schedule_s": float(group.p90_s.mean())}
        if variant != "gps":
            delta = (per_day[variant] - per_day.schedule).to_numpy()
            sampled = np.average(delta[index], weights=weights, axis=1)
            result.update(
                mae_s=_weighted(group, "mae_s"),
                rmse_s=float(np.sqrt(_weighted(group, "mse_s2"))),
                delta_vs_schedule_s=float(np.average(delta, weights=counts)),
                delta_ci95_days_s=np.quantile(sampled, [0.025, 0.975]).tolist(),
                days_better_than_schedule=int((delta < 0).sum()),
                routes_better_than_schedule=sum(
                    row["mae_s"][variant] < row["mae_s"]["schedule"]
                    for row in routes.values()
                ),
            )
        results[variant] = result
    payload = {
        "identity": manifest["identity"],
        "days": days,
        "arrivals": int(counts.sum()),
        "route_count": len(routes),
        "arrivals_by_day": counts.astype(int).to_dict(),
        "mae_by_day_s": per_day.drop(columns="gps").round(4).to_dict(orient="index"),
        "models": results,
    }
    args.summary.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n")
    (args.run / "routes.json").write_text(json.dumps(routes, indent=2) + "\n")
    if args.routes:
        rows = [
            {
                "route": route,
                "arrivals": row["n"],
                **{
                    f"{variant}_{metric}": row[metric][variant]
                    for variant in VARIANTS[:-1]
                    for metric in ("mae_s", "rmse_s")
                },
            }
            for route, row in routes.items()
        ]
        pd.DataFrame(rows).to_csv(args.routes, index=False)
    if args.figure:
        _plot(results, args.figure)


if __name__ == "__main__":
    main()
