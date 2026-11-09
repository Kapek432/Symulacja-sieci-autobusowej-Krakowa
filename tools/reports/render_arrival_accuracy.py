"""Porównuje błędy DES i rozkładu oraz odchylenia od planu na wspólnych przyjazdach."""

import argparse
import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from render_shared_ablation import _interval, _load

from krakbus.calib.snapshot import sha256

LABELS = {
    "schedule": "Rozkład jazdy",
    "full": "Pełny DES",
    "no_u": "DES bez wspólnych zakłóceń",
}
GPS = ["gps_median_abs_schedule_s", "gps_p90_abs_schedule_s"]
ERRORS = ["mae_s", "bias_s"]
DISTRIBUTION = ["median_abs_schedule_s", "p90_abs_schedule_s"]


def _summarize(arrivals, protocol):
    days, seeds = list(protocol["held_out"]), protocol["seeds"]
    expected = pd.MultiIndex.from_product(
        [days, seeds, LABELS], names=["day", "seed", "variant"]
    )
    rows = arrivals.set_index(expected.names)
    if not rows.index.is_unique or len(rows) != len(expected):
        raise ValueError("Niezgodny zestaw dób, wariantów lub replikacji")
    rows = rows.reindex(expected)
    if not np.isfinite(rows[["n", *ERRORS, *DISTRIBUTION, *GPS]].to_numpy()).all():
        raise ValueError("Niekompletna próba przyjazdów")
    if (
        rows.groupby("day")[["n", *GPS]].nunique().ne(1).any().any()
        or rows.xs("schedule", level="variant")
        .groupby("day")[ERRORS]
        .nunique()
        .ne(1)
        .any()
        .any()
    ):
        raise ValueError("Rozkład albo próba GPS zależą od replikacji lub wariantu")
    n_by_day = rows.n.groupby("day").first()
    values = rows.reset_index()
    daily = values.groupby(["day", "variant"])[
        ["n", *ERRORS, *DISTRIBUTION, *GPS]
    ].mean()
    # Ważymy błędy liczbą przyjazdów, a kwantyle liczymy w każdej dobie oddzielnie.
    weighted = (
        rows[ERRORS].mul(rows.n, axis=0).groupby(["seed", "variant"]).sum()
        / n_by_day.sum()
    )
    totals = (
        weighted.groupby("variant")
        .mean()
        .join(daily[DISTRIBUTION].groupby("variant").mean())
    )
    gps = rows[GPS].groupby("day").first()
    mae = weighted.mae_s.unstack("variant").loc[seeds]
    draws = np.random.default_rng(37).integers(0, len(seeds), size=(5000, len(seeds)))
    summary = {
        "n_arrivals": int(n_by_day.sum()),
        "overall": totals.reset_index().to_dict("records"),
        "gps_mean_daily_quantiles_s": gps.mean().to_dict(),
        "mae_minus_schedule_ci95_s": {
            variant: _interval((mae[variant] - mae.schedule).to_numpy(), draws)
            for variant in ("full", "no_u")
        },
        "daily": daily.reset_index().to_dict("records"),
    }
    return summary, daily


def _plot(daily, output):
    fig, (errors, tails) = plt.subplots(1, 2, figsize=(9.2, 3.3), layout="constrained")
    values = daily.reset_index()
    days = sorted(values.day.unique())
    x = [pd.Timestamp(day).strftime("%d.%m") for day in days]
    ref = daily.xs("schedule", level="variant").loc[days]
    errors.axhline(0, color="gray", ls="--", lw=1, label="Rozkład jazdy")
    tails.plot(x, ref.gps_p90_abs_schedule_s / 60, "k--o", label="GPS")
    for variant, color in (("full", "#16648c"), ("no_u", "#b45426")):
        rows = daily.xs(variant, level="variant").loc[days]
        errors.plot(x, rows.mae_s - ref.mae_s, "o-", color=color, label=LABELS[variant])
        tails.plot(
            x, rows.p90_abs_schedule_s / 60, "o-", color=color, label=LABELS[variant]
        )
    errors.set(
        ylabel="MAE DES minus MAE rozkładu [s]", title="Błąd przewidywania przyjazdu"
    )
    tails.set(
        ylabel="90. percentyl bezwzgl. odchylenia [min]",
        title="Duże odchylenia od rozkładu",
    )
    for ax in (errors, tails):
        ax.legend(fontsize=8)
        ax.set_xlabel("Doba obsługi")
        ax.grid(alpha=0.2)
    fig.savefig(output, dpi=180)
    plt.close(fig)


def main():
    """Zapisuje liczby dla wspólnej próby i wykres wyników według dób."""
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("protocol", "results", "summary", "figure"):
        parser.add_argument(f"--{arg}", required=True, type=Path)
    args = parser.parse_args()
    protocol = json.loads(args.protocol.read_text())
    _, arrivals, identity = _load(args.results, protocol, sha256(args.protocol))
    if identity.get("arrival_metrics_version") != 2:
        raise ValueError("Porównanie wymaga pełnych metryk przyjazdów")
    summary, daily = _summarize(arrivals, protocol)
    args.figure.parent.mkdir(parents=True, exist_ok=True)
    _plot(daily, args.figure)
    args.summary.write_text(
        json.dumps({**identity, **summary}, indent=2, allow_nan=False) + "\n"
    )
    print(pd.DataFrame(summary["overall"]).round(2).to_string(index=False))
    print(daily.round(2).to_string())
    print(summary["mae_minus_schedule_ci95_s"])


if __name__ == "__main__":
    main()
